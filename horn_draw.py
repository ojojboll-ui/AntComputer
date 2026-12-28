#!/usr/bin/env python3
"""Ritar myrornas bästa tratt som 2D-ritning: ett snitt genom trattens axel med mått.

Skriver runs/<namn>/ritning.svg (och jämför med den bästa exponentiella tratten, streckad).
Med --profiler ritas flera frös former under varandra i runs/profiler.svg.

    python horn_draw.py --name tratt-s1
    python horn_draw.py --profiler tratt-s1 tratt-s2 tratt-s3 tratt-s4
"""
import argparse
import json
from pathlib import Path

import numpy as np

from antcomputer.horn import exponential_profile
from antcomputer.horn_world import HornTask
from horn_export import build_val

SV = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
INK, WALL, GUIDE, ACC, MUTED = "#17211d", "#8d9a93", "#c9d2cd", "#2c9364", "#5b6b64"


def best_exponential(task):
    best = (-99, None)
    for rm in np.arange(0.010, task.r_min + task.K * task.r_step + 1e-9, 0.001):
        lv = task.level_of(build_val(task, exponential_profile(task.S, task.r_min, rm)))
        if lv > best[0]:
            best = (lv, rm)
    return best


def draw_section(name, wall=1.6, s=8.0):
    out = Path("runs") / name
    best = json.loads((out / "best_shape.json").read_text())
    task = HornTask(**best.get("task", {}))
    L = task.model.length * 1000
    r0 = task.r_min * 1000
    r = np.array(best["radii_mm"])
    zs = np.arange(task.S + 1) * L / task.S
    rs = np.concatenate([[r0], r])
    rmax = max(rs.max(), 42.0) + wall
    elv, erm = best_exponential(task)
    v = np.array(best["val"], bool)
    g = task.model.gain_db(task.radii(v))
    f = task.model.freqs
    ipk = int(np.argmax(g))

    W, H = int(L * s + 350), int(2 * rmax * s + 230)
    x0, yc = 135, 80 + rmax * s
    X = lambda z: x0 + z * s
    Y = lambda rr: yc - rr * s
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="24" y="34" font-size="20" font-weight="700" fill="{INK}">Myrornas tratt, snitt genom axeln</text>',
         f'<text x="24" y="56" font-size="13" fill="{MUTED}">{name}, nivå {best["level"]} (generation {best.get("gen")}). '
         f'Mått i mm, väggtjocklek {SV(wall)} mm, längd {SV(L, 0)} mm.</text>']
    # skivgränser
    for z in zs[1:]:
        o.append(f'<line x1="{X(z):.1f}" x2="{X(z):.1f}" y1="{Y(rmax - wall + 3):.1f}" y2="{Y(-rmax + wall - 3):.1f}" '
                 f'stroke="{GUIDE}" stroke-dasharray="2 4"/>')
    # bästa exponentiella tratt (streckad)
    zz = np.linspace(0, L, 120)
    ex = r0 * ((erm * 1000) / r0) ** (zz / L)
    for sign in (1, -1):
        pts = " ".join(f"{X(z):.1f},{yc - sign * e * s:.1f}" for z, e in zip(zz, ex))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{ACC}" stroke-width="1.6" stroke-dasharray="7 5"/>')
    # väggen, övre och undre halvan
    for sign in (1, -1):
        inner = [(X(z), yc - sign * rr * s) for z, rr in zip(zs, rs)]
        outer = [(X(z), yc - sign * (rr + wall) * s) for z, rr in zip(zs, rs)]
        poly = inner + outer[::-1]
        o.append('<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in poly) +
                 f'" fill="{WALL}" stroke="{INK}" stroke-width="1.4" stroke-linejoin="round"/>')
    # telefonens nederkant
    o.append(f'<rect x="{x0 - 26}" y="{Y(rmax):.1f}" width="26" height="{(Y(r0) - Y(rmax)):.1f}" fill="#e3e8e5" stroke="{INK}"/>')
    o.append(f'<rect x="{x0 - 26}" y="{Y(-r0):.1f}" width="26" height="{(Y(-rmax) - Y(-r0)):.1f}" fill="#e3e8e5" stroke="{INK}"/>')
    o.append(f'<text x="{x0 - 30}" y="{Y(rmax) - 8:.1f}" text-anchor="end" font-size="12" fill="{MUTED}">iPhone 12:s</text>'
             f'<text x="{x0 - 30}" y="{Y(rmax) + 6:.1f}" text-anchor="end" font-size="12" fill="{MUTED}">nederkant</text>')
    # axel
    o.append(f'<line x1="{x0 - 70}" x2="{X(L) + 40:.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{MUTED}" stroke-dasharray="14 4 2 4"/>')
    # diametrar vid varje skivgräns
    for k, (z, rr) in enumerate(zip(zs, rs)):
        if task.S > 14 and k % 2:
            continue
        ty = Y(rr + wall) - 9
        o.append(f'<text x="{X(z):.1f}" y="{ty:.1f}" text-anchor="middle" font-size="11" fill="{INK}" stroke="white" stroke-width="4" paint-order="stroke">Ø{SV(2 * rr)}</text>')
    # port
    o.append(f'<text x="{x0 - 30}" y="{yc + r0 * s + 34:.1f}" text-anchor="end" font-size="12" fill="{INK}">porten Ø{SV(2 * r0, 0)}</text>')
    # längdmått
    yb = Y(-rmax) + 44
    o.append(f'<line x1="{X(0):.1f}" x2="{X(L):.1f}" y1="{yb:.1f}" y2="{yb:.1f}" stroke="{INK}"/>'
             f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="{yb - 6:.1f}" y2="{yb + 6:.1f}" stroke="{INK}"/>'
             f'<line x1="{X(L):.1f}" x2="{X(L):.1f}" y1="{yb - 6:.1f}" y2="{yb + 6:.1f}" stroke="{INK}"/>'
             f'<text x="{(X(0) + X(L)) / 2:.1f}" y="{yb + 20:.1f}" text-anchor="middle" font-size="13" fill="{INK}">längd {SV(L, 0)} mm, {task.S} skivor à {SV(L / task.S)} mm</text>')
    # mynningsmått
    xm = X(L) + 26
    rm = rs[-1]
    o.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{Y(rm):.1f}" y2="{Y(-rm):.1f}" stroke="{INK}"/>'
             f'<line x1="{xm - 6:.1f}" x2="{xm + 6:.1f}" y1="{Y(rm):.1f}" y2="{Y(rm):.1f}" stroke="{INK}"/>'
             f'<line x1="{xm - 6:.1f}" x2="{xm + 6:.1f}" y1="{Y(-rm):.1f}" y2="{Y(-rm):.1f}" stroke="{INK}"/>'
             f'<text x="{xm + 12:.1f}" y="{yc - 4:.1f}" font-size="13" fill="{INK}">mynning</text>'
             f'<text x="{xm + 12:.1f}" y="{yc + 13:.1f}" font-size="13" fill="{INK}">Ø{SV(2 * rm)}</text>')
    # teckenförklaring och prestanda
    ly = H - 70
    o.append(f'<line x1="24" x2="64" y1="{ly}" y2="{ly}" stroke="{ACC}" stroke-width="1.6" stroke-dasharray="7 5"/>'
             f'<text x="72" y="{ly + 4}" font-size="12" fill="{INK}">bästa exponentiella tratt (nivå {elv}, mynning Ø{SV(2 * erm * 1000, 0)}), lärobokslösningen</text>')
    o.append(f'<rect x="24" y="{ly + 14}" width="40" height="10" fill="{WALL}" stroke="{INK}"/>'
             f'<text x="72" y="{ly + 23}" font-size="12" fill="{INK}">tryckt material</text>')
    o.append(f'<text x="24" y="{ly + 44}" font-size="12" fill="{MUTED}">Modellen ger högst +{SV(g[ipk])} dB vid {f[ipk]:.0f} Hz jämfört med telefonen utan tratt. '
             f'Skalenlig ritning, en skiva = en lerkammare.</text>')
    o.append("</svg>")
    path = out / "ritning.svg"
    path.write_text("\n".join(o))
    return path


def draw_profiles(names, s=6.0):
    task = HornTask()
    L = task.model.length * 1000
    zs = np.arange(task.S + 1) * L / task.S
    rowh, W = 46 * s * 0.5 + 52, int(L * s + 260)
    H = int(rowh * len(names) + 70)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="20" y="30" font-size="18" font-weight="700" fill="{INK}">Fyra frön: sågtand i olika grad</text>',
         f'<text x="20" y="50" font-size="12" fill="{MUTED}">Halv profil (radie mot längd), streckad = bästa exponentiella tratt. Frö 1 och 2 har tydlig sågtand, frö 3 och 4 mildare.</text>']
    elv, erm = best_exponential(task)
    zz = np.linspace(0, L, 100)
    ex = task.r_min * 1000 * (erm / task.r_min) ** (zz / L)
    for i, name in enumerate(names):
        best = json.loads((Path("runs") / name / "best_shape.json").read_text())
        rs = np.concatenate([[task.r_min * 1000], best["radii_mm"]])
        top = 70 + i * rowh
        base = top + 46 * s * 0.5 + 12
        k = s * 0.5
        o.append(f'<line x1="60" x2="{60 + L * s:.1f}" y1="{base}" y2="{base}" stroke="{GUIDE}"/>')
        pts = " ".join(f"{60 + z * s:.1f},{base - e * k:.1f}" for z, e in zip(zz, ex))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{ACC}" stroke-dasharray="6 5" stroke-width="1.4"/>')
        pts = " ".join(f"{60 + z * s:.1f},{base - rr * k:.1f}" for z, rr in zip(zs, rs))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>')
        o.append(f'<text x="{60 + L * s + 16:.1f}" y="{base - 22:.1f}" font-size="14" font-weight="700" fill="{INK}">{name.replace("tratt-", "frö ")}</text>'
                 f'<text x="{60 + L * s + 16:.1f}" y="{base - 6:.1f}" font-size="12" fill="{MUTED}">nivå {best["level"]}</text>')
    o.append(f'<text x="60" y="{H - 14}" font-size="11" fill="{MUTED}">0 mm (telefonen)</text>'
             f'<text x="{60 + L * s:.1f}" y="{H - 14}" text-anchor="end" font-size="11" fill="{MUTED}">{L:.0f} mm (mynningen)</text>')
    o.append("</svg>")
    path = Path("runs") / "profiler.svg"
    path.write_text("\n".join(o))
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name")
    ap.add_argument("--profiler", nargs="+")
    a = ap.parse_args()
    if a.name:
        print(draw_section(a.name))
    if a.profiler:
        print(draw_profiles(a.profiler))


if __name__ == "__main__":
    main()
