"""Queimando (V3). Ícone de efeito 36x36: uma chama de três línguas inclinada pelo vento, núcleo quase branco, e duas
fagulhas soltas. Par do Molhado: silhueta em pontas onde a gota é redonda, para se separarem a 9 px em cima do mob."""
from forge.pixel.core import Sprite, Canvas

META = dict(name="Queimando", name_en="Burning", kind="effect", out="mob_effect/burning.png",
            focus=(17, 25), silhouette="chama", desc="Ícone do efeito Queimando (36x36; o jogo desenha em 18x18 de GUI).")

FORA = [(92, 20, 14), (156, 38, 18), (212, 72, 24), (240, 112, 34), (252, 156, 60)]
MEIO = [(224, 104, 26), (246, 150, 40), (254, 196, 74), (255, 226, 120)]
NUCLEO = [(255, 214, 104), (255, 238, 164), (255, 252, 226)]


def _shape(c, kind="chama"):
    body = c.poly([(8.0, 30.5), (4.5, 24.5), (5.5, 17.5), (8.0, 12.5), (10.8, 17.6), (12.4, 11.0), (19.6, 2.5),
                   (20.0, 9.5), (23.6, 15.0), (26.4, 10.5), (30.4, 18.0), (31.0, 24.5), (27.5, 30.5), (22.0, 33.4), (13.5, 33.4)])
    mid = c.poly([(12.0, 31.4), (9.4, 26.5), (10.6, 22.0), (13.4, 23.4), (17.8, 12.5), (19.6, 18.2), (23.4, 21.8),
                  (25.6, 20.0), (26.8, 25.5), (24.0, 30.4), (18.5, 32.2)])
    core = c.poly([(15.0, 31.0), (13.6, 27.2), (17.4, 20.6), (20.4, 25.0), (22.4, 27.6), (20.6, 31.0)])
    sparks = c.ellipse((28.6, 6.0), (1.5, 1.9)) | c.ellipse((6.5, 7.6), (1.2, 1.5))
    return body, mid, core, sparks


def silhouettes():
    c = Canvas(36)
    b, _, _, s = _shape(c)
    return {"chama": b | s}


def build():
    s = Sprite("effect_burning", size=36, color="free", focus=META["focus"], max_colors=18)
    c = s.c
    s.silhouette = silhouettes()["chama"]
    body, mid, core, sparks = _shape(c)
    # o fogo é a própria luz: cada camada é clara por dentro e escurece na borda, sem lado de sombra
    for i, (name, shape, ramp) in enumerate((("body", body, FORA), ("mid", mid, MEIO), ("core", core, NUCLEO))):
        p = s.part(name, shape, ramp, profile="flat", z=i, cast=False, **({} if i == 0 else {"outer": None}))
        inner = shape - shape.edge()
        p.mark(shape.edge(), -1)
        p.mark(inner - inner.edge(), 0.6)
    s.part("sparks", sparks, MEIO, profile="round", depth=1.0, z=3, cast=False)
    return s
