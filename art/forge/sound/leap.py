"""Receita `leap`: o Salto Esmagador. A história do salto é de volume: o arranque, o vento que cresce, um vão quase mudo no
alto e o estrondo em duas camadas. O vento não muda de tom (o tom que sobe e desce era o "looney tunes" das armas): quem anda é
o volume e o grão. As pedras caindo de volta são grãos esparsos no fim do `crush`, no tempo dos torrões do efeito."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _grains, _Mix, _steel, _thud, _tick
from .cleave import _snap
from .recipes import recipe


def _unit(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def _wind(ctx, seconds, peak, low, high, power=1.6, fall=0.05):
    """Ar passando no corpo: faixa parada, volume que enche até `peak` (s) e some em `fall`."""
    g, t, on = _g(ctx, seconds)
    env = np.clip(t / peak, 0, 1) ** power * np.exp(-np.clip(t - peak, 0, None) / fall) * on
    pink = g.noise("pink")
    body = _unit(dsp.bandpass(pink, low * g.wander(5, 0.92, 1.08), 1.1))
    edge = _unit(dsp.lowpass(dsp.bandpass(pink, high, 0.8), 5000))
    x = (body + 0.55 * edge) * g.wander(18, 0.6, 1.15)
    return x * env * np.clip((seconds - t) / 0.03, 0, 1)


@recipe("leap", {"jump": ("impact", 0.55, False), "rise": ("impact", 0.4, False), "fall": ("impact", 0.27, False),
                 "crush": ("impact", 0.55, False), "weight": ("impact", 0.5, False)})
def leap(ctx, kind="crush"):
    """`jump`: os dois pés empurram o chão. `rise`: o vento enche e corta. `fall`: a rajada da queda. `crush`: pedra e terra
    esmagadas, e os torrões que voltam. `weight`: o peso, grave, por baixo."""
    m = _Mix(ctx)
    if kind == "jump":
        m.add(0, _tick(ctx, 6000, 6), 0.9)
        m.add(0.001, _thud(ctx, 260, 0.13), 0.85)
        m.add(0.004, _grains(ctx, 14, 0.09, 500, 2600, (0.002, 0.008), (2, 6)), 0.75)
        m.add(0.02, _wind(ctx, 0.4, 0.09, 420, 1500, 1.0, 0.09), 0.4)
        m.add(0.03, _steel(ctx, (1650, 2700, 3900), 0.07, 9), 0.18)
    elif kind == "rise":
        m.add(0, _wind(ctx, 0.38, 0.16, 460, 1500, 1.2, 0.05), 0.9)
    elif kind == "fall":
        m.add(0, _wind(ctx, 0.26, 0.17, 560, 2100, 1.6, 0.025), 0.95)
    elif kind == "crush":
        m.add(0, _tick(ctx, 6500, 7), 1.0)
        m.add(0.001, _thud(ctx, 300, 0.2), 0.95)
        _snap(ctx, m, 0.012, 0.8, 1.9)
        m.add(0.02, _grains(ctx, 34, 0.2, 300, 1900, (0.004, 0.014), (2, 6)), 0.85)
        _snap(ctx, m, 0.09, 0.5, 1.5)
        m.add(0.2, _grains(ctx, 8, 0.14, 450, 2400, (0.002, 0.009), (3, 8), 1.2), 0.18)
        for _k in range(2):                              # os torrões caem de volta: baques soltos, nunca em ritmo
            at, v = 0.26 + 0.12 * ctx.rng.random(), ctx.rng.uniform(0.1, 0.24)
            m.add(at, _thud(ctx, ctx.rng.uniform(260, 460), 0.05), v)
            m.add(at + 0.003, _grains(ctx, 5, 0.04, 600, 2200, (0.002, 0.006), (2, 6)), v * 0.9)
    else:
        m.add(0, _tick(ctx, 2800, 9), 0.55)
        m.add(0.001, _thud(ctx, 200, 0.2), 0.9)
        m.add(0.004, _thud(ctx, 110, 0.28), 0.9)
    wet = {"crush": 0.07, "weight": 0.08}.get(kind, 0.05)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9500), "open", wet, ctx.seed), 32 if kind == "weight" else 50, order=2)
