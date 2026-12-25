"""Barreira Arcana (V3, repintura de 2026-12-22). Casca hexagonal de vidro claro, vazada, com a runa de guarda no meio; o canto do alto
à direita quebrou e os cacos saem voando. Branco e violeta pálido, sem azul. Um Mago dentro dela foi tentado e a 10 texels leu cadeado,
depois caveira. Conteúdo do ícone; a moldura "arcano" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import ALVO, CLARO, FUNDO, RUNA, VIOLETA

META = dict(name="Barreira Arcana", name_en="Arcane Barrier", kind="skill", frame="arcano", out="item/skill_arcane_barrier.png",
            focus=(20, 10), silhouette="casca", desc="Ícone de skill (Mago, arcano): casca facetada de vidro, rachada num canto.")

FORA = [(15.5, 3.6), (25.8, 9.4), (25.8, 21.4), (15.5, 27.4), (5.2, 21.4), (5.2, 9.4)]
VAO = [(15.5, 7.6), (22.0, 11.6), (22.0, 19.6), (15.5, 23.8), (9.0, 19.6), (9.0, 11.6)]


def _shape(c):
    casca = c.poly(FORA)
    furo = c.poly([(19.0, 2.0), (30.0, 3.0), (30.0, 13.0), (26.4, 13.6), (23.0, 14.6), (21.4, 11.6), (18.0, 9.8), (19.0, 6.6)])
    cacos = [c.poly([(21.6, 4.0), (25.0, 3.8), (23.8, 7.0)]), c.poly([(25.2, 8.2), (27.6, 8.4), (26.2, 11.0)])]
    return casca - furo, cacos, furo


def silhouettes():
    m, cacos, _ = _shape(Canvas(32))
    for k in cacos:
        m = m | k
    return {"casca": m}


def build():
    s = Sprite("skill_arcane_barrier", size=32, color="free", focus=META["focus"], max_colors=24)
    c = s.c
    s.silhouette = silhouettes()["casca"]
    casca, cacos, furo = _shape(c)
    miolo = c.poly(VAO)
    p = s.part("casca", casca, VIOLETA[1:], profile="flat", z=1, cast=False)
    linhas = c.empty()
    for i in range(6):
        a, b = FORA[i], FORA[(i + 1) % 6]
        n = np.array([(a[0] + b[0]) / 2 - 15.5, (a[1] + b[1]) / 2 - 16])
        n /= np.linalg.norm(n)
        p.mark(c.poly([a, b, (15.5, 16)]) - miolo, float(-1.7 * (n @ np.array([0.707, 0.707]))))
        linhas = linhas | c.capsule(a, VAO[i], 0.45)                         # quina entre duas facetas
    p.mark(miolo, FUNDO[1])
    p.mark(miolo & Mask((c.X + c.Y > 21) & (c.X + c.Y < 25)), FUNDO[2])      # reflexo do vidro
    p.mark(linhas & casca, CLARO)
    p.mark(miolo.edge() & casca, VIOLETA[0])
    # a quebra: a beirada do furo acende e as trincas correm dela pela casca
    p.mark(casca & furo.grow(), CLARO)
    p.mark((c.path([(23.4, 14.0), (24.4, 17.0), (23.0, 19.4)], 0.4) | c.path([(19.0, 8.4), (15.6, 6.8), (12.4, 7.4)], 0.4)) & casca, VIOLETA[0])
    # a runa de guarda: losango vazado (com um ponto no meio lia olho), o mesmo traço do Projétil
    q = np.abs(c.X - 15.5) + np.abs(c.Y - 15.9)
    s.part("runa", Mask((q > 3.4) & (q <= 5.2)), RUNA, profile="flat", z=4, cast=False, bias=0.1, outer=None)
    for i, k in enumerate(cacos):
        s.part(f"caco{i}", k, ALVO, profile="flat", z=3, cast=False, bias=0.2)
    return s
