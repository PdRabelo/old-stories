"""Vitrine do lote (docs/FORJA_ITENS_V3.md 5.7.3): uma fachada pequena montada em código com as peças do lote,
renderizada em perspectiva com a luz de bloco, de 3/4 e de frente, e um close na placa. É a prévia que mostra as
peças JUNTAS; o juízo final é do usuário, no jogo.

    python -m forge.block showcase c2       -> out/block/showcase_c2.png

Para um lote novo, escreva uma função build_<lote>(sc) que põe os blocos na Scene (coordenadas em blocos; a
fachada olha para o norte, -Z) e registre em LOTS. As peças entram com a mesma escolha de parte que o Java faz
(coluna: base/meio/topo pelos vizinhos; fileira: esquerda/meio/direita).
"""
from __future__ import annotations

import importlib

from forge import elements_render as ER

from . import ctm, family, pieces
from . import scene as S


def _load(name):
    mod = importlib.import_module(f"forge.block.blocks.{name}")
    importlib.reload(mod)
    return mod


_BUILT = {}


def piece(name):
    if name not in _BUILT:
        _BUILT[name] = pieces.build(name, _load(name))
    return _BUILT[name]["models"]


def put(sc, name, key, pos, y=0):
    info = piece(name)[key]
    sc.model(info["model"], info["tex"], pos, y=y)


def row(n):
    """Partes de uma fileira de n peças (esquerda = -X)."""
    return ["single"] if n == 1 else ["left"] + ["middle"] * (n - 2) + ["right"]


def stack(n):
    return ["single"] if n == 1 else ["base"] + ["middle"] * (n - 2) + ["top"]


def beam(n):
    return ["single"] if n == 1 else ["end_a"] + ["middle"] * (n - 2) + ["end_b"]


def fam_model(base, shape, suffix=""):
    from .__main__ import _resolve
    gen = family.generate(base, shape, f"oldstories:block/{base}")
    return _resolve(gen["models"][f"{base}_{shape}{suffix}"], gen["models"])


def build_c2(sc):
    brick = pieces.block_image("imperial_brick")
    plank = pieces.block_image("archipelago_plank")
    stone = pieces.backdrop("stone")
    # chão
    for x in range(-3, 10):
        for z in range(-5, 3):
            sc.cube((x, -1, z), stone if (x + z) % 5 else brick)
    # fachada: embasamento de tijolo, enxaimel com duas janelas de vidro, cornija de laje
    for x in range(0, 7):
        sc.cube((x, 0, 1), brick)
    windows = {(2, 2, 1), (4, 2, 1)}
    timber = {(x, y, 1) for x in range(0, 7) for y in range(1, 4)} - windows
    ctm.add_to_scene(sc, _load("half_timber").build(), timber)
    ctm.add_to_scene(sc, _load("clear_glass").build(), windows, glass=True)
    slab = fam_model("imperial_brick", "slab")
    for x in range(-1, 8):
        sc.model(slab, brick, (x, 4, 1))
    # colunas imperiais nas pontas da parede
    for x in (-1, 7):
        for y, part in enumerate(stack(4)):
            put(sc, "imperial_column", part, (x, y, 1))
    # toras escuras na frente dos cantos e a viga por cima
    for x in (0, 6):
        for y, part in enumerate(stack(3)):
            put(sc, "dark_log_pillar", part, (x, y, 0))
    for i, part in enumerate(beam(7)):
        put(sc, "dark_log_beam", part, (i, 3, 0))
    # placa, lanternas e hera na parede
    put(sc, "smith_sign", "wall", (3, 2, 0))
    put(sc, "wall_lantern", "wall", (1, 2, 0))
    put(sc, "wall_lantern", "wall", (5, 2, 0))
    from .climber import side_model
    ivy = _load("ivy").build()["plant"]
    ivy.bake()
    for p in ((5, 0, 0), (5, 1, 0), (4, 0, 0)):
        sc.model(side_model("ivy"), ivy.image(), p, y=180)
    # parapeito na frente, mesa e banco
    for i, part in enumerate(row(3)):
        put(sc, "wooden_railing", part, (i, 0, -2))
    for i, part in enumerate(row(2)):
        put(sc, "tavern_table", part, (4 + i, 0, -2))
        put(sc, "tavern_bench", part, (4 + i, 0, -3))
    # cerca e portão de tábua (família), ao longo de Z em x = 8
    post, side = fam_model("archipelago_plank", "fence", "_post"), fam_model("archipelago_plank", "fence", "_side")
    for z in (-4, -3, -1):
        sc.model(post, plank, (8, 0, z))
    sc.model(side, plank, (8, 0, -4), y=180)
    sc.model(side, plank, (8, 0, -3), y=0)
    gate = fam_model("archipelago_plank", "fence_gate")
    sc.model(gate, plank, (8, 0, -2), y=90)
    # muro de tijolo (família) à esquerda
    wpost, wside = fam_model("imperial_brick", "wall", "_post"), fam_model("imperial_brick", "wall", "_side")
    for z in (-4, -3, -2):
        sc.model(wpost, brick, (-2, 0, z))
    for z in (-4, -3):
        sc.model(wside, brick, (-2, 0, z), y=180)
        sc.model(wside, brick, (-2, 0, z + 1), y=0)
    return sc


LOTS = {"c2": build_c2}


def render(lot, out_dir):
    if lot not in LOTS:
        raise SystemExit(f"lote {lot!r} sem vitrine (há: {', '.join(LOTS)})")
    sc = LOTS[lot](S.Scene())
    views = [
        ER.label(sc.render_persp(eye=(-4.5, 4.5, -10.0), target=(4.0, 1.5, 0.0), size=(760, 460), fov=55), "3/4"),
        ER.label(sc.render_persp(eye=(3.5, 2.2, -11.0), target=(3.5, 2.0, 0.0), size=(760, 460), fov=50), "de frente"),
    ]
    close = ER.hstack([
        ER.label(sc.render_persp(eye=(2.2, 3.0, -2.4), target=(3.4, 2.5, 0.5), size=(372, 300), fov=50), "close: placa"),
        ER.label(sc.render_persp(eye=(2.2, 3.0, -2.4), target=(3.4, 2.5, 0.5), size=(372, 300), fov=50,
                                 bg=S.NIGHT, dim=0.28), "close: luz baixa"),
    ])
    night = ER.label(sc.render_persp(eye=(-4.5, 4.5, -10.0), target=(4.0, 1.5, 0.0), size=(760, 460), fov=55,
                                     bg=S.NIGHT, dim=0.25), "3/4, noite (só as lanternas acesas)")
    img = ER.vstack(views + [close, night])
    path = out_dir / f"showcase_{lot}.png"
    img.save(path)
    return path
