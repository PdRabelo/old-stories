from forge.pixel.core import Sprite

META = dict(name="Lança de Pedra", name_en="Stone Lance", kind="skill", out="item/skill_stone_lance.png", min_extent=14,
            desc="Ícone de skill (terra, alvo único): lança de pedra em diagonal, com ponta de Ferro.")


def build():
    s = Sprite("skill_stone_lance")
    c = s.c
    s.part("badge", c.rect(1, 1, 14, 14), "0ab", profile="bevel", depth=1.0, cast=False,
           levels=[0.1, 0.75])
    # haste em diagonal, de baixo à esquerda para cima à direita
    s.part("shaft", c.capsule((2.2, 13.4), (9.6, 6.0), 0.75), "abc", depth=0.8, sep="ink")
    # ponta de pedra: um triângulo só, grande, com a face iluminada de cima à esquerda
    head = c.poly([(13.6, 2.4), (7.9, 4.3), (11.3, 7.7)])
    lit = c.halfplane((7.9, 4.3), (13.6, 2.4))
    s.part("head", head, "hijk", facets=[(~lit, (-0.6, 0.5, 1.0)), (lit, (0.6, -0.4, 1.0))],
           sep="ink", shine=("k", 1, (11.0, 4.6)))
    return s
