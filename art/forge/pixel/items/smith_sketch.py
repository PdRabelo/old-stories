"""Esboço de ferreiro (lote da ferraria). Investimento: simples. Pergaminho enrolado pela metade: em cima o rolo, a
folha aberta embaixo com uma lâmina desenhada a tinta e uma tira de couro. Ler ensina a receita (OFICIOS_FERRARIA 12).
Uma só arte para todos os esboços; qual receita é fica no item (componente, O8)."""
from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Esboço de Ferreiro", name_en="Smith's Sketch", kind="item", out="item/smith_sketch.png", stack=16,
            focus=(16, 17), silhouette="meio", compare=["paper", "map"], **{"class": "smith_sketch"},
            desc="Uma receita de forja. Lido, ensina; depois de lido, some.")

PAPEL = [(96, 78, 56), (150, 128, 96), (198, 178, 142), (228, 214, 182), (244, 236, 214)]
TINTA = (52, 38, 30)


def _shape(c, kind="meio"):
    if kind == "meio":
        sheet = c.poly([(8.0, 7.0), (25.0, 7.0), (26.0, 26.0), (7.0, 27.0)])
        roll = c.capsule((5.0, 6.5), (27.0, 6.5), 2.6)
        curl = c.capsule((7.0, 27.0), (26.0, 26.0), 1.2)
    else:   # fechado: só o rolo, inclinado
        sheet = c.empty()
        roll = c.capsule((5.0, 24.0), (26.0, 8.0), 4.0)
        curl = c.empty()
    strap = c.rect(14, 3, 17, 10)
    return sheet, roll, curl, strap


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("meio", "fechado")}


def build():
    s = Sprite("smith_sketch", size=32, color="free", focus=META["focus"])
    c = s.c
    sheet, roll, curl, strap = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("couro", **S.COURO)
    p = s.part("sheet", sheet, PAPEL, material="cloth", z=0, profile="flat", normal=(-0.2, -0.3, 1.0))
    # o desenho: uma lâmina em folha com guarda e duas cotas
    p.mark(S.leaf_blade(c, (12.0, 23.0), 13.0, 1.6, 3.0, belly=0.2).edge(), TINTA)
    p.mark(c.capsule((9.6, 22.0), (13.6, 25.6), 0.35), TINTA)
    p.mark(c.capsule((18.0, 22.0), (23.0, 22.0), 0.3), (110, 86, 66))
    p.mark(c.capsule((19.0, 24.0), (23.0, 24.0), 0.3), (110, 86, 66))
    s.part("curl", curl, PAPEL[1:], material="cloth", z=1, profile="round", depth=1.2)
    s.part("roll", roll, PAPEL, material="cloth", z=2, profile="round", depth=1.6, axis=(1, 0), sep="dark")
    s.part("strap", strap, "couro", material="leather", z=3)
    return s
