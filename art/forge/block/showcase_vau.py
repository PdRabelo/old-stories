"""Os mostruários do Vau no jogo. O primeiro, data/oldstories/function/teste/vau.mcfunction, monta em volta de quem roda
uma folha de nenúfar na água, uma copa com a cortina, os oito achados na corda, as nepentes e uma corda esticada.

    python -m forge.block.showcase_vau        (de dentro de art/)
    /function oldstories:teste/vau            no jogo, num mundo de teste: apaga 33 x 14 x 35 blocos à frente (+Z)
    /function oldstories:teste/vau_vegetacao  a segunda leva (junco, flor, raiz, musgo, cogumelo, broto, erva): 29 x 13 x 17
    /function oldstories:teste/vau_casas      a terceira (telhados, pano, rede, ofício do rio, planta da água): 33 x 15 x 21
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


def houses():
    """O quintal do rio: quatro telhados lado a lado, a parede com janela vestida, a rede a secar, as miudezas no chão e a água na frente."""
    out = ["# Gerado por art/forge/block/showcase_vau.py. Mundo de teste: apaga o que houver à frente."]

    def fill(a, b, block):
        out.append("fill " + " ".join(f"~{v}" for v in (*a, *b)) + f" {block}")

    def put(x, y, z, block):
        out.append(f"setblock ~{x} ~{y} ~{z} {block}")

    def column(x, z, y0, n, block, water=0):
        for i in range(n):
            part = "single" if n == 1 else "base" if i == 0 else "top" if i == n - 1 else "middle"
            put(x, y0 + i, z, f"oldstories:{block}[part={part},waterlogged={str(i < water).lower()}]")

    fill((-16, 0, 2), (16, 11, 22), "minecraft:air")
    fill((-16, -3, 2), (16, -1, 22), "minecraft:grass_block")
    fill((-16, -3, 2), (16, -3, 7), "minecraft:mud")
    fill((-16, -2, 2), (16, -1, 7), "minecraft:water")
    plaster = "oldstories:town_plaster"
    for i, roof in enumerate(("kingdom_thatch", "wet_shingle", "moss_roof", "sail_cloth")):     # uma casinha por telhado, a empena para quem olha
        x0 = -15 + i * 8
        fill((x0, 0, 14), (x0 + 5, 3, 19), plaster)
        fill((x0 + 1, 0, 15), (x0 + 4, 3, 18), "minecraft:air")
        for n in range(3):
            y = 4 + n
            fill((x0 - 1 + n, y, 13), (x0 - 1 + n, y, 20), f"oldstories:{roof}_stairs[facing=east,half=bottom]")
            fill((x0 + 6 - n, y, 13), (x0 + 6 - n, y, 20), f"oldstories:{roof}_stairs[facing=west,half=bottom]")
            if n < 2:
                for z in (14, 19):
                    fill((x0 + n, y, z), (x0 + 5 - n, y, z), plaster)
        fill((x0 + 2, 6, 13), (x0 + 3, 6, 20), f"oldstories:{roof}")
        if roof == "sail_cloth":
            fill((x0 + 2, 7, 13), (x0 + 3, 7, 20), f"oldstories:{roof}_slab[type=bottom]")
        else:
            for z in range(13, 21):
                part = "end_a" if z == 13 else "end_b" if z == 20 else "middle"
                for x in (x0 + 2, x0 + 3):
                    put(x, 7, z, f"oldstories:{roof}_ridge[axis=z,part={part}]")
        fill((x0 + 2, 1, 14), (x0 + 3, 2, 14), "minecraft:glass_pane[east=true,west=true]")
        for x, part in ((x0 + 2, "right"), (x0 + 3, "left")):                     # a floreira debaixo da janela, e as venezianas
            put(x, 0, 13, f"oldstories:window_flower_box[facing=north,part={part}]")
        for x, low in ((x0 + 1, 4), (x0 + 4, 2)):
            for n in (0, 1):
                put(x, 1 + n, 13, f"oldstories:river_shutter[face=wall,facing=north,look={low + n}]")
    for x in range(-14, -9):                                                      # a rede no varal de paus, e o pano pendurado
        put(x, 1, 10, f"oldstories:fishing_net[facing=north,part={'right' if x == -14 else 'left' if x == -10 else 'middle'}]")
        put(x, 2, 10, "minecraft:stripped_spruce_log[axis=x]")
    for x in (-15, -9):
        column(x, 10, 0, 4, "thin_pole")
    fill((-6, 3, 10), (8, 3, 10), "minecraft:stripped_spruce_log[axis=x]")
    for i in range(7):
        put(-6 + 2 * i, 2, 10, f"oldstories:sail_drape[face=ceiling,facing=north,look={i}]")
    for x in (-7, 9):
        column(x, 10, 0, 5, "thin_pole")
    floor = [("net_heap", 3), ("wicker_basket", 6), ("driftwood", 4), ("river_pebbles", 5)]
    spots = [(x, z) for z in (8, 9) for x in range(-15, 16, 3)] + [(x, 11) for x in range(-13, 16, 3)]
    for (x, z), (name, look) in zip(spots, [(n, k) for n, c in floor for k in range(c)]):
        put(x, 0, z, f"oldstories:{name}[face=floor,facing=north,look={look}]")
    for i in range(3):
        put(11 + 2 * i, 0, 11, f"oldstories:cart_wheel[face=wall,facing=north,look={i}]")
        put(11 + 2 * i, 1, 11, "minecraft:air")
    for i in range(3):
        put(-4 + 3 * i, 0, 12, f"oldstories:patched_bedroll[face=floor,facing=north,look={i}]")
    for i, x in enumerate(range(-15, 16, 5)):                                     # a água: poste de amarra, alga acesa, pétala; e a moita na beira
        column(x, 7, -2, 4, "mooring_post", 2)
        column(x + 2, 5, -2, 1 + i % 2, "glowing_waterweed", 2)
        put(x + 1, 0, 4, f"oldstories:floating_petals[face=floor,facing=north,look={i % 6}]")
    for x in range(-14, 16, 4):
        put(x, 0, 12, "oldstories:marsh_tussock[face=floor,facing=north]")
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, cmds in (("vau", lines()), ("vau_vegetacao", vegetation()), ("vau_casas", houses())):
        path = OUT / f"{name}.mcfunction"
        path.write_text("\n".join(cmds) + "\n", encoding="utf-8")
        print(f"{path}: {len(cmds)} comandos")
