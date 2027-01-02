"""Canoa emborcada (Vau, ficha art/forge/fichas/item_upturned_canoe.md): a canoa velha virada de boca para baixo na margem.

O casco é o da `river_canoe`, de cabeça para baixo e sem o broto: as fiadas descem da quilha até a borda, que assenta no chão. O sol levou o óleo da
madeira e quase toda a tinta; o que se vê de longe é o dorso claro com as costuras de breu. Uma tábua nova diz que alguém ainda quer salvá-la; o
buraco diz que não deu tempo.

Peças ao longo do eixo, uma por bloco (o casco tem 28 px de boca e passa do bloco dos lados):
  look 0 proa, look 4 popa: a ponta aponta para a `facing` e ocupa o bloco dela e o da frente
  look 1 meio inteiro    look 2 meio remendado, com a tábua nova    look 3 meio furado, com a caverna à vista
Uma canoa de sete blocos: proa (facing norte), 1, 2, 3, popa (facing sul).
"""
import math

import numpy as np

from forge.block.blocks import river_canoe as C
from forge.block.blocks._madeira import flat, local, pick, wood
from forge.core import Paint, noise3

META = dict(name="Canoa Emborcada", name_en="Upturned Canoe", kind="shape", faces=["floor"], k=2, sound="wood",
            looks=["proa", "meio", "remendo", "furo", "popa"], collision=True, quantize="lab", max_colors=48, texture=256,
            look_box={i: (0, 0, 0, 16, 16, 16) for i in range(5)},
            desc="Uma canoa virada para o sol, à espera de breu. Embaixo dela sempre mora alguém pequeno.")

H = 11.5                                         # a borda da canoa em pé: vira o chão
SUN = [(70, 62, 56), (102, 92, 80), (134, 122, 106), (164, 152, 132), (192, 180, 158), (214, 204, 184)]           # madeira que perdeu o óleo
NEW = [(112, 78, 46), (150, 108, 66), (184, 140, 90), (210, 170, 118)]
PITCH = [(24, 22, 26), (40, 36, 38), (62, 56, 54)]
TINT = C.TINT
STRAKES = [(xo, H - y1, H - y0) for xo, y0, y1 in C.STRAKES]               # (fora, y0, y1), já emborcadas: a 0 é a do alto


def hull(i, seed=0, axis="z"):
    """Uma fiada de fora: madeira lavada, a costura de breu na beira de baixo (onde ela monta na vizinha) e, nas duas de baixo, a tinta que sobrou."""
    base = wood(SUN, 2.7 - 0.25 * (i % 2), axis=2, seed=seed + i, patch=0.8, edge=0.5)

    def fn(c):
        rgb = np.array(base(c).rgb, float)
        X, Y, Z = local(c)
        if abs(c["n"][0]) > 0.5 and c["h"] > 3:
            py = np.asarray(c["py"])
            if i >= 2:                                                   # a tinta resiste onde a água não batia, e solta em lascas compridas
                g = noise3(X * 0, Y * 0.9, Z * 0.22, 1.0, seed + 21)
                fica = g > (0.40 if i == 3 else 0.60)
                rgb = np.where(fica[..., None], pick(TINT, 2.0 + 1.4 * (noise3(X, Y, Z * 0.3, 0.8, seed + 4) - 0.3)), rgb)
            t = noise3(X * 0, Y, Z * 0.5, 0.9, seed + 9)
            breu = (py == c["h"] - 1) | ((py == c["h"] - 2) & (t > 0.56))
            rgb = np.where(breu[..., None], pick(PITCH, 0.8 + 1.0 * (t > 0.5)), rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def back(tone=3.3, seed=0):
    """O fundo, que agora é o dorso: a parte mais clara, com a calafetagem escura entre as tábuas."""
    base = wood(SUN, tone, axis=2, seed=seed, patch=0.9, edge=0.0)

    def fn(c):
        rgb = np.array(base(c).rgb, float)
        if c["n"][1] > 0.5:
            X, Y, Z = local(c)
            rgb = np.where((np.abs(np.abs(X) - 3.75) < 0.26)[..., None], pick(PITCH, 1.0 + 1.0 * (noise3(X, Y, Z, 0.8, 5) > 0.5)), rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


RIM = wood(SUN, 2.0, axis=2, seed=31)
KEEL = wood(SUN, 1.6, axis=2, seed=17, edge=0.9)


def sides(m, furo=False, seed=0):
    for s, lado in ((1, "e"), (-1, "w")):
        for i, (xo, y0, y1) in enumerate(STRAKES):
            a, b = sorted((s * (xo - C.THICK), s * xo))
            partes = ((-8, 8),) if not (furo and s > 0 and i in (1, 2)) else ((-8, -3.5 - i), (3.0 - i, 8))
            for n, (z0, z1) in enumerate(partes):
                m.box("root", f"fiada_{lado}{i}{n}", (a, y0, z0), (b, y1, z1), hull(i, seed))
        a, b = sorted((s * 11.0, s * 14.0))
        m.box("root", f"borda_{lado}", (a, 0.0, -8), (b, C.RAIL_H, 8), RIM)


def middle(m, look):
    sides(m, furo=look == 3, seed=look * 3)
    m.box("root", "dorso", (-7.0, H + 5.1, -7.95), (7.0, H + 6.1, 8.05), back(seed=look))
    m.box("root", "quilha", (-1.0, H + 5.5, -7.9), (1.0, H + 7.0, 8.1), KEEL)
    if look == 2:                                                        # a tábua nova, por cima de duas fiadas, com os pregos
        m.box("root", "remendo", (11.75, 5.5, -5.0), (12.75, 12.0, 4.0), patch(0), pivot=(11.75, 5.5, 0), rot=(0, 0, 22.5))
        m.box("root", "remendo_b", (-5.0, H + 5.75, -3.0), (-1.5, H + 6.25, 5.0), patch(3))
        m.box("root", "emplastro_de_breu", (-12.25, 7.0, 1.0), (-11.75, 11.5, 6.0), flat(PITCH[1]), pivot=(-11.75, 7.0, 0), rot=(0, 0, -22.5))
    if look == 3:                                                        # por trás do furo, a caverna e o escuro
        for i, (x0, x1, y0, y1) in enumerate(((8.25, 9.75, 5.0, 9.0), (6.75, 8.25, 9.0, 14.0))):
            m.box("root", f"caverna{i}", (x0, y0, -1.5), (x1, y1, 0.5), wood(SUN, 1.0, axis=1, seed=i))
        m.box("root", "escuro", (-6.5, 1.1, -7.0), (6.5, H + 5.1, 7.0), flat((20, 18, 20)))
        for k, (y, z, L, g) in enumerate(((12.0, -5.5, 2.5, 22.5), (8.5, 2.5, 2.0, -22.5), (6.0, -6.5, 2.0, 0.0))):       # as lascas da tábua partida
            m.box("root", f"lasca{k}", (9.2 + 0.5 * k, y, z), (10.2 + 0.5 * k, y + 1.5, z + L), wood(SUN, 3.6, axis=2, seed=k), pivot=(9.0, y, z), rot=(g, 0, 0))


def patch(seed):
    base = wood(NEW, 1.9, axis=2, seed=seed, edge=0.6)

    def fn(c):
        rgb = np.array(base(c).rgb, float)
        px, py = np.asarray(c["px"]), np.asarray(c["py"])
        if min(c["w"], c["h"]) > 4:                                      # um prego em cada canto
            canto = ((px == 1) | (px == c["w"] - 2)) & ((py == 1) | (py == c["h"] - 2))
            rgb[canto] = PITCH[1]
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def point(m, popa=False):
    """A ponta: cada fiada gira 22,5 graus e fecha na roda, como na canoa em pé."""
    seed = 11 if popa else 4
    for s, lado in ((1, "e"), (-1, "w")):
        def slab(name, xo, w, y0, y1, total, paint):
            lo, hi = sorted((s * (xo - w), s * xo))
            m.box("root", f"{name}_{lado}", (lo, y0, 8 - total), (hi, y1, 8), paint, pivot=(s * xo, 0, 8), rot=(0, s * C.YAW * C.SPIN, 0))
        for i, (xo, y0, y1) in enumerate(STRAKES):
            slab(f"fiada{i}", xo, C.THICK, y0, y1, round(min(xo / math.sin(math.radians(C.YAW)), 32) * 2) / 2, hull(i, seed))
        slab("borda", 14.0, C.RAIL_W, 0.0, C.RAIL_H, 32, RIM)
    for k in range(5):                                                   # o dorso estreita em degraus, da grossura do costado
        z1 = 8 - 4 * k
        h = max(round((8.5 - C.SLOPE * (4 * k + 2)) * 2) / 2 - 1.0, 1.5)
        m.box("root", f"dorso{k}", (-h, H + 5.0 - 0.1 * (k % 2), z1 - 4), (h, H + 6.0 - 0.1 * (k % 2), z1), back(3.3 - 0.2 * (k % 2), seed + k))
    m.box("root", "quilha", (-1.0, H + 5.5, -11.95), (1.0, H + 7.0, 8.05), KEEL)
    for i, (z, y0, y1) in enumerate(((-15.0, 13.0, 18.0), (-18.5, 9.0, 13.5), (-22.0, 5.0, 9.5), (C.END, 0.0, 5.5))):
        w = 1.5 if i % 2 else 1.25                                       # larguras diferentes: iguais, as faces de lado tremem na emenda
        m.box("root", f"roda{i}", (-w, y0, z), (w, y1, z + 5), wood(SUN, 1.9, axis=1, seed=i + 3, edge=0.8))
    if popa:                                                             # a argola da amarra, com um pedaço de corda que ninguém tirou
        m.box("root", "argola", (-0.5, 6.0, C.END - 0.0), (0.5, 8.5, C.END + 2.0), flat((58, 46, 44)))


def model(m, face, look):
    if look in (0, 4):
        point(m, popa=look == 4)
    else:
        middle(m, look)
