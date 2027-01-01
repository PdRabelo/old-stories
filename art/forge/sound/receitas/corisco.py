"""Receita `corisco`: a pedra do raio (docs/REFINO.md 2). `harvest`: a picareta acerta, a pedra racha de verdade e o raio que estava preso sai num
estalo claro, com um ronco curto e longe. `awake`: na chuva, dois ou três estalos secos de faísca, miúdos: dá para achar a drusa pelo ouvido."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import take

ROCK = ["pedra_0012", "pedra_0013", "pedra_0014"]


@recipe("corisco", {"harvest": ("impact", 1.4, False), "awake": ("impact", 0.7, False)})
def corisco(ctx, kind="harvest"):
    d = m.Desk(ctx)
    j = 1 + 0.06 * float(ctx.rng.uniform(-1, 1))
    if kind == "harvest":
        d.put(0, m.decay(m.vari(take(m.pick(ctx, ["metal_0001", "metal_0002", "metal_0003"])), 0.8 * j), 0.12), -8, (900, 9000))      # o bico da picareta
        d.put(0, m.punch(m.decay(m.vari(take("martelo_0026"), 0.8 * j), 0.14), 3), -4, (90, 1800))
        d.put(0.01, m.punch(m.decay(m.vari(take(m.pick(ctx, ROCK)), 0.72 * j), 0.45), 4), 0, (160, 8000), 0.1)                       # a pedra abre
        d.put(0.05, m.punch(m.decay(m.clip("trovao_0050", 1.45, 1.0), 0.3), 4), -5, (900, 11000), 0.15)                              # o raio sai
        d.put(0.10, m.decay(take("trovao_0024"), 0.7), -10, (50, 500), 0.15)
        d.put(0.16, m.decay(m.vari(take("pedra_0013"), 0.95 * j), 0.5), -13, (400, 7000), 0.15)                                      # as lascas caindo
        return d.mix(0.7, 0.8, 60, glue=1.3)
    pops = m.hits("ferramenta_0061", 0.12)
    at = 0.0
    for i in range(2 + int(ctx.rng.integers(0, 2))):
        pop = pops[int(ctx.rng.integers(len(pops)))]
        d.put(at, m.punch(m.decay(m.vari(m.onset(pop), 0.9 * j), 0.07), 4), -2 - 3 * i, (900, 11000), 0.1)
        d.put(at, m.punch(m.decay(m.onset(m.clip("trovao_0050", 1.45, 0.4)), 0.06), 3), -7 - 3 * i, (700, 8000), 0.1)
        at += float(ctx.rng.uniform(0.06, 0.16))
    return d.mix(0.3, 0.9, 200, glue=1.2)
