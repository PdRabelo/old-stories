"""Curvas dos efeitos V2: o mesmo formato e a mesma conta de `FxCurve` e `FxColorCurve` (Java).

No Python, uma curva é o próprio valor do JSON:
    0.25                                    constante
    [[0, 0], [0.2, 1], [1, 0]]              pontos (t, valor), linear
    smooth([[0, 0], [1, 1]])                -> {"points": [...], "ease": "smooth"}
Cor: "#rrggbb" ou pontos com "#rrggbb", interpolados em OKLab (branco para azul passa por azul-claro).
"""
from __future__ import annotations

import re

import numpy as np

from ...color import oklab_to_srgb, srgb_to_oklab

HEX = re.compile(r"^#?[0-9a-fA-F]{6}$")


def smooth(points):
    """Curva com interpolação suave (smoothstep entre pontos)."""
    return {"points": [list(p) for p in points], "ease": "smooth"}


def _split(curve):
    if isinstance(curve, dict):
        return curve.get("points") or [], curve.get("ease", "linear") == "smooth"
    return curve, False


def problems(curve, color=False):
    """Erros de formato de uma curva (o Java recusa ou limita em silêncio). Lista vazia = ok."""
    if curve is None:
        return []
    if not color and isinstance(curve, (int, float)):
        return []
    if color and isinstance(curve, str):
        return [] if HEX.match(curve) else [f"cor inválida '{curve}'"]
    pts, _ = _split(curve)
    if isinstance(curve, dict) and curve.get("ease", "linear") not in ("linear", "smooth"):
        return [f"ease desconhecido '{curve.get('ease')}'"]
    if not isinstance(pts, (list, tuple)) or not pts:
        return ["curva sem pontos"]
    out, last = [], -1.0
    for i, p in enumerate(pts):
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            out.append(f"ponto {i} não é [t, valor]")
            continue
        t, v = p
        if not isinstance(t, (int, float)) or not 0 <= t <= 1:
            out.append(f"ponto {i}: t={t} fora de 0..1")
        elif t < last:
            out.append(f"ponto {i}: tempo voltando ({t} < {last})")
        else:
            last = t
        if color and not (isinstance(v, str) and HEX.match(v)):
            out.append(f"ponto {i}: cor inválida '{v}'")
        if not color and not isinstance(v, (int, float)):
            out.append(f"ponto {i}: valor não numérico '{v}'")
    return out


def _segment(ts, time, smooth_):
    """(i, f): o valor está entre o ponto i-1 e i, na fração f. i=0 -> antes; i=len -> depois."""
    if len(ts) == 1 or time <= ts[0]:
        return 0, 0.0
    if time >= ts[-1]:
        return len(ts), 0.0
    i = 1
    while ts[i] < time:
        i += 1
    span = ts[i] - ts[i - 1]
    f = 1.0 if span <= 0 else (time - ts[i - 1]) / span
    if smooth_:
        f = f * f * (3 - 2 * f)
    return i, f


class Curve:
    def __init__(self, curve, default=0.0):
        if curve is None:
            curve = default
        if isinstance(curve, (int, float)):
            self.t, self.v, self.smooth = [0.0], [float(curve)], False
        else:
            pts, self.smooth = _split(curve)
            self.t = [min(1.0, max(0.0, float(p[0]))) for p in pts]
            self.v = [float(p[1]) for p in pts]

    def at(self, time):
        i, f = _segment(self.t, time, self.smooth)
        if i == 0:
            return self.v[0]
        if i == len(self.t):
            return self.v[-1]
        return self.v[i - 1] + (self.v[i] - self.v[i - 1]) * f

    def max(self):
        return max(self.v)


def hex_rgb(text):
    s = text.lstrip("#")
    v = int(s, 16)
    return np.array([(v >> 16) & 255, (v >> 8) & 255, v & 255], float)


class ColorCurve:
    """Saída em RGB 0..1."""

    def __init__(self, curve, default="#ffffff"):
        if curve is None:
            curve = default
        if isinstance(curve, str):
            self.t, self.lab, self.smooth = [0.0], [srgb_to_oklab(hex_rgb(curve))], False
        else:
            pts, self.smooth = _split(curve)
            self.t = [min(1.0, max(0.0, float(p[0]))) for p in pts]
            self.lab = [srgb_to_oklab(hex_rgb(p[1])) for p in pts]

    def at(self, time):
        i, f = _segment(self.t, time, self.smooth)
        if i == 0:
            c = self.lab[0]
        elif i == len(self.t):
            c = self.lab[-1]
        else:
            c = self.lab[i - 1] + (self.lab[i] - self.lab[i - 1]) * f
        return oklab_to_srgb(c) / 255.0

    def lut(self, n=128):
        """Tabela de n cores em t = 0..1 (a prévia consulta isto, em vez de converter por partícula)."""
        return np.array([self.at(i / (n - 1)) for i in range(n)])
