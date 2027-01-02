"""Rede Estendida (Vau): a rede grossa esticada à flor da água, onde o jogador acorda.

A ideia: um lençol de malha aberta preso no alto por uma corda grossa, que desce das beiras para um meio fundo e frouxo.
A corda e o tamanho da malha são os da Rede de Pesca.

Desenhos (`look`), cada um com `facing`:
    0 quina          corda grossa em dois lados (facing north = noroeste), nó e laço que vai à estaca do lado de fora
    1 borda          corda grossa no lado do facing; a malha desce dali para o meio
    2 meio           bacia funda e frouxa
    3 meio com coisa uma bota, um galho e folhas enganchados
    4 borda rasgada  um rombo, fios soltos pendendo
    5 meio com pano  a manta azul-acinzentada de alguém, amarrotada onde o corpo estava

A geometria (as alturas casam de bloco em bloco): a borda desce de y = 13 (na corda) a y = 8 em 12 px, num plano a
22,5 graus, e segue chata. A quina é a meia-esquadria de dois desses planos. O meio começa em y = 8 nos quatro lados e
desce numa bacia (quatro planos em meia-esquadria e um fundo). A malha repete em 16 px e não muda quando o bloco gira.
"""
import math

import numpy as np

from forge.block.blocks import _net as N
from forge.block.blocks import _vau as V
from forge.core import Paint, hash01

META = dict(name="Rede Estendida", name_en="Slung Net", kind="shape", faces=["floor"], k=2, texture=256,
            looks=["quina", "borda", "meio", "meio com coisa presa", "borda rasgada", "meio com pano"],
            sound="wool", collision=True, on_water=True, quantize="lab", max_colors=40,
            look_box={0: [0, 9, 0, 16, 11, 16], 1: [0, 8, 0, 16, 10, 16], 2: [0, 5, 0, 16, 7, 16],
                      3: [0, 5, 0, 16, 7, 16], 4: [0, 8, 0, 16, 10, 16], 5: [0, 5, 0, 16, 7, 16]},
            desc="Rede grossa estendida sobre o rio. Foi numa destas que a água deixou alguém.")

ANG = 22.5
SIN, COS, TAN = math.sin(math.radians(ANG)), math.cos(math.radians(ANG)), math.tan(math.radians(ANG))
PITCH = 16 / 3                        # a mesma malha da Rede de Pesca: três por bloco
TW = np.array(N.TWINE, float)
LEATHER = [(40, 30, 26), (62, 45, 35), (88, 63, 45), (112, 84, 58), (136, 106, 74)]
CLOTH = [(66, 74, 86), (86, 98, 110), (106, 120, 130), (128, 140, 146), (150, 159, 158)]
LEAF = V.LEAF


def mesh_rgb(x, z, y):
    """-> (rgb, fio) da malha no ponto (x, z) do plano, à altura y (o fundo é mais molhado e escuro)."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    frouxo = np.sin(np.pi * (x + 8) / 16) * np.sin(np.pi * (z + 8) / 16)       # zero nas beiras: emenda
    a = np.mod(x + z + 0.9 * frouxo * np.sin(x * 0.7 - z * 0.3), PITCH)
    b = np.mod(x - z + 0.9 * frouxo * np.sin(z * 0.6 + x * 0.35), PITCH)
    da, db = np.minimum(a, PITCH - a), np.minimum(b, PITCH - b)
    fa, fb = da < 0.6, db < 0.6
    no = (da < 0.85) & (db < 0.85)
    lv = np.where(fa, 3, 2)
    lv = np.where(no, 4, lv)
    lv = lv - (np.asarray(y) < 6.9)
    return TW[np.clip(lv, 0, 4)], fa | fb | no


def _dist(edge, x, z):
    return {"n": z + 8, "s": 8 - z, "w": x + 8, "e": 8 - x}[edge]


def slope_paint(edge, edges, y0, hole=None):
    """O pano inclinado que sai da beira `edge`. edges: todas as beiras com pano neste bloco (a meia-esquadria)."""
    def fn(c):
        X, Z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        hinge = -8.0 if edge in "nw" else 8.0
        along = Z if edge in "ns" else X
        m = np.abs(along - hinge)                                   # px sobre o pano
        plan = hinge - np.sign(hinge) * m * COS
        x, z = (X, plan) if edge in "ns" else (plan, Z)
        d = _dist(edge, x, z)
        y = y0 - m * SIN
        rgb, keep = mesh_rgb(x, z, y)
        for other in edges:
            if other != edge:
                o = _dist(other, x, z)
                keep = keep & (d <= o + 0.25)
                if y0 > 10:                                          # a costura da quina: um cabo na dobra
                    cabo = np.abs(d - o) < 0.9
                    rgb = np.where(cabo[..., None], N.rope_rgb(d, d - o), rgb)
                    keep = keep | (cabo & (d <= o + 0.9))
        if hole is not None:
            hx, hd, rx, rd = hole
            ang = np.arctan2((d - hd) / rd, (x - hx) / rx)
            torto = 1 + 0.14 * np.sin(ang * 3 + 1) + 0.10 * np.sin(ang * 7)
            r = np.hypot((x - hx) / rx, (d - hd) / rd)
            beira = (r >= torto) & (r < torto + 0.16)                  # o cordão que ficou em volta, torcido
            pontas = (r < torto) & (r > torto - 0.5) & (np.abs(np.sin(ang * 5.5)) < 0.17)
            keep = (keep & (r >= torto)) | beira | pontas
            rgb = np.where(beira[..., None], N.rope_rgb(ang * 5, r * 3), rgb)
            rgb = np.where(pontas[..., None], TW[4], rgb)
            fio = (np.abs(d - (hd + 0.5) - (x - hx) * 0.45 - 0.8 * np.sin(x * 0.9)) < 0.4) & (r < torto) & (x < hx + 1.5)
            rgb = np.where(fio[..., None], TW[3], rgb)
            keep = keep | fio
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True
    return fn


def flat_paint(y):
    def fn(c):
        rgb, keep = mesh_rgb(c["X"], c["Z"], np.full(np.shape(c["X"]), y))
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True
    return fn


def slope(m, edge, edges, y0, run, hole=None):
    L = round(run / COS * 2) / 2
    frm, to, rot, pivot = {
        "n": ((-8, y0, -8), (8, y0, -8 + L), (ANG, 0, 0), (0, y0, -8)),
        "s": ((-8, y0, 8 - L), (8, y0, 8), (-ANG, 0, 0), (0, y0, 8)),
        "w": ((-8, y0, -8), (-8 + L, y0, 8), (0, 0, -ANG), (-8, y0, 0)),
        "e": ((8 - L, y0, -8), (8, y0, 8), (0, 0, ANG), (8, y0, 0)),
    }[edge]
    m.card("root", f"pano_{edge}", frm, to, slope_paint(edge, edges, y0, hole), pivot=pivot, rot=rot)
    return round(L * COS * 2) / 2, y0 - L * SIN                     # quanto avançou e onde chegou


def invisible(c):
    z = np.zeros(np.shape(c["X"]))
    return Paint(rgb=np.stack([z, z, z], -1), alpha=z)


invisible._face = True


def anchor(m, top):
    """A forja exige apoio no chão; a rede se apoia em estacas de outros blocos. Um fio transparente resolve."""
    m.box("root", "apoio", (-0.25, 0.0, -0.25), (0.25, top, 0.25), invisible)


def rim(m, edge, a0, a1, inflate=0.0):
    """A corda grossa da borda, em y = 13."""
    if edge == "n":
        m.box("root", "tralha_n", (a0, 12.0, -8.0), (a1, 14.0, -6.0), V.cord_paint("x", ramp=N.TWINE, pitch=4.0),
              inflate=inflate)
    else:
        m.box("root", "tralha_w", (-8.0, 12.0, a0), (-6.0, 14.0, a1), V.cord_paint("z", ramp=N.TWINE, pitch=4.0),
              inflate=inflate)


def corner(m):
    for e in "nw":
        slope(m, e, "nw", 13.0, 12.0)
    y = 13.0 - 13.0 * SIN
    m.card("root", "fundo", (4, y, 4), (8, y, 8), flat_paint(y))
    rim(m, "n", -6.0, 8.0)
    rim(m, "w", -6.0, 8.0, 1 / 64)
    nó = V.cord_paint("y", ramp=N.TWINE, pitch=2.0)
    m.box("root", "no", (-8.5, 11.5, -8.5), (-5.5, 14.5, -5.5), nó)
    m.box("root", "volta", (-8.0, 11.0, -8.0), (-6.0, 15.0, -6.0), nó, pivot=(-7, 13, -7), rot=(0, 45, 0))
    # o laço: duas pernas de corda que saem em diagonal e se fecham em volta da estaca
    kw = dict(pivot=(-7, 13, -7), rot=(0, -45, 0))
    corda = V.cord_paint("x", ramp=N.TWINE, pitch=2.0)
    m.box("root", "cabo", (-12.5, 12.5, -7.5), (-7.0, 13.5, -6.5), corda, **kw)
    m.box("root", "laco_a", (-17.0, 12.5, -9.0), (-12.0, 13.5, -8.0), corda, **kw)
    m.box("root", "laco_b", (-17.0, 12.5, -6.0), (-12.0, 13.5, -5.0), corda, **kw)
    m.box("root", "laco_no", (-13.0, 12.0, -9.0), (-11.5, 14.0, -5.0), V.cord_paint("z", ramp=N.TWINE, pitch=2.0), inflate=1 / 16, **kw)
    m.box("root", "laco_fim", (-17.5, 12.25, -9.0), (-16.5, 13.75, -5.0), V.cord_paint("z", ramp=N.TWINE, pitch=2.0), inflate=1 / 32, **kw)
    anchor(m, 11.0)


def border(m, torn=False):
    hole = (0.5, 6.5, 6.0, 5.0) if torn else None
    run, y = slope(m, "n", "n", 13.0, 12.0, hole)
    m.card("root", "fundo", (-8, y, -8 + run), (8, y, 8), flat_paint(y))
    rim(m, "n", -8.0, 8.0)
    # as voltas de cordão que amarram a malha na corda grossa
    volta = V.cord_paint("y", ramp=N.TWINE, pitch=2.0)
    for i, x in enumerate((-5.0, 3.0)):
        m.box("root", f"amarra{i}", (x, 11.75, -8.25), (x + 1.5, 14.25, -5.75), volta)
    if torn:
        for i, (x0, x1, top, bot, z, ang) in enumerate(((-3.0, 1.0, 12.0, 5.0, -5.0, 0.0),
                                                        (0.0, 5.0, 9.5, 3.0, 1.0, -22.5),
                                                        (2.0, 5.0, 11.0, 7.0, -3.0, 45.0))):
            def pend(c, x0=x0, x1=x1, top=top, bot=bot, i=i):
                X, Y = np.asarray(c["X"], float), np.asarray(c["Y"], float)
                keep = np.zeros(X.shape, bool)
                t = np.clip((top - Y) / (top - bot), 0, 1)
                for j, (u, comp) in enumerate(((0.2, 1.0), (0.75, 0.6))):
                    cx = x0 + u * (x1 - x0) + 0.7 * np.sin(t * 4 + i + j * 2)
                    keep |= (np.abs(X - cx) < 0.4) & (t <= comp)
                return Paint(rgb=TW[np.where(t > 0.5, 1, 2)], alpha=keep.astype(float))
            pend._face = True
            m.card("root", f"fio{i}", (x0, bot, z), (x1, top, z), pend,
                   pivot=((x0 + x1) / 2, top, z), rot=(0, ang, 0))
    anchor(m, 10.0)


def middle(m, run=6.0):
    r = y = 0.0
    for e in "nswe":
        r, y = slope(m, e, "nswe", 8.0, run)
    m.card("root", "fundo", (-8 + r, y, -8 + r), (8 - r, y, 8 - r), flat_paint(y))
    anchor(m, 8.0)
    return y


# ============================================================================ o que está preso

def leather(tom):
    def fn(c):
        n = c["n"]
        lv = np.full(np.shape(c["X"]), tom + (1 if n[1] > 0.5 else -1 if n[1] < -0.5 else 0))
        fy = np.asarray(c["fy"], float)
        if abs(n[1]) < 0.5:
            lv = lv + np.where(fy > 0.75, 1, 0) - np.where(fy < 0.25, 1, 0)
        return Paint(rgb=np.array(LEATHER, float)[np.clip(lv, 0, 4)])
    fn._face = True
    return fn


def boot(m):
    """Uma bota de cano mole, deitada de lado na malha: cano, calcanhar, o peito do pé e a sola escura por fora."""
    kw = dict(pivot=(-2.0, 7.0, 0.0), rot=(0, 22.5, 0))

    def cano(c):                                                   # a dobra do cano e o vinco do tornozelo
        p = leather(2)(c)
        x = np.asarray(c["X"], float)
        rgb = np.array(p.rgb, float)
        rgb[(x > 2.0) & (c["n"][1] > 0.5)] = LEATHER[3]
        rgb[(np.abs(x + 1.25) < 0.3) & (c["n"][1] > 0.5)] = LEATHER[1]
        return p._replace(rgb=rgb)
    cano._face = True
    m.box("root", "cano", (-3.5, 6.5, -0.5), (4.0, 8.5, 2.5), cano, **kw)
    m.box("root", "oco", (4.0, 7.0, 0.0), (4.5, 8.0, 2.0), leather(0), **kw)
    m.box("root", "calcanhar", (-5.5, 6.5, -1.0), (-3.5, 8.5, 2.0), leather(2), inflate=1 / 32, **kw)
    m.box("root", "peito", (-5.5, 6.5, -3.0), (-2.5, 8.25 + 0.25, -1.0), leather(3), inflate=-1 / 16, **kw)
    m.box("root", "bico", (-5.5, 6.5, -4.5), (-3.0, 8.0, -3.0), leather(2), **kw)
    m.box("root", "sola", (-6.5, 6.25, -4.5), (-5.5, 8.75, 2.0), leather(0), **kw)
    m.box("root", "salto", (-6.5, 6.25, 2.0), (-4.0, 8.75, 3.0), leather(0), inflate=1 / 64, **kw)
    m.box("root", "cadarco", (-4.0, 8.5, -2.5), (-3.0, 9.0, 0.5), V.cord_paint("z", pitch=2.0), **kw)


def leaf_paint(cx, cz, a, comp, larg, tom):
    def fn(c):
        x, z = np.asarray(c["X"], float) - cx, np.asarray(c["Z"], float) - cz
        u = x * math.cos(a) + z * math.sin(a)
        v = -x * math.sin(a) + z * math.cos(a)
        t = u / comp + 0.5
        keep = (t > 0) & (t < 1) & (np.abs(v) <= larg * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) + 0.15)
        rgb = np.array(LEAF, float)[np.where(np.abs(v) < 0.3, tom + 1, tom)]
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True
    return fn


def branch_and_leaves(m):
    """Um galho torto atravessado num canto da malha, com as folhas de salgueiro ainda presas."""
    wood = V.cord_paint("x", ramp=V.WET_WOOD, pitch=8.0, across=0.2)
    m.box("root", "galho", (-5.0, 6.5, 4.5), (2.5, 8.0, 6.0), wood, pivot=(0.0, 7.0, 5.25), rot=(0, 22.5, 0))
    m.box("root", "galho2", (1.5, 6.75, 2.75), (7.5, 7.75, 3.75), wood, pivot=(2.0, 7.0, 3.25), rot=(0, -22.5, 0))
    m.box("root", "ramo", (2.0, 6.75, 0.0), (3.0, 7.25, 4.0), V.cord_paint("z", ramp=V.WET_WOOD, pitch=8.0),
          pivot=(2.5, 7.0, 3.5), rot=(0, -45, 0))
    for i, (x, z, a, y) in enumerate(((5.5, 5.0, 0.5, 7.5), (3.5, -0.5, -2.0, 7.25), (6.0, 1.5, -0.7, 7.0),
                                      (-3.0, 6.0, 2.7, 7.75), (0.0, 7.0, 1.9, 6.75))):
        m.card("root", f"folha{i}", (x - 3, y, z - 3), (x + 3, y, z + 3), leaf_paint(x, z, a, 5.5, 1.1, 2 if i % 2 else 1))


def cloth(ao_longo="z", borda=None):
    """Pano gasto: dobras largas, um remendo e a beira esfiapada do lado `borda`."""
    C = np.array(CLOTH, float)

    def fn(c):
        x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        cube = c["cube"]
        u, v = (x, z) if ao_longo == "z" else (z, x)
        dobra = np.sin(u * 0.95 + 1.6 * np.sin(v * 0.28))
        lv = np.where(dobra > 0.55, 3, np.where(dobra < -0.6, 1, 2))
        if abs(c["n"][1]) < 0.5:
            lv = lv - 1
        lista = (np.abs(z - 2.75) < 0.5) & (c["n"][1] > 0.5)           # a lista tecida, desbotada
        lv = np.where(lista, lv + 1, lv)
        rgb = C[np.clip(lv, 0, 4)]
        remendo = (np.abs(x + 1.75) < 1.6) & (np.abs(z - 0.5) < 1.4) & (c["n"][1] > 0.5)
        ponto = remendo & ((np.abs(np.abs(x + 1.75) - 1.35) < 0.26) | (np.abs(np.abs(z - 0.5) - 1.15) < 0.26))
        rgb = np.where(remendo[..., None], np.array((112, 100, 84), float), rgb)
        rgb = np.where(ponto[..., None], np.array((68, 58, 50), float), rgb)
        alpha = np.ones(x.shape)
        if borda:
            i, sinal = borda
            p = x if i == 0 else z
            q = z if i == 0 else x
            fim = cube.to[i] if sinal > 0 else cube.frm[i]
            d = np.abs(p - fim)
            roido = 0.4 + 1.3 * np.vectorize(lambda a: hash01(int(a), 3, 1, seed=23), otypes=[float])(np.floor(q * 1.0 + 40))
            alpha = (d > roido).astype(float)
        return Paint(rgb=rgb, alpha=alpha)
    fn._face = True
    return fn


def pleat(x0, sinal, largura, tom, fase):
    """Uma dobra da manta: tira inclinada. O contorno da manta inteira (torto, esfiapado) recorta todas juntas."""
    C = np.array(CLOTH, float)
    cos = math.cos(math.radians(22.5))

    def fn(c):
        X, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        f = X - x0                                                   # px sobre a tira
        x = x0 + f * cos                                             # onde cai no plano
        ang = np.arctan2(z, x)
        r = (np.abs(x / 5.4) ** 3 + np.abs(z / 5.6) ** 3) ** (1 / 3)
        borda = 1.0 + 0.11 * np.sin(ang * 3 + 1.0) + 0.08 * np.sin(ang * 5 + fase)
        franja = (r > borda - 0.1) & (np.mod(np.floor(ang * 20), 3) == 0) & (r <= borda + 0.04)
        lv = np.full(X.shape, tom)
        lv = np.where(f < 0.5, tom - (1 if sinal > 0 else -1), lv)   # o vale escuro e a crista clara
        lv = np.where(np.abs(z - 3.25 - 0.4 * np.sin(x * 0.7)) < 0.6, lv - 2, lv)       # a lista tecida
        lv = np.where(r > borda - 0.22, lv - 1, lv)
        rgb = C[np.clip(lv, 0, 4)]
        remendo = (np.abs(x - 1.5) < 1.6) & (np.abs(z + 1.0) < 1.5)
        ponto = remendo & ((np.abs(x - 1.5) > 1.0) | (np.abs(z + 1.0) > 0.9)) & (np.mod(np.floor((x + z) * 2), 2) == 0)
        rgb = np.where(remendo[..., None], np.array((114, 103, 86), float), rgb)
        rgb = np.where(ponto[..., None], np.array((70, 60, 51), float), rgb)
        return Paint(rgb=rgb, alpha=((r <= borda - 0.1) | franja).astype(float))
    fn._face = True
    return fn


def blanket(m, y):
    """A manta amarrotada no fundo: quatro dobras em sanfona, o rolo na cabeceira e uma ponta caída."""
    b = y + 0.25
    largura, passo, sobe = 3.0, 3.0 * math.cos(math.radians(22.5)), 3.0 * math.sin(math.radians(22.5))
    for i in range(4):
        sinal = 1 if i % 2 == 0 else -1
        xa = -2 * passo + i * passo                                  # onde a tira começa no plano
        ya = b if sinal > 0 else b + sobe
        m.card("root", f"dobra{i}", (xa, ya, -6.0), (xa + largura, ya, 6.5), pleat(xa, sinal, largura, 3 if sinal > 0 else 2, i * 1.7),
               pivot=(xa, ya, 0), rot=(0, 0, 22.5 * sinal))
    # o rolo: um octógono deitado, onde a cabeça descansou
    cy, cz = b + 1.5, -5.25
    for i, (h, d, a) in enumerate(((1.5, 3.0, 0), (2.5, 2.0, 0), (2.0, 2.0, 45))):
        m.box("root", f"rolo{i}", (-4.5 + i * 0.5, cy - h / 2, cz - d / 2), (3.5 - i * 0.5, cy + h / 2, cz + d / 2),
              cloth("x"), pivot=(0, cy, cz), rot=(a, 0, 0), inflate=(i + 1) / 64)


def model(m, face, look):
    if look == 0:
        corner(m)
    elif look == 1:
        border(m)
    elif look == 2:
        middle(m, 5.5)
    elif look == 3:
        middle(m, 6.5)
        boot(m)
        branch_and_leaves(m)
    elif look == 4:
        border(m, torn=True)
    else:
        blanket(m, middle(m, 3.0))
