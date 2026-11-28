"""Configuração do mundo e rasters globais."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from . import seeds
from .noise import to_signed

RASTER_SCALE = 16      # blocos por pixel nos rasters macro
SUPERTILE_PX = 512     # pixels por arquivo de raster (8192 blocos)
REGION = 512           # blocos por arquivo de região (.mca)
HEIGHT_SCALE = 16      # altura gravada em 1/16 de bloco
DETAIL_SCALE = 8       # amplitude do ruído fino gravada em 1/8 de bloco (u8: até 31,9 blocos)


@dataclass(frozen=True)
class NoiseParams:
    """Um fBm do pacote: o mesmo record Noise.Params do Java."""
    seed: int          # sem sinal, 64 bits
    wavelength: float
    octaves: int
    gain: float = 0.5

    def to_json(self):
        return {"seed": to_signed(self.seed), "wavelength": self.wavelength, "octaves": self.octaves,
                "gain": self.gain}


@dataclass
class WorldConfig:
    id: str
    seed: int
    data_version: int
    min_x: int
    min_z: int
    size_x: int
    size_z: int
    sea_level: int
    ocean_floor: int
    min_y: int
    height: int
    detail: NoiseParams = None
    warp: NoiseParams = None
    warp_amp: float = 0.0
    border: dict = field(default_factory=dict)
    deepslate: dict = None     # {bottom, top}: faixa de transição pedra -> ardósia (regra de superfície)

    @staticmethod
    def load(design: Path) -> "WorldConfig":
        raw = yaml.safe_load((design / "world.yaml").read_text(encoding="utf-8"))
        b = raw["bounds"]
        seed = int(raw["seed"])
        d = raw.get("detail", {})
        w = raw.get("biome_warp", {})
        return WorldConfig(id=raw["id"], seed=seed, data_version=int(raw["data_version"]),
                           min_x=b["min_x"], min_z=b["min_z"], size_x=b["size_x"], size_z=b["size_z"],
                           sea_level=raw["sea_level"], ocean_floor=raw["ocean_floor"],
                           min_y=raw["min_y"], height=raw["height"],
                           detail=NoiseParams(seeds.seed(seed, "detail"), float(d.get("wavelength", 64)),
                                              int(d.get("octaves", 0)), float(d.get("gain", 0.5))),
                           warp=NoiseParams(seeds.seed(seed, "biome_warp"), float(w.get("wavelength", 96)),
                                            int(w.get("octaves", 0)), float(w.get("gain", 0.5))),
                           warp_amp=float(w.get("amp", 0.0)),
                           border=raw.get("border", {}), deepslate=raw.get("deepslate"))

    # rasters cobrem os supertiles inteiros que tocam o mundo
    @property
    def tiles_x(self):
        return -(-self.size_x // (RASTER_SCALE * SUPERTILE_PX))

    @property
    def tiles_z(self):
        return -(-self.size_z // (RASTER_SCALE * SUPERTILE_PX))

    @property
    def grid_shape(self):
        return self.tiles_z * SUPERTILE_PX, self.tiles_x * SUPERTILE_PX

    @property
    def max_x(self):
        return self.min_x + self.size_x

    @property
    def max_z(self):
        return self.min_z + self.size_z

    def warp_z_seed(self):
        return (self.warp.seed + 0x632BE59BD9B4E019) & ((1 << 64) - 1)

    def to_json(self):
        return {"id": self.id, "seed": self.seed, "data_version": self.data_version,
                "min_x": self.min_x, "min_z": self.min_z, "size_x": self.size_x, "size_z": self.size_z,
                "sea_level": self.sea_level, "ocean_floor": self.ocean_floor,
                "min_y": self.min_y, "height": self.height,
                "raster_scale": RASTER_SCALE, "supertile_px": SUPERTILE_PX, "region": REGION,
                "height_scale": HEIGHT_SCALE, "detail_scale": DETAIL_SCALE,
                "detail": self.detail.to_json(),
                "biome_warp": {"amp": self.warp_amp, "x": self.warp.to_json(),
                               "z": NoiseParams(self.warp_z_seed(), self.warp.wavelength, self.warp.octaves,
                                                self.warp.gain).to_json()}}

    # codificação da altura: u16 = (h - min_y) * 16
    def encode_h(self, h):
        q = np.round((np.asarray(h, dtype=np.float64) - self.min_y) * HEIGHT_SCALE)
        return np.clip(q, 0, 65535).astype(np.uint16)

    def decode_h(self, q):
        return np.asarray(q, dtype=np.float64) / HEIGHT_SCALE + self.min_y

    def regions(self):
        """Coordenadas (rx, rz) de todos os arquivos .mca dentro do mundo."""
        rx0, rz0 = self.min_x // REGION, self.min_z // REGION
        rx1 = (self.min_x + self.size_x - 1) // REGION
        rz1 = (self.min_z + self.size_z - 1) // REGION
        return [(rx, rz) for rz in range(rz0, rz1 + 1) for rx in range(rx0, rx1 + 1)]

    def grid_xz(self, offset=0.0):
        """Coordenadas de mundo dos pixels do raster (canto + offset)."""
        rows, cols = self.grid_shape
        gx = self.min_x + np.arange(cols) * RASTER_SCALE + offset
        gz = self.min_z + np.arange(rows) * RASTER_SCALE + offset
        return gx.astype(np.float64), gz.astype(np.float64)


@dataclass
class Rasters:
    height_q: np.ndarray   # uint16 [z, x], pixel (i, j) = mundo (min_x + j*16, min_z + i*16)
    biome: np.ndarray      # uint8 [z, x], pixel cobre [min_x + j*16, +16)
    detail: np.ndarray = None   # uint8 [z, x], amplitude do ruído fino em 1/8 de bloco (canto, bilinear)
    cave: np.ndarray = None     # uint8 [z, x], intensidade de caverna 0..255 (canto, bilinear)
    ore: np.ndarray = None      # uint8 [z, x], província de minério (pixel cobre [min_x + j*16, +16)); 255 = nenhuma

    def height_f(self, cfg) -> np.ndarray:
        """Raster de altura decodificado (float), guardado até o raster mudar."""
        key = (id(self.height_q), self.height_q.shape)
        cache = getattr(self, "_hf", None)
        if cache is None or cache[0] != key:
            cache = (key, cfg.decode_h(self.height_q))
            self._hf = cache
        return cache[1]

    def __post_init__(self):
        if self.detail is None:
            self.detail = np.zeros(self.height_q.shape, dtype=np.uint8)
        if self.cave is None:
            self.cave = np.zeros(self.height_q.shape, dtype=np.uint8)
        if self.ore is None:
            self.ore = np.full(self.height_q.shape, 255, dtype=np.uint8)
