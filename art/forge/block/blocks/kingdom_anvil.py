"""Bigorna do Reino, "Ponte" (ficha art/forge/fichas/item_kingdom_anvil.md): mesa longa de ferro preto-azulado
sobre dois pés com um vão no meio, em dois cepos de carvalho cintados, com o selo de latão do mestre na frente.

Só face floor. Eixo comprido em X (chifre para +X, talão para -X), frente para o norte (-Z). O ferro vai de x = -12
a 13 (passa 4 a 5 px do bloco de cada lado: collision_box). Os pés e o selo são centrados em C = -1, o centro do pouso
da peça (x -8..6, topo da mesa em y = 16).

Receita: silhueta = dois cepos separados, dois pés de ferro que se juntam numa cintura (o vão), mesa em balanço com
chifre em degraus; ponto focal = o topo da mesa (aço médio com a faixa batida no meio; nunca quase branco, ou a peça
quente some) e o selo, a única cor quente do ferro.
"""
import numpy as np
from PIL import Image

from forge.block import parts as P
from forge.block.pieces import caps, decal
from forge.elements import surface

META = dict(name="Bigorna do Reino", name_en="Kingdom anvil", kind="shape", faces=["floor"], k=2, sound="metal",
            collision=True, outline="bounds", collision_box=[-4, 0, 0, 21, 16, 16], max_colors=96,
            quantize="lab", texture=128,
            desc="Bigorna de mesa longa sobre dois cepos cintados. A peça em obra deita sobre ela.")

# comportamento (AnvilBlock): vai para o oldstories_blocks.json.
# slot: pouso em px do bloco com a frente para o norte (autoria x -1, z 0 = 7, 8); pitch -90 deita o item com a
# frente para cima e yaw -45 alinha a diagonal do desenho com o comprimento (a ponta para o chifre)
META["anvil"] = dict(
    slot=dict(x=7.0, y=16.0, z=8.0, pitch=-90.0, yaw=-45.0, scale=0.7),
    workable="oldstories:anvil_workable",
    hammers="oldstories:forge_hammers",
    strike=dict(sound="minecraft:block.anvil.land", volume=0.35, pitch=[1.5, 1.8], cooldown=8,
                sparks=[dict(particle="minecraft:lava", count=3, spread=3.0, speed=0.0),
                        dict(particle="minecraft:crit", count=10, spread=2.0, speed=0.35)]))

# o FERRO_FORJA do lote de itens da ferraria, um degrau mais escuro nas sombras (a bigorna é a peça grande)
IRON = [(16, 18, 28), (32, 36, 50), (52, 58, 74), (80, 88, 106), (122, 132, 150)]
TABLE = [(54, 60, 76), (76, 84, 102), (98, 108, 126), (124, 134, 152), (158, 168, 184)]   # topo, aço médio
POLISH = np.array((168, 178, 192), float)                                                 # faixa batida
HOOP = [(34, 28, 28), (56, 46, 44), (80, 68, 62), (108, 94, 84), (150, 134, 118)]
BARK = [(34, 22, 14), (54, 36, 22), (78, 54, 34), (104, 74, 48), (132, 98, 66)]
CUT = [(70, 44, 24), (100, 66, 38), (132, 92, 54), (162, 120, 74), (188, 148, 98)]
BRASS = P.BRASS

C = -1.0                          # centro dos pés, do selo e do pouso
STUMP_H = 6.0
STUMPS = (C - 6.0, C + 6.0)       # cx dos dois cepos
# seção esquadrejada com as quinas cortadas: (meia-faixa em z, meia-largura em x)
TRUNK = [(5.0, 4.0), (6.0, 3.0)]
HOOP_P = [(5.5, 4.5), (6.5, 3.5)]
HOOPS_Y = ((3.5, 4.5),)           # um aro só: dois liam como barril


def cracks(paint, spots):
    """Fendas de secagem de 1 texel na frente e atrás dos cepos, com o lábio de madeira clara."""
    def fn(c):
        base = paint(c)
        n = np.asarray(c["n"], float)
        if abs(n[2]) < 0.9:
            return base
        rgb = np.asarray(base.rgb, float).copy()
        x, y = c["wx"], c["wy"]
        for at, y0, y1 in spots:
            d = x - (at + np.where((np.floor(y / 2.0).astype(int)) % 2 == 0, 0.0, 0.5))
            inside = (y >= y0) & (y <= y1)
            rgb[inside & (np.abs(d) < 0.2)] = (26, 16, 10)
            rgb[inside & (y - y0 > 1.0) & (y1 - y > 1.0) & (d > 0.2) & (d < 0.7)] = CUT[1]
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


DENTS = ((-4.75, -0.75), (-2.25, 0.25), (-0.75, -1.75), (1.25, -0.25), (3.75, 0.75), (-6.25, 1.25), (2.75, -1.25))


def table_top(paint):
    """A faixa polida: onde o martelo bate há 20 anos, no meio do comprimento, com a borda irregular."""
    def fn(c):
        base = paint(c)
        rgb = np.asarray(base.rgb, float).copy()
        x, z = c["wx"], c["wz"]
        wob = 0.5 * (((np.floor(x * 1.0).astype(int) * 7) % 3) == 0)
        core = (np.abs(z) < 1.0 + wob * 0.5) & (x > C - 5.5) & (x < C + 5.0)
        edge = (np.abs(z) < 2.0) & (x > C - 6.5) & (x < C + 6.0) & ~core
        rgb[core] = rgb[core] * 0.35 + POLISH * 0.65
        rgb[edge] = rgb[edge] * 0.75 + POLISH * 0.25
        up = np.asarray(c["n"], float)[1] > 0.9
        for dx, dz in DENTS if up else ():
            hit = (np.abs(x - (C + dx)) < 0.3) & (np.abs(z - dz) < 0.3)
            lit = (np.abs(x - (C + dx)) < 0.3) & (np.abs(z - (dz + 0.5)) < 0.3)
            rgb[hit] = rgb[hit] * 0.72
            rgb[lit] = np.minimum(rgb[lit] * 1.1, 255)
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def stumps(m):
    bark = surface("bark", BARK, axis=(0, 1, 0), furrow=0.28)
    hoop = P.iron(HOOP, axis="x", marks=0.3)
    rivet = surface("metal", TABLE, band=0.4, reflection=False)
    for n, cx in enumerate(STUMPS):
        end = surface("end_grain", CUT, axis=(0, 1, 0), extra=P.rings_field("y", (cx, 0.0), 5.0), relief=0.1,
                      period=3.0)
        spots = ((cx - 1.5, 0.0, 4.0), (cx + 2.0, 2.0, 6.0)) if n == 0 else ((cx + 0.5, 1.5, 6.0),)
        P.log(m, "root", f"stump{n}", 0.0, STUMP_H, "y", center=(cx, 0.0), r=6.0, rings=CUT, profile=TRUNK,
              paint=cracks(caps(bark, end, "y"), spots))
        for i, (a, b) in enumerate(HOOPS_Y):
            P.log(m, "root", f"hoop{n}{i}", a, b, "y", center=(cx, 0.0), r=6.5, rings=None, paint=hoop,
                  profile=HOOP_P)
            P.rivets(m, "root", f"riv{n}{i}", [(cx + dx, (a + b) / 2, -6.5) for dx in (-2.0, 2.0)],
                     face="north", paint=rivet)
            P.rivets(m, "root", f"rivb{n}{i}", [(cx + dx, (a + b) / 2, 6.5) for dx in (-2.0, 2.0)],
                     face="south", paint=rivet)
    bark_root = surface("bark", BARK, axis=(0, 1, 0), furrow=0.28)
    for n, (lo, hi) in enumerate((
            ((STUMPS[0] - 3.0, 0.0, -7.0), (STUMPS[0] - 0.5, 1.5, -6.0)),      # frente, cepo do talão
            ((STUMPS[0] - 2.5, 1.5, -6.5), (STUMPS[0] - 1.0, 2.5, -6.0)),
            ((STUMPS[0] - 5.0, 0.0, -1.0), (STUMPS[0] - 4.0, 1.0, 2.0)),       # ponta de fora
            ((STUMPS[1] + 1.0, 0.0, -6.5), (STUMPS[1] + 2.5, 1.0, -6.0)),      # frente, cepo do chifre
            ((STUMPS[1] + 4.0, 0.0, -3.0), (STUMPS[1] + 5.0, 1.5, -0.5)),
            ((STUMPS[1] - 0.5, 0.0, 6.0), (STUMPS[1] + 2.0, 1.5, 7.0)))):      # atrás
        m.box("root", f"root{n}", lo, hi, bark_root)
    # a viga que trava os dois cepos por baixo do vão, com a cavilha atravessada
    wood = P.wood(CUT, "x", wear=0.2)
    m.box("root", "tie", (C - 2.5, 2.0, -1.5), (C + 2.5, 3.5, 1.5), wood)
    m.box("root", "peg", (C - 0.5, 2.5, -2.5), (C + 0.5, 3.0, -1.5), P.wood(BARK, "x"))


def mirrored(m, name, d0, d1, y0, y1, z, paint):
    """Um par de caixas espelhadas em volta de C: |x - C| de d0 a d1."""
    for n, s in enumerate((-1, 1)):
        a, b = sorted((C + s * d0, C + s * d1))
        m.box("root", f"{name}{n}", (a, y0, -z), (b, y1, z), paint)


def anvil(m):
    iron = P.iron(IRON, axis="x", marks=0.45)
    leg = P.iron(IRON, axis="y", marks=0.25)
    top = table_top(surface("metal", TABLE, band=0.3, axis=(1, 0, 0), reflection=False))
    worn = surface("metal", TABLE, band=0.4, axis=(1, 0, 0), reflection=False)
    # os dois pés: sapata, perna que estreita, joelho e o degrau do arco
    mirrored(m, "sole", 2.5, 9.0, STUMP_H, 7.0, 4.5, iron)
    mirrored(m, "ankle", 3.0, 8.0, 7.0, 8.0, 3.5, leg)
    mirrored(m, "shin", 3.5, 7.0, 8.0, 9.5, 2.5, leg)
    mirrored(m, "knee", 2.5, 7.0, 9.5, 10.5, 3.0, iron)
    mirrored(m, "arch", 1.0, 2.5, 10.0, 10.5, 2.0, leg)
    # cravos que prendem as sapatas nos cepos
    mirrored(m, "spike", 9.0, 9.5, STUMP_H, 7.5, 1.0, P.iron(HOOP, axis="y"))
    # cintura que une os pés, garganta e corpo da mesa (daqui para cima o ferro é assimétrico)
    m.box("root", "neck", (-8.0, 10.5, -2.5), (6.0, 12.0, 2.5), leg)
    m.box("root", "throat", (-9.0, 12.0, -3.0), (6.0, 13.0, 3.0), iron)
    m.box("root", "body", (-10.0, 13.0, -3.5), (6.5, 15.5, 3.5), iron)
    plate = caps(iron, top, "y")
    m.box("root", "plate", (-10.0, 15.5, -3.5), (6.5, 16.0, 3.5),
          decal(plate, holes(), face="up", at=(-9.0, 16.0, 0.0), wear=0.0, peel=0.0))
    # talão: um degrau abaixo da mesa
    m.box("root", "heel", (-12.0, 13.5, -2.5), (-10.0, 15.5, 2.5), caps(iron, worn, "y"))
    m.box("root", "heel_lip", (-11.0, 12.5, -2.0), (-10.0, 13.5, 2.0), iron)
    # chifre: a barriga sobe em curva até a ponta, que é onde pega a luz
    horn = caps(iron, worn, "y")
    for i, (x0, x1, y0, z) in enumerate(((6.5, 8.0, 13.0, 3.0), (8.0, 9.5, 13.5, 2.5), (9.5, 11.0, 14.0, 1.5),
                                         (11.0, 12.0, 14.5, 1.0))):
        m.box("root", f"horn{i}", (x0, y0, -z), (x1, 15.5, z), horn)
    m.box("root", "horn_tip", (12.0, 15.0, -0.5), (13.0, 15.5, 0.5), worn)


def holes():
    """Os dois furos do talão, vistos de cima: quadrados de tamanhos diferentes (o redondo lia como cruz)."""
    rows = ["###.",
            "###.",
            "###.",
            "....",
            "....",
            "....",
            ".##.",
            ".##."]
    a = np.zeros((len(rows), 4, 4), np.uint8)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                a[j, i] = (12, 12, 18, 255)
    return Image.fromarray(a, "RGBA")


def mark():
    """A plaqueta inteira, 12 x 7 texels: campo de latão liso com aro de 1 texel (luz em cima e à esquerda) e um
    martelo de ferreiro de perfil em baixo-relevo (face chata à esquerda, pena fina à direita), com o lábio claro
    logo abaixo do sulco. Um emblema só: martelo cruzado com tenaz virava um X ilegível.

        ............
        ..#####.....
        ..########..
        ..#####.....
        .....##.....
        .....##.....
        .....##....."""
    rows = ["............",
            "..#####.....",
            "..########..",
            "..#####.....",
            ".....##.....",
            ".....##.....",
            ".....##....."]
    a = np.zeros((7, 12, 4), np.uint8)
    a[:] = BRASS[3] + (255,)
    a[0] = a[:, 0] = BRASS[4] + (255,)
    a[-1] = a[1:, -1] = BRASS[1] + (255,)
    ink = np.array([[ch == "#" for ch in row] for row in rows])
    lip = np.zeros_like(ink)
    lip[1:] = ink[:-1]
    a[lip & ~ink] = BRASS[4] + (255,)
    a[ink] = BRASS[0] + (255,)
    return Image.fromarray(a, "RGBA")


def seal(m):
    """O selo do mestre: placa de latão gasto cravada na frente, com a ponta de baixo em degrau. A face da frente
    é toda do desenho de mark(): a faixa do material metal cortava a placa em dois tons e engolia o cabo."""
    brass = surface("metal", BRASS[1:4], band=0.12, axis=(1, 0, 0), reflection=False)
    m.box("root", "seal", (C - 3.0, 11.5, -4.0), (C + 3.0, 15.0, -3.5),
          decal(brass, mark(), face="north", wear=0.0, peel=0.0))
    m.box("root", "seal_tip", (C - 1.5, 11.0, -4.0), (C + 1.5, 11.5, -3.5),
          surface("metal", BRASS[1:3], band=0.12, axis=(1, 0, 0), reflection=False))


def model(m, face, variant):
    stumps(m)
    anvil(m)
    seal(m)
