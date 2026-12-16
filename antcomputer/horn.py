"""Akustisk modell av en tratt (horn) framför en mobilhögtalare.

Tratten är rotationssymmetrisk och beskrivs av en radie per skiva längs axeln. Ljudet räknas med
den klassiska transmissionsledningsmodellen (lösningen av Websters trattekvation): tratten delas
i korta cylindrar, var och en med sin 2x2-överföringsmatris, och mynningen strålar ut som en
kolv i en vägg. Det är en endimensionell modell. Den gäller bra så länge tratten är smalare än
ungefär en halv våglängd (upp till några kHz för en 9 cm bred mynning) och fångar det viktigaste:
hur tratten anpassar den lilla högtalarens tryck till luften utanför.

Högtalaren modelleras grovt som en tryckkälla med en egen impedans (massa, fjäder och dämpning)
med resonans nära 900 Hz, typiskt för små mobilhögtalare. Siffrorna är uppskattningar, inte
uppmätta värden för en iPhone 12. Resultatet anges därför som förstärkning i dB jämfört med samma
telefon utan tratt, vilket är mindre känsligt för exakt vilken högtalare det är.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

RHO = 1.2      # luftens densitet, kg/m³


def _trapz(y, x, axis=-1):
    """Trapetsregeln, utan att bero på numpy-versionen (trapz i numpy 1, trapezoid i numpy 2)."""
    dx = np.diff(x)
    return (0.5 * (np.take(y, range(1, y.shape[axis]), axis=axis) + np.take(y, range(0, y.shape[axis] - 1), axis=axis)) * dx).sum(axis=axis)
C = 343.0      # ljudhastighet, m/s


def _bessel(n: int, x: np.ndarray) -> np.ndarray:
    """J_n(x) via Bessels integral (räcker gott för de x som behövs här)."""
    tau = np.linspace(0, np.pi, 257)
    vals = np.cos(n * tau[None, :] - x[:, None] * np.sin(tau[None, :]))
    return _trapz(vals, tau, axis=1) / np.pi


def _struve1(x: np.ndarray) -> np.ndarray:
    """Struve H1 med Aarts och Janssens approximation (fel under 0,5 %)."""
    x = np.maximum(x, 1e-9)
    return (2 / np.pi - _bessel(0, x) + (16 / np.pi - 5) * np.sin(x) / x
            + (12 - 36 / np.pi) * (1 - np.cos(x)) / x ** 2)


def radiation_impedance(radius: float, k: np.ndarray) -> np.ndarray:
    """Akustisk strålningsimpedans för en kolv med given radie i en oändlig vägg."""
    S = np.pi * radius ** 2
    x = 2 * k * radius
    x = np.maximum(x, 1e-9)
    R = 1 - 2 * _bessel(1, x) / x
    X = 2 * _struve1(x) / x
    return RHO * C / S * (R + 1j * X)


@dataclass
class Driver:
    """Mobilhögtalaren som tryckkälla med inre impedans, i enheter av ρc/S vid porten."""
    port_radius: float = 0.004     # m, motsvarar ungefär gallrets öppna area
    f0: float = 900.0              # Hz, resonans
    q: float = 1.5
    r_norm: float = 3.0            # inre dämpning relativt ρc/S


@dataclass
class HornModel:
    length: float = 0.080                  # m, trattens längd
    freqs: np.ndarray = field(default_factory=lambda: np.geomspace(200, 10000, 60))
    driver: Driver = field(default_factory=Driver)
    sub: int = 6                           # cylindrar per skiva (jämnare kontur)

    def __post_init__(self):
        f = self.freqs
        self.w = 2 * np.pi * f
        self.k0 = self.w / C
        d = self.driver
        S0 = np.pi * d.port_radius ** 2
        zc0 = RHO * C / S0
        x = d.q * (f / d.f0 - d.f0 / f) * d.r_norm
        self.zs = zc0 * (d.r_norm + 1j * x)
        self.w_bare = self._power(np.array([]), d.port_radius)   # samma telefon utan tratt

    def _power(self, radii: np.ndarray, mouth: float) -> np.ndarray:
        """Utstrålad effekt per frekvens för en tratt med radierna `radii` (m) efter porten."""
        d = self.driver
        prof = np.concatenate([[d.port_radius], radii]) if len(radii) else np.array([d.port_radius])
        F = len(self.freqs)
        A = np.ones(F, complex); B = np.zeros(F, complex); Cm = np.zeros(F, complex); D = np.ones(F, complex)
        if len(radii):
            n = len(prof) - 1
            seg = self.length / (n * self.sub)
            for i in range(n):
                for j in range(self.sub):
                    t = (j + 0.5) / self.sub
                    r = prof[i] + (prof[i + 1] - prof[i]) * t
                    S = np.pi * r * r
                    alpha = 3e-5 * np.sqrt(self.freqs) / r          # förluster mot väggen
                    k = self.k0 - 1j * alpha
                    zc = RHO * C / S
                    ck, sk = np.cos(k * seg), np.sin(k * seg)
                    a, b, c, dd = ck, 1j * zc * sk, 1j * sk / zc, ck
                    A, B, Cm, D = A * a + B * c, A * b + B * dd, Cm * a + D * c, Cm * b + D * dd
        zr = radiation_impedance(mouth, self.k0)
        zin = (A * zr + B) / (Cm * zr + D)
        u_in = 1.0 / (self.zs + zin)              # tryckkällan har amplitud 1
        u_m = u_in / (Cm * zr + D)
        return 0.5 * zr.real * np.abs(u_m) ** 2

    def gain_db(self, radii_m: np.ndarray) -> np.ndarray:
        """Förstärkning i dB jämfört med telefonen utan tratt, per frekvens."""
        w = self._power(np.asarray(radii_m, float), float(radii_m[-1]))
        return 10 * np.log10(w / self.w_bare)


def a_weight(f: np.ndarray) -> np.ndarray:
    """A-vägning i dB: hur känsligt örat är vid olika frekvenser (0 dB vid 1 kHz)."""
    f2 = f * f
    ra = (12194 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    return 20 * np.log10(ra) + 2.0


def exponential_profile(slices: int, r0: float, r_mouth: float) -> np.ndarray:
    """Klassisk exponentiell tratt från porten till mynningen (facit att jämföra med)."""
    x = np.arange(1, slices + 1) / slices
    return r0 * (r_mouth / r0) ** x


def conical_profile(slices: int, r0: float, r_mouth: float) -> np.ndarray:
    x = np.arange(1, slices + 1) / slices
    return r0 + (r_mouth - r0) * x
