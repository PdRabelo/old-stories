"""Biomas: lista com índice estável, mapa de biomas, amplitude do ruído fino e regras de superfície.

Regras do mapa (design/biomes/*.yaml, chave map.rules), da primeira para a última; vence a primeira que
casar. Cada regra pode ter qualquer combinação de:
  height_below / height_above   chão (y) no pixel
  polygon                       dentro do polígono
  shape: <id>                   dentro de uma forma de terreno (polygon, ou linha + largura)
  region: <id>                  dentro de uma terra de design/regions.yaml (W7)
  noise: {wavelength, above}    manchas: fbm > above
  warp: N                       borda do polygon/shape deslocada até N blocos por ruído (borda orgânica)
  salt: <texto>                 semente própria do warp e do noise (W7); sem salt, a posição entre as regras sem
                                salt (as regras antigas não mudam quando entra regra nova com salt)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from .core.geom import point_in_polygon
from .core.noise import fbm
from .core.seeds import seed as mkseed
from .core.world import DETAIL_SCALE, RASTER_SCALE, SUPERTILE_PX, WorldConfig


@dataclass
class Biome:
    index: int
    id: str
    spec: dict


class Biomes:
    def __init__(self, biomes: list[Biome], map_spec: dict):
        self.list = biomes
        self.by_id = {b.id: b for b in biomes}
        self.map_spec = map_spec

    @staticmethod
    def load(design: Path) -> "Biomes":
        biomes, map_spec = [], None
        for f in sorted((design / "biomes").glob("*.yaml")):
            raw = yaml.safe_load(f.read_text(encoding="utf-8"))
            for b in raw.get("biomes", []):
                biomes.append(Biome(index=len(biomes), id=b["id"], spec=b))
            if "map" in raw:
                map_spec = raw["map"]
        if len(biomes) > 256:
            raise ValueError("mais de 256 biomas: o raster de bioma é de 8 bits")
        return Biomes(biomes, map_spec or {"default": biomes[0].id, "rules": []})

    def index(self, biome_id: str) -> int:
        if biome_id not in self.by_id:
            raise ValueError(f"bioma desconhecido: {biome_id}")
        return self.by_id[biome_id].index

    def raster(self, cfg: WorldConfig, height_q: np.ndarray, terrain=None) -> np.ndarray:
        rows, cols = height_q.shape
        gx, gz = cfg.grid_xz(RASTER_SCALE / 2)
        out = np.empty(height_q.shape, dtype=np.uint8)
        for i in range(0, rows, SUPERTILE_PX):
            for j in range(0, cols, SUPERTILE_PX):
                X, Z = np.meshgrid(gx[j:j + SUPERTILE_PX], gz[i:i + SUPERTILE_PX])
                ground = cfg.decode_h(height_q[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX]) - 1.0
                out[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX] = self._tile(cfg, X, Z, ground, terrain)
        return out

    def _tile(self, cfg, X, Z, ground, terrain):
        out = np.full(X.shape, self.index(self.map_spec["default"]), dtype=np.uint8)
        decided = np.zeros(X.shape, dtype=bool)
        for rule, n in rule_salts(self.map_spec.get("rules", [])):
            m = ~decided & rule_mask(cfg, terrain, rule, X, Z, ground, ("biome_warp_rule", n), ("biome_rule", n))
            out[m] = self.index(rule["biome"])
            decided |= m
        return out

    def detail_raster(self, cfg: WorldConfig, biome: np.ndarray, blur_px: int = 6) -> np.ndarray:
        """Amplitude do ruído fino (blocos) por bioma, suavizada para não criar degrau na borda."""
        amp = np.array([float(b.spec.get("detail", 0.0)) for b in self.list])[biome]
        return box_blur(amp, blur_px)

    def surface_json(self) -> list:
        """Regras de superfície por inclinação, uma entrada por índice de bioma (null = sem regra)."""
        out = []
        for b in self.list:
            st = b.spec.get("steep")
            if not st:
                out.append(None)
                continue
            blocks = st["blocks"] if isinstance(st["blocks"], list) else [[st["blocks"], 1]]
            out.append({"slope": float(st.get("slope", 1.2)), "depth": int(st.get("depth", 3)),
                        "blocks": [[b_, int(w)] for b_, w in blocks],
                        "min_y": int(st.get("min_y", -10000))})
        return out


def rule_salts(rules):
    """(regra, sal do ruído): `salt` da regra se houver; senão a posição entre as regras sem `salt`. Assim uma
    regra nova (com salt) entra em qualquer lugar da lista sem mexer no ruído das antigas."""
    out, k = [], 0
    for r in rules:
        if "salt" in r:
            out.append((r, r["salt"]))
        else:
            out.append((r, k))
            k += 1
    return out


def rule_mask(cfg, terrain, rule, X, Z, ground, warp_salt, noise_salt):
    """Onde uma regra de área casa (mapa de biomas, cavernas, províncias de minério). Campos: height_below,
    height_above, polygon, shape, noise {wavelength, above, octaves}, warp (borda deslocada por ruído)."""
    m = np.ones(X.shape, dtype=bool)
    # W7: área fora da caixa do polígono (mais o warp) não casa; pula o ruído e o teste do polígono
    area = _area_poly(terrain, rule)
    if area is not None:
        wv = 1.5 * float(rule.get("warp", 0) or 0)    # |fbm| <= 1; folga
        xs = [p[0] for p in area]
        zs = [p[1] for p in area]
        if (float(np.max(X)) < min(xs) - wv - 1 or float(np.min(X)) > max(xs) + wv + 1
                or float(np.max(Z)) < min(zs) - wv - 1 or float(np.min(Z)) > max(zs) + wv + 1):
            return np.zeros(X.shape, dtype=bool)
    PX, PZ = X, Z
    if rule.get("warp") and ("polygon" in rule or "shape" in rule or "region" in rule):
        wv = float(rule["warp"])
        sd = mkseed(cfg.seed, *warp_salt)
        PX = X + wv * fbm(X, Z, sd, wv * 2.5, 4)
        PZ = Z + wv * fbm(X, Z, sd + 99, wv * 2.5, 4)
    if "height_below" in rule:
        m &= ground < rule["height_below"]
    if "height_above" in rule:
        m &= ground > rule["height_above"]
    if "polygon" in rule and m.any():
        m &= point_in_polygon(PX, PZ, rule["polygon"])
    if "shape" in rule and m.any():
        m &= _in_shape(terrain.shape(rule["shape"]), PX, PZ)
    if "region" in rule and m.any():
        regs = getattr(terrain, "regions", None)
        if regs is None:
            raise ValueError(f"regra com region: {rule['region']} mas não há design/regions.yaml")
        m &= point_in_polygon(PX, PZ, regs.by_id(rule["region"]).polygon)
    if "noise" in rule and m.any():
        nz = rule["noise"]
        m &= fbm(X, Z, mkseed(cfg.seed, *noise_salt), float(nz.get("wavelength", 400)),
                 int(nz.get("octaves", 3))) > float(nz.get("above", 0.0))
    return m


def _area_poly(terrain, rule):
    """Polígono que limita a regra (polygon, region ou shape com polygon), ou None."""
    if "polygon" in rule:
        return rule["polygon"]
    if "region" in rule and getattr(terrain, "regions", None) is not None:
        return terrain.regions.by_id(rule["region"]).polygon
    if "shape" in rule and terrain is not None:
        s = terrain.shape(rule["shape"])
        if "polygon" in s:
            return s["polygon"]
    return None


def _in_shape(s, X, Z):
    from .terrain.shapes import dist_to_segments, inside_polygon, _segments
    if "polygon" in s:
        return inside_polygon(X, Z, _segments(s["polygon"], closed=True))
    half = float(s["width"]) / 2
    return dist_to_segments(X, Z, _segments(s["line"]), half + 1) < half * float(s.get("biome_fraction", 0.7))


def box_blur(a: np.ndarray, r: int) -> np.ndarray:
    """Média móvel separável (2 passadas = quase gaussiana), com borda replicada."""
    if r <= 0:
        return a.astype(np.float64)
    out = a.astype(np.float64)
    for _ in range(2):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r + 1, r)
            p = np.pad(out, pad, mode="edge")
            c = np.cumsum(p, axis=axis)
            if axis == 0:
                out = (c[2 * r + 1:, :] - c[:-2 * r - 1, :]) / (2 * r + 1)
            else:
                out = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return out


def encode_detail(amp_blocks: np.ndarray) -> np.ndarray:
    return np.clip(np.round(amp_blocks * DETAIL_SCALE), 0, 255).astype(np.uint8)
