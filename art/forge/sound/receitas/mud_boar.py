"""Receita `mud_boar`: a voz e o corpo do Javali-de-barro (sons `mob_mud_boar_*`).

Identidade: porco grande e pesado, coberto de lama seca; o som é **porco gravado, quatro semitons abaixo, com o peito de outro porco por baixo**, e lama
em tudo o que o corpo faz. A voz é rouca e curta (grunhido de esforço, nunca grito de desenho animado); o ar sai pelo focinho, com bufada e
fuçada; o corpo é peso de animal grande (cascos graves, baque no médio) e a lama é viscosa: bolha grave que estoura devagar, estalo molhado
abafado e torrão que cai; nada de gota aguda (isso é água). Lama não canta: fica sempre abaixo de ~2,5 kHz.

O que separa os gestos, para o jogador reconhecer sem olhar: o **calmo** só respira e fuça (ar e lama, nenhum grunhido); a **presada** avisa com
dois grunhidos curtos e fundos (dois "uf") e cala; a **investida** avisa com ritmo, não com voz: raspa, raspa, bufa, e só então a corrida de cascos e
a derrapada; o **acerto da investida** é o corpo inteiro (baque grave, estouro de lama, esforço) e o da **presada** é a presa subindo (rasgo molhado,
tranco, esforço curto)."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

#  vozes: os grunhidos limpos de `gado_0010` (oink de porco, nota baixa), os de esforço de `gado_0050` (porco bravo) e o peito de `gado_0027`
OINKS = ((2, 0.0), (3, 0.0), (4, 0.0), (0, 0.0))                  # (golpe de gado_0010, folga)
ANGRY = (1, 2, 4, 9, 10, 11, 12)                                   # golpes de gado_0050
BREATHS = ("gado_0029", "gado_0030", "gado_0031", "gado_0028", "gado_0033", "gado_0032")


def _fit(x, n):
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def _soft_in(x, seconds=0.004):
    n = min(len(x), int(seconds * SR))
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n) ** 2
    return x


def _big(x, rng, st=-4):
    """Porco maior: o tom desce `st` semitons (até 5) sem mudar a duração, e o tubo de 400 Hz ganha corpo."""
    y = m.shift(x, st, rng)
    return dsp.peak(y, 380, 0.9, 3.0)


def _grunt(ctx, i, st=-4, seconds=None):
    """Grunhido de porco: `gado_0010` (limpo, a nota) com o peito de `gado_0050` por baixo. `i` escolhe o golpe."""
    h10, h50 = m.hits("gado_0010", 0.3), m.hits("gado_0050", 0.15)
    a = h10[(2, 3, 4, 0)[i % 4]]
    b = h50[ANGRY[i % len(ANGRY)]]
    if seconds:
        a, b = m.fade(a[:int(seconds * SR)], 0.03), m.fade(b[:int(seconds * SR)], 0.03)         # sem corte seco: estala
    top = _soft_in(_big(a, ctx.rng, st), 0.006)
    chest = m.shift(_fit(b, len(a)), st - 3, ctx.rng)
    return top, dsp.lowpass(_fit(chest, len(top)), 700, order=2)


def _squeal(rng, v, seconds, st):
    """Guincho: o golpe seco de um porco bravo (`gado_0050`, ataque de 30 ms) com a nota sustentada de outro porco por baixo (`gado_0056`)."""
    a = m.hits("gado_0050", 0.15)[(5, 7, 5, 9)[v % 4]]
    n = int(seconds * SR)
    top = _fit(_soft_in(_big(m.fade(a[:n], 0.04), rng, st), 0.003), n)
    held = _big(m.onset(m.clip("gado_0056", 0.0 if v % 2 == 0 else 0.36, seconds + 0.2), 0.0, 0.4), rng, st)
    return m.shape(top, [(0, 1), (seconds * 0.5, 0.8), (seconds, 0)]) + 0.5 * m.shape(_fit(held, len(top)), [(0, 0), (0.03, 1), (seconds * 0.6, 0.7), (seconds, 0)])


def _mud(ctx, i, seconds=0.3, drive=0.0):
    """Estalo de lama: abafado (nunca acima de 2,5 kHz), com a cauda curta e grave."""
    names = ("gosma_0018", "gosma_0012", "gosma_0017", "gosma_0024", "gosma_0023", "gosma_0008")
    return m.decay(m.onset(dsp.lowpass(m.clip(m.pick(ctx, names, i)), 2500, order=2)), seconds)


def _splat(ctx, i, seconds=0.35):
    names = ("respingo_0130", "respingo_0129", "respingo_0153", "respingo_0092", "respingo_0095")
    x = dsp.lowpass(m.onset(m.clip(m.pick(ctx, names, i))), 2800, order=2)
    return m.decay(m.vari(x, 0.82), seconds)


def _clods(ctx, i, n=3, gap=0.07, seconds=0.2):
    """Torrões que caem: pedaços de terra de uma gravação de passo na terra, em tons diferentes, sem repetir o mesmo."""
    h = m.hits("passos_0203", 0.3, 0.3)
    out = np.zeros(int((gap * n + seconds + 0.1) * SR))
    for k in range(n):
        x = m.decay(m.vari(h[(i + k) % len(h)], 0.8 + 0.07 * ((i + 2 * k) % 4)), seconds)
        j = int(k * gap * SR)
        out[j:j + len(x)] += x[:len(out) - j] * (0.8 ** k)
    return out


def _thud(ctx, i, seconds=0.35):
    names = ("pancada_0145", "pancada_0147", "pancada_0143", "pancada_0127", "pancada_0142", "pancada_0086")
    return m.decay(m.onset(m.clip(m.pick(ctx, names, i))), seconds)


def _hoof(i, seconds=0.2):
    h = m.hits("gado_0049", 0.15)
    return m.decay(h[3 + i % 9], seconds)


@recipe("mud_boar", {"ambient": ("impact", 1.4, False), "charge": ("impact", 2.3, False), "charge_hit": ("impact", 0.9, False),
                      "gore_warn": ("impact", 0.46, False), "gore_hit": ("impact", 0.6, False), "hurt": ("impact", 0.7, False),
                      "death": ("impact", 1.9, False)})
def mud_boar(ctx, kind="charge"):
    """`ambient` fuça e respira na lama. `charge`: aviso (raspa, raspa, bufa), corrida e derrapada. `charge_hit` o corpo acerta. `gore_warn` dois grunhidos. `gore_hit` a presa sobe."""
    v, d, rng = ctx.seed % 1000, m.Desk(ctx), ctx.rng
    if kind == "ambient":                                  # só ar e lama: nenhum grunhido, para nunca parecer o aviso da presada
        s = v % 4
        if s == 0:                                         # três fuçadas rasas e uma sucção na lama
            for i, (t, db) in enumerate(((0.0, -2), (0.26, 0), (0.52, -3))):
                d.put(t, m.shape(m.shift(m.clip(BREATHS[(v + i) % 6], 0, 0.3), -3, rng), [(0, 0), (0.04, 1), (0.14, 0.5), (0.26, 0)]), db, (150, 3800), 0.04)
            d.put(0.7, m.decay(_mud(ctx, 0, 0.35), 0.35), -4, (80, 1800), 0.05)
        elif s == 1:                                       # solta o ar devagar, e uma bolha grave estoura
            br = m.stretch(m.shift(m.clip("gado_0031", 0, 1.0), -3, rng), 1.3, rng, 0.1)
            d.put(0.0, m.shape(br, [(0, 0), (0.2, 1), (0.7, 0.8), (1.2, 0)]), 0, (110, 3000), 0.05)
            h = m.hits("chiado_0065", 0.2)
            d.put(0.55, m.decay(m.vari(h[5], 0.85), 0.35), -3, (60, 700), 0.05)
        elif s == 2:                                       # mastiga lama: a gravação de comer molhado, com a respiração por cima
            ch = m.hits("mastiga_0079", 0.4)
            d.put(0.0, m.decay(m.punch(dsp.lowpass(m.onset(ch[0], 0.002, 0.2), 2400, order=2), -9), 0.5), 0, (90, 2400), 0.05)
            d.put(0.45, m.decay(m.punch(dsp.lowpass(m.onset(ch[1], 0.002, 0.2), 2400, order=2), -9), 0.45), -2, (90, 2400), 0.05)
            d.put(0.0, m.shape(m.shift(m.clip("gado_0030", 0, 0.42), -3, rng), [(0, 0), (0.1, 1), (0.42, 0)]), -8, (150, 3000))
        else:                                              # farejar: duas fungadas seguidas de um bufo
            for i, t in enumerate((0.0, 0.2)):
                d.put(t, m.shape(m.shift(m.clip("gado_0029", 0.0, 0.2), -4, rng), [(0, 0), (0.03, 1), (0.12, 0.4), (0.2, 0)]), -2 * i, (180, 4000), 0.04)
            d.put(0.46, m.shape(m.shift(m.clip("gado_0031", 0, 0.8), -4, rng), [(0, 0), (0.12, 1), (0.5, 0.5), (0.8, 0)]), -1, (110, 3000), 0.05)
            d.put(0.5, _mud(ctx, 3, 0.25), -9, (80, 1500))
        return d.mix(0.5, 0.5, 70, soften=2)
    if kind == "charge":
        #  tempo 0 = o golpe começa; a animação aparece 0,1 s depois (a transição): raspa aos 0,35 e aos 0,65, bufa aos 0,90, dispara aos 1,10, freia aos 1,60
        top, chest = _grunt(ctx, v, -4, 0.28)
        d.put(0.0, m.shape(dsp.lowpass(top + chest, 1800, order=2), [(0, 0.15), (0.05, 1), (0.16, 0.6), (0.28, 0)]), -6, (90, 1800), 0.05)       # o peso desce (já no tick 0)
        sc = m.hits("ferramenta_0058", 0.1)
        for i, t in enumerate((0.35, 0.65)):               # o casco arrasta a terra: duas raspadas, a segunda mais longa e funda
            r = m.vari(m.decay(sc[(v + i) % 4], 0.22 + 0.06 * i), 0.8)
            d.put(t, r, -1 + i, (200, 3800), 0.04)
            d.put(t + 0.02, _clods(ctx, v + i, 2, 0.06, 0.16), -7, (100, 2400))
            d.put(t, m.decay(m.vari(m.hits("pancada_0188", 0.3)[0], 0.8), 0.18), -8, (60, 600))
        #  a bufada: ar pelo focinho, grave, e logo cala
        d.put(0.88, m.shape(m.shift(m.clip("gado_0031", 0, 0.5), -3, rng), [(0, 0), (0.04, 1), (0.12, 0.5), (0.2, 0)]), -1, (130, 3800), 0.05)
        d.put(0.88, m.shape(dsp.lowpass(m.clip("gado_0065", 0.0, 0.5), 1600, order=2), [(0, 0), (0.03, 1), (0.11, 0.4), (0.2, 0)]), -5, (90, 1600))
        #  a corrida: cascos pesados, ritmo apertado, e a lama saltando
        for i in range(6):
            t = 1.10 + 0.095 * i
            d.put(t, m.punch(_hoof(v + 2 * i, 0.16), -3), -3 - 0.4 * i, (60, 2500), 0.04)
            d.put(t + 0.01, _clods(ctx, v + i, 1, 0.05, 0.12), -9, (100, 2200))
        d.put(1.10, m.shape(m.vari(m.clip("esmaga_0083", 0.3, 0.9), 0.85), [(0, 0), (0.08, 0.8), (0.4, 1), (0.6, 0.6), (0.9, 0)]), -9, (120, 3500))
        d.put(1.12, m.shape(m.shift(m.clip("gado_0027", 2.92 + 0.1, 0.8), -3, rng), [(0, 0), (0.15, 1), (0.5, 0.7), (0.8, 0)]), -9, (90, 1800))
        #  a derrapada: terra e lama arrastadas, e o ar que sai pesado no fim
        slide = m.shape(m.vari(m.clip("esmaga_0083", 1.5, 0.6), 0.75), [(0, 0), (0.05, 1), (0.3, 0.6), (0.6, 0)])
        d.put(1.64, slide, -5, (100, 3000))
        d.put(1.66, _clods(ctx, v + 3, 3, 0.1, 0.2), -6, (100, 2400))
        d.put(1.72, m.decay(_mud(ctx, 2, 0.4), 0.4), -6, (70, 1600))
        d.put(1.96, m.shape(m.shift(m.clip(BREATHS[v % 6], 0, 0.6), -4, rng), [(0, 0), (0.1, 1), (0.6, 0)]), -9, (120, 2800), 0.05)
        return d.mix(0.6, 0.5, 65, glue=0.8, soften=2)
    if kind == "charge_hit":                               # o corpo inteiro: baque grave, lama estourando, esforço; o mais pesado do conjunto
        d.put(0, m.punch(_thud(ctx, 0, 0.5), -3), 0, (45, 700), 0.04)
        d.put(0.004, m.punch(_thud(ctx, 1, 0.3), -3), -3, (110, 1500))
        d.put(0, m.punch(_splat(ctx, 0, 0.4), -4), -2, (90, 2600), 0.05)
        d.put(0.012, _mud(ctx, 0, 0.4), -4, (70, 1800))
        top, chest = _grunt(ctx, v + 1, -4, 0.45)
        d.put(0.03, m.shape(top, [(0, 0), (0.02, 1), (0.25, 0.7), (0.45, 0)]), -5, (180, 3500), 0.05)
        d.put(0.03, chest, -7, (60, 650))
        d.put(0.05, _clods(ctx, v, 4, 0.08, 0.22), -6, (90, 2600), 0.04)
        return d.mix(0.55, 0.5, 45, glue=1.2, soften=2)
    if kind == "gore_warn":                                # dois "uf" curtos e fundos, e cala aos 0,40 s; a cabeça desce aos 0,44 s. Peito e ar na frente, o "oink" só de leve (senão vira chiqueiro)
        chest_src = m.hits("gado_0027", 0.3)
        for i, (t, db, sec) in enumerate(((0.0, 0, 0.17), (0.2, -2, 0.15))):
            n = int(sec * SR)
            e = [(0, 0), (0.012, 1), (sec * 0.6, 0.7), (sec, 0)]
            ch = m.fade(chest_src[(2, 5)[(v + i) % 2]][:n], 0.03)
            d.put(t, m.shape(_fit(m.shift(_fit(ch, n), -3, rng), n), e), db, (55, 900), 0.04)                  # peito: grave, o corpo do "uf"
            air = m.shift(m.clip(BREATHS[(v + 2 * i) % 6], 0, sec), -4, rng)
            d.put(t, m.shape(_fit(air, n), e), db - 2, (110, 2800), 0.04)                                    # ar pelo focinho
            top, _ = _grunt(ctx, v + 2 * i, -4, sec)
            d.put(t, m.shape(_fit(dsp.lowpass(top, 1300, order=2), n), e), db - 9, (130, 1300))              # a voz de porco, só uma sombra
        d.put(0.3, _mud(ctx, 0, 0.14), -10, (80, 1400))
        return d.mix(0.3, 0.5, 60, soften=2)
    if kind == "gore_hit":                                 # a presa sobe: rasgo molhado que corre para cima, tranco no médio, esforço curto
        d.put(0, m.punch(_thud(ctx, 2, 0.25), -3), -2, (70, 1100), 0.03)
        d.put(0.004, m.punch(m.decay(dsp.lowpass(m.onset(m.clip(m.pick(ctx, ("rasgo_0088", "rasgo_0063", "rasgo_0086")))), 5200, order=2), 0.22), -3), -3, (350, 5200), 0.04)
        d.put(0.0, m.decay(m.shape(_splat(ctx, 1, 0.25), [(0, 1), (0.25, 0)]), 0.25), -5, (90, 2400), 0.04)
        top, chest = _grunt(ctx, v + 3, -4, 0.28)
        d.put(0.02, m.shape(top, [(0, 0), (0.015, 1), (0.14, 0.6), (0.28, 0)]), -4, (160, 3200), 0.04)
        d.put(0.02, chest, -8, (60, 600))
        d.put(0.04, _clods(ctx, v + 2, 2, 0.07, 0.16), -9, (90, 2400))
        return d.mix(0.4, 0.5, 60, glue=1.0, soften=2)
    if kind == "hurt":                                     # guincho curto e rouco, e a lama seca sacudida
        sq = _squeal(rng, v, 0.42, -4)
        d.put(0, sq, 0, (220, 4800), 0.06)
        top, chest = _grunt(ctx, v + 1, -4, 0.3)
        d.put(0.0, chest, -6, (60, 650))
        d.put(0.12, _clods(ctx, v, 4, 0.06, 0.18), -7, (90, 2600))
        d.put(0.06, _mud(ctx, 1, 0.25), -8, (80, 1600))
        return d.mix(0.4, 0.5, 80, soften=2)
    #  morte: o guincho que se rebaixa em grunhido, o ar que sai, o corpo que tomba na lama e os torrões que se soltam
    sq = _squeal(rng, v, 0.5, -5)
    d.put(0, sq, 0, (200, 4600), 0.08)
    top, chest = _grunt(ctx, v + 3, -5, 0.42)
    d.put(0.38, m.shape(top, [(0, 0), (0.02, 1), (0.2, 0.6), (0.42, 0)]), -3, (130, 2800), 0.06)
    d.put(0.38, chest, -6, (60, 650))
    d.put(0.62, m.shape(m.stretch(m.shift(m.clip("gado_0031", 0, 1.0), -4, rng), 1.5, rng, 0.1), [(0, 0), (0.25, 1), (0.8, 0.7), (1.4, 0)]), -4, (90, 2600), 0.06)
    d.put(0.95, m.punch(_thud(ctx, 1, 0.5), -2), -3, (45, 800))
    d.put(0.95, m.punch(_splat(ctx, 2, 0.5), -3), -3, (80, 2400), 0.06)
    d.put(1.0, _clods(ctx, v + 1, 5, 0.1, 0.22), -8, (90, 2400))
    h2 = m.hits("chiado_0065", 0.2)
    d.put(1.25, m.decay(m.vari(h2[(3 + v) % 8], 0.85), 0.4), -7, (60, 700))
    return d.mix(0.7, 0.5, 60, soften=2)


#  para `lote conjunto`: calmo, presada, investida (aviso, corrida, acerto), dor, morte. O hoje: hoglin/pig do jogo, nos volumes e tons do JSON
SEQUENCIA = [
    (0, "mob_mud_boar_ambient", 0.7, 1.0, "minecraft:entity.pig.ambient", 0.7, 0.62),
    (50, "mob_mud_boar_gore_warn", 1.0, 1.0, "minecraft:entity.pig.ambient", 1.0, 0.55),
    (61, "mob_mud_boar_gore_hit", 0.9, 1.0, "minecraft:entity.hoglin.attack", 0.9, 1.1),
    (120, "mob_mud_boar_charge", 1.1, 1.0, "minecraft:entity.hoglin.angry", 1.1, 0.75),
    (146, "mob_mud_boar_charge_hit", 1.0, 1.0, "minecraft:entity.hoglin.attack", 1.0, 0.8),
    (230, "mob_mud_boar_hurt", 0.9, 1.0, "minecraft:entity.hoglin.hurt", 0.9, 1.1),
    (280, "mob_mud_boar_death", 1.0, 1.0, "minecraft:entity.hoglin.death", 0.9, 1.0),
]
