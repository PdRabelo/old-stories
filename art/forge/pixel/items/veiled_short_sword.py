"""Espada curta de ferro velado (lote da ferraria). A mesma forma da espada curta de ferro (short_sword.py), em ferro
velado: ferro escuro puxado ao azul do Véu, com o veio de cristal no sulco que pulsa devagar (o padrão de item
mágico vivo; nunca halo). Ícone e 3D com as mesmas rampas."""
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Sprite
from forge.pixel.items import _smithy as S
from forge.pixel.items import short_sword as base

META = dict(base.META, name="Espada curta de ferro velado", name_en="Veiled Iron Short Sword",
            out="item/veiled_short_sword.png", compare=["iron_sword", "short_sword"],
            desc="Ferro ligado ao pó de drusa. O veio do Véu corre pelo sulco da lâmina.",
            animate=S.PULSE_ANIM)

silhouettes = base.silhouettes


def build(t=0.0):
    s = Sprite("veiled_short_sword", size=32, color="free", focus=META["focus"])
    base.paint(s, S.FERRO_VELADO[:5], pulse=S.pulse(t), band=0.2)
    s.part("vein", base.fuller(s.c, length=13.5, r=0.7), S.CRISTAL, material="crystal", core=0.4, pulse=S.pulse(t), z=4, glow=True)
    return s


def model3d(t=0.0):
    m = Model("veiled_short_sword", texture=64, k=2, color="free")
    m.ramp("couro", **S.COURO)
    m.bone("root")
    base.blade_boxes(m, surface("metal", S.FERRO_VELADO, span=base.BLADE_SPAN, band=0.42, band_width=0.4),
                     surface("metal", S.FERRO_VELADO, span=base.BLADE_SPAN, band=0.7, band_width=0.5))
    vein = surface("crystal", S.CRISTAL, span=(0.5, 6.5), core=0.4, glow=True, pulse=S.pulse(t))
    # veio no sulco das duas faces: meio px saltado da lâmina (encosta de costas, sem plano comum de mesmo sentido)
    m.box("root", "vein_n", (-0.25, 0.5, -1), (0.25, 6.5, -0.5), vein, tags=("light:9",))
    m.box("root", "vein_s", (-0.25, 0.5, 0.5), (0.25, 6.5, 1), vein, tags=("light:9",))
    base.hilt_boxes(m)
    return dict(model=m, hold="blade", grip=(0, -2.75, 0), display=None)
