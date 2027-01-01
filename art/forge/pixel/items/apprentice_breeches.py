"""Calções de Aprendiz (pernas; ficha item_roupa_aprendiz.md): lã escura até o joelho, meias cruas, uma delas escorrida e com um pingo de tinta."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import LINEN, TAN, cloth, cols
from forge.pixel.items.apprentice_tunic import INK

META = dict(name="Calções de Aprendiz", name_en="Apprentice's Breeches", kind="armor", slot="legs", set="aprendiz", out="item/apprentice_breeches.png",
            focus=(21, 20), compare=["leather_leggings", "iron_leggings"], desc="Um pé de meia é de outro par.",
            desc_en="One sock belongs to another pair.")
SLATE = cols("1b1d24", "2d313b", "424855", "585f6d", "717885")


def drop(c, rgb):
    if c["face"] == "north":
        rgb[np.hypot(c["X"] - 2.6, c["Y"] - 4.4) < 0.8] = INK[1]
    return rgb


def worn():
    m = A.suit("apprentice_breeches", "legs")
    for s, seed in (("r", 3), ("l", 7)):
        C.leg(m, s, (6, 12), cloth(SLATE, 3, seed, 0.18), 0.36)
        C.leg(m, s, (5.5, 6.5), cloth(SLATE, 2, seed + 1, 0), 0.5, "cuff")
        m.put(s + "leg", f"button_{s}", C.mirror(s, (4.5, 5)), (5.75, 6.25), (-0.5, 0), C.iron(5, TAN), inflate=0.06)
    C.leg(m, "r", (1.5, 6), cloth(LINEN, 3, 11, 0.1, drop), 0.28, "sock")
    C.leg(m, "l", (1.5, 6), cloth(SLATE, 4, 13, 0.1), 0.28, "sock")
    for n, y in enumerate((2.5, 3.5)):                                          # a meia escorrida
        C.leg(m, "l", (y, y + 0.5), cloth(SLATE, 4, 17 + n, 0), 0.38 - 0.03 * n, f"slump{n}")
    m.put("lleg", "patch", (-3, -1), (8, 10), (-2.5, -2), cloth(TAN, 2, 19, 0, C.square(LINEN, rim=LINEN[3])), inflate=0.02, pivot=(-2, 9, -2.25), rot=(0, 0, -6))
    return m


SOCK_R = [".LLLLLl", ".Lllllm", ".LllLlm", ".Lllllm", ".LlLllm", ".Lkklm.", ".kkklm.", ".Lkllm.", ".Lllmm.", ".mmmm.."]
SOCK_L = ["eeeeed", "eddddc", "eddedc", "eddddc", "eeeeeed", "cccccb.", "eeeeeed", "bccccb.", "eddddc.", ".cccc.."]
CUFF = ["ddddddddd", "ccbcccbbb"]
PATCH = ["LtLtL", "tTTtt", "LTttL", "ttTtt", "LtLtL"]
INKS = {"L": (LINEN[4], "linen"), "l": (LINEN[3], "linen"), "m": (LINEN[1], "linen"), "k": (INK[1], "linen"), "e": (SLATE[4] * 1.12, "cloth"), "d": (SLATE[4], "cloth"),
        "c": (SLATE[3], "cloth"), "b": (SLATE[2], "cloth"), "T": (TAN[2], "cloth"), "t": (TAN[1], "cloth")}


def build():
    ic = C.trousers(SLATE, SLATE, seed=21, short=0, base=3)
    C.stamp(ic, SOCK_R, INKS, (5, 19))
    C.stamp(ic, SOCK_L, INKS, (20, 19))
    C.stamp(ic, CUFF, INKS, (6, 17))
    C.stamp(ic, CUFF, INKS, (18, 17))
    C.stamp(ic, PATCH, INKS, (18, 9))
    return C.finish("apprentice_breeches", META, ic, dark={"cloth": SLATE[0], "linen": LINEN[0] * 0.5})
