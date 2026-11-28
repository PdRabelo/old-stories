"""Visualizador do mundo: out/viewer/index.html, aberto direto no navegador (sem servidor).

Camadas de imagem (PNG, renderizadas aqui com o mesmo modelo de altura do jogo) e vetores (data.js)
desenhados por cima no canvas, com zoom, arrasto e clique mostrando os IDs do que está ali.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import numpy as np
from PIL import Image

from ..core.heightmodel import slope as slope_of
from ..pipeline import World

HERE = Path(__file__).resolve().parent


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def _grid(world: World, px: int):
    cfg = world.cfg
    step = max(cfg.size_x, cfg.size_z) / px
    nx = int(round(cfg.size_x / step))
    nz = int(round(cfg.size_z / step))
    xs = np.floor(cfg.min_x + (np.arange(nx) + 0.5) * step).astype(np.int64)
    zs = np.floor(cfg.min_z + (np.arange(nz) + 0.5) * step).astype(np.int64)
    X, Z = np.meshgrid(xs, zs)
    return X, Z, step


def _water_mask(world: World, X, Z, h):
    from ..terrain.shapes import dist_to_segments, inside_polygon, _segments
    cfg = world.cfg
    sea = (h <= cfg.sea_level - 0.5) & (h > cfg.min_y)     # abismo (h abaixo do fundo) não é mar
    inland = np.zeros(X.shape, dtype=bool)
    fx, fz = X + 0.5, Z + 0.5
    for lake in world.items.lakes:
        x0, z0, x1, z1 = lake.bbox(2)
        sel = (fx >= x0) & (fx <= x1) & (fz >= z0) & (fz <= z1)
        if sel.any():
            inland[sel] |= inside_polygon(fx[sel], fz[sel], _segments(lake.polygon, closed=True))
    for river in world.items.rivers:
        x0, z0, x1, z1 = river.bbox(2)
        sel = (fx >= x0) & (fx <= x1) & (fz >= z0) & (fz <= z1)
        if sel.any():
            inland[sel] |= dist_to_segments(fx[sel], fz[sel], _segments(river.xz()), river.width) < river.width / 2
    return sea, inland


def render_layers(world: World, out_dir: Path, px: int = 2048) -> dict:
    cfg = world.cfg
    X, Z, step = _grid(world, px)
    h = world.height(X, Z)
    ground = h - 1.0
    bidx = world.biome(X, Z)
    nb = len(world.biomes.list)
    palette = np.stack([_hex(b.spec.get("color", "#888888")) for b in world.biomes.list] + [_hex("#000000")])
    bsafe = np.where(bidx < 0, nb, bidx)

    # relevo: sombreamento pelo gradiente (luz de noroeste)
    dzdx = np.gradient(ground, axis=1) / step
    dzdz = np.gradient(ground, axis=0) / step
    shade = np.clip(1.0 + (-dzdx - dzdz) * 0.9, 0.5, 1.4)
    lift = (0.82 + 0.18 * np.clip((ground - 40) / 160, 0, 1))
    sea, inland = _water_mask(world, X, Z, h)
    water = sea | inland
    water_rgb = np.array([52, 98, 160], dtype=np.float64)
    deep = np.clip((cfg.sea_level - ground) / 25.0, 0, 1)[..., None]
    water_col = water_rgb * (1 - 0.45 * deep)

    biome_rgb = palette[bsafe] * shade[..., None] * lift[..., None]
    biome_rgb = np.where(water[..., None], water_col, biome_rgb)
    void = h <= cfg.min_y      # W7: abismo, nenhum bloco na coluna
    void_rgb = np.array([14, 10, 26], dtype=np.float64)
    biome_rgb = np.where(void[..., None], void_rgb, biome_rgb)

    # altura em rampa de cor
    t = np.clip((ground - cfg.sea_level) / 200.0, 0, 1)[..., None]
    low, mid, high = _hex("#3e7a3a"), _hex("#b59a62"), _hex("#f4f4f4")
    ramp = np.where(t < 0.5, low + (mid - low) * (t / 0.5), mid + (high - mid) * ((t - 0.5) / 0.5))
    relief = ramp * shade[..., None]
    relief = np.where(sea[..., None], water_col, relief)
    relief = np.where(void[..., None], void_rgb, relief)

    # encostas que a regra de superfície troca por pedra (mesma conta do Java)
    rules = world.biomes.surface_json()
    thr = np.array([r["slope"] if r else np.inf for r in rules] + [np.inf])[bsafe]
    sl = slope_of(lambda x, z: world.height(x, z), X, Z)
    steep = (sl >= thr) & ~water
    steep_rgba = np.zeros(X.shape + (4,), dtype=np.uint8)
    steep_rgba[steep] = (110, 110, 110, 230)

    layers = {"biome": biome_rgb, "relief": relief}
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rgb in layers.items():
        Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").save(out_dir / f"{name}.png")
    Image.fromarray(steep_rgba, "RGBA").save(out_dir / "steep.png")

    # cavernas naturais (W5): roxo com a intensidade do raster
    from ..core.cavemodel import cave_intensity
    inten = cave_intensity(cfg, world.rasters, X + 0.5, Z + 0.5)
    cave_rgba = np.zeros(X.shape + (4,), dtype=np.uint8)
    cave_rgba[..., 0], cave_rgba[..., 1], cave_rgba[..., 2] = 150, 80, 230
    cave_rgba[..., 3] = np.clip(inten * 170, 0, 255).astype(np.uint8)
    Image.fromarray(cave_rgba, "RGBA").save(out_dir / "caves.png")

    # províncias de minério (W5): uma cor por província; a última (padrão) fica transparente
    ore_rgba = np.zeros(X.shape + (4,), dtype=np.uint8)
    provinces = world.ores.provinces if world.ores else []
    if provinces:
        px = np.clip(((X - cfg.min_x) // 16).astype(np.int64), 0, world.rasters.ore.shape[1] - 1)
        pz = np.clip(((Z - cfg.min_z) // 16).astype(np.int64), 0, world.rasters.ore.shape[0] - 1)
        oi = world.rasters.ore[pz, px]
        colors = [(230, 120, 40), (240, 210, 60), (60, 200, 170), (220, 70, 160), (90, 140, 240), (160, 220, 80)]
        for k, prov in enumerate(provinces[:-1]):
            m = oi == prov.index
            ore_rgba[m] = colors[k % len(colors)] + (110,)
    Image.fromarray(ore_rgba, "RGBA").save(out_dir / "ores.png")

    # ilhas voadoras (W7): topo claro, borda escura (vista de cima, por cima do terreno)
    sky_rgba = np.zeros(X.shape + (4,), dtype=np.uint8)
    if world.sky is not None and world.items.islands:
        from ..core.skymodel import island_span
        for isl in world.items.islands:
            x0, z0, x1, z1 = isl.bbox(step)
            sel = (X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1)
            if not sel.any():
                continue
            b, t, ins = island_span(isl, world.sky, X[sel], Z[sel])
            ok = ins & (t > b)
            k = np.clip((t - isl.top) / max(isl.dome + 4, 1), 0, 1)
            col = np.stack([150 + 80 * k, 200 + 40 * k, 120 + 60 * k, np.full(k.shape, 245)], axis=-1)
            cur = sky_rgba[sel]
            cur[ok] = col[ok].astype(np.uint8)
            sky_rgba[sel] = cur
    Image.fromarray(sky_rgba, "RGBA").save(out_dir / "sky.png")

    # terras e culturas (W7): uma cor por terra, translúcida
    lands_rgba = np.zeros(X.shape + (4,), dtype=np.uint8)
    regs = getattr(world, "regions", None)
    if regs is not None and regs.list:
        ri = regs.index_at(X + 0.5, Z + 0.5)
        for k, r in enumerate(regs.list):
            m = ri == k
            lands_rgba[m] = tuple(int(v) for v in _hex(r.color)) + (90,)
    Image.fromarray(lands_rgba, "RGBA").save(out_dir / "lands.png")

    # grade de consulta para o clique (altura e bioma em cada pixel)
    hq = np.clip(np.round((h - cfg.min_y) * 16), 0, 65535).astype("<u2")
    return {"step": step, "w": X.shape[1], "h": X.shape[0],
            "height": base64.b64encode(hq.tobytes()).decode("ascii"),
            "biome": base64.b64encode(np.where(bidx < 0, 255, bidx).astype(np.uint8).tobytes()).decode("ascii"),
            "steep_fraction": float(steep.mean())}


def _features(world: World) -> dict:
    it = world.items
    r1 = lambda v: round(float(v), 1)
    f = {
        "rivers": [{"id": r.id, "width": r.width, "pts": [[r1(p[0]), r1(p[2])] for p in r.points],
                    "levels": [int(p[1]) for p in r.points]} for r in it.rivers],
        "lakes": [{"id": l.id, "level": l.level, "poly": [[r1(x), r1(z)] for x, z in l.polygon]} for l in it.lakes],
        "roads": [{"id": r.id, "cls": r.cls, "width": r.width, "pts": [[r1(p[0]), r1(p[2])] for p in r.points],
                   "ys": [r1(p[1]) for p in r.points], "kinds": r.kinds} for r in it.roads],
        "pieces": [{"id": p.id, "template": p.template, "box": [p.pos[0], p.pos[2], p.pos[0] + p.size[0], p.pos[2] + p.size[2]],
                    "y": p.pos[1], "kind": p.template.split("/")[1] if "/" in p.template else ""}
                   for p in it.pieces if not p.id.startswith(("flora/", "dungeon/"))],
        "trees": [[x, z, s] for x, z, s in world.extra.get("trees", [])],
        "dungeons": [dict(v, id=k) for k, v in world.extra.get("dungeons", {}).items()],
        "pads": [{"id": p.id, "box": [p.box[0], p.box[1], p.box[2] + 1, p.box[3] + 1], "y": p.y} for p in it.pads],
        "chambers": [c.to_json() for c in getattr(it, "chambers", [])],
        "falls": world.extra.get("falls", []),
        "provinces": [p.id for p in (world.ores.provinces if world.ores else [])],
        "tunnels": [{"id": t.id, "pts": [[r1(p[0]), r1(p[2])] for p in t.points]} for t in getattr(it, "tunnels", [])],
        "places": [dict(v, id=k) for k, v in world.places.items()],
        "regions": [{"id": k, "name": v["name"], "type": v["type"], "box": [v["from"][0], v["from"][2], v["to"][0] + 1, v["to"][2] + 1]}
                    for k, v in world.mod_regions.items()],
        "zones": [{"id": k, "name": v["name"], "box": [v["from"][0], v["from"][2], v["to"][0] + 1, v["to"][2] + 1],
                   "mobs": [m["mob"] for m in v["mobs"]]} for k, v in world.mod_zones.items()],
        "patches": [{"id": p.id, "box": [p.x0, p.z0, p.x0 + p.w, p.z0 + p.d]} for p in it.patches],
        "islands": [{"id": i.id, "c": [r1(i.center[0]), r1(i.center[1])], "r": [r1(i.radius[0]), r1(i.radius[1])],
                     "top": r1(i.top)} for i in getattr(it, "islands", [])],
        "abysses": [{"id": a.id, "poly": [[r1(x), r1(z)] for x, z in a.polygon[::4]]} for a in getattr(it, "abysses", [])],
        "lands": [{"id": r.id, "name": r.name, "culture": r.culture, "status": r.status, "color": r.color,
                   "poly": [[x, z] for x, z in r.polygon]} for r in (world.regions.list if world.regions else [])],
    }
    return f


def write(world: World, out_dir: Path, px: int = 2048) -> Path:
    cfg = world.cfg
    layers_dir = out_dir / "layers"
    grid = render_layers(world, layers_dir, px)
    data = {
        "world": {"id": cfg.id, "min_x": cfg.min_x, "min_z": cfg.min_z, "size_x": cfg.size_x, "size_z": cfg.size_z,
                  "sea_level": cfg.sea_level, "min_y": cfg.min_y},
        "biomes": [{"id": b.id, "color": b.spec.get("color", "#888888")} for b in world.biomes.list],
        "grid": grid,
        "features": _features(world),
    }
    (out_dir / "data.js").write_text("window.OSW = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
                                     encoding="utf-8")
    (out_dir / "index.html").write_text((HERE / "viewer.html").read_text(encoding="utf-8"), encoding="utf-8")
    return out_dir / "index.html"
