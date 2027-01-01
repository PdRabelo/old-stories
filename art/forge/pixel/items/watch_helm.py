"""Chapéu de Ferro (cabeça; ficha item_placas_vigia.md): o chapéu de aba larga da guarda de noite, com uma beira amassada por uma telha e o
gorro de tijolo aparecendo por baixo."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, hide, quilt
from forge.pixel.items.watch_cuirass import BRASS, BRICK, PLATE, plate, rivets

META = dict(name="Chapéu de Ferro", name_en="Kettle Hat", kind="armor", slot="head", set="vigia", out="item/watch_helm.png",
            focus=(11, 13), compare=["leather_helmet", "iron_helmet"], desc="Serve para telha solta também.",
            desc_en="Works on loose roof tiles too.")


def worn():
    m = A.suit("watch_helm", "head")
    m.put("head", "cap", (-4, 4), (27, 30), (-1.5, 4), quilt(BRICK, 3, 4, 3), inflate=0.56)
    m.put("head", "crown", (-4, 4), (30, 32), (-4, 4), plate(PLATE, 3, 5, post=rivets(PLATE, 30.25)), inflate=0.6)
    m.put("head", "dome", (-3.5, 3.5), (32.5, 33.5), (-3.5, 3.5), plate(PLATE, 4, 7), inflate=0.1)
    m.put("head", "comb", (-0.5, 0.5), (33.5, 34), (-3, 3), plate(PLATE, 5, 9), inflate=0.1)
    # a aba: dois degraus, caída; o canto esquerdo da frente, torto
    m.put("head", "brim", (-5.5, 5.5), (29, 29.5), (-5.5, 5.5), plate(PLATE, 4, 11), inflate=0.14)
    m.put("head", "lip_f", (-3, 6), (28.5, 29), (-6.5, -5.5), plate(PLATE, 5, 13), inflate=0.04)
    m.put("head", "lip_b", (-6, 6), (28.5, 29), (5.5, 6.5), plate(PLATE, 3, 15), inflate=0.04)
    m.put("head", "lip_r", (5.5, 6.5), (28.5, 29), (-5.5, 5.5), plate(PLATE, 4, 17), inflate=0.08)
    m.put("head", "lip_l", (-6.5, -5.5), (28.5, 29), (-2.5, 5.5), plate(PLATE, 3, 19), inflate=0.08)
    m.put("head", "dent", (-6.5, -3), (29, 29.5), (-6.5, -2.5), plate(PLATE, 5, 21), inflate=0.02, pivot=(-4, 29, -4), rot=(-10, 0, -12))
    m.put("head", "patch", (1, 3.5), (30.5, 32), (-5, -4.5), plate(BRASS, 4, 23, post=rivets(BRASS, 31.25)), inflate=0.02)
    for s, y in (("r", 23.5), ("l", 24.5)):                                       # a correia, aberta
        m.put("head", f"strap_{s}", C.mirror(s, (4.5, 5)), (y, 28.5), (-1.5, -0.5), hide(FLAP, 3, 25), inflate=-0.02,
              pivot=(4.75 if s == "r" else -4.75, 28.5, -1), rot=(4, 0, 0))
    return m


GRID = ["..........lkk...........",
        ".......llkkkjjjj........",
        ".....lkkkkkjjjjiii......",
        "....lkkkkjkjjjjjiih.....",
        "....kkkkkjkjjjGGGgh.....",
        "...lkkkjjjkjjjGbgbhh....",
        "...kkkjjjjkjjigggghh....",
        "...kkkjjjjkjjihhhhhh....",
        "...kmjjmjjkmjiimihmh....",
        ".llkkkkkkkkkjjjjjjiiih..",
        "lkkkkkkkkkkkkkjjjjjjiiih",
        "kkjjjjjjjjjjjjjjjiiiihhh",
        "hkkhhhhhhhhhhhhhhhhhiih.",
        ".hhsrsrsrssrsrsrsrr.....",
        "...srsrsrsrsrsrsrrr.....",
        "...fsrsrsrsrsrsrsrf.....",
        "...fgrrr.........gf.....",
        "....fg...........fg.....",
        "....fg..........fg......",
        "....gf..........gg......",
        ".....g.................."]
INKS = {"m": (PLATE[6], "iron"), "l": (PLATE[6], "iron"), "k": (PLATE[5], "iron"), "j": (PLATE[4], "iron"), "i": (PLATE[3], "iron"), "h": (PLATE[2], "iron"),
        "G": (BRASS[5], "brass"), "g": (BRASS[3], "brass"), "b": (BRASS[1], "brass"), "s": (BRICK[3], "cloth"), "r": (BRICK[2], "cloth"),
        "f": (FLAP[4], "hide")}


def build():
    top = {**INKS}
    low = {**INKS, "g": (FLAP[2], "hide")}
    from forge.pixel.items import _oficio as O
    ic = O.Icon((0, 0))
    C.stamp(ic, GRID[:13], top, (4, 5))
    C.stamp(ic, GRID[13:], low, (4, 18))
    return C.finish("watch_helm", META, ic, dark={"iron": PLATE[0], "brass": PLATE[0], "cloth": BRICK[0]})
