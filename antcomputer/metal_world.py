"""Guld och koppar som uppgift för myrorna.

* Matautomater = historiska månader. En automat lever när kolonins regel gissar rätt riktning.
* Lerkammare = regeln. Varje signal har fyra kammare: två röstar för "upp" när signalen är positiv,
  två emot. Rösterna summeras. Tom regel (allt noll) = gissa alltid den vanligaste riktningen.

Priserna är månadsmedel. Medelvärden av ett helt slumpmässigt pris ser förutsägbara ut från en månad
till nästa (Workings effekt, korrelation ca 0,25). Därför gissar regeln på förändringen från månad
t+1 till t+2 med data till och med månad t. Där är den falska korrelationen noll.

Träning: målmånader till och med 2009-12. Facit: från 2010-01, läses bara av metall_facit.py.
"""
import csv
from pathlib import Path

import numpy as np

from .problems import Problem

FILE = Path(__file__).resolve().parent.parent / "data" / "metaller.csv"
SPLIT, LAG, WARM = "2010-01", 2, 24
KINDS = ("riktig", "blandad", "planterad")
PLANT_P = 0.65                       # så ofta följer den planterade världen sin gömda regel


def load():
    rows = list(csv.reader(open(FILE)))[1:]
    return [r[0] for r in rows], np.log([[float(r[1]), float(r[2]) if r[2] else np.nan] for r in rows])


def make_series(metal, kind, seed):
    """Logpriser (T,2) med egen metall först. Facitmånaderna blandas för sig, aldrig in i träningen."""
    months, lp = load()
    own = {"guld": 0, "koppar": 1}[metal]
    lp = lp[:, [own, 1 - own]]
    if metal == "koppar":
        s = months.index("1980-01")
        months, lp = months[s:], lp[s:]
    if kind == "riktig":
        return months, lp
    rng = np.random.default_rng([seed, 77, own])
    r = np.diff(lp, axis=0)
    cut = months.index(SPLIT) - 1
    first = int(np.argmax(~np.isnan(r).any(axis=1)))      # månader utan den andra metallen blandas för sig
    for a, b in ((0, first), (first, cut), (cut, len(r))):
        r[a:b] = r[a:b][rng.permutation(b - a)]
    if kind == "planterad":           # gömd regel: efter tre månaders uppgång vänder priset, och tvärtom
        x = np.concatenate([[0.0], np.cumsum(r[:, 0])])
        for i in range(4, len(r)):    # r[i] = x[i+1]-x[i]; känt vid beslutet: x[i-1]
            hidden = -np.sign(x[i - 1] - x[i - 4]) or 1.0
            r[i, 0] = abs(r[i, 0]) * (hidden if rng.random() < PLANT_P else -hidden)
            x[i + 1] = x[i] + r[i, 0]
    out = np.full_like(lp, np.nan)
    for c in range(2):
        s = int(np.argmax(~np.isnan(lp[:, c])))
        out[s:, c] = lp[s, c] + np.concatenate([[0.0], np.cumsum(r[s:, c])])
    return months, out


def signals(lp):
    """Signaler i {-1,0,1} per månad t, bara från data till och med t. 0 = data saknas."""
    T = len(lp)
    names, cols = [], []

    def add(name, x):
        names.append(name)
        cols.append(np.nan_to_num(np.sign(x)))

    def change(x, k):
        return np.concatenate([np.full(k, np.nan), x[k:] - x[:-k]])

    def roll(x, k, f):
        return np.array([f(x[t - k + 1:t + 1]) if t >= k - 1 else np.nan for t in range(T)])

    for who, x in (("egen", lp[:, 0]), ("andra", lp[:, 1])):
        for k in (1, 3, 6, 12):
            add(f"{who}: förändring {k} mån", change(x, k))
        add(f"{who}: över 24-månadersmedel", x - roll(x, 24, np.mean))
    for k in (3, 12):
        add(f"kvot egen/andra: förändring {k} mån", change(lp[:, 0] - lp[:, 1], k))
    d = change(lp[:, 0], 1)
    vol = np.sign(roll(d, 6, np.std) - roll(d, 23, np.std))
    add("orolig marknad", vol)
    add("orolig × förändring 1 mån", vol * np.sign(d))
    add("orolig × förändring 12 mån", vol * np.sign(change(lp[:, 0], 12)))
    return names, np.array(cols).T


class MetalTask:
    B = 4                             # kammare per signal: två för, två emot

    def __init__(self, metal, kind="riktig", seed=0, part="träning", step=0.005):
        months, lp = make_series(metal, kind, seed)
        self.names, X = signals(lp)
        t = np.arange(WARM, len(lp) - LAG)
        up = lp[t + LAG, 0] > lp[t + LAG - 1, 0]
        X = np.hstack([X[t], np.ones((len(t), 1))])
        self.names = self.names + ["grundtro"]
        train = np.array([months[i + LAG] < SPLIT for i in t])
        self.major = bool(up[train].mean() >= 0.5)        # vanligaste riktningen, bara från träningen
        keep = train if part == "träning" else ~train
        self.X, self.up = X[keep], up[keep]
        self.months = [months[i + LAG] for i, k in zip(t, keep) if k]
        self.base = float((self.up == self.major).mean())
        self.n_vars, self.step = self.B * X.shape[1], step
        self._key = None
        self.n_auto, self.food_base = len(self.up), self.base

    def weights(self, val):
        b = np.asarray(val, bool).reshape(-1, self.B).astype(int)
        return b[:, 0] + b[:, 1] - b[:, 2] - b[:, 3]

    def predict(self, val):
        s = self.X @ self.weights(val)
        return np.where(s == 0, self.major, s > 0)

    def satisfied(self, val):
        key = np.asarray(val, bool).tobytes()
        if key != self._key:
            self._key, self._sat = key, self.predict(val) == self.up
        return self._sat

    def accuracy(self, val):
        return float(self.satisfied(val).mean())

    def level_of(self, val):
        return int(np.floor((self.accuracy(val) - self.base) / self.step + 1e-9))

    def problem(self, seed=0):
        rng = np.random.default_rng(seed)
        clauses, seen = [], set()
        while len(clauses) < self.n_auto:               # vägar från varje månad till tre kammare, utan ledtråd
            c = tuple(int(v) + 1 if rng.random() < 0.5 else -int(v) - 1 for v in rng.choice(self.n_vars, 3, replace=False))
            if c not in seen:
                seen.add(c)
                clauses.append(c)
        return Problem("metall", self.n_vars, clauses, lambda a: (True, ""), meta={"satisfied": self.satisfied, "family": "metall"})
