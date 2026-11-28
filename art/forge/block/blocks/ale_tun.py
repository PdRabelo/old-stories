"""Tonel de cerveja: a versão grande do `ale_keg` (ficha art/forge/fichas/item_ale_tun.md). Mesma casa, mesmas
cores e a mesma marca de cevada, num tonel comprido de 2 x 2 x 2 blocos.

Só face floor. O bloco posto é o da FRENTE, À DIREITA de quem olha: a peça cresce 1 bloco para o fundo, 1 para a
esquerda de quem olha e 1 para cima (autoria: x e z de -8 a 24, y de 0 a 32; o eixo do tonel em x = 8).

Limites sem Java de multibloco: as outras 7 casas continuam sendo ar. O contorno só é mirado pela casa do bloco
posto, dá para pôr blocos dentro da peça, e o jogo não testa colisão nas casas em diagonal (o quadrante do fundo,
do lado de fora, pode ser atravessado).
"""
from PIL import Image, ImageDraw

from forge.block import parts as P
from forge.block.pieces import caps, decal
from forge.elements import surface

from .ale_keg import FOAM, HOOP, LID, PEWTER, RIM, STAVE, STAVE_B, TAP_BRASS

META = dict(name="Tonel de cerveja", name_en="Great ale tun", kind="shape", faces=["floor"], k=2, sound="wood",
            collision=True, outline="bounds", collision_box=[1, 0, 0, 31, 32, 32],
            max_colors=48, quantize="lab", texture=128,
            desc="Tonel comprido de cerveja sobre cavalete. Ocupa 2 x 2 x 2 blocos.")

CX, CY = 8.0, 19.5          # eixo do tonel
R = 12.0                    # raio na barriga (com o aro, o topo fica em y = 32)
BULGE = 2.0
Z0, Z1 = -4.0, 24.0         # comprimento 28 px (o ale_keg tem 12)
THICK = 1.5
HOOPS = (-3.5, 0.5, 18.0, 22.0)     # aros com geometria
BANDS = [(6.5, 8.0), (12.0, 13.5)]  # aros pintados na barriga
CRADLES = (1.0, 16.0)
CRADLE_D = 3.0

MARK_N = 32                 # a marca, em texels (16 px)
CENTER_Y = 21.5             # centro da marca na tampa


def mark():
    """Cevada em palha num medalhão verde com filete ocre, desenhada texel a texel."""
    img = Image.new("RGBA", (MARK_N, MARK_N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rim, field = (112, 78, 40, 255), (58, 92, 56, 255)
    straw, shade = (240, 204, 104, 255), (190, 150, 68, 255)
    d.ellipse((3, 1, 28, 26), fill=rim)
    d.ellipse((5, 3, 26, 24), fill=field)
    d.rectangle((15, 8, 16, 22), fill=shade)                     # haste: acaba bem acima da torneira
    d.ellipse((14, 4, 17, 10), fill=straw)                       # grão da ponta
    for y in (10, 14, 18):                                       # três pares de grãos gordos, abertos para cima
        for sg in (-1, 1):
            x = 15 if sg < 0 else 16
            grain = [(x + sg * 2, y + 1), (x + sg * 3, y), (x + sg * 3, y + 1), (x + sg * 4, y),
                     (x + sg * 4, y - 1), (x + sg * 5, y - 1), (x + sg * 2, y), (x + sg * 5, y - 2)]
            d.point(grain, fill=straw)
            d.point([(x + sg, y + 2), (x + sg * 2, y + 2), (x + sg * 3, y + 2), (x + sg * 4, y + 1),
                     (x + sg * 5, y)], fill=shade)
            d.point((x + sg * 6, y - 4), fill=shade)             # pragana
    return img


def tally():
    """Giz: um maço cortado e três riscos soltos."""
    img = Image.new("RGBA", (16, 7), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    chalk = (226, 222, 208, 255)
    for x in (0, 2, 4, 6, 11, 13, 15):
        d.line((x, 0, x, 6), fill=chalk)
    d.line((0, 5, 6, 1), fill=chalk)
    return img


def tun(m):
    rim = P.wood(RIM, "x", wear=0.0)
    iron = P.iron(HOOP, axis="x", marks=0.3)
    side = tuple(caps(P.banded(P.wood(r, "z", contrast=0.24, wear=0.2), BANDS, iron, axis="z"), rim, "z")
                 for r in (STAVE, STAVE_B))
    c = (CX, CY)
    P.staves(m, "root", "stave", center=c, y0=Z0, y1=Z1, r=R, thick=THICK, bulge=BULGE, paint=side, axis="z",
             segments=5)
    for i, z in enumerate(HOOPS):
        r = P.radius_at(m, z, Z0, Z1, R, BULGE, segments=5)
        P.hoop(m, "root", f"hoop{i}", center=c, y=z, r=r, h=1.5, paint=iron, axis="z")
    inner = R - BULGE - THICK
    marca, giz = mark(), tally()
    P.lid(m, "root", "lid", axis="z", a=Z0 + 1.0, r=inner, center=c, ramp=LID, toward=-1,
          deco=lambda p: decal(decal(p, marca, face="north", at=(CX, CENTER_Y, 0.0), wear=0.1, peel=0.08, seed=7),
                               giz, face="north", at=(CX - 3.5, 13.5, 0.0), wear=0.25, peel=0.0, seed=3))
    P.lid(m, "root", "back", axis="z", a=Z1 - 1.0, r=inner, center=c, ramp=LID, toward=+1)
    zf, rr = HOOPS[0], R - BULGE + 0.5
    pts = [(CX + sx, CY + sy) for sx, sy in ((0, rr - 0.25), (-rr + 0.25, 0), (rr - 0.25, 0))]
    P.rivets(m, "root", "rivet", [(x, y, zf) for x, y in pts], face="north",
             paint=surface("metal", HOOP[1:], band=0.4))


def cradle(m):
    """Dois berços de viga que abraçam a barriga, pernas grossas e duas sapatas ao comprido."""
    beam = P.wood(P.WOOD_DARK, "x", wear=0.3)
    leg = P.wood(P.WOOD_DARK, "y", wear=0.25)
    sill = P.wood(P.WOOD_DARK, "z", wear=0.35)
    for i, z in enumerate(CRADLES):
        z2 = z + CRADLE_D
        m.box("root", f"beam{i}", (CX - 12.0, 5.0, z), (CX + 12.0, 9.5, z2), beam)
        for sg, name in ((-1, "w"), (1, "e")):
            for j, (a, b, top) in enumerate(((6.0, 9.0, 11.0), (9.0, 12.0, 14.0))):
                xa, xb = sorted((CX + sg * a, CX + sg * b))
                m.box("root", f"horn{i}{name}{j}", (xa, 9.5, z), (xb, top, z2), beam)
            xa, xb = sorted((CX + sg * 7.5, CX + sg * 11.0))
            m.box("root", f"leg{i}{name}", (xa, 2.0, z + 0.5), (xb, 5.0, z2 - 0.5), leg)
    for sg, name in ((-1, "w"), (1, "e")):
        xa, xb = sorted((CX + sg * 6.5, CX + sg * 12.5))
        m.box("root", f"sill_{name}", (xa, 0.0, -1.0), (xb, 2.0, 22.0), sill)


def tap(m):
    brass = surface("metal", TAP_BRASS, band=0.45, axis=(0, 0, 1))
    zf = Z0 + 1.0
    m.box("root", "tap_plate", (CX - 2.0, 12.0, zf - 0.5), (CX + 2.0, 15.5, zf), brass)
    m.box("root", "tap_pipe", (CX - 1.0, 12.5, -6.5), (CX + 1.0, 14.5, zf - 0.5), brass)
    m.box("root", "tap_spout", (CX - 0.5, 10.5, -6.5), (CX + 0.5, 12.5, -5.5), brass)
    m.box("root", "tap_stem", (CX - 0.5, 14.5, -5.5), (CX + 0.5, 15.5, -4.5), brass)
    m.box("root", "tap_key", (CX - 2.5, 15.5, -5.5), (CX + 2.5, 16.5, -4.5), brass)


def mug(m, name, x, z, y, full=True):
    """Caneca de estanho com alça para +X; `full` = com espuma."""
    pewter = surface("metal", PEWTER, band=0.35, axis=(0, 1, 0), reflection=False)
    dark = surface("metal", PEWTER[:3], band=0.3, reflection=False)

    def box(part, lo, hi, p):
        m.box("root", f"{name}_{part}", (x + lo[0], y + lo[1], z + lo[2]), (x + hi[0], y + hi[1], z + hi[2]), p)
    box("foot", (-2.0, 0.0, -1.75), (2.0, 0.5, 1.75), dark)
    box("body", (-1.5, 0.5, -1.25), (1.5, 3.5, 1.25), pewter)
    box("lip", (-2.0, 3.5, -1.75), (2.0, 4.0, 1.75), dark)
    box("h0", (1.5, 2.5, -0.5), (3.5, 3.0, 0.5), dark)
    box("h1", (3.0, 1.5, -0.5), (3.5, 2.5, 0.5), dark)
    box("h2", (1.5, 1.0, -0.5), (3.5, 1.5, 0.5), dark)
    if full:
        foam = surface("plain", FOAM)
        box("foam", (-1.5, 4.0, -1.25), (1.5, 4.5, 1.25), foam)
        box("foam_top", (-1.0, 4.5, -0.75), (0.5, 5.0, 0.75), foam)
        box("drip", (-1.5, 2.5, -1.75), (-0.5, 3.5, -1.25), foam)


def bench_and_mugs(m):
    """Banco baixo sob a torneira: a caneca enchendo e outra vazia ao lado."""
    top = P.wood(P.WOOD_LIGHT, "x", wear=0.35)
    leg = P.wood(P.WOOD_DARK, "y", wear=0.2)
    m.box("root", "bench_top", (CX - 4.0, 3.0, -8.0), (CX + 11.0, 4.5, -3.5), top)
    for i, x in enumerate((CX - 3.0, CX + 9.0)):
        m.box("root", f"bench_leg{i}", (x, 0.0, -7.5), (x + 1.0, 3.0, -4.0), leg)
    mug(m, "mug", CX, -5.75, 4.5)
    mug(m, "spare", CX + 6.5, -5.75, 4.5, full=False)


def model(m, face, variant):
    cradle(m)
    tun(m)
    tap(m)
    bench_and_mugs(m)
