"""Kit de blocos (design/kit/blocks.json): o contrato com a pipeline de blocos.

Cada entrada: {"id", "shapes": [...], "roles": [...], "color": "#rrggbb" ou chave de art/palette.json, "tags"}.
O validador exige que todo bloco usado por estilos e estradas esteja no kit. A cor serve às prévias.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PALETTE = ROOT / "art" / "palette.json"

# cores aproximadas para blocos fora do kit (só prévia)
FALLBACK = {
    "stone": "#7d7d7d", "cobble": "#6f6f6f", "mossy": "#5f7356", "spruce": "#6b4f2f", "oak": "#a8864f",
    "birch": "#d6cb8c", "dark_oak": "#3f2a16", "terracotta": "#a46a4c", "white": "#e8e8e2", "glass": "#c7e3ec",
    "sand": "#dccf9b", "brick": "#93503f", "prismarine": "#3b6e66", "quartz": "#ebe5de", "deepslate": "#4b4b50",
    "wool": "#d0d0d0", "lantern": "#f6c95c", "torch": "#f6c95c", "bed": "#9c2a2a", "dirt": "#7a5638",
    "gravel": "#857e7a", "grass": "#6f9a44", "log": "#5e3f2c", "planks": "#a8864f", "iron": "#c8c8c8",
    "barrel": "#7a5a35", "chest": "#9a6b2f", "furnace": "#5f5f5f", "anvil": "#3e3e3e", "book": "#6b4a2b",
    "blue": "#3a5fa8", "red": "#9c2a2a", "yellow": "#d8b23a", "green": "#4f7a32", "black": "#2a2a2e",
    "acacia": "#b0603a", "jungle": "#9c6e46", "mangrove": "#7a3230", "cherry": "#e3b3b0", "mud": "#5a4a3c",
    "packed_ice": "#9bb8e8", "snow": "#f2f5f7", "copper": "#c06a4a", "tuff": "#6c6d66", "andesite": "#8a8a8a",
    "granite": "#956754", "diorite": "#bdbdbd", "calcite": "#e0e0dc", "basalt": "#4a4a4e", "blackstone": "#2e2a30",
}


def _palette_colors():
    if not PALETTE.exists():
        return {}
    raw = json.loads(PALETTE.read_text(encoding="utf-8"))
    out = {}
    for ramp in raw.get("ramps", []):
        for c in ramp.get("colors", []):
            out[c["key"]] = c["hex"]
    return out


SHAPE_SUFFIX = {"stairs": "_stairs", "slab": "_slab", "wall": "_wall", "fence": "_fence", "door": "_door",
                "trapdoor": "_trapdoor", "pane": "_pane"}


def shape_ids(block_id: str, shapes) -> list[str]:
    """Ids das formas de um bloco do kit: spruce_planks -> spruce_stairs, stone_bricks -> stone_brick_slab."""
    ns, name = block_id.split(":")
    base = name
    for suf, rep in (("_planks", ""), ("_bricks", "_brick"), ("_tiles", "_tile")):
        if base.endswith(suf):
            base = base[: -len(suf)] + rep
            break
    out = []
    for sh in shapes:
        if sh in SHAPE_SUFFIX:
            out.append(f"{ns}:{base}{SHAPE_SUFFIX[sh]}")
            if sh == "fence":
                out.append(f"{ns}:{base}_fence_gate")
    return out


class Kit:
    def __init__(self, entries: list[dict]):
        self.entries = {e["id"]: e for e in entries}
        for e in entries:
            for sid in shape_ids(e["id"], e.get("shapes", [])):
                self.entries.setdefault(sid, dict(e, id=sid, derived=True))
        pal = _palette_colors()
        self.colors = {}
        for e in entries:
            c = e.get("color", "#888888")
            self.colors[e["id"]] = pal.get(c, c) if not c.startswith("#") else c

    @staticmethod
    def load(design: Path) -> "Kit":
        f = design / "kit" / "blocks.json"
        if not f.exists():
            return Kit([])
        return Kit(json.loads(f.read_text(encoding="utf-8")))

    def __contains__(self, block_id: str) -> bool:
        return block_id in self.entries

    def color(self, block_id: str) -> str:
        if block_id in self.colors:
            return self.colors[block_id]
        # variantes de forma (escada, laje, muro, cerca) herdam a cor do bloco base do kit
        base = block_id
        for suf in ("_stairs", "_slab", "_wall", "_fence_gate", "_fence", "_pane", "_trapdoor", "_door", "_button",
                    "_pressure_plate", "_carpet"):
            if base.endswith(suf):
                base = base[: -len(suf)]
                break
        for cand in (base, base + "s", base + "_planks", base.replace("_brick", "_bricks"), base + "_block"):
            if cand in self.colors:
                return self.colors[cand]
        name = block_id.split(":")[1]
        best = None
        for k, v in FALLBACK.items():
            if k in name and (best is None or len(k) > len(best[0])):
                best = (k, v)
        return best[1] if best else "#999999"


def used_blocks(style: dict) -> set[str]:
    """Todos os ids de bloco citados por um estilo (papéis e variantes)."""
    out = set()

    def add(v):
        if isinstance(v, str) and ":" in v:
            out.add(v)
        elif isinstance(v, list):
            for i in v:
                add(i[0] if isinstance(i, list) else i)
        elif isinstance(v, dict):
            for i in v.values():
                add(i)

    add(style.get("roles", {}))
    for k, v in style.get("variants", {}).items():
        add(k)
        add(v)
    for key in ("door_lamp", "bed_color", "carpet", "table_top"):
        add(style.get(key))
    add((style.get("awning") or {}).get("blocks", []))
    return out
