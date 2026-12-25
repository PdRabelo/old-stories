"""Os efeitos do Soldado sem Rosto (`faceless_soldier`), R8 da reforma do Campeão (docs/CAMPEAO_REFORMA.md; ficha em
`art/forge/fichas/faceless_soldier.md`): levantar, os avisos, a alabarda, a machadada, a ceifa, o acerto e o desabar.

A matéria dele não é a da sombra. A sombra é preta, curva e rasteja; o soldado é **cinza clara que cai para cima** e **risco reto**: foi
uma reta (o Iai do capitão) que o partiu, e o corte existe no ar antes de o corpo voltar a existir em volta dele. O violeta aparece só
dentro do corte e no instante do golpe.

O chão avisa a direção além da área: riscos deitados para a frente (a machadada, sai de lado) ou em arco (a ceifa, sai para trás). As
áreas saem de CONST e `apply_soldier` as confere com o `hits` do JSON. As texturas moram em `_faceless_soldier_tex.py`."""
from __future__ import annotations

import math

from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.skills import shade_blows as SB
from forge.fx.v2 import Fx, column, cone, disc, line, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    # tick do impacto, borda da área (blocos do meio do corpo, `shade_blows.area`) e arco (graus): os do JSON (mobs/faceless_soldier.py)
    "chop": {"hit": 18, "reach": 2.6, "arc": 50, "from": 2},
    "reap": {"hit": 18, "reach": 2.5, "arc": 170, "from": 2, "window": 3},
    # ticks da animação (segundos x 20 + 2)
    "rise": {"length": 44, "palm": 13, "heave": 18, "knee": 23, "lock": 39, "visor": 41},
    "fall": {"length": 38, "glow": 3, "visor": 7, "slide": 9, "off": 18, "down": 22, "ash": 25, "gone": 36},
}
MARGIN = 1.06
LEAD = 3                                 # o rastro da alabarda nasce antes do impacto
TIP = [0, -10.0, -48.0]                  # da mão ao fio da ponta, em unidades do osso (32 por bloco: o modelo é k = 2)
CUT_AXIS = (0.0, -0.6, 0.8)              # do ombro esquerdo dele (alto) ao quadril direito (baixo): frente, cima, direita
CUT_Y = 1.17                             # altura do meio do corte (blocos)
WHITE, HOT, GLOW, DEEP, VOID = CI.WHITE, CI.EDGE_HOT, CI.GLOW, CI.DEEP, CI.VOID
SPARK, WISP, ASH, DUST, CHIP, SHARD = CS.SPARK, CS.WISP, CS.ASH, CR.DUST, CR.CHIP, CR.SHARD
PLAIN = "oldstories:iai_white"
BONE, PALE, ASHEN, SOOT = "#efe6dc", "#cfc6cb", "#9d939c", "#5d5560"
_steps = CI._steps


def fx():
    return [rise(), warn("chop"), warn("reap"), edge(), swing(), chop_fall(), reap_sweep(), hit(), collapse()]


# ================================================================================================== peças comuns


def _sound(f, name, at, volume, pitch=1.0, pitch_var=0.06):
    f.sound(f"som_{name}", at=at, sound=f"oldstories:fx.soldier_{name}", volume=volume, pitch=pitch, pitch_var=pitch_var, source="hostile")


def _local(kind):
    """Os ticks do JSON no relógio do efeito: as duas linhas do tempo (levantar e desabar) começam no tick 1."""
    return {q: t - 1 for q, t in CONST[kind].items()}


def _amount(at, n):
    return {"rate": n} if isinstance(at, tuple) else {"burst": n}


def _ash(f, name, at, n, shape, up=(0.01, 0.05), life=(26, 48), offset=(0, 0, 0), size=0.075, dir_="up", lift=-0.0022, color=None, **kw):
    """Cinza que cai para cima: flocos claros que sobem devagar, virando no ar."""
    p = {"drag": 0.965, "turbulence": {"strength": 0.007, "scale": 1.2, "speed": 0.04}, **kw}
    f.particle(name, at=at, sprite=ASH, frames="random", shape=shape, offset=offset, life=life, dir=dir_, speed=up, gravity=lift, roll=True,
               spin=(-0.12, 0.12), size=[[0, size], [1, size * 0.75]], size_var=0.45, color=color or [[0, PALE], [1, ASHEN]],
               alpha=smooth([[0, 0], [0.12, 0.95], [0.75, 0.8], [1, 0]]), **_amount(at, n), **p)


def _puff(f, name, at, n, shape, dir_="out", speed=(0.06, 0.16), size=0.7, offset=(0, 0.12, 0), life=(14, 24), alpha=0.5, ground=0.35, **kw):
    """Nuvem de cinza: a poeira do Campeão, mais clara (metade chão, metade osso)."""
    f.particle(name, at=at, sprite=DUST, frames="random", shape=shape, offset=offset, life=life, dir=dir_, speed=speed,
               size=[[0, 0.22], [1, size]], size_var=0.35, color=PALE, ground_tint=ground, alpha=smooth([[0, alpha], [1, 0]]),
               **_amount(at, n), **{"spread": 0.05, "drag": 0.87, **kw})


def _chips(f, name, at, n, shape, up=(0.10, 0.24), offset=(0, 0.1, 0)):
    f.particle(name, at=at, burst=n, sprite=CHIP, frames="random", shape=shape, offset=offset, life=(12, 22), dir="up", speed=up, spread=0.5,
               gravity=0.045, drag=0.96, collide=True, roll=True, spin=(-0.3, 0.3), size=[[0, 0.11], [1, 0.08]], size_var=0.5, color="#ffffff",
               ground_tint=1.0, alpha=[[0, 1], [0.8, 1], [1, 0]])


def _sparks(f, name, at, n, shape, dir_, speed, offset=(0, 0, 0), life=(6, 12), size=0.09, color=None, **kw):
    f.particle(name, at=at, sprite=SPARK, frames="random", blend="additive", shape=shape, offset=offset, life=life, dir=dir_, speed=speed,
               size=[[0, size], [1, 0.02]], size_var=0.35, color=color or [[0, "#fff6e8"], [0.5, BONE], [1, GLOW]],
               alpha=[[0, 1], [0.6, 0.9], [1, 0]], **_amount(at, n), **{"drag": 0.88, **kw})


def _cut_line(f, name, at, length, width, alpha, essential=False):
    """O corte no ar: um fio reto, fino nas pontas, na inclinação exata do corte do corpo (o escuro em volta e o gume dentro)."""
    n = at[1] - at[0]
    lens = _steps(n, length)
    mid = [[t, -v / 2] for t, v in lens]                      # `along`: a malha nasce no meio do corte e cresce para os dois lados
    base = {"at": at, "form": "cylinder", "segments": 6, "rings": 8, "axis": CUT_AXIS, "offset": (0.0, CUT_Y, 0.0), "height": lens, "along": mid,
            "profile": [[0, 0.02], [0.18, 0.7], [0.5, 1.0], [0.82, 0.7], [1, 0.02]], "texture": PLAIN}
    f.mesh(f"{name}_escuro", radius=width * 2.2, blend="translucent", color=VOID, alpha=_steps(n, [(t, 0.55 * a) for t, a in alpha]), **base)
    f.mesh(f"{name}_halo", radius=width * 1.7, blend="additive", color=GLOW, alpha=_steps(n, [(t, 0.30 * a) for t, a in alpha]), **base)
    f.mesh(f"{name}_fio", essential=essential, radius=width * 0.6, blend="additive", color=HOT, alpha=_steps(n, alpha), **base)


# ================================================================================================== levantar


def rise():
    """O corte volta primeiro: uma reta clara se abre no ar, sozinha, na altura do peito. A cinza sobe do chão para ela, a pedra parte
    onde a mão bate, e o corpo chega por baixo até caber no próprio corte. Quando as metades encaixam, a reta acende e some."""
    k = _local("rise")
    palm, heave, knee, lock, visor, L = (k[q] for q in ("palm", "heave", "knee", "lock", "visor", "length"))
    f = Fx("soldier_rise", name="Soldado: levanta", radius=1.0, length=L + 30)
    _cut_line(f, "risco", (0, lock + 5), [(0, 0.05), (2, 1.5), (5, 1.25), (lock - 1, 1.15), (lock, 1.5), (lock + 5, 1.9)], 0.034,
              [(0, 1), (3, 0.95), (8, 0.55), (knee, 0.45), (lock - 2, 0.3), (lock, 1), (lock + 5, 0)], essential=True)
    # a cinza: do chão em volta para o corte, subindo
    _ash(f, "sobe", (0, knee + 6), [[0, 5], [0.4, 4], [1, 1]], disc(1.0), up=(0.03, 0.09), life=(16, 30), offset=(0, 0.05, 0), essential=True)
    _ash(f, "junta", (2, lock - 6), 1.6, sphere(1.0, inner=0.7), up=(0.05, 0.09), life=(10, 14), offset=(0, 1.0, 0), dir_="in", lift=0.0,
         size=0.06, drag=1.0)
    # a cova: um rasgo reto no chão, na direção do corte, que se abre com os puxões e fecha depois que ele sai
    m = {"map": "forward", "tile": 1.4}
    f.decal("cova", at=(0, L + 26), essential=True, search=2, lift=0.016, subdiv=3, radius=_steps(L + 26, [(0, 0.35), (5, 0.9), (palm, 1.05), (heave, 1.4), (L + 26, 1.4)]),
            edge={"noise": 0.08, "scale": 2.0, "soft": 0.2},
            passes=[{**m, "texture": "oldstories:soldier_grave", "color": VOID, "alpha": _steps(L + 26, [(0, 0.5), (3, 0.96), (lock, 0.9), (L + 26, 0)])},
                    {**m, "texture": "oldstories:soldier_grave_rim", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L + 26, [(0, 0.3), (4, 0.8), (heave, 0.6), (knee, 0.3), (lock, 0.15), (L, 0), (L + 26, 0)])}])
    # o chão: abre em volta dele, parte sob a palma (na frente, à esquerda dele) e solta na puxada
    f.ground_wave("abre", at=1, essential=True, mode="ring", speed=0.35, start=0.3, length=1.3, search=2, life=9,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.30, edge=0.45, jitter=0.7, tilt=0.5)
    _puff(f, "terra", 1, 14, ring(0.45), speed=(0.05, 0.13), size=0.75)
    _chips(f, "torroes", 1, 9, ring(0.4))
    hand = (0.5, 0.06, -0.6)
    _chips(f, "palma_lascas", palm, 8, ring(0.12), up=(0.08, 0.18), offset=hand)
    _puff(f, "palma", palm, 9, ring(0.12), speed=(0.07, 0.15), size=0.5, offset=hand, life=(9, 16))
    _puff(f, "puxada", heave, 12, ring(0.4), speed=(0.05, 0.12), size=0.7)
    _chips(f, "puxada_lascas", heave, 7, ring(0.35))
    _puff(f, "joelho", knee, 10, ring(0.35), speed=(0.05, 0.12), size=0.6)
    # a cinza que escorre do corpo ENQUANTO ele se levanta: esta cai para baixo, ele é que sobe
    f.particle("escorre", at=(heave, lock), rate=[[0, 4], [1, 1]], sprite=ASH, frames="random", shape=column(0.32, 1.1), offset=(0, 0.35, 0),
               life=(12, 20), dir="down", speed=(0.0, 0.03), gravity=0.006, drag=0.98, collide=True, roll=True, spin=(-0.2, 0.2),
               size=[[0, 0.06], [1, 0.05]], size_var=0.4, color=[[0, ASHEN], [1, SOOT]], alpha=[[0, 0.9], [0.8, 0.8], [1, 0]])
    # encaixa e a viseira abre
    _sparks(f, "encaixe", lock, 9, line(0.7), "away", (0.05, 0.14), offset=(0.18, CUT_Y, 0), life=(6, 11))
    _ash(f, "tranco", lock, 10, sphere(0.35), up=(0.04, 0.1), life=(16, 28), offset=(0, CUT_Y, 0), dir_="away")
    _ash(f, "viseira", visor, 7, sphere(0.12), up=(0.05, 0.11), life=(14, 24), offset=(0.32, 1.72, 0), dir_="forward", size=0.055)
    _sound(f, "rise", 0, 0.9)
    _sound(f, "lock", lock, 0.7)
    return f


# ================================================================================================== os avisos


def warn(kind):
    """O chão na área exata do golpe: a fuligem avança dos pés dele até o alcance, riscada na direção em que a lâmina vai passar; a borda
    de osso aparece fraca desde o começo e fecha branca um instante antes."""
    k = CONST[kind]
    h = k["hit"] - k["from"]
    L, R = h + 5, k["reach"] * MARGIN
    f = Fx(f"soldier_{kind}_warn", name={"chop": "Soldado: aviso da machadada", "reap": "Soldado: aviso da ceifa"}[kind], radius=1.0,
           length=L + 1, turn=True)
    m = {"map": "forward", "tile": R}
    f.decal("limite", at=(0, h + 2), essential=True, search=2, lift=0.012, subdiv=2, radius=R, edge={"noise": 0, "scale": 1, "soft": 0.02},
            passes=[{**m, "texture": f"oldstories:soldier_{kind}_limit", "blend": "additive", "color": WHITE,
                     "alpha": _steps(h + 2, [(0, 0), (3, 0.45), (h - 4, 0.65), (h - 1, 1), (h + 2, 0)])}])
    f.decal("riscos", at=(0, L), essential=True, search=2, lift=0.02, subdiv=2,
            radius=_steps(L, [(0, 0.2 * R), (5, 0.55 * R), (h - 3, 0.99 * R), (h - 1, R), (L, R)]), edge={"noise": 0.03, "scale": 1.5, "soft": 0.10},
            passes=[{**m, "texture": f"oldstories:soldier_{kind}", "color": "#120d14", "alpha": _steps(L, [(0, 0.4), (3, 0.92), (h + 1, 0.92), (L, 0)])},
                    {**m, "texture": f"oldstories:soldier_{kind}_lit", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 0.1), (4, 0.35), (h - 3, 0.55), (h - 1, 1), (h + 1, 0.9), (L, 0)])}])
    _ash(f, "levanta", (2, h - 1), 1.6 if kind == "chop" else 3.0, disc(k["reach"] * 0.92, inner=0.5, arc=k["arc"]), up=(0.01, 0.035), life=(10, 18),
         offset=(0, 0.04, 0), size=0.05)
    return f


def edge():
    """A lâmina erguida acende do cabo à ponta enquanto ele arma, e a cinza sobe dela. Presa ao osso da alabarda."""
    h = CONST["chop"]["hit"] - 3
    L = h + 2
    f = Fx("soldier_edge", name="Soldado: a alabarda acende", radius=1.0, length=L + 1)
    grow = _steps(L, [(0, 0.0), (6, 0.6), (h - 2, 1.0), (L, 1.0)])
    f.blade("fio_escuro", at=(0, L), line=0.24, inner=0.5, outer=1.04, lift=0.05, grow=grow, color=VOID,
            alpha=_steps(L, [(0, 0), (4, 0.5), (h, 0.6), (L, 0)]), texture="oldstories:shade_wire_dark")
    f.blade("fio", at=(0, L), essential=True, line=0.08, inner=0.52, outer=1.03, lift=0.10, grow=grow, color=BONE,
            alpha=_steps(L, [(0, 0.2), (h - 4, 0.6), (h - 2, 1), (L, 0.2)]), texture="oldstories:shade_wire", blend="additive")
    _ash(f, "solta", (3, L), 1.5, sphere(0.1), up=(0.01, 0.03), life=(9, 16), size=0.05)
    _sparks(f, "ponta", h - 2, 4, sphere(0.05), "away", (0.04, 0.1), life=(4, 7), size=0.12)
    return f


# ================================================================================================== os golpes


def swing():
    """O rastro da alabarda (os dois golpes): pincel seco de cinza, o fio de osso na ponta, um resto de violeta que apaga primeiro."""
    to = 9
    f = Fx("soldier_swing", name="Soldado: a alabarda corta", radius=1.0, length=to + 14)
    trail = {"at": (0, to), "inner": 0.5, "demo": CS.DEMO}
    f.blade("cinza", essential=True, age=4.5, outer=1.0, color=[[0, BONE], [0.4, PALE], [1, SOOT]], alpha=smooth([[0, 0.85], [0.5, 0.6], [1, 0]]),
            texture="oldstories:soldier_trail", **trail)
    f.blade("violeta", age=2.4, outer=1.0, color=[[0, GLOW], [1, DEEP]], alpha=smooth([[0, 0.2], [1, 0]]), texture="oldstories:soldier_trail",
            blend="additive", **trail)
    f.blade("fio", age=3.2, outer=1.02, color="#fff4e6", alpha=smooth([[0, 1], [0.4, 0.5], [1, 0]]), texture="oldstories:soldier_trail_edge",
            blend="additive", **trail)
    _ash(f, "fica", (1, to - 2), 5, sphere(0.14), up=None, dir_=None, life=(16, 30), size=0.065, along_path=True, inherit=0.06)
    _sound(f, "swing", 1, 0.9)
    return f


def chop_fall():
    """A machadada chega ao chão: a pedra parte numa linha reta só, dos pés ao alcance, e solta lascas ao longo dela."""
    k = CONST["chop"]
    L, R = 40, k["reach"] * MARGIN
    f = Fx("soldier_chop_fall", name="Soldado: a machadada parte o chão", radius=1.0, length=L)
    m = {"map": "forward", "tile": R}
    f.decal("racha", at=(0, L), essential=True, search=2, lift=0.017, subdiv=2, radius=_steps(L, [(0, 0.6 * R), (2, R), (L, R)]),
            edge={"noise": 0.0, "scale": 1, "soft": 0.05},
            passes=[{**m, "texture": "oldstories:soldier_split_dark", "color": VOID, "alpha": _steps(L, [(0, 0.95), (24, 0.85), (L, 0)])},
                    {**m, "texture": "oldstories:soldier_split", "blend": "additive", "color": WHITE, "alpha": _steps(L, [(0, 1), (4, 0.6), (10, 0), (L, 0)])}])
    point = (1.75, 0.08, 0)                                     # onde a cabeça do machado bate
    _sparks(f, "aco", 0, 10, sphere(0.1), "up", (0.12, 0.3), offset=point, spread=0.7, gravity=0.02, collide=True, essential=True)
    for i, x in enumerate((0.9, 1.5, 2.1)):
        _chips(f, f"lascas{i + 1}", 0, (4, 9, 6)[i], sphere(0.18), offset=(x, 0.08, 0), up=(0.1, 0.26))
        _puff(f, f"poeira{i + 1}", 0, (4, 9, 6)[i], sphere(0.15), offset=(x, 0.12, 0), speed=(0.05, 0.14), size=0.65)
    _ash(f, "cinza", 0, 14, ring(0.3), up=(0.05, 0.14), life=(18, 34), offset=(1.7, 0.1, 0), spread=0.05)
    f.camera_shake("peso", at=(0, 7), range=(3, 9), freq=9, roll=0.2, intensity=smooth([[0, 1.0], [1, 0]]))
    _sound(f, "chop", 0, 1.0)
    return f


def reap_sweep():
    """A ceifa passa rente: a cinza do chão se deita na ordem em que a lâmina varre, da direita dele para a esquerda."""
    k = CONST["reap"]
    f = Fx("soldier_reap_sweep", name="Soldado: a ceifa varre", radius=1.0, length=34)
    n = 6
    for i in range(n):
        a = math.radians(72 - 144 * i / (n - 1))
        x, z = math.cos(a), math.sin(a)
        t = round(i * k["window"] / (n - 1))
        r = k["reach"] * 0.74
        # cada tufo gira em volta dele no sentido da lâmina (da direita para a esquerda), e não para fora
        f.particle(f"deita{i + 1}", at=t, burst=8, essential=i in (2, 3), sprite=DUST, frames="random", shape=sphere(0.4), offset=(r * x, 0.2, r * z),
                   life=(12, 20), vortex={"spin": -0.045}, drag=0.88, size=[[0, 0.24], [1, 0.7]], size_var=0.35, color=PALE, ground_tint=0.35,
                   alpha=smooth([[0, 0.55], [1, 0]]))
        _ash(f, f"flocos{i + 1}", t, 5, sphere(0.45), up=(0.03, 0.09), life=(16, 30), offset=(r * x, 0.45, r * z))
    _chips(f, "lascas", 1, 8, ring(1.6, arc=150), up=(0.06, 0.15))
    _sound(f, "reap", 0, 0.85)
    return f


def hit():
    """Pegou: um risco reto atravessa o peito, na inclinação do corte dele, e a cinza estoura para trás de quem levou."""
    f = Fx("soldier_hit", name="Soldado: acerta", radius=1.0, length=30)
    n = 6
    lens = _steps(n, [(0, 0.3), (1, 1.05), (n, 1.25)])
    line_ = {"at": (0, n), "form": "cylinder", "segments": 6, "rings": 8, "axis": (0.0, 0.55, -0.83), "offset": (-0.85, 0.05, 0), "height": lens,
             "along": [[t, -v / 2] for t, v in lens], "profile": [[0, 0.02], [0.25, 0.8], [0.5, 1], [0.75, 0.8], [1, 0.02]], "texture": PLAIN}
    f.mesh("risco_halo", radius=0.024, blend="additive", color=DEEP, alpha=_steps(n, [(0, 0.35), (2, 0.2), (n, 0)]), **line_)
    f.mesh("risco", essential=True, radius=0.014, blend="additive", color="#fff4e6", alpha=_steps(n, [(0, 1), (2, 0.7), (n, 0)]), **line_)
    _sparks(f, "faisca", 0, 10, sphere(0.3), "away", (0.1, 0.26), offset=(-0.7, 0.05, 0), size=0.055, essential=True)
    _ash(f, "estouro", 0, 18, sphere(0.25), up=(0.08, 0.24), life=(14, 26), dir_="forward", spread=0.08, drag=0.9, size=0.08)
    _puff(f, "nuvem", 0, 8, sphere(0.25), dir_="forward", speed=(0.06, 0.18), size=0.6, offset=(0, 0, 0), life=(9, 16), ground=0.0, alpha=0.45,
          spread=0.09)
    _sound(f, "hit", 0, 0.9)
    return f


# ================================================================================================== desabar


def collapse():
    """Morre pela segunda vez, igual à primeira: a reta acende, a metade de cima escorrega por ela e cai do lado; as duas viram cinza, e a
    cinza sobe. Fica um montinho no chão, que também se desfaz."""
    k = _local("fall")
    glow, slide, off, down, ash, gone, L = (k[q] for q in ("glow", "slide", "off", "down", "ash", "gone", "length"))
    f = Fx("soldier_collapse", name="Soldado: desaba em cinza", radius=1.0, length=L + 62)
    _cut_line(f, "corte", (0, slide + 5), [(0, 0.3), (glow, 1.7), (slide, 1.4), (slide + 5, 2.0)], 0.04,
              [(0, 0.3), (glow, 1), (slide, 0.8), (slide + 5, 0)], essential=True)
    _sparks(f, "estala", glow, 10, line(0.7), "away", (0.06, 0.16), offset=(0.18, CUT_Y, 0))
    # a cinza escorre das duas bordas enquanto a metade desliza: fio de areia, para baixo
    f.particle("areia", at=(glow, off - 1), rate=[[0, 3], [0.6, 9], [1, 4]], essential=True, sprite=ASH, frames="random", shape=column(0.28, 0.3),
               offset=(0.05, CUT_Y - 0.15, 0.1), life=(10, 16), dir="down", speed=(0.0, 0.05), gravity=0.022, drag=0.98, collide=True, roll=True,
               spin=(-0.2, 0.2), size=[[0, 0.06], [1, 0.05]], size_var=0.45, color=[[0, PALE], [1, ASHEN]], alpha=[[0, 1], [0.85, 0.9], [1, 0]])
    # a metade de cima bate no chão, à direita dele
    side = (0.1, 0.12, 0.85)
    _puff(f, "queda", down, 18, ring(0.3), offset=side, speed=(0.07, 0.18), size=0.85, essential=True)
    _chips(f, "queda_lascas", down, 7, ring(0.25), offset=(side[0], 0.1, side[2]), up=(0.07, 0.16))
    f.camera_shake("cai", at=(down, down + 6), range=(2, 7), freq=9, intensity=smooth([[0, 0.7], [1, 0]]))
    # as duas metades se desfazem: a nuvem esconde o achatar, e a cinza sobe
    for i, (x, z, r) in enumerate(((0.0, 0.0, 0.38), (side[0], 1.25, 0.55))):
        _puff(f, f"desfaz{i + 1}", (ash - 2, gone), [[0, 6], [0.5, 6], [1, 1]], disc(r), dir_="up", speed=(0.01, 0.05), size=0.95, life=(14, 24),
              offset=(x, 0.2, z), alpha=0.36, ground=0.1)
        _ash(f, f"vai{i + 1}", (ash - 2, gone + 6), [[0, 4], [0.5, 8], [1, 2]], column(r, 0.4), up=(0.03, 0.09), life=(28, 52), offset=(x, 0.1, z),
             essential=i == 0)
    f.decal("montinho", at=(ash, L + 60), essential=True, search=2, lift=0.02, subdiv=3, radius=1.5, edge={"noise": 0.0, "scale": 1, "soft": 0.02},
            passes=[{"map": "forward", "tile": 1.5, "texture": "oldstories:soldier_heap", "color": WHITE,
                     "alpha": _steps(L + 60 - ash, [(0, 0), (gone - ash - 3, 1), (L + 25 - ash, 1), (L + 60 - ash, 0)])}])
    _ash(f, "resto", (gone + 4, L + 40), 0.7, disc(0.8), up=(0.01, 0.03), life=(24, 40), offset=(0, 0.05, 0.35), size=0.055)
    _sound(f, "collapse", 0, 0.95)
    return f


# ================================================================================================== sons, prévia e texturas


def sounds():
    def s(name, kind, gain, variants, pt, en):
        return Sound(f"soldier_{name}", "faceless_soldier", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))
    return [
        s("rise", "rise", -5.0, 3, "Um soldado se arranca do chão", "A soldier drags itself from the ground"),
        s("lock", "lock", -8.0, 3, "Metades de armadura se encaixam", "Halves of armor lock together"),
        s("draw", "draw", -9.0, 4, "Um soldado ergue a alabarda", "A soldier raises its halberd"),
        s("swing", "swing", -3.0, 4, "Uma alabarda corta o ar", "A halberd cuts the air"),
        s("chop", "chop", -1.0, 4, "Uma alabarda parte a pedra", "A halberd splits the stone"),
        s("reap", "reap", -7.0, 3, "Cinza varrida do chão", "Ash swept across the floor"),
        s("hit", "hit", -1.0, 3, "Uma alabarda acerta", "A halberd strikes"),
        s("hurt", "hurt", -4.0, 4, "Armadura vazia amassa", "Hollow armor dents"),
        s("step", "step", -13.0, 5, "Passos de malha", "Mail footsteps"),
        s("collapse", "collapse", -3.0, 3, "Um soldado desaba em cinza", "A soldier crumbles to ash"),
    ]


_FLOOR = {"seed": 5, "ground": "#6f6b66", "view": {"yaw": 30, "pitch": 30, "ppb": 48, "center": (0.0, 0.8, 0.0)}}
PREVIEW = {i: _FLOOR for i in ("soldier_rise", "soldier_chop_warn", "soldier_reap_warn", "soldier_edge", "soldier_swing", "soldier_chop_fall",
                               "soldier_reap_sweep", "soldier_collapse")}
PREVIEW["soldier_hit"] = {"seed": 5, "ground": "#6f6b66", "view": {"yaw": 60, "pitch": 14, "ppb": 90, "center": (0.0, 0.2, 0.0)}}


def world_textures():
    from forge.fx.skills import _faceless_soldier_tex as T
    return T.world_textures(CONST, MARGIN)


# ================================================================================================== no JSON


def apply_soldier(data):
    """Os cues no JSON do soldado; confere tempo, alcance e arco com `CONST`."""
    model = data["model"]
    boss = model["boss"]
    moves = boss.setdefault("moves", {})
    by = {a["anim"]: a for a in model["attacks"]}
    tip = {"anchor": "bone", "bone": "halberd", "offset": TIP}
    for kind, fall in (("chop", "soldier_chop_fall"), ("reap", "soldier_reap_sweep")):
        k, h = CONST[kind], by[kind]["hits"][0]
        CR._check(kind, (h["tick"], SB.area(h, model), h["arc"]), (k["hit"], k["reach"], k["arc"]))
        CR._check(f"{kind} (janela)", h.get("window", 0), k.get("window", 0))
        h["hit_fx"] = "soldier_hit"
        moves.setdefault(kind, {})["fx"] = [
            CR._cue(k["from"], f"soldier_{kind}_warn", follow=True), CR._cue(k["from"], "soldier_edge", **tip),
            CR._cue(k["hit"] - LEAD, "soldier_swing", **tip), CR._cue(k["hit"], fall)]
    minion = boss["minion"]
    CR._check("levanta", model["dormant"]["wake_ticks"], CONST["rise"]["length"])
    CR._check("desaba", minion["vanish_ticks"], CONST["fall"]["length"])
    minion["wake_fx"] = [CR._cue(1, "soldier_rise")]
    minion["vanish_fx"] = [CR._cue(1, "soldier_collapse")]
    return data
