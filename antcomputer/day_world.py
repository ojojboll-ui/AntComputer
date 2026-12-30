"""Olja och naturgas dag för dag: samma uppgift som guld och koppar, men med dagspriser.

Regeln gissar om priset nästa handelsdag blir högre eller lägre, med data till och med dagen innan.
Dagspriserna är inte medelvärden, så ingen dag behöver hoppas över. Olja = WTI med Brent som andra
marknad (Brent noteras tidigare på dygnet, så den kan inte skvallra om WTI:s morgondag).

Tusentals dagar är för många automater. Varje matautomat är därför 15 handelsdagar i rad och lever
när regeln får mer än hälften rätt. Dagar med oförändrat pris räknas inte.

Träning: till och med 2014. Facit: från 2015-01-01, läses bara av dag_facit.py.
"""
import csv
from datetime import date
from pathlib import Path

import numpy as np

from .metal_world import MetalTask

FILE = Path(__file__).resolve().parent.parent / "data" / "energi_dag.csv"
SPLIT, WARM, BLOCK = "2015-01-01", 250, 15
PLANT_P = 0.55                       # svagare än för metallerna, eftersom dagarna är många fler
PAIRS = {"olja": ("wti", "brent"), "gas": ("gas", "wti")}


def load(market):
    """Datum och logpriser (T,2) för de dagar marknaden själv har pris; den andra fylls framåt."""
    own, other = PAIRS[market]
    days, out, last = [], [], np.nan
    for r in csv.DictReader(open(FILE)):
        if r[other] and float(r[other]) > 0:
            last = np.log(float(r[other]))
        if r[own] and float(r[own]) > 0:      # WTI var negativt 2020-04-20; den dagen utgår
            days.append(r["datum"])
            out.append((np.log(float(r[own])), last))
    first = next(i for i, x in enumerate(out) if not np.isnan(x[1]))
    return days[first:], np.array(out[first:])


def make_series(market, kind, seed):
    days, lp = load(market)
    if kind == "riktig":
        return days, lp
    rng = np.random.default_rng([seed, 88, len(market)])
    r = np.diff(lp, axis=0)
    cut = next(i for i, d in enumerate(days) if d >= SPLIT) - 1
    for a, b in ((0, cut), (cut, len(r))):    # facit blandas för sig, aldrig in i träningen
        r[a:b] = r[a:b][rng.permutation(b - a)]
    if kind == "planterad":                   # gömd regel: efter fem dagars uppgång vänder priset, och tvärtom
        x = np.concatenate([[0.0], np.cumsum(r[:, 0])])
        for i in range(5, len(r)):
            hidden = -np.sign(x[i] - x[i - 5]) or 1.0
            r[i, 0] = abs(r[i, 0]) * (hidden if rng.random() < PLANT_P else -hidden)
            x[i + 1] = x[i] + r[i, 0]
    return days, lp[0] + np.vstack([[0, 0], np.cumsum(r, axis=0)])


def signals(days, lp):
    names, cols = [], []

    def add(name, x):
        names.append(name)
        cols.append(np.nan_to_num(np.sign(x)))

    def change(x, k):
        return np.concatenate([np.full(k, np.nan), x[k:] - x[:-k]])

    def mean(x, k):
        c = np.cumsum(np.concatenate([[0.0], np.nan_to_num(x)]))
        return np.concatenate([np.full(k - 1, np.nan), (c[k:] - c[:-k]) / k])

    for who, x in (("egen", lp[:, 0]), ("andra", lp[:, 1])):
        for k in (1, 2, 5, 20, 60, 250):
            # avrundning: summerade loggar ger annars brus i stället för exakt noll
            add(f"{who}: förändring {k} dagar", np.round(change(x, k), 9))
        add(f"{who}: över 250-dagarsmedel", x - mean(x, 250))
    add("kvot egen/andra: förändring 5 dagar", np.round(change(lp[:, 0] - lp[:, 1], 5), 9))
    add("kvot egen/andra: över 60-dagarsmedel", lp[:, 0] - lp[:, 1] - mean(lp[:, 0] - lp[:, 1], 60))
    d = np.abs(change(lp[:, 0], 1))
    vol = np.sign(np.nan_to_num(mean(d, 10) - mean(d, 120)))
    add("orolig marknad", vol)
    add("orolig × förändring 1 dag", vol * np.sign(np.round(change(lp[:, 0], 1), 9)))
    add("orolig × förändring 20 dagar", vol * np.sign(np.round(change(lp[:, 0], 20), 9)))
    dd = [date.fromisoformat(s) for s in days]
    for w, n in enumerate(("måndag", "tisdag", "onsdag", "torsdag", "fredag")):
        add(f"i dag är det {n}", np.array([float(x.weekday() == w) for x in dd]))
    add("vinterhalvår", np.array([1.0 if x.month in (10, 11, 12, 1, 2, 3) else -1.0 for x in dd]))
    return names, np.array(cols).T


class DayTask(MetalTask):
    def __init__(self, market, kind="riktig", seed=0, part="träning", step=0.0025):
        days, lp = make_series(market, kind, seed)
        self.names, X = signals(days, lp)
        t = np.arange(WARM, len(lp) - 1)
        move = np.round(lp[t + 1, 0] - lp[t, 0], 9)
        t, up = t[move != 0], move[move != 0] > 0
        X = np.hstack([X[t], np.ones((len(t), 1))])
        self.names = self.names + ["grundtro"]
        train = np.array([days[i + 1] < SPLIT for i in t])
        self.major = bool(up[train].mean() >= 0.5)
        keep = train if part == "träning" else ~train
        self.X, self.up = X[keep], up[keep]
        self.months = [days[i + 1] for i, k in zip(t, keep) if k]
        self.base = float((self.up == self.major).mean())
        self.n_vars, self.step, self._key = self.B * X.shape[1], step, None
        self.n_auto = len(self.up) // BLOCK
        self.food_base = float(self.satisfied(np.zeros(self.n_vars, bool)).mean())

    def _score(self, val):
        key = np.asarray(val, bool).tobytes()
        if key != self._key:
            hit = self.predict(val) == self.up
            self._key, self._acc = key, float(hit.mean())
            self._sat = hit[:self.n_auto * BLOCK].reshape(-1, BLOCK).mean(axis=1) > 0.5

    def satisfied(self, val):
        self._score(val)
        return self._sat

    def accuracy(self, val):
        self._score(val)
        return self._acc
