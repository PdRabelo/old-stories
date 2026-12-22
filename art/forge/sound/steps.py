"""Receita `steps`: o corpo e o ferro do guerreiro no chão (Investida e as próximas skills de avanço). O passo em si é o
do bloco pisado (`surface="step"` na camada de som), nunca sintetizado. Mesmas lições das armas (README, "Lições de ouvido"): eventos curtos em instantes diferentes, grão em vez de tom deslizando, ataque preservado
(use `gain_db` negativo e compense no volume da camada)."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _Mix, _g, _grains, _rip, _steel, _thud, _tick
from .recipes import recipe


def _soil(ctx, seconds, lo=500, hi=2600, tears=70):
    """Terra e cascalho sendo arrastados: ruído rosa de faixa média, em trancos, sem nota."""
    g, t, on = _g(ctx, seconds)
    env = np.minimum(t / 0.006, 1) * np.clip(1 - t / seconds, 0, 1) ** 1.8 * on
    grit = np.clip(g.wander(tears, -0.6, 1.3), 0, None) ** 1.5
    x = dsp.highpass(dsp.lowpass(g.noise("pink"), hi), lo)
    return x * env * (0.15 + grit)


@recipe("steps", {"skid": ("impact", 0.8, False),
                  "drag": ("impact", 0.5, False), "bash": ("impact", 0.6, False)})
def steps(ctx, kind="skid"):
    """`skid`: a freada, com o cascalho assentando. `drag`: a lâmina riscando o chão. `bash`: a pancada do escudo
    (madeira, aro de ferro e corpo)."""
    m = _Mix(ctx)
    if kind == "skid":
        m.add(0.005, _soil(ctx, 0.36, 480, 3000, 55), 0.9)
        m.add(0.14, _grains(ctx, 22, 0.5, 700, 3600, (0.002, 0.007), (3, 8), 1.4), 0.32)
    elif kind == "drag":
        g, t, on = _g(ctx, 0.42)
        env = np.minimum(t / 0.03, 1) * np.clip(1 - t / 0.42, 0, 1) ** 0.7 * on
        chatter = np.clip(g.wander(48, -0.4, 1.2), 0, None)
        white = g.noise("white")
        steel = sum(dsp.bandpass(white, f, 9) * a for f, a in ((1450, 1.0), (2380, 0.7), (3600, 0.4)))
        m.add(0, steel * env * (0.1 + chatter), 0.55)
        m.add(0, _soil(ctx, 0.4, 350, 1900, 48), 0.7)
        m.add(0.02, _grains(ctx, 14, 0.36, 1200, 4200, (0.001, 0.004), (4, 10), 1.0), 0.45)
    else:
        m.add(0, _tick(ctx, 6000, 3), 1.0)
        m.add(0.001, _thud(ctx, 420, 0.1), 0.8)
        for f, a in ((290, 0.7), (640, 0.6), (1180, 0.4)):          # a tábua: ruído em ressonância curta, não nota
            m.add(0.001, _steel(ctx, (f,), 0.06, 5), a)
        m.add(0.003, _steel(ctx, (1180, 1930, 2870, 4100), 0.15, 20), 0.5)
        m.add(0.012, _grains(ctx, 10, 0.08, 600, 2600, (0.002, 0.008), (2, 5)), 0.55)
        m.add(0.03, _rip(ctx, 1900, 1500, 0.12, 0.9, 0.8), 0.3)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9000), "open", 0.06, ctx.seed), 85, order=2)
