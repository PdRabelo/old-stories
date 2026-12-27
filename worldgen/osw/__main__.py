"""osw: linha de comando da ferramenta de mundo. Rodar de dentro de worldgen/:

  python -m osw validate
  python -m osw preview world
  python -m osw export --world ../run-server/world
  python -m osw regen  --world ../run-server/world [--all]
  python -m osw datapack
  python -m osw diff   --world ../run-server/world
  python -m osw --design examples/w0 validate     (outro design)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # worldgen/
DESIGN = ROOT / "design"
OUT = ROOT / "out"
MOD_RESOURCES = ROOT.parent / "src" / "worldgen" / "resources"


def _build(design: Path):
    from .pipeline import build
    return build(design)


def _validate(world) -> bool:
    from .validate import run
    errors = run(world)
    for n in world.notes:
        print(f"nota: {n}")
    for e in errors:
        print(f"ERRO: {e}")
    if not errors:
        print("validação ok")
    return not errors


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(prog="osw", description="Old Stories Worldgen")
    ap.add_argument("--design", type=Path, default=DESIGN, help="pasta do design (padrão: worldgen/design)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate", help="checa o design")
    p = sub.add_parser("preview", help="imagens de revisão")
    p.add_argument("what", choices=["world", "place", "building", "tree", "dungeon"])
    p.add_argument("name", nargs="?", help="id do lugar, estilo/arquétipo da construção ou espécie de árvore")
    p.add_argument("--px", type=int, default=2048, help="resolução das camadas do visualizador")
    p = sub.add_parser("export", help="escreve o pacote de mundo no save")
    p.add_argument("--world", required=True, type=Path, help="pasta do save (onde fica level.dat)")
    p = sub.add_parser("regen", help="apaga as regiões que mudaram (servidor desligado)")
    p.add_argument("--world", required=True, type=Path)
    p.add_argument("--all", action="store_true", help="apaga todas as regiões geradas")
    p.add_argument("--descartar-edicoes", action="store_true", help="apaga também onde há edição à mão não recolhida")
    sub.add_parser("datapack", help="escreve os JSONs de worldgen do mod (precisa recompilar)")
    p = sub.add_parser("diff", help="o que muda no save se exportar agora (não escreve nada)")
    p.add_argument("--world", required=True, type=Path)
    args = ap.parse_args(argv)

    if args.cmd == "regen":
        from .regen import EdicaoNaoRecolhida, regen
        try:
            removed = regen(args.world, everything=args.all, descartar=args.descartar_edicoes)
        except EdicaoNaoRecolhida as e:
            print(f"ERRO: {e}")
            return 1
        print(f"{len(removed)} arquivo(s) de região apagado(s)")
        for f in removed:
            print(f"  {f}")
        return 0

    if args.cmd == "preview" and args.what == "tree":
        from .core.world import WorldConfig
        from .preview.iso import tree_sheet
        print(tree_sheet(args.design, args.name, OUT / "preview" / f"tree_{args.name}.png", WorldConfig.load(args.design)))
        return 0

    world = _build(args.design)
    if args.cmd == "validate":
        return 0 if _validate(world) else 1
    if args.cmd == "preview":
        if args.what == "world":
            from .preview import world_png
            from .preview import viewer
            print(world_png(world, OUT / "preview" / "world.png"))
            print(viewer.write(world, OUT / "viewer", px=args.px))
            return 0
        if args.what == "place":
            from .preview.plan import place_png
            print(place_png(world, args.name, OUT / "preview" / f"place_{args.name}.png"))
            return 0
        if args.what == "dungeon":
            from .preview.plan import dungeon_png
            print(dungeon_png(world, args.name, OUT / "preview" / f"dungeon_{args.name}.png"))
            return 0
        if args.what == "building":
            from .preview.iso import building_sheet
            print(building_sheet(args.design, args.name, OUT / "preview" / f"building_{args.name.replace('/', '_')}.png",
                                 world.cfg))
            return 0
    if args.cmd == "diff":
        from .export.diff import diff
        for line in diff(world, args.world):
            print(line)
        return 0
    if args.cmd == "datapack":
        from .export.datapack import write
        changed = write(world, MOD_RESOURCES)
        print(f"{len(changed)} arquivo(s) mudaram em {MOD_RESOURCES}")
        for c in changed:
            print(f"  {c}")
        if changed:
            print("recompile o mod para valer")
        return 0
    if args.cmd == "export":
        if not _validate(world):
            print("export cancelado")
            return 1
        from .export.datapack import files as dp_files
        from .export.package import write
        import json
        stale = [rel for rel, data in dp_files(world).items()
                 if not (MOD_RESOURCES / rel).exists()
                 or (MOD_RESOURCES / rel).read_bytes() != (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")]
        level_dat = args.world / "level.dat"
        if level_dat.exists():
            from .core import nbt
            try:
                dv = nbt.decode(level_dat.read_bytes())["Data"]["DataVersion"].value
                if dv != world.cfg.data_version:
                    print(f"AVISO: o save é DataVersion {dv}, design/world.yaml diz {world.cfg.data_version}. "
                          f"Corrija data_version no world.yaml.")
                else:
                    print(f"DataVersion do save confere ({dv})")
            except Exception as e:  # level.dat estranho não impede o export
                print(f"AVISO: não li o DataVersion do level.dat: {e}")
            from .export.leveldat import update_biomes
            try:
                print(update_biomes(level_dat, [b.id for b in world.biomes.list]))
            except Exception as e:
                print(f"AVISO: não atualizei a lista de biomas do level.dat: {e}")
        changed = write(world, args.world)
        print(f"pacote escrito em {args.world / 'oldstories' / 'worldgen'}")
        print(f"{len(changed)} região(ões) mudaram: {' '.join(changed) if changed else '-'}")
        if changed:
            print("com o servidor desligado: python -m osw regen --world <save>")
        if stale:
            print(f"AVISO: {len(stale)} JSON(s) do mod desatualizados. Rode python -m osw datapack e recompile.")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
