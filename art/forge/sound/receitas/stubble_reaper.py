"""Receita `stubble_reaper`: a voz do Ceifador de Restolho (sons `mob_stubble_reaper_*`).

Identidade: uma armação de bronze velho vestida de palha seca. Só duas matérias: **bronze** (golpes de ferro pesado de 150 a 900 Hz, dobradiça que
range, corrente, rangido de gaiola) e **palha** (folha seca, pano, palha que se parte). Nenhuma voz, nenhuma respiração: o bicho não é vivo, então
todo som começa e termina seco, como o movimento de boneco dele (trava, estala, trava). O que o separa dos parentes de ferro (a Gárgula, o Campeão):
a foice não canta nem sacode, ela **raspa**. Cada golpe tem um desenho: **amolar** que cresce em duas ou três passadas e cala = Ceifa (a Ceifa dupla
são duas passadas curtas e secas; a Passada da foice é uma catraca que trava); **sopro girando** em voltas mais curtas = Roda; **gaiola que treme** e
cresce = Estaca e a quebra de fase. O acerto é sempre contato com o corpo: sopro, pancada, e o fio raspando na armadura.

Sem tom que desliza (o movimento vem do volume e do grão), sem seno, sem sino repetido. O miolo de 2 a 6 kHz fica contido (o amolar é o som mais
cansativo do conjunto: o fio vem de gravações diferentes a cada variante e é cortado em 6,5 kHz)."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

#  ferro de corpo (150 a 900 Hz), do mais leve ao mais pesado
IRON = ("metal_0054", "metal_0059", "metal_0060", "metal_0050", "metal_0062", "metal_0061", "metal_0063")
HEAVY = ("metal_0061", "metal_0062", "metal_0063", "metal_0060")
CLACK = ("metal_0059", "metal_0067", "metal_0034", "metal_0087")
#  dobradiça e gaiola: (gravação, começo)
CREAKS = (("rangido_0100", 0.0), ("rangido_0062", 0.4), ("rangido_0107", 0.0), ("rangido_0035", 0.2), ("rangido_0107", 1.3), ("rangido_0062", 1.9))   # só metal (gaiola, dobradiça enferrujada)
#  amolar: gravações de lima e serra em metal (cada variante, uma)
GRIND = ("serra_0034", "ferramenta_0067", "ferramenta_0090", "talher_0060", "serra_0034")
STRAW = ("vento_0087", "vento_0030", "esmaga_0078", "papel_0064")
CLOTH = ("objeto_0033", "objeto_0034")
THUDS = ("pancada_0009", "pancada_0014", "pancada_0074", "pancada_0070")
WHOOSH = ("sopro_0028", "sopro_0023", "sopro_0029", "sopro_0036", "sopro_0019")
LOW_WHOOSH = ("sopro_0040", "sopro_0041", "sopro_0043", "sopro_0045", "sopro_0022")


def _c(name, start=0.0, seconds=None):
    """Recorte que nunca passa do fim da gravação: o começo recua para caber."""
    dur = len(m._read(name)) / SR
    if seconds is not None:
        start = min(start, max(0.0, dur - min(seconds, dur)))
    return m.clip(name, start, seconds)


def _flat(x):
    """Tira a nota do rangido: a de 660 Hz (rangido_0035) e a de 1144 Hz (rangido_0062) são tons parados que, repetidos em vários sons, viram assinatura de sino."""
    return dsp.lowpass(dsp.peak(dsp.peak(x, 660, 3.0, -12.0), 1144, 3.0, -9.0), 2600, order=2)           # o metal enferrujado é claro: só o corpo do rangido fica


def _o(x, gate=0.25):
    return m.onset(x, 0.0015, gate)


def _iron(ctx, seconds, pool=IRON, step=0, soft=-4.0, ratio=1.0):
    x = _c(m.pick(ctx, pool, step))
    if ratio != 1.0:
        x = m.vari(x, ratio)
    return m.punch(m.decay(_o(x), seconds), soft)


def _stroke(name, k, length, shape=None):
    s = m.hits(name, 0.12)
    x = s[k % len(s)][:int(length * SR)]
    if len(x) < int(0.05 * SR):
        x = _c(name, 0, length)
    return m.shape(x, shape) if shape else x


def _creak(ctx, step, seconds, shape):
    name, at = CREAKS[(ctx.seed % 1000 + step) % len(CREAKS)]
    return m.shape(_flat(m.onset(_c(name, at, seconds + 0.4), 0.0015, 0.06))[:int(seconds * SR)], shape)


def _rattle(seconds, start=0.0, name="mecanismo_0066", hi=4200):
    return dsp.lowpass(_c(name, start, seconds), hi, order=2)


def _chain(ctx, seconds, step=0):
    name = ("chocalho_0050", "metal_0093", "metal_0094", "chaves_0039")[(ctx.seed % 1000 + step) % 4]
    return dsp.lowpass(_c(name, 0, seconds), 4800, order=2)


@recipe("stubble_reaper", {
    "ambient": ("ambient", 1.8, False), "hurt": ("impact", 0.5, False), "death": ("impact", 2.1, False),
    "wake": ("impact", 1.7, False), "wake_straw": ("impact", 1.5, False), "wake_snap": ("impact", 0.4, False), "wake_arm": ("impact", 0.7, False),
    "kick_warn": ("impact", 0.4, False), "kick_hit": ("impact", 0.55, False),
    "reap_warn": ("impact", 0.9, False), "reap_hit": ("impact", 0.6, False), "reap_back": ("impact", 0.8, False),
    "reap_air": ("impact", 0.45, False), "reap_air_back": ("impact", 0.55, False), "whirl_air": ("impact", 0.5, False),
    "hook_warn": ("impact", 0.6, False), "hook_hit": ("impact", 0.6, False),
    "reap2_warn": ("impact", 0.7, False), "whirl_warn": ("impact", 0.75, False), "whirl_hit": ("impact", 0.55, False),
    "stake_warn": ("impact", 1.35, False), "stake_hit": ("impact", 1.4, False), "stake_dust": ("impact", 1.3, False),
    "stake_clods": ("impact", 1.1, False), "stake_iron": ("impact", 0.9, False),
    "break_creak": ("impact", 1.45, False), "break_pulse": ("impact", 1.45, False), "break_straw": ("impact", 1.0, False),
    "break_metal": ("impact", 0.9, False), "break_wood": ("impact", 0.6, False), "break_release": ("impact", 1.8, False)})
def stubble_reaper(ctx, kind="reap_hit"):
    """`ambient` a armação range ao vento. `hurt`/`death` ferro e palha. `wake*` desperta da cruz. `kick_*` chute. `reap_*` ceifa (`reap_back` o revés da dupla).
    `hook_*` passada da foice. `whirl_*` roda. `stake_*` estaca. `break_*` a palha estoura (fase 2)."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":                                  # a gaiola assenta ao vento: um rangido, palha, e um estalo de metal esfriando
        d.put(0.0, _creak(ctx, 0, 1.3, [(0, 0.4), (0.3, 1), (0.9, 0.6), (1.3, 0)]), 0, (250, 3800), 0.05)
        d.put(0, m.shape(_c(m.pick(ctx, STRAW, 1), 0.0 if v % 2 else 0.6, 1.7), [(0, 0.3), (0.5, 1), (1.2, 0.7), (1.7, 0)]), -8, (900, 5000))
        d.put(0.5 + 0.3 * (v % 3), _iron(ctx, 0.08, CLACK, 0, -6), -16, (500, 6500))
        return d.mix(0.5, 0.6, 120)
    if kind == "hurt":                                     # ferro surdo, a corrente balança e a palha solta
        d.put(0, _iron(ctx, 0.16, IRON, 0, -4), 0, (180, 5200), 0.04)
        d.put(0.01, _chain(ctx, 0.35, 1), -12, (1500, 6500))
        d.put(0.02, m.shape(_c(m.pick(ctx, STRAW, 1), 0.1 * v % 0.5, 0.4), [(0, 0), (0.03, 1), (0.25, 0.3), (0.4, 0)]), -8, (700, 4500))
        d.put(0.05, _creak(ctx, 2, 0.28, [(0, 0), (0.05, 1), (0.28, 0)]), -12, (300, 3500))
        return d.mix(0.4, 0.6, 130)
    if kind == "death":                                    # a armação desaba: o golpe de ferro, o que cai, a corrente, a palha assenta
        d.put(0, _iron(ctx, 0.3, HEAVY, 0, -4), -1, (100, 5000), 0.06)
        d.put(0.04, m.punch(_c(("metal_0014", "metal_0081")[v % 2], 0, 1.3), -3), -6, (250, 6000), 0.08)
        d.put(0.30, m.punch(_c(("metal_0080", "metal_0014")[v % 2], 0.3 * v % 0.6, 0.8), -3), -9, (250, 6000), 0.08)
        d.put(0.5 + 0.2 * (v % 2), _iron(ctx, 0.2, HEAVY, 2 + v, -6), -11, (150, 4500))
        d.put(0.06, m.decay(_chain(ctx, 1.4, 0), 0.9), -8, (1500, 6500))
        d.put(0.20, m.shape(_flat(_c("rangido_0062", 0.1, 1.5)), [(0, 0), (0.1, 1), (0.6, 0.6), (1.5, 0)]), -9, (200, 3000))
        d.put(0.35, m.shape(_c(m.pick(ctx, STRAW, 0), 0.4, 1.6), [(0, 0), (0.1, 1), (0.8, 0.6), (1.6, 0)]), -11, (800, 4800), 0.05)
        d.put(1.25, _iron(ctx, 0.12, CLACK, 1, -8), -18, (400, 5000), 0.05)
        return d.mix(0.7, 0.6, 90)
    #  ---- despertar da cruz
    if kind == "wake":                                     # o rangido longo de metal e o farfalhar da palha caindo
        name, at = CREAKS[v % 6]
        d.put(0, m.shape(_flat(m.onset(_c(name, at, 2.0), 0.0015, 0.06))[:int(1.6 * SR)], [(0, 0.3), (0.12, 0.7), (0.5, 1), (1.1, 0.8), (1.6, 0)]), 0, (220, 3800), 0.05)
        d.put(0.12, m.shape(_flat(_c("rangido_0062", 0.3 * (v % 3), 1.4)), [(0, 0), (0.3, 1), (1.0, 0.8), (1.45, 0)]), -8, (180, 2500))
        for t, sel in ((0.38, 0), (0.83, 1)):
            d.put(t, _iron(ctx, 0.07, CLACK, sel, -6), -15, (500, 6500))
        return d.mix(0.6, 0.6, 110)
    if kind == "wake_straw":                               # a palha cai e se arrasta enquanto os braços descem
        d.put(0, m.shape(m.onset(_c(m.pick(ctx, STRAW, 0), 1.0 + 0.5 * (v % 3), 1.9), 0.0015, 0.12)[:int(1.5 * SR)], [(0, 0.4), (0.25, 0.8), (0.7, 1), (1.5, 0)]), 0, (450, 3800), 0.04)
        d.put(0.3, m.shape(_c(m.pick(ctx, STRAW, 3), 0.3 * (v % 4), 1.0), [(0, 0), (0.1, 1), (0.4, 0.5), (1.0, 0)]), -4, (350, 3200))
        d.put(0.5, m.punch(m.decay(_o(_c(m.pick(ctx, CLOTH))), 0.2), -3), -9, (200, 3200))
        return d.mix(0.4, 0.6, 140)
    if kind == "wake_snap":                                # a cabeça sobe de estalo
        d.put(0, _iron(ctx, 0.07, CLACK, 0, -4), 0, (600, 7000), 0.03)
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, ("racha_0067", "racha_0007", "racha_0018", "madeira_0155")))), 0.09), -5), -5, (800, 7000))
        d.put(0.012, _iron(ctx, 0.14, HEAVY, 0, -5), -7, (150, 1500))
        d.put(0.03, _creak(ctx, 3, 0.25, [(0, 0), (0.04, 1), (0.25, 0)]), -12, (300, 3500))
        return d.mix(0.3, 0.6, 130)
    if kind == "wake_arm":                                 # um braço cai da cruz: o peso, a corrente, o pano da manga
        d.put(0, _iron(ctx, 0.22, HEAVY, 0, -5), 0, (130, 4500), 0.05)
        d.put(0.02, m.decay(_chain(ctx, 0.5, 0), 0.3), -10, (1500, 6500))
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, CLOTH))), 0.24), -3), -8, (250, 3500))
        d.put(0.05, _creak(ctx, 1, 0.45, [(0, 0), (0.08, 1), (0.45, 0)]), -10, (250, 3500))
        return d.mix(0.4, 0.6, 100)
    #  ---- chute
    if kind == "kick_warn":                                # o joelho sobe e trava: duas travas secas e a dobradiça
        d.put(0, _iron(ctx, 0.06, CLACK, 0, -4), 0, (400, 4800))
        d.put(0.13, _iron(ctx, 0.08, CLACK, 1, -4), -3, (350, 4800))
        d.put(0, _iron(ctx, 0.14, HEAVY, 0, -5), -6, (100, 900))                       # o peso do joelho subindo
        d.put(0, _creak(ctx, 4, 0.34, [(0, 0), (0.06, 1), (0.2, 0.6), (0.34, 0)]), -7, (250, 3500))
        return d.mix(0.3, 0.6, 130)
    if kind == "kick_hit":                                 # a sola de bronze no peito
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, THUDS))), 0.22), -3), 0, (70, 1200), 0.04)
        d.put(0, _iron(ctx, 0.18, HEAVY, 0, -5), -4, (160, 3500))
        d.put(0, m.shape(_o(_c(m.pick(ctx, WHOOSH))), [(0, 1), (0.14, 0.4), (0.3, 0)]), -9, (200, 3000))
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, CLOTH))), 0.18), -2), -6, (250, 3800))
        d.put(0.004, m.punch(m.decay(_o(_c(m.pick(ctx, THUDS, 2))), 0.3), -3), -2, (60, 900))
        return d.mix(0.3, 0.6, 85, glue=1.2)
    #  ---- ceifa: o amolar cresce e cala antes do corte
    if kind in ("reap_warn", "reap2_warn"):
        dbl = kind == "reap2_warn"
        src = GRIND[(v + (2 if dbl else 0)) % 5]
        plan = ((0.0, 0.20, -7), (0.27, 0.2, -3)) if dbl else ((0.0, 0.30, -9), (0.33, 0.28, -5), (0.64, 0.23, -1))
        for i, (t, length, db) in enumerate(plan):
            s = m.vari(_stroke(src, v + i, length * 1.15, [(0, 0.2), (0.04, 1), (length * 0.8, 0.8), (length * 1.15, 0)]), (0.82, 0.88, 0.94, 0.85)[(v + i) % 4])
            d.put(t, dsp.lowpass(s, 4800, order=2), db, (300, 4800))
            d.put(t, m.shape(_c(m.pick(ctx, STRAW, i + 2), 0.2 * i, length), [(0, 0), (0.05, 1), (length, 0)]), db - 12, (500, 3500))
        d.put(0.0, _iron(ctx, 0.2, HEAVY, 0, -5), -9, (100, 900))                       # o pé de trás planta
        d.put(0.0, m.shape(_c(m.pick(ctx, LOW_WHOOSH, 1), 0, 0.4), [(0, 0), (0.1, 0.5), (0.3, 1), (0.4, 0)]) if dbl else
              m.shape(_c(m.pick(ctx, LOW_WHOOSH, 1), 0, 0.5) , [(0, 0), (0.2, 0.4), (0.6, 1), (0.9, 0)]), -9, (100, 1100))       # o peso da foice arrastando
        d.put(0.02, _creak(ctx, 5, 0.3, [(0, 0), (0.05, 1), (0.3, 0)]), -9, (250, 3200))
        d.put(0.14 if dbl else 0.58, _iron(ctx, 0.05, CLACK, 2, -6), -14, (800, 6500))
        return d.mix(0.4, 0.6, 100, soften=4)
    if kind in ("reap_air", "reap_air_back", "whirl_air"):  # o ar da foice, que toca sempre (acerte ou não), um instante antes do contato
        if kind == "whirl_air":                            # a volta inteira: dois sopros que se cruzam
            d.put(0, m.shape(_c(m.pick(ctx, LOW_WHOOSH), 0, 0.42), [(0, 0.5), (0.08, 1), (0.25, 0.7), (0.42, 0)]), -2, (80, 2800), 0.03)
            d.put(0.07, m.shape(_c(m.pick(ctx, WHOOSH, 2), 0, 0.35), [(0, 0), (0.06, 1), (0.35, 0)]), -4, (200, 3200))
            d.put(0.03, m.shape(_c(m.pick(ctx, LOW_WHOOSH, 3), 0, 0.4), [(0, 0.3), (0.1, 1), (0.4, 0)]), -7, (60, 900))
        elif kind == "reap_air":                           # a ida: sopro médio, limpo e rápido, de fio
            d.put(0, m.shape(_c(m.pick(ctx, WHOOSH), 0, 0.4), [(0, 0.5), (0.05, 1), (0.16, 0.7), (0.4, 0)]), -1, (150, 3200), 0.03)
            d.put(0.02, m.shape(_c(m.pick(ctx, WHOOSH, 3), 0, 0.3), [(0, 0), (0.04, 1), (0.3, 0)]), -6, (400, 3600))
        else:                                              # a volta: mais grave e mais longa, o peso da foice voltando
            d.put(0, m.shape(m.vari(_c(m.pick(ctx, LOW_WHOOSH, 1), 0, 0.5), 0.9), [(0, 0.4), (0.08, 1), (0.25, 0.8), (0.5, 0)]), 0, (60, 2200), 0.04)
            d.put(0.02, m.shape(_c(m.pick(ctx, WHOOSH, 4), 0, 0.4), [(0, 0), (0.06, 1), (0.4, 0)]), -7, (120, 2400))
        return d.mix(0.3, 0.6, 70)
    if kind in ("reap_hit", "reap_back"):
        back = kind == "reap_back"                         # ida: o fio corta (couro, raspar na armadura); volta: o peso amassa (corpo, corrente, pano)
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, THUDS, 1))), 0.3 if back else 0.16), -3), 1 if back else -1, (70, 1500), 0.03)
        d.put(0.004, _iron(ctx, 0.3 if back else 0.14, HEAVY if back else IRON, 0, -5), -3 if back else -7, (180, 4800))
        if back:
            d.put(0.006, m.punch(m.decay(_o(_c(m.pick(ctx, CLOTH))), 0.22), -2), -6, (250, 3500))
            d.put(0.02, m.decay(_chain(ctx, 0.7, 1), 0.45), -8, (1500, 4800))
            d.put(0.01, m.punch(m.decay(_o(_c(m.pick(ctx, ("rasgo_0004", "rasgo_0001")), 0, 0.3)), 0.25), -2), -13, (500, 4500))
        else:
            d.put(0.004, m.shape(_c(m.pick(ctx, ("rasgo_0003", "rasgo_0001", "rasgo_0004")), 0, 0.3), [(0, 1), (0.08, 0.5), (0.3, 0)]), -3, (600, 5200))
            d.put(0.008, dsp.lowpass(_stroke(GRIND[v % 5], v, 0.2, [(0, 1), (0.2, 0)]), 5200, order=2), -5, (700, 5200))     # o fio raspa na armadura
        return d.mix(0.4, 0.6, 85, soften=2)
    #  ---- passada da foice
    if kind == "hook_warn":                                # ergue a foice e trava em catraca; some antes do avanço
        name = m.pick(ctx, ("ferramenta_0073",))
        k = m.hits(name, 0.1)
        for i in range(3):
            d.put(0.04 + 0.17 * i, dsp.lowpass(k[(v + i) % len(k)][:int(0.13 * SR)], 6500, order=2), -6 + 2 * i, (300, 6500))
        d.put(0, _creak(ctx, 2, 0.5, [(0, 0), (0.12, 1), (0.3, 0.8), (0.5, 0)]), -3, (220, 3500), 0.04)
        d.put(0.5, _iron(ctx, 0.07, CLACK, 3, -5), -10, (500, 6500))
        return d.mix(0.4, 0.6, 110)
    if kind == "hook_hit":                                 # a ponta crava e arrasta
        d.put(0, _iron(ctx, 0.22, IRON, 1, -4), 0, (160, 5200), 0.04)
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, THUDS, 2))), 0.2), -3), -3, (70, 1200))
        d.put(0.03, m.shape(_c("esmaga_0083", 0.3 * (v % 4), 0.5), [(0, 0.2), (0.06, 1), (0.5, 0)]), -9, (300, 4200))
        d.put(0.03, dsp.lowpass(_stroke(GRIND[(v + 1) % 5], v, 0.35, [(0, 0.3), (0.08, 1), (0.35, 0)]), 6000, order=2), -9, (500, 6000))
        return d.mix(0.4, 0.6, 85, soften=2)
    #  ---- roda
    if kind == "whirl_warn":                               # a foice dá voltas sobre a cabeça: sopros cada vez mais seguidos e fortes
        for t, db, i in ((0.0, -12, 0), (0.24, -8, 1), (0.42, -4, 2), (0.57, 0, 3)):
            d.put(t, m.shape(_c(m.pick(ctx, LOW_WHOOSH if i % 2 == 0 else WHOOSH, i), 0, 0.33), [(0, 0.5), (0.05, 1), (0.16, 0.8), (0.33, 0)]), db, (80, 3200), 0.03)
        d.put(0.05, m.shape(_chain(ctx, 0.7, 2), [(0, 0), (0.2, 0.4), (0.6, 1), (0.7, 0)]), -12, (1500, 6500))
        d.put(0.0, _iron(ctx, 0.12, HEAVY, 1, -5), -12, (100, 900))
        return d.mix(0.4, 0.6, 85)
    if kind == "whirl_hit":                                # a volta pega em volta dele: pancada, armadura e fio; o ar é `whirl_air`
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, THUDS, 3))), 0.2), -3), 0, (80, 1400), 0.03)
        d.put(0.002, _iron(ctx, 0.2, IRON, 2, -5), -3, (180, 4800))
        d.put(0.004, m.punch(m.decay(_o(_c(m.pick(ctx, CLOTH))), 0.16), -2), -6, (250, 3500))
        d.put(0.01, dsp.lowpass(_stroke(GRIND[(v + 2) % 5], v, 0.16, [(0, 1), (0.16, 0)]), 5200, order=2), -9, (700, 5200))
        d.put(0.03, m.decay(_chain(ctx, 0.5, 3), 0.3), -11, (1500, 4800))
        return d.mix(0.4, 0.6, 85, soften=2)
    #  ---- estaca
    if kind == "stake_warn":                               # a gaiola treme sob a foice erguida e cresce; some antes da cravada
        sw = [(0, 0), (0.25, 0.35), (0.9, 0.85), (1.22, 1), (1.3, 0)]
        d.put(0, m.shape(_rattle(1.35, 0.3 * (v % 3)), sw), 0, (700, 5500), 0.04)
        d.put(0, m.tremble(m.shape(_flat(_c("rangido_0035", 0.4 * (v % 4), 1.35)), sw), 7.0 + v % 3, 0.7), -9, (200, 3000))
        d.put(0, m.shape(_c("gongo_0059", 0, 1.35), [(0, 0), (0.4, 0.4), (1.2, 1), (1.3, 0)]), -9, (50, 400))     # o núcleo, por baixo
        k = m.hits("ferramenta_0073", 0.1)
        for i, t in enumerate((0.05, 0.19)):
            d.put(t, dsp.lowpass(k[(v + i) % len(k)][:int(0.13 * SR)], 6500, order=2), -9, (300, 6500))
        return d.mix(0.4, 0.6, 50, soften=2)
    if kind == "stake_hit":                                # a foice crava: ferro no chão
        d.put(0, m.punch(m.decay(_o(_c(("explosao_0005", "explosao_0012", "explosao_0010")[v % 3])), 0.6), -4), -2, (55, 1500), 0.05)
        d.put(0, _iron(ctx, 0.32, ("metal_0028", "metal_0061", "metal_0062"), 0, -4), 0, (120, 4000))
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, ("pedra_0013", "pedra_0012", "pedra_0014")))), 0.6), -4), -6, (250, 6000))
        d.put(0.015, m.punch(m.decay(_o(_c(m.pick(ctx, ("pancada_0097", "pancada_0066", "pancada_0071")))), 0.7), -3), -4, (60, 900))
        d.put(0.1, m.shape(_c("esmaga_0083", 0.4 * (v % 3), 1.0), [(0, 0), (0.03, 1), (0.4, 0.5), (1.0, 0)]), -11, (300, 4200))
        return d.mix(0.7, 0.6, 50, soften=2)
    if kind == "stake_dust":                               # a terra levantada cai em chuva
        d.put(0, m.shape(_c(m.pick(ctx, ("pedra_0017", "pedra_0015", "pedra_0010", "pedra_0013")), 0, 1.3), [(0, 0.5), (0.05, 1), (0.6, 0.5), (1.3, 0)]), 0, (200, 5500), 0.05)
        d.put(0.02, m.shape(_c("esmaga_0018", 0.5 * (v % 5), 1.2), [(0, 0), (0.1, 1), (0.7, 0.6), (1.2, 0)]), -6, (120, 3000))
        d.put(0, m.shape(_c("pancada_0084", 0, 0.9), [(0, 1), (0.9, 0)]), -9, (45, 350))
        return d.mix(0.6, 0.6, 50)
    if kind == "stake_clods":                              # torrões voltando ao chão, um de cada vez
        for i, (t, db) in enumerate(((0.0, 0), (0.17, -5), (0.33, -3), (0.52, -8), (0.7, -6))):
            nm = ("pedra_0015", "pedra_0017", "pedra_0010", "pedra_0016", "pedra_0011")[(v + i) % 5]
            d.put(t, m.punch(m.decay(_o(_c(nm)), 0.25), -3), db - 3, (120, 4200))
            d.put(t, m.punch(m.decay(_o(_c(THUDS[(v + i) % 4])), 0.2), -3), db, (60, 900))
        return d.mix(0.4, 0.6, 60)
    if kind == "stake_iron":                               # o ferro responde no chão: a gaiola ressoa e acalma
        k = m.hits("martelo_0046", 0.2)
        d.put(0, dsp.lowpass(k[v % len(k)], 6000, order=2), 0, (150, 6000), 0.06)
        d.put(0, _iron(ctx, 0.5, HEAVY, 1, -4), -3, (110, 2200))
        d.put(0.04, m.decay(_chain(ctx, 0.8, 0), 0.5), -12, (1500, 6500))
        return d.mix(0.7, 0.6, 90)
    #  ---- fase 2
    if kind == "break_creak":                              # a gaiola treme inteira e cresce
        sw = [(0, 0.2), (0.3, 0.5), (0.9, 0.9), (1.3, 1), (1.45, 0)]
        d.put(0, m.shape(_rattle(1.45, 0.5 * (v % 3)), sw), 0, (600, 5500), 0.05)
        d.put(0, m.tremble(m.shape(_flat(_c("rangido_0035", 0.5 * (v % 4), 1.45)), sw), 6.0 + 2 * (v % 2), 0.6), -6, (200, 3000))
        d.put(0, m.shape(_flat(_c("rangido_0062", 0, 1.45)), sw), -11, (150, 2500))
        d.put(0.05, m.shape(m.decay(_chain(ctx, 1.4, 1), 1.0), sw), -9, (1500, 6500))
        return d.mix(0.5, 0.6, 90)
    if kind == "break_pulse":                              # o núcleo pulsa três vezes: ferro grave que vibra por dentro, cada pulso de uma peça
        pool = (("metal_0061", "metal_0060"), ("metal_0062", "metal_0054"), ("metal_0063", "metal_0050"))[v % 3]
        for i, (t, db) in enumerate(((0.05, -4), (0.52, -2), (0.98, 0))):
            x = m.vari(_c(pool[i % 2]), (0.95, 0.9, 0.85)[(v + i) % 3])
            d.put(t, m.punch(m.decay(_o(x), 0.4), -3), db, (60, 2600), 0.06)
            d.put(t + 0.01, m.decay(m.vari(_o(_c(IRON[(v + 2 * i) % 7])), 1.0), 0.2), db - 6, (400, 3800))
            d.put(t, m.shape(_c("gongo_0059", 0, 0.4), [(0, 1), (0.4, 0)]), db - 11, (50, 300))
        return d.mix(0.6, 0.6, 45, soften=2)
    if kind == "break_straw":                              # a palha estoura para fora
        d.put(0, m.shape(_o(_c(m.pick(ctx, ("sopro_0049", "sopro_0068", "sopro_0035"))), 0.15), [(0, 1), (0.25, 0.5), (0.7, 0)]), -3, (150, 3500))
        d.put(0, m.shape(_c("esmaga_0078", 0.8 * (v % 4), 0.95), [(0, 0.8), (0.05, 1), (0.4, 0.7), (0.95, 0)]), 0, (600, 5200), 0.05)
        d.put(0.01, m.shape(_c("vento_0087", 0.4 * (v % 5), 0.9), [(0, 0), (0.03, 1), (0.9, 0)]), -6, (800, 5500))
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, ("rasgo_0003", "rasgo_0004")))), 0.3), -2), -8, (500, 5000))
        return d.mix(0.6, 0.6, 100)
    if kind == "break_metal":                              # o bronze rasga
        d.put(0, _iron(ctx, 0.3, ("metal_0054", "metal_0050", "metal_0059"), 0, -4), 0, (150, 5200), 0.05)
        d.put(0.01, m.punch(m.decay(_o(_c("metal_0014")), 0.6), -3), -5, (250, 6000))
        d.put(0, m.decay(_chain(ctx, 0.9, 2), 0.6), -7, (1500, 6500))
        d.put(0, _creak(ctx, 1, 0.5, [(0, 0), (0.05, 1), (0.5, 0)]), -9, (200, 3000))
        return d.mix(0.5, 0.6, 100, soften=2)
    if kind == "break_wood":                               # o cabo e o chapéu estalam
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, ("racha_0067", "racha_0007", "madeira_0156", "racha_0018")))), 0.25), -3), 0, (400, 7000))
        d.put(0, m.punch(m.decay(_o(_c(m.pick(ctx, THUDS, 1))), 0.18), -3), -4, (80, 900))
        d.put(0.02, m.shape(_c(m.pick(ctx, CLOTH), 0, 0.3), [(0, 0), (0.02, 1), (0.3, 0)]), -9, (300, 3500))
        return d.mix(0.3, 0.6, 90)
    #  break_release: o ar sai da gaiola aberta, o bronze esfria
    d.put(0, m.shape(_o(_c("sopro_0068", 0, 1.8), 0.1), [(0, 0.8), (0.1, 1), (0.8, 0.5), (1.8, 0)]), -2, (100, 3200))
    d.put(0, m.shape(_c("gongo_0059", 0, 1.4), [(0, 1), (0.3, 0.7), (1.4, 0)]), -7, (45, 350))
    d.put(0.02, m.decay(_chain(ctx, 1.4, 3), 1.0), -13, (1500, 6500))
    d.put(0.05, m.imprint(_o(_c(m.pick(ctx, HEAVY))), _c("metal_0058", 0, 1.0), 1.0), -8, (150, 2500), 0.2)
    return d.mix(1.0, 0.6, 50)


#  para `lote conjunto`: parado, desperta, chute, ceifa, passada, estaca, dor, fase 2 (a quebra, ceifa dupla, roda), morte
SEQUENCIA = [
    (0, "mob_stubble_reaper_ambient", 0.5, 1.0, "minecraft:block.iron_door.open", 0.5, 0.45),
    (80, "mob_stubble_reaper_wake", 1.0, 1.0, "minecraft:block.iron_door.open", 1.4, 0.4),
    (80, "mob_stubble_reaper_wake_straw", 1.0, 1.0, "minecraft:block.grass.break", 1.2, 0.7),
    (91, "mob_stubble_reaper_wake_snap", 1.0, 1.0, "minecraft:block.iron_trapdoor.close", 1.2, 0.6),
    (101, "mob_stubble_reaper_wake_arm", 1.0, 1.0, "minecraft:block.chain.place", 1.2, 0.55),
    (104, "mob_stubble_reaper_wake_arm", 1.0, 1.0, "minecraft:block.chain.place", 1.2, 0.55),
    (200, "mob_stubble_reaper_kick_warn", 1.0, 1.0, "minecraft:block.iron_trapdoor.open", 1.0, 0.55),
    (210, "mob_stubble_reaper_kick_hit", 1.0, 1.0, "minecraft:entity.wind_charge.wind_burst", 1.2, 0.7),
    (240, "mob_stubble_reaper_reap_warn", 1.0, 1.0, "minecraft:block.grindstone.use", 1.3, 0.7),
    (260, "mob_stubble_reaper_reap_air", 1.0, 1.0, None, 0, 1),
    (262, "mob_stubble_reaper_reap_hit", 1.0, 1.0, "minecraft:entity.player.attack.sweep", 1.4, 0.55),
    (330, "mob_stubble_reaper_hook_warn", 1.0, 1.0, "minecraft:block.iron_trapdoor.open", 1.2, 0.45),
    (350, "mob_stubble_reaper_hook_hit", 1.0, 1.0, "minecraft:item.trident.hit", 1.2, 0.7),
    (420, "mob_stubble_reaper_stake_warn", 1.0, 1.0, "minecraft:block.respawn_anchor.charge", 1.2, 0.6),
    (448, "mob_stubble_reaper_stake_hit", 1.0, 1.0, "minecraft:item.trident.hit_ground", 1.6, 0.5),
    (448, "mob_stubble_reaper_stake_dust", 0.6, 1.0, "minecraft:entity.generic.explode", 0.6, 0.7),
    (448, "mob_stubble_reaper_stake_clods", 1.0, 1.0, "minecraft:block.rooted_dirt.break", 1.4, 0.6),
    (448, "mob_stubble_reaper_stake_iron", 0.5, 1.0, "minecraft:block.anvil.land", 0.4, 0.6),
    (520, "mob_stubble_reaper_hurt", 0.9, 1.0, "minecraft:entity.iron_golem.hurt", 0.9, 1.25),
    (560, "mob_stubble_reaper_break_creak", 1.0, 1.0, "minecraft:block.iron_door.open", 1.4, 0.4),
    (560, "mob_stubble_reaper_break_pulse", 1.0, 1.0, "minecraft:block.beacon.ambient", 2.0, 0.7),
    (588, "mob_stubble_reaper_break_straw", 1.0, 1.0, "minecraft:block.grass.break", 2.0, 0.6),
    (588, "mob_stubble_reaper_break_metal", 1.0, 1.0, "minecraft:block.chain.break", 2.0, 0.5),
    (588, "mob_stubble_reaper_break_wood", 1.0, 1.0, "minecraft:entity.zombie.break_wooden_door", 1.0, 0.8),
    (588, "mob_stubble_reaper_break_release", 1.0, 1.0, "minecraft:block.beacon.deactivate", 1.5, 1.4),
    (650, "mob_stubble_reaper_reap2_warn", 1.0, 1.0, "minecraft:block.grindstone.use", 1.3, 0.9),
    (665, "mob_stubble_reaper_reap_air", 1.0, 1.0, None, 0, 1),
    (667, "mob_stubble_reaper_reap_hit", 1.0, 1.0, "minecraft:entity.player.attack.sweep", 1.4, 0.6),
    (677, "mob_stubble_reaper_reap_air_back", 1.0, 1.0, None, 0, 1),
    (679, "mob_stubble_reaper_reap_back", 1.0, 1.0, "minecraft:entity.player.attack.sweep", 1.4, 0.5),
    (740, "mob_stubble_reaper_whirl_warn", 1.0, 1.0, "minecraft:item.trident.riptide_1", 1.2, 0.7),
    (754, "mob_stubble_reaper_whirl_air", 1.0, 1.0, None, 0, 1),
    (766, "mob_stubble_reaper_whirl_air", 1.0, 1.0, None, 0, 1),
    (756, "mob_stubble_reaper_whirl_hit", 1.0, 1.0, "minecraft:entity.player.attack.sweep", 1.3, 0.8),
    (768, "mob_stubble_reaper_whirl_hit", 1.0, 1.0, "minecraft:entity.player.attack.sweep", 1.3, 0.95),
    (840, "mob_stubble_reaper_death", 1.0, 1.0, "minecraft:entity.iron_golem.death", 1.0, 0.8),
]
