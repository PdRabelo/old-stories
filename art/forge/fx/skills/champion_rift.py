"""O corte que fica no ar (`champion_rift`): corte atrasado, ricochete no pilar, o X da cruz e as cicatrizes do Eco. Segunda volta do parecer
do Campeão (2026-12-26): os golpes antigos eram um risco fino no chão e bolinhas roxas; o corte em si não aparecia.

A ideia é uma só, e serve para os quatro golpes: **ele passa e o ar fica cortado; o corte só abre depois.**

1. `champion_rift_ground_N` (um por bloco de linha, no chão): a trava. Dois fios mostram a largura exata do dano e se fecham sobre a linha
   como uma tesoura: quando se encostam, é agora. O cascalho pula cada vez mais.
2. `champion_rift_hang_N` (a linha inteira, do passo ao corte): o fio que a espada deixou no ar, na altura do peito. Nasce com ele, some
   quase todo, e volta tremendo, cada vez mais teso e mais claro.
3. `champion_rift_open_N` (a linha inteira, no corte): o fio se rasga. É uma lente de verdade (tubo achatado, com barriga), escura por
   dentro e com a beirada em brasa; abre em dois ticks, segura e se fecha. De ponta, na cara de quem está na linha, vira um olho em pé.
4. `champion_rift_gash_N` (um por bloco): o chão embaixo se abre num sulco, com cascalho e duas cortinas de pó.

`champion_cross_*` é a versão da Noite: dois rasgos em X, mais altos, de vidro negro, que estouram juntos e chovem cacos.
`champion_scar_a/b` e `champion_scar_break`: o talho que o Eco esquece no ar: um rasgo curto e torto que bate como coração, cada vez mais
depressa, e puxa a poeira do tamanho exato do estouro.

Os ids antigos `champion_line_risk_3` e `champion_line_cut_3` continuam em `champion_hazards`: são do mergulho da sombra, aprovado."""
from __future__ import annotations

import math

import numpy as np

from forge.fx.skills import _ink as INK
from forge.fx.skills import champion_hazards as CH
from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, disc, line, smooth, sources, sphere

CONST = {
    "hang": 14,              # ticks do começo do passo até o corte (corte atrasado e ricochete)
    "cross": (30, 18),       # idem, os dois passos da cruz (o X abre junto)
    "dash": 4,               # ticks do passo: o fio nasce nessa velocidade
    "width": 0.8,            # largura do dano da linha (`line_hits.width`)
    "cross_width": 0.9,
    "risk": 36,              # duração de projeto da marca no chão (`line_marker.fx_ticks`): acaba no corte
    "scar_delay": 20,        # a cicatriz estoura 20 ticks depois
    "scar_blast": 1.5,       # o raio do estouro
    "high": 1.15,            # altura do corte
}
PHASES = (1, 2, 3)
SPARK, WISP, DUST, CHIP, SHARD = CS.SPARK, CS.WISP, CH.DUST, CH.CHIP, "oldstories:rift_shard"
SKIN, LINES, EDGE, GASH, GASH_LIT = (f"oldstories:rift_{k}" for k in ("skin", "lines", "edge", "gash", "gash_lit"))
PLAIN = "oldstories:iai_white"
_steps = CI._steps
#  por dentro do rasgo, a beirada, a luz
TONE = {1: ("#1c222b", "#ffe9c4", "#fff3dc"), 2: ("#1c1326", "#e2bdff", "#f0dcff"), 3: ("#09040e", "#b566ff", "#d9a6ff")}
LENS = [[0, 0.0], [0.04, 0.16], [0.14, 0.46], [0.3, 0.8], [0.5, 1.0], [0.7, 0.8], [0.86, 0.46], [0.96, 0.16], [1, 0.0]]


_torn = INK.torn
THREAD = [[0, 0.1], [0.03, 1.0], [0.97, 1.0], [1, 0.1]]


def fx():
    out = []
    for n in PHASES:
        out += [ground(n), hang(f"champion_rift_hang_{n}", n, CONST["hang"]), opened(n), gash(f"champion_rift_gash_{n}", n)]
    a, b = CONST["cross"]
    return out + [hang("champion_cross_hang_a", 3, a), hang("champion_cross_hang_b", 3, b), cross_open(), gash("champion_cross_gash", 3, heavy=True),
                  scar("a"), scar("b"), scar_break()]


# ================================================================================================== peças


def rope(f, name, at, *, radius, reach=((0, 1),), squash=(1.0, 1.0), y=None, **kw):
    """Um tubo da ponta em que ele saiu até a ponta em que parou (`FxInstance.tether` com os pontos da linha)."""
    n = at[1] - at[0]
    rings = kw.pop("rings", 24)
    alpha = kw.pop("alpha", [(0, 1), (n, 1)])
    f.mesh(name, at=at, form="cylinder", tether=True, rings=rings, height=_steps(n, list(reach) + [(n, reach[-1][1])]), radius=_steps(n, radius),
           squash=squash, offset=(0, CONST["high"] if y is None else y, 0), alpha=_steps(n, alpha), **kw)


def _tear(f, at, n, size, *, name="rasgo", roll=0.0, essential=True, thin=0.2, y=None, tone=None, seed=3, peak=0.5, late=0):
    """O rasgo: por dentro escuro, com a pele riscada correndo; a beirada acesa pelo ângulo; no meio um fio branco que some primeiro.
    `size`: [(tick, meia altura)]; `late`: ticks de atraso (os rasgos menores vêm atrás do grande)."""
    dark, rim, light = tone or TONE[n]
    a0, L = at[0] + late, at[1] - at[0] - late
    size = [(t, v) for t, v in size if t < L] + [(L, 0.0)]
    top, wob = max(v for _, v in size), {"amp": 0.10, "freq": 2.2, "speed": 0.0}
    kw = dict(roll=roll, y=y, essential=essential, sway=wob, rings=44, profile=_torn(seed, peak))
    rope(f, name, (a0, a0 + L), radius=size, reach=[(0, 0.35), (1.5, 1.0)], squash=(1.0, thin), segments=14, texture=SKIN, repeat=(2, 3), scroll=(0.0, -0.09),
         blend="translucent", bright=True, color=dark, rim={"color": rim, "strength": 1.0, "power": 1.15}, alpha=[(0, 1), (L, 1)], **kw)
    rope(f, f"{name}_gume", (a0, a0 + 6), radius=[(0, 0.08 * top), (1, 0.21 * top), (3, 0.10 * top), (6, 0.01)], reach=[(0, 0.4), (1.2, 1.0)],
         squash=(1.0, thin * 0.9), segments=8, texture=PLAIN, blend="additive", color=light, alpha=[(0, 1), (3, 1), (6, 0)], **kw)
    if late:
        return
    rope(f, f"{name}_clarao", (a0, a0 + 5), radius=[(0, 0.5 * top), (1, 1.5 * top), (5, 1.0 * top)], squash=(1.0, 0.6), segments=16, texture=PLAIN, blend="additive",
         color=light, soft=0.95, alpha=[(0, 0.0), (1, 0.12), (5, 0)], **{**kw, "profile": LENS, "essential": False})


def _chips(f, at, n, shape, up=(0.12, 0.3), size=0.09, **kw):
    amount = {"rate": n} if isinstance(at, tuple) else {"burst": n}
    f.particle(kw.pop("name", "cascalho"), at=at, sprite=CHIP, frames="random", shape=shape, offset=(0, 0.08, 0), life=(9, 17), dir="up", speed=up,
               spread=kw.pop("spread", 0.55), gravity=0.045, collide=True, size=[[0, size], [1, size * 0.8]], size_var=0.5, color="#ffffff",
               ground_tint=1.0, alpha=[[0, 1], [0.85, 1], [1, 0]], **amount, **kw)


# ================================================================================================== a linha


def ground(n):
    """A trava no chão, um bloco dela."""
    L, close = CONST["risk"], CONST["hang"]
    f = Fx(f"champion_rift_ground_{n}", name=f"Campeão: a linha travada (fase {n})", radius=0.6, length=L + 1)
    m = {"map": "forward", "tile": 1.0}
    flat = {"noise": 0.0, "scale": 1.4, "soft": 0.01}
    glow, a0 = TONE[n][2], L - close
    kw = dict(essential=True, search=3, subdiv=4, radius=0.94, edge=flat)
    f.decal("risco", at=(0, L), lift=0.012, passes=[{**m, "texture": "oldstories:rift_scratch", "color": "#0d0a10", "alpha": _steps(L, [(0, 0), (3, 0.7), (L, 0.9)])}], **kw)
    #  parados até ele partir; daí fecham em `close` ticks
    f.decal("beiras", at=(0, a0), lift=0.016, passes=[{**m, "texture": EDGE, "blend": "additive", "color": glow, "alpha": _steps(a0, [(0, 0), (3, 0.34), (a0, 0.34)])},
                                                       {**m, "texture": EDGE + "_b", "blend": "additive", "color": glow, "alpha": _steps(a0, [(0, 0), (3, 0.34), (a0, 0.34)])}], **kw)
    f.decal("fecha", at=(a0, L), lift=0.016, passes=[
        {**m, "texture": EDGE + "_in", "scroll": [0.0, -SHUT], "blend": "additive", "color": glow, "alpha": _steps(close, [(0, 0.34), (close - 5, 0.55), (close, 1)])},
        {**m, "texture": EDGE + "_in_b", "scroll": [0.0, SHUT], "blend": "additive", "color": glow, "alpha": _steps(close, [(0, 0.34), (close - 5, 0.55), (close, 1)])}], **kw)
    f.particle("treme", at=(a0 + 2, L), rate=[[0, 0.15], [1, 1.1]], sprite=CHIP, frames="random", shape=disc(0.42), offset=(0, 0.04, 0), life=(4, 7), dir="up",
               speed=(0.05, 0.11), spread=0.2, gravity=0.03, size=[[0, 0.05], [1, 0.05]], size_var=0.5, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [1, 0.8]])
    return f


def hang(ident, n, gap):
    """O fio que a espada deixou no ar. `gap`: ticks até o corte."""
    dark, rim, light = TONE[n]
    D, calm = CONST["dash"], gap - 9
    f = Fx(ident, name="Campeão: o corte suspenso", radius=1.0, length=gap + 1)
    grow = [(0, 0.02), (D, 1.0)]
    #  o ar riscado: claro enquanto ele passa, quase apagado depois
    rope(f, "fio", (0, calm + 1), radius=[(0, 0.022), (D, 0.026), (calm + 1, 0.009)], reach=grow, essential=True, segments=6, profile=THREAD, texture=PLAIN,
         blend="additive", color=light, alpha=[(0, 1), (D, 1), (min(calm, D + 3), 0.45), (calm + 1, 0.35)])
    f.sheet("sopro", at=(0, D + 5), plane="face", width=_steps(D + 5, [(0, 0.25), (D, 0.5), (D + 5, 0.85)]), taper=[[0, 0.3], [0.5, 1], [1, 0.3]],
            lift=CONST["high"], span={"from": _steps(D + 5, [(0, 0), (D, 0.0), (D + 5, 0.8)]), "to": _steps(D + 5, [(0, 0.05), (D, 1), (D + 5, 1)]), "soft": 0.2},
            texture=LINES, blend="additive", bright=True, color=light, alpha=_steps(D + 5, [(0, 0.65), (D, 0.6), (D + 5, 0)]))
    #  volta tremendo: três cordas quase juntas, que engrossam até virar uma fresta
    for i, (r, amp, sp) in enumerate(((0.020, 0.018, 2.3), (0.012, 0.035, 3.1), (0.010, 0.055, 2.7))):
        rope(f, f"treme{i + 1}", (calm, gap), radius=[(0, r * 0.4), (6, r), (9, r * (2.4 if i == 0 else 1.2))], essential=i == 0, segments=6, profile=THREAD,
             sway={"amp": amp, "freq": 3.0 + i, "speed": sp}, texture=INK.MEMORY, repeat=(1, 3), scroll=(0.0, 0.16 + 0.05 * i), blend="additive", color=light,
             alpha=[(0, 0.1), (5, 0.55), (8, 1.0), (9, 1.0)])
    rope(f, "fresta", (gap - 5, gap), radius=[(0, 0.0), (3, 0.05), (5, 0.12)], squash=(1.0, 0.45), essential=True, segments=8, profile=LENS, texture=SKIN,
         repeat=(1, 3), blend="translucent", bright=True, color=dark, rim={"color": rim, "strength": 1.0, "power": 1.0}, alpha=[(0, 0), (2, 1), (5, 1)])
    return f


def opened(n):
    """O corte abre."""
    L = 13
    f = Fx(f"champion_rift_open_{n}", name=f"Campeão: o corte abre (fase {n})", radius=1.0, length=26)
    _tear(f, (0, L), n, [(0, 0.12), (1, 0.78), (2, 0.98), (5, 0.8), (9, 0.3)], roll=0.3, thin=0.16, seed=3, peak=0.42)
    _tear(f, (0, L), n, [(0, 0.08), (1, 0.42), (2, 0.5), (5, 0.36)], name="rasgo_b", roll=1.05, thin=0.14, y=CONST["high"] + 0.28, seed=8, peak=0.7, late=1, essential=False)
    _tear(f, (0, L), n, [(0, 0.08), (1, 0.38), (2, 0.46), (5, 0.3)], name="rasgo_c", roll=-0.85, thin=0.14, y=CONST["high"] - 0.34, seed=13, peak=0.25, late=2, essential=False)
    f.sheet("riscos", at=(0, 6), plane="face", width=_steps(6, [(0, 0.9), (1, 1.9), (6, 2.5)]), taper=[[0, 0.35], [0.5, 1], [1, 0.35]], lift=CONST["high"],
            texture=LINES, blend="additive", bright=True, color=TONE[n][2], alpha=_steps(6, [(0, 1), (2, 0.6), (6, 0)]))
    _spill(f, n, 26, 18)
    f.camera_shake("tranco", at=(0, 7), range=(4, 12), freq=11, roll=0.35, intensity=smooth([[0, 1.3], [1, 0]]))
    f.sound("som_abre", at=0, sound="oldstories:fx.champion_rift_open", volume=1.15, pitch=1.0 if n < 3 else 0.9, pitch_var=0.05, source="hostile")
    return f


def _spill(f, n, bits, smoke, y=1.1, glass=False):
    """O que sai do rasgo: faíscas compridas para os lados, fiapos que sobem, e a mancha da fase."""
    light = TONE[n][2]
    for name, dir_ in (("solta", "up"), ("cai", "down")):
        f.particle(name, at=0, burst=bits // 2, essential=True, sprite=SPARK, frames="random", blend="additive", shape=sources(0.12), offset=(0, y, 0),
                   life=(5, 10), dir=dir_, speed=(0.12, 0.34), spread=0.7, drag=0.86, gravity=0.012, collide=True, size=[[0, 0.1], [1, 0.02]], size_var=0.5,
                   color=[[0, "#ffffff"], [0.4, light], [1, "#c98a4a" if n == 1 else CS.VIOLET]], alpha=[[0, 1], [1, 0]])
    f.particle("ar", at=0, burst=smoke, sprite=WISP, frames="random", shape=sources(0.3), offset=(0, y, 0), life=(9, 16), dir="up", speed=(0.02, 0.08),
               spread=1.0, drag=0.88, size=[[0, 0.3], [1, 0.85]], size_var=0.4,
               color=[[0, "#cfd2d6"], [1, "#8f9298"]] if n == 1 else [[0, "#4a2a63"], [1, "#0e0715"]], alpha=smooth([[0, 0.5 if n == 1 else 0.75], [1, 0]]))


def gash(ident, n, heavy=False):
    """O chão embaixo do corte, um bloco: o sulco, o cascalho e o pó que sobe em cortina."""
    L = 70 if heavy else 52
    f = Fx(ident, name="Campeão: o sulco", radius=0.6, length=L)
    m = {"map": "forward", "tile": 1.0}
    light = TONE[n][2] if n < 3 else CI.GLOW
    f.decal("sulco", at=(0, L - 1), essential=True, search=3, lift=0.018, subdiv=4, radius=0.94, edge={"noise": 0.0, "scale": 1.4, "soft": 0.01},
            passes=[{**m, "texture": GASH, "color": "#0a070d", "alpha": smooth([[0, 1], [0.6, 0.85], [1, 0]])},
                    {**m, "texture": GASH_LIT, "blend": "additive", "color": light, "alpha": _steps(L - 1, [(0, 1), (4, 0.9), (16, 0.35), (30 if heavy else 22, 0), (L - 1, 0)])}])
    _chips(f, 0, 7 if heavy else 5, line(1.0), up=(0.14, 0.34 if heavy else 0.28), size=0.11, essential=True)
    f.particle("cortina", at=0, burst=6, essential=True, sprite=DUST, frames="random", shape=line(1.0), offset=(0, 0.1, 0), life=(11, 20), dir="up",
               speed=(0.07, 0.2 if heavy else 0.15), spread=0.35, drag=0.86, size=[[0, 0.28], [1, 0.8 if heavy else 0.65]], size_var=0.35, color="#ffffff",
               ground_tint=0.85, alpha=smooth([[0, 0.55], [1, 0]]))
    if n >= 2:
        INK.fume(f, "mancha", (0, 14), 0.35, line(1.0), speed=(0.01, 0.05), size=(0.15, 0.5), life=(9, 16), alpha=0.6)
    return f


# ================================================================================================== a cruz


def cross_open():
    """Uma perna do X: o rasgo grande, de vidro negro. Abre, trinca e desaba em cacos."""
    L = 17
    f = Fx("champion_cross_open", name="Campeão: a cruz abre", radius=1.0, length=44)
    tone = ("#0a0410", "#c77bff", "#ecd2ff")
    _tear(f, (0, L), 3, [(0, 0.2), (1, 1.4), (2, 1.75), (7, 1.5), (12, 0.5)], roll=0.12, thin=0.13, y=1.35, tone=tone, seed=21, peak=0.5)
    _tear(f, (0, L), 3, [(0, 0.1), (1, 0.62), (2, 0.74), (6, 0.55)], name="rasgo_b", roll=0.95, thin=0.13, y=1.75, tone=tone, seed=27, peak=0.3, late=1)
    _tear(f, (0, L), 3, [(0, 0.1), (1, 0.6), (2, 0.7), (6, 0.5)], name="rasgo_c", roll=-0.8, thin=0.13, y=0.85, tone=tone, seed=33, peak=0.72, late=2, essential=False)
    #  a segunda pele: o clarão trincado que corre por fora do vidro
    rope(f, "trinca", (1, 11), radius=[(0, 1.6), (1, 1.79), (6, 1.55), (10, 1.0)], squash=(1.0, 0.145), roll=0.12, y=1.35, essential=True, segments=14, rings=44, profile=_torn(21, 0.5),
         sway={"amp": 0.10, "freq": 2.2, "speed": 0.0}, texture="oldstories:rift_shatter", repeat=(3, 2), blend="additive", color="#b98ae0",
         alpha=[(0, 0.1), (2, 0.75), (7, 0.55), (10, 0)])
    f.sheet("riscos", at=(0, 7), plane="face", width=_steps(7, [(0, 1.2), (1, 3.0), (7, 3.8)]), taper=[[0, 0.35], [0.5, 1], [1, 0.35]], lift=1.35,
            texture=LINES, blend="additive", bright=True, color="#d9a6ff", alpha=_steps(7, [(0, 0.9), (2, 0.5), (7, 0)]))
    _spill(f, 3, 30, 22, y=1.3)
    for name, at, k, sp in (("cacos", 1, 34, (0.1, 0.34)), ("chuva", 9, 26, (0.02, 0.1))):
        f.particle(name, at=at, burst=k, essential=name == "cacos", sprite=SHARD, frames="random", shape=sources(0.35), offset=(0, 1.35 if at < 5 else 2.0, 0),
                   life=(14, 26), dir="up", speed=sp, spread=1.1, gravity=0.045, drag=0.97, collide=True, spin=(-0.45, 0.45), roll=True,
                   size=[[0, 0.15], [1, 0.12]], size_var=0.6, color=[[0, "#f3e4ff"], [0.3, "#7a4aa0"], [1, "#1c1026"]], alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.camera_shake("tranco", at=(0, 12), range=(5, 16), freq=9, roll=0.45, intensity=smooth([[0, 2.0], [0.3, 1.2], [1, 0]]))
    f.sound("som_abre", at=0, sound="oldstories:fx.champion_cross_open", volume=1.0, pitch_var=0.05, source="hostile")
    return f


# ================================================================================================== a cicatriz do Eco


BEATS = (1, 7, 12, 15, 17.5, 19.2)          # a batida, cada vez mais curta


def scar(side):
    """Um talho curto parado no ar, torto, com barriga. Bate como coração e puxa a poeira de onde o estouro vai alcançar."""
    D, R = CONST["scar_delay"], CONST["scar_blast"]
    lean = {"a": (0.18, 0.86, 0.48), "b": (-0.22, 0.80, -0.56)}[side]
    f = Fx(f"champion_scar_{side}", name="Eco: o talho esquecido no ar", radius=1.0, length=D + 1)
    size, lit = [(0, 0.02)], [(0, 1.0)]
    for i, t in enumerate(BEATS):
        base = 0.11 + 0.028 * i
        size += [(t, base * 1.75), (t + (1.8 if i < 3 else 0.9), base)]
        lit += [(t, 1.0), (t + (1.8 if i < 3 else 0.9), 0.32 + 0.09 * i)]
    size, lit = [q for q in size if q[0] <= D], [q for q in lit if q[0] <= D]
    length = [(0, 0.5), (2, 1.25), (D, 1.7)]
    half = [(t, -v / 2) for t, v in length]
    kw = dict(form="cylinder", rings=18, axis=lean, height=_steps(D, length), along=_steps(D, half), profile=_torn(4 if side == "a" else 9, 0.46, 0.1, 0.16, 14), lean=(0.34, 0.1))
    f.mesh("talho", at=(0, D), essential=True, segments=14, radius=_steps(D, size), squash=(1.0, 0.34), spin=0.035, texture=SKIN, repeat=(2, 2), scroll=(0.0, -0.05),
           blend="translucent", bright=True, color="#0a0410", rim={"color": "#c77bff", "strength": 1.0, "power": 1.1}, alpha=_steps(D, [(0, 1), (D, 1)]), **kw)
    f.mesh("gume", at=(0, D), essential=True, segments=8, radius=_steps(D, [(t, 0.26 * v) for t, v in size]), squash=(1.0, 0.34), spin=0.035, texture=PLAIN,
           blend="additive", color="#ecd2ff", alpha=_steps(D, lit), **kw)
    #  a casca do tamanho do estouro: só a beirada se vê, e pulsa junto
    f.mesh("alcance", at=(4, D), form="sphere", essential=True, segments=28, rings=16, offset=(0, 0, 0), along=-R, radius=R, height=0.0, texture=PLAIN, blend="additive",
           color="#000000", rim={"color": "#8a4ac2", "strength": 1.0, "power": 4.0},
           alpha=_steps(D - 4, [(0, 0), (3, 0.16), (8, 0.28), (8.5, 0.5), (10, 0.25), (11, 0.6), (12.5, 0.35), (13.5, 0.8), (16, 1.0)]))
    f.particle("puxa", at=(1, D - 2), rate=[[0, 1.2], [1, 4.0]], essential=True, sprite=WISP, frames="random", shape=sphere(R, inner=0.85), life=(7, 9), dir="in",
               speed=(0.13, 0.17), drag=1.0, size=[[0, 0.34], [1, 0.05]], size_var=0.35, color=[[0, "#6a3a8c"], [1, "#efdcff"]], alpha=smooth([[0, 0], [0.35, 0.55], [1, 0.9]]))
    f.light("luz", at=(0, D), size=_steps(D, [(0, 0.8), (D, 1.5)]), color=CI.GLOW, alpha=_steps(D, [(t, 0.5 * v) for t, v in lit]))
    f.sound("som_bate", at=0, sound="oldstories:fx.champion_scar_pulse", volume=0.55, pitch_var=0.08, source="hostile")
    return f


def scar_break():
    """Estoura: some para dentro num piscar e volta como casca de vidro do tamanho do dano."""
    R = CONST["scar_blast"]
    f = Fx("champion_scar_break", name="Eco: o talho estoura", radius=1.0, length=22)
    f.mesh("casca", at=(0, 5), form="sphere", essential=True, segments=28, rings=16, along=_steps(5, [(0, -0.3 * R), (1.5, -0.95 * R), (5, -1.06 * R)]),
           radius=_steps(5, [(0, 0.3 * R), (1.5, 0.95 * R), (5, 1.06 * R)]), height=0.0, texture=SKIN, repeat=(5, 1), blend="additive",
           color="#000000", rim={"color": "#e2bdff", "strength": 1.0, "power": 2.4}, alpha=_steps(5, [(0, 1), (2, 0.8), (5, 0)]))
    #  as pontas: quatro lascas de luz que furam a casca, cada uma para um lado
    for i, (ax, k) in enumerate((((0.3, 0.9, 0.3), 1.15), ((0.9, -0.2, 0.4), 0.95), ((-0.4, 0.25, 0.9), 1.0), ((0.5, 0.45, -0.75), 0.85))):
        f.mesh(f"ponta{i + 1}", at=(0, 4), form="cylinder", essential=i < 2, segments=8, rings=16, axis=ax, squash=(1.0, 0.4), profile=_torn(40 + i, 0.5, 0.04, 0.2, 14),
               height=_steps(4, [(0, 1.2 * k), (1, 2 * R * k), (4, 2.15 * R * k)]), along=_steps(4, [(0, -0.6 * k), (1, -R * k), (4, -1.07 * R * k)]),
               radius=_steps(4, [(0, 0.22), (1, 0.13), (4, 0.0)]), texture=PLAIN, blend="additive", color="#f0dcff", alpha=_steps(4, [(0, 1), (2, 1), (4, 0)]))
    f.particle("cacos", at=0, burst=30, essential=True, sprite=SHARD, frames="random", shape=sphere(0.25), life=(12, 22), dir="away", speed=(0.12, 0.36), gravity=0.035,
               drag=0.93, collide=True, spin=(-0.5, 0.5), roll=True, size=[[0, 0.13], [1, 0.10]], size_var=0.6, color=[[0, "#f6ebff"], [0.3, "#8a55b5"], [1, "#22132e"]],
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("riscos", at=0, burst=18, sprite=SPARK, frames="random", blend="additive", shape=sphere(0.2), life=(4, 7), dir="away", speed=(0.25, 0.42), drag=0.82,
               size=[[0, 0.12], [1, 0.02]], size_var=0.4, color=[[0, "#ffffff"], [1, CI.GLOW]], alpha=[[0, 1], [1, 0]])
    INK.fume(f, "fumaca", 0, 14, sphere(0.6), dir="away", speed=(0.03, 0.1), offset=(0, 0, 0), size=(0.25, 0.6), life=(10, 16), alpha=0.6)
    f.light("luz", at=(0, 3), essential=True, size=[[0, 4.2], [1, 1.5]], color=CI.GLOW, alpha=[[0, 0.8], [1, 0]])
    f.camera_shake("tranco", at=(0, 5), range=(2, 7), freq=12, roll=0.2, intensity=smooth([[0, 0.8], [1, 0]]))
    f.sound("som_estoura", at=0, sound="oldstories:fx.champion_scar_break", volume=0.8, pitch_var=0.1, source="hostile")
    return f


# ================================================================================================== sons

from forge.sound import Sound                                                                                          # noqa: E402


def sounds():
    def s(name, kind, gain, variants, pt, en):
        return Sound(name, "champion_rift", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))
    return [s("champion_rift_lock", "lock", -9.0, 3, "Aço risca a pedra", "Steel scrapes stone"),
            s("champion_rift_open", "open", -3.0, 3, "O ar se rasga", "The air tears open"),
            s("champion_cross_open", "cross", -2.0, 3, "O ar se parte em cruz", "The air breaks in a cross"),
            s("champion_scar_pulse", "pulse", -8.0, 3, "Um talho pulsa no ar", "A cut pulses in the air"),
            s("champion_scar_break", "shatter", -5.0, 3, "O talho estilhaça", "The cut shatters")]


# ================================================================================================== texturas

SHUT = (CONST["width"] / 2) / 1.2 / CONST["hang"]      # quanto a textura anda por tick para a beira chegar ao meio (o decalque cobre 1,2 bloco)


def _across(s, at, half, core):
    """Um fio que corre na frente (u), na posição `at` (v), com a emenda dos trechos."""
    v = (np.arange(s) + 0.5) / s
    d = np.abs((v - at + 0.5) % 1.0 - 0.5)
    lum = np.clip(np.clip(1 - d / half, 0, 1) ** 2 * 0.45 + np.clip(1 - d / core, 0, 1) ** 0.6, 0, 1)
    x = ((np.arange(s) + 0.5) / s * 1.2 - 0.6 + 0.5) % 1.0                     # riscado: falha ao longo do bloco, e emenda no vizinho
    gap = np.clip(0.62 + 0.5 * np.sin(math.tau * (3 * x + 0.2)) * np.sin(math.tau * (2 * x + at)) + 0.35 * np.sin(math.tau * 7 * x), 0.12, 1)
    lum = lum[:, None] * CH._seam(s)[None, :] * gap[None, :]
    return CS._rgba(np.dstack([lum] * 3), np.ones((s, s)))


def _edges(s=48):
    """As beiras do dano: paradas, e as que fecham (a textura rola pelo relógio do efeito; o desconto do que já rolou está na posição)."""
    off = CONST["width"] / 2 / 1.2
    ran = SHUT * (CONST["risk"] - CONST["hang"])
    return {"fx/rift_edge": _across(s, 0.5 - off, 0.075, 0.026), "fx/rift_edge_b": _across(s, 0.5 + off, 0.075, 0.026),
            "fx/rift_edge_in": _across(s, 0.5 - off - ran, 0.075, 0.026), "fx/rift_edge_in_b": _across(s, 0.5 + off + ran, 0.075, 0.026)}


def _ragged(s, seed, width):
    """Meia largura do sulco ao longo de um bloco; periódica, para um trecho emendar no outro."""
    rng = np.random.default_rng(seed)
    x = ((np.arange(s) + 0.5) / s * 1.2 - 0.6 + 0.5) % 1.0
    out = np.zeros(s)
    for f_, a in ((1, 0.35), (2, 0.3), (5, 0.3), (9, 0.25)):
        out += a * np.sin(math.tau * (f_ * x + rng.random()))
    return width * (1 + 0.55 * out)


def _gash(s=48):
    v = (np.arange(s) + 0.5) / s - 0.5
    up, dn = _ragged(s, 3, 0.085), _ragged(s, 8, 0.085)
    lim = np.where(v[:, None] < 0, up[None, :], dn[None, :])
    d = np.abs(v)[:, None] / np.maximum(lim, 1e-3)
    seam = CH._seam(s)[None, :]
    hole = np.clip((1.15 - d) / 0.2, 0, 1)
    burnt = np.clip((2.4 - d) / 1.4, 0, 1) ** 1.6 * 0.45
    rng = np.random.default_rng(17)
    for _ in range(9):                                                         # rachaduras curtas que fogem do sulco
        x0, side, ln = rng.uniform(0.12, 0.88) * s, rng.choice((-1, 1)), rng.uniform(0.12, 0.3) * s
        dx = rng.uniform(-0.7, 0.7)
        for i in range(int(ln)):
            y, x = int(s / 2 + side * (0.05 * s + i)), int(x0 + dx * i)
            if 0 <= y < s and 0 <= x < s:
                burnt[y, x] = max(burnt[y, x], 0.9 * (1 - i / ln))
    a = np.maximum(hole, burnt) * seam
    lip = np.clip(1 - np.abs(d - 1.0) / 0.42, 0, 1) + 0.55 * np.clip(1 - d, 0, 1)
    lit = np.clip(lip, 0, 1) * seam
    return {"fx/rift_gash": CS._rgba(np.ones((s, s, 3)), a), "fx/rift_gash_lit": CS._rgba(np.dstack([lit] * 3), np.ones((s, s)))}


def _scratch(s=48):
    v = np.abs((np.arange(s) + 0.5) / s - 0.5)
    lim = _ragged(s, 21, 0.02)
    a = np.clip((1.3 - v[:, None] / np.maximum(lim[None, :], 4e-3)) / 0.6, 0, 1) * CH._seam(s)[None, :]
    return CS._rgba(np.ones((s, s, 3)), a)


def _skin(w=48, h=96):
    """A pele do rasgo: riscos compridos no sentido do corte (v), uns mais claros. Multiplica a cor, beirada incluída."""
    base = 0.55 * np.kron(INK._wrap_noise(h // 8, w, 71, 4), np.ones((8, 1))) + 0.45 * INK._wrap_noise(h, w, 73, 8)
    v = np.clip(0.5 + 0.7 * base, 0, 1)
    rng = np.random.default_rng(5)
    for _ in range(26):
        x, y, ln = rng.integers(0, w), rng.integers(0, h), rng.integers(14, 60)
        k = 1.0 if rng.random() < 0.6 else 0.35
        v[(y + np.arange(ln)) % h, x] = k
    return CS._rgba(np.repeat(v[..., None], 3, 2), np.ones((h, w)))


def _lines(w=192, h=48):
    """Riscos de velocidade ao longo da linha (x), de comprimento, grossura e força diferentes; somada."""
    rng = np.random.default_rng(29)
    v = np.zeros((h, w))
    x = np.arange(w)
    for _ in range(46):
        y = int(np.clip(rng.normal(0.5, 0.2), 0.03, 0.96) * h)
        c, ln, k = rng.uniform(0.05, 0.95) * w, rng.uniform(0.1, 0.42) * w, rng.uniform(0.25, 1.0) * (1 - 1.3 * abs(y / h - 0.5))
        row = np.clip(1 - np.abs(x - c) / ln, 0, 1) ** 1.3 * max(0.0, k)
        v[y] = np.maximum(v[y], row)
        if rng.random() < 0.25 and y + 1 < h:
            v[y + 1] = np.maximum(v[y + 1], row * 0.6)
    v[h // 2] = np.maximum(v[h // 2], np.clip(1 - np.abs(x / w - 0.5) * 2, 0, 1) ** 0.4)
    return CS._rgba(np.dstack([v] * 3), np.ones((h, w)))


def _shatter(w=64, h=64):
    """Vidro trincado (somada): as arestas de um mosaico irregular que emenda nos quatro lados, com um caco aceso aqui e ali."""
    rng = np.random.default_rng(41)
    p = rng.random((26, 2)) * (h, w)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    dy = np.abs(y[..., None] - p[:, 0])
    dx = np.abs(x[..., None] - p[:, 1])
    d = np.hypot(np.minimum(dy, h - dy), np.minimum(dx, w - dx))
    o = np.argsort(d, -1)
    s = np.take_along_axis(d, o, -1)
    edge = np.clip(1.25 - (s[..., 1] - s[..., 0]) / 1.1, 0, 1)
    face = np.where(rng.random(26) < 0.28, rng.uniform(0.15, 0.4, 26), 0.03)[o[..., 0]]
    v = np.clip(edge + face, 0, 1)
    return CS._rgba(np.dstack([v] * 3), np.ones((h, w)))


def _shard_frames(n=6, s=14):
    """Caco: triângulo comprido e torto, com uma face clara, uma escura e a aresta acesa."""
    rng = np.random.default_rng(53)
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    for k in range(n):
        ang = rng.uniform(0, math.tau)
        c, r = np.array([s / 2, s / 2]), s / 2 - 0.6
        far, w = np.array([math.cos(ang), math.sin(ang)]), rng.uniform(0.35, 0.75)
        side = np.array([-far[1], far[0]])
        p = [c + far * r, c - far * r * rng.uniform(0.5, 0.95) + side * r * w, c - far * r * rng.uniform(0.1, 0.6) - side * r * w]
        def e(a, b):
            return ((x - a[0]) * (b[1] - a[1]) - (y - a[1]) * (b[0] - a[0])) / (np.linalg.norm(b - a) + 1e-9)
        d = np.stack([e(p[0], p[1]), e(p[1], p[2]), e(p[2], p[0])])
        d = d if d.sum(0)[s // 2, s // 2] > 0 else -d
        inside = d.min(0) > 0
        mid = c - far * r * 0.2
        lit = np.where(e(p[0], mid) > 0, 0.82, 0.38)
        v = np.where((d.min(0) < 1.0) & (np.argmin(d, 0) == 0), 1.0, lit)
        out.append(CS._rgba(np.dstack([v] * 3), inside.astype(float)))
    return out


def textures():
    return {"rift_shard": _shard_frames()}


def world_textures():
    return {**_edges(), **_gash(), "fx/rift_scratch": _scratch(), "fx/rift_skin": _skin(), "fx/rift_lines": _lines(), "fx/rift_shatter": _shatter()}


_VIEW = {"seed": 5, "ground": "#6f6b66", "view": {"yaw": 30, "pitch": 24, "ppb": 60, "center": (0.0, 0.8, 0.0)}}
PREVIEW = {f.ident: _VIEW for f in fx()}


# ================================================================================================== nos mobs


def _snd(sid, volume, pitch=1.0):
    return {"sound": f"oldstories:fx.{sid}", "volume": volume, "pitch": pitch, "pitch_jitter": 0.05}


def apply_champion(data):
    """As linhas, a cruz e as cicatrizes dele. Os tempos do JSON são conferidos com CONST."""
    moves = data["model"]["boss"]["moves"]
    for name in ("delayed_cut", "pillar_ricochet", "cross_cut"):
        if name not in moves:
            continue
        mv, cross = moves[name], name == "cross_cut"
        dashes = [mv["dash"]] if "dash" in mv else mv["dashes"]
        hits = mv["line_hits"]
        for i, d in enumerate(dashes):
            h = next(q for q in hits if q["dash"] == i)
            CR._check(f"{name}: passo {i + 1}", (h["tick"] - d["start_tick"], d["end_tick"] - d["start_tick"], h["width"]),
                      (CONST["cross"][i] if cross else CONST["hang"], CONST["dash"], CONST["cross_width"] if cross else CONST["width"]))
            d["air_fx"] = f"champion_cross_hang_{'ab'[i]}" if cross else "champion_rift_hang_{phase}"
            for k in ("particles", "sound"):
                h.pop(k, None)
            h["air_fx"] = "champion_cross_open" if cross else "champion_rift_open_{phase}"
            h["fx"], h["fx_spacing"], h["fx_delay"] = "champion_cross_gash" if cross else "champion_rift_gash_{phase}", 1.0, 0.0 if cross else 0.25
        mk = mv["line_marker"]
        mk.pop("particle", None)
        mk.update(fx="champion_rift_ground_{phase}", fx_spacing=1.0, fx_ticks=CONST["risk"])
        keep = [s for s in mv.get("sounds", []) if str(s["sound"]).startswith("oldstories:")]
        mv["sounds"] = sorted(keep + [{"tick": d["lock_tick"], **_snd("champion_rift_lock", 0.8)} for d in dashes], key=lambda s: s["tick"])
        cues = mv.setdefault("fx", [])
        cues += [{"tick": d["start_tick"], "id": "champion_dash_{phase}", "anchor": "mob", "follow": True} for d in dashes]
    for name, mv in moves.items():
        for i, sc in enumerate(mv.get("scars", [])):
            CR._check(f"{name}: cicatriz", (sc.get("delay_ticks", 20), sc.get("blast_radius")), (CONST["scar_delay"], CONST["scar_blast"]))
            sc["fx"], sc["blast_fx"] = f"champion_scar_{'ab'[i % 2]}", "champion_scar_break"
    return data
