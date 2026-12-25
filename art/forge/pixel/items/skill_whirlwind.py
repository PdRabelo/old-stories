"""Redemoinho (V3). Skill de ar do Mago: funil estreito e limpo de fitas de ar, com poeira do chão no pé e folhas girando. Claro e
vazado (o Furacão do Elementalista é nuvem escura). Conteúdo do ícone; a moldura "vento" é outra camada."""
from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import AR, FOLHA, POEIRA, fita

META = dict(name="Redemoinho", name_en="Whirlwind", kind="skill", frame="vento", out="item/skill_whirlwind.png",
            focus=(12, 10), silhouette="funil", desc="Ícone de skill (Mago, ar): redemoinho estreito com folhas e poeira.")

# fitas da frente: caem da esquerda para a direita e afinam nas pontas; cada uma com a sua queda, para não virar mola
FITAS = (([(5.0, 5.6), (8.0, 9.6), (14.6, 11.8), (21.6, 10.8), (26.0, 7.4)], [0.4, 1.3, 2.0, 1.5, 0.5]),
         ([(6.4, 11.4), (9.2, 14.6), (14.6, 16.2), (19.8, 15.2), (22.4, 12.4)], [0.4, 1.1, 1.6, 1.2, 0.4]),
         ([(9.4, 16.8), (12.0, 19.2), (16.0, 19.8), (19.6, 18.0)], [0.4, 1.0, 1.2, 0.4]),
         ([(13.4, 20.6), (15.6, 22.6), (18.8, 22.4), (20.6, 20.6)], [0.4, 1.0, 0.9, 0.4]))


def _shape(c):
    frente = [fita(c, *f) for f in FITAS]
    tras = [fita(c, [(26.0, 7.0), (21.0, 5.0), (12.0, 4.4), (6.6, 5.6)], [0.5, 0.8, 0.8, 0.4])]
    corpo = c.poly([(5.6, 6.2), (12.0, 4.6), (21.0, 5.2), (25.4, 7.4), (21.8, 13.6), (19.4, 18.6), (19.8, 21.4), (19.4, 25.0), (16.6, 25.0), (13.6, 21.4), (9.8, 17.4), (7.0, 12.0)])
    poeira = (c.ellipse((18.0, 25.4), (4.4, 1.7)) | c.ellipse((12.4, 25.8), (2.4, 1.5)) | c.ellipse((23.6, 24.6), (2.3, 1.8))
              | fita(c, [(11.6, 25.4), (8.6, 24.6), (8.0, 22.4), (9.8, 21.4)], [1.1, 0.9, 0.6, 0.3]))
    folhas = [c.poly([(4.4, 17.0), (6.4, 14.8), (8.2, 15.0), (7.4, 17.0), (5.4, 18.2)]), c.poly([(23.4, 16.8), (26.0, 14.6), (27.4, 15.0), (26.4, 17.2), (24.2, 18.4)]),
              c.poly([(16.4, 7.2), (18.6, 6.6), (19.6, 7.8), (17.4, 8.6)])]
    return frente, tras, corpo, poeira, folhas


def silhouettes():
    f, t, corpo, po, fo = _shape(Canvas(32))
    m = po | corpo
    for k in f + t + fo:
        m = m | k
    return {"funil": m}


def build():
    s = Sprite("skill_whirlwind", size=32, color="free", focus=META["focus"], max_colors=24)
    c = s.c
    s.silhouette = silhouettes()["funil"]
    frente, tras, corpo, poeira, folhas = _shape(c)
    s.part("poeira", poeira, POEIRA, profile="round", depth=0.9, z=1, cast=False, bias=-0.1)
    p = s.part("vao", corpo, [(26, 50, 48), (44, 78, 72), (70, 110, 100)], profile="flat", z=0, cast=False, bias=-0.1, outer=None)
    p.mark(Mask(c.X < 14), 1)
    for i, f in enumerate(tras):
        s.part(f"tras{i}", f, AR[1:3], profile="flat", z=2, cast=False, outer=None)
    for i, f in enumerate(frente):
        p = s.part(f"frente{i}", f, AR, profile="flat", z=3 + i * 0.1, cast=False, bias=0.05)
        p.mark(f & ~f.shift(0, 1), 2)
        p.mark(f & ~f.shift(0, -1), -1)
    for i, f in enumerate(folhas):
        p = s.part(f"folha{i}", f, FOLHA, profile="flat", z=6, cast=False)
        p.mark(f & ~f.shift(0, 1), 1)
    return s
