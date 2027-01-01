"""Kör med: python -m pytest tests  (eller python tests/test_core.py)"""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from antcomputer.baselines import walksat  # noqa: E402
from antcomputer.oracle import Factoring, GrowingSAT, Progressive  # noqa: E402
from antcomputer.problems import factoring, planted_3sat  # noqa: E402
from antcomputer.world import Colony, Params  # noqa: E402


def test_factoring_circuit_is_exact():
    """CNF:en är uppfylld exakt när p*q == N och p, q > 1."""
    for N in (15, 21, 35):
        P = factoring(N)
        cb, a, b, bits = P.meta["builder"], P.meta["p_vars"], P.meta["q_vars"], P.meta["bits"]
        for p in range(1 << bits):
            for q in range(1 << bits):
                inp = {v: bool((p >> i) & 1) for i, v in enumerate(a)}
                inp.update({v: bool((q >> i) & 1) for i, v in enumerate(b)})
                asg = cb.evaluate(inp)
                assert P.is_model(asg) == (p * q == N and p > 1 and q > 1)
                assert P.verify(asg)[0] == (p * q == N and p > 1 and q > 1)


def test_growing_sat_stays_satisfiable():
    o = GrowingSAT(seed=3)
    for _ in range(4):
        p = o.problem
        assert walksat(p, max_flips=100_000) is not None
        a = p.meta["planted"]
        assert p.is_model(a)
        o.advance(a)


def test_colony_runs_and_conserves_shapes():
    p = planted_3sat(8, 4.0, random.Random(0))
    c = Colony(p, Params(pop_init=50, pop_cap=100), np.random.default_rng(0))
    for _ in range(300):
        s = c.step()
    assert 0 <= s["pop"] <= 100
    c.set_problem(planted_3sat(12, 4.0, random.Random(1)))
    for _ in range(50):
        c.step()
    assert len(c.val) == 12


def test_progressive_reveals_everything_and_verifies():
    for order in Progressive.ORDERS:
        o = Progressive(Factoring(), order=order)
        P = o.full
        cb, a, b = P.meta["builder"], P.meta["p_vars"], P.meta["q_vars"]
        inp = {v: bool((3 >> i) & 1) for i, v in enumerate(a)}
        inp.update({v: bool((5 >> i) & 1) for i, v in enumerate(b)})
        sol = cb.evaluate(inp)
        sizes = [len(o.problem.clauses)]
        while not o.complete():
            assert P.is_model(sol)  # en riktig lösning uppfyller alltid varje synligt steg
            o.reveal([False] * P.n_vars)
            sizes.append(len(o.problem.clauses))
        assert sizes == sorted(sizes) and sizes[-1] == len(P.clauses)
        assert o.problem.verify(sol)[0]
        o.advance(sol)
        assert o.full.meta["N"] == 21 and not o.complete()


def test_memory_brain_runs_and_old_genomes_still_work():
    import numpy as np
    from antcomputer.problems import planted_3sat
    from antcomputer.world import Colony, Params, genome_shape, prior_genome
    rng = np.random.default_rng(0)
    import random
    p = planted_3sat(8, 4.0, random.Random(0))
    col = Colony(p, Params(mem=3), rng)
    assert col.G.shape[1:] == genome_shape(3)
    for _ in range(50):
        col.step()
    assert np.abs(col.mem[col.alive]).max() > 0          # minnet används
    old = prior_genome()[None].repeat(20, axis=0)         # arvsmassa utan minne
    col2 = Colony(p, Params(mem=3), rng, founders=old)    # formen styr, inte parametern
    assert col2.M == 0
    col2.step()


def test_memes_spread_memory_between_sisters():
    import random
    import numpy as np
    from antcomputer.problems import planted_3sat
    from antcomputer.world import Colony, Params, genome_shape, prior_genome
    p = planted_3sat(8, 4.0, random.Random(0))
    q = prior_genome(4)
    col = Colony(p, Params(memes=True, meme_rate=1.0), np.random.default_rng(0), queen=q)
    for _ in range(200):
        col.step()
    assert col.population > 0
    assert np.all(np.abs(col.mem[col.alive]) <= 1)


def test_horn_world_runs_and_levels_make_sense():
    import numpy as np
    from antcomputer.horn_world import HornTask
    from antcomputer.horn import exponential_profile
    from antcomputer.world import Colony, Params
    t = HornTask()
    cone = t.cone_val()
    assert t.level_of(cone) >= 0                       # konen gör inget band sämre än utan tratt
    tube = np.zeros(t.S * t.K, bool)                   # ett smalt rör har kraftiga resonanser
    assert t.level_of(tube) < t.level_of(cone)
    col = Colony(t.problem(), Params(learning=True), np.random.default_rng(0))
    for _ in range(200):
        s = col.step()
    assert s["m"] == len(t.clauses) and col.population > 0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)


def test_cube_model_matches_horn_model_for_a_straight_pipe():
    import numpy as np
    from antcomputer.cube import CubeModel
    from antcomputer.horn import HornModel
    m = CubeModel()
    solid = np.ones((10, 10, 10), bool)
    solid[5, 5, :] = False
    g = m.gain_db(solid)
    gh = HornModel(length=0.10, freqs=m.freqs, sub=3).gain_db(np.full(10, 0.01 / np.sqrt(np.pi)))
    ok = m.freqs < 4500
    assert np.abs(g[ok] - gh[ok]).max() < 4.0
    assert (m.gain_db(np.ones((10, 10, 10), bool)) < -50).all()       # helt igenmurad kub släpper inte ut något


def test_metal_signals_never_see_the_future():
    import numpy as np
    from antcomputer.metal_world import LAG, SPLIT, MetalTask, make_series, signals
    _, lp = make_series("guld", "riktig", 0)
    changed = lp.copy()
    changed[300:] += np.linspace(1, 5, len(lp) - 300)[:, None]
    assert (signals(lp)[1][:300] == signals(changed)[1][:300]).all()
    for metal in ("guld", "koppar"):
        train, facit = MetalTask(metal), MetalTask(metal, part="facit")
        assert max(train.months) < SPLIT <= min(facit.months) and LAG == 2
        assert train.level_of(np.zeros(train.n_vars, bool)) == 0      # tom regel = gissa alltid samma


def test_day_signals_never_see_the_future():
    import numpy as np
    from antcomputer.day_world import SPLIT, DayTask, make_series, signals
    for market in ("olja", "gas"):
        days, lp = make_series(market, "riktig", 0)
        changed = lp.copy()
        changed[3000:] += np.linspace(1, 5, len(lp) - 3000)[:, None]
        assert (signals(days, lp)[1][:3000] == signals(days, changed)[1][:3000]).all()
        train, facit = DayTask(market), DayTask(market, part="facit")
        assert max(train.months) < SPLIT <= min(facit.months)


def test_start_shapes_differ_work_and_are_repeatable():
    from antcomputer.horn_world import HornTask
    from antcomputer.starts import start_pool
    task = HornTask(slices=24, bits=20, length=0.15, r_max=0.075, max_angle=30.0, sub=3)
    a, b = start_pool(task, 6, 1), start_pool(task, 6, 1)
    assert all((x == y).all() for (x, _), (y, _) in zip(a, b))
    assert (a[0][0] == task.cone_val()).all() and len({v.tobytes() for v, _ in a}) == 6
    assert all(lv == task.level_of(v) >= 0 for v, lv in a)
