"""Roda de oleiro de chute: volante pesado rente ao chão, eixo, prato e o vaso ainda na roda. A bancada em volta deixa
a frente aberta para o pé e guarda a tigela de água e as bolas de barro."""
import numpy as np

from forge.block import parts as P
from forge.elements import surface

META = dict(name="Roda de Oleiro", name_en="Potter's Wheel", kind="shape", faces=["floor"],
            sound="wood", collision=True, outline="bounds", k=2, texture=256, max_colors=64, quantize="lab",
            desc="Torno de carvalho com um vaso de barro ainda úmido.")
CLAY = [(84, 38, 27), (126, 60, 39), (170, 87, 55), (204, 120, 78), (232, 160, 114)]
OAK = [(40, 26, 17), (64, 42, 27), (92, 62, 39), (122, 86, 55), (154, 114, 76)]
TOP = [(70, 48, 30), (104, 74, 46), (138, 102, 66), (168, 130, 88), (196, 160, 116)]
STONE = [(70, 66, 64), (98, 93, 88), (128, 122, 113), (160, 153, 141), (192, 185, 170)]
HEAD_Y = 11.0
# (altura, raio) do vaso, de baixo para cima: pé, bojo alto, ombro, gargalo e boca aberta
POT = ((1.0, 2.0), (1.0, 2.75), (1.0, 3.25), (1.5, 3.75), (1.0, 3.25), (.5, 2.5), (1.0, 1.75), (.5, 2.25))


def model(m, face, variant):
    rim = HEAD_Y + sum(h for h, _ in POT)

    def wet(c, field, lab):
        y, r = c["wy"], np.hypot(c["wx"], c["wz"])
        if c["n"][1] > .9:
            inside = (y > rim - .3) & (r < 1.6)
            lab[inside] = (.24, .02, .02)
            return lab
        lab[..., 0] += .035 * np.where(np.floor(y * 2) % 2 == 0, 1, -1)       # as marcas dos dedos
        lab[..., 0] += .07 * (c["wx"] < -1) - .05 * (c["wx"] > 2)
        slip = (y > HEAD_Y + 4.4) & (y < HEAD_Y + 5.1)                        # a faixa de engobe
        lab[slip] = lab[slip] * .25 + np.array((.84, .02, .06)) * .75
        return lab

    def splash(c, field, lab):
        r = np.hypot(c["wx"], c["wz"])
        if c["n"][1] > .9:
            mud = (r < 3.0) | ((r < 4.2) & (field.noise(1.6, seed=5) > .55))
            lab[mud] = lab[mud] * .25 + np.array((.55, .075, .065)) * .75
            lab[..., 0] -= .06 * (np.abs(r - 3.6) < .25)
        return lab

    def grooves(c, field, lab):
        r = np.hypot(c["wx"], c["wz"])
        if c["n"][1] > .9:
            lab[..., 0] -= .12 * (np.abs(r - 4.4) < .3)
            lab[..., 0] += .07 * (r > 5.6)
        return lab

    clay = surface("stone", CLAY, clusters=.08, level=.6, post=wet)
    iron = P.iron(axis="y")
    leg, rail, rail_z = P.wood(OAK, "y", wear=.25), P.wood(OAK, "x", wear=.3), P.wood(OAK, "z", wear=.3)
    top_z = P.wood(TOP, "z", wear=.25)
    # volante de pedra, eixo e prato
    P.round_solid(m, "root", "fly", 1, 3, 6, surface("stone", STONE, clusters=.2, post=grooves), sides=16)
    P.round_solid(m, "root", "hub", 3, 4, 2, iron)
    m.box("root", "pivot", (-1, 0, -1), (1, 1, 1), iron)
    m.box("root", "axle", (-.75, 4, -.75), (.75, 9, .75), leg)
    P.round_solid(m, "root", "neck", 9, 10, 2.5, iron)
    P.round_solid(m, "root", "head", 10, HEAD_Y, 4.5, surface("wood", TOP, axis=(1, 0, 0), post=splash), sides=16)
    y = HEAD_Y
    for i, (h, r) in enumerate(POT):
        P.round_solid(m, "root", f"pot{i}", y, y + h, r, clay)
        y += h
    # armação: quatro pernas, travessas e as duas abas da bancada
    for x in (-7, 7):
        for z in (-5.5, 6.5):
            P.post(m, "root", f"leg{x}_{z}", x, z, 0, 8, 2, leg)
        m.box("root", f"side{x}", (x - .5, 5.5, -4.5), (x + .5, 7, 5.5), rail_z)
        a, b = (-8, -5) if x < 0 else (5, 8)
        m.box("root", f"shelf{x}", (a, 8, -7), (b, 9, 7.5), top_z)
        for z in (-5.5, 6.5):
            m.box("root", f"peg{x}_{z}", (x - .5, 9, z - .5), (x + .5, 9.5, z + .5), leg)
    m.box("root", "back", (-5, 7.5, 5.5), (5, 9.5, 7.5), rail)
    m.box("root", "bridge", (-6.5, 6, 1), (6.5, 7.5, 2.5), rail)
    m.box("root", "collar", (-1.5, 5.5, -1.5), (1.5, 8, 1), iron)
    # sobre as abas: barro por usar, tigela de água e a espátula
    lump = surface("stone", CLAY[:4], clusters=.15, level=.6)
    for i, (r, y0, y1, x, z) in enumerate(((1.25, 9, 9.5, -6.5, -1), (1.5, 9.5, 10.5, -6.5, -1), (1, 10.5, 11, -6.5, -1),
                                           (1, 9, 10, -6.5, 2.5), (.5, 10, 10.5, -6.5, 2.5))):
        P.round_solid(m, "root", f"lump{i}", y0, y1, r, lump, center=(x, z))

    def water(c, field, lab):
        r = np.hypot(c["wx"] - 6.5, c["wz"] + 1.5)
        if c["n"][1] > .9:
            lab[r < 1.1] = (.62, -.03, -.035)
        return lab
    bowl = surface("stone", CLAY, clusters=.08, post=water)
    P.round_solid(m, "root", "bowl0", 9, 9.5, 1, bowl, center=(6.5, -1.5))
    P.round_solid(m, "root", "bowl1", 9.5, 11, 1.5, bowl, center=(6.5, -1.5))
    m.box("root", "rib", (6, 9, 2), (6.5, 9.5, 5), P.wood(P.RINGS, "z"))
