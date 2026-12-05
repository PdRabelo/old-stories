"""Espada curta de aço (O8-2 de docs/OFICIOS_FERRARIA.md, tier 2). O mesmo Gládio de forja de short_sword.py em aço:
lâmina azulada de têmpera, mais clara e mais fria que a de ferro, com o fio quase branco e a carepa da base mais
rala (o aço sai mais limpo do óleo). Guarda, cabo e pomo iguais. Ícone e 3D com as mesmas rampas, k=2.
Provisória até a aprovação da arte na O8-6."""
from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import short_sword as base

META = dict(base.META, name="Espada curta de aço", name_en="Steel Short Sword",
            out="item/steel_short_sword.png", compare=["iron_sword", "short_sword"],
            desc="Aço temperado em óleo. Mais dura e mais fiel que a de ferro, com a marca de quem a forjou.")

#                 0         1         2         3         4         5         6         7
STEEL = base.cols("1e2632", "2e3a4a", "445468", "5e7086", "7e92a8", "a4b6c8", "cad8e2", "f0f6f8")
SCALE = base.cols("161a22", "222934", "323b48", "48525e")


def build():
    s = Sprite("steel_short_sword", size=32, color="free", focus=META["focus"], max_colors=32)
    return base.draw_icon(s, base.icon_pixels(STEEL, SCALE))


def model3d():
    m = Model("steel_short_sword", texture=128, k=2, color="free")
    m.bone("root")
    base.blade_boxes(m, STEEL, SCALE)
    base.hilt_boxes(m)
    return dict(model=m, hold="blade", grip=(0, -4.0, 0), display=None)
