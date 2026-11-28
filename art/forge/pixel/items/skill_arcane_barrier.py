from forge.pixel.core import Sprite

META = dict(name="Barreira Arcana", name_en="Arcane Barrier", kind="skill", out="item/skill_arcane_barrier.png", min_extent=14,
            desc="Ícone de skill (arcana, defesa): escudo de porcelana com um botão de Véu no centro.")


def build():
    s = Sprite("skill_arcane_barrier")
    c = s.c
    s.part("badge", c.rect(1, 1, 14, 14), "0tv", profile="bevel", depth=1.0, cast=False,
           levels=[0.1, 0.75])
    # escudo de porcelana: a forma grande e única de um escudo de cabeceira
    shield = c.poly([(3.0, 2.8), (13.0, 2.8), (13.0, 8.0), (8.0, 14.0), (3.0, 8.0)])
    s.part("shield", shield, "xyz", profile="bevel", depth=1.4, sep="ink", shine=("z", 2, (6.0, 5.0)))
    # botão de Véu no centro, com um ponto de Lume
    s.part("boss", c.ellipse((8.0, 7.2), 2.2), "uvw", depth=1.2, sep="ink")
    s.parts[-1].mark(c.ellipse((8.0, 7.2), 0.8), "w")
    return s
