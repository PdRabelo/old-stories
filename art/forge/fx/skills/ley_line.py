"""Linha de Ley (`ley_line`), Mago, ramo arcano (ficha em `art/forge/fichas/skill_ley_line.md`): magia arcana **cortante**. Aperta uma vez: a
runa acende onde o Mago olha e, por 0,8 s, a câmera é a pena; por onde ela passar, o corte passa. Terceira forma do gesto: "marcar um
ponto, arrastar e soltar" foi reprovado ("travado, parece o E do Viktor").

O risco é **livre** (`path` da camada `sheet`): os pontos vêm do olhar, e a profundidade, de `trace()`: a linha passa pelo corpo de cada mob
que a mira cruzou e, entre um e outro, liga os dois. Assim quem conjura vê o corte exatamente onde riscou.

- `ley_line_mark` (na mira): a runa que acende.
- `ley_line_pen` (na mira, só o dono): a ponta que risca. `ley_line_draw` (só o dono): o risco crescendo atrás dela.
- `ley_line_lock`: a linha pronta, para todos; ela afina, o mundo escurece e cala por 3 ticks.
- `ley_line_cut`: o corte percorre o risco em 2 ticks: sombra, gume branco largo, o ar rasgado para os dois lados, as runas partidas.
- `ley_line_echo` (rank 5): a cicatriz corta de novo. `ley_line_hit`: em cada mob cruzado, no rumo do risco.
"""
from __future__ import annotations

import math
import os

import numpy as np
from PIL import Image, ImageFilter

from forge.fx.skills import arcane_bolt as bolt
from forge.fx.v2 import Fx, smooth, sources, sphere
from forge.sound import Sound

CONST = {
    "length": [6, 7, 8, 9, 10],             # a tinta: quanto o risco pode andar (blocos)
    "tap_length": 4,                        # câmera parada: atravessado no ponto mirado
    "tap_under": 1.0,                       # risco menor que isto conta como parado
    "range": 12,
    "margin": 0.3,                          # folga em volta do corpo: cruzar de raspão vale
    "power": [85, 92, 99, 102, 108],
    "mana": [18, 19, 20, 21, 22],
    "cooldown": [140, 140, 130, 130, 120],
    "mark": 3,                              # a runa acende (0,15 s) e a pena desce
    "draw": 16,                             # 0,8 s para riscar
    "cut": 3,                               # do fim do risco ao corte
    "wait": 8,                              # quanto o servidor espera o risco do cliente (rede)
    "sweep": 2,
    "close": 16,                            # do fim do risco ao fecho (rank 5: o segundo corte)
    "echo_power": 0.4,
    "slow_ticks": 30,
    "ref": 3.5,
    "jump": 2.5,                            # quanto a linha aceita ir para o fundo de um mob ao seguinte
    "depth": (3.0, 10.0),                   # a que distância a linha é escrita quando não há mob
}

HOT, LILAC, VIOLET, DEEP = bolt.HOT, bolt.LILAC, bolt.VIOLET, bolt.DEEP
BLADE, EDGE, TEAR, SHADE = (f"oldstories:ley_{k}" for k in ("blade", "edge", "tear", "shade"))
RUNES, UPPER, LOWER = (f"oldstories:ley_runes{k}" for k in ("", "_upper", "_lower"))
RUNE_H = 0.5
GLOW = "oldstories:ley_glow"
ARC = "#a98be6"           # o violeta das runas somado sobre a grama: o lilás da família vira branco
INK = "#1a1030"           # a sombra por baixo do gume: sem ela o branco some no céu e na grama clara
SOUND_STYLE = os.environ.get("FORGE_SOM", "fio")          # a variável troca o estilo só na prévia


def fx():
    return [mark(), pen(), draw(), lock(), cut(), echo(), hit()]


def mark():
    f = Fx("ley_line_mark", name="Linha de Ley: runa na mira", radius=0.5, length=10)
    f.light("runa", at=(0, 8), essential=True, texture=bolt.RUNE_TEX, size=smooth([[0, 0.25], [0.3, 0.95], [1, 1.15]]), depth=False,
            color=[[0, HOT], [0.4, ARC], [1, VIOLET]], alpha=smooth([[0, 0.4], [0.25, 1], [1, 0]]))
    f.particle("faiscas", at=0, burst=8, sprite=bolt.SPARK, frames="random", blend="additive", bright=True, shape=sphere(0.25), life=(5, 8),
               dir="away", speed=(0.02, 0.07), drag=0.85, size=[[0, 0.05], [1, 0.015]], color=[[0, HOT], [1, ARC]], alpha=[[0, 1], [1, 0]])
    f.sound("som_runa", at=0, sound="oldstories:fx.ley_line_mark", volume=0.55, pitch_var=0.03)
    return f


def pen():
    """A ponta que risca: segue a mira. Um ponto branco e as faíscas que ela solta."""
    n = CONST["draw"]
    f = Fx("ley_line_pen", name="Linha de Ley: ponta", radius=0.3, length=n)
    f.light("ponta", at=(0, n - 1), essential=True, texture=GLOW, size=[[0, 0.55], [1, 0.4]], depth=False, color=LILAC, alpha=0.95)
    f.particle("faiscas", at=(0, n - 1), rate=3, sprite=bolt.SPARK, frames="random", blend="additive", bright=True, shape=sphere(0.05),
               life=(5, 9), dir="away", speed=(0.02, 0.09), drag=0.85, gravity=0.004, size=[[0, 0.05], [1, 0.012]],
               color=[[0, HOT], [1, ARC]], alpha=[[0, 1], [1, 0]])
    f.sound("som_risco", at=0, sound="oldstories:fx.ley_line_draw", volume=0.5, pitch_var=0.02)
    return f


def draw():
    n = CONST["draw"]
    f = Fx("ley_line_draw", name="Linha de Ley: risco", radius=CONST["ref"], length=n)
    f.sheet("halo", at=(0, n - 1), plane="face", width=0.34, texture=EDGE, blend="additive", color=VIOLET, alpha=0.7,
            taper=[[0, 0.3], [1, 1]])
    f.sheet("fio", at=(0, n - 1), essential=True, plane="face", width=0.1, texture=EDGE, blend="additive", color=HOT, alpha=1.0,
            taper=[[0, 0.5], [1, 1]])
    return f


def lock():
    c = CONST
    n = c["cut"]
    f = Fx("ley_line_lock", name="Linha de Ley: silêncio", radius=c["ref"], length=n + 1)
    f.sheet("fio", at=(0, n), essential=True, plane="face", width=[[0, 0.14], [1, 0.03]], texture=EDGE, blend="additive", color=HOT, alpha=1.0)
    f.sheet("runas", at=(0, n), essential=True, plane="face", width=RUNE_H, texture=RUNES, tile=RUNE_H * 8, blend="additive",
            color=[[0, VIOLET], [1, ARC]], alpha=[[0, 0.5], [1, 1]])
    #  o mundo escurece um instante: é o contraste que dá força ao corte
    f.screen("escuro", at=(0, n), color=INK, alpha=[[0, 0.12], [1, 0.42]], range=[8, 18])
    return f


def _slash(f, k=1.0, forward=True):
    """O golpe: a sombra, o véu largo, o gume e o ar que rasga para os lados. Tudo corre no sentido do risco."""
    s = CONST["sweep"]
    n = s + 7
    T = lambda v: round(v / n, 4)                                                      # noqa: E731
    head, tail = [[0, 0.7], [T(1), 1.05], [1, 1.05]], [[0, 0], [T(3), 0], [T(6), 0.55], [1, 1.02]]
    if not forward:
        head, tail = [[t, 1 - v] for t, v in tail], [[t, 1 - v] for t, v in head]
    sp = {"from": tail, "to": head, "soft": 0.12}
    lens = smooth([[0, 0.04], [0.18, 0.62], [0.55, 1], [0.85, 0.55], [1, 0.03]])
    f.sheet("sombra", at=(0, n), plane="face", width=[[0, 1.9 * k], [T(2), 1.5 * k], [1, 0.12]], taper=lens, texture=SHADE,
            blend="translucent", color=INK, alpha=[[0, 0.9], [T(4), 0.7], [1, 0]], span=sp)
    f.sheet("rasgo", at=(0, 6), plane="face", width=smooth([[0, 1.0 * k], [0.35, 3.0 * k], [1, 3.9 * k]]), taper=lens, texture=TEAR, tile=5,
            blend="additive", color=[[0, LILAC], [0.4, ARC], [1, VIOLET]], alpha=[[0, 1], [0.35, 0.75], [1, 0]],
            span={"from": -0.1, "to": head if forward else 1.1, "soft": 0.15})
    f.sheet("veu", at=(0, n), essential=True, plane="face", width=[[0, 2.6 * k], [T(2), 2.3 * k], [1, 0.3]], taper=lens, texture=BLADE,
            blend="additive", color=[[0, HOT], [T(3), LILAC], [1, VIOLET]], alpha=[[0, 1], [T(3), 0.9], [1, 0]], span=sp)
    f.sheet("gume", at=(0, n), essential=True, plane="face", width=[[0, 0.95 * k], [T(1), 1.05 * k], [T(4), 0.32 * k], [1, 0.03]], taper=lens,
            texture=EDGE, blend="additive", color=HOT, alpha=[[0, 1], [T(5), 1], [1, 0]], span=sp)


def cut():
    c = CONST
    n = c["close"] - c["cut"]                                   # a cicatriz dura até o fecho
    f = Fx("ley_line_cut", name="Linha de Ley: corte", radius=c["ref"], length=n + 4)
    T = lambda k: round(k / n, 4)                                                      # noqa: E731
    #  as duas metades da frase se afastam do corte e escorregam em sentidos contrários
    for name, tex, up in (("metade_cima", UPPER, 1), ("metade_baixo", LOWER, -1)):
        f.sheet(name, at=(2, n), essential=True, plane="face", width=RUNE_H, texture=tex, tile=RUNE_H * 8, blend="additive",
                off=smooth([[0, 0.02 * up], [T(3), 0.2 * up], [1, 0.34 * up]]), along=smooth([[0, 0], [T(3), 0.16 * up], [1, 0.3 * up]]),
                color=[[0, HOT], [T(3), ARC], [1, VIOLET]], alpha=smooth([[0, 0.3], [T(2), 1], [T(6), 0.9], [1, 0]]))
    f.sheet("cicatriz", at=(1, n), essential=True, plane="face", width=[[0, 0.16], [1, 0.05]], texture=EDGE, blend="additive",
            color=[[0, HOT], [T(4), ARC], [1, VIOLET]], alpha=[[0, 1], [1, 0.6]],
            span={"from": [[0, 0], [T(7), 0], [1, 0.5]], "to": [[0, 1], [T(7), 1], [1, 0.5]], "soft": 0.05})
    _slash(f)
    f.particle("lascas", at=(0, 1), burst=26, rate=14, essential=True, sprite=bolt.SHARD, frames="random", blend="additive", bright=True,
               shape=sources(0.05), life=(7, 14), dir="up", speed=(0.0, 0.06), spread=0.13, drag=0.84, gravity=0.012, spin=(-0.7, 0.7),
               size=[[0, 0.12], [1, 0.03]], size_var=0.5, color=[[0, HOT], [0.4, LILAC], [1, VIOLET]], alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    f.particle("po", at=(0, 2), rate=14, sprite=bolt.SPARK, frames="random", blend="additive", bright=True, shape=sources(0.1), life=(6, 12),
               dir="up", speed=(0.0, 0.05), spread=0.08, drag=0.86, size=[[0, 0.055], [1, 0.015]], color=[[0, LILAC], [1, VIOLET]],
               alpha=[[0, 0.9], [1, 0]])
    f.screen("clarao", at=(0, 2), flash=True, color=LILAC, alpha=[[0, 0.2], [0.5, 0.1], [1, 0]], range=[8, 18])
    f.camera_shake("tranco", at=(0, 6), intensity=[[0, 1.7], [0.35, 0.8], [1, 0]], range=[6, 16], freq=11, roll=0.5)
    f.sound("som_corte", at=0, sound="oldstories:fx.ley_line_cut", volume=1.0, pitch_var=0.02)
    return f


def echo():
    f = Fx("ley_line_echo", name="Linha de Ley: segundo corte", radius=CONST["ref"], length=11)
    _slash(f, 0.6, forward=False)
    f.particle("lascas", at=0, burst=18, essential=True, sprite=bolt.SHARD, frames="random", blend="additive", bright=True,
               shape=sources(0.05), life=(5, 10), dir="up", speed=(0.0, 0.05), spread=0.1, drag=0.84, spin=(-0.6, 0.6),
               size=[[0, 0.09], [1, 0.02]], color=[[0, HOT], [1, VIOLET]], alpha=[[0, 0.9], [1, 0]])
    f.camera_shake("tranco", at=(0, 4), intensity=[[0, 0.7], [1, 0]], range=[6, 16], freq=11, roll=0.5)
    f.sound("som_corte", at=0, sound="oldstories:fx.ley_line_echo", volume=0.8, pitch_var=0.03)
    return f


def hit():
    """Onde a linha cruzou o corpo: um pedaço curto de gume no rumo do risco, estouro de lascas e o tinido do fio."""
    f = Fx("ley_line_hit", name="Linha de Ley: acerto", radius=0.85, length=9)
    f.sheet("talho", at=(0, 6), essential=True, plane="face", width=[[0, 0.75], [0.3, 0.45], [1, 0.05]],
            taper=smooth([[0, 0], [0.5, 1], [1, 0]]), texture=EDGE, blend="additive", color=[[0, HOT], [0.5, LILAC], [1, VIOLET]],
            alpha=[[0, 1], [0.5, 1], [1, 0]])
    f.light("clarao", at=(0, 3), texture=GLOW, size=[[0, 1.5], [1, 0.8]], depth=False, color=[[0, HOT], [1, ARC]],
            alpha=[[0, 0.85], [1, 0]])
    f.particle("lascas", at=0, burst=16, sprite=bolt.SHARD, frames="random", blend="additive", bright=True, shape=sphere(0.12),
               life=(6, 11), dir="away", speed=(0.1, 0.32), spread=0.04, drag=0.82, gravity=0.014, spin=(-0.7, 0.7),
               size=[[0, 0.11], [1, 0.025]], size_var=0.4, color=[[0, HOT], [0.5, ARC], [1, VIOLET]], alpha=[[0, 1], [1, 0]])
    f.sound("som_acerto", at=0, sound="oldstories:fx.ley_line_hit", volume=0.45, pitch_var=0.08)
    return f


def sounds(style=None):
    k = dict(style=style or SOUND_STYLE, gain_db=-4)
    return [
        Sound("ley_line_mark", "ley", kind="mark", variants=2, subtitle=("Runa acende", "Rune kindles"), **k),
        Sound("ley_line_draw", "ley", kind="draw", variants=2, subtitle=("Linha de ley é riscada", "Ley line is drawn"), **k),
        Sound("ley_line_cut", "ley", kind="cut", variants=3, subtitle=("Linha de ley corta", "Ley line cuts"), **k),
        Sound("ley_line_echo", "ley", kind="echo", variants=2, subtitle=("Linha de ley se fecha", "Ley line closes"), **k),
        Sound("ley_line_hit", "ley", kind="hit", variants=4, subtitle=("Linha de ley talha", "Ley line slices"), **{**k, "gain_db": -8}),
    ]


_VIEW = {"yaw": 24, "pitch": 24, "ppb": 58, "center": (0.0, 0.2, 0.0)}
PREVIEW = {k: {"seed": 5, "view": _VIEW, "sources": [(x / 4, 0, 0) for x in range(-13, 14)]}
           for k in ("ley_line_draw", "ley_line_lock", "ley_line_cut", "ley_line_echo")}
PREVIEW.update({k: {"seed": 5, "view": {"yaw": 24, "pitch": 20, "ppb": 90, "center": (0.0, 0.0, 0.0)}}
                for k in ("ley_line_mark", "ley_line_pen", "ley_line_hit")})


# ================================================================================================== texturas

_LILAC = tuple(int(LILAC[i:i + 2], 16) / 255 for i in (1, 3, 5))
_VIOLET = tuple(int(VIOLET[i:i + 2], 16) / 255 for i in (1, 3, 5))


def blade_texture(w=256, h=64):
    """Gume em pé: o fio branco no eixo, afiado nas pontas, e um véu violeta de fibras que correm no sentido do corte e somem para cima e
    para baixo. Sem contorno: com borda acesa lia como arco."""
    rng = np.random.default_rng(4)
    X, Y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h * 2 - 1)
    lens = np.clip(np.sin(np.pi * X), 0, 1) ** 0.8
    core = np.clip(1 - np.abs(Y) / np.maximum(0.11 * lens, 1e-3), 0, 1) ** 0.6
    f = lambda k: np.asarray(Image.fromarray((rng.random((h, k)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255      # noqa: E731
    fib = np.clip((0.6 * f(6) + 0.4 * f(20) - 0.42) * 3.2, 0, 1)
    r = np.abs(Y) / np.maximum(0.98 * lens, 1e-3)
    veil = np.clip(1 - r, 0, 1) ** 0.9 * (0.12 + 0.95 * fib)
    return bolt._additive(core, (1.0, 0.98, 1.0), (0.74, 0.5, 0.92), np.clip(veil, 0, 1))


def edge_texture(w=8, h=16):
    y = np.abs((np.arange(h) + 0.5) / h * 2 - 1)
    core, halo = np.clip(1 - y / 0.35, 0, 1), np.clip(1 - y, 0, 1) ** 2 * 0.5
    return bolt._additive(np.repeat(core[:, None], w, 1), (1, 1, 1), _LILAC, np.repeat(halo[:, None], w, 1))


def tear_texture(w=256, h=64, seed=21):
    """O ar rasgado: farpas finas que saem do eixo para os dois lados, inclinadas para trás, de comprimentos bem diferentes."""
    from PIL import ImageDraw
    rng = np.random.default_rng(seed)
    S = 4
    im = Image.new("L", (w * S, h * S))
    d = ImageDraw.Draw(im)
    for _ in range(74):
        x, up = rng.uniform(0, w), rng.choice((-1, 1))
        L = h * 0.48 * rng.uniform(0.25, 1.0) ** 1.4
        a, b = 0.12 * h * rng.random(), L
        th = rng.uniform(0.6, 2.0)
        lean = rng.uniform(0.5, 1.1)
        for shift in (-w, 0, w):
            p0, p1 = (x + shift - lean * a, h / 2 + up * a), (x + shift - lean * b, h / 2 + up * b)
            d.polygon([((p0[0] - th) * S, p0[1] * S), ((p0[0] + th) * S, p0[1] * S), (p1[0] * S, p1[1] * S)], fill=int(rng.uniform(110, 255)))
    v = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    return bolt._additive(np.clip(v, 0, 1), (1, 1, 1))


def shade_texture(w=8, h=32):
    """Sombra macia por baixo do gume (translúcida)."""
    y = np.abs((np.arange(h) + 0.5) / h * 2 - 1)
    a = (np.clip(1 - y, 0, 1) ** 0.8 * 255).astype(np.uint8)
    a = np.repeat(a[:, None], w, 1)
    return Image.fromarray(np.dstack([np.full(a.shape, 255, np.uint8)] * 3 + [a]), "RGBA")


def _runes(part=None, cell=32, seed=3):
    """Oito runas na linha. `part`: só a metade de cima ou a de baixo, com o corte em diagonal rasa e a beira acesa."""
    rng = np.random.default_rng(seed)
    order = [0, 3, 1, 2, 3, 0, 2, 1]
    out = np.zeros((cell, cell * 8), np.float32)
    for i, k in enumerate(order):
        g = bolt._strokes(cell, bolt.RUNES[k], 0.1)
        out[:, i * cell:(i + 1) * cell] = g if rng.random() < 0.5 else g[:, ::-1]
    y = (np.arange(cell) + 0.5) / cell
    x = np.arange(cell * 8)
    slope = 0.5 + 0.05 * np.sin(x / cell * math.pi)[None, :]
    if part:
        keep = y[:, None] < slope if part == "upper" else y[:, None] >= slope
        out = out * keep
    halo = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    if part:
        halo = halo * keep
    return bolt._additive(np.clip(out * 1.15, 0, 1), (1, 1, 1), _VIOLET, np.clip(halo * 1.8, 0, 1) * 0.8)


def textures():
    t = bolt.textures()
    return {k: t[k] for k in ("rune_shard", "arcane_spark")}


def world_textures():
    return {"fx/ley_blade": blade_texture(), "fx/ley_edge": edge_texture(), "fx/ley_tear": tear_texture(), "fx/ley_shade": shade_texture(),
            "fx/ley_runes": _runes(), "fx/ley_runes_upper": _runes("upper"), "fx/ley_runes_lower": _runes("lower"),
            "fx/rune_bolt": bolt.rune_bolt_texture(), "fx/ley_glow": glow_texture()}


def glow_texture(n=32):
    X, Y = np.meshgrid((np.arange(n) + 0.5) / n * 2 - 1, (np.arange(n) + 0.5) / n * 2 - 1)
    r = np.hypot(X, Y)
    return bolt._additive(np.clip(1 - r / 0.32, 0, 1), (1, 1, 1), _LILAC, np.clip(1 - r, 0, 1) ** 2.2 * 0.8)


# ================================================================================================== jogo


def skill():
    c = CONST
    k = lambda n: f"oldstories:ley_line_{n}"                                          # noqa: E731
    return {
        "name": "Linha de Ley",
        "description": "Risca o ar com o olhar por um instante; o risco vira um corte que atravessa tudo por onde passou.",
        "icon": "oldstories:skill_ley_line",
        "cast_style": "oldstories:swing",
        "cost": {"mana": c["mana"][0]},
        "cooldown_ticks": c["cooldown"][0],
        "target": {"type": "self"},
        "phases": {
            #  o tempo de riscar é do gesto: a velocidade de conjuração não o encurta
            "cast": {"ticks": c["mark"] + c["draw"], "interruptible": True, "fixed_time": True},
            "active": {"ticks": c["wait"] + c["close"] + 2},
        },
        "events": [
            {"id": "line", "phase": "active", "tick": 0, "every": 1, "type": "draw_line", "range": c["range"], "length": c["length"][0],
             "margin": c["margin"], "mark": c["mark"], "tap_under": c["tap_under"], "tap_length": c["tap_length"], "jump": c["jump"],
             "depth_min": c["depth"][0], "depth_max": c["depth"][1], "cut": c["cut"], "wait": c["wait"],
             "amount": {"power": c["power"][0]}, "element": "arcane",
             "fx_mark": k("mark"), "fx_pen": k("pen"), "fx_draw": k("draw"), "fx_lock": k("lock"), "fx_cut": k("cut"), "fx_hit": k("hit")},
        ],
        "ranks": {
            "max": 5,
            "values": {"events.line.amount.power": c["power"], "events.line.length": c["length"], "cost.mana": c["mana"],
                       "cooldown_ticks": c["cooldown"]},
            "milestones": {
                "3": {"events.line.status": {"id": "minecraft:slowness", "ticks": c["slow_ticks"], "amplifier": 1}},
                "5": {"events.line.echo": {"delay": c["close"], "power": c["echo_power"], "fx": k("echo")}},
            },
            "notes": {"3": "Quem o corte atinge fica com Lento II por 1,5 s.",
                      "5": "A cicatriz corta de novo ao se fechar, com 40% do dano."},
        },
    }


# ================================================================================================== palco

EYE = np.array([0.0, 1.62, 0.0])


def _dir(aim):
    """(rumo, altura) em graus -> direção do olhar; 0, 0 = +x na horizontal."""
    y, p = math.radians(aim[0]), math.radians(aim[1])
    return np.array([math.cos(p) * math.cos(y), math.sin(p), math.cos(p) * math.sin(y)])


def _ray(d, mobs, margin=0.0):
    """O primeiro mob que o olhar cruza: (índice, distância ao centro dele no raio) ou None."""
    best = None
    for i, (x, z) in enumerate(mobs):
        lo, hi = np.array([x - .3 - margin, 0, z - .3 - margin]), np.array([x + .3 + margin, 1.95 + margin, z + .3 + margin])
        with np.errstate(divide="ignore"):
            a, b = (lo - EYE) / d, (hi - EYE) / d
        t0, t1 = np.minimum(a, b).max(), np.maximum(a, b).min()
        if t0 < t1 and t1 > 0 and t0 <= CONST["range"] and (best is None or t0 < best[2]):
            best = (i, float((t0 + t1) / 2 - 0.35), t0)                      # um pouco à frente do meio do corpo: o corte não some nele
    return best


def trace(aims, mobs, length):
    """O risco: direções do olhar -> (pontos no mundo, {mob: (índice no risco, ponto do corpo)}). A conta que o Java terá de fazer.

    1. cada direção que cruza um mob ganha a distância dele; 2. entre dois mobs a distância liga um ao outro; antes do primeiro e depois
    do último fica igual à dele; sem mob nenhum, vale o chão mirado no começo, entre 3 e 10 blocos; 3. o chão corta: a linha não entra nele;
    4. acaba quando a tinta (`length`) acaba."""
    D = [_dir(a) for a in aims]
    seen = [_ray(d, mobs, CONST["margin"]) for d in D]
    keys = []
    for i, s in enumerate(seen):                                    # um mob bem atrás dos outros é cortado, mas não puxa a linha até ele
        if s and (not keys or abs(s[1] - keys[-1][1]) <= CONST["jump"]):
            keys.append((i, float(np.hypot(mobs[s[0]][0], mobs[s[0]][1])) - 0.42))      # a mesma distância no mob inteiro: a linha não serrilha
    ground = lambda d: EYE[1] / -d[1] if d[1] < -1e-3 else 99.0                        # noqa: E731
    if keys:
        depth = np.interp(np.arange(len(D)), *zip(*keys))
        w = min(13, len(D) // 2 * 2 - 1)
        if w > 2:                                                    # curva, não degrau, de um mob ao outro
            depth = np.convolve(np.pad(depth, w // 2, mode="edge"), np.hanning(w + 2)[1:-1] / np.hanning(w + 2).sum(), "valid")
    else:
        depth = np.full(len(D), float(np.clip(ground(D[0]), *CONST["depth"])))
    pts, hits, ink = [], {}, 0.0
    for i, d in enumerate(D):
        p = EYE + d * min(depth[i], ground(d) - 0.08)
        if pts:
            ink += float(np.linalg.norm(d - D[i - 1]) * np.linalg.norm(p - EYE))      # só o que andou de lado: ir mais fundo não gasta
            if ink > length:
                break
        pts.append(p)
        if seen[i]:
            hits.setdefault(seen[i][0], []).append(i)
    return np.array(pts), {m: (v[len(v) // 2], EYE + D[v[len(v) // 2]] * seen[v[len(v) // 2]][1]) for m, v in hits.items()}


#  o gesto da câmera: (rumo, altura) em graus por onde ela passa
SCENES = {
    #  nome: (gesto, rank, mobs, câmera)
    "risco": ([(-27, 3), (-10, -3), (8, -8), (26, -14)], 2, [(6.0, -2.5), (6.6, -0.6), (6.3, 1.1), (5.8, 2.6), (9.6, -3.4)], "fp"),
    "curva": ([(-24, -12), (-15, 5), (-2, 4), (6, -10), (17, -13), (27, 2)], 5, [(6.4, -2.4), (7.4, -0.2), (5.6, 1.4), (6.6, 3.0)], "fp"),
    "parado": ([(2, -7), (2.4, -7)], 1, [(5.6, -0.9), (5.8, 0.9), (6.0, 3.8)], "fp"),
    "de_lado": ([(-27, 3), (-10, -3), (8, -8), (26, -14)], 5, [(6.0, -2.5), (6.6, -0.6), (6.3, 1.1), (5.8, 2.6), (9.6, -3.4)], "side"),
}


def _spline(keys, u):
    """Curva suave pelos pontos do gesto (Catmull-Rom), `u` de 0 a 1."""
    K = np.asarray([keys[0], *keys, keys[-1]], float)
    x = min(max(u, 0.0), 1.0) * (len(keys) - 1)
    i = min(int(x), len(keys) - 2)
    f = x - i
    a, b, c, d = K[i:i + 4]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - 3 * c + d - a) * f ** 3)


def stage(which="all", suffix=""):
    from forge.fx.v2.stage import MAGE, Figure, Play, Stage, View
    c = CONST
    st = Stage("ley_line")
    for name, (gesture, rank, mobs, cam) in SCENES.items():
        if which not in ("all", name):
            continue
        press = 8
        start, end = press + c["mark"], press + c["mark"] + c["draw"]
        at, close = end + c["cut"], end + c["close"]
        limit = c["length"][rank - 1]
        ease = lambda u: u * u * (3 - 2 * u) * 0.7 + u * 0.3                                                      # noqa: E731
        aim = lambda t: tuple(_spline(gesture, ease(min(1.0, max(0.0, (t - start) / (c["draw"] - 2))))))              # noqa: E731,B023
        fine = lambda t: [aim(start + k / 8) for k in range(max(2, int((min(t, end) - start) * 8) + 1))]             # noqa: E731,B023
        pts, cross = trace(fine(end), mobs, limit)
        if np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() < c["tap_under"]:                 # parado: atravessado no ponto mirado
            y, p = aim(end)
            r = _ray(_dir((y, p)), mobs, c["margin"])
            near = [math.hypot(*q) for q in mobs if abs(math.degrees(math.atan2(q[1], q[0])) - y) < 20 and math.hypot(*q) <= c["range"]]
            far = r[1] if r else min(near) - 0.42 if near else float(np.clip(EYE[1] / max(1e-3, -math.sin(math.radians(p))), *c["depth"]))
            half = math.degrees(c["tap_length"] / 2 / far)
            pts, cross = trace([(y + half * k / 40, p + 3 - 6 * (k + 40) / 80) for k in range(-40, 41)], mobs, 99)
        whole = [tuple(q) for q in pts]
        org = tuple(pts.mean(0))
        live = lambda t: trace(fine(t), mobs, limit)[0]                                                                # noqa: E731,B023
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        pen_path = [tuple(live(start + k)[-1]) for k in range(c["draw"] + 1)]
        plays = [Play("ley_line_mark", press, tuple(pts[0]) if len(gesture) > 2 else org),
                 Play("ley_line_pen", start, motion={"path": pen_path, "ticks": c["draw"]}),
                 Play("ley_line_draw", start, org, path=live, stop=end),
                 Play("ley_line_lock", end, org, path=whole), Play("ley_line_cut", at, org, path=whole)]
        if rank == 5:
            plays.append(Play("ley_line_echo", close, org, path=whole))
        order = []
        for m, (i, spot) in cross.items():
            a, b = pts[max(0, i - 6)], pts[min(len(pts) - 1, i + 6)]
            d = (b - a) / max(np.linalg.norm(b - a), 1e-6) * 0.75
            seg = [tuple(spot - d), tuple(spot), tuple(spot + d)]
            when = at + round(run[i] / run[-1])
            order.append((m, when))
            plays.append(Play("ley_line_hit", when, tuple(spot), path=seg))
            if rank == 5:
                plays.append(Play("ley_line_hit", close, tuple(spot), path=seg, volume=0.6))

        def figures(t, order=dict(order), mobs=mobs, cam=cam, rank=rank, close=close):
            out = []
            for i, m in enumerate(mobs):
                times = [order[i]] + ([close] if rank == 5 else []) if i in order else []
                since = min((t - h for h in times if t >= h), default=99)
                out.append(Figure((m[0], 0, m[1]), hurt=max(0.0, 1 - since / 8)))
            return out + ([Figure((0, 0, 0), MAGE)] if cam == "side" else [])

        def view(t, cam=cam, aim=aim):
            if cam == "side":
                return View((0.6, 3.6, 7.6), (5.0, 1.0, 0.0), 62)
            return View(tuple(EYE), tuple(EYE + _dir(aim(t)) * 8), 70)
        say = lambda t: ("mirando" if t < press else "aperta: a runa acende" if t < start else "riscando com a câmera" if t < end  # noqa: E731,B023
                         else "silêncio" if t < at else "corte" if t < close or rank < 5 else "segundo corte") + f"   rank {rank}"   # noqa: B023
        print(name, "comprimento", round(run[-1], 1), "mobs", sorted(cross))
        st.render(close + 16, view, figures, plays, name + suffix, label=say, crosshair=cam == "fp",
                  picks=(press + 2, start + 6, end - 2, end + 2, at, at + 1, at + 2, at + 4, at + 8, close, close + 1, close + 4))
