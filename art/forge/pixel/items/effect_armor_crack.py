"""Armadura rachada (V3). Ícone de efeito 36x36, desenhado solto em cima do mob (sem moldura nem fundo): a couraça inteira, com gola e cavas,
partida por uma fenda larga que atravessa o peito. O Rachado (`effect_cracked`) é uma placa quadrada partida em duas; aqui a silhueta é de peito
de armadura, para ler a 10 blocos."""
from forge.pixel.core import Sprite, Canvas

META = dict(name="Armadura Rachada", name_en="Cracked Armor", kind="effect", out="mob_effect/armor_crack.png",
            focus=(18, 17), silhouette="couraca", desc="Ícone do efeito Armadura rachada (36x36; solto em cima do mob e em 18x18 na GUI).")

ACO = [(38, 42, 54), (72, 80, 96), (116, 126, 142), (168, 178, 190), (226, 232, 236)]
FENDA = (26, 20, 26)


def _shape(c):
    #  ombreiras altas, gola funda, cavas dos braços e a cintura que fecha
    corpo = c.poly([(4, 6.0), (11.4, 2.8), (13.6, 7.4), (18, 9.2), (22.4, 7.4), (24.6, 2.8), (32, 6.0), (32.6, 13.4), (28.4, 16.4), (28.8, 24.0),
                    (26.0, 31.0), (18, 33.4), (10.0, 31.0), (7.2, 24.0), (7.6, 16.4), (3.4, 13.4)])
    raio = [(24.6, 6.6), (19.6, 13.2), (22.4, 16.8), (15.4, 22.0), (18.0, 25.4), (12.4, 33.0)]
    fenda = c.path(raio, 1.5) & corpo
    ramos = (c.path([(19.8, 13.4), (13.6, 13.0), (10.8, 15.6)], 0.6) | c.path([(21.8, 17.2), (26.0, 20.2)], 0.6)
             | c.path([(17.6, 25.2), (22.4, 27.6), (23.2, 30.4)], 0.6)) & corpo
    return corpo, fenda, ramos


def silhouettes():
    corpo, fenda, _ = _shape(Canvas(36))
    return {"couraca": corpo - fenda, "inteira": corpo}


def build():
    s = Sprite("effect_armor_crack", size=36, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()["couraca"]
    corpo, fenda, ramos = _shape(c)
    p = s.part("couraca", corpo - fenda, ACO, profile="bevel", depth=1.8, material="metal", band=0.42, z=1, bias=0.1)
    p.mark(c.path([(18, 9.6), (18, 30.0)], 0.5) - fenda, -0.8)                               # a quilha do peito
    p.mark((c.path([(9.0, 24.4), (18, 27.4), (27.0, 24.4)], 0.5)) - fenda, -1.2)             # a barra da cintura
    p.mark(ramos - fenda, FENDA)
    return s
