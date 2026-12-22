"""Bola de Fogo (V3). Skill de fogo do Mago: a **esfera de fogo de lado**, voando para baixo à direita com a cauda de chamas
para trás. A esfera é toda de fogo: miolo quase branco, faixas que giram em volta dela e beirada laranja; nada escuro nem
rachado (rocha incandescente é do Meteoro, skill futura do Elementalista). De frente e sem cauda, lia como fogo genérico."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Bola de Fogo", name_en="Fireball", kind="skill", frame="fogo", out="item/skill_fireball.png",
            focus=(19, 19), silhouette="cauda",
            desc="Ícone de skill (Mago, fogo): esfera de fogo de lado, com cauda de chamas.")

FORA = [(92, 20, 14), (146, 34, 16), (190, 56, 20), (222, 84, 26), (240, 112, 34)]
MEIO = [(200, 70, 22), (232, 104, 30), (246, 140, 42), (252, 172, 60)]
BORDA = [(150, 34, 14), (196, 52, 16), (222, 74, 20)]
CORPO = [(236, 104, 26), (248, 134, 36), (254, 160, 50)]
FAIXA = [(252, 176, 62), (255, 200, 84), (255, 218, 110)]
NUCLEO = [(255, 226, 132), (255, 240, 176), (255, 253, 228)]
FAGULHA = [(224, 104, 26), (246, 150, 40), (254, 196, 74), (255, 226, 120)]
BALL, R = (19.4, 19.4), 6.3


def _shape(c, kind="cauda"):
    ball = Mask(np.hypot(c.X - BALL[0], c.Y - BALL[1]) <= R)
    if kind == "cauda":
        #  um halo fino de chama na frente e três línguas desiguais para trás
        out = c.poly([(26.9, 20.6), (25.2, 24.6), (20.8, 26.9), (15.6, 26.2), (11.6, 23.6), (5.2, 22.4), (9.4, 19.6), (8.0, 15.4),
                      (4.6, 4.8), (11.8, 9.6), (15.6, 10.8), (18.4, 5.6), (19.8, 11.4), (24.6, 13.4), (27.0, 17.4)])
        mid = c.poly([(20.0, 25.0), (14.2, 23.4), (10.8, 20.6), (10.6, 15.8), (7.6, 8.6), (12.8, 12.2), (17.2, 12.8), (18.6, 10.0),
                      (20.2, 13.4)])
    else:                       # "reta": uma cauda só
        out = c.poly([(26.6, 22.0), (19.4, 27.0), (12.0, 22.8), (4.6, 4.6), (22.6, 11.8), (27.0, 17.0)])
        mid = c.poly([(19.4, 25.0), (13.4, 21.4), (8.0, 8.2), (21.6, 13.4)])
    sparks = c.ellipse((23.8, 7.6), (0.9, 1.1)) | c.ellipse((7.6, 25.6), (0.8, 0.9))
    return ball, out, mid, sparks


def silhouettes():
    c = Canvas(32)
    res = {}
    for k in ("cauda", "reta"):
        ball, out, _, sparks = _shape(c, k)
        res[k] = ball | out | sparks
    return res


def build():
    s = Sprite("skill_fireball", size=32, color="free", focus=META["focus"], max_colors=24)
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    ball, out, mid, sparks = _shape(c, META["silhouette"])
    for i, (name, shape, ramp) in enumerate((("out", out, FORA), ("mid", mid, MEIO))):
        p = s.part(name, shape, ramp, profile="flat", z=i, cast=False, **({} if i == 0 else {"outer": None}))
        inner = shape - shape.edge()
        p.mark(shape.edge(), -1)
        p.mark(inner - inner.edge(), 0.6)
    #  a esfera: camadas chatas de fora para dentro. A borda vermelha a solta da cauda; as faixas curvas acompanham o volume
    #  (sem elas, disco liso); o miolo fica um pouco à frente, no sentido do voo
    x, y = BALL
    dx, dy = c.X - x, c.Y - y
    r = np.hypot(dx, dy)
    along, across = (dx + dy) * 0.707, (dx - dy) * 0.707
    bulge = across / np.sqrt(np.clip(1.15 - (along / R) ** 2, 0.08, None))      # meridianos da esfera
    swirl = np.sin(bulge * 1.15 + along * 0.38 + 0.9)
    near = np.hypot(dx - 1.1, dy - 1.1)
    body = Mask(r <= R - 0.95)
    band = body & Mask((swirl > -0.05) & (near < 5.2)) | Mask(near <= 3.1)
    core = Mask(near <= 2.0 + 0.9 * swirl)
    for i, (name, shape, ramp) in enumerate((("ball", ball, BORDA), ("body", body, CORPO), ("band", band & body, FAIXA),
                                             ("core", core & body, NUCLEO))):
        p = s.part(name, shape, ramp, profile="flat", z=3 + i * 0.1, cast=False, outer=None)
        inner = shape - shape.edge()
        if i:
            p.mark(inner, 0.6)
    s.part("sparks", sparks, FAGULHA, profile="round", depth=1.0, z=5, cast=False)
    return s
