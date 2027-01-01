"""Rede de Pesca (Vau): pendurada a secar na parede ou entre estacas, emendando com a vizinha.

A ideia: uma barriga de malha aberta, que sai da parede e cai com o peso, com boias de cortiça na corda de cima e pesos de
barro na de baixo. O buraco é de verdade (transparente).

A rede desce além do bloco (até quase meio bloco abaixo): em três panos (sai, cai a prumo, volta para a parede). A barra
de baixo faz um arco por bloco. As pontas (left, right, single) puxam a beirada para dentro, ganham a corda lateral e o
torno de madeira cravado na parede.
"""
import math

import numpy as np

from forge.block.blocks import _net as N
from forge.block.blocks import _vau as V
from forge.core import Paint

META = dict(name="Rede de Pesca", name_en="Fishing Net", kind="connected", support="wall", variants=3, weights=[4, 2, 2],
            k=2, texture=256, sound="wool", collision=False, outline="bounds", quantize="lab", max_colors=32,
            backdrop="wall", desc="Malha de casca de salgueiro posta a secar, com as boias e os pesos.")

SIN, COS = math.sin(math.radians(22.5)), math.cos(math.radians(22.5))
Y_TOP, Z_TOP = 14.5, 1.5
LA, LB, LC = 9.0, 5.0, 9.0
YB, ZB = Y_TOP - LA * COS, Z_TOP - LA * SIN
YC = YB - LB


def hem(u):
    """Até onde a malha desce em cada ponto: um arco por bloco, o fundo um pouco fora do meio."""
    t = np.clip(np.asarray(u, float) / 16.0, 0, 1)
    return 18.0 + 4.75 * np.sin(np.pi * t ** 0.85) ** 0.8


def side(v):
    """Quanto a beirada solta entra, na profundidade v: a rede cintura entre a corda de cima e o peso de baixo."""
    return 0.4 + 2.6 * np.sin(np.pi * np.clip(np.asarray(v, float) / 23.0, 0, 1))


def at(v):
    """(y, z) do pano na profundidade v."""
    if v <= LA:
        return Y_TOP - v * COS, Z_TOP - v * SIN
    if v <= LA + LB:
        return YB - (v - LA), ZB
    w = v - LA - LB
    return YC - w * COS, ZB + w * SIN


def panel(v0, left, right, variant):
    def fn(c):
        u = np.asarray(c["X"], float) + 8.0
        v = v0 + (c["cube"].to[1] - np.asarray(c["Y"], float))
        rgb, keep = N.net_rgb(u, v, wet=15.0)
        top, bottom = hem(u), hem(u) - 1.2
        # o rasgo: um buraco maior com dois fios soltos
        if variant == 1:
            hole = ((u - 9.5) / 4.0) ** 2 + ((v - 11.5) / 5.0) ** 2 < 1
            fios = ((np.abs(u - (6.5 + (v - 6) * 0.2)) < 0.4) & (v < 14.5)) | ((np.abs(u - 12.0) < 0.4) & (v > 9.5) & (v < 16))
            keep = (keep & ~hole) | (hole & fios)
        # o remendo: malha miúda, de cordão novo, e um talo de erva do rio preso
        if variant == 2:
            patch = (((u - 5.0) / 3.6) ** 2 + ((v - 8.0) / 3.4) ** 2 < 1)
            miuda = (np.mod(np.floor(u * 2) + np.floor(v * 2), 4) == 0) | (np.mod(np.floor(u * 2) - np.floor(v * 2), 4) == 0)
            rgb = np.where((patch & miuda & ~keep)[..., None], np.array(V.CORD[3], float), rgb)
            keep = keep | (patch & miuda)
            stem = (np.abs(u - (11.0 + 0.9 * np.sin(v * 0.6))) < 0.5) & (v > 9) & (v < 19)
            leaf = (np.abs(u - (11.0 + 0.9 * np.sin(v * 0.6)) - np.where(np.mod(np.floor(v / 2), 2) == 0, 1.0, -1.0)) < 0.6) & (v > 11) & (
                v < 19) & (np.mod(v, 2) < 1.2)
            rgb = np.where(stem[..., None], np.array(V.LEAF[1], float), rgb)
            rgb = np.where(leaf[..., None], np.array(V.LEAF[2], float), rgb)
            keep = keep | stem | leaf
        # a corda da barra e a de cima
        band = (v >= bottom) & (v < top)
        rgb = np.where(band[..., None], N.rope_rgb(u, v), rgb)
        keep = (keep | band) & (v < top)
        # as pontas: corta fora da beirada e passa a corda lateral por ela
        for on, x in ((left, u), (right, 16.0 - u)):
            if not on:
                continue
            e = side(v)
            cord = (x >= e) & (x < e + 1.0) & (v < top)
            rgb = np.where(cord[..., None], N.rope_rgb(v, x), rgb)
            keep = (keep & (x >= e + 1.0)) | cord
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True
    return fn


def net(m, left, right, variant):
    m.card("root", "pano_alto", (-8, Y_TOP - LA, Z_TOP), (8, Y_TOP, Z_TOP), panel(0.0, left, right, variant),
           pivot=(0, Y_TOP, Z_TOP), rot=(22.5, 0, 0))
    m.card("root", "pano_meio", (-8, YB - LB, ZB), (8, YB, ZB), panel(LA, left, right, variant))
    m.card("root", "pano_baixo", (-8, YC - LC, ZB), (8, YC, ZB), panel(LA + LB, left, right, variant),
           pivot=(0, YC, ZB), rot=(-22.5, 0, 0))


def head_rope(m, left, right):
    """A corda de cima, que afrouxa um pouco no meio de cada bloco."""
    xa = -7.5 if left else -8.0
    xb = 7.5 if right else 8.0
    for name, a, b, y in (("corda0", xa, -3.5, 14.25), ("corda1", -3.5, 4.0, 13.75), ("corda2", 4.0, xb, 14.25)):
        m.box("root", name, (a, y - 0.5, Z_TOP - 0.75), (b, y + 0.5, Z_TOP + 0.25), V.cord_paint("x", ramp=N.TWINE, pitch=4.0),
              inflate=1 / 64 if name == "corda1" else 0.0)


def peg(m, x, name):
    """O torno de madeira cravado na parede, com duas voltas de cordão na ponta."""
    m.box("root", f"{name}_torno", (x - 0.75, 14.5, 0.0), (x + 0.75, 16.0, 8.0),
          V.cord_paint("z", ramp=V.WET_WOOD, pitch=8.0, across=0.3))
    m.box("root", f"{name}_volta", (x - 1.25, 13.0, Z_TOP - 1.25), (x + 1.25, 15.5, Z_TOP + 0.75),
          V.cord_paint("y", ramp=N.TWINE, pitch=2.0))


# boias: (x, larga, alta, quanto pende)   pesos: (x, larga, alta)
FLOATS = [[(-4.0, 2.0, 2.0, 0.0), (4.5, 3.0, 2.5, 0.0)],
          [(1.0, 2.5, 2.0, 1.0)],
          [(-5.5, 2.5, 2.0, 0.0), (-2.5, 1.5, 1.5, 0.0), (5.0, 2.0, 2.0, 0.5)]]
SINKERS = [[(-4.5, 1.5, 2.5), (2.5, 2.0, 2.0)], [(-2.0, 2.0, 2.0), (1.0, 1.5, 1.5), (5.5, 1.5, 2.5)], [(3.5, 2.0, 3.0)]]


def floats(m, variant, left, right):
    for i, (x, w, h, drop) in enumerate(FLOATS[variant]):
        if (left and x - w / 2 < -5.0) or (right and x + w / 2 > 5.0):        # ali passa a corda lateral
            continue
        y = 12.75 - drop
        # o miolo mais largo que os topos: cortiça roliça, não caixote
        N.ball(m, f"boia{i}", N.CORK, x, y, Z_TOP - 1.25, w, h, 2.0)
        N.ball(m, f"boia{i}_meio", N.CORK, x, y, Z_TOP - 1.25, w + 1.0, h - 1.0, 1.5)
        if drop:
            m.box("root", f"boia{i}_fio", (x - 0.25, y + h / 2, Z_TOP - 0.5), (x + 0.25, y + h / 2 + 0.5 + drop, Z_TOP),
                  V.cord_paint("y", ramp=N.TWINE, pitch=2.0))


def sinkers(m, variant, left, right):
    for i, (x, w, h) in enumerate(SINKERS[variant]):
        u = x + 8.0
        if (left and u < 3.5) or (right and u > 12.5):
            continue
        v = float(hem(u)) - 0.6
        y, z = at(v)
        N.ball(m, f"peso{i}", N.CLAY, x, y - h / 2 + 0.25, z, w, h)


def model(m, part, variant):
    left, right = part in ("single", "left"), part in ("single", "right")
    net(m, left, right, variant)
    head_rope(m, left, right)
    if left:
        peg(m, -6.5, "a")
    if right:
        peg(m, 6.5, "b")
    floats(m, variant, left, right)
    sinkers(m, variant, left, right)
