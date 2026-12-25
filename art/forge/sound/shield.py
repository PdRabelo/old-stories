"""Receita `shield`: o ramo do Escudo do Guerreiro. Madeira com aro de ferro. Lições das armas (README): eventos curtos em
instantes diferentes, ataque preservado, metal = ruído em ressonância, nenhum tom que desliza, nada de seno puro. O corpo do
som são gravações do jogo, postas pelo efeito."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _grains, _Mix, _rip, _steel, _thud, _tick
from .recipes import recipe

PLANK = (270, 610, 1120, 1750)
RIM = (1240, 2010, 2960, 4150)


def _plank(ctx, m, at, peak, decay=0.07):
    """A tábua: ruído em ressonâncias curtas e largas."""
    for f, a in zip(PLANK, (1.0, 0.85, 0.6, 0.35)):
        m.add(at, _steel(ctx, (f,), decay, 5), peak * a)


def _breath(ctx, seconds, lo, hi, rise=0.03):
    """Ar quente saindo de uma vez: ruído rosa largo, que enche depressa e fica passando, com o grão solto."""
    g, t, on = _g(ctx, seconds)
    env = np.minimum(t / rise, 1) ** 0.7 * np.exp(-t * 4.4 / seconds) * on
    return dsp.highpass(dsp.lowpass(g.noise("pink"), hi, order=2), lo) * env * np.clip(g.wander(19, 0.35, 1.3), 0, None)


@recipe("shield", {"bash": ("impact", 0.5, False), "cut": ("impact", 0.6, False), "bump": ("impact", 0.35, False),
                   "scrape": ("impact", 0.45, False), "press": ("impact", 1.3, False), "ember": ("impact", 0.4, False),
                   "flash": ("impact", 1.0, False)}, weight=1.0)
def shield(ctx, kind="bash", weight=1.0):
    """`bash`: a chapa na cara. `cut`: o tinido seco do golpe cortado. `bump`: o mob entra no escudo do Avanço. `scrape`: o
    aro raspando no passo. `press`: o corpo esmagado na pedra. `ember`: a carga do Revide (`weight` maior = mais grave).
    `flash`: o sopro de forja."""
    m = _Mix(ctx)
    if kind == "bash":
        m.add(0, _tick(ctx, 7000, 3), 1.0)
        m.add(0.001, _thud(ctx, 330, 0.12), 0.85)
        _plank(ctx, m, 0.001, 0.75)
        m.add(0.003, _steel(ctx, RIM, 0.12, 13), 0.5)
        m.add(0.012, _grains(ctx, 11, 0.07, 700, 2800, (0.001, 0.006), (2, 6)), 0.5)
        m.add(0.045, _tick(ctx, 3800, 4), 0.35)                       # o escudo volta na mão
        m.add(0.046, _thud(ctx, 300, 0.07), 0.35)
    elif kind == "cut":
        m.add(0, _tick(ctx, 9500, 1.5), 1.0)
        m.add(0.001, _steel(ctx, (1720, 2640, 3890, 5230), 0.34, 26), 0.75)
        m.add(0.001, _steel(ctx, (880, 1290), 0.12, 12), 0.5)
        m.add(0.014, _grains(ctx, 10, 0.07, 1900, 4600, (0.001, 0.004), (4, 9)), 0.4)
        m.add(0.055, _steel(ctx, (2640, 3890), 0.2, 24), 0.2)
    elif kind == "bump":
        m.add(0, _tick(ctx, 5500, 3), 0.9)
        m.add(0.001, _thud(ctx, 300, 0.1), 0.9)
        _plank(ctx, m, 0.001, 0.6, 0.05)
        m.add(0.01, _grains(ctx, 6, 0.05, 600, 2000, (0.002, 0.006), (2, 5)), 0.4)
    elif kind == "scrape":
        g, t, on = _g(ctx, 0.36)
        env = np.minimum(t / 0.05, 1) * np.clip(1 - t / 0.36, 0, 1) ** 1.2 * on
        x = sum(dsp.bandpass(g.noise("white"), f, 7) * a for f, a in ((980, 1.0), (1630, 0.8), (2750, 0.35)))
        m.add(0, x * env * np.clip(g.wander(42, -0.5, 1.3), 0, None), 0.7)
        m.add(0.01, _grains(ctx, 10, 0.26, 500, 2100, (0.002, 0.007), (3, 7), 1.0), 0.6)
        m.add(0, _thud(ctx, 240, 0.14), 0.4)
    elif kind == "press":                              # o "tum" surdo, a pedra que parte logo depois, a poeira caindo
        m.add(0, _tick(ctx, 4200, 5), 0.95)
        m.add(0.001, _thud(ctx, 125, 0.42), 1.0)
        m.add(0.001, _thud(ctx, 330, 0.13), 0.7)
        _plank(ctx, m, 0.002, 0.45)
        m.add(0.004, _steel(ctx, RIM[:3], 0.1, 10), 0.25)
        m.add(0.03, _tick(ctx, 5200, 3), 0.6)
        m.add(0.032, _grains(ctx, 24, 0.17, 380, 2600, (0.003, 0.011), (2, 6)), 0.75)
        m.add(0.24, _grains(ctx, 22, 0.75, 500, 2700, (0.002, 0.008), (3, 8), 1.3), 0.24)
    elif kind == "ember":                              # metal quente que estala: seco, sem sino, e um chio curto da brasa
        k = 1 / weight
        m.add(0, _tick(ctx, 6500 * k, 2.2 * weight), 1.0)
        m.add(0.001, _steel(ctx, tuple(f * k for f in (1480, 2230, 3310)), 0.08 * weight, 11), 0.75)
        m.add(0.001, _thud(ctx, 520 * k, 0.05 * weight), 0.6)
        m.add(0.03, _tick(ctx, 4800 * k, 2.0), 0.35)
        m.add(0.031, _steel(ctx, (1850 * k,), 0.05, 9), 0.3)
        m.add(0.012, _breath(ctx, 0.26, 700 * k, 3400 * k, 0.02), 0.16)
    else:
        m.add(0, _tick(ctx, 4200, 6), 0.8)
        m.add(0, _thud(ctx, 210, 0.3), 0.85)
        m.add(0.004, _breath(ctx, 0.8, 140, 2600, 0.035), 1.0)
        m.add(0.05, _breath(ctx, 0.6, 90, 700, 0.06), 0.6)
        m.add(0.004, _rip(ctx, 1700, 1500, 0.14, 0.9, 0.7), 0.3)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9500), "open", 0.1 if kind in ("press", "flash") else 0.05, ctx.seed),
                        45 if kind in ("press", "flash") else 80, order=2)
