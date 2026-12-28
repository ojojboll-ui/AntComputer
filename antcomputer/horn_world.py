"""Högtalartratten som myrvärld.

Kamrarna är tratten: den är delad i skivor längs axeln och varje skiva har några lerkammare.
Ju fler av en skivas kammare som har lera, desto bredare är tratten där (en "termometerkod":
varje kammare lägger till samma steg i radie). Automaterna är frekvensband. Ett band lever och
ger mat när tratten förstärker det bandet minst så mycket som oraklet just nu kräver.

Oraklet höjer kraven gradvis. Nivå 0 betyder att tratten inte får göra något band sämre än
telefonen utan tratt; varje nivå över det kräver ytterligare `step_db` dB, mest i de band där
örat är känsligast (A-vägning). Det finns inget rätt svar, bara bättre och sämre former.

Varje band är kopplat till tre kammare, så att myrorna har någonstans att gå från en död
automat, precis som i SAT-världen. Kopplingarna är slumpade en gång och säger ingenting om
vilken kammare som borde ändras: ljudet beror på hela formen.
"""
from __future__ import annotations

import numpy as np

from .horn import HornModel, a_weight
from .problems import Problem


class HornTask:
    def __init__(self, slices: int = 12, bits: int = 6, r_min: float = 0.004, r_max: float = 0.042,
                 length: float = 0.078, n_bands: int = 24, f_lo: float = 250.0, f_hi: float = 8000.0,
                 step_db: float = 0.25, seed: int = 0,
                 max_angle: float | None = None, angle_cost: float = 0.05, sub: int = 6):
        self.S, self.K = slices, bits
        self.r_min, self.r_step = r_min, (r_max - r_min) / bits
        self.model = HornModel(length=length, sub=sub)
        self.length = length
        self.max_angle, self.angle_cost = max_angle, angle_cost
        f = self.model.freqs
        edges = np.geomspace(f_lo, f_hi, n_bands + 1)
        self.band_of = [np.nonzero((f >= lo) & (f < hi))[0] for lo, hi in zip(edges[:-1], edges[1:])]
        # band utan egen frekvenspunkt tar närmaste punkt
        mids = np.sqrt(edges[:-1] * edges[1:])
        self.band_of = [ix if len(ix) else np.array([int(np.argmin(abs(f - m)))]) for ix, m in zip(self.band_of, mids)]
        self.band_mid = mids
        # örats känslighet som effekt (A-vägningen omräknad från dB), 1 där örat är skarpast
        lin = 10 ** (a_weight(mids) / 10)
        self.weight = np.maximum(lin / lin.max(), 0.05)
        self.step_db = step_db
        self.level = 0
        n_vars = slices * bits
        rng = np.random.default_rng(seed)
        perm = rng.permutation(n_vars) + 1
        reps = int(np.ceil(3 * n_bands / n_vars))
        pool = np.concatenate([perm] + [rng.permutation(n_vars) + 1 for _ in range(reps - 1)])
        self.clauses = [tuple(int(v) for v in pool[3 * b:3 * b + 3]) for b in range(n_bands)]
        self._cache_key, self._cache_gain = None, None

    # --- form
    def radii(self, val: np.ndarray) -> np.ndarray:
        counts = np.asarray(val, bool).reshape(self.S, self.K).sum(axis=1)
        return self.r_min + self.r_step * counts

    def cone_val(self) -> np.ndarray:
        """Startformen: en enkel kon, lika många lerkammare till per skiva."""
        val = np.zeros((self.S, self.K), bool)
        for i in range(self.S):
            val[i, :int(round(self.K * (i + 1) / self.S))] = True
        return val.ravel()

    def angles(self, radii: np.ndarray) -> np.ndarray:
        """Väggens vinkel mot axeln i grader, per skiva (portens radie först)."""
        dr = np.diff(np.concatenate([[self.r_min], radii]))
        return np.degrees(np.arctan(np.abs(dr) / (self.length / self.S)))

    def slope_penalty(self, radii: np.ndarray) -> float:
        """Straff i dB: angle_cost per grad över max_angle, summerat över skivorna."""
        if self.max_angle is None:
            return 0.0
        return self.angle_cost * float(np.maximum(self.angles(radii) - self.max_angle, 0).sum())

    # --- ljud
    def band_gain(self, val: np.ndarray) -> np.ndarray:
        key = np.asarray(val, bool).tobytes()
        if key != self._cache_key:
            r = self.radii(val)
            g = self.model.gain_db(r) - self.slope_penalty(r)
            self._cache_key, self._cache_gain = key, np.array([g[ix].mean() for ix in self.band_of])
        return self._cache_gain

    def requirement(self, level: int | None = None) -> np.ndarray:
        return (self.level if level is None else level) * self.step_db * self.weight

    def satisfied(self, val: np.ndarray) -> np.ndarray:
        return self.band_gain(val) >= self.requirement()

    def level_of(self, val: np.ndarray) -> int:
        """Högsta nivå där alla band klarar kravet (−1 om något band blir sämre än utan tratt)."""
        g = self.band_gain(val)
        if (g < 0).any():
            return -1
        return int(np.floor((g / (self.step_db * self.weight)).min()))

    def problem(self) -> Problem:
        def verify(assignment):
            r = self.radii(np.array(assignment, bool))
            return True, "radier (mm): " + " ".join(f"{x * 1000:.1f}" for x in r)
        return Problem(f"högtalartratt nivå {self.level}", self.S * self.K, self.clauses, verify,
                       meta={"satisfied": self.satisfied, "family": "tratt"})
