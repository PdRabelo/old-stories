"""Cajado armilar (família staff, tier 2; ficha art/forge/fichas/item_armillary_staff.md). Instrumento do Colegiado Arcano:
um meridiano de aço aberto de um lado, um anel de latão graduado que corre deitado, e no eixo, entre dois pinos, um cristal
do Véu lapidado. Serve para medir o quanto o Véu está fino; quem conjura com ele usa a mesma conta ao contrário. Ponto focal:
o cristal, que respira na textura (nunca halo)."""
import math

import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _cajado as C
from forge.pixel.items import _oficio as O
from forge.pixel.items import _smithy as S
from forge.pixel.items import _vau as V
from forge.pixel.items._oficio import cols

META = dict(name="Cajado armilar", name_en="Armillary Staff", kind="held3d", out="item/armillary_staff.png",
            focus=(19, 9), compare=["trident", "steel_short_sword"], animate=S.PULSE_ANIM,
            desc="O Colegiado mede o Véu com anéis de aço e latão. A pedra do meio deveria estar parada.")

STEEL = cols("1e2632", "2e3a4a", "445468", "5e7086", "7e92a8", "a4b6c8", "cad8e2", "f0f6f8")     # o da espada de aço
BRASS = cols("2e1d10", "5a3c1a", "8d6428", "bd9142", "dfbe72", "f6e6ae")
EBONY = cols("120e14", "211a22", "332831", "493a42", "64505a", "826c74")                      # madeira tinta, quase roxa
HIDE = cols("0f161f", "1b2836", "2a3d4e", "3d5568", "557084")                                  # couro tingido de azul

CY, R = 20.0, 7.0                                                                         # centro e raio do meridiano


def steel(base):
    return O.iron(base, STEEL)


def brass(base):
    return O.iron(base, BRASS)


def hide():
    def fn(X, Y, Z, c):
        k = np.floor((Y + 0.4 * X) * 2).astype(int) % 3
        return HIDE[np.choose(k, [1, 3, 2])]
    return O.solid(fn)


def scale_paint(n):
    """O anel graduado: latão liso em cima e, na fileira de baixo, um traço a cada cinco texels (a escala). O trecho 0 leva
    a marca do zero, na altura toda."""
    def fn(X, Y, Z, c):
        f = c["face"]
        U = Z if f in ("east", "west") or (f in ("up", "down") and n // 2 % 2 == 0) else X
        k = np.floor(U * 2).astype(int)
        v = np.full(X.shape, {"up": 5, "down": 1}.get(f, 4))
        if f not in ("up", "down"):
            low = Y < CY - 1.0
            v = np.where(low, np.where((k + 2 * n) % 5 == 0, 1, 3), v)
            v = np.where((n == 0) & (k == 0), 0, v)
        return BRASS[v]
    return O.solid(fn)


def model3d(t=0.0):
    p = S.pulse(t)
    m = Model("armillary_staff", texture=128, k=2, color="free")
    m.bone("root")
    wood = lambda seed, base=3: V.wood(EBONY, base=base, seed=seed)
    # a haste: reta, torneada, com ponteira de aço
    O.octo(m, "pole_low", 0.75, (-12.0, -3.0), wood(21))
    O.octo(m, "pole_mid", 0.75, (3.0, 8.5), wood(22))
    O.octo(m, "bead_low", 1.0, (-7.0, -6.0), brass(3), inflate=-0.02)
    O.octo(m, "shoe", 1.0, (-13.0, -10.5), steel(3), inflate=0.02)
    O.sym(m, "shoe_mid", 0.75, (-14.5, -13.0), 0.75, steel(2))
    O.sym(m, "shoe_tip", 0.25, (-15.5, -14.5), 0.25, steel(5))
    O.octo(m, "grip", 1.0, (-3.0, 3.0), hide(), inflate=0.01)
    O.octo(m, "ring_b", 1.25, (-3.5, -3.0), brass(3), inflate=-0.02)
    O.octo(m, "ring_t", 1.25, (3.0, 3.5), brass(4), inflate=-0.01)
    # o colo: abre em três degraus de aço até o berço do meridiano
    O.octo(m, "neck_a", 1.0, (8.5, 10.5), steel(3), inflate=0.01)
    O.octo(m, "neck_ring", 1.5, (10.5, 11.0), brass(4), inflate=-0.01)
    O.octo(m, "neck_b", 1.25, (11.0, 12.5), steel(2), inflate=0.01)
    # o meridiano: aço, de -157 a 112 graus (aberto em cima, do lado da sombra); 0 = +Y
    side = 2 * R * math.tan(math.radians(11.25))                                       # lado do polígono de 16
    step = round(side * 2) / 2
    for n, k in enumerate(range(-7, 9)):                                               # k * 22,5 = ângulo do centro do trecho
        if k in (-1, -2, -3):
            continue                                                                   # a abertura
        a = math.radians(k * 22.5)
        cx, cy = R * math.sin(a), CY + R * math.cos(a)
        d = k * 22.5 + 90
        r = math.radians(d)
        p0 = (cx - step / 2 * math.sin(r), cy - step / 2 * math.cos(r))
        C.limb(m, f"mer{n}", p0, d, step, 0.5, 0.75, lambda ax, n=n: steel(4 if n % 5 else 5), inflate=-0.02 * (n % 2) + 0.01)
    # as pontas da abertura: botões de latão, desencontrados
    for n, k in enumerate((-0.5, -3.5)):
        a = math.radians(k * 22.5)
        O.diamond(m, f"stop{n}", R * math.sin(a), CY + R * math.cos(a), 1.5 if n else 2.0, 1.0, brass(4))
    # o anel graduado, deitado, por fora do meridiano
    Rb = 5.5
    sb = round(2 * Rb * math.tan(math.radians(22.5)) * 2) / 2
    for n in range(8):
        rot = (n % 2) * 45
        q = n // 2                                                                      # lado +X, +Z, -X, -Z
        sx, sz = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]
        if sx:
            x = (Rb - 0.25, Rb + 0.25) if sx > 0 else (-Rb - 0.25, -Rb + 0.25)
            O.box(m, f"eq{n}", x, (CY - 1.5, CY - 0.5), (-sb / 2, sb / 2), scale_paint(n), pivot=(0, CY, 0), rot=(0, rot, 0),
                  inflate=-0.01 * (n % 2))
        else:
            z = (Rb - 0.25, Rb + 0.25) if sz > 0 else (-Rb - 0.25, -Rb + 0.25)
            O.box(m, f"eq{n}", (-sb / 2, sb / 2), (CY - 1.5, CY - 0.5), z, scale_paint(n), pivot=(0, CY, 0), rot=(0, rot, 0),
                  inflate=-0.01 * (n % 2))
    # os pinos do eixo e o cristal lapidado
    O.sym(m, "pin_b", 0.5, (12.5, 15.0), 0.5, brass(3))
    O.sym(m, "pin_t", 0.25, (25.5, 27.0), 0.25, brass(4))
    gem = C.crystal_paint(CY, 5.5, 1.5, pulse=p, base=1.7)
    facet = C.crystal_paint(CY, 5.5, 1.5, pulse=p, base=1.0, core=False)
    tip = C.crystal_paint(CY, 5.5, 1.0, pulse=p, base=2.4, core=False)
    lum = ("light:12",)
    kw = dict(pivot=(0, CY, 0), rot=(0, 45, 0), tags=lum)
    O.sym(m, "gem_a", 1.5, (17.5, 22.5), 1.5, gem, tags=lum, inflate=0.05)
    O.sym(m, "gem_a45", 1.5, (17.0, 23.0), 1.5, facet, inflate=-0.05, **kw)
    # as pontas lapidadas: em cada uma, dois cubos a 45 graus, um para cada vista, e o bico aceso
    for n, (y, sg) in enumerate(((23.0, 1), (17.0, -1))):
        O.sym(m, f"bevel_x{n}", 1.0, (y - 1.0, y + 1.0), 1.0, tip, pivot=(0, y, 0), rot=(0, 0, 45), tags=lum, inflate=0.02)
        O.sym(m, f"bevel_z{n}", 1.0, (y - 1.0, y + 1.0), 1.0, tip, pivot=(0, y, 0), rot=(45, 0, 0), tags=lum, inflate=0.04)
        O.sym(m, f"beak{n}", 0.5, tuple(sorted((y, y + sg * 2.5))), 0.5, tip, tags=("glow",))
    # o ponteiro, no alto do meridiano
    O.sym(m, "needle_a", 0.75, (27.0, 28.0), 0.75, brass(3), inflate=0.02)
    O.sym(m, "needle_b", 0.5, (28.0, 29.0), 0.5, steel(5))
    O.sym(m, "needle_c", 0.25, (29.0, 30.0), 0.25, steel(6))
    return dict(model=m, hold="staff", grip=(0, 0.0, 0), display=C.POSE)


# ---------------------------------------------------------------- ícone, em (a, b)
CX, CYI, RO, RN = 21.0, 10.0, 7.7, 6.2                                                  # meridiano, em texels: centro, fora, dentro


def build(t=0.0):
    p = S.pulse(t)
    ic = O.Icon((13, 18))
    for x, y, a, b in ic.each():
        if -21 <= a <= 5 and abs(b) <= 1:                                                 # a haste
            v = 3 - b + int(V.grain(np.array(b), np.array(float(a)), 21))
            ic.put(x, y, EBONY[int(np.clip(v, 1, 5))], "wood")
        if -23 <= a <= -19 and abs(b) <= (1 if a < -21 else 2):
            ic.put(x, y, STEEL[5 if b < 0 else 3 if b == 0 else 2], "steel")
        if a in (-13, -12) and abs(b) <= 2:
            ic.put(x, y, BRASS[4 if b < 0 else 2], "brass")
        if -6 <= a <= 1 and abs(b) <= 2:
            ic.put(x, y, HIDE[[1, 3, 2][(a + (b + 2) // 2) % 3] + (b < -1) - (b > 1)], "hide")
        if a in (-7, 2) and abs(b) <= 2:
            ic.put(x, y, BRASS[4 if b < 0 else 2], "brass")
        if 3 <= a <= 5 and abs(b) <= 2:
            ic.put(x, y, STEEL[5 if b < 0 else 2], "steel")
        # o meridiano, aberto do lado da sombra
        d = math.hypot(x - CX, y - CYI)
        ang = math.degrees(math.atan2(y - CYI, x - CX))                                  # 0 = direita, 90 = baixo
        if RN <= d <= RO and not -19 <= ang <= 21:
            lit = -(x - CX + y - CYI) / d
            ic.put(x, y, STEEL[6 if lit > 0.9 else 5 if lit > 0 else 4 if lit > -0.7 else 3], "steel")
    for x0, y0 in ((27, 7), (27, 12)):                                                   # os botões da abertura
        for dx, dy, v in ((0, 0, 4), (1, 0, 3), (0, 1, 3), (1, 1, 2)):
            ic.put(x0 + dx, y0 + dy, BRASS[v], "brass")
    ink = dict(steel=(STEEL[0], cols("151a24")[0]), brass=(BRASS[0], BRASS[0]), hide=(HIDE[0], HIDE[0]),
               wood=(EBONY[0], EBONY[0]), gem=(C.VEIL[0], C.VEIL[0]))
    for x, y, a, b in ic.each():
        da = (x - CX) - (y - CYI)                                                        # o cristal, ao longo do cajado
        if abs(da) <= 7 and abs(b) <= (3 if abs(da) <= 2 else 2 if abs(da) <= 4 else 1 if abs(da) <= 6 else 0):
            v = 2.7 + (1.2 if b < 0 else -1.2 if b > 0 else 0.6) + 0.1 * da
            if abs(da) <= 2 and abs(b) <= 1:
                v = 4.0 + 0.8 * p - (0.7 if b > 0 else 0)
            ic.put(x, y, C.tone(C.VEIL, np.round(v * 2) / 2 if not (abs(da) <= 2 and abs(b) <= 1) else v).round(), "gem")
        # o anel graduado passa na frente, atravessado
        if da == -3 and abs(b) <= 9 or da == -4 and 4 <= abs(b) <= 8:
            ic.put(x, y, BRASS[(1 if b in (-5, 3) else 5 if b < -1 else 4 if b < 4 else 3) - (da == -4)], "brass")
    for q in [q for q in ic.px if not (2 <= q[0] <= 29 and 2 <= q[1] <= 29)]:
        del ic.px[q], ic.parts[q]
    return O.draw_icon(Sprite("armillary_staff", size=32, color="free", focus=META["focus"], max_colors=32), ic.outline(ink))
