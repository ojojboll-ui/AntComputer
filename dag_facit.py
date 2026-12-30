#!/usr/bin/env python3
"""Öppnar facit (2015 och framåt) för olja och naturgas dag för dag. Körs en gång, när alla 30 körningar är klara.

Bestämt i förväg, innan facit öppnades:
* Huvudfrågan, en per marknad: de fem frönas bästa regler på riktiga priser röstar (majoritet). Slår de
  "gissa alltid den riktning som var vanligast i träningen"? Exakt ensidigt teckentest på de dagar där
  gissningarna skiljer sig. Två marknader testas, så gränsen är p < 0,025.
* Blandade priser visar hur mycket som går att lära in utan att det finns något mönster.
* Planterat mönster (följs 55 % av dagarna) visar om metoden kan hitta ett svagt mönster. Missas det i de
  flesta frön säger ett nollresultat på riktiga priser ingenting.
* Ett ja betyder att spotpriset gick att förutsäga lite, inte att det går att tjäna pengar på det.
"""
import json
from pathlib import Path

import numpy as np

from antcomputer.day_world import DayTask
from antcomputer.metal_world import KINDS
from metall_facit import SEEDS, test


def main():
    out = Path("examples/energi-facit.md")
    if out.exists():
        raise SystemExit(f"Facit är redan öppnat, se {out}")
    runs = {(m, k, s): json.loads(Path(f"runs/metall-{m}-{k}-s{s}/state.json").read_text())
            for m in ("olja", "gas") for k in KINDS for s in SEEDS}
    L = ["# Olja och naturgas dag för dag: facit", "", __doc__.split("\n\n", 1)[1].strip(), "",
         "Över = procentenheter bättre än att alltid gissa samma riktning.", "",
         "| marknad | priser | frö | träning, över | facit rätt | facit, alltid samma | facit, över | p |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for m in ("olja", "gas"):
        for k in KINDS:
            preds = []
            for s in SEEDS:
                r, t = runs[m, k, s], DayTask(m, k, s, part="facit")
                preds.append(t.predict(r["best"]["val"]))
                e = test(preds[-1], t)
                L.append(f"| {m} | {k} | {s} | {100 * (r['traffsakerhet'] - r['bas']):+.1f} | {100 * e['rate']:.1f} % | "
                         f"{100 * e['base']:.1f} % | {100 * (e['rate'] - e['base']):+.1f} | {e['p']:.4f} |")
            if k == "riktig":
                e = test(np.mean(preds, axis=0) > 0.5, t)
                rows.append(f"| {m} | {len(t.up)} ({t.months[0]} till {t.months[-1]}) | {100 * e['rate']:.1f} % | {100 * e['base']:.1f} % | "
                            f"{100 * t.up.mean():.1f} % | {e['right']} av {e['differ']} | {e['p']:.4f} | {'JA' if e['p'] < 0.025 else 'nej'} |")
    L += ["", "## Huvudfrågan: riktiga priser, fem frön röstar", "",
          "| marknad | dagar | rätt | alltid samma | alltid upp | rätt där de skiljer sig | p | slår jämförelsen? |",
          "|---|---|---|---|---|---|---|---|"] + rows
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
