"""Receita `shade_blows`: a matéria dos golpes da sombra (`shade_*` do efeito 10 do Campeão).

Identidade: pano pesado, pedra e vidro; e, desde o parecer de 2026-12-25 ("o barulho não é de mordida", "o grito tem som de um tijolo
quebrando"), uma **boca**: a mordida puxa o ar molhado e fecha os dentes, o grito é voz de gente rasgada, dobrada e engolida ao contrário. O arrasto no chão é sempre o mesmo gesto (pano e pó que correm e **param seco** antes do
golpe); cada golpe tem a sua matéria: pedra (talho), dentes e osso (mordida), corda (garra), voz (grito), pano (varrida e mergulho), lâmina e pedra
(Eco), vidro (racha). O sussurro do Eco fica nos golpes sem boca (talho, varrida, mergulho); mordida, garra e grito não o usam: cada aviso
tem de ser reconhecido de olho fechado. Conferido com `forge.sound.juiz`: o grito antigo dava Bang e Explosion."""
from __future__ import annotations

import numpy as np

from .. import material as m
from ..dsp import SR
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, steady, take

_K = {"creep": 0.62, "cleave": 1.1, "bite": 0.8, "snatch": 0.75, "inhale": 0.75, "burst": 2.3, "lash": 0.85, "dive": 0.8, "mark": 0.6,
      "fall": 0.75, "crack": 0.9, "limp": 1.3, "unfurl": 1.7,
      "gape": 0.66, "snap": 0.75, "thread": 0.5, "cry": 1.5}
SCREAM = ("grito_0125", "grito_0124", "grito_0102")        # gente gritando sem parar para respirar, agudo e rasgado (nunca de bicho)
RAW = ("grito_0116", "grito_0091")                         # a garganta que falha
BITE = (("mastiga_0032", 0), ("mastiga_0047", 0), ("mastiga_0068", 1))      # uma dentada só (o juiz ouve Crunch e Biting; outras dão Breaking)
GASP = ("voz_0005", "voz_0006")
WHIP = ("sopro_0038", "sopro_0039", "sopro_0101")
ROCK = ("pedra_0012", "pedra_0013", "pedra_0009")
CLOTH = ("objeto_0034", "objeto_0033", "sopro_0089")


def _dentada(v):
    """Uma dentada inteira (0,45 s), da mais forte para a mais fraca da gravação."""
    name, i = BITE[v % 3]
    todas = sorted(m.hits(name, 0.18, 0.45), key=lambda x: -float(np.abs(x).max()))
    return m.onset(todas[i], gate=0.12)


def _cheio(name, seconds=None, before=0.05):
    """A gravação já no trecho mais forte (o grito nasce berrando, sem a subida), com um ataque de `before` s."""
    x = m.clip(name)
    n = int(0.12 * SR)
    e = np.sqrt(np.convolve(x ** 2, np.ones(n) / n, "same"))
    at = max(0, int(np.argmax(e > e.max() * 0.8)) - int(before * SR))
    x = x[at:].copy()
    k = int(before * SR)
    x[:k] *= np.linspace(0, 1, k) ** 0.5
    return m.fade(x if seconds is None else x[:int(seconds * SR)], 0.12)


def _scream(ctx, d, v, seconds, full):
    """O grito dela, distorcido e abissal, sem peso de bicho: três gargantas de gente que não combinam (uma quase limpa, para o ouvido reconhecer
    a voz; uma rasgada e mais funda, que chega junto; uma ao contrário, que volta para dentro), as de trás tremendo entre 40 e 60 vezes por
    segundo (é a aspereza que o ouvido lê como pavor), e embaixo delas só ar. Nenhuma pedra, nenhum vidro, nenhum baque: era isso que lia
    como tijolo."""
    rng, k = ctx.rng, seconds / 2.3
    a, b, c = SCREAM[v % 2], SCREAM[(v + 1) % 2], RAW[v % 2]
    fim = lambda p: [(t * k, g) for t, g in p]
    d.put(0, m.shape(m.crunch(_cheio(a), 2.0, 9000), fim([(0, 1), (0.9, 1), (1.3, 0.6), (1.75, 0)])), 0, (450, 9000), 0.22)                  # a voz
    d.put(0, m.shape(m.crunch(m.tremble(m.shift(_cheio("grito_0043"), -4 - v, rng), 43, 0.7), 4.0, 5000), fim([(0, 0.8), (0.4, 1), (1.3, 0.6), (2.0, 0)])),
          -4, (240, 4500), 0.3)                                                                                 # a de baixo, no mesmo fôlego
    d.put(0.015, m.shape(m.crunch(_cheio(c), 3.0, 9000), fim([(0, 1), (0.5, 0.8), (0.95, 0)])), -4, (900, 9000), 0.25)                       # a que falha
    d.put(0.05, m.shape(m.tremble(m.shift(_cheio(b), 3, rng), 57, 0.7), fim([(0, 0.5), (0.4, 1), (1.4, 0.4), (1.9, 0)])), -9, (1200, 9000), 0.35)
    d.put(0.45 * k, m.shape(rev(_cheio(b)), fim([(0, 0.1), (0.6, 0.5), (1.2, 1), (1.3, 0)])), -11, (500, 5000), 0.5)                          # volta para dentro
    d.put(0, m.shape(steady("vento_0075", seconds), fim([(0, 1), (0.8, 0.7), (2.1, 0)])), -11, (180, 1600), 0.3)
    if full:
        d.put(0, m.decay(take("fogo_0047"), 0.4), -9, (70, 420), 0.1)                                           # só pressão de ar no peito
        d.put(0.4, m.shape(m.clip("sussurro_0016", 1.7, 1.9), [(0, 0), (0.4, 0.8), (1.2, 0.7), (1.8, 0)]), -12, (300, 5000), 0.6)      # o salão responde
    return d.mix(2.4 if full else 1.6, 0.6, 120, glue=1.8, soften=1)


@recipe("shade_blows", {k: ("impact", s, False) for k, s in _K.items()})
def shade_blows(ctx, kind="creep"):
    """Golpes da sombra: `creep` e `mark` param em 0,60; `gape` em 0,56, `inhale` em 0,74, `thread` em 0,42; `unfurl` estala em 0,80; o
    resto bate em 0."""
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
    if kind == "gape":                                      # a mandíbula se abre: junta que range, o ar puxado por uma garganta molhada; corta em 0,56
        up = [(0, 0.10), (0.18, 0.4), (0.42, 0.9), (0.54, 1.0), (0.565, 0)]
        d.put(0, m.shape(m.shift(rev(take(GASP[v % 2]), 0.66), -2, ctx.rng), up), 0, (300, 6000), 0.12)
        d.put(0, m.shape(m.shift(m.clip("rangido_0048", 0.3 + 0.4 * v, 0.7), 3, ctx.rng)[:int(0.66 * 44100)], [(0, 0.7), (0.2, 1), (0.5, 0.8), (0.56, 0)]), -3, (300, 3600), 0.08)
        d.put(0.02, m.shape(m.clip("gorgolejo_0017", 0.0, 0.6), up), -5, (250, 3500))
        d.put(0, m.shape(m.tremble(m.shift(m.clip(SCREAM[v % 3], 0.5, 0.7), -5, ctx.rng), 34, 0.8), up), -9, (400, 4000), 0.15)
        for i, t in enumerate((0.05, 0.16, 0.29, 0.40)):                                                        # a junta estala dente a dente
            d.put(t, m.decay(take(("racha_0052", "variado_0154", "racha_0053", "variado_0155")[(i + v) % 4]), 0.05), -11 + i, (900, 7000), 0.08)
        return d.mix(0.25, 0.5, 160, glue=1.8, soften=3)
    if kind == "snap":                                      # os dentes: uma batida seca, o que foi esmagado no meio, a mandíbula pesada
        d.put(0, m.punch(_dentada(v), 2), 0, (200, 8000), 0.05)
        d.put(0.10, _dentada(v), -7, (200, 6000), 0.05)                                                        # fecha de novo, mais fundo
        d.put(0, m.decay(take(("pancada_0013", "pancada_0001", "pancada_0015")[v % 3]), 0.12), -8, (110, 600))
        d.put(0.02, m.decay(m.clip("gorgolejo_0017", 0.0, 0.5), 0.35), -6, (250, 3000), 0.05)                   # a boca é molhada
        d.put(0.10, m.shape(m.tremble(m.shift(_cheio(RAW[v % 2]), -6, ctx.rng), 31, 0.85), [(0, 0.2), (0.08, 1), (0.4, 0)]), -14, (300, 3500), 0.3)
        return d.mix(0.4, 0.5, 100, glue=1.4)
    if kind == "bite":                                      # acertou: a dentada pega, rasga e arranca; por baixo, um fio puxado para longe
        d.put(0, _dentada(v + 1), 0, (200, 7000), 0.06)
        d.put(0.02, m.decay(m.clip("gorgolejo_0017", 0.1 * v, 0.6), 0.45), -5, (250, 3000), 0.08)
        d.put(0.08, m.shape(m.clip(("rasgo_0021", "rasgo_0016", "rasgo_0021")[v % 3], 0.0, 0.6), [(0, 0.2), (0.12, 1), (0.4, 0)]), -7, (300, 4500), 0.12)
        d.put(0.05, m.shape(rev(steady("vidro_0029", 0.6)), [(0, 0.2), (0.3, 0.8), (0.55, 0)]), -18, (1600, 7000), 0.3)
        return d.mix(0.6, 0.5, 110, glue=1.4)
    if kind == "thread":                                    # um fio que sai, corre e fica teso (0,42 s): quatro tocam quase juntos
        d.put(0, m.decay(peaked(take(WHIP[(v + 2) % 3]), 0.02, 0.25), 0.16), -4, (500, 6000), 0.1)
        d.put(0, m.shape(m.shift(m.clip("rangido_0048", 0.2 + 0.55 * v, 0.6), 5, ctx.rng), [(0, 0.05), (0.2, 0.4), (0.38, 1), (0.43, 0)]), 0, (500, 5000), 0.1)
        d.put(0, m.shape(m.clip("rangido_0054", 0.1 + 0.2 * v, 0.5), [(0, 0.05), (0.2, 0.3), (0.38, 1), (0.43, 0)]), -4, (300, 3500))
        d.put(0.415, m.decay(take(("variado_0155", "variado_0156", "racha_0052")[v % 3]), 0.04), -5, (1200, 7000), 0.25)     # o tranco do fio
        return d.mix(0.4, 0.5, 250, glue=1.4, soften=3)
    if kind == "snatch":                                    # quatro cordas que estalam quase juntas, fecham e puxam
        for i, t in enumerate((0.0, 0.018, 0.034, 0.055)):
            d.put(t, m.decay(peaked(take(WHIP[(v + i) % 3]), 0.02, 0.35), 0.22, 0.01), -1 - i, (250, 5500), 0.12)
        d.put(0.10, m.punch(m.decay(take(("racha_0018", "racha_0007", "racha_0037")[v % 3]), 0.12), 2), -4, (500, 5500), 0.12)
        d.put(0.12, m.shape(seg("rangido_0048", 0.7 + 0.3 * v, 0.5), [(0, 1), (0.2, 0.8), (0.42, 0)]), -4, (200, 2600), 0.1)
        d.put(0.12, m.shape(seg("esmaga_0083", 0.5 + 0.2 * v, 0.5), [(0, 0.8), (0.25, 1), (0.45, 0)]), -8, (400, 3500))
        d.put(0.1, m.decay(take("objeto_0034"), 0.2), -4, (150, 1600))
        return d.mix(0.5, 0.5, 120, glue=2.0, soften=3)
    if kind == "inhale":                                    # ela engole o próprio grito: a voz ao contrário, o ar e o pó do salão; corta em 0,72
        up = [(0, 0.05), (0.3, 0.3), (0.6, 0.85), (0.72, 1.0), (0.745, 0)]
        d.put(0, m.shape(rev(m.shift(take(SCREAM[v % 2], 0.0, 1.3), -3, ctx.rng), 0.75), up), 0, (350, 5000), 0.15)
        d.put(0, m.shape(m.tremble(rev(take(SCREAM[(v + 1) % 2], 0.0, 1.2), 0.75), 41, 0.7), up), -5, (500, 6000), 0.15)
        d.put(0, m.shape(rev(take(GASP[v % 2]), 0.75), up), -3, (300, 5000), 0.1)
        d.put(0, m.shape(steady(("vento_0075", "vento_0066")[v % 2], 0.75), up), -4, (200, 2000))
        d.put(0, m.shape(seg("esmaga_0083", 0.3 + 0.4 * v, 0.75), up), -11, (400, 3600))
        return d.mix(0.2, 0.4, 140, glue=1.8, soften=3)
    if kind in ("burst", "cry"):                            # o grito
        return _scream(ctx, d, v, 2.3 if kind == "burst" else 1.5, kind == "burst")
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
        #  madeira esticada, sem corda de borracha: `rangido_0048` na frente lê como pum (juiz 0,83)
        pull = [(0, 0.7), (0.2, 0.8), (0.55, 0.3), (0.85, 0.7), (1.1, 0.5), (1.2, 1), (1.24, 0)]
        d.put(0, m.shape(m.vari(m.clip("madeira_0135", 0.5 + 0.3 * v, 1.3), 0.8), pull), 0, (180, 2600), 0.2)
        d.put(0, m.shape(m.vari(m.clip("rangido_0054", 0.1 * v, 1.2), 0.8), pull), -3, (300, 3500), 0.2)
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
