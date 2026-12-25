"""Explosão Arcana (V3, repintura de 2026-12-22). O selo rúnico no chão, visto de cima e de viés, se parte em cinco arcos e as
lascas compridas voam para os cantos; o meio fica vazio: "sai de perto de mim". Tudo aponta para FORA (a Barreira é
um hexágono fechado, a Concentração um círculo com olho). Conteúdo do ícone; a moldura "arcano" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import ALVO, CLARO, RUNA, VIOLETA

META = dict(name="Explosão Arcana", name_en="Arcane Blast", kind="skill", frame="arcano", out="item/skill_arcane_blast.png",
            focus=(15, 11), silhouette="partido", desc="Ícone de skill (Mago, arcano): selo rúnico se partindo para fora, centro vazio.")

O, VIES = (15.5, 16.4), 0.86
#  arcos do selo: (começo, fim, quanto andou para fora), em graus; vãos desiguais, senão vira engrenagem
ARCOS = ((-124, -64, 0.9), (-46, 22, 0.5), (40, 100, 0.8), (118, 160, 0.3), (178, 220, 0.7))
#  lascas soltas: (ângulo, de onde, até onde, meia largura). As compridas vão para os cantos
LASCAS = ((-53, 9.4, 17.4, 2.2), (31, 9.2, 15.2, 1.8), (109, 9.6, 13.4, 1.6), (142, 10.2, 16.8, 2.0), (-160, 9.4, 13.4, 1.5), (-130, 10.0, 17.2, 2.0))


def _p(g, r):
    return O[0] + r * np.cos(np.radians(g)), O[1] + r * np.sin(np.radians(g)) * VIES


def _shape(c):
    selo, lascas = [], []
    for a, b, sai in ARCOS:
        m = np.radians((a + b) / 2)
        x, y = c.X - O[0] - sai * np.cos(m), (c.Y - O[1]) / VIES - sai * np.sin(m)
        r, g = np.hypot(x, y), (np.degrees(np.arctan2(y, x)) - (a + b) / 2 + 180) % 360 - 180
        selo.append(Mask((r >= 5.4) & (r <= 8.0) & (np.abs(g + (r - 7) * 5) <= (b - a) / 2)))     # corte enviesado: quebrado
    for g, r0, r1, w in LASCAS:
        k = np.degrees(w / (r0 + 1.4))
        lascas.append(c.poly([_p(g, r0), _p(g - k, r0 + 1.4), _p(g, r1), _p(g + k, r0 + 1.4)]))
    return selo, lascas


def silhouettes():
    selo, lascas = _shape(Canvas(32))
    m = selo[0]
    for k in selo + lascas:
        m = m | k
    return {"partido": m}


def build():
    s = Sprite("skill_arcane_blast", size=32, color="free", focus=META["focus"], max_colors=24)
    c = s.c
    s.silhouette = silhouettes()["partido"]
    selo, lascas = _shape(c)
    for i, k in enumerate(lascas):
        p = s.part(f"lasca{i}", k, RUNA, profile="flat", z=1, cast=False, bias=-0.1)
        p.mark(k & ~k.shift(1, 0), 1.5)                                            # face clara de um lado: lasca, não raio de sol
    d = np.hypot(c.X - O[0], (c.Y - O[1]) / VIES)
    g = np.degrees(np.arctan2((c.Y - O[1]) / VIES, c.X - O[0]))
    for i, k in enumerate(selo):
        p = s.part(f"selo{i}", k, ALVO, profile="flat", z=2, cast=False, bias=0.2)
        p.mark(k & Mask(d > 7.3), VIOLETA[2])         # a beirada de fora, no lilás das lascas
        p.mark(k & Mask(d < 6.9), CLARO)                                          # a luz vem de dentro: é ela que empurra
    return s
