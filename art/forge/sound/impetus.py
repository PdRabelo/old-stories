"""Receitas `impetus` e `furrow`: o Arremesso e o Arrastão do Guerreiro. Corpo, pano e couro num; ferro dentro da terra no
outro. Mesmas lições das armas (README): eventos curtos em instantes diferentes, grão em vez de nota, nada de tom que desliza, ataque
preservado. O baque do chão e o passo são os do bloco pisado, postos pelo efeito: aqui só o que vai por cima."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _grains, _Mix, _steel, _thud, _tick
from .cleave import _snap, _strain
from .recipes import recipe


def _cloth(ctx, seconds, flaps, lo=350, hi=2600, peak=0.3):
    """Pano e couro batendo no vento: ruído de faixa parada; quem se mexe é o volume, aos trancos."""
    g, t, on = _g(ctx, seconds)
    u = np.clip(t / seconds, 0, 1)
    bell = np.where(u < peak, (u / peak) ** 1.6, np.clip((1 - u) / (1 - peak), 0, 1) ** 1.7) * on
    flap = np.clip(g.wander(flaps, -0.35, 1.25), 0, None)
    return dsp.highpass(dsp.lowpass(g.noise("pink"), hi), lo) * bell * (0.25 + flap)


@recipe("impetus", {"grab": ("impact", 0.55, False), "throw": ("impact", 0.5, False), "clash": ("impact", 0.55, False),
                    "body": ("impact", 0.7, False), "wall": ("impact", 0.9, False)})
def impetus(ctx, kind="body"):
    """`grab`: a mão fecha no gibão e o couro estica com o peso. `throw`: o corpo larga a mão e o pano bate. `clash`: dois
    corpos. `body`: o corpo no chão, em dois tempos (o tronco e as pernas). `wall`: a pedra que parte atrás dele."""
    m = _Mix(ctx)
    if kind == "grab":
        m.add(0, _tick(ctx, 4200, 5), 0.8)
        m.add(0.001, _thud(ctx, 300, 0.1), 0.8)
        m.add(0.006, _grains(ctx, 12, 0.05, 500, 2200, (0.002, 0.007), (2, 5)), 0.7)
        m.add(0.07, _strain(ctx, 0.34), 0.5)
    elif kind == "throw":
        m.add(0, _tick(ctx, 3600, 6), 0.55)
        m.add(0.002, _thud(ctx, 240, 0.09), 0.5)
        m.add(0.01, _cloth(ctx, 0.36, 38), 1.0)
        m.add(0.03, _grains(ctx, 9, 0.16, 600, 2400, (0.002, 0.006), (2, 5), 1.0), 0.3)
    elif kind == "clash":
        m.add(0, _tick(ctx, 4600, 7), 1.0)
        m.add(0.001, _thud(ctx, 260, 0.14), 0.95)
        m.add(0.004, _grains(ctx, 15, 0.06, 500, 2600, (0.002, 0.008), (2, 5)), 0.85)
        m.add(0.045, _tick(ctx, 3000, 6), 0.4)
        m.add(0.046, _thud(ctx, 200, 0.12), 0.6)
        m.add(0.06, _cloth(ctx, 0.16, 45), 0.25)
    elif kind == "body":
        m.add(0, _tick(ctx, 3600, 9), 0.95)
        m.add(0.001, _thud(ctx, 170, 0.2), 1.0)
        m.add(0.005, _grains(ctx, 16, 0.09, 450, 2200, (0.003, 0.01), (2, 5)), 0.8)
        m.add(0.085, _tick(ctx, 3200, 7), 0.45)
        m.add(0.086, _thud(ctx, 230, 0.13), 0.55)
        m.add(0.1, _grains(ctx, 12, 0.24, 600, 2600, (0.002, 0.007), (3, 7), 1.3), 0.32)
    else:
        _snap(ctx, m, 0.0, 1.0, 1.6)
        _snap(ctx, m, 0.055, 0.55, 1.0)
        m.add(0.12, _grains(ctx, 22, 0.55, 700, 3200, (0.002, 0.008), (3, 8), 1.3), 0.32)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9000), "open", 0.07, ctx.seed), 75, order=2)


@recipe("furrow", {"scrape": ("sustain", 1.6, True), "plant": ("impact", 0.45, False), "rip": ("impact", 1.0, False)})
def furrow(ctx, kind="scrape"):
    """`scrape`: laço do ferro raspando por dentro da terra. `plant`: a ponta entra. `rip`: a terra solta de uma vez e os torrões
    voltam a cair."""
    if kind == "scrape":
        soil, iron = ctx.child("terra"), ctx.child("ferro")
        tranco = np.clip(soil.wander(9, -0.2, 1.2), 0, None)             # o arado engasga: o mesmo tranco nas duas
        grit = np.clip(soil.wander(60, -0.6, 1.3), 0, None) ** 1.5
        out = dsp.highpass(dsp.lowpass(soil.noise("pink"), 2400), 260) * (0.2 + grit) * (0.35 + tranco) * 1.5
        ranhura = np.clip(iron.wander(52, -0.5, 1.2), 0, None)
        white = iron.noise("white")
        steel = sum(dsp.bandpass(white, f, 8) * a for f, a in ((1180, 1.0), (1950, 0.75), (3100, 0.4)))
        out += steel * ranhura * (0.15 + tranco) * 1.1
        pedra = ctx.child("pedra")
        for when, ev in pedra.scatter(9):                                # uma pedra no caminho do ferro
            s, ts, on = _g(ev, 0.05)
            f = float(np.exp(ev.rng.uniform(np.log(900), np.log(3000))))
            x = dsp.bandpass(s.noise("white"), f, ev.rng.uniform(4, 9)) * np.exp(-ts / ev.rng.uniform(0.003, 0.01)) * on
            ctx.place(out, when, x / (np.abs(x).max() + 1e-9), ev.rng.uniform(0.15, 0.6))
        return dsp.highpass(dsp.lowpass(out, 7500), 120, order=2)
    m = _Mix(ctx)
    if kind == "plant":
        m.add(0, _tick(ctx, 6000, 5), 1.0)
        m.add(0.001, _thud(ctx, 260, 0.12), 0.8)
        m.add(0.003, _steel(ctx, (1180, 1950, 3100), 0.09, 10), 0.35)
        m.add(0.01, _grains(ctx, 18, 0.14, 500, 2800, (0.002, 0.009), (2, 6)), 0.85)
    else:
        _snap(ctx, m, 0.0, 1.0, 1.9)
        m.add(0.0, _thud(ctx, 150, 0.28), 0.85)
        m.add(0.012, _steel(ctx, (1180, 1950, 3100, 4300), 0.2, 12), 0.32)
        m.add(0.03, _grains(ctx, 30, 0.2, 380, 2200, (0.003, 0.012), (2, 6)), 0.85)
        m.add(0.3, _grains(ctx, 20, 0.5, 450, 2400, (0.002, 0.009), (3, 7), 1.0), 0.32)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 9000), "open", 0.08, ctx.seed), 55, order=2)
