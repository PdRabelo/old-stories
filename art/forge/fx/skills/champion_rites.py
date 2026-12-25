"""Os ritos do Campeão Caído (`champion_rites`), R5 parte 2, efeito 9 da reforma (docs/CAMPEAO_REFORMA.md; ficha em
`art/forge/fichas/skill_champion_rites.md`): a possessão, o vão, o fim ajoelhado e a sombra arrancada.

Não são golpes: são os quatro momentos em que a luta muda. Os cues ficam nas linhas do tempo fora de golpe do JSON
(`boss.phases[].fx`, `boss.defeat.fx`, `boss.minion.vanish_fx`), escritos por `apply_champion` e `apply_shade`, que conferem os ticks
com a coreografia da forja.

Um fio só amarra os quatro: a Mácula vem DE BAIXO e puxa PARA CIMA. Na possessão ela sobe pelo chão rasgado; no vão ela se rasga
dele; no fim o mesmo fio a leva embora pelo alto e o que sobra é cinza, silêncio e uma fita azul (a única cor da luta que não é
aço nem violeta).

Paleta e sprites são os da família (`champion_strikes`, `champion_iai`): corpo negro-violeta e o claro só no fio."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, column, cone, disc, line, ring, smooth, sphere
from forge.fx.v2.api import body_skin
from forge.sound import Sound

CONST = {
    # ticks da animação (segundos x 20 + 2), os da coreografia em fallen_champion.py e champion_shade.py
    "possess": {"length": 60, "open": 5, "tear": 13, "dig": (21, 29), "rise": 38, "snap": 50},
    "void": {"length": 70, "strain": 2, "rip": 34, "split": 69},
    "end": {"plant": 30, "knees": 46, "ribbon": 56},
    "torn": {"length": 38, "hook": 4, "pulls": (18, 22, 25), "rip": 28, "gone": 34},
    "behind": 0.875,         # a sombra sobe 14 px atrás dele
    "push": 4.0,             # raio do empurrão dos dois estouros (MobPhases.push_radius)
}
P, V, E, T = (CONST[k] for k in ("possess", "void", "end", "torn"))
WHITE, HOT, GLOW, DEEP, VOID = CI.WHITE, CI.EDGE_HOT, CI.GLOW, CI.DEEP, CI.VOID
SPARK, WISP, ASH, DROP, DUST, STREAK = CS.SPARK, CS.WISP, CS.ASH, CS.DROP, "oldstories:dust_puff", CS.STREAK
CHIP, SHARD = "oldstories:stone_chip", "oldstories:glass_shard"
SLIT, RIBBON = "oldstories:rite_slit", "oldstories:rite_ribbon"
RIBBON_BLUE = "#8fb4e6"
_steps = CI._steps


def fx():
    return [possess_rise(), possess_snap(), shade_trail(), void_strain(), void_rip(), kneel_plant(), kneel_fall(), kneel_rest(),
            torn_pull(), torn_rip()]


def _sound(f, name, at, volume, pitch_var=0.0):
    f.sound(f"som_{name}", at=at, sound=f"oldstories:fx.champion_{name}", volume=volume, pitch_var=pitch_var, source="hostile")


def _ash(f, at, n, r, h, y=1.4, life=(45, 75)):
    f.particle("cinza", at=at, burst=n, sprite=ASH, frames="random", shape=column(r, h, yaw=2), offset=(0, y, 0), life=life,
               drag=0.97, gravity=0.0016, spin=(-0.1, 0.1), roll=True, collide=True,
               turbulence={"strength": 0.006, "scale": 1.5, "speed": 0.03}, size=[[0, 0.07], [1, 0.06]], size_var=0.4,
               color="#6f6678", alpha=smooth([[0, 0], [0.15, 0.9], [0.8, 0.8], [1, 0]]))


# ================================================================================================== possessão (1 -> 2)


def possess_rise():
    """O chão atrás dele rasga e ela sai de lá: o buraco negro se abre sem barulho, a pedra racha quando a garra passa, cada cavada
    empurra as rachaduras para mais longe, e tudo o que se solta (poeira negra, gotas, cinza) sobe em vez de cair."""
    a = P["open"]
    tear, d1, d2, rise, snap = (t - a for t in (P["tear"], *P["dig"], P["rise"], P["snap"]))
    L = 62
    f = Fx("champion_possess_rise", name="Possessão: ela sai do chão", radius=1.0, length=L)
    grow = _steps(L, [(0, 0.1), (tear - 1, 0.5), (tear, 0.92), (d1, 0.98), (d1 + 1, 1.12), (d2, 1.14), (d2 + 1, 1.3), (snap, 1.3),
                      (snap + 3, 1.05), (L - 4, 0.12), (L, 0.02)])
    hole = {"map": "local", "tile": 1.0}
    reach = [(0, 0.2), (tear - 1, 0.2), (tear + 1, 1.7), (d1, 1.9), (d1 + 2, 2.6), (d2, 2.7), (d2 + 2, 3.4), (L, 3.4)]
    glow = [(0, 0), (tear - 1, 0), (tear, 1.0), (tear + 6, 0.4), (d1, 0.45), (d1 + 1, 1.0), (d1 + 6, 0.4), (d2, 0.45), (d2 + 1, 1.0),
            (rise, 0.5), (snap - 1, 0.7), (snap, 1.0), (snap + 6, 0.2), (L, 0)]
    crack = {"map": "local", "tile": 3.4}
    f.decal("rachaduras", at=(0, L), essential=True, search=2, lift=0.013, subdiv=2, radius=_steps(L, reach),
            edge={"noise": 0.15, "scale": 2.5, "soft": 0.6},
            passes=[{**crack, "texture": "oldstories:rite_cracks_dark", "color": VOID,
                     "alpha": _steps(L, [(0, 0), (tear - 1, 0), (tear, 0.95), (snap + 6, 0.9), (L, 0)])},
                    {**crack, "texture": "oldstories:rite_cracks", "blend": "additive", "color": GLOW, "alpha": _steps(L, glow)}])
    f.decal("buraco", at=(0, L), essential=True, search=2, lift=0.02, subdiv=4, radius=grow,
            edge={"noise": 0.0, "scale": 1.0, "soft": 0.02},
            passes=[{**hole, "texture": "oldstories:rite_pool", "color": VOID, "alpha": _steps(L, [(0, 0.6), (4, 1), (L, 1)])},
                    {**hole, "texture": "oldstories:rite_pool_rim", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 0.2), (tear - 1, 0.45), (tear, 1.0), (d1, 0.7), (snap, 1.0), (L - 5, 0.5), (L, 0)])}])
    # antes do rasgo: a poeira do chão escorre para dentro do buraco (é o aviso, e some no estalo)
    f.particle("escorre", at=(0, tear), rate=7, essential=True, sprite=DUST, frames="random", shape=ring(1.5), offset=(0, 0.05, 0),
               life=(7, 11), dir="in", speed=(0.08, 0.14), drag=0.97, size=[[0, 0.12], [1, 0.22]], size_var=0.3, color="#c9bfd2",
               ground_tint=0.8, alpha=smooth([[0, 0], [0.3, 0.55], [1, 0]]))
    for i, (t, r, h, n) in enumerate(((tear, 2.3, 0.6, 26), (d1, 1.9, 0.34, 12), (d2, 2.6, 0.45, 18))):
        f.ground_wave(f"pedra{i + 1}", at=t, essential=i == 0, mode="ring", speed=0.6, start=1.0, length=r, search=2, life=7,
                      rise=smooth([[0, 0], [0.25, 1], [1, 0]]), height=h, edge=0.4, jitter=0.7, tilt=0.45)
        f.particle(f"lascas{i + 1}", at=t, burst=n, sprite=CHIP, frames="random", shape=ring(0.7), offset=(0, 0.1, 0), life=(14, 24),
                   dir="up", speed=(0.16, 0.34), spread=0.45, gravity=0.045, drag=0.96, collide=True, roll=True, spin=(-0.3, 0.3),
                   size=[[0, 0.12], [1, 0.09]], size_var=0.5, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [0.8, 1], [1, 0]])
        f.particle(f"poeira{i + 1}", at=t, burst=n, sprite=DUST, frames="random", shape=ring(0.8), offset=(0, 0.12, 0), life=(14, 24),
                   dir="out", speed=(0.06, 0.16), spread=0.4, drag=0.86, size=[[0, 0.25], [1, 0.75]], size_var=0.35, color="#cfc4d6",
                   ground_tint=0.8, alpha=smooth([[0, 0.55], [1, 0]]))
    # o que sobe: fiapos compridos e gotas que caem ao contrário, puxados para cima junto com ela
    f.particle("fiapos", at=(tear, snap), rate=[[0, 2], [0.6, 5], [1, 7]], essential=True, sprite=STREAK_SPRITE,
               frames="random", roll=False, shape=disc(0.75), offset=(0, 0.1, 0), life=(12, 20), dir="up", speed=(0.09, 0.2), drag=0.985,
               size=[[0, 0.35], [0.5, 0.85], [1, 0.5]], size_var=0.35, color=[[0, "#0d0713"], [1, "#2a1436"]],
               alpha=smooth([[0, 0], [0.2, 0.9], [1, 0]]))
    f.particle("gotas", at=(tear, snap + 2), rate=3, sprite=DROP, frames="random", shape=disc(0.95), offset=(0, 0.05, 0), life=(16, 30),
               dir="up", speed=(0.02, 0.06), gravity=-0.006, drag=0.98, size=[[0, 0.09], [1, 0.03]], size_var=0.4, color="#150b1c",
               alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.particle("faiscas", at=(tear, snap), rate=2.2, sprite=SPARK, frames="random", blend="additive", shape=ring(0.95),
               offset=(0, 0.05, 0), life=(14, 26), dir="up", speed=(0.03, 0.1), drag=0.98, size=[[0, 0.07], [1, 0.02]], size_var=0.4,
               color=[[0, HOT], [0.4, GLOW], [1, CS.VIOLET]], alpha=smooth([[0, 0], [0.1, 1], [1, 0]]))
    f.particle("nevoa", at=(tear, snap), rate=3, sprite=WISP, frames="random", shape=ring(1.0), offset=(0, 0.08, 0), life=(16, 26),
               dir="out", speed=(0.02, 0.06), drag=0.93, size=[[0, 0.3], [1, 0.95]], size_var=0.3, color=[[0, "#3a1c4e"], [1, "#120a18"]],
               alpha=smooth([[0, 0], [0.25, 0.6], [1, 0]]))
    f.camera_shake("tremor", at=(tear - 2, snap), range=(6, 16), freq=11, roll=0.3,
                   intensity=[[0, 0.1], [0.05, 1.3], [0.16, 0.3], [0.21, 0.3], [0.23, 0.9], [0.34, 0.3], [0.42, 0.3], [0.44, 1.0],
                              [0.6, 0.35], [1, 0.8]])
    f.screen("beiradas", at=(0, snap), range=(9, 18), vignette=1.0, texture="oldstories:iai_dark", color=VOID,
             alpha=_steps(snap, [(0, 0), (tear, 0.35), (rise, 0.5), (snap - 1, 0.75), (snap, 0)]))
    _sound(f, "possess_crawl", 0, 1.6)
    return f


def possess_snap():
    """As mãos dela batem nos ombros dele e o corpo se endireita de uma vez. Um instante antes o ar vai todo para dentro; no estalo, uma
    coroa de espinhos negros rompe o chão em volta dos dois e racha a pedra até onde o empurrão chega."""
    pre = 3                                                           # o cue toca 3 ticks antes do estalo
    L = 58
    f = Fx("champion_possess_snap", name="Possessão: o corpo é tomado", radius=1.0, length=L)
    R = CONST["push"]
    crack = {"map": "local", "tile": R}
    f.decal("racha", at=(pre, L), essential=True, search=2, lift=0.015, subdiv=2, radius=_steps(L - pre, [(0, 1.0), (3, R), (L, R)]),
            edge={"noise": 0.1, "scale": 2.5, "soft": 0.8},
            passes=[{**crack, "texture": "oldstories:rite_burst_dark", "color": VOID,
                     "alpha": _steps(L - pre, [(0, 0.95), (34, 0.8), (L - pre, 0)])},
                    {**crack, "texture": "oldstories:rite_burst", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L - pre, [(0, 1), (6, 0.8), (20, 0.25), (34, 0), (L - pre, 0)])}])
    f.particle("puxa", at=(0, pre - 1), rate=30, essential=True, sprite=SPARK, frames="random", shape=sphere(2.6), offset=(0, 1.3, 0),
               life=(3, 4), dir="in", speed=(0.6, 0.8), size=[[0, 0.16], [1, 0.06]], size_var=0.4, color=[[0, CS.VIOLET], [1, HOT]],
               blend="additive", alpha=[[0, 0.3], [1, 1]])
    # a coroa: três voltas de espinhos, a de fora mais baixa e inclinada; rompem em 2 ticks e se partem de cima para baixo
    for i, (r0, r1, h, seg_, turns, twist) in enumerate(((1.0, 1.12, 2.5, 24, 1, 0.0), (1.5, 1.85, 1.75, 28, 2, 0.12), (2.1, 2.5, 1.15, 36, 3, 0.1))):
        t0, t1 = pre + i, pre + 15 - i * 2                            # a de fora se parte primeiro
        n = t1 - t0
        shape_ = {"at": (t0, t1), "form": "cylinder", "segments": seg_, "rings": 4, "repeat": (turns, 1), "radius": 1.0,
                  "profile": [[0, r0], [1, r1]], "offset": (0, -0.05, 0), "twist": twist,
                  "height": _steps(n, [(0, h * 0.3), (1, h * 0.92), (2, h * 1.06), (4, h), (n, h)])}
        f.mesh(f"espinhos{i + 1}", essential=i < 2, texture="oldstories:rite_thorns", blend="translucent", color="#0b0610",
               alpha=_steps(n, [(0, 1), (n - 1, 1), (n, 0)]), **shape_)
        f.mesh(f"gume{i + 1}", texture="oldstories:rite_thorns_edge", blend="additive", color=WHITE,
               alpha=_steps(n, [(0, 1), (2, 1), (6, 0.6), (n - 2, 0.5), (n - 1, 1), (n, 0)]), **shape_)
        # partem de uma vez, em cacos negros da altura que tinham
        f.particle(f"cacos{i + 1}", at=t1 - 1, burst=(26, 26, 20)[i], essential=i == 0, sprite=SHARD, frames="random",
                   shape=column((r0 + r1) / 2, h * 0.9, inner=r0 - 0.15), offset=(0, 0.1, 0), life=(12, 22), dir="out", speed=(0.02, 0.09), spread=0.4,
                   gravity=0.035, drag=0.96, collide=True, roll=True, spin=(-0.3, 0.3), size=[[0, 0.3], [1, 0.16]], size_var=0.5,
                   color=[[0, "#3a2350"], [1, "#0f0815"]], alpha=[[0, 1], [0.8, 1], [1, 0]])
    f.ground_wave("chao", at=pre, essential=True, mode="ring", speed=1.1, start=1.8, length=R, search=2, life=6,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.75, edge=0.45, jitter=0.6, tilt=0.4)
    f.particle("lascas", at=pre, burst=34, sprite=CHIP, frames="random", shape=ring(1.3), offset=(0, 0.15, 0), life=(16, 28), dir="up",
               speed=(0.2, 0.42), spread=0.5, gravity=0.045, drag=0.96, collide=True, roll=True, spin=(-0.3, 0.3),
               size=[[0, 0.13], [1, 0.1]], size_var=0.5, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [0.8, 1], [1, 0]])
    f.particle("poeira", at=pre, burst=44, sprite=DUST, frames="random", shape=ring(1.5), offset=(0, 0.2, 0), life=(18, 30), dir="out",
               speed=(0.14, 0.32), spread=0.35, drag=0.85, size=[[0, 0.35], [1, 1.05]], size_var=0.35, color="#cfc4d6", ground_tint=0.8,
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.particle("sopro", at=pre, burst=30, sprite=WISP, frames="random", shape=ring(0.8), offset=(0, 1.4, 0), life=(9, 15), dir="out",
               speed=(0.25, 0.5), drag=0.82, size=[[0, 0.35], [1, 0.95]], size_var=0.3, color=[[0, "#54286f"], [1, "#130a19"]],
               alpha=smooth([[0, 0.75], [1, 0]]))
    f.particle("brasas", at=pre + 1, burst=46, sprite=SPARK, frames="random", blend="additive", shape=column(2.2, 2.2), offset=(0, 0.3, 0),
               life=(20, 44), dir="up", speed=(0.02, 0.12), drag=0.96, gravity=0.0006,
               turbulence={"strength": 0.008, "scale": 1.2, "speed": 0.04}, size=[[0, 0.08], [1, 0.02]], size_var=0.4,
               color=[[0, HOT], [0.3, GLOW], [1, CS.VIOLET]], alpha=smooth([[0, 1], [0.6, 0.8], [1, 0]]))
    _ash(f, pre + 3, 60, 5.0, 3.0)
    # o grito que não se ouve: a tela se enche de traços que correm para as beiradas, por 5 ticks
    for i in range(3):
        f.screen(f"grito{i + 1}", at=(pre + i * 2, pre + i * 2 + 2), range=(6, 14), vignette=1.0, texture=f"oldstories:rite_scream_{i}",
                 color=WHITE, flash=True, alpha=[[0, (0.95, 0.75, 0.45)[i]], [1, (0.8, 0.55, 0.1)[i]]])
    f.screen("apaga", at=(pre, pre + 6), range=(6, 14), color=VOID, alpha=_steps(6, [(0, 0.5), (2, 0.35), (6, 0)]))
    f.camera_shake("tranco", at=(pre, pre + 16), range=(6, 16), freq=9, roll=0.5, intensity=smooth([[0, 2.8], [0.3, 1.2], [1, 0]]))
    _sound(f, "possess_break", pre, 2.0)
    return f


STREAK_SPRITE = "oldstories:rite_strand"


def shade_trail():
    """O rastro da Mácula no corpo dela quando sai do chão ou é arrancada: fita negra de beira violeta presa à mão, à cabeça ou à ponta
    da espada, e fiapos que ficam no ar."""
    L = 38
    f = Fx("champion_shade_trail", name="Rastro da sombra", radius=1.0, length=L + 1)
    f.ribbon("negra", at=(0, L), essential=True, age=9.0, max_length=3.4, min_step=0.06,
             width=smooth([[0, 0.03], [0.15, 0.13], [0.5, 0.1], [1, 0.01]]), color=[[0, "#120919"], [1, "#050208"]],
             alpha=smooth([[0, 0.9], [0.5, 0.65], [1, 0]]), texture="oldstories:rite_rag", uv_length=1.6)
    f.ribbon("beira", at=(0, L), age=6.0, max_length=2.4, min_step=0.06, width=smooth([[0, 0.05], [0.3, 0.1], [1, 0.02]]),
             color=[[0, GLOW], [1, DEEP]], alpha=smooth([[0, 0.55], [1, 0]]), texture=STREAK, uv_length=1.2, blend="additive")
    f.particle("fiapos", at=(0, L), rate=1.6, sprite=WISP, frames="random", shape=sphere(0.12), life=(10, 18), drag=0.9, inherit=0.15,
               gravity=-0.002, size=[[0, 0.12], [1, 0.42]], size_var=0.3, color=[[0, "#4a2363"], [1, "#100816"]],
               alpha=smooth([[0, 0.6], [1, 0]]))
    return f


# ================================================================================================== o vão (2 -> 3)


def void_strain():
    """Ela não quer mais o corpo: os dois se debatem e tudo em volta é puxado para o meio deles. A sombra dele no chão encolhe, a poeira
    corre rente à pedra, pedrinhas se soltam e ficam suspensas. Cresce até o rasgo e para seco."""
    L = V["rip"] - V["strain"]
    f = Fx("champion_void_strain", name="O vão: a corda esticada", radius=1.0, length=L + 1)
    # a íris de lâminas que fecha em volta dos dois, rente ao chão (malha, não decalque: o desenho encolhe junto)
    iris = {"at": (0, L), "form": "ring", "segments": 64, "rings": 3, "inner": 0.3, "offset": (0, 0.035, 0), "spin": 0.035,
            "radius": _steps(L, [(0, 4.6), (L * 0.5, 3.4), (L - 4, 2.2), (L, 1.0)])}
    f.mesh("aperto", essential=True, texture="oldstories:rite_iris", blend="translucent", color=VOID,
           alpha=_steps(L, [(0, 0), (8, 0.7), (L - 2, 0.95), (L, 0.6)]), **iris)
    f.mesh("aperto_gume", texture="oldstories:rite_iris_edge", blend="additive", color=WHITE,
           alpha=_steps(L, [(0, 0), (8, 0.35), (L - 4, 0.85), (L, 1)]), **iris)
    pull = {"dir": "in", "essential": True}
    f.particle("corre", at=(0, L - 4), rate=[[0, 3], [0.5, 9], [1, 20]], sprite=DUST, frames="random", shape=ring(4.2, height=0.15),
               offset=(0, 0.05, 0), life=(9, 13), speed=(0.16, 0.3), drag=1.0, size=[[0, 0.1], [0.6, 0.28], [1, 0.1]], size_var=0.3,
               color="#c4bacd", ground_tint=0.8, alpha=smooth([[0, 0], [0.4, 0.6], [1, 0.1]]), **pull)
    f.particle("junta", at=(4, L - 3), rate=[[0, 3], [1, 16]], sprite=SPARK, frames="random", shape=sphere(3.4, inner=2.6),
               offset=(0, 1.5, 0), life=(8, 11), speed=(0.24, 0.34), drag=1.0, blend="additive", size=[[0, 0.05], [0.7, 0.13], [1, 0.05]],
               size_var=0.4, color=[[0, CS.VIOLET], [0.7, GLOW], [1, HOT]], alpha=smooth([[0, 0], [0.4, 0.7], [1, 1]]), **pull)
    f.particle("bruma", at=(4, L - 3), rate=[[0, 1], [1, 7]], sprite=WISP, frames="random", shape=sphere(3.0, inner=2.2),
               offset=(0, 1.5, 0), life=(9, 12), speed=(0.18, 0.26), drag=1.0, size=[[0, 0.75], [1, 0.15]], size_var=0.3,
               color=[[0, "#1c0e27"], [1, "#4a2363"]], alpha=smooth([[0, 0], [0.4, 0.55], [1, 0.8]]), **pull)
    f.particle("suspensas", at=(3, L - 6), rate=2.4, sprite=CHIP, frames="random", shape=disc(2.6, inner=0.7), offset=(0, 0.08, 0),
               life=(24, 34), dir="up", speed=(0.05, 0.12), drag=0.93, gravity=-0.0012, roll=True, spin=(-0.08, 0.08),
               size=[[0, 0.1], [1, 0.1]], size_var=0.5, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [0.9, 1], [1, 0]])
    f.particle("vaza", at=(2, L - 1), rate=[[0, 2], [1, 9]], sprite=WISP, frames="random", shape=column(0.4, 1.6), offset=(0, 0.3, 0),
               life=(9, 15), dir="up", speed=(0.05, 0.14), drag=0.94, size=[[0, 0.18], [1, 0.5]], size_var=0.3,
               color=[[0, "#6a3488"], [1, "#120919"]], alpha=smooth([[0, 0], [0.2, 0.75], [1, 0]]))
    f.camera_shake("tremor", at=(0, L), range=(6, 16), freq=14, roll=0.3, intensity=[[0, 0.05], [0.4, 0.3], [0.85, 0.9], [0.96, 1.2], [1, 0]])
    f.screen("beiradas", at=(0, L), range=(9, 18), vignette=1.0, texture="oldstories:iai_dark", color=VOID,
             alpha=_steps(L, [(0, 0), (10, 0.3), (L - 3, 0.85), (L, 0.4)]))
    _sound(f, "void_strain", 0, 1.6)
    return f


def void_rip():
    """O rasgo: entre as costas dele e o peito dela o ar abre uma fenda negra de borda clara, do chão ao teto dela; vidro voa, o chão
    racha no sentido em que os dois se separam, e a fenda se fecha sobre si."""
    L = 58
    f = Fx("champion_void_rip", name="O vão: a sombra se rasga dele", radius=1.0, length=L)
    R = CONST["push"]
    crack = {"map": "forward", "tile": R}
    f.decal("racha", at=(0, L), essential=True, search=2, lift=0.015, subdiv=2, radius=_steps(L, [(0, 0.8), (3, R), (L, R)]),
            edge={"noise": 0.1, "scale": 2.5, "soft": 0.6},
            passes=[{**crack, "texture": "oldstories:rite_split_dark", "color": VOID, "alpha": _steps(L, [(0, 0.95), (36, 0.85), (L, 0)])},
                    {**crack, "texture": "oldstories:rite_split", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 1), (8, 0.85), (24, 0.3), (40, 0), (L, 0)])}])
    # a fenda: um quadro só, virado para quem olha, a figura muda por dentro (abre em 2, segura, fecha em 4)
    f.particle("fenda", at=0, burst=1, essential=True, sprite=SLIT, frames="life", roll=False, shape=sphere(0.0), offset=(-0.35, 1.7, 0),
               life=(13, 13), size=[[0, 3.2], [0.15, 3.9], [1, 4.1]], color=WHITE, alpha=[[0, 1], [0.92, 1], [1, 0.6]])
    f.particle("vidro", at=0, burst=40, essential=True, sprite=SHARD, frames="random", shape=column(0.18, 2.6), offset=(-0.35, 0.4, 0),
               life=(14, 28), dir="out", speed=(0.16, 0.5), spread=0.3, drag=0.93, gravity=0.02, roll=True, spin=(-0.35, 0.35), collide=True,
               size=[[0, 0.2], [1, 0.12]], size_var=0.55, color=[[0, HOT], [0.3, "#b18fd0"], [1, "#6d5a80"]], alpha=[[0, 1], [0.75, 0.9], [1, 0]])
    f.particle("negro", at=(0, 3), rate=16, sprite=WISP, frames="random", shape=column(0.25, 2.6), offset=(-0.35, 0.3, 0), life=(10, 18),
               dir="out", speed=(0.12, 0.34), drag=0.86, size=[[0, 0.35], [1, 0.95]], size_var=0.3, color=[[0, "#3d1c53"], [1, "#0c0611"]],
               alpha=smooth([[0, 0.85], [1, 0]]))
    f.particle("fios", at=(0, 5), rate=9, sprite=STREAK_SPRITE, frames="random", roll=False, shape=column(0.3, 2.4), offset=(-0.4, 0.5, 0),
               life=(9, 15), dir="back", speed=(0.12, 0.34), spread=0.35, drag=0.9, size=[[0, 0.7], [1, 0.3]], size_var=0.3,
               color="#0d0713", alpha=smooth([[0, 0.95], [1, 0]]))
    y = 1.5                                                           # o anel do choque: fino, negro por trás
    ring_ = {"form": "ring", "segments": 64, "rings": 2, "offset": (0, y, 0)}
    f.mesh("choque_negro", at=(0, 6), radius=_steps(6, [(0, 0.4), (6, R * 1.05)]), inner=0.72, texture="oldstories:iai_white",
           blend="translucent", color=VOID, alpha=_steps(6, [(0, 0.8), (6, 0)]), **ring_)
    f.mesh("choque", at=(0, 6), essential=True, radius=_steps(6, [(0, 0.4), (6, R)]), inner=0.965, texture="oldstories:iai_white",
           blend="additive", color=HOT, alpha=_steps(6, [(0, 1), (4, 0.7), (6, 0)]), **ring_)
    f.ground_wave("chao", at=0, essential=True, mode="ring", speed=1.1, start=1.2, length=R, search=2, life=6,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.7, edge=0.45, jitter=0.7, tilt=0.45)
    f.particle("poeira", at=0, burst=40, sprite=DUST, frames="random", shape=ring(1.2), offset=(0, 0.2, 0), life=(18, 30), dir="out",
               speed=(0.14, 0.34), spread=0.35, drag=0.85, size=[[0, 0.35], [1, 1.0]], size_var=0.35, color="#cfc4d6", ground_tint=0.8,
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.particle("cai", at=0, burst=22, sprite=CHIP, frames="random", shape=disc(2.6, inner=0.6), offset=(0, 1.3, 0), life=(14, 24),
               gravity=0.05, drag=0.98, collide=True, roll=True, spin=(-0.2, 0.2), size=[[0, 0.1], [1, 0.1]], size_var=0.5, color="#ffffff",
               ground_tint=1.0, alpha=[[0, 1], [0.85, 1], [1, 0]])       # as pedrinhas suspensas caem todas juntas
    _ash(f, 4, 70, 5.5, 3.5)
    for i in range(2):
        f.screen(f"grito{i + 1}", at=(i * 2, i * 2 + 2), range=(6, 14), vignette=1.0, texture=f"oldstories:rite_scream_{i + 1}",
                 color=WHITE, flash=True, alpha=[[0, (0.9, 0.55)[i]], [1, (0.7, 0.1)[i]]])
    f.screen("apaga", at=(0, 7), range=(6, 14), color=VOID, alpha=_steps(7, [(0, 0.62), (2, 0.4), (7, 0)]))
    f.camera_shake("tranco", at=(0, 18), range=(6, 16), freq=8, roll=0.6, intensity=smooth([[0, 3.2], [0.3, 1.3], [1, 0]]))
    _sound(f, "void_rip", 0, 2.0)
    return f


# ================================================================================================== o fim


def kneel_plant():
    """A espada desce na pedra: aço, lascas, uma estrela de rachaduras com o último violeta da lâmina escorrendo por elas e apagando."""
    L = 50
    f = Fx("champion_kneel_plant", name="Fim: a espada na pedra", radius=1.0, length=L)
    crack = {"map": "local", "tile": 1.9}
    f.decal("estrela", at=(0, L), essential=True, search=2, lift=0.015, subdiv=3, radius=_steps(L, [(0, 0.4), (2, 1.5), (12, 1.9), (L, 1.9)]),
            edge={"noise": 0.1, "scale": 3, "soft": 0.25},
            passes=[{**crack, "texture": "oldstories:rite_star_dark", "color": VOID, "alpha": _steps(L, [(0, 0.95), (40, 0.9), (L, 0)])},
                    {**crack, "texture": "oldstories:rite_star", "blend": "additive", "color": GLOW,
                     "alpha": _steps(L, [(0, 1), (8, 0.8), (26, 0.35), (38, 0), (L, 0)])}])
    f.particle("faiscas", at=0, burst=18, essential=True, sprite=SPARK, frames="random", blend="additive", shape=cone(50, 0.1), offset=(0, 0.05, 0),
               life=(7, 14), dir="up", speed=(0.12, 0.3), spread=0.5, drag=0.92, gravity=0.03, collide=True, size=[[0, 0.08], [1, 0.03]],
               size_var=0.3, color=[[0, "#fff2dc"], [0.4, CS.STEEL_LIGHT], [1, "#8b7f8f"]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("lascas", at=0, burst=9, sprite=CHIP, frames="random", shape=ring(0.15), offset=(0, 0.05, 0), life=(12, 18), dir="up",
               speed=(0.1, 0.2), spread=0.5, gravity=0.04, drag=0.96, collide=True, roll=True, spin=(-0.3, 0.3), size=[[0, 0.09], [1, 0.07]],
               size_var=0.5, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [0.8, 1], [1, 0]])
    f.particle("poeira", at=0, burst=10, sprite=DUST, frames="random", shape=ring(0.2), offset=(0, 0.05, 0), life=(14, 22), dir="out",
               speed=(0.04, 0.1), drag=0.86, size=[[0, 0.15], [1, 0.5]], size_var=0.3, color="#cfc6c6", ground_tint=0.8,
               alpha=smooth([[0, 0.5], [1, 0]]))
    f.camera_shake("toque", at=(0, 5), range=(3, 9), freq=10, intensity=[[0, 0.6], [1, 0]])
    _sound(f, "kneel_plant", 0, 1.4)
    return f


def kneel_fall():
    """Os joelhos no chão: o peso inteiro da armadura, uma volta só de poeira baixa."""
    f = Fx("champion_kneel_fall", name="Fim: os joelhos no chão", radius=1.0, length=30)
    f.particle("poeira", at=0, burst=26, essential=True, sprite=DUST, frames="random", shape=ring(0.45), offset=(0, 0.06, 0), life=(18, 28),
               dir="out", speed=(0.07, 0.15), spread=0.15, drag=0.87, size=[[0, 0.2], [1, 0.7]], size_var=0.3, color="#cfc6c6",
               ground_tint=0.8, alpha=smooth([[0, 0.55], [1, 0]]))
    f.camera_shake("peso", at=(0, 7), range=(3, 10), freq=6, intensity=smooth([[0, 1.0], [1, 0]]))
    _sound(f, "kneel_fall", 0, 1.3)
    return f


def kneel_rest():
    """O que sobra: as últimas brasas saem do corpo dele e apagam no caminho, a cinza cai sem vento, e na frente dele desce uma fita
    azul, devagar, que toca o chão e some. É dela que ele fala."""
    L = 130
    f = Fx("champion_kneel_rest", name="Fim: a fita azul", radius=1.0, length=L)
    f.particle("brasas", at=(0, 60), rate=[[0, 2.2], [0.5, 1.0], [1, 0.2]], sprite=SPARK, frames="random", blend="additive", shape=body_skin(),
               life=(24, 40), dir="up", speed=(0.01, 0.03), drag=0.99, gravity=-0.0006, turbulence={"strength": 0.004, "scale": 1.0, "speed": 0.03},
               size=[[0, 0.07], [1, 0.02]], size_var=0.3, color=[[0, GLOW], [0.6, CS.VIOLET], [1, "#3a2a44"]],
               alpha=smooth([[0, 0], [0.15, 0.9], [1, 0]]))
    f.particle("fumo", at=(0, 40), rate=[[0, 1.6], [1, 0.3]], sprite=WISP, frames="random", shape=body_skin(), life=(20, 34), dir="up",
               speed=(0.01, 0.03), drag=0.98, size=[[0, 0.16], [1, 0.5]], size_var=0.3, color=[[0, "#3b2150"], [1, "#17101c"]],
               alpha=smooth([[0, 0], [0.2, 0.5], [1, 0]]))
    for i, t in enumerate((0, 22, 44)):
        f.particle(f"cinza{i + 1}", at=t, burst=26, sprite=ASH, frames="random", shape=column(4.5, 3.0, yaw=1.7 * i), offset=(0, 1.8, 0),
                   life=(60, 85), drag=0.97, gravity=0.0013, spin=(-0.06, 0.06), roll=True, collide=True,
                   turbulence={"strength": 0.004, "scale": 1.5, "speed": 0.02}, size=[[0, 0.07], [1, 0.06]], size_var=0.4, color="#8a848c",
                   alpha=smooth([[0, 0], [0.15, 0.85], [0.8, 0.7], [1, 0]]))
    fall = L - 14
    f.particle("fita", at=6, burst=1, essential=True, sprite=RIBBON, frames="life", roll=False, shape=sphere(0.0), offset=(0.95, 2.35, 0.25),
               life=(fall - 6, fall - 6), dir="down", speed=(0.0212, 0.0212), drag=1.0, size=[[0, 0.5], [1, 0.5]], color=RIBBON_BLUE,
               alpha=smooth([[0, 0], [0.1, 1], [0.93, 1], [1, 0]]))
    f.light("azul", at=(6, fall), size=[[0, 0.6], [0.5, 1.0], [1, 0.5]], offset=(0.95, 1.2, 0.25), color="#3a5f9a", depth=True,
            alpha=smooth([[0, 0], [0.3, 0.16], [0.8, 0.16], [1, 0]]))
    _sound(f, "kneel_rest", 0, 1.2)
    return f


# ================================================================================================== a sombra arrancada


def torn_pull():
    """O fio: três cordas negras descem do teto até as costas dela, esticam e puxam. Cada puxão solta um pedaço dela."""
    L = T["gone"] - 1
    f = Fx("champion_torn_pull", name="Fim: os fios a puxam", radius=1.0, length=L + 2)
    for i, (x, z, lx, lz) in enumerate(((-0.25, 0.0, -0.4, 0.1), (-0.15, 0.42, 0.25, 0.55), (-0.15, -0.42, 0.1, -0.6))):
        rope = {"at": (i, L), "form": "cylinder", "segments": 5, "rings": 8, "offset": (x, 2.2, z), "lean": (lx * 0.05, lz * 0.05),
                "height": _steps(L - i, [(0, 0.4), (2, 7.0), (L, 7.0)]), "sway": {"amp": 0.05, "freq": 2.2, "speed": 1.7}}
        f.mesh(f"fio{i + 1}", essential=i == 0, radius=_steps(L - i, [(0, 0.035), (L - 6, 0.03), (L, 0.015)]), texture="oldstories:iai_white",
               blend="translucent", color=VOID, alpha=_steps(L - i, [(0, 0.95), (L - 3, 0.95), (L, 0)]), fade=(0.0, 0.25), **rope)
        f.mesh(f"brilho{i + 1}", radius=_steps(L - i, [(0, 0.055), (L, 0.04)]), texture="oldstories:iai_white", blend="additive", color=DEEP,
               alpha=_steps(L - i, [(0, 0.8), (4, 0.16)] + [q for t in T["pulls"] for q in ((t - 3, 0.16), (t - 2, 0.75), (t - 1, 0.3))] + [(L, 0)]),
               fade=(0.0, 0.25), **rope)
    f.particle("pega", at=0, burst=16, essential=True, sprite=SHARD, frames="random", shape=sphere(0.3), offset=(-0.2, 2.4, 0), life=(9, 16),
               dir="away", speed=(0.1, 0.26), drag=0.9, gravity=0.02, roll=True, spin=(-0.3, 0.3), size=[[0, 0.14], [1, 0.08]], size_var=0.5,
               color=[[0, HOT], [1, "#6d5a80"]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    for i, t in enumerate(T["pulls"]):
        t -= 2
        h = (2.4, 2.9, 3.4)[i]
        f.particle(f"pedaco{i + 1}", at=(t, t + 1), rate=9 + 4 * i, sprite=STREAK_SPRITE, frames="random", roll=False, shape=column(0.45, 1.6), offset=(0, h - 1.6, 0),
                   life=(10, 18), dir="down", speed=(0.03, 0.1), spread=0.3, gravity=0.012, drag=0.95, size=[[0, 0.6], [1, 0.25]], size_var=0.4,
                   color="#0d0713", alpha=smooth([[0, 0.95], [1, 0]]))
        f.particle(f"faisca{i + 1}", at=t, burst=8 + 4 * i, sprite=SPARK, frames="random", blend="additive", shape=sphere(0.4), offset=(0, h, 0),
                   life=(8, 16), dir="away", speed=(0.08, 0.2), drag=0.88, gravity=0.012, size=[[0, 0.09], [1, 0.03]], size_var=0.3,
                   color=[[0, HOT], [1, GLOW]], alpha=[[0, 1], [0.6, 0.9], [1, 0]])
    f.particle("sobe", at=(0, L - 4), rate=[[0, 2], [1, 8]], sprite=DUST, frames="random", shape=ring(1.6), offset=(0, 0.05, 0), life=(14, 22),
               dir="up", speed=(0.04, 0.12), drag=0.98, vortex={"spin": 0.03, "pull": 0.03, "lift": 0.004}, size=[[0, 0.15], [1, 0.4]], size_var=0.3,
               color="#bdb3c6", ground_tint=0.7, alpha=smooth([[0, 0], [0.3, 0.45], [1, 0]]))
    _sound(f, "torn_pull", 0, 1.6)
    return f


def torn_rip():
    """O rasgo para cima: o corpo dela estica e vira um risco; o risco some no alto num fecho de luz fina, e o que era ela chove."""
    up, L = T["gone"] - T["rip"], 76
    f = Fx("champion_torn_rip", name="Fim: arrancada", radius=1.0, length=L)
    f.particle("risco", at=(0, up), rate=20, essential=True, sprite=STREAK_SPRITE, frames="random", roll=False, shape=column(0.35, 1.8),
               offset=(0, 1.8, 0), life=(6, 10), dir="up", speed=(0.4, 0.75), drag=0.96, size=[[0, 1.0], [1, 0.5]], size_var=0.35,
               color=[[0, "#0a0510"], [1, "#1d0e27"]], alpha=smooth([[0, 1], [0.7, 0.9], [1, 0]]))
    f.particle("fio", at=(1, up + 1), rate=5, sprite=STREAK_SPRITE, frames="random", roll=False, blend="additive", shape=column(0.18, 1.5),
               offset=(0, 2.0, 0), life=(5, 9), dir="up", speed=(0.5, 0.85), drag=0.96, size=[[0, 0.9], [1, 0.4]], size_var=0.35,
               color=[[0, HOT], [0.4, GLOW], [1, DEEP]], alpha=[[0, 0.9], [1, 0]])
    f.particle("fecho", at=up, burst=1, essential=True, sprite=SLIT, frames="life", roll=False, shape=sphere(0.0), offset=(0, 5.2, 0), life=(9, 9),
               size=[[0, 2.6], [1, 3.0]], color=WHITE, alpha=[[0, 1], [0.9, 1], [1, 0.5]])
    f.particle("chuva", at=up, burst=46, sprite=SHARD, frames="random", shape=sphere(0.5), offset=(0, 5.0, 0), life=(24, 44), dir="away",
               speed=(0.05, 0.22), drag=0.95, gravity=0.018, roll=True, spin=(-0.3, 0.3), collide=True, size=[[0, 0.17], [1, 0.1]], size_var=0.55,
               color=[[0, HOT], [0.25, "#a88bc4"], [1, "#5c4d6b"]], alpha=[[0, 1], [0.8, 0.85], [1, 0]])
    f.particle("farrapos", at=up, burst=26, sprite=STREAK_SPRITE, frames="random", roll=False, shape=column(0.6, 3.2), offset=(0, 1.8, 0), life=(26, 46),
               dir="down", speed=(0.0, 0.03), gravity=0.0022, drag=0.97, spin=(-0.03, 0.03),
               turbulence={"strength": 0.006, "scale": 1.4, "speed": 0.04}, size=[[0, 0.6], [1, 0.3]], size_var=0.4, color="#110918",
               alpha=smooth([[0, 0], [0.1, 0.9], [1, 0]]))
    _ash(f, up + 2, 70, 3.2, 4.0)
    f.particle("poeira", at=up, burst=24, sprite=DUST, frames="random", shape=disc(1.8), offset=(0, 0.1, 0), life=(16, 26), dir="up",
               speed=(0.08, 0.2), spread=0.25, drag=0.88, size=[[0, 0.25], [1, 0.8]], size_var=0.35, color="#cfc4d6", ground_tint=0.8,
               alpha=smooth([[0, 0.5], [1, 0]]))
    f.camera_shake("arranca", at=(0, up + 12), range=(6, 18), freq=10, roll=0.4,
                   intensity=[[0, 0.5], [0.3, 1.8], [0.36, 2.4], [0.6, 0.7], [1, 0]])
    f.screen("apaga", at=(up, up + 7), range=(8, 18), color=VOID, alpha=_steps(7, [(0, 0.45), (2, 0.3), (7, 0)]))
    _sound(f, "torn_rip", 0, 2.0)
    return f


# ================================================================================================== sons


def sounds():
    def s(name, kind, gain, pt, en):
        return Sound(f"champion_{name}", "champion_rites", kind=kind, variants=1, gain_db=gain, subtitle=(pt, en))
    return [
        s("possess_crawl", "crawl", -4.0, "Algo cava a pedra por baixo", "Something digs up through the stone"),
        s("possess_break", "snap", 0.0, "O corpo é tomado", "The body is taken"),
        s("void_strain", "strain", -4.0, "O ar é puxado para dentro", "The air is dragged inward"),
        s("void_rip", "rip", 0.0, "A sombra se rasga dele", "The shade tears free"),
        s("kneel_plant", "plant", -5.0, "Uma espada crava na pedra", "A sword sinks into stone"),
        s("kneel_fall", "fall", -7.0, "Uma armadura cai de joelhos", "Armor falls to its knees"),
        s("kneel_rest", "rest", -14.0, "Cinza assenta", "Ash settles"),
        s("torn_pull", "pull", -5.0, "Fios se esticam", "Threads pull taut"),
        s("torn_rip", "torn", 0.0, "A sombra é arrancada", "The shade is torn away"),
    ]


_STONE = "#6f6b66"
_FLOOR = {"seed": 5, "ground": _STONE, "view": {"yaw": 30, "pitch": 26, "ppb": 42, "center": (0.0, 0.8, 0.0)}}
PREVIEW = {i: _FLOOR for i in ("champion_possess_rise", "champion_possess_snap", "champion_void_strain", "champion_void_rip",
                               "champion_kneel_plant", "champion_kneel_fall", "champion_kneel_rest", "champion_torn_pull", "champion_torn_rip")}
PREVIEW["champion_torn_rip"] = PREVIEW["champion_torn_pull"] = {**_FLOOR, "view": {**_FLOOR["view"], "ppb": 30, "center": (0, 2.6, 0)}}
PREVIEW["champion_shade_trail"] = {"seed": 5, "ground": _STONE, "motion": {"path": [(1.6 * math.cos(t * 0.35), 1.2 + 0.05 * t, 1.6 * math.sin(t * 0.35))
                                                                                 for t in range(40)], "ticks": 40}}


# ================================================================================================== texturas


def _map(n, half, draw, over=3):
    """Máscara do chão (±half blocos), desenhada em `over` vezes o tamanho e reduzida."""
    s = n * over
    img = Image.new("L", (s, s), 0)
    draw(ImageDraw.Draw(img), s / (2 * half), s / 2)
    return np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255


def _radial_cracks(half, r0, reach, width, seed, gap=(0.25, 0.7), n=None):
    rng = np.random.default_rng(seed)

    def draw(d, px, c):
        a = rng.uniform(0, 0.4)
        end = a + math.tau
        while a < end - 0.1:
            CI._jagged(d, rng, a, r0 * rng.uniform(0.6, 1.2), rng.uniform(*reach), rng.uniform(*width), px, c)
            a += rng.uniform(*gap)
    n = n or int(round(half * 2 * 24))
    return _map(n, half, draw)


def _crack_pair(name, v, halo=True):
    """-> as duas texturas de uma rachadura: a sombra (um texel mais larga) e o fio aceso."""
    lit = CI._razor(np.clip(v * 1.7 - 0.7, 0, 1), CI._spread(v, 1) * 0.55) if halo else CI._add(v)
    return {f"fx/{name}": lit, f"fx/{name}_dark": CS._rgba(np.ones((*v.shape, 3)), CI._spread(v, 1))}


def pool_textures(n=72):
    """O buraco: borda de pedra quebrada (polígono irregular de pontas fundas), negro por dentro, o fio claro só na beira."""
    rng = np.random.default_rng(17)
    ks = np.sort(rng.uniform(0, math.tau, 26))
    rs = np.where(np.arange(26) % 2, rng.uniform(0.78, 0.98, 26), rng.uniform(0.5, 0.72, 26))
    pts = [(math.cos(a) * r, math.sin(a) * r) for a, r in zip(ks, rs)]

    def draw(d, px, c):
        d.polygon([(c + x * px, c + y * px) for x, y in pts], fill=255)
    v = _map(n, 1.0, draw, 4)
    solid = Image.fromarray((v * 255).astype(np.uint8), "L")
    inner = np.asarray(solid.filter(ImageFilter.MinFilter(3)), np.float32) / 255
    rim = np.clip(v - inner, 0, 1)
    glow = np.asarray(solid.filter(ImageFilter.GaussianBlur(3.0)), np.float32) / 255
    inside = v * np.clip(1.25 - glow, 0, 1) ** 1.6                     # clareia para a borda: dá fundo ao buraco
    return CS._rgba(np.ones((n, n, 3)), v), CI._razor(rim, 0.75 * inside)


def iris_textures(w=256, h=48):
    """A íris, em polar (u em volta, v de fora para dentro): lâminas curvas que apontam para o meio, de tamanhos desiguais."""
    rng = np.random.default_rng(29)
    s = 3
    img = Image.new("L", (w * s, h * s), 0)
    d = ImageDraw.Draw(img)
    x = 0.0
    while x < w:
        wide, tall = rng.uniform(8, 20), rng.choice([rng.uniform(0.3, 0.55), rng.uniform(0.65, 0.98)])
        lean = rng.uniform(14, 26)                                    # todas viram para o mesmo lado: é o giro
        t = np.linspace(0, 1, 10)
        left = [((x + lean * q ** 1.6) * s, q * tall * h * s) for q in t]
        right = [((x + wide + (lean - wide) * q ** 0.8) * s, q * tall * h * s) for q in t[::-1]]
        for off in (-w * s, 0, w * s):
            d.polygon([(px + off, py) for px, py in left + right], fill=255)
        x += wide * rng.uniform(0.7, 1.15)
    v = np.asarray(img.resize((w, h), Image.LANCZOS), np.float32) / 255
    k = np.asarray(Image.fromarray((np.roll(np.asarray(img), -s, 1)), "L").resize((w, h), Image.LANCZOS), np.float32) / 255
    inward = (np.arange(h) + 0.5)[:, None] / h
    soft = np.clip(inward / 0.25, 0, 1) ** 0.8                        # some para fora
    edge = np.clip(v - k, 0, 1) * soft
    return CS._rgba(np.ones((h, w, 3)), v * soft), CI._razor(np.clip(edge * 1.2, 0, 1) * inward, 0.6 * edge)


def thorn_textures(w=192, h=64):
    """Espinhos em volta (u) por altura (v = 0 em cima): cada um uma lâmina torta de base larga, alturas bem desiguais."""
    rng = np.random.default_rng(83)
    s = 3
    img = Image.new("L", (w * s, h * s), 0)
    d = ImageDraw.Draw(img)
    x = 0.0
    while x < w:
        wide = rng.uniform(13, 30)
        tall = rng.choice([rng.uniform(0.3, 0.5), rng.uniform(0.55, 0.75), rng.uniform(0.8, 1.0)])
        lean = rng.uniform(-5, 5)
        base, top = h * s, h * s * (1 - tall)
        xs = (x + wide / 2) * s
        left = [(x * s + (xs + lean * s - x * s) * t ** 1.5, base + (top - base) * t) for t in np.linspace(0, 1, 9)]
        right = [((x + wide) * s + (xs + lean * s - (x + wide) * s) * t ** 1.9, base + (top - base) * t) for t in np.linspace(1, 0, 9)]
        for off in (-w * s, 0, w * s):
            d.polygon([(px + off, py) for px, py in left + right], fill=255)
        x += wide * rng.uniform(0.55, 1.0)
    big = np.asarray(img, np.float32) / 255
    v = np.asarray(img.resize((w, h), Image.LANCZOS), np.float32) / 255
    inner = np.asarray(Image.fromarray((np.roll(big, 2 * s, 1) * 255).astype(np.uint8), "L").resize((w, h), Image.LANCZOS), np.float32) / 255
    other = np.asarray(Image.fromarray((np.roll(big, -s, 1) * 255).astype(np.uint8), "L").resize((w, h), Image.LANCZOS), np.float32) / 255
    edge = np.clip(np.maximum(v - inner, 0.5 * (v - other)), 0, 1)    # um lado de cada espinho pega a luz, o outro só um fio
    up = 1 - (np.arange(h) + 0.5)[:, None] / h
    return CS._rgba(np.ones((h, w, 3)), v), CI._razor(edge * np.clip(up * 1.5, 0.25, 1), 0.5 * edge + 0.1 * v * up * (1 - up))


def scream_frames(w=256, h=144):
    """O grito que não se ouve: traços finos que correm do meio para as beiradas, desiguais; o meio fica limpo."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    dx, dy = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2)
    r, a = np.hypot(dx, dy), np.arctan2(dy * h / w, dx)
    out = []
    for k in range(3):
        rng = np.random.default_rng(97 + k)
        n = 190
        amp = rng.uniform(0, 1, n) ** 5
        start = rng.uniform(0.5, 0.95, n) + 0.12 * k
        i = np.floor((a / math.tau + 0.5) * n).astype(int) % n
        f_ = (a / math.tau + 0.5) * n % 1
        thin = np.clip(1 - np.abs(f_ - 0.5) * 2, 0, 1)
        light = amp[i] * np.clip((r - start[i]) / 0.25, 0, 1) * thin ** 1.5
        core = np.clip(light * 2.2 - 1.1, 0, 1)
        dark = 0.9 * np.clip((r - 0.45 - 0.1 * k) / 0.7, 0, 1) ** 1.3
        lum = np.clip(core + 0.8 * light * (1 - core), 0, 1)
        al = lum + dark * (1 - lum)
        rgb = core[..., None] * CI._rgb(HOT) + (0.8 * light * (1 - core))[..., None] * CI._rgb(GLOW) + (dark * (1 - lum))[..., None] * CI._rgb(VOID)
        out.append(CS._rgba(rgb / np.maximum(al, 1e-3)[..., None], al))
    return out


def slit_frames(s=96, n=12):
    """A fenda no ar: um olho em pé, negro, de borda clara e quebrada; abre de um fio, segura e se fecha."""
    rng = np.random.default_rng(37)
    y, x = np.mgrid[0:s, 0:s] + 0.5
    v = (y - s / 2) / (s * 0.47)
    jag = np.interp(y[:, 0], np.linspace(0, s, 21), rng.uniform(-1, 1, 21))[:, None]
    jag2 = np.interp(y[:, 0], np.linspace(0, s, 13), rng.uniform(-1, 1, 13))[:, None]
    out = []
    for k in range(n):
        open_ = np.interp(k, [0, 1, 2, 5, 8, 10, 11], [0.03, 0.75, 1.0, 0.85, 0.35, 0.06, 0.0])
        prof = np.clip(1 - np.abs(v) ** 1.6, 0, 1)
        half = 12.0 * open_ * prof
        cx = s / 2 + jag * 2.6 * prof - 0.13 * (y - s / 2)              # um pouco inclinada: rasgo, não porta
        left, right = cx - half * (1 + 0.35 * jag), cx + half * (1 + 0.35 * jag2)
        inside = np.clip(np.minimum(x - left, right - x) + 0.5, 0, 1) * (np.abs(v) < 1)
        d = np.minimum(np.abs(x - left), np.abs(x - right))
        line_w = 0.5 + 0.45 * prof
        core = np.clip(1.25 - d / line_w, 0, 1) * (np.abs(v) < 0.98)
        halo = 0.6 * np.clip(1 - d / 4.5, 0, 1) ** 2.2 * (np.abs(v) < 0.98) * prof ** 0.4
        fade = 1.0 if k < 10 else (0.7, 0.25)[k - 10]
        lum = np.clip(core + halo * (1 - core), 0, 1) * fade
        dark = inside * (0.98 if k < 10 else 0.4)
        shade = 0.55 * np.clip(1 - np.clip(d - half * 0, 0, None) / 9, 0, 1) ** 1.5 * prof * fade      # o escuro em volta destaca o fio
        dark = np.maximum(dark, shade * (inside < 0.5))
        al = lum + dark * (1 - lum)
        rgb = (core * fade)[..., None] * CI._rgb(HOT) + (halo * (1 - core) * fade)[..., None] * CI._rgb(GLOW) \
            + (dark * (1 - lum))[..., None] * CI._rgb(VOID)
        out.append(CS._rgba(rgb / np.maximum(al, 1e-3)[..., None], al))
    return out


def strand_frames(s=32):
    """Fiapo comprido em pé (serve de risco no `along_path`): fino, torto, com uma falha; branco, a cor vem da camada."""
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    for k in range(4):
        rng = np.random.default_rng(130 + k)
        cx = s / 2 + np.interp(y[:, 0], np.linspace(0, s, 6), rng.uniform(-2.2, 2.2, 6))[:, None]
        u = y / s
        w = (1.5 + 0.7 * rng.random()) * np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1) ** 0.8 + 0.05
        a = np.clip(1.3 - np.abs(x - cx) / w, 0, 1)
        gap = rng.uniform(0.3, 0.75)
        a = a * np.clip(np.abs(u - gap) / 0.05, 0, 1)
        out.append(CS._rgba(np.ones((s, s, 3)), a))
    return out


def ribbon_frames(s=32, n=24):
    """A fita: duas pontas soltas de um laço desfeito, girando devagar enquanto cai; o avesso é mais escuro."""
    out = []
    for k in range(n):
        ph = k / n * math.tau * 2
        img = np.zeros((s, s, 4))
        ts = np.linspace(0, 1, 160)
        for tail, amp, off in ((0, 1.0, 0.0), (1, 0.75, 2.1)):
            for t in ts:
                a = ph + off + t * 4.4
                cx = s / 2 + (4.5 + 4.0 * t) * amp * math.sin(a) * (0.35 + t) * (1 if tail == 0 else -1)
                cy = 5 + (22 if tail == 0 else 16) * t
                face = math.cos(a)                                    # de frente ou de lado: a largura aparente
                w = 0.7 + 1.9 * abs(face)
                shade = 1.0 if face > 0 else 0.62
                shade *= 0.85 + 0.15 * math.sin(a * 2)
                for yy in range(int(cy - 1), int(cy + 2)):
                    for xx in range(int(cx - w - 1), int(cx + w + 2)):
                        if 0 <= xx < s and 0 <= yy < s:
                            cov = np.clip(w + 0.5 - abs(xx + 0.5 - cx), 0, 1) * np.clip(1.1 - abs(yy + 0.5 - cy), 0, 1)
                            if cov > img[yy, xx, 3]:
                                edge = 1.18 if abs(xx + 0.5 - cx) > w - 1.0 else 1.0
                                img[yy, xx] = [min(1, shade * edge)] * 3 + [cov]
        out.append(CS._rgba(img[..., :3], np.where(img[..., 3] > 0.35, 1.0, 0.0)))
    return out


def rag_texture(w=64, h=16):
    """Fita de pano rasgado: miolo cheio, beira comida (u ao longo, v na largura)."""
    nz = CS._noise2(h, w, 51, 5)
    v = np.abs((np.arange(h) + 0.5)[:, None] / h * 2 - 1)
    a = np.clip((1.05 - v - 0.55 * nz) / 0.2, 0, 1)
    return CS._rgba(np.full((h, w, 3), 0.95), a)


def split_map(half=4.0):
    """O chão rachado no sentido da separação: um talho comprido na frente-trás e ramos para os lados."""
    rng = np.random.default_rng(59)

    def draw(d, px, c):
        for a, r in ((0.0, half * 0.92), (math.pi, half * 0.97)):
            for _ in range(2):
                CI._jagged(d, rng, a + rng.normal(0, 0.12), 0.0, r * rng.uniform(0.6, 1), 0.13, px, c)
        for a in np.arange(0.35, math.tau, 0.52):
            CI._jagged(d, rng, a + rng.normal(0, 0.12), rng.uniform(0.2, 0.6), half * rng.uniform(0.3, 0.8), rng.uniform(0.05, 0.1), px, c)
    return _map(int(half * 2 * 24), half, draw)


def textures():
    return {"rite_slit": slit_frames(), "rite_strand": strand_frames(), "rite_ribbon": ribbon_frames()}


def world_textures():
    pool, rim = pool_textures()
    iris, iris_edge = iris_textures()
    thorns, thorn_edge = thorn_textures()
    out = {"fx/rite_pool": pool, "fx/rite_pool_rim": rim, "fx/rite_iris": iris, "fx/rite_iris_edge": iris_edge,
           "fx/rite_thorns": thorns, "fx/rite_thorns_edge": thorn_edge, "fx/rite_rag": rag_texture()}
    out.update(_crack_pair("rite_cracks", _radial_cracks(3.4, 0.55, (1.2, 3.3), (0.05, 0.12), 11, gap=(0.14, 0.42))))
    out.update(_crack_pair("rite_burst", _radial_cracks(4.0, 0.7, (1.8, 3.9), (0.05, 0.13), 23, gap=(0.1, 0.34))))
    out.update(_crack_pair("rite_star", _radial_cracks(1.9, 0.03, (0.7, 1.8), (0.06, 0.12), 31, gap=(0.35, 0.8), n=96)))
    out.update(_crack_pair("rite_split", split_map()))
    out.update({f"fx/rite_scream_{i}": im for i, im in enumerate(scream_frames())})
    return out


# ================================================================================================== nos mobs


def _check(what, got, want):
    if got != want:
        raise ValueError(f"{what}: o JSON diz {got} e o efeito {want}")


def _cue(tick, ident, **kw):
    return {"tick": tick, "id": ident, **kw}


CLAW, SWORD, HEAD = ({"anchor": "bone", "bone": b, "offset": o} for b, o in (
    (CS.CLAW_BONE, CS.CLAW_TIP), ("shade_sword", CS.SHADE_TIP), ("shade_head", [0, 0, 0])))


def apply_champion(data):
    """As trocas de fase e o fim no JSON do campeão. O som do efeito é a matéria (pedra, ar, vidro, aço); a voz e o corpo são os
    `mob_fallen_champion_*` da reforma dos sons, que tocam por cima quando estiverem instalados."""
    boss = data["model"]["boss"]
    two, three = boss["phases"]
    _check("possessão", (two["transition_ticks"], two["burst_tick"], two["push_radius"]), (P["length"], P["snap"], CONST["push"]))
    _check("vão", (three["transition_ticks"], three["burst_tick"], three["shade_spawn"]["tick"]), (V["length"], V["rip"], V["split"]))
    back = [-CONST["behind"], 0, 0]
    two["fx"] = [
        _cue(P["open"], "champion_possess_rise", offset=back),
        _cue(P["tear"], "champion_shade_trail", **CLAW),
        _cue(P["dig"][1], "champion_shade_trail", **SWORD),
        _cue(P["dig"][1], "champion_shade_trail", **HEAD),
        _cue(P["snap"] - 3, "champion_possess_snap"),
    ]
    three["fx"] = [
        _cue(V["strain"], "champion_void_strain"),
        _cue(V["rip"], "champion_void_rip"),
        _cue(V["rip"], "champion_shade_trail", **CLAW),
        _cue(V["rip"], "champion_shade_trail", **SWORD),
        _cue(V["rip"], "champion_shade_trail", **HEAD),
    ]
    for ph in (two, three):
        ph.pop("burst_particles", None)
    end = boss["defeat"]
    end.pop("particles", None)
    end["fx"] = [
        _cue(E["plant"], "champion_kneel_plant", anchor="bone", bone="sword", offset=CS.CHAMPION_TIP, cancel=False),
        _cue(E["knees"], "champion_kneel_fall"),
        _cue(E["ribbon"], "champion_kneel_rest", follow=True, cancel=False),
    ]
    return data


def apply_shade(data):
    """A saída da sombra no JSON dela."""
    m = data["model"]["boss"]["minion"]
    _check("arrancada", (m["vanish_anim"], m["vanish_ticks"]), ("torn", T["length"]))
    m.pop("vanish_particles", None)
    m["vanish_fx"] = [
        _cue(T["hook"] - 2, "champion_torn_pull"),
        _cue(T["pulls"][0], "champion_shade_trail", **CLAW),
        _cue(T["pulls"][0], "champion_shade_trail", **SWORD),
        _cue(T["rip"], "champion_torn_rip"),
    ]
    return data
