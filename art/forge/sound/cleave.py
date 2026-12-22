"""Receita `cleave`: o Golpe Esmagador do Guerreiro. Mesmas lições das armas (README, "Lições de ouvido"): eventos curtos
em instantes diferentes, grão em vez de nota, nada de tom deslizando, ataque preservado. É a camada de cima: o corpo do
som são gravações do jogo (o bloco pisado quebrando), postas pelo efeito."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _Mix, _g, _grains, _rip, _steel, _thud, _tick, _wet
from .recipes import recipe


def _strain(ctx, seconds):
    """Couro esticando: estalinhos cada vez mais juntos, sem nota."""
    g, t, _ = _g(ctx, seconds + 0.05)
    out = np.zeros(g.n)
    at = 0.0
    while at < seconds:
        s, ts, on = _g(g, 0.03)
        f = g.rng.uniform(420, 1300)
        x = dsp.bandpass(s.noise("white"), f, g.rng.uniform(3, 7)) * np.exp(-ts / g.rng.uniform(0.002, 0.005)) * on
        g.place(out, at, x / (np.abs(x).max() + 1e-9), g.rng.uniform(0.3, 1.0) * (0.4 + 0.6 * at / seconds))
        at += g.rng.uniform(0.012, 0.05) * (1.3 - 0.8 * at / seconds)
    return out


def _snap(ctx, m, at, level, weight=1.0):
    """Uma pedra que parte: contato seco, corpo curto, lascas."""
    m.add(at, _tick(ctx, 5200, 3), 0.85 * level)
    m.add(at + 0.001, _thud(ctx, 380, 0.07 * weight), 0.8 * level)
    m.add(at + 0.004, _grains(ctx, int(12 * weight), 0.07 * weight, 380, 2400, (0.002, 0.009), (2, 6)), 0.8 * level)


@recipe("cleave", {"ready": ("impact", 0.55, False), "line": ("impact", 0.5, False), "rift": ("impact", 1.1, False),
                   "ring": ("impact", 0.95, False), "rip": ("impact", 0.45, False)})
def cleave(ctx, kind="rift"):
    """`ready`: couro e metal retesando. `line`: o risco seco da espada no chão. `rift`: a pedra partindo em sequência,
    para longe. `ring`: o baque largo e os torrões caindo. `rip`: o machado arrancado."""
    m = _Mix(ctx)
    if kind == "ready":
        m.add(0, _strain(ctx, 0.4), 0.7)
        m.add(0.1, _steel(ctx, (1450, 2300, 3500), 0.12, 10), 0.1)
        m.add(0.26, _steel(ctx, (2100, 3300, 4700), 0.16, 12), 0.2)
    elif kind == "line":
        m.add(0, _tick(ctx, 7000, 3), 1.0)
        m.add(0.001, _thud(ctx, 420, 0.08), 0.7)
        m.add(0.002, _steel(ctx, (1870, 2630, 3480, 4720), 0.09, 12), 0.3)
        m.add(0.008, _grains(ctx, 26, 0.16, 700, 3600, (0.001, 0.005), (3, 8), 1.2), 0.75)
        m.add(0.12, _grains(ctx, 9, 0.25, 900, 3200, (0.002, 0.006), (3, 8), 1.2), 0.2)
    elif kind == "rift":
        at, level = 0.0, 1.0
        for i in range(6):                              # um estalo por trecho, no passo da rachadura (5 ticks)
            _snap(ctx, m, at, level, 1.5 - 0.15 * i)
            at += 0.05 * ctx.rng.uniform(0.75, 1.25)
            level *= 0.82
        m.add(0.0, _thud(ctx, 150, 0.32), 0.75)
        m.add(0.3, _grains(ctx, 26, 0.6, 450, 2600, (0.002, 0.009), (3, 8), 1.4), 0.3)
    elif kind == "ring":
        _snap(ctx, m, 0.0, 1.0, 1.8)
        m.add(0.0, _thud(ctx, 130, 0.4), 0.95)
        m.add(0.03, _grains(ctx, 30, 0.18, 320, 1700, (0.004, 0.014), (2, 6)), 0.7)
        m.add(0.24, _grains(ctx, 24, 0.5, 450, 2400, (0.002, 0.009), (3, 8), 1.1), 0.3)
    else:
        m.add(0, _grains(ctx, 14, 0.06, 900, 3600, (0.001, 0.005), (3, 8)), 0.8)
        m.add(0.004, _rip(ctx, 1900, 1700, 0.16, 0.95, 0.8), 0.9)
        m.add(0.02, _wet(ctx, 0.16, 720), 0.6)
        m.add(0.1, _tick(ctx, 4200, 4), 0.5)
        m.add(0.101, _thud(ctx, 420, 0.06), 0.45)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9500), "open", 0.08, ctx.seed), 55, order=2)
