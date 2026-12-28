#!/usr/bin/env python3
"""Gör myrornas bästa tratt till något som går att skriva ut och jämföra.

Skriver till runs/<namn>/:
  tratt.scad     hela delen i OpenSCAD: tratten, en hylsa som telefonens nederkant skjuts ner i,
                 och en liten kammare som leder ljudet från högtalargallret in i tratten
  tratt.stl      samma del som STL, om OpenSCAD finns installerat (openscad -o tratt.stl tratt.scad)
  frekvens.svg   förstärkningen jämfört med telefonen utan tratt, mot en kon och en exponentiell tratt
  rapport.md     siffrorna, jämförelsen med enkla sökmetoder och måtten

Måtten för iPhone 12 (146,7 × 71,5 × 7,4 mm) är från Apples specifikation. Var högtalargallret
sitter är uppskattat: mät avståndet från telefonens mittlinje till gallrets mitt och gallrets längd
och ange dem med --galler-mitt och --galler-langd innan du beställer.

    python horn_export.py --name tratt-s1
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from antcomputer.horn import conical_profile, exponential_profile
from antcomputer.horn_world import HornTask


def build_val(task, radii):
    cnt = np.clip(np.round((np.asarray(radii) - task.r_min) / task.r_step), 0, task.K).astype(int)
    v = np.zeros((task.S, task.K), bool)
    for i, k in enumerate(cnt):
        v[i, :k] = True
    return v.ravel()


def baselines(task, evals=4000, seed=0):
    rng = np.random.default_rng(seed)
    out = {}
    out["kon (startformen)"] = task.level_of(task.cone_val())
    exp_best = max(task.level_of(build_val(task, exponential_profile(task.S, task.r_min, rm)))
                   for rm in np.arange(0.010, task.r_min + task.K * task.r_step + 1e-9, 0.001))
    out["bästa exponentiella tratt"] = exp_best
    out[f"slumpade former ({evals} st)"] = max(task.level_of(rng.random(task.S * task.K) < 0.5) for _ in range(evals))
    v = task.cone_val(); best = task.level_of(v)
    for _ in range(evals):
        w = v.copy(); i = rng.integers(len(w)); w[i] = ~w[i]
        lw = task.level_of(w)
        if lw >= best:
            v, best = w, lw
    out[f"bergsklättring från konen ({evals} steg)"] = best
    return out


def svg_plot(task, curves, path):
    W, H, L, R, T, B = 760, 440, 60, 20, 40, 50
    f = task.model.freqs
    X = lambda fr: L + (np.log10(fr) - np.log10(f[0])) / (np.log10(f[-1]) - np.log10(f[0])) * (W - L - R)
    lo, hi = -5, 25
    Y = lambda db: T + (hi - np.clip(db, lo, hi)) / (hi - lo) * (H - T - B)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12">',
         f'<rect width="{W}" height="{H}" fill="white"/>']
    for db in range(lo, hi + 1, 5):
        s.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(db):.1f}" y2="{Y(db):.1f}" stroke="#ddd"/>'
                 f'<text x="{L-8}" y="{Y(db)+4:.1f}" text-anchor="end" fill="#555">{db:+d}</text>')
    for fr in [200, 500, 1000, 2000, 5000, 10000]:
        s.append(f'<line x1="{X(fr):.1f}" x2="{X(fr):.1f}" y1="{T}" y2="{H-B}" stroke="#eee"/>'
                 f'<text x="{X(fr):.1f}" y="{H-B+18}" text-anchor="middle" fill="#555">{fr if fr < 1000 else str(fr // 1000) + " k"}</text>')
    s.append(f'<text x="{(L+W-R)/2}" y="{H-8}" text-anchor="middle" fill="#333">frekvens (Hz)</text>')
    s.append(f'<text x="14" y="{T-18}" fill="#333">dB jämfört med telefonen utan tratt</text>')
    colors = ["#2c9364", "#b8862b", "#7a7a7a"]
    for (name, g), c in zip(curves.items(), colors):
        pts = " ".join(f"{X(fr):.1f},{Y(v):.1f}" for fr, v in zip(f, g))
        s.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="{3 if c == colors[0] else 2}"/>')
    for i, (name, c) in enumerate(zip(curves, colors)):
        s.append(f'<rect x="{L+10}" y="{T+22+i*18}" width="14" height="4" fill="{c}"/>'
                 f'<text x="{L+30}" y="{T+28+i*18}" fill="#333">{name}</text>')
    s.append("</svg>")
    Path(path).write_text("\n".join(s))


def scad(task, radii_mm, a):
    L = task.model.length * 1000
    prof = [(task.r_min * 1000, 0.0)] + [(r, (i + 1) / task.S * L) for i, r in enumerate(radii_mm)]
    t = a.vagg
    inner = [(r, z) for r, z in prof]
    outer = [(r + t, z) for r, z in prof]
    poly = inner + outer[::-1]
    pts = ", ".join(f"[{r:.2f}, {z:.2f}]" for r, z in poly)
    pw, pd = 71.5 + 2 * a.spel, 7.4 + 2 * a.spel          # telefonens nederkant med lite spel
    gl, gw = a.galler_langd, 4.0
    return f"""// Myrornas högtalartratt för iPhone 12. Mått i mm.
// Telefonens nederkant skjuts ner i hylsan; ljudet går från gallret genom kammaren ut i tratten.
$fn = 96;
vagg = {t};
hylsa_djup = {a.hylsa};
galler_x = {a.galler_mitt};   // avstånd från telefonens mittlinje till högtalargallrets mitt
kammare_h = 4;

module tratt_form() {{ rotate_extrude() polygon([{pts}]); }}

difference() {{
  union() {{
    // hylsa runt telefonens nederkant (golv på 2 mm under telefonen)
    translate([-{pw/2}-vagg, -{pd/2}-vagg, 0]) cube([{pw}+2*vagg, {pd}+2*vagg, hylsa_djup + 2]);
    // kammare under golvet som samlar ljudet från gallret
    translate([galler_x - {gl/2}-vagg, -{gw/2}-vagg, -kammare_h]) cube([{gl}+2*vagg, {gw}+2*vagg, kammare_h + 0.01]);
    // tratten, pekar nedåt bort från telefonen
    translate([galler_x, 0, -kammare_h]) mirror([0,0,1]) tratt_form();
  }}
  // plats för telefonen
  translate([-{pw/2}, -{pd/2}, 2]) cube([{pw}, {pd}, hylsa_djup + 1]);
  // öppning i golvet mot gallret och kammarens hålrum
  translate([galler_x - {gl/2}, -{gw/2}, -kammare_h + 0.01]) cube([{gl}, {gw}, kammare_h + 2.1]);
  // trattens insida
  translate([galler_x, 0, -kammare_h]) mirror([0,0,1])
    rotate_extrude() polygon([{", ".join(f"[{r:.2f}, {z:.2f}]" for r, z in [(0, -0.1)] + inner + [(0, L + 0.1)])}]);
}}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--galler-mitt", type=float, default=17.0)
    ap.add_argument("--galler-langd", type=float, default=16.0)
    ap.add_argument("--vagg", type=float, default=1.6)
    ap.add_argument("--hylsa", type=float, default=13.0)
    ap.add_argument("--spel", type=float, default=0.4)
    a = ap.parse_args()
    out = Path("runs") / a.name
    best = json.loads((out / "best_shape.json").read_text())
    task = HornTask(**best.get("task", {}))
    v = np.array(best["val"], bool)
    radii_mm = task.radii(v) * 1000

    exp_r, exp_l = None, -99
    for rm in np.arange(0.010, task.r_min + task.K * task.r_step + 1e-9, 0.001):
        bv = build_val(task, exponential_profile(task.S, task.r_min, rm))
        if task.level_of(bv) > exp_l:
            exp_l, exp_r = task.level_of(bv), bv
    curves = {"myrornas tratt": task.model.gain_db(task.radii(v)),
              "exponentiell tratt": task.model.gain_db(task.radii(exp_r)),
              "kon (startformen)": task.model.gain_db(task.radii(task.cone_val()))}
    svg_plot(task, curves, out / "frekvens.svg")
    (out / "tratt.scad").write_text(scad(task, radii_mm, a))
    stl = "nej (installera OpenSCAD och kör: openscad -o tratt.stl tratt.scad)"
    if shutil.which("openscad"):
        r = subprocess.run(["openscad", "-o", str(out / "tratt.stl"), str(out / "tratt.scad")], capture_output=True, text=True)
        stl = "ja" if r.returncode == 0 else "misslyckades: " + r.stderr[-300:]

    base = baselines(task)
    band = task.band_gain(v)
    hmax = a.hylsa + 2 + 4 + task.model.length * 1000
    wmax = max(71.5 / 2 + a.spel + a.vagg, a.galler_mitt + radii_mm.max() + a.vagg) + 71.5 / 2 + a.spel + a.vagg
    L = [f"# Högtalartratt `{a.name}`", "",
         f"**Myrornas tratt: nivå {best['level']}.** Varje nivå kräver 0,25 dB mer förstärkning i varje band, "
         "viktat efter örats känslighet.", "", "| form | nivå |", "|---|---|",
         f"| **myrornas tratt** | **{best['level']}** |"] + [f"| {k} | {v_} |" for k, v_ in base.items()] + [
         "", "Radier från telefonen ut mot mynningen (mm): " + ", ".join(f"{x:.1f}" for x in radii_mm), "",
         "| band (Hz) | förstärkning (dB) |", "|---|---|"] + [
         f"| {m:.0f} | {g:+.1f} |" for m, g in zip(task.band_mid, band)] + [
         "", f"Ungefärliga yttermått: {wmax:.0f} mm brett, {2 * (radii_mm.max() + a.vagg):.0f} mm djupt, {hmax:.0f} mm högt.",
         f"STL skapad: {stl}.", "",
         "Modellen är endimensionell och högtalaren är uppskattad, så verkligheten kommer att skilja sig. "
         "Det är därför det är värt att skriva ut och mäta."]
    (out / "rapport.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
