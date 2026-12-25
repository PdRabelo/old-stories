"""Lâmina Faminta (`hungry_blade`), Guerreiro, ramo do Sacrifício (ficha: `art/forge/fichas/guerreiro_lote.md`, V3): um risco
roxo-escuro no fio da arma enquanto durar. Cada acerto puxa do mob um único fio de sombra até a arma, e o risco pulsa de leve.

Paleta em `_shadow.py`. Frente = +X. As da lâmina vão no osso `player:edge` (o gume de cada arma: na maça, no machado e na lança ele
já é só a cabeça; as `_head` da v2 saíram). `_thin`: adaga, adagas e katar, onde o risco comum viraria a arma inteira.
- `hungry_blade_draw{_thin}` (no gesto): o risco nasce atrás da mão. `hungry_blade_palm` (na mão livre): dois fiapos. Traz o som.
- `hungry_blade_edge{_thin}` (laço do estado, 20 ticks): o risco, e um fiapo de vez em quando.
- `hungry_blade_thread` (no peito do mob, com a frente para a arma do Guerreiro e o raio = distância): o fio.
- `hungry_blade_swell{_thin}` (no gume, `travel` ticks depois): o risco acende e apaga em 5 ticks.
- `hungry_blade_drink` (junto com o `swell`): só o som, sorvo e coração, no máximo uma vez por segundo.
Prévia com o jogador: `python -m forge.melee.skills.hungry_blade`.
"""
from __future__ import annotations

import numpy as np

from forge.fx.skills import _shadow as Z
from forge.fx.skills.crushing_blow import _vanilla
from forge.fx.v2 import Fx, cone, sphere
from forge.sound import Sound

CONST = {
    "gesture": 10, "touch": 3, "leave": 8,      # a mão encosta e larga o fio
    "slow": 50, "stamina": 20,
    "duration": [120, 120, 140, 140, 160], "heal": [6, 8, 10, 12, 14], "cooldown": [500, 480, 460, 440, 400],
    "travel": 5,            # ticks do fio, do mob ao peito
    "beat_every": 20,       # o coração, no máximo uma vez por segundo
    "reach": 2.5,           # raio de projeto do fio (blocos)
}
THIN = ("dagger", "dual_daggers", "katar")
LACO = 20
RISCO, RISCO_FINO = 0.08, 0.042     # largura da tira, em blocos (o veio é 1/5 dela)
FIAPO = {**Z.RAGS, "size_var": 0.3}


def fx():
    return [draw(), draw(True), palm(), edge(), edge(True), thread(), swell(), swell(True), drink()]


def _risco(tex, fina, largo=1.0):
    return dict(line=round((RISCO_FINO if fina else RISCO) * largo, 3), inner=0.0, outer=1.0, texture=f"oldstories:shadow_line_{tex}", alpha=1.0, **Z.LINHA)


def _nome(base, fina):
    return f"hungry_blade_{base}" + ("_thin" if fina else "")


def draw(fina=False):
    a, b, fim = CONST["touch"], CONST["leave"], CONST["gesture"] + 1
    f = Fx(_nome("draw", fina), radius=1.0, length=fim + 1, name="Lâmina Faminta: o risco nasce" + (" (armas finas)" if fina else ""))
    f.blade("nasce", at=(a, b), grow=[[0, 0.05], [1, 1.0]], **_risco("live", fina))
    f.blade("fica", at=(b + 1, fim), grow=1.0, **_risco("live", fina))
    return f


def palm():
    a, b = CONST["touch"], CONST["leave"]
    f = Fx("hungry_blade_palm", name="Lâmina Faminta: a mão no fio", radius=1.0, length=CONST["gesture"] + 2)
    f.particle("solta", at=b, burst=3, essential=True, shape=cone(40, 0.05), life=(6, 10), dir="away", speed=(0.06, 0.14), drag=0.88,
               spin=(-0.2, 0.2), size=[[0, 0.09], [1, 0.04]], **FIAPO)
    f.sound("som_fio", at=a, sound="oldstories:fx.hungry_blade_scrape", volume=0.65, pitch_var=0.05, source="player")
    _vanilla(f, "som_couro", 0, "item.armor.equip_leather", 0.6, 0.85)
    return f


def edge(fina=False):
    f = Fx(_nome("edge", fina), radius=1.0, length=LACO + 6, sustain=(0, LACO), hold=40, bone_at=0.65,
           name="Lâmina Faminta: o risco no fio" + (" (armas finas)" if fina else ""))
    f.blade("risco_0", at=(0, LACO // 2 - 1), grow=1.0, **_risco(0, fina))
    f.blade("risco_1", at=(LACO // 2, LACO - 1), grow=1.0, **_risco(1, fina))
    f.blade("apaga", at=(LACO, LACO + 5), grow=[[0, 1.0], [1, 0.05]], **_risco(0, fina))
    f.particle("fiapo", at=(0, LACO - 1), rate=0.16, shape=sphere(0.12), life=(8, 13), dir="up", speed=(0.015, 0.04), drag=0.96,
               spin=(-0.1, 0.1), size=[[0, 0.08], [1, 0.04]], own_view=False, **FIAPO)
    return f


def thread():
    """Um fio só, contínuo: nasce dentro do mob, chega à arma no tick 2, fica esticado um instante, larga o mob e é puxado para ela.
    A frente do efeito aponta para a lâmina (inclinação inclusive) e o raio é a distância. A curva: o eixo sobe `arco` até a ponta e
    o `lean` (altura^1,5) desce o mesmo tanto, então as duas pontas ficam na reta e o meio faz barriga."""
    n, r, arco = CONST["travel"], CONST["reach"], 0.95
    f = Fx("hungry_blade_thread", name="Lâmina Faminta: o fio de sombra", radius=r, length=n + 2)
    c = round((r * r + arco * arco) ** 0.5, 3)
    k = dict(form="cylinder", segments=4, rings=16, axis=(r, arco, 0), profile=[[0, 1.0], [0.55, 0.75], [0.85, 0.42], [1, 0.12]],
             texture="oldstories:hungry_thread", repeat=(1, 3), scroll=(0, -0.22), blend="translucent", bright=True, essential=True, color="#ffffff", alpha=1.0)
    g = 0.03 / r
    f.mesh("estica", at=(0, 2), radius=g, height=[[0, 0.35 * c], [1, c]], lean=(arco, 0), **k)
    #  depois larga o mob: cada tick fica só o trecho junto da arma, com a barriga do tamanho dele
    for i, q in enumerate((0.74, 0.44, 0.18)):
        f.mesh(f"puxa_{i}", at=3 + i, radius=round(g * (0.9 - 0.12 * i), 5), height=round(c * q, 3), lean=(round(arco * q, 3), 0),
               offset=(round(r * (1 - q), 3), 0, 0), **k)
    f.particle("solta", at=0, burst=2, shape=cone(60, 0.06), life=(4, 6), dir="away", speed=(0.05, 0.1), drag=0.88,
               size=[[0, 0.09], [1, 0.04]], **FIAPO)
    return f


def swell(fina=False):
    f = Fx(_nome("swell", fina), radius=1.0, length=6, name="Lâmina Faminta: o risco pulsa" + (" (armas finas)" if fina else ""))
    f.blade("pulsa", at=(0, 4), grow=1.0, **_risco("live", fina, 1.25))
    return f


def drink():
    f = Fx("hungry_blade_drink", name="Lâmina Faminta: a cura (som)", radius=1.0, length=5)
    f.sound("som_engole", at=0, sound="oldstories:fx.hungry_blade_gulp", volume=0.45, pitch_var=0.05, source="player")
    f.sound("som_batida", at=3, sound="oldstories:fx.hungry_blade_beat", volume=0.45, pitch_var=0.04, source="player")
    return f


def skill():
    from . import _warrior_skills as w
    return w.hungry_blade(CONST)


def sounds():
    return [
        Sound("hungry_blade_scrape", "blood", kind="scrape", variants=4, gain_db=-3.5, subtitle=("Mão corre pelo fio", "Hand runs along the edge")),
        Sound("hungry_blade_gulp", "blood", kind="gulp", variants=4, gain_db=-3.5, subtitle=("Lâmina engole a sombra", "Blade swallows the shadow")),
        Sound("hungry_blade_beat", "blood", kind="beat", variants=4, gain_db=-3.0, subtitle=("Coração bate", "Heart beats")),
    ]


def thread_texture(w=4, h=16):
    """O fio: preto, com um veio roxo torto que corre nele (uma face acesa de cada vez)."""
    y, x = np.mgrid[0:h, 0:w]
    veio = x == (1 + np.round(1.2 * np.sin(y * 2 * np.pi / h)).astype(int)) % w
    rgb = np.where(veio[..., None], Z.BORDA, np.where(((x + y // 5) % 4 == 0)[..., None], Z.NOITE, Z.PRETO))
    return Z.rgba(rgb, np.ones((h, w)))


def textures():
    return Z.textures()


def world_textures():
    return {**Z.world_textures(), "fx/hungry_thread": thread_texture()}


_G = "#7d6a48"
_PERTO = {"yaw": 24, "pitch": 16, "ppb": 80, "center": (0.0, 0.6, 0.0)}
PREVIEW = {
    **{f"hungry_blade_{k}": {"seed": 5, "ground": _G, "view": _PERTO} for k in ("draw", "draw_thin", "palm", "edge", "edge_thin", "swell", "swell_thin", "drink")},
    "hungry_blade_thread": {"seed": 5, "view": {**_PERTO, "center": (1.2, 0.0, 0)}},
}
