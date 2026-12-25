"""Receita `whirl`: o Redemoinho (`fx/skills/whirlwind.py`). O vento é o aprovado: a receita `wind` (uivo de ressonâncias que derivam) no
laço e a rajada `_gale` da Lâmina de Vento nos pontuais. O que o faz girar é o volume e o corpo passando em volta, nunca o tom. O fogo é o
`fire_roar`, com o mesmo giro e sem estalos."""
from __future__ import annotations

import numpy as np

from . import dsp
from .airblade import _gale
from .arms import _Mix
from .fireball import _boom, _flame
from .recipes import fire_roar, recipe, wind


def _turn(ctx, hz=1.5):
    """O giro: ciclos inteiros por laço, cada volta com a própria força."""
    c = ctx.child("giro")
    return np.clip(ctx.lfo(hz, lo=0.0, hi=1.0) ** 1.6 * c.wander(0.7, 0.65, 1.0), 0, 1)


@recipe("whirl", {"cast": ("impact", 0.9, False), "form": ("impact", 1.4, False), "loop": ("sustain", 6.0, True), "fire": ("sustain", 6.0, True),
                  "ignite": ("impact", 1.9, False), "end": ("impact", 1.4, False)})
def whirl(ctx, kind="loop"):
    if kind in ("loop", "fire"):
        turn = _turn(ctx)
        if kind == "fire":
            c = ctx.child("labareda")
            roar = fire_roar(ctx, "loop", size=1.2)
            sweep = dsp.bandpass(c.noise("pink"), 340, 0.9) * turn ** 1.3
            lick = dsp.lowpass(dsp.highpass(c.noise("pink"), 500), 2200) * turn * c.wander(6, 0.1, 1.0)
            return dsp.lowpass(dsp.highpass(roar, 75, order=2) * (0.55 + 0.6 * turn) + 0.55 * sweep + 0.3 * lick, 3200, order=2)
        c = ctx.child("passa")
        air = wind(ctx, "loop", speed=1.25, size=0.6)
        sweep = dsp.bandpass(c.noise("pink"), 760, 0.8) * turn ** 1.4 + 0.3 * dsp.bandpass(c.noise("pink"), 2300, 0.8) * turn ** 2.2
        return dsp.highpass(air * (0.5 + 0.5 * turn) + 1.3 * sweep, 90)
    m = _Mix(ctx)
    if kind == "cast":
        m.add(0.0, _gale(ctx, 0.9, 0.42, 0.25, 1.1, 0.6, 0.3), 1.0)
    elif kind == "form":
        m.add(0.0, _gale(ctx, 1.2, 0.07, 0.6, 0.8, 0.6, 0.35), 1.0)
        m.add(0.16, _gale(ctx, 1.0, 0.18, 0.5, 1.2, 0.8, 0.35), 0.7)
    elif kind == "ignite":
        m.add(0.0, _boom(ctx, 0.6), 0.6)
        m.add(0.0, _flame(ctx, 1.7, 0.07, 0.8, 1.0, 10, 0.3), 1.0)
        m.add(0.05, _gale(ctx, 1.1, 0.12, 0.5, 0.9, 0.4, 0.3), 0.45)
    else:
        m.add(0.0, _gale(ctx, 1.3, 0.12, 0.7, 1.1, 0.7, 0.3), 1.0)
    return dsp.reverb(m.out, "open", 0.1, ctx.seed)
