"""Lingote de aço, "Barra de revenido" (O8-6 de docs/OFICIOS_FERRARIA.md, ficha fichas/item_steel_ingot.md).
Investimento: de ofício, um passo acima do ferro. Barra de lingote mais comprida e baixa que a do ferro, aço
cinza-azulado mais escuro e frio que o ferro vanilla, com as cores de revenido (palha, bronze, púrpura, azul) só nas
quinas e numa ponta do topo, a quina de cima polida quase branca e o talho da lingoteira atravessado no topo. Sai do
cadinho com ferro e carvão (liga de receita fixa, seção 5.2).

held3d: o 3D (deitado) aparece no ninho do braseiro, na bigorna e na tenaz."""
import numpy as np

from forge.color import lab_of, mix
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Lingote de Aço", name_en="Steel Ingot", kind="held3d",
            out="item/steel_ingot.png", stack=64, focus=(21, 12), silhouette="lingote",
            compare=["iron_ingot", "veiled_iron_ingot"],
            # na mão e no chão, o ícone como o lingote de ferro do jogo; o 3D só no braseiro, na bigorna e na tenaz
            icon_in=("gui", "fixed", "ground", "head", "thirdperson_righthand", "thirdperson_lefthand",
                     "firstperson_righthand", "firstperson_lefthand"),
            desc="Ferro e carvão fundidos juntos. Mais duro que o ferro, pede têmpera em óleo.")

# Lingote de molde em perspectiva: topo plano, as quatro rampas descendo até a base mais larga. Visíveis: o topo, a
# rampa da frente (lado comprido de perto), a da ponta esquerda e uma lasca da ponta direita.
A, B, C, D = (8.0, 13.0), (20.0, 7.0), (26.0, 10.0), (14.0, 16.0)          # topo
A2, B2, C2, D2 = (5.3, 18.0), (20.0, 10.7), (28.7, 15.0), (14.0, 22.3)      # base (5 px abaixo, 1,5 px para fora)
_K, _O = 1.14, (16.5, 14.5)                                                  # um pouco maior no slot


def _sc(p):
    return (_O[0] + (p[0] - _O[0]) * _K, _O[1] + (p[1] - _O[1]) * _K)


A, B, C, D, A2, B2, C2, D2 = map(_sc, (A, B, C, D, A2, B2, C2, D2))
POLYS = dict(top=[A, B, C, D], front=[D, C, C2, D2], end=[A, D, D2, A2], right=[C, B, B2, C2])

# Aço frio em tons chapados por face (k=2, como as armas)
TOP_RAMP = [(108, 126, 144), (126, 144, 162), (146, 164, 180)]
FRONT_RAMP = [(80, 96, 114), (98, 116, 134), (112, 130, 148)]
END_RAMP = [(58, 70, 88), (70, 84, 102), (84, 100, 118)]
RIGHT_RAMP = [(70, 84, 102), (86, 102, 120), (98, 116, 134)]
POLIDO = (232, 240, 246)
# Revenido (têmpera em óleo): palha -> bronze -> púrpura -> azul, só na ponta direita
REVENIDO = [(214, 182, 106), (176, 120, 72), (124, 80, 122), (72, 104, 170)]
MARK = [(12.2, 12.4), (13.6, 15.0)]                                         # talho da lingoteira, atravessado


def _shape(c, kind="lingote"):
    return {k: c.poly(v) for k, v in POLYS.items()}


def silhouettes():
    c = Canvas(32)
    return {"lingote": S.union(*_shape(c).values())}


def _t(c, p0, p1):
    """Posição de cada texel ao longo de p0 -> p1 (0 a 1)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    return ((c.X + 0.5 - p0[0]) * dx + (c.Y + 0.5 - p0[1]) * dy) / (dx * dx + dy * dy)


def build():
    s = Sprite("steel_ingot", size=32, color="free", focus=META["focus"])
    c = s.c
    f = _shape(c)
    s.silhouette = silhouettes()["lingote"]
    s.part("top", f["top"], TOP_RAMP, material="plain", normal=(-0.2, -0.9, 1.0), z=3)
    s.part("front", f["front"], FRONT_RAMP, material="plain", normal=(0.3, 0.7, 0.6), z=2)
    s.part("end", f["end"], END_RAMP, material="plain", normal=(-0.8, 0.3, 0.6), z=1)
    s.part("right", f["right"], RIGHT_RAMP, material="plain", normal=(0.8, -0.2, 0.6), z=0)
    # quina polida: o fio entre o topo e a frente, de D até onde o revenido começa
    u = _t(c, D, C)
    edge = c.path([(D[0] + 0.8, D[1] - 0.9), (C[0] - 0.6, C[1] - 0.6)], 0.55) & f["top"]
    s.touch(edge & Mask((u > 0.06) & (u < 0.70)), POLIDO)
    # revenido na ponta direita: palha onde o polido acaba, azul no fim; misturado ao aço de cada face
    for i, col in enumerate(REVENIDO):
        lo, hi = 0.70 + 0.08 * i, (0.70 + 0.08 * (i + 1)) if i < 3 else 9.0
        band = Mask((u >= lo) & (u < hi))
        s.touch(edge & band, col)
        s.touch(f["front"] & band, _mix(col, FRONT_RAMP[1], 0.45))
    v = _t(c, C, B)                                                       # a lasca da ponta direita, de C a B
    for i, col in enumerate(REVENIDO[1:]):
        s.touch(f["right"] & Mask((v >= i / 3) & (v < (i + 1) / 3 + (9 if i == 2 else 0))),
                _mix(col, RIGHT_RAMP[1], 0.5))
    # brilho rasante logo abaixo do fio (a frente não fica chapada) e um gasto claro no pé da ponta esquerda
    sheen = c.path([(D[0] + 0.4, D[1] + 0.9), (C[0] - 2.5, C[1] + 0.9)], 0.45) & f["front"]
    s.touch(sheen & Mask(u < 0.66), FRONT_RAMP[2])
    s.touch(c.path([(A2[0] + 1.0, A2[1] - 0.6), (D2[0] - 1.5, D2[1] - 0.9)], 0.4) & f["end"], END_RAMP[2])
    rim = c.path([(C[0] - 0.6, C[1] - 0.2), (B[0] + 0.4, B[1] + 0.7)], 0.45) & f["top"]
    s.touch(rim, _mix(REVENIDO[3], TOP_RAMP[1], 0.5))
    s.touch(c.path(MARK, 0.45) & f["top"], END_RAMP[0])
    return s


def _mix(a, b, k):
    return tuple(round(a[i] * k + b[i] * (1 - k)) for i in range(3))


# ---------------------------------------------------------------- modelo 3D
# Só aparece no braseiro, na bigorna e na tenaz (contexto NONE; SmithPieceRender deita a peça). Autorado em pé (+Y),
# topo largo em +Z, 2 px de espessura centrados em z = 0 (a meia espessura de 1 px do LYING_HALF).
HALF_LEN = 4.5
RAMP3D = [END_RAMP[0], FRONT_RAMP[0], FRONT_RAMP[1], TOP_RAMP[1], TOP_RAMP[2]]


def _revenido(c, f, lab):
    t = (np.asarray(c["Y"], float) + HALF_LEN) / (2 * HALF_LEN)
    side = c["face"] != "south"                       # o topo (+Z) fica limpo; o calor corre nas rampas e na ponta
    lab = lab.copy()
    X, Z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
    polish = (c["face"] == "south") & (Z > 0.9) & (X > 1.2) & (t < 0.74)     # o fio polido do topo, como no ícone
    lab[polish] = mix(lab[polish], lab_of(POLIDO), 0.7)
    for i, col in enumerate(REVENIDO):
        lo, hi = 0.74 + 0.065 * i, (0.74 + 0.065 * (i + 1)) if i < 3 else 9.0
        m = side & (t >= lo) & (t < hi)
        if np.any(m):
            lab[m] = mix(lab[m], lab_of(col), 0.75 if i == 0 else 0.55)
    return lab


def model3d():
    """Trapézio em dois degraus: base 4,5 x 9 x 1 e topo 3,5 x 8 x 1; revenido na ponta +Y."""
    m = Model("steel_ingot", texture=64, k=2, color="free")
    m.bone("root")
    steel = surface("plain", RAMP3D, span=(-HALF_LEN, HALF_LEN), post=_revenido)
    m.box("root", "base", (-2.25, -HALF_LEN, -1), (2.25, HALF_LEN, 0), steel)
    m.box("root", "top", (-1.75, -4, 0), (1.75, 4, 1), steel)
    return dict(model=m, hold="held", grip=(0, 0, 0), display=None)
