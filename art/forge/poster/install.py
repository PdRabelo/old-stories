"""Instala os cartazes no mod: texturas, fonte e layout (o que o renderer lê), mais blockstates, modelos, ícones de
item, loot tables e lang dos dois blocos. As tags de classificação de item (data/.../tags/item/poster/) são escritas à
mão e não passam por aqui. O bloco em si é registrado em Java (registry/ModPosters): ele tem BlockEntity."""
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

from .. import lang
from .ink import INK, RED
from .kinds import KINDS

REPO = Path(__file__).resolve().parents[3]
ASSETS = REPO / "src/main/resources/assets/oldstories"
DATA = REPO / "src/main/resources/data/oldstories"

BLOCKS = {
    # id: (tamanho, nome pt, nome en)
    "quest_poster": ("small", "Cartaz de quest", "Quest poster"),
    "quest_poster_large": ("large", "Cartaz de quest grande", "Large quest poster"),
}

_TEXTS = {
    "poster.oldstories.reward.coins": ("%s moedas", "%s coins"),
    "poster.oldstories.reward.negotiable": ("A combinar", "To be agreed"),
    "poster.oldstories.name.to": ("Para %s", "To %s"),
    "command.oldstories.poster.no_target": ("Olhe para um cartaz (até 8 blocos)", "Look at a poster (up to 8 blocks)"),
    "command.oldstories.poster.set": ("Cartaz ligado à quest %s", "Poster linked to quest %s"),
    "command.oldstories.poster.cleared": ("Cartaz em branco", "Poster cleared"),
    "command.oldstories.poster.info": ("Quest deste cartaz: %s", "This poster's quest: %s"),
    "command.oldstories.poster.empty": ("Este cartaz está em branco", "This poster is blank"),
}


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _item_icon(large):
    """ícone 16x16 do item: o cartaz em miniatura."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = (4, 0, 11, 15) if large else (2, 2, 13, 13)
    d.rectangle([x0, y0, x1, y1], fill=(216, 188, 136, 255), outline=(150, 118, 78, 255))
    d.line([x0 + 2, y0 + 2, x1 - 2, y0 + 2], fill=(*INK[0], 255))
    top, bottom = y0 + 4, y0 + (9 if large else 7)
    d.rectangle([x0 + 2, top, x1 - 2, bottom], outline=(*INK[1], 255))
    d.rectangle([x0 + 3, top + 1, x1 - 3, bottom - 1], fill=(*INK[2], 255))
    for y in range(bottom + 2, y1 - (3 if large else 1), 2):
        d.line([x0 + 2, y, x1 - 3, y], fill=(*INK[3], 255))
    if large:
        d.line([x0 + 2, y1 - 2, x1 - 2, y1 - 2], fill=(*RED, 255))
    d.point((x0 + 1, y0 + 1), fill=(44, 40, 38, 255))
    d.point((x1 - 1, y0 + 1), fill=(44, 40, 38, 255))
    return im


def install(pack_root):
    """pack_root: a árvore montada pelo build (out/poster/pack)."""
    textures = ASSETS / "textures/poster"
    if textures.exists():
        shutil.rmtree(textures)                      # a pasta é inteira desta forja
    shutil.copytree(pack_root / "textures/poster", textures)
    for rel in ("textures/font/poster.png", "font/poster.json"):
        (ASSETS / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pack_root / rel, ASSETS / rel)
    (ASSETS / "poster").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pack_root / "layout.json", ASSETS / "poster/layout.json")

    pt, en = {}, {}
    for ident, (size, name_pt, name_en) in BLOCKS.items():
        # o bloco não tem geometria: quem desenha é o renderer. O modelo só serve às partículas de quebra.
        _write(ASSETS / f"models/block/{ident}.json",
               {"textures": {"particle": f"oldstories:poster/paper/blank_{size}"}})
        _write(ASSETS / f"blockstates/{ident}.json", {"variants": {"": {"model": f"oldstories:block/{ident}"}}})
        (ASSETS / "textures/item").mkdir(parents=True, exist_ok=True)
        _item_icon(size == "large").save(ASSETS / f"textures/item/{ident}.png")
        _write(ASSETS / f"models/item/{ident}.json",
               {"parent": "minecraft:item/generated", "textures": {"layer0": f"oldstories:item/{ident}"}})
        pool = {"rolls": 1, "bonus_rolls": 0, "conditions": [{"condition": "minecraft:survives_explosion"}],
                "entries": [{"type": "minecraft:item", "name": f"oldstories:{ident}"}]}
        if size == "large":                          # só a metade de baixo solta o item
            pool["conditions"].append({"condition": "minecraft:block_state_property",
                                       "block": f"oldstories:{ident}", "properties": {"half": "lower"}})
        _write(DATA / f"loot_table/blocks/{ident}.json", {"type": "minecraft:block", "pools": [pool]})
        pt[f"block.oldstories.{ident}"], en[f"block.oldstories.{ident}"] = name_pt, name_en
    for kind, k in KINDS.items():
        pt[f"poster.oldstories.kind.{kind}"] = k["title"]
        en[f"poster.oldstories.kind.{kind}"] = k["title_en"]
    for key, (text_pt, text_en) in _TEXTS.items():
        pt[key], en[key] = text_pt, text_en
    return lang.merge({"pt_br": pt, "en_us": en})
