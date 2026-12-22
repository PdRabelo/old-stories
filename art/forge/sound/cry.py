"""Receita `cry`: o Brado do Guerreiro. Sem voz (decisão de 2026-12-22): a arma chama e o ar responde. As batidas seguem
as lições das armas (ataque preservado, metal em ruído ressoando, nenhum tom que desliza); o corpo vem de gravações do jogo
postas pelo efeito."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _grains, _Mix, _modal, _steel, _thud, _tick
from .recipes import recipe

PLANK = (240, 520, 910, 1480, 2350)


def _burst(ctx, seconds, cut, rise=0.012):
    """Ar empurrado de uma vez: larga, enche em poucos ms e apaga devagar, com o grão solto (não é um tom)."""
    g, t, on = _g(ctx, seconds)
    env = np.minimum(t / rise, 1) * np.exp(-t * 4.2 / seconds) * on
    return dsp.lowpass(g.noise("pink"), cut, order=2) * env * np.clip(g.wander(24, 0.45, 1.2), 0, None)


@recipe("cry", {"shield": ("impact", 0.4, False), "chest": ("impact", 0.32, False), "blade": ("impact", 0.42, False),
                "ground": ("impact", 0.55, False), "blast": ("impact", 1.5, False), "weight": ("impact", 1.8, False)})
def cry(ctx, kind="blast"):
    """`shield`: o aço na madeira do escudo. `chest`: o punho no couro do peito. `blade`: lâmina com lâmina.
    `ground`: a arma no chão. `weight`: o grave do brado. `blast`: o estouro de ar e as duas voltas dele ao longe."""
    m = _Mix(ctx)
    if kind == "shield":
        m.add(0, _tick(ctx, 8000, 7), 1.0)
        m.add(0.001, _modal(ctx, PLANK, 0.17, 0.4, 0.8), 0.7)
        m.add(0.001, _thud(ctx, 240, 0.17), 0.7)
        m.add(0.002, _steel(ctx, (1870, 2630, 3480), 0.16, 12), 0.6)
        m.add(0.012, _grains(ctx, 12, 0.06, 900, 3200, (0.001, 0.005), (3, 8)), 0.85)
    elif kind == "chest":
        m.add(0, _tick(ctx, 6500, 8), 1.0)
        m.add(0.001, _thud(ctx, 210, 0.17), 0.72)
        m.add(0.006, _grains(ctx, 13, 0.07, 700, 2400, (0.002, 0.007), (2, 5)), 0.95)
        m.add(0.022, _steel(ctx, (2300, 3650), 0.06, 10), 0.28)
    elif kind == "blade":
        m.add(0, _tick(ctx, 9000, 1.6), 1.0)
        m.add(0.001, _thud(ctx, 260, 0.14), 0.8)
        m.add(0.001, _steel(ctx, (1240, 2150, 3080, 4260, 5600), 0.32, 16), 0.6)
        m.add(0.018, _grains(ctx, 9, 0.09, 2000, 4800, (0.001, 0.004), (4, 9)), 0.3)
    elif kind == "ground":
        m.add(0, _tick(ctx, 6500, 9), 1.0)
        m.add(0.001, _thud(ctx, 170, 0.24), 0.75)
        m.add(0.004, _grains(ctx, 16, 0.12, 600, 3200, (0.003, 0.011), (2, 6)), 1.0)
        m.add(0.12, _grains(ctx, 9, 0.25, 600, 2600, (0.002, 0.007), (3, 8)), 0.2)
    elif kind == "weight":                              # o peso do brado: chega um nada depois do estalo e rola para longe
        m.add(0.004, _thud(ctx, 95, 0.75), 1.0)
        m.add(0.002, _thud(ctx, 160, 0.3), 0.7)
        m.add(0.0, _tick(ctx, 2600, 8), 0.45)
        m.add(0.3, _thud(ctx, 85, 0.7), 0.4)
        m.add(0.62, _thud(ctx, 75, 0.7), 0.18)
    else:
        m.add(0, _tick(ctx, 5500, 10), 1.0)
        m.add(0, _thud(ctx, 170, 0.4), 1.0)
        m.add(0.002, _burst(ctx, 0.6, 2600), 0.9)
        for at, cut, level in ((0.27, 1600, 0.26), (0.52, 1000, 0.12)):       # o campo devolve, cada vez mais surdo
            m.add(at, _burst(ctx, 0.45, cut, 0.03), level)
            m.add(at, _thud(ctx, 220, 0.25), level * 0.8)
    wet = 0.16 if kind in ("blast", "weight") else 0.06
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9500), "open", wet, ctx.seed), 30 if kind == "weight" else 45, order=2)
