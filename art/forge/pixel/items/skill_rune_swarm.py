"""Enxame Rúnico (V3). Quatro setas de runa, cada uma vinda de um lado, em curva, fechando no mesmo canto. A da frente é a maior e a mais
clara. Conteúdo; a moldura "arcano" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._mago import ALVO, FUNDO, RUNA, VIOLETA

META = dict(name="Enxame Rúnico", name_en="Rune Swarm", kind="skill", frame="arcano", out="item/skill_rune_swarm.png", focus=(20, 13),
            silhouette="enxame", desc="Ícone de skill (Mago, arcano): setas de runa em curva, convergindo.")

#  (cauda, meio da curva, ponta da seta, comprimento, meia largura)
SETAS = (((4, 13), (7, 6), (17, 7), 10, 2.7), ((4, 22), (8, 14.5), (19.5, 14.5), 13, 3.6), ((7, 28), (12, 26), (18.5, 22.5), 10, 2.7))


def _curva(a, m, b, n=14):
    t = np.linspace(0, 1, n)[:, None]
    a, m, b = (np.asarray(p, float) for p in (a, m, b))
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * m + t ** 2 * b


def _shape(c):
    fios, setas = [], []
    for a, m, b, L, w in SETAS:
        q = _curva(a, m, b)
        f = c.empty()
        for i in range(len(q) - 1):
            f = f | c.capsule(tuple(q[i]), tuple(q[i + 1]), 0.45 + 0.5 * i / len(q))
        d = (q[-1] - q[-3]) / np.linalg.norm(q[-1] - q[-3])
        s, tip, back = np.array([-d[1], d[0]]), q[-1] + d * L * 0.62, q[-1] - d * L * 0.38
        cima = c.poly([tuple(tip), tuple(q[-1] - s * w), tuple(back)])
        baixo = c.poly([tuple(tip), tuple(q[-1] + s * w), tuple(back)])
        fios.append(f)
        setas.append((cima, baixo - cima))
    return fios, setas


def silhouettes():
    fios, setas = _shape(Canvas(32))
    m = fios[0]
    for k in fios + [x for s in setas for x in s]:
        m = m | k
    return {"enxame": m}


def build():
    s = Sprite("skill_rune_swarm", size=32, color="free", focus=META["focus"], max_colors=24)
    s.silhouette = silhouettes()["enxame"]
    fios, setas = _shape(s.c)
    for i, f in enumerate(fios):
        s.part(f"fio{i}", f, VIOLETA[:4], profile="flat", z=i, cast=False, bias=-0.1, outer=None)
    for i, (cima, baixo) in enumerate(setas):
        s.part(f"face{i}", cima, ALVO, profile="flat", z=4 + i, cast=False, bias=0.45)
        s.part(f"sombra{i}", baixo, RUNA, profile="flat", z=4 + i, cast=False, bias=-0.15)
    return s
