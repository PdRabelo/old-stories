"""Receita `eave_gargoyle`: a voz da Gárgula de Beiral (sons `mob_eave_gargoyle_*`).

Identidade: a mesma pedra da torre, em ponto pequeno, seca e ligeira. Não há laje nem rangido grave: o corpo é **seixo e lixa fina** (`pedra`,
`ferramenta`: lascas de 2 a 5 kHz, estalos curtos, o arranhar de grão fino) e a voz é essa lixa com o **volume de um grasnido** (`mimic`: o envelope vem de
corvo e gaivota, o som que se ouve é pedra). Tudo de 0,15 a 0,5 s; o pior que ela faz é um estalo e um guincho.

Separa da Gárgula de Torre (`tower_gargoyle`) no ouvido pelo registro e pelo tamanho: a grande mora de 70 Hz a 3 kHz, com laje, arrasto longo e rugido; a pequena
mora de 800 Hz a 8 kHz, sem grave nenhum, e cada som dela cabe na pausa entre dois da grande. As gravações não se repetem: laje, moenda e `pancada_0215`
são da grande; seixo, lixa e `ar` curto (asa pequena batendo, várias vezes por golpe) são da pequena.

Cada aviso é reconhecível sozinho: o **rasante** é um bater de asas miúdo que acelera e cala; a **garra** é um raspão de lixa; a **cabeçada** é a cabeça
raspando para trás e, no impacto, uma pedra batendo em pedra."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe
from .tower_gargoyle import _cut, _near, _pk

PEBBLES = ("pedra_0015", "pedra_0016", "pedra_0009", "pedra_0012", "pedra_0017", "pedra_0010", "pedra_0008", "pedra_0011", "pedra_0013", "pedra_0014")          # seixo contra seixo
CRACKS = ("pedra_0012", "pedra_0016", "pedra_0015", "pedra_0013", "pedra_0014", "pedra_0010")
GRIT = (("ferramenta_0069", 0.3), ("ferramenta_0066", 0.5), ("ferramenta_0069", 1.7), ("ferramenta_0066", 1.9))            # lixa fina: o grão
CAWS = (("ave_0012", 0.0, 0.46), ("ave_0091", 0.0, 0.42), ("ave_0068", 0.0, 0.34), ("ave_0091", 1.1, 0.42), ("ave_0091", 0.55, 0.40))       # só o envelope
FLAPS = ("ar_05", "ar_08", "ar_12", "ar_03", "ar_01")                              # asa miúda batendo (0,1 s cada)
FALL = ("pedra_0015", "pedra_0016", "pedra_0017", "pedra_0009", "pedra_0010", "pedra_0008")       # pedrinhas que caem
SEIXOS = ("chocalho_0063", "chocalho_0015")                                       # seixos num saco: o corpo de pedrinhas rolando, 150 a 300 ms
KNOCKS = ("pedra_0004", "passos_0096", "passos_0200", "pedra_0009")              # o corpo seco de uma pedra pequena batida


def _pick(ctx, n, step=0):
    """A gravação da vez: o sorteio da variante já entra (`ctx.seed % 1000`); `step` é só deslocamento fixo, nunca `v` de novo."""
    return (ctx.seed % 1000 + step) % n


def _peb(ctx, step=0, seconds=0.12, ratio=1.0):
    """Um contato de seixo: ataque no instante."""
    name = PEBBLES[_pick(ctx, len(PEBBLES), step)]
    return m.decay(m.onset(m.vari(m.clip(name), 1.15 * ratio * _near(ctx, 0.05)), 0.001, 0.2), seconds)


def _crack(ctx, step=0, seconds=0.14):
    return m.punch(m.decay(m.onset(m.vari(m.clip(CRACKS[_pick(ctx, len(CRACKS), step)]), 1.2 * _near(ctx, 0.05))), seconds), -3)         # mais agudo: pedra pequena


def _grit(ctx, seconds, step=0):
    name, at = GRIT[_pick(ctx, len(GRIT), step)]
    return m.clip(name, at, seconds)


def _stroke(ctx, step=0, seconds=0.2):
    """Uma passada de lixa (uma das de `ferramenta_0066`/`0069`)."""
    name = ("ferramenta_0066", "ferramenta_0069")[_pick(ctx, 2, step)]
    h = m.hits(name, 0.06)
    x = h[_pick(ctx, len(h), step)]
    return dsp.lowpass(m.vari(x, 0.85 * _near(ctx, 0.05)), 3800, order=2)[:int(seconds * SR)]


def _drag(ctx, seconds, step=0):
    """Arrasto **contínuo** de lixa (não uma passada só: a gravação não acaba antes do som): `seconds` de grão, abafado."""
    name, at = GRIT[_pick(ctx, len(GRIT), step)]
    return dsp.lowpass(m.clip(name, at + 0.15, seconds), 3600, order=2)


def _cry(ctx, step=0, scale=1.0, amount=1.0, lo=700):
    """Lixa com o volume de um grasnido: o guincho da pedra."""
    name, at, length = CAWS[_pick(ctx, len(CAWS), step)]
    v = m.clip(name, at, length)
    if scale != 1.0:
        v = m.vari(v, 1.0 / scale)
    g = dsp.lowpass(_grit(ctx, len(v) / SR + 0.02, step), 3600, order=2)         # lixa abafada: sem o chiado de 4 kHz
    return dsp.highpass(m.mimic(g[:len(v)], v, amount, 0.006), lo, order=2)


def _flaps(ctx, times, ratio=1.15):
    """Asa miúda batendo: um estalo de ar curto por batida, cada um de outra gravação."""
    out = np.zeros(int((max(times) + 0.25) * SR))
    for i, t in enumerate(times):
        g = m.vari(m.clip(FLAPS[_pick(ctx, len(FLAPS), i)]), ratio * _near(ctx, 0.06))
        out[int(t * SR):int(t * SR) + len(g)] += g * (0.7 + 0.3 * (i % 2))
    return out


def _knock(ctx, ratio=1.4, seconds=0.12, step=0):
    """O corpo seco de uma pedra pequena batida, mais agudo: dá peso de 300 a 1500 Hz sem grave."""
    return m.decay(m.onset(m.vari(m.clip(KNOCKS[_pick(ctx, len(KNOCKS), step)], 0, 0.3), ratio * _near(ctx, 0.06))), seconds)


def _fall(ctx, step=0, seconds=0.5):
    return m.shape(m.clip(FALL[_pick(ctx, len(FALL), step)], 0.0, seconds), [(0, 0), (0.01, 1), (seconds * 0.8, 0)])


def _seixos(ctx, seconds=0.25, step=0):
    """Pedrinhas rolando e se batendo por `seconds` (150 a 300 ms): o corpo que o estalo sozinho não tem."""
    name = SEIXOS[_pick(ctx, len(SEIXOS), step)]
    h = m.hits(name, 0.1)
    x = h[_pick(ctx, len(h), step)]
    return m.shape(x, [(0, 0.6), (0.01, 1), (seconds * 0.5, 0.6), (seconds, 0)])[:int(seconds * SR)]


def _pebble_hit(d, ctx, step=0, body=0.25):
    """O acerto de seixo, com corpo: dois contatos, o corpo seco da pedra e **150 a 300 ms de pedrinhas rolando**, mais um raspão."""
    _pk(d, 0, _peb(ctx, step, 0.1), 0, (650, 4600), 0.03)
    _pk(d, 0.0, _knock(ctx, 1.9, 0.09, step), -3, (500, 2400))
    _pk(d, 0.022, _peb(ctx, step + 4, 0.08, 1.1), -3, (650, 4600))
    _pk(d, 0.01, _seixos(ctx, body, step), -3, (500, 4200), 0.04)
    _pk(d, 0.0, m.shape(_stroke(ctx, step + 1, 0.2), [(0, 0.6), (0.02, 1), (0.14, 0.4), (0.2, 0)]), -9, (600, 4200))


@recipe("eave_gargoyle", {"ambient": ("ambient", 1.8, False), "hurt": ("impact", 0.7, False), "death": ("impact", 2.0, False),
                          "claw_warn": ("impact", 0.3, False), "claw_hit": ("impact", 0.6, False),
                          "swoop_warn": ("impact", 0.7, False), "swoop_air": ("impact", 0.7, False), "swoop_hit": ("impact", 0.6, False),
                          "butt_warn": ("impact", 0.5, False), "butt_hit": ("impact", 0.7, False),
                          "wake": ("impact", 2.4, False)})
def eave_gargoyle(ctx, kind="claw_hit"):
    """`ambient` seixo que assenta. `hurt`/`death` a dor e o desfazer. `claw_*` a garra rápida, `swoop_*` o rasante (`swoop_air` é a passada, que toca sempre),
    `butt_*` a cabeçada, `wake` o despertar. Volumes por energia dos 5 ms mais fortes (`_pk` da torre): estalo 0 dB, corpo -3, grão -9."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":                                  # um seixo que assenta e o grão que desce: dois estalinhos e um sopro de lixa
        t = (0.0, 0.35, 0.8)[v % 3]
        _pk(d, 0.0, _peb(ctx, 0, 0.1), 0, (500, 4600), 0.05)
        _pk(d, 0.0, _knock(ctx, 1.5, 0.1), -5, (250, 1500))
        _pk(d, t + 0.25, _peb(ctx, 3, 0.1), -4, (500, 4600), 0.05)
        _pk(d, 0.05, m.shape(_stroke(ctx, 0, 0.4), [(0, 0), (0.1, 1), (0.4, 0)]), -9, (700, 4200), 0.04)
        _pk(d, 1.1, _fall(ctx, 0, 0.4), -10, (600, 5000), 0.05)
        return d.mix(0.4, 0.6, 300, soften=5)
    if kind == "hurt":                                     # a lasca que salta, o guincho de grão e as pedrinhas
        _pebble_hit(d, ctx, 1, 0.22)
        _pk(d, 0.015, m.shape(_cry(ctx, 0, 0.9), [(0, 0), (0.03, 1), (0.2, 0.7), (0.34, 0)]), -3, (700, 4500))
        _pk(d, 0.12, _fall(ctx, 1, 0.3), -11, (600, 5000))
        return d.mix(0.3, 0.6, 300, glue=2.4, soften=5)
    if kind == "death":                                    # o guincho final, a pedra rachando em pedaços miúdos e as pedrinhas rolando
        _pk(d, 0, m.shape(_cry(ctx, 1, 1.5), [(0, 0), (0.04, 1), (0.4, 0.8), (0.65, 0)]), -2, (700, 4500), 0.1)
        for i, (t, db) in enumerate(((0.02, 0), (0.28, -2), (0.52, -3), (0.74, -1), (0.9, -4))):
            _pk(d, t, _crack(ctx, i), db, (650, 4600), 0.05)
            _pk(d, t, _knock(ctx, 1.7 + 0.1 * (i % 3), 0.09, i), db - 4, (600, 2400))
            _pk(d, t, _seixos(ctx, 0.2, i), db - 4, (500, 4200), 0.05)
        _pk(d, 0.8, _fall(ctx, 0, 0.5), -6, (600, 5000), 0.05)
        _pk(d, 1.1, _fall(ctx, 2, 0.5), -9, (600, 5000), 0.05)
        return d.mix(0.7, 0.7, 300, glue=1.5, soften=5)
    if kind == "claw_warn":                                # a garra sobe: um grasnido de pedra curtinho e uma batida de asa (nada de lixa: ela é do acerto); cala aos 0,15 s
        _pk(d, 0, m.shape(_cry(ctx, 2, 0.55, 1.0, 600), [(0, 0), (0.025, 1), (0.1, 0.8), (0.15, 0)]), 0, (600, 4200))
        _pk(d, 0, m.shape(_flaps(ctx, (0.0, 0.07), 1.2), [(0, 1), (0.14, 0)]), -6, (300, 3000))
        return _cut(d.mix(0.2, 0.6, 300, soften=4), 0.15)
    if kind == "claw_hit":                                 # dois contatos de seixo e as pedrinhas rolando
        _pebble_hit(d, ctx, 0, 0.22)
        return d.mix(0.4, 0.6, 300, glue=3.0, soften=5)
    if kind == "swoop_warn":                               # asa miúda batendo cada vez mais depressa e o grão que guincha; cala aos 0,5 s (o golpe é aos 0,65)
        _pk(d, 0, _flaps(ctx, (0.0, 0.11, 0.2, 0.28, 0.35, 0.41, 0.46), 1.2), 0, (300, 3200))
        _pk(d, 0.04, m.shape(_cry(ctx, 3, 1.0, 0.9), [(0, 0), (0.1, 0.6), (0.3, 1), (0.42, 0)]), -5, (700, 4200))
        return _cut(d.mix(0.3, 0.6, 300, soften=4), 0.5)
    if kind == "swoop_air":                                # a passada (tick do golpe, sempre): o ar de asa miúda e um fio de grão
        _pk(d, 0, m.by(m.vari(m.clip(FLAPS[_pick(ctx, 5, 0)]), 0.7), 0.3, 0.3), 0, (300, 3000), 0.04)
        _pk(d, 0, _flaps(ctx, (0.0, 0.08, 0.15), 1.0), -3, (300, 3200))
        _pk(d, 0.02, m.shape(_stroke(ctx, 2, 0.25), [(0, 0.5), (0.05, 1), (0.25, 0)]), -9, (600, 4200))
        return d.mix(0.3, 0.6, 300, soften=4)
    if kind == "swoop_hit":                                # a garra pega: pedra pequena na carne e as pedrinhas
        _pebble_hit(d, ctx, 2, 0.25)
        _pk(d, 0.0, _crack(ctx, 3), -1, (650, 4600), 0.04)
        return d.mix(0.4, 0.6, 300, glue=3.0, soften=5)
    if kind == "butt_warn":                                # a cabeça raspa para trás: arrasto contínuo de grão que cresce até 0,3 s (o golpe é aos 0,45)
        _pk(d, 0, m.shape(_drag(ctx, 0.36, 0), [(0, 0), (0.08, 0.45), (0.22, 0.9), (0.3, 1), (0.32, 0)]), 0, (600, 4200))
        _pk(d, 0.12, _peb(ctx, 1, 0.08), -9, (500, 4500))
        return _cut(d.mix(0.25, 0.6, 350, soften=4), 0.32)
    if kind == "butt_hit":                                 # pedra batendo em pedra: o corpo seco, o estalo e os cacos rolando
        _pk(d, 0, m.decay(m.onset(m.vari(m.clip(KNOCKS[_pick(ctx, len(KNOCKS), 0)], 0, 0.3), 1.8 * _near(ctx, 0.05))), 0.16), -1, (300, 3200), 0.04)
        _pk(d, 0, _crack(ctx, 1), 0, (650, 4600), 0.04)
        _pk(d, 0.01, _seixos(ctx, 0.3, 2), -3, (500, 4200), 0.05)
        _pk(d, 0.02, _fall(ctx, 0, 0.4), -9, (600, 5000))
        return d.mix(0.4, 0.6, 140, glue=3.0, soften=4)
    #  wake: a casca racha aos poucos (estalos pequenos), cai grão; aos 1,0 s a boca abre, as asas estalam e o guincho sai
    for i, (t, db) in enumerate(((0.1, -4), (0.26, -2), (0.42, -3), (0.6, -1), (0.78, -3))):
        _pk(d, t, _crack(ctx, i), db, (650, 4600), 0.05)
        _pk(d, t, _knock(ctx, 1.7, 0.09, i), db - 5, (600, 2400))
    _pk(d, 0.0, m.shape(_drag(ctx, 0.5, 1), [(0, 0.2), (0.3, 0.8), (0.5, 0)]), -8, (600, 4200))
    _pk(d, 0.2, _fall(ctx, 0, 0.5), -9, (600, 5000), 0.05)
    _pk(d, 0.6, _fall(ctx, 2, 0.5), -10, (600, 5000), 0.05)
    _pk(d, 1.0, m.shape(_cry(ctx, 0, 1.7), [(0, 0), (0.05, 1), (0.35, 0.9), (0.62, 0.5), (0.8, 0)]), 0, (600, 4500), 0.12)
    _pk(d, 1.02, _crack(ctx, 1, 0.2), -2, (650, 4600), 0.05)                                         # as asas estalam abertas
    _pk(d, 1.1, _flaps(ctx, (0.0, 0.12, 0.23), 1.1), -6, (300, 3200))
    return d.mix(0.7, 0.6, 300, glue=1.4, soften=5)


#  para `lote conjunto`: calmo, garra, rasante, cabeçada, dor, despertar, morte
SEQUENCIA = [
    (0, "mob_eave_gargoyle_ambient", 0.5, 1.0, None, 0, 1),
    (40, "mob_eave_gargoyle_claw_warn", 0.7, 1.0, "minecraft:block.grindstone.use", 0.25, 1.1),
    (45, "mob_eave_gargoyle_claw_hit", 0.8, 1.0, "minecraft:entity.ravager.attack", 0.6, 1.0),
    (49, "mob_eave_gargoyle_claw_hit", 0.8, 1.0, "minecraft:entity.ravager.attack", 0.6, 0.9),
    (90, "mob_eave_gargoyle_swoop_warn", 0.8, 1.0, "minecraft:entity.phantom.swoop", 0.7, 1.0),
    (103, "mob_eave_gargoyle_swoop_air", 0.9, 1.0, None, 0, 1),
    (103, "mob_eave_gargoyle_swoop_hit", 0.9, 1.0, "minecraft:entity.ravager.attack", 0.8, 0.85),
    (150, "mob_eave_gargoyle_butt_warn", 0.8, 1.0, "minecraft:block.grindstone.use", 0.3, 0.9),
    (159, "mob_eave_gargoyle_butt_hit", 0.9, 1.0, "minecraft:block.deepslate_bricks.break", 0.7, 0.9),
    (200, "mob_eave_gargoyle_hurt", 0.8, 1.0, None, 0, 1),
    (240, "mob_eave_gargoyle_wake", 0.9, 1.0, "minecraft:entity.ghast.hurt", 0.45, 0.9),
    (320, "mob_eave_gargoyle_death", 0.9, 1.0, None, 0, 1),
]
