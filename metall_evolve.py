#!/usr/bin/env python3
"""Myrkolonier som lär sig gissa om guld, koppar, olja eller gas går upp eller ner. Läser aldrig facit.

    python metall_evolve.py --metall guld --slag riktig --seed 1
"""
import argparse
import json
import os
import time
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from antcomputer.day_world import DayTask
from antcomputer.metal_world import KINDS, MetalTask
from antcomputer.world import Colony, Params, genome_shape, prior_genome
from evolve import reproduce

HOLD = 20


@lru_cache(maxsize=1)
def make_task(metal, kind, seed):
    return (DayTask if metal in ("olja", "gas") else MetalTask)(metal, kind, seed)


def live(args):
    queen, lifetime, colony_seed, metal, kind, seed = args
    task = make_task(metal, kind, seed)
    # Ingen regel får alla månader rätt, så maten räknas från strax under "gissa alltid samma".
    p = Params(learning=True, sat_floor=task.food_base - 0.05, sat_power=1.0, food_full=25.0)
    col = Colony(task.problem(), p, np.random.default_rng(colony_seed), queen=queen)
    food, held, oracle = 0.0, 0, 0
    best, best_val = task.level_of(col.val), col.val.copy()
    for _ in range(lifetime):
        food += col.step()["delivered"]
        lv = task.level_of(col.val)
        held = held + 1 if lv > oracle else 0
        if held >= HOLD:              # oraklet höjer kravet: samma träffsäkerhet ger mindre mat
            oracle, held = oracle + 1, 0
            p.sat_floor += 0.005
            food += p.jackpot
            col.store += p.jackpot
        if lv > best:
            best, best_val = lv, col.val.copy()
        if col.population == 0:
            break
    return dict(fitness=max(best, 0) * 100_000 + food, level=best, val=best_val.astype(int).tolist(), alive=col.population)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--metall", choices=("guld", "koppar", "olja", "gas"), required=True)
    ap.add_argument("--slag", choices=KINDS, required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--queens", type=int, default=12)
    ap.add_argument("--generations", type=int, default=12)
    ap.add_argument("--lifetime", type=int, default=1500)
    ap.add_argument("--mem", type=int, default=4)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    a = ap.parse_args()
    out = Path("runs") / f"metall-{a.metall}-{a.slag}-s{a.seed}"
    out.mkdir(parents=True, exist_ok=True)
    task = make_task(a.metall, a.slag, a.seed)
    base = prior_genome(a.mem)
    rng = np.random.default_rng(a.seed)
    queens = base[None] + rng.normal(0, 0.3, (a.queens,) + genome_shape(a.mem))
    best, log, t0 = dict(level=-99), [], time.time()
    with Pool(a.workers) as pool:
        for gen in range(a.generations):
            res = pool.map(live, [(q, a.lifetime, a.seed * 10**6 + gen * 1000 + i, a.metall, a.slag, a.seed)
                                  for i, q in enumerate(queens)], chunksize=1)
            for r in res:
                if r["level"] > best["level"]:
                    best = dict(level=r["level"], gen=gen, val=r["val"])
            log.append(dict(gen=gen, best=max(r["level"] for r in res), median=float(np.median([r["level"] for r in res])),
                            alive=sum(r["alive"] > 0 for r in res), record=best["level"], seconds=round(time.time() - t0)))
            print(json.dumps(log[-1]), flush=True)
            queens, _, _ = reproduce(queens, [r["fitness"] for r in res], rng, 2, 0.2, 0.15, 0.5, "cauchy", 0.0, 0, base)
    (out / "state.json").write_text(json.dumps(dict(
        metall=a.metall, slag=a.slag, seed=a.seed, manader=len(task.up), bas=task.base,
        traffsakerhet=task.accuracy(best["val"]), best=best, log=log), ensure_ascii=False))


if __name__ == "__main__":
    main()
