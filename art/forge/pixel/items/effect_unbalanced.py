"""Desequilibrado. Ícone de efeito 36x36: um corpo que tomba para trás, um pé fora do chão, e os dois riscos âmbar do balanço."""
from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import CORPO, fita

META = dict(name="Desequilibrado", name_en="Off Balance", kind="effect", out="mob_effect/unbalanced.png",
            focus=(17, 18), silhouette="corpo", desc="Ícone do efeito Desequilibrado (36x36; o jogo desenha em 18x18 de GUI).")

AMBAR = [(92, 48, 18), (150, 84, 26), (206, 132, 40), (240, 180, 72), (255, 224, 150)]
CHAO = [(60, 52, 48), (92, 80, 70), (124, 108, 92)]


def _shape(c):
    cabeca = c.ellipse((10.6, 8.6), 3.7)
    tronco = c.poly([(9.8, 12.8), (15.2, 11.4), (21.4, 19.6), (17.4, 23.0)])
    perna_a = c.path([(19.0, 21.0), (20.2, 26.0), (18.6, 31.0)], 1.7)              # a que ainda pisa
    perna_b = c.path([(19.8, 20.6), (25.4, 22.4), (29.6, 18.8)], 1.6)              # a que saiu do chão
    braco_a = c.path([(13.4, 14.0), (18.6, 10.8), (22.6, 6.4)], 1.4)               # os braços procurando o ar
    braco_b = c.path([(12.6, 15.0), (8.0, 18.8), (4.2, 18.0)], 1.4)
    riscos = [fita(c, [(26.4, 4.6), (31.0, 8.6), (32.2, 13.6)], [0.5, 1.5, 0.4]),
              fita(c, [(3.2, 24.0), (6.0, 28.6), (11.0, 30.8)], [0.4, 1.5, 0.5])]
    chao = c.poly([(13.4, 32.2), (25.0, 32.2), (23.6, 34.4), (15.2, 34.4)])
    return cabeca | tronco | perna_a | perna_b | braco_a | braco_b, cabeca, riscos, chao


def silhouettes():
    corpo, _, riscos, chao = _shape(Canvas(36))
    return {"corpo": corpo | riscos[0] | riscos[1] | chao}


def build():
    s = Sprite("effect_unbalanced", size=36, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()["corpo"]
    corpo, cabeca, riscos, chao = _shape(c)
    s.part("chao", chao, CHAO, profile="flat", z=0, cast=False)
    for i, r in enumerate(riscos):
        p = s.part(f"risco{i}", r, AMBAR[1:], profile="flat", z=1, cast=False)
        p.mark(r - r.edge(), 1)
    s.part("corpo", corpo, CORPO[1:] + [(190, 198, 210)], profile="round", depth=1.0, z=3, sep="ink", bias=0.15)
    s.part("cabeca", cabeca, CORPO[1:] + [(190, 198, 210)], profile="round", depth=1.2, z=4, sep="ink", bias=0.25)
    return s
