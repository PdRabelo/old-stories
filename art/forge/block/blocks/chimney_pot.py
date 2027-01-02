"""Chapéu de chaminé (`chimney_pot`, ficha art/forge/fichas/item_chimney_pot.md): o remate da chaminé de pedra ou
barro, de onde sai a fumaça. Substitui a fogueira escondida atrás de alçapões.

Cinco desenhos (`look`), cada um com um contorno próprio contra o céu:
    0 pote alto e torto, boca lascada     1 dois potes baixos     2 telhas em casinha
    3 pedra chata sobre seixos            4 chapéu de ferro amassado, remendado
A fumaça é partícula (EmitterShapeBlock): sai de dentro da boca e sobe como a da fogueira do jogo.
"""
import numpy as np

from forge.core import Paint

from ._fumaca import CLAY, MORTAR, STONE, dark, lip, mat, ring
from ._madeira import iron

SMOKE = "minecraft:campfire_cosy_smoke"


def _smoke(look, x, y, z, chance, vx=0.0, vz=0.0, r=1.0):
    """(x, y, z) no referencial da autoria; vira px do bloco."""
    return {"type": SMOKE, "chance": chance, "looks": [look], "far": True,
            "from": [x + 8 - r, y, z + 8 - r], "to": [x + 8 + r, y + 1.0, z + 8 + r],
            "speed": [vx, 0.06, vz], "spread": [0.002, 0.005, 0.002]}


META = dict(name="Chapéu de Chaminé", name_en="Chimney Pot", kind="shape", faces=["floor"], k=2, sound="stone",
            looks=["pote torto", "dois potes", "telhas", "pedra sobre seixos", "chapeu de ferro"],
            collision=True, outline="bounds", quantize="lab", texture=128, max_colors=40,
            desc="Remate de chaminé, preto de tantos invernos.",
            particles=[_smoke(0, 3.0, 16.0, 0.0, 0.11),
                       _smoke(1, -2.5, 10.5, 0.5, 0.08), _smoke(1, 4.0, 7.5, -1.0, 0.035, r=0.5),
                       _smoke(2, 0.0, 9.5, -3.0, 0.05), _smoke(2, 0.0, 9.5, 3.0, 0.05),
                       _smoke(3, -5.0, 3.5, 0.0, 0.03, vx=-0.006, r=0.5), _smoke(3, 5.0, 3.5, 0.0, 0.03, vx=0.006, r=0.5),
                       _smoke(3, 0.0, 3.5, -5.0, 0.02, vz=-0.006, r=0.5), _smoke(3, 0.0, 3.5, 5.0, 0.02, vz=0.006, r=0.5),
                       _smoke(4, 0.0, 9.0, 0.0, 0.11, r=2.5)])


def pad(m, w=6.0, lumps=()):
    """A sapata de argamassa: laje irregular de 12 a 14 px, com torrões na beirada e a boca da chaminé no meio."""
    p = mat(MORTAR, 2.2, seed=5, patch=1.0, lip=0.5)
    m.box("root", "pad", (-w, 0.0, -w), (w, 1.0, w), p)
    for i, (x0, z0, x1, z1, y1) in enumerate(lumps):
        y0 = 1.0 if x0 < w and x1 > -w and z0 < w and z1 > -w else 0.0
        m.box("root", f"lump{i}", (x0, y0, z0), (x1, max(y1, y0 + 0.5), z1), mat(MORTAR, 2.4 + 0.5 * (i % 2), seed=11 + i))


def crooked(m):
    """0: pote alto, em gomos que vão saindo do prumo para +X."""
    pad(m, 5.5, lumps=((-7.5, -3.0, -5.5, 1.5, 1.5), (3.0, -6.5, 6.5, -5.5, 2.0), (5.5, 0.0, 7.0, 4.5, 1.0),
                       (-4.0, 5.5, 0.0, 7.0, 2.0)))
    p = mat(CLAY, 2.4, seed=2, top=18.0, length=5.0)
    ring(m, "foot", -1.0, 0.0, 4.5, 1.0, 3.0, mat(CLAY, 1.7, seed=8, top=18.0, length=4.0))
    ring(m, "belly", -1.0, 0.0, 4.0, 3.0, 6.5, p)
    ring(m, "waist", 0.0, 0.0, 3.5, 6.5, 10.0, p)
    ring(m, "neck", 1.5, 0.0, 3.0, 10.0, 13.5, p)
    ring(m, "collar", 2.5, 0.0, 4.0, 13.5, 15.0, mat(CLAY, 3.0, seed=3, top=18.5, length=4.0))
    # a boca: o caco grande falta na frente, do lado esquerdo
    lip(m, "mouth", 3.0, 0.0, 3.5, 15.0, (15.0, 18.0, 16.0, 17.5), mat(CLAY, 2.7, seed=4, top=18.0, length=2.5,
                                                                     inside=(3.0, 0.0)))
    m.box("root", "shard_a", (3.5, 15.0, -3.5), (5.5, 17.0, -2.5), mat(CLAY, 2.6, seed=6, top=18.0, length=2.5,
                                                                     inside=(3.0, 0.0)))


def twins(m):
    """1: um pote barrigudo e um menor ao lado, de boca virada em beiço."""
    pad(m, 6.5, lumps=((-7.5, -2.0, -6.5, 4.0, 2.0), (1.0, 2.0, 6.5, 6.5, 2.0), (-2.0, -7.5, 3.0, -6.5, 1.5)))
    p = mat(CLAY, 2.5, seed=21, top=11.5, length=4.5)
    cx, cz = -2.5, 0.5
    ring(m, "a_foot", cx, cz, 3.0, 1.0, 2.5, p)
    ring(m, "a_belly", cx, cz, 4.0, 2.5, 6.5, p)
    ring(m, "a_neck", cx, cz, 2.5, 6.5, 9.5, p)
    lip(m, "a_mouth", cx, cz, 3.5, 9.5, (11.0, 11.5, 11.0, 11.5),
        mat(CLAY, 2.9, seed=22, top=12.0, length=2.5, inside=(cx, cz)))
    q = mat(CLAY, 1.7, seed=25, top=8.0, length=3.5)
    cx, cz = 4.0, -1.0
    ring(m, "b_belly", cx, cz, 2.5, 1.0, 5.0, q)
    ring(m, "b_neck", cx, cz, 2.0, 5.0, 6.0, q)
    lip(m, "b_mouth", cx, cz, 2.5, 6.0, (7.5, 8.5, 7.5, 7.5),
        mat(CLAY, 2.1, seed=26, top=9.0, length=2.0, inside=(cx, cz)))


def tiles(m):
    """2: telhas encostadas duas a duas, fazendo uma casinha; abertas na frente e atrás."""
    pad(m, 6.0, lumps=((-8.5, -5.0, -6.0, 5.5, 2.5), (6.0, -5.5, 8.5, 4.5, 2.0), (-3.0, -7.0, 2.0, -6.0, 1.5)))
    ring(m, "collar", 0.0, 0.0, 3.5, 1.0, 2.5, mat(CLAY, 1.4, seed=31, top=3.0, length=4.0))
    m.box("root", "flue", (-2.5, 2.5, -3.5), (2.5, 3.0, 3.5), dark)
    apex = 12.0
    for i, (side, z0, z1, length, over, tone) in enumerate((
            (-1, -6.0, -0.5, 13.0, 3.5, 2.4), (-1, -0.5, 5.0, 13.0, 1.0, 1.9),
            (1, -5.0, 0.5, 12.5, 0.5, 2.1), (1, 0.5, 6.0, 13.0, 2.0, 2.5))):
        paint = _tile(tone, 33 + i, apex)
        xa, xb = (-length, over) if side < 0 else (-over, length)
        y = apex if side < 0 else apex - 0.5
        m.box("root", f"tile{i}", (xa, y - 1.0, z0), (xb, y + 0.5, z1), paint,
              pivot=(0.0, apex, 0.0), rot=(0, 0, 45.0 if side < 0 else -45.0))
        # o filete da telha: uma aba no meio, que dá a ondulação
        zm = (z0 + z1) / 2
        xa2, xb2 = (-length + 1.0, -1.0) if side < 0 else (1.0, length - 1.0)
        m.box("root", f"rib{i}", (xa2, y + 0.5, zm - 1.0), (xb2, y + 1.0, zm + 1.0), _tile(tone + 0.6, 37 + i, apex),
              pivot=(0.0, apex, 0.0), rot=(0, 0, 45.0 if side < 0 else -45.0))


def _tile(tone, seed, apex):
    """Barro de telha: a fuligem vem de dentro (face de baixo) e lambe a cumeeira."""
    base = mat(CLAY, tone, seed=seed, top=apex + 1.0, length=4.5, lip=0.0)

    def fn(c):
        if c["face"] == "down":
            return dark(c)
        p = base(c)
        if c["face"] == "up":
            rgb = np.array(p.rgb, float)
            wy = np.broadcast_to(np.asarray(c["wy"], float), (c["h"], c["w"]))
            return Paint(rgb=np.where((wy > apex - 2.5)[..., None], rgb * 0.45 + 13, rgb))
        return p
    fn._face = True
    return fn


def capstone(m):
    """3: pedra chata sobre quatro seixos redondos; a fumaça sai pelos lados."""
    pad(m, 5.5, lumps=((-7.0, -1.0, -5.5, 1.0, 1.0), (5.5, -2.0, 6.5, 0.5, 1.0), (-1.0, 5.5, 1.5, 6.5, 1.0)))
    m.box("root", "flue", (-2.0, 1.0, -2.0), (2.0, 1.5, 2.0), dark)
    # seixos: calços altos e finos, de tamanhos e tons desiguais; o vão entre eles é por onde sai a fumaça
    for i, (cx, cz, a, h, tone) in enumerate(((-4.5, -4.0, 2.0, 6.0, 3.2), (4.0, -4.5, 1.5, 5.5, 2.0),
                                              (-4.0, 4.5, 1.5, 6.0, 1.8), (4.5, 4.0, 2.0, 5.5, 2.8))):
        p = mat(STONE, tone, seed=41 + i, top=h + 1.5, length=3.0, force=0.9)
        ring(m, f"peb{i}", cx, cz, a, 1.0, 3.5, p)
        ring(m, f"pebtop{i}", cx + 0.5, cz, 1.5, 3.5, h, p)
        if h < 6.0:
            m.box("root", f"shim{i}", (cx - 0.5, h, cz - 1.0), (cx + 2.0, 6.0, cz + 1.0), p)
    slab = mat(STONE, 2.8, seed=47, top=8.0, length=1.2, force=0.8)
    # a laje fina, torta: o lado oeste mais grosso
    m.box("root", "slab_w", (-8.0, 6.0, -5.0), (-2.0, 8.5, 5.5), slab)
    m.box("root", "slab", (-2.0, 6.0, -6.5), (5.5, 8.0, 7.0), slab)
    m.box("root", "slab_e", (5.5, 6.0, -4.5), (8.0, 7.5, 3.0), slab)
    m.box("root", "slab_n", (-6.0, 6.0, -7.0), (-2.0, 7.5, -5.0), slab)
    ring(m, "weight", -1.5, 0.5, 2.5, 8.5, 10.5, mat(STONE, 1.6, seed=51))
    m.box("root", "weight_top", (-2.5, 10.5, -0.5), (0.0, 11.5, 2.0), mat(STONE, 2.0, seed=52))


def _tin(tone, seed, top=None):
    base = iron(tone, seed=seed, rust=0.30, edge=0.9)

    def fn(c):
        if c["face"] == "down":
            return dark(c)
        p = base(c)
        if top is None or abs(c["n"][1]) > 0.5:
            return p
        from ._fumaca import soot
        return Paint(rgb=soot(c, np.array(p.rgb, float), top, 4.0, seed))
    fn._face = True
    return fn


def cowl(m):
    """4: cano curto de ferro e, em cima de três tiras, o chapéu batido, amassado de um lado, com um remendo."""
    pad(m, 5.5, lumps=((-6.5, 1.0, -5.5, 5.0, 2.0), (1.0, -7.0, 5.0, -5.5, 1.5), (5.5, -3.0, 7.0, 2.0, 1.0)))
    ring(m, "pipe", 0.0, 0.0, 3.5, 1.0, 5.0, _tin(1.6, 61, top=8.0))
    ring(m, "band", 0.0, 0.0, 4.0, 5.0, 6.0, _tin(2.8, 62))
    lip(m, "mouth", 0.0, 0.0, 3.5, 6.0, (7.5, 7.5, 7.5, 7.5), _tin(1.5, 63, top=8.0))
    strap = _tin(2.0, 64)
    m.box("root", "strap_w", (-4.5, 5.5, -1.0), (-3.5, 11.5, 0.0), strap)
    m.box("root", "strap_e", (3.5, 5.5, 0.0), (4.5, 10.5, 1.0), strap)
    m.box("root", "strap_s", (-0.5, 5.5, 3.5), (0.5, 11.0, 4.5), strap)
    # aba larga de cone baixo; o lado leste foi amassado e pende dois degraus
    for nm, x0, x1, z0, z1, y, tone in (("w", -8.5, -3.0, -6.0, 6.0, 11.5, 2.5), ("n", -3.0, 3.0, -7.5, -4.0, 11.0, 2.2),
                                        ("s", -3.0, 3.0, 4.0, 7.5, 11.0, 2.8), ("e", 3.0, 6.0, -6.0, 6.0, 10.5, 2.0),
                                        ("tip", 6.0, 8.5, -3.5, 2.0, 9.5, 1.6)):
        m.box("root", f"brim_{nm}", (x0, y, z0), (x1, y + 1.0, z1), _tin(tone, 65))
    ring(m, "cone1", -1.0, 0.0, 5.0, 12.0, 13.5, _tin(2.3, 67))
    ring(m, "cone2", -2.0, 0.0, 3.0, 13.5, 15.5, _tin(2.9, 68))
    m.box("root", "knob", (-3.0, 15.5, -0.5), (-2.0, 17.0, 0.5), _tin(1.3, 70))
    # o remendo: chapa de zinco mais clara, rebitada, na aba da frente
    m.box("root", "patch_brim", (-8.0, 12.5, -5.0), (-6.0, 13.0, 0.0), _patch)
    m.box("root", "patch_front", (-3.0, 12.0, -7.0), (2.0, 12.5, -5.0), _patch)
    for i, x in enumerate((-2.5, 1.0)):
        m.box("root", f"rivet{i}", (x, 12.5, -6.5), (x + 0.5, 13.0, -6.0), _tin(4.0, 71))


def _patch(c):
    X, Y, Z = (np.broadcast_to(np.asarray(c[a], float), (c["h"], c["w"])) for a in "XYZ")
    base = np.array((138, 136, 124), float)
    rgb = np.broadcast_to(base, (c["h"], c["w"], 3)).copy()
    rgb[np.asarray(c["edge"]) < 1] = (104, 100, 94)
    return Paint(rgb=rgb)


_patch._face = True

DESIGNS = (crooked, twins, tiles, capstone, cowl)


def model(m, face, variant):
    DESIGNS[variant](m)
