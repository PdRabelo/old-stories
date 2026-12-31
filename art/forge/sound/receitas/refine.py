"""Receita `refine`: a bancada do refino (docs/REFINO.md). Seis atos de uma oficina de verdade, todos com a mesma bigorna.

O golpe é seco e curto, porque são três em um segundo. Quem conta o resultado é o que vem **depois** do metal: subiu = a bigorna canta
limpa e o raio da pedra passa por ela; não pegou = metal abafado e o chiado do pó queimando à toa; desceu = o mesmo, e o rebite cai no chão;
partiu = o aço cede e as duas metades batem na bancada; o Fragmento segurou = pedra virando pó e um bronze antigo que responde."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, take

ANVIL = ["bigorna_0004", "bigorna_0005", "bigorna_0006"]
RING = ["bigorna_0001", "bigorna_0002", "bigorna_0003"]


def _hammer(d, ctx, at=0.0, db=0.0, tail=0.32, ratio=0.86):
    """O martelo na peça em cima da bigorna: corpo grave, metal médio e um nada de canto."""
    d.put(at, m.punch(m.decay(m.vari(take("martelo_0026"), 0.9), 0.16), 4), db, (90, 2600))
    d.put(at, m.decay(m.vari(take(m.pick(ctx, ANVIL)), ratio), tail), db - 3, (350, 7000), 0.1)
    d.put(at, m.decay(take(m.pick(ctx, ["metal_0001", "metal_0002", "metal_0003"])), 0.08), db - 9, (2500, 11000))


@recipe("refine", {"strike": ("impact", 0.7, False), "up": ("impact", 2.4, False), "fail": ("impact", 1.3, False), "drop": ("impact", 1.7, False),
                   "break": ("impact", 2.0, False), "saved": ("impact", 2.4, False), "mend": ("impact", 2.0, False)})
def refine(ctx, kind="strike"):
    """O martelo, e o que a peça responde."""
    d = m.Desk(ctx)
    j = 1 + 0.05 * float(ctx.rng.uniform(-1, 1))                                                 # nenhum golpe cai igual
    if kind == "strike":
        _hammer(d, ctx, ratio=0.80 * j)
        d.put(0.015, m.decay(take("chiado_0004"), 0.22), -17, (2500, 10000))                     # a faísca que voa
        return d.mix(0.35, 0.9, 80, glue=1.4)
    if kind == "up":
        _hammer(d, ctx, 0, -1, 0.5)
        d.put(0.0, m.decay(m.vari(take(m.pick(ctx, RING)), 0.40 * j), 1.6), -4, (400, 7000), 0.3)      # a bigorna canta inteira
        d.put(0.05, m.punch(m.decay(m.clip("trovao_0050", 1.45, 1.0), 0.4), 3), -11, (700, 9000), 0.2)   # o raio preso na pedra sai
        d.put(0.12, m.decay(take("trovao_0024"), 0.8), -9, (45, 500), 0.15)                       # e ronca, longe
        d.put(0.10, m.decay(m.vari(take("triangulo_0006"), 0.5), 1.9), -13, (900, 6000), 0.4)
        return d.mix(1.4, 0.7, 45, glue=1.2)
    if kind in ("fail", "drop"):
        d.put(0, m.punch(m.decay(m.vari(take("martelo_0026"), 0.72 * j), 0.15), 3), 2, (80, 1600))
        d.put(0, m.decay(m.vari(take("bigorna_0007"), 0.62), 0.1), -5, (250, 2200))              # a peça não canta: a mão abafou
        d.put(0.05, m.shape(take("chiado_0026"), [(0, 0.2), (0.12, 1), (0.5, 0.5), (0.95, 0)]), -23, (700, 9000), 0.1)
        if kind == "drop":                                                                       # o rebite salta e corre pela bancada
            d.put(0.42, m.decay(m.vari(take("moeda_0014"), 0.42 * j), 0.5), -11, (500, 7000), 0.15)
            d.put(0.78, m.decay(m.vari(take("moeda_0037"), 0.42 * j), 0.25), -15, (700, 8000), 0.15)
        return d.mix(0.4, 1.0, 60, glue=1.2)
    if kind == "break":
        d.put(0, m.punch(m.decay(m.vari(take("martelo_0026"), 0.6), 0.25), 4), 1, (60, 1800))
        d.put(0, m.punch(m.decay(m.vari(take("espada_0009"), 0.36 * j), 0.5), 5), -1, (250, 7000), 0.15)  # o aço cede: uma espada tocada à metade
        d.put(0.012, m.punch(m.decay(m.vari(take("racha_0021"), 0.4), 0.25), 4), -7, (300, 7000), 0.1)
        d.put(0.03, m.decay(m.vari(take("bigorna_0002"), 0.33), 0.7), -7, (200, 4000), 0.25)
        d.put(0.38, m.decay(m.vari(take("metal_0015"), 0.45 * j), 0.8), -8, (250, 7000), 0.2)          # as metades na bancada
        d.put(0.66, m.decay(m.vari(take("espada_0015"), 0.42), 0.4), -14, (400, 7000), 0.2)
        return d.mix(0.9, 0.9, 45, glue=1.6)
    if kind == "saved":
        _hammer(d, ctx, 0, -3, 0.2, 0.7)
        d.put(0.02, m.punch(m.decay(take(m.pick(ctx, ["pedra_0013", "pedra_0017"])), 0.4), 3), -2, (150, 5000), 0.1)   # o caco vira pó
        d.put(0.10, m.decay(peaked(take("despejo_0010"), 0.1, 0.9), 0.8), -12, (900, 7000), 0.1)
        d.put(0.06, m.decay(m.vari(take("sino_mao_0003"), 0.5), 2.0), -5, (150, 3500), 0.4)       # o bronze responde
        return d.mix(1.6, 0.8, 60, glue=1.2)
    _hammer(d, ctx, 0.0, -1, 0.3)                                                                # mend: as duas viram uma
    _hammer(d, ctx, 0.11, -7, 0.6, 0.9 * j)
    d.put(0.05, m.shape(take("chiado_0006"), [(0, 0.3), (0.15, 1), (0.9, 0)]), -15, (700, 8000), 0.15)   # a têmpera
    d.put(0.0, m.decay(m.vari(take(m.pick(ctx, RING)), 0.42 * j), 1.0), -7, (350, 7000), 0.3)
    return d.mix(0.9, 0.8, 60, glue=1.2)
