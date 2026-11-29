"""Sucata de metal (O5 da ferraria, ficha art/forge/fichas/item_metal_scrap.md). Investimento: de ofício, o mais
simples do lote. Um punhado de aparas torcidas e lascas de ferro, o que sobra quando a peça racha
(OFICIOS_FERRARIA 7 e 8.4); volta ao cadinho como minério. Retalho genérico de propósito: serve a qualquer peça
forjada no futuro. A apara torcida diz "metal dobrado" (pedra não dobra); o corte claro é o ponto focal."""
import numpy as np

from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Sucata de metal", name_en="Metal scrap", kind="item", out="item/metal_scrap.png",
            focus=(14, 21), silhouette="pilha", compare=["iron_nugget", "raw_iron"],
            desc="Aparas de uma peça que rachou. De volta ao cadinho, ainda dão metal.")

# cada retalho: ("apara", pontos, raio) = tira torcida; ("lasca", polígono, aresta do corte) = chapa cortada
SHAPES = {
    "montinho": [
        ("lasca", [(8.6, 27.4), (12.0, 21.0), (19.0, 19.0), (20.6, 27.8)], ((12.0, 21.0), (19.0, 19.0))),
        ("lasca", [(16.4, 28.2), (18.6, 20.8), (27.4, 22.2), (26.8, 28.0)], ((18.6, 20.8), (27.4, 22.2))),
        ("apara", [(10.4, 21.0), (9.4, 15.6), (12.6, 11.2), (17.6, 10.4), (20.4, 13.0)], 1.5),
        ("apara", [(3.8, 28.0), (6.4, 24.4), (10.0, 24.6)], 1.25),
        ("lasca", [(20.4, 17.6), (25.0, 13.8), (27.2, 17.4), (24.6, 19.6)], ((20.4, 17.6), (25.0, 13.8))),
    ],
    "pilha": [
        ("lasca", [(5.6, 28.0), (8.0, 23.4), (9.4, 24.2), (10.6, 19.6), (13.2, 21.4), (14.6, 20.2), (17.4, 21.6),
                   (16.0, 25.0), (14.8, 28.4)], ((10.6, 19.6), (17.4, 21.6))),
        ("lasca", [(13.2, 28.4), (14.6, 23.4), (16.0, 17.8), (18.6, 18.8), (20.0, 16.6), (22.2, 17.8),
                   (24.4, 16.6), (25.6, 21.6), (27.4, 27.6)], ((16.0, 17.8), (24.4, 16.6))),
        ("apara", [(8.6, 19.4), (10.6, 15.0), (14.4, 12.8), (17.4, 14.4), (16.2, 16.8)], 1.3),
        ("apara", [(20.4, 16.0), (22.8, 11.8), (25.8, 9.0), (28.0, 10.0), (27.6, 12.6)], 1.2),
        ("lasca", [(3.8, 24.0), (5.4, 20.6), (7.0, 21.8), (8.6, 21.2), (7.6, 24.2)], ((5.4, 20.6), (8.6, 21.2))),
    ],
}


def _pieces(c, kind):
    out = []
    for p in SHAPES[kind]:
        if p[0] == "apara":
            out.append(("apara", c.path(p[1], p[2]), p))
        else:
            out.append(("lasca", c.poly(p[1]), p))
    return out


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*[m for _, m, _ in _pieces(c, k)]) for k in SHAPES}


def build():
    s = Sprite("metal_scrap", size=32, color="free", focus=META["focus"])
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    for i, (kind, mask, spec) in enumerate(_pieces(c, META["silhouette"])):
        p = s.part(f"{kind}{i}", mask, S.FERRO_FORJA[:5], material="metal_worn", axis=(0.707, -0.707), z=i,
                   sep="dark", profile="round" if kind == "apara" else "flat",
                   depth=1.2 if kind == "apara" else 0.8)
        if kind == "lasca":                          # o corte: a aresta de cima, metal vivo
            a, b = spec[2]
            p.mark(c.capsule(a, b, 0.8) & mask, 2)
        spots = Mask(np.zeros((32, 32), bool))       # carepa do fogo
        for x, y in spec[1][1:-1:2] if kind == "apara" else spec[1][2:3]:
            spots = spots | c.ellipse((x, y), 1.0)
        p.mark(spots & mask, S.CAREPA)
    return s
