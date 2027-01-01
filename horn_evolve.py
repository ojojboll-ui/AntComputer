#!/usr/bin/env python3
"""Evolution av myrkolonier som formar en högtalartratt till en iPhone 12.

Samma drottningsevolution som evolve.py, med de inställningar som fungerade bäst i
minnesexperimentet: Baldwin-inlärning, 4 minnesceller och Cauchy-mutationer. Varje koloni börjar
med en enkel kon. När alla frekvensband har klarat oraklets krav en stund höjs kravet en nivå,
och kolonin fortsätter forma samma tratt. Fitness = högsta nivå × 100 000 + mat.

    python horn_evolve.py --name tratt --seed 1
    python horn_evolve.py --name tratt --seed 1 --resume
"""
import argparse
import json
import os
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from antcomputer.horn_world import HornTask
from antcomputer.starts import start_pool


def make_task(step_db, tkw):
    tkw = dict(tkw)
    if tkw.pop("kub", False):
        from antcomputer.cube_world import CubeTask   # kräver scipy, så importeras först här
        return CubeTask(step_db=step_db, **tkw)
    return HornTask(step_db=step_db, **tkw)
from antcomputer.world import Colony, Params, genome_shape, prior_genome
from evolve import reproduce


def live(args):
    queen, lifetime, colony_seed, hold, step_db, tkw, start = args
    task = make_task(step_db, tkw)
    params = Params(learning=True)
    rng = np.random.default_rng(colony_seed)
    col = Colony(task.problem(), params, rng, queen=queen)
    g = col.g
    start = task.cone_val() if start is None else start
    col.clay[1:1 + 2 * g.n_vars:2] = np.where(start, params.flip_margin + 1, 0)
    col.clay[2:2 + 2 * g.n_vars:2] = np.where(start, 0, params.flip_margin + 1)
    col.val = col._values(start)
    food, held = 0.0, 0
    best_level, best_val = task.level_of(col.val), col.val.copy()
    for t in range(1, lifetime + 1):
        s = col.step()
        food += s["delivered"]
        held = held + 1 if s["all_sat"] else 0
        if held >= hold:
            task.level += 1          # oraklet höjer kravet; formen ligger kvar
            food += params.jackpot
            col.store += params.jackpot
            held = 0
        lv = task.level_of(col.val)
        if lv > best_level:
            best_level, best_val = lv, col.val.copy()
        if col.population == 0:
            break
    learned = col.G[col.alive].mean(axis=0) if col.population else queen
    return dict(fitness=max(best_level, 0) * 100_000 + food, level=best_level, oracle_level=task.level,
                food=food, best_val=best_val.tolist(), learned=learned)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--queens", type=int, default=24)
    ap.add_argument("--generations", type=int, default=30)
    ap.add_argument("--lifetime", type=int, default=8000)
    ap.add_argument("--hold", type=int, default=20)
    ap.add_argument("--step-db", type=float, default=0.25)
    ap.add_argument("--slices", type=int, default=12)
    ap.add_argument("--bits", type=int, default=6)
    ap.add_argument("--length", type=float, default=78.0, help="mm")
    ap.add_argument("--r-max", type=float, default=42.0, help="mm")
    ap.add_argument("--max-angle", type=float, default=None, help="grader mot axeln; över detta straffas")
    ap.add_argument("--sub", type=int, default=6)
    ap.add_argument("--kub", action="store_true", help="fri 3D-kub i stället för tratt")
    ap.add_argument("--kub-n", type=int, default=10, help="voxlar per sida (1 cm var)")
    ap.add_argument("--starter", type=int, default=0, help="så många olika startformer (0 = alla börjar likadant)")
    ap.add_argument("--mem", type=int, default=4)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()

    out = Path("runs") / a.name
    out.mkdir(parents=True, exist_ok=True)
    shape = genome_shape(a.mem)
    base = prior_genome(a.mem)
    rng = np.random.default_rng(a.seed)
    queens = base[None] + rng.normal(0, 0.3, (a.queens,) + shape)
    log, best = [], dict(level=-99)
    start = 0
    if a.resume and (out / "state.json").exists():
        st = json.loads((out / "state.json").read_text())
        log, best = st["log"], st["best"]
        queens = np.load(out / "queens.npy")
        start = log[-1]["gen"] + 1
        rng = np.random.default_rng([a.seed, start])
        print(f"fortsätter från generation {start}", flush=True)
    tkw = dict(slices=a.slices, bits=a.bits, length=a.length / 1000, r_max=a.r_max / 1000,
               max_angle=a.max_angle, sub=a.sub)
    if a.kub:
        tkw = dict(kub=True, n=a.kub_n, size=a.kub_n / 100)
    task = make_task(a.step_db, tkw)
    pool_s = start_pool(task, a.starter, a.seed) if a.starter else None
    top = [lv for _, lv in pool_s] if pool_s else []
    if pool_s and log:
        top = list(log[-1]["best_per_start"])
    t0 = time.time() - (log[-1]["seconds"] if log else 0)
    with Pool(a.workers) as pool:
        for gen in range(start, a.generations):
            # startformerna roterar, så att de bästa drottningarna måste klara nya former varje generation
            sid = [(i + gen) % len(pool_s) for i in range(len(queens))] if pool_s else None
            jobs = [(q, a.lifetime, a.seed * 10**6 + gen * 1000 + i, a.hold, a.step_db, tkw, pool_s[sid[i]][0] if sid else None)
                    for i, q in enumerate(queens)]
            res = pool.map(live, jobs)
            fit = [r["fitness"] for r in res]
            if sid:
                # Rangordna inom varje startform: en drottning ska inte vinna på att ha fått en bra start.
                gain = [r["level"] - pool_s[k][1] for r, k in zip(res, sid)]
                rank = [sum(sid[j] == sid[i] and fit[j] > fit[i] for j in range(len(fit))) for i in range(len(fit))]
                fit = [-1e9 * rk + 1e5 * g + r["food"] for rk, g, r in zip(rank, gain, res)]
                for k, r in zip(sid, res):
                    top[k] = max(top[k], r["level"])
            b = int(np.argmax(fit))
            for qi, r in enumerate(res):
                if r["level"] > best["level"]:
                    v = np.array(r["best_val"], bool)
                    best = dict(level=r["level"], gen=gen, val=r["best_val"],
                                radii_mm=([] if a.kub else [round(x * 1000, 2) for x in task.radii(v)]),
                                band_gain_db=[round(x, 2) for x in task.band_gain(v)], task=tkw,
                                start=sid[qi] if sid else None)
            row = dict(gen=gen, best_level=max(r["level"] for r in res),
                       median_level=float(np.median([r["level"] for r in res])),
                       best_fitness=round(fit[b], 1), median_food=round(float(np.median([r["food"] for r in res])), 1),
                       record_level=best["level"], seconds=round(time.time() - t0))
            if sid:
                row.update(start_levels=[lv for _, lv in pool_s], best_per_start=list(top), median_gain=float(np.median(gain)))
            log.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
            np.save(out / f"best_queen_gen{gen:03d}.npy", queens[b])
            queens, _, _ = reproduce(queens, fit, rng, 4, 0.2, 0.15, 0.5, "cauchy", 0.0, 0, base)
            np.save(out / "queens.npy", queens)
            (out / "state.json").write_text(json.dumps(dict(log=log, best=best), ensure_ascii=False))
            (out / "best_shape.json").write_text(json.dumps(best, ensure_ascii=False, indent=1))

    L = [f"# Högtalartratt `{a.name}`", "",
         f"{a.queens} drottningar × {a.generations} generationer, liv {a.lifetime} tick, Baldwin, {a.mem} minnesceller, "
         f"Cauchy-mutationer, frö {a.seed}.", "",
         f"**Bästa form:** nivå {best['level']} (generation {best.get('gen')}).", "",
         "Radier från telefonen ut mot mynningen (mm): " + ", ".join(str(x) for x in best.get("radii_mm", [])), "",
         "| gen | bästa nivå | median nivå | rekord |", "|---|---|---|---|"]
    L += [f"| {r['gen']} | {r['best_level']} | {r['median_level']} | {r['record_level']} |" for r in log]
    (out / "evolution.md").write_text("\n".join(L) + "\n")
    print(f"Klart: {out}/evolution.md")


if __name__ == "__main__":
    main()
