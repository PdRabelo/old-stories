"""Aleatoriedade determinística.

Toda decisão aleatória vem de seed(world_seed, id...). Nunca use random global nem hash() do Python:
os dois mudam entre execuções ou versões. Só random() do Mersenne Twister tem saída garantida entre
versões do Python, então os helpers daqui usam apenas ele.
"""

from __future__ import annotations

import hashlib
import random


def seed(*parts: object) -> int:
    text = "\x1f".join(str(p) for p in parts).encode("utf-8")
    return int.from_bytes(hashlib.blake2b(text, digest_size=8).digest(), "little")


def stable_hash(data: bytes, size: int = 8) -> str:
    return hashlib.blake2b(data, digest_size=size).hexdigest()


class Rng:
    def __init__(self, *parts: object):
        self._r = random.Random(seed(*parts))

    def random(self) -> float:
        return self._r.random()

    def chance(self, p: float) -> bool:
        return self._r.random() < p

    def int_between(self, lo: int, hi: int) -> int:
        """Inteiro em [lo, hi], inclusivo."""
        if hi <= lo:
            return lo
        return lo + min(int(self._r.random() * (hi - lo + 1)), hi - lo)

    def pick(self, items):
        return items[self.int_between(0, len(items) - 1)]

    def weighted(self, pairs):
        """pairs = [(item, peso), ...]"""
        total = sum(w for _, w in pairs)
        x = self._r.random() * total
        for item, w in pairs:
            x -= w
            if x < 0:
                return item
        return pairs[-1][0]
