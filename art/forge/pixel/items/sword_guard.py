"""Guarda de espada (lote da ferraria). Investimento: de ofício. Barra curta de ferro escuro com o furo da espiga no
meio e as pontas viradas de leve para a lâmina. Vai na bancada (OFICIOS_FERRARIA 8.6); no piloto, comprada do
ferreiro NPC."""
from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Guarda de espada", name_en="Sword Guard", kind="item", out="item/sword_guard.png",
            focus=(16, 16), silhouette="curva", compare=["iron_nugget", "chain"],
            desc="Ferro escuro, para a mão não correr para o fio.")


def _shape(c, kind="curva"):
    bar = c.capsule((7.0, 19.0), (25.0, 19.0), 1.8)
    if kind == "curva":
        tips = c.path([(7.0, 19.0), (4.6, 17.0), (4.0, 13.6)], 1.4) | c.path([(25.0, 19.0), (27.4, 17.0), (28.0, 13.6)], 1.4)
    else:
        tips = c.empty()
    boss = c.ellipse((16, 19), (3.6, 3.0))
    return bar, tips, boss


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("curva", "reta")}


def build():
    s = Sprite("sword_guard", size=32, color="free", focus=META["focus"])
    c = s.c
    bar, tips, boss = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.part("bar", bar | tips, S.GUARDA, material="metal", band=0.5, axis=(1.0, 0.0), z=0)
    b = s.part("boss", boss, S.GUARDA, material="metal", z=1, profile="round", depth=1.4, sep="dark")
    b.mark(c.rect(15, 18, 17, 20), (14, 14, 20))       # o furo da espiga
    return s
