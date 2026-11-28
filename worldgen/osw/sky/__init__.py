"""Céu (W7): ilhas voadoras e abismos desenhados em design/sky/*.yaml.

  noise:    {top: {wavelength, octaves, gain}, under: {...}}  ruído do topo e do fundo das ilhas (vai pro Java)
  islands:  [{id, center, radius, top, depth, dome, rough, under}]  ilhas à mão (erro se encostar no chão)
  fields:   [{id, polygon, spacing, chance, radius: [min, max], aspect: [min, max], top: [min, max],
              depth: [min, max] (x raio), dome: [min, max], rough, under, clearance, gap}]
            grade de `spacing` blocos com no máximo uma ilha por célula, num ponto sorteado pela célula
            (seed do campo e da célula); ilha que encostaria no chão (fundo a menos de `clearance` do
            terreno) ou em outra ilha (menos de `gap` entre as elipses) é descartada.

O abismo é uma forma de terreno (`type: abyss` em design/terrain); a borda irregular é decidida aqui na
ferramenta (polígono denso exportado), o Java só aplica a conta de heightmodel.py.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from ..core.geom import point_in_polygon
from ..core.items import Island
from ..core.seeds import Rng, seed as mkseed
from ..core.skymodel import SkyParams, island_span
from ..core.world import NoiseParams, WorldConfig


@dataclass
class SkyResult:
    islands: list[Island] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def load(design: Path) -> dict:
    merged = {"noise": None, "islands": [], "fields": []}
    folder = design / "sky"
    if not folder.exists():
        return merged
    for f in sorted(folder.glob("*.yaml")):
        raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        if raw.get("noise"):
            merged["noise"] = raw["noise"]
        merged["islands"] += raw.get("islands", [])
        merged["fields"] += raw.get("fields", [])
    return merged


def params(cfg: WorldConfig, spec: dict) -> SkyParams | None:
    if not spec.get("islands") and not spec.get("fields"):
        return None
    n = spec.get("noise") or {}

    def one(key, wl, oc):
        p = n.get(key, {})
        return NoiseParams(mkseed(cfg.seed, "sky", key), float(p.get("wavelength", wl)), int(p.get("octaves", oc)),
                           float(p.get("gain", 0.5)))
    return SkyParams(top=one("top", 36, 3), under=one("under", 18, 2))


def _r2(v):
    return round(float(v), 2)


def _rng_range(rng, r):
    if isinstance(r, (int, float)):
        return float(r)
    return float(r[0]) + (float(r[1]) - float(r[0])) * rng.random()


def _island(spec, iid):
    return Island(id=iid, center=(_r2(spec["center"][0]), _r2(spec["center"][1])),
                  radius=(_r2(spec["radius"][0]), _r2(spec["radius"][1])), top=_r2(spec["top"]),
                  depth=_r2(spec["depth"]), dome=_r2(spec.get("dome", 0)), rough=_r2(spec.get("rough", 0)),
                  under=_r2(spec.get("under", 0)))


def _clearance(isl, sky, ground, n=9):
    """Menor folga entre o fundo da ilha e o chão, numa grade n x n dentro da elipse."""
    cx, cz = isl.center
    rx, rz = isl.radius
    xs = np.floor(cx + np.linspace(-0.9, 0.9, n) * rx).astype(np.int64)
    zs = np.floor(cz + np.linspace(-0.9, 0.9, n) * rz).astype(np.int64)
    X, Z = np.meshgrid(xs, zs)
    bottom, top, inside = island_span(isl, sky, X, Z)
    if not inside.any():
        return 1e9
    g = ground(X[inside], Z[inside])
    return float(np.min(bottom[inside] - g))


def _overlaps(a: Island, b: Island, gap: float) -> bool:
    dx = a.center[0] - b.center[0]
    dz = a.center[1] - b.center[1]
    ra = max(a.radius) + gap
    return math.hypot(dx, dz) < ra + max(b.radius)


def build(cfg: WorldConfig, spec: dict, sky: SkyParams | None, ground, blocked=None) -> SkyResult:
    """ground(x, z) -> chão (arrays int). blocked(x, z) -> bool: lugares, estradas (ilha nunca em cima)."""
    res = SkyResult()
    if sky is None:
        return res
    for s in spec.get("islands", []):
        isl = _island(s, s["id"])
        c = _clearance(isl, sky, ground)
        if c < float(s.get("clearance", 8)):
            res.errors.append(f"ilha {isl.id}: o fundo fica a {c:.0f} blocos do chão (mínimo {s.get('clearance', 8)})")
        res.islands.append(isl)
    for f in spec.get("fields", []):
        fid = f["id"]
        poly = [tuple(map(float, p)) for p in f["polygon"]]
        sp = float(f.get("spacing", 200))
        chance = float(f.get("chance", 0.7))
        clear = float(f.get("clearance", 16))
        gap = float(f.get("gap", 12))
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        i0, i1 = int(math.floor(min(xs) / sp)), int(math.floor(max(xs) / sp))
        j0, j1 = int(math.floor(min(zs) / sp)), int(math.floor(max(zs) / sp))
        made = dropped = 0
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                rng = Rng(cfg.seed, "sky", fid, i, j)
                if not rng.chance(chance):
                    continue
                px = (i + 0.15 + 0.7 * rng.random()) * sp
                pz = (j + 0.15 + 0.7 * rng.random()) * sp
                if not bool(point_in_polygon(np.array([px]), np.array([pz]), poly)[0]):
                    continue
                rmin, rmax = (float(v) for v in f.get("radius", [16, 60]))
                u = rng.random()
                r = rmin + (rmax - rmin) * u * u          # muitas pequenas, poucas grandes
                asp = _rng_range(rng, f.get("aspect", [0.75, 1.3]))
                rx, rz = r * math.sqrt(asp), r / math.sqrt(asp)
                spec_i = {"center": [px, pz], "radius": [rx, rz], "top": _rng_range(rng, f.get("top", [150, 220])),
                          "depth": r * _rng_range(rng, f.get("depth", [0.8, 1.5])),
                          "dome": _rng_range(rng, f.get("dome", [1, 5])), "rough": f.get("rough", 3),
                          "under": f.get("under", 0.3)}
                isl = _island(spec_i, f"{fid}_{i}_{j}")
                if any(_overlaps(isl, o, gap) for o in res.islands):
                    dropped += 1
                    continue
                if blocked is not None and blocked(isl):
                    dropped += 1
                    continue
                if _clearance(isl, sky, ground) < clear:
                    dropped += 1
                    continue
                res.islands.append(isl)
                made += 1
        res.notes.append(f"céu {fid}: {made} ilhas voadoras ({dropped} descartadas por encostar no chão ou em outra)")
    return res
