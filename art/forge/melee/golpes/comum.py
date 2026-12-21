"""Ajudas de autoria comuns às famílias (espaço do tronco, A: x + = direita, y + = cima, z − = frente).

guia(mao, eixo, atraso)   a lâmina perpendicular ao braço, apontando para onde o giro leva (a ponta vai na frente)
eixo(de, para)            o eixo de um giro que leva a mão de ``de`` para ``para`` (para usar no guia)
junto(mao_d, lamina_d)    a direção do braço esquerdo que leva a mão esquerda ao cabo, logo abaixo da direita
                          (armas de duas mãos); o braço não dobra, então a mão chega até onde der na reta
no_tronco(v, tronco, quadril)  uma direção do mundo no espaço do tronco (a lança na linha do alvo)
espelho_v / espelho_r     a mesma pose do outro lado (vetor e giro), para a mão esquerda das adagas duplas
"""
import math

import numpy as np

from .. import golpe as G

BRACO = 9.0          # do ombro ao punho da arma (pixels do modelo)


def _u(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def guia(mao, eixo=(0, 1, 0), atraso=0.0):
    """A lâmina que vai na frente do braço num giro em volta de ``eixo`` (regra da mão direita: (0, 1, 0) = da direita
    para a esquerda): perpendicular ao braço, apontando para onde ele vai. ``atraso`` (0..1) abre a lâmina para fora,
    na direção do braço (a ponta vem atrás, como um chicote)."""
    m = _u(mao)
    v = np.cross(np.asarray(eixo, float), m)
    v /= np.linalg.norm(v)
    a = atraso * math.pi / 2
    b = v * math.cos(a) + m * math.sin(a)
    return tuple(np.round(b / np.linalg.norm(b), 4))


def eixo(de, para):
    """O eixo do giro que leva a direção ``de`` até ``para`` (regra da mão direita)."""
    return tuple(np.round(_u(np.cross(_u(de), _u(para))), 4))


def eixo_por(frente, vai):
    """O eixo de um giro que passa por ``frente`` indo para ``vai``: (0, 0, −1) e (−1, 0, 0) = horizontal da direita
    para a esquerda = (0, 1, 0). Use este para arcos largos (o ``eixo(de, para)`` entorta quando os pontos estão a
    mais de ~120°)."""
    return tuple(float(x) for x in np.round(_u(np.cross(_u(frente), _u(vai))), 4))


def arco(ax, ang, baixo=0.35):
    """A direção da mão num giro em volta de ``ax``: ``ang`` graus a partir da frente (0 = na frente do corpo; − =
    antes, no preparo; + = depois, no fim), num cone ``baixo`` abaixo do plano do giro (as mãos abaixo do ombro)."""
    n = _u(ax)
    f = np.array([0.0, 0.0, -1.0]) - n * (-n[2])
    if np.linalg.norm(f) < 1e-6:
        f = np.array([0.0, -1.0, 0.0]) - n * (-n[1])
    f = _u(f)
    v = np.cross(n, f)
    c = -baixo * (1 if n[1] >= 0 else -1)
    s = math.sqrt(max(0.0, 1 - c * c))
    a = math.radians(ang)
    return tuple(float(x) for x in np.round(c * n + s * (math.cos(a) * f + math.sin(a) * v), 4))


def junto(mao_d, lamina_d, recuo=2.5):
    """A direção do braço esquerdo para a mão esquerda pegar o cabo ``recuo`` pixels abaixo da mão direita."""
    p = G.SHOULDER["d"] + BRACO * _u(mao_d) - recuo * _u(lamina_d)
    return tuple(np.round(_u(p - G.SHOULDER["e"]), 4))


def no_tronco(v, tronco=(0, 0, 0), quadril=(0, 0, 0)):
    """Uma direção do mundo (do jogador parado: frente = (0, 0, −1)) no espaço do tronco girado por ``quadril`` e
    ``tronco``: para a arma ficar na linha do alvo enquanto o corpo gira (estocadas)."""
    R = G.rot_a(*quadril) @ G.rot_a(*tronco)
    return tuple(float(x) for x in np.round(R.T @ _u(v), 4))


def espelho_v(v):
    return (-v[0], v[1], v[2])


def espelho_r(r):
    return (r[0], -r[1], -r[2])


class GolpeMundo(G.Golpe):
    """Um golpe cujas lâminas (``lamina_d``/``lamina_e``) são dadas no MUNDO (frente = (0, 0, −1)), não no tronco: cada
    chave converte pelo tronco e quadril dela (ou os últimos antes dela). Para estocadas, que ficam na linha do alvo
    enquanto o corpo gira. Chave com lâmina e sem tronco/quadril usa os da chave anterior."""

    def chave(self, t, ease="easeInOutSine", **canais):
        tr_ = canais.get("tronco") or self._ultimo("tronco", t)
        qd = canais.get("quadril") or self._ultimo("quadril", t)
        for k in ("lamina_d", "lamina_e"):
            if k in canais:
                canais[k] = no_tronco(canais[k], tr_, qd)
        return super().chave(t, ease, **canais)

    def _ultimo(self, canal, t):
        ks = [k for k in self.chaves if canal in k.canais and k.t <= t]
        return max(ks, key=lambda k: k.t).canais[canal] if ks else (0, 0, 0)
