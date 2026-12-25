"""Receita `wolf`: a voz do Lobo da Campina (sons `mob_wolf_*`).

Identidade: garganta de canídeo magro, de peito fundo mas não enorme. O rosnado é grão vivo (as pregas batendo 20 a 40 vezes por segundo) com
o corpo entre 200 e 900 Hz, ar entre os dentes por cima e um peito discreto por baixo; o uivo é limpo e aberto. Tudo é cão ou lobo gravado e
passa pela mesma garganta (`_throat`), para aviso, mordida e dor saírem do mesmo bicho. É um animal são: nenhuma camada de monstro.

Cada aviso tem um desenho que se reconhece sozinho: **rosnado longo que incha e volta** = afaste-se (repete); **uivo** = vem a alcateia;
**arranque curto que cala** = mordida; **latido e depois um fio que cresce até calar** = salto. O som calmo nunca rosna, senão estraga o aviso.

Fica reservado ao Lobo Corrompido: tom mais baixo que o da gravação (aqui o deslocamento é de no máximo 3 semitons e só na camada do peito e nos
ganidos de cão pequeno), garganta dobrada ou molhada (gosma, gorgolejo), estalo de osso solto, respiração que falha, rosnado ao contrário e
saturação forte. Ele não uiva."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

#  rosnados longos (gravação, começo): cães grandes; e os de cima, de cão menor, que dão dente
GROWLS = (("rosnado_0016", 0.10, 0.98), ("rosnado_0049", 2.66, 1.24), ("rosnado_0016", 1.62, 1.12), ("rosnado_0016", 3.16, 0.92))
TEETH = (("rosnado_0029", 0.02), ("rosnado_0030", 0.10), ("rosnado_0027", 0.80), ("rosnado_0029", 2.15))
#  arranques curtos, de boca aberta
SNARLS = (("rosnado_0049", 4.51), ("rosnado_0020", 0.37), ("rosnado_0046", 3.30), ("rosnado_0015", 1.86))
BARKS = (("rosnado_0044", 5.30), ("cachorro_0080", 0.32), ("rosnado_0010", 1.58))
YELPS = (("cachorro_0015", 2.20, 0.22, -3.0), ("cachorro_0044", 0.14, 0.20, -1.5), ("cachorro_0015", 1.11, 0.30, -3.0), ("cachorro_0044", 1.65, 0.20, -2.0))


def _throat(x, drive=1.2):
    """A garganta comum: duas ressonâncias fixas (o tubo do bicho) e uma saturação leve que junta as camadas."""
    x = dsp.peak(dsp.peak(x, 520, 0.9, 3.0), 1350, 1.1, 2.5)
    p = np.abs(x).max() + 1e-9
    return dsp.soft(x / p, drive) * p


def _rise(x, seconds):
    n = min(len(x), int(seconds * SR))
    x = x.copy()
    x[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    return x


def _splice(a, b, blend=0.12):
    """Emenda duas partes da mesma voz: procura o encaixe de fase, senão a nota do uivo some no cruzamento."""
    k, reach = int(blend * SR), int(0.006 * SR)
    end = a[-k:]
    at = max(range(0, reach), key=lambda i: float(np.dot(end, b[i:i + k])))
    b, w = b[at:].copy(), np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    return np.concatenate([a[:-k], end * (1 - w) + b[:k] * w, b[k:]])


def _far(x):
    return dsp.lowpass(x, 1900, order=2)


@recipe("wolf", {"ambient": ("impact", 1.1, False), "growl": ("impact", 1.45, False), "howl": ("impact", 3.3, False),
                   "bite_warn": ("impact", 0.45, False), "bite": ("impact", 0.45, False), "leap_warn": ("impact", 0.7, False),
                   "leap_bite": ("impact", 0.75, False), "hurt": ("impact", 0.6, False), "death": ("impact", 1.7, False)})
def wolf(ctx, kind="growl"):
    """`ambient` fareja e bufa. `growl` o aviso que se repete. `howl` chama a alcateia. `bite_warn`/`bite` a bocada. `leap_warn`/`leap_bite` o salto."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":                                  # focinho: três fungadas, ou um bufo; sem rosnar
        name, at, step = (("cachorro_0014", 1.36, 0), ("cachorro_0053", 1.55, 1), ("cachorro_0014", 2.44, 0), ("cachorro_0064", 1.60, 2))[v % 4]
        if step == 0:                                      # bufo pelo nariz, e o ar que volta
            d.put(0, _rise(m.clip(name, at, 0.34), 0.012), 0, (180, 5200), 0.05)
            d.put(0.40, m.shape(m.clip("cachorro_0064", 0.62 + 0.8 * (v % 3), 0.3), [(0, 0), (0.1, 1), (0.28, 0)]), -9, (350, 4500), 0.05)
        elif step == 1:                                    # três fungadas curtas, como na animação
            for i, (t, db) in enumerate(((0, -3), (0.21, 0), (0.44, -2))):
                d.put(t, m.shape(m.clip("cachorro_0014", (3.06, 1.40, 0.28)[i], 0.16), [(0, 0), (0.03, 1), (0.13, 0)]), db, (500, 6000), 0.04)
                d.put(t, m.shape(m.clip(name, at + 0.17 * i, 0.16), [(0, 0), (0.02, 1), (0.12, 0)]), db - 5, (140, 1800))
        else:                                              # resfolega duas vezes e solta o ar
            d.put(0, m.shape(m.clip(name, at, 0.85), [(0, 0), (0.03, 1), (0.5, 0.7), (0.82, 0)]), 0, (200, 4800), 0.05)
            d.put(0.02, m.shape(m.clip("cachorro_0014", 2.44, 0.3), [(0, 0), (0.03, 1), (0.25, 0)]), -6, (160, 2500), 0.05)
        return d.mix(0.5, 0.6, 130, soften=2)
    if kind == "growl":
        name, at, length = GROWLS[v % 4]
        x = m.clip(name, at, length)
        if length < 1.2:
            x = m.stretch(x, 1.26 / length, ctx.rng, 0.12)
        swell = [(0, 0), (0.05, 0.62), (0.55, 1.0), (0.95, 0.75), (1.28, 0)]        # incha uma vez: a puxada da animação, e emenda na próxima
        x = m.shape(x, swell)
        d.put(0, _throat(x), 0, (150, 5000), 0.05)
        d.put(0, m.shift(x, -3, ctx.rng), -5, (75, 330))                            # peito
        tn, ta = TEETH[v % 4]
        d.put(0.01, m.mimic(m.shape(m.clip(tn, ta, 1.1), [(0, 0), (0.1, 0.6), (0.6, 1), (1.08, 0)]), x, 0.6), -7, (900, 7000), 0.05)      # dente
        d.put(0, m.mimic(m.loop_of(m.clip("cachorro_0064", 0, 3.2), 1.3, 0.3), x, 0.85), -13, (1800, 7500))                              # ar
        return d.mix(0.6, 0.6, 75, glue=0.7, soften=2)
    if kind == "howl":
        #  o ar que entra, a voz que quebra para cima, a nota, e a queda; aos 1,25 s (o tick em que a alcateia entra) outro lobo responde longe
        d.put(0, m.shape(m.reverse(m.clip("cachorro_0014", 2.44, 0.3)), [(0, 0.2), (0.2, 1), (0.28, 0)]), -15, (300, 5000))
        if v % 2 == 0:
            x = _splice(m.clip("cachorro_0067", 0.0, 0.95), m.clip("cachorro_0067", 2.62, 0.60))
            far = m.clip("cachorro_0065", 0.10, 1.9)
        else:
            x = m.clip("cachorro_0032", 0.47, 1.65)
            far = m.clip("cachorro_0059", 0.04, 1.9)
        x = m.shape(x, [(0, 0), (0.06, 0.7), (0.3, 1), (0.85, 0.9), (1.25, 0.5), (1.6, 0)])
        d.put(0.17, _throat(x, 0.6), 0, (240, 7000), 0.34)
        d.put(0.17, m.shape(m.clip("cachorro_0056", 0.03, 0.34), [(0, 0), (0.05, 1), (0.16, 0.5), (0.32, 0)]), -9, (300, 4500), 0.2)      # a quebra
        d.put(1.25, m.shape(_far(far), [(0, 0), (0.25, 1), (0.9, 0.8), (1.8, 0)]), -20, (300, 1900), 1.1)
        return d.mix(2.0, 0.7, 170)
    if kind == "bite_warn":                                # cala aos 0,36 s: a boca fecha no tick 8
        name, at = SNARLS[v % 4]
        x = m.shape(m.clip(name, at, 0.38), [(0, 0), (0.012, 1), (0.2, 0.85), (0.36, 0)])
        d.put(0, _throat(x, 1.8), 0, (180, 6000), 0.04)
        d.put(0, m.shift(x, -3, ctx.rng), -7, (90, 380))
        gn, ga, _ = GROWLS[(v + 1) % 4]
        d.put(0, m.mimic(m.clip(gn, ga + 0.3, 0.36), x, 0.8), -4, (200, 3000))
        return d.mix(0.4, 0.6, 85, glue=0.8, soften=2)
    if kind in ("bite", "leap_bite"):
        heavy = kind == "leap_bite"
        #  dentes que se encontram: seco, curto, dois contatos
        tooth = m.pick(ctx, ("racha_0065", "racha_0067", "racha_0018", "racha_0007"))
        d.put(0, m.punch(m.decay(_onset(m.clip(tooth)), 0.11), -7), -4, (900, 7000), 0.04)
        d.put(0.017, m.punch(m.decay(_onset(m.clip(m.pick(ctx, ("racha_0040", "racha_0065", "racha_0007", "racha_0067")))), 0.06), -7), -9, (1500, 8000))
        d.put(0, m.punch(m.decay(_onset(m.clip(m.pick(ctx, ("sopro_0057", "sopro_0059", "sopro_0060", "sopro_0058")))), 0.2 if heavy else 0.15), -5), 0, (130, 1300))
        d.put(0.006, m.decay(_onset(m.clip(m.pick(ctx, ("variado_0156", "variado_0154", "variado_0155")))), 0.2), -4, (700, 6500), 0.04)         # boca
        #  a garganta atrás dos dentes, fechada: é o mesmo bicho do aviso
        gn, ga = (("rosnado_0016", 1.97), ("rosnado_0029", 3.42), ("rosnado_0049", 3.20), ("rosnado_0016", 5.10))[v % 4]
        hold = m.clip(gn, ga, 0.62 if heavy else 0.26)
        if heavy:                                          # sacode a presa: três puxões
            hold = m.shape(hold, [(0, 0.3), (0.05, 1), (0.16, 0.35), (0.25, 0.9), (0.36, 0.3), (0.44, 0.6), (0.6, 0)])
            d.put(0, m.decay(_onset(m.clip(m.pick(ctx, ("objeto_0033", "objeto_0034")))), 0.3), -3, (110, 2500))            # o corpo que chega
            d.put(0.0, m.decay(_onset(m.clip(m.pick(ctx, ("pancada_0036", "pancada_0038")))), 0.2), -4, (80, 500))
        else:
            hold = m.shape(hold, [(0, 0.4), (0.03, 1), (0.24, 0)])
        d.put(0.01, _throat(hold, 1.6), -5 if heavy else -7, (200, 3800), 0.04)
        return d.mix(0.4, 0.6, 85, glue=1.4, soften=2)
    if kind == "leap_warn":                                # latido no tick 0; o fio cresce e cala aos 0,58 s, quando ele sai do chão
        name, at = BARKS[v % 3]
        b = m.clip(name, at, 0.26)
        if name == "rosnado_0010":
            b = m.shift(b, -3, ctx.rng)
        b = m.shape(b, [(0, 0), (0.008, 1), (0.13, 0.9), (0.25, 0)])
        d.put(0, _throat(b, 1.5), 1, (200, 6500), 0.08)
        d.put(0, m.shift(b, -3, ctx.rng), -7, (100, 420))
        sn, sa = (("rosnado_0016", 4.95), ("rosnado_0049", 3.10), ("rosnado_0029", 2.25))[v % 3]
        x = m.shape(m.clip(sn, sa, 0.44), [(0, 0.15), (0.2, 0.5), (0.36, 1), (0.41, 0)])
        d.put(0.17, _throat(x, 2.0), -3, (220, 6000))
        d.put(0.17, m.mimic(m.clip("cachorro_0064", 0.1, 0.44), x, 0.9), -13, (2000, 7500))
        return d.mix(0.5, 0.6, 95, glue=0.7, soften=2)
    if kind == "hurt":                                     # o ganido, e logo os dentes de novo
        name, at, length, tone = YELPS[v % 4]
        x = _rise(m.shift(m.clip(name, at, length), tone, ctx.rng), 0.004)
        d.put(0, _throat(x, 0.8), 0, (260, 7000), 0.08)
        d.put(0, m.shape(m.clip("cachorro_0014", (1.40, 2.46, 3.08, 1.42)[v % 4], 0.2), [(0, 1), (0.05, 0.7), (0.18, 0)]), -9, (300, 5000))       # ar expulso
        gn, ga, _ = GROWLS[v % 4]
        d.put(0.16, _throat(m.shape(m.clip(gn, ga + 0.2, 0.36), [(0, 0), (0.1, 1), (0.34, 0)]), 1.4), -9, (170, 3000))
        return d.mix(0.5, 0.6, 120, soften=2)
    #  morte: um ganido curto, o lamento que cai com a cabeça, o último ar
    name, at, length, tone = YELPS[(v * 2) % 4]
    d.put(0, _throat(_rise(m.shift(m.clip(name, at, length), tone, ctx.rng), 0.004), 0.8), 0, (260, 7000), 0.1)
    name, at, length, tone = (("cachorro_0012", 0.16, 0.62, -3), ("cachorro_0037", 0.24, 0.76, -1))[v % 2]
    cry = m.shift(m.clip(name, at, length), tone, ctx.rng)
    d.put(0.20, m.shape(cry, [(0, 0), (0.08, 0.8), (0.3, 0.7), (length - 0.02, 0)]), -4, (220, 5000), 0.12)
    gn, ga, _ = GROWLS[(v + 1) % 4]
    d.put(0.22, m.mimic(m.stretch(m.clip(gn, ga + 0.2, 0.7), 1.1, ctx.rng), cry, 0.5), -11, (150, 1800))
    d.put(0.86, m.shape(m.stretch(m.clip("cachorro_0014", 2.44, 0.34), 1.9, ctx.rng), [(0, 0), (0.16, 1), (0.34, 0.5), (0.62, 0)]), -10, (200, 3800), 0.08)
    return d.mix(0.8, 0.6, 120, soften=2)


def _onset(x, lead=0.0015):
    """Corta o que vem antes do ataque: o golpe cai no tick."""
    e = np.abs(x)
    a = max(0, int(np.argmax(e > e.max() * 0.25)) - int(lead * SR))
    x = x[a:].copy()
    n = int(0.001 * SR)
    x[:n] *= np.linspace(0, 1, n)
    return x


#  para `lote conjunto`: calmo, aviso duas vezes, uivo, mordida, salto, dor, morte
SEQUENCIA = [
    (0, "mob_wolf_ambient", 0.5, 1.0, "minecraft:entity.wolf.ambient", 0.6, 0.85),
    (40, "mob_wolf_growl", 0.8, 1.0, "minecraft:entity.wolf.growl", 1.0, 0.85),
    (68, "mob_wolf_growl", 0.8, 1.0, "minecraft:entity.wolf.growl", 1.0, 0.85),
    (96, "mob_wolf_howl", 2.0, 1.0, "minecraft:entity.wolf.howl", 2.0, 0.95),
    (170, "mob_wolf_bite_warn", 0.8, 1.0, "minecraft:entity.wolf.growl", 0.6, 1.25),
    (178, "mob_wolf_bite", 1.0, 1.0, "minecraft:entity.fox.bite", 1.0, 0.75),
    (210, "mob_wolf_leap_warn", 0.95, 1.0, "minecraft:entity.wolf.ambient", 1.1, 1.15),
    (226, "mob_wolf_leap_bite", 1.0, 1.0, "minecraft:entity.fox.bite", 1.0, 0.65),
    (260, "mob_wolf_hurt", 0.8, 1.0, "minecraft:entity.wolf.hurt", 0.9, 0.9),
    (276, "mob_wolf_hurt", 0.8, 1.0, "minecraft:entity.wolf.hurt", 0.9, 0.9),
    (300, "mob_wolf_death", 0.8, 1.0, "minecraft:entity.wolf.death", 0.9, 0.9),
]
