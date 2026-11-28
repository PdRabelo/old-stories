"""Terreno macro a partir de formas em YAML (design/terrain/*.yaml).

Terrain(x, z) devolve a altura do CHÃO (y do bloco do topo) em coordenadas arbitrárias. O raster macro
amostra essa função a cada 16 blocos, um supertile por vez, e cada forma só é avaliada nos supertiles
que ela toca. Formas com `detail: true` também geram um patch em resolução de bloco, porque um penhasco
de 3 blocos não cabe num pixel de 16.

Tudo aqui é só da ferramenta (o Java lê o raster pronto), então pode usar qualquer conta.

Formas (aplicadas na ordem do arquivo; os `continent` são unidos e aplicados na posição do primeiro):
  continent  polygon, falloff, coast {amp, wavelength, octaves}: fora da terra vira fundo do mar
  coast      center, radius, falloff (ilha redonda, do W0)
  hill       center, radius, height
  hills      amp, wavelength, octaves, [polygon, falloff], [ridged]: relevo ondulado por ruído
  range      line, width, peak, character (smooth | jagged), [taper], [seed]: cordilheira
  valley     line, width, depth, [floor], [taper]: abaixa o terreno, nunca abaixo de floor
  plateau    polygon, height, edge, [edge_noise {amp, wavelength}], [cliff, cliff_edges], [detail]
  dunes      polygon, amp, wavelength, [direction (graus), stretch, falloff]: cristas de duna (W7)
  volcano    center, radius, height, crater {radius, depth}, [seed]: cone com cratera (W7)
  abyss      polygon, [edge (4), edge_noise {amp, wavelength, octaves}, step (12)]: abismo até o fundo do
             mundo (W7). Não mexe no raster: vira um item Abyss com a borda irregular já no polígono, e a
             conta fica em heightmodel.py (passo 3b)
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import yaml

from ..core.geom import seg_dist, smoothstep
from ..core.items import Patch
from ..core.noise import fbm, ridged
from ..core.seeds import seed as mkseed
from ..core.world import RASTER_SCALE, SUPERTILE_PX, Rasters, WorldConfig

PATCH_MARGIN = 24   # blocos de patch além da forma
PATCH_FADE = 16     # blocos finais do patch em que o alfa cai até 0
FAR = 1e9


# ---------------------------------------------------------------------------- geometria com culling

def _box_of(X, Z):
    return float(np.min(X)), float(np.min(Z)), float(np.max(X)), float(np.max(Z))


def _grow(b, m):
    return b[0] - m, b[1] - m, b[2] + m, b[3] + m


def _hit(a, b):
    return a[2] >= b[0] and a[0] <= b[2] and a[3] >= b[1] and a[1] <= b[3]


def _segments(pts, closed=False):
    pts = [tuple(map(float, p)) for p in pts]
    segs = list(zip(pts[:-1], pts[1:]))
    if closed:
        segs.append((pts[-1], pts[0]))
    return segs


SUB = 64   # grades grandes são avaliadas em blocos de SUB x SUB pontos (o culling fica mais fino)


def dist_to_segments(X, Z, segs, cap):
    """Menor distância aos segmentos, só olhando os que estão a menos de `cap` da caixa dos pontos."""
    X = np.asarray(X, dtype=np.float64)
    Z = np.asarray(Z, dtype=np.float64)
    if X.ndim == 2 and X.size > 4 * SUB * SUB:
        out = np.empty(X.shape)
        for i in range(0, X.shape[0], SUB):
            for j in range(0, X.shape[1], SUB):
                out[i:i + SUB, j:j + SUB] = dist_to_segments(X[i:i + SUB, j:j + SUB], Z[i:i + SUB, j:j + SUB], segs, cap)
        return out
    box = _grow(_box_of(X, Z), cap)
    best = np.full(np.shape(X), float(cap))
    for (ax, az), (bx, bz) in segs:
        if not _hit((min(ax, bx), min(az, bz), max(ax, bx), max(az, bz)), box):
            continue
        d, _ = seg_dist(X, Z, ax, az, bx, bz)
        best = np.minimum(best, d)
    return best


def inside_polygon(X, Z, segs):
    box = _box_of(X, Z)
    inside = np.zeros(np.shape(X), dtype=bool)
    for (x1, z1), (x2, z2) in segs:
        if z1 == z2 or max(z1, z2) < box[1] or min(z1, z2) > box[3] or max(x1, x2) < box[0]:
            continue
        cond = (z1 > Z) != (z2 > Z)
        xcross = x1 + (Z - z1) * (x2 - x1) / (z2 - z1)
        inside ^= cond & (X < xcross)
    return inside


def signed_dist(X, Z, segs, cap):
    """Positivo dentro do polígono, negativo fora, limitado a +-cap."""
    d = dist_to_segments(X, Z, segs, cap)
    return np.where(inside_polygon(X, Z, segs), d, -d)


def polyline_along(X, Z, pts, cap):
    """Distância à polilinha (limitada a cap) e distância ao longo dela (s) do ponto projetado."""
    segs = _segments(pts)
    lens = [float(np.hypot(b[0] - a[0], b[1] - a[1])) for a, b in segs]
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    box = _grow(_box_of(X, Z), cap)
    best = np.full(np.shape(X), float(cap))
    s = np.zeros(np.shape(X))
    for i, ((ax, az), (bx, bz)) in enumerate(segs):
        if not _hit((min(ax, bx), min(az, bz), max(ax, bx), max(az, bz)), box):
            continue
        d, t = seg_dist(X, Z, ax, az, bx, bz)
        better = d < best
        best = np.where(better, d, best)
        s = np.where(better, cum[i] + t * lens[i], s)
    return best, s, float(cum[-1])


def _poly_box(poly, m=0.0):
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    return min(xs) - m, min(zs) - m, max(xs) + m, max(zs) + m


# ---------------------------------------------------------------------------- formas

class Terrain:
    def __init__(self, cfg: WorldConfig, spec: dict):
        self.cfg = cfg
        self.base = float(spec["base"])
        self.shapes = spec.get("shapes", [])
        self.erosion = spec.get("erosion")
        self.drainage = spec.get("drainage")
        self.lakes_auto = spec.get("lakes")
        for s in self.shapes:
            if s["type"] not in _KINDS:
                raise ValueError(f"forma de terreno desconhecida: {s['type']} ({s.get('id')})")
            s.setdefault("id", f"{s['type']}_{self.shapes.index(s)}")
            s["_seed"] = mkseed(cfg.seed, "shape", s["id"])
            for key in ("polygon",):
                if key in s:
                    s["_segs"] = _segments(s[key], closed=True)
        self.continents = [s for s in self.shapes if s["type"] == "continent"]

    @staticmethod
    def load(cfg: WorldConfig, design: Path) -> "Terrain":
        merged = {"base": 64, "shapes": []}
        for f in sorted((design / "terrain").glob("*.yaml")):
            raw = yaml.safe_load(f.read_text(encoding="utf-8"))
            merged["base"] = raw.get("base", merged["base"])
            merged["shapes"] += raw.get("shapes", [])
            for k in ("erosion", "drainage", "lakes"):
                if k in raw:
                    merged[k] = raw[k]
        return Terrain(cfg, merged)

    def shape(self, sid):
        for s in self.shapes:
            if s["id"] == sid:
                return s
        raise KeyError(sid)

    def __call__(self, x, z):
        x = np.asarray(x, dtype=np.float64)
        z = np.asarray(z, dtype=np.float64)
        X, Z = np.broadcast_arrays(x, z)
        box = _box_of(X, Z)
        h = np.full(X.shape, self.base)
        continents_done = False
        for s in self.shapes:
            kind = s["type"]
            if kind == "continent":
                if not continents_done:
                    h = self._land(h, X, Z, box)
                    continents_done = True
                continue
            b = _bbox(s)
            if b is not None and not _hit(b, box):
                continue
            h = _KINDS[kind](self, s, X, Z, h)
        return h

    # -------------------------------------------------------------- continente (união das terras)
    def _land(self, h, X, Z, box):
        t = np.zeros(X.shape)
        for s in self.continents:
            fall = float(s.get("falloff", 400))
            c = s.get("coast", {})
            amp = float(c.get("amp", 0))
            if not _hit(_poly_box(s["polygon"], fall + amp), box):
                continue
            sd = signed_dist(X, Z, s["_segs"], fall + amp + 1)
            if amp > 0:
                sd = sd + amp * fbm(X, Z, s["_seed"], float(c.get("wavelength", 800)), int(c.get("octaves", 4)))
            t = np.maximum(t, smoothstep(sd / fall))
        floor = float(self.cfg.ocean_floor)
        return floor + (h - floor) * t

    def _coast(self, s, X, Z, h):
        cx, cz = s["center"]
        r = np.hypot(X - cx, Z - cz)
        t = smoothstep((s["radius"] - r) / s["falloff"])
        return self.cfg.ocean_floor + (h - self.cfg.ocean_floor) * t

    def _hill(self, s, X, Z, h):
        cx, cz = s["center"]
        r2 = ((X - cx) ** 2 + (Z - cz) ** 2) / (s["radius"] ** 2)
        return h + s["height"] * np.exp(-3.0 * r2)

    def _hills(self, s, X, Z, h):
        wl = float(s.get("wavelength", 600))
        oct_ = int(s.get("octaves", 4))
        if s.get("ridged"):
            n = ridged(X, Z, s["_seed"], wl, oct_)
        else:
            n = fbm(X, Z, s["_seed"], wl, oct_)
        if s.get("positive"):
            n = (n + 1.0) * 0.5
        add = float(s["amp"]) * n
        if "polygon" in s:
            fall = float(s.get("falloff", 300))
            sd = signed_dist(X, Z, s["_segs"], fall + 1)
            add = add * smoothstep(sd / fall)
        return h + add

    def _range(self, s, X, Z, h):
        half = float(s["width"]) / 2.0
        d, along, total = polyline_along(X, Z, s["line"], half + 1)
        p = np.clip(1.0 - d / half, 0.0, 1.0)
        taper = float(s.get("taper", half))
        ends = smoothstep(np.minimum(along, total - along) / max(taper, 1.0))
        seed = s["_seed"]
        # altura do cume varia ao longo da linha (picos e colos)
        crest = 0.75 + 0.25 * fbm(X, Z, seed + 7, max(half * 1.5, 64.0), 2)
        prof = smoothstep(p)
        if s.get("character", "smooth") == "jagged":
            r = ridged(X, Z, seed, max(half / 2.5, 48.0), 4)
            prof = prof * (0.55 + 0.45 * r) + 0.12 * prof * fbm(X, Z, seed + 3, max(half / 8, 24.0), 3)
            prof = np.maximum(prof, 0.0)
        return h + float(s["peak"]) * prof * ends * crest

    def _valley(self, s, X, Z, h):
        """Abaixa até `depth` blocos, nunca abaixo de `floor` (padrão: nível do mar + 3)."""
        half = float(s["width"]) / 2.0
        d, along, total = polyline_along(X, Z, s["line"], half + 1)
        p = smoothstep(1.0 - d / half)
        if "taper" in s:
            p = p * smoothstep(np.minimum(along, total - along) / max(float(s["taper"]), 1.0))
        floor = float(s.get("floor", self.cfg.sea_level + 3))
        return np.maximum(h - float(s["depth"]) * p, np.minimum(h, floor))

    def _plateau(self, s, X, Z, under):
        width = float(s.get("edge", 32))
        en = s.get("edge_noise", {})
        amp = float(en.get("amp", 0))
        sd = signed_dist(X, Z, s["_segs"], width + amp + 1)
        if amp > 0:
            sd = sd + amp * fbm(X, Z, s["_seed"], float(en.get("wavelength", 200)), int(en.get("octaves", 3)))
        widths = np.full(X.shape, width)
        cliffs = s.get("cliff_edges", [])
        if cliffs:
            dc = np.full(X.shape, FAR)
            for line in cliffs:
                dc = np.minimum(dc, dist_to_segments(X, Z, _segments(line), width + amp + 1))
            # o lado mais próximo decide se é penhasco
            widths = np.where(dc <= np.abs(sd) + 1e-6, float(s.get("cliff", 3)), widths)
        t = np.where(sd > 0, 1.0, smoothstep(1.0 + sd / widths))
        return under + (s["height"] - under) * t

    def _dunes(self, s, X, Z, h):
        """Cristas de duna: ruído com cristas (ridged) esticado na direção do vento."""
        ang = math.radians(float(s.get("direction", 0.0)))
        ca, sa = math.cos(ang), math.sin(ang)
        stretch = float(s.get("stretch", 3.0))
        U = X * ca + Z * sa
        V = (-X * sa + Z * ca) * stretch
        n = ridged(U, V, s["_seed"], float(s.get("wavelength", 300)) * stretch, int(s.get("octaves", 3)))
        add = float(s["amp"]) * n
        fall = float(s.get("falloff", 600))
        sd = signed_dist(X, Z, s["_segs"], fall + 1)
        return h + add * smoothstep(sd / fall)

    def _volcano(self, s, X, Z, h):
        """Cone (perfil côncavo) até `height` acima do terreno, com cratera de `crater.radius` e `crater.depth`."""
        cx, cz = s["center"]
        R = float(s["radius"])
        r = np.hypot(X - cx, Z - cz)
        t = np.clip(1.0 - r / R, 0.0, 1.0)
        cone = float(s["height"]) * t * t * (1.6 - 0.6 * t)
        rough = 0.08 * float(s["height"]) * ridged(X, Z, s["_seed"], max(R / 4.0, 32.0), 3) * t
        cr = s.get("crater", {})
        crr = float(cr.get("radius", R * 0.12))
        crd = float(cr.get("depth", 20))
        peak = float(s["height"]) * (1.0 - crr / R) ** 2 * (1.6 - 0.6 * (1.0 - crr / R))
        inner = smoothstep(1.0 - r / crr)
        top = np.where(r < crr, peak - crd * inner, cone + rough)
        return h + top

    def _abyss(self, s, X, Z, h):
        return h     # o abismo não entra no raster (ver abysses())

    def abysses(self):
        """Itens Abyss: polígono do design com a borda deslocada pela normal (ruído) a cada `step` blocos."""
        from ..core.items import Abyss
        from ..core.noise import fbm as _fbm
        out = []
        for s in self.shapes:
            if s["type"] != "abyss":
                continue
            poly = [tuple(map(float, p)) for p in s["polygon"]]
            en = s.get("edge_noise", {})
            amp = float(en.get("amp", 0))
            step = float(s.get("step", 12))
            # sentido do polígono: normal para fora
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
            sign = 1.0 if area > 0 else -1.0
            pts = []
            for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
                L = math.hypot(bx - ax, bz - az)
                n = max(int(L // step), 1)
                nx, nz = (bz - az) / L * sign, -(bx - ax) / L * sign
                for k in range(n):
                    px, pz = ax + (bx - ax) * k / n, az + (bz - az) * k / n
                    if amp > 0:
                        o = amp * float(_fbm(np.array([px]), np.array([pz]), s["_seed"],
                                             float(en.get("wavelength", 300)), int(en.get("octaves", 4)))[0])
                        px, pz = px + nx * o, pz + nz * o
                    pts.append((round(px, 2), round(pz, 2)))
            out.append(Abyss(id=s["id"], polygon=pts, edge=float(s.get("edge", 4))))
        return out

    # -------------------------------------------------------------- raster e patches
    def rasters_height_float(self) -> np.ndarray:
        """Altura do chão no raster inteiro (float, antes da erosão e da quantização)."""
        rows, cols = self.cfg.grid_shape
        gx, gz = self.cfg.grid_xz()
        out = np.empty((rows, cols), dtype=np.float64)
        for i in range(0, rows, SUPERTILE_PX):
            for j in range(0, cols, SUPERTILE_PX):
                X, Z = np.meshgrid(gx[j:j + SUPERTILE_PX], gz[i:i + SUPERTILE_PX])
                out[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX] = self(X, Z)
        return out

    def rasters_height(self) -> np.ndarray:
        # +1: o raster guarda h (primeiro ar), a função devolve o chão
        return self.cfg.encode_h(self.rasters_height_float() + 1.0)

    def patches(self) -> list[Patch]:
        out = []
        for s in self.shapes:
            if not s.get("detail"):
                continue
            amp = float(s.get("edge_noise", {}).get("amp", 0))
            reach = max(float(s.get("edge", 32)), float(s.get("cliff", 3))) + amp + PATCH_MARGIN
            x0, z0, x1, z1 = _poly_box(s["polygon"], reach)
            x0, z0, x1, z1 = int(np.floor(x0)), int(np.floor(z0)), int(np.ceil(x1)), int(np.ceil(z1))
            bx = np.arange(x0, x1) + 0.5
            bz = np.arange(z0, z1) + 0.5
            X, Z = np.meshgrid(bx, bz)
            heights = self.cfg.decode_h(self.cfg.encode_h(self(X, Z) + 1.0))
            edge = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z))
            alpha = np.round(255 * smoothstep(edge / PATCH_FADE)).astype(np.uint8)
            out.append(Patch(id=s["id"], x0=x0, z0=z0, heights=heights, alpha=alpha))
        return out


def _bbox(s):
    k = s["type"]
    if k == "coast":
        return None   # afeta tudo fora do raio
    if k == "hill":
        cx, cz = s["center"]
        r = s["radius"] * 1.6
        return cx - r, cz - r, cx + r, cz + r
    if k == "hills":
        if "polygon" in s:
            return _poly_box(s["polygon"], 0)
        return None
    if k in ("range", "valley"):
        return _poly_box(s["line"], float(s["width"]) / 2 + 1)
    if k == "plateau":
        return _poly_box(s["polygon"], float(s.get("edge", 32)) + float(s.get("edge_noise", {}).get("amp", 0)) + 1)
    if k == "dunes":
        return _poly_box(s["polygon"], 1)
    if k == "volcano":
        cx, cz = s["center"]
        r = float(s["radius"]) + 1
        return cx - r, cz - r, cx + r, cz + r
    if k == "abyss":
        return _poly_box(s["polygon"], 1)
    return None


_KINDS = {"continent": None, "coast": Terrain._coast, "hill": Terrain._hill, "hills": Terrain._hills,
          "range": Terrain._range, "valley": Terrain._valley, "plateau": Terrain._plateau,
          "dunes": Terrain._dunes, "volcano": Terrain._volcano, "abyss": Terrain._abyss}


def empty_rasters(cfg: WorldConfig) -> Rasters:
    shape = cfg.grid_shape
    return Rasters(height_q=np.zeros(shape, dtype=np.uint16), biome=np.zeros(shape, dtype=np.uint8))
