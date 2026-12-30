"""Kuben som uppgift för myrorna: 10×10×10 lerkammare (1 = lera, 0 = luft), samma orakel som trattarna."""
import numpy as np

from .cube import CubeModel
from .horn import a_weight
from .horn_world import HornTask
from .problems import Problem


class CubeTask(HornTask):
    def __init__(self, n: int = 10, size: float = 0.10, n_bands: int = 24, f_lo: float = 250.0, f_hi: float = 5000.0,
                 step_db: float = 0.25, seed: int = 0):
        self.n, self.size = n, size
        edges = np.geomspace(f_lo, f_hi, n_bands + 1)
        self.band_mid = np.sqrt(edges[:-1] * edges[1:])
        self.cube = CubeModel(n=n, size=size, freqs=self.band_mid)
        lin = 10 ** (a_weight(self.band_mid) / 10)
        self.weight = np.maximum(lin / lin.max(), 0.05)
        self.step_db, self.level = step_db, 0
        n_vars = n ** 3
        rng = np.random.default_rng(seed)
        pool = np.concatenate([rng.permutation(n_vars) + 1 for _ in range(int(np.ceil(3 * n_bands / n_vars)))])
        self.clauses = [tuple(int(v) for v in pool[3 * b:3 * b + 3]) for b in range(n_bands)]
        self.S = self.K = n_vars         # bara för problemets storlek
        self._cache_key, self._cache_gain = None, None
        self.max_angle = None

    def cone_val(self) -> np.ndarray:
        """Startform: massiv kub med en stegad, kvadratisk tratt från telefonen ut genom motsatt sida.

        Halvbredden per lager (0 = bara mittvoxeln) hittades med en enkel sökning över trattformer
        och ger nivå 24. Ett rakt hål gav bara nivå 0 och myrorna kom aldrig loss från den."""
        n = self.n
        hw = [0, 0, 1, 2, 2, 2, 2, 3, 3, 3] + [3] * max(n - 10, 0)
        solid = np.ones((n,) * 3, bool)
        c = n // 2
        for z in range(n):
            solid[c - hw[z]:c + hw[z] + 1, c - hw[z]:c + hw[z] + 1, z] = False
        return solid.ravel()

    def band_gain(self, val: np.ndarray) -> np.ndarray:
        key = np.asarray(val, bool).tobytes()
        if key != self._cache_key:
            self._cache_key, self._cache_gain = key, self.cube.gain_db(val)
        return self._cache_gain

    def problem(self) -> Problem:
        def verify(assignment):
            return True, f"{int(np.sum(assignment))} av {self.n ** 3} voxlar är lera"
        return Problem(f"högtalarkub nivå {self.level}", self.n ** 3, self.clauses, verify,
                       meta={"satisfied": self.satisfied, "family": "kub"})
