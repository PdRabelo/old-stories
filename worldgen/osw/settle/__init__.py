"""Assentamentos (design/places/*.yaml).

Layouts:
  lots    lotes desenhados à mão (W0): {id, archetype, box, facing}
  street  uma rua reta com lotes dos dois lados (rua de teste, vilarejo de beira de estrada)
  grid    vila ou cidade: contorno orgânico, muralha opcional com portões, ruas em grade, praça,
          lotes de frente para as ruas, cotas por tipo de lugar, porto com píeres se for litorâneo

Lugar em câmara (W5): `chamber: <id>` (design/caves). O chão é o piso da câmara: nada de patch nem de pad
(a superfície lá em cima não muda), ruas como trecho `tunnel` (pavimento sem mexer no terreno), lotes só
onde o teto deixa a construção caber, lanternas penduradas no teto. Ver layout_grid e _cave_lamps.

Etapas (todas determinísticas, seed = mundo + id do lugar):
  1. sítio: altura do lugar e patch que aplaina o terreno dentro do contorno
  2. contorno e muralha, portões onde as ruas principais saem
  3. ruas (estradas da classe "rua"), praça
  4. lotes com frente para a rua
  5. programa: arquétipos públicos perto da praça, casas no resto
  6. construções (gerador do W2) giradas para a rua
  7. NPCs pelas âncoras de cada arquétipo
  8. dados do mod: região wg_<id> e zonas de spawn wg_<id>_<n>
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from ..build.generator import ROTATION_FOR_FACING, build_building, rotate_result
from ..build.structures import pier_template, wall_template, well_template
from ..core.geom import smoothstep
from ..core.items import Npc, Pad, Patch, Piece, Road
from ..core.noise import fbm
from ..core.seeds import Rng
from ..core.seeds import seed as mkseed

REGION_MARGIN = 6
YAW = {"north": 180.0, "east": 270.0, "south": 0.0, "west": 90.0}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}
PATCH_FADE = 28

KIND_QUOTA = {
    "hamlet": {"house": 5},
    "village": {"house": 14, "smithy": 1, "tavern": 1},
    "town": {"house": 30, "smithy": 2, "tavern": 2, "guild": 1},
    "city": {"house": 60, "smithy": 3, "tavern": 3, "guild": 1},
}
PUBLIC = ("guild", "tavern", "smithy", "temple", "market")


@dataclass
class Lot:
    id: str
    box: tuple[int, int, int, int]      # inclusivo
    facing: str                          # lado do lote que dá para a rua
    y: int
    archetype: str | None = None
    dist: float = 0.0

    @property
    def frontage(self):
        x0, z0, x1, z1 = self.box
        return (x1 - x0 + 1) if self.facing in ("north", "south") else (z1 - z0 + 1)

    @property
    def depth(self):
        x0, z0, x1, z1 = self.box
        return (z1 - z0 + 1) if self.facing in ("north", "south") else (x1 - x0 + 1)


@dataclass
class PlaceOutput:
    pads: list[Pad] = field(default_factory=list)
    pieces: list[Piece] = field(default_factory=list)
    reserved: list[tuple[int, int, int, int]] = field(default_factory=list)
    templates: dict[str, bytes] = field(default_factory=dict)   # caminho -> .nbt
    regions: dict[str, dict] = field(default_factory=dict)      # wg_<id> -> JSON de região do mod
    zones: dict[str, dict] = field(default_factory=dict)        # wg_<id>_<n> -> JSON de zona de spawn
    roads: list[Road] = field(default_factory=list)
    patches: list[Patch] = field(default_factory=list)
    npcs: list[Npc] = field(default_factory=list)
    info: dict[str, dict] = field(default_factory=dict)         # id -> dados para prévia e estradas
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)              # avisos que não impedem o export


def _load_dir(design: Path, sub: str) -> dict:
    out = {}
    for f in sorted((design / sub).glob("*.yaml")):
        raw = yaml.safe_load(f.read_text(encoding="utf-8"))
        out[raw["id"]] = raw
    return out


class Context:
    def __init__(self, design, cfg, ground, road_spec, rivers, caves=None):
        self.design, self.cfg, self.ground = design, cfg, ground
        self.styles = _load_dir(design, "styles")
        self.archetypes = _load_dir(design, "archetypes")
        self.road_spec = road_spec or {}
        self.rivers = rivers
        self.caves = caves          # osw.caves.CaveSpec (câmaras), ou None
        self.out = PlaceOutput()

    def g1(self, x, z) -> float:
        return float(self.ground(np.array([int(math.floor(x))]), np.array([int(math.floor(z))]))[0])


# ------------------------------------------------------------------------------------------ construções

def place_building(ctx: Context, place: dict, lot: Lot, style: dict, salt="", ceiling=None) -> bool:
    """Gera a construção do arquétipo do lote, gira para a rua e põe peça, pad, NPCs.

    ceiling: y (int) do bloco de ar mais alto sobre o lote, num lugar em câmara. A construção precisa
    caber embaixo com `ceiling_gap` blocos de folga; senão sorteia outra variante (até 4 vezes) e, se
    nenhuma couber, o lote fica vazio (nota). Em câmara não há pad (o piso já é plano) nem reserva."""
    arch = ctx.archetypes[lot.archetype]
    gap = int(place.get("ceiling_gap", 2))
    for attempt in range(4 if ceiling is not None else 1):
        rng = Rng(ctx.cfg.seed, place["id"], lot.id, salt, *(["teto", attempt] if attempt else []))
        try:
            res = build_building(style, arch, rng, lot.frontage, lot.depth)
        except ValueError as e:
            ctx.out.errors.append(f"lugar {place['id']}, {lot.id}: {e}")
            return False
        steps = ROTATION_FOR_FACING[lot.facing]
        tpl, anchors = rotate_result(res, steps)
        sx, sy, sz = tpl.size()
        if ceiling is None or lot.y - res.floor_offset + sy - 1 <= ceiling - gap:
            break
    else:
        ctx.out.notes.append(f"lugar {place['id']}, {lot.id}: nenhuma variante de {lot.archetype} cabe "
                             f"embaixo do teto (y {ceiling}); lote vazio")
        return False
    x0, z0, x1, z1 = lot.box
    # frente (porta) encostada no lado da rua, centralizada no lote
    if lot.facing == "north":
        px, pz = x0 + (x1 - x0 + 1 - sx) // 2, z0
    elif lot.facing == "south":
        px, pz = x0 + (x1 - x0 + 1 - sx) // 2, z1 - sz + 1
    elif lot.facing == "east":
        px, pz = x1 - sx + 1, z0 + (z1 - z0 + 1 - sz) // 2
    else:
        px, pz = x0, z0 + (z1 - z0 + 1 - sz) // 2
    h = tpl.content_hash()
    path = f"{style['id']}/{lot.archetype}/{h}"
    ctx.out.templates[path] = tpl.to_nbt(ctx.cfg.data_version)
    pid = f"{place['id']}/{lot.id}"
    py = lot.y - res.floor_offset
    under = ceiling is not None
    ctx.out.pieces.append(Piece(id=pid, template=path, pos=(px, py, pz), size=(sx, sy, sz), reserve=not under))
    if not under:
        ctx.out.pads.append(Pad(id=pid, box=lot.box, y=lot.y, blend=int(place.get("pad_blend", 4))))
        ctx.out.reserved.append(lot.box)
    for n in arch.get("npcs", []) or []:
        a = anchors.get(n.get("at", "inside")) or anchors.get("inside")
        if a is None:
            continue
        ctx.out.npcs.append(Npc(npc=n["npc"], pos=(px + a[0] + 0.5, py + a[1], pz + a[2] + 0.5),
                                yaw=YAW[lot.facing], piece=pid))
    return True


# ------------------------------------------------------------------------------------------ layouts

def layout_lots(ctx: Context, place: dict, style: dict):
    for lot in place["lots"]:
        x0, z0, x1, z1 = lot["box"]
        y = int(round(ctx.g1((x0 + x1) // 2, (z0 + z1) // 2)))
        place_building(ctx, place, Lot(id=lot["id"], box=(x0, z0, x1, z1), facing=lot["facing"], y=y,
                                       archetype=lot["archetype"]), style)
    boxes = [tuple(l["box"]) for l in place["lots"]]
    return {"x": sum((b[0] + b[2]) / 2 for b in boxes) / len(boxes), "z": sum((b[1] + b[3]) / 2 for b in boxes) / len(boxes),
            "bbox": (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)),
            "gates": []}


def _street_road(ctx, place, rid, a, b, y, width, style_name, kind="ground"):
    spec = ctx.road_spec
    st = spec.get("styles", {}).get(style_name)
    if st is None:
        raise ValueError(f"lugar {place['id']}: estilo de rua '{style_name}' não existe em roads.yaml")
    blocks = {k: st[k] for k in ("surface", "edge", "fill", "deck", "rail") if k in st}
    for k in ("slab", "light", "light_every"):
        if k in st:
            blocks[k] = st[k]
    road = Road(id=f"{place['id']}/{rid}", width=float(width),
                points=[(float(a[0]), float(y), float(a[1])), (float(b[0]), float(y), float(b[1]))],
                kinds=[kind], blocks=blocks, cls="rua")
    ctx.out.roads.append(road)
    return road


def _site_y(ctx, place, cx, cz, r):
    rng_pts = [(cx + r * 0.7 * math.cos(t), cz + r * 0.7 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    gs = [ctx.g1(x, z) for x, z in rng_pts] + [ctx.g1(cx, cz)]
    land = [g for g in gs if g >= ctx.cfg.sea_level]
    y = float(np.median(land)) if land else ctx.cfg.sea_level + 2
    if "y" in place:
        return int(place["y"])
    return int(round(max(y, ctx.cfg.sea_level + 2)))


def _flatten_patch(ctx, place, outline, y, keep_sea=True):
    """Patch que aplaina o terreno dentro do contorno até y (chão), com transição de PATCH_FADE blocos.
    Onde o terreno original é mar, não aplaina (o porto fica na água)."""
    from ..terrain.shapes import signed_dist, _segments
    xs = [p[0] for p in outline]
    zs = [p[1] for p in outline]
    x0, z0 = int(math.floor(min(xs))) - PATCH_FADE - 2, int(math.floor(min(zs))) - PATCH_FADE - 2
    x1, z1 = int(math.ceil(max(xs))) + PATCH_FADE + 2, int(math.ceil(max(zs))) + PATCH_FADE + 2
    X, Z = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(z0, z1) + 0.5)
    sd = signed_dist(X, Z, _segments(outline, closed=True), PATCH_FADE + 4)
    a = smoothstep((sd + PATCH_FADE) / PATCH_FADE)
    if keep_sea:
        g = ctx.ground(np.floor(X).astype(np.int64), np.floor(Z).astype(np.int64))
        a = a * smoothstep((g - (ctx.cfg.sea_level - 3)) / 3.0)
    heights = np.full(X.shape, float(y + 1))
    alpha = np.round(255 * a).astype(np.uint8)
    ctx.out.patches.append(Patch(id=f"place_{place['id']}", x0=x0, z0=z0, heights=heights, alpha=alpha))


def layout_street(ctx: Context, place: dict, style: dict):
    """Rua reta ao longo de x (ou z) com lotes dos dois lados. Lotes em ordem: `buildings`."""
    cx, cz = place["pos"]
    axis = place.get("axis", "x")
    length = int(place.get("length", 120))
    width = int(place.get("street_width", 5))
    depth = int(place.get("lot_depth", 16))
    y = _site_y(ctx, place, cx, cz, length / 2)
    half = length // 2
    a = (cx - half, cz) if axis == "x" else (cx, cz - half)
    b = (cx + half, cz) if axis == "x" else (cx, cz + half)
    _street_road(ctx, place, "rua", a, b, y, width, place.get("street_style", style.get("street_style", "rua")))
    seq = list(place["buildings"])
    hw = width // 2 + 1
    lots = []
    pos = -half + 2
    side = 0
    i = 0
    gap = 2
    while seq and pos < half - 4:
        arch_id = seq[0]
        arch = ctx.archetypes[arch_id]
        fw = arch["footprint"]["width"][1] + 4 + (arch.get("annex", {}) or {}).get("width", [0, 0])[1] if arch.get("annex") else arch["footprint"]["width"][1] + 3
        fw = min(fw, half - 2 - pos)
        d = max(depth, arch["footprint"]["depth"][1] + 6)
        for s in (0, 1):
            if not seq:
                break
            arch_id = seq.pop(0)
            if axis == "x":
                if s == 0:
                    box = (cx + pos, cz + hw, cx + pos + fw - 1, cz + hw + d - 1)
                    facing = "north"
                else:
                    box = (cx + pos, cz - hw - d + 1, cx + pos + fw - 1, cz - hw)
                    facing = "south"
            else:
                if s == 0:
                    box = (cx + hw, cz + pos, cx + hw + d - 1, cz + pos + fw - 1)
                    facing = "west"
                else:
                    box = (cx - hw - d + 1, cz + pos, cx - hw, cz + pos + fw - 1)
                    facing = "east"
            lots.append(Lot(id=f"lote_{i + 1}", box=box, facing=facing, y=y, archetype=arch_id))
            i += 1
        pos += fw + gap
    outline_pad = max(depth, 20) + hw + 4
    outline = [(a[0] - 4, a[1] - outline_pad), (b[0] + 4, b[1] - outline_pad), (b[0] + 4, b[1] + outline_pad),
               (a[0] - 4, a[1] + outline_pad)] if axis == "x" else \
              [(a[0] - outline_pad, a[1] - 4), (a[0] + outline_pad, a[1] - 4), (b[0] + outline_pad, b[1] + 4),
               (b[0] - outline_pad, b[1] + 4)]
    _flatten_patch(ctx, place, outline, y)
    for lot in lots:
        place_building(ctx, place, lot, style)
    xs = [p[0] for p in outline]
    zs = [p[1] for p in outline]
    return {"x": cx, "z": cz, "y": y, "outline": outline, "bbox": (min(xs), min(zs), max(xs), max(zs)),
            "gates": [{"x": a[0], "z": a[1], "dir": "west" if axis == "x" else "north", "y": y},
                      {"x": b[0], "z": b[1], "dir": "east" if axis == "x" else "south", "y": y}]}


COAST_GAP = 6   # blocos entre o contorno e a água


def _outline(ctx, place, cx, cz, r, rng):
    """Contorno orgânico: círculo deformado por ruído. Onde chega no mar, o ponto recua até COAST_GAP
    blocos da costa e fica marcado como litoral (sem muralha). Devolve (pontos, litoral[])."""
    n = 24
    sd = mkseed(ctx.cfg.seed, "outline", place["id"])
    pts, coast = [], []
    for k in range(n):
        t = 2 * math.pi * k / n
        rr = r * (1.0 + 0.12 * float(fbm(np.array([math.cos(t) * 3]), np.array([math.sin(t) * 3]), sd, 2.0, 2)[0]))
        ux, uz = math.cos(t), math.sin(t)
        ss = np.arange(0, int(rr) + COAST_GAP + 1, 2)
        gg = ctx.ground(np.floor(cx + ux * ss).astype(np.int64), np.floor(cz + uz * ss).astype(np.int64))
        wet = np.flatnonzero(gg < ctx.cfg.sea_level + 1)
        hit = int(ss[wet[0]]) if len(wet) else None
        if hit is not None and hit - COAST_GAP < rr:
            rr = max(hit - COAST_GAP, r * 0.25)
            coast.append(True)
        else:
            coast.append(False)
        pts.append((round(cx + rr * ux, 1), round(cz + rr * uz, 1)))
    return pts, coast


def _inside(pts, x, z):
    from ..core.geom import point_in_polygon
    return bool(point_in_polygon(np.array([x]), np.array([z]), pts)[0])


def _sea_dir(ctx, cx, cz, r):
    """Direção cardeal para o mar, se houver mar a menos de 1,8 raio. None se não houver."""
    best = None
    for d, (dx, dz) in {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}.items():
        for f in np.linspace(0.5, 1.8, 14):
            g = ctx.g1(cx + dx * r * f, cz + dz * r * f)
            if g < ctx.cfg.sea_level - 1:
                if best is None or f < best[1]:
                    best = (d, f)
                break
    return best[0] if best else None


def _cave_ceiling(ctx, chamber):
    """Função (x, z) -> y do bloco de ar mais alto da câmara (inteiro; muito negativo fora dela)."""
    from ..core.cavemodel import chamber_ceiling, top_air
    rough = ctx.caves.params.rough if ctx.caves and ctx.caves.params else None

    def f(x, z):
        c = chamber_ceiling(chamber, rough, np.asarray(x, dtype=np.int64), np.asarray(z, dtype=np.int64))
        ok = np.isfinite(c)
        return np.where(ok, top_air(np.where(ok, c, 0.0)), -10 ** 6)
    return f


def _cave_outline(ctx, place, chamber, cx, cz, r):
    """Contorno orgânico como o da superfície, recortado pelo piso plano da câmara (com margem)."""
    from ..core.cavemodel import chamber_floor_radius
    n = 24
    sd = mkseed(ctx.cfg.seed, "outline", place["id"])
    k = chamber_floor_radius(chamber)
    margin = float(place.get("wall_margin", 8))
    rx, rz = chamber.radius[0] * k - margin, chamber.radius[2] * k - margin
    ccx, ccz = chamber.center[0], chamber.center[2]
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        rr = r * (1.0 + 0.12 * float(fbm(np.array([math.cos(t) * 3]), np.array([math.sin(t) * 3]), sd, 2.0, 2)[0]))
        ux, uz = math.cos(t), math.sin(t)
        # distância de (cx, cz) até a borda da elipse do piso nessa direção
        ox, oz = (cx - ccx) / rx, (cz - ccz) / rz
        ax, az = ux / rx, uz / rz
        a = ax * ax + az * az
        b = 2 * (ox * ax + oz * az)
        c = ox * ox + oz * oz - 1.0
        disc = b * b - 4 * a * c
        lim = (-b + math.sqrt(disc)) / (2 * a) if disc > 0 else 0.0
        rr = max(min(rr, lim), r * 0.25)
        pts.append((round(cx + rr * ux, 1), round(cz + rr * uz, 1)))
    return pts, [False] * n


def _cave_lamps(ctx, place, chamber, ceiling, occupied, y):
    """Lanternas penduradas no teto por correntes, numa grade, fora dos lotes."""
    from ..build.template import State, Template
    from ..core.cavemodel import chamber_floor_radius
    spec = place.get("lamps", {}) or {}
    every = int(spec.get("every", 12))
    hang = int(spec.get("hang", 9))          # altura da lanterna acima do piso (no máximo)
    light = spec.get("block", "minecraft:lantern")
    chain = spec.get("chain", "minecraft:chain")
    k = chamber_floor_radius(chamber)
    ccx, ccz = chamber.center[0], chamber.center[2]
    rx, rz = chamber.radius[0] * k, chamber.radius[2] * k
    made = 0
    rng = Rng(ctx.cfg.seed, place["id"], "lamps")
    for gx in range(int(ccx - rx), int(ccx + rx) + 1, every):
        for gz in range(int(ccz - rz), int(ccz + rz) + 1, every):
            x = gx + rng.int_between(-2, 2)
            z = gz + rng.int_between(-2, 2)
            ex, ez = (x + 0.5 - ccx) / rx, (z + 0.5 - ccz) / rz
            if ex * ex + ez * ez > 0.92:
                continue
            if any(o[0] - 1 <= x <= o[2] + 1 and o[1] - 1 <= z <= o[3] + 1 for o in occupied):
                continue
            top = int(ceiling(np.array([x]), np.array([z]))[0])
            if top - y < 6:
                continue
            ly = min(y + hang, top - 1)
            n = top - ly            # correntes de ly+1 até o topo, encostando no teto
            t = Template()
            t.set(0, 0, 0, State.of(light, hanging=True, waterlogged=False))
            for k_ in range(1, n + 1):
                t.set(0, k_, 0, State.of(chain, axis="y", waterlogged=False))
            path = f"{place['style']}/lamp/{t.content_hash()}"
            ctx.out.templates[path] = t.to_nbt(ctx.cfg.data_version)
            ctx.out.pieces.append(Piece(id=f"{place['id']}/lanterna_{made}", template=path, pos=(x, ly, z),
                                        size=t.size(), reserve=False))
            made += 1
    return made


def layout_grid(ctx: Context, place: dict, style: dict):
    chamber = None
    if place.get("chamber"):
        if ctx.caves is None or place["chamber"] not in {c.id for c in ctx.caves.chambers}:
            raise ValueError(f"lugar {place['id']}: câmara {place['chamber']} não existe em design/caves")
        chamber = ctx.caves.chamber(place["chamber"])
        if "pos" not in place:
            place = dict(place, pos=[int(chamber.center[0]), int(chamber.center[2])])
    cx, cz = (int(v) for v in place["pos"])
    R = float(place.get("size", 120))
    rng = Rng(ctx.cfg.seed, place["id"], "layout")
    kind = place.get("kind", "village")
    if chamber is not None:
        y = chamber.floor
        outline, coastal = _cave_outline(ctx, place, chamber, cx, cz, R)
        ceiling = _cave_ceiling(ctx, chamber)
        clearance = int(place.get("min_headroom", 10))
        street_kind = "tunnel"
    else:
        y = _site_y(ctx, place, cx, cz, R)
        outline, coastal = _outline(ctx, place, cx, cz, R, rng)
        ceiling = None
        clearance = 0
        street_kind = "ground"
    harbor_dir = _sea_dir(ctx, cx, cz, R) if "harbor" in place.get("features", []) and chamber is None else None
    street_style = place.get("street_style", style.get("street_style", "rua"))
    main_w = int(place.get("main_width", 5))
    side_w = int(place.get("side_width", 3))
    block = place.get("block", [34, 46])
    lot_depth = place.get("lot_depth", [11, 15])
    plaza = int(place.get("plaza", 22 if kind in ("town", "city") else 14))

    # ruas: eixos principais pela praça, secundárias em grade com quarteirões de tamanho sorteado
    def cuts(center, lo, hi):
        out = [center]
        p = center
        while True:
            p += rng.int_between(block[0], block[1])
            if p > hi - 12:
                break
            out.append(p)
        p = center
        while True:
            p -= rng.int_between(block[0], block[1])
            if p < lo + 12:
                break
            out.append(p)
        return sorted(out)

    xs_cut = cuts(cx, cx - R, cx + R)
    zs_cut = cuts(cz, cz - R, cz + R)

    def extent_along(fixed, axis):
        """Pedaço da linha (x = fixed ou z = fixed) que fica dentro do contorno."""
        lo = hi = None
        rr = int(R * 1.3)
        for s in range(-rr, rr + 1, 2):
            px, pz = (fixed, (cz + s)) if axis == "x" else ((cx + s), fixed)
            if _inside(outline, px, pz):
                lo = s if lo is None else lo
                hi = s
        return lo, hi

    streets = []   # (axis, fixed, lo, hi, width)
    for xv in xs_cut:
        lo, hi = extent_along(xv, "x")
        if lo is not None and hi - lo > 20:
            streets.append(("x", xv, cz + lo, cz + hi, main_w if xv == cx else side_w))
    for zv in zs_cut:
        lo, hi = extent_along(zv, "z")
        if lo is not None and hi - lo > 20:
            streets.append(("z", zv, cx + lo, cx + hi, main_w if zv == cz else side_w))
    k = 0
    for axis, fixed, lo, hi, w in streets:
        a = (fixed, lo) if axis == "x" else (lo, fixed)
        b = (fixed, hi) if axis == "x" else (hi, fixed)
        _street_road(ctx, place, f"rua_{k}", a, b, y, w, street_style, kind=street_kind)
        k += 1

    # portões nas pontas das ruas principais
    gates = []
    for axis, fixed, lo, hi, w in streets:
        if fixed not in (cx, cz) or w != main_w:
            continue
        for end, d in ((lo, "north" if axis == "x" else "west"), (hi, "south" if axis == "x" else "east")):
            if d == harbor_dir:
                continue
            gx, gz = (fixed, end) if axis == "x" else (end, fixed)
            gates.append({"x": gx, "z": gz, "dir": d, "y": y})

    # lotes: dos dois lados de cada rua, entre as transversais, sem invadir a praça
    occupied = []
    rejects = {"ocupado": 0, "fora": 0, "praca": 0, "rua": 0, "mar": 0}

    def free(box):
        x0, z0, x1, z1 = box
        for o in occupied:
            if not (x1 < o[0] or x0 > o[2] or z1 < o[1] or z0 > o[3]):
                rejects["ocupado"] += 1
                return False
        corners = [(x0, z0), (x1, z0), (x0, z1), (x1, z1)]
        if not all(_inside(outline, x, z) for x, z in corners):
            rejects["fora"] += 1
            return False
        if abs((x0 + x1) / 2 - cx) < plaza / 2 + 6 and abs((z0 + z1) / 2 - cz) < plaza / 2 + 6:
            rejects["praca"] += 1
            return False
        for s_axis, s_fixed, s_lo, s_hi, s_w in streets:
            hw = s_w // 2 + 1
            if s_axis == "x" and x0 - hw < s_fixed < x1 + hw and z1 >= s_lo and z0 <= s_hi:
                rejects["rua"] += 1
                return False
            if s_axis == "z" and z0 - hw < s_fixed < z1 + hw and x1 >= s_lo and x0 <= s_hi:
                rejects["rua"] += 1
                return False
        if harbor_dir:
            g = [ctx.g1(x, z) for x, z in corners]
            if min(g) < ctx.cfg.sea_level:
                rejects["mar"] += 1
                return False
        if ceiling is not None:
            xs_ = np.array([x0, x1, x0, x1, (x0 + x1) // 2])
            zs_ = np.array([z0, z0, z1, z1, (z0 + z1) // 2])
            if int(ceiling(xs_, zs_).min()) - y < clearance:
                rejects["teto"] = rejects.get("teto", 0) + 1
                return False
        return True

    lots = []
    li = 0
    for axis, fixed, lo, hi, w in streets:
        hw = w // 2 + 1
        for side in (-1, 1):
            pos = lo + 4
            while pos < hi - 6:
                fw = rng.int_between(9, 14)
                d = rng.int_between(lot_depth[0], lot_depth[1])
                if axis == "x":
                    if side < 0:
                        box, facing = (fixed - hw - d + 1, pos, fixed - hw, pos + fw - 1), "east"
                    else:
                        box, facing = (fixed + hw, pos, fixed + hw + d - 1, pos + fw - 1), "west"
                else:
                    if side < 0:
                        box, facing = (pos, fixed - hw - d + 1, pos + fw - 1, fixed - hw), "south"
                    else:
                        box, facing = (pos, fixed + hw, pos + fw - 1, fixed + hw + d - 1), "north"
                if free(box):
                    occupied.append(box)
                    lots.append(Lot(id=f"lote_{li + 1}", box=box, facing=facing, y=y,
                                    dist=math.hypot((box[0] + box[2]) / 2 - cx, (box[1] + box[3]) / 2 - cz)))
                    li += 1
                    pos += fw + 1
                else:
                    pos += 3

    # programa: públicos perto da praça (lotes maiores), casas no resto
    quota = dict(KIND_QUOTA.get(kind, {"house": 10}))
    quota.update(place.get("quota", {}))
    for m in place.get("must_have", []):
        quota[m] = max(quota.get(m, 0), 1)
    order = sorted(lots, key=lambda l: l.dist)
    for arch_id in [a for a in PUBLIC if quota.get(a)] + [a for a in quota if a not in PUBLIC and a != "house"]:
        arch = ctx.archetypes.get(arch_id)
        if arch is None:
            ctx.out.errors.append(f"lugar {place['id']}: arquétipo {arch_id} não existe")
            continue
        need_w = arch["footprint"]["width"][0] + 3
        need_d = arch["footprint"]["depth"][0] + 3
        n = quota[arch_id]
        for lot in order:
            if n <= 0:
                break
            if lot.archetype is None and lot.frontage >= need_w and lot.depth >= need_d:
                lot.archetype = arch_id
                n -= 1
        if n > 0:
            # junta dois lotes vizinhos? por ora, avisa
            ctx.out.errors.append(f"lugar {place['id']}: faltou lote grande para {n} {arch_id}")
    # casas: no mínimo a cota; depois enchem `density` dos lotes que sobraram (o resto vira quintal)
    houses = quota.get("house", 0)
    density = float(place.get("density", 0.85))
    rng_fill = Rng(ctx.cfg.seed, place["id"], "fill")
    for lot in order:
        if lot.archetype is None and lot.frontage >= 8 and lot.depth >= 9:
            if houses > 0 or rng_fill.chance(density):
                lot.archetype = "house"
                houses -= 1

    if chamber is None:
        _flatten_patch(ctx, place, [(x + (x - cx) * 0.06, z + (z - cz) * 0.06) for x, z in outline], y)
    for lot in lots:
        if lot.archetype:
            top = None
            if ceiling is not None:
                x0, z0, x1, z1 = lot.box
                gxs, gzs = np.meshgrid(np.arange(x0, x1 + 1, 2), np.arange(z0, z1 + 1, 2))
                top = int(ceiling(gxs.ravel(), gzs.ravel()).min())
            if not place_building(ctx, place, lot, style, ceiling=top):
                lot.archetype = None
    built = [l for l in lots if l.archetype]

    # praça com poço
    wt = well_template(style)
    path = f"{style['id']}/well/{wt.content_hash()}"
    ctx.out.templates[path] = wt.to_nbt(ctx.cfg.data_version)
    wx, _, wz = wt.size()
    ctx.out.pieces.append(Piece(id=f"{place['id']}/poco", template=path,
                                pos=(cx - wx // 2, y - 2, cz - wz // 2), size=wt.size(), reserve=chamber is None))
    if chamber is None:
        ctx.out.reserved.append((cx - plaza // 2, cz - plaza // 2, cx + plaza // 2, cz + plaza // 2))

    # muralha
    if place.get("walls"):
        _walls(ctx, place, style, outline, coastal, y, gates)

    # porto
    piers = []
    if harbor_dir:
        piers = _harbor(ctx, place, style, outline, cx, cz, y, harbor_dir, R)

    xs = [p[0] for p in outline]
    zs = [p[1] for p in outline]
    info = {"x": cx, "z": cz, "y": y, "outline": outline, "coastal": coastal, "walls": place.get("walls"),
            "bbox": (min(xs), min(zs), max(xs), max(zs)),
            "gates": gates, "harbor": harbor_dir, "piers": piers, "buildings": len(built), "rejects": rejects,
            "lots": [{"id": l.id, "box": list(l.box), "archetype": l.archetype, "facing": l.facing} for l in lots]}
    if chamber is not None:
        info["lamps"] = _cave_lamps(ctx, place, chamber, ceiling, [l.box for l in lots if l.archetype], y)
        top = int(chamber.center[1] + chamber.radius[1] + abs(chamber.rough) + 1)
        info.update({"underground": True, "chamber": chamber.id, "y_range": (y - 6, top + 2)})
    return info


def _walls(ctx, place, style, outline, coastal, y, gates):
    """Muralha em trechos retos (uma peça por trecho), com vão nos portões e torre no início de cada
    trecho. Trecho entre dois pontos de litoral não tem muralha (é o porto)."""
    wall_style = place.get("walls")
    gap = 5
    pts = list(outline) + [outline[0]]
    flags = list(coastal) + [coastal[0]]
    k = 0
    for i, ((ax, az), (bx, bz)) in enumerate(zip(pts[:-1], pts[1:])):
        if flags[i] and flags[i + 1]:
            continue
        cut = []
        for g in gates:
            from ..core.geom import seg_dist
            d, t = seg_dist(np.array([g["x"]]), np.array([g["z"]]), ax, az, bx, bz)
            if d[0] < 8:
                cut.append(float(t[0]))
        segs = [(0.0, 1.0)]
        L = math.hypot(bx - ax, bz - az)
        for t in cut:
            new = []
            for s0, s1 in segs:
                if s0 < t < s1:
                    new.append((s0, max(s0, t - gap / L)))
                    new.append((min(s1, t + gap / L), s1))
                else:
                    new.append((s0, s1))
            segs = new
        for s0, s1 in segs:
            if (s1 - s0) * L < 2:
                continue
            p0 = (ax + (bx - ax) * s0, az + (bz - az) * s0)
            p1 = (ax + (bx - ax) * s1, az + (bz - az) * s1)
            tpl, origin = wall_template(style, wall_style, p0, p1, tower_start=(s0 == 0.0))
            path = f"{style['id']}/wall/{tpl.content_hash()}"
            ctx.out.templates[path] = tpl.to_nbt(ctx.cfg.data_version)
            ctx.out.pieces.append(Piece(id=f"{place['id']}/muralha_{k}", template=path,
                                        pos=(origin[0], y - 2, origin[1]), size=tpl.size()))
            k += 1


def _harbor(ctx, place, style, outline, cx, cz, y, d, R):
    """Rua até o mar e píeres perpendiculares à costa, com postes até o fundo."""
    dx, dz = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[d]
    # costa: primeiro ponto do eixo onde o chão fica abaixo do mar
    ss = np.arange(0, int(R * 2.2), 2)
    gg = ctx.ground(np.floor(cx + dx * ss).astype(np.int64), np.floor(cz + dz * ss).astype(np.int64))
    wet = np.flatnonzero(gg < ctx.cfg.sea_level)
    coast = int(ss[wet[0]]) if len(wet) else None
    if coast is None:
        return []
    n = int(place.get("harbor_piers", 3))
    piers = []
    spacing = int(place.get("pier_spacing", 14))
    length = int(place.get("pier_length", 28))
    for i in range(n):
        off = (i - (n - 1) / 2) * spacing
        if dx == 0:
            ox, oz = int(cx + off), int(cz + dz * (coast - 4))
        else:
            ox, oz = int(cx + dx * (coast - 4)), int(cz + off)
        # fundo do mar sob o píer (para os postes)
        ss = np.arange(length)
        floor = [int(math.floor(v)) for v in ctx.ground(np.floor(ox + dx * ss).astype(np.int64),
                                                        np.floor(oz + dz * ss).astype(np.int64))]
        tpl, origin, size = pier_template(style, d, length, y, floor)
        path = f"{style['id']}/pier/{tpl.content_hash()}"
        ctx.out.templates[path] = tpl.to_nbt(ctx.cfg.data_version)
        pos = (int(ox) + origin[0], min(floor) - 1, int(oz) + origin[1])
        ctx.out.pieces.append(Piece(id=f"{place['id']}/pier_{i + 1}", template=path, pos=pos, size=tpl.size()))
        piers.append({"x": ox, "z": oz, "dir": d, "length": length})
    # rua até a costa
    st = place.get("street_style", style.get("street_style", "rua"))
    _street_road(ctx, place, "rua_porto", (cx + dx * (R * 0.3), cz + dz * (R * 0.3)),
                 (cx + dx * (coast - 2), cz + dz * (coast - 2)), y, int(place.get("main_width", 5)), st)
    return piers


# ------------------------------------------------------------------------------------------ dados do mod

def _mod_data(ctx, place, info):
    cfg = ctx.cfg
    if place.get("region_type"):
        bx0, bz0, bx1, bz1 = info["bbox"]
        # em câmara, a região vai só do piso ao teto (a montanha em cima continua sendo montanha)
        y_lo, y_hi = info.get("y_range", (cfg.min_y, cfg.min_y + cfg.height - 1))
        ctx.out.regions[f"wg_{place['id']}"] = {
            "name": place.get("name", place["id"]),
            "type": place["region_type"],
            "dimension": "minecraft:overworld",
            "from": [int(math.floor(bx0)) - REGION_MARGIN, y_lo, int(math.floor(bz0)) - REGION_MARGIN],
            "to": [int(math.ceil(bx1)) + REGION_MARGIN, y_hi, int(math.ceil(bz1)) + REGION_MARGIN],
        }
    zones = place.get("spawn_zones", [])
    n = 0
    for zi, z in enumerate(zones):
        r0, r1 = z.get("ring", [200, 280])
        count = int(z.get("count", 2))
        size = int(z.get("size", 28))
        rng = Rng(cfg.seed, place["id"], "zone", zi)
        for c in range(count):
            for _attempt in range(12):
                t = rng.random() * 2 * math.pi
                rr = r0 + (r1 - r0) * rng.random()
                zx, zz = info["x"] + rr * math.cos(t), info["z"] + rr * math.sin(t)
                g = float(info["y"]) if info.get("underground") else ctx.g1(zx, zz)
                if info.get("underground") or g > cfg.sea_level + 1:
                    break
            else:
                continue
            gy = int(g)
            ctx.out.zones[f"wg_{place['id']}_{n}"] = {
                "name": f"{place.get('name', place['id'])}: {z.get('name', 'arredores')} {c + 1}",
                "dimension": "minecraft:overworld",
                "from": [int(zx - size / 2), gy - 12, int(zz - size / 2)],
                "to": [int(zx + size / 2), gy + 30, int(zz + size / 2)],
                "max_mobs": int(z.get("max_mobs", 4)),
                "respawn_seconds": int(z.get("respawn_seconds", 45)),
                "respawn_mode": z.get("respawn_mode", "individual"),
                "mobs": z["mobs"],
            }
            n += 1


# ------------------------------------------------------------------------------------------ entrada

def build(design: Path, cfg, ground, road_spec=None, rivers=(), caves=None) -> PlaceOutput:
    """ground(x, z) -> chão sem pads e sem estradas. caves: osw.caves.CaveSpec (câmaras dos lugares)."""
    ctx = Context(design, cfg, ground, road_spec, list(rivers), caves)
    for place in _load_dir(design, "places").values():
        style = ctx.styles[place["style"]]
        layout = place.get("layout", "lots" if "lots" in place else "grid")
        before = len(ctx.out.pieces)
        if layout == "lots":
            info = layout_lots(ctx, place, style)
        elif layout == "street":
            info = layout_street(ctx, place, style)
        elif layout == "grid":
            info = layout_grid(ctx, place, style)
        else:
            raise ValueError(f"lugar {place['id']}: layout desconhecido {layout}")
        info.update({"name": place.get("name", place["id"]), "kind": place.get("kind", layout),
                     "style": place["style"], "pieces": len(ctx.out.pieces) - before,
                     "radius": float(place.get("size", 0))})
        ctx.out.info[place["id"]] = info
        _mod_data(ctx, place, info)
        _check_rivers(ctx, place, info)
    return ctx.out


def _check_rivers(ctx, place, info):
    from ..core.geom import polyline_nearest
    if not info.get("outline") or info.get("underground"):
        return
    xs = np.array([p[0] for p in info["outline"]] + [info["x"]])
    zs = np.array([p[1] for p in info["outline"]] + [info["z"]])
    for r in ctx.rivers:
        d, _, _ = polyline_nearest(np.array([info["x"]]), np.array([info["z"]]), r.xz())
        rad = max(math.hypot(x - info["x"], z - info["z"]) for x, z in zip(xs, zs))
        if d[0] < rad:
            ctx.out.errors.append(f"lugar {place['id']}: o rio {r.id} passa dentro do lugar "
                                  f"(a {d[0]:.0f} blocos do centro); mude a posição")
