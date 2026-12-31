"""Solver de formas: estados que o jogo NÃO recalcula quando coloca um template na geração.

Escadas (cantos internos e externos), cercas, vidraças, grades e muros (conexões); a água de dentro da
peça não muda. As regras seguem as do jogo (StairBlock.getStairsShape, FenceBlock, IronBarsBlock,
WallBlock), simplificadas onde a diferença não aparece num template.
"""

from __future__ import annotations

from .template import State

DIRS = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
CCW = {"north": "west", "west": "south", "south": "east", "east": "north"}
AXIS = {"north": "z", "south": "z", "west": "x", "east": "x"}
OPP = {"north": "south", "south": "north", "west": "east", "east": "west"}

# blocos que não são cubo cheio (não dão apoio a conexões)
_NOT_FULL = ("air", "vine", "door", "stairs", "slab", "lantern", "bed", "torch", "trapdoor", "fence", "pane", "bars",
             "wall", "carpet", "ladder", "flower_pot", "potted", "button", "pressure_plate", "sign", "banner",
             "chain", "anvil", "grindstone", "lectern", "cauldron", "brewing_stand", "campfire", "candle",
             "chest", "scaffolding", "glass_pane", "leaves", "short_grass", "tall_grass", "rail", "_head")


def is_stairs(s: State | None) -> bool:
    return s is not None and s.name.endswith("_stairs")


def is_fence(s):
    return s is not None and s.name.endswith("_fence")


def is_gate(s):
    return s is not None and s.name.endswith("_fence_gate")


def is_pane(s):
    return s is not None and (s.name.endswith("_pane") or s.name.endswith("glass_pane") or s.name == "minecraft:iron_bars")


def is_wall(s):
    return s is not None and s.name.endswith("_wall") and "sign" not in s.name and "banner" not in s.name


def is_full(s: State | None) -> bool:
    if s is None:
        return False
    n = s.name.split(":")[1]
    if n.startswith("air") or n.endswith("_leaves"):
        return False
    return not any(k in n for k in _NOT_FULL)


def _stair_shape(blocks, pos, s: State) -> str:
    x, y, z = pos
    facing, half = s.get("facing"), s.get("half")

    def at(d):
        dx, dz = DIRS[d]
        return blocks.get((x + dx, y, z + dz))

    def can_take(face):
        n = at(face)
        return not is_stairs(n) or n.get("facing") != facing or n.get("half") != half

    front = at(facing)
    if is_stairs(front) and front.get("half") == half:
        d1 = front.get("facing")
        if AXIS[d1] != AXIS[facing] and can_take(OPP[d1]):
            return "outer_left" if d1 == CCW[facing] else "outer_right"
    back = at(OPP[facing])
    if is_stairs(back) and back.get("half") == half:
        d2 = back.get("facing")
        if AXIS[d2] != AXIS[facing] and can_take(d2):
            return "inner_left" if d2 == CCW[facing] else "inner_right"
    return "straight"


def _molhado(s: State) -> bool:
    """Quem veio com água dentro continua com ela: secar aqui abria bolsa de ar em toda escada debaixo d'água."""
    return s.get("waterlogged") == "true"


def solve(blocks: dict):
    """Resolve todas as formas no lugar (blocks: (x, y, z) -> State)."""
    updates = {}
    for pos, s in blocks.items():
        x, y, z = pos
        if is_stairs(s):
            updates[pos] = s.with_(shape=_stair_shape(blocks, pos, s), waterlogged=_molhado(s))
        elif is_fence(s):
            conn = {}
            for d, (dx, dz) in DIRS.items():
                n = blocks.get((x + dx, y, z + dz))
                conn[d] = is_fence(n) or is_gate(n) or is_full(n)
            updates[pos] = s.with_(**conn, waterlogged=_molhado(s))
        elif is_pane(s):
            conn = {}
            for d, (dx, dz) in DIRS.items():
                n = blocks.get((x + dx, y, z + dz))
                conn[d] = is_pane(n) or is_full(n) or is_wall(n)
            updates[pos] = s.with_(**conn, waterlogged=_molhado(s))
        elif is_wall(s):
            conn = {}
            for d, (dx, dz) in DIRS.items():
                n = blocks.get((x + dx, y, z + dz))
                conn[d] = is_wall(n) or is_full(n) or is_pane(n) or is_gate(n)
            above = blocks.get((x, y + 1, z))
            straight = (conn["north"] and conn["south"] and not conn["east"] and not conn["west"]) or \
                       (conn["east"] and conn["west"] and not conn["north"] and not conn["south"])
            up = not straight or (above is not None and not above.name.endswith(":air"))
            tall = above is not None and is_full(above)
            props = {d: ("tall" if tall else "low") if c else "none" for d, c in conn.items()}
            updates[pos] = s.with_(**props, up=up, waterlogged=_molhado(s))
        elif s.name.endswith("_slab") or s.name.endswith("_trapdoor") or s.name.endswith("lantern") \
                or s.name.endswith("ladder") or s.name.endswith("_chain") or s.name == "minecraft:chain":
            if s.get("waterlogged") is None:
                updates[pos] = s.with_(waterlogged=False)
    blocks.update(updates)
