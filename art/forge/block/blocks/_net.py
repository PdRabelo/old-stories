"""A rede de pesca do Vau: corda de casca de salgueiro, boias de cortiça e pesos de barro. O que a Rede de Pesca
(pendurada) e a Rede Amontoada têm em comum.

A malha nunca é grade: os losangos esticam para baixo onde o peso puxa e o fio ondula. Tudo é periódico em 16 px na
horizontal, para a rede emendar de bloco em bloco.
"""
import numpy as np

from forge.block.blocks import _vau as V
from forge.core import Paint, hash01

CORK = [(98, 70, 46), (134, 98, 62), (168, 128, 82), (194, 156, 104), (214, 182, 130)]
CLAY = [(86, 50, 40), (116, 68, 50), (146, 90, 62), (172, 116, 82), (192, 142, 106)]
# o fio: a corda do Vau, mais fria embaixo (ainda molhada). Tons juntos: de longe a rede é uma cor
TWINE = [(46, 37, 28), (66, 54, 39), (88, 74, 51), (114, 97, 66), (146, 127, 88)]
PITCH = 16 / 3                 # px entre dois fios irmãos: três malhas por bloco


def _stretch(v):
    """Avanço do fio na diagonal: em cima a malha é quase quadrada; para baixo o losango fica comprido."""
    return 1.25 * v - 0.015 * v ** 2


def mesh(u, v, wobble=1.0):
    """-> (fio_a, fio_b, nó): máscaras dos dois sentidos do fio no ponto (u na horizontal, v = px abaixo da corda)."""
    u = np.asarray(u, float)
    v = np.asarray(v, float)
    w = 2 * np.pi / 16
    du = wobble * (0.40 * np.sin(w * u * 2 + v * 0.40) + 0.25 * np.sin(v * 0.65 + w * u))
    # o peso puxa o meio de cada bloco para baixo: os fios fazem curva em vez de correr retos
    v = np.maximum(v - 1.5 * np.sin(np.pi * np.mod(u, 16) / 16) * np.clip(v / 12, 0, 1), 0)
    s = _stretch(v)
    slope = 1.25 - 0.030 * v
    half = 0.37 * np.sqrt(1 + slope ** 2)          # o fio tem a mesma grossura em qualquer inclinação
    a = np.mod(u + du + s, PITCH)
    b = np.mod(u + du - s, PITCH)
    da, db = np.minimum(a, PITCH - a), np.minimum(b, PITCH - b)
    return da < half, db < half, (da < half + 0.22) & (db < half + 0.22)


def net_rgb(u, v, wet=None, ramp=TWINE):
    """-> (rgb, alpha) da malha solta em (u, v). wet: v a partir do qual a corda está escura de água."""
    R = np.array(ramp, float)
    fa, fb, knot = mesh(u, v)
    lv = np.where(fa, 3, 2)                          # um sentido passa por cima do outro
    lv = np.where(knot, 4, lv)                       # o nó pega a luz
    if wet is not None:
        lv = lv - (np.asarray(v) > wet)
    return R[np.clip(lv, 0, len(R) - 1)], fa | fb | knot


def rope_rgb(t, across, ramp=TWINE):
    """Corda torcida pintada: t ao longo, across de través (px)."""
    R = np.array(ramp, float)
    f = np.mod((t + across * 1.3) / 2.5, 1.0)
    return R[np.where(f < 0.25, 1, np.where(f < 0.6, 3, 2))]


def ball(m, name, ramp, x, y, z, w, h, d=None, band=None, **kw):
    """Boia ou peso: um bloquinho com o topo claro, o pé escuro e, se pedir, uma volta de cordão."""
    R = np.array(ramp, float)
    d = d or w

    def fn(c):
        Y = np.asarray(c["wy"], float)
        up = c["n"][1]
        lv = np.full(Y.shape, 3 if up > 0.5 else (1 if up < -0.5 else 2))
        if abs(up) < 0.5:
            fy = np.asarray(c["fy"], float)
            lv = lv + np.where(fy > 0.72, 1, 0) - np.where(fy < 0.3, 1, 0)
        rgb = R[np.clip(lv, 0, len(R) - 1)]
        if band is not None:
            rgb = np.where((np.abs(np.asarray(c["fy"], float) - band) < 0.14)[..., None], np.array(V.CORD[1], float), rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return m.box("root", name, (x - w / 2, y - h / 2, z - d / 2), (x + w / 2, y + h / 2, z + d / 2), fn, **kw)


def noise(u, v, seed):
    return np.vectorize(lambda a, b: hash01(int(a), int(b), 1, seed=seed), otypes=[float])(
        np.floor(np.asarray(u) * 2 + 200), np.floor(np.asarray(v) * 2 + 200))
