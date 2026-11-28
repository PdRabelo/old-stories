from forge.pixel.core import Sprite

META = dict(name="Cajado do Véu", kind="handheld", grip="shaft", out="item/veil_staff.png",
            desc="Madeira de raiz presa a um Cristal do Véu. Arma de quem estuda a magia arcana.")


def build():
    s = Sprite("veil_staff")
    c = s.c
    axis = ((1.5, 14), (13.5, 2))          # tudo segue a mesma diagonal
    shaft = c.capsule(axis[0], (9.5, 6), 0.75)
    s.part("shaft", shaft, "abcd", depth=1.2)
    s.parts[-1].mark(c.at((4, 11), (6, 9)), -1)   # nós da madeira
    wrap = c.capsule((3.4, 12.6), (4.6, 11.4), 1.3) & c.capsule(axis[0], (9.5, 6), 1.05)
    s.part("wrap", wrap, "Bbc", depth=1.0)
    # cristal: prisma alongado no eixo, ponta afiada; aresta central divide luz e sombra
    gem = c.poly([(14.6, 0.4), (14.2, 3.6), (10.6, 7.6), (8.4, 5.4), (12.4, 1.8)])
    lit = c.halfplane((14.6, 0.4), (9.5, 6.5))
    ridge = c.capsule((14.2, 1.0), (9.6, 6.4), 0.45)
    s.part("crystal", gem, "uvw", facets=[(~lit, (-0.7, -0.7, 1.0)), (lit, (0.6, 0.6, 1.0)), (ridge, (0.05, 0.05, 1.0))],
           shine=("z", 2, (12, 2)))
    # colar de latão na base do cristal (perpendicular à haste)
    collar = c.capsule((7.6, 5.4), (10.2, 8.0), 0.6)
    s.part("collar", collar, "ijk", depth=1.0)
    return s
