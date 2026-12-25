"""Receita `champion_iai`: o Iai do Vão (`champion_iai_sheath/inhale/cut/weight/boom`), o momento-assinatura.

Identidade: a técnica do homem. Bainha (aço que entra e encaixa), o ar puxado para ele, silêncio, um corte seco de lâmina real, o peso
que cai junto e o baque que só chega depois, com pedra. A caixinha toca por cima: quase nada aqui é nota, e o 1 a 4 kHz fica contido
para as seis notas passarem. O corte é o único som da luta com ataque de 3 ms e cauda de aço; o peso é o único grave grande."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, take


@recipe("champion_iai", {"sheath": ("impact", 0.55, False), "inhale": ("impact", 0.36, False), "cut": ("impact", 0.9, False),
                         "weight": ("impact", 1.2, False), "boom": ("impact", 1.9, False)})
def champion_iai(ctx, kind="cut"):
    """A bainha, o ar, o corte, o peso e o baque."""
    d = m.Desk(ctx)
    if kind == "sheath":                                    # o aço corre para dentro (desembainhar ao contrário) e encaixa em 0,36 s
        d.put(0, rising(rev(take("espada_0027"), 0.30), 0.34, 0.2, 0.02), -3, (1500, 9000), 0.05)
        d.put(0, rising(rev(take("espada_0026"), 0.30), 0.34, 1.0, 0.02), -7, (500, 3500))
        d.put(0.34, m.decay(take("metal_0097"), 0.09), 0, (1200, 8000), 0.12)                   # a guarda bate na boca da bainha
        d.put(0.34, m.decay(take("pancada_0032"), 0.07), -6, (200, 1400))
        d.put(0.34, m.decay(take("pedra_0004"), 0.06), -9, (150, 900))
        return d.mix(0.7, 0.6, 140, soften=4)
    if kind == "inhale":                                    # o ar vai para ele; acaba antes do tick do corte
        d.put(0, rising(rev(seg("respiracao_0039", 0.45, 1.0), 0.36), 0.36, 1.8), 0, (250, 1700))
        d.put(0, rising(rev(take("sopro_0021"), 0.36), 0.36, 2.6), -12, (3000, 8000))
        d.put(0, rising(rev(take("sopro_0036"), 0.36), 0.36, 2.0), -1, (150, 900))
        d.put(0, rising(rev(take("espada_0014"), 0.30), 0.36, 3.0), -16, (5000, 10000))
        return d.mix(0.3, 0.5, 100)
    if kind == "cut":                                       # um só: o fio abre, o aço escuro fica
        d.put(0, m.punch(m.decay(m.onset(m.clip("espada_0023"), gate=0.5), 0.14), 4), 0, (2000, 11000), 0.10)
        d.put(0, m.punch(m.decay(take("sopro_0021"), 0.22), 3), -3, (900, 7000), 0.18)
        d.put(0, m.decay(take("espada_0009"), 0.34), -5, (1200, 9000), 0.15)
        d.put(0, m.decay(take("sopro_0163"), 0.4), 1, (150, 1800), 0.2)
        d.put(0, m.decay(take("pancada_0013"), 0.3), -3, (180, 1600), 0.1)
        d.put(0, m.decay(take("espada_0019"), 0.4), -5, (300, 2000), 0.2)
        d.put(0.035, m.decay(take("espada_0020"), 0.8), -6, (3000, 8000), 0.35)
        d.put(0.05, m.decay(peaked(take("sopro_0070"), 0.08, 0.7), 0.6), -5, (300, 2000), 0.35)
        return d.mix(1.4, 0.7, 120, glue=4.8, soften=3)
    if kind == "weight":                                    # junto do corte: o corpo da sala cede
        d.put(0, m.decay(take("pancada_0014"), 0.5), 0, (45, 400))
        d.put(0, m.decay(m.shift(take("pancada_0009"), -5, ctx.rng), 0.6), -2, (50, 500), 0.1)
        d.put(0, m.decay(take("pancada_0013"), 0.25), -3, (120, 1400))
        d.put(0, m.decay(take("tambor_0001"), 0.7), -6, (60, 800), 0.2)
        d.put(0.02, m.decay(seg("rasgo_0039", 0.1, 0.8), 0.7), -9, (200, 1600), 0.25)
        d.put(0.08, rev(take("sussurro_0007"), 0.55), -14, (400, 3500), 0.3)
        return d.mix(1.5, 0.45, 45, glue=1.0, soften=3)
    #  o baque atrasado: dois golpes, o chão racha e cai, a sala responde
    for t, db, st in ((0.0, 0, -3), (0.13, -3, -6)):
        d.put(t, m.decay(take("pancada_0014"), 0.5), db, (45, 350))
        d.put(t, m.decay(m.shift(take("pancada_0007"), st, ctx.rng), 0.4), db - 2, (90, 900), 0.2)
        d.put(t, m.punch(m.decay(take("pedra_0012" if t == 0 else "pedra_0013"), 0.3), 3), db - 5, (400, 5000), 0.2)
    d.put(0.10, m.decay(take("racha_0032"), 0.6), -9, (200, 3500), 0.2)
    d.put(0.20, m.shape(take("pedra_0017"), [(0, 1), (0.7, 0.5)]), -10, (500, 6000), 0.3)
    d.put(0.42, m.decay(take("pedra_0015"), 0.8), -14, (500, 5000), 0.4)
    d.put(0.02, m.decay(take("tambor_0001"), 1.0), -5, (50, 500), 0.35)
    return d.mix(2.0, 0.45, 45, glue=0.8, soften=2)


#  o Iai inteiro nos ticks reais (o 10 é a bainha; 53 o ar; 62 corte, peso e acerto; 68 o baque), com as notas e o coração
SEQUENCIA = [
    (10, "champion_iai_sheath", 1.4, 1.0, "champion_iai_sheath", 1.4, 1.0),
    (14, "champion_iai_1", 2.2, 1.0, "champion_iai_1", 2.2, 1.0), (19, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
    (24, "champion_iai_2", 2.2, 1.0, "champion_iai_2", 2.2, 1.0), (29, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
    (34, "champion_iai_3", 2.2, 1.0, "champion_iai_3", 2.2, 1.0), (39, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
    (44, "champion_iai_4", 2.2, 1.0, "champion_iai_4", 2.2, 1.0), (49, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
    (53, "champion_iai_5", 2.2, 1.0, "champion_iai_5", 2.2, 1.0), (53, "champion_iai_inhale", 1.2, 1.0, "champion_iai_inhale", 1.2, 1.0),
    (62, "champion_iai_6", 2.2, 1.0, "champion_iai_6", 2.2, 1.0), (62, "champion_iai_cut", 2.0, 1.0, "champion_iai_cut", 2.0, 1.0),
    (62, "champion_iai_weight", 2.0, 1.0, "champion_iai_weight", 2.0, 1.0), (62, "champion_hit", 0.5, 0.85, "champion_hit", 0.6, 0.85),
    (68, "champion_iai_boom", 2.0, 1.0, "champion_iai_boom", 2.0, 1.0),
]
