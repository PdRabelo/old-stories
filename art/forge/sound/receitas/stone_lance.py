"""Receita `stone_lance`: a Lança de Pedra do Mago (sons `stone_lance_*`).

Identidade: pedra de campo seca, batida em pedra. Contato curto em 2 a 5 kHz, corpo morto entre 200 e 900 Hz, terra e lasca que escorrem depois; o
objeto cresce de seixo a tronco de pedra e termina partindo. Nenhuma nota, nenhum brilho mágico: a magia é o peso obedecer. O que a separa dos
parentes de terra: o Tremor é o chão andando (longo, largo, grave) e o Esmagar são dois blocos se fechando; a Lança é **uma peça comprida e dura**,
de golpes secos e direção clara.

A conta na ordem em que toca: seixo, seixo, pedra, pedra, pedra maior (`fit`, `fit_heavy`), a trava de dois contatos (`lock`), massa deslocando ar
(`throw`), ar pedregoso que gira (`roll`), e só no acerto o material quebra de verdade: no bloco (`hit`) racha e chove lasca, no corpo (`body`) a
pancada é surda e a pedra trinca dentro, ao atravessar (`pierce`) é um estalo que passa. O arremesso não racha nada, para o acerto ser o ponto alto."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

SEIXOS = ("pedra_0021", "pedra_0018", "pedra_0011", "pedra_0022")          # contato claro, pequeno
PASSOS = (("passos_0202", 0.0), ("passos_0200", 0.0), ("vidro_0128", 0.19), ("passos_0200", 0.47))        # corpo de laje
BLOCOS = (("pancada_0215", 0.40), ("pancada_0215", 2.80), ("pancada_0215", 1.02))                          # pedra grande largada no chão
GRAO = ("passos_0034", "passos_0036", "passos_0035", "passos_0037")         # terra e areia espremidas: o raspar, sem o chiado afinado dos arrastos
CHUVA = ("pedra_0017", "pedra_0010", "pedra_0009", "pedra_0013")           # lascas e pedras caindo


def _hit(x, lead=0.0012, gate=0.22):
    """Corta o que vem antes do ataque: o golpe cai no tick."""
    e = np.abs(x)
    a = max(0, int(np.argmax(e > e.max() * gate)) - int(lead * SR))
    x = x[a:].copy()
    n = int(0.0008 * SR)
    x[:n] *= np.linspace(0, 1, n)
    return x


def _near(ctx, spread=0.04):
    return float(ctx.rng.uniform(1 - spread, 1 + spread))


def _stone(ctx, name, seconds, ratio=1.0, soft=-6.0, start=0.0, length=None):
    return m.punch(m.decay(_hit(m.vari(m.clip(name, start, length), ratio * _near(ctx))), seconds), soft)


def _shower(ctx, name, ratio=1.0, attack=0.02, seconds=0.5):
    """Lascas: sem o primeiro ataque, para não virar um segundo golpe."""
    return m.punch(m.decay(m.vari(m.clip(name), ratio * _near(ctx)), seconds, attack), -5)


@recipe("stone_lance", {"fit": ("impact", 0.32, False), "fit_heavy": ("impact", 0.45, False), "lock": ("impact", 0.7, False),
                        "throw": ("impact", 0.7, False), "roll": ("sustain", 2.4, True), "pierce": ("impact", 0.55, False),
                        "hit": ("impact", 1.25, False), "body": ("impact", 0.85, False), "crumble": ("impact", 1.0, False)})
def stone_lance(ctx, kind="hit"):
    """`fit`/`fit_heavy`: a pedra encaixa. `lock`: a lança fecha. `throw`: sai. `roll`: voa. `pierce`: atravessa. `hit`: crava no bloco. `body`: crava em
    alguém. `crumble`: esfarela da cauda à ponta."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    grit = m.pick(ctx, CHUVA)
    if kind == "fit":
        body, at = PASSOS[v % 4]
        d.put(0, _stone(ctx, m.pick(ctx, SEIXOS), 0.11, 0.95, -9), 0, (900, 8000), 0.03)
        d.put(0, _stone(ctx, body, 0.13, 1.12, -9, start=at), 1, (230, 2600), 0.03)
        d.put(0.035, _shower(ctx, grit, 1.05, 0.01, 0.2), -13, (1200, 7000))          # a poeira do encaixe
        return d.mix(0.35, 0.5, 150, glue=0.6, soften=3)
    if kind == "fit_heavy":
        body, at = BLOCOS[v % 3]
        d.put(0, _stone(ctx, m.pick(ctx, ("pedra_0012", "pedra_0016", "pedra_0022", "pedra_0002")), 0.14, 0.85), -1, (700, 6500), 0.03)
        d.put(0, _stone(ctx, body, 0.2, 1.0, start=at, length=0.4), 1, (110, 1500), 0.04)
        d.put(0, _stone(ctx, PASSOS[(v + 1) % 4][0], 0.16, 0.85, start=PASSOS[(v + 1) % 4][1]), 0, (240, 2200))
        d.put(0.02, m.shape(m.clip(GRAO[(v + 1) % 4], 0.02, 0.24), [(0, 0), (0.02, 1), (0.2, 0)]), -8, (300, 4500))        # assenta raspando
        d.put(0.05, _shower(ctx, grit, 0.95, 0.01, 0.26), -13, (900, 6500))
        return d.mix(0.4, 0.5, 90, glue=0.6, soften=3)
    if kind == "lock":                                     # tudo se fecha: dois contatos a 34 ms, corpo cheio, pó que escorre
        d.put(0, _stone(ctx, ("pedra_0012", "pedra_0014", "pedra_0008")[v % 3], 0.13, 0.9), -1, (900, 7500), 0.05)
        d.put(0.034, _stone(ctx, ("martelo_0002", "passos_0200", "martelo_0002")[v % 3], 0.16, 0.8, start=(0.55, 0.0, 1.03)[v % 3], length=0.4), -1, (350, 5000), 0.05)
        d.put(0.034, _stone(ctx, *(BLOCOS[v % 2][0], 0.3), start=BLOCOS[v % 2][1], length=0.5), 2, (100, 1300), 0.05)
        d.put(0, _stone(ctx, PASSOS[v % 2][0], 0.2, 0.8), 0, (220, 1800))
        d.put(0.1, _shower(ctx, ("pedra_0010", "pedra_0017", "pedra_0009")[v % 3], 0.9, 0.05, 0.55), -13, (700, 6000), 0.05)
        return d.mix(0.5, 0.5, 85, glue=0.8, soften=3)
    if kind == "throw":                                    # o tranco da pedra saindo do lugar, e a massa empurrando o ar
        d.put(0, m.shape(_hit(m.clip(GRAO[v % 4])), [(0, 0.8), (0.03, 1), (0.09, 0.5), (0.2, 0)]), -2, (280, 4500), 0.04)
        d.put(0, _stone(ctx, PASSOS[(v * 3 + 1) % 4][0], 0.12, 0.8, -8, PASSOS[(v * 3 + 1) % 4][1]), -4, (180, 2500))
        air = m.vari(m.clip(m.pick(ctx, ("sopro_0110", "sopro_0047", "sopro_0048", "sopro_0052"))), 0.95 * _near(ctx))
        d.put(0, _fast_in(air, 0.02), 1, (120, 1100), 0.08)                                                                   # massa
        d.put(0.015, _fast_in(m.vari(m.clip(m.pick(ctx, ("sopro_0071", "sopro_0109", "sopro_0108", "sopro_0091"))), 0.8), 0.02), -5, (500, 5000), 0.08)
        d.put(0.03, _shower(ctx, grit, 1.0, 0.03, 0.4), -12, (900, 6500), 0.05)
        return d.mix(0.6, 0.6, 85, glue=0.6, soften=2)
    if kind == "roll":                                     # o voo: ar cheio e pedra girando dentro dele
        t = np.arange(ctx.L) / SR
        turn = lambda x, hz, k, ph=0.0: x * (1 - k * (0.5 + 0.5 * np.sin(2 * np.pi * hz * t + ph)))                  # noqa: E731  (hz * 2,4 inteiro: emenda)
        T = ctx.L / SR
        air = _ring(m.loop_of(m.clip("vento_0075", 3.0, 3.4), T), 180, 1500)
        gravel = _ring(m.loop_of(m.clip("esmaga_0083", 0.4, 3.0), T), 170, 1800)
        rock = _ring(m.loop_of(m.punch(m.clip("chocalho_0015", 0.3, 3.1), -6), T), 700, 5000)
        d.put(0, turn(air, 7.5, 0.35), 0)
        d.put(0, turn(gravel, 7.5, 0.6, 0.6), 0)
        d.put(0, turn(rock, 7.5, 0.6, 1.2), -7)
        return d.mix(low=120, soften=3)
    if kind == "pierce":                                   # entra e já saiu: estalo, pancada surda, ar que segue, lascas
        crack, at = (("racha_0015", 0.94), ("racha_0002", 1.01), ("racha_0015", 0.02), ("pedra_0012", 0.0))[v % 4]
        d.put(0, _stone(ctx, crack, 0.17, 0.92, start=at, length=0.35), 0, (500, 7000), 0.04)
        d.put(0, _stone(ctx, m.pick(ctx, ("sopro_0059", "sopro_0057", "sopro_0060", "sopro_0058")), 0.17, 0.85), 1, (130, 1500))
        d.put(0, _stone(ctx, PASSOS[v % 4][0], 0.12, 0.85, start=PASSOS[v % 4][1]), -1, (220, 2500))
        d.put(0.012, _fast_in(m.clip(m.pick(ctx, ("sopro_0071", "sopro_0109", "sopro_0091", "sopro_0108"))), 0.015), -6, (400, 4000), 0.08)
        d.put(0.04, _shower(ctx, grit, 1.0, 0.02, 0.35), -9, (900, 7000), 0.05)
        return d.mix(0.5, 0.6, 95, glue=0.8, soften=3)
    if kind in ("hit", "body"):
        block = kind == "hit"
        crack, at = (("racha_0002", 1.01), ("racha_0015", 0.94), ("racha_0002", 1.01), ("racha_0015", 0.045))[v % 4]
        base, start = BLOCOS[v % 2]
        d.put(0, _stone(ctx, m.pick(ctx, ("pedra_0012", "pedra_0002", "pedra_0016", "pedra_0001")), 0.14, 0.88), -1 if block else -5, (1100, 8000), 0.05)
        d.put(0, _stone(ctx, base, 0.42 if block else 0.24, 0.9, -4, start=start, length=0.55), 3 if block else 1, (90, 1500), 0.06)
        d.put(0.006, _stone(ctx, crack, 0.36 if block else 0.2, (0.85, 0.9, 0.76, 0.82)[v % 4], start=at, length=0.6), 3 if block else -2, (280, 6500), 0.08)
        if block:                                          # 150 a 400 ms de material quebrando, e a chuva
            slow, sat = (("racha_0023", 1.40), ("racha_0023", 0.66), ("racha_0023", 1.02), ("racha_0023", 2.02))[v % 4]
            d.put(0.07, m.punch(m.shape(m.clip(slow, sat, 0.5), [(0, 0.1), (0.06, 1), (0.2, 0.6), (0.48, 0)]), -7), -7, (200, 5000), 0.08)
            d.put(0.0, _stone(ctx, ("pancada_0169", "pancada_0178")[v % 2], 0.3, 0.9), -3, (75, 420))
            d.put(0.09, _shower(ctx, grit, 0.88, 0.03, 0.75), -9, (500, 6500), 0.12)
            d.put(0.34, _shower(ctx, ("pedra_0015", "pedra_0013", "pedra_0017", "pedra_0009")[v % 4], 0.85, 0.05, 0.8), -14, (300, 5500), 0.12)
            return d.mix(0.9, 0.6, 72, glue=1.0, soften=3)
        #  no corpo: pano e carne abafam o contato, a pedra trinca por dentro
        d.put(0, _stone(ctx, m.pick(ctx, ("sopro_0059", "sopro_0060", "sopro_0057", "sopro_0058")), 0.2, 0.8, -4), 1, (110, 1100))
        d.put(0, m.decay(_hit(m.clip(m.pick(ctx, ("objeto_0033", "objeto_0034")))), 0.24), -4, (150, 2600))
        d.put(0.1, _stone(ctx, ("racha_0012", "racha_0012", "pedra_0014", "pedra_0009")[v % 4], 0.3, 0.8, start=(1.42, 1.02, 0.18, 0.1)[v % 4], length=0.4), -8, (400, 5000), 0.05)
        d.put(0.13, _shower(ctx, grit, 0.95, 0.03, 0.45), -12, (800, 6000), 0.06)
        return d.mix(0.6, 0.5, 80, glue=1.0, soften=3)
    #  esfarela: já começa partindo; os pedaços diminuem da cauda à ponta
    first, second, last = (("pedra_0015", "pedra_0009", "pedra_0010"), ("pedra_0017", "pedra_0015", "pedra_0013"), ("pedra_0009", "pedra_0017", "pedra_0010"))[v % 3]
    d.put(0, _stone(ctx, first, 0.8, 0.8, -4), 0, (220, 4500), 0.06)
    d.put(0.16, _shower(ctx, second, 0.92, 0.02, 0.7), -3, (350, 5500), 0.06)
    d.put(0.36, _shower(ctx, last, 1.05, 0.04, 0.6), -7, (700, 7000), 0.08)
    d.put(0, m.shape(m.clip(("passos_0036", "passos_0034", "passos_0040")[v % 3]), [(0, 1), (0.08, 0.8), (0.26, 0)]), -5, (180, 2500))              # o torrão que cede
    d.put(0.02, m.shape(m.clip("mar_0035", 0.35, 0.9), [(0, 0), (0.1, 1), (0.4, 0.6), (0.88, 0)]), -14, (900, 6000))                              # areia
    return d.mix(0.6, 0.6, 120, glue=0.5, soften=3)


def _fast_in(x, seconds):
    """Ar: acha a subida e nasce em `seconds`, sem tapa nem espera."""
    x = _hit(x, 0.004, 0.18)
    n = min(len(x), int(seconds * SR))
    x[:n] *= np.linspace(0, 1, n) ** 1.5
    return x


def _ring(x, lo, hi):
    """Filtra um laço em círculo: filtrar o trecho solto deixava um degrau na emenda."""
    n = len(x)
    y = dsp.lowpass(dsp.highpass(np.tile(x, 3), lo, order=2), hi, order=2)
    return y[n:2 * n]
