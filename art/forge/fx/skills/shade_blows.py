"""Os golpes da sombra do Campeão (`shade_blows`), R5 parte 2, efeito 10 da reforma (docs/CAMPEAO_REFORMA.md; ficha em
`art/forge/fichas/skill_shade_blows.md`): talho, mordida, mergulho, garra, grito, varrida, a marca do Eco, o atordoamento e o
despertar.

Uma ideia só amarra tudo: **a sombra dela chega antes dela**. Ela não projeta sombra; o que se arrasta no chão é o golpe que ainda não
veio, com a forma, o alcance e o arco exatos dele (lâmina, dedos, farrapos, boca). Quando a sombra completa o desenho, o corpo a
alcança. É o aviso e é a história: o Eco é o mesmo gesto, fora de hora.

As áreas saem de CONST e `apply_shade` as confere com o `hits` do JSON: o desenho no chão é a área do dano. As texturas moram em
`_shade_blows_tex.py`."""
from __future__ import annotations

import math

from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, column, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    # tick do impacto, borda da área (blocos do meio do corpo, ver `area`) e arco (graus) de cada golpe (champion_shade.py)
    "cleave": {"hit": 22, "reach": 3.6, "arc": 150, "from": 4},
    "bite": {"hit": 20, "reach": 2.6, "arc": 90, "from": 5},
    "claw": {"hit": 14, "reach": 4.6, "arc": 60, "from": 2},
    "scream": {"hit": 17, "reach": 4.2, "arc": 360, "from": 2},
    "sweep": {"hit": 17, "reach": 4.0, "arc": 300, "from": 3, "window": 4},
    "dive": {"line": 5, "lock": 11, "dash": 14, "end": 18, "cut": 18},
    "stun": 30,
    "emerge": {"length": 30, "cry": 17},
    "echo": 12,              # do travamento do Eco ao impacto dela (12 ou 13 ticks nos dois combos)
}
MARGIN = 1.06                # a textura passa um pouco do alcance, para a borda caber inteira
WHITE, HOT, GLOW, DEEP, VOID = CI.WHITE, CI.EDGE_HOT, CI.GLOW, CI.DEEP, CI.VOID
SPARK, WISP, DUST = CS.SPARK, CS.WISP, CR.DUST
CHIP, SHARD, SLIT, STRAND = CR.CHIP, CR.SHARD, CR.SLIT, CR.STREAK_SPRITE
PLAIN = "oldstories:iai_white"
BLACK_GLASS = [[0, "#4a2a63"], [1, "#0f0815"]]
_steps = CI._steps


def fx():
    return [cleave_shadow(), cleave_fall(), bite_shadow(), bite_take(), claw_shadow(), claw_snatch(), claw_grab(), scream_draw(),
            scream_burst(), rags_shadow(), rags_lash(), dive_gather(), dive_body(), dive_land(), echo_mark(), reel_hit(), reel_stun(),
            emerge()]


# ================================================================================================== peças comuns


def _sound(f, name, at, volume, pitch=1.0, pitch_var=0.05):
    f.sound(f"som_{name}", at=at, sound=f"oldstories:fx.shade_{name}", volume=volume, pitch=pitch, pitch_var=pitch_var, source="hostile")


def _shadow(ident, name, kind, creep, volume=0.9, after=5):
    """A sombra do golpe no chão. `creep`: [(tick, fração do alcance)] do avanço; o limite do golpe já aparece, fraco, no começo."""
    k = CONST[kind]
    h = k["hit"] - k["from"]
    L = h + after
    R = k["reach"] * MARGIN
    f = Fx(ident, name=name, radius=1.0, length=L + 1, turn=True)
    m = {"map": "forward", "tile": R}
    f.decal("limite", at=(0, h + 2), essential=True, search=2, lift=0.012, subdiv=2, radius=R, edge={"noise": 0, "scale": 1, "soft": 0.02},
            passes=[{**m, "texture": f"oldstories:shade_{kind}_limit", "blend": "additive", "color": WHITE,
                     "alpha": _steps(h + 2, [(0, 0), (3, 0.42), (h - 4, 0.6), (h - 1, 1), (h + 2, 0)])}])
    f.decal("sombra", at=(0, L), essential=True, search=2, lift=0.02, subdiv=2, radius=_steps(L, [(t, r * R) for t, r in creep] + [(L, R)]),
            edge={"noise": 0.06, "scale": 0.7, "soft": 0.18},
            passes=[{**m, "texture": f"oldstories:shade_{kind}", "color": VOID, "alpha": _steps(L, [(0, 0.5), (3, 0.94), (h + 1, 0.94), (L, 0)])},
                    {**m, "texture": f"oldstories:shade_{kind}_edge", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 0.15), (3, 0.4), (h - 3, 0.55), (h - 1, 1), (h + 1, 1), (L, 0)])}])
    if volume:
        _sound(f, "creep", 0, volume)
    return f


def _amount(at, n):
    return {"rate": n} if isinstance(at, tuple) else {"burst": n}


def _chips(f, at, n, r, up=(0.12, 0.28), arc=360):
    """Lascas da própria pedra do chão."""
    f.particle("lascas", at=at, burst=n, sprite=CHIP, frames="random", shape=ring(r, arc=arc), offset=(0, 0.1, 0), life=(12, 22), dir="up",
               speed=up, spread=0.5, gravity=0.045, drag=0.96, collide=True, roll=True, spin=(-0.3, 0.3), size=[[0, 0.11], [1, 0.08]],
               size_var=0.5, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [0.8, 1], [1, 0]])


def _dust(f, name, at, n, shape, dir_="out", speed=(0.08, 0.2), size=0.75, offset=(0, 0.12, 0)):
    f.particle(name, at=at, sprite=DUST, frames="random", shape=shape, offset=offset, life=(14, 24), dir=dir_, speed=speed, spread=0.35,
               drag=0.86, size=[[0, 0.25], [1, size]], size_var=0.35, color="#cfc4d6", ground_tint=0.8, alpha=smooth([[0, 0.5], [1, 0]]),
               **_amount(at, n))


def _smoke(f, name, at, n, shape, dir_="out", speed=(0.08, 0.24), offset=(0, 0.6, 0), size=(0.25, 0.8), life=(9, 16), **kw):
    f.particle(name, at=at, sprite=WISP, frames="random", shape=shape, offset=offset, life=life, dir=dir_, speed=speed, drag=0.86,
               size=[[0, size[0]], [1, size[1]]], size_var=0.3, color=[[0, "#3d1c53"], [1, "#0f0815"]], alpha=smooth([[0, 0.75], [1, 0]]),
               **_amount(at, n), **kw)


def _glass(f, name, at, n, shape, dir_, speed, offset=(0, 0, 0), size=(0.22, 0.12), life=(10, 18), color=None, **kw):
    """Cacos negros: o que ela é quando para de ser fumaça."""
    p = {"spread": 0.35, "gravity": 0.035, "drag": 0.94, "collide": True, **kw}
    f.particle(name, at=at, sprite=SHARD, frames="random", shape=shape, offset=offset, life=life, dir=dir_, speed=speed, roll=True,
               spin=(-0.35, 0.35), size=[[0, size[0]], [1, size[1]]], size_var=0.5, color=color or BLACK_GLASS,
               alpha=[[0, 1], [0.75, 1], [1, 0]], **_amount(at, n), **p)


def _sparks(f, name, at, n, shape, dir_, speed, offset=(0, 0, 0), life=(7, 13), size=0.1, **kw):
    f.particle(name, at=at, sprite=SPARK, frames="random", blend="additive", shape=shape, offset=offset, life=life, dir=dir_, speed=speed,
               size=[[0, size], [1, 0.03]], size_var=0.35, color=[[0, WHITE], [0.35, HOT], [1, GLOW]], alpha=[[0, 1], [0.6, 0.9], [1, 0]],
               **_amount(at, n), **{"drag": 0.88, **kw})


# ================================================================================================== talho


def cleave_shadow():
    """A espada dela no chão antes de descer: línguas largas que se abrem em leque na frente até o limite do talho."""
    return _shadow("shade_cleave_shadow", "Sombra: o talho no chão", "cleave", [(0, 0.12), (6, 0.42), (12, 0.72), (16, 0.98)])


def cleave_fall():
    """O talho chega: o chão racha no leque inteiro e a sombra que estava deitada salta em pé, em cacos."""
    k = CONST["cleave"]
    L, R, arc = 34, k["reach"] * MARGIN, k["arc"]
    f = Fx("shade_cleave_fall", name="Sombra: o talho cai", radius=1.0, length=L)
    m = {"map": "forward", "tile": R}
    f.decal("racha", at=(0, L), essential=True, search=2, lift=0.016, subdiv=2, radius=_steps(L, [(0, 0.6 * R), (2, R), (L, R)]),
            edge={"noise": 0.05, "scale": 2, "soft": 0.3},
            passes=[{**m, "texture": "oldstories:shade_cracks_dark", "color": VOID, "alpha": _steps(L, [(0, 0.95), (18, 0.85), (L, 0)])},
                    {**m, "texture": "oldstories:shade_cracks", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 1), (5, 0.7), (14, 0.2), (20, 0), (L, 0)])}])
    _glass(f, "cacos", 0, 30, ring(1.7, arc=arc), "up", (0.14, 0.36), offset=(0, 0.1, 0), size=(0.26, 0.14), life=(12, 22), essential=True)
    _chips(f, 0, 18, 1.9, arc=arc)
    _dust(f, "poeira", 0, 26, ring(1.6, arc=arc), speed=(0.1, 0.24))
    _smoke(f, "negro", 0, 14, ring(1.3, arc=arc), speed=(0.12, 0.3))
    f.camera_shake("peso", at=(0, 9), range=(4, 12), freq=9, roll=0.3, intensity=smooth([[0, 1.5], [1, 0]]))
    _sound(f, "cleave_fall", 0, 1.1)
    return f


# ================================================================================================== mordida


def bite_shadow():
    """Uma boca aberta no chão, os dentes virados para dentro; no golpe ela se fecha."""
    k = CONST["bite"]
    h = k["hit"] - k["from"]
    L, R = h + 6, k["reach"] * MARGIN
    f = Fx("shade_bite_shadow", name="Sombra: a boca no chão", radius=1.0, length=L + 1, turn=True)
    m = {"map": "forward", "tile": R}
    f.decal("limite", at=(0, h + 2), essential=True, search=2, lift=0.012, subdiv=2, radius=R, edge={"noise": 0, "scale": 1, "soft": 0.02},
            passes=[{**m, "texture": "oldstories:shade_bite_limit", "blend": "additive", "color": WHITE,
                     "alpha": _steps(h + 2, [(0, 0), (3, 0.42), (h - 4, 0.6), (h - 1, 1), (h + 2, 0)])}])
    for i, (tex, a) in enumerate((("open", [(0, 0), (4, 1), (h - 2, 1), (h - 1, 0), (L, 0)]),
                                  ("shut", [(0, 0), (h - 2, 0), (h - 1, 1), (h + 1, 1), (L, 0)]))):
        curve = _steps(L, a)
        f.decal(f"boca_{tex}", at=(0, L), essential=True, search=2, subdiv=2, lift=0.018 + 0.004 * i,
                edge={"noise": 0.04, "scale": 0.7, "soft": 0.15}, radius=_steps(L, [(0, 0.35 * R), (7, R), (L, R)]),
                passes=[{**m, "texture": f"oldstories:shade_bite_{tex}", "color": VOID, "alpha": [[t, 0.94 * v] for t, v in curve]},
                        {**m, "texture": f"oldstories:shade_bite_{tex}_edge", "blend": "additive", "color": WHITE,
                         "alpha": [[t, (0.6, 1.0)[i] * v] for t, v in curve]}])
    # os dentes também se levantam: quem está dentro da boca não vê o próprio pé. Uma fileira entre você e ela, a outra às suas costas.
    # Pretos, com um fio claro só na quina: uma casca acesa em volta deles virava coroa roxa de desenho
    for i, (deg, r, top, lean) in enumerate(((-33, 1.12, 0.7, 0.3), (-11, 0.95, 1.0, 0.42), (9, 1.0, 0.66, 0.5), (30, 1.08, 0.92, 0.34),
                                             (-40, 2.26, 0.8, -0.36), (-15, 2.42, 1.0, -0.5), (12, 2.36, 0.7, -0.42), (38, 2.3, 0.95, -0.48))):
        a = math.radians(deg)
        c, z = math.cos(a), math.sin(a)
        side = 0.16 * (1 if i % 2 else -1)                              # um pouco torto, cada um para um lado
        late = (i * 3) % 4                                              # cada um sobe na sua hora
        rise = _steps(h + 4, [(0, 0.03), (late, 0.03), (late + 3, 0.6 * top), (h - 2, top), (h - 1, 0.8 * top), (h, 1.6 * top), (h + 4, 1.45 * top)])
        ax = (lean * c - side * z, 1.0, lean * z + side * c)
        f.mesh(f"dente{i + 1}", at=(0, h + 4), form="cone", essential=i < 4, segments=5, rings=7, offset=(r * c, -0.06, r * z), axis=ax, height=rise,
               radius=0.082 if i < 4 else 0.1, profile=[[0, 0.75], [0.2, 1.0], [0.55, 0.62], [0.85, 0.2], [1, 0.02]], texture=PLAIN, blend="translucent",
               color="#0b0610", alpha=_steps(h + 4, [(0, 0), (late, 0), (late + 2, 1), (h + 1, 1), (h + 4, 0)]))
        if i < 6:
            f.mesh(f"dente_fio{i + 1}", at=(0, h + 4), form="cone", segments=3, rings=5, offset=(r * c - 0.05 * z, -0.06, r * z + 0.05 * c), axis=ax,
                   height=[[t, 1.02 * v] for t, v in rise], radius=0.015, profile=[[0, 0.2], [0.35, 1.0], [1, 0.1]], texture=PLAIN, blend="additive",
                   color=GLOW, alpha=_steps(h + 4, [(0, 0), (late + 1, 0), (late + 3, 0.24), (h - 2, 0.42), (h, 1), (h + 2, 0.4), (h + 4, 0)]))
    _sound(f, "creep", 0, 0.7, pitch=1.12)
    return f


def bite_take():
    """O que ela arranca: fiapos claros saem da cabeça de quem foi mordido e correm para ela (a lembrança indo embora)."""
    f = Fx("shade_bite_take", name="Sombra: morde a memória", radius=1.0, length=26)
    f.particle("lembranca", at=(0, 5), rate=4, essential=True, sprite=STRAND, frames="random", roll=False, blend="additive",
               shape=sphere(0.28), offset=(0, 0.5, 0), life=(9, 15), dir="back", speed=(0.12, 0.26), spread=0.2, drag=0.97, gravity=-0.003,
               size=[[0, 0.12], [0.4, 0.3], [1, 0.12]], size_var=0.35, color=[[0, "#e6d6f7"], [0.6, "#b99bd6"], [1, DEEP]],
               alpha=smooth([[0, 0], [0.2, 0.75], [1, 0]]))
    _sparks(f, "restos", 0, 14, sphere(0.3), "back", (0.05, 0.2), offset=(0, 0.5, 0), life=(12, 22), size=0.09, drag=0.96, gravity=-0.002)
    _glass(f, "dentes", 0, 9, sphere(0.25), "away", (0.1, 0.24), offset=(0, 0.35, 0), size=(0.2, 0.1), life=(8, 14), essential=True)
    _smoke(f, "negro", 0, 7, sphere(0.2), dir_="away", speed=(0.05, 0.14), offset=(0, 0.35, 0), size=(0.18, 0.5))
    _sound(f, "bite_take", 0, 0.9)
    return f


# ================================================================================================== garra


def claw_shadow():
    """Quatro dedos compridos rastejam pelo chão, tortos, até o limite do golpe: dá para ver em quem vão fechar."""
    f = _shadow("shade_claw_shadow", "Sombra: os dedos no chão", "claw", [(0, 0.12), (4, 0.4), (8, 0.72), (11, 0.97)], volume=0.95)
    f.particle("arrasta", at=(1, 11), rate=4, sprite=DUST, frames="random", shape=disc(3.2, inner=1.0, arc=50), offset=(0, 0.05, 0),
               life=(8, 13), dir="out", speed=(0.03, 0.09), drag=0.9, size=[[0, 0.12], [1, 0.32]], size_var=0.3, color="#c4bacd",
               ground_tint=0.8, alpha=smooth([[0, 0], [0.3, 0.45], [1, 0]]))
    return f


def claw_snatch():
    """Os dedos de sombra saem da mão dela, compridos demais: quatro cordas negras de ponta em gancho voam o alcance inteiro em 2 ticks, fecham e
    voltam puxando. Preso ao osso da garra: quando o corpo dá o tranco, elas vão junto."""
    reach, L = CONST["claw"]["reach"], 11
    f = Fx("shade_claw_snatch", name="Sombra: a garra dispara", radius=1.0, length=L + 6)
    out = [(0, 0.3), (2, reach * 0.88), (4, reach * 0.86), (6, reach * 0.5), (L, 0.2)]
    for i, (deg, drop) in enumerate(((5, -0.56), (13, -0.44), (23, -0.48), (32, -0.6))):    # da mão esquerda, alta, para o peito de quem está na frente
        a = math.radians(deg)
        ax = {"axis": (math.cos(a), drop, math.sin(a)), "at": (0, L)}
        rope = {**ax, "form": "cylinder", "segments": 5, "rings": 10, "height": _steps(L, out), "sway": {"amp": 0.04, "freq": 2.4, "speed": 2.2}}
        f.mesh(f"dedo{i + 1}", essential=True, radius=_steps(L, [(0, 0.05), (2, 0.04), (4, 0.03), (L, 0.02)]), texture=PLAIN,
               blend="translucent", color=VOID, alpha=_steps(L, [(0, 0.98), (L - 2, 0.95), (L, 0)]), **rope)
        f.mesh(f"fio{i + 1}", radius=_steps(L, [(0, 0.06), (2, 0.05), (L, 0.03)]), texture=PLAIN, blend="additive", color=GLOW,
               alpha=_steps(L, [(0, 0.05), (1, 0.09), (3, 0.05), (L, 0)]), **rope)
        f.mesh(f"gancho{i + 1}", essential=True, form="cone", segments=6, rings=5, height=0.55, lean=(0.0, -0.3 if deg > 0 else 0.3),
               along=_steps(L, [(t, v - 0.1) for t, v in out]), radius=0.11, profile=[[0, 1], [1, 0.05]], texture=PLAIN, blend="translucent",
               color="#12091a", alpha=_steps(L, [(0, 0), (1, 1), (L - 2, 1), (L, 0)]), **ax)
    _smoke(f, "rasgo", (0, 3), 7, cone(38, 2.6), dir_="forward", speed=(0.12, 0.3), offset=(0, 0, 0), size=(0.14, 0.45), life=(7, 12), spread=0.3)
    f.camera_shake("tranco", at=(4, 11), range=(3, 9), freq=8, roll=0.3, intensity=smooth([[0, 0.9], [1, 0]]))
    _sound(f, "snatch", 0, 1.05)
    return f


def claw_grab():
    """Agarrou: três tiras de pano negro fecham no peito e se partem, e tudo aponta para onde ela puxa."""
    f = Fx("shade_claw_grab", name="Sombra: agarrou", radius=1.0, length=22)
    for i, (y, lean, r, h) in enumerate(((0.12, 0.32, 0.8, 0.24), (-0.2, -0.26, 0.95, 0.3), (-0.5, 0.18, 0.85, 0.22))):
        s = {"at": (0, 6), "form": "cylinder", "segments": 20, "rings": 2, "axis": (lean, 1.0, -lean * 0.7), "offset": (0, y, 0), "height": h,
             "spin": 0.5 - 0.35 * i, "ripple": {"amp": 0.05, "lobes": 3, "speed": 0.6}, "radius": _steps(6, [(0, r), (2, 0.42), (6, 0.36)])}
        f.mesh(f"tira{i + 1}", essential=i == 0, texture="oldstories:shade_strap", repeat=(2, 1), blend="translucent", color="#0b0610",
               alpha=_steps(6, [(0, 0.7), (1, 1), (5, 1), (6, 0)]), **s)
        f.mesh(f"gume{i + 1}", texture="oldstories:shade_strap_edge", repeat=(2, 1), blend="additive", color=WHITE,
               alpha=_steps(6, [(0, 0.3), (2, 1), (4, 0.4), (6, 0)]), **s)
    _glass(f, "cacos", 4, 14, sphere(0.4), "away", (0.08, 0.2), size=(0.17, 0.08), life=(9, 16))
    _smoke(f, "puxa", (1, 6), 8, sphere(0.35), dir_="back", speed=(0.2, 0.42), offset=(0, 0, 0), size=(0.2, 0.5), life=(8, 13), essential=True)
    _sparks(f, "faisca", 0, 10, sphere(0.3), "away", (0.1, 0.24), life=(6, 12))
    _dust(f, "chao", 0, 12, ring(0.4), dir_="back", offset=(0, -1.0, 0), size=0.55)
    return f


# ================================================================================================== grito


def scream_draw():
    """O fôlego: a sombra dela cobre a roda inteira de uma vez e é chupada de volta para baixo dela, junto com o ar e a poeira.
    Quem está dentro da borda clara vai ser empurrado."""
    h = CONST["scream"]["hit"] - CONST["scream"]["from"]
    f = _shadow("shade_scream_draw", "Sombra: o fôlego do grito", "scream",
                [(0, 0.35), (4, 1.0), (7, 0.92), (h - 1, 0.24), (h, 0.24), (h + 1, 1.0)], volume=0, after=8)
    f.particle("poeira", at=(2, h - 3), rate=[[0, 4], [1, 14]], essential=True, sprite=DUST, frames="random", shape=ring(3.2, height=0.2),
               offset=(0, 0.06, 0), life=(8, 11), dir="in", speed=(0.18, 0.3), drag=1.0, size=[[0, 0.1], [0.6, 0.26], [1, 0.1]], size_var=0.3,
               color="#c4bacd", ground_tint=0.8, alpha=smooth([[0, 0], [0.4, 0.6], [1, 0.1]]))
    f.particle("ar", at=(2, h - 3), rate=[[0, 3], [1, 14]], sprite=SPARK, frames="random", blend="additive", shape=sphere(2.8, inner=2.2),
               offset=(0, 1.7, 0), life=(7, 10), dir="in", speed=(0.22, 0.32), drag=1.0, size=[[0, 0.05], [0.7, 0.12], [1, 0.05]], size_var=0.4,
               color=[[0, CS.VIOLET], [0.7, GLOW], [1, HOT]], alpha=smooth([[0, 0], [0.4, 0.6], [1, 1]]))
    f.particle("bruma", at=(2, h - 3), rate=[[0, 1], [1, 6]], sprite=WISP, frames="random", shape=sphere(2.6, inner=2.0), offset=(0, 1.6, 0),
               life=(8, 11), dir="in", speed=(0.18, 0.26), drag=1.0, size=[[0, 0.7], [1, 0.15]], size_var=0.3,
               color=[[0, "#1c0e27"], [1, "#4a2363"]], alpha=smooth([[0, 0], [0.4, 0.5], [1, 0.8]]))
    _sound(f, "inhale", 0, 1.1, pitch_var=0.0)
    return f


def scream_burst():
    """O grito que não se ouve, só se sente: três coroas de lascas negras de ponta clara varrem a roda em alturas diferentes, o chão
    ondula junto e os farrapos dela voam para fora."""
    R = CONST["scream"]["reach"]
    f = Fx("shade_scream_burst", name="Sombra: o grito", radius=1.0, length=34)
    for i, (y, t, n, r) in enumerate(((1.75, 0, 6, 1.0), (0.45, 1, 6, 0.96), (2.9, 1, 5, 0.75))):
        s = {"form": "ring", "segments": 64, "rings": 3, "offset": (0, y, 0), "at": (t, t + n), "ripple": {"amp": 0.05, "lobes": 9, "speed": 0.8},
             "inner": 0.4, "spin": (0.05, -0.07, 0.09)[i], "axis": ((0.22, 1.0, 0.12), (-0.18, 1.0, 0.1), (0.1, 1.0, -0.34))[i], "radius": _steps(n, [(0, 0.6), (2, R * r * 0.72), (n, R * r * 1.04)])}
        f.mesh(f"casca{i + 1}", essential=i == 0, texture="oldstories:shade_howl", repeat=(2, 1), blend="translucent", color=VOID,
               alpha=_steps(n, [(0, 1), (4, 0.9), (n, 0)]), **s)
        f.mesh(f"beira{i + 1}", texture="oldstories:shade_howl_edge", repeat=(2, 1), blend="additive", color=WHITE,
               alpha=_steps(n, [(0, 1), (3, 0.9), (n, 0)]), **s)
    wall = {"at": (0, 5), "form": "cylinder", "segments": 48, "rings": 4, "offset": (0, 0.05, 0), "repeat": (3, 1), "spin": 0.04,
            "radius": _steps(5, [(0, 0.6), (2, R * 0.72), (5, R)]), "height": _steps(5, [(0, 1.2), (2, 2.6), (5, 2.2)]), "profile": [[0, 1.0], [1, 0.86]],
            "ripple": {"amp": 0.04, "lobes": 7, "speed": 0.9}}
    f.mesh("parede", essential=True, texture="oldstories:shade_gale", blend="translucent", color=VOID, alpha=_steps(5, [(0, 0.9), (3, 0.7), (5, 0)]), **wall)
    f.mesh("parede_fio", texture="oldstories:shade_gale_edge", blend="additive", color=WHITE, alpha=_steps(5, [(0, 0.6), (3, 0.35), (5, 0)]), **wall)
    f.ground_wave("chao", at=0, essential=True, mode="ring", speed=0.95, start=1.0, length=R, search=2, life=6,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.3, edge=0.5, jitter=0.6, tilt=0.4)
    _glass(f, "farrapos", 0, 30, column(0.5, 2.2), "out", (0.2, 0.46), offset=(0, 0.8, 0), size=(0.24, 0.12), essential=True, spread=0.2,
           gravity=0.012, drag=0.9)
    _smoke(f, "sopro", 0, 26, column(0.5, 2.0), speed=(0.25, 0.5), offset=(0, 0.8, 0), size=(0.35, 1.0))
    _dust(f, "poeira", 0, 34, ring(1.0), speed=(0.16, 0.34), size=0.95)
    for i in range(2):
        f.screen(f"grito{i + 1}", at=(i * 2, i * 2 + 2), range=(3.5, 8), vignette=1.0, texture=f"oldstories:rite_scream_{i + 1}", color=WHITE,
                 flash=True, alpha=[[0, (0.7, 0.45)[i]], [1, (0.5, 0.05)[i]]])
    f.camera_shake("empurra", at=(0, 12), range=(4, 11), freq=10, roll=0.5, intensity=smooth([[0, 2.0], [0.3, 0.9], [1, 0]]))
    _sound(f, "burst", 0, 1.3)
    return f


# ================================================================================================== varrida


def rags_shadow():
    """Os farrapos dela se espalham pelo chão em volta, em leque de 300 graus; o vão que fica livre nas costas é a saída."""
    return _shadow("shade_rags_shadow", "Sombra: os farrapos no chão", "sweep", [(0, 0.18), (5, 0.5), (10, 0.82), (13, 0.99)], after=8)


def rags_lash():
    """A varrida: três voltas de pano rasgado, uma por altura, giram da direita para a esquerda atrás uma da outra e levantam a poeira do
    arco por onde passam."""
    k = CONST["sweep"]
    n, R = k["window"] + 3, k["reach"]
    w = math.radians(k["arc"]) / (k["window"] + 1)
    f = Fx("shade_rags_lash", name="Sombra: a varrida", radius=1.0, length=30)
    for i, (y, h, r, lag) in enumerate(((0.12, 0.95, 1.0, 0), (0.75, 1.0, 0.82, 1), (1.5, 0.9, 0.6, 1))):
        s = {"form": "cylinder", "segments": 72, "rings": 3, "offset": (0, y, 0), "at": (lag, lag + n), "spin": -w * (1 - 0.06 * i), "height": h,
             "axis": ((0.05, 1.0, 0.06), (-0.12, 1.0, 0.04), (0.08, 1.0, -0.14))[i], "profile": [[0, 1.04], [0.5, 1.0], [1, 0.9]],
             "radius": _steps(n, [(0, R * r * 0.8), (2, R * r), (n, R * r * 1.02)]), "ripple": {"amp": 0.05, "lobes": 6, "speed": 0.9}}
        f.mesh(f"pano{i + 1}", essential=i < 2, texture="oldstories:shade_lash", blend="translucent", color="#0b0610",
               alpha=_steps(n, [(0, 0.7), (1, 1), (n - 2, 1), (n, 0)]), **s)
        f.mesh(f"beira{i + 1}", texture="oldstories:shade_lash_edge", blend="additive", color=WHITE,
               alpha=_steps(n, [(0, 0.6), (1, 1), (n - 2, 0.7), (n, 0)]), **s)
    for i in range(5):                                      # a poeira sobe na ordem em que o pano passa: direita, frente, esquerda
        a = math.radians(120 - 60 * i)
        x, z = math.cos(a), math.sin(a)
        _dust(f, f"varre{i + 1}", i, 9, sphere(0.5), dir_="up", speed=(0.03, 0.1), offset=(1.9 * x, 0.15, 1.9 * z))
        _glass(f, f"fiapo{i + 1}", i, 5, sphere(0.4), "out", (0.08, 0.22), offset=(2.2 * x, 0.7, 2.2 * z), size=(0.2, 0.1), life=(9, 16))
    _chips(f, 1, 14, 2.0, up=(0.08, 0.2))
    f.camera_shake("passa", at=(0, 9), range=(3, 9), freq=9, roll=0.5, intensity=smooth([[0, 1.0], [1, 0]]))
    _sound(f, "lash", 0, 1.15)
    return f


# ================================================================================================== mergulho


def dive_gather():
    """No alto, antes de cair: a fumaça em volta sobe para a lâmina dela, e o fio acende inteiro quando a linha trava."""
    d = CONST["dive"]
    L, lock = d["dash"] - 3, d["lock"] - 3
    f = Fx("shade_dive_gather", name="Sombra: o mergulho arma", radius=1.0, length=L + 6)
    f.particle("junta", at=(0, L - 3), rate=[[0, 4], [1, 12]], essential=True, sprite=WISP, frames="random", shape=sphere(1.5, inner=1.0),
               life=(6, 9), dir="in", speed=(0.12, 0.2), drag=1.0, size=[[0, 0.5], [1, 0.12]], size_var=0.3, color=[[0, "#1c0e27"], [1, "#54286f"]],
               alpha=smooth([[0, 0], [0.4, 0.6], [1, 0.9]]))
    grow = _steps(L, [(0, 0.0), (lock, 1.0), (L, 1.0)])
    f.blade("fio_negro", at=(0, L), line=0.5, inner=0.15, outer=1.06, lift=0.06, grow=grow, color=VOID,
            alpha=_steps(L, [(0, 0.3), (lock, 0.75), (L, 0)]), texture="oldstories:shade_wire_dark")
    f.blade("fio", at=(0, L), essential=True, line=0.16, inner=0.2, outer=1.04, lift=0.12, grow=grow, color=HOT,
            alpha=_steps(L, [(0, 0.4), (lock - 1, 0.7), (lock, 1), (L - 1, 0.8), (L, 0)]), texture="oldstories:shade_wire", blend="additive")
    _sparks(f, "estala", lock, 9, sphere(0.15), "away", (0.08, 0.2), life=(5, 9), size=0.13)
    return f


def dive_body():
    """O corpo dela vira o projétil: três panos negros longos esticados atrás, cacos e fiapos ficando no caminho."""
    d = CONST["dive"]
    n = d["end"] - d["dash"] + 5
    f = Fx("shade_dive_body", name="Sombra: o mergulho", radius=1.0, length=n + 14)
    for i, (y, z, w, age) in enumerate(((1.4, 0.0, 0.95, 7), (1.0, -0.45, 0.55, 6), (1.8, 0.4, 0.5, 6))):
        f.ribbon(f"pano{i + 1}", at=(0, n), essential=i == 0, age=age, max_length=8.0, min_step=0.1, offset=(-0.2, y, z),
                 width=smooth([[0, 0.25 * w], [0.12, w], [0.6, 0.75 * w], [1, 0.1]]), color=[[0, "#120919"], [1, "#050208"]],
                 alpha=smooth([[0, 0.95], [0.5, 0.8], [1, 0]]), texture="oldstories:rite_rag", uv_length=2.2)
        f.ribbon(f"beira{i + 1}", at=(0, n), age=age - 2, max_length=6.0, min_step=0.1, offset=(-0.2, y + 0.3 * w, z),
                 width=smooth([[0, 0.03], [0.2, 0.12], [1, 0.02]]), color=[[0, HOT], [0.4, GLOW], [1, DEEP]], alpha=smooth([[0, 0.8], [1, 0]]),
                 texture=CS.STREAK, uv_length=1.2, blend="additive")
    path = {"along_path": True}
    _glass(f, "cacos", (0, n - 2), 9, sphere(0.7), None, None, offset=(0, 1.2, 0), size=(0.2, 0.1), spread=None, gravity=0.018, inherit=0.12, **path)
    _smoke(f, "fumo", (0, n - 1), 9, sphere(0.55), dir_=None, speed=None, offset=(0, 1.2, 0), size=(0.35, 0.95), life=(10, 18), inherit=0.1, **path)
    f.particle("poeira", at=(1, n - 1), rate=10, inherit=0.08, sprite=DUST, frames="random", shape=disc(0.6), offset=(0, 0.1, 0), life=(12, 20),
               dir="up", speed=(0.02, 0.08), drag=0.9, size=[[0, 0.2], [1, 0.7]], size_var=0.3, color="#cfc4d6", ground_tint=0.8,
               alpha=smooth([[0, 0.5], [1, 0]]), **path)
    _sound(f, "dive", 0, 1.15)
    return f


def dive_land():
    """O fim do mergulho: a lâmina raspa a pedra na frente dela, faíscas frias para a frente e o chão levantado em volta."""
    f = Fx("shade_dive_land", name="Sombra: o mergulho raspa", radius=1.0, length=26)
    f.ground_wave("cunha", at=0, essential=True, mode="ring", speed=1.2, start=0.8, length=2.0, search=2, life=5,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.4, edge=0.4, jitter=0.7, tilt=0.5)
    _sparks(f, "raspa", (0, 3), 9, sphere(0.35), "forward", (0.18, 0.42), offset=(1.1, 0.12, 0), life=(6, 12), essential=True, spread=0.35,
            drag=0.92, gravity=0.02, collide=True)
    _chips(f, 0, 16, 0.9, arc=170)
    _dust(f, "poeira", 0, 22, disc(0.8, arc=200), dir_="forward", speed=(0.1, 0.28), offset=(0.6, 0.12, 0), size=0.9)
    _smoke(f, "negro", 0, 10, sphere(0.5), dir_="forward", speed=(0.1, 0.26), offset=(0.4, 0.8, 0))
    f.camera_shake("raspa_chao", at=(0, 8), range=(3, 10), freq=12, roll=0.3, intensity=smooth([[0, 1.2], [1, 0]]))
    return f


# ================================================================================================== a marca do Eco


def echo_mark():
    """A sombra do golpe dele cai no chão onde você vai estar: um talho deitado, atravessado na sua frente, e um anel de lâminas que
    fecha nele. Quando fecha (12 ticks), a espada dela sai do chão."""
    H, L, R = CONST["echo"], 34, 2.1
    f = Fx("shade_echo_mark", name="Eco: a marca", radius=1.0, length=L)
    m = {"map": "forward", "tile": R}
    f.decal("talho", at=(0, L), essential=True, search=2, lift=0.02, subdiv=3, radius=_steps(L, [(0, 0.35), (4, R), (L, R)]),
            edge={"noise": 0.0, "scale": 1, "soft": 0.15},
            passes=[{**m, "texture": "oldstories:shade_gash", "color": VOID, "alpha": _steps(L, [(0, 0.4), (2, 0.95), (H + 10, 0.9), (L, 0)])},
                    {**m, "texture": "oldstories:shade_gash_edge", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 0.2), (3, 0.4), (H - 3, 0.6), (H - 1, 1), (H + 3, 0.8), (H + 12, 0), (L, 0)])}])
    iris = {"at": (0, H), "form": "ring", "segments": 48, "rings": 2, "inner": 0.55, "offset": (0, 0.04, 0), "spin": 0.09,
            "radius": _steps(H, [(0, 2.0), (H, 0.7)])}
    f.mesh("fecha", essential=True, texture="oldstories:rite_iris", blend="translucent", color=VOID,
           alpha=_steps(H, [(0, 0), (3, 0.8), (H - 1, 0.95), (H, 0.4)]), **iris)
    f.mesh("fecha_gume", texture="oldstories:rite_iris_edge", blend="additive", color=WHITE,
           alpha=_steps(H, [(0, 0), (3, 0.5), (H - 2, 1), (H, 1)]), **iris)
    # as pontas: quem está em cima da marca não olha para o próprio pé, então ela também cresce para dentro da vista, dos lados
    for i, deg in enumerate((146, -146, 38, -38)):
        c, z = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        top = (1.2, 1.1, 0.95, 1.05)[i]
        blade = {"at": (0, H + 5), "form": "cone", "segments": 4, "rings": 6, "offset": (1.3 * c, -0.05, 1.3 * z), "axis": (-0.34 * c, 1.0, -0.34 * z),
                 "height": _steps(H + 5, [(0, 0.05), (4, 0.6 * top), (H - 2, top), (H - 1, 0.85 * top), (H, 1.6 * top), (H + 5, 1.65 * top)]),
                 "profile": [[0, 0.55], [0.3, 1.0], [1, 0.04]], "texture": PLAIN}
        f.mesh(f"ponta{i + 1}", essential=i < 2, radius=0.065, blend="translucent", color="#0b0610",
               alpha=_steps(H + 5, [(0, 0), (2, 1), (H + 2, 1), (H + 5, 0)]), **blade)
        f.mesh(f"ponta_fio{i + 1}", radius=0.085, blend="additive", color=DEEP,
               alpha=_steps(H + 5, [(0, 0), (3, 0.1), (H - 2, 0.2), (H, 0.75), (H + 1, 0.2), (H + 5, 0)]), **blade)
    # sai do chão
    f.particle("corte", at=H, burst=1, essential=True, sprite=SLIT, frames="life", roll=False, shape=sphere(0.0), offset=(-0.85, 0.7, 0), life=(7, 7),
               size=[[0, 1.2], [0.2, 1.6], [1, 1.7]], color=WHITE, alpha=[[0, 1], [0.9, 1], [1, 0.5]])
    f.ground_wave("pedra", at=H, essential=True, mode="ring", speed=1.0, start=0.4, length=1.5, search=2, life=5,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.38, edge=0.5, jitter=0.7, tilt=0.45)
    _glass(f, "cacos", H, 16, ring(0.5), "up", (0.14, 0.34), offset=(0, 0.1, 0))
    _chips(f, H, 9, 0.6)
    _dust(f, "poeira", H, 14, ring(0.5), speed=(0.07, 0.18), size=0.6)
    _sound(f, "echo_mark", 0, 0.75)
    _sound(f, "echo_fall", H, 0.95)
    return f


# ================================================================================================== atordoada e desperta


def reel_hit():
    """O golpe forte pega nela: o contorno racha em vidro claro de um lado e o negro voa do outro."""
    f = Fx("shade_reel_hit", name="Sombra: o contorno racha", radius=1.0, length=26)
    f.particle("racha", at=0, burst=1, essential=True, sprite=SLIT, frames="life", roll=False, shape=sphere(0.0), offset=(0.3, 0.2, 0), life=(6, 6),
               size=[[0, 1.0], [1, 1.5]], color=WHITE, alpha=[[0, 1], [1, 0.4]])
    _glass(f, "vidro", 0, 26, sphere(0.4), "away", (0.12, 0.36), offset=(0.2, 0.1, 0), size=(0.2, 0.1), life=(12, 24), essential=True,
           spread=None, gravity=0.025, color=[[0, HOT], [0.3, "#b18fd0"], [1, "#5c4d6b"]])
    _smoke(f, "negro", 0, 18, column(0.4, 1.6), dir_="back", speed=(0.14, 0.36), offset=(-0.2, -0.8, 0), size=(0.35, 0.95), life=(10, 18),
           essential=True, spread=0.3)
    f.camera_shake("racha_seco", at=(0, 6), range=(3, 9), freq=12, intensity=[[0, 1.1], [1, 0]])
    _sound(f, "crack", 0, 1.1)
    return f


def reel_stun():
    """Pendurada: os fios que a movem aparecem frouxos por cima dela, balançando, e o que ela é escorre; no fim eles se esticam e a
    levantam. Enquanto os fios estão moles, ela está aberta."""
    L = CONST["stun"]
    tight = L - 6
    f = Fx("shade_reel_stun", name="Sombra: os fios frouxos", radius=1.0, length=L + 4)
    # um fio na nuca, um em cada mão: frouxos (cada um balança no seu passo) e, no fim, retos de uma vez
    for i, (y, z, lz, amp, freq) in enumerate(((2.55, 0.0, 0.02, 0.26, 1.3), (1.75, 0.75, -0.055, 0.34, 1.05), (1.7, -0.8, 0.06, 0.3, 1.2))):
        base = {"form": "cylinder", "segments": 5, "rings": 12, "offset": (-0.1, y, z), "lean": (0.0, lz), "height": 5.6 - y, "fade": (0.05, 0.55),
                "texture": PLAIN}
        for tag, at_, sway, glow in (("frouxo", (0, tight), {"amp": amp, "freq": freq, "speed": 0.3 + 0.07 * i}, 0.1),
                                     ("teso", (tight, L), {"amp": 0.02, "freq": 3.0, "speed": 2.6}, 0.2)):
            n = at_[1] - at_[0]
            f.mesh(f"{tag}{i + 1}", at=at_, essential=i == 0, sway=sway, radius=0.028, blend="translucent", color=VOID,
                   alpha=_steps(n, [(0, 0 if tag == "frouxo" else 1), (3, 0.95), (n - 1, 0.95), (n, 0 if tag == "teso" else 0.95)]), **base)
            f.mesh(f"brilho_{tag}{i + 1}", at=at_, sway=sway, radius=0.034, blend="additive", color=GLOW,
                   alpha=_steps(n, [(0, 0 if tag == "frouxo" else glow), (3, glow * 0.8), (n, 0.05)]), **base)
    f.particle("escorre", at=(2, tight), rate=2.6, essential=True, sprite=STRAND, frames="random", roll=False, shape=column(0.45, 1.2),
               offset=(0, 0.9, 0), life=(10, 16), dir="down", speed=(0.02, 0.05), gravity=0.006, drag=0.98, size=[[0, 0.2], [0.4, 0.5], [1, 0.3]],
               size_var=0.35, color="#0d0713", alpha=smooth([[0, 0], [0.2, 0.9], [1, 0]]))
    f.particle("pinga", at=(4, tight), rate=1.4, sprite=CS.DROP, frames="random", shape=disc(0.55), offset=(0, 1.0, 0), life=(14, 22), gravity=0.02,
               drag=0.98, collide=True, size=[[0, 0.1], [1, 0.07]], size_var=0.4, color="#150b1c", alpha=[[0, 1], [0.8, 1], [1, 0]])
    _sparks(f, "aperta", tight, 12, column(0.4, 1.6), "up", (0.1, 0.24), offset=(0, 1.6, 0), life=(8, 14))
    _sound(f, "limp", 2, 0.8, pitch_var=0.0)
    return f


def emerge():
    """O primeiro fôlego fora do corpo dele: a casca que a prendia escorre dela em fiapos, e no grito o resto estala para cima. Não machuca:
    nada se abre no chão."""
    L, c = CONST["emerge"]["length"], CONST["emerge"]["cry"]
    f = Fx("shade_emerge", name="Sombra: solta", radius=1.0, length=L + 16)
    f.particle("casca", at=(0, c), rate=[[0, 5], [1, 2]], essential=True, sprite=STRAND, frames="random", roll=False, shape=column(0.5, 2.2),
               offset=(0, 0.6, 0), life=(12, 20), dir="down", speed=(0.02, 0.06), gravity=0.005, drag=0.98, size=[[0, 0.3], [0.4, 0.8], [1, 0.4]],
               size_var=0.35, color="#0d0713", alpha=smooth([[0, 0], [0.2, 0.95], [1, 0]]))
    f.particle("respira", at=(4, c - 3), rate=[[0, 2], [1, 8]], sprite=SPARK, frames="random", blend="additive", shape=sphere(1.6, inner=1.2),
               offset=(0, 2.6, 0), life=(7, 10), dir="in", speed=(0.12, 0.18), drag=1.0, size=[[0, 0.04], [0.7, 0.1], [1, 0.04]], size_var=0.4,
               color=[[0, CS.VIOLET], [1, HOT]], alpha=smooth([[0, 0], [0.4, 0.6], [1, 1]]))
    _glass(f, "estala", c, 34, column(0.45, 2.0), "up", (0.16, 0.42), offset=(0, 0.9, 0), size=(0.24, 0.12), life=(14, 26), essential=True,
           gravity=0.02, color=[[0, "#6a4a86"], [1, "#0f0815"]])
    _smoke(f, "sopro", c, 20, column(0.4, 1.8), dir_="up", speed=(0.14, 0.36), offset=(0, 0.9, 0), size=(0.35, 1.0), life=(12, 20))
    f.mesh("coluna", at=(c, c + 6), form="cylinder", segments=32, rings=6, offset=(0, 0.1, 0), height=_steps(6, [(0, 1.0), (2, 3.4), (6, 4.2)]),
           radius=_steps(6, [(0, 0.7), (6, 1.05)]), ripple={"amp": 0.06, "lobes": 7, "speed": 0.8}, fade=(0.25, 0.6),
           texture="oldstories:shade_shell", repeat=(3, 1), blend="translucent", color=VOID, alpha=_steps(6, [(0, 0.8), (3, 0.55), (6, 0)]))
    f.camera_shake("primeiro", at=(c, c + 9), range=(4, 12), freq=11, intensity=smooth([[0, 1.1], [1, 0]]))
    _sound(f, "unfurl", 0, 1.0, pitch_var=0.0)
    return f


# ================================================================================================== sons, prévia e texturas


def sounds():
    def s(name, kind, gain, variants, pt, en):
        return Sound(f"shade_{name}", "shade_blows", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))
    return [
        s("creep", "creep", -10.0, 4, "Uma sombra se arrasta no chão", "A shadow drags across the floor"),
        s("cleave_fall", "cleave", -2.0, 3, "A sombra parte a pedra", "The shade splits the stone"),
        s("bite_take", "bite", -5.0, 3, "Algo é arrancado da memória", "Something is torn from memory"),
        s("snatch", "snatch", -3.0, 3, "Dedos longos disparam", "Long fingers lash out"),
        s("inhale", "inhale", -7.0, 2, "A sombra puxa o ar", "The shade draws in the air"),
        s("burst", "burst", 0.0, 2, "Um grito sem voz empurra tudo", "A voiceless scream hurls outward"),
        s("lash", "lash", -3.0, 3, "Farrapos varrem em volta", "Tatters lash around"),
        s("dive", "dive", -3.0, 3, "A sombra mergulha", "The shade dives"),
        s("echo_mark", "mark", -13.0, 3, "O Eco marca o chão", "The Echo marks the ground"),
        s("echo_fall", "fall", -4.0, 3, "O Eco corta", "The Echo strikes"),
        s("crack", "crack", -2.0, 3, "A sombra racha", "The shade cracks"),
        s("limp", "limp", -11.0, 2, "Fios frouxos rangem", "Slack threads creak"),
        s("unfurl", "unfurl", -4.0, 1, "A sombra se desprende", "The shade comes loose"),
    ]


_FLOOR = {"seed": 5, "ground": "#6f6b66", "view": {"yaw": 30, "pitch": 30, "ppb": 44, "center": (0.0, 0.8, 0.0)}}
_CHEST = {"seed": 5, "ground": "#6f6b66", "view": {"yaw": 60, "pitch": 14, "ppb": 90, "center": (0.0, 0.2, 0.0)}}
PREVIEW = {i: _FLOOR for i in ("shade_cleave_shadow", "shade_cleave_fall", "shade_bite_shadow", "shade_claw_shadow", "shade_claw_snatch",
                               "shade_scream_draw", "shade_scream_burst", "shade_rags_shadow", "shade_rags_lash", "shade_dive_gather",
                               "shade_dive_land", "shade_echo_mark", "shade_reel_hit", "shade_reel_stun", "shade_emerge")}
PREVIEW["shade_bite_take"] = PREVIEW["shade_claw_grab"] = _CHEST
PREVIEW["shade_dive_body"] = {**_FLOOR, "motion": {"start": (-5, 0, 0), "velocity": (2.2, 0, 0), "ticks": 5}}


def world_textures():
    from forge.fx.skills import _shade_blows_tex as T
    return T.world_textures(CONST, MARGIN)


# ================================================================================================== nos mobs


def _cue(tick, ident, **kw):
    return {"tick": tick, "id": ident, **kw}


VANILLA_EDGE = 0.828          # Mob.getAttackBoundingBox: quanto a caixa de ataque passa do corpo antes do "reach"


def area(hit, model):
    """Até onde o golpe pega, do meio do corpo do mob (blocos): meio corpo + a caixa do jogo + o "reach" do JSON. É ISTO que se desenha no
    chão: o "reach" sozinho fica 1 a 1,4 bloco curto, e o jogador apanharia fora da marca."""
    return round(model["width"] / 2 + VANILLA_EDGE + hit["reach"], 2)


def apply_shade(data):
    """Os golpes da sombra no JSON dela: a sombra no chão, o corpo, o acerto. Confere tempo, alcance e arco com `CONST`."""
    model = data["model"]
    boss = model["boss"]
    moves = boss["moves"]
    by = {a["anim"]: a for a in model["attacks"]}
    for anim, k in (("shade_cleave", "cleave"), ("memory_bite", "bite"), ("claw_pull", "claw"), ("shade_scream", "scream"), ("rag_sweep", "sweep")):
        h = by[anim]["hits"][0]
        CR._check(anim, (h["tick"], area(h, model), h["arc"]), tuple(CONST[k][q] for q in ("hit", "reach", "arc")))
    d = CONST["dive"]
    dash = moves["dive_cut"]["dash"]
    CR._check("dive_cut", (dash["lock_tick"], dash["start_tick"], dash["end_tick"], moves["dive_cut"]["line_hits"][0]["tick"]),
              (d["lock"], d["dash"], d["end"], d["cut"]))

    def add(anim, *cues):
        m = moves.setdefault(anim, {})
        m["fx"] = sorted((*cues, *m.get("fx", ())), key=lambda c: c["tick"])

    def at(kind):
        return CONST[kind]["from"], CONST[kind]["hit"]
    on = {"follow": True}                                              # a sombra gira com ela enquanto ela mira, e some se o golpe morrer
    (c0, c1), (b0, _), (g0, g1), (s0, s1), (r0, r1) = map(at, ("cleave", "bite", "claw", "scream", "sweep"))
    add("shade_cleave", _cue(c0, "shade_cleave_shadow", **on), _cue(c1, "shade_cleave_fall"))
    add("memory_bite", _cue(b0, "shade_bite_shadow", **on))
    add("claw_pull", _cue(g0, "shade_claw_shadow", **on), _cue(g1 - 2, "shade_claw_snatch", dir="target", **CR.CLAW))
    add("shade_scream", _cue(s0, "shade_scream_draw", **on), _cue(s1, "shade_scream_burst"))
    add("rag_sweep", _cue(r0, "shade_rags_shadow", **on), _cue(r1 - 1, "shade_rags_lash"))
    add("dive_cut", _cue(3, "shade_dive_gather", **CR.SWORD), _cue(d["dash"] - 1, "shade_dive_body", **on), _cue(d["cut"], "shade_dive_land"))
    by["memory_bite"]["hits"][0]["hit_fx"] = "shade_bite_take"
    by["claw_pull"]["hits"][0]["hit_fx"] = "shade_claw_grab"
    by["shade_scream"]["hits"][0].pop("particles", None)
    stagger = boss["minion"]["stagger"]
    CR._check("atordoada", stagger["stun_ticks"], CONST["stun"])
    stagger["hit_fx"], stagger["stun_fx"] = "shade_reel_hit", "shade_reel_stun"
    CR._check("desperta", model["dormant"]["wake_ticks"], CONST["emerge"]["length"])
    boss["minion"]["wake_fx"] = [_cue(1, "shade_emerge")]
    return data


def apply_champion(data):
    """A marca do Eco nos combos dele (sai a poeira do jogo)."""
    model = data["model"]
    for anim, m in model["boss"]["moves"].items():
        echo = m.get("echo")
        if not echo:
            continue
        hits = next(a for a in model["attacks"] if a["anim"] == anim)["hits"]
        for a, b in zip(echo["from"], echo["hits"]):
            gap = hits[b - 1]["tick"] - hits[a - 1]["tick"]
            if gap not in (CONST["echo"], CONST["echo"] + 1):
                raise ValueError(f"{anim}: o Eco cai {gap} ticks depois de travar, a marca conta {CONST['echo']}")
        echo.pop("marker", None)
        echo["marker_fx"] = "shade_echo_mark"
    return data
