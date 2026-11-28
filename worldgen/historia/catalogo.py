"""O que existe no mod e na mesa, para conferir referências (H01) e itens obteníveis (H10)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DATA = Path("src/main/resources/data/oldstories/oldstories")
ASSETS = Path("src/main/resources/assets/oldstories")
LOOT = Path("src/main/resources/data/oldstories/loot_table")
VITRINES = Path("worldgen/vitrines")


@dataclass
class Catalogo:
    mobs: dict = field(default_factory=dict)        # "oldstories:bandit" -> {"level": 2, "drops": [...]}
    itens: set = field(default_factory=set)          # itens do mod (oldstories:...)
    lojas: dict = field(default_factory=dict)        # "merchant" -> [ids de item vendidos]
    classes: set = field(default_factory=set)        # "mage", "elementalist"
    fontes_de_item: dict = field(default_factory=dict)  # item -> [onde se obtém]
    lugares: dict = field(default_factory=dict)      # vitrine -> {lugar:<id> | marca:<id>: dict}
    ocupantes: dict = field(default_factory=dict)    # "<vitrine>/<id>" -> dict

    def fonte(self, item, onde):
        self.fontes_de_item.setdefault(item, []).append(onde)

    def item_existe(self, item: str) -> bool:
        ns = item.split(":", 1)[0]
        return ns == "minecraft" or item in self.itens


def _json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _item_id(obj) -> str:
    return obj if isinstance(obj, str) else str(obj.get("id", "?"))


def _itens_de_loot(no, out):
    if isinstance(no, dict):
        if no.get("type") in ("minecraft:item", "item") and isinstance(no.get("name"), str):
            out.append(no["name"])
        for v in no.values():
            _itens_de_loot(v, out)
    elif isinstance(no, list):
        for v in no:
            _itens_de_loot(v, out)


def carregar_catalogo(repo: Path) -> Catalogo:
    repo = Path(repo)
    c = Catalogo()
    for p in sorted((repo / DATA / "mob").glob("*.json")):
        j = _json(p)
        mid = f"oldstories:{p.stem}"
        c.mobs[mid] = {"level": j.get("level", 1), "drops": j.get("drops", [])}
        for d in j.get("drops", []):
            c.fonte(_item_id(d.get("item")), f"drop de {mid}")
    for p in sorted((repo / ASSETS / "models" / "item").glob("*.json")):
        c.itens.add(f"oldstories:{p.stem}")
    for p in sorted((repo / ASSETS / "items").glob("*.json")) if (repo / ASSETS / "items").is_dir() else []:
        c.itens.add(f"oldstories:{p.stem}")
    for p in sorted((repo / DATA / "shop").glob("*.json")):
        j = _json(p)
        vendidos = [_item_id(b.get("item")) for b in j.get("buy", [])]
        c.lojas[p.stem] = vendidos
        for i in vendidos:
            c.fonte(i, f"loja {p.stem}")
    for p in sorted((repo / DATA / "class").glob("*.json")):
        c.classes.add(p.stem)
    for p in sorted((repo / DATA / "harvest_node").glob("*.json")):
        j = _json(p)
        lt = j.get("loot_table", "")
        if ":" in lt:
            ns, path = lt.split(":", 1)
            lp = repo / "src/main/resources/data" / ns / "loot_table" / f"{path}.json"
            if lp.exists():
                out = []
                _itens_de_loot(_json(lp), out)
                for i in out:
                    c.fonte(i, f"coleta {p.stem}")
    vit = repo / VITRINES
    if vit.is_dir():
        for vd in sorted(x for x in vit.iterdir() if x.is_dir()):
            lugares = {}
            for p in sorted((vd / "lugares").glob("*.yaml")):
                d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
                lugares[f"lugar:{d.get('id', p.stem)}"] = d
            mp = vd / "marcas.json"
            if mp.exists():
                for m in (_json(mp).get("marcas") or []):
                    if isinstance(m, dict) and m.get("id"):
                        lugares[f"marca:{m['id']}"] = m
            c.lugares[vd.name] = lugares
            for p in sorted((vd / "ocupantes").glob("*.yaml")):
                c.ocupantes[f"{vd.name}/{p.stem}"] = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return c
