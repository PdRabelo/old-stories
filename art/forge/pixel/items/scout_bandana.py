"""Lenço de Batedor (cabeça; ficha item_couro_batedor.md): uma ponta da manta do cavalo, amarrada atrás, com a roseta do freio na têmpora."""
from forge.pixel import armor as A
from forge.pixel.items import _oficio as O
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import CREAM, FLAP, WOOL, cloth, hide

META = dict(name="Lenço de Batedor", name_en="Scout's Bandana", kind="armor", slot="head", set="batedor", out="item/scout_bandana.png",
            focus=(23, 14), compare=["leather_helmet", "iron_helmet"], desc="Um pedaço da manta do cavalo.",
            desc_en="A piece of the horse's blanket.")


def _hem(c, rgb):
    """A listra crua da manta, perto da beira de baixo."""
    line = c["py"] == c["h"] - 2
    rgb[line] = CREAM[1]
    return rgb


def worn():
    m = A.suit("scout_bandana", "head")
    tilt = dict(pivot=(0, 29.5, 0), rot=(5, 0, 3))
    m.put("head", "brow", (-4, 4), (28.5, 30.5), (-4, 4), cloth(WOOL, 3, 7, 0, _hem), inflate=0.6, **tilt)
    m.put("head", "fold", (-4, 4), (30, 31), (-4, 4), cloth(WOOL, 2, 3, 0), inflate=0.66, pivot=(0, 30, 0), rot=(2, 0, -2))
    # o nó e as duas pontas, uma mais comprida
    m.put("head", "knot", (-1, 1), (28, 29.5), (4.5, 5), cloth(WOOL, 4, 13, 0), pivot=(0, 28.5, 5), rot=(0, 0, 12), inflate=0.14)
    m.put("head", "tail_a", (-1.5, 0), (22.5, 28.5), (4.5, 5), cloth(WOOL, 3, 17, 0.1, _hem), pivot=(-0.5, 28.5, 5), rot=(-8, 0, -12))
    m.put("head", "tail_b", (0, 1.5), (24.5, 28.5), (4.75, 5.25), cloth(WOOL, 2, 19, 0.1, _hem), pivot=(0.5, 28.5, 5), rot=(-12, 0, 17))
    # a roseta do freio, com a sobra da rédea
    m.put("head", "rosette", (4.25, 4.75), (28.5, 30.5), (-2.5, -0.5), C.iron(4), pivot=(4.5, 29.5, -1.5), rot=(45, 0, 0), inflate=0.1)
    m.put("head", "stud", (4.75, 5.25), (29, 30), (-2, -1), C.iron(5), inflate=-0.1)
    m.put("head", "rein", (4.25, 4.75), (25.5, 29), (-2, -1), hide(FLAP, 3, 23), pivot=(4.5, 29, -1.5), rot=(-8, 0, 0))
    return m


GRID = [".......ccdddddcc........",
        "....cccbbbbbbbbbccc.....",
        "..ddbbaaaaaaaaaaabbdd...",
        ".dcbaa...........aabcd..",
        ".ccb...............bcc..",
        "dccb...............bccdd",
        "ccccc.............bccccc",
        "cccccccc.......cccIIcbcc",
        "bbccccccccccccccbIijIbdc",
        "bbbbbccccccccccbIjxiIacb",
        "wwwbbbbbbbbbbbbbbijIbacc",
        "aawwwwbbbbbbbbbbbbIjwadc",
        ".aaaawwwwwwwwwwwwwwffacb",
        "....aaaaaaaaaaaaaaafgbcc",
        "...................fgccd",
        "..................dffbcc",
        ".................dccgabb",
        ".................cb.fgwc",
        "................dcb..wbw",
        "................cba..bba",
        "................wwa...a.",
        "................ba......"]
INKS = {"d": (WOOL[4], "wool"), "c": (WOOL[3], "wool"), "b": (WOOL[2], "wool"), "a": (WOOL[1], "wool"), "w": (CREAM[1], "wool"),
        "I": (O.IRON[5], "iron"), "i": (O.IRON[4], "iron"), "j": (O.IRON[3], "iron"), "x": (O.IRON[1], "iron"),
        "f": (FLAP[4], "flap"), "g": (FLAP[2], "flap")}


def build():
    return C.icon("scout_bandana", META, GRID, INKS, at=(4, 5))
