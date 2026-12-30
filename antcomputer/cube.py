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

    def pistons(self, order):
        """Sammanhängande öppna ytor på samma kubsida strålar som en gemensam kolv.

        Returnerar en lista (noder i nätet, antal voxelsidor). Utan detta räknas en bred mynning som
        många små, oberoende kolvar, vilket underskattar bred strålning kraftigt vid låga frekvenser.
        """
        from scipy import ndimage
        n = self.n
        faces = {"x0": [], "x1": [], "y0": [], "y1": [], "z1": []}
        for i, (x, y, z) in enumerate(order):
            if x == 0: faces["x0"].append((i, y, z))
            if x == n - 1: faces["x1"].append((i, y, z))
            if y == 0: faces["y0"].append((i, x, z))
            if y == n - 1: faces["y1"].append((i, x, z))
            if z == n - 1: faces["z1"].append((i, x, y))
        out = []
        for lst in faces.values():
            if not lst:
                continue
            mask = np.zeros((n, n), int)
            for i, u, v in lst:
                mask[u, v] = i + 1
            lab, k = ndimage.label(mask > 0)
            for c in range(1, k + 1):
                nodes = mask[lab == c] - 1
                out.append((nodes, len(nodes)))
        return out

    def gain_db(self, solid: np.ndarray) -> np.ndarray:
        """Förstärkning i dB per frekvens jämfört med telefonen utan kub (−99 om ljudet inte kommer ut)."""
        idx, order = self.air_network(solid)
        N0 = len(order)
        pis = self.pistons(order)
        N = N0 + len(pis)
        if not pis:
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
            diag = np.concatenate([np.full(N0, 1j * w * Cv), np.zeros(len(pis), complex)])
            diag = diag + yb * (np.bincount(ii, minlength=N) + np.bincount(jj, minlength=N))
            yc = 1e3 * abs(yb)                      # kolven har ett jämnt tryck: nästan kortslutning
            zr = [radiation_impedance(np.sqrt(cnt * A / np.pi), np.array([w / C]))[0] for _, cnt in pis]
            for q, (nodes, cnt) in enumerate(pis):
                diag[N0 + q] += 1 / zr[q] + yc * len(nodes)
                diag[nodes] += yc
            diag[0] = diag[0] + 1 / self.zs[k]
            pr = np.concatenate([nodes for nodes, _ in pis]); pc = np.concatenate([np.full(len(nodes), N0 + q) for q, (nodes, _) in enumerate(pis)])
            M = sp.coo_matrix((np.concatenate([diag, -np.full(len(ii), yb), -np.full(len(ii), yb), -np.full(len(pr), yc), -np.full(len(pr), yc)]),
                               (np.concatenate([np.arange(N), ii, jj, pr, pc]), np.concatenate([np.arange(N), jj, ii, pc, pr]))),
                              shape=(N, N)).tocsc()
            rhs = np.zeros(N, complex); rhs[0] = 1 / self.zs[k]
            p = spl.spsolve(M, rhs)
            out[k] = 0.5 * sum(abs(p[N0 + q]) ** 2 * (1 / zr[q]).real for q in range(len(pis)))
        return 10 * np.log10(np.maximum(out, 1e-30) / self.w_bare)
