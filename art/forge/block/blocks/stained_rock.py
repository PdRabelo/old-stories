"""Rocha manchada (rocha indicadora, lote B): pedra comum com manchas de ferrugem e ocre. O worldgen
espalha em volta dos pontos de coleta: avisa que há minério por perto, como na prospecção de verdade.
Bloco cheio comum, sem comportamento (FORJA_ITENS_V3 6.1).

Ainda no motor de blocos de hoje (paleta da casa); a cor livre dos blocos é o passo 7."""
from forge.block.core import Tile

META = dict(name="Rocha manchada", name_en="Stained rock", kind="cube_all", sound="stone",
            desc="Pedra com manchas de ferrugem: sinal de minério por perto.")


def build():
    t = Tile("stained_rock")
    c = t.c
    labels, _ = c.cells(count=6, seed=21)
    t.patches(labels, "hijk", level=0.6, bevel=0.5, tone=0.3, grain=0.0, seed=7, inner=0.4)
    # manchas: escorrem de cima para baixo (mais altas que largas), ferrugem com borda ocre
    stains = (((4.0, 4.0), (2.2, 3.2)), ((11.5, 9.5), (1.8, 2.8)), ((14.5, 1.5), (1.4, 2.2)), ((6.5, 13.0), (1.6, 2.0)))
    for (cx, cy), (rx, ry) in stains:
        t.blob(c.ellipse((cx, cy), (rx + 0.8, ry + 0.8)), "abcd", level=0.6, profile="flat", depth=0.6, relief=0.3)
        t.blob(c.ellipse((cx, cy + 0.4), (rx, ry)), "lmno", level=0.25, profile="round", depth=0.8, relief=0.5)
    t.speckle(0.03, -1, seed=13)
    return {"all": t}
