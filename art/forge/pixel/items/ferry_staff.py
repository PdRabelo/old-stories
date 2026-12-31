"""Cajado de balsa (família staff, tier 1; ficha art/forge/fichas/item_ferry_staff.md). A vara de sondar o vau, de salgueiro
que nasceu torto: os talhos que marcam a fundura, o pé escurecido pela água e calçado de ferro, e no gancho, onde ia o lampião,
uma lasca de drusa do Véu que a rede trouxe. Ponto focal: a lasca pendurada no vão do gancho."""
import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _cajado as C
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items._oficio import IRON, LEATHER, cols

META = dict(name="Cajado de balsa", name_en="Ferry Staff", kind="held3d", out="item/ferry_staff.png",
            focus=(19, 9), compare=["trident", "ford_spear"],
            desc="Media a fundura do vau. A lasca veio na rede, e desde então a vara sabe a passagem no escuro.")

WILLOW = cols("2a1c17", "4a3324", "6d4e33", "8f6c45", "b08c5f", "d0b185")
WET = cols("17171b", "26272b", "38393a", "4c4a44", "625b4d")                    # o pé, da água
STONE = cols("1d2026", "343941", "50565e", "727880")

# o arco é largo e pende para fora: menor que o padrão na 1ª pessoa, senão a borda da tela o corta
POSE = dict(C.POSE, firstperson_righthand=dict(rotation=[0, -30, 12], scale=0.35))
WATER = -5.5                                                                   # até onde a água subia


def _wet(X, Y, Z, c, out):
    col = np.floor((X if c["face"] in ("north", "south", "up", "down") else Z) * 2).astype(int) + 5 * len(c["face"])
    line = WATER + np.floor(V._hash(col, 3, 91) * 4) * 0.5
    d = line - Y
    m = d > 0
    v = 2 + V.grain(col, Y * 2, 92) + {"east": 1, "up": 1, "west": -1}.get(c["face"], 0) + (d < 1.0)
    out[m] = WET[np.clip(v, 1, 4).astype(int)][m]
    return out


def wood(seed, base=3, axis="y", wet=False):
    return V.wood(WILLOW, base=base, seed=seed, axis=axis, post=_wet if wet else None)


# o gancho: (ângulo, comprimento, meia largura, meia espessura)
HOOK = [(-22.5, 4.0, 1.0, 1.0), (0, 4.0, 1.0, 1.0), (22.5, 3.0, 1.0, 1.0), (45, 2.5, 1.0, 1.0), (67.5, 2.5, 1.0, 1.0),
        (90, 2.5, 1.0, 1.0), (112.5, 2.5, 1.0, 1.0), (135, 2.5, 0.75, 0.75), (157.5, 2.5, 0.75, 0.75),
        (180, 2.0, 0.75, 0.75), (202.5, 2.0, 0.5, 0.5), (247.5, 1.5, 0.5, 0.5)]
NECK = 11.0


def model3d():
    m = Model("ferry_staff", texture=128, k=2, color="free")
    m.bone("root")
    # a vara, com três desvios de quem cresceu torta
    V.pole(m, "pole", [(-13.0, -8.5, 0.75, 0.0), (-8.5, -3.0, 0.75, 0.5), (-3.0, 4.0, 0.75, 0.0), (4.0, 8.5, 0.75, 0.5),
                       (8.5, NECK + 0.5, 1.0, 0.0)], wood(61, wet=True))
    for n, (y, cx) in enumerate(((-9.0, 0.5), (8.0, 0.5))):
        O.octo(m, f"node{n}", 1.0, (y, y + 1.0), wood(63 + n, base=2, wet=True), cx=cx, inflate=-0.02)
    # os talhos da sonda: cada um mais longe do outro
    for n, (y, cx) in enumerate(((4.5, 0.5), (5.5, 0.5), (7.0, 0.5))):
        O.box(m, f"notch{n}", (cx - 0.5, cx + 1.0), (y, y + 0.5), (-1.0, 1.0), O.solid(
            lambda X, Y, Z, c: np.broadcast_to(V.CUT[3 if c["face"] in ("up", "east") else 2], X.shape + (3,))), inflate=0.02)
    # couro na mão, preso por ferro
    O.octo(m, "grip", 1.0, (-2.5, 3.0), O.leather, inflate=0.01)
    O.octo(m, "ring_t", 1.25, (3.0, 3.5), O.iron(3), inflate=-0.01)
    # calço do pé
    O.octo(m, "shoe", 1.0, (-14.0, -11.5), O.iron(2), inflate=0.02)
    O.sym(m, "shoe_tip", 0.5, (-15.0, -14.0), 0.5, O.iron(1))
    # abraçadeira onde a vara vira gancho, com o rebite do ferreiro
    O.octo(m, "clamp", 1.25, (NECK - 1.5, NECK), O.iron(2), inflate=0.03)
    O.sym(m, "clamp_rivet", 0.5, (NECK - 1.0, NECK - 0.5), 1.75, O.iron(4))
    p = (0.0, NECK)
    pts = [p]
    for n, (ang, L, hw, hz) in enumerate(HOOK):
        p = C.limb(m, f"hook{n}", p, ang, L, hw, hz, lambda ax, n=n: wood(70 + n, axis=ax), over=0.5,
                   inflate=-0.03 * (n % 3))
        pts.append(p)
    # um broto seco nas costas do gancho: o galho era vivo
    C.limb(m, "twig", (-1.5, 17.5), -45, 2.0, 0.5, 0.5, lambda ax: wood(85, base=2, axis=ax), inflate=-0.02)
    # corda do lampião, dada em volta do gancho, e a lasca: a quebra em cima, torta, e a ponta para baixo
    gx = 4.5
    O.box(m, "loop", (gx - 0.75, gx + 0.75), (23.5, 26.0), (-1.25, 1.25), V.rope(axis="x"), inflate=0.02)
    O.box(m, "cord", (gx - 0.25, gx + 0.25), (21.0, 23.5), (-0.25, 0.25), V.rope())
    O.box(m, "knot", (gx - 1.0, gx + 1.0), (20.0, 21.0), (-1.0, 1.0), V.rope(axis="x"))
    O.box(m, "tail", (gx - 1.5, gx - 1.0), (17.5, 20.5), (0.5, 1.0), V.rope(), inflate=0.01)
    shard = _at(C.crystal_paint(15.5, 5.5, 1.5, base=2.0), gx)
    soft, bright = ("light:9",), ("light:13",)
    kw = dict(pivot=(gx, 16.0, 0), rot=(0, 45, 0))
    O.box(m, "shard_a", (gx - 1.5, gx + 1.5), (15.0, 19.5), (-1.5, 1.5), shard, tags=soft, inflate=-0.1, **kw)
    O.box(m, "shard_a2", (gx - 1.5, gx + 1.5), (15.5, 20.0), (-1.0, 1.0), shard, tags=soft)
    O.box(m, "shard_b", (gx - 1.0, gx + 1.0), (12.5, 15.5), (-1.0, 1.0), shard, tags=soft, **kw)
    O.box(m, "shard_c", (gx - 0.5, gx + 0.5), (10.5, 12.5), (-0.5, 0.5), shard, tags=bright, **kw)
    # a lasca pequena, amarrada junto e virada para fora
    O.box(m, "chip_a", (gx + 1.0, gx + 2.0), (15.5, 20.0), (-0.75, 0.25), shard, pivot=(gx + 1.5, 20.0, 0), rot=(0, 0, 22.5), tags=soft)
    O.box(m, "chip_b", (gx + 1.25, gx + 1.75), (14.0, 15.5), (-0.5, 0.0), shard, pivot=(gx + 1.5, 20.0, 0), rot=(0, 0, 22.5), tags=bright)
    return dict(model=m, hold="staff", grip=(0, 0.0, 0), display=POSE)


def _at(paint, gx):
    """A tinta do cristal, que é centrada em x = 0, levada para o vão do gancho."""
    def f(c):
        c = dict(c)
        c["X"] = c["X"] - gx
        return paint(c)
    f._face = True
    return f


# ---------------------------------------------------------------- ícone, em (a, b): a = para a ponta, b < 0 = luz (+X)
SHAFT = C.Trace([(-22, 0), (-12, 1), (-3, 0), (5, -1), (9, 0)], [1.5, 1.5, 1.5, 1.5, 1.6])
CROOK = C.Trace([(8, 0), (11, 3.4), (16, 5), (20.5, 3.6), (23.5, 0), (24, -4.5), (22, -8.5), (18, -10.5), (14, -10), (12.4, -8.2)],
                [1.8, 1.7, 1.7, 1.6, 1.6, 1.5, 1.4, 1.2, 1.0, 0.7])


def build():
    ic = O.Icon((13, 18))
    for x, y, a, b in ic.each():
        for tr, off in ((SHAFT, 0), (CROOK, 40)):
            ok, u, n, r = tr.at(a, b)
            if not ok:
                continue
            lit = C.light(n, r)
            v = 3 + lit + int(V.grain(np.array(round(n[1])), np.array(u + off), 64))
            if tr is SHAFT and a < -11 + (b % 2) * 2:
                ic.put(x, y, WET[int(np.clip(v - 1, 1, 4))], "wood")
            else:
                ic.put(x, y, WILLOW[int(np.clip(v, 1, 5))], "wood")
        if -23 <= a <= -20 and abs(b) <= 2:
            ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
        if -4 <= a <= 3 and abs(b) <= 2:
            ic.put(x, y, LEATHER[[1, 3, 2][(a + (b + 2) // 2) % 3] + (b < -1) - (b > 1)], "grip")
        if a in (4, 9, 10) and abs(b) <= 2:
            ic.put(x, y, IRON[(5 if a == 9 else 4) if b < 0 else 2], "iron")
    INK = dict(V.INK, iron=O.INK["iron"], grip=O.INK["grip"], wood=(WILLOW[0], V._SHADE[0]), gem=(C.VEIL[0], C.VEIL[0]))
    # a lasca, no vão do gancho: pende na vertical do cajado
    for x, y, a, b in ic.each():
        cb, da = b + 3, a - 15
        w = 2 if 0 <= da <= 3 else 1 if -3 <= da < 0 else 0 if da == -4 else -1
        if abs(cb) <= w:
            v = 3 + (cb < 0) - (cb > 0) + (1 if abs(cb) < 1 and 0 <= da <= 2 else 0)
            ic.put(x, y, C.VEIL[min(v, 5)], "gem")
        elif 4 <= da <= 7 and abs(cb) <= 0.5:
            ic.put(x, y, V.ROPE[3], "rope")
    return _draw(ic, INK)


def _draw(ic, ink):
    for q in [q for q in ic.px if not (2 <= q[0] <= 29 and 2 <= q[1] <= 29)]:
        del ic.px[q], ic.parts[q]
    return O.draw_icon(Sprite("ferry_staff", size=32, color="free", focus=META["focus"], max_colors=32), ic.outline(ink))
