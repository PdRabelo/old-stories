from forge.pixel.core import Sprite

META = dict(name="Projétil Arcano", name_en="Arcane Bolt", kind="skill", out="item/skill_arcane_bolt.png", min_extent=14,
            desc="Ícone de skill (arcana, alvo único): orbe de Véu com um fio de Lume no centro.")


def build():
    s = Sprite("skill_arcane_bolt")
    c = s.c
    s.part("badge", c.rect(1, 1, 14, 14), "0tv", profile="bevel", depth=1.0, cast=False,
           levels=[0.1, 0.75])
    # rastro: triângulo fino na origem (embaixo à esquerda) que se alarga até o orbe
    s.part("trail", c.poly([(2.2, 13.6), (7.4, 8.2), (8.8, 9.6)]), "uvw", profile="flat", sep="ink")
    # orbe único, grande: a forma que se lê a 16 px
    orb = c.ellipse((9.5, 6.5), 3.4)
    s.part("orb", orb, "tuvw", depth=1.6, sep="ink", shine=("w", 1, (8.0, 4.8)))
    # núcleo de Lume (a única cor acesa)
    s.parts[-1].mark(c.ellipse((9.5, 6.5), 1.1), "w")
    return s
