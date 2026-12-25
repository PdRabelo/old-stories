"""Receita `tower_gargoyle`: a voz da Gárgula de Torre (sons `mob_tower_gargoyle_*`).

Identidade: pedra grande, a que um mestre de obra esculpiu e a brasa da Igreja acordou. Não tem garganta: a voz é **laje arrastada e cascalho moído
(`esmaga`, `ferramenta`) com o volume de um rosnado** (`mimic`: o envelope vem de uma gravação de fera grave, o som que se ouve é pedra), mais a
**fenda** que estala (rocha partindo) e o **grão** que cai depois (pedra rolando). O peso vem de pedra grande largada no chão (`pancada_0215`) e de
laje pisada, de 80 a 600 Hz; nenhuma camada de monstro por cima: se alguém reconhece "um bicho", é porque a pedra se mexeu como ele.

Papéis, em toda parte: **ataque** (fenda ou pedra batida, no tick), **corpo** (laje ou arrasto movido pela voz), **ar** (asa de pedra empurrando o
ar, de 200 a 600 Hz), **cauda** (cascalho). Cada golpe tem um desenho próprio e reconhecível: a patada é arrasto curto e seco; o rasante é ar que
sobe e a pedra gemendo, calado antes do impacto; a lufada é a asa-laje rangendo até a pancada larga; a queda é pedra rangendo longamente, um
silêncio de queda e o chão que cede; o grito é pedra rachando no peito, o fôlego e a voz.

Fica reservado à Gárgula de Beiral (`eave_gargoyle`): seixo pequeno e seco (2 a 5 kHz), lixa fina, claques curtos e o grito de corvo movido a pedra;
nada que passe de 0,5 s de arrasto grave."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

#  moenda de pedra: a matéria que a voz vai mover (nome, começo)
GRIND = (("esmaga_0018", 0.0), ("esmaga_0083", 0.4), ("esmaga_0018", 1.6), ("mecanismo_0068", 0.3))
#  pedra quebrando no médio (150 a 3000 Hz), de 150 a 400 ms: o corpo de todo golpe (nome, começo)
BODIES = (("esmaga_0083", 0.3), ("esmaga_0018", 0.5), ("esmaga_0083", 1.6), ("esmaga_0018", 2.3), ("esmaga_0083", 2.6), ("esmaga_0018", 3.0))
#  vozes graves: só o envelope (o rosnado de que a pedra empresta o movimento)
VOICES = (("criatura_0018", 0.0, 0.85), ("criatura_0152", 0.0, 0.95), ("criatura_0150", 0.0, 1.09), ("criatura_0153", 0.0, 0.86))
CRACKS = ("pedra_0012", "pedra_0013", "pedra_0014", "pedra_0016", "pedra_0015")       # a fenda: um estalo seco e os pedaços
FALL = ("pedra_0015", "pedra_0017", "pedra_0016", "pedra_0009", "pedra_0010", "pedra_0008")       # pedras que rolam e caem
WINGS = (("sopro_0055", 0.05), ("vento_0110", 0.0), ("sopro_0055", 0.85), ("vento_0111", 0.0), ("sopro_0072", 0.1), ("vento_0082", 0.0), ("sopro_0064", 0.1))       # o ar que a asa de pedra empurra
BOOMS = ("explosao_0135", "explosao_0134", "explosao_0132")       # pancada de cinema: ataque seco, corpo grave e poeira caindo (só o peso, sem fogo)
SLAB = ("passos_0202", "passos_0200", "passos_0096", "pedra_0004", "passos_0097")                     # laje pisada: clique e corpo
RUBBLES = ("quebra_0008", "quebra_0007", "pedra_0017", "quebra_0004", "quebra_0006")


def _pk(d, when, x, db, band=(None, None), send=0.0):
    """Camada com volume pela energia dos 5 ms mais fortes (dB abaixo de zero): é o que o ouvido lê como "ataque". Num impacto o golpe vale 0 dB, o corpo de
    laje ou pedra -1 a -4, o arranhão -8 e o entulho -8. O `Desk.put` mede 60 ms, o que põe o entulho que incha depois acima do golpe."""
    lo, hi = band
    if lo:
        x = dsp.highpass(x, lo, order=2)
    if hi:
        x = dsp.lowpass(x, hi, order=2)
    w = min(len(x), int(0.005 * SR))
    e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "valid").max()) + 1e-9
    x = x / e * 0.25 * 10 ** (db / 20)
    d.ctx.place(d.dry, when, x)
    if send:
        d.ctx.place(d.wet, when, x * send)


def _near(ctx, spread=0.04):
    return float(ctx.rng.uniform(1 - spread, 1 + spread))


def _pick(ctx, n, step=0):
    """A gravação da vez: o sorteio da variante já entra na conta, então `step` é só um **deslocamento fixo** (nunca passe `v` de novo: dá índice 2v)."""
    return (ctx.seed % 1000 + step) % n


def _cut(x, t, fade=0.02):
    """O aviso cala em `t` s (o golpe cai depois, e o intervalo deixa o impacto aparecer)."""
    x = x.copy()
    a = int(t * SR)
    n = int(fade * SR)
    x[a:] = 0
    x[a - n:a] *= np.linspace(1, 0, n)
    return x


def _grind(ctx, seconds, step=0, start=None):
    """Moenda de pedra de `seconds` (o grão que a voz vai mover)."""
    name, at = GRIND[_pick(ctx, len(GRIND), step)]
    return m.clip(name, at if start is None else start, seconds)


def _body(ctx, seconds=0.3, step=0):
    """Pedra quebrando no médio por `seconds` (150 a 400 ms): é o que dá corpo e volume ao golpe depois da fenda."""
    name, at = BODIES[_pick(ctx, len(BODIES), step)]
    return m.shape(m.clip(name, at, seconds), [(0, 0.5), (0.008, 1), (seconds * 0.45, 0.65), (seconds, 0)])


def _scrape(ctx, step=0, seconds=None, ratio=1.0):
    """Um arranhão de pedra contra pedra (um dos cinco do `RockScrape`), com ataque."""
    h = m.hits("ferramenta_0058", 0.15)
    x = h[(_pick(ctx, 5, step))]
    x = m.vari(x, ratio * _near(ctx))
    return x[:int(seconds * SR)] if seconds else x


def _creaks(ctx, times, db0=0.0, seconds=0.3):
    """Pedra que rói pedra aos solavancos (`stick-slip`): arranhões em instantes dados, cada um com a sua força."""
    out = np.zeros(int((max(times) + seconds + 0.2) * SR))
    for i, t in enumerate(times):
        g = _scrape(ctx, i, seconds, 0.95 + 0.12 * (i % 3) / 2)
        g = m.shape(g, [(0, 0), (0.01, 1), (seconds * 0.6, 0.6), (seconds, 0)]) * (10 ** ((db0 - 1.5 * (i % 2)) / 20))
        a = int(t * SR)
        out[a:a + len(g)] += g
    return out


def _voice(ctx, step=0, scale=1.0):
    """O envelope de rosnado. `scale`: quantas vezes mais longo que a gravação (a fita: mais lento = mais pesado)."""
    name, at, length = VOICES[_pick(ctx, len(VOICES), step)]
    x = m.clip(name, at, length)
    return m.vari(x, 1.0 / scale) if scale != 1.0 else x


def _growl(ctx, step=0, scale=1.0, amount=0.95, lo=90):
    """Pedra com o movimento de rosnado: a moenda dura o que a voz dura."""
    v = _voice(ctx, step, scale)
    g = _grind(ctx, len(v) / SR + 0.02, step)
    return dsp.highpass(m.mimic(g[:len(v)], v, amount, 0.01), lo, order=2)


def _crack(ctx, step=0, decay=0.22, punch=-3.0):
    name = CRACKS[_pick(ctx, len(CRACKS), step)]
    return m.punch(m.decay(m.onset(m.vari(m.clip(name), 0.8 * _near(ctx, 0.04))), decay), punch)         # um tom e meio mais grave: pedra grande


def _slab(ctx, step=0, seconds=0.3, ratio=1.0):
    name = SLAB[_pick(ctx, len(SLAB), step)]
    return m.decay(m.onset(m.vari(m.clip(name, 0, 0.27), ratio * _near(ctx))), seconds)


def _rock(ctx, ratio=1.0, seconds=0.5, which=0):
    """Pedra grande largada no chão, o corpo dos impactos: o primeiro contato de `pancada_0215` (os seguintes são solavancos fracos); a variante muda o tom em 5%."""
    return m.decay(m.onset(m.vari(m.clip("pancada_0215", 0.28, 0.7), ratio * (1 + 0.05 * (which % 3 - 1)) * _near(ctx, 0.02)), 0.0015, 0.2), seconds)


def _boom(ctx, seconds=1.2, step=0):
    """O peso da queda: uma pancada gravada com a poeira que cai depois."""
    return m.decay(m.onset(m.clip(BOOMS[_pick(ctx, 3, step)], 0, seconds), 0.0015, 0.2), seconds * 0.9)


def _rubble(ctx, seconds=0.9, step=0, name=None):
    """Entulho caindo: o resto que cai depois de uma pancada."""
    name = name or RUBBLES[_pick(ctx, len(RUBBLES), step)]
    return m.shape(m.clip(name, 0, seconds), [(0, 0), (0.02, 1), (seconds * 0.6, 0.55), (seconds, 0)])


def _wing(ctx, seconds=0.6, k=0, ratio=1.0):
    """Ar empurrado por asa grande (200 a 800 Hz): trecho de `seconds` de uma gravação de ar pesado."""
    name, at = WINGS[_pick(ctx, len(WINGS), k)]
    return m.vari(m.clip(name, at, seconds * ratio), ratio)


def _fall(ctx, step=0, seconds=0.7):
    return m.shape(m.clip(FALL[_pick(ctx, len(FALL), step)], 0.0, seconds), [(0, 0), (0.02, 1), (seconds * 0.85, 0)])


def _stone_hit(d, ctx, size=1.0, body=0.3, step=0, big=False):
    """O acerto de pedra, sempre em camadas: **fenda** (ataque, 0 dB), **laje** e **rocha** (peso), **pedra quebrando no médio** por `body` s (volume e corpo),
    **entulho** que cai e arranhão. Laje, rocha e corpo ficam logo abaixo da fenda para o acerto ter 150 a 400 ms de pedra, não um estalo."""
    _pk(d, 0, m.punch(m.decay(m.onset(m.vari(m.clip(CRACKS[_pick(ctx, len(CRACKS), step)]), 0.8 / size * _near(ctx, 0.04))), 0.14), -3), 0, (700, 6000), 0.04)
    _pk(d, 0.0, _slab(ctx, step, 0.3 * size, 0.9 / size), -1, (90, 1500), 0.05)
    _pk(d, 0.0, _rock(ctx, 0.95 / size, 0.35 * size, which=step), -2, (60, 800), 0.06)
    _pk(d, 0.012, _body(ctx, body, step), -2, (150, 3200), 0.05)
    _pk(d, 0.03, _rubble(ctx, body, step), -7, (300, 5500), 0.04)
    _pk(d, 0.0, m.shape(_scrape(ctx, step + 2, 0.35, 0.9), [(0, 0.8), (0.04, 1), (0.2, 0.5), (0.35, 0)]), -8, (200, 3500))


@recipe("tower_gargoyle", {"ambient": ("ambient", 2.6, False), "hurt": ("impact", 0.9, False), "death": ("impact", 3.4, False),
                           "claw_warn": ("impact", 0.4, False), "claw_hit": ("impact", 0.6, False),
                           "swoop_warn": ("impact", 0.9, False), "swoop_air": ("impact", 1.0, False), "swoop_hit": ("impact", 1.0, False),
                           "buffet_warn": ("impact", 0.8, False), "buffet_air": ("impact", 1.0, False), "buffet_hit": ("impact", 1.2, False),
                           "slam_warn": ("impact", 1.9, False), "slam_hit": ("impact", 1.8, False), "slam_debris": ("impact", 2.2, False),
                           "roar": ("impact", 2.8, False), "wake": ("impact", 3.4, False)})
def tower_gargoyle(ctx, kind="claw_hit"):
    """`ambient` assenta pedra. `hurt`/`death` a dor e o desmoronar. `claw_*` patada dupla, `swoop_*` o rasante, `buffet_*` a lufada de asa,
    `slam_*` a queda de torre (aviso, impacto, entulho), `roar` o grito que chama as pequenas, `wake` o despertar da estátua.
    `swoop_air`/`buffet_air` são o ar da passada, tocados no tick do golpe **sempre** (inclusive esquivado); `*_hit` é só a pedra no acerto.
    Volumes por energia dos 5 ms mais fortes (`_pk`); todo acerto é a pilha de `_stone_hit` (fenda, laje, rocha, pedra quebrando, entulho)."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":                                  # a pedra assentando: rangidos lentos de laje e, às vezes, um grão que se solta
        ts = ((0.0, 0.55, 1.0), (0.0, 0.4, 0.95), (0.0, 0.7, 1.25))[v % 3]
        _pk(d, 0.0, m.shape(_creaks(ctx, ts, 0, 0.42), [(0, 0.2), (0.4, 1), (1.7, 0.8), (2.1, 0)]), 0, (90, 2200), 0.06)
        _pk(d, 0.0, m.shape(_growl(ctx, scale=2.0, amount=0.9, lo=70), [(0, 0), (0.6, 1), (1.5, 0.8), (2.1, 0)]), -9, (70, 1500), 0.05)
        if v % 3 != 1:
            _pk(d, 1.75, _fall(ctx, 0, 0.5), -9, (300, 4500), 0.05)
        return d.mix(0.6, 0.6, 60, soften=2)
    if kind == "hurt":                                     # a lasca que salta, a pedra que range de dor e o grão
        _stone_hit(d, ctx, 0.9, 0.22, 1)
        _pk(d, 0.02, m.shape(_growl(ctx, step=1, scale=0.6), [(0, 0), (0.05, 1), (0.3, 0.7), (0.55, 0)]), -6, (90, 2600))
        _pk(d, 0.16, _fall(ctx, 1, 0.4), -13, (500, 5000))
        return d.mix(0.4, 0.6, 70, glue=2.0, soften=2)
    if kind == "death":                                    # um último rosnado, a rachadura corre, e desaba em partes
        _pk(d, 0, m.shape(_growl(ctx, step=2, scale=1.3, amount=1.0), [(0, 0), (0.1, 1), (0.6, 0.8), (1.05, 0)]), -3, (80, 2600), 0.1)
        _pk(d, 0, _creaks(ctx, (0.0, 0.3, 0.6, 0.9), 0, 0.35), -8, (150, 3500), 0.05)
        for i, (t, db) in enumerate(((0.05, -3), (0.42, -2), (0.8, -4), (1.1, 0))):
            _pk(d, t, _crack(ctx, i), db, (500, 7500), 0.05)
            _pk(d, t, _body(ctx, 0.3, i), db - 3, (150, 3000), 0.05)
        _pk(d, 1.2, _rock(ctx, 0.85, 0.7, which=v), -1, (50, 1200), 0.1)
        _pk(d, 1.22, _rubble(ctx, 1.6, 1), -8, (200, 7000), 0.1)
        _pk(d, 1.9, _fall(ctx, 0, 0.8), -11, (300, 5000), 0.08)
        return d.mix(1.4, 0.7, 50, glue=2.6, soften=2)
    if kind == "claw_warn":                                # o ombro arma: um arranhão de pedra que cala antes da patada (a primeira é aos 0,25 s)
        _pk(d, 0, m.shape(_scrape(ctx, 0, 0.2), [(0, 0), (0.03, 1), (0.1, 0.7), (0.15, 0)]), 0, (200, 3500))
        _pk(d, 0, m.shape(_wing(ctx, 0.2, k=1), [(0, 0), (0.06, 1), (0.14, 0)]), -8, (150, 1400))
        return _cut(d.mix(0.3, 0.6, 120, soften=2), 0.15)
    if kind == "claw_hit":                                 # a garra de pedra: fenda, laje e rocha, e 200 ms de pedra quebrando
        _stone_hit(d, ctx, 0.9, 0.22, 0)
        return d.mix(0.45, 0.6, 80, glue=3.0, soften=2)
    if kind == "swoop_warn":                               # asas de pedra empurrando o ar e a laje gemendo: sobe e cala aos 0,55 s (o impacto é aos 0,7)
        _pk(d, 0, m.shape(_wing(ctx, 0.6, k=0), [(0, 0.1), (0.35, 1), (0.52, 0.8), (0.58, 0)]), 0, (120, 1500))
        _pk(d, 0, m.shape(_growl(ctx, step=3, scale=0.6, amount=0.9), [(0, 0.2), (0.3, 1), (0.52, 0.7), (0.57, 0)]), -5, (100, 2500))
        _pk(d, 0, _creaks(ctx, (0.04, 0.22, 0.36), 0, 0.24), -8, (200, 3500))
        return _cut(d.mix(0.5, 0.6, 90, soften=2), 0.55)
    if kind == "swoop_air":                                # a passada (tick do golpe, sempre): o ar que a asa de pedra desloca e a laje roçando
        _pk(d, 0, m.by(_wing(ctx, 0.8, k=2), 0.25, 0.35), 0, (100, 1800), 0.05)
        _pk(d, 0, m.shape(_wing(ctx, 0.5, k=4, ratio=1.1), [(0, 0.5), (0.1, 1), (0.5, 0)]), -4, (150, 2200))
        _pk(d, 0.02, m.shape(_scrape(ctx, 3, 0.3, 0.9), [(0, 0.6), (0.05, 1), (0.3, 0)]), -9, (200, 3000))
        return d.mix(0.4, 0.6, 90, soften=2)
    if kind == "swoop_hit":                                # o rasante pega: pedra dura na carne e na armadura, com corpo
        _stone_hit(d, ctx, 0.8, 0.3, 1)
        return d.mix(0.5, 0.6, 80, glue=3.0, soften=2)
    if kind == "buffet_warn":                              # a asa-laje rói pedra aos solavancos até o limite, calando aos 0,5 s (a pancada é aos 0,65)
        _pk(d, 0, _creaks(ctx, (0.0, 0.13, 0.24, 0.33), 0, 0.2), -1, (120, 3500))
        _pk(d, 0, m.mimic(m.shape(_grind(ctx, 0.62, 1, 0.2), [(0, 0), (0.15, 0.5), (0.4, 1), (0.5, 0.9), (0.52, 0)]),
                          m.shape(_voice(ctx, 2, 0.7), [(0, 0), (0.12, 1), (0.45, 1), (0.52, 0)]), 0.7), -5, (90, 3000))
        _pk(d, 0, m.shape(_wing(ctx, 0.55, k=1), [(0, 0.1), (0.35, 1), (0.48, 0.5), (0.52, 0)]), -3, (120, 1400))
        return _cut(d.mix(0.4, 0.6, 70, soften=2), 0.5)
    if kind == "buffet_air":                               # a varrida (tick do golpe, sempre): o ar largo da asa passando
        _pk(d, 0, m.by(_wing(ctx, 0.9, k=3), 0.3, 0.4), 0, (100, 1600), 0.06)
        _pk(d, 0, m.shape(_wing(ctx, 0.6, k=5, ratio=0.9), [(0, 0.4), (0.12, 1), (0.6, 0)]), -4, (120, 2000))
        _pk(d, 0.0, m.shape(_grind(ctx, 0.5, 2, 0.8), [(0, 0.5), (0.1, 1), (0.5, 0)]), -9, (200, 2800))
        return d.mix(0.5, 0.6, 80, soften=2)
    if kind == "buffet_hit":                               # a asa pega: laje contra o corpo e 400 ms de pedra desabando
        _stone_hit(d, ctx, 1.0, 0.4, 2)
        return d.mix(0.7, 0.6, 60, glue=2.2, soften=2)
    if kind == "slam_warn":                                # pedra rangendo até o salto, o grito grave calado e o ar da queda; cala aos 1,5 s (o chão é aos 1,6)
        _pk(d, 0.0, m.shape(_growl(ctx, step=1, scale=1.2, amount=1.0), [(0, 0.15), (0.25, 0.7), (0.7, 1), (0.95, 0)]), -3, (80, 2800), 0.05)
        _pk(d, 0.55, m.shape(_growl(ctx, step=2, scale=1.0, amount=1.0), [(0, 0), (0.25, 0.8), (0.55, 1), (0.8, 0)]), -2, (80, 2600), 0.05)
        _pk(d, 0.0, _creaks(ctx, (0.0, 0.28, 0.5, 0.7, 0.88, 1.04), 0, 0.3), -3, (120, 3500), 0.04)
        _pk(d, 0.0, m.shape(_wing(ctx, 0.9, k=0), [(0, 0.3), (0.6, 0.5), (0.95, 0)]), -10, (120, 1400))
        for i, (t, db) in enumerate(((0.12, -2), (0.62, -1))):
            _pk(d, t, _crack(ctx, i, 0.18), db, (500, 6500), 0.03)
        _pk(d, 0.95, m.shape(m.by(_wing(ctx, 0.9, k=2), 0.7, 0.5), [(0, 0), (0.4, 0.6), (0.52, 1), (0.55, 0)]), -6, (150, 2200))
        return _cut(d.mix(0.7, 0.6, 70, glue=1.2, soften=2), 1.42)
    if kind == "slam_hit":                                 # o chão cede: pancada com poeira, pedra enorme largada, fenda, laje, 600 ms de pedra quebrando
        _pk(d, 0, _boom(ctx, 1.2), -1, (35, 4000), 0.1)
        _pk(d, 0, _rock(ctx, 0.8, 0.9, which=v), -2, (40, 1500), 0.08)
        _pk(d, 0, m.punch(m.decay(m.onset(m.vari(m.clip(CRACKS[_pick(ctx, len(CRACKS), 0)]), 0.75)), 0.2), -3), 0, (600, 6000), 0.05)
        _pk(d, 0.0, _slab(ctx, 0, 0.4, 0.7), -2, (60, 1400))
        _pk(d, 0.01, _body(ctx, 0.6, 1), -1, (150, 3200), 0.08)
        _pk(d, 0.05, _rubble(ctx, 0.9, 0), -6, (200, 6000), 0.1)
        _pk(d, 0.02, m.by(_wing(ctx, 0.9, k=0), 0.18, 0.4), -13, (80, 1600))
        return d.mix(1.0, 0.6, 38, glue=3.6, soften=2)
    if kind == "slam_debris":                              # entulho chovendo no círculo: pedras caindo uma a uma, a cauda do impacto (que já bateu no `slam_hit`)
        r = m.vari(_rubble(ctx, 1.4, 1), (1.0, 0.9, 1.1)[v % 3])
        _pk(d, 0.0, m.shape(r, [(0, 0.35), (0.05, 1), (1.2, 0.4), (1.5, 0)]), -3, (150, 7000), 0.1)
        _pk(d, 0.0, m.shape(_body(ctx, 0.5, 3), [(0, 0.3), (0.08, 1), (0.5, 0)]), -6, (150, 3000), 0.06)
        _pk(d, (0.1, 0.18, 0.06)[v % 3], _fall(ctx, 0, 0.8), -6, (300, 6000), 0.06)
        _pk(d, (0.5, 0.42, 0.62)[v % 3], _fall(ctx, 2, 0.8), -10, (300, 6000), 0.06)
        return d.mix(1.2, 0.7, 60, glue=2.6, soften=2)
    if kind == "roar":                                     # o grito que chama: pedra rachando no peito (fôlego) e, aos 0,8 s, a voz de laje inteira
        _pk(d, 0.0, _creaks(ctx, (0.0, 0.2, 0.36, 0.5, 0.62, 0.72), 0, 0.3), -9, (90, 3000))
        _pk(d, 0.1, _crack(ctx, 3, 0.2), -6, (500, 6500), 0.04)
        _pk(d, 0.4, _crack(ctx, 4, 0.2), -5, (500, 6500), 0.04)
        _pk(d, 0.0, m.shape(_wing(ctx, 0.8, k=2), [(0, 0), (0.5, 0.8), (0.76, 1), (0.8, 0)]), -13, (120, 1300))
        _pk(d, 0.8, m.shape(_growl(ctx, step=0, scale=1.7, amount=1.0, lo=70), [(0, 0), (0.08, 1), (0.55, 0.9), (1.1, 0.6), (1.5, 0)]), 0, (70, 3200), 0.15)
        _pk(d, 0.8, m.shape(_growl(ctx, step=1, scale=1.5, amount=1.0, lo=70), [(0, 0), (0.1, 1), (0.6, 0.8), (1.1, 0)]), -4, (300, 4500), 0.1)
        _pk(d, 0.8, _rock(ctx, 0.9, 0.7, which=v + 1), -3, (50, 800), 0.08)
        _pk(d, 0.8, _body(ctx, 0.5, 4), -4, (150, 3000), 0.1)
        _pk(d, 1.2, _fall(ctx, 0, 0.6), -12, (400, 5000), 0.06)
        return d.mix(1.3, 0.6, 55, glue=1.5, soften=2)
    #  wake: a estátua treme (cracks), a casca cai; aos 1,0 s a boca abre e as asas estalam: o grito é o `roar`, mais quente e menos fôlego
    for i, (t, db) in enumerate(((0.12, -5), (0.3, -3), (0.5, -4), (0.7, -2))):
        _pk(d, t, _crack(ctx, i, 0.2), db, (450, 7500), 0.05)
        _pk(d, t, _body(ctx, 0.25, i + 1), db - 3, (150, 3000), 0.05)
    _pk(d, 0.0, _creaks(ctx, (0.05, 0.25, 0.45, 0.62, 0.8), 0, 0.34), -6, (80, 3000))
    _pk(d, 0.15, _fall(ctx, 0, 0.8), -10, (300, 5000), 0.05)
    _pk(d, 0.55, _fall(ctx, 2, 0.8), -10, (300, 5000), 0.05)
    _pk(d, 1.0, m.shape(_growl(ctx, step=1, scale=1.7, amount=1.0, lo=70), [(0, 0), (0.07, 1), (0.5, 0.9), (1.05, 0.6), (1.5, 0)]), 0, (70, 3200), 0.15)
    _pk(d, 1.0, m.shape(_growl(ctx, step=2, scale=1.5, amount=1.0, lo=70), [(0, 0), (0.1, 1), (0.6, 0.8), (1.1, 0)]), -5, (300, 4500), 0.1)
    _pk(d, 1.04, m.punch(m.decay(m.onset(m.vari(m.clip(CRACKS[_pick(ctx, len(CRACKS), 1)]), 0.8)), 0.25), -2), -1, (600, 6000), 0.05)          # as asas estalam abertas
    _pk(d, 1.05, _rock(ctx, 0.9, 0.7, which=v + 2), -3, (50, 800), 0.08)
    _pk(d, 1.0, m.shape(m.by(_wing(ctx, 0.9, k=1), 0.3, 0.4), [(0, 0), (0.15, 1), (0.8, 0)]), -10, (100, 1500))
    return d.mix(1.6, 0.6, 55, glue=1.9, soften=2)


#  para `lote conjunto`: calmo, patada dupla, rasante, lufada, queda de torre, grito, dor, morte (o som de hoje e o novo no mesmo tick real)
SEQUENCIA = [
    (0, "mob_tower_gargoyle_ambient", 0.5, 1.0, "minecraft:block.grindstone.use", 0.2, 0.7),
    (60, "mob_tower_gargoyle_claw_warn", 0.8, 1.0, "minecraft:block.grindstone.use", 0.35, 0.8),
    (65, "mob_tower_gargoyle_claw_hit", 0.9, 1.0, "minecraft:entity.ravager.attack", 0.9, 0.75),
    (69, "mob_tower_gargoyle_claw_hit", 0.9, 1.0, "minecraft:entity.ravager.attack", 1.0, 0.65),
    (110, "mob_tower_gargoyle_swoop_warn", 0.9, 1.0, "minecraft:entity.phantom.swoop", 0.9, 0.6),
    (124, "mob_tower_gargoyle_swoop_air", 0.9, 1.0, None, 0, 1),
    (124, "mob_tower_gargoyle_swoop_hit", 1.0, 1.0, "minecraft:entity.ravager.attack", 1.1, 0.6),
    (170, "mob_tower_gargoyle_buffet_warn", 0.9, 1.0, "minecraft:block.grindstone.use", 0.45, 0.65),
    (183, "mob_tower_gargoyle_buffet_air", 0.9, 1.0, None, 0, 1),
    (183, "mob_tower_gargoyle_buffet_hit", 1.0, 1.0, "minecraft:block.deepslate_bricks.break", 1.0, 0.7),
    (230, "mob_tower_gargoyle_slam_warn", 1.0, 1.0, "minecraft:block.grindstone.use", 0.55, 0.6),
    (262, "mob_tower_gargoyle_slam_hit", 1.0, 1.0, "minecraft:entity.generic.big_fall", 1.5, 0.55),
    (263, "mob_tower_gargoyle_slam_debris", 0.8, 1.0, "minecraft:block.deepslate.break", 1.4, 0.5),
    (330, "mob_tower_gargoyle_hurt", 0.8, 1.0, None, 0, 1),
    (350, "mob_tower_gargoyle_roar", 1.0, 1.0, "minecraft:entity.ravager.roar", 1.6, 0.7),
    (420, "mob_tower_gargoyle_death", 1.0, 1.0, None, 0, 1),
    (500, "mob_tower_gargoyle_wake", 1.0, 1.0, "minecraft:entity.ravager.roar", 1.3, 0.8),
]
