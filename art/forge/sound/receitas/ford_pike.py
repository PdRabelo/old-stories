"""Receita `ford_pike`: o Bocudo do Vau (sons `mob_ford_pike_*`).

Identidade: peixe não tem voz. O bicho se reconhece por **osso e água limpa**: mandíbula (estalo seco de osso e o oco da boca, `racha`/madeira
oca), guelra (aba molhada que bate em leque, três a quatro vezes), corpo (a água empurrada, em 150 a 900 Hz, sem espuma grossa) e bolha solta
(gota que ressoa). Tudo claro e frio, sem lama e sem grave de baixo-ventre: o contrário do Sapo-boi do Brejo, que é papo, muco e barro. Os mesmos
quatro elementos aparecem dentro e fora d'água, em proporções diferentes, para o jogador reconhecer o mesmo bicho.

Cada aviso tem um desenho que se reconhece sozinho: **guelra que bate em leque, água empurrada para trás e bolhas que sobem, e um tranco curto de
água quando ele dispara** = o bote (cala antes do estalo); **dois toquinhos de osso** = beliscada; **a água que se rasga** = salto. O som calmo é
uma ondulação rara, nunca o leque de guelra, senão estraga o aviso.

Fica reservado aos parentes (peixe de rio maior, bagre, cardume de pequenos): bocarra molhada com sucção, grunhido de bagre, mordida com
espuma, e a água batendo grossa e grave."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

SWIRL = (("respingo_0116", 0.10, 0.7), ("respingo_0112", 0.0, 0.6), ("respingo_0115", 0.0, 0.7), ("respingo_0116", 0.30, 0.6))
BUBBLE = ("respingo_0035", "respingo_0036", "respingo_0037", "respingo_0009", "respingo_0008")
DROPS = ("gota_0059", "gota_0062", "gota_0064", "gota_0065", "gota_0066", "gota_0052")
FLAPS = ("respingo_0072", "respingo_0074", "respingo_0071", "respingo_0073")        # a aba da guelra: slap miúdo na água
BONE = (("racha_0008", 0), ("racha_0008", 1), ("racha_0037", 0), ("racha_0037", 1))
HOLLOW = ("madeira_0049", "batida_0033", "madeira_0015", "madeira_0021")
TAILS = ("respingo_0073", "respingo_0070", "respingo_0064", "respingo_0074")
SPLASH = (("respingo_0056", "respingo_0018"), ("respingo_0069", "respingo_0054"), ("respingo_0018", "respingo_0055"), ("respingo_0027", "respingo_0056"))


def _flaps(d, v, at, count, step, db, fall=2.0):
    """A guelra abrindo: abas molhadas em leque, cada uma um pouco mais baixa e de uma gravação."""
    for i in range(count):
        h = m.onset(m.clip(FLAPS[(v + i) % 4]), gate=0.2)
        d.put(at + i * step, m.decay(m.punch(h, -2), 0.07), db - fall * i, (500, 7000))


def _bubble(d, at, db, v, send=0.0):
    b = m.clip(BUBBLE[v % 5])
    d.put(at, m.shape(b, [(0, 0), (0.01, 1), (len(b) / SR * 0.8, 0.5), (len(b) / SR, 0)]), db, (200, 3500), send)


def _swirl(v, seconds, shift=0):
    name, a, n = SWIRL[v % 4]
    return m.clip(name, a, min(n, seconds))


@recipe("ford_pike", {"ambient": ("impact", 1.0, False), "bite_warn": ("impact", 0.58, False), "bite": ("impact", 0.6, False),
                      "nip": ("impact", 0.35, False), "hurt": ("impact", 0.55, False), "death": ("impact", 1.4, False),
                      "splash": ("impact", 0.7, False)})
def ford_pike(ctx, kind="ambient"):
    """`ambient` ondulação rara. `bite_warn` guelra em leque, água empurrada, bolhas e o tranco da investida. `bite` o estalo da mandíbula e a água que estoura.
    `nip` dois toques de osso. `hurt` o corpo que torce. `death` os últimos arrancos. `splash` o corpo furando a superfície."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":
        step = v % 5
        if step == 0:                                      # o corpo desloca um pouco de água ao passar
            s = m.shape(_swirl(v, 0.6), [(0, 0), (0.15, 1), (0.3, 0.6), (0.55, 0)])
            d.put(0, s, 0, (120, 2500), 0.12)
            _bubble(d, 0.32, -8, v, 0.08)
        elif step == 1:                                    # duas bolhas soltas
            _bubble(d, 0, -1, v, 0.1)
            _bubble(d, 0.21, -6, v + 1, 0.1)
        elif step == 2:                                    # um golpe de cauda miúdo e a marola que sobra
            d.put(0, m.decay(m.onset(m.clip(TAILS[v % 4])), 0.25), -2, (250, 5000), 0.08)
            d.put(0.1, m.shape(m.clip("respingo_0115", 0.44, 0.5), [(0, 0), (0.1, 1), (0.5, 0)]), -10, (120, 2000), 0.1)
        elif step == 3:                                    # a boca abre e fecha na superfície: um beijo de água
            d.put(0, m.decay(m.onset(m.clip(BUBBLE[3])), 0.15), -1, (200, 3500), 0.1)
            d.put(0.17, m.shape(m.clip(DROPS[v % 6]), [(0, 0), (0.01, 1), (0.16, 0)]), -9, (300, 5000), 0.15)
        else:                                              # gotas que escorrem do focinho e uma onda curta
            for k, t in enumerate((0, 0.18, 0.37)):
                d.put(t, m.shape(m.clip(DROPS[(v + k) % 6]), [(0, 0), (0.01, 1), (0.16, 0)]), -3 - 3 * k, (300, 5000), 0.15)
            d.put(0.1, m.shape(_swirl(v + 1, 0.5), [(0, 0), (0.2, 1), (0.5, 0)]), -9, (120, 2200), 0.1)
        return d.mix(0.6, 0.9, 90, soften=2)
    if kind == "bite_warn":
        #  guelra em leque (0 a 0,3 s), água empurrada para trás (recuo, 0,1 a 0,4 s), bolhas subindo, e o tranco curto da investida aos 0,45 s; cala aos 0,53 s
        _flaps(d, v, 0.0, 3 + v % 2, 0.075, -1)
        w = m.shape(_swirl(v, 0.5), [(0, 0), (0.12, 1), (0.28, 0.8), (0.45, 0)])
        d.put(0.06, w, -3, (100, 1800), 0.1)
        for k, t in enumerate((0.14, 0.24, 0.33)):
            _bubble(d, t, -9 - 1.5 * k, v + k, 0.1)
        rush = m.onset(m.clip(("respingo_0113", "respingo_0113", "respingo_0073", "respingo_0074")[v % 4]), gate=0.15)
        d.put(0.425, m.decay(m.punch(rush, -2), 0.06), -4, (250, 4500))
        return d.mix(0.3, 0.9, 90, soften=2)
    if kind == "bite":
        #  a mandíbula fecha: osso seco na frente, o oco da boca, a água que estoura no cruzamento, uma marola atrás
        bn, bi = BONE[v % 4]
        d.put(0, m.punch(m.decay(m.onset(m.hits(bn)[bi], gate=0.3), 0.1), -3), 0, (1200, 9000), 0.04)
        d.put(0.0, m.decay(m.onset(m.clip(HOLLOW[v % 4])), 0.12), -4, (250, 3000), 0.04)
        d.put(0.004, m.decay(m.onset(m.clip(TAILS[(v + 1) % 4])), 0.22), -4, (350, 6500), 0.1)
        _bubble(d, 0.035, -7, v, 0.12)
        d.put(0.1, m.shape(m.clip("respingo_0115", 0.44, 0.45), [(0, 0), (0.08, 1), (0.45, 0)]), -14, (120, 1800), 0.1)
        return d.mix(0.4, 0.9, 110, glue=0.5, soften=2)
    if kind == "nip":
        #  dois toquinhos de osso, miúdos, e uma gota de água
        bn, bi = BONE[(v + 2) % 4]
        h = m.hits(bn)
        d.put(0, m.decay(m.onset(h[bi % len(h)], gate=0.3), 0.06), 0, (1500, 6500))
        d.put(0.085, m.decay(m.onset(h[(bi + 1) % len(h)], gate=0.3), 0.05), -4, (1500, 6500))
        d.put(0, m.decay(m.onset(m.clip(("batida_0033", "madeira_0049", "madeira_0100", "batida_0005")[v % 4])), 0.06), -8, (400, 4000))
        d.put(0.05, m.shape(m.clip(DROPS[v % 6]), [(0, 0), (0.01, 1), (0.14, 0)]), -12, (400, 5000), 0.08)
        return d.mix(0.2, 0.9, 150, soften=6)
    if kind == "hurt":
        #  o corpo torce em C: cauda que bate na água, a guelra que escancara e o osso da boca abrindo
        d.put(0, m.decay(m.onset(m.clip(TAILS[v % 4])), 0.3), 0, (200, 4200), 0.1)
        _flaps(d, v + 1, 0.05, 2, 0.06, -6)
        bn, bi = BONE[(v + 1) % 4]
        d.put(0.07, m.decay(m.onset(m.hits(bn)[bi], gate=0.3), 0.07), -7, (1500, 6500))
        _bubble(d, 0.12, -9, v + 2, 0.1)
        d.put(0.12, m.shape(_swirl(v, 0.4), [(0, 0), (0.08, 1), (0.4, 0)]), -11, (120, 2000), 0.1)
        return d.mix(0.3, 0.9, 100, soften=4)
    if kind == "death":
        #  três arrancos cada vez mais fracos e espaçados, a guelra que só treme, o ar que sai em bolhas, a água que assenta
        for k, (t, db) in enumerate(((0, 0), (0.26, -5), (0.58, -10))):
            d.put(t, m.decay(m.onset(m.clip(TAILS[(v + k) % 4])), 0.3), db, (180, 4200), 0.12)
            _flaps(d, v + k, t + 0.03, 2, 0.07, db - 6)
        bn, bi = BONE[v % 4]
        d.put(0.02, m.decay(m.onset(m.hits(bn)[bi], gate=0.3), 0.07), -6, (1500, 8000))
        for k, t in enumerate((0.75, 0.93, 1.08)):
            _bubble(d, t, -9 - 2 * k, v + k, 0.15)
        d.put(0.7, m.shape(m.clip("respingo_0116", 0.2, 0.6), [(0, 0), (0.2, 1), (0.6, 0)]), -14, (120, 1800), 0.12)
        return d.mix(0.8, 0.9, 90, soften=5)
    #  splash: o corpo fura a superfície (a mesma em sair e em entrar)
    a, b = SPLASH[v % 4]
    d.put(0, m.decay(m.onset(m.clip(a), gate=0.2), 0.28), 0, (250, 9000), 0.1)
    d.put(0.0, m.decay(m.onset(m.clip(b), gate=0.2), 0.35), -5, (120, 2500), 0.1)
    for k, t in enumerate(np.sort(ctx.rng.uniform(0.12, 0.5, 3))):
        d.put(float(t), m.shape(m.clip(DROPS[(v + k) % 6]), [(0, 0), (0.01, 1), (0.16, 0)]), -21 - 2 * k, (350, 5000), 0.1)
    return d.mix(0.5, 0.9, 110, soften=2)


#  para `lote conjunto`: nada calmo, o bote duas vezes (um acerta), beliscada, dor, salto, morte
SEQUENCIA = [
    (0, "mob_ford_pike_ambient", 0.5, 1.0, "minecraft:entity.fish.swim", 0.25, 1.3),
    (60, "mob_ford_pike_bite_warn", 0.7, 1.0, "minecraft:block.bubble_column.whirlpool_inside", 0.7, 1.7),
    (72, "mob_ford_pike_bite", 0.8, 1.0, "minecraft:entity.evoker_fangs.attack", 0.55, 1.9),
    (120, "mob_ford_pike_bite_warn", 0.7, 1.0, "minecraft:block.bubble_column.whirlpool_inside", 0.7, 1.7),
    (132, "mob_ford_pike_bite", 0.8, 1.0, "minecraft:entity.evoker_fangs.attack", 0.55, 1.9),
    (160, "mob_ford_pike_nip", 0.6, 1.0, "minecraft:entity.evoker_fangs.attack", 0.4, 2.0),
    (180, "mob_ford_pike_hurt", 0.9, 1.0, "minecraft:entity.cod.hurt", 0.9, 0.9),
    (230, "mob_ford_pike_splash", 0.6, 1.0, "minecraft:entity.generic.splash", 0.45, 1.5),
    (260, "mob_ford_pike_splash", 0.6, 1.0, "minecraft:entity.generic.splash", 0.45, 1.5),
    (300, "mob_ford_pike_death", 0.9, 1.0, "minecraft:entity.cod.death", 0.9, 0.9),
]
