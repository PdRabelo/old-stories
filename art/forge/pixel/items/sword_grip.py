"""Cabo de espada (lote da ferraria). Investimento: de ofício. Freixo enrolado em couro, pomo redondo de ferro e o furo
da espiga na outra ponta. Vai na bancada com a lâmina e a guarda (OFICIOS_FERRARIA 8.6); no piloto, comprado do
ferreiro NPC."""
from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Cabo de espada", name_en="Sword Grip", kind="item", out="item/sword_grip.png",
            focus=(9, 23), silhouette="cabo", compare=["stick", "leather"],
            desc="Freixo e couro, com pomo de ferro. Falta a lâmina.")

GRIP = ((9.6, 22.4), (21.0, 11.0))
POMMEL = (7.4, 24.6)
MOUTH = (21.4, 10.6)


def _shape(c, kind="cabo"):
    r = 1.7 if kind == "cabo" else 2.1
    grip = c.capsule(*GRIP, r)
    pommel = c.ellipse(POMMEL, 2.7)
    return grip, pommel


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("cabo", "grosso")}


def build():
    s = Sprite("sword_grip", size=32, color="free", focus=META["focus"])
    c = s.c
    grip, pommel = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("couro", **S.COURO)
    g = s.part("grip", grip, "couro", material="leather", period=2.2, slant=0.0, axis=(0.707, -0.707), z=0)
    g.mark(c.ellipse(MOUTH, 0.8), (20, 16, 14))        # o furo da espiga
    s.part("pommel", pommel, S.GUARDA, material="metal", z=1, profile="round", depth=1.5, sep="dark",
           shine=((236, 236, 240), 1, (6, 23)))
    return s
