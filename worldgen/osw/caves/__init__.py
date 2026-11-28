"""Cavernas (W5): câmaras, túneis desenhados à mão e o raster de intensidade das cavernas naturais.

design/caves/*.yaml:
  noise      parâmetros do ruído 3D (vão para o Java em world.json "caves"): roof, min_y, fade, lava_below,
             cheese {wavelength, octaves, threshold, y_scale}, spaghetti {wavelength, octaves, width, y_scale},
             chamber_rough {wavelength, octaves}
  areas      regras de intensidade 0..1, da primeira para a última (vence a primeira que casar), com os
             mesmos campos das regras do mapa de biomas (shape, polygon, height_above, warp, noise...)
  blur       suavização da borda das áreas (pixels de 16 blocos)
  keep_clear blocos sem caverna natural em volta de câmaras e túneis (o piso da cidade não fura)
  chambers   [{id, center: [x, z], floor, radius: [rx, ry, rz], lift, rough}]: elipsoide com piso plano;
             o centro fica `lift` blocos acima do piso
  tunnels    [{id, width, height, side, points: [[x, y, z], ...]}]: vão escavado à mão (y = piso)

A conta do vão está em osw/core/cavemodel.py (a especificação que o Java repete).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from ..biomes import box_blur, rule_mask
from ..core import seeds
from ..core.cavemodel import CaveParams
from ..core.items import Chamber, Tunnel
from ..core.world import RASTER_SCALE, SUPERTILE_PX, NoiseParams, WorldConfig


@dataclass
class CaveSpec:
    params: CaveParams | None = None
    areas: list[dict] = field(default_factory=list)
    blur: int = 3
    keep_clear: float = 40.0
    chambers: list[Chamber] = field(default_factory=list)
    tunnels: list[Tunnel] = field(default_factory=list)

    def chamber(self, cid: str) -> Chamber:
        for c in self.chambers:
            if c.id == cid:
                return c
        raise KeyError(cid)


def _np(seed, spec, default_wl, default_oct):
    return NoiseParams(seed, float(spec.get("wavelength", default_wl)), int(spec.get("octaves", default_oct)),
                       float(spec.get("gain", 0.5)))


def load(design: Path, cfg: WorldConfig) -> CaveSpec:
    files = sorted((design / "caves").glob("*.yaml")) if (design / "caves").is_dir() else []
    if not files:
        return CaveSpec()
    raw = {"noise": {}, "areas": [], "chambers": [], "tunnels": []}
    for f in files:
        part = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        if "noise" in part:
            raw["noise"] = part["noise"]
        for k in ("areas", "chambers", "tunnels"):
            raw[k] += part.get(k, []) or []
        for k in ("blur", "keep_clear"):
            if k in part:
                raw[k] = part[k]
    n = raw["noise"] or {}
    ch = n.get("cheese", {})
    sp = n.get("spaghetti", {})
    s = cfg.seed
    params = CaveParams(
        roof=int(n.get("roof", 14)), min_y=int(n.get("min_y", cfg.min_y + 8)), fade=float(n.get("fade", 8)),
        lava_below=int(n.get("lava_below", -10000)),
        cheese=_np(seeds.seed(s, "cave_cheese"), ch, 64, 2),
        cheese_threshold=float(ch.get("threshold", 0.42)), cheese_y_scale=float(ch.get("y_scale", 2.0)),
        spag_a=_np(seeds.seed(s, "cave_spaghetti_a"), sp, 96, 1),
        spag_b=_np(seeds.seed(s, "cave_spaghetti_b"), sp, 96, 1),
        spag_width=float(sp.get("width", 0.07)), spag_y_scale=float(sp.get("y_scale", 1.6)),
        rough=_np(seeds.seed(s, "chamber_rough"), n.get("chamber_rough", {}), 22, 2))
    chambers = []
    for c in raw["chambers"]:
        rx, ry, rz = (float(v) for v in c["radius"])
        floor = int(c["floor"])
        lift = float(c.get("lift", ry * 0.3))
        chambers.append(Chamber(id=c["id"], center=(float(c["center"][0]), floor + lift, float(c["center"][1])),
                                radius=(rx, ry, rz), floor=floor, rough=float(c.get("rough", 3.0))))
    tunnels = [Tunnel(id=t["id"], width=float(t["width"]), height=int(t["height"]), side=int(t.get("side", 3)),
                      points=[(float(x), float(y), float(z)) for x, y, z in t["points"]])
               for t in raw["tunnels"]]
    return CaveSpec(params=params, areas=raw["areas"], blur=int(raw.get("blur", 3)),
                    keep_clear=float(raw.get("keep_clear", 40)), chambers=chambers, tunnels=tunnels)


def raster(cfg: WorldConfig, spec: CaveSpec, terrain, height_q: np.ndarray, chambers, tunnels, boxes=()) -> np.ndarray:
    """Intensidade 0..255 por pixel (canto, amostrada em bilinear). Zero em volta de câmaras, túneis e das
    caixas (x0, z0, x1, z1) de `boxes` (dungeons)."""
    rows, cols = height_q.shape
    out = np.zeros((rows, cols), dtype=np.float64)
    if spec.params is None or not spec.areas:
        return out.astype(np.uint8)
    gx, gz = cfg.grid_xz()
    for i in range(0, rows, SUPERTILE_PX):
        for j in range(0, cols, SUPERTILE_PX):
            X, Z = np.meshgrid(gx[j:j + SUPERTILE_PX], gz[i:i + SUPERTILE_PX])
            ground = cfg.decode_h(height_q[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX]) - 1.0
            tile = np.zeros(X.shape)
            decided = np.zeros(X.shape, dtype=bool)
            for n, rule in enumerate(spec.areas):
                m = ~decided & rule_mask(cfg, terrain, rule, X, Z, ground, ("cave_warp", n), ("cave_rule", n))
                tile[m] = float(rule.get("intensity", 1.0))
                decided |= m
            out[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX] = tile
    out = box_blur(out, spec.blur)
    # nada de caverna natural perto do vão desenhado (piso de cidade, túnel de estrada)
    from ..terrain.shapes import dist_to_segments, _segments
    keep = spec.keep_clear + 2 * RASTER_SCALE
    for c in chambers:
        x0, z0, x1, z1 = c.bbox(keep)
        j0, j1 = np.searchsorted(gx, [x0, x1])
        i0, i1 = np.searchsorted(gz, [z0, z1])
        if j1 <= j0 or i1 <= i0:
            continue
        X, Z = np.meshgrid(gx[j0:j1], gz[i0:i1])
        ex = (X - c.center[0]) / (c.radius[0] + keep)
        ez = (Z - c.center[2]) / (c.radius[2] + keep)
        sub = out[i0:i1, j0:j1]
        sub[ex * ex + ez * ez < 1.0] = 0.0
    for t in tunnels:
        x0, z0, x1, z1 = t.bbox(keep)
        j0, j1 = np.searchsorted(gx, [x0, x1])
        i0, i1 = np.searchsorted(gz, [z0, z1])
        if j1 <= j0 or i1 <= i0:
            continue
        X, Z = np.meshgrid(gx[j0:j1], gz[i0:i1])
        d = dist_to_segments(X, Z, _segments([(p[0], p[2]) for p in t.points]), keep + t.width)
        sub = out[i0:i1, j0:j1]
        sub[d < keep + t.width / 2] = 0.0
    for (x0, z0, x1, z1) in boxes:
        j0, j1 = np.searchsorted(gx, [x0 - keep, x1 + keep])
        i0, i1 = np.searchsorted(gz, [z0 - keep, z1 + keep])
        out[i0:i1, j0:j1] = 0.0
    return np.clip(np.round(out * 255), 0, 255).astype(np.uint8)
