"""Bigorna do Reino (ficha art/forge/fichas/item_kingdom_anvil.md): bigorna de ferro preto-azulado, de chifre
longo, sobre um cepo cintado de ferro, com o martelo encostado no cepo.

Só face floor. Referencial: eixo comprido da bigorna em X (chifre para +X, talão para -X), frente para o norte
(-Z): quem olha de frente vê o perfil, com o chifre à esquerda e o martelo à direita. De ponta a ponta o ferro tem
16 px, sem passar do bloco.

Receita: silhueta = cepo redondo de pé alargado, pé de ferro largo, cintura fina e mesa comprida em balanço; ponto
focal = a mesa polida (o único claro frio da peça) e a ponta do chifre; os aros são um ferro quente e gasto, para
não se fundirem com a casca nem com a bigorna.
"""
import numpy as np
from PIL import Image

from forge.block import parts as P
from forge.block.pieces import caps, decal
from forge.elements import surface

META = dict(name="Bigorna do Reino", name_en="Kingdom anvil", kind="shape", faces=["floor"], k=2, sound="metal",
            collision=True, outline="bounds", max_colors=48, quantize="lab",
            desc="Bigorna de ferreiro sobre um cepo cintado de ferro, com o martelo encostado.")

IRON = [(16, 18, 26), (30, 34, 46), (46, 52, 68), (74, 84, 104), (132, 146, 168)]        # preto-azulado
STEEL = [(104, 114, 130), (138, 150, 166), (174, 186, 200), (208, 218, 228), (240, 244, 248)]   # mesa batida
HOOP = [(34, 28, 28), (56, 46, 44), (80, 68, 62), (108, 94, 84), (150, 134, 118)]       # ferro quente, gasto
BARK = [(34, 22, 14), (54, 36, 22), (78, 54, 34), (104, 74, 48), (132, 98, 66)]
CUT = [(70, 44, 24), (100, 66, 38), (132, 92, 54), (162, 120, 74), (188, 148, 98)]      # topo do cepo
HANDLE = [(96, 58, 26), (136, 88, 40), (176, 120, 58), (208, 154, 82), (232, 188, 116)]  # mel

# seção do cepo em degraus: (meia-faixa em z, meia-largura em x), do centro para fora
TRUNK = [(2.5, 6.0), (4.0, 5.0), (5.0, 4.0), (6.0, 2.5)]
HOOP_P = [(3.0, 6.5), (4.5, 5.5), (5.5, 4.5), (6.5, 3.0)]
HOOPS_Y = ((2.5, 3.5), (6.0, 7.0))
TOP = 8.0           # topo do cepo


# rachaduras de secagem do tronco: (face, posição ao longo da face, de y, até y). É o que diz "tora" e não "barril"
SPLITS = (("north", 1.0, 1.5, 8.0), ("south", -1.0, 0.0, 6.0), ("east", 0.5, 3.0, 8.0))


def split(paint):
    """Fenda de 1 texel em zigue-zague, com o lábio de madeira clara de um lado, e queimados no topo do cepo."""
    def fn(c):
        base = paint(c)
        n = np.asarray(c["n"], float)
        rgb = np.asarray(base.rgb, float).copy()
        for face, at, y0, y1 in SPLITS:
            ax = 2 if face in ("north", "south") else 0
            if n[ax] * (-1 if face == "north" else 1) < 0.9:
                continue
            along = c["wx"] if ax == 2 else c["wz"]
            y = c["wy"]
            line = at + np.where((np.floor(y / 2.5).astype(int)) % 2 == 0, 0.0, 0.5)    # quebra pouco: fenda, não buraco
            d = along - line
            inside = (y >= y0) & (y <= y1)
            wide = (y1 - y > 1.5) & (y - y0 > 1.0)                       # afina nas duas pontas
            rgb[inside & (np.abs(d) < 0.2)] = (26, 16, 10)
            rgb[inside & wide & (d > 0.2) & (d < 0.7)] = CUT[1]
        if n[1] > 0.9:                                                   # fagulhas que queimaram o topo
            x, z = c["wx"], c["wz"]
            for bx, bz, r in ((-3.5, -4.0, 1.2), (4.5, -2.5, 0.9), (3.0, 4.5, 1.1), (-5.0, 2.0, 0.7)):
                d = np.hypot(x - bx, z - bz)
                rgb[(d < r) & (c["wy"] >= TOP - 0.01)] *= 0.55
                rgb[(d < 0.4) & (c["wy"] >= TOP - 0.01)] = (22, 14, 10)
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def stump(m):
    iron = P.iron(HOOP, axis="x", marks=0.35)
    P.log(m, "root", "trunk", 0.0, TOP, "y", center=(0.0, 0.0), r=6.0, rings=CUT, profile=TRUNK,
          paint=split(caps(surface("bark", BARK, axis=(0, 1, 0), furrow=0.28),
                           surface("end_grain", CUT, axis=(0, 1, 0), extra=P.rings_field("y", (0.0, 0.0), 6.0),
                                   relief=0.1, period=3.0), "y")))
    for i, (a, b) in enumerate(HOOPS_Y):
        P.log(m, "root", f"hoop{i}", a, b, "y", center=(0.0, 0.0), r=6.5, rings=None, paint=iron, profile=HOOP_P)
    # o pé que alarga: raízes cortadas, de tamanhos diferentes (um aro inteiro lia como um terceiro cinto)
    bark = surface("bark", BARK, axis=(0, 1, 0), furrow=0.28)
    for n, (lo, hi) in enumerate((
            ((0.0, 0.0, -7.0), (2.5, 1.5, -6.0)), ((0.5, 1.5, -6.5), (2.0, 2.0, -6.0)),      # frente
            ((6.0, 0.0, -2.0), (7.5, 1.0, 1.0)), ((6.0, 1.0, -1.5), (6.5, 2.0, 0.0)),        # lado do chifre
            ((-7.5, 0.0, -0.5), (-6.0, 1.0, 2.0)), ((-6.5, 1.0, 0.0), (-6.0, 2.0, 1.5)),     # lado do talão
            ((-2.5, 0.0, 6.0), (0.0, 1.5, 7.5)))):                                           # atrás
        m.box("root", f"root{n}", lo, hi, bark)
    rivet = surface("metal", STEEL[:4], band=0.4, reflection=False)
    for i, (a, b) in enumerate(HOOPS_Y):
        P.rivets(m, "root", f"rivet{i}", [(x, (a + b) / 2, -6.5) for x in (-2.0, 2.0)], face="north", paint=rivet)
        P.rivets(m, "root", f"rivetb{i}", [(x, (a + b) / 2, 6.5) for x in (-2.0, 2.0)], face="south", paint=rivet)


def holes():
    """Furo quadrado (talão) e furo redondo, vistos de cima: 8 x 8 texels."""
    rows = ["........",
            ".###....",
            ".###....",
            ".###....",
            "........",
            ".....##.",
            ".....##.",
            "........"]
    a = np.zeros((8, 8, 4), np.uint8)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                a[j, i] = (14, 14, 20, 255)
    return Image.fromarray(a, "RGBA")


def anvil(m):
    iron = P.iron(IRON, axis="x", marks=0.45)
    side = P.iron(IRON, axis="x", marks=0.25)
    steel = surface("metal", STEEL, band=0.35, axis=(1, 0, 0), reflection=False)
    # pé largo, ombro, cintura fina e a garganta que abre para a mesa
    m.box("root", "base", (-5.0, TOP, -3.5), (5.0, 9.0, 3.5), iron)
    m.box("root", "base_top", (-3.5, 9.0, -3.0), (3.5, 10.0, 3.0), iron)
    m.box("root", "waist", (-2.0, 10.0, -2.0), (2.0, 12.0, 2.0), side)
    m.box("root", "throat", (-3.0, 12.0, -2.5), (3.0, 13.0, 2.5), side)
    # corpo, talão e a chapa da mesa
    m.box("root", "body", (-4.0, 13.0, -3.0), (2.0, 16.0, 3.0), iron)
    m.box("root", "heel", (-8.0, 14.0, -3.0), (-4.0, 16.0, 3.0), iron)
    top = caps(iron, steel, "y")
    m.box("root", "face", (-8.0, 16.0, -3.0), (2.0, 16.5, 3.0),
          decal(top, holes(), face="up", at=(-6.0, 16.5, 0.0), wear=0.0, peel=0.0))
    # chifre: um degrau abaixo da mesa; a barriga sobe em curva até a ponta, que é onde pega a luz
    horn = caps(iron, surface("metal", STEEL[:4], band=0.4, axis=(1, 0, 0), reflection=False), "y")
    for i, (x0, x1, y0, y1, z) in enumerate(((2.0, 3.5, 13.0, 15.5, 2.5), (3.5, 5.0, 13.5, 15.5, 2.0),
                                             (5.0, 6.5, 14.0, 15.5, 1.5), (6.5, 7.5, 14.5, 15.5, 1.0))):
        m.box("root", f"horn{i}", (x0, y0, -z), (x1, y1, z), horn)
    m.box("root", "horn_tip", (7.5, 15.0, -0.5), (8.0, 15.5, 0.5), horn)
    # grampos que prendem o pé da bigorna no cepo
    staple = P.iron(HOOP, axis="y", marks=0.2)
    for s, n in ((-1, "w"), (1, "e")):
        for j, z in enumerate((-2.0, 1.0)):
            xa, xb = sorted((s * 5.0, s * 5.5))
            m.box("root", f"staple_{n}{j}", (xa, TOP, z), (xb, 9.0, z + 1.0), staple)


def hammer(m):
    """Cabeça no chão, na frente do cepo, do lado do talão; o cabo sobe a 45 graus e encosta no aro."""
    head = P.iron(IRON, axis="x", marks=0.3)
    hit = surface("metal", STEEL, band=0.4, axis=(1, 0, 0), reflection=False)
    m.box("root", "ham_head", (-7.0, 0.0, -8.0), (-4.5, 2.5, -6.5), head)
    m.box("root", "ham_peen", (-7.5, 0.5, -7.5), (-7.0, 2.0, -7.0), hit)
    m.box("root", "ham_face", (-4.5, 0.25, -7.75), (-4.0, 2.25, -6.75), hit)
    wood = P.wood(HANDLE, "y", wear=0.3)
    piv = (-5.75, 1.5, -7.25)
    m.box("root", "ham_grip", (-6.25, 1.5, -7.75), (-5.25, 10.5, -6.75), wood, pivot=piv, rot=(0, 0, -45))
    wrap = surface("leather", [(40, 22, 14), (62, 36, 22), (88, 54, 32), (116, 76, 46)])
    m.box("root", "ham_wrap", (-6.5, 8.0, -8.0), (-5.0, 10.0, -6.5), wrap, pivot=piv, rot=(0, 0, -45))


def model(m, face, variant):
    stump(m)
    anvil(m)
    hammer(m)
