"""Pão de viagem (V3, lote A). Investimento: simples. Filão de massa dura assada duas vezes: casca
tostada no topo, três cortes com borda clara, um pouco de farinha. 2D por decisão (consumível)."""
from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Pão de viagem", name_en="Travel Bread", kind="item", out="item/travel_bread.png",
            focus=(15, 14), silhouette="filao", compare=["bread", "baked_potato"],
            desc="Massa dura assada duas vezes. Aguenta semanas na mochila.")

CUTS = [((8.6, 18.6), (11.4, 14.6)), ((13.4, 16.6), (16.2, 12.6)), ((18.2, 14.6), (21.0, 10.6))]


def _shape(c, kind="filao"):
    if kind == "filao":
        loaf = c.capsule((8.0, 18.6), (24.0, 12.4), 6.8)
        flat = Mask(c.Y <= 24.0 - 0.3 * (c.X - 8.0))          # base achatada (o pão assou apoiado)
        return loaf & flat
    if kind == "bola":
        return c.ellipse((16, 17), (11.5, 9.5))
    return c.capsule((6.0, 17.0), (26.0, 17.0), 5.4)


def silhouettes():
    c = Canvas(32)
    return {k: _shape(c, k) for k in ("filao", "bola", "reto")}


def build():
    s = Sprite("travel_bread", size=32, color="free", focus=META["focus"])
    c = s.c
    loaf = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("casca", ["a", "b", "c", "d", "e"], chroma=1.1, light=-0.03, warm=0.4)
    p = s.part("loaf", loaf, "casca", material="crust", toast=0.5, pores=0.05, flour=0.15,
               profile="round", depth=1.6, axis=(0.92, -0.4))
    for a, b in CUTS:                          # cortes: miolo claro dentro, borda de baixo escura
        cut = c.capsule(a, b, 0.75)
        p.mark(cut, (236, 210, 150))
        p.mark(cut.shift(1, 1) - cut, -3)
        p.mark(cut.shift(-1, -1) - cut, 1)
    return s
