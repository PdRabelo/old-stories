"""Receita `stone`: a terra do Mago (Lança de Pedra e Esmagar). Pedra é contato seco, corpo curto de ruído grave e lascas, nunca
nota nem tom deslizando (README, "Lições de ouvido"). O peso vem de camadas em instantes diferentes; o ataque fica solto
(`gain_db` negativo em quem usa) e as gravações de pedra do jogo entram por baixo, postas pelo efeito."""
from __future__ import annotations

import numpy as np

from .arms import _g, _grains, _Mix, _steel, _thud, _tick
from .cleave import _snap
from . import dsp
from .leap import _wind
from .recipes import recipe


def _grind(ctx, seconds, lo=260, hi=1500):
    """Pedra arrastando em pedra: grão áspero em trancos, com a faixa parada."""
    g, t, on = _g(ctx, seconds)
    dentes = np.clip(g.wander(60, -0.7, 1.4), 0, None) ** 1.5
    x = dsp.bandpass(g.noise("white"), lo, 1.0) + 0.7 * dsp.bandpass(g.noise("white"), hi, 1.1)
    return x * dentes * on * np.clip(t / 0.01, 0, 1) * np.clip((seconds - t) / 0.03, 0, 1)


def _rubble(ctx, m, at, span, count, level):
    """Pedras soltas caindo: baques e estalos esparsos, cada um do seu tamanho, sem ritmo."""
    for _k in range(count):
        q, v = at + span * ctx.rng.random() ** 1.2, level * ctx.rng.uniform(0.35, 1.0)
        m.add(q, _thud(ctx, ctx.rng.uniform(320, 620), 0.045), v)
        m.add(q + 0.002, _grains(ctx, 5, 0.03, 700, 2600, (0.002, 0.006), (3, 8)), v * 0.9)


@recipe("stone", {"fit": ("impact", 0.35, False), "lock": ("impact", 0.6, False), "throw": ("impact", 0.6, False),
                  "stick": ("impact", 0.95, False), "pierce": ("impact", 0.55, False), "crumble": ("impact", 0.8, False),
                  "close": ("impact", 0.5, False), "slam": ("impact", 1.3, False)})
def stone(ctx, kind="stick"):
    """`fit`: uma pedra encaixa na outra. `lock`: o toc da lança cheia. `throw`: o arremesso, ar pesado. `stick`: crava e lasca.
    `pierce`: atravessa. `crumble`: esfarela. `close`: dois blocos se fecham. `slam`: o corpo pregado no chão."""
    m = _Mix(ctx)
    if kind == "fit":
        m.add(0, _grind(ctx, 0.05), 0.3)
        m.add(0.03, _tick(ctx, 4600, 3), 0.9)
        m.add(0.031, _steel(ctx, (560, 980, 1700), 0.055, 7), 0.55)
        m.add(0.031, _thud(ctx, 430, 0.06), 0.8)
        m.add(0.036, _grains(ctx, 8, 0.07, 700, 2600, (0.002, 0.006), (3, 7)), 0.4)
    elif kind == "lock":
        m.add(0, _tick(ctx, 5600, 4), 1.0)
        m.add(0.001, _steel(ctx, (430, 760, 1320), 0.075, 7), 0.75)
        m.add(0.001, _thud(ctx, 300, 0.1), 0.95)
        m.add(0.05, _grains(ctx, 14, 0.3, 800, 3000, (0.001, 0.005), (3, 8), 1.2), 0.2)
    elif kind == "throw":
        m.add(0, _grind(ctx, 0.07, 240, 1100), 0.5)
        m.add(0.01, _thud(ctx, 190, 0.2), 0.9)
        m.add(0.0, _wind(ctx, 0.55, 0.07, 300, 1050, 1.0, 0.13), 0.75)
        m.add(0.02, _grains(ctx, 14, 0.14, 500, 2300, (0.002, 0.007), (2, 6)), 0.45)
    elif kind == "stick":
        m.add(0, _tick(ctx, 6200, 5), 1.0)
        m.add(0.001, _thud(ctx, 270, 0.17), 0.95)
        _snap(ctx, m, 0.008, 0.9, 1.6)
        m.add(0.012, _steel(ctx, (520, 910, 1560), 0.07, 6), 0.4)
        m.add(0.02, _grains(ctx, 26, 0.17, 600, 3200, (0.002, 0.009), (3, 8)), 0.7)
        _snap(ctx, m, 0.075, 0.45, 1.1)
        _rubble(ctx, m, 0.25, 0.5, 5, 0.2)
    elif kind == "pierce":
        m.add(0, _tick(ctx, 5600, 4), 0.95)
        _snap(ctx, m, 0.002, 0.85, 1.3)
        m.add(0.004, _thud(ctx, 260, 0.11), 0.85)
        m.add(0.02, _grains(ctx, 18, 0.16, 500, 2600, (0.002, 0.008), (2, 6)), 0.55)
    elif kind == "crumble":
        m.add(0, _thud(ctx, 420, 0.06), 0.5)
        m.add(0.0, _grains(ctx, 46, 0.5, 450, 2400, (0.002, 0.01), (2, 6), 1.1), 0.7)
        _rubble(ctx, m, 0.02, 0.55, 8, 0.55)
    elif kind == "close":
        m.add(0, _tick(ctx, 5200, 5), 1.0)
        m.add(0.0, _thud(ctx, 330, 0.13), 0.95)
        _snap(ctx, m, 0.014, 0.9, 1.8)
        m.add(0.02, _grind(ctx, 0.24, 220, 900), 0.7)
        m.add(0.02, _grains(ctx, 20, 0.2, 400, 2000, (0.003, 0.01), (2, 6)), 0.5)
    else:
        m.add(0, _tick(ctx, 5600, 7), 1.0)
        m.add(0.001, _thud(ctx, 230, 0.26), 0.95)
        m.add(0.004, _thud(ctx, 110, 0.5), 1.0)
        _snap(ctx, m, 0.012, 0.95, 2.0)
        m.add(0.02, _grains(ctx, 40, 0.24, 300, 2100, (0.004, 0.014), (2, 6)), 0.85)
        _snap(ctx, m, 0.08, 0.6, 1.6)
        _snap(ctx, m, 0.17, 0.4, 1.3)
        _rubble(ctx, m, 0.3, 0.75, 9, 0.3)
    wet = {"slam": 0.08, "stick": 0.05}.get(kind, 0.03)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9000), "open", wet, ctx.seed), 34 if kind == "slam" else 60, order=2)
