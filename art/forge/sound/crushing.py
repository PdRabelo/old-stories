"""Receita `crushing`: o Golpe Esmagador, versão 2 (a primeira, em `cleave`, saía igual ao golpe pesado e abafada).

É o golpe **decidido** de cada arma, então cada uma quebra uma coisa diferente: a espada fende, o espadão parte a pedra em
sequência, o machado racha lenha, a maça é ferro morto no chão, a lança estala o ar, as curtas entram com o punho.
- o impacto são três coisas em 10 ms: estalo claro, soco médio (200 a 900 Hz) e só um pouco de grave. O grave sozinho some em
  caixa pequena e abafa o resto;
- depois dele o som **continua** (150 a 400 ms de material quebrando): é a duração que faz soar maior que o golpe pesado, porque o
  pico dos dois já está no teto;
- nenhum tom desliza."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _Mix, _g, _grains, _rip, _steel, _thud, _tick, _wet
from .cleave import _strain
from .recipes import recipe


def _punch(ctx, m, at=0.0, level=1.0, low=0.5, bright=9000, body=0.11):
    m.add(at, _tick(ctx, bright, 3.5), 1.0 * level)
    m.add(at + 0.001, dsp.highpass(_thud(ctx, 1500, 0.045), 450), 0.8 * level)
    m.add(at + 0.002, dsp.highpass(_thud(ctx, 520, body), 160), 0.85 * level)
    m.add(at + 0.004, _thud(ctx, 150, 0.14), low * level)


def _run(ctx, seconds, lo, hi, steps, rng):
    """Material abrindo ao longo de um caminho: estalos em sequência, cada um mais fraco e em intervalo desigual."""
    m = _Mix(ctx)
    at = 0.0
    for i in range(steps):
        v = (1 - 0.75 * i / steps) * rng.uniform(0.75, 1.0)
        m.add(at, _tick(ctx, hi * 1.6, 2.2), 0.8 * v)
        m.add(at + 0.001, dsp.highpass(_thud(ctx, lo * 1.6, 0.05), lo * 0.4), 0.7 * v)
        m.add(at + 0.002, _grains(ctx, 9, 0.045, lo, hi, (0.002, 0.007), (2, 6)), v)
        at += seconds / steps * rng.uniform(0.65, 1.35)
    return m.out


def _gust(ctx, seconds, low, high):
    """O ar deslocado: cheio no ataque e apagando. Faixa parada."""
    g, t, on = _g(ctx, seconds)
    pink = g.noise("pink")
    x = dsp.bandpass(pink, low, 1.0) + 0.7 * dsp.bandpass(pink, high, 0.9)
    return x * np.minimum(t / 0.006, 1) * np.exp(-t * 4.6 / seconds) * on


@recipe("crushing", {"ready": ("impact", 0.6, False), "sword": ("impact", 0.75, False), "greatsword": ("impact", 1.2, False),
                     "mace": ("impact", 1.1, False), "axe": ("impact", 0.7, False), "rip": ("impact", 0.55, False),
                     "spear": ("impact", 0.7, False), "stab": ("impact", 0.45, False)})
def crushing(ctx, kind="sword"):
    m, rng = _Mix(ctx), ctx.rng
    if kind == "ready":                                 # couro que estica, o metal sobe junto, e uma trava no fim
        m.add(0, _strain(ctx, 0.42), 0.75)
        m.add(0.05, _steel(ctx, (980, 1620, 2500), 0.3, 9), 0.16)
        m.add(0.4, _tick(ctx, 5200, 3), 0.7)
        m.add(0.401, _steel(ctx, (1650, 2700, 3900), 0.09, 10), 0.45)
    elif kind == "sword":                               # fende: aço áspero entrando e a fenda correndo à frente
        _punch(ctx, m, 0, 1.0, 0.4)
        m.add(0.002, _steel(ctx, (1870, 2630, 3480, 4720), 0.26, 10), 0.5)
        m.add(0.012, _rip(ctx, 2300, 2300, 0.2, 0.9, 0.8), 0.6)
        m.add(0.05, _run(ctx, 0.26, 700, 3600, 6, rng), 0.75)
        m.add(0.28, _grains(ctx, 12, 0.25, 900, 3200, (0.002, 0.006), (3, 8), 1.2), 0.2)
    elif kind == "greatsword":                          # pedra partindo, no passo da rachadura
        _punch(ctx, m, 0, 1.0, 0.7, 8000, 0.17)
        m.add(0.002, _steel(ctx, (410, 1010, 1790, 2930), 0.3, 9), 0.35)
        m.add(0.045, _run(ctx, 0.36, 480, 3000, 7, rng), 1.0)
        m.add(0.05, _grains(ctx, 40, 0.42, 350, 2200, (0.004, 0.014), (2, 6), 1.2), 0.6)
        m.add(0.42, _grains(ctx, 24, 0.5, 500, 2800, (0.002, 0.009), (3, 8), 1.3), 0.28)
    elif kind == "mace":                                # ferro em placa: clangor morto, o chão cede, os torrões voltam
        _punch(ctx, m, 0, 1.0, 0.8, 7500, 0.2)
        m.add(0.001, _steel(ctx, (520, 905, 1480, 2270, 3390), 0.24, 14), 0.75)
        m.add(0.012, _grains(ctx, 36, 0.24, 350, 2300, (0.004, 0.014), (2, 6)), 0.85)
        _punch(ctx, m, 0.13, 0.45, 0.3, 5000, 0.12)
        for _ in range(4):
            at = rng.uniform(0.3, 0.6)
            m.add(at, dsp.highpass(_thud(ctx, 600, 0.05), 180), rng.uniform(0.12, 0.25))
            m.add(at + 0.002, _grains(ctx, 6, 0.05, 600, 2400, (0.002, 0.006), (2, 6)), rng.uniform(0.12, 0.25))
    elif kind == "axe":                                 # lenha: o toco seco e a fibra abrindo
        _punch(ctx, m, 0, 1.0, 0.45, 8500, 0.09)
        m.add(0.001, _steel(ctx, (330, 720, 1240, 2050), 0.13, 8), 0.8)
        m.add(0.014, _grains(ctx, 34, 0.15, 900, 4300, (0.001, 0.005), (3, 8)), 0.8)
        m.add(0.06, _strain(ctx, 0.2), 0.5)
    elif kind == "rip":                                 # a arrancada: fibra, molhado e a cabeça que solta
        m.add(0, _grains(ctx, 26, 0.11, 900, 4200, (0.001, 0.005), (3, 8), 0.8), 0.85)
        m.add(0.004, _rip(ctx, 1800, 1800, 0.2, 0.95, 0.8), 0.9)
        m.add(0.02, _wet(ctx, 0.18, 720), 0.7)
        _punch(ctx, m, 0.12, 0.8, 0.3, 7000, 0.08)
    elif kind == "spear":                               # o ar estala na ponta, a haste treme
        m.add(0, _tick(ctx, 11000, 2.5), 1.0)
        m.add(0.001, dsp.highpass(_thud(ctx, 3600, 0.035), 900), 1.0)
        m.add(0.002, dsp.highpass(_thud(ctx, 560, 0.09), 170), 0.8)
        m.add(0.004, _gust(ctx, 0.34, 620, 1900), 0.6)
        m.add(0.012, _steel(ctx, (205, 470, 905, 1480), 0.26, 12), 0.45)
        m.add(0.05, _run(ctx, 0.2, 900, 3800, 4, rng), 0.45)
    else:                                               # curtas: o punho atrás da lâmina
        _punch(ctx, m, 0, 1.0, 0.35, 9500, 0.08)
        m.add(0.002, _steel(ctx, (1480, 2350, 3820), 0.11, 10), 0.4)
        m.add(0.01, _grains(ctx, 14, 0.08, 900, 3600, (0.001, 0.005), (2, 6)), 0.65)
        m.add(0.02, _gust(ctx, 0.2, 700, 2200), 0.3)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 11000), "open", 0.09, ctx.seed), 55, order=2)
