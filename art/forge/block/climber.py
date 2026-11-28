"""Trepadeira que se anexa às faces (docs/FORJA_ITENS_V3.md 5.7.2, `climber`): hera, musgo pendente.

O arquivo do bloco define `build()` -> {"plant": Sprite 16x16 com transparência} (forja de pixel V3, cor livre,
`outline=False`: folha não tem contorno). O desenho cobre a face inteira; folhas tocando as quatro bordas
fazem a trepadeira emendar entre blocos.

No jogo é o VineBlock vanilla sem crescer (sem randomTicks): blockstate multipart igual ao do vine.json (o
modelo de lado girado em y; o de cima com x=270), modelo de uma placa a 0,8 px da face, sem tint (a cor é a
da textura) e sem oclusão de ambiente.
"""
from __future__ import annotations

def side_model(name):
    t = f"oldstories:block/{name}"
    return {"ambientocclusion": False, "textures": {"particle": t, "vine": t}, "render_type": "minecraft:cutout",
            "elements": [{"from": [0, 0, 0.8], "to": [16, 16, 0.8], "shade": False,
                          "faces": {"north": {"uv": [16, 0, 0, 16], "texture": "#vine"},
                                    "south": {"uv": [0, 0, 16, 16], "texture": "#vine"}}}]}


def blockstate(name):
    """O vine.json do jogo (lido do jar de recursos), só com o modelo trocado."""
    from .family import _vanilla, _walk
    return _walk(_vanilla("blockstates/vine.json"), lambda r: f"oldstories:block/{name}")


def item_model(name):
    return {"parent": "minecraft:item/generated", "textures": {"layer0": f"oldstories:block/{name}"}}
