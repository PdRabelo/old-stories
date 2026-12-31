"""No ar (V3). Ícone de efeito 36x36: um corpo largado, sem chão, e a seta de vento que o empurra de baixo."""
from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import AR, CORPO, fita, suspenso

META = dict(name="No Ar", name_en="Airborne", kind="effect", out="mob_effect/airborne.png",
            focus=(17, 22), silhouette="seta", desc="Ícone do efeito No ar (36x36; o jogo desenha em 18x18 de GUI).")

def _shape(c):
    corpo = suspenso(c, (17.6, 10.6), 1.1)
    seta = c.poly([(17.5, 18.0), (27.0, 26.6), (21.0, 26.0), (20.4, 29.0), (22.0, 33.4), (17.5, 31.2), (13.0, 33.4), (14.6, 29.0), (14.0, 26.0), (8.0, 26.6)])
    fios = [fita(c, [(9.0, 33.2), (5.4, 30.8), (5.0, 26.6), (3.4, 23.4)], [0.4, 1.1, 1.0, 0.3]),
            fita(c, [(26.6, 33.2), (30.0, 30.4), (30.0, 26.0), (32.0, 22.6)], [0.4, 1.1, 1.0, 0.3])]
    return corpo, seta, fios


def silhouettes():
    corpo, seta, fios = _shape(Canvas(36))
    return {"seta": corpo | seta | fios[0] | fios[1]}


def build():
    s = Sprite("effect_airborne", size=36, color="free", focus=META["focus"], max_colors=18)
    c = s.c
    s.silhouette = silhouettes()["seta"]
    corpo, seta, fios = _shape(c)
    p = s.part("seta", seta, AR[1:], profile="flat", z=1, cast=False)
    p.mark(seta.edge(), -1)
    p.mark(Mask(c.Y < 28) & (seta - seta.edge()), 1)
    for i, f in enumerate(fios):
        s.part(f"fio{i}", f, AR, profile="flat", z=0, cast=False, bias=0.0)
    s.part("corpo", corpo, CORPO[1:] + [(190, 198, 210)], profile="round", depth=1.0, z=3, sep="ink", bias=0.15)
    return s
