from forge.pixel.core import Sprite

META = dict(name="Poção de vida", kind="item", out="item/potion_life.png",
            desc="Restaura vida aos poucos. Sangue com sombra violeta.")


def build():
    s = Sprite("potion_life")
    c = s.c
    body = c.ellipse((7.5, 10), (4.6, 4.4))
    neck = c.rect(6, 3, 9, 6)
    # vidro vazio: tons frios e escuros, o brilho vem só do reflexo
    s.part("glass", body | neck, "hijx", depth=1.6, z=0)
    s.part("liquid", body, "AlFG", clip=body & c.rect(0, 8, 15, 15), depth=1.8, z=1, cast=False)
    s.part("lip", c.rect(5, 3, 10, 3), "ijx", depth=0.8, z=2)
    s.part("cork", c.rect(6, 1, 9, 2), "bcd", depth=1.0, z=3)
    # reflexo do vidro: traço curvo no alto à esquerda, por cima de tudo
    s.touch(s.c.at((5, 7), (4, 8)), "z")
    s.touch(s.c.at((4, 9)), "y")
    # menisco: primeira linha do líquido mais clara
    s.parts[1].mark(c.rect(0, 8, 15, 8), 1)
    return s
