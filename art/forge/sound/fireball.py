"""Receita `fireball`: a Bola de Fogo (`fx/skills/fireball.py`). Fogo é ruído grave que se agita, nunca tom: nada aqui desliza
de frequência (o assobio de "míssil" foi o "looney tunes" das armas). E **nada de estalos**: grãos curtos de ruído agudo por
cima do fogo soaram como "ovo no óleo" (2026-12-22). O estouro tem ataque curto e corpo grave; a cauda é o rugido."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _Mix
from .recipes import recipe


def _unit(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def _flame(ctx, seconds, rise, fall, tone=1.0, flutter=11.0, air=0.25):
    """Labareda: ruído grave e médio que se agita em golfadas."""
    g, t, on = _g(ctx, seconds)
    env = np.minimum(t / rise, 1) ** 1.4 * np.exp(-2.3 * np.clip(t - rise, 0, None) / fall) * on
    env = env * np.clip((seconds - t) / (0.3 * seconds), 0, 1)
    gust = g.wander(flutter, 0.25, 1.0) * g.wander(3, 0.7, 1.0)
    low = _unit(dsp.lowpass(g.noise("brown"), 260 * tone, order=2))
    mid = _unit(dsp.bandpass(g.noise("pink"), 520 * tone * g.wander(4, 0.8, 1.25), 0.9))
    top = _unit(dsp.lowpass(dsp.highpass(g.noise("pink"), 1500), 4200, order=2))
    return dsp.highpass(low * (0.6 + 0.4 * gust) + 0.8 * mid * gust + air * top * gust ** 2, 45, order=2) * env * 0.3


def _boom(ctx, seconds=0.9):
    """Baque: ar deslocado. Ataque de 3 ms, corpo grave de ruído, sem seno."""
    g, t, on = _g(ctx, seconds)
    body = _unit(dsp.lowpass(g.noise("brown"), 150, order=2)) * np.minimum(t / 0.004, 1) * np.exp(-t / 0.13)
    punch = _unit(dsp.lowpass(g.noise("pink"), 900, order=2)) * np.minimum(t / 0.002, 1) * np.exp(-t / 0.045)
    snap = _unit(dsp.bandpass(g.noise("white"), 2100, 0.8)) * np.minimum(t / 0.001, 1) * np.exp(-t / 0.014)
    return (body + 0.9 * punch + 0.35 * snap) * on * 0.42


@recipe("fireball", {"charge": ("impact", 1.1, False), "shot": ("impact", 0.9, False), "blast": ("impact", 2.2, False)})
def fireball(ctx, kind="blast"):
    """Bola de fogo: `charge` (enche na mão), `shot` (sai pesada), `blast` (cai e estoura)."""
    m = _Mix(ctx)
    if kind == "charge":
        m.add(0.0, _flame(ctx, 1.05, 0.72, 0.2, 0.85, 14, 0.2), 1.0)
    elif kind == "shot":
        m.add(0.0, _flame(ctx, 0.85, 0.035, 0.36, 1.15, 12, 0.3), 1.0)
        m.add(0.0, _boom(ctx, 0.4), 0.35)
    else:
        m.add(0.0, _boom(ctx), 1.0)
        m.add(0.02, _flame(ctx, 1.6, 0.09, 0.75, 0.9, 9, 0.25), 0.85)
    return dsp.reverb(m.out, "open", 0.12, ctx.seed)
