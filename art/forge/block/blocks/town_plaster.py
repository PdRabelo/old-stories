"""Reboco da vila: cal clara sobre taipa, a parede das casas de enxaimel e o fundo "reboco" dos cartões das
peças (FORJA_ITENS_V3 5.7.3). Liso de longe; de perto, manchas baixas de cal mais grossa e um ou outro
grão escuro de areia da massa.

Calibrado contra a repetição 16 (aviso > 0,08): mancha grande (período 8) e fissura desenhavam a grade numa
superfície tão lisa; ficou só a mancha pequena, com 3 variantes (0,077).
"""
from forge.block.core import Tile
from forge.block.parts import PLASTER

META = dict(name="Reboco da vila", name_en="Town plaster", kind="cube_all", sound="stone", variants=3,
            desc="Cal clara sobre taipa. A parede das casas de enxaimel.")


def build(variant=0):
    t = Tile("town_plaster", color="free", material="plaster", hue_shift=(-6, 8))
    c = t.c
    t.fill(PLASTER, level=0.60)
    t.vary(c.clusters(period=4, seed=61 + variant, levels=3, min_size=3), 0.20)
    t.speckle(0.02, -0.9, seed=81 + variant)
    return {"all": t}
