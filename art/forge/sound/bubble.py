"""Receita `bubble`: a Bolha d'Água (`fx/skills/water_bubble.py`). Água funda tem peso: o corpo é ruído grave e médio, e cada bolha é
ruído passando numa ressonância **parada** (nada de seno, nada de tom subindo: isso é o "plim"). O "glup" sai de duas cavidades de tons
diferentes, uma fechando logo depois da outra, por cima da sucção."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _Mix
from .recipes import recipe


def _unit(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def _cavity(ctx, f, decay, q=7.0, attack=0.006):
    """Uma bolha que fecha: ruído numa ressonância parada, com a segunda ressonância mais fraca."""
    g, t, on = _g(ctx, decay * 5)
    n = g.noise("pink")
    x = _unit(dsp.bandpass(n, f, q)) + 0.4 * _unit(dsp.bandpass(n, f * 1.9, q)) + 0.25 * _unit(dsp.lowpass(n, f * 0.8, order=2))
    return x * np.minimum(t / attack, 1) * np.exp(-t / decay) * on


def _mass(ctx, seconds, rise, fall, cut=900.0, air=0.3):
    """Água se mexendo: corpo grave e médio que se agita, com um chiado contido por cima."""
    g, t, on = _g(ctx, seconds)
    env = np.minimum(t / rise, 1) ** 1.3 * np.exp(-2.3 * np.clip(t - rise, 0, None) / fall) * np.clip((seconds - t) / (0.25 * seconds), 0, 1) * on
    churn = g.wander(14, 0.35, 1.0) * g.wander(4, 0.7, 1.0)
    low = _unit(dsp.lowpass(g.noise("brown"), 240, order=2))
    mid = _unit(dsp.lowpass(dsp.highpass(g.noise("pink"), 220), cut, order=2))
    top = _unit(dsp.lowpass(dsp.highpass(g.noise("pink"), 1600), 5200, order=2))
    return (0.8 * low + mid * churn + air * top * churn ** 2) * env


def _burble(ctx, m, rate, start, end, lo, hi, level):
    for when, ev in ctx.scatter(rate, start=start, end=end):
        m.add(when, _cavity(ev, float(np.exp(ev.rng.uniform(np.log(lo), np.log(hi)))), ev.rng.uniform(0.018, 0.05), ev.rng.uniform(4, 9)),
              level * ev.rng.uniform(0.35, 1.0))


@recipe("bubble", {"cast": ("impact", 0.7, False), "gulp": ("impact", 1.0, False), "loop": ("sustain", 3.0, True),
                   "tremble": ("impact", 0.6, False), "burst": ("impact", 1.8, False)})
def bubble(ctx, kind="burst"):
    m = _Mix(ctx)
    c = ctx.child("bolha")
    if kind == "cast":
        m.add(0.0, _mass(c, 0.5, 0.025, 0.22, 1900, 0.7), 0.85)
        m.add(0.01, _cavity(c, 240, 0.055, 5), 0.8)
        _burble(c, m, 16, 0.06, 0.35, 260, 620, 0.25)
        out = m.out
    elif kind == "gulp":
        m.add(0.0, _cavity(c, 230, 0.04, 5, 0.008), 0.55)               # encosta
        m.add(0.01, _mass(c, 0.85, 0.22, 0.3, 1300, 0.45), 0.9)         # a água estica pelo corpo (9 ticks = 0,45 s)
        m.add(0.24, _cavity(c, 165, 0.08, 6, 0.014), 1.0)               # g...
        m.add(0.38, _cavity(c, 290, 0.06, 7, 0.008), 0.9)               # ...lup: fechou
        _burble(c, m, 18, 0.42, 0.85, 210, 520, 0.28)
        out = dsp.lowpass(m.out, 4200)
    elif kind == "tremble":
        g, t, on = _g(c, 0.55)
        wob = np.clip(np.sin(2 * np.pi * 9 * t) * 0.6 + g.wander(16, -0.2, 0.7), 0, None)
        m.add(0.0, _unit(dsp.lowpass(dsp.highpass(g.noise("pink"), 120), 800, order=2)) * wob * (0.3 + 1.2 * t) * np.clip((0.55 - t) / 0.06, 0, 1) * on, 0.9)
        _burble(c, m, 24, 0.0, 0.48, 220, 560, 0.45)
        out = m.out
    elif kind == "loop":
        body = _unit(dsp.lowpass(c.noise("brown"), 260, order=2)) * c.wander(1.2, 0.6, 1.0)
        swirl = _unit(dsp.bandpass(c.noise("pink"), 420, 1.0)) * c.wander(2.5, 0.15, 0.7)
        out = 0.11 * body + 0.06 * swirl
        for when, ev in c.scatter(5.5):
            x = _cavity(ev, float(np.exp(ev.rng.uniform(np.log(170), np.log(430)))), ev.rng.uniform(0.03, 0.07), ev.rng.uniform(5, 9), 0.01)
            ctx.place(out, when, x / (np.abs(x).max() + 1e-9), ev.rng.uniform(0.12, 0.4))
        return dsp.lowpass(dsp.highpass(out, 60), 1500, order=2)
    else:
        #  a parede cede (tapa largo), a massa cai no chão 0,15 s depois e escorre
        g, t, on = _g(c, 0.2)
        slap = _unit(dsp.lowpass(dsp.highpass(g.noise("pink"), 400), 5000, order=2)) * np.minimum(t / 0.002, 1) * np.exp(-t / 0.028) * on
        m.add(0.0, slap, 0.95)
        m.add(0.0, _cavity(c, 130, 0.06, 3, 0.003), 0.7)
        m.add(0.02, _mass(c, 0.7, 0.03, 0.3, 2600, 1.1), 0.75)
        m.add(0.15, _mass(ctx.child("queda"), 1.3, 0.03, 0.55, 2400, 1.3), 1.0)
        m.add(0.15, _cavity(ctx.child("baque"), 95, 0.08, 2.5, 0.004), 0.6)
        _burble(ctx.child("volta"), m, 15, 0.35, 1.2, 230, 650, 0.2)
        out = m.out
    return dsp.reverb(dsp.highpass(out, 45, order=2), "open", 0.08, ctx.seed)
