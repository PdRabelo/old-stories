"""Modelos, blockstates e definições dos blocos: o que o jogo lê.

Cada tipo (`META["kind"]`) decide quais faces o arquivo do bloco precisa entregar, qual modelo pai
usar e o que o Java precisa saber. O Java não tem bloco nenhum fixo no código: `ModBlocks` lê
`src/main/resources/oldstories_blocks.json`, escrito por este módulo, e registra o que estiver lá.

Tipos:
  cube_all          faces: all                  (tijolo, areia, minério)
  cube_column       faces: side, end            (coluna, tronco)
  cube_bottom_top   faces: side, top, bottom    (mesa de molde, bloco de profissão)
  plant             faces: plant                (cruz, sem colisão)
  cluster           faces: plant                (cruz; SAI quando o lote B for aprovado: use node)
  vein              faces: all, lit             (rocha com veio decorativa; estado lit acende perto de minério)
  node              sem faces: modelos de elementos por estágio (ponto de coleta, ver node.py)
  shape, pillar,    peças 3D: model(m, ...) com o Model da forja (ver pieces.py e parts.py)
  beam, connected
  pad               folha fina que emenda e em que se pisa (nenúfar gigante; ver pad.py)
  ctm               textura conectada e padrão multibloco (ver ctm.py)
  climber           trepadeira nas faces (ver climber.py)
Família de formas: META["family"] num cube_all gera laje, escada, muro... (ver family.py).

Variantes de textura (FORJA_ITENS_V3 5.3): META["variants"] = 2..4 gera texturas e modelos alternativos
(<nome>, <nome>_v1, <nome>_v2...) e o blockstate sorteia por posição (lista ponderada, como a pedra
vanilla). Vale para cube_all, cube_column e cube_bottom_top.
"""
from __future__ import annotations

FACES = {
    "cube_all": ("all",),
    "cube_column": ("side", "end"),
    "cube_bottom_top": ("side", "top", "bottom"),
    "plant": ("plant",),
    "cluster": ("plant",),
    "vein": ("all", "lit"),
}

CROSS_KINDS = ("plant", "cluster")
NODE_KINDS = ("node",)                 # pontos de coleta: modelos de elementos (node.py)
PIECE_KINDS = ("shape", "pillar", "beam", "connected", "pad")   # peças 3D (pieces.py, FORJA_ITENS_V3 5.7)
CTM_KINDS = ("ctm",)                   # textura conectada / padrão multibloco (ctm.py)
CLIMBER_KINDS = ("climber",)           # trepadeira (climber.py)

# Som do bloco: nome no JSON -> SoundType do jogo (o Java resolve).
SOUNDS = ("stone", "wood", "grass", "sand", "gravel", "metal", "glass", "crystal", "wool", "mud", "slime")


VARIANT_KINDS = ("cube_all", "cube_column", "cube_bottom_top", "plant")   # planta: variantes x 4 rotações


def variant_name(name, variant=0):
    """Nome base da variante: a 0 é o próprio bloco, as outras ganham _v1, _v2..."""
    return name if not variant else f"{name}_v{variant}"


def texture_name(name, face, kind, variant=0):
    """Nome do arquivo de textura (sem pasta) de uma face."""
    base = variant_name(name, variant)
    if kind in CROSS_KINDS or face == "all":
        return base
    return f"{base}_{face}"


def textures(name, kind, variant=0):
    """{face: caminho da textura} no formato do jogo."""
    return {face: f"oldstories:block/{texture_name(name, face, kind, variant)}" for face in FACES[kind]}


def block_model(name, kind, variant=0):
    t = textures(name, kind, variant)
    if kind in CROSS_KINDS:
        # render_type é o jeito do NeoForge 1.21 de dizer que a textura tem transparência recortada.
        return {"parent": "minecraft:block/cross", "render_type": "minecraft:cutout",
                "textures": {"cross": t["plant"]}}
    if kind in ("cube_all", "vein"):
        return {"parent": "minecraft:block/cube_all", "textures": {"all": t["all"]}}
    if kind == "cube_column":
        return {"parent": "minecraft:block/cube_column", "textures": {"side": t["side"], "end": t["end"]}}
    if kind == "cube_bottom_top":
        return {"parent": "minecraft:block/cube_bottom_top",
                "textures": {"side": t["side"], "top": t["top"], "bottom": t["bottom"]}}
    raise ValueError(f"tipo de bloco desconhecido: {kind}")


def lit_model(name):
    """vein: o modelo aceso (mesma forma, textura <nome>_lit)."""
    return {"parent": "minecraft:block/cube_all", "textures": {"all": f"oldstories:block/{name}_lit"}}


def blockstate(name, kind, variants=1, weights=None):
    model = f"oldstories:block/{name}"
    if variants > 1:
        assert kind in VARIANT_KINDS, f"{name}: variantes só em {VARIANT_KINDS}"
        w = weights or [1] * variants
        giros = (0, 90, 180, 270) if kind in CROSS_KINDS else (0,)   # planta: cada variante nas 4 rotações
        out = []
        for i in range(variants):
            for y in giros:
                e = {"model": f"oldstories:block/{variant_name(name, i)}"}
                if y:
                    e["y"] = y
                if w[i] != 1:
                    e["weight"] = int(w[i])
                out.append(e)
        return {"variants": {"": out}}
    if kind == "vein":
        return {"variants": {"lit=false": {"model": model}, "lit=true": {"model": f"{model}_lit"}}}
    if kind in CROSS_KINDS:
        # Quatro rotações: plantas iguais lado a lado não ficam com a mesma cara.
        return {"variants": {"": [{"model": model}, {"model": model, "y": 90},
                                  {"model": model, "y": 180}, {"model": model, "y": 270}]}}
    return {"variants": {"": {"model": model}}}


def item_model(name, kind):
    if kind in CROSS_KINDS:
        return {"parent": "minecraft:item/generated",
                "textures": {"layer0": f"oldstories:block/{texture_name(name, 'plant', kind)}"}}
    return {"parent": f"oldstories:block/{name}"}


def loot_table(name):
    """Dropa o próprio bloco. O mundo é indestrutível, mas sem tabela o jogo reclama no log."""
    return {"type": "minecraft:block", "pools": [{
        "rolls": 1, "bonus_rolls": 0,
        "conditions": [{"condition": "minecraft:survives_explosion"}],
        "entries": [{"type": "minecraft:item", "name": f"oldstories:{name}"}]}]}


def definition(name, meta):
    """A linha de `oldstories_blocks.json` que o ModBlocks lê."""
    kind = meta["kind"]
    sound = meta.get("sound", "stone")
    assert sound in SOUNDS, f"{name}: som desconhecido: {sound} (use {SOUNDS})"
    out = {"id": name, "kind": kind, "sound": sound}
    if kind == "vein":
        out["light_lit"] = int(meta.get("light_lit", 0))
        if meta.get("sparkle"):
            out["sparkle"] = meta["sparkle"]
        return out
    if kind in PIECE_KINDS or kind in CTM_KINDS or kind in CLIMBER_KINDS:
        if meta.get("light"):
            out["light"] = int(meta["light"])
        if kind in CTM_KINDS and meta.get("glass"):
            out["glass"] = True
        if meta.get("item") is False:
            out["item"] = False
        return out
    if kind in NODE_KINDS:
        light = meta.get("light", 0)
        out["light"] = int(max(light) if isinstance(light, (list, tuple)) else light)
        if meta.get("item") is False:
            out["item"] = False
        return out
    if meta.get("light"):
        out["light"] = int(meta["light"])
    if meta.get("item") is False:
        out["item"] = False
    if kind in CROSS_KINDS:
        out["solid"] = False
    if meta.get("solid") is False:
        out["solid"] = False
    return out
