"""Terras e culturas (W7): design/regions.yaml.

  regions: [{id, name, culture, status (nucleo | futuro), color, styles: [estilos aceitos], polygon}]

É o mapa macro de quem mora onde. Serve ao validador (lugar com estilo que a cultura da terra não usa
vira aviso), às regras de bioma (`region: <id>` numa regra do mapa de biomas) e ao visualizador (camada
"terras"). Não vai para o pacote: o mod não precisa saber de cultura para gerar blocos.
A primeira terra da lista que contém o ponto vence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from .core.geom import point_in_polygon


@dataclass
class Region:
    id: str
    name: str
    culture: str
    status: str
    color: str
    styles: list[str]
    polygon: list[tuple[float, float]]


@dataclass
class Regions:
    list: list[Region] = field(default_factory=list)

    @staticmethod
    def load(design: Path) -> "Regions":
        f = design / "regions.yaml"
        if not f.exists():
            return Regions()
        raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        out = []
        for r in raw.get("regions", []):
            out.append(Region(id=r["id"], name=r.get("name", r["id"]), culture=r.get("culture", ""),
                              status=r.get("status", "futuro"), color=r.get("color", "#888888"),
                              styles=list(r.get("styles", [])),
                              polygon=[(float(x), float(z)) for x, z in r["polygon"]]))
        return Regions(out)

    def by_id(self, rid: str) -> Region:
        for r in self.list:
            if r.id == rid:
                return r
        raise KeyError(f"terra desconhecida: {rid}")

    def index_at(self, X, Z) -> np.ndarray:
        """Índice da terra em cada ponto (-1 = nenhuma)."""
        X = np.asarray(X, dtype=np.float64)
        Z = np.asarray(Z, dtype=np.float64)
        out = np.full(X.shape, -1, dtype=np.int64)
        for k, r in enumerate(self.list):
            m = (out < 0) & point_in_polygon(X, Z, r.polygon)
            out[m] = k
        return out

    def at(self, x: float, z: float) -> Region | None:
        k = int(self.index_at(np.array([x]), np.array([z]))[0])
        return self.list[k] if k >= 0 else None
