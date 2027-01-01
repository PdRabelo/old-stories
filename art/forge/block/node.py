"""Pontos de coleta (docs/FORJA_ITENS_V3.md, seção 6): `kind="node"`. Só o que aponta para fora da pedra é
interativo: drusa de cristal, afloramento de minério, erva.

Ciclo (decidido com o usuário em 2026-11-25, revisão do passo 6):
  - colhido, o ponto SOME por inteiro (vira ar; não sobra base nem toco);
  - renasce depois de um tempo num lugar sorteado dentro de um RAIO FIXO em volta da âncora (a posição
    original, posta pelo worldgen; nunca em volta do último lugar, senão os pontos andariam e a densidade
    se perderia), em hospedeiro da mesma categoria, em lugar alcançável a pé e fora da vista dos jogadores;
  - minério e cristal renascem cheios (stages=1); a erva nasce broto e cresce (stages=3: broto, crescendo,
    madura) e só se colhe madura;
  - ao nascer, o ponto acende a rocha com veio mais próxima (se a regra tiver `vein`): pista sutil que
    muda de lugar a cada renascimento. O worldgen espalha veios pela área, inclusive onde não há nada.

Autoria (o arquivo do bloco em blocks/):

    arrangements(m, stage, index)   um Model(k=2, color="free") já com o osso "root"; desenhe com a face no
                                    CHÃO e a frente para o norte (-Z). Coordenadas em px do bloco com a
                                    origem no centro do chão: x e z de -8 a 8, y de 0 a 16.

    META: name, name_en, kind="node", sound, light (int ou lista por estágio), stages (1..4; o último é o
          maduro, o único que se colhe), arrangements (1..4), weights (padrão todos 1), collision (padrão
          False), sparkle (partícula de cintilância com ferramenta na mão),
          rain (efeito V2 que o ponto solta de vez em quando com a chuva caindo nele), loot (entradas da tabela),
          harvest = dict(tool, tier, channel_ticks, xp, sound, fx,
                         profession="oldstories:mining", profession_xp=N  (trava e XP de profissão,
                         docs/OFICIOS_FERRARIA.md 4.3; sem profession, qualquer um colhe),
                         gathering=dict(min_level, yield_=True (rendimento: nível/DES/SOR decidem quantas
                                        vezes a tabela rola, revisão O5b), extraction=dict(chance_at_min,
                                        per_level, per_dex, max, fail_xp_factor, fail_sound))
                                        (OFICIOS_FERRARIA seções 13 e 19),
          fail_loot (como loot: o que cai quando a extração falha; vira loot_table/harvest/<id>_fail),
                         grow=[ticks de cada estágio antes do maduro]  (len = stages - 1),
                         respawn=dict(radius, delay=(min, max), faces, hosts, vein, vein_radius, hidden,
                                      seen_range)).

O arranjo `a<i>` tem o MESMO índice e peso em todos os estágios: a erva que cresce no lugar continua sendo o
mesmo tufo (o jogo sorteia o arranjo pela posição, não pelo estado).

Orientação: o blockstate gira o modelo do chão com x/y (BlockModelRotation: Ry(-y)·Rx(-x) em volta do
centro do bloco, conferido no código do jogo). floor x=0; wall x=90; ceiling x=180; y pela `facing`
(north 0, east 90, south 180, west 270). `facing` na parede = para onde o ponto aponta (o hospedeiro fica
atrás), igual ao FaceAttachedHorizontalDirectionalBlock do vanilla.

Formas: uma caixa por elemento (envolvente, arredondada para pixel, recortada a 0..16), contidas e muito
sobrepostas fundidas. Gravadas em oldstories_blocks.json por estágio e arranjo; o Java gira para as 12
orientações e escolhe o arranjo pela mesma conta do jogo (semente da posição, WeightedBakedModel).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge import elements as E
from forge import elements_render as ER
from forge import render as R
from forge.core import Model

FACES = ("floor", "wall", "ceiling")
FACINGS = ("north", "south", "west", "east")
X_OF = {"floor": 0, "wall": 90, "ceiling": 180}
Y_OF = {"north": 0, "east": 90, "south": 180, "west": 270}
MAX_STAGES = 4
OFFSET = (8.0, 0.0, 8.0)                              # origem da autoria: centro do chão do bloco
ELEMENT_WARN = 60
RESPAWN_DEFAULTS = dict(radius=10, delay=(6000, 9000), faces=["floor"], hosts=[], vein=None, vein_radius=6,
                        hidden=True, seen_range=20)


def new_model(name, texture=64):
    m = Model(name, texture=texture, k=2, color="free")
    m.bone("root")
    return m


def model_name(name, stage, index):
    return f"{name}_s{stage}_a{index}"


def tex_ref(mname):
    return f"oldstories:block/node/{mname}"


# ============================================================================ shapes

def _element_box(el):
    """AABB de um elemento (com a rotação dele), em px do bloco."""
    M = ER._element_matrix(el)
    lo, hi = np.array(el["from"], float), np.array(el["to"], float)
    pts = np.array([[(hi if (i >> a) & 1 else lo)[a] for a in range(3)] for i in range(8)], float)
    pts = (np.c_[pts, np.ones(8)] @ M.T)[:, :3]
    return pts.min(0), pts.max(0)


def _vol(b):
    return float(np.prod(np.maximum(0, b[3:] - b[:3])))


def shape_boxes(elements, min_size=1.0):
    """Caixas de seleção/colisão: uma por elemento, arredondada para pixel, recortada a 0..16 e fundida
    quando uma contém a outra ou quando a união quase não cresce."""
    boxes = []
    for el in elements:
        lo, hi = _element_box(el)
        lo, hi = np.floor(np.clip(lo, 0, 16)), np.ceil(np.clip(hi, 0, 16))
        hi = np.minimum(np.maximum(hi, lo + min_size), 16)
        lo = np.minimum(lo, hi - min_size)
        boxes.append(np.r_[lo, hi])
    merged = True
    while merged and len(boxes) > 1:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                u = np.r_[np.minimum(a[:3], b[:3]), np.maximum(a[3:], b[3:])]
                if _vol(u) <= 1.15 * (_vol(a) + _vol(b)):
                    boxes[i] = u
                    del boxes[j]
                    merged = True
                    break
            if merged:
                break
    return [[int(x) for x in b] for b in boxes]


def voxel_boxes(elements, step=4):
    """Formas de uma peça GRANDE: grade de `step` px em -16..32 sobre a geometria real (com a inclinação). Um
    cubinho conta se o centro dele cai dentro de algum elemento; os vizinhos são juntados em caixas. A caixa
    envolvente por elemento não serve aqui: cristais inclinados e sobrepostos viravam um paredão só. O Java
    reparte as caixas entre a casa do centro e as partes (NodeShapes)."""
    n = 48 // step
    axis = -16 + step * (np.arange(n) + 0.5)
    pts = np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), axis=-1).reshape(-1, 3)
    full = np.zeros(len(pts), bool)
    homo = np.c_[pts, np.ones(len(pts))]
    for el in elements:
        local = (homo @ np.linalg.inv(ER._element_matrix(el)).T)[:, :3]
        full |= np.all((local >= np.array(el["from"], float)) & (local <= np.array(el["to"], float)), axis=1)
    grid = full.reshape(n, n, n)
    boxes = []
    for x, y, z in zip(*np.nonzero(grid)):
        if not grid[x, y, z]:
            continue
        x1, y1, z1 = x + 1, y + 1, z + 1                  # cresce em x, depois z, depois y
        while x1 < n and grid[x1, y, z]:
            x1 += 1
        while z1 < n and grid[x:x1, y, z1].all():
            z1 += 1
        while y1 < n and grid[x:x1, y1, z:z1].all():
            y1 += 1
        grid[x:x1, y:y1, z:z1] = False
        boxes.append([int(-16 + step * v) for v in (x, y, z, x1, y1, z1)])
    return boxes


# ============================================================================ build

def _model_json(mname, elements):
    t = tex_ref(mname)
    # block/block dá o display de item de bloco; os elementos daqui substituem os (inexistentes) do pai.
    # cutout: folhas e pétalas recortadas; sem AO: elementos pequenos escurecem demais.
    return {"parent": "minecraft:block/block", "render_type": "minecraft:cutout", "ambientocclusion": False,
            "textures": {"0": t, "particle": t}, "elements": elements}


def _one(mname, fill, texture=64, big=False, frames=1):
    """frames > 1: textura animada. A mesma geometria é pintada de novo com model.phase = i / frames, e a
    pintura que quiser animar lê c["model"].phase."""
    m = new_model(mname, texture)
    m.phase = 0.0
    fill(m)
    if not m.cubes:
        raise SystemExit(f"{mname}: nenhum cubo (o arranjo precisa desenhar alguma coisa)")
    geo = R.Geo(m.geo_json())
    img, glow, _ = m.paint_texture(geo)
    elements, errors = E.to_elements(m, geo, OFFSET)
    model = _model_json(mname, elements)
    e2, warnings = E.check(model, (geo.tw, geo.th), atlas="block")
    errors += e2
    for el in elements:
        lo, hi = _element_box(el)
        if not big and (lo.min() < -1.0 or hi.max() > 17.0):   # até 1 px: peça inclinada enterrada no hospedeiro
            warnings.append(f"{mname}/{el.get('name')}: sai do bloco ({lo.round(2)}..{hi.round(2)})")
            break
    if len(elements) > ELEMENT_WARN:
        warnings.append(f"{mname}: {len(elements)} elementos (> {ELEMENT_WARN})")
    strip = [img]
    for i in range(1, frames):
        mi = new_model(mname, texture)
        mi.phase = i / frames
        fill(mi)
        other = mi.paint_texture(R.Geo(mi.geo_json()))[0]
        if other.size != img.size:
            errors.append(f"{mname}: o quadro {i} tem {other.size}, o primeiro {img.size}")
        strip.append(other)
    return dict(model=model, tex=img, frames=strip, glow=glow, errors=errors, warnings=warnings,
                boxes=voxel_boxes(elements) if big else shape_boxes(elements), notes=list(m.notes))


def build(name, mod):
    """-> dict(models={mname: info}, shapes, weights, errors, warnings, stats, stages)."""
    meta = mod.META
    if meta["kind"] != "node":
        raise SystemExit(f"{name}: kind {meta['kind']!r} não é ponto de coleta")
    stages = int(meta.get("stages", 1))
    if not 1 <= stages <= MAX_STAGES:
        raise SystemExit(f"{name}: stages={stages} (use 1..{MAX_STAGES})")
    grow = list(meta.get("harvest", {}).get("grow", []))
    if len(grow) != stages - 1:
        raise SystemExit(f"{name}: harvest.grow tem {len(grow)} tempos; precisa de stages - 1 = {stages - 1} "
                         f"(um por estágio antes do maduro)")
    n_arr = int(meta.get("arrangements", 1))
    weights = list(meta.get("weights", [1] * n_arr))
    if len(weights) != n_arr or any(int(w) < 1 for w in weights):
        raise SystemExit(f"{name}: weights {weights} precisa de {n_arr} pesos inteiros >= 1")
    models, shapes, errors, warnings = {}, {}, [], []
    for s in range(stages):
        shapes[str(s)] = []
        for a in range(n_arr):
            mn = model_name(name, s, a)
            info = _one(mn, lambda m, s=s, a=a: mod.arrangements(m, s, a), int(meta.get("texture", 64)),
                        bool(meta.get("big", False)), int((meta.get("animate") or {}).get("frames", 1)))
            models[mn] = info
            shapes[str(s)].append(info["boxes"])
    for mn, info in models.items():
        errors += [f"{mn}: {e}" for e in info["errors"]]
        warnings += info["warnings"]
    light = meta.get("light", 0)
    if isinstance(light, (list, tuple)) and len(light) != stages:
        errors.append(f"light por estágio tem {len(light)} valores, stages={stages}")
    if "respawn" not in meta.get("harvest", {}):
        warnings.append("sem harvest.respawn: usa os padrões (raio 10, só chão, sem hospedeiro definido)")
    n_el = sum(len(i["model"]["elements"]) for i in models.values())
    glowing = sum(1 for i in models.values() for el in i["model"]["elements"] if "neoforge_data" in el)
    stats = f"{len(models)} modelos, {n_el} elementos ({glowing} com brilho), {stages} estágio(s)"
    return dict(models=models, shapes=shapes, weights=weights, errors=errors, warnings=warnings,
                stats=stats, stages=stages)


def blockstate(name, meta, weights, stages):
    """Todas as combinações; em cada uma, a lista ponderada dos arranjos do estágio (mesma ordem e pesos
    em todos os estágios). Estágios que o ponto não usa apontam para o estágio maduro."""
    variants = {}
    for face in FACES:
        for facing in FACINGS:
            rot = {}
            if X_OF[face]:
                rot["x"] = X_OF[face]
            if Y_OF[facing]:
                rot["y"] = Y_OF[facing]
            for st in range(MAX_STAGES):
                s = st if st < stages else stages - 1
                lst = [dict(model=f"oldstories:block/node/{model_name(name, s, a)}", **rot,
                            **({"weight": int(w)} if int(w) != 1 else {}))
                       for a, w in enumerate(weights)]
                variants[f"face={face},facing={facing},stage={st}"] = lst if len(lst) > 1 else lst[0]
    return {"variants": variants}


def item_model(name, meta):
    stages = int(meta.get("stages", 1))
    return {"parent": f"oldstories:block/node/{model_name(name, stages - 1, 0)}"}


def animation_json(meta, size):
    """.png.mcmeta da tira vertical. width/height vão explícitos: o atlas do ponto não é quadrado."""
    a = meta["animate"]
    return {"animation": {"frametime": int(a.get("frametime", 4)), "interpolate": bool(a.get("interpolate", False)),
                          "width": size[0], "height": size[1]}}


def definition_extra(meta, built):
    """Campos de oldstories_blocks.json que só os pontos de coleta têm. O estágio maduro é stages - 1."""
    out = {"collision": bool(meta.get("collision", False)), "stages": built["stages"],
           "weights": built["weights"], "shapes": built["shapes"]}
    if meta.get("big"):
        out["multiblock"] = True
    light = meta.get("light", 0)
    if isinstance(light, (list, tuple)):
        out["light_stages"] = [int(x) for x in light]
    if meta.get("sparkle"):
        out["sparkle"] = meta["sparkle"]
    if meta.get("rain"):
        out["rain"] = meta["rain"]
    return out


def harvest_json(name, meta):
    """data/oldstories/oldstories/harvest_node/<id>.json (6.5 revista), a partir de META["harvest"]."""
    h = dict(meta["harvest"])
    out = {"block": f"oldstories:{name}"}
    if h.get("tool"):
        out["tool"] = h["tool"]
    out["tier"] = int(h.get("tier", 0))
    out["channel_ticks"] = int(h.get("channel_ticks", 40))
    out["loot_table"] = f"oldstories:harvest/{name}"
    out["xp"] = int(h.get("xp", 0))
    if h.get("profession"):
        out["profession"] = h["profession"]
        out["profession_xp"] = int(h.get("profession_xp", 0))
    for k in ("sound", "fx"):
        if h.get(k):
            out[k] = h[k]
    out["grow"] = [int(t) for t in h.get("grow", [])]
    r = {**RESPAWN_DEFAULTS, **h.get("respawn", {})}
    bad = [f for f in r["faces"] if f not in FACES]
    if bad or not r["faces"]:
        raise SystemExit(f"{name}: respawn.faces {r['faces']} (use {FACES})")
    lo, hi = r["delay"]
    rj = {"radius": int(r["radius"]), "delay_min": int(lo), "delay_max": int(hi), "faces": list(r["faces"]),
          "hosts": list(r["hosts"]), "hidden": bool(r["hidden"]), "seen_range": int(r["seen_range"])}
    if r.get("vein"):
        rj["vein"] = r["vein"]
        rj["vein_radius"] = int(r["vein_radius"])
    out["respawn"] = rj
    out["harvest"] = "shared"
    if h.get("gathering"):
        g = dict(h["gathering"])
        gj = {"min_level": int(g.get("min_level", 0))}
        if g.get("yield_"):
            gj["yield"] = True
        if g.get("extraction"):
            e = dict(g["extraction"])
            if meta.get("fail_loot"):
                e.setdefault("fail_loot_table", f"oldstories:harvest/{name}_fail")
            gj["extraction"] = e
        out["gathering"] = gj
    if h.get("sky"):                                             # nasce sozinho onde cai raio (HarvestSky.java)
        out["sky"] = dict(h["sky"])
    return out


def loot_json(name, meta, key="loot"):
    """data/oldstories/loot_table/harvest/<id>.json: tabela de bloco, rolada com o jogador e a ferramenta.
    META["loot"] = [dict(item=, count=(min, max) | n, chance=)] (um pool por entrada). key="fail_loot": a tabela
    da extração que falhou (<id>_fail)."""
    pools = []
    for e in meta.get(key, []):
        entry = {"type": "minecraft:item", "name": e["item"]}
        c = e.get("count", 1)
        if isinstance(c, (list, tuple)):
            entry["functions"] = [{"function": "minecraft:set_count",
                                   "count": {"type": "minecraft:uniform", "min": c[0], "max": c[1]}}]
        elif c != 1:
            entry["functions"] = [{"function": "minecraft:set_count", "count": c}]
        pool = {"rolls": 1, "bonus_rolls": 0, "entries": [entry]}
        if e.get("chance") is not None:
            pool["conditions"] = [{"condition": "minecraft:random_chance", "chance": e["chance"]}]
        pools.append(pool)
    return {"type": "minecraft:block", "pools": pools}


# ============================================================================ preview

def orient_matrix(face, facing):
    """A rotação do blockstate (BlockModelRotation: Ry(-y)·Rx(-x)) em volta do centro do bloco."""
    x, y = math.radians(X_OF[face]), math.radians(Y_OF[facing])
    return R.tr(8, 8, 8) @ R.ry(-y) @ R.rx(-x) @ R.tr(-8, -8, -8)


HOST_OF = {"floor": (0, -16, 0), "ceiling": (0, 16, 0)}


def host_offset(face, facing):
    """Onde fica o bloco hospedeiro (px) para esta orientação."""
    if face != "wall":
        return HOST_OF[face]
    return {"north": (0, 0, 16), "south": (0, 0, -16), "east": (-16, 0, 0), "west": (16, 0, 0)}[facing]


def _host_tris(off):
    el = {"from": [off[0], off[1], off[2]], "to": [off[0] + 16, off[1] + 16, off[2] + 16],
          "faces": {f: {"uv": [0, 0, 16, 16]} for f in ER.FACES}}
    return ER.triangles({"elements": [el]}, (16, 16))


def _host_tex(host="stone"):
    from forge.pixel.preview import vanilla
    img = vanilla(host)
    return ER.tex_array(img) if img is not None else (120, 120, 124)


def view(info, face="floor", facing="north", yaw=35, pitch=28, size=(170, 170), host="stone", span=0):
    """span: casas de hospedeiro para cada lado no plano de apoio (1 = 3x3, para as peças grandes)."""
    M = orient_matrix(face, facing)
    t = ER.tex_array(info["tex"])
    items = [(ER.triangles(info["model"], (t.shape[1], t.shape[0]), M), t, "block"),
             ]
    off = host_offset(face, facing)
    flat = [i for i in range(3) if off[i] == 0]               # os dois eixos do plano de apoio
    tex = _host_tex(host)
    for du in range(-span, span + 1):
        for dv in range(-span, span + 1):
            o = list(off)
            o[flat[0]] += 16 * du
            o[flat[1]] += 16 * dv
            items.append((_host_tris(o), tex, "block"))
    pts = np.concatenate([P for P, *_ in items[0][0]] + [np.array([[0, 0, 0], [16, 16, 16]], float)])
    cam = ER.fit(pts, yaw, pitch, size, margin=0.8)
    return ER.draw(items, cam, bg=(46, 44, 54))


def card(name, built, title=None, host="stone", faces=FACES, span=0):
    """Folha de conferência: estágios × arranjos sobre o hospedeiro; o maduro nas faces permitidas; e um
    close maior do arranjo 0 maduro de dois lados."""
    models = built["models"]
    n_arr, stages = len(built["weights"]), built["stages"]
    rows = []
    for s in range(stages):
        label = f"estágio {s}" + (" (maduro, colhe)" if s == stages - 1 else "")
        rows.append(ER.hstack([ER.label(view(models[model_name(name, s, a)], host=host, span=span), f"{label}, arranjo {a}")
                               for a in range(n_arr)]))
    mature = models[model_name(name, stages - 1, 0)]
    ori = [("floor", "north", 35), ("wall", "north", 20), ("wall", "east", 70), ("ceiling", "north", 35)]
    rows.append(ER.hstack([ER.label(view(mature, f, fc, yaw=yaw, host=host, span=span), f"{f} {fc}")
                           for f, fc, yaw in ori if f in faces]))
    rows.append(ER.hstack([ER.label(view(mature, yaw=yaw, pitch=18, size=(300, 300), host=host, span=span), f"close {lbl}")
                           for yaw, lbl in ((35, "3/4"), (215, "trás"))]))
    head = ER.label(Image.new("RGB", (700, 2), (250, 248, 252)), f"{title or name} — {built['stats']}")
    return ER.vstack([head] + rows)
