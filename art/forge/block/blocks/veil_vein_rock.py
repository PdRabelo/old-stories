"""Rocha com veio do Véu (decorativa): pedra das cavernas cortada por fendas finas com o azul do Véu no
fundo. Não se colhe. O worldgen espalha pela área dos pontos de cristal (mais densa onde a área é rica, e às
vezes onde não há nada: pista falsa). Quando uma drusa nasce perto, o veio mais próximo ACENDE (estado
lit=true: fenda mais clara, luz fraca, uma faísca de vez em quando) e apaga quando ela é colhida
(FORJA_ITENS_V3 6.10)."""
from forge.block.core import Tile

META = dict(name="Rocha com veio do Véu", name_en="Veil-veined rock", kind="vein", sound="stone",
            light_lit=4, sparkle="minecraft:glow",
            desc="Pedra com fendas azuis. Sinal de cristal do Véu na região; às vezes acesa.")

# a fenda: um caminho que atravessa a borda (periódico) e um galho curto
CRACK = ((-1.0, 4.5), (3.5, 6.0), (6.5, 5.0), (9.5, 8.0), (12.5, 8.5), (17.0, 10.5))
BRANCH = ((6.5, 5.0), (7.5, 2.0), (9.0, 0.5))


def _tile(name, lit):
    t = Tile(name)
    c = t.c
    labels, _ = c.cells(count=4, seed=4)
    t.patches(labels, "hijk", level=0.55, bevel=0.5, tone=0.18, grain=0.0, seed=9, inner=0.3)
    t.speckle(0.03, -1, seed=17)
    rim = c.path(CRACK, 1.0) | c.path(BRANCH, 0.7)
    core = c.path(CRACK, 0.5) | c.path(BRANCH, 0.35)
    t.blob(rim, "hij", level=0.15, profile="flat", depth=0.5, relief=0.2)          # borda funda e escura
    t.blob(core, "tuvw", level=0.85 if lit else 0.35, profile="round", depth=1.2, relief=0.6,
           shine=("w", 1) if lit else None)
    return t


def build():
    return {"all": _tile("veil_vein_rock", False), "lit": _tile("veil_vein_rock_lit", True)}
