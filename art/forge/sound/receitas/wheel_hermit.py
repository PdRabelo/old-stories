"""Receita `wheel_hermit`: a voz do Ermitão-roda (sons `mob_wheel_hermit_*`).

Identidade: ele não tem garganta. A voz é **casca, junta e roda**: quitina seca batendo (cliques curtos e claros em 2 a 8 kHz), a casca oca da concha
(madeira batida, médio em 300 a 1500 Hz, sem anel), o eixo de madeira velha da roda (rangido de **atrito que gruda e solta**, em estalinhos, nunca um tom
que desliza), areia e seixo (grão seco) e, só na boca, uma espuma de bolhas moles. Casca é seca e oca; roda é madeira que range; o que é carne e dor é
sempre a espuma, curta. Nunca há nota nem canto.

Cada aviso tem o seu desenho, reconhecível sozinho: **areia que cresce e cala** = vai sair do chão (sai de perto); **correria de patas, estalo oco e dois
rangidos para trás** = vai rolar; **destrava, um só rangido** = a roda de volta (já fechado); **pinça que abre, rangendo, e cala** = pinçada; **dois tocs
ocos e silêncio** = fechou (e a casca fechada só faz um *tunc* seco, sem anel: não entrou). A rolada é grão e pancada de costela, a tontura é a roda
assentando em pancadas que se apertam.

Os gestos `bury` e `surface` (enterrar e sair sozinho) estão na receita mas **fora de `SOUNDS`**: o JSON do mob não tem campo para tocá-los. Quando
o Java ganhar um `rest_sound` e um som do `surface_anim`, basta pô-los em `mobs/wheel_hermit.py`.

Fica reservado aos parentes de carapaça (besouro-bigorna etc.): o estalo duplo de dois fechos, o metal na casca. O ermitão é madeira e osso, nunca ferro."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

#  casca oca: pancadas secas de madeira (cada gravação é uma casca diferente) e o corpo grave
KNOCKS = (("batida_0118", 0), ("batida_0118", 1), ("madeira_0094", 0), ("batida_0118", 2), ("madeira_0095", 0), ("batida_0118", 3))
#  quitina: cliques claros
CLICKS = (("chocalho_0019", 0), ("chocalho_0019", 1), ("esmaga_0035", 0), ("ferramenta_0074", 0), ("chocalho_0019", 3), ("esmaga_0035", 1),
          ("ferramenta_0074", 1), ("chocalho_0019", 5))
CRACKS = (("racha_0051", 0), ("racha_0051", 1), ("racha_0052", 0), ("racha_0051", 2), ("racha_0052", 1))
#  eixo de madeira velha: atrito que gruda e solta
CREAKS = (("rangido_0083", 0, 0.42), ("rangido_0083", 2, 0.5), ("rangido_0087", 1, 0.38), ("rangido_0083", 3, 0.55), ("rangido_0087", 3, 0.36),
          ("rangido_0087", 5, 0.4))
FROTH = (("gorgolejo_0017", 0), ("gorgolejo_0017", 1), ("gorgolejo_0017", 2), ("gorgolejo_0017", 3), ("gosma_0002", 0), ("gosma_0002", 1),
         ("gosma_0008", 0), ("gosma_0008", 1))
GRIT = ("passos_0126", "corrida_0017", "passos_0143", "passos_0203")          # grão seco de chão
#  acerto em carne e couro (frente) e peso de corpo (fundo): gravações diferentes por variante
FLESH = ("respingo_0071", "objeto_0033", "respingo_0064", "pancada_0046")
THUD = ("objeto_0023", "objeto_0025", "objeto_0027", "objeto_0024")
#  casca fechada: cinco gravações de madeira oca sem relação entre si (nunca o mesmo bloco duas vezes)
SHUT = ("madeira_0094", "madeira_0095", "batida_0113", "batida_0117", "batida_0119")
SANDY = "mar_0054"                                                         # passos em areia: o arrastar macio


def _h(pool, i, seconds=None):
    """O golpe `i` do `pool`: do ataque dele até o próximo, cortado em `seconds`."""
    name, k = pool[i % len(pool)][:2]
    hs = m.hits(name, 0.12, seconds)
    return m.onset(hs[k % len(hs)])


def _grit(ctx, step, start, seconds, attack=0.0):
    name = GRIT[(ctx.seed % 1000 + step) % len(GRIT)]
    return m.punch(m.clip(name, start, seconds), -9)


def _creak(pool_i, shape=None):
    name, k, sec = CREAKS[pool_i % len(CREAKS)]
    hs = m.hits(name, 0.12)
    x = hs[k % len(hs)]
    x = x[:int(sec * SR)]
    return m.shape(x, shape or [(0, 0), (0.02, 1), (sec * 0.6, 0.7), (sec, 0)])


def _scrabble(d, ctx, t0, t1, count, db, accel=1.5, step=0, band=(1800, 9000)):
    """Patas de caranguejo: cliques de quitina que se apertam (ou abrem) entre `t0` e `t1`."""
    rng = ctx.child(f"scr{t0}").rng
    ts = t0 + (t1 - t0) * (np.linspace(0, 1, count) ** accel)
    for i, t in enumerate(ts):
        c = _h(CLICKS, ctx.seed % 1000 + step + i * 3, 0.07)
        d.put(float(t), m.decay(c, 0.05), db + float(rng.uniform(-3, 1.5)), band)


SQUASH = {"pinch": (-30, 6.0, 1.2), "pinch_hit": (-26, 5.0, 0.8), "guard_hit": (-30, 6.0, 1.2), "roll_hit": (-24, 4.0, 0.6), "emerge_hit": (-24, 4.0, 0.6),
          "hurt": (-24, 4.0, 0.6), "emerge_burst": (-24, 3.0, 0.4), "roll_end": (-24, 3.0, 0.4), "guard_enter": (-24, 3.0, 0.4), "roll_warn": (-24, 3.0, 0.4),
          "counter_warn": (-24, 3.0, 0.4), "pinch_warn": (-24, 3.0, 0.4), "death": (-24, 3.0, 0.4)}


def _squash(x, threshold, ratio, drive):
    """Compressor rápido e saturação leve, depois do mix: mais corpo para o mesmo pico."""
    p = np.abs(x).max() + 1e-9
    y = dsp.compress(x / p, threshold, ratio, 0.0015, 0.07, 0.0)
    y = dsp.soft(y / (np.abs(y).max() + 1e-9), drive) * p
    return y


@recipe("wheel_hermit", {"ambient": ("ambient", 0.9, False), "pinch_warn": ("impact", 0.44, False), "pinch": ("impact", 0.36, False),
                          "pinch_hit": ("impact", 0.36, False), "roll_warn": ("impact", 0.66, False), "counter_warn": ("impact", 0.5, False),
                          "roll_run": ("impact", 0.86, False), "roll_hit": ("impact", 0.45, False), "roll_end": ("impact", 1.25, False),
                          "emerge_warn": ("impact", 0.72, False), "emerge_burst": ("impact", 0.95, False), "emerge_hit": ("impact", 0.45, False),
                          "guard_enter": ("impact", 0.72, False), "guard_hit": ("impact", 0.32, False), "hurt": ("impact", 0.55, False),
                          "death": ("impact", 1.9, False), "bury": ("impact", 1.9, False), "surface": ("impact", 1.6, False)})
def wheel_hermit(ctx, kind="roll_run"):
    x = _core(ctx, kind)
    if kind in SQUASH:                                     # a crista de um clique de quitina não pode mandar no volume: segura o pico, o corpo sobe
        x = _squash(x, *SQUASH[kind])
    return x


def _core(ctx, kind):
    """`ambient` vida mansa. `pinch_warn`/`pinch`/`pinch_hit` a pinçada. `roll_warn`/`counter_warn`/`roll_run`/`roll_hit`/`roll_end` a roda.
    `emerge_warn`/`emerge_burst`/`emerge_hit` o bote da areia. `guard_enter`/`guard_hit` a concha fechada. `hurt`, `death`, `bury`, `surface`."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    low = 90
    if kind == "ambient":                                  # quatro gestos de bicho calmo: nunca um aviso
        g = v % 4
        if g == 0:                                         # limpa a antena: cliques miúdos e uma bolha
            _scrabble(d, ctx, 0.0, 0.3, 3, -8, 1.0, v)
            d.put(0.46, m.decay(_h(FROTH, v, 0.2), 0.12), -9, (300, 5000))
        elif g == 1:                                       # remexe seixos e a roda assenta rangendo de leve
            d.put(0, m.shape(m.clip("mar_0035", 0.1 + 0.2 * (v % 3), 0.55), [(0, 0), (0.05, 1), (0.3, 0.6), (0.55, 0)]), -2, (500, 6000))
            d.put(0.3, _creak(v + 1, [(0, 0), (0.05, 1), (0.25, 0.5), (0.36, 0)]), -9, (250, 3000))
        elif g == 2:                                       # belisca a areia e leva à boca: dois toques e a espuma
            for i, t in enumerate((0.0, 0.16)):
                d.put(t, m.decay(_h(KNOCKS, v + 2 * i, 0.1), 0.07), -6 - 2 * i, (200, 3500))
            d.put(0.34, m.decay(_h(FROTH, v + 4, 0.25), 0.15), -8, (300, 5000))
            d.put(0.5, m.decay(_h(FROTH, v + 5, 0.25), 0.1), -12, (300, 5000))
        else:                                              # as peças da boca mastigam: duas bolhas moles e um clique
            d.put(0, m.decay(_h(FROTH, v + 6, 0.3), 0.18), -7, (300, 5000))
            d.put(0.2, m.decay(_h(FROTH, v + 7, 0.3), 0.14), -9, (300, 5000))
            d.put(0.33, m.decay(_h(CLICKS, v + 1, 0.07), 0.05), -10, (1800, 8000))
        return d.mix(0.4, 0.6, 140)
    if kind == "pinch_warn":                               # a pinça abre rangendo; cala aos 0,40 s: o estalo vem no tick 12
        d.put(0, _creak(v, [(0, 0), (0.015, 1), (0.2, 0.8), (0.36, 0.3), (0.4, 0)]), 0, (250, 4500))
        d.put(0.0, m.decay(_h(CLICKS, v, 0.07), 0.05), -5, (1800, 9000))
        d.put(0.17, m.decay(_h(CLICKS, v + 3, 0.07), 0.05), -8, (1800, 9000))
        d.put(0.31, m.shape(_h(FROTH, v + 2, 0.12), [(0, 0), (0.01, 1), (0.08, 0)]), -14, (400, 4500))   # o fôlego da boca
        return d.mix(0.4, 0.6, low, soften=1)
    if kind == "pinch":                                    # dois dedos de quitina se fecham e esmagam: estalo, casca moendo por ~130 ms, corpo oco
        d.put(0, m.punch(m.decay(_h(CRACKS, v, 0.16), 0.1), -6), -8, (1400, 7000), 0.03)
        crush = m.shape(m.clip(("esmaga_0036", "esmaga_0035", "esmaga_0040", "esmaga_0041")[v % 4], 0.0, 0.26), [(0, 0), (0.004, 1), (0.12, 0.85), (0.2, 0)])
        d.put(0.006, m.punch(crush, -5), 2, (300, 3600))                      # a casca moendo
        d.put(0.0, m.decay(_h(KNOCKS, v + 1, 0.25), 0.17), 1, (250, 3200))
        d.put(0.014, m.decay(_h(CLICKS, v + 2, 0.1), 0.06), -12, (2000, 8000))
        d.put(0.0, m.punch(m.decay(_h((("pancada_0099", 0),), 0, 0.25), 0.15), -4), -3, (90, 520))
        return d.mix(0.3, 0.6, low, soften=1)
    if kind == "pinch_hit":                                # a pinça fecha em carne e couro: pancada macia na frente, a casca estala atrás
        fl = m.punch(m.decay(m.onset(m.clip(FLESH[v % 4], 0.0, 0.3)), 0.18), -3)
        d.put(0, fl, 1, (200, 4500))
        th = m.decay(m.onset(m.clip(THUD[(v + 2) % 4], 0.0, 0.4)), 0.2)
        d.put(0, th, -2, (70, 650))
        d.put(0.022, m.decay(_h(CRACKS, v + 3, 0.14), 0.08), -10, (1400, 7000))
        d.put(0.03, m.shape(m.clip(("esmaga_0035", "esmaga_0036", "esmaga_0040", "esmaga_0041")[(v + 1) % 4], 0.05, 0.12), [(0, 0), (0.01, 1), (0.1, 0)]), -8, (600, 7500))
        return d.mix(0.3, 0.6, 70, soften=1)
    if kind == "roll_warn":                                # correria de patas, o estalo oco do fecho, e dois rangidos da roda indo para trás; cala aos 0,62 s (rolada no 0,80)
        _scrabble(d, ctx, 0.0, 0.26, 8, -4, 1.5, v)
        d.put(0.29, m.decay(_h(KNOCKS, v + 4, 0.2), 0.12), -1, (150, 3500))
        d.put(0.29, m.decay(_h((("pancada_0099", 0),), 0, 0.22), 0.14), -7, (80, 450))
        d.put(0.27, m.shape(_grit(ctx, 0, 0.2, 0.3), [(0, 0), (0.03, 1), (0.22, 0)]), -9, (400, 5000))
        for i, t in enumerate((0.40, 0.52)):               # a roda balança para trás duas vezes
            d.put(t, _creak(v + i * 2 + 1, [(0, 0), (0.02, 1), (0.09, 0.6), (0.12, 0)]), -3 - i, (250, 3500))
            d.put(t + 0.04, m.decay(_h(KNOCKS, v + 5 + i, 0.14), 0.08), -7, (150, 2500))
            d.put(t, m.shape(_grit(ctx, i + 1, 0.4 + 0.3 * i, 0.15), [(0, 0), (0.03, 1), (0.11, 0)]), -10, (500, 5500))
        return d.mix(0.4, 0.6, 80, soften=1)
    if kind == "counter_warn":                             # já fechado: destrava (dois toques), um só rangido para trás; cala aos 0,45 s
        d.put(0, m.decay(_h(CLICKS, v + 3, 0.08), 0.05), -3, (1600, 9000))
        d.put(0.05, m.decay(_h(KNOCKS, v + 1, 0.12), 0.07), -3, (200, 3500))
        d.put(0.14, _creak(v + 3, [(0, 0), (0.02, 1), (0.22, 0.8), (0.3, 0)]), -1, (250, 3500))
        d.put(0.16, m.shape(_grit(ctx, 2, 0.1, 0.3), [(0, 0), (0.04, 1), (0.28, 0)]), -9, (500, 5500))
        d.put(0.36, m.decay(_h(KNOCKS, v + 5, 0.1), 0.06), -6, (150, 2500))
        return d.mix(0.3, 0.6, 80, soften=1)
    if kind == "roll_run":                                 # a roda na areia: grão, uma pancada de costela por volta (2,5 por segundo), um rangido ao fundo
        x = _grit(ctx, 0, 0.3 + 0.5 * (v % 4), 0.9)
        d.put(0, m.shape(x, [(0, 0.8), (0.04, 0.8), (0.72, 0.6), (0.84, 0)]), -3, (350, 7000))
        d.put(0, m.shape(m.clip(SANDY, 1.0 + 1.5 * (v % 3), 0.9), [(0, 0.6), (0.06, 1), (0.74, 0.8), (0.85, 0)]), -4, (90, 1800))
        for i, t in enumerate((0.0, 0.4, 0.74)):
            d.put(t, m.decay(_h(KNOCKS, v + i * 2, 0.16), 0.09), 5 if i == 0 else -6, (120, 3000))
            d.put(t, m.decay(_h((("pancada_0099", 0),), 0, 0.2), 0.1), -2 if i == 0 else -13, (70, 400))
        d.put(0.22, _creak(v + 4, [(0, 0), (0.03, 1), (0.28, 0.6), (0.4, 0)]), -11, (250, 3200))
        return d.mix(0.3, 0.6, low, soften=1)
    if kind == "roll_hit":                                 # a roda passa por cima de alguém: madeira pesada, costela e areia batendo
        d.put(0, m.punch(m.decay(_h((("pancada_0099", 0),), 0, 0.3), 0.2), -3), 0, (70, 650))
        d.put(0, m.decay(_h(KNOCKS, v + 1, 0.2), 0.12), -2, (180, 3800))
        d.put(0.0, m.decay(_h((("chocalho_0061", 0), ("chocalho_0061", 3), ("chocalho_0061", 6)), v, 0.3), 0.2), -6, (300, 5000))
        d.put(0.01, m.shape(_grit(ctx, 3, 0.0, 0.4), [(0, 0), (0.02, 1), (0.3, 0)]), -8, (500, 6000))
        d.put(0.0, m.decay(_h(CRACKS, v + 4, 0.1), 0.06), -9, (1500, 8000))
        return d.mix(0.4, 0.6, 70, soften=1.5)
    if kind == "roll_end":                                 # a roda tomba de lado; assenta em pancadas que se apertam; o caranguejo sai tonto
        d.put(0, m.punch(m.decay(_h((("pancada_0099", 0),), 0, 0.4), 0.28), -3), 2, (65, 600))
        d.put(0, m.decay(_h(KNOCKS, v, 0.2), 0.14), 0, (160, 3500))
        d.put(0.0, m.shape(_grit(ctx, 1, 0.5, 0.5), [(0, 0), (0.02, 1), (0.45, 0)]), -9, (400, 6000))
        gaps = np.array([0.24, 0.20, 0.16, 0.12, 0.09, 0.065, 0.045])          # roda assentando: cada volta mais curta
        t = 0.0
        for i, g in enumerate(gaps):
            t += g
            d.put(t, m.decay(_h(KNOCKS, v + 2 + i, 0.1), 0.07 - 0.005 * i), -12 - 1.3 * i, (150, 3000))
        d.put(0.34, _creak(v + 2, [(0, 0), (0.03, 1), (0.25, 0.4), (0.38, 0)]), -12, (250, 3000))
        _scrabble(d, ctx, 0.78, 1.1, 5, -19, 0.8, v + 1)                       # sai tonto
        d.put(0.96, m.decay(_h(FROTH, v + 1, 0.25), 0.16), -13, (300, 5000))
        return d.mix(0.5, 0.6, 70, soften=1)
    if kind == "emerge_warn":                              # a areia cresce por baixo e cala aos 0,66 s: sair de perto
        sw = [(0, 0), (0.16, 0.35), (0.44, 0.8), (0.60, 1), (0.66, 0)]
        d.put(0, m.shape(m.clip(SANDY, 0.5 + 1.2 * (v % 4), 0.72), sw), -2, (80, 1700))
        d.put(0, m.shape(_grit(ctx, 2, 0.2, 0.72), sw), -7, (400, 6000))
        for t, i in ((0.1, 0), (0.28, 1), (0.5, 2)):
            d.put(t, m.decay(_h(FROTH, v + i * 2, 0.2), 0.1), -10 + 2 * i, (300, 4500))
        d.put(0.2, _creak(v + 1, [(0, 0), (0.03, 1), (0.25, 0.5), (0.38, 0)]), -8, (250, 2600))
        d.put(0.46, _creak(v + 4, [(0, 0), (0.03, 1), (0.2, 0.5), (0.3, 0)]), -6, (250, 2800))
        return d.mix(0.4, 0.6, 70)
    if kind == "emerge_burst":                             # a areia estoura, a concha estala e as pinças sobem
        d.put(0, m.punch(m.shape(_grit(ctx, 0, 0.1, 0.5), [(0, 0), (0.008, 1), (0.14, 0.5), (0.5, 0)]), -2), -4, (250, 8000))
        d.put(0, m.punch(m.decay(_h((("pancada_0099", 0),), 0, 0.3), 0.2), -3), -2, (65, 550))
        d.put(0.0, m.decay(_h(KNOCKS, v + 3, 0.2), 0.1), -3, (200, 3500))
        d.put(0.03, m.decay(_h(CRACKS, v, 0.12), 0.07), -6, (1400, 8500))
        _scrabble(d, ctx, 0.07, 0.22, 4, -16, 1.0, v + 2)
        d.put(0.08, m.shape(m.clip("pedra_0010", 0.0, 0.7), [(0, 0), (0.05, 1), (0.6, 0.2), (0.7, 0)]), -10, (600, 7500))        # chuva de areia
        d.put(0.3, m.shape(m.clip(SANDY, 0.4 + 0.9 * (v % 3), 0.6), [(0, 0), (0.1, 1), (0.6, 0)]), -12, (100, 1800))
        return d.mix(0.5, 0.6, 70, soften=1)
    if kind == "emerge_hit":                               # areia e casca na cara
        d.put(0, m.punch(m.shape(_grit(ctx, 1, 0.3, 0.4), [(0, 0), (0.005, 1), (0.2, 0.6), (0.4, 0)]), -3), 0, (300, 6500))
        d.put(0, m.punch(m.decay(_h((("pancada_0099", 0),), 0, 0.3), 0.2), -3), -1, (80, 700))
        d.put(0.0, m.decay(_h(CLICKS, v + 4, 0.1), 0.06), -8, (1800, 8500))
        return d.mix(0.3, 0.6, 80, soften=1)
    if kind == "guard_enter":                              # patas recolhem, a pinça tampa a boca: toc, toc, e a roda assenta sem mais nada
        _scrabble(d, ctx, 0.0, 0.14, 6, -6, 1.0, v)
        d.put(0.17, m.decay(_h(KNOCKS, v + 4, 0.2), 0.14), 0, (150, 3500))
        d.put(0.17, m.decay(_h((("pancada_0099", 0),), 0, 0.2), 0.11), -8, (80, 450))
        d.put(0.265, m.decay(_h(KNOCKS, v + 1, 0.18), 0.1), -2, (200, 4000))
        d.put(0.265, m.decay(_h(CRACKS, v + 3, 0.1), 0.05), -9, (1500, 8000))
        d.put(0.33, m.shape(_grit(ctx, 3, 0.7, 0.3), [(0, 0), (0.03, 1), (0.28, 0)]), -12, (500, 5500))
        d.put(0.44, _creak(v + 2, [(0, 0), (0.04, 1), (0.2, 0.4), (0.3, 0)]), -14, (250, 2600))
        return d.mix(0.4, 0.6, 80, soften=1)
    if kind == "guard_hit":                                # pancada na casca fechada: oca, seca, sem anel e sem carne. "Não entrou"
        name = SHUT[v % len(SHUT)]
        hs = m.hits(name, 0.12, 0.25)
        x = dsp.lowpass(m.onset(hs[0]), 3000, order=2)
        d.put(0, m.punch(m.decay(x, 0.12 + 0.015 * (v % 3)), -2), 0, (140, 3200))
        d.put(0.0, m.decay(dsp.lowpass(m.onset(hs[0]), 1100, order=2), 0.2), -2, (110, 1100))          # o oco da casca, mais longo
        d.put(0.004, m.decay(_h((("pancada_0099", 0),), 0, 0.25), 0.14), -5, (90, 380))
        d.put(0.0, m.decay(_h(CLICKS, v + 5, 0.07), 0.04), -22, (1800, 7000))
        return d.mix(0.2, 0.6, 90)
    if kind == "hurt":                                     # estala a quitina, a junta chia, a boca solta espuma; recolhe
        d.put(0, m.punch(m.decay(_h(CRACKS, v + 1, 0.15), 0.08), -3), 3, (1400, 9000))
        d.put(0, m.decay(_h(KNOCKS, v + 2, 0.15), 0.09), -3, (200, 3500))
        d.put(0.02, _creak(v + 3, [(0, 0), (0.015, 1), (0.14, 0.5), (0.22, 0)]), -7, (250, 4200))
        d.put(0.06, m.decay(_h(FROTH, v, 0.3), 0.15), -5, (300, 5000))
        d.put(0.1, m.decay(_h(FROTH, v + 4, 0.2), 0.1), -9, (300, 5000))
        _scrabble(d, ctx, 0.2, 0.34, 4, -15, 1.0, v)
        d.put(0.3, m.decay(_h(KNOCKS, v + 5, 0.1), 0.07), -18, (200, 3000))
        return d.mix(0.4, 0.6, 90, soften=1)
    if kind == "death":                                    # a casca racha, a espuma sai, as patas desabam, a roda assenta rangendo e a areia escorre
        d.put(0, m.punch(m.decay(_h((("esmaga_0035", 0), ("esmaga_0035", 1)), v, 0.3), 0.18), -2), 0, (900, 9000))
        d.put(0.01, m.decay(_h(CRACKS, v + 2, 0.15), 0.1), -2, (1300, 9000))
        d.put(0.04, m.punch(m.decay(_h((("pancada_0099", 0),), 0, 0.4), 0.25), -3), -2, (65, 600))
        d.put(0.05, m.decay(_h(KNOCKS, v + 3, 0.2), 0.14), -3, (150, 3500))
        d.put(0.12, m.shape(m.clip("chocalho_0013", 0.4 + 0.6 * (v % 2), 0.9), [(0, 0), (0.02, 1), (0.4, 0.6), (0.9, 0)]), -9, (800, 8000))
        for t, i in ((0.3, 0), (0.5, 4), (0.78, 1), (1.05, 5)):
            d.put(t, m.decay(_h(FROTH, v + i, 0.35), 0.2), -8 - 0.01 * t * 100, (300, 5000))
        d.put(0.45, _creak(v + 1, [(0, 0), (0.04, 1), (0.3, 0.6), (0.5, 0)]), -8, (250, 3000))
        d.put(0.7, _creak(v + 4, [(0, 0), (0.04, 1), (0.28, 0.4), (0.4, 0)]), -12, (250, 3000))
        d.put(0.55, m.shape(m.clip("pedra_0010", 0.0, 0.7), [(0, 0), (0.05, 1), (0.5, 0.3), (0.7, 0)]), -11, (500, 7000))
        d.put(1.0, m.shape(m.clip(SANDY, 1.0 + 1.2 * (v % 3), 0.8), [(0, 0), (0.1, 1), (0.8, 0)]), -14, (90, 1800))
        d.put(1.3, m.decay(_h(KNOCKS, v + 2, 0.1), 0.06), -16, (150, 2500))
        d.put(1.42, m.decay(_h(KNOCKS, v + 4, 0.1), 0.05), -19, (150, 2500))
        return d.mix(0.6, 0.6, 70, soften=1)
    if kind == "bury":                                     # cava dos dois lados, a roda afunda em três trancos, e a areia cobre
        for i in range(7):
            t = 0.05 + 0.17 * i + 0.01 * (i % 2)
            x = m.clip(GRIT[(v + i) % len(GRIT)], 0.3 * i + 0.2, 0.2)
            d.put(t, m.shape(x, [(0, 0), (0.02, 1), (0.1, 0.5), (0.2, 0)]), -3 - 1.5 * (i % 2), (400, 6500))
            d.put(t, m.decay(_h(CLICKS, v + i * 2, 0.07), 0.04), -10, (1800, 8000))
        for i, t in enumerate((0.5, 0.92, 1.28)):
            d.put(t, m.decay(_h(KNOCKS, v + i * 2, 0.15), 0.09), -5 - 1.5 * i, (150, 3000))
            d.put(t - 0.03, _creak(v + i * 2, [(0, 0), (0.03, 1), (0.2, 0.4), (0.3, 0)]), -9 - i, (250, 3000))
        d.put(1.3, m.shape(m.clip("pedra_0010", 0.0, 0.6), [(0, 0), (0.04, 1), (0.5, 0.2), (0.6, 0)]), -9, (500, 7000))
        d.put(1.1, m.shape(m.clip(SANDY, 0.5 + 1.0 * (v % 3), 0.7), [(0, 0), (0.1, 1), (0.7, 0)]), -9, (90, 1800))
        d.put(1.55, m.decay(_h(FROTH, v + 2, 0.2), 0.1), -14, (300, 5000))
        return d.mix(0.5, 0.6, 70)
    #  surface: a areia escorre da concha, a roda range ao se soltar, os olhos e as patas saem
    d.put(0, m.shape(m.clip(SANDY, 0.5 + 1.1 * (v % 3), 1.0), [(0, 0), (0.25, 1), (0.7, 0.7), (1.0, 0)]), -3, (80, 1800))
    d.put(0.1, m.shape(_grit(ctx, 1, 0.2, 0.9), [(0, 0), (0.2, 1), (0.9, 0)]), -8, (500, 6500))
    d.put(0.45, _creak(v + 2, [(0, 0), (0.04, 1), (0.28, 0.5), (0.42, 0)]), -4, (250, 3000))
    d.put(0.62, m.decay(_h(KNOCKS, v + 1, 0.12), 0.07), -6, (150, 3000))
    _scrabble(d, ctx, 0.85, 1.15, 5, -17, 1.0, v)
    d.put(1.2, m.decay(_h(FROTH, v + 3, 0.2), 0.12), -11, (300, 5000))
    return d.mix(0.5, 0.6, 70)


#  para `lote conjunto`: um encontro típico, do bote à morte. (tick, som novo, volume, tom, som de hoje, volume, tom)
SEQUENCIA = [
    (0, "mob_wheel_hermit_ambient", 0.7, 1.0, "minecraft:entity.armadillo.peek", 0.8, 1.5),
    (60, "mob_wheel_hermit_emerge_warn", 1.0, 1.0, "minecraft:entity.armadillo.peek", 1.2, 0.8),
    (75, "mob_wheel_hermit_emerge_burst", 1.0, 1.0, "minecraft:block.bamboo_wood.break", 1.3, 1.3),
    (75, "mob_wheel_hermit_emerge_hit", 0.9, 1.0, "minecraft:entity.player.attack.crit", 0.9, 1.0),
    (120, "mob_wheel_hermit_pinch_warn", 0.9, 1.0, "minecraft:block.bamboo.hit", 1.2, 1.5),
    (132, "mob_wheel_hermit_pinch", 1.0, 1.0, "minecraft:block.bamboo_wood.break", 1.2, 1.5),
    (132, "mob_wheel_hermit_pinch_hit", 0.9, 1.0, "minecraft:entity.player.attack.crit", 0.8, 1.2),
    (160, "mob_wheel_hermit_hurt", 0.9, 1.0, "minecraft:entity.armadillo.hurt_reduced", 1.0, 1.1),
    (190, "mob_wheel_hermit_guard_enter", 1.0, 1.0, "minecraft:entity.armadillo.roll", 1.2, 0.9),
    (200, "mob_wheel_hermit_guard_hit", 0.9, 1.0, "minecraft:block.decorated_pot.hit", 1.2, 0.6),
    (210, "mob_wheel_hermit_guard_hit", 0.9, 1.0, "minecraft:block.decorated_pot.hit", 1.2, 0.6),
    (220, "mob_wheel_hermit_guard_hit", 0.9, 1.0, "minecraft:block.decorated_pot.hit", 1.2, 0.6),
    (250, "mob_wheel_hermit_counter_warn", 1.0, 1.0, "minecraft:entity.armadillo.unroll_start", 1.2, 0.7),
    (260, "mob_wheel_hermit_roll_run", 1.0, 1.0, "minecraft:block.sand.step", 1.1, 0.75),
    (260, "mob_wheel_hermit_roll_hit", 1.0, 1.0, "minecraft:entity.armadillo.land", 1.3, 0.7),
    (292, "mob_wheel_hermit_roll_end", 1.0, 1.0, "minecraft:block.stone.hit", 1.0, 0.6),
    (360, "mob_wheel_hermit_roll_warn", 1.0, 1.0, "minecraft:entity.armadillo.roll", 1.2, 0.8),
    (376, "mob_wheel_hermit_roll_run", 1.0, 1.0, "minecraft:block.sand.step", 1.1, 0.75),
    (410, "mob_wheel_hermit_hurt", 0.9, 1.0, "minecraft:entity.armadillo.hurt_reduced", 1.0, 1.1),
    (450, "mob_wheel_hermit_death", 1.0, 1.0, "minecraft:entity.turtle.egg_break", 1.2, 0.6),
]
