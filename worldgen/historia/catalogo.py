"""O que existe no mod e na mesa, para conferir referências (H01) e itens obteníveis (H10)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from mesa.distritos import arquivos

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
    profissoes: dict = field(default_factory=dict)   # "smithing" -> "craft" | "gathering" (OFICIOS_FERRARIA 4)
    alugueis: set = field(default_factory=set)       # NPCs que alugam forja: "ferreiro" (forge_rental/<npc>.json)
    fontes_de_item: dict = field(default_factory=dict)  # item -> [onde se obtém]
    lugares: dict = field(default_factory=dict)      # vitrine -> {lugar:<id> | marca:<id>: dict}
    ocupantes: dict = field(default_factory=dict)    # "<vitrine>/<id>" -> dict
    origens: dict = field(default_factory=dict)      # vitrine -> (x, z) do canto noroeste no mundo
    postos: dict = field(default_factory=dict)       # vitrine -> {construcao: {pos, rot, y0, postos}} (postos.json)

    def fonte(self, item, onde):
        self.fontes_de_item.setdefault(item, []).append(onde)

    def lugar_no_mundo(self, vitrine: str, ref: str) -> dict | None:
        """Centro (x, z de mundo), raio e nome de um lugar ou marca da mesa, para o objetivo de chegar."""
        d = self.lugares.get(vitrine, {}).get(ref)
        if d is None:
            return None
        ox, oz = self.origens.get(vitrine, (0, 0))
        if ref.startswith("lugar:"):
            pos = d.get("posicao") or {}
            if "x" not in pos or "z" not in pos:
                return None
            raio = float(d.get("raio", 16))
            return {"x": ox + float(pos["x"]), "z": oz + float(pos["z"]), "radius": raio,
                    "label": str(d.get("nome") or ref.split(":", 1)[1])}
        pts = d.get("pontos") or []
        if not pts:
            return None
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        raio = max(8.0, max(((p[0] - cx) ** 2 + (p[1] - cz) ** 2) ** 0.5 for p in pts)) if len(pts) > 1 else 8.0
        nome = d.get("nome") or (d.get("texto") or "").split(".")[0][:40] or str(d.get("classe") or "").replace("_", " ")
        return {"x": ox + cx, "z": oz + cz, "radius": round(raio, 1), "label": str(nome or ref)}

    def lugar_do_ocupante(self, ref: str) -> tuple[dict | None, str]:
        """Onde o NPC do ocupante `<vitrine>/<id>` fica no mundo: (posição, "") ou (None, por quê).

        A posição é o posto da construção onde ele trabalha (ou mora, se não trabalha em construção), do
        postos.json da vitrine (o último `mesa construir`). O ocupante escolhe o posto com `posto: <nome>`; sem
        isso, vale o primeiro."""
        oc = self.ocupantes.get(ref)
        if oc is None:
            return None, f"o ocupante {ref} não existe"
        vit = ref.split("/", 1)[0]
        cid = None
        for campo in ("trabalha_em", "mora_em"):
            alvo = str(oc.get(campo) or "")
            if alvo.startswith("construcao:"):
                cid = alvo.split(":", 1)[1]
                break
        if cid is None:
            return None, f"o ocupante {ref} não trabalha nem mora numa construção"
        c = self.postos.get(vit, {}).get(cid)
        if c is None:
            return None, (f"a construção {cid} (de {ref}) ainda não está no jogo: falta pôr na mesa e rodar "
                          f"'python -m mesa construir'")
        postos = c.get("postos") or []
        if not postos:
            return None, f"a construção {cid} não tem posto (nem o.posto, nem porta, nem chão andável)"
        nome = oc.get("posto")
        p = next((x for x in postos if x["nome"] == nome), None) if nome else postos[0]
        if p is None:
            return None, f"{ref}: a construção {cid} não tem o posto '{nome}' (tem: {', '.join(x['nome'] for x in postos)})"
        return {"x": p["x"], "y": p["y"], "z": p["z"], "olhar": p["olhar"], "dimensao": "minecraft:overworld",
                "construcao": cid, "posto": p["nome"], "local": p["local"]}, ""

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
            for i in d.get("one_of") or [d.get("item")]:
                c.fonte(_item_id(i), f"drop de {mid}")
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
    for p in sorted((repo / DATA / "profession").glob("*.json")):
        c.profissoes[p.stem] = str(_json(p).get("kind", ""))
    for p in sorted((repo / DATA / "forge_rental").glob("*.json")):
        c.alugueis.add(p.stem)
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
            for p in arquivos(vd, "lugares/*.yaml"):
                d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
                lugares[f"lugar:{d.get('id', p.stem)}"] = d
            for mp in arquivos(vd, "marcas.json"):
                for m in (_json(mp).get("marcas") or []):
                    if isinstance(m, dict) and m.get("id"):
                        lugares[f"marca:{m['id']}"] = m
            c.lugares[vd.name] = lugares
            vy = vd / "vitrine.yaml"
            if vy.exists():
                o = (yaml.safe_load(vy.read_text(encoding="utf-8")) or {}).get("origem_mundo") or {}
                c.origens[vd.name] = (float(o.get("x", 0)), float(o.get("z", 0)))
            pp = vd / "postos.json"
            if pp.exists():
                c.postos[vd.name] = _json(pp).get("construcoes") or {}
            for p in arquivos(vd, "ocupantes/*.yaml"):
                c.ocupantes[f"{vd.name}/{p.stem}"] = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return c
