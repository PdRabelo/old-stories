"""Lysa, mercadora da Liga Mercante. Linho claro, colete do Arquipélago e bolsa a tiracolo."""
from forge.npc.core import Skin

META = dict(name="Lysa", title="Mercadora", npc="merchant",
            desc="Mercadora do Arquipélago: linho claro, colete azul do mar, fivela de ouro.")


def build():
    s = Skin("lysa_merchant")
    # Pele clara e cabelo quase preto: o rosto precisa separar do cabelo a 10 blocos de distância.
    s.paint("skin", "all", "cde", 1.0)
    s.hair("abc", level=0.08, fringe=3, back=10, sides=5)
    s.face_features(eyes="a", white="g", brow="a", mouth="b")
    # Camisa de linho no tronco e nas mangas.
    s.paint("body", "all", "efg", 0.85)
    s.paint("arms", "all", "efg", 0.75, box=(0, 0, 99, 6))
    s.paint("arms", "all", "cde", 0.95, box=(0, 7, 99, 11))
    # Colete azul do mar por cima, aberto no peito (fica uma faixa de linho no meio).
    s.paint("body", "sides", "tuv", 0.8, box=(0, 2, 7, 11))
    s.paint("body", "front", "efg", 0.8, box=(3, 2, 4, 7))
    s.band("body", 9, 9, "abc", 0.3)
    s.px("body", "front", [(3, 9), (4, 9)], "o")            # fivela de ouro
    s.px("body", "front", [(2, 3), (5, 3)], "n")            # botões
    # Calça e bota.
    s.paint("legs", "all", "abc", 0.4)
    s.band("legs", 9, 11, "abc", 0.1)
    # Camada de fora: tira da bolsa no ombro direito e a bolsa nas costas.
    s.stencil("jacket", "front", """
bb______
_bb_____
__bb____
___b____
""", origin=(0, 1))
    s.stencil("jacket", "back", """
_____bb_
____bb__
_bbbb___
_cccb___
_cccb___
_bbbb___
""", origin=(0, 1))
    s.paint("right_sleeve", "sides", "abc", 0.55, box=(0, 0, 99, 1))   # ombreira de couro
    return s
