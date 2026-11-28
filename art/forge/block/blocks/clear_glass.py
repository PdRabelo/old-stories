"""Vidro liso (lote C2, caso de teste do `ctm connect` + `glass_block` + translúcido): vidro grosso levemente
esverdeado com aro claro; entre vidros iguais o aro some e fica uma vidraça grande, sem grade.

Receita (RECEITAS.md, "vidro e parede"): o miolo é quase transparente (alfa ~0,22) com dois reflexos
inclinados que fecham a cada 16 texels (passam de um bloco ao outro sem quebra); o aro tem alfa alto e é o
único texel claro de verdade; render_type translucent e glass=True (o jogo não desenha a face entre dois
vidros e deixa a luz passar).
"""
import numpy as np
from PIL import Image

from forge.block.ctm import connect_set, material_tile

META = dict(name="Vidro liso", name_en="Clear glass", kind="ctm", sound="glass", glass=True,
            render_type="minecraft:translucent", desc="Vidro grosso de vila. Vidros iguais emendam sem grade.")

GLASS = [(52, 74, 70), (86, 116, 108), (128, 160, 150), (182, 208, 198), (232, 244, 238)]


def build():
    fill = material_tile("glass_block", GLASS, opacity=0.22, streaks=True, rim=False)
    frame = np.zeros((16, 16, 4), np.uint8)
    frame[...] = (214, 236, 228, 230)
    frame[8:, :, :3] = (176, 204, 196)                    # metade de baixo do aro um pouco mais escura
    return dict(connect=connect_set(Image.fromarray(frame, "RGBA"), None, fill, width=1))
