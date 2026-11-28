"""Peças de bloco com modelo 3D (docs/FORJA_ITENS_V3.md 5.7): o motor das formas que dão caráter ao lugar.

Tipos (META["kind"]) e o que o arquivo do bloco define:

    shape      peça solta presa ao chão, à parede ou ao teto (placa, lanterna, barril, caixote)
               model(m, face, variant)   face em META["faces"] (subconjunto de floor, wall, ceiling, lying)
               lying = DEITADA no chão (barril, tora solta, saco): o jogador escolhe agachando ao pôr no chão
    pillar     coluna e tora vertical que emenda em cima e embaixo
               model(m, part)            part em single, base, middle, top
    beam       viga e tora horizontal, ponta só nas pontas (o jogo escolhe o eixo X ou Z)
               model(m, part)            part em single, end_a, middle, end_b
    connected  móvel e parapeito que emendam na horizontal (mesa, banco, balaústre)
               model(m, part)            part em single, left, middle, right

Referencial de autoria (o mesmo para todos, px do bloco, origem no centro do chão):
    x e z de -8 a 8, y de 0 a 16; a FRENTE da peça olha para o norte (-Z).
    shape: cada face tem o próprio desenho, porque o suporte muda (a lanterna de parede tem braço, a de teto
      tem corrente). Hospedeiro: floor = bloco embaixo (y < 0); wall = parede ATRÁS (z > 8); ceiling = bloco
      em cima (y > 16); lying = chão embaixo, como floor (desenhe a peça já deitada, eixo em Z, frente para o
      norte). O jogo só gira em volta de Y (a `facing`), nunca deita o modelo sozinho.
    beam: desenhe ao longo do X; end_a é a ponta em -X (oeste). No eixo Z o jogo gira 90° (end_a vai para o
      norte).
    connected: left é a peça da ponta -X (o vizinho fica em +X); right a da ponta +X; middle tem vizinho dos
      dois lados. O jogo gira pela `facing` (a frente da peça).

Outros campos de META: name, name_en, sound, light (0..15), k (1 padrão; 2 só em peça pequena de detalhe),
collision (padrão: True em pillar/beam/connected, False em shape), render_type ("minecraft:cutout" padrão),
ao (oclusão de ambiente, padrão False), particle (textura de partícula, ex. "oldstories:block/imperial_brick"),
variants e weights (shape: desenhos alternativos sorteados por posição), seat e seat_height (connected e shape:
sentar com a mão vazia), backdrop (fundo do cartão: "wall" ou "floor"), outline ("bounds": colisão e contorno de
seleção = UMA caixa em volta da peça; o padrão é uma caixa por parte, que num barril desenha cada aduela).

Biblioteca de partes: forge.block.parts (tábua, suporte, corrente, gaiola, tora, balaústre...). Pele de bloco
(a textura 16x16 de um bloco da forja, contínua entre blocos): skin(). Emblema pintado numa face: decal().

Autocrítica (5.7.3), feita no build:
  erro   limites do formato (forge.elements.check), elemento solto no ar (não toca outro nem o hospedeiro),
         faces coplanares sobrepostas (z-fighting), estado de conexão sem modelo
  aviso  densidade k=2 em peça grande, silhueta que some a 6 blocos, contraste baixo contra pedra, tábua e
         reboco, número de cores, mais de 60 elementos
O cartão (<nome>_card.png) mostra as partes, a peça sobre os 3 fundos, a 6 e a 16 blocos de dia e com luz
baixa, e a conexão montada (sozinha, ponta, meio).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge import elements as E
from forge import elements_render as ER
from forge import render as R
from forge.color import srgb_to_oklab
from forge.core import Model, Paint

from . import node as N
from . import scene as S

FACES = ("floor", "wall", "wall2", "wall4", "wall6", "ceiling", "lying")
WALL_GAPS = {"wall": 0, "wall2": 2, "wall4": 4, "wall6": 6}   # px que a face do hospedeiro passa do limite do bloco
FACINGS = ("north", "south", "west", "east")
Y_OF = {"north": 0, "east": 90, "south": 180, "west": 270}
PARTS = {"pillar": ("single", "base", "middle", "top"), "beam": ("single", "end_a", "middle", "end_b"),
         "connected": ("single", "left", "middle", "right")}
PIECE_KINDS = ("shape", "pillar", "beam", "connected")
OFFSET = (8.0, 0.0, 8.0)
ELEMENT_WARN = 60
MAX_COLORS = 40                    # quantização final da textura da peça (META["max_colors"]; 0 desliga)
SILHOUETTE_MIN = 120               # px de tela a 6 blocos (57 px/bloco); placa 12x7 dá ~1100, banco ~600
K2_WARN_VOLUME = 8.0 ** 3          # px³: peça maior que isso em k=2 recebe aviso de densidade


def model_name(name, key):
    return f"{name}_{key}"


def tex_ref(mname):
    return f"oldstories:block/piece/{mname}"


def keys(meta):
    """[(chave do modelo, face ou parte, variante)] na ordem do blockstate."""
    kind = meta["kind"]
    if kind == "shape":
        faces = list(meta.get("faces", ["floor"]))
        bad = [f for f in faces if f not in FACES]
        if bad or not faces:
            raise SystemExit(f"{meta.get('name')}: faces {faces} (use {FACES})")
        nv = int(meta.get("variants", 1))
        return [(f if nv == 1 else f"{f}_v{v}", f, v) for f in faces for v in range(nv)]
    return [(p, p, 0) for p in PARTS[kind]]


# ============================================================================ pele e decalque

def _rgba(img):
    if hasattr(img, "bake") and not isinstance(img, Image.Image):          # Sprite ou Tile da forja
        out = img.bake()
        if hasattr(img, "image"):
            return np.asarray(img.image().convert("RGBA"), float)
        return np.asarray(out, float)
    if isinstance(img, Image.Image):
        return np.asarray(img.convert("RGBA"), float)
    return np.asarray(img, float)


def face_uv(c):
    """(u, v) da UV PADRÃO do jogo (a que o jogo calcula pela posição quando o modelo não diz uv; é a que
    deixa a textura contínua entre blocos vizinhos) para cada texel de uma face, em px do bloco, e o eixo
    da normal (0, 1, 2). Conferido em FaceBakery/BlockElement (1.21.1): down (x, 16-z), up (x, z),
    north (16-x, 16-y), south (x, 16-y), west (z, 16-y), east (16-z, 16-y)."""
    n = np.asarray(c["n"], float)
    x, y, z = c["wx"] + 8.0, c["wy"], c["wz"] + 8.0
    ax = int(np.argmax(np.abs(n)))
    if ax == 0:
        u = 16 - z if n[0] > 0 else z
        v = 16 - y
    elif ax == 2:
        u = 16 - x if n[2] < 0 else x
        v = 16 - y
    else:
        u = x
        v = z if n[1] > 0 else 16 - z
    return u, v, ax


def skin(side, end=None, axis="y", tone=1.0):
    """Pinta as faces com a textura 16x16 de um bloco (imagem, Tile da forja ou nome de bloco da forja),
    amostrada pela posição no bloco: a peça fica com a MESMA pele do bloco cheio e emenda com ele. `end` é a
    textura das faces cujo normal está no `axis` (topo e base de uma coluna). tone: multiplica o brilho
    (sombra de uma moldura, por exemplo). Precisa de k=1 para casar texel a texel com o bloco."""
    A = _skin_array(side)
    B = _skin_array(end) if end is not None else A
    ai = "xyz".index(axis)

    def fn(c):
        u, v, ax = face_uv(c)
        img = B if ax == ai else A
        h, w = img.shape[:2]
        iu = np.floor(u * w / 16.0).astype(int) % w
        iv = np.floor(v * h / 16.0).astype(int) % h
        return Paint(rgb=np.clip(img[iv, iu, :3] * tone, 0, 255))
    fn._face = True
    return fn


_SKINS = {}


def _skin_array(src):
    if isinstance(src, str):
        if src not in _SKINS:
            _SKINS[src] = np.asarray(block_image(src), float)
        return _SKINS[src]
    return _rgba(src)


def block_image(name, face="all", variant=0):
    """A textura de um bloco da forja (build na hora, sem instalar): para pele, fundo de cartão e vitrine."""
    import importlib
    mod = importlib.import_module(f"forge.block.blocks.{name}")
    faces = mod.build(variant) if int(mod.META.get("variants", 1)) > 1 else mod.build()
    t = faces.get(face) or next(iter(faces.values()))
    t.bake()
    return t.image().convert("RGBA")


_SCREEN = {  # normal -> (direita, baixo) vistos de fora, em coordenadas do modelo
    (0, 0, -1): ((-1, 0, 0), (0, -1, 0)), (0, 0, 1): ((1, 0, 0), (0, -1, 0)),
    (-1, 0, 0): ((0, 0, 1), (0, -1, 0)), (1, 0, 0): ((0, 0, -1), (0, -1, 0)),
    (0, 1, 0): ((1, 0, 0), (0, 0, 1)), (0, -1, 0): ((1, 0, 0), (0, 0, -1)),
}
_FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 1, 0),
           "down": (0, -1, 0)}


def decal(paint, sprite, face="north", offset=(0, 0), wear=0.2, peel=0.25, seed=0):
    """Pinta um sprite (Sprite da forja de pixel V3, imagem RGBA ou array) por cima de uma face, 1 pixel do
    sprite por texel, centrado (offset em texels: + direita, + baixo, vistos de fora). É o emblema da placa,
    o rótulo do barril, o brasão: a mesma tábua serve a outra profissão trocando só o sprite.
    wear: desgaste (a tinta perde força onde o ruído passa do limiar); peel: tinta descascada na borda do
    desenho (texels do contorno somem por sorteio). Devolve uma pintura de face para Model.box."""
    spr = _rgba(sprite)
    sh, sw = spr.shape[:2]
    nface = np.array(_FACE_N[face], float)
    right, down = (np.array(v, float) for v in _SCREEN[_FACE_N[face]])
    a = spr[..., 3] / 255.0
    solid = a > 0.5
    # distância à borda do desenho (0 = contorno), para descascar só na borda
    edge = np.zeros((sh, sw))
    cur = solid.copy()
    for d in range(1, 4):
        nb = cur.copy()
        nb[1:] &= cur[:-1]; nb[:-1] &= cur[1:]; nb[:, 1:] &= cur[:, :-1]; nb[:, :-1] &= cur[:, 1:]
        edge[cur & ~nb] = d - 1
        cur = nb
    edge[cur] = 3
    jj, ii = np.mgrid[0:sh, 0:sw]
    rnd = ((ii * 73856093 ^ jj * 19349663 ^ (seed * 83492791)) % 1000) / 1000.0
    keep = solid & ~((edge < 1) & (rnd < peel))
    fade = wear * (((ii * 2654435761 + jj * 40503 + seed * 7) % 997) / 997.0 > 0.55)

    def fn(c):
        base = paint(c)
        n = np.asarray(c["n"], float)
        if float(n @ nface) < 0.9:
            return base
        P = np.stack([c["wx"], c["wy"], c["wz"]], -1)
        k = c.get("k", 1) or 1
        sx, sy = P @ right, P @ down
        ix = np.floor((sx - (sx.min() - 0.5 / k)) * k + 1e-6).astype(int)
        iy = np.floor((sy - (sy.min() - 0.5 / k)) * k + 1e-6).astype(int)
        W, H = ix.max() + 1, iy.max() + 1
        ox, oy = (W - sw) // 2 + offset[0], (H - sh) // 2 + offset[1]
        px, py = ix - ox, iy - oy
        inside = (px >= 0) & (px < sw) & (py >= 0) & (py < sh)
        pxc, pyc = np.clip(px, 0, sw - 1), np.clip(py, 0, sh - 1)
        m = inside & keep[pyc, pxc]
        f = 1.0 - fade[pyc, pxc]
        rgb = np.asarray(base.rgb, float).copy()
        col = spr[pyc, pxc, :3]
        rgb[m] = rgb[m] * (1 - f[m, None]) + col[m] * f[m, None]
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def caps(side, cap, axis="y"):
    """Pintura por face: `cap` nas faces cujo normal está no eixo (a ponta da tora, o topo do poste), `side`
    nas outras."""
    ai = "xyz".index(axis)

    def fn(c):
        n = np.asarray(c["n"], float)
        return cap(c) if abs(n[ai]) > 0.9 else side(c)
    fn._face = True
    return fn


# ============================================================================ build

def _new_model(mname, k):
    m = Model(mname, texture=64, k=k, color="free")
    m.bone("root")
    return m


def _host(kind, sel):
    """Predicado: o elemento (lo, hi em px do bloco) encosta no que segura a peça?"""
    eps = 1e-3
    if kind == "shape":
        return {"floor": lambda lo, hi: lo[1] <= eps, "lying": lambda lo, hi: lo[1] <= eps,
                **{w: (lambda lo, hi, g=g: hi[2] >= 16 + g - eps) for w, g in WALL_GAPS.items()},
                "ceiling": lambda lo, hi: hi[1] >= 16 - eps}[sel]
    if kind == "pillar":
        return lambda lo, hi: lo[1] <= eps or hi[1] >= 16 - eps
    if kind == "beam":
        return lambda lo, hi: lo[0] <= eps or hi[0] >= 16 - eps
    # connected: o chão, ou o lado onde está o vizinho (a peça do meio de uma mesa se apoia nas pontas)
    side = {"single": lambda lo, hi: False, "left": lambda lo, hi: hi[0] >= 16 - eps,
            "right": lambda lo, hi: lo[0] <= eps,
            "middle": lambda lo, hi: lo[0] <= eps or hi[0] >= 16 - eps}[sel]
    return lambda lo, hi: lo[1] <= eps or side(lo, hi)


def floating(elements, touches_host):
    """Elementos que não se ligam ao hospedeiro por uma cadeia de contatos (caixas que se tocam)."""
    boxes = [N._element_box(el) for el in elements]
    n = len(boxes)
    seen = {i for i, (lo, hi) in enumerate(boxes) if touches_host(lo, hi)}
    stack = list(seen)
    tol = 0.02
    while stack:
        i = stack.pop()
        lo, hi = boxes[i]
        for j in range(n):
            if j in seen:
                continue
            lo2, hi2 = boxes[j]
            if np.all(lo2 <= hi + tol) and np.all(lo <= hi2 + tol):
                seen.add(j)
                stack.append(j)
    return [elements[i].get("name", str(i)) for i in range(n) if i not in seen]


_AX = {"down": 1, "up": 1, "north": 2, "south": 2, "west": 0, "east": 0}
_HI = {"up", "south", "east"}


def coplanar(elements):
    """Pares de faces com a mesma direção, no mesmo plano e com área em comum: o jogo desenha as duas e elas
    piscam (z-fighting). Compara elementos sem rotação entre si e, à parte, elementos com a MESMA rotação
    (mesmo eixo, ângulo e origem: no referencial deles a conta é a mesma), como as aduelas diagonais de um ring."""
    out = []
    groups = {}
    for el in elements:
        r = el.get("rotation") or {}
        key = None if not r.get("angle") else (r["axis"], float(r["angle"]), tuple(r["origin"]), bool(r.get("rescale")))
        groups.setdefault(key, []).append((el, np.array(el["from"], float), np.array(el["to"], float)))
    for flat in groups.values():
        for i in range(len(flat)):
            a, alo, ahi = flat[i]
            for j in range(i + 1, len(flat)):
                b, blo, bhi = flat[j]
                for face in set(a.get("faces", {})) & set(b.get("faces", {})):
                    ax = _AX[face]
                    pa = ahi[ax] if face in _HI else alo[ax]
                    pb = bhi[ax] if face in _HI else blo[ax]
                    if abs(pa - pb) > 1e-4:
                        continue
                    others = [q for q in range(3) if q != ax]
                    ov = [min(ahi[q], bhi[q]) - max(alo[q], blo[q]) for q in others]
                    if ov[0] > 1e-4 and ov[1] > 1e-4:
                        out.append(f"{a.get('name')} x {b.get('name')} ({face})")
    return out


def _model_json(mname, elements, meta):
    t = tex_ref(mname)
    return {"parent": "minecraft:block/block", "render_type": meta.get("render_type", "minecraft:cutout"),
            "ambientocclusion": bool(meta.get("ao", False)),
            "textures": {"0": t, "particle": meta.get("particle", t)}, "elements": elements}


def _export(mname, m, meta, kind, sel):
    if not m.cubes:
        raise SystemExit(f"{mname}: nenhum cubo")
    geo = R.Geo(m.geo_json())
    img, glow, _ = m.paint_texture(geo)
    mc = meta.get("max_colors", MAX_COLORS)
    if mc:
        img, glow = E.quantize(img, glow, int(mc))
    elements, errors = E.to_elements(m, geo, OFFSET)
    model = _model_json(mname, elements, meta)
    e2, warnings = E.check(model, (geo.tw, geo.th), atlas="block")
    errors += e2
    for nm in floating(elements, _host(kind, sel)):
        errors.append(f"{mname}/{nm}: solto no ar (não toca outro elemento nem o hospedeiro)")
    for pair in coplanar(elements):
        errors.append(f"{mname}: faces coplanares sobrepostas {pair} (z-fighting)")
    for el in elements:
        lo, hi = N._element_box(el)
        if lo.min() < -1.0 or hi.max() > 17.0:
            warnings.append(f"{mname}/{el.get('name')}: sai do bloco ({lo.round(2)}..{hi.round(2)})")
            break
    if len(elements) > ELEMENT_WARN:
        warnings.append(f"{mname}: {len(elements)} elementos (> {ELEMENT_WARN})")
    lo, hi = m.bounds()
    if m.k >= 2 and float(np.prod(hi - lo)) > K2_WARN_VOLUME and kind != "shape":
        warnings.append(f"{mname}: k={m.k} numa peça grande ({(hi - lo).round(1)} px): densidade diferente dos "
                        f"blocos vizinhos (k=1)")
    return dict(model=model, tex=img, glow=glow, errors=errors, warnings=warnings,
                boxes=N.shape_boxes(elements), notes=list(m.notes))


def build(name, mod):
    """-> dict(models={chave: info}, keys, shapes, weights, errors, warnings, stats)."""
    meta = mod.META
    kind = meta["kind"]
    if kind not in PIECE_KINDS:
        raise SystemExit(f"{name}: kind {kind!r} não é peça 3D")
    k = int(meta.get("k", 1))
    if k not in (1, 2):
        raise SystemExit(f"{name}: k={k} (use 1, ou 2 em peça pequena de detalhe)")
    ks = keys(meta)
    nv = int(meta.get("variants", 1))
    weights = list(meta.get("weights", [1] * nv))
    if len(weights) != nv:
        raise SystemExit(f"{name}: weights {weights} precisa de {nv} pesos")
    models, errors, warnings = {}, [], []
    for key, sel, v in ks:
        mn = model_name(name, key)
        m = _new_model(mn, k)
        if kind == "shape":
            mod.model(m, sel, v)
        else:
            mod.model(m, sel)
        info = _export(mn, m, meta, kind, sel)
        if meta.get("outline") == "bounds" and info["boxes"]:
            b = np.array(info["boxes"])
            info["boxes"] = [[int(x) for x in np.r_[b[:, :3].min(0), b[:, 3:].max(0)]]]
        models[key] = info
        errors += info["errors"]
        warnings += info["warnings"]
    if kind == "shape":
        shapes = {f: [models[key]["boxes"] for key, sel, v in ks if sel == f] for f in meta["faces"]}
    else:
        shapes = {key: [models[key]["boxes"]] for key, _, _ in ks}
    for key, *_ in ks:
        if key not in models:
            errors.append(f"estado {key} sem modelo")
    n_el = sum(len(i["model"]["elements"]) for i in models.values())
    glowing = sum(1 for i in models.values() for el in i["model"]["elements"] if "neoforge_data" in el)
    stats = f"{len(models)} modelos, {n_el} elementos ({glowing} com brilho), k={k}"
    built = dict(models=models, keys=ks, shapes=shapes, weights=weights, errors=errors, warnings=warnings,
                 stats=stats, kind=kind)
    warnings += qa_views(name, meta, built)
    return built


# ============================================================================ blockstate e definições

def _var(mname, y=0, w=1):
    v = {"model": f"oldstories:block/piece/{mname}"}
    if y:
        v["y"] = y
    if w != 1:
        v["weight"] = int(w)
    return v


def blockstate(name, meta, built):
    kind = meta["kind"]
    variants = {}
    if kind == "shape":
        faces = list(meta["faces"])
        for face in FACES:
            f = face if face in faces else faces[0]
            ks = [key for key, sel, v in built["keys"] if sel == f]
            for facing in FACINGS:
                lst = [_var(model_name(name, key), Y_OF[facing], w) for key, w in zip(ks, built["weights"])]
                variants[f"face={face},facing={facing}"] = lst if len(lst) > 1 else lst[0]
    elif kind == "pillar":
        for p in PARTS["pillar"]:
            variants[f"part={p}"] = _var(model_name(name, p))
    elif kind == "beam":
        for p in PARTS["beam"]:
            variants[f"axis=x,part={p}"] = _var(model_name(name, p))
            variants[f"axis=z,part={p}"] = _var(model_name(name, p), 90)
    elif kind == "connected":
        for facing in FACINGS:
            for p in PARTS["connected"]:
                variants[f"facing={facing},part={p}"] = _var(model_name(name, p), Y_OF[facing])
    return {"variants": variants}


def item_model(name, meta, built):
    return {"parent": f"oldstories:block/piece/{model_name(name, built['keys'][0][0])}"}


def definition_extra(meta, built):
    kind = meta["kind"]
    out = {"collision": bool(meta.get("collision", kind != "shape")), "shapes": built["shapes"],
           "weights": built["weights"]}
    if kind == "shape":
        out["faces"] = list(meta["faces"])
    if kind in ("connected", "shape") and meta.get("seat"):
        out["seat"] = True
        out["seat_height"] = float(meta.get("seat_height", 0.45))
    return out


# ============================================================================ prévias

BACKDROPS = (("pedra", "stone"), ("tábua V3", "archipelago_plank"), ("reboco", "town_plaster"))
_BG = {}


def backdrop(name):
    if name not in _BG:
        if name == "stone":
            from forge.pixel.preview import vanilla
            img = vanilla("stone")
        else:
            try:
                img = block_image(name)
            except Exception:
                img = None
        _BG[name] = img if img is not None else Image.new("RGBA", (16, 16), (128, 128, 128, 255))
    return _BG[name]


def _host_cubes(sc, kind, sel, bg, span=1):
    """Hospedeiro e entorno da peça na posição (0, 0, 0): parede atrás, chão embaixo ou teto."""
    r = range(-span, span + 1)
    if kind == "shape" and sel in WALL_GAPS:
        gap = WALL_GAPS[sel]
        for x in r:
            for y in r:
                if gap == 0:
                    sc.cube((x, y, 1), bg)
        if gap:                                   # hospedeiro fino: um poste de (16 - 2 gap) px, de cima a baixo
            for y in r:
                sc.model(_post_model(gap), backdrop("archipelago_plank"), (0, y, 0))
    elif kind == "shape" and sel == "ceiling":
        for x in r:
            for z in r:
                sc.cube((x, 1, z), bg)
    else:
        for x in r:
            for z in r:
                sc.cube((x, -1, z), bg)
    return sc


def _post_model(gap):
    """Poste de prévia para as paredes de hospedeiro fino (wall2/4/6): cerca, muro, tora de 12 px."""
    w = 16 - 2 * gap
    face = {"uv": [0, 0, 16, 16], "texture": "#t"}
    el = {"from": [8 - w / 2, 0, 16 + gap], "to": [8 + w / 2, 16, 16 + gap + w],
          "faces": {f: dict(face) for f in ("north", "south", "east", "west", "up", "down")}}
    return {"textures": {"t": "oldstories:block/archipelago_plank"}, "elements": [el]}


def _scene_for(info, kind, sel, bg, span=1, pos=(0, 0, 0)):
    sc = S.Scene()
    _host_cubes(sc, kind, sel, bg, span)
    sc.model(info["model"], info["tex"], pos)
    return sc


def assembled(name, built, kind):
    """A conexão montada: sozinha, e uma fileira ponta-meio-ponta (pilha base-meio-topo na coluna)."""
    md = built["models"]
    sc = S.Scene()
    if kind == "pillar":
        sc.model(md["single"]["model"], md["single"]["tex"], (0, 0, 0))
        for i, p in enumerate(("base", "middle", "top")):
            sc.model(md[p]["model"], md[p]["tex"], (2, i, 0))
    elif kind == "beam":
        sc.model(md["single"]["model"], md["single"]["tex"], (0, 0, -2))
        for i, p in enumerate(("end_a", "middle", "end_b")):
            sc.model(md[p]["model"], md[p]["tex"], (i, 0, 0))
        for i, p in enumerate(("end_a", "middle", "end_b")):            # eixo Z: girado 90
            sc.model(md[p]["model"], md[p]["tex"], (4, 0, i - 1), y=90)
    else:
        sc.model(md["single"]["model"], md["single"]["tex"], (0, 0, -2))
        for i, p in enumerate(("left", "middle", "middle", "right")):
            sc.model(md[p]["model"], md[p]["tex"], (i - 1, 0, 0))
    return sc


def qa_views(name, meta, built):
    """Avisos que saem de olhar a peça: silhueta a 6 blocos e contraste contra os fundos."""
    kind = meta["kind"]
    key, sel, _ = built["keys"][0]
    info = built["models"][key]
    out = []
    sc = S.Scene().model(info["model"], info["tex"], (0, 0, 0))
    ppb = 57                                       # px de tela por bloco a 6 blocos (480 px de altura, FOV 70)
    img = sc.render_scale(ppb, yaw=20, pitch=10, size=(ppb * 2, ppb * 2), center=(8, 8, 8), bg=(255, 0, 255),
                          ssaa=1)
    a = np.asarray(img, int)
    cover = ~((a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255))
    tones = len(np.unique((a[cover] // 24), axis=0)) if cover.any() else 0
    if cover.sum() < SILHOUETTE_MIN or tones < 3:
        out.append(f"silhueta a 6 blocos: {int(cover.sum())} px, {tones} tons (some ou vira mancha)")
    if cover.any():
        L = float(srgb_to_oklab(a[cover].mean(0).astype(float))[0])
        for label, bgname in BACKDROPS:
            bgL = float(srgb_to_oklab(np.asarray(backdrop(bgname), float)[..., :3].reshape(-1, 3).mean(0))[0])
            if abs(L - bgL) < 0.06:
                out.append(f"contraste baixo contra {label} (L {L:.2f} x {bgL:.2f})")
    cols = len(np.unique(np.asarray(info["tex"])[..., :3][np.asarray(info["tex"])[..., 3] > 0], axis=0))
    if cols > MAX_COLORS + 8:
        out.append(f"{cols} cores na textura (> {MAX_COLORS + 8}: ruído de material, junte tons)")
    return out


def card(name, built, meta):
    kind = built["kind"]
    md = built["models"]
    rows = []
    # 1. cada chave sobre o hospedeiro (pedra)
    stone = backdrop("stone")
    row = []
    for key, sel, v in built["keys"]:
        sc = _scene_for(md[key], kind, sel, stone, span=0)
        pitch = -18 if (kind == "shape" and sel == "ceiling") else 22
        row.append(ER.label(sc.render_fit(yaw=35, pitch=pitch, size=(170, 170), bg=S.SKY), key))
    rows.append(ER.hstack(row))
    # 2 e 3: para cada face desenhada (shape) ou a primeira chave: os três fundos de frente, e a 6 e a 16 blocos
    # de dia e com luz baixa (16 blocos só na primeira)
    firsts, seen = [], set()
    for key, sel, v in built["keys"]:
        if sel not in seen:
            seen.add(sel)
            firsts.append((key, sel))
    if kind != "shape":
        firsts = firsts[:1]
    for n, (key, sel) in enumerate(firsts):
        row = []
        for label, bgname in BACKDROPS:
            sc = _scene_for(md[key], kind, sel, backdrop(bgname), span=1)
            pitch = -10 if sel == "ceiling" else 12
            row.append(ER.label(sc.render_scale(150, yaw=20, pitch=pitch, size=(200, 200), center=(8, 8, 8)),
                                f"{sel if kind == 'shape' else ''} sobre {label}".strip()))
        rows.append(ER.hstack(row))
        row = []
        dists = ((6, 57), (16, 21)) if n == 0 else ((6, 57),)
        for dist, ppb in dists:
            for dim, lbl in ((1.0, "dia"), (0.3, "luz baixa")):
                sc = _scene_for(md[key], kind, sel, stone, span=2)
                im = sc.render_scale(ppb, yaw=20, pitch=10, size=(ppb * 3, ppb * 3),
                                     center=(8, 8, 8), bg=S.SKY if dim == 1 else S.NIGHT, dim=dim)
                im = S.nearest(im, max(1, 171 // im.width))
                row.append(ER.label(im, f"{sel + ', ' if kind == 'shape' else ''}{dist} blocos, {lbl}"))
        rows.append(ER.hstack(row))
    # 3b. peça de parede vista da rua (de lado, dos dois sentidos, e de três quartos): a placa perpendicular à
    # fachada some nas vistas de frente
    for wsel in [w for w in WALL_GAPS if kind == "shape" and w in [sel for _, sel, _ in built["keys"]]]:
        key = next(k for k, sel, _ in built["keys"] if sel == wsel)
        lo = np.min([N._element_box(el)[0] for el in md[key]["model"]["elements"]], 0)
        hi = np.max([N._element_box(el)[1] for el in md[key]["model"]["elements"]], 0)
        c = tuple(((lo + hi) / 2 - np.array(OFFSET) + np.array([8.0, 0.0, 8.0])).tolist())
        row = []
        for yaw, lbl in ((90, "da rua, de um lado"), (270, "do outro lado"), (60, "de três quartos")):
            sc = _scene_for(md[key], kind, wsel, backdrop("town_plaster"), span=2)
            row.append(ER.label(sc.render_scale(100, yaw=yaw, pitch=8, size=(240, 240), center=c), f"{wsel}: {lbl}"))
        rows.append(ER.hstack(row))
    # 4. a conexão montada
    if kind in PARTS:
        rows.append(ER.label(assembled(name, built, kind).render_fit(yaw=210, pitch=24, size=(520, 260)),
                             "conexão: sozinha | ponta-meio-ponta"))
    head = ER.label(Image.new("RGB", (720, 2), (250, 248, 252)), f"{meta.get('name', name)} — {built['stats']}")
    return ER.vstack([head] + rows)
