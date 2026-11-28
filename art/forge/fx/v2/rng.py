"""Espelho exato de `com.oldstories.fx.FxRandom` e `FxNoise` (Java).

Os sorteios da prévia são **os mesmos** do jogo, bit a bit: mesma semente, mesmas partículas nos mesmos
lugares (a menos da diferença de float/double nas medidas, que fica abaixo de 1e-6 bloco).
Se mexer num lado, mexa no outro. `python -m forge.fx.v2 selftest` confere contra o Java com `javac`.
"""
from __future__ import annotations

import math

M = (1 << 64) - 1
GOLDEN = 0x9E3779B97F4A7C15


def u64(x: int) -> int:
    """Um `long` do Java (com sinal) como inteiro sem sinal de 64 bits."""
    return x & M


def mix(z: int) -> int:
    z = (z + GOLDEN) & M
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M
    return z ^ (z >> 31)


def fnv(text: str) -> int:
    """`FxRandom.hash`: FNV-1a 64 sobre as unidades UTF-16 do texto (como `String.charAt`)."""
    h = 0xCBF29CE484222325
    data = text.encode("utf-16-le")
    for i in range(0, len(data), 2):
        h ^= data[i] | (data[i + 1] << 8)
        h = (h * 0x100000001B3) & M
    return h


class FxRandom:
    def __init__(self, seed: int):
        self.state = u64(seed)

    @classmethod
    def of(cls, seed: int, *parts: int) -> "FxRandom":
        h = mix(u64(seed))
        for p in parts:
            h = mix(h ^ u64(p))
        return cls(h)

    def next_long(self) -> int:
        z = mix(self.state)
        self.state = (self.state + GOLDEN) & M
        return z

    def next_double(self) -> float:
        return (self.next_long() >> 11) * 2.0 ** -53

    def range(self, lo: float, hi: float) -> float:
        return lo + (hi - lo) * self.next_double()

    def next_int(self, bound: int) -> int:
        return 0 if bound <= 1 else int(self.next_double() * bound)

    def next_gaussian(self) -> float:
        u = max(1.0e-12, self.next_double())
        v = self.next_double()
        return math.sqrt(-2.0 * math.log(u)) * math.cos(2.0 * math.pi * v)


def _lattice(seed: int, x: int, y: int, z: int) -> float:
    h = mix(u64(seed) ^ mix(u64(x) ^ mix(u64(y) ^ mix(u64(z)))))
    return ((h >> 11) * 2.0 ** -53) * 2 - 1


def _smooth(f):
    return f * f * (3 - 2 * f)


def noise(seed: int, x: float, y: float, z: float) -> float:
    """`FxNoise.sample`: ruído de valor 3D em [-1, 1]."""
    x0, y0, z0 = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = _smooth(x - x0), _smooth(y - y0), _smooth(z - z0)
    c = {(i, j, k): _lattice(seed, x0 + i, y0 + j, z0 + k) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    x00 = c[0, 0, 0] + (c[1, 0, 0] - c[0, 0, 0]) * fx
    x10 = c[0, 1, 0] + (c[1, 1, 0] - c[0, 1, 0]) * fx
    x01 = c[0, 0, 1] + (c[1, 0, 1] - c[0, 0, 1]) * fx
    x11 = c[0, 1, 1] + (c[1, 1, 1] - c[0, 1, 1]) * fx
    y0v = x00 + (x10 - x00) * fy
    y1v = x01 + (x11 - x01) * fy
    return y0v + (y1v - y0v) * fz


def to_signed(x: int) -> int:
    x &= M
    return x - (1 << 64) if x >> 63 else x
