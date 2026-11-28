"""Renderizador isométrico de templates e folha de variantes de um arquétipo (osw preview building).

Cada bloco é um cubo (ou meio cubo, ou um poste fino) com três faces sombreadas, desenhado de trás para
frente. A cor vem do kit de blocos. Serve para aprovar famílias: 20 variantes de um arquétipo num estilo.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

from ..build.generator import build_building, rotate_result
from ..build.kit import Kit
from ..build.template import AIR, Template
from ..core.seeds import Rng


def _rgb(hexs):
    h = hexs.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def _kind(name: str) -> str:
    n = name.split(":")[1]
    if n.endswith("_slab") or n.endswith("_carpet") or n.endswith("pressure_plate") or n.endswith("_trapdoor"):
        return "half" if n.endswith("_slab") else "flat"
    if n.endswith("_stairs"):
        return "stairs"
    if any(n.endswith(s) for s in ("_fence", "_wall", "_pane", "iron_bars", "torch", "lantern", "chain", "ladder",
                                     "_banner", "brewing_stand")) or n.startswith("potted_") or n == "flower_pot":
        return "post"
    if n.endswith("_door"):
        return "door"
    return "cube"


def render(t: Template, kit: Kit, unit: int = 6, cut_roof: bool = False) -> Image.Image:
    blocks = {p: s for p, s in t.blocks.items() if s.name != AIR}
    if not blocks:
        return Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    xs = [p[0] for p in blocks]
    ys = [p[1] for p in blocks]
    zs = [p[2] for p in blocks]
    x0, y0, z0 = min(xs), min(ys), min(zs)
    sx, sy, sz = max(xs) - x0 + 1, max(ys) - y0 + 1, max(zs) - z0 + 1
    u = unit
    W = (sx + sz) * u + 4
    H = (sx + sz) * u // 2 + sy * u + 4
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox = sz * u + 2
    oy = sy * u + 2

    def proj(x, y, z):
        return ox + (x - z) * u, oy + (x + z) * u / 2 - y * u

    # de trás para frente: x + z crescente, y crescente
    for (x, y, z) in sorted(blocks, key=lambda p: (p[0] + p[2], p[1], p[0])):
        s = blocks[(x, y, z)]
        if _kind(s.name) == "cube":
            # oculta cubos totalmente cercados
            if all(((x + dx, y + dy, z + dz) in blocks and _kind(blocks[(x + dx, y + dy, z + dz)].name) == "cube")
                   for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (0, 0, 1))):
                continue
        col = _rgb(kit.color(s.name))
        k = _kind(s.name)
        lx, ly, lz = x - x0, y - y0, z - z0
        h = 1.0 if k in ("cube", "door") else 0.5 if k in ("half", "stairs") else 0.12 if k == "flat" else 0.9
        inset = 0.35 if k in ("post", "door") else 0.0
        if k == "door":
            inset = 0.1
        a0, a1 = lx + inset, lx + 1 - inset
        b0, b1 = lz + inset, lz + 1 - inset
        top = [proj(a0, ly + h, b0), proj(a1, ly + h, b0), proj(a1, ly + h, b1), proj(a0, ly + h, b1)]
        left = [proj(a0, ly + h, b1), proj(a1, ly + h, b1), proj(a1, ly, b1), proj(a0, ly, b1)]
        right = [proj(a1, ly + h, b0), proj(a1, ly + h, b1), proj(a1, ly, b1), proj(a1, ly, b0)]
        d.polygon(left, fill=_shade(col, 0.72))
        d.polygon(right, fill=_shade(col, 0.88))
        d.polygon(top, fill=_shade(col, 1.08))
        if k == "stairs":
            # degrau de cima: meio bloco no lado de trás (facing)
            f = s.get("facing")
            ca, cb, da, db = lx, lz, lx + 1, lz + 1
            if f == "north":
                db = lz + 0.5
            elif f == "south":
                cb = lz + 0.5
            elif f == "west":
                da = lx + 0.5
            else:
                ca = lx + 0.5
            yy0, yy1 = ly + 0.5, ly + 1.0
            d.polygon([proj(ca, yy1, db), proj(da, yy1, db), proj(da, yy0, db), proj(ca, yy0, db)], fill=_shade(col, 0.72))
            d.polygon([proj(da, yy1, cb), proj(da, yy1, db), proj(da, yy0, db), proj(da, yy0, cb)], fill=_shade(col, 0.88))
            d.polygon([proj(ca, yy1, cb), proj(da, yy1, cb), proj(da, yy1, db), proj(ca, yy1, db)], fill=_shade(col, 1.08))
    return img


def building_sheet(design: Path, name: str, out: Path, cfg, n: int = 20, cols: int = 5) -> Path:
    style_id, arch_id = name.split("/")
    style = yaml.safe_load((design / "styles" / f"{style_id}.yaml").read_text(encoding="utf-8"))
    arch = yaml.safe_load((design / "archetypes" / f"{arch_id}.yaml").read_text(encoding="utf-8"))
    kit = Kit.load(design)
    fw, fd = arch["footprint"]["width"], arch["footprint"]["depth"]
    renders, labels = [], []
    hashes = set()
    for i in range(n):
        rng = Rng(cfg.seed, "sheet", name, i)
        res = build_building(style, arch, rng, fw[1] + 2 + 4, fd[1] + 6)
        t, _ = rotate_result(res, 2)   # fachada virada para quem olha
        h = t.content_hash()
        hashes.add(h)
        p = res.params
        renders.append(render(t, kit))
        labels.append(f"#{i} {p['w']}x{p['d']} {p['storeys']}a {p['roof']}"
                      + (" +anexo" if p["annex"] else "") + (" +varanda" if p["porch"] else ""))
    cw = max(r.width for r in renders) + 10
    ch = max(r.height for r in renders) + 26
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, ch * rows + 30), (236, 232, 240))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 11)
    except OSError:
        font = ImageFont.load_default()
    d.text((8, 8), f"{name}: {n} variantes, {len(hashes)} diferentes", fill=(26, 20, 32), font=font)
    for i, (r, lab) in enumerate(zip(renders, labels)):
        cx, cy = (i % cols) * cw, (i // cols) * ch + 30
        sheet.paste(r, (cx + (cw - r.width) // 2, cy + (ch - 26 - r.height)), r)
        d.text((cx + 6, cy + ch - 20), lab, fill=(26, 20, 32), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def tree_sheet(design: Path, species: str, out: Path, cfg, cols: int = 4) -> Path:
    """Folha das variantes de uma espécie de árvore gigante (design/flora), com o chão marcado."""
    from ..flora import build_tree, load
    spec = load(design)["trees"].get(species)
    if spec is None:
        raise SystemExit(f"espécie {species} não existe em design/flora")
    kit = Kit.load(design)
    n = int(spec.get("variants", 12))
    renders, labels = [], []
    for i in range(n):
        tt = build_tree(spec, Rng(cfg.seed, "flora", species, i))
        t = Template()
        for (x, y, z), s in tt.template.blocks.items():
            if y >= tt.anchor[1]:          # só o que fica acima do chão
                t.blocks[(x, y, z)] = s
        renders.append(render(t, kit, unit=3))
        p = tt.params
        labels.append(f"#{i} h{p['height']} tronco {p['trunk']} copa {p['crown']} galhos {p['branches']}")
    cw = max(r.width for r in renders) + 10
    ch = max(r.height for r in renders) + 26
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, ch * rows + 30), (236, 232, 240))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 11)
    except OSError:
        font = ImageFont.load_default()
    d.text((8, 8), f"{species}: {n} variantes (x4 rotações)", fill=(26, 20, 32), font=font)
    for i, (r, lab) in enumerate(zip(renders, labels)):
        cx, cy = (i % cols) * cw, (i // cols) * ch + 30
        sheet.paste(r, (cx + (cw - r.width) // 2, cy + (ch - 26 - r.height)), r)
        d.text((cx + 6, cy + ch - 20), lab, fill=(26, 20, 32), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out
