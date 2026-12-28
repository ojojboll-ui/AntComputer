"""Akustisk modell av en kub fylld med luft och lera (voxlar), som drivs av en mobilhögtalare.

Varje luftvoxel är en nod i ett akustiskt nät: en fjäder mot jord (luftens kompressibilitet, jωV/ρc²)
och en massa mellan grannvoxlar (luftens tröghet, jωρΔ/A) med en liten friktionsförlust. Luftvoxlar
på kubens yta, utom på telefonsidan, strålar ut som små kolvar i en vägg. Telefonen sitter mitt på
sidan z = 0 och matar den voxeln med samma tryckkälla som trattmodellen (`horn.Driver`).

Förstärkningen räknas som utstrålad effekt jämfört med samma telefon utan kub, precis som för
trattarna, så siffrorna går att jämföra. Det är en grov modell: voxlar på 1 cm klarar inte
våglängder under ca 6 cm, så resultat över 4–5 kHz är osäkra, och strålningen är summan av alla
öppna ytor (ingen riktverkan).
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

from .horn import C, RHO, Driver, radiation_impedance


class CubeModel:
    def __init__(self, n: int = 10, size: float = 0.10, freqs: np.ndarray | None = None, driver: Driver | None = None):
        self.n, self.dx = n, size / n
        self.freqs = np.geomspace(250, 8000, 24) if freqs is None else np.asarray(freqs, float)
        self.driver = driver or Driver()
        d = self.driver
        f = self.freqs
        self.w = 2 * np.pi * f
        S0 = np.pi * d.port_radius ** 2
        x = d.q * (f / d.f0 - d.f0 / f) * d.r_norm
        self.zs = RHO * C / S0 * (d.r_norm + 1j * x)
        zr0 = radiation_impedance(d.port_radius, self.w / C)
        self.w_bare = 0.5 * zr0.real * np.abs(1 / (self.zs + zr0)) ** 2
        a_eq = self.dx / np.sqrt(np.pi)                     # kolv med samma yta som en voxelsida
        self.zrad = radiation_impedance(a_eq, self.w / C)   # per öppen voxelsida
        self.port = (n // 2, n // 2, 0)

    def air_network(self, solid: np.ndarray):
        """Luftvoxlar som är sammanhängande med porten: (index-karta, lista av voxlar)."""
        n = self.n
        solid = np.asarray(solid, bool).reshape(n, n, n).copy()
        solid[self.port] = False
        idx = -np.ones((n, n, n), int)
        stack, order = [self.port], [self.port]
        idx[self.port] = 0
        while stack:
            x, y, z = stack.pop()
            for dx_, dy_, dz_ in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                p = (x + dx_, y + dy_, z + dz_)
                if min(p) < 0 or max(p) >= n or solid[p] or idx[p] >= 0:
                    continue
                idx[p] = len(order)
                order.append(p)
                stack.append(p)
        return idx, order

    def open_faces(self, order) -> np.ndarray:
        """Antal öppna voxelsidor per nod: på kubens yta, men inte på telefonsidan z = 0."""
        n = self.n
        cnt = np.zeros(len(order))
        for i, (x, y, z) in enumerate(order):
            cnt[i] = (x == 0) + (x == n - 1) + (y == 0) + (y == n - 1) + (z == n - 1)
        return cnt

    def gain_db(self, solid: np.ndarray) -> np.ndarray:
        """Förstärkning i dB per frekvens jämfört med telefonen utan kub (−99 om ljudet inte kommer ut)."""
        idx, order = self.air_network(solid)
        N = len(order)
        faces = self.open_faces(order)
        if faces.sum() == 0:
            return np.full(len(self.freqs), -99.0)
        n, dx = self.n, self.dx
        A = dx * dx
        arr = np.array(order)
        ii, jj = [], []
        for ax in range(3):
            sh = np.zeros(3, int); sh[ax] = 1
            nb = arr + sh
            ok = nb[:, ax] < n
            nbi = np.where(ok, idx[tuple(np.minimum(nb, n - 1).T)], -1)
            sel = ok & (nbi >= 0)
            ii += list(np.nonzero(sel)[0]); jj += list(nbi[sel])
        ii, jj = np.array(ii, int), np.array(jj, int)
        L = RHO * dx / A
        Rloss = 0.02 * RHO * C / A
        Cv = dx ** 3 / (RHO * C * C)
        out = np.empty(len(self.freqs))
        for k, w in enumerate(self.w):
            yb = 1 / (1j * w * L + Rloss)
            diag = 1j * w * Cv + faces / self.zrad[k]
            diag = diag + yb * (np.bincount(ii, minlength=N) + np.bincount(jj, minlength=N))
            diag[0] = diag[0] + 1 / self.zs[k]
            M = sp.coo_matrix((np.concatenate([diag, -np.full(len(ii), yb), -np.full(len(ii), yb)]),
                               (np.concatenate([np.arange(N), ii, jj]), np.concatenate([np.arange(N), jj, ii]))),
                              shape=(N, N)).tocsc()
            rhs = np.zeros(N, complex); rhs[0] = 1 / self.zs[k]
            p = spl.spsolve(M, rhs)
            out[k] = 0.5 * np.sum(np.abs(p) ** 2 * faces * (1 / self.zrad[k]).real)
        return 10 * np.log10(np.maximum(out, 1e-30) / self.w_bare)
