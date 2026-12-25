"""Receita `blood`: o ramo do Sacrifício do Guerreiro (Golpe de Sangue, Lâmina Faminta, Último Suspiro). É sombra com peso, não
sangue molhado nem magia: pano grosso e couro rasgando fundo, terra que parte, e um sorvo de ar que engole. O coração são duas
batidas de couro. Tudo é ruído e grão filtrado: nenhum seno, nenhuma nota que desliza, nada parecido com voz.
As lições das armas valem (README, "Lições de ouvido"): ataque preservado, eventos curtos em instantes diferentes."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _grains, _Mix, _steel, _thud, _tick
from .cleave import _strain
from .recipes import recipe


def _beat(ctx, m, at, level, cut=120, decay=0.13, hide=0.5):
    """Uma batida: pele grossa esticada levando um soco. O estalo do couro vem junto, curto; nada fica soando."""
    m.add(at, _thud(ctx, cut, decay), level)
    m.add(at, _thud(ctx, cut * 2.6, decay * 0.45), level * 0.55)
    m.add(at, _tick(ctx, 1900, 5), level * hide)
    m.add(at + 0.006, _grains(ctx, 5, 0.03, 420, 1300, (0.002, 0.006), (2, 5)), level * hide * 0.6)


def _scrape(ctx, seconds):
    """A mão passando pelo fio: aço em ruído que ressoa, em trancos cada vez mais juntos, e a ponta que solta."""
    g, t, on = _g(ctx, seconds)
    u = np.clip(t / seconds, 0, 1)
    env = np.minimum(t / 0.02, 1) * (0.35 + 0.65 * u) * np.clip((1 - u) / 0.06, 0, 1) * on
    teeth = np.clip(g.wander(75, -0.5, 1.3), 0, None)
    white = g.noise("white")
    x = sum(dsp.bandpass(white, f, 11) * a for f, a in ((1720, 1.0), (2790, 0.8), (4150, 0.55), (5900, 0.3)))
    return x * env * (0.18 + teeth)


def _tear(ctx, seconds, lo=520, hi=1500, rough=0.95):
    """O rasgo fundo: a mesma fibra ouvida em três alturas, em trancos desencontrados. Grave no corpo, claro só na fibra."""
    g, t, on = _g(ctx, seconds * 1.3)
    out = np.zeros(g.n)
    for f, a, r in ((lo * 0.45, 1.0, 38), (lo, 0.8, 62), (hi, 0.5, 105), (hi * 2.1, 0.22, 140)):
        env = np.minimum(t / 0.003, 1) * np.clip(1 - t / seconds, 0, 1) ** 1.2 * on
        x = dsp.bandpass(g.noise("white"), f, 1.1) * env * (1 - rough + rough * np.clip(g.wander(r, -0.7, 1.5), 0, None))
        out += a * x / (np.std(x) + 1e-9)
    return out


def _swallow(ctx, seconds, lo=170, hi=950, cut=0.86):
    """O sorvo: ar que cresce, se fecha e para de uma vez. Larga demais para ter nota."""
    g, t, on = _g(ctx, seconds * 1.15)
    u = np.clip(t / seconds, 0, 1)
    env = np.where(u < cut, (u / cut) ** 2.6, np.clip((1 - u) / (1 - cut), 0, 1) ** 2) * on
    pink = g.noise("pink")
    x = dsp.bandpass(pink, lo + (hi - lo) * u ** 1.5, 0.7) + 0.5 * dsp.bandpass(pink, 2.4 * (lo + (hi - lo) * u), 0.8)
    return x * env * (0.55 + 0.45 * np.clip(g.wander(26, -0.4, 1.4), 0, None))


@recipe("blood", {"brace": ("impact", 0.32, False), "gush": ("impact", 0.36, False), "scrape": ("impact", 0.45, False),
                  "gulp": ("impact", 0.26, False), "beat": ("impact", 0.3, False), "heart": ("impact", 0.45, False), "enter": ("impact", 0.55, False),
                  "deny": ("impact", 0.45, False), "toll": ("impact", 0.42, False)})
def blood(ctx, kind="heart"):
    """V3, curtos e contidos. `brace`: o fio desce o braço. `gush`: o rasgo escuro do golpe. `scrape`: a mão no fio. `gulp`: o fio
    de sombra chega à arma. `beat`: uma batida só, da cura. `heart`: as duas. `enter`: ele prende o ar. `deny`: a morte bate no
    peito e para. `toll`: a conta."""
    m = _Mix(ctx)
    cut_hi = 9500
    if kind == "brace":
        m.add(0, _strain(ctx, 0.16), 0.7)
        m.add(0.0, _swallow(ctx, 0.2, 160, 700), 0.55)
        m.add(0.19, _thud(ctx, 230, 0.06), 0.45)
        cut_hi = 6000
    elif kind == "gush":
        m.add(0, _tick(ctx, 4600, 4), 0.7)
        m.add(0.001, _thud(ctx, 170, 0.15), 1.0)
        m.add(0.002, _tear(ctx, 0.17), 0.7)
        m.add(0.03, _grains(ctx, 7, 0.08, 350, 1700, (0.002, 0.008), (2, 5)), 0.25)
        cut_hi = 7000
    elif kind == "scrape":
        m.add(0, _tick(ctx, 6000, 2), 0.45)
        m.add(0.01, _scrape(ctx, 0.3), 0.8)
        m.add(0.12, _swallow(ctx, 0.2, 180, 760, 0.8), 0.45)
        m.add(0.31, _thud(ctx, 240, 0.06), 0.35)
        cut_hi = 7500
    elif kind == "gulp":
        m.add(0.0, _swallow(ctx, 0.13, 220, 900, 0.84), 1.0)
        m.add(0.12, _thud(ctx, 210, 0.07), 0.7)
        m.add(0.121, _tick(ctx, 2200, 4), 0.3)
        cut_hi = 5000
    elif kind == "beat":
        _beat(ctx, m, 0, 1.0, 110, 0.12, 0.35)
        cut_hi = 3200
    elif kind == "heart":
        _beat(ctx, m, 0, 1.0, 105, 0.12)
        _beat(ctx, m, 0.2, 0.66, 135, 0.09)
        cut_hi = 3600
    elif kind == "enter":
        m.add(0, _strain(ctx, 0.09), 0.45)
        m.add(0.01, _swallow(ctx, 0.3, 140, 620, 0.9), 0.7)
        _beat(ctx, m, 0.27, 0.8, 110, 0.14, 0.6)
        cut_hi = 4600
    elif kind == "deny":                                        # um soco surdo que para seco, e o eco dele no couro
        m.add(0, _tick(ctx, 4600, 4), 1.0)
        m.add(0.001, _thud(ctx, 135, 0.2), 1.0)
        m.add(0.002, _steel(ctx, (310, 540, 890), 0.07, 6), 0.3)
        m.add(0.004, _tear(ctx, 0.13, 330, 950), 0.5)
        _beat(ctx, m, 0.17, 0.4, 120, 0.1)
        cut_hi = 6500
    else:                                                       # algo se solta do peito
        m.add(0, _tick(ctx, 2600, 5), 0.5)
        m.add(0.001, _thud(ctx, 135, 0.16), 1.0)
        m.add(0.02, _tear(ctx, 0.12, 380, 1100), 0.4)
        m.add(0.08, _swallow(ctx, 0.22, 200, 700, 0.6), 0.4)
        cut_hi = 5000
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, cut_hi), "open", 0.04, ctx.seed), 45, order=2)
