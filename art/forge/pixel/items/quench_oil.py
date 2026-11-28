"""Óleo de têmpera (lote da ferraria). Investimento: simples. Frasco de vidro baixo e largo (diferente da poção, que é
redonda e de gargalo longo), óleo âmbar escuro até três quartos, rolha amarrada com barbante. Enche o barril de
têmpera no modo óleo (OFICIOS_FERRARIA 8.4)."""
from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Óleo de têmpera", name_en="Quenching Oil", kind="item", out="item/quench_oil.png", stack=16,
            focus=(13, 19), silhouette="largo", compare=["potion", "honey_bottle"],
            desc="Óleo grosso para temperar. A lâmina sai mais tenaz que na água.")

VIDRO = [(34, 42, 52), (66, 80, 90), (124, 140, 146), (196, 210, 212), (242, 248, 248)]
OLEO = [(36, 20, 8), (78, 44, 14), (128, 76, 22), (178, 118, 42), (222, 170, 86)]
LEVEL = 17


def _shape(c, kind="largo"):
    if kind == "largo":
        body = c.ellipse((16, 21), (11.0, 7.5)) | c.rect(6, 19, 26, 27)
        body = body - c.at((6, 27), (26, 27))
    else:   # quadrado
        body = c.rect(7, 13, 25, 28) - c.at((7, 13), (25, 13), (7, 28), (25, 28))
    neck = c.rect(13, 8, 19, 14)
    lip = c.rect(12, 7, 20, 8)
    cork = c.rect(13, 3, 19, 7) - c.at((13, 3), (19, 3))
    return body, neck, lip, cork


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("largo", "quadrado")}


def build():
    s = Sprite("quench_oil", size=32, color="free", focus=META["focus"], max_colors=28)
    c = s.c
    body, neck, lip, cork = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("cortica", ["b", "c", "d", "e"], chroma=0.9)
    s.ramp("barbante", ["b", "c", "d"], chroma=0.7)
    s.part("glass", body | neck, VIDRO, material="glass", z=0, profile="round", depth=2.0)
    inner = body - body.edge()
    oil = inner & Mask(c.Y >= LEVEL)
    s.part("oil", oil, OLEO, material="liquid", z=1, profile="round", depth=1.6)
    s.part("lip", lip, VIDRO[1:], material="glass", z=2)
    s.part("cork", cork, "cortica", material="wood", z=3, sep="dark")
    s.part("string", c.rect(12, 9, 20, 10), "barbante", material="cloth", z=4)
    return s
