"""Os mostruários do Vau no jogo. O primeiro, data/oldstories/function/teste/vau.mcfunction, monta em volta de quem roda
uma folha de nenúfar na água, uma copa com a cortina, os oito achados na corda, as nepentes e uma corda esticada.

    python -m forge.block.showcase_vau        (de dentro de art/)
    /function oldstories:teste/vau            no jogo, num mundo de teste: apaga 33 x 14 x 35 blocos à frente (+Z)
    /function oldstories:teste/vau_vegetacao  a segunda leva (junco, flor, raiz, musgo, cogumelo, broto, erva): 29 x 13 x 17
"""
from __future__ import annotations

from pathlib import Path

from . import pad
from .__main__ import ROOT

OUT = ROOT / "src" / "main" / "resources" / "data" / "oldstories" / "function" / "teste"
LEAVES = "minecraft:oak_leaves[persistent=true]"
R = 9                                   # raio da folha
CEIL = 10                               # altura da copa


def lines():
    out = ["# Gerado por art/forge/block/showcase_vau.py. Mundo de teste: apaga o que houver à frente."]

    def fill(a, b, block):
        out.append("fill " + " ".join(f"~{v}" for v in (*a, *b)) + f" {block}")

    def put(x, y, z, block):
        out.append(f"setblock ~{x} ~{y} ~{z} {block}")

    def strand(x, z, n, block="willow_curtain", top=CEIL - 1):
        """n blocos pendendo da copa, com as partes certas."""
        for i in range(n):
            part = "single" if n == 1 else "top" if i == 0 else "base" if i == n - 1 else "middle"
            put(x, top - i, z, f"oldstories:{block}[part={part}]")
        return top - n

    for y in (0, 5, 10):                                        # fill tem teto de 32768 blocos
        fill((-16, y, 2), (16, min(y + 4, 13), 36), "minecraft:air")
    fill((-16, -1, 2), (16, -1, 36), "minecraft:grass_block")
    # a folha, em água funda de 2
    cz = 2 + R + 14
    fill((-R - 2, -3, cz - R - 2), (R + 2, -3, cz + R + 1), "minecraft:mud")
    fill((-R - 2, -2, cz - R - 2), (R + 2, -1, cz + R + 1), "minecraft:water")
    cells = pad.layout(R, 250)
    for (x, z), vein in sorted(cells.items()):
        sides = ",".join(f"{n}={str((x + dx, z + dz) in cells).lower()}"
                         for n, dx, dz in (("north", 0, -1), ("east", 1, 0), ("south", 0, 1), ("west", -1, 0)))
        put(x, 0, cz + z, f"oldstories:giant_lily_pad[{sides},vein={vein}]")
    # a copa e a cortina: atravessa-se para ver a água
    fill((-13, CEIL, 7), (13, CEIL, 11), LEAVES)
    for x in range(-13, 14):
        for z in (10, 11):
            k = (x * 7 + z * 13) % 11
            if k in (2, 9):
                continue
            strand(x, z, 3 + (x * 5 + z * 3) % 6 if abs(x) > 2 else 4 + k % 4)
    # os achados, cada um na sua corda; e as nepentes
    for i in range(8):
        x = -12 + i * 2
        y = strand(x, 8, 4 + i % 2, "willow_rope")
        put(x, y, 8, f"oldstories:river_keepsake[face=ceiling,facing=north,look={i}]")
    for i in range(3):
        x = 5 + i * 3
        y = strand(x, 8, 4, "willow_rope")
        put(x, y, 8, f"oldstories:hanging_pitcher[face=ceiling,facing=north,look={i}]")
        put(x, 0, 6, f"oldstories:ground_pitcher[face=floor,facing=north,look={i}]")
    # a corda esticada
    for x in (-12, -5):
        fill((x, 0, 5), (x, 2, 5), "minecraft:stripped_spruce_log")
    for x in range(-11, -5):
        part = "end_a" if x == -11 else "end_b" if x == -6 else "middle"
        put(x, 2, 5, f"oldstories:willow_rope_line[axis=x,part={part}]")
    return out


def vegetation():
    """Um trecho de margem: a água com junco e flor, um galho grosso entre dois troncos com raiz, musgo e cogumelo, e o
    broto e a erva na grama da frente."""
    out = ["# Gerado por art/forge/block/showcase_vau.py. Mundo de teste: apaga o que houver à frente."]

    def fill(a, b, block):
        out.append("fill " + " ".join(f"~{v}" for v in (*a, *b)) + f" {block}")

    def put(x, y, z, block):
        out.append(f"setblock ~{x} ~{y} ~{z} {block}")

    def column(x, z, y0, n, block, water=0):
        """n blocos de y0 para cima, os `water` de baixo dentro da água."""
        for i in range(n):
            part = "single" if n == 1 else "base" if i == 0 else "top" if i == n - 1 else "middle"
            wet = f",waterlogged={str(i < water).lower()}" if block != "hanging_moss" else ""
            put(x, y0 + i, z, f"oldstories:{block}[part={part}{wet}]")

    fill((-14, 0, 2), (14, 9, 18), "minecraft:air")
    fill((-14, -3, 2), (14, -1, 18), "minecraft:grass_block")
    fill((-10, -3, 6), (10, -3, 15), "minecraft:mud")
    fill((-10, -2, 6), (10, -1, 15), "minecraft:water")
    for x in range(-10, 11):                                    # o junco: ralo na frente, denso no fundo e nas pontas
        for z in range(9, 16):
            k = (x * 31 + z * 17 + x * z * 7) % 23
            if k < (z - 9) * 2 + max(0, abs(x) - 6) * 3:
                column(x, z, -2, 3 + k % 3, "river_reed", 2)
    for i, (x, z) in enumerate(((-7, 6), (-4, 7), (-1, 6), (2, 7), (5, 6), (8, 7), (-6, 8), (0, 9), (4, 9))):
        put(x, 0, z, f"oldstories:blooming_lily[face=floor,facing={('north', 'east', 'south', 'west')[i % 4]},look={i % 4}]")
    wood = "minecraft:dark_oak_wood"
    for x in (-13, 12):
        fill((x, 0, 9), (x + 1, 8, 11), wood)
    fill((-13, 7, 9), (13, 8, 10), wood)                        # o galho: raiz à esquerda, musgo à direita
    for x in range(-10, 11):
        for z in (9, 10):
            k = (x * 7 + z * 13) % 11
            if x == 0 or k in (2, 9) or (x < 0 and k in (4, 6)):
                continue
            n = 1 + k % 4
            column(x, z, 7 - n, n, "hanging_root" if x < 0 else "hanging_moss")
    for i, (x, y) in enumerate(((-13, 1), (-12, 3), (12, 1), (13, 3), (-12, 5), (12, 5))):
        put(x, y, 8, f"oldstories:shelf_fungus[face=wall,facing=north,look={i % 4}]")
    for i, x in enumerate((-9, -6, -3)):
        put(x, 0, 4, f"oldstories:giant_fiddlehead[face=floor,facing=north,look={i}]")
    for i, x in enumerate((2, 4, 6, 8, 10)):
        put(x, 0, 4, f"oldstories:healer_herb[face=floor,stage={min(i, 2)}]")
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, cmds in (("vau", lines()), ("vau_vegetacao", vegetation())):
        path = OUT / f"{name}.mcfunction"
        path.write_text("\n".join(cmds) + "\n", encoding="utf-8")
        print(f"{path}: {len(cmds)} comandos")
