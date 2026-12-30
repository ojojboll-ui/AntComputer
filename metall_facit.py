#!/usr/bin/env python3
"""Öppnar facit (2010 och framåt) för guld- och kopparreglerna. Körs en gång, när alla 30 körningar är klara.

Bestämt i förväg, innan facit öppnades:
* Huvudfrågan, en per metall: de fem frönas bästa regler på riktiga priser röstar (majoritet). Slår de
  "gissa alltid den riktning som var vanligast i träningen"? Exakt ensidigt teckentest på de månader där
  gissningarna skiljer sig. Två metaller testas, så gränsen är p < 0,025.
* Blandade priser visar hur mycket som går att lära in utan att det finns något mönster.
* Planterat mönster visar om metoden alls kan hitta ett mönster. Missas det i de flesta frön säger ett
  nollresultat på riktiga priser ingenting.
"""
import json
from math import comb
from pathlib import Path

import numpy as np

from antcomputer.metal_world import KINDS, MetalTask

SEEDS = range(1, 6)


def sign_p(k, n):
    """Chansen att få minst k rätt av n vid slantsingling."""
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n


def test(pred, task):
    differ = pred != task.major
    n, k = int(differ.sum()), int((pred == task.up)[differ].sum())
    return dict(rate=float((pred == task.up).mean()), base=task.base, differ=n, right=k, p=sign_p(k, n))


def main():
    out = Path("examples/metaller-facit.md")
    if out.exists():
        raise SystemExit(f"Facit är redan öppnat, se {out}")
    runs = {(m, k, s): json.loads(Path(f"runs/metall-{m}-{k}-s{s}/state.json").read_text())
            for m in ("guld", "koppar") for k in KINDS for s in SEEDS}
    L = ["# Guld och koppar: facit", "", __doc__.split("\n\n", 1)[1].strip(), "",
         "Över = procentenheter bättre än att alltid gissa samma riktning.", "",
         "| metall | priser | frö | träning, över | facit rätt | facit, alltid samma | facit, över | p |", "|---|---|---|---|---|---|---|---|"]
    main_rows = []
    for m in ("guld", "koppar"):
        for k in KINDS:
            preds = []
            for s in SEEDS:
                r = runs[m, k, s]
                t = MetalTask(m, k, s, part="facit")
                preds.append(t.predict(r["best"]["val"]))
                e = test(preds[-1], t)
                L.append(f"| {m} | {k} | {s} | {100 * (r['traffsakerhet'] - r['bas']):+.1f} | {100 * e['rate']:.1f} % | "
                         f"{100 * e['base']:.1f} % | {100 * (e['rate'] - e['base']):+.1f} | {e['p']:.3f} |")
            if k == "riktig":
                e = test(np.mean(preds, axis=0) > 0.5, t)
                main_rows.append(f"| {m} | {len(t.up)} ({t.months[0]} till {t.months[-1]}) | {100 * e['rate']:.1f} % | {100 * e['base']:.1f} % | "
                                 f"{e['right']} av {e['differ']} | {e['p']:.3f} | {'JA' if e['p'] < 0.025 else 'nej'} |")
    L += ["", "## Huvudfrågan: riktiga priser, fem frön röstar", "",
          "| metall | månader | rätt | alltid samma | rätt där de skiljer sig | p | slår jämförelsen? |", "|---|---|---|---|---|---|---|"] + main_rows
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
