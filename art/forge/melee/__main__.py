"""python -m forge.melee <comando> <família>   (da pasta art/; docs/COMBATE_CORPO_A_CORPO.md 15.2)

  build <família>     cozinha as animações de golpes/<família>.py e escreve
                      src/main/resources/assets/oldstories/player_animations/<família>.json
  revisao <família>   build + a folha de revisão art/forge/out/melee/<família>/index.html (GIFs)
"""
import importlib
import sys

from . import golpe, previa


def main(argv):
    if len(argv) < 2 or argv[0] not in ("build", "revisao"):
        print(__doc__)
        return 1
    cmd, familia = argv[0], argv[1]
    mod = importlib.import_module(f"forge.melee.golpes.{familia}")
    gs = mod.golpes()
    path = golpe.escrever(familia, gs)
    print(f"escrito {path} ({len(gs)} animações)")
    for a in sorted(golpe.AVISOS):
        print("aviso:", a)
    if cmd == "revisao":
        page = previa.revisao(familia, gs, getattr(mod, "NOTAS", ""), itens=getattr(mod, "ITENS", None))
        print(f"folha: {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
