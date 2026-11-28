"""Estradas: traçado automático (A*) entre lugares, perfil de altura com inclinação máxima, pontes e túneis.

design/roads.yaml:
  styles   blocos de cada estilo (piso, borda, aterro, tabuleiro, guarda-corpo, laje, luz)
  classes  largura, inclinação máxima, estilo padrão e custo de cada classe (real, caminho, trilha)
  links    [{from: lugar, to: lugar, class}]: traçado pelo A* entre os portões mais próximos
  roads    [{id, class, path: [[x, z], ...], [tunnel: [i, ...]]}]: traçado à mão (segmentos de túnel
           pelo índice do ponto inicial)

A* numa grade de CELL blocos com 16 direções. Custo por passo = distância * custo da classe * custo do
bioma * (1 + penalidade de inclinação). Mar e lagos proibidos; dentro de lugares, proibido fora do portão;
cruzar rio custa como uma ponte; estrada já traçada custa menos (as estradas se juntam).
Depois: suavização, perfil (média móvel, limite de inclinação, rampas de ponte) e pontos a cada 8 blocos.

Junções: o trecho do traçado que anda em cima de uma estrada que já existe é aparado fora (a estrada
antiga é a que vale ali). Sobra um ou mais ramos, cada um encostando na rede nas pontas, com o y da
estrada antiga no ponto de encontro. Ligação inteiramente aparada = os lugares já estavam ligados.

Túneis (W5), com os parâmetros de `tunnel:` em roads.yaml:
  - lugar em câmara: a estrada sai reta do portão da cidade (direção do portão), subindo com
    `slope` x a inclinação da classe, até a boca: o primeiro ponto em que o chão lá fora fica abaixo
    da linha. Escolhe o portão de menor custo (túnel x `cost` + distância até o outro lugar); o A* vai
    do outro lugar até a boca.
  - atalho automático (`tunnel: auto` na ligação): onde o traçado sobe uma corcova de `min_hump`
    blocos, uma linha reta por baixo dela vira túnel se couber na inclinação, tiver `cover` blocos de
    rocha em cima e custar menos que o caminho por cima (comprimento x `cost` contra comprimento +
    `climb` x desnível vencido).
  - cada trecho `tunnel` de estrada vira um item Tunnel (o vão que a densidade abre), `extra_width`
    mais largo que a pista e com `height` de altura livre no eixo.
"""

from __future__ import annotations

import heapq
import math
from pathlib import Path

import numpy as np
import yaml

from ..core.geom import polyline_nearest, point_in_polygon
from ..core.items import River, Road, Tunnel
from ..terrain.shapes import dist_to_segments, inside_polygon, _segments

SAMPLE_STEP = 1.0     # amostra o perfil a cada bloco
SMOOTH_WINDOW = 21    # média móvel do perfil (blocos)
KEEP_EVERY = 8        # um ponto exportado a cada N blocos
BRIDGE_MARGIN = 3.0   # ponte começa N blocos antes da margem do rio
BRIDGE_GAP = 12       # chão mais curto que isso entre duas pontes vira ponte (estrada que costeia o rio)
BRIDGE_CLEARANCE = 3  # piso da ponte fica N blocos acima da água
CELL = 8              # grade do A* (blocos)
JOIN_STUB = 3         # ligação do portão até a pista: menos que isso e o portão já está na estrada
JOIN_BAND = 4.0       # folga além das duas pistas para considerar que as duas estradas são a mesma
JOIN_TOUCH_BAND = 0.5  # pista encostando na pista (o que vale para a ponta no portão)
JOIN_TOUCH = 24       # toque curto em outra estrada (um cruzamento) não divide a estrada em dois
JOIN_MIN = 200        # ramo curto no meio da rede é absorvido (atalho de 100 blocos não vale estrada)
TUNNEL_DEFAULTS = {"height": 6, "side": 3, "extra_width": 2, "cost": 3.0, "slope": 0.6, "min_hump": 24,
                   "cover": 4, "climb": 10.0, "max_length": 900, "min_length": 64, "mouth_stub": 12,
                   "max_mouth": 1400}
MOVES = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1),
         (2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1)]


def load_spec(design: Path) -> dict:
    f = design / "roads.yaml"
    if not f.exists():
        return {"styles": {}, "classes": {}, "roads": [], "links": []}
    return yaml.safe_load(f.read_text(encoding="utf-8")) or {}


# --------------------------------------------------------------------------------------------- perfil

def _densify(path):
    pts = []
    for (ax, az), (bx, bz) in zip(path[:-1], path[1:]):
        n = max(int(np.ceil(np.hypot(bx - ax, bz - az) / SAMPLE_STEP)), 1)
        for k in range(n):
            t = k / n
            pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    pts.append(tuple(path[-1]))
    return np.array(pts, dtype=np.float64)


def _close_bridge_gaps(bridge, water_top, tunnel, gap=BRIDGE_GAP):
    """Trecho de chão com menos de `gap` amostras entre duas pontes vira ponte, com o nível de água mais
    alto das duas: a estrada que passa no limite da margem não pisca ponte/chão/ponte (o que dava degrau
    e ponte abaixo da folga)."""
    on = np.flatnonzero(bridge)
    if len(on) < 2:
        return bridge, water_top
    bridge, water_top = bridge.copy(), water_top.copy()
    for a, b in zip(on[:-1], on[1:]):
        if 1 < b - a <= gap and not tunnel[a + 1:b].any():
            bridge[a + 1:b] = True
            water_top[a + 1:b] = max(water_top[a], water_top[b])
    return bridge, water_top


def _limit_slope(y, dense, max_slope):
    """Limita a inclinação pela distância real entre amostras (com folga numérica)."""
    y = y.copy()
    step = np.hypot(np.diff(dense[:, 0]), np.diff(dense[:, 1])) * max_slope * 0.999
    for i in range(1, len(y)):
        y[i] = min(max(y[i], y[i - 1] - step[i - 1]), y[i - 1] + step[i - 1])
    for i in range(len(y) - 2, -1, -1):
        y[i] = min(max(y[i], y[i + 1] - step[i]), y[i + 1] + step[i])
    return y


def _raise_to(y, floor, dense, max_slope):
    y = np.maximum(y, floor)
    step = np.hypot(np.diff(dense[:, 0]), np.diff(dense[:, 1])) * max_slope * 0.999
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] - step[i - 1])
    for i in range(len(y) - 2, -1, -1):
        y[i] = max(y[i], y[i + 1] - step[i])
    return y


def tunnel_spec(spec) -> dict:
    t = dict(TUNNEL_DEFAULTS)
    t.update(spec.get("tunnel", {}) or {})
    return t


def _blocks(spec, style_name):
    st = spec["styles"][style_name]
    b = {k: st[k] for k in ("surface", "edge", "fill", "deck", "rail") if k in st}
    for k in ("slab", "light", "light_every"):
        if k in st:
            b[k] = st[k]
    t = spec.get("tunnel", {}) or {}
    if t.get("light"):
        b["tunnel_light"] = t["light"]
        b["tunnel_light_every"] = int(t.get("light_every", 16))
    return b


def profile(rid, path, cls_name, spec, rivers, ground, tunnel_pts=(), fixed_ends=(None, None), style=None) -> Road:
    """Polilinha 2D -> estrada com y por ponto e tipo por segmento.

    tunnel_pts: índices de pontos de `path` que começam um trecho de túnel (o y do túnel interpola em
    linha reta entre as bocas, sem seguir o terreno). fixed_ends: y obrigatório no início/fim (portões)."""
    cls = spec["classes"][cls_name]
    width = float(cls["width"])
    max_slope = float(cls["max_slope"])
    dense = _densify(path)
    seg_of = []
    for i, ((ax, az), (bx, bz)) in enumerate(zip(path[:-1], path[1:])):
        n = max(int(np.ceil(np.hypot(bx - ax, bz - az) / SAMPLE_STEP)), 1)
        seg_of += [i] * n
    seg_of.append(len(path) - 2)
    seg_of = np.array(seg_of)
    xs, zs = dense[:, 0], dense[:, 1]
    y = ground(np.floor(xs).astype(np.int64), np.floor(zs).astype(np.int64)).astype(np.float64)

    tunnel = np.isin(seg_of, list(tunnel_pts))
    # pontes: onde a estrada passa sobre um rio (fora de túnel)
    bridge = np.zeros(len(dense), dtype=bool)
    water_top = np.full(len(dense), -np.inf)
    for river in rivers:
        x0, z0, x1, z1 = river.bbox(width + BRIDGE_MARGIN + 2)
        if xs.max() < x0 or xs.min() > x1 or zs.max() < z0 or zs.min() > z1:
            continue
        d, seg, _ = polyline_nearest(xs + 0.5, zs + 0.5, river.xz())
        over = (d < river.width / 2 + BRIDGE_MARGIN + width / 2) & ~tunnel
        levels = np.array([p[1] for p in river.points])[seg]
        bridge |= over
        water_top = np.where(over, np.maximum(water_top, levels), water_top)

    bridge, water_top = _close_bridge_gaps(bridge, water_top, tunnel)
    idx = np.arange(len(y))
    special = bridge | tunnel
    # pontas fixas (portões) também ancoram a interpolação: túnel que termina num portão desce em linha
    # reta até o y dele
    anchor = ~special
    for end, val in ((0, fixed_ends[0]), (len(y) - 1, fixed_ends[1])):
        if val is not None and special[end]:
            y[end] = val
            anchor[end] = True
    if special.any() and anchor.any() and not anchor.all():
        y[~anchor] = np.interp(idx[~anchor], idx[anchor], y[anchor])
    y = np.where(bridge, np.maximum(y, water_top + BRIDGE_CLEARANCE), y)
    if fixed_ends[0] is not None:
        y[0] = fixed_ends[0]
    if fixed_ends[1] is not None:
        y[-1] = fixed_ends[1]

    k = SMOOTH_WINDOW // 2
    padded = np.pad(y, k, mode="edge")
    smooth = np.convolve(padded, np.ones(SMOOTH_WINDOW) / SMOOTH_WINDOW, mode="valid")
    smooth = np.where(special, y, smooth)
    # pontas nos portões ficam exatas, e o resto sobe/desce com a inclinação máxima a partir delas
    for end, val in ((0, fixed_ends[0]), (len(smooth) - 1, fixed_ends[1])):
        if val is not None:
            smooth[end] = val
    smooth = _limit_slope(smooth, dense, max_slope)
    bridge_min = np.where(bridge, water_top + BRIDGE_CLEARANCE, -np.inf)
    smooth = _raise_to(smooth, bridge_min, dense, max_slope)
    for end, val in ((0, fixed_ends[0]), (len(smooth) - 1, fixed_ends[1])):
        if val is not None:
            smooth[end] = val

    kind = np.where(tunnel, 2, np.where(bridge, 1, 0))
    keep = [0]
    for i in range(1, len(dense) - 1):
        if kind[i] != kind[i - 1] and (kind[i - 1] == 1 or kind[i] == 1) and keep[-1] < i - 1:
            keep.append(i - 1)      # a ponte termina na última amostra de ponte (sem afundar na rampa)
        if kind[i] != kind[i - 1] or i - keep[-1] >= KEEP_EVERY:
            keep.append(i)
    keep.append(len(dense) - 1)
    points = [(round(float(xs[i]), 3), round(float(smooth[i]), 3), round(float(zs[i]), 3)) for i in keep]
    names = {0: "ground", 1: "bridge", 2: "tunnel"}
    kinds = [names[int(kind[keep[j]])] for j in range(len(keep) - 1)]
    style = style or cls.get("style", "terra")
    if style not in spec.get("styles", {}):
        raise ValueError(f"estrada {rid}: estilo '{style}' não existe em roads.yaml")
    return Road(id=rid, width=width, points=points, kinds=kinds, blocks=_blocks(spec, style), cls=cls_name)


# --------------------------------------------------------------------------------------------- A*

class CostGrid:
    def __init__(self, world, box, cls, spec, existing):
        cfg = world.cfg
        x0, z0, x1, z1 = box
        self.x0, self.z0 = x0, z0
        nx = int((x1 - x0) // CELL) + 1
        nz = int((z1 - z0) // CELL) + 1
        self.nx, self.nz = nx, nz
        gx = x0 + np.arange(nx) * CELL + CELL // 2
        gz = z0 + np.arange(nz) * CELL + CELL // 2
        X, Z = np.meshgrid(gx, gz)
        self.X, self.Z = X, Z
        g = world.ground(X.astype(np.int64), Z.astype(np.int64), roads=False)
        self.g = g
        blocked = g < cfg.sea_level + 0.5
        for lake in world.items.lakes:
            lx0, lz0, lx1, lz1 = lake.bbox()
            if lx1 < x0 or lx0 > x1 or lz1 < z0 or lz0 > z1:
                continue
            blocked |= inside_polygon(X + 0.5, Z + 0.5, _segments(lake.polygon, closed=True))
        river = np.zeros(X.shape, dtype=bool)
        for r in world.items.rivers:
            bx0, bz0, bx1, bz1 = r.bbox(CELL)
            if bx1 < x0 or bx0 > x1 or bz1 < z0 or bz0 > z1:
                continue
            cap = r.width / 2 + CELL
            river |= dist_to_segments(X + 0.5, Z + 0.5, _segments(r.xz()), cap) < r.width / 2 + CELL * 0.75
        self.river = river
        # lugares: proibido dentro do contorno (os portões são liberados na hora de traçar)
        inside = np.zeros(X.shape, dtype=bool)
        for info in world.places.values():
            if info.get("outline") and not info.get("underground"):
                bb = info["bbox"]
                if bb[2] < x0 or bb[0] > x1 or bb[3] < z0 or bb[1] > z1:
                    continue
                inside |= inside_polygon(X + 0.5, Z + 0.5, _segments(info["outline"], closed=True))
        for b in world.items.reserved:
            inside |= (X >= b[0] - 2) & (X <= b[2] + 2) & (Z >= b[1] - 2) & (Z <= b[3] + 2)
        self.inside = inside
        self.blocked = blocked
        # custo por célula: classe * bioma
        bidx = world.biome(X.astype(np.int64), Z.astype(np.int64))
        mult = np.ones(len(world.biomes.list) + 1)
        for i, b in enumerate(world.biomes.list):
            mult[i] = float(spec.get("biome_cost", {}).get(b.id, b.spec.get("road_cost", 1.0)))
        self.cell_cost = float(cls.get("cost", 1.0)) * mult[np.where(bidx < 0, len(world.biomes.list), bidx)]
        # estradas existentes ficam mais baratas
        self.on_road = np.zeros(X.shape, dtype=bool)
        for r in existing:
            pts = [(p[0], p[2]) for p in r.points]
            xs = [p[0] for p in pts]
            zs = [p[1] for p in pts]
            if max(xs) < x0 or min(xs) > x1 or max(zs) < z0 or min(zs) > z1:
                continue
            self.on_road |= dist_to_segments(X + 0.5, Z + 0.5, _segments(pts), 2 * CELL) < CELL
        self.max_slope = float(cls["max_slope"])

    def cell(self, x, z):
        return (int(np.clip((z - self.z0) // CELL, 0, self.nz - 1)), int(np.clip((x - self.x0) // CELL, 0, self.nx - 1)))

    def world(self, c):
        i, j = c
        return float(self.X[i, j]), float(self.Z[i, j])

    def free_around(self, x, z, r):
        """Libera as células perto de um portão (a estrada sai de dentro do contorno)."""
        d = np.hypot(self.X - x, self.Z - z)
        self.inside &= d > r


def astar(grid: CostGrid, start, goal, bridge_cost=40.0):
    nz, nx = grid.nz, grid.nx
    g, cost = grid.g, grid.cell_cost
    blocked = grid.blocked | grid.inside
    road_mult = np.where(grid.on_road, 0.45, 1.0)
    ms = grid.max_slope
    best = {start: 0.0}
    prev = {}
    gi, gj = goal
    heap = [(0.0, start)]
    minc = float(cost.min()) * 0.45
    closed = set()
    while heap:
        _, cur = heapq.heappop(heap)
        if cur == goal:
            break
        if cur in closed:
            continue
        closed.add(cur)
        ci, cj = cur
        bc = best[cur]
        for dj, di in MOVES:
            ni, nj = ci + di, cj + dj
            if ni < 0 or nj < 0 or ni >= nz or nj >= nx or blocked[ni, nj]:
                continue
            dist = math.hypot(di, dj) * CELL
            slope = abs(g[ni, nj] - g[ci, cj]) / dist
            pen = 1.0 + 6.0 * (slope / ms) ** 2
            if slope > 2.5 * ms:
                pen *= 12.0
            step = dist * 0.5 * (cost[ci, cj] + cost[ni, nj]) * pen * road_mult[ni, nj]
            if grid.river[ni, nj] and not grid.river[ci, cj]:
                step += bridge_cost * CELL
            nb = bc + step
            n = (ni, nj)
            if nb < best.get(n, 1e30):
                best[n] = nb
                prev[n] = cur
                h = math.hypot(ni - gi, nj - gj) * CELL * minc
                heapq.heappush(heap, (nb + h, n))
    if goal not in prev and goal != start:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return path[::-1]


def _chaikin(pts, n=3):
    pts = np.asarray(pts, dtype=np.float64)
    for _ in range(n):
        if len(pts) < 3:
            break
        q = 0.75 * pts[:-1] + 0.25 * pts[1:]
        r = 0.25 * pts[:-1] + 0.75 * pts[1:]
        mid = np.empty((2 * len(q), 2))
        mid[0::2] = q
        mid[1::2] = r
        pts = np.vstack([pts[:1], mid, pts[-1:]])
    return pts


def _simplify(pts, tol=1.5):
    """Douglas-Peucker (menos pontos sem mudar o traçado mais que tol blocos)."""
    pts = np.asarray(pts)
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a
    L = np.hypot(*ab)
    if L == 0:
        d = np.hypot(*(pts - a).T)
    else:
        d = np.abs(ab[0] * (pts[:, 1] - a[1]) - ab[1] * (pts[:, 0] - a[0])) / L
    i = int(np.argmax(d))
    if d[i] > tol:
        return np.vstack([_simplify(pts[:i + 1], tol)[:-1], _simplify(pts[i:], tol)])
    return np.vstack([a, b])


def _gate_toward(info, other):
    gates = info.get("gates") or []
    if not gates:
        return {"x": info["x"], "z": info["z"], "dir": None, "y": info.get("y")}
    return min(gates, key=lambda g: math.hypot(g["x"] - other["x"], g["z"] - other["z"]))


OUT = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0), None: (0, 0)}


def link_path(world, spec, link, existing, gates=None):
    """Traçado 2D de portão a portão. gates = (ga, gb) já escolhidos (a boca de túnel, por exemplo)."""
    a = world.places[link["from"]]
    b = world.places[link["to"]]
    ga, gb = gates if gates else (_gate_toward(a, b), _gate_toward(b, a))
    cls = spec["classes"][link.get("class", "caminho")]
    # saída reta de 12 blocos para fora de cada portão (a estrada continua a rua)
    def out_pt(gt, n=14):
        dx, dz = OUT[gt["dir"]]
        return gt["x"] + dx * n, gt["z"] + dz * n
    sa, sb = out_pt(ga), out_pt(gb)
    m = max(400.0, 0.3 * math.hypot(sa[0] - sb[0], sa[1] - sb[1]))
    cfg = world.cfg
    box = (max(min(sa[0], sb[0]) - m, cfg.min_x + 16), max(min(sa[1], sb[1]) - m, cfg.min_z + 16),
           min(max(sa[0], sb[0]) + m, cfg.max_x - 16), min(max(sa[1], sb[1]) + m, cfg.max_z - 16))
    grid = CostGrid(world, box, cls, spec, existing)
    grid.free_around(sa[0], sa[1], 3 * CELL)
    grid.free_around(sb[0], sb[1], 3 * CELL)
    path = astar(grid, grid.cell(*sa), grid.cell(*sb), float(spec.get("bridge_cost", 40)))
    if path is None:
        return None, f"estrada {link['from']} -> {link['to']}: o A* não achou caminho (mar, lago ou lugar no meio?)"
    pts = [grid.world(c) for c in path]
    pts = [(ga["x"], ga["z"]), sa] + pts[1:-1] + [sb, (gb["x"], gb["z"])]
    pts = _chaikin(pts, 3)
    pts = _simplify(pts, 1.0)
    pts = [(round(float(x), 2), round(float(z), 2)) for x, z in pts]
    return (pts, ga, gb), None


# --------------------------------------------------------------------------------------- junções

def _on_network(dense, existing, width, band):
    """Para cada amostra do traçado: anda em cima de uma estrada que já existe? E com que y?

    Em cima = as duas pistas se sobrepõem (com JOIN_BAND de folga: quase em cima é em cima). O y é o
    da outra estrada no ponto mais próximo, que é o y que o ramo precisa ter na junção."""
    on = np.zeros(len(dense), dtype=bool)
    y_other = np.zeros(len(dense))
    if not existing:
        return on, y_other
    xs, zs = dense[:, 0], dense[:, 1]
    for r in existing:
        x0, z0, x1, z1 = r.bbox(width / 2 + 2)
        if xs.max() < x0 or xs.min() > x1 or zs.max() < z0 or zs.min() > z1:
            continue
        pts = [(p[0], p[2]) for p in r.points]
        d, seg, t = polyline_nearest(xs, zs, pts)
        ys = np.array([p[1] for p in r.points], dtype=np.float64)
        y_here = ys[seg] + (ys[np.minimum(seg + 1, len(ys) - 1)] - ys[seg]) * t
        hit = d < (r.width + width) / 2 + band
        y_other = np.where(hit & ~on, y_here, y_other)   # a primeira estrada que pegar manda
        on |= hit
    return on, y_other


def _runs_of(mask, value):
    """Trechos [i0, i1] (inclusive) em que a máscara vale `value`."""
    runs, i, n = [], 0, len(mask)
    while i < n:
        if mask[i] != value:
            i += 1
            continue
        j = i
        while j + 1 < n and mask[j + 1] == value:
            j += 1
        runs.append((i, j))
        i = j + 1
    return runs


def _off_runs(dense, on):
    """Trechos do traçado que viram estrada.

    Primeiro um toque curto na rede deixa de contar (cruzar outra estrada não divide a estrada em dois)
    e um desvio curto fora da rede é absorvido (não vale uma estrada de 20 blocos ao lado de outra).
    Depois, no meio do caminho só vale um ramo de JOIN_MIN blocos; na ponta, a ligação do portão até a
    rede vale a partir de JOIN_STUB (portão em cima da rede = o lugar já está na estrada)."""
    m = on.copy()
    n = len(m)
    for value, min_len in ((True, JOIN_TOUCH), (False, JOIN_MIN)):
        for i0, i1 in _runs_of(m, value):
            if i0 == 0 or i1 == n - 1:      # as pontas ficam como estão
                continue
            if _run_length(dense, i0, i1) < min_len:
                m[i0:i1 + 1] = not value
    out = []
    for i0, i1 in _runs_of(m, False):
        end = i0 == 0 or i1 == n - 1
        if _run_length(dense, i0, i1) >= (JOIN_STUB if end else JOIN_MIN):
            out.append((i0, i1))
    return out


def _run_length(dense, i0, i1):
    sub = dense[i0:i1 + 1]
    if len(sub) < 2:
        return 0.0
    return float(np.hypot(np.diff(sub[:, 0]), np.diff(sub[:, 1])).sum())


def branches(pts, existing, width, ends):
    """Divide o traçado nos ramos que não andam em cima da rede.

    Devolve [(pontos, (y_inicio, y_fim))]: as pontas de ligação levam o y da estrada antiga, e as
    pontas de portão levam o y do portão (`ends`). Lista vazia = a rede já cobre a ligação inteira."""
    dense = _densify(pts)
    on, y_other = _on_network(dense, existing, width, JOIN_BAND)
    touch, _ = _on_network(dense, existing, width, JOIN_TOUCH_BAND)
    # cada trecho de rede começa onde as pistas encostam de verdade: o pedaço entre o portão (ou o fim
    # do ramo) e a pista é estrada, mesmo que a folga do JOIN_BAND diga que já é a mesma estrada
    m = on.copy()
    for i0, i1 in _runs_of(m, True):
        j = i0
        while j <= i1 and not touch[j]:
            m[j] = False
            j += 1
        j = i1
        while j >= i0 and not touch[j]:
            m[j] = False
            j -= 1
    out = []
    for i0, i1 in _off_runs(dense, m):
        if i1 - i0 < 1:
            continue
        a, b = max(i0 - 1, 0), min(i1 + 1, len(dense) - 1)   # encosta na rede dos dois lados
        y0 = ends[0] if i0 == 0 else float(y_other[a])
        y1 = ends[1] if i1 == len(dense) - 1 else float(y_other[b])
        sub = _simplify(dense[a:b + 1], 1.0)
        out.append(([(round(float(x), 2), round(float(z), 2)) for x, z in sub], (y0, y1)))
    return out


# --------------------------------------------------------------------------------------- túneis

def cave_mouth(world, spec, cave_info, other, cls_name, ground, existing=()):
    """Boca do túnel que sai de um lugar em câmara.

    Para cada portão, anda reto na direção dele. Um ponto serve de boca se: está em terra firme, fora de
    lago, rio e lugar; o chão ali (e 8 blocos adiante) fica abaixo da linha que sobe do portão com
    `slope` x inclinação da classe; e o túnel em linha reta do portão até ele tem `cover` blocos de rocha
    em cima do vão em todo o caminho, menos nos últimos 24 (o emboque). Vence o menor custo:
    comprimento x `cost` + distância até a rede (a estrada mais próxima, ou o outro lugar) + `climb` x
    diferença de altura até ela. Devolve (portão, (x, z) da boca, comprimento) ou None."""
    t = tunnel_spec(spec)
    cls = spec["classes"][cls_name]
    s = float(t["slope"]) * float(cls["max_slope"])
    need = float(t["height"]) + float(t["cover"])
    cfg = world.cfg
    # pontos da rede: estradas existentes (de 16 em 16 blocos) e o portão do outro lugar
    net = [(other["x"], other.get("y") or cfg.sea_level, other["z"])]
    for r in existing:
        for (ax, ay, az), (bx, by, bz), kind in zip(r.points[:-1], r.points[1:], r.kinds):
            if kind != "ground":        # rua de cidade em câmara e túnel não são onde a boca encosta
                continue
            n = max(int(math.hypot(bx - ax, bz - az) // 16), 1)
            for k in range(n):
                u = k / n
                net.append((ax + (bx - ax) * u, ay + (by - ay) * u, az + (bz - az) * u))
    net = np.array(net, dtype=np.float64)
    best = None
    for gate in cave_info.get("gates") or []:
        dx, dz = OUT[gate["dir"]]
        d = np.arange(8.0, float(t["max_mouth"]), 4.0)
        xs, zs = gate["x"] + dx * d, gate["z"] + dz * d
        ok_box = (xs > cfg.min_x + 32) & (xs < cfg.max_x - 32) & (zs > cfg.min_z + 32) & (zs < cfg.max_z - 32)
        g = ground(np.floor(xs).astype(np.int64), np.floor(zs).astype(np.int64)).astype(np.float64)
        line = gate["y"] + s * d
        below = (g <= line) & ok_box & (g >= cfg.sea_level + 1)
        for k in np.flatnonzero(below[:-2]):
            if not below[k + 2]:
                continue
            yE = float(g[k])
            if abs(yE - gate["y"]) > s * d[k]:
                continue
            inner = d[:k + 1] < d[k] - 24.0
            ty = gate["y"] + (yE - gate["y"]) * d[:k + 1] / d[k]
            if inner.any() and float((g[:k + 1] - ty)[inner].min()) < need:
                continue
            if _wet_or_inside(world, xs[k], zs[k]):
                continue
            dn = np.hypot(net[:, 0] - xs[k], net[:, 2] - zs[k])
            j = int(np.argmin(dn))
            cost = (float(d[k]) * float(t["cost"]) + float(dn[j]) + float(t["climb"]) * abs(yE - net[j, 1]))
            if best is None or cost < best[0]:
                best = (cost, gate, (round(float(xs[k]), 2), round(float(zs[k]), 2)), float(d[k]))
    return None if best is None else best[1:]


def _wet_or_inside(world, x, z):
    from ..core.geom import point_in_polygon as pip
    X, Z = np.array([x + 0.5]), np.array([z + 0.5])
    for lake in world.items.lakes:
        if pip(X, Z, lake.polygon)[0]:
            return True
    for r in world.items.rivers:
        d, _, _ = polyline_nearest(X, Z, r.xz())
        if d[0] < r.width / 2 + 8:
            return True
    for info in world.places.values():
        if info.get("outline") and not info.get("underground") and pip(X, Z, info["outline"])[0]:
            return True
    return False


def shortcut_tunnels(pts, ground, cls, spec):
    """Atalho em túnel por baixo das corcovas do traçado (ver o topo do módulo).

    Devolve (pontos, índices dos pontos que começam um trecho de túnel). Sem corcova que compense, o
    traçado volta igual e a lista vem vazia."""
    t = tunnel_spec(spec)
    s = float(t["slope"]) * float(cls["max_slope"])
    dense = _densify(pts)
    n = len(dense)
    if n < 3:
        return pts, []
    step = np.hypot(np.diff(dense[:, 0]), np.diff(dense[:, 1]))
    along = np.concatenate([[0.0], np.cumsum(step)])
    g = ground(np.floor(dense[:, 0]).astype(np.int64), np.floor(dense[:, 1]).astype(np.int64)).astype(np.float64)
    stride = 16
    cand = []
    need = float(t["cover"]) + float(t["height"])
    portal = 24.0
    for i in range(0, n, stride):
        js = np.arange(i + stride, n, stride)
        js = js[(along[js] - along[i] >= t["min_length"]) & (along[js] - along[i] <= t["max_length"] * 1.6)]
        if len(js) == 0:
            continue
        hump = np.maximum.accumulate(g[i:])[js - i] - np.maximum(g[i], g[js])
        keep = hump >= t["min_hump"]
        for j, hp in zip(js[keep], hump[keep]):
            L = math.hypot(dense[j, 0] - dense[i, 0], dense[j, 1] - dense[i, 1])
            if L > t["max_length"] or L < t["min_length"] or abs(g[j] - g[i]) > s * L:
                continue
            m = max(int(L // 4), 2)
            u = np.linspace(0.0, 1.0, m + 1)
            lx = dense[i, 0] + (dense[j, 0] - dense[i, 0]) * u
            lz = dense[i, 1] + (dense[j, 1] - dense[i, 1]) * u
            ly = g[i] + (g[j] - g[i]) * u
            gl = ground(np.floor(lx).astype(np.int64), np.floor(lz).astype(np.int64))
            dist = u * L
            inner = (dist > portal) & (dist < L - portal)
            if not inner.any() or (gl[inner] - ly[inner]).min() < need:
                continue
            # por cima: o comprimento mais `climb` blocos por bloco de subida e descida da corcova
            over = (along[j] - along[i]) + float(t["climb"]) * 2.0 * float(hp)
            under = L * float(t["cost"])
            if under < over:
                cand.append((over - under, i, int(j)))
    if not cand:
        return pts, []
    cand.sort(reverse=True)
    chosen = []
    for gain, i, j in cand:
        if all(j < a or i > b for a, b in chosen):
            chosen.append((i, j))
    chosen.sort()
    out, tun = [], []
    last = 0
    for i, j in chosen:
        seg = [tuple(p) for p in _simplify(dense[last:i + 1], 1.0)]
        out += seg[1:] if out else seg          # dense[last] já entrou (é o fim do túnel anterior)
        tun.append(len(out) - 1)                # dense[i] começa o túnel
        out.append(tuple(dense[j]))
        last = j
    seg = [tuple(p) for p in _simplify(dense[last:], 1.0)]
    out += seg[1:]
    out = [(round(float(x), 2), round(float(z), 2)) for x, z in out]
    return out, tun


def tunnel_items(roads, spec) -> list[Tunnel]:
    """Um Tunnel (vão) por trecho contínuo de túnel de cada estrada; os pontos são os da estrada."""
    t = tunnel_spec(spec)
    out = []
    for r in roads:
        if r.cls == "rua":       # rua de cidade em câmara: o vão já é a câmara
            continue
        k = 0
        i = 0
        while i < len(r.kinds):
            if r.kinds[i] != "tunnel":
                i += 1
                continue
            j = i
            while j + 1 < len(r.kinds) and r.kinds[j + 1] == "tunnel":
                j += 1
            out.append(Tunnel(id=f"{r.id}/tunel_{k}", width=r.width + float(t["extra_width"]),
                              height=int(t["height"]), side=int(t["side"]), points=list(r.points[i:j + 2])))
            k += 1
            i = j + 1
    return out


# --------------------------------------------------------------------------------------- montagem

def build(world, spec: dict, rivers: list[River], ground) -> list[Road]:
    """ground(x, z) -> altura do chão sem estradas (arrays). Também anota world.extra["road_links"]."""
    roads = []
    for r in spec.get("roads", []) or []:
        roads.append(profile(r["id"], [tuple(p) for p in r["path"]], r["class"], spec, rivers, ground,
                             tunnel_pts=r.get("tunnel", [])))
    links = []
    for link in spec.get("links", []) or []:
        if link["from"] not in world.places or link["to"] not in world.places:
            world.errors.append(f"estrada {link['from']} -> {link['to']}: lugar não existe")
            continue
        existing = world.items.roads + roads
        cls_name = link.get("class", "caminho")
        rid = link.get("id", f"{link['from']}__{link['to']}")
        width = float(spec["classes"][cls_name]["width"])
        a_info, b_info = world.places[link["from"]], world.places[link["to"]]
        if a_info.get("underground") and b_info.get("underground"):
            world.errors.append(f"estrada {link['from']} -> {link['to']}: os dois lugares estão em câmara "
                                f"(ligue os dois por um lugar na superfície)")
            continue
        cave = None       # (portão da câmara, boca, comprimento): a ligação termina num túnel
        if a_info.get("underground") or b_info.get("underground"):
            if a_info.get("underground"):        # a câmara fica sempre no fim do traçado
                link = dict(link, **{"from": link["to"], "to": link["from"]})
                a_info, b_info = b_info, a_info
            cave = cave_mouth(world, spec, b_info, a_info, cls_name, ground, existing)
            if cave is None:
                world.errors.append(f"estrada {link['from']} -> {link['to']}: nenhum portão de "
                                    f"{link['to']} acha saída para a superfície (túnel de até "
                                    f"{tunnel_spec(spec)['max_mouth']} blocos)")
                continue
            gate, (ex, ez), _ = cave
            mouth = {"x": ex, "z": ez, "dir": gate["dir"], "y": None}
            res, err = link_path(world, spec, link, existing, gates=(_gate_toward(a_info, mouth), mouth))
        else:
            res, err = link_path(world, spec, link, existing)
        if err:
            world.errors.append(err)
            continue
        pts, ga, gb = res
        # as ruas dos dois lugares da ligação não são "a rede": é justamente o portão que precisa de
        # estrada até ela
        network = [r for r in existing
                   if not r.id.startswith(f"{link['from']}/") and not r.id.startswith(f"{link['to']}/")]
        parts = branches(pts, network, width, (ga.get("y"), gb.get("y")))
        auto = str(link.get("tunnel", "")) == "auto"
        if cave is not None and not any(_ends_at(sub, pts[-1]) for sub, _ in parts):
            # a boca já está na rede: a estrada é só o túnel, começando no y da estrada que passa ali
            _, y_net = _on_network(np.array([pts[-1]], dtype=np.float64), network, width, JOIN_BAND)
            parts.append(([pts[-1], pts[-1]], (float(y_net[0]), None)))
        ids = []
        for k, (sub, ends) in enumerate(parts):
            pid = rid if len(parts) == 1 else f"{rid}_{k + 1}"
            tun = []
            if auto:
                sub, tun = shortcut_tunnels(sub, ground, spec["classes"][cls_name], spec)
            if cave is not None and _ends_at(sub, pts[-1]):
                gate = cave[0]
                if math.hypot(sub[-1][0] - sub[-2][0], sub[-1][1] - sub[-2][1]) < 1e-6:
                    sub = sub[:-1]
                sub = list(sub) + [(float(gate["x"]), float(gate["z"]))]
                tun = tun + [len(sub) - 2]
                ends = (ends[0], gate["y"])
            roads.append(profile(pid, sub, cls_name, spec, rivers, ground, tunnel_pts=tun, fixed_ends=ends,
                                 style=link.get("style")))
            ids.append(pid)
        links.append({"from": link["from"], "to": link["to"], "class": cls_name, "roads": ids,
                      "path": pts, "reused": not ids,
                      "mouth": list(cave[1]) if cave else None, "tunnel_length": cave[2] if cave else 0.0})
        if not ids:
            world.notes.append(f"ligação {link['from']} -> {link['to']}: a rede já ligava os dois "
                               f"(nenhuma estrada nova)")
    world.extra["road_links"] = links
    return roads


def _ends_at(sub, pt):
    return math.hypot(sub[-1][0] - pt[0], sub[-1][1] - pt[1]) < 0.5
