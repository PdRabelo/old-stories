"""Colete de Batedor (armadura de peito; ficha art/forge/fichas/item_couro_batedor.md): couro de uma sela que ficou sem cavalo.
A aba da sela cobre o ombro esquerdo, o loro virou cinto, a tira fecha a frente torta e a manta do cavalo vai enrolada nas costas.
A frente abre fora do centro; nenhuma barra acaba na mesma altura. Rente ao corpo (parecer de 2026-12-31): só a aba e a manta passam de 1 px.

Coordenadas de forge/pixel/armor.py: +X é o lado direito de quem veste, a frente é -Z."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import CREAM, FLAP, LINEN, SADDLE, TAN, WOOL, cloth, face, hide

META = dict(name="Colete de Batedor", name_en="Scout's Vest", kind="armor", slot="chest", set="batedor", out="item/scout_vest.png",
            focus=(14, 12), compare=["leather_chestplate", "iron_chestplate"],
            desc="Já foi uma sela.",
            desc_en="It used to be a saddle.")

LACES = (22.0, 19.5, 17.0)
ROLL = (0, 17.5, 3.75)                                                      # o miolo da manta


def wool():
    """A manta enrolada: azul chapado, a listra crua perto de cada ponta, e na ponta a espiral do rolo."""
    def fn(c):
        x = c["X"]
        if c["face"] in ("east", "west"):
            r = np.hypot(c["Y"] - ROLL[1], c["Z"] - ROLL[2])        # pelo raio: as quatro caixas do rolo casam
            return WOOL[np.choose(np.clip(np.floor(r * 2).astype(int), 0, 3), [0, 3, 1, 3])]
        v = np.full(x.shape, 2 + {"up": 1, "down": -1}.get(c["face"], 0))
        v = np.where(V._hash(np.floor(x * 2 / 3), np.floor(c["py"] / 2), 41) < 0.16, v - 1, v)
        rgb = WOOL[v]
        for a, b in ((2.5, 3.0), (-3.5, -3.0)):
            rgb[(x > a) & (x < b)] = CREAM[1 + {"up": 1, "down": -1}.get(c["face"], 0)]
        return rgb
    return face(fn)


def _eyelets(side):
    """Ilhoses escuros na beira da frente, nas alturas da tira."""
    def post(c, rgb):
        if c["face"] == "north":
            edge = c["X"] < c["cube"].frm[0] + 1.0 if side == "right" else c["X"] > c["cube"].to[0] - 1.0
            for y in LACES:
                rgb[edge & (np.abs(c["Y"] - y) < 0.5)] = SADDLE[0]
        return rgb
    return post


def worn():
    m = A.suit("scout_vest", "chest")
    # a camisa por baixo
    m.put("body", "shirt", (-4, 4), (12, 24), (-2, 2), cloth(seed=3), inflate=C.SKIN)
    C.sleeve(m, "l", (14.5, 24), cloth(seed=11))
    C.sleeve(m, "r", (16.5, 24), cloth(seed=19))
    m.put("rarm", "cuff_r", (4, 8), (16.5, 17.5), (-2, 2), cloth(seed=23, base=4, folds=0), inflate=0.4)
    # o colete: a frente esquerda reta, a direita de viés; costas inteiras; cavas abertas
    m.put("body", "front_l", (-4.5, -1.5), (13, 24), (-2.5, -2), hide(seed=5, stitch=("right",), post=_eyelets("left")), inflate=0.1)
    for n, (y0, y1, x0) in enumerate(((21, 24, 2.5), (18, 21, 1.5), (15, 18, 0.5), (13, 15, 0.0))):
        m.put("body", f"front_r{n}", (x0, 4.5), (y0, y1), (-2.5, -2), hide(seed=9, post=_eyelets("right") if n < 3 else None), inflate=0.1 - 0.025 * n)
    m.put("body", "back", (-4.5, 4.5), (13, 24), (2, 2.5), hide(seed=13), inflate=0.1)
    for s, x in (("r", (4, 4.5)), ("l", (-4.5, -4))):
        m.put("body", f"side_{s}", x, (13, 20.5), (-2, 2), hide(seed=17), inflate=0.14)
    # a tira que fecha a frente, cruzada entre os ilhoses, e as pontas soltas
    thong = hide(FLAP, base=1, seed=23)
    for n, (y0, y1, x0, x1) in enumerate(((19.5, 22, -2, 2.75), (22, 19.5, -2, 1.75), (17, 19.5, -2, 1.75), (19.5, 17, -2, 0.75))):
        long, turn = np.hypot(x1 - x0, y1 - y0), float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
        long, cx, cy = round(long * 2) / 2, (x0 + x1) / 2, (y0 + y1) / 2
        m.put("body", f"lace{n}", (cx - long / 2, cx + long / 2), (cy - 0.25, cy + 0.25), (-2.75, -2.25), thong,
              pivot=(cx, cy, -2.5), rot=(0, 0, turn), inflate=0.06 - 0.02 * n)
    for name, x, y0, rz in (("end_a", 2.5, 18, 11), ("end_b", -2.5, 19.5, -8)):
        m.put("body", name, (x, x + 0.5), (y0, 22), (-2.75, -2.25), thong, pivot=(x, 22, -2.5), rot=(0, 0, rz), inflate=0.04)
    # o loro virado cinto, torto, com a fivela fora do centro e a sobra pendurada
    tilt = dict(pivot=(0, 14, 0), rot=(0, 0, -4))
    m.put("body", "belt", (-4.5, 4.5), (13, 14.5), (-2.5, 2.5), hide(FLAP, base=3, seed=29), inflate=0.2, **tilt)
    m.put("body", "buckle", (-3.5, -1.5), (12.5, 15), (-3, -2.5), C.ring(FLAP[1]), inflate=0.02, **tilt)
    m.put("body", "belt_tail", (-4, -3), (9.5, 13.5), (-3, -2.5), hide(FLAP, base=4, seed=31), pivot=(-3.5, 13.5, -2.5), rot=(2, 0, 6))
    # a barra: cada aba acaba numa altura, caída rente à perna
    for name, x, y, z, rx, seed in (("hem_fl", (-4.5, -0.5), (10.5, 13), (-2.5, -2), 3, 37), ("hem_fr", (0, 4.5), (11.5, 13), (-2.5, -2), 3, 41),
                                    ("hem_bl", (-4.5, 0.5), (9.5, 13), (2, 2.5), -3, 43), ("hem_br", (1, 4.5), (11, 13), (2, 2.5), -3, 47)):
        m.put("body", name, x, y, z, hide(seed=seed, stitch=("down",) if seed in (37, 43) else ()),
              pivot=(0, 13, z[0]), rot=(rx, 0, 0), inflate=0.08)
    for s, x, y0, rz in (("r", (4, 4.5), 11.5, 2), ("l", (-4.5, -4), 11, -2)):
        m.put("body", f"hem_s{s}", x, (y0, 13), (-2, 2), hide(seed=53), pivot=(x[0], 13, 0), rot=(0, 0, rz), inflate=0.06)
    # costas: o remendo claro e a manta enrolada, presa por duas correias
    m.put("body", "patch", (0.5, 3.5), (20.5, 23.5), (2.25, 2.75), hide(TAN, base=3, seed=3, post=C.square(SADDLE)), pivot=(2, 22, 2.5), rot=(0, 0, 11))
    strap = hide(FLAP, base=3, seed=61)
    for n, (hy, hz, rx) in enumerate(((1.5, 0.5, 0), (0.5, 1.5, 0), (1.5, 0.5, 45), (0.5, 1.5, 45))):
        y, z = (ROLL[1] - hy, ROLL[1] + hy), (ROLL[2] - hz, ROLL[2] + hz)
        turn = dict(pivot=ROLL, rot=(rx, 0, -6))
        m.put("body", f"roll{n}", (-4, 4), y, z, wool(), inflate=0.12 - 0.02 * n, **turn)
        for s, x in enumerate((-2, 1)):
            m.put("body", f"strap{s}_{n}", (x, x + 1), y, z, strap, inflate=0.28 - 0.02 * n, **turn)
    # o ombro esquerdo: a aba da sela, numa folha só, com a beira da frente em rolo e a argola
    flap = hide(FLAP, base=3, seed=67, stitch=("down",))
    flare = dict(pivot=(-8, 24, 0), rot=(0, 0, -4))
    m.put("larm", "cap", (-8, -4), (24, 24.5), (-2.5, 2.5), hide(FLAP, base=4, seed=71), inflate=0.08)
    m.put("larm", "cap_f", (-8, -5), (21, 24), (-2.5, -2), hide(FLAP, base=3, seed=73), inflate=0.1)
    m.put("larm", "cap_b", (-8, -4.5), (20, 24), (2, 2.5), hide(FLAP, base=3, seed=79), inflate=0.1)
    m.put("larm", "flap", (-8.5, -8), (18, 24.5), (-3, 3), flap, inflate=0.1, **flare)
    m.put("larm", "flap_2", (-8.5, -8), (16.5, 18), (-2.5, 2), flap, inflate=0.08, **flare)
    m.put("larm", "flap_3", (-8.5, -8), (15.5, 16.5), (-1.5, 1), hide(FLAP, base=2, seed=83), inflate=0.06, **flare)
    m.put("larm", "bolster", (-9, -8.5), (17.5, 24), (-3, -2), hide(FLAP, base=4, seed=89), inflate=0.08, **flare)
    m.put("larm", "ring", (-9, -8.5), (20.5, 22.5), (-0.5, 1.5), C.ring(FLAP[1]), **flare)
    # o ombro direito: só uma tira, para o braço da arma; e o antebraço enrolado em couro e corda
    m.put("rarm", "pad", (4, 8), (24, 24.5), (-2, 2), hide(seed=101, base=3), inflate=0.1)
    m.put("rarm", "pad_s", (8, 8.5), (21.5, 24.5), (-2, 2), hide(seed=103, stitch=("down",)), inflate=0.08)
    m.put("rarm", "bracer", (4, 8), (13, 16.5), (-2, 2), hide(seed=107, stitch=("down",)), inflate=0.34)
    m.put("rarm", "wrap", (4, 8), (14, 15), (-2, 2), C.rope("y", 13), inflate=0.42, pivot=(6, 14.5, 0), rot=(0, 0, 4))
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
    return C.icon("scout_vest", META, GRID, INKS)
