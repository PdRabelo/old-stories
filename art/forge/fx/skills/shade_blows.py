"""Os golpes da sombra do Campeão (`shade_blows`), R5 parte 2, efeito 10 da reforma (docs/CAMPEAO_REFORMA.md; ficha em
`art/forge/fichas/skill_shade_blows.md`): talho, mordida, mergulho, garra, grito, varrida, a marca do Eco, o atordoamento e o
despertar.

Duas ideias, conforme o corpo do golpe (parecer de 2026-12-25):

- **a sombra dela chega antes dela** nos golpes que varrem o chão (talho, varrida, mergulho, Eco): o que se arrasta no chão é o golpe que
  ainda não veio, com a forma, o alcance e o arco exatos dele. Quando a sombra completa o desenho, o corpo a alcança;
- **um fio prende você a ela** nos golpes que vêm do corpo (mordida, garra): chão não anuncia boca nem mão. Da goela ou das pontas dos dedos
  sai um fio preso ao peito do alvo, frouxo, que se estica até ficar teso no instante de sair; teso = agora, e o fio diz quem é o alvo.
  O grito enche o ar: anéis de som parados no limite exato.

Todos os seis têm ainda o aviso de fora da vista (`shade_side`): a beirada da tela escurece do lado de onde ela vem. O que sai do chão é
braço de tinta (`_ink.py`: corpo redondo, que se curva e vira), nunca cone nem espinho de folha chapada.

As áreas saem de CONST e `apply_shade` as confere com o `hits` do JSON: o desenho no chão é a área do dano. As texturas moram em
`_shade_blows_tex.py`."""
from __future__ import annotations

import math

import numpy as np

from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.skills import _ink as INK
from forge.fx.v2 import Fx, column, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    # tick do impacto, borda da área (blocos do meio do corpo, ver `area`) e arco (graus) de cada golpe (champion_shade.py)
    "cleave": {"hit": 22, "reach": 3.6, "arc": 150, "from": 4},
    "bite": {"hit": 20, "reach": 2.6, "arc": 90, "from": 7, "recoil": 18},
    "claw": {"hit": 14, "reach": 4.6, "arc": 60, "from": 2, "taut": 11},
    "scream": {"hit": 17, "reach": 4.2, "arc": 360, "from": 2},
    "sweep": {"hit": 17, "reach": 4.0, "arc": 300, "from": 3, "window": 4},
    "dive": {"line": 5, "lock": 11, "dash": 14, "end": 18, "cut": 18},
    "stun": 30,
    "side": 13,              # ticks do aviso de fora da vista, até o acerto
    "emerge": {"length": 30, "cry": 17},
    "echo": 12,              # do travamento do Eco ao impacto dela (12 ou 13 ticks nos dois combos)
}
MARGIN = 1.06                # a textura passa um pouco do alcance, para a borda caber inteira
WHITE, HOT, GLOW, DEEP, VOID = CI.WHITE, CI.EDGE_HOT, CI.GLOW, CI.DEEP, CI.VOID
SPARK, WISP, DUST = CS.SPARK, CS.WISP, CR.DUST
CHIP, SHARD, STRAND = CR.CHIP, CR.SHARD, CR.STREAK_SPRITE
PLAIN = "oldstories:iai_white"
BLACK_GLASS = [[0, "#4a2a63"], [1, "#0f0815"]]
_steps = CI._steps


def fx():
    return [cleave_shadow(), cleave_draw(), cleave_fall(), bite_gape(), bite_snap(), bite_take(), claw_thread(), claw_snatch(), claw_grab(), scream_draw(),
            scream_burst(), rags_shadow(), rags_lash(), dive_gather(), dive_body(), dive_land(), echo_mark(), reel_hit(), reel_stun(),
            emerge(), side_warning()]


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


def side_warning():
    """Ela age junto com ele: com dois corpos na luta, um sempre está fora da vista. Tinta entra pela beirada da tela do lado de onde o golpe dela
    vem; de frente para ela não aparece nada."""
    return INK.warning("shade_side", "Sombra: o golpe vem de fora da vista", CONST["side"])


# ================================================================================================== talho


def cleave_shadow():
    """A espada erguida faz sombra no chão: a lâmina inteira deitada na sua frente, borrada enquanto está no alto, cada vez mais nítida e mais escura
    até ela descer. O arco fino é até onde o golpe pega."""
    k = CONST["cleave"]
    h = k["hit"] - k["from"]
    L, R = h + 5, k["reach"] * MARGIN
    f = Fx("shade_cleave_shadow", name="Sombra: a sombra da espada", radius=1.0, length=L + 1, turn=True)
    m = {"map": "forward", "tile": R}
    f.decal("limite", at=(0, h + 2), essential=True, search=2, lift=0.012, subdiv=2, radius=R, edge={"noise": 0, "scale": 1, "soft": 0.02},
            passes=[{**m, "texture": "oldstories:shade_cleave_limit", "blend": "additive", "color": WHITE,
                     "alpha": _steps(h + 2, [(0, 0), (3, 0.42), (h - 4, 0.6), (h - 1, 1), (h + 2, 0)])}])
    f.decal("sombra", at=(0, L), essential=True, search=2, lift=0.02, subdiv=2, radius=R, edge={"noise": 0, "scale": 1, "soft": 0.02},
            passes=[{**m, "texture": "oldstories:shade_cleave_blur", "color": VOID, "alpha": _steps(L, [(0, 0), (4, 0.4), (h - 6, 0.75), (h, 0.85), (L, 0)])},
                    {**m, "texture": "oldstories:shade_cleave", "color": VOID, "alpha": _steps(L, [(0, 0), (h - 9, 0.15), (h - 3, 0.85), (h, 0.97), (L, 0)])},
                    {**m, "texture": "oldstories:shade_cleave_edge", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 0), (h - 7, 0.0), (h - 3, 0.5), (h - 1, 1), (h + 1, 1), (L, 0)])}])
    _sound(f, "creep", 0, 0.9)
    return f


def cleave_draw():
    """Na espada dela: a tinta sobe da mão para a ponta enquanto ela ergue, o fio acende quando a lâmina para no alto, e o que sobra pinga."""
    k = CONST["cleave"]
    L = k["hit"] - k["from"] - 1
    now = L - 5
    f = Fx("shade_cleave_draw", name="Sombra: a espada bebe tinta", radius=1.0, length=L + 22)
    grow = _steps(L, [(0, 0.0), (now - 3, 1.0), (L, 1.0)])
    f.blade("fio_negro", at=(0, L), line=0.62, inner=0.12, outer=1.07, lift=0.06, grow=grow, color=VOID, alpha=_steps(L, [(0, 0.3), (now, 0.85), (L, 0.4)]),
            texture="oldstories:shade_wire_dark")
    f.blade("fio", at=(0, L), essential=True, line=0.2, inner=0.16, outer=1.04, lift=0.12, grow=grow, color=HOT,
            alpha=_steps(L, [(0, 0.3), (now - 1, 0.6), (now, 1), (now + 2, 0.75), (L, 1)]), texture="oldstories:shade_wire", blend="additive")
    f.light("ponta", at=(now, L), size=_steps(L - now, [(0, 2.2), (2, 1.0), (L - now, 1.4)]), color=GLOW, alpha=_steps(L - now, [(0, 0.8), (2, 0.4), (L - now, 0.6)]))
    INK.drops(f, "pinga", (2, now), 2.6, sphere(0.25), dir="down", speed=(0.0, 0.05), size=0.13, life=(16, 26), gravity=0.03)
    f.particle("fios_tinta", at=(2, now), rate=1.4, sprite=STRAND, frames="random", roll=False, shape=sphere(0.25), life=(10, 16), dir="down", speed=(0.02, 0.06), gravity=0.012,
               drag=0.98, size=[[0, 0.15], [0.5, 0.5], [1, 0.25]], size_var=0.35, color="#150b1e", alpha=smooth([[0, 0], [0.2, 0.9], [1, 0]]))
    return f


def cleave_fall():
    """O talho chega: a lâmina abre a pedra no lugar da sombra, a tinta espirra dos dois lados do corte e o chão racha até o limite."""
    k = CONST["cleave"]
    L, R, arc = 34, k["reach"] * MARGIN, k["arc"]
    f = Fx("shade_cleave_fall", name="Sombra: o talho cai", radius=1.0, length=L)
    m = {"map": "forward", "tile": R}
    f.decal("racha", at=(0, L), essential=True, search=2, lift=0.016, subdiv=2, radius=_steps(L, [(0, 0.6 * R), (2, R), (L, R)]),
            edge={"noise": 0.05, "scale": 2, "soft": 0.3},
            passes=[{**m, "texture": "oldstories:shade_cracks_dark", "color": VOID, "alpha": _steps(L, [(0, 0.95), (18, 0.85), (L, 0)])},
                    {**m, "texture": "oldstories:shade_cracks", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 1), (5, 0.7), (14, 0.2), (20, 0), (L, 0)])}])
    f.ground_wave("pedra", at=0, essential=True, speed=2.0, start=0.8, length=k["reach"], width=0.4, search=2, lag=0.2, life=6,
                  rise=smooth([[0, 0], [0.25, 1], [1, 0]]), height=0.34, jitter=0.7, tilt=0.6)
    #  a tinta espirra dos dois lados do corte, aberta para fora: gordas perto dela, finas na ponta
    rng = np.random.default_rng(37)
    for i in range(12):
        side, x, q = (1 if i % 2 else -1), 0.7 + 2.7 * (i + rng.uniform(0, 0.6)) / 12, rng.uniform(0.7, 1.25)
        INK.tendril(f, f"espirro{i + 1}", (int(x > 2.2), 10), (round(x, 2), -0.08, round(0.12 * side, 2)), [(0, 0.2), (1, round(1.5 * q, 2)), (4, round(1.3 * q, 2)), (9, 0.05)],
                    (round(rng.uniform(0.0, 0.4), 2), round(side * rng.uniform(0.45, 0.8) * q, 2)), radius=round(rng.uniform(0.045, 0.085), 3), root=1.3, wave=round(rng.uniform(0.18, 0.34), 2),
                    freq=round(rng.uniform(0.7, 1.2), 2), speed=0.5, essential=i < 3)
    f.particle("cacos", at=0, burst=34, essential=True, sprite="oldstories:rift_shard", frames="random", shape=disc(1.2, arc=100), offset=(0.6, 0.1, 0), life=(12, 22), dir="up",
               speed=(0.12, 0.3), spread=0.4, gravity=0.035, drag=0.94, collide=True, roll=True, spin=(-0.35, 0.35), size=[[0, 0.17], [1, 0.1]], size_var=0.5,
               color=[[0, "#6b3f8c"], [1, "#160b1e"]], alpha=[[0, 1], [0.75, 1], [1, 0]])
    INK.drops(f, "gotas", 0, 26, disc(1.4, arc=80), dir="up", speed=(0.14, 0.36), spread=0.5, offset=(0.9, 0.1, 0), size=0.08)
    _chips(f, 0, 26, 1.9, arc=arc)
    _dust(f, "poeira", 0, 32, ring(1.6, arc=arc), speed=(0.1, 0.26), size=0.95)
    _smoke(f, "negro", 0, 14, ring(1.3, arc=arc), speed=(0.12, 0.3))
    f.camera_shake("peso", at=(0, 11), range=(4, 13), freq=9, roll=0.4, intensity=smooth([[0, 2.0], [0.3, 0.9], [1, 0]]))
    _sound(f, "cleave_fall", 0, 1.1)
    return f


# ================================================================================================== mordida


def bite_gape():
    """A mordida arma, preso à goela dela (nada no chão: boca avisa com a boca). Fios claros saem dos olhos de quem ela escolheu e entram na
    goela acesa: ela já está puxando a lembrança, e os fios dizem em quem. A tinta escorre do queixo; no recuo os fios esticam e a goela
    dá um clarão seco: é a hora de sair."""
    k = CONST["bite"]
    L = k["hit"] - k["from"]
    now = k["recoil"] - k["from"]                                      # o recuo de estalo
    f = Fx("shade_bite_gape", name="Sombra: a goela aberta", radius=1.0, length=L + 8)
    for i, (t0, sp, r) in enumerate(((1, 0.30, 0.012), (2, 0.44, 0.009), (2, 0.52, 0.007), (3, 0.36, 0.010), (4, 0.6, 0.007))):
        n = L - t0
        INK.thread(f, f"lembranca{i + 1}", (t0, L), reach=[(0, 0.15), (3, 1.0), (n, 1.0)], sag=[(0, 0.35), (3, 0.3 - 0.05 * i), (now - t0, 0.12), (now - t0 + 1, 0.0), (n, 0.0)],
                   radius=[(0, r * 0.6), (3, r), (now - t0, r), (now - t0 + 1, r * 1.7), (n, r)], splay=sp, to=0.9, snap=4.6, blend="additive",
                   texture=INK.MEMORY, color=[[0, "#d9c4f2"], [1, "#ffffff"]], flow=0.05 + 0.012 * i, repeat=(1, 3), sway=(0.09, 1.3, 0.55 + 0.1 * i),
                   profile=[[0, 0.5], [0.15, 1.0], [0.8, 0.9], [1, 0.1]], essential=i < 2,
                   alpha=[(0, 0), (3, 0.45), (now - t0, 0.6), (now - t0 + 1, 1), (n - 1, 1), (n, 0)])
    f.light("goela", at=(0, L), essential=True, size=_steps(L, [(0, 0.3), (6, 0.85), (now - 1, 1.05), (now, 2.3), (now + 1, 1.3), (L, 0.8)]), color="#c77bff",
            depth=True, alpha=_steps(L, [(0, 0), (5, 0.4), (now - 1, 0.55), (now, 1), (now + 1, 0.7), (L, 0.3)]))
    f.particle("estalo", at=now, burst=1, essential=True, sprite=SPARK, blend="additive", shape=sphere(0.0), offset=(0.1, 0, 0), life=(3, 3),
               size=[[0, 0.55], [0.3, 0.8], [1, 0.1]], color=HOT, alpha=[[0, 1], [1, 0.4]])
    INK.drops(f, "baba", (3, now), 1.3, disc(0.16), dir="down", speed=(0.0, 0.02), offset=(0.05, -0.3, 0), size=0.08, life=(16, 24), gravity=0.022)
    f.particle("fios_baba", at=(3, now), rate=1.5, sprite=STRAND, frames="random", roll=False, shape=disc(0.15), offset=(0.05, -0.32, 0), life=(8, 13),
               dir="down", speed=(0.01, 0.03), gravity=0.007, drag=0.98, size=[[0, 0.1], [0.5, 0.32], [1, 0.16]], size_var=0.35, color="#150b1e",
               alpha=smooth([[0, 0], [0.2, 0.9], [1, 0]]))
    f.particle("puxa", at=(2, now), rate=[[0, 1], [1, 5]], sprite=WISP, frames="random", shape=sphere(1.0, inner=0.7), life=(5, 7), dir="in",
               speed=(0.12, 0.17), drag=1.0, size=[[0, 0.4], [1, 0.08]], size_var=0.3, color=[[0, "#1c0e27"], [1, "#6a3488"]],
               alpha=smooth([[0, 0], [0.4, 0.45], [1, 0.8]]))
    _sound(f, "bite_gape", 0, 1.0, pitch_var=0.02)
    return f


def bite_snap():
    """O bote, preso à cabeça: por dois quadros ela é um borrão, e isto é a tinta que não acompanhou. Fitas negras compridas do caminho da
    cabeça, um tapa de ar para os lados quando a boca fecha e as gotas que seguem reto."""
    f = Fx("shade_bite_snap", name="Sombra: o bote", radius=1.0, length=24)
    for i, (y, z, w) in enumerate(((0.1, 0.0, 0.62), (0.32, 0.2, 0.3), (-0.22, -0.16, 0.36))):
        f.ribbon(f"borrao{i + 1}", at=(0, 7), essential=i == 0, age=(5, 6, 4)[i], max_length=3.2, min_step=0.05, offset=(0, y, z),
                 width=smooth([[0, 0.5 * w], [0.2, w], [0.7, 0.6 * w], [1, 0.02]]), color=[[0, "#1b0e26"], [1, "#07030b"]],
                 alpha=smooth([[0, 0.9], [0.5, 0.75], [1, 0]]), texture="oldstories:rite_rag", uv_length=1.4)
    f.ribbon("beira", at=(0, 6), age=4, max_length=2.4, min_step=0.05, offset=(0, 0.28, 0), width=smooth([[0, 0.03], [0.3, 0.09], [1, 0.01]]),
             color=[[0, HOT], [0.4, GLOW], [1, DEEP]], alpha=smooth([[0, 0.85], [1, 0]]), texture=CS.STREAK, uv_length=1.0, blend="additive")
    # a boca bate no tick 1 (o do acerto): o ar espremido sai pelos lados, em pé, no plano dos dentes
    INK.wave(f, "tapa", (1, 5), [(0, 0.05), (4, 0.3)], [(0, 0.3), (1, 0.75), (4, 1.05)], alpha=0.6, essential=True)
    _smoke(f, "sopro", 1, 12, sphere(0.2), dir_="away", speed=(0.1, 0.24), offset=(0, 0, 0), size=(0.16, 0.55), life=(7, 12))
    INK.drops(f, "gotas", 1, 14, sphere(0.25), dir="forward", speed=(0.12, 0.3), spread=0.6, size=0.09)
    f.camera_shake("dentada", at=(1, 8), range=(2.2, 7), freq=13, roll=0.6, intensity=smooth([[0, 1.7], [0.3, 0.7], [1, 0]]))
    _sound(f, "bite_snap", 1, 1.25)
    return f


def bite_take():
    """O que ela arranca: a vista de quem foi mordido escurece de cima e de baixo e volta (a boca fechou em volta), e fiapos claros saem da
    cabeça dele e correm para ela, a lembrança indo embora."""
    f = Fx("shade_bite_take", name="Sombra: morde a memória", radius=1.0, length=26)
    for i, (t0, t1, al) in enumerate(((0, 2, [(0, 0.95), (2, 0.9)]), (2, 11, [(0, 0.9), (3, 0.6), (9, 0)]))):       # fecha num quadro, abre devagar
        f.screen(f"boca{i + 1}", at=(t0, t1), range=(0.9, 1.4), vignette=1.0, texture=f"oldstories:bite_dark_{i}", color="#ffffff", alpha=_steps(t1 - t0, al))
    f.particle("lembranca", at=(0, 6), rate=3, essential=True, sprite=STRAND, frames="random", roll=False, blend="additive",
               shape=sphere(0.16), offset=(-0.6, 0.45, 0), life=(8, 13), dir="back", speed=(0.14, 0.24), spread=0.08, drag=0.97, gravity=-0.003,
               size=[[0, 0.1], [0.4, 0.26], [1, 0.08]], size_var=0.35, color=[[0, "#e6d6f7"], [0.6, "#b99bd6"], [1, DEEP]],
               alpha=smooth([[0, 0], [0.2, 0.8], [1, 0]]))
    _sparks(f, "restos", 0, 16, sphere(0.3), "back", (0.05, 0.2), offset=(-0.5, 0.4, 0), life=(12, 22), size=0.09, drag=0.96, gravity=-0.002)
    INK.drops(f, "tinta", 0, 10, sphere(0.25), speed=(0.08, 0.2), offset=(0, 0.35, 0), size=0.08)
    _smoke(f, "negro", 0, 9, sphere(0.2), dir_="away", speed=(0.05, 0.14), offset=(0, 0.35, 0), size=(0.18, 0.55))
    _sound(f, "bite_take", 0, 0.9)
    return f


# ================================================================================================== garra


def claw_thread():
    """A garra escolhe em quem vai fechar, um fio por dedo (o cue toca quatro vezes, um em cada ponta): o fio sai mole da ponta do dedo,
    acha o peito do alvo, vai esticando e, três ticks antes do golpe, fica reto e treme aceso. Corre atrás de quem anda; quem sai do alcance
    ou some no passo-relâmpago arrebenta o fio. Nada no chão: o corpo dela já conta o golpe, o fio só diz em quem e quando."""
    k = CONST["claw"]
    L = k["hit"] - k["from"]
    now = k["taut"] - k["from"]
    f = Fx("shade_claw_thread", name="Sombra: o fio da garra", radius=1.0, length=L + 8)
    far = k["reach"] + 1.2
    INK.thread(f, "mole", (0, now), reach=[(0, 0.02), (4, 1.0), (now, 1.0)], sag=[(0, 0.0), (3, 0.75), (5, 0.6), (now - 1, 0.3), (now, 0.02)],
               radius=[(0, 0.012), (now, 0.02)], splay=0.3, snap=far, to=0.62, sway=(0.13, 1.2, 0.5), essential=True, flow=0.03,
               alpha=[(0, 0.5), (2, 0.95), (now, 0.95)])
    INK.thread(f, "teso", (now, L + 1), reach=[(0, 1.0), (L + 1 - now, 1.0)], sag=[(0, 0.0), (2, 0.0)], radius=[(0, 0.03), (1, 0.018), (L + 1 - now, 0.014)],
               splay=0.3, snap=far, to=0.62, sway=(0.025, 3.5, 2.9), essential=True, rim="#cf9bff", power=1.0, alpha=[(0, 1), (L - now, 1), (L + 1 - now, 0)])
    INK.thread(f, "aceso", (now, L - 1), reach=[(0, 1.0), (L - 1 - now, 1.0)], sag=[(0, 0.0), (2, 0.0)], radius=0.011,
               splay=0.3, snap=far, to=0.62, sway=(0.025, 3.5, 2.9), blend="additive", texture=INK.MEMORY, color=GLOW, flow=-0.2, repeat=(1, 3),
               alpha=[(0, 1), (1, 0.6), (L - 1 - now, 0.4)])
    f.light("ponta", at=(now, L), size=_steps(L - now, [(0, 0.75), (1, 0.4), (L - now, 0.2)]), color="#c77bff", depth=True,
            alpha=_steps(L - now, [(0, 1), (1, 0.6), (L - now, 0)]))
    INK.drops(f, "pinga", (1, now), 0.25, sphere(0.02), dir="down", speed=(0.0, 0.01), size=0.05, life=(14, 20), gravity=0.02)
    _sound(f, "thread", now, 0.5)
    return f


def claw_snatch():
    """Os dedos de tinta saem da mão dela, compridos demais: quatro braços grossos na mão e finos na ponta voam o alcance inteiro em 2 ticks,
    cada um na sua curva, fecham no mesmo lugar e voltam puxando. Preso ao osso da garra: quando o corpo dá o tranco, eles vão junto."""
    reach, L = CONST["claw"]["reach"], 11
    f = Fx("shade_claw_snatch", name="Sombra: a garra dispara", radius=1.0, length=L + 10)
    far = reach - 1.6                                                  # a mão já está uns 1,6 bloco à frente do meio do corpo
    out = [(0, 0.3), (2, far), (4, far * 0.96), (6, far * 0.55), (L, 0.2)]
    for i, (deg, drop, hook) in enumerate(((0, -0.80, (0.25, 0.45)), (10, -0.66, (0.4, 0.15)), (21, -0.70, (0.35, -0.2)), (32, -0.84, (0.2, -0.5)))):
        a = math.radians(deg)                                         # da mão esquerda, alta, para o peito de quem está na frente
        INK.tendril(f, f"dedo{i + 1}", (0, L), (0, 0, 0), out, hook, axis=(math.cos(a), drop, math.sin(a)), grow=[(0, 0.075), (2, 0.06), (6, 0.07), (L, 0.03)],
                    wave=0.1, freq=1.1, speed=1.4, flow=0.12, tip=0.05, root=0.9, strength=0.8, power=2.2, essential=True, rings=16, alpha=[(0, 1), (L - 2, 1), (L, 0)])
    _smoke(f, "rasgo", (0, 3), 7, cone(38, 2.6), dir_="forward", speed=(0.12, 0.3), offset=(0, 0, 0), size=(0.14, 0.45), life=(7, 12), spread=0.3)
    INK.drops(f, "gotas", (1, 7), 3, cone(30, 2.8), dir="forward", speed=(0.05, 0.14), size=0.07)
    f.camera_shake("tranco", at=(4, 11), range=(3, 9), freq=8, roll=0.3, intensity=smooth([[0, 0.9], [1, 0]]))
    _sound(f, "snatch", 0, 1.05)
    return f


def claw_grab():
    """Agarrou: três braços de tinta sobem do chão enrolando no corpo de quem foi pego (abaixo dos olhos: ele ainda vê ela puxar), apertam e se
    desfazem em gotas, e tudo aponta para onde ela puxa."""
    f = Fx("shade_claw_grab", name="Sombra: agarrou", radius=1.0, length=22)
    for i, (deg, turn, k) in enumerate(((25, 1.15, 1.25), (150, 1.35, 1.05), (265, 1.0, 1.15))):
        a = math.radians(deg)
        INK.tendril(f, f"braco{i + 1}", (0, 8), (0.42 * math.cos(a), -1.1, 0.42 * math.sin(a)), [(0, 0.4), (2, k), (5, k * 0.95), (8, 0.25)],
                    (-0.5 * math.cos(a), -0.5 * math.sin(a)), radius=0.085, wave=0.42, freq=turn, speed=0.9, root=1.5, essential=i == 0, rings=18,
                    alpha=[(0, 0.8), (1, 1), (6, 1), (8, 0)])
    INK.drops(f, "gotas", 4, 16, sphere(0.4), speed=(0.08, 0.2), offset=(0, -0.3, 0), size=0.08)
    _smoke(f, "puxa", (1, 6), 5, sphere(0.3), dir_="back", speed=(0.2, 0.42), offset=(-0.7, -0.15, 0), size=(0.14, 0.4), life=(8, 13), essential=True)
    _sparks(f, "faisca", 0, 10, sphere(0.3), "away", (0.1, 0.24), life=(6, 12))
    _dust(f, "chao", 0, 12, ring(0.4), dir_="back", offset=(0, -1.0, 0), size=0.55)
    return f


# ================================================================================================== grito


def scream_draw():
    """O fôlego: o chão em volta dela vira pele de tambor. A poeira e a tinta se juntam em anéis tremidos que correm para o meio, até a beira
    exata do empurrão, enquanto a boca puxa o ar; no golpe os anéis saltam de volta para fora. Quem está dentro da borda vai ser empurrado."""
    k = CONST["scream"]
    h = k["hit"] - k["from"]
    L, R = h + 8, k["reach"] * MARGIN
    f = Fx("shade_scream_draw", name="Sombra: o fôlego do grito", radius=1.0, length=L + 1, turn=True)
    m = {"map": "local", "tile": R}
    f.decal("limite", at=(0, h + 2), essential=True, search=2, lift=0.012, subdiv=2, radius=R, edge={"noise": 0, "scale": 1, "soft": 0.02},
            passes=[{**m, "texture": "oldstories:shade_scream_limit", "blend": "additive", "color": WHITE,
                     "alpha": _steps(h + 2, [(0, 0), (3, 0.42), (h - 4, 0.6), (h - 1, 1), (h + 2, 0)])}])
    # dois desenhos que se alternam: a onda parada treme no lugar
    for i in range(2):
        beat = [(t, (0.95 if (t // 2) % 2 == i else 0.35) * min(1.0, 0.3 + t / 6)) for t in range(0, h + 1)] + [(h + 2, 0.5), (L, 0)]
        rad = _steps(L, [(0, 0.55 * R), (4, R), (h - 1, 0.93 * R), (h, 0.93 * R), (h + 2, R), (L, R)])
        f.decal(f"aneis{i + 1}", at=(0, L), essential=i == 0, search=2, lift=0.02 + 0.004 * i, subdiv=2, radius=rad, edge={"noise": 0.05, "scale": 1.2, "soft": 0.12},
                passes=[{**m, "texture": f"oldstories:shade_hum_{i}", "color": VOID, "alpha": _steps(L, [(t, 0.85 * a) for t, a in beat])},
                        {**m, "texture": f"oldstories:shade_hum_{i}_edge", "blend": "additive", "color": WHITE,
                         "alpha": _steps(L, [(t, (0.22 if t < h - 3 else 0.6) * a) for t, a in beat])}])
    f.particle("poeira", at=(2, h - 3), rate=[[0, 4], [1, 14]], essential=True, sprite=DUST, frames="random", shape=ring(3.2, height=0.2),
               offset=(0, 0.06, 0), life=(8, 11), dir="in", speed=(0.18, 0.3), drag=1.0, size=[[0, 0.1], [0.6, 0.26], [1, 0.1]], size_var=0.3,
               color="#c4bacd", ground_tint=0.8, alpha=smooth([[0, 0], [0.4, 0.6], [1, 0.1]]))
    f.particle("pula", at=(3, h), rate=5, sprite=CHIP, frames="random", shape=disc(3.6, inner=0.8), offset=(0, 0.04, 0), life=(4, 6), dir="up",
               speed=(0.03, 0.08), gravity=0.02, roll=True, size=[[0, 0.06], [1, 0.06]], size_var=0.5, color="#ffffff", ground_tint=1.0, alpha=1.0)
    f.particle("ar", at=(2, h - 3), rate=[[0, 3], [1, 14]], sprite=SPARK, frames="random", blend="additive", shape=sphere(2.8, inner=2.2),
               offset=(0, 2.5, 0), life=(7, 10), dir="in", speed=(0.22, 0.32), drag=1.0, size=[[0, 0.05], [0.7, 0.12], [1, 0.05]], size_var=0.4,
               color=[[0, CS.VIOLET], [0.7, GLOW], [1, HOT]], alpha=smooth([[0, 0], [0.4, 0.6], [1, 1]]))
    f.particle("bruma", at=(2, h - 3), rate=[[0, 1], [1, 6]], sprite=WISP, frames="random", shape=sphere(2.6, inner=2.0), offset=(0, 2.4, 0),
               life=(8, 11), dir="in", speed=(0.18, 0.26), drag=1.0, size=[[0, 0.7], [1, 0.15]], size_var=0.3,
               color=[[0, "#1c0e27"], [1, "#4a2363"]], alpha=smooth([[0, 0], [0.4, 0.5], [1, 0.8]]))
    _sound(f, "inhale", 0, 1.1, pitch_var=0.0)
    return f


def scream_burst():
    """O grito: ondas de voz, tortas e desfiadas, saem da boca aberta uma atrás da outra e abrem em cone para a frente; em volta, a poeira do chão
    corre numa roda até o alcance do empurrão e a fumaça dela estoura para todos os lados. Nenhuma pedra se quebra: é voz."""
    R = CONST["scream"]["reach"]
    f = Fx("shade_scream_burst", name="Sombra: o grito", radius=1.0, length=34)
    y = 2.45                                                           # a boca dela no grito
    for i in range(6):
        t0, n = (0, 1, 3, 5, 7, 9)[i], (6, 7, 7, 7, 6, 6)[i]
        far, wide = R * (1.05, 1.1, 1.0, 1.0, 0.9, 0.8)[i], (1.9, 1.6, 1.75, 1.45, 1.3, 1.1)[i]
        INK.wave(f, f"onda{i + 1}", (t0, t0 + n), [(0, 0.55), (2, 0.55 * far), (n, far)], [(0, 0.3), (2, 0.62 * wide), (n, wide)], y=y, down=0.22,
                 alpha=(1.0, 0.95, 0.85, 0.8, 0.65, 0.5)[i], spin=(0.06, -0.08)[i % 2], lobes=(5, 4, 6, 3, 5, 4)[i], essential=i < 2)
    _smoke(f, "sopro", 0, 34, sphere(0.5), speed=(0.28, 0.55), offset=(0, y - 0.2, 0), size=(0.35, 1.15), life=(10, 18))
    _smoke(f, "resto", (1, 8), 5, sphere(0.35), speed=(0.18, 0.4), offset=(0, y, 0), size=(0.25, 0.9), life=(9, 16))
    _dust(f, "poeira", 0, 40, ring(1.0), speed=(0.2, 0.4), size=0.95)
    _dust(f, "poeira2", (2, 7), 8, ring(1.2), speed=(0.16, 0.3), size=0.8)
    INK.drops(f, "gotas", 0, 24, sphere(0.4), speed=(0.2, 0.45), offset=(0, y, 0), size=0.1, gravity=0.02)
    for i in range(3):
        f.screen(f"grito{i + 1}", at=(i * 2, i * 2 + 2), range=(3.5, 8), vignette=1.0, texture=f"oldstories:rite_scream_{i % 3}", color=WHITE,
                 flash=True, alpha=[[0, (0.55, 0.4, 0.25)[i]], [1, (0.4, 0.25, 0.03)[i]]])
    f.camera_shake("empurra", at=(0, 16), range=(4, 11), freq=17, roll=0.5, intensity=smooth([[0, 1.8], [0.5, 1.1], [1, 0]]))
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
    # quem está em cima da marca não olha para o próprio pé: braços de tinta sobem em volta, curvos para dentro, e no corte são puxados para baixo
    INK.crown(f, "braco", (1, H + 6), 6, 1.45, [(0, 0.05), (4, 0.6), (H - 3, 1.05), (H - 1, 1.3), (H + 1, 0.9), (H + 5, 0.08)], seed=9, lean=-0.5, curl=0.45,
              radius=0.07, essential=2, late=3, alpha=[(0, 0.5), (2, 1), (H + 2, 1), (H + 5, 0)])
    # sai do chão
    #  a lâmina dela passa de baixo para cima e segue: a base solta do chão enquanto a ponta já afina (nada fica plantado como dente)
    rise = [(0, 0.5), (1, 2.3), (2, 2.7), (8, 2.2)]
    INK.split(f, "corte", H, 8, (-0.30, 0.90, 0.34), rise, [(0, -0.1), (1, 0.0), (3, 0.5), (8, 1.15)], [(0, 0.10), (1, 0.21), (3, 0.13), (8, 0.0)], 61, offset=(-0.55, 0.0, -0.3), peak=0.62)
    INK.split(f, "corte_b", H, 7, (0.10, 0.88, -0.46), [(0, 0.3), (2, 1.6), (7, 1.3)], [(0, -0.1), (2, 0.2), (7, 0.9)], [(0, 0.05), (2, 0.13), (7, 0.0)], 67, offset=(-0.35, 0.0, 0.45),
           peak=0.6, essential=False)
    f.ground_wave("pedra", at=H, essential=True, mode="ring", speed=1.0, start=0.4, length=1.5, search=2, life=5,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.38, edge=0.5, jitter=0.7, tilt=0.45)
    INK.fume(f, "fumo", H, 14, ring(0.8), speed=(0.05, 0.16), size=(0.2, 0.7))
    INK.drops(f, "gotas", H, 16, ring(0.5), dir="up", speed=(0.12, 0.3), offset=(0, 0.1, 0))
    _chips(f, H, 9, 0.6)
    _dust(f, "poeira", H, 14, ring(0.5), speed=(0.07, 0.18), size=0.6)
    _sound(f, "echo_mark", 0, 0.75)
    _sound(f, "echo_fall", H, 0.95)
    return f


# ================================================================================================== atordoada e desperta


def reel_hit():
    """O golpe forte pega nela: o contorno racha em vidro claro de um lado e o negro voa do outro."""
    f = Fx("shade_reel_hit", name="Sombra: o contorno racha", radius=1.0, length=26)
    for i, (ax, h, t) in enumerate((((0.1, 0.92, 0.38), 1.7, 0.15), ((0.2, 0.35, -0.9), 1.1, 0.10), ((-0.1, -0.6, -0.75), 0.9, 0.08))):      # racha em estrela torta
        INK.split(f, f"racha{i + 1}", 0, 7, ax, [(0, 0.3 * h), (1, h), (7, 1.15 * h)], [(0, -0.15 * h), (1, -0.5 * h), (7, -0.58 * h)], [(0, 0.05), (1, t), (3, 0.7 * t), (7, 0.0)], 71 + i,
               offset=(0.3, 0.2, 0), essential=i == 0)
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
    # a tinta que ainda a segurava pelo pé sobe com ela, estica e solta
    INK.crown(f, "segura", (3, c + 9), 8, 0.85, [(0, 0.05), (5, 0.7), (c - 4, 1.5), (c - 2, 2.2), (c, 1.3), (c + 6, 0.1)], seed=4, lean=-0.35, curl=0.6,
              radius=0.1, essential=3, late=4, alpha=[(0, 0.5), (3, 1), (c, 1), (c + 6, 0)])
    INK.drops(f, "estala", c, 30, column(0.45, 2.0), dir="up", speed=(0.14, 0.36), offset=(0, 0.9, 0), size=0.12, essential=True)
    _smoke(f, "sopro", c, 20, column(0.4, 1.8), dir_="up", speed=(0.14, 0.36), offset=(0, 0.9, 0), size=(0.35, 1.0), life=(12, 20))
    f.camera_shake("primeiro", at=(c, c + 9), range=(4, 12), freq=11, intensity=smooth([[0, 1.1], [1, 0]]))
    _sound(f, "unfurl", 0, 1.0, pitch_var=0.0)
    _sound(f, "cry", CONST["emerge"]["cry"] - 1, 0.9, pitch_var=0.0)
    return f


# ================================================================================================== sons, prévia e texturas


def sounds():
    def s(name, kind, gain, variants, pt, en):
        return Sound(f"shade_{name}", "shade_blows", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))
    return [
        s("creep", "creep", -10.0, 4, "Uma sombra se arrasta no chão", "A shadow drags across the floor"),
        s("cleave_fall", "cleave", -2.0, 3, "A sombra parte a pedra", "The shade splits the stone"),
        s("bite_gape", "gape", -4.0, 2, "Uma goela se abre", "A maw stretches open"),
        s("bite_snap", "snap", -1.0, 3, "Dentes se fecham", "Teeth snap shut"),
        s("bite_take", "bite", -5.0, 3, "Algo é arrancado da memória", "Something is torn from memory"),
        s("thread", "thread", -12.0, 3, "Um fio se estica", "A thread pulls taut"),
        s("snatch", "snatch", -3.0, 3, "Dedos longos disparam", "Long fingers lash out"),
        s("inhale", "inhale", -7.0, 2, "A sombra puxa o ar", "The shade draws in the air"),
        s("burst", "burst", 0.0, 2, "A sombra grita", "The shade screams"),
        s("cry", "cry", -5.0, 1, "A sombra grita", "The shade screams"),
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
PREVIEW = {i: _FLOOR for i in ("shade_cleave_shadow", "shade_cleave_draw", "shade_cleave_fall", "shade_bite_gape", "shade_bite_snap", "shade_claw_thread", "shade_claw_snatch",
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


MAW = {"anchor": "bone", "bone": "shade_head", "offset": [0, 9.5, -4]}      # a goela, na cabeça dela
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
    (c0, c1), (b0, b1), (g0, g1), (s0, s1), (r0, r1) = map(at, ("cleave", "bite", "claw", "scream", "sweep"))
    add("shade_cleave", _cue(c0, "shade_cleave_shadow", **on), _cue(c0, "shade_cleave_draw", **CR.SWORD), _cue(c1, "shade_cleave_fall"))
    add("memory_bite", _cue(b0, "shade_bite_gape", tether=True, **MAW), _cue(b1 - 1, "shade_bite_snap", **MAW))
    add("claw_pull", *(_cue(g0 + (i % 2), "shade_claw_thread", anchor="bone", bone=f"shade_claw_l{i + 1}_3", offset=[0, 5, 0], tether=True) for i in range(4)), _cue(g1 - 2, "shade_claw_snatch", dir="target", **CR.CLAW))
    add("shade_scream", _cue(s0, "shade_scream_draw", **on), _cue(s1, "shade_scream_burst"))
    add("rag_sweep", _cue(r0, "shade_rags_shadow", **on), _cue(r1 - 1, "shade_rags_lash"))
    add("dive_cut", _cue(3, "shade_dive_gather", **CR.SWORD), _cue(d["dash"] - 1, "shade_dive_body", **on), _cue(d["cut"], "shade_dive_land"))
    for anim, t in (("shade_cleave", c1), ("memory_bite", b1), ("claw_pull", g1), ("shade_scream", s1), ("rag_sweep", r1), ("dive_cut", d["dash"])):
        add(anim, _cue(max(0, t - CONST["side"]), "shade_side", **on))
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
