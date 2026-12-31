"""Comum aos cajados (fichas art/forge/fichas/item_gnarled_staff.md e item_scorched_staff.md). Começa com "_": não é
item, o build e o install pulam.

    limb(m, nome, p0, ang, L, hw, hz, tinta)   galho ou aro: uma caixa que sai de p0 no ângulo `ang` (0 = +Y, 90 = +X) e
                                               devolve onde termina. Ângulos de 22,5 em 22,5 fazem curva sem degrau
    crystal_paint(...)                         o cristal do Véu em facetas chapadas: face de luz, face de sombra, quina
                                               clara e um cristal menor por dentro, que é o que pulsa
    Trace                                      ícone: uma curva grossa no plano (a, b), com luz de um lado

Eixos: +X do modelo é o lado da luz e, no ícone, é b < 0 (em cima, à esquerda)."""
import math

import numpy as np

from forge.core import Paint
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import cols

# do Véu profundo ao Lume: o mesmo cristal das drusas e do fragmento
VEIL = cols("0f2f40", "1a5262", "2b7f88", "4bb3b2", "8ce4d6", "e6fff8")
POSE = {"thirdperson_righthand": dict(rotation=[0, -90, -60], scale=0.85),
        "firstperson_righthand": dict(rotation=[0, -30, 12], scale=0.42)}


def limb(m, name, p0, ang, L, hw, hz, paint_of, over=0.0, inflate=0.0, z=0.0, tags=()):
    """paint_of(eixo) -> tinta; eixo é "x" ou "y", o do cubo antes de girar. `over` = quanto passa da ponta (tapa a quina
    de fora da curva)."""
    base = 90 * round(ang / 90.0 - 1e-6)
    rot = ang - base
    if abs(rot) > 45.01:
        raise ValueError(ang)
    x, y = p0
    d = base % 360
    if d == 0:
        bx, by, ax = (x - hw, x + hw), (y, y + L + over), "y"
    elif d == 180:
        bx, by, ax = (x - hw, x + hw), (y - L - over, y), "y"
    elif d == 90:
        bx, by, ax = (x, x + L + over), (y - hw, y + hw), "x"
    else:
        bx, by, ax = (x - L - over, x), (y - hw, y + hw), "x"
    O.box(m, name, bx, by, (z - hz, z + hz), paint_of(ax), pivot=(x, y, z), rot=(0, 0, -rot), inflate=inflate, tags=tags)
    r = math.radians(ang)
    return x + L * math.sin(r), y + L * math.cos(r)


def tone(ramp, v):
    """Tom contínuo na rampa (o pulso é interpolado)."""
    v = np.clip(np.asarray(v, float), 0, len(ramp) - 1)
    i = np.minimum(np.floor(v).astype(int), len(ramp) - 2)
    return ramp[i] + (ramp[i + 1] - ramp[i]) * (v - i)[..., None]


def crystal_paint(cy, half, hw, pulse=0.0, base=2.0, core=True, seed=0):
    """Cristal centrado em (0, cy), meia altura `half` e meia largura `hw`. Coordenadas do cubo antes de girar."""
    def paint(c):
        X, Y, Z, f = c["X"], c["Y"], c["Z"], c["face"]
        across = {"north": X, "south": X, "east": -Z, "west": Z}.get(f, X)
        lit = {"east": 1.0, "north": 0.5, "south": 0.5, "west": -0.6, "up": 1.3, "down": -0.9}[f]
        t = (Y - cy) / half
        v = base + lit + 0.55 * np.round(t * 2) / 2                             # sobe em três ou quatro degraus
        v = np.where(np.abs(across) >= hw - 0.5, v + 0.9, v)                    # a quina
        if core and f in ("north", "south", "east", "west"):
            k = np.abs(across) / (hw * 0.62) + np.abs(t - 0.06) / 0.62           # o cristal de dentro, em losango
            v = np.where(k < 1.0, 3.6 + 1.0 * pulse + 0.7 * (k < 0.45), v)
        rgb = tone(VEIL, v)
        return Paint(rgb=rgb, alpha=np.ones(rgb.shape[:2]))
    paint._face = True
    return paint


class Trace:
    """Uma curva com grossura no ícone, em (a, b) de ponto flutuante: para cada texel dá (t ao longo, desvio com sinal)."""

    def __init__(self, pts, radii):
        self.p = np.array(pts, float)
        self.r = list(radii) if hasattr(radii, "__len__") else [radii] * len(pts)
        seg = np.hypot(*(self.p[1:] - self.p[:-1]).T)
        self.s = np.concatenate([[0], np.cumsum(seg)])

    def at(self, a, b):
        """(dentro, comprimento andado, normal (na, nb) do centro para o texel)."""
        best = None
        q = np.array([a, b], float)
        for i in range(len(self.p) - 1):
            d = self.p[i + 1] - self.p[i]
            t = float(np.clip(np.dot(q - self.p[i], d) / max(np.dot(d, d), 1e-9), 0, 1))
            n = q - (self.p[i] + d * t)
            r = self.r[i] + (self.r[i + 1] - self.r[i]) * t
            k = np.hypot(*n) - r
            if best is None or k < best[0]:
                best = (k, self.s[i] + (self.s[i + 1] - self.s[i]) * t, n, r)
        return best[0] <= 0, best[1], best[2], best[3]


def light(n, r):
    """Luz de cima, à esquerda, em -1, 0 ou 1: no ícone "cima-esquerda" é b < 0."""
    if r < 0.6:
        return 0
    v = -n[1] / max(r, 1e-6)
    return 1 if v > 0.45 else -1 if v < -0.45 else 0
