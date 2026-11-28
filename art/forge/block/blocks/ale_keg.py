"""Barril de cerveja da taverna (ficha art/forge/fichas/item_ale_keg.md): tonel gordo de carvalho deitado num
cavalete de vigas, tampa com a marca de cevada, torneira de latão e a caneca num banquinho embaixo.

Só face floor. Referencial: eixo do tonel em Z, tampa para o norte (-Z). O eixo fica em y = 16, então a metade
de cima aparece por cima do balcão e a peça passa meio bloco para cima. A tampa fica recuada (z = -3) para a
torneira e a caneca caberem no bloco.

Receita: silhueta = disco barrigudo erguido sobre o cavalete aberto (vão escuro embaixo); ponto focal = a
torneira de latão (único metal quente) com a espuma da caneca logo abaixo; a marca é verde apagado e palha, mais
calma que o latão.
"""
import numpy as np
from PIL import Image

from forge.block import parts as P
from forge.block.pieces import caps, decal
from forge.elements import surface

META = dict(name="Barril de cerveja", name_en="Ale keg", kind="shape", faces=["floor"], k=2, sound="wood",
            collision=True, outline="bounds",
            max_colors=48, quantize="lab",   # o corte padrão fundia o latão, a espuma e o giz no tom da madeira
            desc="Tonel de cerveja num cavalete, com torneira de latão e caneca.")

STAVE = [(52, 28, 14), (82, 46, 22), (114, 68, 32), (146, 92, 44), (176, 120, 62)]
STAVE_B = [(46, 24, 12), (72, 40, 20), (100, 58, 28), (130, 80, 38), (158, 106, 54)]
RIM = [(26, 16, 10), (42, 26, 16), (60, 38, 22), (80, 52, 30), (102, 68, 40)]
HOOP = [(30, 28, 30), (48, 46, 48), (72, 68, 68), (102, 96, 92), (142, 134, 124)]
LID = [(112, 74, 40), (140, 96, 54), (168, 120, 72), (192, 144, 92), (212, 168, 114)]
TAP_BRASS = [(96, 56, 8), (158, 104, 12), (208, 150, 20), (244, 190, 40), (255, 228, 110)]   # latão polido pela mão
PEWTER = [(62, 62, 66), (96, 96, 100), (132, 130, 130), (170, 166, 160), (206, 200, 190)]
FOAM = [(196, 176, 132), (222, 206, 166), (240, 230, 198), (250, 244, 222)]

CY = 16.0           # eixo do tonel (px)
R = 7.5             # raio na barriga: o aro vai até x = ±8 (passando disso, dois barris lado a lado tremem)
BULGE = 1.0         # quanto as aduelas das pontas entram
Z0, Z1 = -4.0, 8.0  # de frente a fundo (o fundo encosta na parede de trás do bloco)
HOOPS = (-3.5, -0.5, 6.0)  # aros com geometria (início em z, 1 px); mais um pintado em BAND
BAND = (3.0, 4.0)

# marca: 22 x 22 texels (a tampa vista de frente, k=2), centro no eixo do tonel
#   g/G verde garrafa apagado   P/q palha da cevada   c giz   s mancha de cerveja
MARK = [
    "......................",
    "........GGGGGG........",
    "......GGggPPggGG......",
    ".....GgggqPPqgggG.....",
    "....GgPPggqqggPPgG....",
    "....GgqPPgqqgPPqgG....",
    "....GggqqPqqPqqggG....",
    "....GgPPggqqggPPgG....",
    ".....GqPPgqqgPPqG.....",
    "......GqqPqqPqqG......",
    ".......GggqqggG.......",
    "........GGqqGG........",
    "......................",
    "......................",
    "......................",
    "...............c.c.c..",
    "...............c.ccc..",
    "...............ccc.c..",
    "...............c.c.c..",
    "..........ss..........",
    ".........sssss........",
    "..........sss.........",
]
MARK_RGB = {"g": (58, 92, 56), "G": (112, 78, 40), "P": (240, 204, 104), "q": (190, 150, 68), "c": (226, 222, 208),
            "s": (86, 48, 22)}


def mark():
    a = np.zeros((len(MARK), len(MARK[0]), 4), np.uint8)
    for j, row in enumerate(MARK):
        for i, ch in enumerate(row):
            if ch in MARK_RGB:
                a[j, i] = (*MARK_RGB[ch], 255)
    return Image.fromarray(a, "RGBA")


def keg(m):
    rim = P.wood(RIM, "x", wear=0.0)
    iron = P.iron(HOOP, axis="x", marks=0.3)
    side = tuple(caps(P.banded(P.wood(r, "z", contrast=0.24, wear=0.2), [BAND], iron, axis="z"), rim, "z")
                 for r in (STAVE, STAVE_B))
    c = (0.0, CY)
    P.staves(m, "root", "stave", center=c, y0=Z0, y1=Z1, r=R, thick=1.0, bulge=BULGE, paint=side, axis="z")
    for i, z in enumerate(HOOPS):
        r = P.radius_at(m, z, Z0, Z1, R, BULGE)
        P.hoop(m, "root", f"hoop{i}", center=c, y=z, r=r, h=1.0, paint=iron, axis="z")
    inner = R - BULGE - 1.0
    img = mark()
    P.lid(m, "root", "lid", axis="z", a=Z0 + 1.0, r=inner, center=c, ramp=LID, toward=-1,
          deco=lambda p: decal(p, img, face="north", at=(0.0, CY, 0.0), wear=0.1, peel=0.08, seed=7))
    P.lid(m, "root", "back", axis="z", a=Z1 - 1.0, r=inner, center=c, ramp=LID, toward=+1)
    # rebites no aro da frente (em cima e dos lados)
    zf = HOOPS[0]
    rr = R - BULGE + 0.5
    P.rivets(m, "root", "rivet", [(x, y, zf) for x, y in ((-1.5, CY + rr - 0.25), (1.5, CY + rr - 0.25),
                                                          (-rr + 0.25, CY), (rr - 0.25, CY))],
             face="north", paint=surface("metal", HOOP[1:], band=0.4))


def cradle(m):
    """Cavalete: dois berços de viga que abraçam a barriga, pernas grossas e duas sapatas ao comprido."""
    beam = P.wood(P.WOOD_DARK, "x", wear=0.3)
    leg = P.wood(P.WOOD_DARK, "y", wear=0.25)
    sill = P.wood(P.WOOD_DARK, "z", wear=0.35)
    for i, z in enumerate((-2.5, 4.5)):
        z2 = z + 2.5
        m.box("root", f"beam{i}", (-7.5, 5.5, z), (7.5, 9.0, z2), beam)
        for s, name in ((-1, "w"), (1, "e")):
            for j, (x_in, x_out, top) in enumerate(((3.5, 5.5, 10.0), (5.5, 7.5, 11.5))):
                xa, xb = sorted((s * x_in, s * x_out))
                m.box("root", f"horn{i}{name}{j}", (xa, 9.0, z), (xb, top, z2), beam)
            xa, xb = sorted((s * 4.0, s * 6.5))
            m.box("root", f"leg{i}{name}", (xa, 1.5, z + 0.5), (xb, 5.5, z2 - 0.5), leg)
    for s, name in ((-1, "w"), (1, "e")):
        xa, xb = sorted((s * 3.5, s * 7.0))
        m.box("root", f"sill_{name}", (xa, 0.0, -3.5), (xb, 1.5, 8.0), sill)


def tap(m):
    brass = surface("metal", TAP_BRASS, band=0.45, axis=(0, 0, 1))
    zf = Z0 + 1.0                                   # face da tampa
    m.box("root", "tap_plate", (-1.5, 11.0, zf - 0.5), (1.5, 13.5, zf), brass)
    m.box("root", "tap_pipe", (-1.0, 11.5, -6.5), (1.0, 13.0, zf - 0.5), brass)
    m.box("root", "tap_spout", (-0.5, 10.0, -6.5), (0.5, 11.5, -5.5), brass)
    m.box("root", "tap_stem", (-0.5, 13.0, -5.5), (0.5, 13.5, -4.5), brass)
    m.box("root", "tap_key", (-2.0, 13.5, -5.5), (2.0, 14.5, -4.5), brass)


def stool_and_mug(m):
    top = P.wood(P.WOOD_LIGHT, "x", wear=0.35)
    leg = P.wood(P.WOOD_DARK, "y", wear=0.2)
    m.box("root", "stool_top", (-3.0, 2.0, -8.0), (3.0, 3.5, -3.5), top)
    for sg, name in ((-1, "w"), (1, "e")):
        xa, xb = sorted((sg * 1.5, sg * 2.5))
        m.box("root", f"stool_leg_{name}", (xa, 0.0, -7.5), (xb, 2.0, -4.0), leg)
    pewter = surface("metal", PEWTER, band=0.35, axis=(0, 1, 0), reflection=False)
    dark = surface("metal", PEWTER[:3], band=0.3, reflection=False)
    m.box("root", "mug_foot", (-2.0, 3.5, -7.5), (2.0, 4.0, -4.0), dark)
    m.box("root", "mug", (-1.5, 4.0, -7.0), (1.5, 7.0, -4.5), pewter)
    m.box("root", "mug_lip", (-2.0, 7.0, -7.5), (2.0, 7.5, -4.0), dark)
    # alça do lado +X (à esquerda de quem olha de frente)
    m.box("root", "mug_h0", (1.5, 6.0, -6.5), (3.5, 6.5, -5.5), dark)
    m.box("root", "mug_h1", (3.0, 5.0, -6.5), (3.5, 6.0, -5.5), dark)
    m.box("root", "mug_h2", (1.5, 4.5, -6.5), (3.5, 5.0, -5.5), dark)
    foam = surface("plain", FOAM)
    m.box("root", "foam", (-1.5, 7.5, -7.0), (1.5, 8.0, -4.5), foam)
    m.box("root", "foam_top", (-1.0, 8.0, -6.5), (0.5, 8.5, -5.0), foam)
    m.box("root", "foam_drip", (-1.5, 6.0, -7.5), (-0.5, 7.0, -7.0), foam)      # escorrendo da borda


def model(m, face, variant):
    cradle(m)
    keg(m)
    tap(m)
    stool_and_mug(m)
