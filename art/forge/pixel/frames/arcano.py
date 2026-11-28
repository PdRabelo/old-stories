"""Moldura "arcano": aro de prata fria, losangos de Cristal do Véu nos quatro cantos e uma placa índigo
funda, com um anel de runa quase apagado (arcano: ciano do Véu, anéis e losangos; referência aberta, não
regra). A placa é côncava: a luz bate embaixo à direita, como num fundo rebaixado."""
import numpy as np

from forge.pixel.core import Sprite, Mask
from forge.pixel.frames import side_facets

META = dict(name="Arcano", desc="Prata fria, losangos do Véu nos cantos, placa índigo funda.",
            window=(4, 4, 27, 27))

PRATA = [(28, 32, 50), (54, 62, 88), (98, 108, 140), (156, 166, 196), (220, 226, 240)]
CRISTAL = [(22, 62, 78), (38, 112, 126), (70, 172, 176), (140, 228, 214), (226, 254, 248)]
INDIGO = [(10, 11, 24), (18, 20, 40), (28, 32, 60), (40, 46, 82)]
CORNERS = ((3, 3), (28, 3), (3, 28), (28, 28))


def _diamond(c, p, r):
    return Mask((np.abs(c.X - p[0]) + np.abs(c.Y - p[1])) <= r + 1e-6)


def build():
    back = Sprite("frame_arcano_back", size=32, color="free", outline=False, light=(1.0, 1.0, 1.3),
                  max_colors=8)
    c = back.c
    plate = c.rect(2, 2, 29, 29)
    p = back.part("plate", plate, INDIGO, profile="round", depth=1.2, cast=False)
    d = np.hypot(c.X - 15.5, c.Y - 15.5)
    p.mark(Mask((d >= 10.2) & (d <= 11.0)), 0.6)            # anel de runa, quase apagado

    ring = Sprite("frame_arcano_ring", size=32, color="free", max_colors=16)
    c = ring.c
    band = c.rect(1, 1, 30, 30) - c.rect(3, 3, 28, 28)
    b = ring.part("band", band, PRATA, facets=side_facets(c), cast=False)
    b.mark(band & (c.rect(2, 2, 29, 29) - c.rect(3, 3, 28, 28)), -1)      # fio interno: o aro vira trilho
    for i, q in enumerate(CORNERS):
        ring.part(f"gem{i}", _diamond(c, q, 1.5), CRISTAL, material="crystal", z=2,
                  profile="round", depth=1.4, cast=False)
    # tachas pequenas no meio de cada lado: o aro não fica liso de ponta a ponta
    studs = c.at((15, 1), (16, 1), (15, 30), (16, 30), (1, 15), (1, 16), (30, 15), (30, 16))
    ring.part("studs", studs, CRISTAL, profile="flat", z=1, cast=False, bias=0.2)
    return dict(back=back, ring=ring)
