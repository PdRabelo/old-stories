"""Golpes do Campeão e da Sombra (`champion_strikes`), R5 parte 2, efeito 1 da reforma do Campeão Caído
(docs/CAMPEAO_REFORMA.md; ficha em `art/forge/fichas/skill_champion_strikes.md`, proposta B "a lâmina que sangra
Mácula", aprovada em 2026-12-10).

Golpe de mob, não skill de jogador: sem `skill()`. O JSON dos mobs aponta os ids (a forja dos mobs escreve):
`boss.moves.<golpe>.fx` (os rastros, presos ao osso da lâmina), `hits[].hit_fx` (o acerto, no peito de quem levou,
só quando o dano entrou) e `guard.parry_fx` (o aparo). "{phase}" nos ids vira 1, 2 ou 3: a Mácula sobe pelo rastro.

- `champion_blade_N`: o leque que a lâmina varreu (camada `blade`, amostrada a cada quadro). N=1 aço gasto; N=2 o
  aço com a borda de dentro violeta e fiapos; N=3 o leque escuro, borda violeta forte, cinza caindo e brasas frias.
- `champion_thrust_N`: a estocada: faixa estreita (só a metade de fora da lâmina) e um lampejo na ponta no impacto.
- `champion_hit_N`: faíscas de aço em leque curto na direção do golpe e um lampejo; 2 e 3 com gotas de Mácula.
- `champion_parry`: lampejo branco no meio da lâmina e faíscas para os lados.
- `shade_blade`: o rastro da sombra, preto-violeta, largo, desfiado, fumaça saindo da ponta.
- `shade_claws`: três riscos finos da garra (três faixas na mesma varrida: os dedos).
- `shade_hit`: estalo de fumaça violeta e fiapos (corte, garra e mordida dela).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, smooth, sphere
from forge.sound import Sound

CONST = {
    # O rastro abre 3 ticks antes do impacto e grava até 2 ticks depois da janela (a forja dos mobs põe o cue em
    # hit.tick - LEAD); a faixa some em "age" ticks
    "lead": 3,
    "swing_to": 8,          # golpe com janela 3: 3 + 3 + 2
    "thrust_to": 6,         # janela 2, estocada
    "shade_to": 9,          # a sombra é mais lenta
    "age": 5.0,
    "shade_age": 8.0,
    "ember_life": (10, 16),  # brasas da fase 3 ficam ~0,5-0,8 s depois do leque
    #  pontas medidas no modelo instalado (pixels no espaço do osso; o punho no pivô)
    "tip": (0, -42, 0),
    "shade_tip": (0, -53, 0),
    "parry_point": (0, -26, 0),
}

STEEL = "oldstories:blade_steel"
EDGE = "oldstories:blade_edge"
MACULA_BAND = "oldstories:blade_macula"
SHADE = "oldstories:shade_blade"
CLAWS = "oldstories:shade_claw_streaks"
STREAK = "oldstories:thrust_streak"
SPARK = "oldstories:steel_spark"
WISP = "oldstories:macula_wisp"
ASH = "oldstories:ash_flake"
DROP = "oldstories:macula_drop"

STEEL_LIGHT = "#ece8e0"
STEEL_MID = "#b8b4b0"
STEEL_DARK = "#7f7c84"
IRON = "#3a3640"
IRON_DEEP = "#1d1a22"
VIOLET = "#9a4fd6"
VIOLET_HOT = "#d08cff"
VIOLET_DEEP = "#4a1d63"
SPARK_HOT = "#fff1d6"
SPARK_WARM = "#ffb35a"

DEMO = {"height": 1.3, "radius": 2.0, "from_deg": -75, "to_deg": 75}
PHASES = (1, 2, 3)


# ================================================================================================== efeitos


def fx():
    out = []
    for n in PHASES:
        out += [blade(n), thrust(n), hit(n)]
    out += [parry(), shade_blade(), shade_claws(), shade_hit(), shade_hit_mute()]
    return out


def _steel_layers(f, n, to, inner=0.3, outer=1.0, age=None):
    """A faixa de aço da fase n: corpo translúcido + fio somado na borda de fora (+ a borda violeta nas 2 e 3)."""
    age = age or CONST["age"]
    if n == 3:
        body = [[0, IRON], [0.5, IRON_DEEP], [1, IRON_DEEP]]
        body_a = smooth([[0, 0.8], [0.5, 0.5], [1, 0]])
    else:
        body = [[0, STEEL_LIGHT], [0.5, STEEL_MID], [1, STEEL_DARK]]
        body_a = smooth([[0, 0.62], [0.45, 0.32], [1, 0]])
    f.blade("aco", at=(0, to), essential=True, age=age, inner=inner, outer=outer, color=body, alpha=body_a,
            texture=STEEL, demo=DEMO)
    edge_col = "#fff6e8" if n == 1 else (VIOLET_HOT if n == 3 else "#f2e6ff")
    f.blade("fio", at=(0, to), age=age * 0.6, inner=inner, outer=outer, color=edge_col,
            alpha=smooth([[0, 0.95], [0.35, 0.4], [1, 0]]), texture=EDGE, blend="additive", demo=DEMO)
    if n >= 2:
        f.blade("macula", at=(0, to), age=age * (0.8 if n == 2 else 1.0), inner=inner, outer=outer,
                color=[[0, VIOLET if n == 2 else VIOLET_HOT], [1, VIOLET_DEEP]],
                alpha=smooth([[0, 0.55 if n == 2 else 0.8], [1, 0]]), texture=MACULA_BAND,
                blend="additive", demo=DEMO)


def _phase_bits(f, n, to):
    """Os enfeites da fase, saindo da ponta (a origem segue o osso): fiapos (2), cinza e brasas (3)."""
    if n >= 2:
        f.particle("fiapos", at=(1, to), rate=3 if n == 2 else 4, along_path=True, inherit=0.1, sprite=WISP,
                   frames="random", blend="additive", shape=sphere(0.12), life=(6, 10), drag=0.85,
                   turbulence={"strength": 0.015, "scale": 0.8, "speed": 0.05}, gravity=-0.004,
                   size=[[0, 0.1], [1, 0.22]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
                   alpha=smooth([[0, 0.7], [1, 0]]))
    if n == 3:
        f.particle("cinza", at=(1, to), rate=3, along_path=True, inherit=0.05, sprite=ASH, frames="random",
                   shape=sphere(0.15), life=(14, 22), drag=0.9, gravity=0.006, spin=(-0.2, 0.2), roll=True,
                   turbulence={"strength": 0.01, "scale": 1.0, "speed": 0.04},
                   size=[[0, 0.06], [1, 0.05]], size_var=0.3, color="#6d6670", alpha=[[0, 0.9], [0.7, 0.8], [1, 0]])
        f.particle("brasas", at=(1, to), rate=2, along_path=True, inherit=0.05, sprite=SPARK, frames="random",
                   blend="additive", shape=sphere(0.1), life=CONST["ember_life"], drag=0.92, gravity=-0.002,
                   turbulence={"strength": 0.008, "scale": 0.7, "speed": 0.05},
                   size=[[0, 0.05], [1, 0.02]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET]],
                   alpha=smooth([[0, 1], [0.6, 0.7], [1, 0]]))


def blade(n):
    """O leque de um corte (preso ao osso `sword`, ponta em CONST["tip"])."""
    to = CONST["swing_to"]
    f = Fx(f"champion_blade_{n}", name=f"Campeão: corte (fase {n})", radius=1.0)
    _steel_layers(f, n, to)
    _phase_bits(f, n, to)
    f.sound("som_corte", at=1, sound="oldstories:fx.champion_swing", volume=0.9, pitch=0.95 if n < 3 else 0.85,
            pitch_var=0.06, source="hostile")
    return f


def thrust(n):
    """A estocada: a lâmina anda no próprio eixo, então o leque não tem área. O rastro é o caminho da ponta (a origem
    do efeito segue o ponto do osso): uma fita reta de aço para a frente, com o fio claro no meio, e a ponta lampeja
    no impacto."""
    to = CONST["thrust_to"]
    hit_at = CONST["lead"]
    f = Fx(f"champion_thrust_{n}", name=f"Campeão: estocada (fase {n})", radius=1.0)
    body = [[0, IRON], [1, IRON_DEEP]] if n == 3 else [[0, STEEL_LIGHT], [0.6, STEEL_MID], [1, STEEL_DARK]]
    f.ribbon("aco", at=(0, to), essential=True, age=4.0, max_length=3.0, min_step=0.1,
             width=smooth([[0, 0.12], [0.15, 0.3], [1, 0.04]]), color=body,
             alpha=smooth([[0, 0.75], [0.5, 0.45], [1, 0]]), texture=STREAK, uv_length=1.5)
    f.ribbon("fio", at=(0, to), age=2.5, max_length=2.2, min_step=0.1, width=smooth([[0, 0.05], [1, 0.02]]),
             color="#fff6e8" if n == 1 else (VIOLET_HOT if n == 3 else "#f2e6ff"),
             alpha=smooth([[0, 0.9], [1, 0]]), texture=STREAK, uv_length=1.0, blend="additive")
    if n >= 2:
        f.ribbon("macula", at=(0, to), age=3.0, max_length=2.6, min_step=0.1,
                 width=smooth([[0, 0.2], [1, 0.06]]), color=[[0, VIOLET], [1, VIOLET_DEEP]],
                 alpha=smooth([[0, 0.45 if n == 2 else 0.7], [1, 0]]), texture=STREAK, uv_length=1.2,
                 blend="additive")
    f.particle("lampejo", at=hit_at, burst=1, essential=True, sprite=SPARK, blend="additive", shape=sphere(0.0),
               life=(3, 3), size=[[0, 0.15], [0.3, 0.55], [1, 0.1]], color=SPARK_HOT if n < 3 else VIOLET_HOT,
               alpha=[[0, 1], [1, 0]])
    f.particle("estrela", at=hit_at, burst=6, sprite=SPARK, frames="random", blend="additive",
               shape=sphere(0.05), life=(3, 5), dir="away", speed=(0.12, 0.22), drag=0.7,
               size=[[0, 0.05], [1, 0.02]], color=SPARK_HOT, alpha=[[0, 1], [1, 0]])
    _phase_bits(f, n, to)
    f.sound("som_estocada", at=1, sound="oldstories:fx.champion_thrust", volume=0.55, pitch_var=0.06,
            source="hostile")
    return f


def hit(n):
    """O acerto, no peito de quem levou, virado do campeão para ele (frente = a direção do golpe)."""
    f = Fx(f"champion_hit_{n}", name=f"Campeão: acerto (fase {n})", radius=0.6, length=4)
    f.particle("faiscas", at=0, burst=14, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=cone(55, 0.1), life=(4, 7), dir="away", speed=(0.16, 0.32), spread=0.05, drag=0.86,
               gravity=0.04, collide=True, size=[[0, 0.08], [1, 0.03]], size_var=0.3,
               color=[[0, SPARK_HOT], [0.5, SPARK_WARM], [1, "#b0502a"]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("lampejo", at=0, burst=1, essential=True, sprite=SPARK, blend="additive", shape=sphere(0.0),
               life=(2, 2), size=[[0, 0.5], [1, 0.25]], color=SPARK_HOT, alpha=[[0, 0.9], [1, 0]])
    f.light("luz", at=(0, 1), size=[[0, 1.6], [1, 0.8]], color=SPARK_HOT if n < 3 else VIOLET_HOT,
            alpha=[[0, 0.5], [1, 0]])
    if n >= 2:
        f.particle("gotas", at=0, burst=6 if n == 2 else 10, sprite=DROP, frames="random", shape=cone(70, 0.1),
                   life=(8, 13), dir="away", speed=(0.08, 0.18), gravity=0.05, collide=True, drag=0.94,
                   size=[[0, 0.05], [1, 0.04]], size_var=0.3, color="#1a0f22", alpha=[[0, 0.95], [0.8, 0.9], [1, 0]])
        f.particle("fumaca", at=0, burst=4 if n == 2 else 7, sprite=WISP, frames="random", shape=sphere(0.15),
                   life=(8, 12), dir="away", speed=(0.02, 0.05), drag=0.85, gravity=-0.006,
                   size=[[0, 0.15], [1, 0.35]], size_var=0.3, color=[[0, VIOLET], [1, VIOLET_DEEP]],
                   alpha=smooth([[0, 0.5], [1, 0]]))
    f.sound("som_acerto", at=0, sound="oldstories:fx.champion_hit", volume=1.0, pitch_var=0.08, source="hostile")
    if n >= 2:
        f.sound("som_macula", at=0, sound="oldstories:fx.champion_macula", volume=0.35 if n == 2 else 0.5,
                pitch_var=0.08, source="hostile")
    return f


def parry():
    """O aparo (preso ao osso `sword`, no meio da lâmina): lampejo branco e faíscas para os lados."""
    f = Fx("champion_parry", name="Campeão: aparo", radius=0.6, length=4)
    f.particle("lampejo", at=0, burst=1, essential=True, sprite=SPARK, blend="additive", shape=sphere(0.0),
               life=(3, 3), size=[[0, 0.3], [0.25, 0.8], [1, 0.2]], color="#ffffff", alpha=[[0, 1], [1, 0]])
    f.particle("faiscas", at=0, burst=16, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=sphere(0.05), life=(4, 8), dir="away", speed=(0.15, 0.3), drag=0.85, gravity=0.04,
               collide=True, size=[[0, 0.045], [1, 0.02]], size_var=0.3,
               color=[[0, SPARK_HOT], [0.6, SPARK_WARM], [1, "#a04a26"]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.light("luz", at=(0, 1), size=[[0, 1.4], [1, 0.6]], color="#fff4e0", alpha=[[0, 0.45], [1, 0]])
    f.sound("som_aparo", at=0, sound="oldstories:fx.champion_parry", volume=0.75, pitch_var=0.05, source="hostile")
    return f


def shade_blade():
    """O rastro da sombra (osso `shade_sword`, ponta em CONST["shade_tip"]): preto-violeta, desfiado, fumaça."""
    to = CONST["shade_to"]
    age = CONST["shade_age"]
    f = Fx("shade_blade", name="Sombra: corte", radius=1.0)
    f.blade("sombra", at=(0, to), essential=True, age=age, inner=0.25, outer=1.05,
            color=[[0, "#2a1d33"], [0.5, "#1a1220"], [1, "#120c16"]], alpha=smooth([[0, 0.85], [0.5, 0.5], [1, 0]]),
            texture=SHADE, demo=DEMO)
    f.blade("veio", at=(0, to), age=age * 0.5, inner=0.25, outer=1.05, color=[[0, VIOLET], [1, VIOLET_DEEP]],
            alpha=smooth([[0, 0.6], [1, 0]]), texture=MACULA_BAND, blend="additive", demo=DEMO)
    f.particle("fumaca", at=(1, to), rate=3, along_path=True, inherit=0.08, sprite=WISP, frames="random",
               shape=sphere(0.15), life=(10, 16), drag=0.88, gravity=-0.004,
               turbulence={"strength": 0.012, "scale": 0.8, "speed": 0.05},
               size=[[0, 0.18], [1, 0.4]], size_var=0.3, color=[[0, "#2b1f36"], [1, "#140d1a"]],
               alpha=smooth([[0, 0.55], [1, 0]]))
    f.sound("som_corte", at=1, sound="oldstories:fx.shade_swing", volume=0.45, pitch_var=0.06, source="hostile")
    return f


def shade_claws():
    """Os três riscos da garra (osso da garra do meio, `CLAW_BONE`; a ponta no `offset` do cue)."""
    to = CONST["swing_to"]
    f = Fx("shade_claws", name="Sombra: garra", radius=1.0)
    f.blade("riscos", at=(0, to), essential=True, age=4.0, inner=0.1, outer=1.3,
            color=[[0, "#c9a6e6"], [1, VIOLET_DEEP]], alpha=smooth([[0, 0.9], [1, 0]]), texture=CLAWS,
            blend="additive", demo={"height": 1.3, "radius": 1.2, "from_deg": -60, "to_deg": 60})
    f.sound("som_garra", at=1, sound="oldstories:fx.shade_swing", volume=0.35, pitch=1.3, pitch_var=0.06,
            source="hostile")
    return f


def shade_hit():
    """O acerto dela: estalo de fumaça violeta, fiapos e um lampejo frio."""
    f = Fx("shade_hit", name="Sombra: acerto", radius=0.6, length=4)
    f.particle("estalo", at=0, burst=10, essential=True, sprite=WISP, frames="random", shape=cone(70, 0.1),
               life=(7, 12), dir="away", speed=(0.08, 0.18), drag=0.82, size=[[0, 0.12], [1, 0.4]], size_var=0.3,
               color=[[0, "#3a2350"], [1, "#160e1c"]], alpha=smooth([[0, 0.75], [1, 0]]))
    f.particle("fiapos", at=0, burst=8, essential=True, sprite=WISP, frames="random", blend="additive",
               shape=cone(60, 0.1), life=(5, 9), dir="away", speed=(0.12, 0.24), drag=0.85,
               size=[[0, 0.08], [1, 0.16]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
               alpha=smooth([[0, 0.85], [1, 0]]))
    f.particle("lampejo", at=0, burst=1, sprite=SPARK, blend="additive", shape=sphere(0.0), life=(2, 2),
               size=[[0, 0.45], [1, 0.2]], color=VIOLET_HOT, alpha=[[0, 0.8], [1, 0]])
    f.sound("som_acerto", at=0, sound="oldstories:fx.shade_hit", volume=0.85, pitch_var=0.08,
            source="hostile")
    f.sound("som_macula", at=0, sound="oldstories:fx.champion_macula", volume=0.45, pitch=0.8, pitch_var=0.08,
            source="hostile")
    return f


def shade_hit_mute():
    """O mesmo acerto sem som: garra e trapo já tocam o som próprio do mob (um toque, um som)."""
    f = shade_hit()
    f.layers = [l for l in f.layers if l["type"] != "sound"]
    f.ident, f.name = "shade_hit_mute", "Sombra: acerto (mudo)"
    return f


def sounds():
    def s(name, kind, n, gain, pt, en):
        return Sound(name, "champion_strikes", kind=kind, variants=n, gain_db=gain, subtitle=(pt, en))
    return [
        s("champion_swing", "swing", 4, -6.0, "Lâmina corta o ar", "Blade cuts the air"),
        s("champion_thrust", "thrust", 3, -1.0, "Estocada", "Blade thrusts"),
        s("shade_hit", "shade_hit", 3, -3.0, "A sombra acerta", "Shade strikes"),
        s("shade_swing", "shade", 3, -1.0, "Sombra corta o ar", "Shade slashes"),
        s("champion_hit", "hit", 4, -3.0, "Lâmina acerta", "Blade strikes"),
        s("champion_parry", "parry", 3, 0.0, "Aço apara", "Steel parries"),
        s("champion_macula", "macula", 3, -6.0, "Mácula chia", "Taint hisses"),
    ]


_BLADE_VIEW = {"yaw": 20, "pitch": 30, "ppb": 70, "center": (0.6, 1.2, 0.0)}
_HIT_VIEW = {"yaw": 60, "pitch": 18, "ppb": 110, "center": (0.25, 0.0, 0.0)}
PREVIEW = {}
for _n in PHASES:
    PREVIEW[f"champion_blade_{_n}"] = {"seed": 5, "view": _BLADE_VIEW}
    PREVIEW[f"champion_thrust_{_n}"] = {"seed": 5, "view": _BLADE_VIEW,
                                        "motion": {"start": (-0.6, 1.3, 0.0), "velocity": (0.5, 0.0, 0.0),
                                                   "ticks": CONST["thrust_to"]}}
    PREVIEW[f"champion_hit_{_n}"] = {"seed": 5, "view": _HIT_VIEW}
PREVIEW["champion_parry"] = {"seed": 5, "view": _HIT_VIEW}
PREVIEW["shade_blade"] = {"seed": 5, "view": _BLADE_VIEW}
PREVIEW["shade_claws"] = {"seed": 5, "view": _BLADE_VIEW}
PREVIEW["shade_hit"] = {"seed": 5, "view": _HIT_VIEW}


# ================================================================================================== texturas


def _noise1(n, seed, smooth_k=3):
    rng = np.random.default_rng(seed)
    x = rng.random(n + smooth_k)
    k = np.ones(smooth_k) / smooth_k
    return np.convolve(x, k, "valid")[:n]


def _noise2(h, w, seed, cell=4):
    rng = np.random.default_rng(seed)
    g = rng.random((h // cell + 2, w // cell + 2))
    yy, xx = np.mgrid[0:h, 0:w] / cell
    y0, x0 = np.floor(yy).astype(int), np.floor(xx).astype(int)
    fy, fx_ = yy - y0, xx - x0
    fy, fx_ = fy * fy * (3 - 2 * fy), fx_ * fx_ * (3 - 2 * fx_)
    a = g[y0, x0] * (1 - fx_) + g[y0, x0 + 1] * fx_
    b = g[y0 + 1, x0] * (1 - fx_) + g[y0 + 1, x0 + 1] * fx_
    return a * (1 - fy) + b * fy


def _rgba(rgb, a):
    arr = np.dstack([np.clip(rgb, 0, 1) * 255, np.clip(a, 0, 1) * 255]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


W, H = 32, 32       # u (punho -> ponta) na largura, v (idade) na altura


def steel_texture():
    """O aço: entra macio no punho, corpo com riscos finos no sentido do corte (variação em u, constante em v), mais
    claro perto do fio; a cauda se quebra um pouco."""
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    streak = 0.82 + 0.18 * _noise1(W, 3, 2)
    prof = np.clip(u / 0.15, 0, 1) ** 1.5 * (0.75 + 0.25 * np.clip((u - 0.6) / 0.35, 0, 1)) * streak
    brk = 1 - 0.35 * v[:, None] * _noise2(H, W, 5, 4)
    a = prof[None, :] * brk
    light = (0.86 + 0.14 * np.clip((u - 0.7) / 0.3, 0, 1))[None, :] * np.ones((H, 1))
    return _rgba(np.dstack([light] * 3), a)


def edge_texture():
    """O fio (somado): preto, uma faixa estreita clara na borda de fora."""
    u = (np.arange(W) + 0.5) / W
    band = np.exp(-((u - 0.93) / 0.045) ** 2)
    rgb = np.dstack([np.broadcast_to(band[None, :], (H, W))] * 3)
    return _rgba(rgb, np.ones((H, W)))


def macula_texture():
    """A borda violeta de dentro (somada): faixa perto do punho com contorno roído pelo ruído, que avança com a
    idade (a Mácula comendo o rastro)."""
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    nz = _noise2(H, W, 11, 3)
    reach = 0.35 + 0.25 * v[:, None] + 0.2 * (nz - 0.5)
    band = np.clip((reach - u[None, :]) / 0.08, 0, 1) * np.clip(u[None, :] / 0.08, 0, 1)
    rgb = np.dstack([band] * 3)
    return _rgba(rgb, np.ones((H, W)))


def shade_texture():
    """A sombra: corpo com furos e bordas desfiadas em tiras (o desfiado cresce com a idade)."""
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    strands = _noise1(W, 21, 1)
    nz = _noise2(H, W, 23, 3)
    cut = 0.25 + 0.55 * v[:, None]                       # quanto da faixa some com a idade
    keep = (nz * 0.6 + strands[None, :] * 0.4) > cut * (0.6 + 0.6 * u[None, :])
    prof = np.clip(u / 0.12, 0, 1) * np.clip((1.05 - u) / 0.1, 0, 1)
    a = prof[None, :] * keep * (0.85 + 0.15 * nz)
    return _rgba(np.full((H, W, 3), 0.9), a)


def claw_texture():
    """Três riscos finos (somados): três faixas em u, os três dedos varrendo juntos."""
    u = (np.arange(W) + 0.5) / W
    band = sum(np.exp(-((u - c) / 0.035) ** 2) for c in (0.55, 0.75, 0.95))
    rgb = np.dstack([np.broadcast_to(band[None, :], (H, W))] * 3)
    return _rgba(rgb, np.ones((H, W)))


def streak_texture():
    """A fita da estocada: macia nas bordas (u atravessa a largura), com riscos finos correndo (v ao longo)."""
    u = (np.arange(16) + 0.5) / 16
    v = (np.arange(32) + 0.5) / 32
    prof = np.exp(-((u - 0.5) / 0.28) ** 2)
    lines = 0.8 + 0.2 * _noise1(16, 31, 1)
    a = (prof * lines)[None, :] * (0.85 + 0.15 * _noise2(32, 16, 33, 4))
    return _rgba(np.full((32, 16, 3), 0.95), a)


def _dot(s, core, soft, rgb=(1, 1, 1), seed=0, stretch=1.0):
    y, x = np.mgrid[0:s, 0:s] + 0.5
    c = s / 2
    d = np.hypot((x - c) / stretch, y - c)
    a = np.clip(1 - d / soft, 0, 1) ** 1.6 + (np.clip(1 - d / core, 0, 1) if core > 0 else 0)
    return np.clip(a, 0, 1)


def spark_frames():
    """Faísca (somada): núcleo quente pequeno com halo curto; preto é nada."""
    out = []
    for k, (core, soft) in enumerate(((0.9, 2.6), (1.1, 3.0), (0.8, 2.2), (1.2, 3.4))):
        a = _dot(8, core, soft)
        out.append(_rgba(np.dstack([a] * 3), np.ones((8, 8))))
    return out


def wisp_frames():
    """Fiapo de fumaça/Mácula: mancha macia e irregular (a cor vem da camada)."""
    out = []
    for k in range(4):
        nz = _noise2(8, 8, 40 + k, 3)
        a = _dot(8, 0.0, 3.6) * (0.55 + 0.6 * nz)
        out.append(_rgba(np.full((8, 8, 3), 0.92), np.clip(a, 0, 1)))
    return out


def ash_frames():
    """Floco de cinza: pedacinho irregular, opaco."""
    out = []
    rng = np.random.default_rng(61)
    for k in range(4):
        a = np.zeros((6, 6))
        cells = rng.integers(1, 5, (rng.integers(3, 6), 2))
        for cy, cx in cells:
            a[cy, cx] = 1
        a[2:4, 2:4] = 1
        rgb = np.dstack([0.85 + 0.15 * rng.random((6, 6))] * 3)
        out.append(_rgba(rgb, a))
    return out


def drop_frames():
    """Gota de Mácula: bolinha com um brilho (a cor escura vem da camada)."""
    out = []
    for k in range(3):
        a = _dot(6, 1.6 + 0.2 * k, 2.4)
        y, x = np.mgrid[0:6, 0:6] + 0.5
        hl = np.clip(1 - np.hypot(x - 2.2, y - 2.2) / 1.0, 0, 1)
        rgb = np.dstack([0.6 + 0.4 * hl] * 3)
        out.append(_rgba(rgb, np.clip(a * 1.3, 0, 1)))
    return out


def textures():
    return {"steel_spark": spark_frames(), "macula_wisp": wisp_frames(), "ash_flake": ash_frames(),
            "macula_drop": drop_frames()}


def world_textures():
    return {"fx/blade_steel": steel_texture(), "fx/blade_edge": edge_texture(), "fx/blade_macula": macula_texture(),
            "fx/shade_blade": shade_texture(), "fx/shade_claw_streaks": claw_texture(),
            "fx/thrust_streak": streak_texture()}


# ================================================================================================== nos mobs
# A forja dos mobs chama estas duas no fim do mob_json (uma fonte só para os ticks: os hits do próprio JSON).

TICK_LEAD = CONST["lead"]
CHAMPION_TIP = list(CONST["tip"])
SHADE_TIP = list(CONST["shade_tip"])
# a garra do meio, da base à ponta (três segmentos de 5 px; a base é virada para baixo no modelo, então o osso é o
# primeiro segmento e não a mão)
CLAW_BONE = "shade_claw_l2_1"
CLAW_TIP = [0, 15, 0]

# golpe -> o rastro de cada impacto (índice em "hits", a partir de 0): "blade", "thrust", "claws" ou None
CHAMPION_TRAILS = {
    "combo_thrust": ["blade", "blade", "thrust"],
    "combo_sweep": ["blade", "blade", "blade"],
    "combo_thrust_echo": ["blade", "blade", "thrust", "shade", "shade", "shade"],
    "combo_sweep_echo": ["blade", "blade", "blade", "shade", "shade", "shade"],
    "riposte": ["blade"],
    "rising_cut": ["blade"],
}
SHADE_TRAILS = {
    "shade_cleave": ["shade"],
    "rag_sweep": ["shade"],
    "claw_pull": ["claws"],
}
NO_HIT_FX = {"iai", "shade_scream"}       # o Iai tem efeito próprio (item 8); o grito empurra, não corta


def _cue(kind, tick, owner):
    t = max(0, tick - TICK_LEAD)
    if kind == "blade":
        return {"tick": t, "id": "champion_blade_{phase}", "anchor": "bone", "bone": "sword", "offset": CHAMPION_TIP}
    if kind == "thrust":
        return {"tick": t, "id": "champion_thrust_{phase}", "anchor": "bone", "bone": "sword",
                "offset": CHAMPION_TIP}
    if kind == "shade":
        return {"tick": t, "id": "shade_blade", "anchor": "bone", "bone": "shade_sword", "offset": SHADE_TIP}
    if kind == "claws":
        return {"tick": t, "id": "shade_claws", "anchor": "bone", "bone": CLAW_BONE, "offset": CLAW_TIP}
    raise ValueError(kind)


def _strip_vanilla(h):
    """Com o acerto V2, saem as partículas do acerto e o som vanilla dele (regra 2 da reforma)."""
    h.pop("particles", None)
    s = h.get("sound")
    if isinstance(s, dict) and not str(s.get("sound", "")).startswith("oldstories:"):
        h.pop("sound")


def _apply(data, trails, hit_id_for, owner):
    model = data["model"]
    boss = model.setdefault("boss", {})
    moves = boss.setdefault("moves", {})
    for a in model.get("attacks", []):
        name = a.get("anim", "attack")
        hits = a.get("hits", [])
        echo = moves.get(name, {}).get("echo", {})
        echo_idx = {i - 1 for i in echo.get("hits", [])}
        if name not in NO_HIT_FX:
            for i, h in enumerate(hits):
                h["hit_fx"] = "shade_hit" if i in echo_idx else hit_id_for(name)
                _strip_vanilla(h)
        kinds = trails.get(name)
        if kinds:
            if len(kinds) != len(hits):
                raise ValueError(f"{name}: {len(kinds)} rastros para {len(hits)} impactos")
            cues = [_cue(k, h["tick"], owner) for k, h in zip(kinds, hits) if k]
            moves.setdefault(name, {})["fx"] = cues
    return data


def apply_champion(data):
    """O JSON do campeão: rastros, acertos (fase), aparo."""
    _apply(data, CHAMPION_TRAILS, lambda name: "champion_hit_{phase}", "champion")
    guard = data["model"]["boss"].get("guard")
    if guard is not None:
        guard.pop("parry_particles", None)
        guard["parry_fx"] = {"id": "champion_parry", "anchor": "bone", "bone": "sword",
                             "offset": list(CONST["parry_point"])}
    return data


def apply_shade(data):
    """O JSON da sombra solta: rastros dela e o acerto dela."""
    return _apply(data, SHADE_TRAILS, lambda name: "shade_hit_mute" if name in ("claw_pull", "rag_sweep") else "shade_hit",
                  "shade")
