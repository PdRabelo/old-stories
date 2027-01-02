"""Mó de reserva do moinho: disco cintado de ferro, com a segurelha no olho. Em pé, presa por dois calços; deitada,
sobre duas ripas, com farinha na face.

Os sulcos são retos e vão do olho à borda: um comprido por bloco do anel, um curto no bloco seguinte. Nada gira em
volta do centro (a primeira versão lia como concha).
"""
import numpy as np

from forge.block import parts as P
from forge.elements import surface

META = dict(name="Mó de Moinho", name_en="Millstone", kind="shape", faces=["floor", "lying"],
            sound="stone", collision=True, outline="bounds", k=2, texture=256, max_colors=56, quantize="lab",
            desc="Pedra de moinho com encaixe para o eixo. Agache para deitar.")
GRIT = [(78, 70, 62), (112, 102, 88), (148, 137, 118), (182, 171, 149), (216, 206, 184)]
IRON = [(20, 20, 28), (36, 37, 48), (58, 60, 74), (92, 95, 110), (146, 149, 162)]
OAK = [(40, 26, 17), (64, 42, 27), (92, 62, 39), (122, 86, 55), (154, 114, 76)]
R, EYE, THICK = 7.5, 2.5, 4.5


def model(m, face, variant):
    flat = face == "lying"
    axis, center, start = ("y", (0.0, 0.0), 1.0) if flat else ("z", (0.0, 7.5), -2.25)
    end = start + THICK

    def dress(c, field, lab):
        n_ = c["n"]
        if abs(n_[1 if flat else 2]) < .9:
            return lab
        u = c["wx"]
        v = c["wz"] if flat else c["wy"] - 7.5
        r = np.hypot(u, v)
        # distância à linha do meio do bloco: a menor entre as direções múltiplas de 22,5 graus
        th = np.arctan2(v, u)
        step = np.pi / 8
        k = np.round(th / step)
        d = r * np.sin(th - k * step)
        deep = (k.astype(int) % 2 == 0)
        groove = (np.abs(d) < .3) & np.where(deep, r > 3.4, r > 5.0) & (r < 6.9)
        lip = (d > .3) & (d < .8) & np.where(deep, r > 3.4, r > 5.0) & (r < 6.9)
        lab[..., 0] -= .17 * groove
        lab[..., 0] += .06 * lip
        lab[..., 0] -= .10 * (r < 3.0)                      # o rebaixo em volta do olho
        lab[..., 0] += .05 * ((r > 3.0) & (r < 3.6))
        if flat:                                            # farinha presa na face
            dust = (r < 5.4) & (r > 2.2) & ~groove & (field.noise(2.2, seed=7) > .56)
            lab[dust, 0] = np.maximum(lab[dust, 0], .88)
        return lab

    stone = surface("stone", GRIT, level=.56, clusters=.14, wear=0.0, post=dress)
    P.round_ring(m, "root", "stone", start, end, R - .5, EYE, stone, axis, center)
    hoop = surface("stone", IRON, clusters=.14, level=.42, wear=0.0)
    mid = (start + end) / 2
    P.round_ring(m, "root", "hoop", mid - 1.25, mid + 1.25, R, R - .5, hoop, axis, center)
    # segurelha: a barra de ferro que atravessa o olho, com o encaixe quadrado do eixo
    iron = P.iron(IRON[1:], axis="x", marks=.25)

    def at(name, x, v, a, paint):
        (x0, x1), (v0, v1), (a0, a1) = x, v, a
        if flat:
            m.box("root", name, (x0, a0, v0), (x1, a1, v1), paint)
        else:
            m.box("root", name, (x0, v0 + 7.5, a0), (x1, v1 + 7.5, a1), paint)
    lo, hi = start - .25, end + .25
    for s in (-1, 1):
        a, b = sorted((s * 1.0, s * 3.5))
        at(f"rynd{s}", (a, b), (-.75, .75), (lo, hi), iron)
        at(f"socket{s}", (-1, 1), tuple(sorted((s * .75, s * 1.25))), (lo + .5, hi - .5), iron)
    oak, cut = P.wood(OAK, "z", wear=.3), P.wood(OAK, "x", wear=.3)
    if flat:
        for z in (-4.0, 4.0):
            m.box("root", f"batten{z}", (-7.5, 0, z - 1), (7.5, 1, z + 1), cut)
        return
    for s in (-1, 1):                                            # calços dos dois lados, em degrau
        for i, (a, b, h) in enumerate(((3.0, 7.5, 1.0), (4.5, 7.0, 2.0))):
            x0, x1 = sorted((s * a, s * b))
            m.box("root", f"chock{s}_{i}", (x0, i * 1.0, -3.5), (x1, h, 3.5), oak)
