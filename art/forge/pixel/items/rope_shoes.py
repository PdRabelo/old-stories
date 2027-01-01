"""Alpargatas (pés; ficha item_pelego_pastor.md): sola de corda enrolada, pano cru e as fitas cruzadas na canela."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import LINEN, ROPE, cloth, cols

META = dict(name="Alpargatas de Corda", name_en="Rope Shoes", kind="armor", slot="feet", set="pastor", out="item/rope_shoes.png",
            focus=(10, 24), compare=["leather_boots", "iron_boots"], desc="Não fazem barulho no pasto.",
            desc_en="They make no noise in the pasture.")
RUST = cols("3a1c15", "5b2e22", "7c4333", "985b45")


def worn():
    m = A.suit("rope_shoes", "feet")
    for s, seed in (("r", 3), ("l", 9)):
        C.boot(m, s, (0, 0.5), C.rope("x", seed), 0.42, "sole")
        C.boot(m, s, (0.5, 2), cloth(LINEN, 3, seed, 0), 0.36, "cloth")
        m.put(s + "boot", f"toe_{s}", C.mirror(s, (0.5, 3.5)), (0, 1.5), (-2.75, -2.25), cloth(LINEN, 4, seed + 1, 0), inflate=0.1)
        # as fitas: duas voltas inclinadas em sentidos opostos e o laço atrás
        for n, (y, rz, rx) in enumerate(((3, 9, 5), (3.5, -9, -5), (5.5, 2, 0))):
            m.put(s + "boot", f"tie{n}_{s}", C.mirror(s, (0, 4)), (y, y + 0.5), (-2, 2), cloth(RUST, 2 + (n == 2), seed, 0),
                  inflate=0.4 - 0.02 * n - (0.01 if s == "l" else 0), pivot=(2 if s == "r" else -2, y, 0), rot=(rx, 0, rz))
        for k, (x, rz) in enumerate(((1.25, -16), (2.25, 16))):
            m.put(s + "boot", f"bow{k}_{s}", C.mirror(s, (x, x + 0.5)), (4, 5.5), (2.25, 2.75), cloth(RUST, 3, seed, 0),
                  pivot=(2 if s == "r" else -2, 5.5, 2.5), rot=(0, 0, rz if s == "r" else -rz), inflate=0.04)
    return m


SHOE = ["..tT....tT....",
        "...tT..tT.....",
        "....tTtT......",
        ".....uT.......",
        "....tTtT......",
        "...tT..tT.....",
        "..tT....tTL...",
        ".lLtT..tTLLLL.",
        "lLLltTtTlLLLLL",
        "lLllLuTlLlLLlL",
        "mllLtTtTllllll",
        "RrRrRrRrRrRrRr",
        "qRrRrRrRrRrRrq",
        ".qqqqqqqqqqqq."]
INKS = {"L": (LINEN[4], "cloth"), "l": (LINEN[3], "cloth"), "m": (LINEN[2], "cloth"), "R": (ROPE[3], "hide"), "r": (ROPE[2], "hide"),
        "q": (ROPE[1], "hide"), "T": (RUST[3], "flap"), "t": (RUST[2], "flap"), "u": (RUST[1], "flap")}


def build():
    from forge.pixel.items import _oficio as O
    ic = O.Icon((0, 0))
    back = {k: (np.asarray(v[0]) * 0.8, v[1]) for k, v in INKS.items()}
    C.stamp(ic, SHOE, back, (14, 5))
    C.stamp(ic, SHOE, INKS, (4, 13))
    return C.finish("rope_shoes", META, ic, dark={"cloth": LINEN[0] * 0.5, "hide": ROPE[0] * 0.5, "flap": RUST[0]})
