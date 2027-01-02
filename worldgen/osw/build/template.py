"""Grade 3D de blocos, rotação, solver de formas e exportação para .nbt de estrutura."""

from __future__ import annotations

import struct
from dataclasses import dataclass

import numpy as np

from ..core import nbt
from ..core.seeds import stable_hash

AIR = "minecraft:air"


@dataclass(frozen=True)
class State:
    name: str
    props: tuple[tuple[str, str], ...] = ()

    @staticmethod
    def of(name: str, **props) -> "State":
        return State(name, tuple(sorted((k, str(v).lower()) for k, v in props.items())))

    def get(self, key, default=None):
        for k, v in self.props:
            if k == key:
                return v
        return default

    def with_(self, **changes) -> "State":
        d = dict(self.props)
        d.update({k: str(v).lower() for k, v in changes.items()})
        return State(self.name, tuple(sorted(d.items())))

    def __str__(self):
        if not self.props:
            return self.name
        return self.name + "[" + ",".join(f"{k}={v}" for k, v in self.props) + "]"


# rotação de 90 graus no sentido horário, igual a Rotation.CLOCKWISE_90 do jogo: (x, z) -> (-z, x)
_CW = {"north": "east", "east": "south", "south": "west", "west": "north"}


def rotate_state(s: State) -> State:
    d = dict(s.props)
    if "facing" in d and d["facing"] in _CW:
        d["facing"] = _CW[d["facing"]]
    if d.get("axis") == "z" and d.get("part") in ("end_a", "end_b"):      # a viga da forja: a ponta do norte vira a do leste, que é a outra
        d["part"] = "end_b" if d["part"] == "end_a" else "end_a"
    if "axis" in d and d["axis"] in ("x", "z"):
        d["axis"] = "z" if d["axis"] == "x" else "x"
    sides = {k: d[k] for k in ("north", "east", "south", "west") if k in d}
    if sides:
        for k, v in sides.items():
            d[_CW[k]] = v
    return State(s.name, tuple(sorted(d.items())))


class Template:
    def __init__(self):
        self.blocks: dict[tuple[int, int, int], State] = {}

    def set(self, x, y, z, state: State | str):
        if isinstance(state, str):
            state = State(state)
        self.blocks[(x, y, z)] = state

    def get(self, x, y, z):
        return self.blocks.get((x, y, z))

    def bounds(self):
        xs = [p[0] for p in self.blocks]
        ys = [p[1] for p in self.blocks]
        zs = [p[2] for p in self.blocks]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def normalized(self) -> "Template":
        (x0, y0, z0), _ = self.bounds()
        t = Template()
        for (x, y, z), s in self.blocks.items():
            t.blocks[(x - x0, y - y0, z - z0)] = s
        return t

    def size(self):
        (x0, y0, z0), (x1, y1, z1) = self.bounds()
        return x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1

    def rotated(self, steps: int) -> "Template":
        t = self
        for _ in range(steps % 4):
            r = Template()
            for (x, y, z), s in t.blocks.items():
                r.blocks[(-z, y, x)] = rotate_state(s)
            t = r.normalized()
        return t

    # ------------------------------------------------------------------ solver de formas
    def solve_panes(self, pane_names: set[str]):
        """Vidraças, grades e cercas não são recalculadas na geração: a conexão vai pronta."""
        for (x, y, z), s in list(self.blocks.items()):
            if s.name not in pane_names:
                continue
            conn = {}
            for side, (dx, dz) in {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}.items():
                n = self.blocks.get((x + dx, y, z + dz))
                conn[side] = n is not None and _connects(n, pane_names)
            self.blocks[(x, y, z)] = s.with_(**conn, waterlogged=False)

    # ------------------------------------------------------------------ export
    def to_nbt(self, data_version: int) -> bytes:
        pos = np.array(list(self.blocks), np.int64)
        pos -= pos.min(axis=0)
        sx, sy, sz = (int(v) + 1 for v in pos.max(axis=0))
        ordem = np.lexsort((pos[:, 0], pos[:, 2], pos[:, 1]))      # y, z, x
        estados = list(self.blocks.values())
        palette: list[State] = []
        index: dict[State, int] = {}
        visto: dict[int, int] = {}      # id do objeto -> índice: o hash de um estado é caro e o mesmo objeto se repete
        qual = np.empty(len(estados), np.int64)
        for k, n in enumerate(ordem.tolist()):
            s = estados[n]
            i = visto.get(id(s))
            if i is None:
                i = index.get(s)
                if i is None:
                    i = index[s] = len(palette)
                    palette.append(s)
                visto[id(s)] = i
            qual[k] = i
        reg = np.zeros(len(estados), _BLOCO)
        reg["a"], reg["b"], reg["fim"] = _POS, _ESTADO, nbt.END
        reg["pos"], reg["state"] = pos[ordem], qual
        pal = []
        for s in palette:
            entry = {"Name": s.name}
            if s.props:
                entry["Properties"] = {k: v for k, v in s.props}
            pal.append(entry)
        root = {
            "DataVersion": nbt.Int(data_version),
            "size": nbt.List(nbt.INT, [nbt.Int(sx), nbt.Int(sy), nbt.Int(sz)]),
            "palette": nbt.List(nbt.COMPOUND, pal),
            "blocks": nbt.ListaPronta(nbt.COMPOUND, len(reg), reg.tobytes()),
            "entities": nbt.List(nbt.COMPOUND, []),
        }
        return nbt.write_gzip(root)

    def content_hash(self) -> str:
        t = self.normalized()
        text = "\n".join(f"{p[0]},{p[1]},{p[2]}={t.blocks[p]}" for p in sorted(t.blocks))
        return stable_hash(text.encode("utf-8"), 4)


# um bloco no NBT do template: {pos: [x, y, z], state: i}, com os cabeçalhos das duas chaves já escritos
_POS = struct.pack(">bH3sbi", nbt.LIST, 3, b"pos", nbt.INT, 3)
_ESTADO = struct.pack(">bH5s", nbt.INT, 5, b"state")
_BLOCO = np.dtype([("a", f"V{len(_POS)}"), ("pos", ">i4", 3), ("b", f"V{len(_ESTADO)}"), ("state", ">i4"), ("fim", "u1")])

_NO_CONNECT = ("air", "door", "stairs", "slab", "lantern", "bed", "crafting_table", "torch", "trapdoor")


def _connects(n: State, pane_names: set[str]) -> bool:
    if n.name in pane_names:
        return True
    return not any(k in n.name for k in _NO_CONNECT)
