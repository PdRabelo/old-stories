"""Imagens de revisão, renderizadas sem abrir o jogo."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..core.geom import point_in_polygon, polyline_nearest
from ..pipeline import World


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def world_png(world: World, path: Path, px: int = 512) -> Path:
    cfg = world.cfg
    step = max(cfg.size_x, cfg.size_z) / px
    xs = (cfg.min_x + (np.arange(px) + 0.5) * step).astype(np.int64)
    zs = (cfg.min_z + (np.arange(px) + 0.5) * step).astype(np.int64)
    X, Z = np.meshgrid(xs, zs)
    h = world.height(X, Z)
    ground = h - 1.0

    # bioma pela cor do YAML
    gx = ((X - cfg.min_x) // 16).clip(0, world.rasters.biome.shape[1] - 1)
    gz = ((Z - cfg.min_z) // 16).clip(0, world.rasters.biome.shape[0] - 1)
    bidx = world.rasters.biome[gz, gx]
    palette = np.stack([_hex(b.spec.get("color", "#888888")) for b in world.biomes.list])
    rgb = palette[bidx]

    # relevo: sombreamento simples a partir do gradiente
    dzdx = np.gradient(ground, axis=1) / step
    dzdz = np.gradient(ground, axis=0) / step
    shade = np.clip(1.0 + (-dzdx - dzdz) * 0.9, 0.55, 1.35)
    rgb = rgb * shade[..., None] * (0.85 + 0.15 * np.clip((ground - 40) / 80, 0, 1))[..., None]

    # água
    water = ground < cfg.sea_level
    for lake in world.items.lakes:
        water |= point_in_polygon(X + 0.5, Z + 0.5, lake.polygon)
    for river in world.items.rivers:
        d, _, _ = polyline_nearest(X + 0.5, Z + 0.5, river.xz())
        water |= d < river.width / 2
    rgb = np.where(water[..., None], np.array([52, 98, 160], dtype=np.float64), rgb)

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img)

    def to_px(x, z):
        return (x - cfg.min_x) / step, (z - cfg.min_z) / step

    for road in world.items.roads:
        for i in range(len(road.points) - 1):
            a = to_px(road.points[i][0], road.points[i][2])
            b = to_px(road.points[i + 1][0], road.points[i + 1][2])
            draw.line([a, b], fill=(120, 80, 40) if not road.bridge[i] else (230, 230, 230), width=2)
    for (tx, tz, _) in world.extra.get("trees", []):
        x0, z0 = to_px(tx, tz)
        draw.point((x0, z0), fill=(28, 60, 28))
    for d in world.extra.get("dungeons", {}).values():
        for b in d["room_boxes"]:
            x0, z0 = to_px(b[0], b[1])
            x1, z1 = to_px(b[2] + 1, b[3] + 1)
            draw.rectangle([x0, z0, max(x1, x0 + 1), max(z1, z0 + 1)], outline=(140, 30, 40))
    for p in world.items.pieces:
        if p.id.startswith(("flora/", "dungeon/")):
            continue
        x0, z0 = to_px(p.pos[0], p.pos[2])
        x1, z1 = to_px(p.pos[0] + p.size[0], p.pos[2] + p.size[2])
        draw.rectangle([x0, z0, max(x1, x0 + 1), max(z1, z0 + 1)], fill=(200, 40, 40))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path
