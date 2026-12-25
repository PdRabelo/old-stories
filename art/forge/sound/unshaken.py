"""Receita `unshaken`: o Inabalável. Pisão com metal, vapor quase subliminar e o "tum" de cada controle recusado. O vapor é ar
morno saindo devagar: médio-grave, sem o chiado agudo que virou "ovo no óleo" no fogo."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _grains, _Mix, _steel, _thud, _tick
from .cry import _burst
from .recipes import recipe

PLATE = (980, 1540, 2380, 3420)


@recipe("unshaken", {"stomp": ("impact", 0.7, False), "steam": ("ambient", 4.0, True), "refuse": ("impact", 0.45, False),
                     "wave": ("impact", 0.9, False)})
def unshaken(ctx, kind="stomp"):
    """`stomp`: a bota de ferro no chão e as placas assentando. `steam`: o vapor (laço). `refuse`: a força que morre no corpo.
    `wave`: o ar empurrado do rank 5."""
    if kind == "steam":
        puff = np.clip(ctx.wander(0.9, -0.15, 1.0), 0.12, None)
        low = dsp.bandpass(ctx.noise("pink"), 330 * ctx.wander(0.6, 0.85, 1.15), 0.9)
        air = dsp.lowpass(dsp.bandpass(ctx.noise("pink"), 900, 0.8), 1600, order=2)
        return dsp.highpass(low + 0.5 * air * puff, 90, order=2) * (0.45 + 0.55 * puff)
    m = _Mix(ctx)
    if kind == "stomp":
        m.add(0, _tick(ctx, 7000, 5), 1.0)
        m.add(0.001, _thud(ctx, 230, 0.17), 0.95)
        m.add(0.002, _steel(ctx, PLATE, 0.13, 10), 0.42)
        m.add(0.01, _grains(ctx, 16, 0.1, 500, 2600, (0.002, 0.009), (2, 6)), 0.75)
        for at, v in ((0.07, 0.3), (0.125, 0.17)):           # as placas da armadura assentam depois do corpo
            m.add(at, _tick(ctx, 5200, 2), v)
            m.add(at, _steel(ctx, PLATE[1:], 0.07, 9), v * 0.9)
    elif kind == "refuse":
        m.add(0, _tick(ctx, 3600, 5), 0.8)
        m.add(0.001, _thud(ctx, 200, 0.15), 1.0)
        m.add(0.002, _steel(ctx, PLATE[:3], 0.05, 8), 0.2)
        m.add(0.012, _grains(ctx, 7, 0.06, 450, 1700, (0.002, 0.008), (2, 5)), 0.5)
    else:
        m.add(0, _tick(ctx, 3800, 8), 0.8)
        m.add(0, _thud(ctx, 170, 0.3), 1.0)
        m.add(0.002, _burst(ctx, 0.5, 1900), 0.75)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9000), "open", 0.06, ctx.seed), 45, order=2)
