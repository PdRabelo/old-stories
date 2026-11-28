from forge.pixel.core import Sprite

META = dict(name="Jato d'Água", name_en="Water Jet", kind="skill", out="item/skill_water_jet.png", min_extent=14,
            desc="Ícone de skill (Elementalista, água): jato sob pressão que abre em leque.")


def build():
    s = Sprite("skill_water_jet")
    c = s.c
    s.part("badge", c.rect(1, 1, 14, 14), "0tu", profile="bevel", depth=1.0, cast=False,
           levels=[0.1, 0.75])
    # jato em cone: fino na origem (esquerda, embaixo) e largo na ponta (direita, em cima)
    jet = c.poly([(1.6, 12.0), (2.4, 13.4), (11.8, 9.6), (12.6, 4.0)]) | c.ellipse((11.6, 6.8), (1.7, 2.9))
    s.part("jet", jet, "uvw", depth=1.4, sep="ink", shine=("z", 3, (9, 7)))
    # miolo claro do jato (água sob pressão)
    s.parts[-1].mark(c.capsule((3, 12.2), (10.5, 7.6), 0.4), "w")
    # gotas estourando na frente
    for p in ((13.4, 2.4), (13.6, 11.2), (9.4, 3.4)):
        s.part("drop", c.ellipse(p, 0.6), "wz", profile="flat", sep="ink")
    return s
