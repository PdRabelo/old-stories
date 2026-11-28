"""Minérios por província e faixa de altura (W5). Antes eram por bioma, no datapack; agora vão no pacote
de mundo (mudou, exporta de novo; não precisa recompilar).

design/ores.yaml:
  sets       conjuntos de regras reaproveitáveis: nome -> [regra, ...]
  provinces  da primeira para a última, vence a primeira que casar. Cada uma: {id, use: [conjuntos],
             ores: [regras]} mais os campos de área das regras do mapa de biomas (shape, polygon, warp,
             height_above, height_below, noise). A que não tem campo de área casa em todo lugar (padrão).
  regra      {block, deepslate (opcional), size, count (veios por chunk), y: [min, max],
              shape: uniform | trapezoid, rarity (1 chunk em N), air_discard (0..1)}

No pacote: raster/ore/<sx>_<sz>.u8 (índice da província; o pixel de 16 blocos é um chunk) e ores.json
(as regras de cada província, na ordem do índice). O mod (MapOreFeature) só sorteia e coloca.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from .biomes import rule_mask
from .core.world import RASTER_SCALE, SUPERTILE_PX, WorldConfig

AREA_KEYS = ("shape", "polygon", "height_above", "height_below", "noise")
SHAPES = ("uniform", "trapezoid")


@dataclass
class Province:
    index: int
    id: str
    area: dict
    rules: list[dict] = field(default_factory=list)


@dataclass
class Ores:
    provinces: list[Province] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_json(self):
        return {"provinces": [{"id": p.id, "rules": p.rules} for p in self.provinces]}


def _rule(r: dict, where: str, errors: list) -> dict | None:
    try:
        y0, y1 = (int(v) for v in r["y"])
        out = {"block": str(r["block"]), "size": int(r.get("size", 8)), "count": int(r.get("count", 1)),
               "y": [min(y0, y1), max(y0, y1)], "shape": str(r.get("shape", "uniform")),
               "rarity": int(r.get("rarity", 1)), "air_discard": float(r.get("air_discard", 0.0))}
    except (KeyError, TypeError, ValueError) as e:
        errors.append(f"minério em {where}: regra inválida {r} ({e})")
        return None
    if r.get("deepslate"):
        out["deepslate"] = str(r["deepslate"])
    if out["shape"] not in SHAPES:
        errors.append(f"minério {out['block']} em {where}: shape '{out['shape']}' (use {', '.join(SHAPES)})")
    if ":" not in out["block"]:
        errors.append(f"minério em {where}: bloco sem namespace '{out['block']}'")
    if not 1 <= out["size"] <= 64 or out["count"] < 0 or out["rarity"] < 1:
        errors.append(f"minério {out['block']} em {where}: size 1..64, count >= 0, rarity >= 1")
    return out


def load(design: Path) -> Ores:
    f = design / "ores.yaml"
    if not f.exists():
        return Ores()
    raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    sets = raw.get("sets", {}) or {}
    errors: list[str] = []
    provinces = []
    for i, p in enumerate(raw.get("provinces", []) or []):
        rules = []
        for name in p.get("use", []) or []:
            if name not in sets:
                errors.append(f"província {p['id']}: conjunto de minérios '{name}' não existe")
                continue
            rules += [r for r in (_rule(x, f"{p['id']}/{name}", errors) for x in sets[name]) if r]
        rules += [r for r in (_rule(x, p["id"], errors) for x in p.get("ores", []) or []) if r]
        area = {k: p[k] for k in AREA_KEYS + ("warp",) if k in p}
        provinces.append(Province(index=i, id=p["id"], area=area, rules=rules))
    if len(provinces) > 255:
        errors.append("mais de 255 províncias de minério: o raster é de 8 bits")
    if provinces and any(k in provinces[-1].area for k in AREA_KEYS):
        errors.append("ores.yaml: a última província precisa valer em todo lugar (sem shape/polygon/height)")
    return Ores(provinces=provinces, errors=errors)


def raster(cfg: WorldConfig, ores: Ores, terrain, height_q: np.ndarray) -> np.ndarray:
    """Índice da província por pixel (centro do pixel, como o mapa de biomas). 255 = nenhuma."""
    rows, cols = height_q.shape
    out = np.full((rows, cols), 255, dtype=np.uint8)
    if not ores.provinces:
        return out
    gx, gz = cfg.grid_xz(RASTER_SCALE / 2)
    for i in range(0, rows, SUPERTILE_PX):
        for j in range(0, cols, SUPERTILE_PX):
            X, Z = np.meshgrid(gx[j:j + SUPERTILE_PX], gz[i:i + SUPERTILE_PX])
            ground = cfg.decode_h(height_q[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX]) - 1.0
            tile = np.full(X.shape, 255, dtype=np.uint8)
            decided = np.zeros(X.shape, dtype=bool)
            for p in ores.provinces:
                m = ~decided & rule_mask(cfg, terrain, p.area, X, Z, ground, ("ore_warp", p.id), ("ore_rule", p.id))
                tile[m] = p.index
                decided |= m
            out[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX] = tile
    return out
