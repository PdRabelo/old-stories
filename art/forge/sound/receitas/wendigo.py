"""Receita `wendigo`: a voz do Wendigo, "a fome que anda" (sons `mob_wendigo_*`).

Identidade: um homem que virou cervo sem terminar de virar nenhum dos dois. A voz é **dois bichos na mesma garganta**: soluço e choro de homem adulto,
grave e rouco, e berro de vaca e de touro (o mais perto de cervo que a biblioteca tem), emendados no mesmo corpo (`_throat`: duas ressonâncias baixas,
380 e 1000 Hz, e uma saturação leve). Em volta, três coisas que só ele tem: **respiração de quem passa fome** (curta, seca, ofegante), **osso** (junta que
estala, costela que chocalha, galhada que bate) e **gelo** (chão que racha). Nada de rosnado de cachorro: a ameaça vem do que é quase gente, e o choro é
a parte que incomoda.

Cada aviso tem um desenho que se reconhece sozinho: **inspira seco e cala** = garras; **gemido grave que incha** = garras em X; **estalo de mandíbula,
duas vezes** = mordida; **berro de cervo e galhada batendo** = cabeçada; **grito curto de homem** = salto; **unhas arrastando e um gemido que cresce** =
Debulhada; **lamento longo de homem que vira berro** = Uivo da Fome. O som calmo é só respiração, nunca uma voz de ataque.

Fica reservado ao Lobo Corrompido e ao Lobo da Campina: rosnado, ganido, latido, garganta molhada de gosma. Aqui nenhuma gravação de cão."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

SOBS = "gemido_0035"                                       # homem soluçando, grave: um soluço por golpe
CRY = "gemido_0021"                                        # homem chorando: três choros de ~1 s
#  berros de frente (nome, começo, duração): cavalo, fera e gato de lamento, nunca o "muu"; vaca e touro ficam só no peito
BELLS = (("gado_0087", 0.0, 1.0), ("gado_0011", 1.25, 1.0), ("fera_0013", 0.0, 1.2), ("gado_0048", 0.9, 1.0), ("gado_0009", 0.3, 0.6), ("gato_0011", 0.0, 1.3))
CHEST = ("gado_0025", "gado_0004")
INH = "voz_0019"                                           # o ar que entra nos avisos; a respiração do calmo é outra (voz_0020)
BULL = "gado_0025"                                         # touro grave, longo
HOWLER = "gato_0010"                                       # lamento longo de bicho, quase gente
BREATH = "voz_0020"                                        # respiração de homem, ofegante
WET_BREATH = "chiado_0038"                                 # respiração úmida, de zumbi (só corpo, sem tom fixo?)
GROAN = "respiracao_0024"                                  # suspiro rouco que cai
JOINTS = ("racha_0063", "racha_0064")                      # junta estalando
BONES = ("racha_0037", "racha_0018", "racha_0007", "racha_0008")
RIBS = "chocalho_0013"                                     # ossos chocalhando
KNOCKS = "batida_0120"                                     # madeira batendo em madeira: galhada
ICE = ("esmaga_0084", "esmaga_0068", "estilhaco_0104")
TEAR = ("rasgo_0001", "rasgo_0003", "rasgo_0004")
THUDS = ("pancada_0009", "pancada_0014", "pancada_0066", "pancada_0071")
DRAG = ("ferramenta_0058", "ferramenta_0014", "esmaga_0083", "pedra_0010")


def _c(name, start=0.0, seconds=None):
    """Recorte que nunca passa do fim da gravação: o começo recua para caber."""
    dur = len(m._read(name)) / SR
    if seconds is not None:
        start = min(start, max(0.0, dur - min(seconds, dur)))
    return m.clip(name, start, seconds)


def _o(x, gate=0.25):
    return m.onset(x, 0.0015, gate)


def _h(name, k, gap=0.25, seconds=None):
    """O `k`-ésimo golpe (soluço, estalo, respiração) de uma gravação."""
    s = m.hits(name, gap, seconds)
    return s[k % len(s)]


def _throat(x, drive=1.0):
    """A garganta comum de homem e de cervo: duas ressonâncias baixas e uma saturação leve."""
    x = dsp.peak(dsp.peak(x, 380, 0.9, 3.0), 1000, 1.1, 2.5)
    p = np.abs(x).max() + 1e-9
    return dsp.soft(x / p, drive) * p


def _bell(k, seconds):
    name, at, length = BELLS[k % len(BELLS)]
    return _c(name, at, min(length, seconds))


def _long(x, seconds, ctx):
    """O mesmo choro, esticado sem mudar o tom."""
    return m.stretch(x, seconds / (len(x) / SR), ctx.rng, 0.1)[:int(seconds * SR)]


def _down(x, st, ctx):
    return m.shift(x, -st, ctx.rng) if st else x


def _joint(ctx, k, seconds=0.3):
    """Uma junta que estala, já amansada: o clique de gravação sozinho vira o pico do som e esconde a respiração."""
    return m.punch(m.shape(_o(_c(JOINTS[k % 2], 0.3 * (k % 3), seconds + 0.3), 0.2)[:int(seconds * SR)], [(0, 1), (0.02, 1), (seconds, 0)]), -8)


def _inhale(name, k, ctx, seconds=0.4):
    """Respiração ao contrário: o ar que entra, crescendo até cortar."""
    x = m.reverse(_h(name, k, 0.2)[:int(seconds * SR)])
    x = m.onset(x, 0.0015, 0.05)
    return m.shape(x, [(0, 0.3), (len(x) / SR * 0.85, 1), (len(x) / SR, 0)])


@recipe("wendigo", {
    "ambient": ("ambient", 2.2, False), "hurt": ("impact", 0.7, False), "death": ("impact", 2.6, False),
    "claw_warn": ("impact", 0.5, False), "claw_hit": ("impact", 0.45, False),
    "rake_warn": ("impact", 0.6, False), "rake_hit": ("impact", 0.6, False),
    "bite_warn": ("impact", 0.5, False), "bite_hit": ("impact", 0.5, False),
    "gore_warn": ("impact", 0.95, False), "gore_hit": ("impact", 0.8, False),
    "pounce_warn": ("impact", 0.5, False), "pounce_land": ("impact", 1.2, False), "pounce_hit": ("impact", 0.5, False),
    "slam_warn": ("impact", 1.55, False), "slam_hit": ("impact", 1.5, False),
    "howl_warn": ("impact", 1.5, False), "howl_burst": ("impact", 1.7, False)})
def wendigo(ctx, kind="claw_hit"):
    """`ambient` fome: respiração e um soluço. `hurt`/`death` a voz. `claw_*` garras. `rake_*` duas garras em X (`rake_hit` é o 2º, mais pesado).
    `bite_*` mordida. `gore_*` cabeçada de galhada. `pounce_*` salto. `slam_*` Debulhada. `howl_*` Uivo da Fome."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":                                  # só a fome: ar curto e seco, um soluço baixo, uma junta
        d.put(0, m.shape(_h(BREATH, v)[:int(0.55 * SR)], [(0, 0), (0.1, 1), (0.35, 0.7), (0.55, 0)]), 0, (160, 4800), 0.05)
        d.put(1.0, m.shape(_h(BREATH, v + 3)[:int(0.5 * SR)], [(0, 0), (0.1, 1), (0.3, 0.7), (0.5, 0)]), -3, (160, 4800), 0.05)
        sob = _down(_h(SOBS, v * 2 + 1), 3, ctx)
        d.put(0.55 + 0.1 * (v % 3), _throat(sob, 0.6), -7, (140, 3000), 0.1)
        d.put(1.7, _joint(ctx, v, 0.4), -24, (400, 5000))
        return d.mix(0.7, 0.6, 90)
    if kind == "hurt":                                     # choro de homem cortado, berro de vaca por baixo, o ar que sai
        cry = _o(_h(CRY, v * 2 + 1, 0.25)[:int(0.5 * SR)], 0.2)
        d.put(0, _throat(_down(cry, 2, ctx), 1.2), 0, (150, 5000), 0.08)
        bel = _bell(v + 1, 0.6)
        d.put(0.01, _throat(_down(m.shape(bel, [(0, 0), (0.04, 1), (0.4, 0.5), (0.6, 0)]), 3, ctx), 1.0), -4, (120, 3200))
        d.put(0.08, m.shape(_h(BREATH, v + 1)[:int(0.4 * SR)], [(0, 0), (0.05, 1), (0.4, 0)]), -9, (300, 4500))
        d.put(0.02, m.shape(_c(BONES[v % 4]), [(0, 1), (0.1, 0.3), (0.4, 0)]), -16, (600, 6000))
        return d.mix(0.4, 0.6, 100)
    if kind == "death":                                    # o último grito vira suspiro rouco; as costelas chocalham ao cair; o ar acaba
        cry = _long(_h(CRY, (7, 12)[v % 2], 0.25), 0.95, ctx)                      # outro choro que o do uivo (gemido_0021, trechos 8 e 5)
        d.put(0, _throat(_down(m.shape(cry, [(0, 0), (0.03, 1), (0.6, 0.7), (0.95, 0)]), 2, ctx), 1.2), 0, (150, 5000), 0.1)
        d.put(0.05, _throat(_down(m.shape(_bell((2, 5)[v % 2], 1.2), [(0, 0), (0.05, 1), (0.7, 0.6), (1.2, 0)]), 4, ctx), 1.0), -4, (110, 3200), 0.1)
        d.put(0.05, m.shape(_c(CHEST[v % 2], 0.2, 1.1), [(0, 0), (0.1, 1), (1.1, 0)]), -9, (60, 380))
        gr = _h(GROAN, (0, 6)[v % 2], 0.3)
        gl = len(gr) / SR
        d.put(0.8, m.shape(gr, [(0, 0), (0.1, 1), (gl * 0.6, 0.6), (gl, 0)]), -3, (70, 2200), 0.15)
        d.put(0.55, m.shape(_c(RIBS, 0.5 * (v % 3), 1.2), [(0, 0), (0.05, 1), (0.5, 0.5), (1.2, 0)]), -17, (400, 4800), 0.05)
        d.put(0.9, m.punch(m.decay(_o(_c(THUDS[v % 4])), 0.35), -3), -6, (55, 800))
        d.put(1.75, m.shape(_h(BREATH, v + 5)[:int(0.7 * SR)], [(0, 0), (0.12, 1), (0.7, 0)]), -9, (160, 3800), 0.1)
        return d.mix(1.0, 0.6, 60)
    #  ---- garras
    if kind == "claw_warn":                                # inspira seco e cala: o ombro estala
        d.put(0, _inhale(INH, v, ctx, 0.4), 0, (200, 5200), 0.03)
        d.put(0.0, _joint(ctx, v), -17, (400, 5500))
        d.put(0.1, m.shape(_c(DRAG[v % 4], 0.2 * (v % 5), 0.3), [(0, 0), (0.08, 1), (0.3, 0)]), -10, (400, 4500))
        return d.mix(0.3, 0.6, 130, soften=2)
    if kind in ("claw_hit", "rake_hit"):                   # a garra rasga: couro, carne, um "uh" de esforço
        heavy = kind == "rake_hit"
        d.put(0, m.punch(m.decay(_o(_c(THUDS[v % 4])), 0.2 if heavy else 0.14), -3), 0, (70, 1400), 0.03)
        d.put(0.002, m.shape(_c(TEAR[v % 3], 0, 0.4), [(0, 1), (0.1, 0.6), (0.4, 0)]), -4, (500, 5200))
        d.put(0, m.punch(m.decay(_o(_c(BONES[v % 4])), 0.14), -3), -12, (900, 6500))
        grunt = _h(SOBS, v + 4)[:int(0.3 * SR)]
        d.put(0.01, _throat(_down(m.shape(grunt, [(0, 0), (0.03, 1), (0.3, 0)]), 3, ctx), 1.4), -7 if heavy else -9, (120, 2500))
        if heavy:
            d.put(0, m.punch(m.decay(_o(_c(THUDS[(v + 2) % 4])), 0.3), -3), -3, (60, 700))
            d.put(0.03, m.shape(_c(RIBS, 0.4 * (v % 4), 0.4), [(0, 1), (0.4, 0)]), -12, (500, 6000))
        return d.mix(0.3, 0.6, 85, soften=2)
    if kind == "rake_warn":                                # gemido grave que incha e cala: cada braço, uma junta
        bull = m.shape(_c(BULL, 0.0 if v % 2 else 0.9, 0.58), [(0, 0), (0.3, 0.7), (0.5, 1), (0.58, 0)])
        d.put(0, _throat(_down(bull, 0, ctx), 0.8), 0, (70, 2800), 0.06)
        d.put(0, _throat(m.shape(_down(_h(SOBS, v * 3), 3, ctx)[:int(0.5 * SR)], [(0, 0), (0.2, 0.6), (0.4, 1), (0.5, 0)]), 1.0), -5, (120, 2600))
        d.put(0.04, _throat(m.shape(_down(_bell((1, 3, 4)[v % 3], 0.5), 2, ctx), [(0, 0), (0.25, 0.6), (0.4, 1), (0.5, 0)]), 1.0), -3, (250, 3400))
        for t, k in ((0.08, 0), (0.3, 1)):
            d.put(t, _joint(ctx, v + k, 0.25), -19, (400, 5500))
        return d.mix(0.4, 0.6, 60)
    #  ---- mordida
    if kind == "bite_warn":                                # a boca abre: estalo molhado, dois dentes batem, ar
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, BONES))), 0.1), -3), 0, (700, 7000), 0.03)
        d.put(0.12, m.punch(m.decay(_o(_c(m.pick(ctx, BONES, 2))), 0.1), -3), -2, (700, 7000))
        d.put(0, m.shape(_inhale(INH, v, ctx, 0.35), [(0, 0.2), (0.3, 1), (0.35, 0)]), -4, (250, 5000))
        d.put(0.02, m.shape(_c("mastiga_0079", 0.3 * (v % 3), 0.3), [(0, 0), (0.04, 1), (0.3, 0)]), -12, (150, 2200))
        return d.mix(0.3, 0.6, 120)
    if kind == "bite_hit":                                 # a mandíbula fecha: osso que esmaga, carne, o corpo do golpe
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, ("esmaga_0046", "esmaga_0028", "mastiga_0071")))), 0.3), -3), 0, (150, 6500), 0.04)
        d.put(0, m.punch(m.decay(_o(_c(BONES[v % 4])), 0.12), -3), -3, (900, 7000))
        d.put(0, m.punch(m.decay(_o(_c(THUDS[v % 4])), 0.25), -3), 0, (60, 1100))
        d.put(0.01, m.punch(m.decay(_o(_c(THUDS[(v + 1) % 4])), 0.18), -3), -4, (150, 2000))
        d.put(0.03, m.shape(_c("mastiga_0079", 0.5 * (v % 5), 0.4), [(0, 0), (0.04, 1), (0.4, 0)]), -9, (150, 2400))
        d.put(0.06, _throat(_down(m.shape(_h(SOBS, v + 2)[:int(0.35 * SR)], [(0, 0), (0.05, 1), (0.35, 0)]), 3, ctx), 1.3), -10, (120, 2500))
        return d.mix(0.3, 0.6, 85, soften=2)
    #  ---- cabeçada
    if kind == "gore_warn":                                # berro de cervo, a cabeça baixa, a galhada bate duas vezes; cala antes do golpe
        bel = _bell((0, 3, 4)[v % 3], 0.8)
        d.put(0, _throat(_down(m.shape(bel, [(0, 0.3), (0.1, 0.8), (0.4, 1), (0.8, 0)]), 2, ctx), 1.0), 0, (120, 4200), 0.06)
        d.put(0, m.shape(_c(CHEST[v % 2], 0.1, 0.8), [(0, 0), (0.2, 1), (0.8, 0)]), -9, (60, 380))
        k = m.hits(KNOCKS, 0.1)
        for t, i in ((0.52, 0), (0.7, 1)):
            d.put(t, m.punch(m.decay(_o(k[(v + i) % len(k)]), 0.15), -2), -5, (150, 4800))
        d.put(0, _inhale(INH, v + 2, ctx, 0.35), -9, (250, 4500))
        return d.mix(0.4, 0.6, 85)
    if kind == "gore_hit":                                 # galhada e crânio no corpo: madeira e osso pesados, o arremesso
        d.put(0, m.punch(m.decay(_o(_c(THUDS[v % 4])), 0.3), -3), 0, (55, 1200), 0.04)
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, ("racha_0037", "racha_0018", "madeira_0156", "racha_0067")))), 0.3), -3), -2, (250, 6500))
        d.put(0.0, m.punch(m.decay(_o(_c(KNOCKS, 0.0, 0.5)), 0.2), -2), -5, (120, 3500))
        d.put(0.015, m.punch(m.decay(_o(_c("pancada_0097")), 0.5), -3), -5, (60, 900))
        d.put(0.04, m.shape(_c(RIBS, 0.5 * (v % 4), 0.5), [(0, 1), (0.5, 0)]), -11, (500, 6500))
        d.put(0.05, _throat(_down(m.shape(_bell(v + 2, 0.4), [(0, 0), (0.04, 1), (0.4, 0)]), 3, ctx), 1.3), -9, (120, 2800))
        return d.mix(0.5, 0.6, 60, soften=2)
    #  ---- salto
    if kind == "pounce_warn":                              # um grito curto de homem, o ar que entra, as juntas: some antes de sair do chão
        scream = _c(("grito_0017", "grito_0018", "grito_0019", "grito_0021")[v % 4], 0.0, 0.42)
        d.put(0, _throat(_down(m.shape(scream, [(0, 0), (0.03, 1), (0.28, 0.8), (0.42, 0)]), 4, ctx), 1.1), 0, (170, 4800), 0.05)
        d.put(0, _inhale(INH, v + 1, ctx, 0.3), -7, (250, 4500))
        d.put(0.18, _joint(ctx, v), -19, (400, 5500))
        return d.mix(0.3, 0.6, 130)
    if kind == "pounce_land":                              # cai em cima: o chão racha, o peso, as costelas, o ar que sai
        d.put(0, m.punch(m.decay(_o(_c(("pancada_0097", "pancada_0066", "pancada_0071")[v % 3])), 0.6), -4), 0, (50, 1200), 0.05)
        d.put(0, m.punch(m.decay(_o(_c("explosao_0012")), 0.4), -4), -5, (60, 1500))
        d.put(0.005, m.punch(m.decay(_o(_c(ICE[v % 3])), 0.5), -3), -5, (300, 6500))
        d.put(0.02, m.shape(_c(RIBS, 0.5 * (v % 4), 0.9), [(0, 1), (0.6, 0.4), (0.9, 0)]), -9, (400, 6500), 0.05)
        d.put(0.05, m.shape(_c(DRAG[(v + 2) % 4], 0.3 * (v % 3), 0.7), [(0, 0), (0.05, 1), (0.7, 0)]), -11, (300, 4500))
        d.put(0.12, m.shape(_h(BREATH, v + 6)[:int(0.7 * SR)], [(0, 0), (0.1, 1), (0.7, 0)]), -8, (160, 3800), 0.1)
        return d.mix(0.8, 0.6, 50, soften=2)
    if kind == "pounce_hit":                               # só o corpo que leva o salto em cima: peso, armadura, costelas, o ar expulso (o chão é `pounce_land`)
        d.put(0, m.punch(m.decay(_o(_c(THUDS[v % 4])), 0.25), -3), 0, (70, 1400), 0.03)
        d.put(0, m.punch(m.decay(_o(_c(("objeto_0033", "objeto_0034")[v % 2])), 0.2), -3), -4, (200, 3500))
        d.put(0.01, m.shape(_c(RIBS, 0.4 * (v % 4), 0.5), [(0, 1), (0.5, 0)]), -12, (400, 4800))
        d.put(0.0, m.punch(m.decay(_o(_c(BONES[v % 4])), 0.12), -3), -12, (700, 5500))
        d.put(0.02, _throat(_down(m.shape(_h(SOBS, v + 6)[:int(0.35 * SR)], [(0, 0), (0.04, 1), (0.35, 0)]), 3, ctx), 1.3), -8, (120, 2500))
        return d.mix(0.3, 0.6, 85, soften=2)
    #  ---- Debulhada
    if kind == "slam_warn":                                # as unhas arrastam no chão gelado e um gemido cresce; cala antes de bater
        sw = [(0, 0), (0.5, 0.35), (1.1, 0.9), (1.45, 1), (1.52, 0)]
        d.put(0, m.shape(_c(DRAG[v % 4], 0.2 * (v % 4), 1.55), sw), -8, (250, 4800), 0.04)
        d.put(0.05, m.shape(_c(DRAG[(v + 1) % 4], 0.3 * (v % 3), 1.5), sw), -12, (500, 4200))
        moan = _down(m.stretch(_c(BULL, 0.0, 1.0), 1.5, ctx.rng, 0.1), 0, ctx)
        d.put(0.1, _throat(m.shape(moan, sw), 0.9), 0, (70, 2600), 0.06)
        d.put(0.3, _throat(m.shape(_down(_h(SOBS, v * 2), 3, ctx)[:int(1.2 * SR)], [(0, 0), (0.4, 0.5), (1.0, 1), (1.2, 0)]), 1.0), -6, (120, 2600))
        d.put(0.0, m.shape(_h(BREATH, v + 2)[:int(0.8 * SR)], [(0, 0), (0.15, 1), (0.8, 0)]), -9, (250, 4500))
        return d.mix(0.5, 0.6, 60, soften=2)
    if kind == "slam_hit":                                 # as garras racham o gelo e o chão: estilhaço, peso, a onda larga
        d.put(0, m.punch(m.decay(_o(_c(("explosao_0005", "explosao_0010", "explosao_0012")[v % 3])), 0.6), -4), -2, (55, 1500), 0.05)
        d.put(0, m.punch(m.decay(_o(_c(ICE[v % 3])), 0.9), -3), 0, (250, 7000), 0.05)
        d.put(0.01, m.punch(m.decay(_o(_c(("estilhaco_0104", "esmaga_0084", "esmaga_0068")[(v + 1) % 3])), 0.7), -3), -4, (400, 6500))
        d.put(0.015, m.punch(m.decay(_o(_c(("pancada_0097", "pancada_0066", "pancada_0071")[(v + 1) % 3])), 0.8), -3), -3, (55, 900))
        d.put(0.1, m.shape(_c(("pedra_0017", "pedra_0013", "pedra_0010")[v % 3], 0, 1.2), [(0, 0.3), (0.1, 1), (0.8, 0.4), (1.2, 0)]), -9, (300, 5500))
        d.put(0.0, m.shape(_c(RIBS, 0.4 * (v % 4), 0.7), [(0, 1), (0.7, 0)]), -12, (500, 6500))
        return d.mix(0.9, 0.6, 50, soften=2)
    #  ---- Uivo da Fome
    if kind == "howl_warn":                                # ar que entra, e um lamento de homem que cresce e vira berro de bicho; cala antes de soltar
        sw = [(0, 0), (0.2, 0.5), (0.7, 1), (1.2, 0.9), (1.5, 0)]
        wail = _long(_h(CRY, 8, 0.25) if v % 2 == 0 else _h("gemido_0017", 0, 0.2), 1.3, ctx)       # o choro do uivo não é o da morte
        animal = _c((HOWLER, "gado_0008")[v % 2], 0.6 if v % 2 == 0 else 0.0, 1.3)
        d.put(0.0, m.shape(_inhale(INH, v, ctx, 0.45), [(0, 0.5), (0.38, 1), (0.45, 0)]), -11, (200, 4800), 0.04)
        d.put(0.0, _throat(m.shape(_down(wail, 3, ctx), [(0, 0.35), (0.25, 0.6), (0.7, 1), (1.1, 0.9), (1.4, 0)]), 1.0), 0, (120, 4200), 0.1)
        d.put(0.2, m.shape(_down(m.split(_down(wail, 3, ctx), animal, 900), 0, ctx), [(0, 0), (0.3, 0.4), (0.9, 1), (1.3, 0)]), -4, (300, 4500), 0.12)
        d.put(0.3, m.shape(_c(("vento_0016", "vento_0017", "vento_0018")[v % 3], 0.5, 1.0), [(0, 0), (0.4, 0.6), (0.8, 1), (1.0, 0)]), -12, (120, 2200))
        d.put(0.6, m.shape(_c(RIBS, 0.5 * (v % 5), 0.8), [(0, 0), (0.3, 1), (0.8, 0.3)]), -15, (500, 6000))
        return d.mix(1.0, 0.6, 70, soften=2)
    if kind == "howl_burst":                               # o berro solto: touro e homem juntos, o ar que empurra, o gelo que treme
        bull = m.stretch(_h(BULL, 4, 0.3)[:int(1.31 * SR)], 1.2, ctx.rng, 0.1)
        d.put(0, _throat(m.shape(bull, [(0, 0), (0.03, 1), (0.8, 0.8), (1.5, 0)]), 1.2), 0, (70, 3600), 0.1)
        scream = _c(("grito_0018", "grito_0019", "grito_0015")[v % 3], 0.0, 1.4)
        d.put(0.0, m.shape(_down(scream, 4, ctx), [(0, 0), (0.03, 1), (0.7, 0.7), (1.4, 0)]), -3, (160, 4600), 0.1)
        d.put(0.0, m.shape(_bell(v + 3, 1.2), [(0, 0), (0.04, 1), (0.6, 0.5), (1.2, 0)]), -5, (200, 4200))
        d.put(0.0, m.shape(_c(("vento_0016", "vento_0017", "vento_0018")[v % 3], 1.0, 1.7), [(0, 0.5), (0.1, 1), (1.7, 0)]), -9, (100, 2600))
        d.put(0.0, m.punch(m.decay(_o(_c(ICE[v % 3])), 0.6), -3), -12, (400, 6500))
        return d.mix(1.2, 0.6, 55, soften=2)
    raise ValueError(kind)


#  para `lote conjunto`: calmo, garras, mordida, cabeçada, salto, Debulhada, Uivo, dor, morte (volume e tom de hoje, do JSON)
SEQUENCIA = [
    (0, "mob_wendigo_ambient", 0.6, 1.0, None, 0, 1),
    (60, "mob_wendigo_claw_warn", 1.0, 1.0, "minecraft:entity.wolf.growl", 1.1, 0.5),
    (72, "mob_wendigo_claw_hit", 1.0, 1.0, "minecraft:entity.ravager.attack", 1.0, 0.75),
    (120, "mob_wendigo_rake_warn", 1.0, 1.0, "minecraft:entity.hoglin.angry", 1.1, 0.6),
    (133, "mob_wendigo_claw_hit", 1.0, 1.0, "minecraft:entity.ravager.attack", 0.9, 0.85),
    (145, "mob_wendigo_rake_hit", 1.0, 1.0, "minecraft:entity.ravager.attack", 1.1, 0.65),
    (200, "mob_wendigo_bite_warn", 1.0, 1.0, None, 0, 1),
    (212, "mob_wendigo_bite_hit", 1.0, 1.0, "minecraft:entity.ravager.attack", 1.2, 0.55),
    (260, "mob_wendigo_gore_warn", 1.0, 1.0, "minecraft:entity.goat.ram_impact", 0.8, 0.5),
    (280, "mob_wendigo_gore_hit", 1.0, 1.0, "minecraft:block.bone_block.break", 1.2, 0.6),
    (340, "mob_wendigo_pounce_warn", 1.0, 1.0, "minecraft:entity.hoglin.angry", 1.2, 0.45),
    (366, "mob_wendigo_pounce_land", 1.0, 1.0, "minecraft:entity.generic.big_fall", 1.3, 0.6),
    (366, "mob_wendigo_pounce_hit", 1.0, 1.0, None, 0, 1),
    (420, "mob_wendigo_slam_warn", 1.0, 1.0, "minecraft:entity.warden.angry", 1.1, 0.7),
    (452, "mob_wendigo_slam_hit", 1.0, 1.0, "minecraft:block.glass.break", 1.4, 0.5),
    (520, "mob_wendigo_howl_warn", 1.0, 1.0, "minecraft:entity.wolf.howl", 1.4, 0.45),
    (550, "mob_wendigo_howl_burst", 1.0, 1.0, "minecraft:entity.warden.roar", 1.2, 0.8),
    (640, "mob_wendigo_hurt", 1.0, 1.0, None, 0, 1),
    (700, "mob_wendigo_death", 1.0, 1.0, None, 0, 1),
]
