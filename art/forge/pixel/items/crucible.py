"""Cadinho (lote da ferraria). Investimento: de ofício. Pote cônico de barro refratário, boca larga com bico de verter
e borda queimada até o preto. Visto de frente e um pouco de cima, para a boca escura aparecer. Vai no braseiro com o
minério e despeja na lingoteira (OFICIOS_FERRARIA 8.1). Não pode ler como vaso de flor: boca larga, sem planta, bico."""
from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Cadinho", name_en="Crucible", kind="item", out="item/crucible.png", stack=16,
            focus=(7, 10), silhouette="cone", compare=["flower_pot", "cauldron"],
            desc="Barro que aguenta o fogo. O minério derrete aqui dentro.")


def _shape(c, kind="cone"):
    if kind == "cone":
        body = c.poly([(5.0, 10.0), (27.0, 10.0), (22.0, 27.0), (10.0, 27.0)]) | c.ellipse((16, 27), (6.0, 1.6))
    elif kind == "bojudo":
        body = c.ellipse((16, 18), (10.5, 9.0)) | c.rect(7, 9, 25, 13)
    else:   # copo
        body = c.poly([(7.0, 10.0), (25.0, 10.0), (24.0, 27.0), (8.0, 27.0)])
    rim = c.ellipse((16, 10), (11.5, 3.2))
    spout = c.poly([(3.0, 7.6), (7.6, 8.4), (7.6, 11.4), (5.0, 10.6)])
    mouth = c.ellipse((16, 10), (9.0, 2.0))
    return body, rim, spout, mouth


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)[:3]) for k in ("cone", "bojudo", "copo")}


def build():
    s = Sprite("crucible", size=32, color="free", focus=META["focus"])
    c = s.c
    body, rim, spout, mouth = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.part("body", body - rim, S.BARRO, material="stone", axis=(0, 1), z=0, profile="round", depth=2.0)
    r = s.part("rim", (rim | spout) - mouth, S.BARRO[:4], material="crust", z=1, sep="dark")
    r.mark(spout, -1)
    s.part("mouth", mouth, [(14, 10, 10), (34, 24, 22), (60, 44, 38)], material="plain", z=2,
           normal=(0.3, 0.6, 1.0))
    body_p = s.parts[0]
    body_p.mark(c.rect(5, 10, 27, 14) - rim, -2)            # fuligem logo abaixo da borda
    return s
