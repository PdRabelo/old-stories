"""Lingote de aço (O8-2 de docs/OFICIOS_FERRARIA.md, tier 2). Investimento: de ofício. O mesmo lingote trapezoidal do
ferro velado, sem veio nenhum: aço azulado de têmpera, mais claro e frio que o ferro de forja, com a quina de cima
polida quase branca e a marca da lingoteira (um talho atravessado) no topo. Sai do cadinho com ferro e carvão (a liga
de receita fixa, seção 5.2).

held3d como o lingote velado: o 3D (deitado) aparece no ninho do braseiro, na bigorna e na tenaz.
Provisório até a aprovação da arte na O8-6."""
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Sprite
from forge.pixel.items import _smithy as S
from forge.pixel.items import veiled_iron_ingot as base

META = dict(name="Lingote de aço", name_en="Steel Ingot", kind="held3d",
            out="item/steel_ingot.png", stack=64, focus=(16, 15), silhouette="lingote",
            compare=["iron_ingot", "veiled_iron_ingot"],
            desc="Ferro e carvão fundidos juntos. Mais duro que o ferro, pede têmpera em óleo.")

RIDGE = [(5.5, 15.0), (19.0, 9.6)]                 # a quina polida entre o topo e a ponta
MARK = [(14.0, 12.4), (16.0, 14.6)]                 # o talho da lingoteira no topo


def silhouettes():
    return base.silhouettes()


def build():
    s = Sprite("steel_ingot", size=32, color="free", focus=META["focus"])
    c = s.c
    top, front, end = base._shape(c)
    s.silhouette = silhouettes()[META["silhouette"]]
    s.part("top", top, S.ACO, material="metal", normal=(-0.3, -0.8, 1.0), band=0.35, z=2)
    s.part("front", front, S.ACO, material="metal", normal=(0.4, 0.6, 1.0), band=0.35, z=1)
    s.part("end", end, S.ACO, material="metal", normal=(-0.8, 0.4, 1.0), band=0.35, z=0)
    s.touch(c.path(RIDGE, 0.4) & top, S.ACO[5])
    s.touch(c.path(MARK, 0.4) & top, S.ACO[1])
    return s


# ---------------------------------------------------------------- modelo 3D
def model3d():
    """O trapézio do lingote velado, em aço: base larga e o topo um passo mais estreito, sem brilho."""
    m = Model("steel_ingot", texture=64, k=2, color="free")
    m.bone("root")
    m.box("root", "base", (-2, -3.5, -1), (2, 3.5, 0), surface("metal", S.ACO, span=(-3.5, 3.5), band=0.35))
    m.box("root", "top", (-1.5, -3, 0), (1.5, 3, 0.5), surface("metal", S.ACO, span=(-3, 3), band=0.35))
    return dict(model=m, hold="held", grip=(0, 0, 0), display=None)
