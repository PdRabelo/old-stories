"""Família de formas de um material (docs/FORJA_ITENS_V3.md 5.7.2, `family`): declarar no arquivo do bloco

    META["family"] = ["slab", "stairs", "vertical_slab", "wall"]      # tijolo
    META["family"] = ["slab", "stairs", "fence", "fence_gate"]        # tábua

gera os blocos <nome>_slab, <nome>_stairs... com a MESMA textura V3 do bloco (a variante 0). Nada de arte
nova: é a maior parte do volume de uma vila com pouco trabalho.

Formato: as formas vanilla copiam EXATAMENTE a estrutura dos arquivos do jogo, lidos do jar de recursos na hora
(blockstates de stone_brick_slab/stairs/wall, oak_fence, oak_fence_gate e os modelos que eles citam, com os
pais block/slab, stairs, inner_stairs, outer_stairs, template_wall_*, fence_post/side, template_fence_gate*);
só os nomes e as texturas mudam. A laje vertical é nossa: meio bloco encostado no lado da `facing`.

Telhado (`META["roof"] = True`): a textura tem direção (fileiras de telha, fio do colmo), desenhada com as
fileiras na horizontal e o beiral na borda de baixo da imagem. A escada sai sem `uvlock`, com modelos próprios
em que o topo usa a textura girada para a água de cada parte: a reta tem uma água; os cantos (inner/outer)
juntam duas, partidas pela diagonal em degraus de `PASSO` px (elemento de bloco só pode ser caixa). As texturas
giradas são `<textura>_r90` (beiral a oeste no modelo) e `<textura>_r180` (beiral ao norte); o blockstate gira
o resto. O telhado ganha também `<nome>_ridge`, a cumeeira: meia laje do tipo `beam` (eixo X ou Z, o mesmo
`BeamBlock` da viga), com as fileiras correndo ao longo do eixo.

Variantes: se o bloco tem `META["variants"]`, cada forma ganha um modelo por variante (`_v1`, `_v2`...) e o
blockstate vira a lista com os pesos de `META["variant_weights"]`, como o bloco cheio. Vale para todas as
famílias.

Java: as classes vanilla (SlabBlock, StairBlock, WallBlock, FenceBlock, FenceGateBlock), propriedades
copiadas do bloco base; VerticalSlabBlock é nossa. Muro, cerca e portão entram nas tags do jogo (walls,
fences, wooden_fences, fence_gates) para conectar entre si.
"""
from __future__ import annotations

import glob
import json
import zipfile
from pathlib import Path

SHAPES = ("slab", "stairs", "vertical_slab", "wall", "fence", "fence_gate", "ridge")
PASSO = 2                        # px do degrau da diagonal nos cantos do telhado
GIROS = {"r90": -1, "r180": 2}   # sufixo da textura girada -> k do numpy.rot90 (beiral a oeste / ao norte)
# forma -> (blockstate vanilla de molde, prefixo dos modelos dele, bloco cheio que ele cita, modelo do item)
TEMPLATES = {
    "slab": ("stone_brick_slab", "stone_brick_slab", "stone_bricks", "stone_brick_slab"),
    "stairs": ("stone_brick_stairs", "stone_brick_stairs", "stone_bricks", "stone_brick_stairs"),
    "wall": ("stone_brick_wall", "stone_brick_wall", "stone_bricks", "stone_brick_wall_inventory"),
    "fence": ("oak_fence", "oak_fence", "oak_planks", "oak_fence_inventory"),
    "fence_gate": ("oak_fence_gate", "oak_fence_gate", "oak_planks", "oak_fence_gate"),
}
NAMES = {"slab": ("Laje", "Slab"), "stairs": ("Escada", "Stairs"), "vertical_slab": ("Laje vertical", "Vertical Slab"),
         "wall": ("Muro", "Wall"), "fence": ("Cerca", "Fence"), "fence_gate": ("Portão", "Fence Gate"),
         "ridge": ("Cumeeira", "Ridge")}
TAGS = {"wall": ["walls"], "fence": ["fences", "wooden_fences"], "fence_gate": ["fence_gates"]}

REPO = Path(__file__).resolve().parents[3]
_JAR = None


def _jar():
    global _JAR
    if _JAR is None:
        jars = glob.glob(str(REPO / "build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar"))
        if not jars:
            raise SystemExit("família: jar de recursos do jogo não encontrado (build/moddev/artifacts); "
                             "rode o Gradle uma vez para baixá-lo")
        _JAR = zipfile.ZipFile(jars[0])
    return _JAR


def _vanilla(path):
    with _jar().open(f"assets/minecraft/{path}") as f:
        return json.load(f)


def block_id(base, shape):
    return f"{base}_{shape}"


def _rename(ref, base, shape, suf=""):
    """minecraft:block/<molde> -> oldstories:block/<nosso>; `suf` = sufixo da variante (_v1...)."""
    tpl, prefix, full, _ = TEMPLATES[shape]
    name = ref.split("/", 1)[1]
    if name == full:
        return f"oldstories:block/{base}{suf}"
    assert name.startswith(prefix), (ref, prefix)
    return f"oldstories:block/{block_id(base, shape)}{name[len(prefix):]}{suf}"


def _walk(obj, fn):
    if isinstance(obj, dict):
        return {k: (fn(v) if k == "model" else _walk(v, fn)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_walk(v, fn) for v in obj]
    return obj


def generate(base, shape, texture, roof=False, variants=None):
    """-> dict(blockstate, models={nome: json}, item) de uma forma. texture: "oldstories:block/<base>".
    variants: [(textura, peso), ...] das variantes do bloco (a 0 primeiro); None = só `texture`.
    roof: modo telhado (escada sem uvlock com o topo girado por água; ver o cabeçalho)."""
    variants = variants or [(texture, 1)]
    gens = [_generate_one(base, shape, tex, roof, f"_v{v}" if v else "") for v, (tex, _) in enumerate(variants)]
    models = {}
    for g in gens:
        models.update(g["models"])
    return dict(blockstate=_merge([g["blockstate"] for g in gens], [w for _, w in variants]), models=models,
                item=gens[0]["item"])


def _merge(objs, weights):
    """Junta os blockstates das variantes (mesma estrutura, modelos diferentes) em listas com peso."""
    if len(objs) == 1:
        return objs[0]
    o = objs[0]
    if isinstance(o, dict) and "model" in o:
        return [dict(x, weight=int(w)) if w != 1 else dict(x) for x, w in zip(objs, weights)]
    if isinstance(o, dict):
        return {k: _merge([x[k] for x in objs], weights) for k in o}
    if isinstance(o, list):
        return [_merge([x[i] for x in objs], weights) for i in range(len(o))]
    return o


def _generate_one(base, shape, texture, roof, suf):
    if shape == "vertical_slab":
        return _vertical_slab(base, texture, suf)
    if shape == "ridge":
        return _ridge(base, texture, suf)
    tpl, prefix, full, item = TEMPLATES[shape]
    bs = _vanilla(f"blockstates/{tpl}.json")
    refs = set()
    _walk(bs, lambda r: refs.add(r) or r)
    out_bs = _walk(bs, lambda r: _rename(r, base, shape, suf))
    if roof and shape == "stairs":
        out_bs = _sem_uvlock(out_bs)
    models = {}
    for ref in sorted(refs | {f"minecraft:block/{item}"}):
        name = ref.split("/", 1)[1]
        if name == full:
            continue
        mj = _vanilla(f"models/block/{name}.json")
        mj["textures"] = {k: texture for k in mj.get("textures", {})}
        if roof and shape == "stairs":
            mj = _roof_stairs(mj, texture)
        models[_rename(ref, base, shape, suf).split("/", 1)[1]] = mj
    item_parent = _rename(f"minecraft:block/{item}", base, shape)
    return dict(blockstate=out_bs, models=models, item={"parent": item_parent})


def _sem_uvlock(obj):
    if isinstance(obj, dict):
        return {k: _sem_uvlock(v) for k, v in obj.items() if k != "uvlock"}
    if isinstance(obj, list):
        return [_sem_uvlock(v) for v in obj]
    return obj


# ---------------------------------------------------------------- telhado
def _roof_stairs(mj, texture):
    """Modelo de escada de telhado: os elementos do pai vanilla (stairs, inner_stairs, outer_stairs), com o topo
    trocado pela textura girada da água. No espaço do modelo (facing=east) as águas têm o beiral a oeste
    (#west) e, nos cantos, também ao norte (#north)."""
    pai = mj["parent"].split("/", 1)[1]                       # stairs | inner_stairs | outer_stairs
    els = json.loads(json.dumps(_vanilla(f"models/block/{pai}.json")["elements"]))
    textures = {"particle": texture, "side": texture, "bottom": texture, "top": texture,
                "west": f"{texture}_r90", "north": f"{texture}_r180"}
    if pai == "stairs":
        for el in els:
            if "up" in el["faces"]:
                el["faces"]["up"]["texture"] = "#west"
        return {"parent": mj["parent"], "textures": textures, "elements": els}
    for el in els:
        el["faces"].pop("up", None)
    if pai == "outer_stairs":                     # alto em (+x, +z): água oeste onde x < z
        regioes = [((0, 0, 8, 16), 8), ((8, 0, 16, 8), 8), ((8, 8, 16, 16), 16)]
        oeste_se_esq = True
    else:                                          # inner: baixo em (-x, -z): água oeste onde x > z
        regioes = [((0, 0, 8, 8), 8), ((8, 0, 16, 16), 16), ((0, 8, 8, 16), 16)]
        oeste_se_esq = False
    for (x0, z0, x1, z1), y in regioes:
        for (a0, b0, a1, b1), esq in _diagonal(x0, z0, x1, z1):
            fd = {"uv": [a0, b0, a1, b1], "texture": "#west" if esq == oeste_se_esq else "#north"}
            if y == 16:
                fd["cullface"] = "up"
            els.append({"from": [a0, y, b0], "to": [a1, y, b1], "faces": {"up": fd}})
    return {"parent": mj["parent"], "textures": textures, "elements": els}


def _diagonal(x0, z0, x1, z1):
    """Parte o retângulo pela diagonal x = z em degraus de PASSO px. -> [((x0, z0, x1, z1), x_menor_que_z)].
    Faixas vizinhas iguais se juntam, então um retângulo que a diagonal não corta sai inteiro."""
    faixas = []
    z = z0
    while z < z1:
        zb = min(z + PASSO, z1)
        corte = min(max((z + zb) / 2, x0), x1)                 # a diagonal no meio da faixa
        for a, c, esq in ((x0, corte, True), (corte, x1, False)):
            if c > a:
                faixas.append([a, z, c, zb, esq])
        z = zb
    out = []
    for f in faixas:
        for o in out:
            if o[0] == f[0] and o[2] == f[2] and o[4] == f[4] and o[3] == f[1]:
                o[3] = f[3]
                break
        else:
            out.append(list(f))
    return [((_n(a), _n(b), _n(c), _n(d)), e) for a, b, c, d, e in out]


def _n(v):
    return int(v) if float(v).is_integer() else float(v)


def _ridge(base, texture, suf):
    """Cumeeira: meia laje desenhada no eixo X (as fileiras correm ao longo dele); o blockstate do `beam` gira
    para Z. Todas as partes do beam usam o mesmo modelo."""
    bid = block_id(base, "ridge")
    frm, to = [0, 0, 0], [16, 8, 16]
    faces = {}
    for f in ("down", "up", "north", "south", "west", "east"):
        fd = {"uv": default_uv(f, frm, to), "texture": "#all"}
        if f in ("down", "west", "east"):
            fd["cullface"] = f
        faces[f] = fd
    mname = f"{bid}{suf}"
    model = {"parent": "minecraft:block/block", "textures": {"all": texture, "particle": texture},
             "elements": [{"from": frm, "to": to, "faces": faces}]}
    m = f"oldstories:block/{mname}"
    bs = {"variants": {}}
    for p in ("single", "end_a", "middle", "end_b"):
        bs["variants"][f"axis=x,part={p}"] = {"model": m}
        bs["variants"][f"axis=z,part={p}"] = {"model": m, "y": 90}
    return dict(blockstate=bs, models={mname: model}, item={"parent": f"oldstories:block/{bid}"})


def rotated(arr, suffix):
    """A textura girada de um sufixo de GIROS (array numpy h x w x 4)."""
    import numpy as np
    return np.rot90(arr, GIROS[suffix]).copy()


def default_uv(face, frm, to):
    """A UV que o jogo calcula pela posição quando o modelo não diz (FaceBakery): escrita por extenso para o
    renderizador da forja, que não deduz."""
    x0, y0, z0 = frm
    x1, y1, z1 = to
    return {"down": [x0, 16 - z1, x1, 16 - z0], "up": [x0, z0, x1, z1], "north": [16 - x1, 16 - y1, 16 - x0, 16 - y0],
            "south": [x0, 16 - y1, x1, 16 - y0], "west": [z0, 16 - y1, z1, 16 - y0],
            "east": [16 - z1, 16 - y1, 16 - z0, 16 - y0]}[face]


def _vertical_slab(base, texture, suf=""):
    frm, to = [0, 0, 0], [16, 16, 8]
    cull = {"down": "down", "up": "up", "north": "north", "west": "west", "east": "east"}
    faces = {}
    for f in ("down", "up", "north", "south", "west", "east"):
        fd = {"uv": default_uv(f, frm, to), "texture": "#side"}
        if f in cull:
            fd["cullface"] = cull[f]
        faces[f] = fd
    model = {"parent": "minecraft:block/block", "textures": {"side": texture, "particle": texture},
             "elements": [{"from": frm, "to": to, "faces": faces}]}
    mname = block_id(base, "vertical_slab") + suf
    ys = {"north": 0, "east": 90, "south": 180, "west": 270}
    bs = {"variants": {f"facing={f}": dict({"model": f"oldstories:block/{mname}", "uvlock": True},
                                           **({"y": y} if y else {})) for f, y in ys.items()}}
    return dict(blockstate=bs, models={mname: model},
                item={"parent": f"oldstories:block/{block_id(base, 'vertical_slab')}"})


def shapes_of(meta):
    fam = list(meta.get("family", []))
    bad = [s for s in fam if s not in SHAPES]
    if bad:
        raise SystemExit(f"family: formas desconhecidas {bad} (use {SHAPES})")
    if "ridge" in fam and not meta.get("roof"):
        raise SystemExit("family: 'ridge' só com META['roof'] = True")
    if meta.get("roof") and "ridge" not in fam:
        fam.append("ridge")
    return fam


def variant_textures(base, meta):
    """[(textura, peso)] das variantes do bloco cheio, na ordem (a 0 é o próprio bloco)."""
    n = int(meta.get("variants", 1))
    w = list(meta.get("variant_weights") or [1] * n)
    return [(f"oldstories:block/{base}" + (f"_v{v}" if v else ""), w[v]) for v in range(n)]


def names(meta, shape):
    pt, en = NAMES[shape]
    nm = meta["name"]
    return f"{pt} de {nm[0].lower()}{nm[1:]}", f"{meta.get('name_en', nm)} {en}"


def definitions(base, meta):
    """Linhas de oldstories_blocks.json: uma por forma, depois do bloco base (o Java copia as propriedades)."""
    out = []
    for s in shapes_of(meta):
        if s == "ridge":
            n = int(meta.get("variants", 1))
            caixa = [[[0, 0, 0, 16, 8, 16]]] * n
            out.append({"id": block_id(base, s), "kind": "beam", "sound": meta.get("sound", "stone"),
                        "collision": True, "shapes": {p: caixa for p in ("single", "end_a", "middle", "end_b")},
                        "weights": [w for _, w in variant_textures(base, meta)]})
            continue
        out.append({"id": block_id(base, s), "kind": s, "base": base, "sound": meta.get("sound", "stone")})
    return out
