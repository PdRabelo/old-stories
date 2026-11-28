"""Onde a forja acha os sprites de partícula: os que o módulo da skill pinta agora (`textures()`), os comuns
do motor (`textures.COMMON`) e os já instalados em `assets/<ns>/`. Mesma regra do `FxSprites` (Java):
`"oldstories:veil_spark"` é uma folha (`particles/veil_spark.json`) se ela existir, senão uma textura avulsa
(`textures/particle/veil_spark.png`).
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
ASSETS = ROOT / "src" / "main" / "resources" / "assets"


class Sprites:
    def __init__(self, generated: dict | None = None, world: dict | None = None):
        #  gerados agora: nome -> Image (quadro avulso) ou lista de Images (folha)
        self.generated = generated or {}
        #  texturas fora do atlas de partículas, geradas agora: "fx/mud_pool" -> Image (`world_textures()`)
        self.world = world or {}
        self.missing: set[str] = set()

    def _split(self, sprite):
        ns, _, path = sprite.partition(":") if ":" in sprite else ("minecraft", "", sprite)
        return ns, path

    def frames(self, sprite: str) -> list[str]:
        ns, path = self._split(sprite)
        gen = self.generated.get(path) if ns == "oldstories" else None
        if isinstance(gen, list):
            return [f"{ns}:{path}_{i}" for i in range(len(gen))]
        if gen is not None:
            return [sprite]
        sheet = ASSETS / ns / "particles" / f"{path}.json"
        if sheet.exists():
            return list(json.loads(sheet.read_text(encoding="utf-8"))["textures"])
        return [sprite]

    def texture(self, ident: str) -> Image.Image | None:
        """Textura de decalque: `"oldstories:mud_pool"` -> `textures/fx/mud_pool.png` (gerada agora ou instalada)."""
        ns, path = self._split(ident)
        if ns == "oldstories" and f"fx/{path}" in self.world:
            return self.world[f"fx/{path}"].convert("RGBA")
        png = ASSETS / ns / "textures" / "fx" / f"{path}.png"
        if png.exists():
            return Image.open(png).convert("RGBA")
        self.missing.add(f"{ident} (textures/fx)")
        return None

    def image(self, frame: str) -> Image.Image | None:
        ns, path = self._split(frame)
        if ns == "oldstories":
            if path in self.generated and not isinstance(self.generated[path], list):
                return self.generated[path].convert("RGBA")
            base, _, idx = path.rpartition("_")
            gen = self.generated.get(base)
            if isinstance(gen, list) and idx.isdigit() and int(idx) < len(gen):
                return gen[int(idx)].convert("RGBA")
        png = ASSETS / ns / "textures" / "particle" / f"{path}.png"
        if png.exists():
            return Image.open(png).convert("RGBA")
        self.missing.add(frame)
        return None
