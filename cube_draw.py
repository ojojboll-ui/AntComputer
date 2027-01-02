"""Ritar mittsnittet av kuberna: startformen och bästa kuben per körning. python3 cube_draw.py"""
import json
import numpy as np
from antcomputer.cube_world import CubeTask

t = CubeTask(); n = t.n; c = 26
start = np.array(t.cone_val(), bool)
items = [("Startformen", start)]
for name in ("kub-s1", "kub-s2", "kub-start-s1", "kub-start-s2"):
    items.append((name, np.array(json.load(open(f"runs/{name}/best_shape.json"))["val"], bool)))
W = len(items) * (n * c + 40) + 40
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 420" font-family="sans-serif" font-size="14">',
     f'<rect width="{W}" height="420" fill="#fff"/>']
for k, (name, v) in enumerate(items):
    x0 = 40 + k * (n * c + 40); cut = v.reshape((n,) * 3)[:, n // 2, :]; ref = start.reshape((n,) * 3)[:, n // 2, :]
    o.append(f'<text x="{x0}" y="28" font-weight="bold">{name}, nivå {t.level_of(v)}</text>')
    o.append(f'<text x="{x0}" y="48" fill="#555">{int((v != start).sum())} voxlar skiljer mot starten</text>')
    for i in range(n):
        for z in range(n):
            col = "#b9784a" if cut[i, z] else "#eaf3fa"
            edge = ' stroke="#d00" stroke-width="2.5"' if cut[i, z] != ref[i, z] else ' stroke="#ccc" stroke-width="0.5"'
            o.append(f'<rect x="{x0 + z * c + 1}" y="{65 + i * c + 1}" width="{c - 2}" height="{c - 2}" fill="{col}"{edge}/>')
    o.append(f'<path d="M{x0 - 14} {65 + (n // 2 + .5) * c - 7} l10 7 l-10 7z" fill="#333"/>')
o.append('<text x="40" y="360">Snitt mitt genom kuben. Brunt = lera, ljust = luft, röd ram = skiljer mot starten, pil = telefonen.</text>')
o.append('<text x="40" y="382" fill="#555">Varje ruta är 1 cm. Ändringar utanför snittet syns inte, men räknas i siffran ovanför.</text></svg>')
open("examples/kub-snitt.svg", "w").write("\n".join(o))
