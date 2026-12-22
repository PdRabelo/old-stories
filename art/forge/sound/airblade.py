"""Receita `airblade`: rajadas da Lâmina de Vento. Terceira versão, pelo ouvido do usuário (2026-12-22):
- 1ª (gestos na receita `wind`): "péssimo", ruído que só inchava (pico em 150 ms).
- 2ª (estalo + baque + fio agudo, pico em 0 a 20 ms, queda em 130 ms): "chicote ou tapa"; e o tridente do jogo por
  baixo, com 52% da energia acima de 2 kHz, "muito metálico".

O que sobra é vento: nada de estalo, baque ou fio agudo. O ar enche em 40 a 90 ms e **fica passando** por meio segundo,
grave e médio, com a força e o brilho variando sem período. As ressonâncias (o uivo) são largas e paradas."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _Mix
from .recipes import recipe


def _gale(ctx, seconds, rise, fall, tone=1.0, howl=0.5, air=0.35):
    """Uma rajada: sobe em `rise`, cai 20 dB em `fall`; `tone` move a cor inteira, `howl` o uivo, `air` o sopro alto."""
    g, t, on = _g(ctx, seconds)
    env = np.minimum(t / rise, 1) ** 1.3 * np.exp(-2.3 * np.clip(t - rise, 0, None) / fall) * on
    env = env * g.wander(9, 0.55, 1.0) * np.clip((seconds - t) / (0.3 * seconds), 0, 1)
    pink = g.noise("pink")
    body = dsp.lowpass(pink, 950 * tone * g.wander(5, 0.7, 1.35), 0.7, order=2)
    out = body / (np.sqrt(np.mean(body ** 2)) + 1e-9)
    for f, gain in ((430, 1.0), (710, 0.7), (1150, 0.4)):
        r = dsp.bandpass(pink, f * tone * g.wander(3, 0.94, 1.06), 4.0)
        out = out + howl * gain * g.wander(6, 0.2, 1.0) * r / (np.sqrt(np.mean(r ** 2)) + 1e-9)
    s = dsp.lowpass(dsp.highpass(pink, 1800), 5200, order=2)
    out = out + air * g.wander(7, 0.3, 1.0) * s / (np.sqrt(np.mean(s ** 2)) + 1e-9)
    return dsp.highpass(out, 90, order=2) * env * 0.3


@recipe("airblade", {"shot": ("impact", 0.95, False), "pierce": ("impact", 0.6, False),
                     "burst": ("impact", 1.3, False)}, howl=0.5, air=0.35)
def airblade(ctx, kind="shot", howl=0.5, air=0.35):
    """Rajada: `shot` (sai da mão e segue), `pierce` (passa por um corpo), `burst` (se abre e espalha)."""
    m = _Mix(ctx)
    if kind == "shot":
        m.add(0.000, _gale(ctx, 0.85, 0.06, 0.42, 1.0, howl, air), 1.0)
        m.add(0.090, _gale(ctx, 0.75, 0.12, 0.40, 1.35, howl * 1.2, air), 0.5)      # a segunda língua de vento
    elif kind == "pierce":
        m.add(0.000, _gale(ctx, 0.5, 0.04, 0.24, 1.3, howl * 0.8, air * 1.3), 1.0)
    else:
        m.add(0.000, _gale(ctx, 1.1, 0.045, 0.40, 0.75, howl * 0.7, air), 1.0)
        m.add(0.100, _gale(ctx, 1.1, 0.16, 0.60, 1.2, howl * 1.2, air), 0.6)        # o ar que se espalha
    return dsp.reverb(m.out, "open", 0.1, ctx.seed)
