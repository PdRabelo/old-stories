"""Cajado Chamuscado (família staff, tier 2; ficha art/forge/fichas/item_scorched_staff.md). Uma vara reta de freixo, do torneiro
da vila, que já ensinou três aprendizes: a cabeça rachou e queimou de tanta bola de fogo errada, e alguém fechou a racha com arame
de cobre e uma pedra de corisco no meio, "para o fogo achar o caminho". Três talhos, um por aprendiz. Ponto focal: o risco cor de palha
da pedra entre as duas pontas de carvão. Nada do Véu: ele é coisa de muito mais tarde (usuário, 2026-12-31)."""
import numpy as np

from forge.core import Model
from forge.pixel.items import _cajado as C
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items import corisco
from forge.pixel.items._oficio import cols

META = dict(name="Cajado Chamuscado", name_en="Scorched Staff", kind="held3d", out="item/scorched_staff.png",
            focus=(24, 7), compare=["ford_spear", "iron_spear"],
            desc="Três aprendizes o usaram antes. Os três acertaram a Bola de Fogo, uma hora.")

WIRE = cols("35170e", "6b3018", "a35528", "d28246", "f0b67c")                 # arame de cobre
THUNDER = np.array(corisco.STONE, float)
STREAK = np.array([corisco.STREAK_EDGE, corisco.STREAK, corisco.HEART], float)
BURN = 13.0                                                                    # daqui para cima, queimado


def _char(X, Y, Z):
    return (Y - BURN) * 2


def ash(seed, base=3):
    return V.wood(O.ASH, base=base, seed=seed, char=_char)


def wire():
    def fn(X, Y, Z, c):
        k = np.floor(Y * 2).astype(int) % 2
        lit = {"east": 1, "west": -1}.get(c["face"], 0)
        return WIRE[np.clip(np.where(k == 0, 1, 3) + lit, 0, 4)]
    return O.solid(fn)


def thunderstone(cy):
    """A pedra escura e lisa, com o raio preso descendo em ziguezague por cada face."""
    def fn(X, Y, Z, c):
        across = {"east": -Z, "west": Z}.get(c["face"], X)
        lit = {"up": 2, "east": 1, "north": 0, "south": 0, "west": -1, "down": -2}[c["face"]]
        tone = np.clip(2 + lit + (Y > cy + 1) * 1 - (Y < cy - 1.5) * 1, 0, 5).astype(int)
        rgb = THUNDER[np.broadcast_to(tone, X.shape)].copy()
        if c["face"] in ("up", "down"):
            return rgb
        step = np.floor((Y - cy) * 2).astype(int)
        path = np.array([-0.25, -0.75, -0.25, 0.25, 0.75, 0.25])[step % 6]
        d = np.abs(across - path)
        rgb[d < 0.6] = STREAK[0]
        rgb[d < 0.3] = STREAK[1]
        rgb[(d < 0.3) & (np.abs(Y - cy) < 0.8)] = STREAK[2]
        return rgb
    return O.solid(fn)


def model3d():
    m = Model("scorched_staff", texture=128, k=2, color="free")
    m.bone("root")
    V.pole(m, "pole", [(-15.0, -3.5, 0.75, 0.0), (-3.5, 9.0, 0.75, 0.0), (9.0, 15.0, 1.0, 0.0)], ash(310))
    O.octo(m, "foot", 0.75, (-16.0, -14.5), V.wood(O.ASH, base=1, seed=311), inflate=0.08)
    O.octo(m, "grip", 1.0, (-3.0, 3.0), O.leather, inflate=0.02)
    # três talhos iguais, um por aprendiz
    for n, y in enumerate((5.0, 6.0, 7.0)):
        O.box(m, f"notch{n}", (0.0, 1.0), (y, y + 0.5), (-1.0, 0.0), O.solid(
            lambda X, Y, Z, c: np.broadcast_to(V.CUT[3 if c["face"] in ("up", "east") else 1], X.shape + (3,))), inflate=0.03)
    # a racha: duas pontas de carvão, a de fora mais curta, partida
    a, b = ash(320), ash(321)
    O.box(m, "prong_a", (-1.5, 0.0), (14.5, 19.0), (-1.0, 1.0), a, pivot=(-0.75, 14.5, 0), rot=(0, 0, 22.5))
    O.box(m, "prong_a2", (-3.25, -1.75), (18.0, 22.0), (-0.75, 0.75), a, pivot=(-2.6, 18.0, 0), rot=(0, 0, 0))
    O.box(m, "prong_a3", (-3.0, -2.0), (21.5, 24.0), (-0.5, 0.5), a, pivot=(-2.6, 21.5, 0), rot=(0, 0, -22.5))
    O.box(m, "prong_b", (0.0, 1.5), (14.5, 18.5), (-1.0, 1.0), b, pivot=(0.75, 14.5, 0), rot=(0, 0, -22.5))
    O.box(m, "prong_b2", (1.75, 2.75), (17.5, 20.0), (-0.5, 0.5), b, pivot=(2.2, 17.5, 0), rot=(0, 0, 0))
    # o arame: um aperto embaixo da racha e uma volta solta
    O.octo(m, "wire", 1.25, (12.0, 14.5), wire(), inflate=0.02)
    O.box(m, "wire_b", (-2.0, 2.0), (15.5, 16.0), (-1.25, 1.25), wire(), pivot=(0, 15.75, 0), rot=(0, 0, 22.5))
    O.box(m, "wire_end", (1.25, 1.75), (10.0, 12.5), (0.5, 1.0), wire(), pivot=(1.25, 12.5, 0.75), rot=(0, 0, 22.5))
    # a pedra de corisco, uma gota torta presa entre as pontas
    kw = dict(pivot=(0, 18.0, 0), rot=(0, 0, -22.5), tags=("light:4",))
    stone = thunderstone(18.0)
    O.box(m, "stone", (-1.5, 1.5), (16.0, 19.5), (-1.25, 1.25), stone, **kw)
    O.box(m, "stone_t", (-1.0, 1.0), (19.5, 21.0), (-0.75, 0.75), stone, **kw)
    return dict(model=m, hold="staff", grip=(0, 0.0, 0), display=C.POSE)


PRONG_A = C.Trace([(13, 0.5), (18, 4.0), (23, 4.2), (27, 2.6)], [1.6, 1.4, 1.2, 0.7])
PRONG_B = C.Trace([(13, -0.5), (17, -3.8), (21, -4.2)], [1.6, 1.3, 1.0])


def build():
    ic = O.Icon((13, 18))
    V.strip(ic, -25, 13, -1, 1, O.ASH, seed=310, char=lambda a, b: a - 9 + (b % 2))
    V.strip(ic, 8, 14, -2, 2, O.ASH, seed=312, char=lambda a, b: a - 9 + (b % 2))
    for x, y, a, b in ic.each():
        for tr in (PRONG_A, PRONG_B):
            ok, u, n, r = tr.at(a, b)
            if ok:
                ic.put(x, y, V.CHAR[2 + (C.light(n, r) > 0) - (C.light(n, r) < 0)], "char")
        if -4 <= a <= 3 and abs(b) <= 2:
            ic.put(x, y, O.LEATHER[[1, 3, 2][(a + (b + 2) // 2) % 3] + (b < -1) - (b > 1)], "grip")
        if a in (5, 7) and -1 <= b <= 0:
            ic.put(x, y, V.CUT[3], "cut")
        if 10 <= a <= 13 and abs(b) <= 2:
            ic.put(x, y, WIRE[(3 if (a + (b + 4) // 2) % 2 else 1) + (b < 0)], "wire")
        s = (b + 0.1) + 0.25 * (a - 18)
        if 14 <= a <= 22 and abs(s) <= (2.1 if 15 <= a < 20 else 1.2):
            vein = abs(s - (0.6 if a % 4 < 2 else -0.4)) <= 0.5 and 15 <= a <= 21
            ic.put(x, y, corisco.STREAK if vein else corisco.STONE[4 if s < -1.2 else 3 if s < 0.4 else 2], "gem")
    ink = dict(V.INK, wood=(O.ASH[0], O.ASH[0]), grip=O.INK["grip"], wire=(WIRE[0], WIRE[0]), gem=(corisco.STONE[0], corisco.STONE[0]))
    for q in [q for q in ic.px if not (2 <= q[0] <= 29 and 2 <= q[1] <= 29)]:
        del ic.px[q], ic.parts[q]
    return O.draw_icon(V.Sprite("scorched_staff", size=32, color="free", focus=META["focus"], max_colors=32), ic.outline(ink))
