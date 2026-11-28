"""Thalion, Mestre Arcano. Manto de Véu com capuz, vestes de pergaminho embaixo e barba longa."""
from forge.npc.core import Skin

META = dict(name="Thalion", title="Mestre Arcano", npc="arcane_master",
            desc="Mestre Arcano: manto de Véu com capuz, barba longa escura e uma runa de Lume no peito.")


def build():
    s = Skin("thalion_arcane")
    # Pele pálida e cabelo de Véu profundo: o escuro separa o rosto do cabelo a distância.
    s.paint("skin", "all", "def", 0.5)
    s.hair("tu", level=0.3, fringe=3, back=8, sides=4)
    # A linha da testa, dos dois lados das sobrancelhas, também é cabelo (não pele).
    s.paint("head", "front", "tu", 0.3, box=(0, 3, 1, 3))
    s.paint("head", "front", "tu", 0.3, box=(6, 3, 7, 3))
    # Barba longa: a face de baixo do rosto e as laterais da cabeça, sem faixa de pele entre elas.
    s.paint("head", "front", "tu", 0.4, box=(0, 5, 7, 7))
    s.paint("head", ["right", "left"], "tu", 0.4, box=(0, 4, 7, 7))
    s.face_features(eyes="t", white="y", brow="t")
    # Manto de Véu no torso e nos braços.
    s.paint("body", "all", "tuv", 0.6)
    s.paint("arms", "all", "tuv", 0.6)
    # Vestes de pergaminho: a barra do manto e as pernas, com cinto de madeira.
    s.paint("body", "all", "efg", 0.6, box=(0, 10, 99, 11))
    s.band("body", 9, 9, "abc", 0.3)
    s.paint("legs", "all", "efg", 0.6)
    s.band("legs", 10, 11, "efg", 0.2)
    # Capuz na camada de fora: topo, nuca e laterais de cima; o rosto fica aberto.
    s.paint("hat", ["top", "back"], "tu", 0.5)
    s.paint("hat", ["right", "left"], "tu", 0.5, box=(0, 0, 7, 2))
    s.paint("hat", "front", "tu", 0.5, box=(0, 0, 7, 1))
    # Manto na camada de fora, por cima do torso: ele cai por trás e pelos lados.
    s.paint("jacket", ["back", "right", "left"], "tu", 0.5)
    # Um único detalhe aceso: uma runa de Lume no peito.
    s.px("body", "front", [(3, 4), (4, 5), (3, 6)], "w")
    return s
