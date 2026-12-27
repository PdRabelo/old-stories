"""Gerador de casa (arquétipo house) em passos, sobre a grade 3D.

Coordenadas locais antes de girar: x = largura, z = profundidade, frente (porta) no lado norte (z = 0).
A camada y = 0 é o piso, no mesmo y do chão do lote (a porta abre no nível de quem anda na rua).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..core.seeds import Rng
from .template import AIR, State, Template

FOUNDATION_DEPTH = 3   # camadas de fundação abaixo do chão (enterradas)
ROTATION_FOR_FACING = {"north": 0, "east": 1, "south": 2, "west": 3}


@dataclass
class HouseResult:
    template: Template
    floor_offset: int   # camada do template que fica no y do chão do lote


def _role(style, name):
    v = style["roles"][name]
    return v


def _pick(rng: Rng, v):
    if isinstance(v, list):
        return rng.weighted([(n, w) for n, w in v])
    return v


def build_house(style: dict, archetype: dict, rng: Rng, max_w: int, max_d: int) -> HouseResult:
    fw = archetype["footprint"]["width"]
    fd = archetype["footprint"]["depth"]
    # telhado tem beiral de 1 bloco em cada lado; degrau na frente ocupa 1
    W = rng.int_between(fw[0], min(fw[1], max_w - 2))
    D = rng.int_between(fd[0], min(fd[1], max_d - 3))
    if W < fw[0] or D < fd[0]:
        raise ValueError(f"lote pequeno demais para {archetype['id']}: cabe {max_w}x{max_d}")
    S = rng.pick(style["storey_height"])
    chimney = rng.chance(archetype.get("chimney_chance", 0.0))

    t = Template()
    wall = _role(style, "wall")
    frame = _role(style, "frame")
    floor = _role(style, "floor")
    F = FOUNDATION_DEPTH

    # 1-2. fundação (enterrada) e piso
    for x in range(W):
        for z in range(D):
            for y in range(-F, 0):
                t.set(x, y, z, _pick(rng, _role(style, "foundation")))
            edge = x in (0, W - 1) or z in (0, D - 1)
            t.set(x, 0, z, _pick(rng, _role(style, "foundation")) if edge else floor)

    # 3. paredes com estrutura nos cantos; interior vazio (ar, para cortar o terreno)
    for y in range(1, S + 1):
        for x in range(W):
            for z in range(D):
                corner = x in (0, W - 1) and z in (0, D - 1)
                edge = x in (0, W - 1) or z in (0, D - 1)
                if corner:
                    t.set(x, y, z, State.of(frame, axis="y"))
                elif edge:
                    t.set(x, y, z, wall)
                else:
                    t.set(x, y, z, AIR)

    # viga do topo das paredes
    yt = S + 1
    for x in range(W):
        for z in range(D):
            corner = x in (0, W - 1) and z in (0, D - 1)
            if corner:
                t.set(x, yt, z, State.of(frame, axis="y"))
            elif z in (0, D - 1):
                t.set(x, yt, z, State.of(frame, axis="x"))
            elif x in (0, W - 1):
                t.set(x, yt, z, State.of(frame, axis="z"))
            else:
                t.set(x, yt, z, AIR)

    # 4. aberturas: porta no centro da frente, janelas em ritmo
    door_x = W // 2
    door = _role(style, "door")
    t.set(door_x, 1, 0, State.of(door, facing="south", half="lower", hinge="left", open=False, powered=False))
    t.set(door_x, 2, 0, State.of(door, facing="south", half="upper", hinge="left", open=False, powered=False))
    window = _role(style, "window")
    win_rows = [2] if S == 3 else [2, 3]
    for x in range(2, W - 2, 2):
        if abs(x - door_x) <= 1:
            continue
        for y in win_rows:
            t.set(x, y, 0, window)
    for x in range(2, W - 2, 2):
        for y in win_rows:
            t.set(x, y, D - 1, window)
    for z in range(2, D - 2, 2):
        for y in win_rows:
            t.set(0, y, z, window)
            t.set(W - 1, y, z, window)

    # 5. telhado de duas águas, cumeeira ao longo de z, beiral de 1
    stairs = _role(style, "roof_stairs")
    ridge = _role(style, "roof_ridge")
    yr = yt + 1
    k = 0
    while True:
        left, right = -1 + k, W - k
        y = yr + k
        if left > right:
            break
        for z in range(-1, D + 1):
            if left == right:
                t.set(left, y, z, ridge)
            else:
                t.set(left, y, z, State.of(stairs, facing="east", half="bottom", shape="straight", waterlogged=False))
                t.set(right, y, z, State.of(stairs, facing="west", half="bottom", shape="straight", waterlogged=False))
        # empena (triângulo das pontas) e ar no sótão
        for x in range(left + 1, right):
            for z in range(0, D):
                if z in (0, D - 1):
                    t.set(x, y, z, wall)
                else:
                    t.set(x, y, z, AIR)
        if left + 1 >= right:
            if left + 1 == right:
                # largura par: as duas águas se encontram sem bloco de cumeeira
                pass
            break
        k += 1
    roof_top = yr + k

    # 6. chaminé no canto de trás
    if chimney:
        cx, cz = 1, D - 2
        for y in range(1, roof_top + 2):
            t.set(cx, y, cz, _role(style, "chimney"))

    # 7. interior
    props = set(archetype.get("props", []))
    if "lantern" in props:
        t.set(W // 2, 1, D // 2, State.of("minecraft:lantern", hanging=False, waterlogged=False))
    if "crafting_table" in props and W >= 5:
        t.set(W - 2, 1, 1, "minecraft:crafting_table")
    if "bed" in props and D >= 6:
        bx = W - 2
        t.set(bx, 1, D - 3, State.of("minecraft:red_bed", facing="south", part="foot", occupied=False))
        t.set(bx, 1, D - 2, State.of("minecraft:red_bed", facing="south", part="head", occupied=False))

    # 9. solver de formas
    t.solve_panes({window})
    return HouseResult(template=t, floor_offset=F)
