"""Gorm, Espírito da Terra. Pedra de Ferro escuro e Terra, musgo de Campo nos ombros, olhos sem branco."""
from forge.npc.core import Skin

META = dict(name="Gorm", title="Espírito da Terra", npc="earth_spirit",
            desc="Espírito da Terra: corpo de pedra, musgo nos ombros e olhos de broto, sem branco.")


def build():
    s = Skin("gorm_earth_spirit")
    # Corpo de pedra: Ferro escuro e Ferro, com grão de ruído para não ficar chapado.
    s.body_shape("hij", 0.45)
    s.noise("all", "all", amount=0.6, seed=7)
    # Rachaduras de Terra no peito e na perna.
    s.stencil("body", "front", """
__a_____
___a____
__aa____
____a___
""", origin=(1, 3))
    s.stencil("right_leg", "front", """
_a_
__a
_a_
""", origin=(1, 4))
    # Musgo de Campo no topo da cabeça.
    s.paint("head", "top", "pqr", 0.4)
    # Camada de fora de pedra: fica uma silhueta pesada, com a mesma textura de grão.
    s.paint("jacket", "all", "hi", 0.3)
    s.noise("jacket", "all", amount=0.8, seed=9)
    s.paint("sleeves", "all", "hi", 0.3)
    # Musgo de Campo nos ombros: vai por cima da pedra, porque a camada de fora cobre o torso e os braços.
    s.paint(["jacket", "sleeves"], "all", "pqrs", 0.5, box=(0, 0, 99, 1))
    # Rosto: olhos de Broto sem branco (dois pixels cada), sobrancelha pesada e boca de fenda.
    s.px("head", "front", [(1, 4), (2, 4), (5, 4), (6, 4)], "s")
    s.px("head", "front", [(1, 3), (2, 3), (5, 3), (6, 3)], "a")
    s.px("head", "front", [(2, 6), (3, 6), (4, 6), (5, 6)], "a")
    return s
