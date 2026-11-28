"""Gerador de dungeons (W6): grafo de salas numa grade, corredores retos entre salas vizinhas, sala do chefe
no fim do caminho mais longo e uma escadaria da superfície até o piso.

design/dungeons/<id>.yaml (campos explicados no próprio arquivo). Nada aqui pede Java: o vão da dungeon
é ar explícito dentro dos templates (o jogo escava ao colar a peça), as peças são cortadas em ladrilhos
de TILE x TILE (cada chunk só cola o pedaço dele) e não reservam a superfície (a mata em cima continua);
só a boca da escada reserva. Cada sala (menos a primeira) ganha uma zona de spawn do mod do tamanho do
vão, e a sala do chefe uma zona só com o chefe. As cavernas naturais zeram em volta (raster).

Grade: eixo `u` = direção da escada (para dentro do terreno), eixo `v` = 90 graus à direita. Célula
(a, b) com a >= 0; a sala (0, 0) fica logo depois do pé da escada.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from ..build.shapes import solve
from ..build.template import AIR, State, Template
from ..core.items import Piece
from ..core.seeds import Rng

TILE = 48
DIRS = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west"}


@dataclass
class Room:
    cell: tuple[int, int]
    box: tuple[int, int, int, int]         # x0, z0, x1, z1 do vão (inclusivo)
    height: int
    boss: bool = False

    @property
    def center(self):
        x0, z0, x1, z1 = self.box
        return (x0 + x1) // 2, (z0 + z1) // 2


@dataclass
class DungeonOutput:
    pieces: list = field(default_factory=list)
    templates: dict = field(default_factory=dict)
    reserved: list = field(default_factory=list)
    zones: dict = field(default_factory=dict)
    regions: dict = field(default_factory=dict)
    boxes: list = field(default_factory=list)       # (x0, z0, x1, z1): sem caverna natural em volta
    info: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def load(design: Path) -> list[dict]:
    d = design / "dungeons"
    if not d.exists():
        return []
    return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in sorted(d.glob("*.yaml"))]


def used_blocks(specs) -> set[str]:
    out = set()
    for s in specs:
        for v in (s.get("blocks") or {}).values():
            if isinstance(v, str):
                out.add(v)
            else:
                out |= {i[0] if isinstance(i, list) else i for i in v}
    return out


class _Grid:
    """Blocos em coordenadas do mundo: casca (parede, piso, teto) e vão (ar), o vão vence."""

    def __init__(self, blocks: dict, rng: Rng):
        self.blocks, self.rng = blocks, rng
        self.shell: dict = {}
        self.air: set = set()
        self.extra: dict = {}           # decoração (escada, lanterna, pilar): vence os dois

    def pick(self, role):
        v = self.blocks[role]
        if isinstance(v, str):
            return State(v)
        return State(self.rng.weighted([(n, w) for n, w in v]))

    def box(self, x0, z0, x1, z1, y0, h, floor_role="floor"):
        """Vão de (x0..x1, y0+1..y0+h, z0..z1), piso em y0, teto em y0+h+1, paredes em volta."""
        for x in range(x0 - 1, x1 + 2):
            for z in range(z0 - 1, z1 + 2):
                inside = x0 <= x <= x1 and z0 <= z <= z1
                self.shell.setdefault((x, y0, z), self.pick(floor_role if inside else "wall"))
                self.shell.setdefault((x, y0 + h + 1, z), self.pick("wall"))
                for y in range(y0 + 1, y0 + h + 1):
                    if inside:
                        self.air.add((x, y, z))
                    else:
                        self.shell.setdefault((x, y, z), self.pick("wall"))

    def template_blocks(self):
        out = {}
        for p, s in self.shell.items():
            if p not in self.air:
                out[p] = s
        for p in self.air:
            out[p] = State(AIR)
        out.update(self.extra)
        return out


def _layout(spec, rng):
    """Células das salas (crescimento aleatório a partir de (0, 0), só para a frente) e arestas."""
    n = rng.int_between(*spec.get("rooms", [7, 9]))
    cells = [(0, 0)]
    edges = set()
    tries = 0
    while len(cells) < n and tries < 500:
        tries += 1
        a, b = rng.pick(cells)
        da, db = rng.pick([(1, 0), (0, 1), (0, -1), (1, 0), (-1, 0)])
        c = (a + da, b + db)
        if c[0] < 0 or c in cells or abs(c[1]) > int(spec.get("max_side", 3)):
            continue
        cells.append(c)
        edges.add(tuple(sorted([(a, b), c])))
    # ciclos: vizinhas que ainda não se ligam
    for c in cells:
        for d in ((1, 0), (0, 1)):
            o = (c[0] + d[0], c[1] + d[1])
            if o in cells and tuple(sorted([c, o])) not in edges and rng.chance(float(spec.get("loops", 0.2))):
                edges.add(tuple(sorted([c, o])))
    # chefe: a célula mais longe de (0, 0) no grafo (empate: a mais à frente)
    adj = {c: [] for c in cells}
    for p, q in edges:
        adj[p].append(q)
        adj[q].append(p)
    dist = {(0, 0): 0}
    dq = deque([(0, 0)])
    while dq:
        c = dq.popleft()
        for o in adj[c]:
            if o not in dist:
                dist[o] = dist[c] + 1
                dq.append(o)
    boss = max(cells, key=lambda c: (dist[c], c[0], -abs(c[1])))
    return cells, sorted(edges), boss, dist


def build_one(world, spec: dict) -> DungeonOutput:
    out = DungeonOutput()
    cfg = world.cfg
    did = spec["id"]
    rng = Rng(cfg.seed, "dungeon", did)
    ex, ez = (int(v) for v in spec["entrance"])
    facing = spec.get("direction", "west")
    ux, uz = DIRS[facing]
    vx, vz = -uz, ux                         # 90 graus à direita de u
    floor = int(spec["floor"])
    gy = int(math.floor(float(world.ground(*_arr(ex, ez))[0])))
    steps = gy - floor
    if steps < 4:
        out.errors.append(f"dungeon {did}: o piso ({floor}) precisa ficar pelo menos 4 abaixo da boca (chão {gy})")
        return out
    g = _Grid(spec["blocks"], rng)
    cw, ch = (int(v) for v in (spec.get("corridor", {}).get("width", 3), spec.get("corridor", {}).get("height", 4)))
    half = cw // 2

    def W(a, b):
        """Coordenada do mundo de (a ao longo de u, b ao longo de v) a partir da boca."""
        return ex + ux * a + vx * b, ez + uz * a + vz * b

    def span(p, q, w):
        """Caixa alinhada aos eixos que cobre o segmento p-q com largura w (meia largura w // 2)."""
        (px, pz), (qx, qz) = p, q
        hw = w // 2
        return min(px, qx) - hw, min(pz, qz) - hw, max(px, qx) + hw, max(pz, qz) + hw

    # escadaria: degrau i em W(i, 0) com o piso em gy - i; vão de 4 acima de cada degrau
    stair = spec["blocks"].get("stairs")
    asc = OPPOSITE[facing]
    for i in range(steps + 1):
        y = gy - i
        x0, z0, x1, z1 = span(W(i, 0), W(i, 0), cw)
        g.box(x0, z0, x1, z1, y, ch, "floor")
        if stair and 0 < i:
            for b in range(-half, half + 1):
                x, z = W(i, b)
                g.extra[(x, y, z)] = State.of(stair, facing=asc, half="bottom", shape="straight", waterlogged=False)
    # pórtico na boca: pilares e verga
    for b in (-half - 1, half + 1):
        x, z = W(0, b)
        for y in range(gy + 1, gy + ch + 3):
            g.extra[(x, y, z)] = g.pick("pillar") if "pillar" in spec["blocks"] else g.pick("wall")
    for b in range(-half - 1, half + 2):
        x, z = W(0, b)
        g.extra[(x, gy + ch + 2, z)] = g.pick("wall")
    mx, mz = W(0, 0)
    out.reserved.append((min(mx, mx + vx * 4, mx - vx * 4) - 3, min(mz, mz + vz * 4, mz - vz * 4) - 3,
                         max(mx, mx + vx * 4, mx - vx * 4) + 3, max(mz, mz + vz * 4, mz - vz * 4) + 3))
    foot = steps + 3                          # patamar de 3 depois do último degrau

    # salas
    cells, edges, boss_cell, dist = _layout(spec, rng)
    C = int(spec.get("cell", 26))
    rooms = {}
    for c in cells:
        a, b = c
        if c == boss_cell:
            bs = spec.get("boss_room", {})
            w = l = int(bs.get("size", 21))
            h = int(bs.get("height", 9))
        else:
            w = rng.int_between(*spec.get("room_size", [9, 15])) | 1
            l = rng.int_between(*spec.get("room_size", [9, 15])) | 1
            h = rng.int_between(*spec.get("room_height", [5, 7]))
        w, l = min(w, C - 3) | 1, min(l, C - 3) | 1
        cx, cz = W(foot + a * C + C // 2, b * C)
        # w ao longo de v, l ao longo de u
        hx = (l if ux else w) // 2
        hz = (w if ux else l) // 2
        rooms[c] = Room(cell=c, box=(cx - hx, cz - hz, cx + hx, cz + hz), height=h, boss=(c == boss_cell))
        g.box(cx - hx, cz - hz, cx + hx, cz + hz, floor, h)
    # corredores: pé da escada até a sala (0, 0); depois cada aresta, de centro a centro
    segs = [(W(steps, 0), rooms[(0, 0)].center)] + [(rooms[p].center, rooms[q].center) for p, q in edges]
    for p, q in segs:
        x0, z0, x1, z1 = span(p, q, cw)
        g.box(x0, z0, x1, z1, floor, ch)

    # decoração: pilares nas salas grandes, lanterna no teto, teias e barris nos cantos
    light = spec["blocks"].get("light")
    for r in rooms.values():
        x0, z0, x1, z1 = r.box
        top = floor + r.height
        if light:
            cx, cz = r.center
            g.extra[(cx, top, cz)] = State.of(light, hanging=True, waterlogged=False)
            if r.boss:
                for (lx, lz) in ((x0 + 3, z0 + 3), (x1 - 3, z0 + 3), (x0 + 3, z1 - 3), (x1 - 3, z1 - 3)):
                    g.extra[(lx, top, lz)] = State.of(light, hanging=True, waterlogged=False)
        if "pillar" in spec["blocks"] and x1 - x0 >= 10 and z1 - z0 >= 10:
            for (px, pz) in ((x0 + 2, z0 + 2), (x1 - 2, z0 + 2), (x0 + 2, z1 - 2), (x1 - 2, z1 - 2)):
                for y in range(floor + 1, top + 1):
                    g.extra[(px, y, pz)] = g.pick("pillar")
        if r.boss and "dais" in spec["blocks"]:
            cx, cz = r.center
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    g.extra[(cx + dx, floor, cz + dz)] = g.pick("dais")
        decor = spec["blocks"].get("decor")
        if decor:
            for (px, pz) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
                if rng.chance(0.5):
                    name = g.pick("decor").name
                    s = State.of(name, facing="up", open=False) if name == "minecraft:barrel" else State(name)
                    g.extra.setdefault((px, floor + 1, pz), s)
                if "web" in spec["blocks"] and rng.chance(0.4):
                    g.extra.setdefault((px, floor + r.height, pz), g.pick("web"))
    if light:
        for p, q in segs:
            (px, pz), (qx, qz) = p, q
            n = max(abs(qx - px), abs(qz - pz))
            for k in range(6, n - 3, 9):
                x = px + (qx - px) * k // max(n, 1)
                z = pz + (qz - pz) * k // max(n, 1)
                if (x, floor + ch, z) in g.air:
                    g.extra.setdefault((x, floor + ch, z), State.of(light, hanging=True, waterlogged=False))

    blocks = g.template_blocks()
    t = Template()
    t.blocks = blocks
    solve(t.blocks)

    # conferência: rocha em cima de salas e corredores (a escada pode sair na superfície, o resto não)
    cover = int(spec.get("min_cover", 4))
    import numpy as np
    pts = []
    for r in rooms.values():
        x0, z0, x1, z1 = r.box
        for x in range(x0 - 1, x1 + 2, 3):
            for z in range(z0 - 1, z1 + 2, 3):
                pts.append((x, z, floor + r.height + 1))
    for p, q in segs[1:]:
        x0, z0, x1, z1 = span(p, q, cw)
        for x in range(x0 - 1, x1 + 2, 3):
            for z in range(z0 - 1, z1 + 2, 3):
                pts.append((x, z, floor + ch + 1))
    P = np.array(pts, dtype=np.int64)
    gr = world.ground(P[:, 0], P[:, 1])
    low = gr - P[:, 2] < cover
    if low.any():
        k = int(np.argmax(low))
        out.errors.append(f"dungeon {did}: pouca rocha em cima em ({P[k, 0]}, {P[k, 1]}): teto em {P[k, 2]}, "
                          f"chão em {gr[k]:.0f} (mínimo {cover})")
    end = W(steps, 0)
    if float(world.ground(*_arr(*end))[0]) < gy:
        out.notes.append(f"dungeon {did}: o terreno desce na direção da escada ({facing}); o corredor sai do chão")

    # ladrilhos -> peças
    xs = [p[0] for p in blocks]
    zs = [p[2] for p in blocks]
    tx0, tz0 = min(xs) // TILE, min(zs) // TILE
    tx1, tz1 = max(xs) // TILE, max(zs) // TILE
    for ti in range(tx0, tx1 + 1):
        for tj in range(tz0, tz1 + 1):
            sub = {p: s for p, s in blocks.items() if p[0] // TILE == ti and p[2] // TILE == tj}
            if not sub:
                continue
            tt = Template()
            tt.blocks = sub
            (bx, by, bz), _ = tt.bounds()
            norm = tt.normalized()
            path = f"dungeon/{did}/{norm.content_hash()}"
            out.templates[path] = norm.to_nbt(cfg.data_version)
            out.pieces.append(Piece(id=f"dungeon/{did}/{ti}_{tj}", template=path, pos=(bx, by, bz), size=norm.size(),
                                    reserve=False))
    out.boxes.append((min(xs), min(zs), max(xs), max(zs)))

    # zonas de spawn e região
    mobs = spec.get("mobs", [])
    name = spec.get("name", did)
    k = 0
    for c in sorted(rooms, key=lambda c: (dist[c], c)):
        r = rooms[c]
        if c == (0, 0) and not r.boss:
            continue
        x0, z0, x1, z1 = r.box
        if r.boss:
            boss = spec["boss"]
            z = {"name": f"{name}: chefe", "mobs": [{"mob": boss["mob"], "weight": 1}], "max_mobs": 1,
                 "respawn_seconds": int(boss.get("respawn_seconds", 900)), "respawn_mode": "individual"}
        elif mobs:
            z = {"name": f"{name}: sala {k + 1}", "mobs": mobs, "max_mobs": int(spec.get("room_mobs", 2)),
                 "respawn_seconds": int(spec.get("respawn_seconds", 120)), "respawn_mode": "individual"}
        else:
            continue
        z.update({"dimension": "minecraft:overworld", "from": [x0, floor + 1, z0], "to": [x1, floor + r.height, z1]})
        out.zones[f"wg_{did}_{'chefe' if r.boss else k}"] = z
        k += 0 if r.boss else 1
    if spec.get("region_type"):
        bx0, bz0, bx1, bz1 = out.boxes[-1]
        out.regions[f"wg_{did}"] = {"name": name, "type": spec["region_type"], "dimension": "minecraft:overworld",
                                    "from": [bx0, floor - 2, bz0], "to": [bx1, gy + ch + 4, bz1]}
    out.info = {"id": did, "entrance": (ex, gy, ez), "floor": floor, "rooms": len(rooms), "edges": len(edges),
                "boss": rooms[boss_cell].center, "bbox": out.boxes[-1],
                "room_boxes": [list(r.box) + [r.height, r.boss] for r in rooms.values()],
                "corridors": [list(span(p, q, cw)) for p, q in segs],
                "stair": [list(W(0, 0)), list(W(steps, 0))], "facing": facing}
    out.notes.append(f"dungeon {did}: {len(rooms)} salas, {len(edges)} corredores, escada de {steps} degraus, "
                     f"chefe em {rooms[boss_cell].center}, {len(out.pieces)} peças")
    return out


def _arr(x, z):
    import numpy as np
    return np.array([int(x)], dtype=np.int64), np.array([int(z)], dtype=np.int64)


def build(world, specs) -> DungeonOutput:
    total = DungeonOutput()
    for spec in specs:
        o = build_one(world, spec)
        total.pieces += o.pieces
        total.templates.update(o.templates)
        total.reserved += o.reserved
        total.zones.update(o.zones)
        total.regions.update(o.regions)
        total.boxes += o.boxes
        total.notes += o.notes
        total.errors += o.errors
        if o.info:
            total.info[spec["id"]] = o.info
    return total
