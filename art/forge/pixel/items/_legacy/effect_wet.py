from forge.pixel.core import Sprite

META = dict(name="Molhado", kind="effect", size=18, out="mob_effect/wet.png",
            desc="Ícone do efeito Molhado (18x18, como os efeitos do jogo).")


def build():
    s = Sprite("effect_wet", size=18)
    c = s.c
    drop = c.ellipse((8.5, 11.2), (5.0, 4.8)) | c.poly([(8.5, 1.0), (13.2, 10), (3.8, 10)])
    s.part("drop", drop, "tuvw", depth=2.0, shine=("z", 2, (6, 9)))
    # reflexo curvo do lado esquerdo, por cima
    s.touch(c.at((5, 10), (5, 11), (6, 8)), "z")
    return s
