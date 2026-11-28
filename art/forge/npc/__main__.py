"""python -m forge.npc build [nome ...|all]     (rodar de dentro de art/)
   python -m forge.npc install [nome ...|all]   build + copia a skin e aponta o JSON do NPC

Gera em art/forge/out/npc/: <nome>.png (a skin), <nome>.txt (grade de chaves), <nome>_card.png
(quatro vistas, pose de conversa e o mapa da skin), overview.png e qa.txt.

O install escreve:
  assets/oldstories/textures/entity/npc/<nome>.png
  data/oldstories/oldstories/npc/<id>.json  -> campo "texture" apontando para a skin
(o resto do JSON do NPC - nome, título, diálogo - não é tocado; se o arquivo não existir, é criado
com o nome e o título do META).
"""
from __future__ import annotations

import importlib
import json
import pkgutil
import sys
from pathlib import Path

from . import npcs as npcs_pkg
from . import preview, qa

OUT = Path(__file__).resolve().parents[1] / "out" / "npc"
ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src" / "main" / "resources" / "assets" / "oldstories"
NPC_DATA = ROOT / "src" / "main" / "resources" / "data" / "oldstories" / "oldstories" / "npc"


def all_names():
    return sorted(m.name for m in pkgutil.iter_modules(npcs_pkg.__path__) if not m.name.startswith("_"))


def load(name):
    mod = importlib.import_module(f"forge.npc.npcs.{name}")
    importlib.reload(mod)
    return mod


def build(names):
    OUT.mkdir(parents=True, exist_ok=True)
    report, items = [], []
    for name in names:
        mod = load(name)
        skin = mod.build()
        skin.bake()
        img = skin.image()
        img.save(OUT / f"{name}.png")
        (OUT / f"{name}.txt").write_text(skin.grid_text() + "\n", encoding="utf-8")
        err, warn, stats = qa.check(skin, mod.META)
        status = "ERRO" if err else ("aviso" if warn else "ok")
        report.append(f"[{status}] {name} {stats}")
        report += [f"   erro: {e}" for e in err] + [f"   aviso: {w}" for w in warn]
        preview.card(name, img, mod.META.get("name", name)).save(OUT / f"{name}_card.png")
        items.append((name, img))
    if items:
        preview.overview(items).save(OUT / "overview.png")
    text = "\n".join(report)
    (OUT / "qa.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return items


def install(names):
    import shutil
    for name in names:
        meta = load(name).META
        src = OUT / f"{name}.png"
        if not src.exists():
            print(f"pulado: {name} (sem build)")
            continue
        dst = ASSETS / "textures" / "entity" / "npc" / f"{name}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        line = f"{name}: textures/entity/npc/{name}.png"
        npc_id = meta.get("npc")
        if npc_id:
            path = NPC_DATA / f"{npc_id}.json"
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            data.setdefault("name", meta.get("name", npc_id))
            if meta.get("title"):
                data.setdefault("title", meta["title"])
            data["texture"] = f"oldstories:textures/entity/npc/{name}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            line += f" + npc/{npc_id}.json"
        print(line)


def main(argv):
    if not argv or argv[0] not in ("build", "install"):
        print(__doc__)
        return 1
    names = argv[1:] or ["all"]
    if names == ["all"]:
        names = all_names()
    build(names)
    if argv[0] == "install":
        install(names)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
