"""Espada curta de ferro velado (lote da ferraria). O mesmo Gládio de forja de short_sword.py em ferro velado: aço
escuro puxado ao azul do Véu, com o veio de cristal no lugar da crista, que pulsa devagar (o padrão de item mágico
vivo; nunca halo). A guarda, o cabo e o pomo são os mesmos. Ícone e 3D com as mesmas rampas."""
import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _smithy as S
from forge.pixel.items import short_sword as base

META = dict(base.META, name="Espada curta de ferro velado", name_en="Veiled Iron Short Sword",
            out="item/veiled_short_sword.png", compare=["iron_sword", "short_sword"],
            desc="Ferro ligado ao pó de drusa. O veio do Véu corre pelo meio da lâmina.",
            animate=S.PULSE_ANIM)

STEEL = base.cols("121a26", "202e3e", "2e4052", "3f566a", "587084", "7993a4", "a4bcc6", "d6e8ea")
SCALE = base.cols("0b1018", "141c28", "202c3a", "2e3e4e")
CRYSTAL = np.array(S.CRISTAL, float)           # do Véu profundo ao Lume


def crystal(level):
    """Tom contínuo na rampa do cristal (o pulso é interpolado)."""
    level = float(np.clip(level, 0, len(CRYSTAL) - 1))
    i = int(min(np.floor(level), len(CRYSTAL) - 2))
    return CRYSTAL[i] + (CRYSTAL[i + 1] - CRYSTAL[i]) * (level - i)


def build(t=0.0):
    p = S.pulse(t)

    def vein(a, b):
        if b not in (0, 1) or not 3 <= a <= 29:
            return None
        node = 1 if a % 9 in (4, 5) else 0
        return crystal((2.6 if b == 0 else 1.4) + 0.7 * node + 0.9 * p).round()

    s = Sprite("veiled_short_sword", size=32, color="free", focus=META["focus"], max_colors=32)
    return base.draw_icon(s, base.icon_pixels(STEEL, SCALE, vein))


def model3d(t=0.0):
    p = S.pulse(t)
    m = Model("veiled_short_sword", texture=128, k=2, color="free")
    m.bone("root")
    base.blade_boxes(m, STEEL, SCALE)

    def vein(X, Y):
        _, j, s = base.texel(X, Y)
        node = 1 if j % 11 in (5, 6) else 0
        return crystal((2.6 if s > 0 else 1.6) + 0.8 * node + 0.9 * p), True

    # o veio: 1 px no meio das duas faces, meio px saltado do corpo, da carepa até perto da ponta
    base.sym(m, "vein", 0.5, (1.5, base.LEN - 3.0), 1.0, base.layer(vein, 1, jmin=3, jmax=base.N - 6, maxcol=1),
             tags=("light:9",))
    base.hilt_boxes(m)
    return dict(model=m, hold="blade", grip=(0, -4.0, 0), display=None)
