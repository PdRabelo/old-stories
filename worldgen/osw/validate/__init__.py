"""Checagens antes de exportar. Cada falha é uma frase em português dizendo o que e onde."""

from __future__ import annotations

import numpy as np

from ..core.geom import polyline_nearest
from ..pipeline import World


def run(world: World) -> list[str]:
    errors: list[str] = list(world.errors)
    cfg = world.cfg
    it = world.items

    def in_world(x, z):
        return cfg.min_x <= x < cfg.min_x + cfg.size_x and cfg.min_z <= z < cfg.min_z + cfg.size_z

    # rios só descem
    for r in it.rivers:
        levels = [p[1] for p in r.points]
        for i in range(1, len(levels)):
            if levels[i] > levels[i - 1]:
                errors.append(f"rio {r.id}: o nível sobe no ponto {i} ({levels[i - 1]} -> {levels[i]})")

    # lagos: margem precisa estar acima da água, senão vaza
    for l in it.lakes:
        poly = l.polygon
        ring = []
        for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
            n = max(int(np.hypot(bx - ax, bz - az) // 2), 1)
            for k in range(n):
                ring.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
        ring = np.array(ring)
        # 3 blocos para fora do polígono, na direção oposta ao centro
        cx, cz = ring[:, 0].mean(), ring[:, 1].mean()
        vx, vz = ring[:, 0] - cx, ring[:, 1] - cz
        n = np.hypot(vx, vz)
        ox = np.floor(ring[:, 0] + vx / n * 3).astype(np.int64)
        oz = np.floor(ring[:, 1] + vz / n * 3).astype(np.int64)
        shore = world.height(ox, oz, roads=False) - 1.0
        # rios que saem do lago são a exceção (a margem ali é o próprio rio)
        low = shore < l.level
        if low.any():
            for r in it.rivers:
                d, _, _ = polyline_nearest(ox + 0.5, oz + 0.5, r.xz())
                low &= d > r.width / 2 + 7
        if low.any():
            i = int(np.argmax(low))
            errors.append(f"lago {l.id}: margem abaixo da água em ({ox[i]}, {oz[i]}): chão {shore[i]:.1f}, água {l.level}")

    # estradas: inclinação
    for road in it.roads:
        cls_max = world.road_spec.get("classes", {}).get(road.cls, {}).get("max_slope")
        for i in range(len(road.points) - 1):
            (ax, ay, az), (bx, by, bz) = road.points[i], road.points[i + 1]
            run_ = np.hypot(bx - ax, bz - az)
            # folga de 0,0015 bloco: os pontos saem arredondados em 3 casas (x, y e z)
            if cls_max is not None and run_ > 0 and abs(by - ay) > cls_max * run_ + 0.0015:
                errors.append(f"estrada {road.id}: trecho {i} inclinado demais ({abs(by - ay) / run_:.2f})")

    # estradas: pontas, junções e ligações (W4)
    errors += _roads(world)

    # câmaras, túneis, cavernas e minérios (W5)
    errors += _caves(world)

    # peças dentro do mundo e dentro do lote
    for p in it.pieces:
        if not (in_world(p.pos[0], p.pos[2]) and in_world(p.pos[0] + p.size[0] - 1, p.pos[2] + p.size[2] - 1)):
            errors.append(f"peça {p.id}: fora do mundo")
        if p.pos[1] < cfg.min_y or p.pos[1] + p.size[1] > cfg.min_y + cfg.height:
            errors.append(f"peça {p.id}: fora da altura do mundo")
    pads = {pd.id: pd for pd in it.pads}
    for p in it.pieces:
        if p.id not in pads:
            continue
        x0, z0, x1, z1 = pads[p.id].box
        if p.pos[0] < x0 or p.pos[2] < z0 or p.pos[0] + p.size[0] - 1 > x1 or p.pos[2] + p.size[2] - 1 > z1:
            errors.append(f"peça {p.id}: não cabe no lote {pads[p.id].box}")

    # blocos dos estilos e das estradas estão no kit
    if world.kit is not None and world.kit.entries:
        from ..build.kit import used_blocks
        for sid, style in world.styles.items():
            for b in sorted(used_blocks(style)):
                if b not in world.kit:
                    errors.append(f"estilo {sid}: bloco {b} não está no kit (design/kit/blocks.json)")
        from ..flora import used_blocks as flora_blocks
        for b in sorted(flora_blocks(world.flora)):
            if b not in world.kit:
                errors.append(f"flora: bloco {b} não está no kit (design/kit/blocks.json)")
        from ..dungeon import used_blocks as dungeon_blocks
        for b in sorted(dungeon_blocks(world.dungeon_specs)):
            if b not in world.kit:
                errors.append(f"dungeon: bloco {b} não está no kit (design/kit/blocks.json)")
        for name, st in world.road_spec.get("styles", {}).items():
            for b in sorted(used_blocks({"roles": st})):
                if b not in world.kit:
                    errors.append(f"estilo de estrada {name}: bloco {b} não está no kit")

    # IDs únicos
    for kind, ids in (("peça", [p.id for p in it.pieces]), ("estrada", [r.id for r in it.roads]),
                      ("rio", [r.id for r in it.rivers]), ("lago", [l.id for l in it.lakes])):
        dup = {i for i in ids if ids.count(i) > 1}
        for d in sorted(dup):
            errors.append(f"{kind} {d}: id repetido")
    return errors


# ------------------------------------------------------------------------------------- estradas (W4)

DEAD_END = 2.0        # ponta de estrada a mais de 2 blocos de um portão e de outra pista = ponta solta
RIDE_ON = 48.0        # duas pistas em cima uma da outra por mais que isso = estrada repavimentada


def _samples(road, step=4.0):
    """Pontos ao longo do eixo da estrada, um a cada `step` blocos."""
    xs, zs = [], []
    pts = road.points
    for (ax, _, az), (bx, _, bz) in zip(pts[:-1], pts[1:]):
        n = max(int(np.ceil(np.hypot(bx - ax, bz - az) / step)), 1)
        for k in range(n):
            t = k / n
            xs.append(ax + (bx - ax) * t)
            zs.append(az + (bz - az) * t)
    xs.append(pts[-1][0])
    zs.append(pts[-1][2])
    return np.array(xs), np.array(zs)


def _edge_gap(xs, zs, road, other):
    """Folga entre as duas pistas em cada amostra (negativo = em cima uma da outra)."""
    d, _, _ = polyline_nearest(xs, zs, [(p[0], p[2]) for p in other.points])
    return d - (road.width + other.width) / 2


def _roads(world) -> list[str]:
    """Pontas soltas, estrada repavimentando outra e lugares que a rede não liga."""
    errors = []
    it = world.items
    links = world.extra.get("road_links", [])
    linked = {r for l in links for r in l["roads"]}
    gates = [(g["x"], g["z"], pid) for pid, info in world.places.items() for g in (info.get("gates") or [])]
    samples = {r.id: _samples(r) for r in it.roads}

    # quem encosta em quem (pista na pista) e quem encosta em qual portão
    join = {r.id: set() for r in it.roads}
    at_place = {r.id: set() for r in it.roads}
    for r in it.roads:
        xs, zs = samples[r.id]
        for pid, info in world.places.items():
            if any(abs(x - gx) <= DEAD_END and abs(z - gz) <= DEAD_END
                   for gx, gz, p in gates if p == pid for x, z in ((xs[0], zs[0]), (xs[-1], zs[-1]))):
                at_place[r.id].add(pid)
        for o in it.roads:
            if o.id == r.id:
                continue
            gap = _edge_gap(xs, zs, r, o)
            if (gap < 1.0).any():
                join[r.id].add(o.id)
            over = float((gap < 0).sum()) * 4.0
            if over > RIDE_ON and r.id in linked and r.id < o.id:
                i = int(np.argmin(gap))
                errors.append(f"estrada {r.id}: anda em cima de {o.id} por ~{over:.0f} blocos "
                              f"(perto de {xs[i]:.0f}, {zs[i]:.0f})")

    # pontas soltas: cada ponta de estrada de ligação encosta num portão ou em outra pista
    for r in it.roads:
        if r.id not in linked:
            continue
        xs, zs = samples[r.id]
        for x, z, which in ((xs[0], zs[0], "início"), (xs[-1], zs[-1], "fim")):
            if any(np.hypot(x - gx, z - gz) <= DEAD_END for gx, gz, _ in gates):
                continue
            ok = False
            for o in it.roads:
                if o.id == r.id:
                    continue
                d, _, _ = polyline_nearest(np.array([x]), np.array([z]), [(p[0], p[2]) for p in o.points])
                if float(d[0]) - (r.width + o.width) / 2 <= 1.0:
                    ok = True
                    break
            if not ok:
                errors.append(f"estrada {r.id}: {which} em ({x:.0f}, {z:.0f}) não chega a portão nem a "
                              f"outra estrada (ponta solta)")

    # os lugares ligados estão todos na mesma rede
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for r in it.roads:
        find(f"r:{r.id}")
        for o in join[r.id]:
            union(f"r:{r.id}", f"r:{o}")
        for pid in at_place[r.id]:
            union(f"r:{r.id}", f"p:{pid}")
    # as ruas de dentro do lugar são o lugar
    for r in it.roads:
        pid = r.id.split("/")[0]
        if "/" in r.id and pid in world.places:
            union(f"r:{r.id}", f"p:{pid}")
    want = sorted({l["from"] for l in links} | {l["to"] for l in links})
    if want:
        groups = {}
        for pid in want:
            groups.setdefault(find(f"p:{pid}"), []).append(pid)
        if len(groups) > 1:
            parts = " | ".join(", ".join(g) for g in groups.values())
            errors.append(f"a rede de estradas não liga todos os lugares de `links`: {parts}")
    return errors


# ------------------------------------------------------------------------------- cavernas (W5)

CHAMBER_COVER = 12     # rocha mínima entre o teto da câmara e a superfície
TUNNEL_COVER = 3       # rocha mínima em cima do vão do túnel, fora dos 24 blocos de cada boca
PORTAL = 24.0


def _caves(world) -> list[str]:
    from ..core.cavemodel import chamber_ceiling
    errors = []
    cfg = world.cfg
    it = world.items
    rough = world.cave.rough if world.cave is not None else None

    for b in world.biomes.list:
        if b.spec.get("ores"):
            errors.append(f"bioma {b.id}: `ores` não vale mais no bioma; os minérios ficam em design/ores.yaml")

    # câmara: dentro do mundo, acima do fundo, com rocha em cima
    for c in it.chambers:
        x0, z0, x1, z1 = c.bbox()
        if x0 < cfg.min_x or z0 < cfg.min_z or x1 > cfg.max_x or z1 > cfg.max_z:
            errors.append(f"câmara {c.id}: sai do mundo")
            continue
        if c.floor < cfg.min_y + 8:
            errors.append(f"câmara {c.id}: piso {c.floor} perto demais do fundo do mundo")
        X, Z = np.meshgrid(np.arange(int(x0), int(x1) + 1, 4), np.arange(int(z0), int(z1) + 1, 4))
        X, Z = X.ravel(), Z.ravel()
        top = chamber_ceiling(c, rough, X, Z)
        inside = np.isfinite(top)
        if not inside.any():
            continue
        surf = world.height(X[inside], Z[inside]) - 1.0
        cover = surf - top[inside]
        k = int(np.argmin(cover))
        if cover[k] < CHAMBER_COVER:
            errors.append(f"câmara {c.id}: só {cover[k]:.0f} blocos de rocha em cima em "
                          f"({X[inside][k]}, {Z[inside][k]}) (mínimo {CHAMBER_COVER}); abaixe o piso ou mude o lugar")
        if c.center[1] + c.radius[1] > cfg.min_y + cfg.height - 8:
            errors.append(f"câmara {c.id}: teto acima da altura do mundo")

    # túnel: rocha em cima fora das bocas, boca acima do mar
    for t in it.tunnels:
        pts = t.points
        seg_len = [float(np.hypot(b[0] - a[0], b[2] - a[2])) for a, b in zip(pts[:-1], pts[1:])]
        total = sum(seg_len)
        xs, zs, ys, along = [], [], [], []
        acc = 0.0
        for (a, b), L in zip(zip(pts[:-1], pts[1:]), seg_len):
            n = max(int(L // 4), 1)
            for k in range(n):
                u = k / n
                xs.append(a[0] + (b[0] - a[0]) * u)
                zs.append(a[2] + (b[2] - a[2]) * u)
                ys.append(a[1] + (b[1] - a[1]) * u)
                along.append(acc + u * L)
            acc += L
        xs, zs, ys, along = (np.array(v) for v in (xs, zs, ys, along))
        surf = world.height(np.floor(xs).astype(np.int64), np.floor(zs).astype(np.int64)) - 1.0
        roof = np.floor(ys + 0.5) + t.height
        inner = (along > PORTAL) & (along < total - PORTAL)
        # dentro de câmara o teto é o da câmara (não precisa de rocha em cima do túnel)
        for c in it.chambers:
            ex = (xs - c.center[0]) / c.radius[0]
            ez = (zs - c.center[2]) / c.radius[2]
            inner &= ex * ex + ez * ez >= 1.0
        if inner.any():
            cover = (surf - roof)[inner]
            k = int(np.argmin(cover))
            if cover[k] < TUNNEL_COVER:
                errors.append(f"túnel {t.id}: só {cover[k]:.0f} blocos de rocha em cima em "
                              f"({xs[inner][k]:.0f}, {zs[inner][k]:.0f}) (mínimo {TUNNEL_COVER})")
        for (x, y, z) in (pts[0], pts[-1]):
            if y < cfg.sea_level and not any(((x - c.center[0]) / c.radius[0]) ** 2
                                             + ((z - c.center[2]) / c.radius[2]) ** 2 < 1 for c in it.chambers):
                errors.append(f"túnel {t.id}: boca em ({x:.0f}, {z:.0f}) abaixo do nível do mar (a água entra)")

    # lugar em câmara: dentro do piso plano, com portão
    for pid, info in world.places.items():
        if not info.get("underground"):
            continue
        if not info.get("gates"):
            errors.append(f"lugar {pid}: em câmara e sem portão (nenhuma rua principal chega na borda)")
        if info.get("buildings", 0) == 0:
            errors.append(f"lugar {pid}: nenhuma construção coube embaixo do teto da câmara")

    errors += _w7(world)
    return errors


ABYSS_CLEAR = 24     # blocos entre o abismo e qualquer lago, rio, lote ou estrada


def _w7(world: World) -> list[str]:
    """Abismos, ilhas voadoras e terras (W7)."""
    from ..core.heightmodel import abyss_inside, _abyss_segs
    from ..terrain.shapes import dist_to_segments
    errors = []
    cfg = world.cfg
    it = world.items
    for a in getattr(it, "abysses", []):
        segs = _abyss_segs(a)

        def near(xs, zs, m=ABYSS_CLEAR):
            xs = np.asarray(xs, dtype=np.float64)
            zs = np.asarray(zs, dtype=np.float64)
            return abyss_inside(a, xs, zs) | (dist_to_segments(xs, zs, segs, m + 1) < m)
        for l in it.lakes:
            if near([p[0] for p in l.polygon], [p[1] for p in l.polygon]).any():
                errors.append(f"abismo {a.id}: o lago {l.id} encosta nele (a água cairia no vazio)")
        for r in it.rivers:
            hit = near([p[0] for p in r.points], [p[2] for p in r.points], r.width / 2 + 6)
            if hit.any():
                k = int(np.argmax(hit))
                errors.append(f"abismo {a.id}: o rio {r.id} chega nele em ({r.points[k][0]:.0f}, {r.points[k][2]:.0f})")
        for r in it.roads:
            if near([p[0] for p in r.points], [p[2] for p in r.points]).any():
                errors.append(f"abismo {a.id}: a estrada {r.id} passa nele")
        for p in it.pads:
            x0, z0, x1, z1 = p.box
            if near([x0, x1, x0, x1], [z0, z0, z1, z1]).any():
                errors.append(f"abismo {a.id}: o lote {p.id} encosta nele")
        # borda: logo fora do polígono o chão precisa ficar acima do mar (senão o mar entra e cai para sempre)
        P = np.array(a.polygon[::3], dtype=np.float64)
        c = P.mean(axis=0)
        v = P - c
        v /= np.maximum(np.hypot(v[:, 0], v[:, 1]), 1e-9)[:, None]
        out = np.floor(P + v * (a.edge + 4)).astype(np.int64)
        g = world.ground(out[:, 0], out[:, 1])
        ok = ~abyss_inside(a, out[:, 0] + 0.5, out[:, 1] + 0.5)
        low = ok & (g < cfg.sea_level)
        if low.any():
            k = int(np.argmax(low))
            errors.append(f"abismo {a.id}: borda abaixo do mar em ({out[k, 0]}, {out[k, 1]}): chão {g[k]:.0f}")
    top = cfg.min_y + cfg.height
    for i in getattr(it, "islands", []):
        if i.top + i.dome + i.rough + 1 >= top:
            errors.append(f"ilha {i.id}: o topo ({i.top + i.dome + i.rough:.0f}) passa do teto do mundo ({top - 1})")
    regs = getattr(world, "regions", None)
    if regs is not None and regs.list:
        for pid, info in world.places.items():
            if "x" not in info or "z" not in info:
                continue
            r = regs.at(float(info["x"]), float(info["z"]))
            if r is not None and r.styles and info.get("style") not in r.styles:
                world.notes.append(f"lugar {pid}: estilo {info.get('style')} não é da cultura {r.culture} ({r.name})")
    return errors
