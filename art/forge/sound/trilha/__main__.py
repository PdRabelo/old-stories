"""A trilha da luta do Campeão Caído (`docs/CAMPEAO_REFORMA.md`, R6). A partir de `art/`:

    python -m forge.sound.trilha baixar             # as gravações da orquestra que faltarem (só a primeira vez)
    python -m forge.sound.trilha fazer [peças]      # toca, mistura e mede; guarda em out/trilha/
    python -m forge.sound.trilha medir [peças]      # o mesmo, com as medidas completas em out/trilha/medidas_<peça>.txt
    python -m forge.sound.trilha avisos             # quanto cada som de golpe passa da música, em out/trilha/medidas_avisos.txt
    python -m forge.sound.trilha pagina             # out/sound/trilha_campeao/index.html
    python -m forge.sound.trilha instalar           # OGG, sounds.json, legendas e a lista de gravações usadas
"""
import sys


def main(argv):
    cmd, resto = (argv[0], argv[1:]) if argv else ("", [])
    if cmd == "baixar":
        from .. import acervo
        from . import orquestra
        acervo.add(orquestra.plano())
    elif cmd in ("fazer", "medir"):
        from . import obra
        obra.fazer(resto, medir=cmd == "medir")
    elif cmd == "avisos":
        from . import combate
        combate.relatorio()
    elif cmd == "pagina":
        from . import pagina
        pagina.main()
    elif cmd == "instalar":
        from . import obra
        obra.instalar()
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
