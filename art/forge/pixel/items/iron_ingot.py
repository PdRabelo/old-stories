"""Lingote de ferro do mod, "Ferro de molde" (O8-6, ficha fichas/item_iron_ingot.md). Investimento: simples, de
trabalho. Substitui o `minecraft:iron_ingot` na ferraria: o mesmo molde do lingote de aço (os dois leem como família),
mas fosco, cinza mais quente e claro que o aço, com manchas de carepa do fogo e o grão do molde; sem fio polido nem
revenido (esses são do aço). Sai da lingoteira com 2 minérios de ferro ou sucata.

held3d como o aço: o ícone na mão e no chão; o 3D (deitado) só no ninho do braseiro, na bigorna e na tenaz. A geometria
é copiada do steel_ingot de propósito (licoes.md: item que importa função de outro quebra quando o outro muda)."""
import numpy as np

from forge.color import lab_of, mix
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Lingote de Ferro", name_en="Iron Ingot", kind="held3d",
            out="item/iron_ingot.png", stack=64, focus=(19, 11), silhouette="lingote",
            compare=["iron_ingot", "raw_iron"],
            icon_in=("gui", "fixed", "ground", "head", "thirdperson_righthand", "thirdperson_lefthand",
                     "firstperson_righthand", "firstperson_lefthand"),
            desc="Ferro do afloramento, fundido na lingoteira. O metal de todo ferreiro.")

# O molde do steel_ingot (mesmos pontos): topo plano e quatro rampas até a base mais larga.
A, B, C, D = (8.0, 13.0), (20.0, 7.0), (26.0, 10.0), (14.0, 16.0)
A2, B2, C2, D2 = (5.3, 18.0), (20.0, 10.7), (28.7, 15.0), (14.0, 22.3)
_K, _O = 1.14, (16.5, 14.5)


def _sc(p):
    return (_O[0] + (p[0] - _O[0]) * _K, _O[1] + (p[1] - _O[1]) * _K)


A, B, C, D, A2, B2, C2, D2 = map(_sc, (A, B, C, D, A2, B2, C2, D2))
POLYS = dict(top=[A, B, C, D], front=[D, C, C2, D2], end=[A, D, D2, A2], right=[C, B, B2, C2])

# Ferro fosco, cinza neutro puxado ao quente, mais claro que o aço; chapado por face
TOP_RAMP = [(136, 136, 135), (156, 155, 152), (176, 175, 171)]
FRONT_RAMP = [(100, 100, 100), (116, 116, 114), (130, 129, 126)]
END_RAMP = [(74, 74, 78), (88, 88, 90), (102, 101, 101)]
RIGHT_RAMP = [(88, 88, 90), (102, 101, 101), (114, 113, 111)]
GASTO = (192, 190, 184)                          # quina gasta, um tom acima do topo (não é polido)
CAREPA = (66, 68, 78)                            # carepa do fogo: cinza-azulado escuro, nunca preto (lia como buraco)
CAREPA_MEIA = (110, 110, 116)                    # a borda da mancha, quase o tom da face
# Manchas de carepa (polígonos irregulares): uma grande no topo (o foco), uma na frente, uma lasca na ponta esquerda
SCALE_TOP = [(15.6, 11.0), (19.6, 9.0), (21.4, 9.6), (18.6, 11.6), (16.6, 12.8)]   # alongada, de través
SCALE_FRONT = [(21.0, 15.4), (25.6, 13.0), (26.0, 14.0), (22.0, 16.6)]
SCALE_END = [(6.4, 18.2), (8.6, 18.8), (8.2, 20.6), (6.2, 19.8)]
GRAIN = [(11, 14), (13, 16), (21, 10), (23, 12), (17, 15), (25, 11), (12, 12)]   # grão do molde no topo (poucos)
MARK = [(12.2, 12.4), (13.6, 15.0)]              # o talho da lingoteira, como no aço


def _shape(c, kind="lingote"):
    return {k: c.poly(v) for k, v in POLYS.items()}


def silhouettes():
    c = Canvas(32)
    return {"lingote": S.union(*_shape(c).values())}


def _grow(c, poly, k=1.35):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    return c.poly([(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in poly])


def build():
    s = Sprite("iron_ingot", size=32, color="free", focus=META["focus"])
    c = s.c
    f = _shape(c)
    s.silhouette = silhouettes()["lingote"]
    s.part("top", f["top"], TOP_RAMP, material="plain", normal=(-0.2, -0.9, 1.0), z=3)
    s.part("front", f["front"], FRONT_RAMP, material="plain", normal=(0.3, 0.7, 0.6), z=2)
    s.part("end", f["end"], END_RAMP, material="plain", normal=(-0.8, 0.3, 0.6), z=1)
    s.part("right", f["right"], RIGHT_RAMP, material="plain", normal=(0.8, -0.2, 0.6), z=0)
    # quinas gastas (as de perto), um tom acima: lê fosco, não polido
    s.touch(c.path([(D[0] + 0.8, D[1] - 0.9), (C[0] - 0.8, C[1] - 0.6)], 0.45) & f["top"], GASTO)
    s.touch(c.path([(A[0] + 0.9, A[1] + 0.2), (D[0] - 0.4, D[1] - 0.7)], 0.4) & f["top"], TOP_RAMP[2])
    # grão do molde: um texel um tom abaixo, espalhado
    for x, y in GRAIN:
        px = Mask(np.zeros((32, 32), bool))
        px.a[y, x] = True
        s.touch(px & f["top"], TOP_RAMP[0])
    # carepa: borda meia, miolo preto
    for poly, face in ((SCALE_TOP, "top"), (SCALE_FRONT, "front")):
        s.touch(_grow(c, poly) & f[face], CAREPA_MEIA)
        s.touch(c.poly(poly) & f[face], CAREPA)
    s.touch(c.path(MARK, 0.45) & f["top"], END_RAMP[0])
    return s


# ---------------------------------------------------------------- modelo 3D
# Igual ao do aço: em pé (+Y), topo largo em +Z, 2 px de espessura centrados em z = 0. Carepa em manchas no topo e
# nas rampas, nas mesmas regiões do ícone (meio do topo, ponta +Y na frente).
HALF_LEN = 4.5
RAMP3D = [END_RAMP[0], FRONT_RAMP[0], FRONT_RAMP[1], TOP_RAMP[1], TOP_RAMP[2]]
SCALE3D = [((-0.2, 0.6), 0.6)]                    # uma mancha alongada de través, como no ícone   # (x, y), raio no plano


def _carepa(c, f, lab):
    X, Y = np.asarray(c["X"], float), np.asarray(c["Y"], float)
    lab = lab.copy()
    for (x0, y0), r in SCALE3D:
        d = np.hypot((X - x0) * 0.45, (Y - y0) * 1.2)
        lab[d < r * 1.35] = mix(lab[d < r * 1.35], lab_of(CAREPA_MEIA), 0.7)
        lab[d < r] = mix(lab[d < r], lab_of(CAREPA), 0.6)
    edge = (c["face"] == "south") & (np.asarray(c["Z"], float) > 0.9) & (X > 1.2)
    lab[edge] = mix(lab[edge], lab_of(GASTO), 0.6)
    return lab


def model3d():
    """O trapézio do aço em ferro fosco, com carepa."""
    m = Model("iron_ingot", texture=64, k=2, color="free")
    m.bone("root")
    iron = surface("plain", RAMP3D, span=(-HALF_LEN, HALF_LEN), post=_carepa)
    m.box("root", "base", (-2.25, -HALF_LEN, -1), (2.25, HALF_LEN, 0), iron)
    m.box("root", "top", (-1.75, -4, 0), (1.75, 4, 1), iron)
    return dict(model=m, hold="held", grip=(0, 0, 0), display=None)
