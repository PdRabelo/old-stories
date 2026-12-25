"""Receita `corrupted_wolf`: a voz do Lobo Corrompido (sons `mob_corrupted_wolf_*`).

Identidade: é a garganta do lobo (`wolf.py`: rosnados de cão grande, o mesmo tubo de 500 Hz e 1,3 kHz) depois que a Mácula entrou pela ferida do lado
direito. Os parentes aparecem nas gravações (os mesmos rosnados, um tom e meio a quatro semitons abaixo) e o que está errado vem de quatro coisas:
**voz dobrada** (a mesma nota com uma cópia grave, desafinada e atrasada alguns milissegundos), **molhado** (bolhas de lama e estalos de gosma com o
volume do rosnado, como se a garganta estivesse cheia), **osso solto** (estalo de osso onde o são teria dente) e **fôlego que falha** (respiração
que engata e corta; rosnado ao contrário, que entra em vez de sair). Ele nunca uiva e nunca soa são: nenhum som dele é limpo.

Cada aviso tem um desenho que se reconhece sozinho, e nenhum é o do lobo (que incha e volta, arranca e cala, late e deixa um fio):
**rosnado ao contrário que entra e quebra num estalo de osso** = a mordida (o lobo sadio expulsa o ar; este o puxa);
**ganido dobrado em duas notas que brigam, e depois a respiração entrando** = o bote (o ganido já não é de dor: é a voz rachada)."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

#  rosnados: os do lobo (parentesco) e os graves que o lobo sadio não tem
GROWLS = (("rosnado_0016", 0.10, 0.9), ("rosnado_0049", 2.66, 0.9), ("rosnado_0016", 1.62, 0.9), ("rosnado_0049", 4.51, 0.9))
DEEP = (("rosnado_0036", 0.88, 0.8), ("rosnado_0036", 1.96, 0.8), ("rosnado_0036", 3.13, 0.8), ("rosnado_0036", 4.32, 0.8))
BONES = ("racha_0037", "racha_0008", "racha_0016", "racha_0010", "racha_0033", "esmaga_0046")
WHINES = (("cachorro_0008", 0.0, 0.5), ("cachorro_0012", 0.30, 0.46), ("cachorro_0010", 0.40, 0.5), ("cachorro_0037", 0.2, 0.5))
YELPS = (("cachorro_0044", 0.14, 0.24), ("cachorro_0012", 0.30, 0.30), ("cachorro_0044", 1.65, 0.24), ("cachorro_0010", 0.40, 0.30))


def _fit(x, n):
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def _tube(x, drive=1.4):
    """O tubo do lobo, mais largo e mais baixo: a garganta inchada. Mesma ideia do `_throat` do lobo, com as ressonâncias deslocadas."""
    x = dsp.peak(dsp.peak(x, 400, 0.9, 3.5), 980, 1.1, 2.5)
    p = np.abs(x).max() + 1e-9
    return dsp.soft(x / p, drive) * p


def _double(x, rng, st=-4, lag=0.013, mix=0.85, drive=1.4):
    """Voz dobrada: a nota e uma cópia mais grave, atrasada e desafinada. Soa a duas gargantas no mesmo corpo."""
    low = _fit(m.shift(x, st, rng), len(x))
    k = int(lag * SR)
    y = x.copy()
    y[k:] += mix * low[:len(x) - k]
    return _tube(y, drive)


def _wet(ctx, env, db, start=0.0):
    """Bolhas de lama no ritmo do rosnado (o volume dele dirige o volume delas): garganta cheia. `env` é a camada que dirige."""
    n = len(env)
    bed = m.loop_of(m.clip("chiado_0065", start, 3.0), max(0.3, n / SR), 0.15)
    return m.mimic(_fit(bed, n), env, 0.95)


def _rev(x):
    return m.reverse(x)


def _soft_in(x, seconds=0.004):
    n = min(len(x), int(seconds * SR))
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n) ** 2
    return x


def _tooth(x, lead=0.002):
    return m.onset(x, lead, 0.25)


def _bone(ctx, i, length=0.12):
    """Um osso que estala, de uma gravação de osso, não de dente: seco, com cauda curta."""
    h = m.hits(m.pick(ctx, BONES, i), 0.12, length)
    return m.decay(_tooth(h[(ctx.seed + i) % len(h)]), length)


def _thud(ctx, i, seconds=0.35):
    names = ("pancada_0147", "pancada_0143", "pancada_0142", "pancada_0145", "pancada_0086")
    return m.decay(m.onset(m.clip(m.pick(ctx, names, i))), seconds)


def _squelch(ctx, i, seconds=0.25):
    names = ("gosma_0018", "gosma_0012", "gosma_0017", "gosma_0024", "gosma_0023", "gosma_0008")
    return m.decay(_tooth(m.clip(m.pick(ctx, names, i))), seconds)


@recipe("corrupted_wolf", {"ambient": ("impact", 1.7, False), "bite_warn": ("impact", 0.47, False), "bite": ("impact", 0.42, False),
                            "bite_two": ("impact", 0.6, False), "pounce_warn": ("impact", 0.99, False), "pounce_bite": ("impact", 0.55, False), "pounce_leap": ("impact", 0.2, False), "pounce_land": ("impact", 0.5, False),
                            "hurt": ("impact", 0.85, False), "death": ("impact", 2.1, False)})
def corrupted_wolf(ctx, kind="bite"):
    """`ambient` respira mal. `bite_warn` o rosnado que entra. `bite`/`bite_two` as duas bocadas. `pounce_warn` o ganido dobrado. `pounce_bite` a mordida no ar."""
    v, d, rng = ctx.seed % 1000, m.Desk(ctx), ctx.rng
    if kind == "ambient":                                  # o fôlego falha: nunca rosna (o aviso não pode se confundir com o calmo)
        s = v % 4
        if s == 0:                                         # chiado de narina cheia: dois ciclos de ronco úmido e um engasgo
            h = m.hits("cachorro_0070", 0.25)
            a, b = h[1][:int(0.42 * SR)], h[2][:int(0.36 * SR)]            # (o golpe 5 desta gravação tem um assobio estreito em 735 Hz: fora)
            d.put(0.0, m.shape(a, [(0, 0), (0.04, 1), (0.28, 0.7), (0.42, 0)]), 0, (110, 2600), 0.05)
            d.put(0.62, m.shape(b, [(0, 0), (0.03, 1), (0.2, 0.6), (0.36, 0)]), -3, (110, 2600), 0.05)
            d.put(0.95, m.decay(_squelch(ctx, 0), 0.2), -7, (120, 1800), 0.05)
        elif s == 1:                                       # ar entra, pega no meio e é cortado; sai grave e rouco
            h = m.hits("cachorro_0051", 0.2)
            d.put(0.0, m.shape(m.clip("cachorro_0051", 0.45, 0.5), [(0, 0), (0.2, 1), (0.36, 0.9), (0.4, 0.0), (0.5, 0)]), 0, (160, 3800), 0.05)
            out = m.stretch(m.clip("cachorro_0076", 1.38, 0.5), 1.5, rng, 0.1)
            d.put(0.55, m.shape(out, [(0, 0), (0.15, 1), (0.55, 0.6), (0.75, 0)]), -3, (90, 1800), 0.05)
            d.put(0.52, _squelch(ctx, 1), -8, (150, 2000))
        elif s == 2:                                       # um lamento que se recolhe: rosnado ao contrário, baixo, e um osso que assenta
            g = _rev(m.shift(m.clip("rosnado_0036", 0.88, 0.9), -2, rng))
            d.put(0.0, m.shape(g, [(0, 0), (0.55, 1), (0.8, 0.9), (0.9, 0)]), 0, (90, 1500), 0.04)
            d.put(0.88, _bone(ctx, 1, 0.1), -13, (500, 3800))
            d.put(0.0, _wet(ctx, _fit(g, int(0.9 * SR)), 0), -12, (100, 1600))
        else:                                              # um rangido de quem rói osso e geme baixo
            g = m.clip("rosnado_0051", 3.2, 1.0)
            d.put(0.0, m.shape(g, [(0, 0), (0.1, 1), (0.7, 0.6), (1.0, 0)]), 0, (70, 1400), 0.04)
            for i, t in enumerate((0.15, 0.52, 0.85)):
                d.put(t, _bone(ctx, i + 2, 0.08), -15 - 2 * i, (500, 3800))
        return d.mix(0.6, 0.55, 80, soften=2)
    if kind == "bite_warn":                                # rosnado ao contrário: ENTRA, e quebra num osso aos 0,37 s. Cala aos 0,425 (a 1ª mordida cai no tick 9, aos 0,45 s)
        name, at, _ = GROWLS[v % 4]
        g = m.shape(_rev(m.clip(name, at, 0.46)), [(0, 0), (0.18, 0.5), (0.32, 1), (0.4, 0.9), (0.425, 0)])
        d.put(0, _double(g, rng, -4, 0.012, 0.9, 1.8), 0, (130, 5200), 0.03)
        dn, da, _ = DEEP[v % 4]
        d.put(0, m.shape(_rev(m.clip(dn, da, 0.46)), [(0, 0), (0.3, 0.8), (0.4, 1), (0.425, 0)]), -4, (80, 520))
        d.put(0.0, _wet(ctx, _fit(g, int(0.43 * SR)), 0, 0.3 * (v % 3)), -9, (200, 2500))
        d.put(0.355, _bone(ctx, 0, 0.05), -7, (1200, 7500))
        return d.mix(0.3, 0.55, 90, glue=0.8, soften=2)
    if kind in ("bite", "bite_two"):                       # a bocada: osso, mastigação molhada e a garganta dobrada atrás
        two = kind == "bite_two"
        sh = 3 if two else 0
        d.put(0, m.punch(_bone(ctx, sh, 0.12), -4), -3, (1000, 8000), 0.03)
        d.put(0.012, _bone(ctx, sh + 1, 0.08), -9, (1500, 8500))
        d.put(0, m.punch(_squelch(ctx, sh, 0.28), -4), -1, (200, 3400), 0.04)
        chew = m.hits("mastiga_0079", 0.4)
        d.put(0.004, m.decay(_tooth(chew[(v + sh) % len(chew)]), 0.3), -3, (150, 3500), 0.04)
        dn, da, ln = DEEP[(v + sh) % 4]
        hold = m.shape(m.clip(dn, da, 0.4), [(0, 0.45), (0.03, 1), (0.16, 0.7), (0.3, 0.3), (0.4, 0)])
        if two:                                            # a segunda é a que empurra: corpo no médio e a garganta que engasga
            d.put(0, m.decay(_tooth(m.clip(m.pick(ctx, ("pancada_0143", "pancada_0142", "pancada_0147")))), 0.25), -4, (90, 1400))
            hold = m.shape(m.clip(dn, da, 0.6), [(0, 0.5), (0.04, 1), (0.16, 0.5), (0.26, 0.9), (0.38, 0.4), (0.6, 0)])
        d.put(0.008, _double(hold, rng, -4, 0.011, 0.8, 1.8), -4 if two else -6, (110, 3600), 0.04)
        d.put(0.01, _wet(ctx, _fit(hold, int(0.4 * SR)), 0, 0.3 * v), -10, (150, 2400))
        return d.mix(0.4, 0.55, 80, glue=1.0, soften=2)
    if kind == "pounce_warn":                              # ganido de duas notas que brigam; no fim a respiração ENTRA e corta aos 0,96 s (o salto sai no tick 20, 1,0 s)
        wn, wa, wl = WHINES[v % 4]
        w = _soft_in(m.shape(m.onset(m.clip(wn, wa, wl + 0.45), 0.004, 0.2)[:int((wl + 0.05) * SR)], [(0, 0), (0.05, 1), (0.28, 0.95), (0.42, 0.45), (0.52, 0)]), 0.006)
        d.put(0, _tube(w, 0.8), 0, (330, 6200), 0.1)
        d.put(0.03, _fit(m.shift(w, -5, rng), len(w)), -3, (250, 4200), 0.1)                       # a segunda nota, mais grave e atrasada: não casa
        d.put(0.0, _wet(ctx, _fit(w, int(0.6 * SR)), 0, 0.4 * (v % 4)), -13, (200, 2600))
        dn, da, _ = DEEP[v % 4]
        g = m.shape(_rev(m.clip(dn, da, 0.46)), [(0, 0), (0.25, 0.5), (0.4, 1), (0.45, 0.8), (0.46, 0)])
        d.put(0.50, _double(g, rng, -3, 0.012, 0.9, 2.0), -1, (110, 4800), 0.05)
        d.put(0.74, _bone(ctx, 1, 0.06), -8, (1200, 7500))
        d.put(0.88, _bone(ctx, 2, 0.05), -9, (1200, 7500))
        return d.mix(0.5, 0.55, 95, glue=0.7, soften=2)
    if kind == "pounce_bite":                              # a boca fecha no ar: três ossos em 40 ms, um chapa molhado e a garganta (o peso da queda é do `pounce_land`)
        d.put(0, m.punch(_bone(ctx, 0, 0.14), -5), 0, (900, 8000), 0.04)
        d.put(0.014, _bone(ctx, 1, 0.1), -4, (1200, 8500))
        d.put(0.033, _bone(ctx, 2, 0.09), -6, (1000, 8000))
        d.put(0, m.punch(m.decay(_tooth(m.clip(m.pick(ctx, ("respingo_0130", "respingo_0129", "respingo_0153")))), 0.32), -4), -1, (130, 3600), 0.05)
        d.put(0.0, m.decay(_tooth(m.clip(m.pick(ctx, ("esmaga_0046", "esmaga_0028", "mastiga_0071")), 0.1, 0.6)), 0.2), -5, (500, 6500), 0.05)
        dn, da, _ = DEEP[v % 4]
        hold = m.shape(m.clip(dn, da, 0.5), [(0, 0.3), (0.04, 1), (0.12, 0.4), (0.2, 0.12), (0.3, 0)])
        d.put(0.02, _double(hold, rng, -5, 0.012, 0.85, 2.2), -3, (100, 4000), 0.05)
        d.put(0.02, _wet(ctx, _fit(hold, int(0.5 * SR)), 0, 0.5 * v), -9, (120, 2400))
        return d.mix(0.4, 0.55, 90, glue=1.2, soften=2)
    if kind == "pounce_leap":                              # sai do chão (tick 17): a pata crava e o corpo corta o ar. Cala antes da mordida (tick 21, 0,2 s depois)
        d.put(0, m.punch(m.decay(_tooth(m.clip(m.pick(ctx, ("passos_0109", "passos_0097", "passos_0203")))), 0.1), -3), -2, (250, 4000), 0.03)
        air = m.clip(m.pick(ctx, ("sopro_0031", "sopro_0048", "sopro_0129", "sopro_0067")), 0, 0.2)
        d.put(0.0, m.shape(air, [(0, 0.4), (0.05, 1), (0.12, 0.6), (0.17, 0)]), 0, (160, 3500), 0.03)
        return d.mix(0.2, 0.5, 100, soften=2)
    if kind == "pounce_land":                              # bate no chão (tick 24) e derrapa, acertando ou não: o peso do bote mora aqui, não na mordida
        d.put(0, m.punch(_thud(ctx, 0, 0.4), -3), -2, (55, 1300), 0.03)
        slide = m.shape(m.vari(m.clip("esmaga_0083", 0.3 + 0.4 * (v % 3), 0.5), 0.9), [(0, 0), (0.03, 1), (0.2, 0.6), (0.45, 0)])
        d.put(0.0, slide, -7, (150, 3500), 0.03)
        d.put(0.02, m.decay(_tooth(m.clip(m.pick(ctx, ("passos_0203", "passos_0109", "passos_0097"), 1))), 0.2), -6, (200, 3500))
        return d.mix(0.35, 0.5, 60, glue=0.8, soften=2)
    if kind == "hurt":                                     # um ganido que já nasce partido: a voz dobrada, e o fôlego engasga logo depois
        yn, ya, yl = YELPS[v % 4]
        y = _soft_in(m.shape(m.shift(m.clip(yn, ya, yl), -3, rng), [(0, 0), (0.02, 1), (yl * 0.7, 0.8), (yl, 0)]), 0.004)
        d.put(0, _double(y, rng, -5, 0.014, 0.9, 1.0), 0, (260, 6500), 0.08)
        d.put(0.0, _squelch(ctx, 0, 0.2), -6, (200, 2600))
        gn, ga, _ = GROWLS[v % 4]
        d.put(0.2, _double(m.shape(_rev(m.clip(gn, ga + 0.1, 0.32)), [(0, 0), (0.2, 1), (0.3, 0.5), (0.32, 0)]), rng, -4, 0.012, 0.9, 1.6), -6, (130, 3800), 0.05)
        d.put(0.17, _bone(ctx, 1, 0.07), -9, (1100, 7000))
        return d.mix(0.5, 0.55, 110, soften=2)
    #  morte: o ganido, o último fôlego que chia por uma garganta cheia, ossos que assentam e o rosnado que entra e não sai
    yn, ya, yl = YELPS[(v * 2) % 4]
    y = _soft_in(m.shape(m.shift(m.clip(yn, ya, yl), -3, rng), [(0, 0), (0.02, 1), (yl * 0.7, 0.7), (yl, 0)]), 0.004)
    d.put(0, _double(y, rng, -5, 0.014, 0.9, 1.0), 0, (260, 6500), 0.1)
    h = m.hits("cachorro_0070", 0.25)
    br = m.stretch(h[(1, 2)[v % 2]][:int(0.5 * SR)], 1.4, rng, 0.1)
    d.put(0.34, m.shape(br, [(0, 0), (0.12, 1), (0.4, 0.8), (0.7, 0)]), -3, (100, 2600), 0.1)
    d.put(0.34, _wet(ctx, _fit(br, int(0.7 * SR)), 0, 0.3 * v), -10, (100, 1800))
    for t, i, db in ((0.78, 0, -9), (1.02, 1, -11), (1.2, 2, -13)):
        d.put(t, _bone(ctx, i, 0.1), db, (800, 6500))
    dn, da, _ = DEEP[v % 4]
    g = m.shape(_rev(m.clip(dn, da, 0.8)), [(0, 0), (0.45, 0.4), (0.7, 1), (0.77, 0.7), (0.8, 0)])
    d.put(1.2, _double(g, rng, -3, 0.013, 0.9, 1.3), -6, (90, 2400), 0.12)
    return d.mix(0.9, 0.55, 80, soften=2)


#  para `lote conjunto`: calmo, mordida dupla, bote, dor, morte (o hoje: growl/whine/fox.bite do jogo, nos volumes e tons do JSON)
SEQUENCIA = [
    (0, "mob_corrupted_wolf_ambient", 0.55, 1.0, "minecraft:entity.wolf.whine", 0.6, 0.55),
    (60, "mob_corrupted_wolf_bite_warn", 0.9, 1.0, "minecraft:entity.wolf.growl", 0.9, 0.62),
    (69, "mob_corrupted_wolf_bite", 1.0, 1.0, "minecraft:entity.fox.bite", 1.0, 0.6),
    (75, "mob_corrupted_wolf_bite_two", 1.0, 1.0, "minecraft:entity.fox.bite", 1.0, 0.5),
    (130, "mob_corrupted_wolf_pounce_warn", 1.4, 1.0, "minecraft:entity.wolf.whine", 1.6, 1.35),
    (150, "mob_corrupted_wolf_pounce_leap", 0.9, 1.0, None, 0, 1.0),
    (154, "mob_corrupted_wolf_pounce_bite", 1.1, 1.0, "minecraft:entity.fox.bite", 1.3, 0.45),
    (157, "mob_corrupted_wolf_pounce_land", 1.0, 1.0, None, 0, 1.0),
    (210, "mob_corrupted_wolf_hurt", 0.9, 1.0, "minecraft:entity.wolf.hurt", 0.9, 0.62),
    (240, "mob_corrupted_wolf_death", 1.0, 1.0, "minecraft:entity.wolf.death", 1.0, 0.6),
]
