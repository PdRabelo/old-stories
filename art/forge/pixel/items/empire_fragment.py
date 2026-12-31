"""Fragmento do Império (docs/REFINO.md 3; ficha art/forge/fichas/item_empire_fragment.md): o canto de uma laje do Antigo Império, com o
pedaço de um aro de bronze embutido. O estranho é a quebra: clara e viva, como se tivesse partido hoje, porque o que o Império fez não
muda. Investimento: raro, sem brilho e sem cristal. Ponto focal: onde o aro de bronze é cortado pela quebra."""
from forge.pixel.core import Canvas, Sprite

META = dict(name="Fragmento do Império", name_en="Empire Fragment", kind="item", out="item/empire_fragment.png", focus=(19, 17),
            silhouette="canto", stack=16, compare=["brick", "quartz"],
            desc="O tempo não gasta esta pedra. Posta no fogo com uma arma, a arma sai como entrou, e a pedra vira pó.")

STONE = [(62, 64, 74), (92, 95, 104), (124, 127, 134), (156, 158, 160), (186, 187, 184), (212, 212, 206)]
SIDE = [(44, 46, 56), (62, 65, 75), (84, 87, 96)]
BREAK = [(150, 146, 140), (196, 192, 184), (232, 229, 220), (248, 246, 240)]
BRONZE = [(70, 42, 26), (118, 76, 40), (168, 118, 60), (214, 168, 94), (244, 214, 146)]
# a laje de frente, o canto inteiro no alto à esquerda, a quebra em degraus do alto à direita até embaixo
FACE = [(4.6, 5.8), (21.4, 3.4), (20.0, 8.6), (24.4, 11.6), (20.6, 16.2), (22.8, 20.6), (15.4, 22.6), (13.0, 26.2), (6.2, 25.0)]
RIM = [(21.4, 3.4), (20.0, 8.6), (24.4, 11.6), (20.6, 16.2), (22.8, 20.6), (15.4, 22.6), (13.0, 26.2),
       (15.2, 28.8), (18.0, 25.4), (26.4, 23.0), (24.2, 17.4), (28.2, 12.4), (23.6, 8.4), (24.6, 4.6)]
FOOT = [(6.2, 25.0), (13.0, 26.2), (15.2, 28.8), (7.8, 27.8)]


def silhouettes():
    c = Canvas(32)
    return {"canto": c.poly(FACE) | c.poly(RIM) | c.poly(FOOT), "laje": c.poly(FACE)}


def build():
    s = Sprite("empire_fragment", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    face, rim, foot = c.poly(FACE), c.poly(RIM), c.poly(FOOT)
    s.part("foot", foot, SIDE, material="plain", normal=(0.0, 0.9, 0.5), z=0)
    b = s.part("break", rim, BREAK, material="crystal", core=0.0, z=1, sep="dark",
               facets=[(c.rect(0, 0, 31, 9), (0.5, -0.5, 0.9)), (c.rect(0, 10, 31, 16), (0.75, 0.2, 0.7)), (c.rect(0, 17, 31, 31), (0.3, 0.7, 0.8))])
    b.mark(c.path([(22.6, 9.2), (26.0, 11.8)], 0.6), 1)
    f = s.part("face", face, STONE, material="stone", profile="bevel", depth=1.2, z=2)
    f.mark(c.path([(7.0, 21.0), (10.6, 23.2)], 1.1) & face, -1)
    # a moldura entalhada que acompanha o canto inteiro
    frame = c.path([(8.0, 24.0), (7.2, 8.4), (19.4, 6.6)], 0.45) & face
    s.touch(frame, STONE[1])
    s.touch(frame.shift(1, 1) & face - frame, STONE[5])
    # o aro de bronze: um arco de círculo que a quebra interrompe
    ring = (c.ellipse((20.5, 21.0), 11.4) - c.ellipse((20.5, 21.0), 8.8)) & face - c.poly([(0, 24), (32, 24), (32, 32), (0, 32)])
    s.touch(ring.grow() & face - ring, STONE[0])
    s.part("ring", ring, BRONZE, material="metal", band=0.4, z=3, sep=None)
    inner = c.ellipse((20.5, 21.0), 4.6) & face
    s.touch(inner - (c.ellipse((20.5, 21.0), 3.2) & face), STONE[1])
    s.touch(c.at((18, 10), (19, 10)) & ring, BRONZE[4])
    return s
