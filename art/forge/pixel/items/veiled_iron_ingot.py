"""Lingote de ferro velado (lote da ferraria). Investimento: de ofício com o Véu. Lingote trapezoidal como o do jogo,
mas de ferro escuro puxado ao azul, com veios ciano do cristal que pulsam devagar. Sai do cadinho com ferro e pó de
drusa (liga, OFICIOS_FERRARIA 5.2).

O5b-5: vira held3d. O 3D (deitado) aparece no ninho do braseiro, na bigorna e na tenaz; os veios pulsam igual ao
ícone."""
import numpy as np

from forge.color import shade
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Lingote de ferro velado", name_en="Veiled Iron Ingot", kind="held3d",
            out="item/veiled_iron_ingot.png", stack=64, focus=(16, 15), silhouette="lingote",
            compare=["iron_ingot", "netherite_ingot"],
            desc="Ferro ligado ao pó de drusa. Mais duro, mais difícil de trabalhar.",
            animate=S.PULSE_ANIM)

TOP = [(4.0, 15.0), (19.0, 9.0), (28.0, 13.0), (13.0, 19.0)]
FRONT = [(13.0, 19.0), (28.0, 13.0), (28.0, 18.0), (13.0, 24.0)]
END = [(4.0, 15.0), (13.0, 19.0), (13.0, 24.0), (4.0, 20.0)]
VEINS = [[(8.0, 15.4), (12.0, 13.8), (15.0, 14.2), (19.0, 12.4)],
         [(14.0, 21.4), (18.0, 19.0), (22.0, 18.6), (26.0, 16.0)],
         [(6.0, 18.0), (9.0, 19.8)]]


def _shape(c, kind="lingote"):
    top, front, end = c.poly(TOP), c.poly(FRONT), c.poly(END)
    return top, front, end


def silhouettes():
    c = Canvas(32)
    return {"lingote": S.union(*_shape(c))}


def build(t=0.0):
    s = Sprite("veiled_iron_ingot", size=32, color="free", focus=META["focus"])
    c = s.c
    top, front, end = _shape(c)
    s.silhouette = silhouettes()[META["silhouette"]]
    s.part("top", top, S.FERRO_VELADO, material="metal", normal=(-0.3, -0.8, 1.0), band=0.3, z=2)
    s.part("front", front, S.FERRO_VELADO, material="metal", normal=(0.4, 0.6, 1.0), band=0.3, z=1)
    s.part("end", end, S.FERRO_VELADO, material="metal", normal=(-0.8, 0.4, 1.0), band=0.3, z=0)
    veins = Mask(np.zeros((32, 32), bool))
    for v in VEINS:
        veins = veins | c.path(v, 0.45)
    veins = veins & (top | front | end)
    s.part("veins", veins, S.CRISTAL, material="crystal", core=0.4, pulse=S.pulse(t), z=3, glow=True)
    return s


# ---------------------------------------------------------------- modelo 3D (O5b-5)
# Em pé (+Y) ao comprido; a face larga de cima do lingote é +Z (fica para cima quando o jogo o deita).
VEINS3D = [((-1.5, -2.5), (0.5, -0.5), (1.0, 1.5)), ((-0.5, 0.5), (1.0, 2.5))]


def _vein_mask(c):
    if c["face"] != "south":
        return np.zeros(np.shape(c["X"]), bool)
    X, Y = c["X"], c["Y"]
    m = np.zeros(np.shape(X), bool)
    for line in VEINS3D:
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            t = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
            m |= (X - (x0 + t * (x1 - x0))) ** 2 + (Y - (y0 + t * (y1 - y0))) ** 2 < 0.12
    return m


def model3d(t=0.0):
    """Trapézio do lingote: base larga e o topo um passo mais estreito; veios ciano no topo, com brilho."""
    m = Model("veiled_iron_ingot", texture=64, k=2, color="free")
    m.bone("root")
    lift = 0.10 + 0.08 * S.pulse(t)

    def veins(c, f, lab):
        mask = _vein_mask(c)
        lab = lab.copy()
        lab[mask] = shade(np.full_like(lab[mask], 0) + np.array([0.80, -0.09, -0.03]), lift)
        return lab

    iron = surface("metal", S.FERRO_VELADO, span=(-3.5, 3.5), band=0.3)
    m.box("root", "base", (-2, -3.5, -1), (2, 3.5, 0), iron)
    m.box("root", "top", (-1.5, -3, 0), (1.5, 3, 0.5), surface("metal", S.FERRO_VELADO, span=(-3, 3), band=0.3,
                                                              post=veins, glow=_vein_mask), tags=("glow",))
    return dict(model=m, hold="held", grip=(0, 0, 0), display=None)
