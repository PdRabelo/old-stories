"""Receita `sky_bell`: a voz do Sino-do-Céu (sons `mob_sky_bell_*`), a campânula feérica de luz dentro e fios de pólen que ferroam.

Identidade: **vidro cantante e ar**. A voz é uma taça de vidro esfregada (`taca_0013..0016`, a harmônica de vidro: uma nota pura que nasce em 150 a 600 ms,
bate devagar e some sozinha), a carne é membrana de pétala (papel fino amassado, de 2 a 5 kHz, miúdo) e o ferrão é um fio de vidro cortando o ar (sopro de
faca pequeno, de 6 a 11 kHz) com um estalinho de vidro e um sopro de pólen. Nada começa com ataque de metal e ressoa: a lição do README é que sino repetido
vira campainha, então **nenhum som que se repete tem nota afinada**.

O desenho de cada som: o **ferrão** (o que se repete: 3 usos por rodada) é um fio que corta e um estalo, 0,2 s, seco e macio, sem tom; o **aviso da ferroada**
é só a pétala se fechando (papel e ar, sem nota); o **aviso do mergulho** é a taça num crescendo que cala antes do salto e o ar do giro em seguida; o
**impacto do mergulho** é o mesmo fio, com as pétalas abrindo de uma vez e um corpo leve; o **canto** (raro: parado e na morte) é onde moram as notas:
três taças, aberta (quinta e sétima maior, sem terça), com a cauda de uma sala grande. Fica reservado aos parentes do céu: as notas de taça e o ar
agudo; ao Campeão e aos outros mobs, nada disto."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe
from .tower_gargoyle import _cut, _near, _pick, _pk

GLASS = (("taca_0013", 634.0), ("taca_0014", 735.0), ("taca_0015", 963.0), ("taca_0016", 1179.0))        # taça esfregada: nota (Hz)
FILAMENTS = ("sopro_0159", "sopro_0069", "sopro_0128")                   # faca pequena cortando o ar: o fio (o primeiro é o mais fino)
TICKS = ("vidro_0085", "vidro_0022", "vidro_0023", "vidro_0009", "vidro_0134", "vidro_0028", "vidro_0011")         # estalinho de vidro
PETAL = ("papel_0014", "papel_0015", "papel_0012", "papel_0017", "papel_0018", "papel_0011", "papel_0013", "papel_0056")             # papel fino: a pétala se fechando
SPRAY = ("chiado_0071", "chiado_0070", "chiado_0072")                    # sopro de pólen
CRACKS = ("vidro_0013", "vidro_0022", "vidro_0023", "estilhaco_0084", "estilhaco_0077", "vidro_0009")       # vidro rachando, seco e miúdo


def _glass(ctx, idx, start=0.4, seconds=2.0, ratio=1.0):
    """A taça `idx` (de `GLASS`) esfregada: `seconds` do trecho a partir de `start`, sem corte seco (o `shape` de quem chama dá o desenho)."""
    name, _ = GLASS[idx % len(GLASS)]
    return m.vari(m.clip(name, start, seconds * ratio), ratio) if ratio != 1.0 else m.clip(name, start, seconds)


def _lash(ctx, step=0, speed=1.4):
    """O fio cortando: o resto do sopro de faca depois do pico (o golpe cai no instante do tick) e depois a cauda."""
    x = m.clip(FILAMENTS[_pick(ctx, len(FILAMENTS), step)])
    k = int(np.abs(x).argmax())
    x = m.vari(x[max(0, k - int(0.012 * SR)):], speed * _near(ctx, 0.04))
    n = int(0.002 * SR)
    x[:n] *= np.linspace(0, 1, n)
    return x


def _tick(ctx, step=0, ratio=1.0, seconds=0.1):
    """Estalinho de vidro: o tom é o da gravação (ratio fixo por som, sem sorteio de tom: dois estalos seguidos têm de soar da mesma peça)."""
    name = TICKS[_pick(ctx, len(TICKS), step)]
    return m.decay(m.onset(m.vari(m.clip(name), ratio), 0.001, 0.2), seconds)


def _petal(ctx, step=0, seconds=0.3):
    return m.decay(m.clip(PETAL[_pick(ctx, len(PETAL), step)]), seconds)


def _puff(ctx, step=0, seconds=0.25):
    x = m.clip(SPRAY[_pick(ctx, len(SPRAY), step)])
    return dsp.lowpass(m.shape(x, [(0, 0), (0.01, 1), (seconds * 0.8, 0.4), (seconds, 0)]), 6500, order=2)


def _crack(ctx, step=0, seconds=0.12):
    return m.decay(m.onset(m.clip(CRACKS[_pick(ctx, len(CRACKS), step)]), 0.001, 0.2), seconds)


@recipe("sky_bell", {"ambient": ("ambient", 4.2, False), "hurt": ("impact", 0.7, False), "death": ("impact", 3.2, False),
                     "sting_warn": ("impact", 0.45, False), "sting_lash": ("impact", 0.4, False), "sting_hit": ("impact", 0.45, False),
                     "dive_warn": ("impact", 1.0, False), "dive_hit": ("impact", 0.7, False)})
def sky_bell(ctx, kind="sting_hit"):
    """`ambient` o canto (raro). `hurt`/`death` a dor e a luz que apaga. `sting_warn` a pétala que fecha, `sting_lash` o fio cortando o ar (toca sempre, até esquivado),
    `sting_hit` o contato no alvo, `dive_warn`/`dive_hit` o mergulho."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":                                  # o canto: três taças esfregadas, abertas, que nascem juntas e se apagam uma depois da outra; cauda de sala
        notes = ((0, 2, 3), (1, 2, 0))[v % 2]
        for i, k in enumerate(notes):
            x = _glass(ctx, k, 0.5 + 0.3 * i, 3.4)
            _pk(d, 0.0, m.shape(x, [(0, 0), (0.7 + 0.25 * i, 1), (1.6 + 0.3 * i, 0.85), (2.5 + 0.4 * i, 0.4), (3.3 + 0.2 * i, 0)]), -3 * i, (250, 5000), 0.55)
        _pk(d, 0.2, m.shape(m.clip(SPRAY[v % 3], 0, 0.3), [(0, 0), (0.15, 1), (0.3, 0)]), -26, (3000, 8000), 0.3)                    # um fio de ar agudo, de longe
        return d.mix(2.2, 0.7, 180, soften=1)
    if kind == "hurt":                                     # o sino se contrai de uma vez: vidro rachando, pétala amassada e um fio que chicoteia; sem nota
        _pk(d, 0, _crack(ctx, 0, 0.14), 0, (600, 3800), 0.15)
        _pk(d, 0.0, _tick(ctx, 2, 1.0, 0.1), -2, (600, 4500), 0.1)
        _pk(d, 0.0, m.decay(m.onset(m.vari(m.clip("batida_0102"), 1.5)), 0.1), -4, (200, 1200))
        _pk(d, 0.012, _crack(ctx, 3, 0.1), -7, (1800, 5500), 0.1)
        _pk(d, 0.0, m.shape(m.vari(_petal(ctx, 0, 0.34), 0.8), [(0, 0.5), (0.03, 1), (0.3, 0)]), -2, (500, 3200))
        _pk(d, 0.02, m.shape(_lash(ctx, 0, 0.9), [(0, 1), (0.25, 0)]), -10, (2200, 6500))
        _pk(d, 0.05, _puff(ctx, 1, 0.25), -11, (1800, 5000), 0.1)
        return d.mix(0.7, 0.7, 220, glue=1.6, soften=5)
    if kind == "death":                                    # a luz se apaga: a taça cresce e se desfaz, as pétalas caem em cacos miúdos e o último sopro
        x = _glass(ctx, (0, 1)[v % 2], 0.8, 2.6)
        y = _glass(ctx, 2, 1.2, 2.2)
        _pk(d, 0.0, m.shape(x, [(0, 0), (0.04, 1), (0.7, 0.7), (1.6, 0.35), (2.5, 0)]), -2, (250, 5000), 0.6)
        _pk(d, 0.0, m.shape(y, [(0, 0), (0.04, 0.8), (0.5, 0.6), (1.2, 0.2), (1.9, 0)]), -6, (250, 5000), 0.6)
        for i, (t, db) in enumerate(((0.02, -3), (0.2, -6), (0.42, -8), (0.7, -11), (1.0, -14))):
            _pk(d, t, _tick(ctx, i, 1.0, 0.12), db, (1200, 8500), 0.2)
        _pk(d, 0.04, m.shape(m.clip("estilhaco_0084", 0, 0.32), [(0, 0), (0.01, 1), (0.3, 0)]), -9, (2500, 9000), 0.2)
        _pk(d, 0.3, _petal(ctx, 1, 0.28), -12, (1500, 6000), 0.1)
        _pk(d, 0.2, _puff(ctx, 0, 0.3), -16, (2500, 6500), 0.2)
        return d.mix(2.0, 0.7, 200, soften=1)
    if kind == "sting_warn":                               # a pétala se fecha e o sino recua: papel miúdo e ar, nenhuma nota; cala antes da primeira ferroada (aos 0,4 s)
        _pk(d, 0, m.shape(m.vari(_petal(ctx, 0, 0.34), 0.85), [(0, 0.4), (0.04, 1), (0.2, 0.5), (0.3, 0)]), 0, (700, 3600))
        _pk(d, 0.02, m.shape(_puff(ctx, 1, 0.3), [(0, 0), (0.08, 1), (0.3, 0)]), -12, (1800, 4800))
        return _cut(d.mix(0.3, 0.6, 300, glue=1.8, soften=4), 0.3)
    if kind == "sting_lash":                               # o fio cortando o ar no tick da ferroada (toca sempre, mesmo esquivada): fino e curto, sem corpo
        _pk(d, 0, _lash(ctx, 0, (1.0, 0.9, 1.1, 0.95)[v % 4]), 0, (2200, 7500))
        _pk(d, 0.0, m.shape(_petal(ctx, 3, 0.12), [(0, 0.5), (0.02, 1), (0.12, 0)]), -10, (900, 3800))
        return d.mix(0.25, 0.6, 400, soften=5)
    if kind == "sting_hit":                                # o contato do fio no alvo: estalo de vidro, pétala e pólen; sem nota, curto, cinco variantes de peças diferentes
        _pk(d, 0, _tick(ctx, 0, 1.0, 0.09), 0, (500, 3600))
        _pk(d, 0.0, m.shape(m.vari(_petal(ctx, 1, 0.2), 0.8), [(0, 0.5), (0.02, 1), (0.2, 0)]), -3, (500, 3000))
        _pk(d, 0.0, m.decay(m.onset(m.vari(m.clip("batida_0102"), 1.6)), 0.09), -5, (200, 1200))
        _pk(d, 0.004, _crack(ctx, 2, 0.1), -8, (1500, 4500))
        _pk(d, 0.012, _puff(ctx, 0, 0.14), -11, (2000, 5000))
        return d.mix(0.25, 0.6, 400, glue=1.4, soften=4)
    if kind == "dive_warn":                                # a pétala se fecha, a taça cresce **coberta de ar e membrana** (nota diferente a cada vez) e cala aos 0,5 s; o ar do giro entra aos 0,6 s
        k = (v + 1) % 4
        _pk(d, 0, m.shape(_petal(ctx, 0, 0.34), [(0, 0.3), (0.05, 1), (0.3, 0.6), (0.5, 0.3), (0.52, 0)]), -1, (900, 5000))
        _pk(d, 0, m.shape(m.by(m.vari(m.clip("sopro_0069"), 0.9), 0.5, 0.45), [(0, 0.2), (0.3, 0.7), (0.5, 1), (0.52, 0)]), -3, (900, 6500))
        _pk(d, 0, m.shape(_glass(ctx, k, 0.5 + 0.4 * (v % 3), 0.7), [(0, 0), (0.18, 0.35), (0.42, 1), (0.48, 0.8), (0.5, 0)]), -8, (300, 5000), 0.2)
        _pk(d, 0.2, m.shape(_puff(ctx, 0, 0.3), [(0, 0), (0.15, 1), (0.28, 0)]), -8, (1800, 5500))
        _pk(d, 0.6, m.shape(m.by(m.vari(m.clip("sopro_0069"), 0.9), 0.4, 0.4), [(0, 0.3), (0.2, 1), (0.4, 0)]), -6, (1200, 8000))
        return d.mix(0.4, 0.7, 250, soften=2)
    #  dive_hit: o fio pega, as pétalas abrem de uma vez e um corpo leve bate; sem nota
    _pk(d, 0, _tick(ctx, 0, 1.0, 0.1), 0, (800, 6000), 0.1)
    _pk(d, 0.0, _lash(ctx, 0, 0.95), -5, (2200, 7500), 0.05)
    _pk(d, 0.0, m.shape(m.vari(_petal(ctx, 2, 0.4), 0.85), [(0, 0.3), (0.03, 1), (0.35, 0)]), -3, (700, 3800))
    _pk(d, 0.0, m.decay(m.onset(m.vari(m.clip("batida_0102"), 1.3)), 0.12), -3, (140, 1100))
    _pk(d, 0.02, m.shape(m.vari(_crack(ctx, 0, 0.3), 0.9), [(0, 0), (0.01, 1), (0.3, 0)]), -9, (2200, 7000), 0.2)
    _pk(d, 0.0, _puff(ctx, 0, 0.3), -13, (1800, 5000), 0.15)
    return d.mix(0.5, 0.6, 140, glue=1.4, soften=4)


#  para `lote conjunto`: calmo (o canto), ferroada dupla, mergulho, dor, a luz se apaga
SEQUENCIA = [
    (0, "mob_sky_bell_ambient", 0.6, 1.0, None, 0, 1),
    (80, "mob_sky_bell_sting_warn", 0.7, 1.0, "minecraft:block.amethyst_block.chime", 0.8, 1.7),
    (88, "mob_sky_bell_sting_lash", 0.7, 1.0, None, 0, 1),
    (88, "mob_sky_bell_sting_hit", 0.8, 1.0, "minecraft:entity.bee.sting", 0.7, 1.7),
    (92, "mob_sky_bell_sting_lash", 0.7, 1.0, None, 0, 1),
    (92, "mob_sky_bell_sting_hit", 0.8, 1.0, "minecraft:entity.bee.sting", 0.7, 1.7),
    (110, "mob_sky_bell_sting_warn", 0.7, 1.0, "minecraft:block.amethyst_block.chime", 0.8, 1.7),
    (118, "mob_sky_bell_sting_lash", 0.7, 1.0, None, 0, 1),
    (118, "mob_sky_bell_sting_hit", 0.8, 1.0, "minecraft:entity.bee.sting", 0.7, 1.7),
    (122, "mob_sky_bell_sting_lash", 0.7, 1.0, None, 0, 1),
    (122, "mob_sky_bell_sting_hit", 0.8, 1.0, "minecraft:entity.bee.sting", 0.7, 1.7),
    (160, "mob_sky_bell_dive_warn", 0.9, 1.0, "minecraft:block.amethyst_block.resonate", 0.9, 1.8),
    (177, "mob_sky_bell_dive_hit", 1.0, 1.0, "minecraft:entity.bee.sting", 0.7, 1.7),
    (230, "mob_sky_bell_hurt", 0.8, 1.0, None, 0, 1),
    (280, "mob_sky_bell_death", 0.9, 1.0, None, 0, 1),
]
