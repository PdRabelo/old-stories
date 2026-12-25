"""Ensaio do corte do Iai (parecer de 2026-12-25: "sem impacto nenhum; é o golpe ultimate do único boss"). Duas ideias; a escolhida vai para
`champion_iai.py` e este arquivo sai. O desenho comum: o ar puxa até o quase estouro, 90 ms de nada, o corte (62), outro vazio, e o baque (68)
**maior que o corte**. Na v1 a nota da caixinha tapava os dois, quase não havia grave, e o baque saía no volume da música.

a "o golpe abre a sala": o corte já é um estrondo de aço; o baque derruba a pedra.
b "frio, depois o trovão": o corte é só lâmina, enorme e seca, sem grave; o vazio dura; o baque traz o peso todo de uma vez."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, take


def _choke(x, at, left=0.03, over=0.05):
    """A mão no prato: o som vai a quase nada em `at` s."""
    return m.shape(x, [(0, 1), (at, 1), (at + over, left), (len(x) / m.SR, 0)])


def _steel(d, big, choke):
    """A lâmina: fio, chapa e o ar que ela rasga."""
    d.put(0, m.punch(m.decay(take("espada_0009"), 0.5), 5), 0 + big, (900, 9000), 0.15)
    d.put(0, m.punch(m.decay(m.onset(m.clip("espada_0023"), gate=0.5), 0.25), 4), -4 + big, (2000, 11000), 0.1)
    d.put(0, _choke(m.shift(take("prato_0012"), -5, d.ctx.rng), choke), -2 + big, (250, 6000), 0.1)       # a chapa de aço, abafada na mão
    d.put(0, _choke(take("prato_0001"), choke), -5 + big, (350, 8000), 0.1)
    d.put(0, m.decay(peaked(take("sopro_0070"), 0.04, 0.4), 0.4), -2 + big, (200, 3500), 0.1)
    d.put(0, m.decay(take("rasgo_0039"), 0.25), -7 + big, (500, 5000))


ROOT = 293.66 / 4 / 2 ** (5 / 12)                              # lá grave (55 Hz), a quinta do ré da caixinha: grave que não briga com as notas


def _808(ctx, seconds, hold=0.0, hz=ROOT, dirt=2.6):
    """O grave de 808: um soco que assenta em 25 ms na nota e fica parado nela, sumindo devagar. Oscilador só porque é o apoio pedido (2026-12-25)
    e nenhuma gravação da biblioteca segura uma nota em 55 Hz. A saturação torta cria os harmônicos que a caixa pequena consegue tocar."""
    t = np.arange(int(seconds * m.SR)) / m.SR
    f = hz * (1 + 1.6 * np.exp(-t / 0.012))
    x = np.sin(2 * np.pi * np.cumsum(f) / m.SR) * np.exp(-6.91 * np.clip(t - hold, 0, None) / (seconds * 1.15)) * np.clip(t / 0.002, 0, 1)
    y = np.tanh(dirt * x + 0.35) - np.tanh(0.35)
    return m.fade(dsp.lowpass(y, 700, order=2), min(0.15, seconds * 0.3))


FRONT = [(0, 1), (0.22, 1), (0.5, 0.45), (1.2, 0.3), (4, 0.0)]     # a pancada na frente, o resto é a sala


@recipe("iai_ensaio", {"inhale": ("impact", 0.36, False), "cut_a": ("impact", 1.3, False), "weight_a": ("impact", 0.5, False), "boom_a": ("impact", 3.4, False),
                       "cut_b": ("impact", 1.3, False), "weight_b": ("impact", 0.8, False), "boom_b": ("impact", 5.2, False)})
def iai_ensaio(ctx, kind="cut_a"):
    d = m.Desk(ctx)
    if kind == "inhale":                                     # tudo ao contrário: a sala é puxada para a bainha e some
        d.put(0, rising(rev(take("explosao_0091", 0, 1.0), 0.36), 0.36, 2.2), 0, (90, 1500))
        d.put(0, rising(rev(take("prato_0011", 0, 1.0), 0.36), 0.36, 2.6), -4, (700, 7000))
        d.put(0, rising(rev(seg("respiracao_0039", 0.45, 1.0), 0.36), 0.36, 1.8), -5, (250, 1700))
        d.put(0, rising(rev(take("sopro_0036"), 0.36), 0.36, 2.0), -3, (150, 900))
        return d.mix(0.3, 0.5, 80, glue=1.5)
    if kind == "cut_a":
        _steel(d, 0, 0.17)
        d.put(0, m.punch(m.decay(take("tiro_0037", 0, 0.4), 0.16), 4), 0, (180, 7000))                     # o estalo do ar partido
        d.put(0, m.decay(take("explosao_0013"), 0.35), 2, (90, 1500))                                      # o corpo: canhão
        d.put(0.22, m.decay(take("espada_0011"), 0.9), -20, (3000, 9000), 0.3)                             # o fio que fica no vazio
        return d.mix(0.6, 0.5, 80, glue=4.0, soften=3)
    if kind == "weight_a":
        d.put(0, _choke(m.crunch(take("explosao_0178", 0, 0.5), 2.5, 900), 0.18), 0, (32, 500))
        d.put(0, m.decay(take("pancada_0014"), 0.3), -3, (45, 500))
        return d.mix(0.3, 0.4, 32, glue=2.0)
    if kind == "cut_b":
        _steel(d, 0, 0.10)
        d.put(0, m.punch(m.decay(take("racha_0027"), 0.08), 4), -3, (400, 9000))
        d.put(0, m.decay(take("tiro_0037", 0, 0.3), 0.08), -3, (300, 6000))
        d.put(0.12, m.decay(take("espada_0011"), 1.0), -19, (3000, 9000), 0.3)
        return d.mix(0.6, 0.5, 180, glue=4.5, soften=3)
    if kind == "weight_b":                                   # o soco do 808 junto da lâmina; soa sozinho no vazio até o trovão
        d.put(0, _choke(_808(ctx, 0.75, 0.10), 0.21, 0.12, 0.07), 0)
        d.put(0, m.decay(take("tambor_0152"), 0.14), -3, (45, 900))
        d.put(0, m.decay(take("pancada_0014"), 0.15), -6, (60, 900))
        return d.mix(0.3, 0.4, 30)
    if kind == "boom_a":                                     # a sala cede: pancada, chão que racha, pedra que cai
        d.put(0, m.shape(m.crunch(take("explosao_0178", 0, 3.2), 2.5, 1200), FRONT), 0, (30, 600))
        d.put(0, m.shape(m.punch(take("explosao_0174", 0, 3.2), 4), FRONT), 0, (90, 4500), 0.15)
        d.put(0, m.punch(m.decay(take("explosao_0013"), 0.6), 4), 1, (80, 3000), 0.1)
        d.put(0, m.punch(m.decay(take("tiro_0037", 0, 0.9), 0.4), 3), 0, (300, 5000), 0.15)
        d.put(0, m.shape(take("explosao_0091", 0, 3.2), FRONT), 0, (120, 3000), 0.1)
        d.put(0, m.punch(m.decay(take("pedra_0012"), 0.3), 4), -3, (400, 6000), 0.2)
        d.put(0.12, m.decay(take("racha_0032"), 0.7), -7, (200, 4000), 0.2)
        for t, n, db in ((0.35, "pedra_0017", -11), (0.62, "pedra_0013", -14), (0.95, "pedra_0015", -13), (1.45, "pedra_0009", -18), (1.9, "pedra_0010", -21)):
            d.put(t, take(n), db, (250, 5000), 0.4)
        return d.mix(2.2, 0.5, 30, glue=5.0, soften=2)
    #  b: trovão de verdade. O que separa trovão de estrondo: o céu rasga em vários estalos desiguais (0 a 0,4 s) e depois **rola**, em ondas
    for t, n, at, db in ((0.0, "trovao_0006", 0.0, 6), (0.0, "trovao_0076", 0.0, 6), (0.09, "trovao_0032", 0.0, 3), (0.19, "trovao_0081", 0.0, 4), (0.36, "trovao_0076", 0.9, 0)):
        d.put(t, m.crunch(m.decay(m.onset(m.clip(n, at, 1.8), gate=0.7), 0.75), 3.0, 7000), db, (130, 7000), 0.12)
    d.put(0, m.shape(m.clip("trovao_0050", 1.2, 1.4), [(0, 1), (0.35, 0.8), (1.3, 0)]), 4, (900, 8000), 0.1)              # o rasgo
    d.put(0.10, m.shape(m.clip("trovao_0072", 0.3, 5.6), [(0, 0.5), (0.4, 1), (0.75, 0.35), (1.6, 0.25), (4, 0)]), 1, (110, 3000), 0.1)      # o rolar
    d.put(0.85, m.shape(m.clip("trovao_0045", 0.0, 4.8), [(0, 0.1), (0.3, 1), (0.8, 0.4), (1.5, 0.25), (3.4, 0)]), 0, (100, 3000), 0.1)     # a segunda onda
    d.put(2.1, m.shape(m.clip("trovao_0016", 0.2, 3.7), [(0, 0.1), (0.5, 1), (1.2, 0.4), (2.9, 0)]), -8, (90, 2500), 0.1)                 # a última, indo embora
    d.put(0, m.shape(take("explosao_0178", 0, 1.0), [(0, 1), (0.08, 0.6), (0.2, 0)]), 1, (90, 500))
    d.put(0, m.decay(take("explosao_0091", 0, 1.0), 0.5), 5, (110, 4000), 0.1)                             # o soco da B que ele aprovou, só na frente
    d.put(0, m.punch(m.decay(take("tiro_0037", 0, 0.8), 0.25), 4), 5, (250, 8000), 0.1)
    d.put(0, _808(ctx, 1.9, 0.25), 6)
    d.put(0, _choke(m.shift(take("prato_0012"), -7, ctx.rng), 0.5, 0.0, 0.4), -10, (300, 5000), 0.3)       # o aço ainda soa dentro do trovão
    d.put(0, m.punch(m.decay(take("pedra_0012"), 0.3), 4), -5, (400, 6000), 0.2)                           # as pedras da ideia A, um pouco à frente do trovão
    d.put(0.12, m.decay(take("racha_0032"), 0.7), -7, (200, 4000), 0.2)
    for t, n, db in ((0.42, "pedra_0017", -3), (0.70, "pedra_0013", -5), (1.05, "pedra_0015", -4), (1.55, "pedra_0009", -7), (2.0, "pedra_0010", -9), (2.7, "pedra_0004", -12)):
        d.put(t, take(n), db, (250, 6000), 0.4)
    return d.mix(2.4, 0.45, 30, glue=3.0, soften=1)
