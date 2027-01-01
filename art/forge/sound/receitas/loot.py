"""Receita `loot`: a peça boa batendo no chão (docs/REFINO.md 6.1). Primeiro o que é: aço caindo na terra, com o peso de uma arma. Depois o que vale:
um sino de mão que já vinha tocando, baixo, e fica. Na obra-prima o sino é mais grave, dura mais e um prato fino abre por cima."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import take


@recipe("loot", {"excellent": ("impact", 1.9, False), "masterwork": ("impact", 3.2, False)})
def loot(ctx, kind="excellent"):
    d = m.Desk(ctx)
    j = 1 + 0.04 * float(ctx.rng.uniform(-1, 1))
    d.put(0, m.punch(m.decay(m.vari(take("martelo_0026"), 0.75 * j), 0.14), 3), -6, (70, 900))                       # o baque na terra
    d.put(0.005, m.decay(m.vari(take(m.pick(ctx, ["espada_0009", "espada_0015", "metal_0015"])), 0.62 * j), 0.45), -7, (300, 7000), 0.15)
    d.put(0.17, m.decay(m.vari(take("metal_0015"), 0.8 * j), 0.2), -15, (600, 7000), 0.1)                          # quica uma vez
    if kind == "excellent":
        d.put(0.06, m.decay(m.vari(take("sino_mao_0003"), 0.75), 1.5), -7, (250, 5000), 0.4)
        return d.mix(1.2, 0.8, 60, glue=1.1)
    d.put(0.05, m.decay(m.vari(take("sino_mao_0003"), 0.5), 2.8), -4, (120, 4500), 0.5)
    d.put(0.30, m.decay(m.vari(take("sino_mao_0003"), 0.75), 2.3), -9, (250, 5000), 0.5)                            # o segundo sino, uma quinta acima
    d.put(0.05, m.decay(m.vari(take("triangulo_0006"), 0.5), 2.4), -16, (1200, 7000), 0.5)
    return d.mix(1.9, 0.7, 45, glue=1.1)
