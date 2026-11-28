from forge.pixel.core import Sprite

META = dict(name="Tremor", name_en="Tremor", kind="skill", out="item/skill_tremor.png", min_extent=14,
            desc="Ícone de skill (Elementalista, terra): o chão racha e uma lança de pedra irrompe.")


def build():
    s = Sprite("skill_tremor")
    c = s.c
    s.part("badge", c.rect(1, 1, 14, 14), "0ab", profile="bevel", depth=1.0, cast=False,
           levels=[0.1, 0.75])
    # chão rachado: duas placas que se afastam do centro
    ground = c.rect(2, 12, 13, 12) - c.rect(5, 12, 10, 12)
    s.part("ground", ground, "cd", profile="flat", sep="ink")
    # lança de pedra irrompendo da rachadura: silhueta única e grande
    spike = c.poly([(8.6, 1.6), (11.0, 11.8), (5.2, 11.8)])
    lit = c.halfplane((8.6, 1.6), (8.0, 12))
    s.part("spike", spike, "cde", facets=[(~lit, (-0.8, -0.4, 1.0)), (lit, (0.7, 0.3, 1.0))],
           shine=("f", 1, (7.6, 4)), sep="ink")
    # lascas voando
    for p in ((3.6, 7.2), (12.4, 6.2)):
        s.part("chip", c.ellipse(p, 0.75), "cd", profile="flat", sep="ink")
    return s
