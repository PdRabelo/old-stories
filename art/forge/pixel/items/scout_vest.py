"""Colete de Batedor (armadura de peito; ficha art/forge/fichas/item_scout_vest.md): couro de uma sela que ficou sem cavalo.
A aba da sela cobre o ombro esquerdo, o loro virou cinto, a corda de rede fecha a frente torta e a manta do cavalo vai
enrolada nas costas. A frente abre fora do centro; nenhuma barra acaba na mesma altura.

Coordenadas de forge/pixel/armor.py: +X é o lado direito de quem veste, a frente é -Z."""
import numpy as np

from forge.core import Paint
from forge.pixel import armor as A
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items._oficio import cols

META = dict(name="Colete de Batedor", name_en="Scout's Vest", kind="armor", slot="chest", out="item/scout_vest.png",
            focus=(14, 12), compare=["leather_chestplate", "iron_chestplate"],
            desc="Já foi uma sela.")

#             0         1         2         3         4         5
SADDLE = cols("21110d", "3b2016", "5a3322", "774730", "935f3f", "b17f56")   # castanho de sela, engraxado
FLAP = cols("1a0e0c", "2d1813", "44261c", "5c3626", "774a33", "95664a")     # a aba: o mesmo couro, mais escuro de suor
TAN = cols("4a3320", "79572f", "a07a48", "bd9964", "d3b581")                # o remendo, de outro animal
LINEN = cols("5d5041", "85765f", "a89a7e", "c5b99b", "ddd3b8")              # a camisa crua
WOOL = cols("1d2833", "2e3e4c", "435868", "5c7484", "7d95a0")               # a manta, azul desbotado
CREAM = cols("8e8467", "b9ae8c", "d8cfae")


def full(rgb):
    return Paint(rgb=rgb, alpha=np.ones(rgb.shape[:2]))


def face(fn):
    def paint(c):
        return full(fn(c))
    paint._face = True
    return paint


def hide(ramp=SADDLE, base=3, seed=0, stitch=(), worn=0.05, post=None):
    """Couro: chapado, quina gasta em cima e escura embaixo, poucas marcas de uso compridas. stitch: os lados com costura
    ("up", "down", "left", "right" da face), um ponto sim e um não, a um texel da borda."""
    def fn(c):
        h, w = c["h"], c["w"]
        jj, ii = np.mgrid[0:h, 0:w]
        turn = {"up": 1, "down": -1, "east": 0, "west": 0, "south": 0}.get(c["face"], 0)
        v = np.full((h, w), base + turn)
        side = {"north": 1, "south": 2, "east": 3, "west": 4}.get(c["face"], 5)
        if min(h, w) > 4:                                           # riscos compridos e rasos: mancha redonda vira camuflagem
            mark = V._hash(np.floor((ii + seed) / 5), jj, seed + side)
            v = np.where(mark > 1 - worn, v + 1, np.where(mark < worn, v - 1, v))
        if h > 2:
            rub = V._hash(np.floor(ii / 3), 3, seed + side * 7) > 0.3
            v = np.where((jj == 0) & rub, base + turn + 1, v)
            v = np.where(jj == h - 1, base + turn - 1, v)
        rgb = ramp[np.clip(v, 0, len(ramp) - 1)]
        if c["face"] in ("up", "down"):
            return rgb
        for s in stitch:
            along, off = (ii, jj if s == "up" else h - 1 - jj) if s in ("up", "down") else (jj, ii if s == "left" else w - 1 - ii)
            line = off == 1
            rgb[line & (along % 4 < 2)] = TAN[2] if ramp is SADDLE else TAN[1]
        return post(c, rgb) if post else rgb
    return face(fn)


def cloth(seed=0, base=3, folds=True):
    """Linho cru: dois tons, com poucas dobras compridas que descem."""
    def fn(c):
        h, w = c["h"], c["w"]
        jj, ii = np.mgrid[0:h, 0:w]
        side = {"north": 1, "south": 2, "east": 3, "west": 4}.get(c["face"], 5)
        v = np.full((h, w), base + {"up": 1, "down": -2}.get(c["face"], 0))
        if folds and h > 4:
            drift = ii + np.floor(jj / 4)
            f = V._hash(drift, np.floor((jj + 3 * side) / 7), seed + side)
            v = np.where(f < 0.2, v - 1, v)
        v = np.where((jj == h - 1) & (h > 3), v - 1, v)
        return LINEN[np.clip(v, 0, 4)]
    return face(fn)


def wool():
    """A manta enrolada: azul chapado, a listra crua perto de cada ponta, e na ponta a espiral do rolo."""
    def fn(c):
        x = c["X"]
        if c["face"] in ("east", "west"):
            r = np.hypot(c["Y"] - ROLL[1], c["Z"] - ROLL[2])        # pelo raio: as quatro caixas do rolo casam
            return WOOL[np.choose(np.clip(np.floor(r * 2).astype(int), 0, 4), [0, 3, 1, 3, 2])]
        v = np.full(x.shape, 2 + {"up": 1, "down": -1}.get(c["face"], 0))
        v = np.where(V._hash(np.floor(x * 2 / 3), np.floor(c["py"] / 2), 41) < 0.16, v - 1, v)
        rgb = WOOL[v]
        for a, b in ((3.5, 4.0), (-4.5, -4.0), (-3.5, -3.0)):
            rgb[(x > a) & (x < b)] = CREAM[1 + {"up": 1, "down": -1}.get(c["face"], 0)]
        return rgb
    return face(fn)


def rope(axis="x", seed=0):
    return V.rope(axis, seed=seed)


def iron(base=3):
    return face(lambda c: O.iron_rgb(c, (c["h"], c["w"]), base))


def _eyelets(side):
    """Ilhoses escuros na beira da frente, nas alturas da corda."""
    def post(c, rgb):
        if c["face"] == "north":
            edge = c["X"] < c["cube"].frm[0] + 1.0 if side == "right" else c["X"] > c["cube"].to[0] - 1.0
            for y in LACES:
                rgb[edge & (np.abs(c["Y"] - y) < 0.5)] = SADDLE[0]
        return rgb
    return post


def _patch(c, rgb):
    if c["face"] == "south":                                       # pontos largos e desiguais em volta
        h, w = c["h"], c["w"]
        jj, ii = np.mgrid[0:h, 0:w]
        rim = np.minimum.reduce([ii, jj, w - 1 - ii, h - 1 - jj]) == 0
        rgb[rim & (V._hash(ii // 2, jj // 2, 8) > 0.45)] = SADDLE[1]
    return rgb


LACES = (22.0, 19.5, 17.0)
ROLL = (0, 17, 5)                                                           # o miolo da manta


def worn():
    m = A.suit("scout_vest", "chest")
    linen, left, right = cloth(3), cloth(11), cloth(19)
    # a camisa por baixo
    m.put("body", "shirt", (-4.5, 4.5), (12, 24), (-2.5, 2.5), linen)
    m.put("larm", "sleeve_l", (-8.5, -3.5), (14.5, 24.5), (-2.5, 2.5), left, inflate=0.04)
    m.put("rarm", "sleeve_r", (3.5, 8.5), (17, 24.5), (-2.5, 2.5), right, inflate=0.04)
    m.put("rarm", "cuff_r", (3.5, 8.5), (16.5, 18), (-2.5, 2.5), cloth(23, base=4, folds=False), inflate=0.35)
    # o colete: a frente esquerda reta, a direita de viés; costas inteiras; cavas abertas
    lp, rp = hide(seed=5, stitch=("right",), post=_eyelets("left")), hide(seed=9, post=_eyelets("right"))
    m.put("body", "front_l", (-4.5, -1.5), (13, 24), (-3, -2.5), lp)
    for n, (y0, y1, x0) in enumerate(((21, 24, 2.5), (18, 21, 1.5), (15, 18, 0.5), (13, 15, 0.0))):
        m.put("body", f"front_r{n}", (x0, 4.5), (y0, y1), (-3, -2.5), rp if n < 3 else hide(seed=9))
    m.put("body", "back", (-4.5, 4.5), (13, 24), (2.5, 3), hide(seed=13))
    for s, x in (("r", (4.5, 5)), ("l", (-5, -4.5))):
        m.put("body", f"side_{s}", x, (13, 20.5), (-2.5, 2.5), hide(seed=17))
    # a tira que fecha a frente, cruzada entre os ilhoses, e as pontas soltas
    thong = hide(FLAP, base=1, seed=23)
    for n, (y0, y1, x0, x1) in enumerate(((19.5, 22, -2, 2.75), (22, 19.5, -2, 1.75), (17, 19.5, -2, 1.75), (19.5, 17, -2, 0.75))):
        long, turn = np.hypot(x1 - x0, y1 - y0), float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
        long, cx, cy = round(long * 2) / 2, (x0 + x1) / 2, (y0 + y1) / 2
        m.put("body", f"lace{n}", (cx - long / 2, cx + long / 2), (cy - 0.25, cy + 0.25), (-3.5, -3), thong,
              pivot=(cx, cy, -3), rot=(0, 0, turn), inflate=0.1 - 0.02 * n)
    for name, x, y0, rz in (("end_a", 2.5, 18, 11), ("end_b", -2.5, 19.5, -8)):
        m.put("body", name, (x, x + 0.5), (y0, 22), (-3.5, -3), thong, pivot=(x, 22, -3), rot=(0, 0, rz), inflate=0.08)
    # o loro virado cinto, torto, com a fivela fora do centro e a sobra pendurada
    belt = hide(FLAP, base=3, seed=29)
    tilt = dict(pivot=(0, 14, 0), rot=(0, 0, -4))
    m.put("body", "belt", (-5, 5), (13, 15), (-3, 3), belt, inflate=0.3, **tilt)

    def ring(c):
        rgb = O.iron_rgb(c, (c["h"], c["w"]), 4)
        if c["face"] == "north":
            rgb[c["edge"] >= 1] = FLAP[1]
            rgb[(c["edge"] >= 1) & (c["py"] == c["h"] // 2)] = O.IRON[4]
        return rgb
    m.put("body", "buckle", (-3.5, -1), (12.5, 15.5), (-4, -3), face(ring), **tilt)
    m.put("body", "belt_tail", (-4.5, -3.5), (9, 13.5), (-4, -3.5), hide(FLAP, base=4, seed=31), pivot=(-4, 13.5, -3.5), rot=(3, 0, 9))
    # a barra: cada aba acaba numa altura
    for name, x, y, z, rx, seed in (("hem_fl", (-4.5, -0.5), (10, 13), (-3, -2.5), 7, 37), ("hem_fr", (0, 4.5), (11, 13), (-3, -2.5), 7, 41),
                                    ("hem_bl", (-4.5, 0.5), (9, 13), (2.5, 3), -9, 43), ("hem_br", (1, 4.5), (10.5, 13), (2.5, 3), -9, 47)):
        m.put("body", name, x, y, z, hide(seed=seed, stitch=("down",) if seed in (37, 43) else ()),
              pivot=(0, 13, z[0]), rot=(rx, 0, 0))
    for s, x, y0, rz in (("r", (4.5, 5), 11, 5), ("l", (-5, -4.5), 10, -5)):
        m.put("body", f"hem_s{s}", x, (y0, 13), (-2.5, 2.5), hide(seed=53), pivot=(x[0], 13, 0), rot=(0, 0, rz))
    # costas: o remendo claro e a manta enrolada, presa por duas correias
    m.put("body", "patch", (0.5, 3.5), (20.5, 23.5), (3, 3.5), hide(TAN, base=3, seed=3, post=_patch), pivot=(2, 22, 3), rot=(0, 0, 11))
    strap = hide(FLAP, base=3, seed=61)
    for n, (hy, hz, rx) in enumerate(((2, 0.75, 0), (0.75, 2, 0), (2, 0.75, 45), (0.75, 2, 45))):
        y, z = (ROLL[1] - hy, ROLL[1] + hy), (ROLL[2] - hz, ROLL[2] + hz)
        turn = dict(pivot=ROLL, rot=(rx, 0, -6))
        m.put("body", f"roll{n}", (-5, 5), y, z, wool(), inflate=0.06 - 0.02 * n, **turn)
        for s, x in enumerate((-2.5, 2.0)):
            m.put("body", f"strap{s}_{n}", (x, x + 1), y, z, strap, inflate=0.34 - 0.02 * n, **turn)
    # o ombro esquerdo: a aba da sela, com a beira da frente em rolo e a sobreaba com a argola
    flap = hide(FLAP, base=3, seed=67, stitch=("down",))
    flare = dict(pivot=(-8.5, 24.5, 0), rot=(0, 0, -7))
    m.put("larm", "cap", (-8.5, -4), (24.5, 25), (-3, 3), hide(FLAP, base=4, seed=71))
    m.put("larm", "cap_f", (-8.5, -5), (20.5, 24.5), (-3, -2.5), hide(FLAP, base=3, seed=73), inflate=0.05)
    m.put("larm", "cap_b", (-8.5, -4.5), (19.5, 24.5), (2.5, 3), hide(FLAP, base=3, seed=79), inflate=0.05)
    m.put("larm", "flap", (-9.5, -8.5), (18, 25), (-3.5, 3.5), flap, **flare)
    m.put("larm", "flap_2", (-9.5, -8.5), (16.5, 18), (-3, 2.5), flap, **flare)
    m.put("larm", "flap_3", (-9.5, -8.5), (15.5, 16.5), (-2, 1), hide(FLAP, base=2, seed=83), **flare)
    m.put("larm", "bolster", (-10.5, -9.5), (17.5, 24.5), (-3.5, -2), hide(FLAP, base=4, seed=89), **flare)
    m.put("larm", "skirt", (-10, -9.5), (21, 25), (-1.5, 3), hide(FLAP, base=2, seed=97, stitch=("down",)), **flare)
    m.put("larm", "ring", (-10.5, -10), (21.5, 23.5), (0, 2), face(ring), **flare)
    # o ombro direito: só uma tira, para o braço da arma; e o antebraço enrolado em couro e corda
    m.put("rarm", "pad", (4, 9), (24.5, 25), (-3, 3), hide(seed=101, base=3))
    m.put("rarm", "pad_s", (8.5, 9), (21.5, 24.5), (-3, 3), hide(seed=103, stitch=("down",)), inflate=0.02)
    m.put("rarm", "bracer", (3.5, 8.5), (13, 16.5), (-2.5, 2.5), hide(seed=107, stitch=("down",)), inflate=0.1)
    m.put("rarm", "wrap", (3.5, 8.5), (14, 15.5), (-2.5, 2.5), rope("y", 13), inflate=0.3, pivot=(6, 15, 0), rot=(0, 0, 5))
    return m


GRID = ["....SSSS.......SSFFFf.....",
        "...SSssssm...mlsFFFFFff...",
        "..SSssssslmmmllssfffffffg.",
        "..SsssssstllllltsfffifffgF",
        "..sssssssltlltlssffijiffgF",
        "..dsssssslltllsssfffifffgf",
        "...dsssssltltlssdffffffggf",
        "....ssssstllltssdgffffffgf",
        "....sssssslltlssddgTfTTfg.",
        "....ssssssltltssdk.gggggx.",
        "....dssssstlltssdk..xgx...",
        "....dsssssslttssdk........",
        "..v.dsssssstltssdk.w......",
        ".wWvddsssssslssddkwWcw....",
        ".cWwgffffffffffffgWwcw....",
        ".wWvgffffffIIIIffgwvcv....",
        "..v.xggggggIxxIggxvv......",
        "....kdddxggIiiIffgw.......",
        "....sssssdxIjjIgggf.......",
        "....Ssssssk.ssffgssg......",
        "....dsssssdkssffgsss......",
        ".....dddddd.sssfgsss......",
        "............TsTsfsTs......",
        ".............dddddd......."]
INKS = {"S": (SADDLE[4], "hide"), "s": (SADDLE[3], "hide"), "d": (SADDLE[2], "hide"), "k": (SADDLE[1], "hide"),
        "F": (FLAP[5], "flap"), "f": (FLAP[3], "flap"), "g": (FLAP[2], "flap"), "x": (FLAP[1], "flap"), "t": (FLAP[1], "flap"),
        "T": (TAN[2], "hide"), "l": (LINEN[3], "cloth"), "m": (LINEN[2], "cloth"), "I": (O.IRON[5], "iron"), "i": (O.IRON[4], "iron"),
        "j": (O.IRON[2], "iron"), "W": (WOOL[4], "wool"), "w": (WOOL[3], "wool"), "v": (WOOL[2], "wool"), "c": (CREAM[1], "wool")}


def build():
    """O colete sozinho, de frente: a aba sobre um ombro, a frente aberta e as pontas da manta aparecendo por trás."""
    ic = O.Icon((0, 0))
    for j, row in enumerate(GRID):
        for i, ch in enumerate(row):
            if ch != ".":
                ic.put(3 + i, 4 + j, *INKS[ch])
    ink = {"hide": (SADDLE[0], SADDLE[0]), "flap": (FLAP[0], FLAP[0]), "cloth": (SADDLE[0], SADDLE[0]), "iron": (O.IRON[0], O.IRON[0]),
           "wool": (WOOL[0], WOOL[0])}
    return O.draw_icon(Sprite("scout_vest", size=32, color="free", focus=META["focus"], max_colors=32), ic.outline(ink))
