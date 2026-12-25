"""Esmagar (V3). Reação No ar + terra: dois punhos de pedra se fecham pelos lados sobre um vulto e o chão racha embaixo.
Ícone da skill `crush`, que a reação conjura (o JSON exige item registrado). Conteúdo do ícone; a moldura "terra" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._mago import PEDRA, SOLO

META = dict(name="Esmagar", name_en="Crush", kind="skill", frame="terra", out="item/skill_crush.png",
            focus=(15, 14), silhouette="punhos", desc="Ícone de reação (Mago, terra): punhos de pedra fechando sobre um vulto.")

VULTO_CLARO = [(52, 58, 76), (92, 100, 120), (140, 150, 168), (188, 196, 208)]

#  o punho clássico (quatro dedos em pé, polegar atravessado) tombado 90 graus: os dedos viram barras deitadas com os nós para o
#  meio e o polegar fica EM PÉ por cima da raiz deles. Polegar deitado leu óculos; dedo contornado um a um, muro de tijolo
PUNHO = """
....oooo..
...oooooo.
..Poooooo.
.PPdddddd.
PPtTTtoooo
PPTTTToooo
PPTTTTdddd
PPTTTToooo
PPTTTToooo
PPTTTTdddd
PPtTTtoooo
.PPttooooo
..PPddddd.
...oooooo.
....oooo..
"""


def _punho(c, espelho=False):
    m = (lambda k: k.flip_x()) if espelho else (lambda k: k)
    linhas = [l.ljust(10, ".") for l in PUNHO.strip("\n").split("\n")]
    le = lambda chs: m(c.stencil("\n".join("".join("#" if h in chs else "." for h in l) for l in linhas), origin=(5, 7)))
    return le("oPdTt"), le("d"), le("T"), le("t"), le("o")


def _shape(c):
    vulto = (c.ellipse((15.5, 7.0), (2.6, 2.6)) | c.rect(14, 9, 17, 11) | c.rect(13, 11, 18, 21) | c.rect(13, 21, 14, 25) | c.rect(17, 21, 18, 25))
    chao = c.poly([(4.6, 24.4), (12.0, 23.4), (15.5, 25.0), (19.0, 23.6), (26.4, 24.6), (25.6, 27.4), (5.4, 27.4)])
    return _punho(c), _punho(c, True), vulto, chao


def silhouettes():
    a, b, v, ch = _shape(Canvas(32))
    return {"punhos": v | ch | a[0] | b[0]}


def build():
    s = Sprite("skill_crush", size=32, color="free", focus=META["focus"], max_colors=60)
    c = s.c
    s.silhouette = silhouettes()["punhos"]
    a, b, vulto, chao = _shape(c)
    s.part("chao", chao, SOLO, material="stone", clusters=0.3, profile="bevel", z=0)
    s.touch((c.path([(15.5, 24.0), (13.0, 26.0), (9.4, 25.6)], 0.4) | c.path([(16.0, 24.6), (19.0, 26.4), (22.4, 25.6)], 0.4)) & chao - vulto, (16, 10, 10))
    s.part("vulto", vulto, VULTO_CLARO, profile="round", depth=0.8, z=1, bias=0.1)
    for lado, (punho, riscos, polegar, sombra, dedos) in enumerate((a, b)):
        p = s.part(f"punho{lado}", punho, PEDRA, profile="round", depth=0.7, z=3 + lado * 0.1, sep="ink", bias=0.0)
        p.mark(riscos, PEDRA[0])
        p.mark(dedos & riscos.shift(0, 1), 1)                     # o alto de cada dedo pega luz
        p.mark(dedos & riscos.shift(0, -1), -1)
        p.mark(polegar, PEDRA[3])
        p.mark(polegar & ~(polegar.shift(1, 0) & polegar.shift(0, 1)), PEDRA[4])
        p.mark(sombra, PEDRA[1])
    return s
