"""O comum das coisas pequenas da beira do rio (`driftwood`, `thin_pole`, `mooring_post`): a madeira que a água lavou
e o galho feito de trechos curtos.

Rumo no plano, em graus: 0 = +X (leste), 90 = -Z (norte), 180 = oeste, 270 = sul. Um elemento do jogo só gira até 45
graus, então o rumo escolhe o eixo da caixa (X ou Z) e o resto vira giro em Y. Giro para cima (inclinação) só em rumo
reto (múltiplo de 90), porque a caixa gira num eixo só.
"""
import math

import numpy as np

from forge.core import Paint, hash01 as _hash01

hash01 = np.vectorize(_hash01, otypes=[float], excluded={"seed"})

# do escuro ao claro
PRATA = np.array([(58, 54, 50), (84, 78, 72), (111, 105, 96), (139, 133, 123), (163, 158, 147), (185, 180, 168)], float)
CAIS = np.array([(42, 35, 30), (62, 52, 43), (84, 72, 59), (105, 92, 76), (126, 113, 94), (148, 135, 113)], float)
LODO = np.array([(40, 52, 38), (54, 71, 46), (71, 90, 54), (92, 110, 62)], float)
MIOLO = np.array([(104, 78, 52), (142, 112, 74), (176, 146, 102), (202, 176, 130)], float)     # madeira recém-cortada

CORDA = np.array([(78, 62, 40), (122, 99, 64), (160, 136, 90), (190, 168, 118)], float)


def corda(axis):
    """Volta de corda: dois cordões torcidos, claro em cima e sombra embaixo de cada um (sem virar xadrez)."""
    def fn(c):
        P = [np.asarray(c[a], float) for a in ("wx", "wy", "wz")]
        n = np.abs(np.asarray(c["n"], float))
        ai = "xyz".index(axis)
        outro = 1 if ai != 1 else (0 if n[0] < 0.5 else 2)
        t = ((P[ai] + 0.9 * P[outro]) / 2.5) % 1.0
        i = np.where(t < 0.22, 0, np.where(t < 0.6, 2, np.where(t < 0.8, 3, 1)))
        if n[ai] > 0.9:
            i = np.full(t.shape, 1)
        return Paint(rgb=CORDA[i])
    fn._face = True
    return fn


FACE_AXIS = {"up": "y", "down": "y", "north": "z", "south": "z", "east": "x", "west": "x"}
EPS = 1.0 / 64


def madeira(axis, ramp=PRATA, tom=3.0, seed=0, molhado=1.0, mundo=False, ponta=1.6):
    """Madeira lavada: veio em colunas ao comprido (poucas saem do tom), rachas compridas, ponta mais escura.
    axis = eixo comprido da caixa. mundo=True amostra pela posição no mundo (emenda entre caixas e entre blocos).
    molhado = altura, em px do mundo, abaixo da qual a madeira escurece."""
    def fn(c):
        P = {a: np.asarray(c[("w" + a.lower()) if mundo else a], float) for a in "XYZ"}
        face = c["face"]
        fa = FACE_AXIS[face]
        wy = np.asarray(c["wy"], float)
        if fa == axis:                                        # ponta: anel escuro por fora, miolo no meio
            lo, hi = c["cube"].frm, c["cube"].to
            d = np.zeros(wy.shape)
            for i, a in enumerate("xyz"):
                if a != axis and hi[i] > lo[i]:
                    q = np.asarray(c[a.upper()], float)
                    d = np.maximum(d, np.abs((q - lo[i]) / (hi[i] - lo[i]) - 0.5) * 2)
            i = np.full(wy.shape, tom - ponta) + np.where(d < 0.4, -0.8, np.where(d > 0.75, 0.0, 0.7))
        else:
            cruz = [a for a in "xyz" if a not in (axis, fa)][0].upper()
            col = np.floor(P[cruz] * 2 + 1e-6)
            comp = P[axis.upper()]
            fid = "udnsew".index(face[0])
            h = hash01(col, fid, seed)
            i = tom + np.where(h < 0.18, -0.7, np.where(h > 0.84, 0.6, 0.0))
            trecho = np.floor((comp + 11 * h) / 5.0)
            i = i - np.where(hash01(col + 13 * fid, trecho, seed + 3) > 0.9, 1.2, 0.0)     # racha
            i = i + {"up": 0.8, "down": -1.6}.get(face, 0.0)
        rgb = ramp[np.clip(np.round(i), 0, len(ramp) - 1).astype(int)]
        if molhado:
            escuro = rgb * np.array((0.66, 0.68, 0.68))
            rgb = np.where((wy < molhado)[..., None], escuro, rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


class Galho:
    """Corre de um ponto em trechos curtos que mudam de rumo e afinam. `p` é o eixo do galho: x, y do PÉ, z."""

    def __init__(self, m, nome, p, ramp=PRATA, tom=3.0, molhado=1.0, seed=0):
        self.m, self.nome, self.p = m, nome, np.array(p, float)
        self.ramp, self.tom, self.molhado, self.seed, self.n = ramp, tom, molhado, seed, 0

    def _id(self):
        self.n += 1
        return self.seed * 11 + self.n

    def trecho(self, rumo, comp, w, h=None, sobe=0.0, tom=None, sobra=0.5):
        """Um trecho. sobe = inclinação em graus (+ para cima), só com rumo múltiplo de 90. sobra: quanto a caixa entra
        no trecho anterior, para a quina da curva não abrir."""
        h = w if h is None else h
        i = self._id()
        k = int(round(rumo / 90.0)) % 4
        giro = (rumo - 90 * round(rumo / 90.0))
        x, y, z = self.p
        eixo = "x" if k in (0, 2) else "z"
        sinal = 1 if k in (0, 3) else -1
        a0, a1 = sorted((-sobra * sinal, comp * sinal))
        if eixo == "x":
            frm, to = (x + a0, y, z - w / 2), (x + a1, y + h, z + w / 2)
        else:
            frm, to = (x - w / 2, y, z + a0), (x + w / 2, y + h, z + a1)
        pivot, rot = (x, y + h / 2, z), (0.0, 0.0, 0.0)
        if sobe:
            assert abs(giro) < 1e-6, f"{self.nome}: trecho inclinado só em rumo reto"
            rot = {0: (0, 0, sobe), 2: (0, 0, -sobe), 1: (sobe, 0, 0), 3: (-sobe, 0, 0)}[k]
        elif giro:
            rot = (0.0, giro, 0.0)
        pintura = madeira(eixo, self.ramp, self.tom if tom is None else tom, i, self.molhado)
        nome = f"{self.nome}{self.n}"
        if w >= 3 and not sobe:                               # grosso: lombo e barriga mais estreitos, a quina some
            lado = 2 if eixo == "x" else 0

            def caixa(sufixo, recuo, a, b, inf):
                f, t = list(frm), list(to)
                f[lado] += recuo
                t[lado] -= recuo
                f[1], t[1] = a, b
                self.m.box("root", nome + sufixo, tuple(f), tuple(t), pintura, pivot=pivot, rot=rot, inflate=inf)

            caixa("", 0.0, y + 0.5, y + h - 1.0, EPS * (i % 5))
            caixa("c", 0.5, y + h - 1.0, y + h - 0.5, EPS * (i % 5 + 0.25))
            caixa("d", 1.0, y + h - 0.5, y + h, EPS * (i % 5 + 0.5))
            caixa("b", 0.5, y, y + 0.5, EPS * (i % 5 + 0.75))
        else:
            self.m.box("root", nome, frm, to, pintura, pivot=pivot, rot=rot, inflate=EPS * (i % 5))
        r, s = math.radians(rumo), math.radians(sobe)
        self.p = self.p + comp * np.array([math.cos(r) * math.cos(s), math.sin(s), -math.sin(r) * math.cos(s)])
        return self

    def ramo(self, nome):
        """Um filho que sai daqui."""
        return Galho(self.m, self.nome + nome, self.p.copy(), self.ramp, self.tom, self.molhado, self.seed + len(nome) + self.n)
