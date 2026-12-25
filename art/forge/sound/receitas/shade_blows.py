"""Receita `shade_blows`: a matéria dos golpes da sombra (`shade_*` do efeito 10 do Campeão).

Identidade: pano pesado, pedra e vidro, sem voz. O arrasto no chão é sempre o mesmo gesto (pano e pó que correm e **param seco** antes do
golpe); cada golpe tem a sua matéria: pedra (talho), osso (mordida), corda (garra), ar (grito), pano (varrida e mergulho), lâmina e pedra
(Eco), vidro (racha). As bocas dela são `mob_champion_shade_*` e tocam por cima; por isso nada aqui sussurra nem respira alto."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, steady, take

_K = {"creep": 0.62, "cleave": 1.1, "bite": 0.8, "snatch": 0.75, "inhale": 0.75, "burst": 1.5, "lash": 0.85, "dive": 0.8, "mark": 0.6,
      "fall": 0.75, "crack": 0.9, "limp": 1.3, "unfurl": 1.7}
WHIP = ("sopro_0038", "sopro_0039", "sopro_0101")
ROCK = ("pedra_0012", "pedra_0013", "pedra_0009")
CLOTH = ("objeto_0034", "objeto_0033", "sopro_0089")


@recipe("shade_blows", {k: ("impact", s, False) for k, s in _K.items()})
def shade_blows(ctx, kind="creep"):
    """Golpes da sombra: `creep` e `mark` param em 0,60; `inhale` em 0,75; `unfurl` estala em 0,80; o resto bate em 0."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "creep":                                     # pano pesado puxado na pedra, com o pó correndo junto
        run = [(0, 0.15), (0.12, 0.6), (0.3, 0.55), (0.5, 1.0), (0.57, 0.9), (0.6, 0)]
        d.put(0, m.shape(seg("esmaga_0083", 0.35 + 0.31 * v, 0.62), run), 0, (350, 3600))
        d.put(0, m.shape(seg("ferramenta_0058", 0.2 + 0.23 * v, 0.62), run), -5, (300, 3000), 0.08)
        for i, t in enumerate((0.0, 0.17, 0.33)):
            d.put(t, m.decay(take(CLOTH[(v + i) % 3]), 0.2), -6 + i, (150, 1800))
        return d.mix(0.2, 0.4, 130, soften=3)
    if kind == "mark":                                      # curto e seco: um risco na pedra e o fio que se arma
        run = [(0, 0.8), (0.08, 0.35), (0.4, 0.6), (0.57, 1.0), (0.6, 0)]
        d.put(0, m.decay(take(("pancada_0042", "pancada_0043", "talher_0093")[v % 3]), 0.25), 0, (500, 4500), 0.12)
        d.put(0, m.shape(seg("ferramenta_0058", 0.3 + 0.2 * v, 0.6), run), -5, (500, 3800), 0.1)
        d.put(0, m.shape(rev(steady("vidro_0029", 0.6)), [(0, 0.05), (0.5, 0.6), (0.57, 1), (0.6, 0)]), -9, (1800, 7500), 0.1)
        return d.mix(0.3, 0.4, 200, soften=3)
    if kind == "cleave":
        d.put(0, m.punch(m.decay(take(ROCK[v % 3]), 0.4), 3), 0, (220, 5200), 0.15)
        d.put(0, m.decay(take("pancada_0014"), 0.3), -2, (60, 480))
        d.put(0, m.decay(take(("espada_0021", "espada_0023", "espada_0022")[v % 3]), 0.25), -7, (1500, 7000), 0.2)
        d.put(0.02, m.decay(take("estilhaco_0046"), 0.35), -8, (1500, 9000), 0.2)
        d.put(0.03, m.shape(seg("racha_0032", 0.2 + 0.3 * v, 0.8), [(0, 1), (0.25, 0.5), (0.7, 0)]), -5, (150, 2600), 0.2)
        for i, t in enumerate((0.22, 0.37, 0.49)):
            d.put(t, m.decay(take(("pedra_0016", "pedra_0010", "pedra_0022")[(i + v) % 3]), 0.2), -13 - 2 * i, (900, 6000), 0.25)
        return d.mix(0.9, 0.6, 60, glue=2.6, soften=3)
    if kind == "bite":                                      # osso que fecha, e um fio de vidro que é puxado para longe
        d.put(0, m.punch(m.decay(take(("racha_0018", "racha_0067", "racha_0007")[v % 3]), 0.18), 2), 0, (350, 5500), 0.1)
        d.put(0, m.decay(take(("pancada_0013", "pancada_0001", "pancada_0015")[v % 3]), 0.18), -3, (120, 900))
        d.put(0.04, m.shape(seg("rasgo_0016", 0.1 + 0.1 * v, 0.5), [(0, 0.6), (0.1, 1), (0.42, 0)]), -8, (900, 6000), 0.2)
        d.put(0.05, m.shape(rev(steady("vidro_0029", 0.6)), [(0, 0.2), (0.3, 0.8), (0.55, 0)]), -10, (1600, 7000), 0.3)
        return d.mix(0.8, 0.6, 110, glue=1.8, soften=3)
    if kind == "snatch":                                    # quatro cordas que estalam quase juntas, fecham e puxam
        for i, t in enumerate((0.0, 0.018, 0.034, 0.055)):
            d.put(t, m.decay(peaked(take(WHIP[(v + i) % 3]), 0.02, 0.35), 0.22, 0.01), -1 - i, (250, 5500), 0.12)
        d.put(0.10, m.punch(m.decay(take(("racha_0018", "racha_0007", "racha_0037")[v % 3]), 0.12), 2), -4, (500, 5500), 0.12)
        d.put(0.12, m.shape(seg("rangido_0048", 0.7 + 0.3 * v, 0.5), [(0, 1), (0.2, 0.8), (0.42, 0)]), -4, (200, 2600), 0.1)
        d.put(0.12, m.shape(seg("esmaga_0083", 0.5 + 0.2 * v, 0.5), [(0, 0.8), (0.25, 1), (0.45, 0)]), -8, (400, 3500))
        d.put(0.1, m.decay(take("objeto_0034"), 0.2), -4, (150, 1600))
        return d.mix(0.5, 0.5, 120, glue=2.0, soften=3)
    if kind == "inhale":                                    # o salão puxado para dentro: ar e pó, sem boca
        up = [(0, 0.05), (0.3, 0.3), (0.6, 0.85), (0.72, 1.0), (0.75, 0)]
        d.put(0, m.shape(steady(("vento_0075", "vento_0066")[v % 2], 0.75), up), 0, (200, 2000))
        d.put(0, m.shape(seg("esmaga_0083", 0.3 + 0.4 * v, 0.75), up), -5, (400, 3600))
        d.put(0, m.shape(rev(take("sopro_0101", 0.0, 0.9), 0.75), up), -5, (400, 3500), 0.1)
        d.put(0, m.shape(rev(steady("vidro_0029", 0.75)), up), -13, (1800, 7500), 0.1)
        return d.mix(0.2, 0.4, 130, glue=1.4, soften=3)
    if kind == "burst":                                     # parede de ar: pressão, pano e o salão tremendo
        d.put(0, m.punch(m.decay(take(("fogo_0047", "fogo_0046")[v % 2]), 0.5), 2), 0, (90, 900), 0.15)
        d.put(0, m.decay(peaked(take(("sopro_0101", "sopro_0038")[v % 2]), 0.02, 0.6), 0.45), -1, (300, 4500), 0.2)
        d.put(0, m.shape(steady("vento_0075", 1.4), [(0, 1), (0.12, 0.9), (0.5, 0.35), (1.3, 0)]), -1, (180, 1900), 0.3)
        d.put(0, m.decay(take("rasgo_0021"), 0.4), -5, (400, 5000), 0.2)
        d.put(0.03, m.decay(take("estilhaco_0038"), 0.45), -9, (1500, 8500), 0.3)
        d.put(0.05, m.shape(seg("racha_0032", 0.3 + 0.3 * v, 1.0), [(0, 1), (0.3, 0.6), (0.9, 0)]), -6, (150, 2000), 0.2)
        return d.mix(1.3, 0.7, 70, glue=2.8, soften=3)
    if kind == "lash":                                      # cinco chicotadas de pano numa volta só, da direita para a esquerda
        for i, t in enumerate((0.0, 0.05, 0.10, 0.155, 0.215)):
            k = 1 - abs(i - 2) * 0.25
            d.put(t, m.decay(peaked(take(WHIP[(v + i) % 3]), 0.02, 0.3), 0.2, 0.01), -4 + 3 * k, (220, 4500), 0.12)
            d.put(t, m.decay(take(CLOTH[(v + i) % 3]), 0.2), -5 + 2 * k, (130, 1700))
        d.put(0.0, m.shape(seg("rasgo_0021", 0.0, 0.6), [(0, 0.8), (0.2, 1), (0.5, 0)]), -6, (400, 5000), 0.1)
        d.put(0.04, m.shape(seg("esmaga_0083", 0.4 + 0.3 * v, 0.6), [(0, 0.5), (0.2, 1), (0.5, 0)]), -9, (400, 3500))
        return d.mix(0.5, 0.5, 110, glue=1.8, soften=3)
    if kind == "dive":                                      # passa por cima: pano esticado e vento, pedra no fim (0,2 s)
        d.put(0, peaked(take(WHIP[v % 3]), 0.12, 0.5), 0, (200, 4000), 0.12)
        d.put(0, m.shape(steady("vento_0075", 0.6), [(0, 0.3), (0.12, 1), (0.3, 0.6), (0.55, 0)]), -3, (200, 2200))
        d.put(0, m.shape(seg("rasgo_0021", 0.02, 0.5), [(0, 0.4), (0.15, 1), (0.4, 0)]), -5, (500, 5000), 0.1)
        d.put(0.21, m.decay(take(ROCK[v % 3]), 0.25), -5, (300, 5000), 0.2)
        d.put(0.21, m.shape(m.clip(("talher_0093", "talher_0094", "talher_0091")[v % 3], 0.0, 0.4), [(0, 1), (0.1, 0.7), (0.35, 0)]), -8, (900, 5500), 0.2)
        return d.mix(0.6, 0.5, 110, glue=1.8, soften=3)
    if kind == "fall":                                      # a lâmina sai da pedra
        d.put(0, m.punch(m.decay(take(ROCK[(v + 1) % 3]), 0.28), 3), 0, (300, 5500), 0.15)
        d.put(0, m.decay(take(("rasgo_0021", "rasgo_0016", "rasgo_0021")[v % 3], 0.0, 0.5), 0.3), -4, (700, 6000), 0.15)
        d.put(0, m.decay(take(("espada_0023", "espada_0022", "espada_0021")[v % 3]), 0.25), -7, (1800, 7500), 0.2)
        d.put(0, m.decay(take("pancada_0006"), 0.2), -4, (100, 700))
        d.put(0.12, m.decay(take(("pedra_0016", "pedra_0010", "pedra_0022")[v % 3]), 0.2), -13, (900, 6000), 0.25)
        return d.mix(0.6, 0.5, 90, glue=2.2, soften=3)
    if kind == "crack":                                     # vidro grosso que racha e o pano que voa: bom de ouvir, é o prêmio
        d.put(0, m.punch(m.decay(take(("estilhaco_0046", "estilhaco_0038", "vidro_0016")[v % 3]), 0.45), 3), 0, (700, 9000), 0.2)
        d.put(0, m.punch(m.decay(take(("racha_0018", "racha_0037", "racha_0067")[v % 3]), 0.18), 2), -2, (350, 5000), 0.12)
        d.put(0, m.decay(take("pancada_0014"), 0.22), -3, (80, 600))
        d.put(0.02, m.decay(peaked(take(WHIP[v % 3]), 0.03, 0.4), 0.3), -4, (250, 3500), 0.15)
        for i, t in enumerate((0.2, 0.31, 0.46)):
            d.put(t, m.decay(take(("vidro_0019", "vidro_0021", "vidro_0018")[(i + v) % 3]), 0.25), -12 - 2 * i, (2500, 9000), 0.3)
        return d.mix(0.8, 0.6, 90, glue=2.4, soften=3)
    if kind == "limp":                                      # cordas moles rangendo devagar; no fim (1,2 s) esticam
        d.put(0, m.shape(seg("rangido_0048", 0.2 + 0.42 * v, 1.25), [(0, 0.7), (0.2, 0.8), (0.55, 0.3), (0.85, 0.7), (1.1, 0.5), (1.2, 1), (1.24, 0)]), 0, (180, 2600), 0.2)
        d.put(0.1, m.shape(m.clip("rangido_0054", 0.1 * v, 1.0), [(0, 0.1), (0.4, 0.6), (0.7, 0.2), (0.98, 0)]), -7, (200, 2600), 0.2)
        for i, t in enumerate((0.0, 0.5, 0.95)):
            d.put(t, m.decay(take(CLOTH[(v + i) % 3]), 0.2), -7, (150, 1500))
        return d.mix(0.6, 0.5, 130, soften=3)
    #  unfurl: o pano se desgruda, sobe e estala em 0,80
    for i, t in enumerate((0.0, 0.24, 0.45, 0.62)):
        d.put(t, m.decay(take(CLOTH[i % 3]), 0.25), -7 + i, (130, 1700), 0.1)
        d.put(t, m.decay(take(("rasgo_0016", "rasgo_0019", "rasgo_0029", "rasgo_0016")[i]), 0.2), -11 + i, (900, 5500), 0.12)
    d.put(0, rising(steady("vento_0075", 0.8), 0.8, 1.8), -4, (180, 1900))
    d.put(0.8, m.punch(m.decay(peaked(take("sopro_0101"), 0.01, 0.6), 0.4), 2), 0, (300, 5000), 0.2)
    d.put(0.8, m.decay(take("rasgo_0021"), 0.4), -4, (400, 5500), 0.2)
    d.put(0.8, m.decay(take("estilhaco_0038"), 0.4), -8, (1500, 8500), 0.3)
    d.put(0.8, m.shape(steady("vento_0075", 0.85), [(0, 1), (0.25, 0.6), (0.8, 0)]), -5, (180, 1600), 0.3)
    return d.mix(1.0, 0.6, 90, glue=2.0, soften=3)
