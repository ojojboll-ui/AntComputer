#!/usr/bin/env python3
"""Hur mycket spelar trattens form roll? Söker bästa tratt inom tre formfamiljer med simulerad glödgning.

* fri form (som myrorna får bygga),
* jämn form: grannskivor skiljer högst ett lerlager,
* alltid växande form (monoton), som en klassisk tratt.

Skriver också hur många inåtgående sluttningar och hur branta de är hos myrornas tratt per frö.
Samma slumpfrö varje gång, så resultatet ska bli detsamma.

    python horn_forms.py
"""
import json
import numpy as np

from antcomputer.horn_world import HornTask
from horn_export import build_val

t = HornTask()
S, K = t.S, t.K


def val(c):
    return build_val(t, t.r_min + t.r_step * np.asarray(c))


def score(c):
    """Kontinuerlig version av nivån: svagaste bandets marginal i enheter av kravet."""
    return (t.band_gain(val(c)) / t.weight).min()


def search(proj, steps=8000, restarts=3, seed=0):
    rng = np.random.default_rng(seed)
    best = (-9, None)
    for r in range(restarts):
        c = proj(np.round(np.linspace(1, K, S)).astype(int) if r == 0 else rng.integers(0, K + 1, S))
        s, T = score(c), 1.5
        for _ in range(steps):
            w = c.copy()
            j = rng.integers(S)
            w[j] = np.clip(w[j] + rng.choice([-2, -1, 1, 2]), 0, K)
            w = proj(w)
            sw = score(w)
            if sw >= s or rng.random() < np.exp((sw - s) / T):
                c, s = w, sw
            T *= 0.9993
            if s > best[0]:
                best = (s, c.copy())
    return best


def smooth(c):
    c = c.copy()
    for _ in range(S):
        for j in range(1, S):
            c[j] = np.clip(c[j], c[j - 1] - 1, c[j - 1] + 1)
    return c


FAMILIES = {"fri (som myrorna)": lambda c: c,
            "jämn: grannskivor högst ±1 lerlager": smooth,
            "alltid växande (monoton, som en klassisk tratt)": lambda c: np.maximum.accumulate(c)}

if __name__ == "__main__":
    for name, proj in FAMILIES.items():
        s, c = search(proj)
        print(f"{name:50s} nivå {t.level_of(val(c))} (kontinuerligt {s:.2f})  lerlager per skiva {[int(x) for x in c]}", flush=True)
    dz = t.model.length * 1000 / S
    for sd in (1, 2, 3, 4):
        b = json.load(open(f"runs/tratt-s{sd}/best_shape.json"))
        d = np.diff(np.concatenate([[t.r_min * 1000], b["radii_mm"]]))
        print(f"frö {sd}: nivå {b['level']}, inåtgående sluttningar {int((d < 0).sum())}, "
              f"brantaste vinkel mot axeln {np.degrees(np.arctan(np.abs(d).max() / dz)):.0f} grader")
