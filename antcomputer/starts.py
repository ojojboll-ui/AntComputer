"""Slumpade startformer, så att inte alla kolonier börjar i samma form.

Formerna väljs inte för att de är bra, bara för att de fungerar: inget band får låta sämre än telefonen
ensam (nivå 0 eller mer), annars får kolonin ingen mat alls. Plats 0 är alltid den gamla startformen, som jämförelse.
"""
import numpy as np


def _cube(task, rng):
    """En till tre slumpade gångar från telefonen ut till någon av de fem öppna sidorna."""
    n = task.n
    solid = np.ones((n,) * 3, bool)
    for _ in range(rng.integers(1, 4)):
        p = np.array([n // 2, n // 2, 0])
        axis, sign = [(2, 1), (0, 1), (0, -1), (1, 1), (1, -1)][rng.integers(5)]
        w0, w1 = rng.integers(0, 2), rng.integers(0, 5)      # gångens halvbredd i början och slutet
        total, k = (n - 1 if axis == 2 else n // 2), 0
        while True:
            w = int(round(w0 + (w1 - w0) * min(k / total, 1)))
            a = [slice(max(c - w, 0), c + w + 1) for c in p]
            a[axis] = slice(p[axis], p[axis] + 1)
            solid[tuple(a)] = False
            if p[axis] in (0, n - 1) and k > 0 and p[axis] == (n - 1 if sign > 0 else 0):
                break
            if rng.random() < 0.35:                          # svänger åt sidan
                ax = rng.choice([i for i in range(3) if i != axis])
                p[ax] = np.clip(p[ax] + rng.choice([-1, 1]), 0, n - 1)
            else:
                p[axis] += sign
                k += 1
    return solid.ravel()


def _horn(task, rng):
    """Slumpvandring i lerlager från porten till mynningen, högst ett lager upp eller ner per skiva."""
    up, down = rng.uniform(0.2, 1.0), rng.uniform(0.0, 0.3)
    c, counts = int(rng.integers(0, 3)), []
    for _ in range(task.S):
        u = rng.random()
        c += 1 if u < up else (-1 if u > 1 - down else 0)
        c = int(np.clip(c, 0, task.K))
        counts.append(c)
    val = np.zeros((task.S, task.K), bool)
    for i, c in enumerate(counts):
        val[i, :c] = True
    return val.ravel()


def start_pool(task, n_starts, seed):
    """Lista med (form, nivå). Samma frö ger alltid samma former."""
    make = _cube if hasattr(task, "n") else _horn
    rng = np.random.default_rng([seed, 4242])
    pool = [(task.cone_val(), task.level_of(task.cone_val()))]
    tries = 0
    while len(pool) < n_starts:
        tries += 1
        if tries > 20000:
            raise RuntimeError("hittar inte nog med fungerande startformer")
        v = make(task, rng)
        lv = task.level_of(v)
        if lv >= 0 and all((v != p).any() for p, _ in pool):
            pool.append((v, lv))
    return pool
