"""Planta de um lugar vista de cima (osw preview place <id>): relevo, ruas, lotes coloridos por arquétipo,
construções, muralha, píeres, NPCs, portões e zonas de spawn."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..pipeline import World

COLORS = {"house": (201, 79, 61), "smithy": (85, 91, 110), "tavern": (192, 130, 31), "guild": (122, 79, 181),
          "temple": (224, 195, 90), "market": (61, 156, 143), None: (150, 170, 120)}


def place_png(world: World, place_id: str, out: Path, scale: int = 3) -> Path:
    if place_id not in world.places:
        raise SystemExit(f"lugar {place_id} não existe (há: {', '.join(world.places)})")
    info = world.places[place_id]
    x0, z0, x1, z1 = info["bbox"]
    m = 60
    x0, z0, x1, z1 = int(x0 - m), int(z0 - m), int(x1 + m), int(z1 + m)
    xs = np.arange(x0, x1)
    zs = np.arange(z0, z1)
    X, Z = np.meshgrid(xs, zs)
    h = world.height(X, Z)
    g = h - 1
    shade = np.clip(1.0 + (-np.gradient(g, axis=1) - np.gradient(g, axis=0)) * 0.25, 0.6, 1.4)
    base = np.stack([np.full(g.shape, 120.0), np.full(g.shape, 160.0), np.full(g.shape, 90.0)], -1)
    base = base * shade[..., None]
    water = h <= world.cfg.sea_level - 0.5
    base[water] = (52, 98, 160)
    if info.get("underground"):
        # lugar em câmara: o fundo é o teto (altura livre acima do piso), não a superfície lá em cima
        from ..core.cavemodel import chamber_ceiling
        c = next(c for c in world.items.chambers if c.id == info["chamber"])
        top = chamber_ceiling(c, world.cave.rough if world.cave else None, X, Z)
        free = np.where(np.isfinite(top), top - (c.floor + 1), -1.0)
        t = np.clip(free / 40.0, 0.0, 1.0)[..., None]
        rock = np.array([58.0, 56.0, 54.0])
        low, high = np.array([96.0, 92.0, 86.0]), np.array([176.0, 168.0, 150.0])
        base = np.where(free[..., None] > 0, low + (high - low) * t, rock)
        base[(free > 0) & (free < 11)] = (120, 96, 80)       # teto baixo demais para casa
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").resize(((x1 - x0) * scale, (z1 - z0) * scale),
                                                                              Image.NEAREST)
    d = ImageDraw.Draw(img)
    S = lambda x, z: ((x - x0) * scale, (z - z0) * scale)
    try:
        font = ImageFont.truetype("arial.ttf", 12)
    except OSError:
        font = ImageFont.load_default()

    for r in world.items.roads:
        pts = [S(p[0], p[2]) for p in r.points]
        if any(x0 <= p[0] <= x1 and z0 <= p[2] <= z1 for p in r.points):
            d.line(pts, fill=(217, 205, 180), width=max(int(r.width * scale), 2))
    for lot in info.get("lots", []):
        b = lot["box"]
        c = COLORS.get(lot["archetype"], (180, 180, 180))
        d.rectangle([S(b[0], b[1]), S(b[2] + 1, b[3] + 1)], outline=c, width=1)
    for p in world.items.pieces:
        if not p.id.startswith(place_id + "/"):
            continue
        kind = p.template.split("/")[1]
        if kind == "wall":
            continue
        c = COLORS.get(kind, (110, 100, 90) if kind in ("wall", "pier", "well") else (200, 60, 60))
        if kind == "pier":
            c = (138, 94, 60)
        d.rectangle([S(p.pos[0], p.pos[2]), S(p.pos[0] + p.size[0], p.pos[2] + p.size[2])], fill=c)
    if info.get("outline"):
        ol = info["outline"] + info["outline"][:1]
        co = info.get("coastal", [False] * len(info["outline"]))
        co = co + co[:1]
        for i in range(len(ol) - 1):
            wall = info.get("walls") and not (co[i] and co[i + 1])
            d.line([S(*ol[i]), S(*ol[i + 1])], fill=(110, 100, 90) if wall else (246, 201, 92), width=3 * scale if wall else 1)
    for gt in info.get("gates", []):
        x, z = S(gt["x"], gt["z"])
        d.ellipse([x - 5, z - 5, x + 5, z + 5], outline=(255, 255, 255), width=2)
    for n in world.items.npcs:
        if n.piece.startswith(place_id + "/"):
            x, z = S(n.pos[0], n.pos[2])
            d.ellipse([x - 3, z - 3, x + 3, z + 3], fill=(79, 176, 179))
    for k, zv in world.mod_zones.items():
        if k.startswith(f"wg_{place_id}_"):
            d.rectangle([S(zv["from"][0], zv["from"][2]), S(zv["to"][0], zv["to"][2])], outline=(192, 82, 31), width=2)
    # legenda
    y = 6
    d.rectangle([4, 4, 210, 8 + 16 * 8], fill=(26, 20, 32))
    d.text((10, y), f"{info['name']} ({info['kind']}) y {info.get('y', '')}", fill=(255, 255, 255), font=font)
    y += 16
    counts = {}
    for lot in info.get("lots", []):
        counts[lot["archetype"]] = counts.get(lot["archetype"], 0) + 1
    for k in ("guild", "tavern", "smithy", "house", None):
        if k in counts or k is None:
            d.rectangle([10, y + 2, 20, y + 12], fill=COLORS[k])
            d.text((26, y), f"{k or 'lote vazio'}: {counts.get(k, 0)}", fill=(255, 255, 255), font=font)
            y += 16
    d.ellipse([10, y + 2, 18, y + 10], fill=(79, 176, 179))
    d.text((26, y), "NPC", fill=(255, 255, 255), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def dungeon_png(world, did: str, out: Path, scale: int = 4) -> Path:
    """Planta da dungeon: salas (o chefe em vermelho), corredores, escada e as zonas de spawn."""
    from PIL import Image, ImageDraw
    info = world.extra.get("dungeons", {}).get(did)
    if info is None:
        raise SystemExit(f"dungeon {did} não existe (design/dungeons)")
    x0, z0, x1, z1 = info["bbox"]
    m = 6
    W_, H_ = (x1 - x0 + 1 + 2 * m) * scale, (z1 - z0 + 1 + 2 * m) * scale + 40
    img = Image.new("RGB", (W_, H_), (40, 36, 44))
    d = ImageDraw.Draw(img)
    P = lambda x, z: ((x - x0 + m) * scale, (z - z0 + m) * scale + 40)
    for (a, b, c, e) in info["corridors"]:
        d.rectangle([P(a, b), P(c + 1, e + 1)], fill=(150, 130, 100))
    for (a, b, c, e, h, boss) in info["room_boxes"]:
        d.rectangle([P(a, b), P(c + 1, e + 1)], fill=(200, 80, 70) if boss else (220, 200, 150), outline=(20, 20, 20))
    (sx, sz), (tx, tz) = info["stair"]
    d.line([P(sx + 0.5, sz + 0.5), P(tx + 0.5, tz + 0.5)], fill=(90, 160, 220), width=max(2, scale * 3))
    d.ellipse([P(sx - 1, sz - 1), P(sx + 2, sz + 2)], fill=(90, 160, 220))
    d.text((8, 8), f"{did}: {info['rooms']} salas, piso y {info['floor']}, boca em {info['entrance']} "
                   f"(escada para {info['facing']}), chefe em {info['boss']}", fill=(240, 240, 240))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out
