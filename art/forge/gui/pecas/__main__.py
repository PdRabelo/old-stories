"""python -m forge.gui.pecas [tela ...]    escreve o pacote em out/gui/pecas/pack e as prévias em docs/referencias/interface/pecas/

Telas: letra, papel, metal, livros, personagem, atributos, teclas, luta, notebook. `instalar` leva o pacote para o mod, sem prévia."""
import json
import sys

from PIL import Image

from forge.gui import rascunho_caderno as R
from forge.gui.boss_bar import ART

from . import corpo, pacote, telas

DOCS = R.OUT / "pecas"


def _posto(P):
    """O corpo 3D do esboço nos lugares do layout."""
    R.PES = tuple(P["pes"])
    R.LUGARES = [tuple(v) for v in pacote.layout()["personagem"]["corpo"].values()]


def _com_modelo(tela, conjunto):
    P = pacote.layout()["personagem"]["modelo"]
    _posto(P)
    return R.modelo(R.ampliar(R.base(tela, -28)), conjunto, -28, 2)


def _notebook():
    """Um notebook de 1366x768, pixel por pixel: a tela sai em escala 1. É o pior caso de tamanho da letra."""
    im = Image.new("RGBA", (1366, 768), (24, 26, 25, 255))
    P = pacote.layout()["personagem"]["modelo"]
    _posto(P)
    t = R.modelo(R.base(telas.personagem(), -28), "escudo", -28, 1, 3)
    fundo = R.fundo().resize((1366, 768), Image.NEAREST)
    im.alpha_composite(fundo)
    im.alpha_composite(t, (203, 114))
    return im


TELAS = {"letra": lambda: R.ampliar(telas.folha_letra()), "papel": lambda: R.ampliar(telas.folha_papel()), "metal": lambda: R.ampliar(telas.folha_metal()),
         "personagem": lambda: _com_modelo(telas.personagem(), "escudo"), "atributos": lambda: _com_modelo(telas.atributos(), "espadao"),
         "teclas": lambda: R.ampliar(telas.teclas()), "luta": lambda: R.ampliar(telas.luta()), "notebook": _notebook,
         "refino": lambda: R.ampliar(telas.refino()),
         "livros": lambda: R.ampliar(telas.folha_livros())}


def confere():
    """A letra tem de cobrir todo caractere dos textos do jogo: o que falta cai na fonte do Minecraft, e destoa."""
    falta = {}
    for lingua in ("pt_br", "en_us"):
        textos = json.loads((ART.parent / f"src/main/resources/assets/oldstories/lang/{lingua}.json").read_text(encoding="utf-8"))
        for chave, s in textos.items():
            for c in s:
                if c not in corpo.CHARS and not c.isspace() and c != "§":
                    falta.setdefault(c, chave)
    print("letra: cobre os textos do jogo" if not falta else f"letra: faltam {len(falta)}: {falta}")


def main():
    print(pacote.escrever(), "peças ->", pacote.PACK)
    confere()
    if sys.argv[1:] == ["instalar"]:
        print("instalado em", pacote.instalar())
        return
    DOCS.mkdir(parents=True, exist_ok=True)
    for nome in sys.argv[1:] or TELAS:
        TELAS[nome]().convert("RGB").save(DOCS / f"{nome}.png", optimize=True)
        print(DOCS / f"{nome}.png")


main()
