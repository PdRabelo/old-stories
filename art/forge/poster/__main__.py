"""Cartazes de quest.   cd art; python -m forge.poster build

build:   grava em art/forge/out/poster/ as camadas que o jogo usa (pack/), as folhas de prévia e o qa.txt.
install: faz o build e escreve no mod (ver install.py). Rode de novo quando entrar mob novo."""
import json
import shutil
import sys
from pathlib import Path

from . import font, install, portraits, preview, qa
from .compose import fitted
from .icons import ICONES, icone
from .kinds import KINDS
from .paper import LAYOUT, SCRIBBLES, SIZES, badge_plate, blank, paper, scribble, seal

OUT = Path(__file__).resolve().parents[1] / "out/poster"


def pack(root):
    """as camadas soltas, na árvore que irá para assets/oldstories/."""
    if root.exists():
        shutil.rmtree(root)
    tex = root / "textures/poster"
    for sub in ("paper", "icon", "mob", "scribble"):
        (tex / sub).mkdir(parents=True)
    (root / "textures/font").mkdir(parents=True)
    (root / "font").mkdir(parents=True)
    for size in SIZES:
        for kind in KINDS:
            paper(kind, size).save(tex / "paper" / f"{kind}_{size}.png")
        blank(size).save(tex / "paper" / f"blank_{size}.png")
        for ident in ICONES:
            fitted(icone(ident), size).save(tex / "icon" / f"{ident}_{size}.png")
        for mob in portraits.mob_ids():
            if not portraits.weak(mob):            # retrato fraco não vai: o jogo cai no ícone do tipo
                box = portraits.SIZE_LARGE if size == "large" else portraits.SIZE_SMALL
                fitted(portraits.portrait(mob, box), size).save(tex / "mob" / f"{mob}_{size}.png")
        for short in (False, True):
            for i in range(SCRIBBLES):
                scribble(size, i, short).save(tex / "scribble" / f"{size}{'_short' if short else ''}_{i}.png")
    for chars in (2, 3, 4):
        badge_plate(chars).save(tex / f"badge_{chars}.png")
    seal().save(tex / "seal.png")
    font.atlas()[0].save(root / "textures/font/poster.png")
    (root / "font/poster.json").write_text(json.dumps(font.provider(), ensure_ascii=True, indent=2),
                                           encoding="utf-8")
    layout = {"sizes": {k: list(v) for k, v in SIZES.items()}, "scribbles": SCRIBBLES, "layout": LAYOUT,
              "kinds": {k: dict(icon=v["icon"], accent=list(v["accent"]), style=v["style"], seal=v["seal"],
                                title=v["title"], title_en=v["title_en"]) for k, v in KINDS.items()}}
    (root / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2), encoding="utf-8")
    return sum(1 for p in root.rglob("*") if p.is_file())


def main(argv):
    if argv[:1] not in (["build"], ["install"]):
        print(__doc__)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    errors, warnings = qa.run()
    report = [f"{len(errors)} erro(s), {len(warnings)} aviso(s)"] + [f"ERRO  {e}" for e in errors] + \
             [f"aviso {w}" for w in warnings]
    (OUT / "qa.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    if errors:
        return 1
    print(f"pack: {pack(OUT / 'pack')} arquivos")
    for name, make in preview.SHEETS.items():
        make(OUT / f"{name}.png")
        print("prévia", name)
    if argv[0] == "install":
        added = install.install(OUT / "pack")
        print(f"instalado no mod; {len(added)} chave(s) de lang nova(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
