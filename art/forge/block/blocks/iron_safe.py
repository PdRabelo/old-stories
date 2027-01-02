"""Cofre de mercador: caixa de ferro cintada, porta afundada na moldura, dobradiças de um lado e, no meio, o espelho
de latão com o buraco da chave."""
import numpy as np

from forge.block import parts as P

META = dict(name="Cofre de Ferro", name_en="Iron Safe", kind="shape", faces=["floor"],
            sound="metal", collision=True, outline="bounds", k=2, texture=128, max_colors=56, quantize="lab",
            desc="Cofre de ferro cintado com fechadura de latão.")
BODY = [(18, 21, 32), (32, 37, 52), (48, 55, 73), (70, 79, 99), (108, 119, 139)]
DOOR = [(14, 16, 25), (25, 29, 42), (38, 44, 60), (56, 64, 83), (88, 98, 118)]
BAND = [(40, 45, 58), (66, 73, 90), (96, 105, 123), (130, 140, 157), (176, 185, 197)]
BRASS = [(78, 48, 20), (124, 84, 34), (172, 126, 52), (212, 172, 84), (244, 220, 148)]


def model(m, face, variant):
    body, door = P.iron(BODY, marks=.3), P.iron(DOOR, marks=.3)
    band, band_y = P.iron(BAND, axis="x", marks=.3), P.iron(BAND, axis="y", marks=.3)
    brass = P.iron(BRASS, marks=.1)
    box = m.box

    def stud(name, x, y, z, face, paint):
        """Cabeça larga e baixa (1 x 1 x 0,5), para não virar cubo."""
        lo, hi = [x - .5, y - .5, z - .5], [x + .5, y + .5, z + .5]
        ax, out = {"north": (2, -1), "south": (2, 1), "up": (1, 1)}[face]
        lo[ax], hi[ax] = sorted(((x, y, z)[ax], (x, y, z)[ax] + .5 * out))
        box("root", name, tuple(lo), tuple(hi), paint)
    # pés em garra
    for x in (-5.5, 5.5):
        for z in (-4, 4):
            box("root", f"foot{x}_{z}", (x - 1.5, 0, z - 1.5), (x + 1.5, 1, z + 1.5), band)
            box("root", f"ankle{x}_{z}", (x - 1, 1, z - 1), (x + 1, 2, z + 1), body)
    box("root", "body", (-6.5, 2.5, -4.5), (6.5, 13, 5), body)
    box("root", "plinth", (-7, 2, -5.5), (7, 3.5, 5.5), band)
    box("root", "cornice", (-7, 12.5, -5.5), (7, 13.5, 5.5), band)
    box("root", "crown", (-5.5, 13.5, -4), (5.5, 14, 4), body)
    # moldura funda em volta da porta
    for s in (-1, 1):
        a, b = sorted((s * 5, s * 7))
        box("root", f"jamb{s}", (a, 3.5, -5.5), (b, 12.5, -3.5), band_y)
        box("root", f"rear{s}", (a, 3.5, 3.5), (b, 12.5, 5.5), band_y)
        for y in (4.5, 8, 11.5):
            if s < 0 and y != 8:                             # ali ficam as dobradiças
                continue
            stud(f"rv{s}{y}", s * 6, y, -5.5, "north", brass)
        for y in (4.5, 11.5):
            stud(f"rb{s}{y}", s * 6, y, 5.5, "south", brass)
    box("root", "door", (-5, 3.5, -5), (5, 12.5, -4.5), door)
    # cintas da porta saem das dobradiças e afinam até o espelho
    for y in (5, 11):
        box("root", f"strap{y}", (-5, y - .75, -5.5), (4, y + .75, -5), band)
        box("root", f"tip{y}", (4, y - .25, -5.5), (4.5, y + .25, -5), band)
        box("root", f"barrel{y}", (-6, y - 1.25, -6.5), (-4.5, y + 1.25, -5.5), band_y)
        P.rivets(m, "root", f"sr{y}", [(-3.25, y, -5.5), (2.75, y, -5.5)], "north", .5, brass)
    # espelho em escudo, com o buraco da chave recortado no desenho
    def key(x, y):
        return (np.hypot(x, y - 9) < .9) | ((np.abs(x) < .5) & (y > 6.9) & (y < 8.5)) | (
            (np.abs(x) < 1) & (y > 6.9) & (y < 7.5))

    def lockface(c):
        base = brass(c)
        if c["n"][2] > -.9:
            return base
        rgb = np.asarray(base.rgb, float).copy()
        k = key(c["wx"], c["wy"])
        ring = ~k & (key(c["wx"] + .5, c["wy"]) | key(c["wx"] - .5, c["wy"]) | key(c["wx"], c["wy"] - .5))
        rgb[ring] = BRASS[1]
        rgb[k] = (14, 11, 12)
        return base._replace(rgb=rgb)
    lockface._face = True
    box("root", "lock", (-2, 6.5, -6), (2, 10, -5), lockface)
    box("root", "lockfoot", (-1, 6, -6), (1, 6.5, -5), lockface)
    box("root", "lockcap", (-1, 10, -6), (1, 10.5, -5.5), lockface)
    # argola de puxar
    box("root", "pullboss", (3, 8.5, -6), (4, 9.5, -5), brass)
    box("root", "pulltop", (2.5, 8, -6.5), (4.5, 8.5, -6), brass)
    for x in (2.5, 4):
        box("root", f"pull{x}", (x, 6.5, -6.5), (x + .5, 8, -6), brass)
    box("root", "pullbot", (2.5, 6, -6.5), (4.5, 6.5, -6), brass)
    # alças dos lados e cinta por cima
    for s in (-1, 1):
        a, b = sorted((s * 6.5, s * 7))
        box("root", f"sidebelt{s}", (a, 7, -3.5), (b, 9, 3.5), band)
        a, b = sorted((s * 7, s * 7.5))
        for z in (-2, 1.5):
            box("root", f"lug{s}{z}", (a, 7.5, z), (b, 8.5, z + .5), brass)
        box("root", f"handle{s}", (a, 6.5, -2), (b, 7.5, 2), brass)
    for x in (-4, 4):
        box("root", f"over{x}", (x - 1, 14, -5), (x + 1, 14.5, 5), band)
        for z0, z1 in ((-5, -4), (4, 5)):
            box("root", f"overend{x}{z0}", (x - 1, 13.5, z0), (x + 1, 14, z1), band)
        for z in (-3.5, 3.5):
            stud(f"or{x}{z}", x, 14.5, z, "up", brass)
