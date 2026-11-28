"""Qual modelo o jogo desenha numa posição quando o blockstate tem uma lista com pesos (WeightedBakedModel).

A mesma conta de art/forge/block/preview.py (`variant_at`): LegacyRandomSource semeado com Mth.getSeed(pos),
primeiro nextLong(), |(int)| % peso total. Copiada aqui porque o olho não importa a forja; o teste
worldgen/tests/test_forja_lacunas.py confere que as duas dão o mesmo resultado.
"""

from __future__ import annotations


def _int(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >= 1 << 31 else v


def _long(v):
    v &= (1 << 64) - 1
    return v - (1 << 64) if v >= 1 << 63 else v


def semente(x, y, z):
    """Mth.getSeed(x, y, z) do jogo (1.21.1)."""
    l = _long(_int(x * 3129871) ^ _long(z * 116129781) ^ y)
    l = _long(l * l * 42317861 + l * 11)
    return l >> 16


def indice(x, y, z, pesos) -> int:
    if len(pesos) <= 1:
        return 0
    total = sum(pesos)
    mask = (1 << 48) - 1
    s = (semente(x, y, z) ^ 0x5DEECE66D) & mask

    def prox(s):
        s = (s * 0x5DEECE66D + 0xB) & mask
        return s, _int(s >> 16)
    s, hi = prox(s)
    s, lo = prox(s)
    w = abs(_int(_long((hi << 32) + lo))) % total
    for i, wi in enumerate(pesos):
        w -= wi
        if w < 0:
            return i
    return 0
