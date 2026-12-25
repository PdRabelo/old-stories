"""Receita `bog_toad`: a voz do Sapo-boi do Brejo (sons `mob_bog_toad_*`).

Identidade: sapo velho, grande e sempre molhado. A voz é grão vivo (as pregas batendo, 25 a 40 vezes por segundo) entre 150 e 900 Hz, com o papo
ressoando por baixo (um peito de criatura, grave, sempre atrás do coaxo) e uma bolha de lama colada em cada emissão: nenhuma voz sai seca. Tudo passa pela mesma garganta
(`_throat`: duas ressonâncias fixas e saturação leve), para ambiente, dor, morte e aviso serem o mesmo bicho. A língua não tem voz: é boca
(gosma que descola, estalo de língua molhada). O brejo entra por baixo (bolha, mergulho), nunca em cima do bicho.

Cada aviso tem um desenho que se reconhece sozinho: **três coaxos que crescem, cada um mais cheio que o outro, e cala** = o papo vai estourar,
saia da área; **boca que descola devagar, num fio úmido, sem voz** = a língua; o estalo da língua é seco e curto, sem corpo de voz. O som calmo
é um coaxo só, baixo e preguiçoso (ou uma bolha), nunca três.

Fica reservado aos parentes (sapo pequeno, arborícola, a poça que fala): coaxo agudo (acima de 1 kHz, como `sapo_0016`/`sapo_0017`), trinado de coro,
bolha limpa sem voz e papo seco."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

#  coaxos de sapo solo (gravação, começo, duração). A de 0,52 s é pulsada e grave; a de 0,94 s tem duas formantes
CROAKS = (("sapo_0007", 0.0, 0.52), ("sapo_0015", 0.10, 0.56), ("sapo_0007", 0.12, 0.40), ("sapo_0015", 0.14, 0.34))
#  o peito do bicho (só de 60 a 600 Hz, sempre atrás do coaxo): rosnado grave de criatura, sem voz humana
CHEST = ("criatura_0014", "criatura_0015", "criatura_0067", "criatura_0055")
#  bolhas de lama (gravação, começo, duração)
MUD = (("gorgolejo_0057", 0.22, 0.7), ("gorgolejo_0058", 0.10, 0.6), ("gorgolejo_0073", 0.0, 0.5), ("gorgolejo_0057", 0.0, 0.5))
#  descolar de boca / gosma
STICK = ("gosma_0017", "gosma_0013", "gosma_0018", "gosma_0012")
SLAP = ("gosma_0005", "gosma_0001", "gosma_0006", "gosma_0019")


def _throat(x, drive=1.0):
    """A garganta comum: o tubo do bicho (duas ressonâncias fixas) e uma saturação leve que junta as camadas."""
    x = dsp.peak(dsp.peak(x, 320, 0.9, 3.0), 820, 1.0, 2.0)
    p = np.abs(x).max() + 1e-9
    return dsp.soft(x / p, drive) * p


def _swell(x, a, b, hold=1.0, tail=0.4):
    """Envelope de coaxo: sobe em `a`, fica, e cai pelo último `tail` do trecho; `b` é o piso inicial."""
    n = len(x) / SR
    return m.shape(x, [(0, b), (a, hold), (n * (1 - tail), hold * 0.8), (n, 0)])


def _croak(v, i, seconds, tone=0):
    """O coaxo `i` do variante `v`: a gravação, trecho e tom."""
    name, at, length = CROAKS[(v + i) % 4]
    x = m.clip(name, at, min(length, seconds))
    return m.shift(x, tone, np.random.default_rng(v * 7 + i)) if tone else x


def _chest(v, seconds):
    return m.clip(CHEST[v % 4], 0, seconds)


def _mud(d, ctx, at, db, v, send=0.0):
    name, a, n = MUD[v % 4]
    d.put(at, m.shape(m.clip(name, a, n), [(0, 0), (0.02, 1), (n * 0.7, 0.6), (n, 0)]), db, (90, 2500), send)


def _suck(v, i):
    """Boca que descola: o estalo úmido com o fio que se solta."""
    return m.clip(STICK[(v + i) % 4], 0, 0.5)


@recipe("bog_toad", {"ambient": ("impact", 1.2, False), "hurt": ("impact", 0.8, False), "death": ("impact", 2.0, False),
                     "croak_warn": ("impact", 1.45, False), "croak_burst": ("impact", 1.2, False), "slam_mud": ("impact", 1.0, False),
                     "slam_spray": ("impact", 1.1, False), "tongue_warn": ("impact", 0.6, False), "tongue_hit": ("impact", 0.6, False)})
def bog_toad(ctx, kind="ambient"):
    """`ambient` coaxo preguiçoso ou bolha. `hurt` o susto e o papo que murcha. `death` o último coaxo que afunda. `croak_warn` os três coaxos que crescem.
    `croak_burst` o estouro do papo. `slam_mud`/`slam_spray` o corpo e a água do estouro. `tongue_warn` a boca que descola. `tongue_hit` o estalo da língua."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":
        step = v % 5
        if step in (0, 1):                                 # um coaxo só, baixo, com o peito por baixo e uma bolha atrás
            x = _swell(_croak(v, 0, 0.5, -3), 0.05, 0.4)
            d.put(0, _throat(x), 0, (180, 3000), 0.12)
            d.put(0.01, m.mimic(_chest(v, 0.5), x, 0.7), -7, (60, 450))
            _mud(d, ctx, 0.34 + 0.05 * (v % 3), -9, v, 0.1)
        elif step == 2:                                    # só o papo: um bufo mole de peito e duas estaladas de garganta
            c = m.clip(CHEST[2], 0, 0.4)
            d.put(0, m.shape(c, [(0, 0.5), (0.03, 1), (0.25, 0.6), (0.4, 0)]), -1, (60, 700), 0.1)
            d.put(0.04, m.shift(m.onset(m.clip("sapo_0023", 0.62, 0.2), gate=0.2), -4, ctx.rng), -5, (150, 1800), 0.06)
            d.put(0.3, m.shift(m.onset(m.clip("sapo_0023", 1.00, 0.2), gate=0.2), -4, ctx.rng), -8, (150, 1800), 0.06)
        elif step == 3:                                    # engole: duas estaladas moles de garganta e uma bolha que sobe
            for t, k, db in ((0.0, 1, -3), (0.24, 2, 0)):
                s = m.clip("sapo_0023", (0.62, 1.00, 1.46)[k], 0.16)
                d.put(t, m.shift(s, -4, ctx.rng), db, (150, 1800), 0.06)
            _mud(d, ctx, 0.12, -7, v + 1, 0.12)
        else:                                              # bolha de lama grande, e um fiapo de coaxo no fim
            _mud(d, ctx, 0, -1, v, 0.15)
            _mud(d, ctx, 0.45, -8, v + 2, 0.1)
            x = _swell(m.clip("sapo_0015", 0.14, 0.3), 0.04, 0.2, 0.8, 0.6)
            d.put(0.58, _throat(m.shift(x, -3, ctx.rng)), -9, (200, 2800), 0.1)
        return d.mix(0.5, 0.5, 60, soften=2)
    if kind == "hurt":                                     # o susto: coaxo curto e fechado, o ar do papo que murcha, o estalo molhado
        x = _swell(_croak(v, 1, 0.3, -2), 0.012, 0.5, 1.0, 0.7)
        d.put(0, _throat(x, 1.4), 0, (220, 3500), 0.08)
        d.put(0, m.mimic(_chest(v + 1, 0.3), x, 0.8), -6, (60, 450))
        d.put(0.03, m.punch(m.decay(m.onset(m.clip(STICK[v % 4])), 0.18), 3), -6, (400, 4500))
        air = m.shape(m.clip(("sopro_0067", "sopro_0129", "sopro_0138", "sopro_0031")[v % 4], 0, 0.3), [(0, 0.3), (0.06, 1), (0.28, 0)])
        d.put(0.12, air, -13, (300, 2600), 0.08)
        _mud(d, ctx, 0.2, -12, v + 1, 0.08)
        return d.mix(0.5, 0.5, 90, glue=0.6, soften=2)
    if kind == "death":
        if v % 2 == 0:                                     # afunda: um coaxo que não fecha, o peito que cede, as bolhas engolidas pela lama uma a uma
            x = _swell(m.clip("sapo_0015", 0.10, 0.62), 0.02, 0.5, 1.0, 0.55)
            d.put(0, _throat(m.shift(x, -4, ctx.rng), 1.2), 0, (180, 3500), 0.14)
            d.put(0.02, m.mimic(m.clip(CHEST[0], 0, 0.75), x, 0.75), -5, (60, 450))
            d.put(0.55, m.shape(m.clip("sapo_0007", 0.0, 0.45), [(0, 0), (0.05, 0.8), (0.25, 0.5), (0.45, 0)]), -9, (160, 2200), 0.2)
            for t, db, k in ((0.85, -6, 0), (1.15, -10, 1), (1.45, -15, 2)):
                _mud(d, ctx, t, db, v + k, 0.2)
        else:                                              # murcha: um coaxo curto e rouco, e um longo ar saindo do papo com uma bolha grande só no fim
            x = _swell(m.clip("sapo_0007", 0.12, 0.4), 0.015, 0.5, 1.0, 0.6)
            d.put(0, _throat(m.shift(x, -2, ctx.rng), 1.6), 0, (200, 3500), 0.1)
            d.put(0.0, m.mimic(m.clip(CHEST[2], 0, 0.4), x, 0.8), -5, (60, 450))
            air = m.stretch(m.clip("sopro_0141", 0, 0.3), 4.0, ctx.rng)
            d.put(0.3, m.shape(air, [(0, 0), (0.25, 1), (0.8, 0.7), (1.15, 0)]), -9, (150, 2600), 0.12)
            d.put(0.4, m.shape(m.stretch(m.clip("gosma_0018", 0, 0.4), 2.0, ctx.rng, 0.07), [(0, 0), (0.1, 1), (0.6, 0.3), (0.8, 0)]), -12, (200, 3000))
            _mud(d, ctx, 1.25, -4, 1, 0.2)
        return d.mix(1.0, 0.5, 60, soften=2)
    if kind == "croak_warn":
        #  três puxadas do papo (0,12 / 0,52 / 0,94 s): cada coaxo mais cheio, mais longo e mais alto que o anterior; cala aos 1,32 s, antes do estouro (1,40 s)
        d.put(0, m.shape(m.clip(STICK[v % 4], 0, 0.14), [(0, 0), (0.03, 1), (0.13, 0)]), -12, (250, 3500))
        pulls = ((0.12, 0.30, -4, -9), (0.52, 0.34, -2, -5), (0.94, 0.38, 0, 0))
        for i, (t, L, tone, db) in enumerate(pulls):
            x = _swell(_croak(v, i % 2 if i < 2 else 1 - v % 2, L, tone), 0.03 + 0.01 * i, 0.5, 1.0, 0.45)
            d.put(t, _throat(x, 1.0 + 0.3 * i), db, (200, 3600), 0.06)
            d.put(t, m.mimic(_chest(v + i, L), x, 0.8), db - 9 + (2 * i), (60, 450))
            if i == 2:                                     # o maior leva o peso de um segundo peito por baixo
                d.put(t, m.mimic(_chest(v + 2, L), x, 0.7), -12, (50, 300))
            _mud(d, ctx, t + L * 0.5, -17 + 3 * i, v + i, 0.0)
        return d.mix(0.3, 0.5, 60, glue=0.8, soften=2)
    if kind == "croak_burst":
        #  o estouro: o papo solta tudo de uma vez. Na frente, coaxo grave, estouro de lama e ar; o peito de criatura só por baixo (60 a 300 Hz)
        if v % 2 == 0:
            c1, c2, hit, air, ch = "sapo_0007", "sapo_0015", "gosma_0012", "sopro_0141", CHEST[0]
        else:
            c1, c2, hit, air, ch = "sapo_0015", "sapo_0007", "gosma_0018", "sopro_0020", CHEST[2]
        x = m.shape(m.onset(m.clip(c1, 0.0 if c1 == "sapo_0007" else 0.10, 0.5)), [(0, 1), (0.15, 0.7), (0.5, 0)])
        d.put(0, _throat(m.shift(x, -3, ctx.rng), 1.8), 0, (150, 3500), 0.08)
        y = m.shape(m.onset(m.clip(c2, 0.12, 0.4)), [(0, 1), (0.1, 0.7), (0.4, 0)])
        d.put(0.02, _throat(m.shift(y, -2, ctx.rng), 1.6), -4, (150, 3500), 0.06)
        d.put(0, m.mimic(m.onset(m.clip(ch, 0, 0.6)), x, 0.5), -2, (55, 300))
        d.put(0, m.punch(m.decay(m.onset(m.hits(hit)[0]), 0.15), 4), 2, (250, 4000))               # o papo rompe: estalo de lama
        d.put(0.0, m.decay(m.onset(m.clip("respingo_0019"), gate=0.1), 0.3), -4, (100, 1800), 0.06)
        d.put(0.0, m.decay(m.onset(m.clip(air), gate=0.1), 0.3), -5, (100, 1600))
        _mud(d, ctx, 0.4, -18, v, 0.2)
        return d.mix(0.7, 0.5, 55, glue=1.2, soften=2)
    if kind == "slam_mud":
        #  o corpo que bate na lama: pancada molhada e grave, a lama que cai de volta
        h = m.hits("respingo_0019")[0]
        d.put(0, m.punch(m.decay(m.onset(h), 0.5), -3), -2, (60, 1800), 0.06)
        d.put(0.0, m.punch(m.decay(m.onset(m.clip(("respingo_0081", "respingo_0077", "respingo_0076")[v % 3])), 0.5), -2), -4, (50, 900))
        g = m.hits("gosma_0017")[0] if v % 2 else m.hits("gosma_0012")[0]
        d.put(0.0, m.punch(m.onset(g), 2), -5, (150, 3500))
        d.put(0.14, m.shape(m.clip("chiado_0065", 0.45, 0.6), [(0, 0), (0.05, 1), (0.45, 0.4), (0.6, 0)]), -12, (80, 1500))
        return d.mix(0.6, 0.5, 55, glue=0.8, soften=2)
    if kind == "slam_spray":
        #  a água espirrada pelo papo: leque de gotas caindo por uns 0,8 s
        s = m.clip(("respingo_0004", "respingo_0005", "respingo_0023", "respingo_0017")[v % 4], 0, 0.6)
        d.put(0, m.punch(m.decay(m.onset(s), 0.3), -2), 0, (400, 8000), 0.08)
        for k, t in enumerate(np.sort(ctx.rng.uniform(0.1, 0.95, 6))):
            g = m.clip(("gota_0052", "gota_0059", "gota_0064", "gota_0065", "gota_0062", "gota_0007")[(v + k) % 6])
            d.put(float(t), m.decay(g, 0.12), -14 - 1.5 * k, (350, 6000), 0.15)
        return d.mix(0.6, 0.6, 250, soften=2)
    if kind == "tongue_warn":
        #  a boca abre devagar (0,15 a 0,5 s): o fio úmido que descola, uma tomada de ar, a garganta engolindo a seco. Sem voz. Cala aos 0,5 s
        s = m.stretch(_suck(v, 0), 1.4, ctx.rng, 0.07)
        d.put(0.0, m.shape(s, [(0, 0.3), (0.08, 0.9), (0.28, 1), (0.46, 0)]), 0, (300, 4000), 0.05)
        d.put(0.10, m.shape(m.clip(("sopro_0138", "sopro_0129", "sopro_0031", "sopro_0067")[v % 4], 0, 0.3), [(0, 0), (0.1, 1), (0.28, 0)]), -12, (300, 2500))
        d.put(0.0, m.shape(m.shift(m.clip("sapo_0023", (0.62, 1.00, 1.46)[v % 3], 0.14), -4, ctx.rng), [(0, 1), (0.1, 0.5), (0.14, 0)]), -7, (200, 1800))
        d.put(0.30, m.shape(m.clip(STICK[(v + 1) % 4], 0, 0.14), [(0, 0), (0.02, 1), (0.13, 0)]), -9, (500, 4500))
        return d.mix(0.12, 0.5, 120, soften=2)
    #  tongue_hit: a língua molhada bate (estalo curto e seco) e volta puxando o fio
    sl = m.hits(SLAP[v % 4])[0]
    d.put(0, m.punch(m.decay(m.onset(sl), 0.09), 2), 0, (800, 8000), 0.04)
    d.put(0, m.punch(m.decay(m.onset(m.clip(("respingo_0071", "respingo_0073", "respingo_0066", "respingo_0072")[v % 4])), 0.2), 0), -2, (200, 3000))
    d.put(0.12, m.shape(m.stretch(m.clip(STICK[(v + 2) % 4], 0, 0.4), 1.3, ctx.rng, 0.07), [(0, 0), (0.05, 1), (0.2, 0.4), (0.3, 0)]), -15, (350, 4500), 0.03)
    return d.mix(0.3, 0.5, 120, glue=0.5, soften=2)


#  para `lote conjunto`: calmo, dois estouros do papo com a língua e a dor no meio, morte
SEQUENCIA = [
    (0, "mob_bog_toad_ambient", 0.9, 1.0, "minecraft:entity.frog.ambient", 0.9, 0.6),
    (50, "mob_bog_toad_ambient", 0.9, 1.0, "minecraft:entity.frog.ambient", 0.9, 0.6),
    (100, "mob_bog_toad_tongue_warn", 1.2, 1.0, "minecraft:entity.frog.eat", 1.2, 0.55),
    (112, "mob_bog_toad_tongue_hit", 1.4, 1.0, "minecraft:entity.frog.tongue", 1.4, 0.7),
    (160, "mob_bog_toad_croak_warn", 1.6, 1.0, "minecraft:entity.frog.long_jump", 1.6, 0.5),
    (188, "mob_bog_toad_croak_burst", 2.0, 1.0, "minecraft:entity.frog.ambient", 2.0, 0.5),
    (188, "mob_bog_toad_slam_mud", 1.4, 1.0, "minecraft:entity.slime.squish", 1.4, 0.6),
    (188, "mob_bog_toad_slam_spray", 0.7, 1.0, "minecraft:entity.generic.splash", 0.7, 0.8),
    (240, "mob_bog_toad_hurt", 1.0, 1.0, "minecraft:entity.frog.hurt", 1.0, 0.6),
    (270, "mob_bog_toad_death", 1.0, 1.0, "minecraft:entity.frog.death", 1.0, 0.55),
]
