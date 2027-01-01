"""Peitoral de Vigia (peito, o segundo conjunto de ferro; ficha item_placas_vigia.md): aço fosco de guarita sobre acolchoado cor de tijolo. Um
ombro é de outra armadura, refeito em latão velho, e no quadril vai a lanterninha da ronda."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, cols, hide, quilt

META = dict(name="Peitoral de Vigia", name_en="Watchman's Breastplate", kind="armor", slot="chest", set="vigia", out="item/watch_cuirass.png",
            focus=(24, 9), compare=["leather_chestplate", "iron_chestplate"], desc="A lanterna nunca apagou em serviço.",
            desc_en="The lantern never went out on duty.")
PLATE = cols("1e2127", "343941", "515862", "6d757e", "8a9299", "a7aeb2", "c4c9ca")   # aço fosco, sem polir
BRASS = cols("2c2113", "4d3a1e", "73592c", "957643", "b2935a", "cbb07a")    # o ombro de outra armadura
BRICK = cols("2a1614", "46231f", "65352d", "80493d", "985f4f")
GLOW = cols("a35a1d", "dc9a34", "f6d57c")


def plate(ramp=PLATE, base=3, seed=0, dents=0.03, post=None):
    """Chapa batida: beira de cima clara, a de baixo escura, riscos curtos; nada de brilho polido."""
    return hide(ramp, base, seed, worn=dents, post=post)


def rivets(ramp, *ys):
    def post(c, rgb):
        for y in ys:
            row = np.abs(c["Y"] - y) < 0.26
            rgb[row & ((c["px"] == 1) | (c["px"] == c["w"] - 2))] = ramp[-1]
        return rgb
    return post


def worn():
    m = A.suit("watch_cuirass", "chest")
    m.put("body", "gambeson", (-4, 4), (11, 24), (-2, 2), quilt(BRICK, 3, 4, 3), inflate=0.32)
    m.put("body", "collar", (-3, 3), (23, 24.5), (-2, 2), quilt(BRICK, 4, 4, 5), inflate=0.2)
    C.sleeve(m, "r", (13.5, 24), quilt(BRICK, 3, 4, 7), 0.3)
    C.sleeve(m, "l", (13.5, 24), quilt(BRICK, 3, 4, 9), 0.3)
    # o peito: duas folhas com a quina no meio, a cava aberta
    m.put("body", "breast", (-4, 4), (16, 21.5), (-2.5, -2), plate(seed=3, post=rivets(PLATE, 17)), inflate=0.16)
    m.put("body", "breast_up", (-3, 3), (21, 23), (-2.5, -2), plate(seed=5), inflate=0.13)
    m.put("body", "keel", (-1, 1), (16, 22), (-3, -2.5), plate(PLATE, 4, 7), inflate=0.1)
    m.put("body", "back", (-4, 4), (16, 23), (2, 2.5), plate(seed=11, post=rivets(PLATE, 22)), inflate=0.14)
    for n, (y, g) in enumerate(((14.5, 0.3), (13, 0.24))):                        # as launas da barriga
        m.put("body", f"lame{n}", (-4, 4), (y, y + 1.5), (-2, 2), plate(PLATE, 3 - n, 13 + n), inflate=g + 0.14)
    for s in "rl":
        m.put("body", f"strap_{s}", C.mirror(s, (2, 3)), (22.5, 24), (-2.5, 2.5), hide(FLAP, 3, 17), inflate=0.06)
        m.put("body", f"buckle_{s}", C.mirror(s, (2, 3)), (22, 23), (-3, -2.5), C.ring(FLAP[1]), inflate=0.04)
        m.put("body", f"side_{s}", C.mirror(s, (4, 4.5)), (17, 18.5), (-2, 2), hide(FLAP, 3, 19), inflate=0.02)
    # o saiote: três tiras na frente, desiguais, e o couro atrás
    for n, (x0, x1, y0) in enumerate(((-4, -1.5, 10.5), (-1.25, 1.25, 11), (1.5, 4, 10))):
        m.put("body", f"tasset{n}", (x0, x1), (y0, 13), (-2.5, -2), plate(PLATE, 3, 23 + n), inflate=0.08, pivot=(0, 13, -2), rot=(4, 0, 0))
    m.put("body", "skirt", (-4, 4), (10.5, 13), (2, 2.5), hide(FLAP, 3, 29, stitch=("down",)), inflate=0.08, pivot=(0, 13, 2), rot=(-4, 0, 0))
    # ombro direito, do conjunto
    m.put("rarm", "pauldron", (4, 8), (23, 24.5), (-2, 2), plate(PLATE, 4, 31), inflate=0.38)
    m.put("rarm", "pauldron_2", (6, 8), (21, 23), (-2, 2), plate(PLATE, 3, 33), inflate=0.34)
    # ombro esquerdo, de outro dono: maior, latão velho, com a beira virada para cima
    m.put("larm", "odd", (-8, -4), (22.5, 24.5), (-2, 2), plate(BRASS, 4, 37, post=rivets(BRASS, 23.25)), inflate=0.44)
    m.put("larm", "odd_2", (-8, -6), (20.5, 22.5), (-2, 2), plate(BRASS, 3, 39), inflate=0.38)
    m.put("larm", "odd_3", (-8, -6.5), (19, 20.5), (-2, 2), plate(BRASS, 2, 41), inflate=0.34)
    m.put("larm", "haute", (-5.5, -5), (25, 26.5), (-2, 2), plate(BRASS, 4, 43), pivot=(-5.25, 25, 0), rot=(0, 0, 8), inflate=0.1)
    # os braços: uma guarda de aço só no da arma
    m.put("rarm", "vambrace", (4, 8), (13.5, 17), (-2, 2), plate(PLATE, 3, 47), inflate=0.42)
    m.put("rarm", "vamb_strap", (4, 8), (15, 15.5), (-2, 2), hide(FLAP, 3, 49), inflate=0.47)
    m.put("larm", "wrap", (-8, -4), (13.5, 15.5), (-2, 2), hide(FLAP, 3, 53), inflate=0.4)
    # a lanterna da ronda, no quadril direito, atrás
    hip = dict(pivot=(3, 14, 3), rot=(0, 0, 5))
    m.put("body", "lamp_hook", (2.75, 3.25), (13, 14.5), (2.75, 3.25), C.iron(4), **hip)
    m.put("body", "lamp_top", (2, 4), (12.5, 13), (2.5, 4.5), plate(BRASS, 3, 57), inflate=0.06, **hip)
    m.put("body", "lamp", (2, 4), (10.5, 12.5), (2.5, 4.5), C.face(lamp), inflate=-0.1, **hip)
    m.put("body", "lamp_foot", (2, 4), (10, 10.5), (2.5, 4.5), plate(BRASS, 2, 59), inflate=0.04, **hip)
    return m


def lamp(c):
    """O vidro: chama no meio, grade na quina."""
    jj, ii = C.grid(c)
    v = np.where((ii == 0) | (ii == c["w"] - 1), 0, np.where(jj >= c["h"] // 2, 2, 1))
    return np.where((v == 0)[..., None], BRASS[1], GLOW[v])


GRID = ["..............BB........",
        "..............BbB.......",
        "...jjjj..rsr..oBBBBB....",
        "..jkkjji.srsr.BBbbbBB...",
        ".jkjjjii.fsrf.Bbbbbbb...",
        ".jjjjiihjFkjFjhgBbbBoo..",
        ".ijjiihjjfkjfjjhoooooo..",
        ".ssrhhjjjjlkjjjjBbbboo..",
        ".srsrjjjjjlkjjjibbboon..",
        ".srsrijjjjlkjjiioooonn..",
        ".srsrijjjjlkjjiiooonnr..",
        ".srsrhjjjjlkjjiihsrsrr..",
        ".jjjjhijjjkjjiihhsrsrr..",
        ".jjjihhiiijjiihh.srsrr..",
        ".ffffhkkkkkkkkkh.srsrr..",
        ".jjiihjjjjjjjiih.ffffg..",
        ".jiih.hhhhhhhhhh.fffge..",
        "......jjjjjjiiih..gg....",
        "......hhhhhhhhhh........",
        "......jjjxjjixjj........",
        "......jjixjiixji........",
        "......iihxhhhxii........",
        "......hh......ih........"]
INKS = {"j": (PLATE[4], "iron"), "k": (PLATE[5], "iron"), "l": (PLATE[6], "iron"), "i": (PLATE[3], "iron"), "h": (PLATE[2], "iron"),
        "r": (BRICK[2], "cloth"), "s": (BRICK[3], "cloth"), "f": (FLAP[3], "hide"), "g": (FLAP[2], "hide"), "e": (FLAP[1], "hide"),
        "B": (BRASS[5], "brass"), "b": (BRASS[4], "brass"), "o": (BRASS[2], "brass"), "n": (BRASS[1], "brass"), "F": (FLAP[5], "hide"), "x": (FLAP[1], "hide")}


def build():
    return C.icon("watch_cuirass", META, GRID, INKS, at=(4, 5), dark={"iron": PLATE[0], "brass": BRASS[0], "cloth": BRICK[0]})
