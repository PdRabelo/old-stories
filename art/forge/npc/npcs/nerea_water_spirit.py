"""Nerea, Espírito da Água. Corpo de Véu do profundo ao Cristal, cabelo de água corrente, um fio de Lume no rosto."""
from forge.npc.core import Skin

META = dict(name="Nerea", title="Espírito da Água", npc="water_spirit",
            desc="Espírito da Água: corpo de Véu do profundo ao Cristal, cabelo de água corrente e um fio de Lume.")


def build():
    s = Skin("nerea_water_spirit")
    # Corpo de Véu: profundo embaixo, Cristal em cima (o degradê vem do sombreamento).
    s.paint("skin", "all", "tuv", 0.55)
    s.noise("skin", "all", amount=0.5, seed=4)
    s.paint("body", "all", "tuv", 0.5)
    s.paint("legs", "all", "tuv", 0.5)
    # Cabelo de água corrente: Cristal e Lume, com ruído para as correntes.
    s.hair("vw", level=0.5, fringe=3, back=8, sides=4)
    s.noise("head", ["top", "back"], amount=0.9, seed=5)
    # Rosto: olhos de Véu profundo com branco de Porcelana; boca de Véu.
    s.face_features(eyes="t", white="y", brow=None, mouth="u")
    # Um fio de Lume no rosto, descendo pela bochecha esquerda da figura.
    s.px("head", "front", [(1, 5), (1, 6)], "w")
    # Franja de cristal na camada de fora da cabeça (água escorrendo pela testa).
    s.paint("hat", "front", "vw", 0.5, box=(0, 0, 7, 1))
    return s
