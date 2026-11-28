"""Aldric, Capitão da Guarda. Peitoral de ferro, ombreiras, brasão de ouro e capa curta de Brasa."""
from forge.npc.core import Skin

META = dict(name="Aldric", title="Capitão da Guarda", npc="guard_captain",
            desc="Capitão da Guarda: peitoral de ferro, ombreiras, brasão de ouro e capa curta vermelha.")


def build():
    s = Skin("aldric_captain")
    # Pele tostada e cabelo de ferro grisalho: o cinza frio separa o cabelo da pele a distância.
    s.paint("skin", "all", "abc", 0.9)
    s.hair("ijk", level=0.6, fringe=2, back=6, sides=3)
    # Barba grisalha cobrindo o queixo (antes dos olhos, que são pintados por cima).
    s.paint("head", ["front", "right", "left"], "ijk", 0.6, box=(0, 5, 7, 7))
    s.face_features(eyes="h", white="g", brow="h", mouth="h")
    # Peitoral de ferro: o torso inteiro em aço escuro, com cinto de couro.
    s.paint("body", "all", "hij", 0.6)
    s.band("body", 9, 9, "abc", 0.3)
    # Ombreiras de ferro no topo dos braços; braço de couro até o pulso.
    s.paint("arms", "all", "hij", 0.55, box=(0, 0, 99, 3))
    s.paint("arms", "all", "abc", 0.6, box=(0, 4, 99, 8))
    # Calça de ferro escuro, com barra mais clara na bota.
    s.paint("legs", "all", "hij", 0.35)
    s.band("legs", 9, 11, "hij", 0.1)
    # Brasão de ouro no peito: moldura de Ouro e miolo de Ouro velho.
    s.stencil("body", "front", """
oooo
onno
onno
oooo
""", origin=(2, 3))
    # Capa curta na camada de fora: costas e laterais, Brasa e Chama, com barra de ouro velho.
    s.paint("jacket", ["back", "right", "left"], "lm", 0.5, box=(0, 0, 99, 9))
    s.paint("jacket", ["back", "right", "left"], "n", box=(0, 9, 99, 9))
    return s
