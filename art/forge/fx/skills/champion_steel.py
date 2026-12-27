"""O aço do Campeão (`champion_steel`): o rastro, a estocada, o acerto e o aparo dele, e o rastro e o acerto da espada da sombra. Segunda volta do
parecer (2026-12-26): o rastro antigo era um leque chapado de borda serrilhada, e o acerto, um punhado de faíscas.

- `champion_slash_N` (osso `sword`): a lâmina de ar que o corte deixa. Larga perto da espada, afina e se **desfia** para trás: a textura corre no
  comprimento do arco (`arc`) e recorta a faixa em lua (`_torn`), então ela já nasce lua no quadro do impacto. `_mute` = sem som, para as meias-luas.
- `champion_lunge_N`: estocada é uma lança de ar comprimido na frente da ponta, com anéis que abrem de frente para quem ela mira.
- `champion_strike_N_a/b/s/t` (no peito de quem levou): a **marca do corte** riscada no ar na inclinação do golpe (a, b; s = deitada) ou o furo (t).
- `champion_clash`: aço contra aço.
- `shade_slash`, `shade_gash`: os mesmos dois em tinta. A varrida e o mergulho dela ficam com `shade_blade` e `shade_hit`, aprovados."""
from __future__ import annotations

import math

import numpy as np

from forge.fx.skills import _ink as INK
from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, cone, ring, smooth, sphere
from forge.sound import Sound

#  o golpe de verdade vai de 2 ticks antes a 1 depois do impacto (medido na ponta da lâmina, golpe por golpe): gravar além disso traz para o rastro o
#  armar e o recolher, e a lua dobra sobre si mesma
CONST = {"lead": 3, "cut": (1, 3), "age": 5.5, "lunge_to": 7, "shade_age": 8.0}
PHASES = (1, 2, 3)
SPARK, WISP, SHARD = CS.SPARK, CS.WISP, CR.SHARD
WHITE, HOT, GLOW, DEEP, VOID = CI.WHITE, CI.EDGE_HOT, CI.GLOW, CI.DEEP, CI.VOID
BODY, EDGE, VEIN, LINE, SPEAR = (f"oldstories:{t}" for t in ("slash_torn", "slash_edge", "slash_vein", "slash_line", "lunge_spear"))
PLAIN = "oldstories:iai_white"
_steps = CI._steps
#  corpo do rastro (novo, velho), fio, faísca (nova, velha)
TONE = {1: (("#f4f6f8", "#8d929c"), "#fff8ea", ("#fff1d6", "#ff9a3c", "#8a3a1c")),
        2: (("#d9c8ee", "#4c3a66"), "#f6eaff", ("#ffffff", "#d9a6ff", "#5a2a86")),
        3: (("#2a1838", "#0b0610"), "#e2b8ff", ("#ffffff", "#c77bff", "#4a1d63"))}
CLEAR = (1.0, 1.7)            # na vista de quem apanhou a marca some: lá quem conta é a tela
CUT = {"a": (0.0, 0.62, 0.78), "b": (0.0, 0.62, -0.78), "s": (0.0, 0.10, -1.0)}      # a, b: diagonais; s: a varrida, deitada


def fx():
    out = []
    for n in PHASES:
        out += [slash(n), slash(n, mute=True), lunge(n)] + [strike(n, k) for k in "abst"]
    return out + [clash(), shade_slash(), shade_gash()]


# ================================================================================================== rastros


def _trail(f, age, body, edge, *, solid=0.9, vein=0.0, inner=0.1, outer=1.03, side=(0.20, 0.055), at=None):
    demo, at = CS.DEMO, at or CONST["cut"]
    f.blade("corpo", at=at, essential=True, age=age, inner=inner, outer=outer, smooth=True, arc=True, color=[[0, body[0]], [1, body[1]]],
            alpha=smooth([[0, solid], [0.35, 0.8 * solid], [1, 0]]), texture=BODY, demo=demo)
    if vein:
        f.blade("veios", at=at, age=age * 0.9, inner=inner, outer=outer, smooth=True, arc=True, color=[[0, HOT], [0.4, GLOW], [1, DEEP]],
                alpha=smooth([[0, vein], [0.5, 0.7 * vein], [1, 0]]), texture=VEIN, blend="additive", demo=demo)
    f.blade("fio", at=at, essential=True, age=age * 0.75, inner=inner, outer=outer + 0.02, smooth=True, arc=True, color=edge,
            alpha=smooth([[0, 1], [0.3, 0.75], [1, 0]]), texture=EDGE, blend="additive", demo=demo)
    #  de perfil o leque não tem largura: o caminho da ponta, sempre virado para quem olha
    path = dict(at=at, outer=outer, smooth=True, arc=True, texture=LINE, demo=demo)
    f.blade("perfil", age=age * 0.8, edge=side[0], color=[[0, body[0]], [1, body[1]]], alpha=smooth([[0, 0.8 * solid], [0.5, 0.5 * solid], [1, 0]]), **path)
    f.blade("gume", essential=True, age=age * 0.7, edge=side[1], color=edge, alpha=smooth([[0, 1], [0.4, 0.8], [1, 0]]), blend="additive", **path)


def _loose(f, n, to=5):
    """O que se solta da ponta na fase: tinta (2, 3) e brasas (3)."""
    if n >= 2:
        INK.drops(f, "gotas", (1, to - 2), 1.6 if n == 2 else 2.8, sphere(0.1), dir="none", speed=(0.0, 0.04), size=0.085, along_path=True, inherit=0.16, life=(9, 16))
        INK.fume(f, "fumo", (1, to - 1), 2.0 if n == 2 else 3.5, sphere(0.14), dir="none", speed=(0.0, 0.02), offset=(0, 0, 0), size=(0.14, 0.42), life=(7, 13),
                 alpha=0.65, along_path=True, inherit=0.07)
    if n == 3:
        f.particle("brasas", at=(1, to - 1), rate=2.2, along_path=True, inherit=0.1, sprite=SPARK, frames="random", blend="additive", shape=sphere(0.1), life=(10, 17),
                   drag=0.92, gravity=-0.002, turbulence={"strength": 0.008, "scale": 0.7, "speed": 0.05}, size=[[0, 0.07], [1, 0.02]], size_var=0.4,
                   color=[[0, HOT], [1, CS.VIOLET]], alpha=smooth([[0, 1], [0.6, 0.7], [1, 0]]))


def slash(n, mute=False):
    body, edge, _ = TONE[n]
    f = Fx(f"champion_slash_{n}" + ("_mute" if mute else ""), name=f"Campeão: corte (fase {n})", radius=1.0, length=11)
    _trail(f, CONST["age"], body, edge, solid=0.78 if n < 3 else 0.94, vein=(0.0, 0.0, 0.55, 0.9)[n])
    _loose(f, n)
    if not mute:
        f.sound("som_corte", at=1, sound="oldstories:fx.champion_swing", volume=0.9, pitch=0.95 if n < 3 else 0.85, pitch_var=0.06, source="hostile")
    return f


def lunge(n):
    body, edge, sp = TONE[n]
    to, h = CONST["lunge_to"], CONST["lead"]
    f = Fx(f"champion_lunge_{n}", name=f"Campeão: estocada (fase {n})", radius=1.0, length=to + 5)
    #  a lâmina no impacto vai reta à frente (medido no osso `sword`, pose de 2026-12-26): os anéis ficam atravessados nela
    front = (1.0, 0.03, -0.03)
    a, b = h - 1, h + 4
    grow = _steps(5, [(0, 0.45), (1, 1.0), (5, 1.0)])
    lance = dict(at=(a, b), essential=True, grow=grow, texture=SPEAR, lift=0.1)
    f.blade("lanca", line=0.95, inner=0.1, outer=2.05, color=body[0] if n < 3 else "#2a1838", alpha=_steps(5, [(0, 0.5), (1, 0.8), (3, 0.45), (5, 0)]), bright=True, **lance)
    f.blade("miolo", line=0.42, inner=0.2, outer=1.85, color=edge, alpha=_steps(5, [(0, 0.6), (1, 1), (3, 0.5), (5, 0)]), blend="additive", **lance)
    for i, (x, t0, r) in enumerate(((0.45, h, 0.5), (-0.15, h, 0.85), (-0.8, h + 1, 0.62))):
        f.mesh(f"anel{i + 1}", at=(t0, t0 + 5), form="ring", essential=i == 0, segments=36, rings=3, inner=0.72, axis=front, offset=tuple(round(x * q, 2) for q in front), spin=0.12,
               radius=_steps(5, [(0, 0.12), (1, 0.6 * r), (5, r)]), ripple={"amp": 0.05, "lobes": 6, "speed": 0.8}, texture=INK.WAVE, repeat=(3, 1),
               blend="additive", color=edge, alpha=_steps(5, [(0, 0.95), (2, 0.6), (5, 0)]))
    _needles(f, "risco", 6, seed=30 + n, front=front, spread=44, reach=0.7, thick=0.017, at=h, color=sp[1:], essential=2)
    f.particle("faiscas", at=h, burst=16, sprite=SPARK, frames="random", blend="additive", shape=cone(28, 0.1), life=(5, 10), dir="forward", speed=(0.2, 0.5), spread=0.3,
               drag=0.84, gravity=0.02, collide=True, size=[[0, 0.11], [1, 0.02]], size_var=0.5, color=[[0, sp[0]], [0.4, sp[1]], [1, sp[2]]], alpha=[[0, 1], [1, 0]])
    f.particle("sopro", at=(h, h + 1), rate=5, sprite=WISP, frames="random", shape=cone(24, 0.15), life=(6, 11), dir="forward", speed=(0.1, 0.26), drag=0.84,
               size=[[0, 0.14], [1, 0.5]], size_var=0.35, color="#e8ecf2" if n == 1 else "#5a3a78", alpha=smooth([[0, 0.5], [1, 0]]))
    f.ribbon("caminho", at=(0, to), smooth=True, age=4.0, max_length=3.5, min_step=0.08, width=smooth([[0, 0.05], [0.2, 0.12], [1, 0.02]]), color=edge,
             alpha=smooth([[0, 0.8], [1, 0]]), texture=CS.STREAK, uv_length=1.4, blend="additive")
    _loose(f, n, to)
    f.sound("som_estocada", at=1, sound="oldstories:fx.champion_thrust", volume=0.55, pitch_var=0.06, source="hostile")
    return f


# ================================================================================================== acertos


def _mark(f, k, *, body, edge, dark=False, size=2.5):
    """O risco do corte: um fuso fino, aceso no meio, que nasce num ponto, atravessa o corpo num quadro e some afinando."""
    fuse = [[0, 0.0], [0.2, 0.35], [0.5, 1.0], [0.8, 0.35], [1, 0.0]]
    L = 5
    h = _steps(L, [(0, 0.8 * size), (1, size), (L, 1.12 * size)])
    al = _steps(L, [(0, -0.4 * size), (1, -0.5 * size), (L, -0.56 * size)])
    cut = dict(at=(0, L), form="cylinder", segments=8, rings=10, axis=CUT[k], offset=(-0.42, 0, 0), clear=CLEAR, height=h, along=al, profile=fuse)
    f.mesh("corte", essential=True, radius=_steps(L, [(0, 0.02), (1, 0.045), (3, 0.022), (L, 0.0)]), texture=PLAIN, blend="translucent", bright=True, color=body,
           rim={"color": edge, "strength": 1.0, "power": 0.9 if dark else 0.6}, alpha=_steps(L, [(0, 1), (3, 1), (L, 0.4)]), **cut)
    f.mesh("brilho", essential=True, radius=_steps(L, [(0, 0.05), (1, 0.12), (3, 0.05), (L, 0.0)]), texture=PLAIN, blend="additive", color=edge,
           alpha=_steps(L, [(0, 0.35), (1, 0.4), (L, 0)]), **cut)


def _burst(f, k, sp, n_sparks, shape, speed=(0.18, 0.46)):
    f.particle("faiscas", at=0, burst=n_sparks, essential=True, sprite=SPARK, frames="random", blend="additive", shape=shape, offset=(0, -0.2, 0), life=(6, 12), dir="away", speed=speed,
               spread=0.2, drag=0.85, gravity=0.035, collide=True, size=[[0, 0.07], [1, 0.02]], size_var=0.45, color=[[0, sp[0]], [0.4, sp[1]], [1, sp[2]]],
               alpha=[[0, 1], [0.6, 0.95], [1, 0]])


def strike(n, k):
    body, edge, sp = TONE[n]
    f = Fx(f"champion_strike_{n}_{k}", name=f"Campeão: acerto (fase {n})", radius=0.6, length=18)
    if k == "t":
        f.mesh("fura", at=(0, 5), form="ring", essential=True, clear=CLEAR, segments=36, rings=3, inner=0.74, axis=(1.0, 0.0, 0.0), offset=(-0.35, 0, 0), spin=0.1,
               radius=_steps(5, [(0, 0.15), (1, 0.65), (5, 1.05)]), ripple={"amp": 0.06, "lobes": 7, "speed": 0.6}, texture=INK.WAVE, repeat=(3, 1), blend="additive",
               color=edge, alpha=_steps(5, [(0, 1), (2, 0.6), (5, 0)]))
        _burst(f, k, sp, 22, cone(62, 0.12), (0.2, 0.5))
    else:
        _mark(f, k, body="#ffffff" if n < 3 else "#1a0d26", edge=edge, dark=n == 3)
        _burst(f, k, sp, 20, sphere(0.22))
        f.mesh("tranco", at=(0, 4), form="ring", clear=CLEAR, segments=32, rings=2, inner=0.82, axis=(1.0, 0.0, 0.0), radius=_steps(4, [(0, 0.3), (1, 0.7), (4, 0.95)]),
               ripple={"amp": 0.07, "lobes": 5, "speed": 0.6}, texture=INK.WAVE, repeat=(3, 1), blend="additive", color=edge, alpha=_steps(4, [(0, 0.55), (4, 0)]))
    f.particle("lascas", at=0, burst=7, sprite=SHARD, frames="random", shape=sphere(0.15), life=(10, 17), dir="away", speed=(0.09, 0.24), spread=0.3, gravity=0.045,
               drag=0.95, collide=True, roll=True, spin=(-0.4, 0.4), size=[[0, 0.065], [1, 0.04]], size_var=0.5,
               color=[[0, "#c9ced8"], [1, "#4b4d58"]] if n == 1 else [[0, "#8a5cb0"], [1, "#160b1e"]], alpha=[[0, 1], [0.8, 1], [1, 0]])
    f.light("luz", at=(0, 2), size=[[0, 2.0], [1, 0.8]], color=sp[0] if n == 1 else HOT, alpha=[[0, 0.5], [1, 0]])
    if n >= 2:
        INK.drops(f, "gotas", 0, 9 if n == 2 else 16, sphere(0.16), speed=(0.1, 0.26), size=0.07)
        INK.fume(f, "fumo", 0, 5 if n == 2 else 9, sphere(0.2), dir="away", speed=(0.04, 0.12), offset=(0, 0, 0), size=(0.18, 0.55), life=(9, 15))
    f.screen("talho", at=(0, 4), essential=True, range=(0.9, 1.5), vignette=1.0, texture=f"oldstories:cut_view_{k}", color="#ffffff" if n == 1 else edge, flash=True,
             alpha=_steps(4, [(0, 0.75), (1, 0.6), (4, 0)]))
    f.camera_shake("tranco_vista", at=(0, 5), range=(0.9, 2.2), freq=13, roll=0.6, intensity=smooth([[0, 1.0], [0.3, 0.45], [1, 0]]))
    f.sound("som_acerto", at=0, sound="oldstories:fx.champion_strike", volume=1.0, pitch_var=0.08, source="hostile")
    if n >= 2:
        f.sound("som_macula", at=0, sound="oldstories:fx.champion_macula", volume=0.35 if n == 2 else 0.5, pitch_var=0.08, source="hostile")
    return f


def _needles(f, name, n, *, seed, front, spread, reach, color, thick=0.026, at=0, L=4, offset=(0, 0, 0), essential=3):
    """Riscos de aço quente que saltam do ponto do choque, cada um com a sua direção, o seu tamanho e a sua hora: no lugar da estrela de pixels
    (`steel_star`), que de frente lia como adesivo. São agulhas com volume: valem de qualquer lado."""
    rng = np.random.default_rng(seed)
    w = np.asarray(front, float) / np.linalg.norm(front)
    u = np.cross(w, (0.0, 1.0, 0.0))
    u /= np.linalg.norm(u)
    v = np.cross(u, w)
    for i in range(n):
        #  volta por volta com sobra, para não virar roda de raios
        turn, open_ = math.tau * (i + rng.uniform(-0.42, 0.42)) / n, math.radians(spread) * rng.uniform(0.35, 1.0)
        d = w * math.cos(open_) + (u * math.cos(turn) + v * math.sin(turn)) * math.sin(open_)
        r, late = reach * rng.choice((0.45, 0.7, 1.0, 1.45), p=(0.3, 0.35, 0.25, 0.1)) * rng.uniform(0.85, 1.15), int(rng.random() < 0.3)
        q = thick * rng.uniform(0.7, 1.3)
        f.mesh(f"{name}{i + 1}", at=(at + late, at + late + L), form="cylinder", essential=i < essential, segments=5, rings=6, axis=tuple(round(float(x), 3) for x in d),
               offset=offset, height=_steps(L, [(0, 0.35 * r), (1, 0.9 * r), (2, 0.75 * r), (L, 0.2 * r)]), along=_steps(L, [(0, 0.03), (1, 0.12 * r), (2, 0.5 * r), (L, 1.25 * r)]),
               radius=_steps(L, [(0, q), (1, q), (L, 0.25 * q)]), profile=[[0, 0.15], [0.25, 0.6], [0.8, 1.0], [1, 0.0]], texture=PLAIN, blend="additive",
               color=[[0, "#ffffff"], [0.35, color[0]], [1, color[1]]], alpha=_steps(L, [(0, 1), (2, 0.9), (L, 0)]))


#  a lâmina na guarda (medido no osso `sword`), e para onde o tranco cospe
GUARD_BLADE, GUARD_OUT = (0.64, 0.71, -0.28), (0.86, 0.12, 0.3)


def clash():
    """O aparo, no meio da lâmina: o fio dele acende onde o seu aço bateu e a luz corre até a ponta, os riscos quentes saltam para fora, e as faíscas
    caem, quicam e rolam."""
    f = Fx("champion_clash", name="Campeão: aparo", radius=0.6, length=24)
    fuse = [[0, 0.0], [0.25, 0.5], [0.6, 1.0], [0.85, 0.5], [1, 0.0]]
    run_ = dict(at=(0, 5), form="cylinder", segments=8, rings=10, axis=GUARD_BLADE, profile=fuse, texture=PLAIN, blend="additive",
                height=_steps(5, [(0, 0.5), (1, 1.15), (3, 0.8), (5, 0.3)]), along=_steps(5, [(0, -0.25), (1, -0.4), (3, 0.1), (5, 0.62)]))
    f.mesh("fio", essential=True, radius=_steps(5, [(0, 0.04), (1, 0.036), (5, 0.008)]), color="#ffffff", alpha=_steps(5, [(0, 1), (3, 0.9), (5, 0)]), **run_)
    f.mesh("calor", essential=True, radius=_steps(5, [(0, 0.08), (1, 0.075), (5, 0.02)]), color="#ff9a3c", alpha=_steps(5, [(0, 0.45), (1, 0.35), (5, 0)]), **run_)
    f.mesh("miolo", at=(0, 3), form="sphere", essential=True, segments=10, rings=6, radius=_steps(3, [(0, 0.17), (1, 0.12), (3, 0.0)]), texture=PLAIN, blend="additive",
           color="#fff4e0", alpha=_steps(3, [(0, 0.9), (3, 0)]))
    _needles(f, "risco", 11, seed=17, front=GUARD_OUT, spread=82, reach=0.85, thick=0.019, color=("#ffd08a", "#e0662a"))
    f.mesh("tranco", at=(0, 4), form="ring", segments=40, rings=2, inner=0.9, axis=GUARD_OUT, spin=0.1, radius=_steps(4, [(0, 0.2), (1, 0.75), (4, 1.15)]),
           ripple={"amp": 0.06, "lobes": 5, "speed": 0.7}, texture=INK.WAVE, repeat=(3, 1), blend="additive", color="#fff4e0", alpha=_steps(4, [(0, 0.7), (2, 0.35), (4, 0)]))
    f.particle("faiscas", at=0, burst=26, essential=True, sprite=SPARK, frames="random", blend="additive", shape=ring(0.12), life=(9, 18), dir="away", speed=(0.12, 0.42),
               spread=0.35, drag=0.92, gravity=0.045, collide=True, size=[[0, 0.055], [1, 0.015]], size_var=0.5, color=[[0, "#fff1d6"], [0.35, "#ffb35a"], [1, "#8a3a1c"]],
               alpha=[[0, 1], [0.7, 0.95], [1, 0]])
    f.particle("limalha", at=(0, 3), rate=6, sprite=SPARK, frames="random", blend="additive", shape=cone(50, 0.1), life=(10, 18), dir="up", speed=(0.08, 0.24), spread=0.7,
               gravity=0.05, drag=0.95, collide=True, size=[[0, 0.04], [1, 0.012]], size_var=0.4, color=[[0, "#fff1d6"], [0.5, "#ff9a3c"], [1, "#7a2f18"]],
               alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.light("luz", at=(0, 3), size=[[0, 2.6], [1, 0.8]], color="#ffe2b8", alpha=[[0, 0.6], [1, 0]])
    f.camera_shake("tranco_vista", at=(0, 6), range=(2.5, 6), freq=15, roll=0.4, intensity=smooth([[0, 1.1], [0.3, 0.4], [1, 0]]))
    f.sound("som_aparo", at=0, sound="oldstories:fx.champion_parry", volume=0.75, pitch_var=0.05, source="hostile")
    return f


# ================================================================================================== a sombra


def shade_slash():
    f = Fx("shade_slash", name="Sombra: corte", radius=1.0, length=16)
    _trail(f, CONST["shade_age"], ("#180d22", "#050208"), HOT, solid=0.96, vein=0.75, inner=0.12, outer=1.05, side=(0.50, 0.10))
    _loose(f, 3)
    f.particle("cacos", at=(1, 4), rate=3, along_path=True, inherit=0.14, sprite=SHARD, frames="random", shape=sphere(0.2), life=(9, 16), gravity=0.03, drag=0.94,
               collide=True, roll=True, spin=(-0.35, 0.35), size=[[0, 0.16], [1, 0.08]], size_var=0.5, color=[[0, "#4a2a63"], [1, "#0f0815"]],
               alpha=[[0, 1], [0.75, 1], [1, 0]])
    f.sound("som_corte", at=1, sound="oldstories:fx.shade_swing", volume=0.45, pitch_var=0.06, source="hostile")
    return f


def shade_gash():
    f = Fx("shade_gash", name="Sombra: acerto", radius=0.6, length=20)
    _mark(f, "a", body="#0c0612", edge=HOT, dark=True, size=2.9)
    _burst(f, "a", TONE[3][2], 14, sphere(0.22), (0.16, 0.4))
    f.particle("cacos", at=0, burst=12, essential=True, sprite="oldstories:rift_shard", frames="random", shape=sphere(0.2), offset=(0, -0.2, 0), life=(10, 18), dir="away", speed=(0.12, 0.32), spread=0.3,
               gravity=0.04, drag=0.94, collide=True, roll=True, spin=(-0.4, 0.4), size=[[0, 0.12], [1, 0.07]], size_var=0.5, color=[[0, "#4a2a63"], [1, "#0f0815"]],
               alpha=[[0, 1], [0.8, 1], [1, 0]])
    INK.drops(f, "gotas", 0, 16, sphere(0.18), speed=(0.1, 0.28), size=0.08)
    INK.fume(f, "fumo", 0, 11, sphere(0.25), dir="away", speed=(0.05, 0.16), offset=(0, 0, 0), size=(0.22, 0.7), life=(10, 17))
    f.screen("talho", at=(0, 5), essential=True, range=(0.9, 1.5), vignette=1.0, texture="oldstories:cut_view_a", color=HOT, flash=True, alpha=_steps(5, [(0, 0.9), (1, 0.7), (5, 0)]))
    f.camera_shake("tranco_vista", at=(0, 6), range=(0.9, 2.4), freq=11, roll=0.8, intensity=smooth([[0, 1.3], [0.3, 0.6], [1, 0]]))
    f.sound("som_acerto", at=0, sound="oldstories:fx.shade_gash", volume=0.9, pitch_var=0.08, source="hostile")
    f.sound("som_macula", at=0, sound="oldstories:fx.champion_macula", volume=0.45, pitch=0.8, pitch_var=0.08, source="hostile")
    return f


def sounds():
    return [Sound("champion_strike", "champion_steel", kind="strike", variants=4, gain_db=-3.0, subtitle=("Lâmina acerta", "Blade strikes")),
            Sound("shade_gash", "champion_steel", kind="gash", variants=3, gain_db=-2.5, subtitle=("A sombra talha", "The shade gashes"))]


# ================================================================================================== texturas


def _torn(w=64, h=96):
    """A lua do rastro: u da guarda (0) à ponta (1), v = caminho andado (0 na lâmina, 1 no fim da cauda). Devolve (u, v, quanto cobre, riscos). Larga
    logo atrás da lâmina, afina para a ponta de fora e se abre em fiapos compridos no sentido do corte, cada um com o seu fim."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None])
    rng = np.random.default_rng(41)
    fine = np.convolve(rng.random(w + 2), np.ones(3) / 3, "valid")[:w]
    fine = (fine - fine.min()) / (fine.max() - fine.min())
    broad = np.interp(np.arange(w), np.arange(0, w + 8, 8), rng.random(w // 8 + 1))
    rows = np.clip(0.6 * fine + 0.4 * broad, 0, 1)[None, :]
    inside = np.where(v < 0.10, 0.52 - 3.6 * v, 0.16 + 0.80 * np.clip((v - 0.10) / 0.90, 0, 1) ** 1.15)
    cover = np.clip((u - inside + 0.34 * (rows - 0.5) * np.clip(v * 3, 0.2, 1)) / 0.05, 0, 1)
    reach = 0.42 + 0.55 * rows + 0.30 * u ** 3                                      # cada fiapo morre na sua hora; os de fora, por último
    return u, v, cover * np.clip((reach - v) / 0.07, 0, 1), rows


def _slash_body():
    u, v, cover, rows = _torn()
    lum = np.clip(0.20 + 0.62 * rows + 0.30 * np.clip((u - 0.8) / 0.2, 0, 1), 0, 1)
    a = cover * np.clip(0.22 + 0.85 * rows - 0.25 * v + 0.35 * np.clip((u - 0.85) / 0.15, 0, 1), 0, 1)
    return CS._rgba(np.dstack([lum] * 3), a)


def _slash_edge():
    """O fio: a beira de fora inteira, mais grossa no meio do arco, e riscos finos que a acompanham."""
    u, v, cover, rows = _torn()
    thick = 0.02 + 0.075 * np.sin(np.pi * np.clip(v, 0, 1) ** 0.7)
    out = np.clip(1.15 - (1 - u) / thick, 0, 1)
    thin = np.clip((rows - 0.78) / 0.12, 0, 1) * np.clip(1 - v / 0.8, 0, 1) * 0.55 * np.clip(u * 1.6 - 0.3, 0, 1)
    lum = np.maximum(out * np.clip((1 - v) / 0.12, 0, 1), thin * cover)
    return CS._rgba(np.dstack([np.clip(lum, 0, 1)] * 3), np.ones_like(lum))


def _slash_vein():
    """A Mácula dentro do corte: veios que seguem o sentido do golpe e se partem."""
    u, v, cover, rows = _torn()
    h, w = u.shape
    nz = INK._wrap_noise(h, w, 43, 16) * 0.6 + INK._wrap_noise(h, w, 47, 8) * 0.4
    line = np.clip(1 - np.abs(((u * 5 + 1.6 * nz + 0.5 * v) % 1.0) - 0.5) / 0.09, 0, 1)
    gate = np.clip(INK._wrap_noise(h, w, 53, 8) * 2.6 - 0.8, 0, 1)
    return CS._rgba(np.dstack([np.clip(line * gate * cover, 0, 1)] * 3), np.ones_like(line))


def _slash_line(w=8, h=64):
    """O caminho da ponta (u de um lado a outro, v = caminho andado): fuso que nasce fino na lâmina, engrossa e morre em fio."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None])
    wide = np.interp(v, [0, 0.12, 0.35, 1.0], [0.35, 1.0, 0.85, 0.0])
    lum = np.clip((wide - np.abs(u - 0.5) * 2) / 0.3 + 0.15, 0, 1) * (wide > 0.03)
    return CS._rgba(np.dstack([0.55 + 0.45 * lum] * 3) * (lum > 0)[..., None], lum)


def _spear(w=96, h=32):
    """A lança de ar no eixo da lâmina (u da guarda à ponta, v na largura): fuso que engorda perto da ponta e acaba em agulha, com riscos ao comprido."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None])
    wide = np.interp(u, [0, 0.25, 0.62, 0.80, 0.88, 1.0], [0.0, 0.22, 0.62, 0.80, 0.42, 0.0])
    rng = np.random.default_rng(61)
    rows = np.convolve(rng.random(h + 2), np.ones(3) / 3, "valid")[:h][:, None]
    rows = (rows - rows.min()) / (rows.max() - rows.min())
    y = np.abs(v - 0.5) * 2
    shell = np.clip(1 - np.abs(y - 0.82 * wide) / 0.16, 0, 1) * (wide > 0.05)         # a casca do cone é mais clara que o miolo
    core = np.clip(1 - y / 0.12, 0, 1) * np.clip(u * 3, 0, 1) * (wide > 0.02)
    fill = (y < wide) * (0.12 + 0.55 * rows * np.clip(u * 1.6, 0, 1))
    lum = np.clip(np.maximum(np.maximum(0.85 * shell * np.clip(0.4 + rows, 0, 1), core), fill), 0, 1)
    return CS._rgba(np.dstack([0.5 + 0.5 * lum] * 3) * (lum > 0)[..., None], lum)


def _cut_view(k, w=160, h=90):
    """O corte na vista de quem o levou: um risco fino que atravessa a tela na inclinação do golpe e some no meio, para não tapar a mira."""
    y, x = np.mgrid[0:h, 0:w]
    x, y = (x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1
    rng = np.random.default_rng(67)
    if k == "t":                                                                      # estocada: riscos que convergem para o meio
        a, r = np.arctan2(y, x), np.hypot(x, y)
        spokes = np.interp(a, np.linspace(-math.pi, math.pi, 97), np.r_[(q := rng.random(96) ** 5), q[:1]])
        v = np.clip(spokes * 2.2, 0, 1) * np.clip((r - 0.55) / 0.6, 0, 1)
    else:
        m = {"a": -0.72, "b": 0.72, "s": 0.08}[k]
        d = (y - m * x) / math.hypot(1, m) + 0.02 * np.sin(x * 7)
        wide = 0.012 + 0.05 * np.clip(np.abs(x), 0, 1) ** 1.6
        v = np.clip(1.2 - np.abs(d) / wide, 0, 1) * np.clip(np.abs(x) * 1.7 - 0.25, 0, 1)
        for o, s_ in ((0.09, 0.4), (-0.12, 0.3), (0.2, 0.2)):
            v = np.maximum(v, s_ * np.clip(1.2 - np.abs(d - o) / (0.35 * wide), 0, 1) * np.clip(np.abs(x) * 1.8 - 0.7, 0, 1))
    return CS._rgba(np.ones((h, w, 3)), np.clip(v, 0, 1))


def world_textures():
    return {"fx/slash_torn": _slash_body(), "fx/slash_edge": _slash_edge(), "fx/slash_vein": _slash_vein(), "fx/slash_line": _slash_line(), "fx/lunge_spear": _spear(), **{f"fx/cut_view_{k}": _cut_view(k) for k in "abst"}}


PREVIEW = {"champion_clash": {"seed": 5, "view": CS._HIT_VIEW}, "shade_gash": {"seed": 5, "view": CS._HIT_VIEW}, "shade_slash": {"seed": 5, "view": CS._BLADE_VIEW}}
for _n in PHASES:
    PREVIEW[f"champion_slash_{_n}"] = PREVIEW[f"champion_slash_{_n}_mute"] = PREVIEW[f"champion_lunge_{_n}"] = {"seed": 5, "view": CS._BLADE_VIEW}
    for _k in "abst":
        PREVIEW[f"champion_strike_{_n}_{_k}"] = {"seed": 5, "view": CS._HIT_VIEW}


# ================================================================================================== nos mobs

_SWAP = {"champion_blade_{phase}": "champion_slash_{phase}", "champion_thrust_{phase}": "champion_lunge_{phase}"}


def apply_champion(data):
    model = data["model"]
    moves = model["boss"]["moves"]
    trails = CS.CHAMPION_TRAILS
    for a in model["attacks"]:
        name = a.get("anim", "attack")
        for i, h in enumerate(a.get("hits", ())):
            if h.get("hit_fx") == "champion_hit_{phase}":
                kind = (trails.get(name) or [None] * 9)[i]
                h["hit_fx"] = "champion_strike_{phase}_" + ("t" if kind == "thrust" else "ab"[i % 2])
            elif h.get("hit_fx") == "shade_hit":
                h["hit_fx"] = "shade_gash"
    for mv in moves.values():
        for c in mv.get("fx", ()):
            c["id"] = _SWAP.get(c["id"], "shade_slash" if c["id"] == "shade_blade" else c["id"])
    for c in moves["rising_cut"].get("fx", ()):          # a lâmina recua logo depois do alto: um tick antes, o rastro acaba na subida, sem quina
        if c["id"].startswith("champion_slash"):
            c["tick"] -= 1
    for name in ("combo_sweep", "combo_sweep_echo"):     # a varrida final cruza a frente no tick do acerto e só acaba no seguinte
        last = max((c for c in moves[name]["fx"] if c["id"].startswith("champion_slash")), key=lambda c: c["tick"])
        last["tick"] += 1
        third = next(a for a in model["attacks"] if a["anim"] == name)["hits"][2]
        CR._check(f"{name}: o terceiro acerto", third["hit_fx"], "champion_strike_{phase}_a")
        third["hit_fx"] = "champion_strike_{phase}_s"
    for name in ("wind_fan", "wind_fan_echo"):
        cuts = [{"tick": w["tick"] - CONST["lead"], "id": "champion_slash_{phase}_mute", "anchor": "bone", "bone": "sword", "offset": CS.CHAMPION_TIP}
                for w in moves[name]["projectiles"][:3]]
        moves[name]["fx"] = sorted([*moves[name].get("fx", ()), *cuts], key=lambda c: c["tick"])
    model["boss"]["guard"]["parry_fx"]["id"] = "champion_clash"
    return data


def apply_shade(data):
    """Só o talho: a varrida e o mergulho ficam como foram aprovados."""
    model = data["model"]
    by = {a["anim"]: a for a in model["attacks"]}
    for h in by["shade_cleave"]["hits"]:
        CR._check("shade_cleave: acerto", h["hit_fx"], "shade_hit")
        h["hit_fx"] = "shade_gash"
    for c in model["boss"]["moves"]["shade_cleave"]["fx"]:
        if c["id"] == "shade_blade":
            c["id"] = "shade_slash"
    return data
