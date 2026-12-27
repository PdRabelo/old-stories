"""Estruturas simples do assentamento: poço, trechos de muralha, píeres. Mesma grade e solver do gerador."""

from __future__ import annotations

import math

from .shapes import solve
from .template import AIR, State, Template

WALL_STYLES = {
    "low_stone": {"block": "minecraft:stone_bricks", "alt": [["minecraft:stone_bricks", 6], ["minecraft:cracked_stone_bricks", 1],
                                                              ["minecraft:mossy_stone_bricks", 1]],
                  "cap": "minecraft:stone_brick_wall", "height": 5, "thick": 2},
    "high_stone": {"block": "minecraft:stone_bricks", "alt": [["minecraft:stone_bricks", 6], ["minecraft:cracked_stone_bricks", 1]],
                   "cap": "minecraft:stone_brick_wall", "height": 9, "thick": 3},
    "adobe": {"block": "minecraft:smooth_sandstone", "alt": [["minecraft:smooth_sandstone", 5], ["minecraft:sandstone", 2],
                                                              ["minecraft:cut_sandstone", 1]],
              "cap": "minecraft:sandstone_wall", "height": 7, "thick": 2},
    "palisade": {"block": "minecraft:spruce_log", "alt": [["minecraft:spruce_log", 1]], "cap": "minecraft:spruce_fence",
                 "height": 4, "thick": 1},
}


def _role(style, name, default):
    v = style.get("roles", {}).get(name, default)
    return v[0][0] if isinstance(v, list) else v


def well_template(style) -> Template:
    """Poço 5x5: anel de pedra, água afundada, postes e telhadinho. Camada 2 = nível do chão."""
    t = Template()
    stone = _role(style, "foundation", "minecraft:cobblestone")
    fence = _role(style, "fence", "minecraft:oak_fence")
    slab = _role(style, "roof_slab", "minecraft:oak_slab")
    for x in range(5):
        for z in range(5):
            for y in (0, 1):
                t.set(x, y, z, stone)
            ring = x in (1, 3) or z in (1, 3)
            inner = 1 <= x <= 3 and 1 <= z <= 3
            t.set(x, 2, z, stone if (inner and ring) or not inner else "minecraft:water")
            if inner and not (x == 2 and z == 2):
                t.set(x, 3, z, stone if ring else AIR)
    t.set(2, 1, 2, "minecraft:water")
    t.set(2, 3, 2, AIR)
    for x, z in ((1, 1), (3, 1), (1, 3), (3, 3)):
        t.set(x, 4, z, State.of(fence))
        t.set(x, 5, z, State.of(fence))
    for x in range(1, 4):
        for z in range(1, 4):
            t.set(x, 6, z, State.of(slab, type="bottom", waterlogged=False))
    t.set(2, 5, 2, State.of("minecraft:chain", axis="y", waterlogged=False))
    t.set(2, 4, 2, State.of("minecraft:lantern", hanging=True, waterlogged=False))
    solve(t.blocks)
    return t


def _cells_along(p0, p1, thick):
    (ax, az), (bx, bz) = p0, p1
    L = max(math.hypot(bx - ax, bz - az), 1e-6)
    nx, nz = -(bz - az) / L, (bx - ax) / L
    cells = set()
    steps = int(L * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        x, z = ax + (bx - ax) * t, az + (bz - az) * t
        for k in range(thick):
            off = k - (thick - 1) / 2
            cells.add((int(math.floor(x + nx * off)), int(math.floor(z + nz * off))))
    return cells


def wall_template(style, wall_style, p0, p1, tower_start=False):
    """Trecho de muralha de p0 a p1 (mundo). Devolve (template, (x0, z0) do canto mínimo no mundo).
    Camadas 0-1 = fundação enterrada, camada 2 = nível do chão."""
    ws = WALL_STYLES.get(wall_style, WALL_STYLES["low_stone"])
    cells = _cells_along(p0, p1, ws["thick"])
    if tower_start:
        tx, tz = int(math.floor(p0[0])), int(math.floor(p0[1]))
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                cells.add((tx + dx, tz + dz))
    x0 = min(c[0] for c in cells)
    z0 = min(c[1] for c in cells)
    t = Template()
    H = ws["height"]
    import random as _r   # só para o padrão de variantes, com seed fixa pela posição
    for (x, z) in sorted(cells):
        rnd = _r.Random(x * 73856093 ^ z * 19349663)
        tower = tower_start and abs(x - int(math.floor(p0[0]))) <= 2 and abs(z - int(math.floor(p0[1]))) <= 2
        top = H + (3 if tower else 0)
        for y in range(0, top + 2):
            blk = ws["block"]
            if ws["alt"] and len(ws["alt"]) > 1:
                tot = sum(w for _, w in ws["alt"])
                r = rnd.random() * tot
                for n, w in ws["alt"]:
                    r -= w
                    if r < 0:
                        blk = n
                        break
            t.set(x - x0, y, z - z0, blk)
        if (x + z) % 2 == 0:
            t.set(x - x0, top + 2, z - z0, State.of(ws["cap"]))
    solve(t.blocks)
    return t, (x0, z0)


def pier_template(style, direction, length, deck_y, floor):
    """Píer de 3 de largura saindo da costa na direção dada. floor[i] = y do fundo sob o passo i.
    Devolve (template, (dx0, dz0) do canto mínimo relativo ao início, tamanho)."""
    deck = _role(style, "floor", "minecraft:spruce_planks")
    post = "minecraft:stripped_spruce_log" if "spruce" in deck else "minecraft:oak_log"
    fence = _role(style, "fence", "minecraft:spruce_fence")
    base = min(floor) - 1
    dx, dz = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[direction]
    t = Template()
    cells = []
    for s in range(length):
        for w in (-1, 0, 1):
            x = dx * s + (w if dx == 0 else 0)
            z = dz * s + (w if dz == 0 else 0)
            cells.append((x, z, s, w))
    x0 = min(c[0] for c in cells)
    z0 = min(c[1] for c in cells)
    for x, z, s, w in cells:
        lx, lz = x - x0, z - z0
        t.set(lx, deck_y - base, lz, deck)
        if abs(w) == 1 and s % 4 == 0:
            for y in range(floor[s] - base, deck_y - base):
                t.set(lx, y, lz, State.of(post, axis="y"))
            t.set(lx, deck_y - base + 1, lz, State.of(fence))
        elif abs(w) == 1 and s > 1:
            t.set(lx, deck_y - base + 1, lz, State.of(fence))
        if s == length - 1 and w == 0:
            t.set(lx, deck_y - base + 1, lz, State.of(fence))
            t.set(lx, deck_y - base + 2, lz, State.of("minecraft:lantern", hanging=False, waterlogged=False))
    solve(t.blocks)
    return t, (x0, z0), t.size()
