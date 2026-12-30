"""O mostruário do Vau no jogo: escreve data/oldstories/function/teste/vau.mcfunction, que monta em volta de quem roda
uma folha de nenúfar na água, uma copa com a cortina, os oito achados na corda, as nepentes e uma corda esticada.

    python -m forge.block.showcase_vau        (de dentro de art/)
    /function oldstories:teste/vau            no jogo, num mundo de teste: apaga 33 x 14 x 35 blocos à frente (+Z)
"""
from __future__ import annotations

from pathlib import Path

from . import pad
from .__main__ import ROOT

OUT = ROOT / "src" / "main" / "resources" / "data" / "oldstories" / "function" / "teste" / "vau.mcfunction"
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


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines()) + "\n"
    OUT.write_text(text, encoding="utf-8")
    print(f"{OUT}: {text.count(chr(10))} comandos")
