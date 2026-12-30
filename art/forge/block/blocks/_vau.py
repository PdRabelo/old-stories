"""O que as peças do Vau têm em comum: as cores, o cordão de casca de salgueiro e a etiqueta dos achados.

A noite do Vau tem DUAS luzes, e só duas: a verde-água das plantas da água e do salgueiro (AQUA) e a âmbar das
nepentes (AMBER), que marcam caminho. Uma peça usa uma ou outra, nunca as duas.
"""
import numpy as np

from forge.core import Paint
from forge.elements import surface

# do escuro ao claro
LEAF = [(18, 44, 36), (30, 70, 50), (50, 102, 64), (84, 140, 82), (134, 182, 108)]          # folha molhada, verde frio
LEAF_YOUNG = [(44, 82, 48), (72, 122, 62), (112, 160, 82), (158, 196, 112), (204, 226, 156)]
STEM = [(38, 50, 30), (62, 78, 42), (92, 110, 58), (130, 146, 82)]
AQUA = [(24, 96, 92), (46, 150, 136), (92, 204, 178), (160, 238, 208), (222, 255, 238)]     # a luz das plantas da água
AMBER = [(140, 62, 20), (206, 112, 34), (242, 166, 62), (255, 212, 122), (255, 244, 204)]   # a luz da nepente
MAROON = [(48, 16, 26), (84, 28, 38), (126, 46, 50), (166, 78, 66), (204, 126, 98)]         # boca e veias da nepente
CORD = [(62, 46, 30), (96, 74, 46), (134, 108, 68), (172, 146, 98), (206, 184, 136)]        # corda de casca de salgueiro
PAPER = [(140, 118, 84), (178, 156, 116), (206, 188, 148), (226, 212, 178)]                 # etiqueta
RUST = [(48, 30, 26), (84, 52, 38), (122, 78, 52), (150, 108, 78), (176, 144, 114)]         # ferro que ficou no rio
WET_WOOD = [(44, 38, 32), (70, 60, 50), (98, 86, 72), (128, 114, 96), (156, 144, 124)]      # madeira lavada


def cord_paint(axis="y", ramp=CORD, pitch=3.0, across=1.0):
    """Corda torcida: riscos claros e escuros em diagonal que dão a volta na peça. pitch: px de uma torção. Se 16 for
    múltiplo de pitch (2, 4, 8, 16), ela emenda de bloco em bloco."""
    ai = "xyz".index(axis)
    R = np.array(ramp, float)

    def fn(c):
        P = np.stack([c["wx"], c["wy"], c["wz"]], -1).astype(float)
        n = np.abs(np.asarray(c["n"], float))
        side = [i for i in range(3) if i != ai and n[i] < 0.9]
        w = P[..., side[0]] * across if side else 0.0
        t = ((P[..., ai] + w) / pitch) % 1.0
        i = np.where(t < 0.25, 1, np.where(t < 0.55, 3, np.where(t < 0.8, 2, 0)))
        if n[ai] > 0.9:                                   # a ponta cortada
            i = np.full(np.shape(t), 2)
        return Paint(rgb=R[np.clip(i, 0, len(R) - 1)])
    fn._face = True
    return fn


def cord(m, name, x, z, y0, y1, w=1.0, **kw):
    """Cordão em pé, de y0 a y1."""
    return m.box("root", name, (x - w / 2, y0, z - w / 2), (x + w / 2, y1, z + w / 2), cord_paint("y", **kw))


def tag(m, name, x, y, z, w=2.5, h=3.5):
    """Etiqueta de papel pendurada (canto de cima no centro em (x, y, z)), larga em X, com dois riscos de tinta. É o
    que diz que o achado tem guardiã."""
    ink = np.array((62, 50, 44), float)
    base = surface("plain", PAPER)

    def paint(c):
        p = base(c)
        if abs(c["n"][2]) < 0.9:
            return p
        rgb = np.array(p.rgb, float)
        dy = y - np.asarray(c["wy"], float)
        dx = np.abs(np.asarray(c["wx"], float) - x)
        rgb[((np.abs(dy - h * 0.45) < 0.26) & (dx < w * 0.36)) | ((np.abs(dy - h * 0.75) < 0.26) & (dx < w * 0.22))] = ink
        return p._replace(rgb=rgb)
    paint._face = True
    return m.box("root", name, (x - w / 2, y - h, z - 0.25), (x + w / 2, y, z + 0.25), paint)
