#!/usr/bin/env python3
"""Finns myrornas gasregel kvar i terminspriset, eller var det bara klockslagen?

Regeln (ingen ny träning): går oljans spotpris upp i dag går gasen upp i morgon, och tvärtom.

Bestämt innan testet kördes:
* Huvudtest: gasterminen, 2015-01-02 till 2024-04-05. Rätt oftare än 50 %? Exakt ensidigt teckentest, gräns p < 0,05.
* Bytesdagar utgår: när närmaste kontrakt förfaller hoppar priset utan att marknaden rört sig.
* Jämförelse: samma regel på gasens spotpris, exakt samma dagar. Finns regeln i spot men inte i terminen
  stöder det att spotmönstret kom av att gasens spotpris sätts tidigare på dagen.
* Därtill parvis: är spot rätt oftare än terminen de dagar då de rör sig åt olika håll? (tvåsidigt)
* Extra: samma sak med oljeterminen som signal, som stänger samma klockslag som gasterminen.
"""
import csv
from math import comb
from pathlib import Path

import numpy as np

START, END = "2015-01-02", "2024-04-05"


def p_one(k, n):
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n


def read(f, cols):
    R = list(csv.DictReader(open(Path("data") / f)))
    return [{r["datum"]: float(r[c]) for r in R if r[c] and float(r[c]) > 0} for c in cols]


def main():
    spot_o, spot_g = read("energi_dag.csv", ["wti", "gas"])
    fut_g, fut_o = read("terminer_dag.csv", ["gas_termin", "olja_termin"])
    # Kontraktet förfaller tredje sista handelsdagen före leveransmånaden; dagen efter noteras nästa kontrakt.
    gd = sorted(fut_g)
    roll = set()
    for m in sorted({d[:7] for d in gd}):
        last = [d for d in gd if d[:7] == m]
        if len(last) > 10:
            roll.add(last[-2])
    days = sorted(spot_o.keys() & spot_g.keys() & fut_g.keys() & fut_o.keys())
    L = ["# Gasregeln på terminspriser", "", __doc__.split("\n\n", 1)[1].strip(), ""]
    for title, a, b in (("Facitperioden (huvudtestet)", START, END), ("Träningsperioden (bara som jämförelse)", "1998-01-06", "2014-12-31")):
        T = [t for t in range(2, len(days)) if a <= days[t] <= b and days[t] not in roll]
        s = lambda x, t: np.sign(round(x[days[t]] - x[days[t - 1]], 6))
        L += [f"## {title}", "", "| signal | gissar på | fördröjning | rätt | dagar | p (ensidigt) |", "|---|---|---|---|---|---|"]
        for sn, sig in (("oljans spotpris", spot_o), ("oljeterminen", fut_o)):
            for gn, tgt in (("gasterminen", fut_g), ("gasens spotpris", spot_g)):
                for lag in (0, 1):
                    h = [s(sig, t - lag) == s(tgt, t) for t in T if s(sig, t - lag) and s(tgt, t)]
                    L.append(f"| {sn} | {gn} | {'nästa dag' if lag else 'samma dag'} | {100 * np.mean(h):.1f} % | {len(h)} | {p_one(sum(h), len(h)):.4f} |")
        both = [(s(spot_o, t - 1) == s(spot_g, t)) for t in T if s(spot_o, t - 1) and s(spot_g, t) * s(fut_g, t) < 0]
        k, n = sum(both), len(both)
        L += ["", f"Dagar då spot och termin gick åt olika håll: spot följde regeln {k} av {n} (p = {min(1, 2 * min(p_one(k, n), p_one(n - k, n))):.4f}, tvåsidigt).", ""]
        if a == START:
            h = [s(spot_g, t) == s(fut_g, t - 1) for t in T if s(spot_g, t) and s(fut_g, t - 1)]
            h0 = [s(spot_g, t) == s(fut_g, t) for t in T if s(spot_g, t) and s(fut_g, t)]
            L += [f"Kontroll av klockslagen: gasens spotpris rör sig som terminen gjorde dagen före i {100 * np.mean(h):.1f} % av fallen, "
                  f"och som terminen samma dag i {100 * np.mean(h0):.1f} %.", ""]
    Path("examples/gas-termin.md").write_text("\n".join(L))
    print("\n".join(L[4:]))


if __name__ == "__main__":
    main()
