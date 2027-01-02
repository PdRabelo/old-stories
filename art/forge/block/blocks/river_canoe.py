"""Canoa do rio (Vau, ficha art/forge/fichas/item_river_canoe.md): casco trincado, tábua sobre tábua, com a proa entalhada
no broto de samambaia da várzea e uma lanterna pendurada na volta dele.

É a canoa de quem subiu o rio e não voltou. Alguém a mantém pronta: a manta dobrada no banco, os remos deitados, a corda
enrolada. Na tábua pintada da borda há um risco para cada noite em que a lanterna foi acesa.

Peças ao longo do eixo, cada uma num bloco, a proa para a `facing` (o casco tem 28 px de boca e passa do bloco dos lados):
  look 0  proa    ocupa o bloco dela e o da frente       look 3  meio com a manta e as botas no banco
  look 1  meio com cavernas e corda enrolada             look 4  meio com os remos deitados
  look 2  meio com o banco                               look 5  popa: a mesma ponta virada, ponha com a `facing` CONTRÁRIA à da proa
  look 6  a frente comida: as fiadas acabam em lasca, cada uma num ponto, com os dentes que ficaram (no lugar da proa)
A canoa do Vau: 0, 1, 3, 4, 2, 5 = oito blocos da ponta da proa à ponta da popa.
y = 0 é o bloco acima da água; a água para em -1,78, então o assoalho vai em 0 e o casco desce até -6.
"""
import math

import numpy as np

from forge.block import parts as P
from forge.block.blocks import _vau as V
from forge.core import Paint
from forge.elements import surface

META = dict(name="Canoa do Rio", name_en="River Canoe", kind="shape", faces=["floor"], k=2, on_water=True, sound="wood",
            looks=["proa", "cavernas", "banco", "manta", "remos", "popa", "mordida"], collision=True, quantize="lab", max_colors=48, texture=256,
            look_box={i: (0, 0, 0, 16, 1, 16) for i in range(7)},
            desc="Uma canoa de tábuas trincadas, com a proa em broto de samambaia. Está sempre pronta para sair.")

HULL = [(46, 36, 28), (74, 57, 43), (104, 81, 60), (134, 107, 80), (164, 137, 106)]
INNER = [(64, 50, 38), (96, 76, 57), (128, 103, 77), (158, 131, 100), (188, 162, 128)]
RAIL = [(58, 40, 27), (92, 64, 42), (126, 90, 58), (160, 120, 80), (194, 156, 110)]
TINT = [(28, 52, 54), (40, 76, 76), (56, 100, 97), (80, 126, 119), (118, 156, 144)]            # verde do rio, gasto
CHALK = (214, 206, 184)
COUNT = (5, 5, 5, 5, 5, 5, 5, 4, 5, 5, 5, 5, 3, 0, 0, 0, 0, 0)            # os maços de riscos ao longo da canoa
WOOL = [(92, 40, 36), (130, 58, 48), (164, 84, 64), (192, 116, 86), (216, 158, 122)]
CREAM = [(150, 132, 104), (184, 166, 134), (212, 196, 164), (232, 220, 194)]
LEATHER = [(38, 27, 22), (62, 44, 34), (90, 65, 48), (122, 92, 68)]

# (fora, y0, y1) de cada fiada: a de cima monta por fora da de baixo
STRAKES = [(8.5, -6.0, -1.5), (10.0, -2.0, 2.5), (11.5, 2.0, 6.5), (13.0, 6.0, 10.0)]
THICK = 1.5
RAIL_W, RAIL_H = 3.0, 1.5
YAW = 22.5
SLOPE = math.tan(math.radians(YAW))
END = -24.0                                      # o formato não vai além disto


def grain(ramp, axis, tone=1.0, seed=0):
    """Madeira com veio; cada tábua tem o seu tom, senão as fiadas viram uma chapa só."""
    base = P.wood(ramp, axis, wear=0.22)
    tone *= 1 + 0.05 * ((seed * 5) % 3 - 1)

    def fn(c):
        p = base(c)
        return p._replace(rgb=np.clip(np.asarray(p.rgb, float) * tone, 0, 255))
    fn._face = True
    return fn


def painted(tally=0, seed=0):
    """A fiada de cima: tinta gasta em cima da madeira, e os riscos das noites, em maços de cinco, só na face de fora
    do bordo `tally` (1 leste, -1 oeste): é o que se lê de quem está no cais."""
    wood = grain(HULL, "z", 1.05)
    ink = surface("wood", TINT, axis=(0, 0, 1), wear=0.35)

    def fn(c):
        p, q = wood(c), ink(c)
        y, z = np.asarray(c["Y"], float), np.asarray(c["Z"], float)
        cell = (np.floor(z * 2).astype(int) * 7919 ^ np.floor(y * 2).astype(int) * 104729 ^ seed * 31) % 97 / 97
        gone = (y < 6.9) | (cell > 0.93)
        rgb = np.where(gone[..., None], np.asarray(p.rgb, float), np.asarray(q.rgb, float))
        if tally and c["n"][0] * tally > 0.9:
            u, h = np.floor((8 - z) * 2).astype(int), np.floor((y - 6.5) * 2).astype(int)       # texels: da popa para a proa
            g, t = u // 11, u % 11
            feitos = np.array(COUNT)[np.clip(g + seed, 0, len(COUNT) - 1)]                      # quantos riscos tem cada maço
            treme = (g * 5 + t + seed) % 3 == 0
            mark = (t % 2 == 1) & (t // 2 < np.minimum(feitos, 4)) & (h >= 1) & (h <= 5 + treme)
            cross = (feitos == 5) & (np.abs(h - 1 - (t - 0.5) * 0.55) < 0.6) & (t < 9)
            rgb = np.where((mark | cross)[..., None], np.array(CHALK, float) * (0.80 + 0.2 * cell[..., None]), rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def sides(m, z0, z1, nights):
    """As fiadas retas dos dois bordos, de z0 a z1, com a borda."""
    for s, lado in ((1, "e"), (-1, "w")):
        for i, (xo, y0, y1) in enumerate(STRAKES):
            a, b = sorted((s * (xo - THICK), s * xo))
            tinta = painted(tally=s, seed=nights) if i == 3 else grain(HULL, "z", (0.86, 1.0, 0.92)[i], seed=i)
            m.box("root", f"fiada_{lado}{i}", (a, y0, z0), (b, y1, z1), tinta)
        a, b = sorted((s * 11.0, s * 14.0))
        m.box("root", f"borda_{lado}", (a, 10.0, z0), (b, 10.0 + RAIL_H, z1), grain(RAIL, "z", 1.05))


def floor(m, z0, z1, half=8.0, name="assoalho"):
    m.box("root", f"{name}_fundo", (-7, -6, z0), (7, -5, z1), grain(HULL, "z", 0.8))
    w = 2 * half / 4
    for i in range(4):
        a = -half + w * i
        m.box("root", f"{name}{i}", (a, -1.0, z0), (a + w, 0.0 if i % 2 else -0.5 + 0.5 * (i == 2), z1),
              grain(INNER, "z", (0.94, 1.02, 0.98, 0.9)[i], seed=i + 3))


# onde cada fiada acaba na canoa mordida (px do começo do bloco para a frente), de baixo para cima: o arco da boca que a fechou
BITE = {1: (4.0, 1.0, -2.0, -6.5), -1: (5.5, 3.5, 0.5, -1.5)}
TOOTH = [(150, 138, 112), (190, 178, 148), (222, 212, 184), (240, 234, 212)]


def bitten(m):
    """A ponta que não voltou: o casco acaba em arco, tábua por tábua, com lascas compridas e dois dentes ainda cravados."""
    for s, lado in ((1, "e"), (-1, "w")):
        for i, (xo, y0, y1) in enumerate(STRAKES):
            z0 = BITE[s][i]
            a, b = sorted((s * (xo - THICK), s * xo))
            tinta = painted(tally=s, seed=18) if i == 3 else grain(HULL, "z", (0.86, 1.0, 0.92)[i], seed=i)
            m.box("root", f"fiada_{lado}{i}", (a, y0, z0), (b, y1, 8), tinta)
            for k, (fa, fb, comp) in enumerate(((0.0, 0.34, 3.0), (0.34, 0.67, 1.0), (0.67, 1.0, 4.5))):       # a lasca: a madeira clara de dentro
                comp = comp if (i + k + (s > 0)) % 2 else round(comp * 1.1) / 2
                ya, yb = (round((y0 + (y1 - y0) * f) * 2) / 2 for f in (fa, fb))
                m.box("root", f"lasca_{lado}{i}{k}", (a + 0.25, ya, z0 - comp), (b - 0.25, yb, z0), grain(INNER, "z", 1.12, seed=i + k))
        a, b = sorted((s * 11.0, s * 14.0))
        z0 = BITE[s][3] + 2.5
        m.box("root", f"borda_{lado}", (a, 10.0, z0), (b, 10.0 + RAIL_H, 8), grain(RAIL, "z", 1.05))
    m.box("root", "fundo", (-7, -6, 2.5), (7, -5, 8), grain(HULL, "z", 0.8))
    for i, z0 in enumerate((4.0, 1.0, 2.5, 5.5)):
        m.box("root", f"assoalho{i}", (-8 + 4 * i, -1.0, z0), (-4 + 4 * i, 0.0 if i % 2 else -0.5 + 0.5 * (i == 2), 8), grain(INNER, "z", (0.94, 1.02, 0.98, 0.9)[i], seed=i + 3))
    rib(m, 6.5, "caverna")
    dente = surface("plain", TOOTH)
    for k, (x, y, z, comp) in enumerate(((13.0, 7.0, -3.0, 5.0), (-13.0, 3.5, 2.5, 4.0), (-4.0, 0.0, 3.5, 3.5))):
        m.box("root", f"dente{k}_raiz", (x - 1.0, y, z - 1.0), (x + 1.0, y + 1.5, z + 1.0), dente)
        m.box("root", f"dente{k}_ponta", (x - 0.5, y + 1.5, z - 0.5), (x + 0.5, y + comp, z + 0.5), dente)


def rib(m, z, name):
    """A caverna: acompanha a abertura do casco por dentro, em três degraus de cada lado."""
    for s in (1, -1):
        for i, (x0, x1, y0, y1) in enumerate(((7.0, 8.5, 0.0, 2.5), (8.5, 10.0, 2.5, 6.5), (10.0, 11.5, 6.5, 10.0))):
            a, b = sorted((s * x0, s * x1))
            m.box("root", f"{name}_{'e' if s > 0 else 'w'}{i}", (a, y0, z - 1), (b, y1, z + 1), grain(RAIL, "y", 0.92))
    m.box("root", f"{name}_quilha", (-7, 0, z - 1), (7, 1, z + 1), grain(RAIL, "x", 0.86))


def bench(m, z):
    m.box("root", "banco", (-10, 5.5, z - 3), (10, 6.5, z + 3), grain(INNER, "x", 1.08))
    for s in (1, -1):
        a, b = sorted((s * 8.5, s * 10.0))
        m.box("root", f"apoio{s}", (a, 4.5, z - 2.5), (b, 5.5, z + 2.5), grain(RAIL, "z", 0.8))
    m.box("root", "pe_do_banco", (-1, 0, z - 1), (1, 5.5, z + 1), grain(RAIL, "y", 0.9))


def bow(m, popa=False, nights=0):
    """A ponta: cada fiada gira 22,5 graus e fecha na roda de proa; quanto mais alta, mais longe fecha. A borda sobe."""
    for s, lado in ((1, "e"), (-1, "w")):
        def slab(name, xo, w, y0, y1, a, b, paint):
            """Uma tábua no plano do costado, de a até b px da emenda, com a face de fora em xo na emenda."""
            lo, hi = sorted((s * (xo - w), s * xo))
            m.box("root", f"{name}_{lado}", (lo, y0, 8 - b), (hi, y1, 8 - a), paint, pivot=(s * xo, 0, 8), rot=(0, s * YAW * SPIN, 0))
        for i, (xo, y0, y1) in enumerate(STRAKES):
            total = min(xo / math.sin(math.radians(YAW)), 32)
            tinta = painted(tally=0 if popa else s, seed=nights) if i == 3 else grain(HULL, "z", (0.86, 1.0, 0.92)[i], seed=i)
            slab(f"fiada{i}", xo, THICK, y0, y1, 0, round(total * 2) / 2, tinta)
        sobe = ((0, 11, 0.0), (11, 21, 1.5), (21, 32, 3.5 if not popa else 2.5))
        for k, (a, b, dy) in enumerate(sobe):
            if dy:
                slab(f"alta{k}", 13.0, THICK, 10.0, 10.0 + dy, a, b, grain(HULL, "z", 1.02, seed=k))
            slab(f"borda{k}", 14.0, RAIL_W, 10.0 + dy, 10.0 + dy + RAIL_H, a, b, grain(RAIL, "z", 1.05))
    # assoalho em degraus: a diferença de cada um cabe na grossura do costado
    for k in range(4):
        z1 = 8 - 4 * k
        h = round((9.2 - SLOPE * (4 * k + 2)) * 2) / 2
        m.box("root", f"assoalho{k}", (-h, -1.0, z1 - 4), (h, -0.5 * (k % 2), z1), grain(INNER, "x", (1.0, 0.92, 1.04, 0.95)[k], seed=k))
        m.box("root", f"fundo{k}", (-max(h - 2, 1), -6, z1 - 4), (max(h - 2, 1), -5, z1), grain(HULL, "z", 0.8))
    # o tabuado curto da ponta, onde se guarda a corda
    for k in range(3):
        z1 = -6 - 4 * k
        h = round((11.4 - SLOPE * (8 - z1 + 2)) * 2) / 2
        m.box("root", f"castelo{k}", (-h, 8.5, z1 - 4), (h, 9.5, z1), grain(INNER, "x", (1.06, 0.96, 1.02)[k], seed=k + 9))
    m.box("root", "testa", (-5.0, 7.0, -6.5), (5.0, 8.5, -5.5), grain(RAIL, "x", 0.9))
    # a roda de proa acompanha o fecho das fiadas
    for i, (z, y0, y1) in enumerate(((-15.0, -6.0, -1.5), (-18.5, -1.5, 2.5), (-22.0, 2.5, 6.5), (END, 6.5, 13.5))):
        m.box("root", f"roda{i}", (-1.5, y0, z), (1.5, y1, z + 5), grain(RAIL, "y", 0.96))


def fiddlehead(m):
    """O broto: o talo sobe da roda de proa e se enrola para dentro, em gomos cada vez mais finos. -> (z, y) de onde pende a
    lanterna. Cada gomo tem largura diferente do vizinho: iguais, as faces de lado tremeriam na emenda."""
    y, z = 12.0, END + 3.0
    baixo = (z, y)
    for k, (graus, comp, w, h) in enumerate(((90, 8.5, 2.5, 3.5), (67.5, 5, 3.0, 3.0), (45, 4, 2.5, 3.0), (0, 4.5, 3.0, 3.0), (-45, 4, 2.5, 2.5),
                                             (-90, 3.5, 3.0, 2.5), (-135, 3, 2.5, 2.0), (180, 2.5, 2.0, 2.0), (112.5, 2.5, 1.5, 1.5))):
        base = min((90, 0, -90, 180, -180), key=lambda b: abs(b - graus))
        a, b = -h / 2, comp + 0.5                                  # o gomo entra meio pixel no seguinte
        lo, hi = {90: ((y, z + a), (y + b, z - a)), -90: ((y - b, z + a), (y, z - a)),
                  0: ((y + a, z), (y - a, z + b))}.get(base, ((y + a, z - b), (y - a, z)))
        m.box("root", f"gomo{k}", (-w / 2, lo[0], lo[1]), (w / 2, hi[0], hi[1]), grain(RAIL, "y" if abs(base) == 90 else "z", 1.0 + 0.035 * k),
              pivot=(0, y, z), rot=(base - graus, 0, 0))
        y += comp * math.sin(math.radians(graus))
        z += comp * math.cos(math.radians(graus))
        if graus == -90:
            baixo = (z, y)
    return baixo


def lantern(m, z, top):
    m.box("root", "gancho", (-0.5, top - 1.5, z - 0.5), (0.5, top, z + 0.5), P.iron())
    P.cage(m, "root", "lume", center=(0.0, z), y0=top - 9.5, h=8.0, w=5.0)


def coil(m, z, y, r=4.0, x=0.0):
    """Corda enrolada: duas voltas e a ponta solta."""
    for k, rr in enumerate((r, r - 0.5)):
        for s in (1, -1):
            a, b = sorted((s * (rr - 1.5), s * rr))
            m.box("root", f"volta{k}_x{s}", (x + a, y + k * 1.5, z - rr + 1.5), (x + b, y + 1.5 + k * 1.5, z + rr - 1.5), V.cord_paint("z"))
            m.box("root", f"volta{k}_z{s}", (x - rr + 1.5, y + k * 1.5, z + a), (x + rr - 1.5, y + 1.5 + k * 1.5, z + b), V.cord_paint("x"))


def blanket(m, z, y):
    cloth = surface("cloth", WOOL, axis=(1, 0, 0))

    def wool(c):
        t = np.floor((np.asarray(c["X"], float) + 20) * 2).astype(int) % 14
        rgb = np.asarray(cloth(c).rgb, float)
        band = (t == 3) | (t == 5)
        return Paint(rgb=np.where(band[..., None], np.array(CREAM[2], float) * 0.98, rgb))
    wool._face = True
    m.box("root", "manta0", (-7.0, y, z - 2.5), (0.0, y + 1.5, z + 2.5), wool)
    m.box("root", "manta1", (-6.5, y + 1.5, z - 2.25), (-0.5, y + 3.0, z + 2.25), wool)
    # a camisa limpa por cima
    m.box("root", "camisa", (-5.5, y + 3.0, z - 1.75), (-1.5, y + 4.0, z + 1.75), surface("plain", CREAM))


def boots(m, z, x=4.5):
    for k, dx in enumerate((0.0, 3.5)):
        a = x + dx - 1.5
        m.box("root", f"bota{k}_pe", (a, 0.0, z - 3.5 + k * 0.5), (a + 2.5, 2.0, z + 1.5 + k * 0.5), surface("plain", LEATHER))
        m.box("root", f"bota{k}_cano", (a, 2.0, z - 0.5 + k * 0.5), (a + 2.5, 5.0, z + 1.5 + k * 0.5), surface("plain", LEATHER[1:]))


def oars(m, z0, z1):
    """Dois remos deitados no assoalho, encostados num bordo, com a pá aparecendo."""
    for k, x in enumerate((-6.5, -3.5)):
        m.box("root", f"cabo{k}", (x - 0.5, 1.5, z0), (x + 0.5, 2.5, z1), grain(INNER, "z", 1.14, seed=k))
        a = z0 + 1.5 + 2.0 * k
        m.box("root", f"pa{k}", (x - 1.25, 1.75, a), (x + 1.25, 2.25, a + 5), painted(seed=k + 5))


SPIN = 1.0                                       # sinal conferido no cartão: a ponta norte vai para o meio


def model(m, face, look):
    nights = {0: 9, 4: 6, 3: 3, 1: 0, 2: 18, 5: 18, 6: 18}[look]
    if look == 6:
        bitten(m)
        return
    if look in (0, 5):
        bow(m, popa=look == 5, nights=nights)
        rib(m, 6.5, "caverna")
        if look == 0:
            z, y = fiddlehead(m)
            lantern(m, z + 0.5, y)
        else:
            m.box("root", "cadaste", (-1.25, 13.5, END + 0.5), (1.25, 17.0, END + 4.0), grain(RAIL, "y", 1.06))
            coil(m, -8.0, 9.5, r=3.5)
        return
    sides(m, -8, 8, nights)
    floor(m, -8, 8)
    if look == 1:
        rib(m, -4.0, "caverna_a")
        rib(m, 4.0, "caverna_b")
        coil(m, 0.0, 0.0, r=3.0, x=3.5)
    elif look == 2:
        rib(m, -5.5, "caverna_a")
        bench(m, 1.0)
    elif look == 3:
        rib(m, 5.5, "caverna_a")
        bench(m, -1.0)
        blanket(m, -1.0, 6.5)
        boots(m, 1.0)
    elif look == 4:
        rib(m, 0.0, "caverna_a")
        m.box("root", "calco", (-7.0, 1.0, -0.5), (-2.5, 1.5, 0.5), grain(RAIL, "x", 1.1))
        oars(m, -8, 8)
