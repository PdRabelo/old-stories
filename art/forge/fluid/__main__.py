"""python -m forge.fluid build [nome ...|all]     (rodar de dentro de art/)
   python -m forge.fluid install [nome ...|all]   build + escreve por cima da água do jogo

Gera em art/forge/out/fluid/: <textura>.png (a tira de quadros), <textura>_card.png,
<textura>.gif e qa.txt.

O install escreve, para cada textura:
  src/main/resources/assets/minecraft/textures/block/<textura>.png
  src/main/resources/assets/minecraft/textures/block/<textura>.png.mcmeta

É `assets/minecraft` de propósito: a água não é um bloco do mod, é a do jogo. O mod sobrepõe a
textura dela para o mundo inteiro, e a cor de cada bioma continua vindo do worldgen.
"""
from __future__ import annotations

import importlib
import json
import pkgutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from . import preview, qa
from . import fluids as fluids_pkg

OUT = Path(__file__).resolve().parents[1] / "out" / "fluid"
ROOT = Path(__file__).resolve().parents[3]
BLOCKS = ROOT / "src" / "main" / "resources" / "assets" / "minecraft" / "textures" / "block"


def all_names():
    return sorted(m.name for m in pkgutil.iter_modules(fluids_pkg.__path__) if not m.name.startswith("_"))


def load(name):
    mod = importlib.import_module(f"forge.fluid.fluids.{name}")
    importlib.reload(mod)
    return mod


def build(names, gif=True):
    OUT.mkdir(parents=True, exist_ok=True)
    report, ok = [], True
    for name in names:
        mod = load(name)
        for texture, (strip, mcmeta) in mod.build().items():
            err, warn, stats = qa.check(texture, strip, mod.META)
            status = "ERRO" if err else ("aviso" if warn else "ok")
            report.append(f"[{status}] {texture} ({name}) {stats}")
            report += [f"   erro: {e}" for e in err] + [f"   aviso: {w}" for w in warn]
            ok = ok and not err
            Image.fromarray(strip, "RGBA").save(OUT / f"{texture}.png")
            (OUT / f"{texture}.png.mcmeta").write_text(
                json.dumps(mcmeta, indent=2) + "\n", encoding="utf-8")
            preview.card(texture, strip, mod.META, stats).save(OUT / f"{texture}_card.png")
            if gif:
                preview.gif(strip, mod.META, OUT / f"{texture}.gif")
    text = "\n".join(report)
    (OUT / "qa.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return ok


def install(names):
    BLOCKS.mkdir(parents=True, exist_ok=True)
    for name in names:
        for texture in load(name).build():
            src = OUT / f"{texture}.png"
            if not src.exists():
                print(f"pulado: {texture} (sem build)")
                continue
            (BLOCKS / f"{texture}.png").write_bytes(src.read_bytes())
            (BLOCKS / f"{texture}.png.mcmeta").write_text(
                (OUT / f"{texture}.png.mcmeta").read_text(encoding="utf-8"), encoding="utf-8")
            print(f"{texture}: assets/minecraft/textures/block (sobrepõe o jogo)")


def main(argv):
    if not argv or argv[0] not in ("build", "install"):
        print(__doc__)
        return 1
    names = [a for a in argv[1:] if not a.startswith("-")] or ["all"]
    if names == ["all"]:
        names = all_names()
    ok = build(names, gif="--no-gif" not in argv)
    if argv[0] == "install":
        if not ok:
            print("install cancelado: o QA achou erro")
            return 1
        install(names)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
