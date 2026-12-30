"""Folha fina que emenda na horizontal e em que se pisa (`pad`): o nenúfar do tamanho de uma praça.

No jogo é o PadBlock (block/PadBlock.java): o bloco sabe onde a folha continua (north, east, south, west) e que
nervura passa por cima (vein). O blockstate é um multipart, em duas camadas:

  a folha   cortada em 4 quartos de 8x8. Cada quarto olha os dois vizinhos dele e é um de quatro desenhos: cheio,
            beirada em X, beirada em Z ou canto (os dois lados abertos: aqui a folha arredonda). Assim um disco de
            blocos não fica com a borda em escada.
  a nervura uma chapa pintada 0,15 px acima da folha, que vai do meio do bloco a um ou dois dos 8 lados e cantos.
            Linhas em qualquer direção emendam, também na diagonal.

O arquivo do bloco define:
    META = dict(kind="pad", name, name_en, sound, height=1.5,     # a altura em que se pisa, px
                light=0, light_vein=10,                           # luz da folha e de onde passa nervura
                variants=1, weights=[...])                        # arranjos da folha, sorteados por posição
    leaf(m, sx, sz, open_x, open_z, variant)
        desenha UM quarto com o Model das peças (px do bloco, origem no centro do chão, x e z de -8 a 8).
        sx, sz = -1 ou 1: o quarto ocupa x de 0 a 8*sx e z de 0 a 8*sz. sx=1 é leste, sz=-1 é norte.
        open_x: a folha acaba no lado x = 8*sx (sobe a beirada ali); open_z: idem em z = 8*sz.
        open_x e open_z: o canto de fora, que se arredonda.
        Pinte por posição (c["wx"], c["wz"]), com período de 16 px, para os quartos e os blocos emendarem. O tampo é
        plano em y = META["height"]; a beirada pode passar disso para cima, e o avesso se vê de dentro da água.
        Nada passa de x, z = +-8: a vizinha treme.
    VEIN = dict(colors=[rgb do meio, rgb ao lado, ..., rgb da borda], glow=True)
        cor por distância à linha (a k=1: 1 texel por passo). len(colors) = meia largura em texels.
        Ou vein(name) -> imagem 32x32 RGBA, para desenhar à mão: o bloco ocupa os texels 8 a 23, norte em cima.
    icon(m)   o item: uma folha inteira em miniatura, no mesmo Model.

layout(raio, corte) dá as casas de uma folha redonda com as nervuras: a prévia do cartão usa, e o mundo tem que
montar pela mesma regra (cada nervura muda de direção no máximo 45 graus de uma casa para a outra).
"""
from __future__ import annotations

import json
import math

import numpy as np
from PIL import Image

from forge import elements as E
from forge import elements_render as ER

from . import scene as S

# as 8 direções, 0 = norte, sentido horário: (dx, dz)
DIRS8 = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))
VEINS = {"n_s": (0, 4), "ne_sw": (1, 5), "e_w": (2, 6), "se_nw": (3, 7),
         "n_se": (0, 3), "ne_s": (1, 4), "e_sw": (2, 5), "se_w": (3, 6), "s_nw": (4, 7), "n_sw": (0, 5),
         "ne_w": (1, 6), "e_nw": (2, 7),
         "n": (0,), "ne": (1,), "e": (2,), "se": (3,), "s": (4,), "sw": (5,), "w": (6,), "nw": (7,),
         "hub": tuple(range(8)),
         # forquilha: a linha segue para d e solta um ramo 45 graus à direita
         **{f"fork_{n}": ((d + 4) % 8, d, (d + 1) % 8)
            for d, n in enumerate(("n", "ne", "e", "se", "s", "sw", "w", "nw"))}}
QUARTERS = [(sx, sz) for sz in (-1, 1) for sx in (-1, 1)]
VEIN_LIFT = 0.15
SPILL = 2                        # px que a nervura diagonal invade a vizinha: sem isso ela afina no canto


def vein_name(a, b=None):
    want = {a} if b is None else {a, b}
    for n, d in VEINS.items():
        if set(d) == want:
            return n
    raise ValueError(f"nervura {a}, {b}: só linhas retas ou com 45 graus de curva")


def quarter_key(sx, sz, ox, oz, v=0):
    side = ("n" if sz < 0 else "s") + ("w" if sx < 0 else "e")
    kind = {(0, 0): "full", (1, 0): "edge_x", (0, 1): "edge_z", (1, 1): "corner"}[(int(ox), int(oz))]
    return f"{side}_{kind}" + (f"_v{v}" if v else "")


def model_name(name, key):
    return f"{name}_{key}"


def _distance(dirs):
    """Distância de cada texel (32x32, bloco nos texels 8..23) à nervura, em texels."""
    g = np.arange(32) - 15.5
    X, Z = np.meshgrid(g, g)
    d = np.full((32, 32), 99.0)
    for i in dirs:
        dx, dz = DIRS8[i]
        ex, ez = dx * 12.0, dz * 12.0
        t = np.clip((X * ex + Z * ez) / (ex * ex + ez * ez), 0, 1)
        d = np.minimum(d, np.hypot(X - t * ex, Z - t * ez))
    return d, X, Z


def vein_image(mod, vname):
    if hasattr(mod, "vein"):
        img = mod.vein(vname).convert("RGBA")
    else:
        cols = [tuple(c) for c in mod.VEIN["colors"]]
        dirs = VEINS[vname]
        d, X, Z = _distance(dirs)
        half = np.full((32, 32), float(len(cols)))
        if len(dirs) == 1:                                    # a ponta: afina até sumir no meio do bloco
            dx, dz = DIRS8[dirs[0]]
            along = (X * dx + Z * dz) / math.hypot(dx, dz)
            half = np.clip(len(cols) * (along + 1.5) / 6.0, 0, len(cols))
        a = np.zeros((32, 32, 4), np.uint8)
        on = d < half
        idx = np.clip(np.floor(d).astype(int), 0, len(cols) - 1)
        a[on, :3] = np.array(cols, np.uint8)[idx[on]]
        a[on, 3] = 255
        img = Image.fromarray(a, "RGBA")
    a = np.array(img)
    n, f = 8 - SPILL, 24 + SPILL
    keep = np.zeros((32, 32), bool)
    keep[8:24, 8:24] = True
    for i in VEINS[vname]:                                    # só a diagonal invade, e só no canto dela
        dx, dz = DIRS8[i]
        if dx and dz:
            keep[slice(n, 8 + SPILL) if dz < 0 else slice(24 - SPILL, f),
                 slice(n, 8 + SPILL) if dx < 0 else slice(24 - SPILL, f)] = True
    a[~keep] = 0
    return Image.fromarray(a, "RGBA")


def _vein_model(mname, meta, glow):
    """Uma chapa sem espessura, com o de cima e o avesso. UV 0..16 sobre a imagem 32x32."""
    from .pieces import tex_ref
    y = float(meta.get("height", 1.5)) + VEIN_LIFT
    lo, hi = -SPILL, 16 + SPILL
    u0, u1 = (8 - SPILL) / 2.0, (24 + SPILL) / 2.0
    el = {"name": "vein", "from": [lo, y, lo], "to": [hi, y, hi],
          "faces": {"up": {"uv": [u0, u0, u1, u1], "texture": "#0"}}}
    if glow:
        el["neoforge_data"] = {"block_light": 15, "sky_light": 15}
    t = tex_ref(mname)
    return {"parent": "minecraft:block/block", "render_type": "minecraft:cutout", "ambientocclusion": False,
            "textures": {"0": t, "particle": t}, "elements": [el]}


def build(name, mod):
    from . import pieces as PC
    meta = mod.META
    nv = int(meta.get("variants", 1))
    weights = list(meta.get("weights", [1] * nv))
    if len(weights) != nv:
        raise SystemExit(f"{name}: weights precisa de {nv} pesos")
    h = float(meta.get("height", 1.5))
    models, errors, warnings = {}, [], []

    def export(key, draw):
        mn = model_name(name, key)

        def one(phase):
            m = PC._new_model(mn, int(meta.get("k", 1)), int(meta.get("texture", 64)))
            m.phase = phase
            draw(m)
            return m
        info = PC._export(mn, one, meta, "shape", "floor")
        models[key] = info
        errors.extend(info["errors"])
        warnings.extend(info["warnings"])
        return info

    for v in range(nv):
        for sx, sz in QUARTERS:
            for ox in (False, True):
                for oz in (False, True):
                    key = quarter_key(sx, sz, ox, oz, v)
                    info = export(key, lambda m: mod.leaf(m, sx, sz, ox, oz, v))
                    lo_x, hi_x = (0, 8) if sx < 0 else (8, 16)
                    lo_z, hi_z = (0, 8) if sz < 0 else (8, 16)
                    for el in info["model"]["elements"]:
                        a, b = el["from"], el["to"]
                        if el.get("rotation"):
                            continue
                        if a[0] < lo_x - 1e-3 or b[0] > hi_x + 1e-3 or a[2] < lo_z - 1e-3 or b[2] > hi_z + 1e-3:
                            errors.append(f"{key}/{el.get('name')}: sai do quarto ({a} .. {b})")
    glow = bool(getattr(mod, "VEIN", {}).get("glow", True))
    for vn in VEINS:
        img = vein_image(mod, vn)
        mn = model_name(name, f"vein_{vn}")
        mj = _vein_model(mn, meta, glow)
        e2, w2 = E.check(mj, img.size, atlas="block")
        errors += e2
        models[f"vein_{vn}"] = dict(model=mj, tex=img, strip=None, mcmeta=None)
    export("icon", mod.icon)
    n_el = sum(len(i["model"]["elements"]) for i in models.values())
    top = max(len(models[quarter_key(sx, sz, True, True)]["model"]["elements"]) for sx, sz in QUARTERS)
    stats = f"{len(models)} modelos, {n_el} elementos (canto: {top}), tampo em y = {h:g}"
    shapes = {"pad": [[[0, 0, 0, 16, h, 16]]]}
    return dict(models=models, shapes=shapes, weights=weights, errors=errors, warnings=sorted(set(warnings)),
                stats=stats, kind="pad", name=name, nv=nv)


def blockstate(name, meta, built):
    def ref(key):
        return {"model": f"oldstories:block/piece/{model_name(name, key)}"}
    parts = []
    for sx, sz in QUARTERS:
        px, pz = ("east" if sx > 0 else "west"), ("south" if sz > 0 else "north")
        for ox in (False, True):
            for oz in (False, True):
                lst = []
                for v in range(built["nv"]):
                    e = ref(quarter_key(sx, sz, ox, oz, v))
                    if built["weights"][v] != 1:
                        e["weight"] = int(built["weights"][v])
                    lst.append(e)
                parts.append({"when": {px: str(not ox).lower(), pz: str(not oz).lower()},
                              "apply": lst if len(lst) > 1 else lst[0]})
    for vn in VEINS:
        parts.append({"when": {"vein": vn}, "apply": ref(f"vein_{vn}")})
    return {"multipart": parts}


def item_model(name, meta, built):
    return {"parent": f"oldstories:block/piece/{model_name(name, 'icon')}"}


def definition_extra(meta, built):
    # weights fica [1]: a forma é a mesma em todos os arranjos
    return {"collision": True, "shapes": built["shapes"], "weights": [1],
            "light_vein": int(meta.get("light_vein", meta.get("light", 0))),
            "state_default": dict(north=False, east=False, south=False, west=False, vein="none")}


# ============================================================================ a folha montada

def layout(radius, cut=None):
    """{(x, z): nervura ou "none"}: um disco com o corte em V (graus, 0 = leste, sentido horário visto de cima)."""
    r = float(radius)
    k = int(math.ceil(r)) + 1
    cutr = None if cut is None else math.radians(cut)
    cells = {}
    for x in range(-k, k + 1):
        for z in range(-k, k + 1):
            d, a = math.hypot(x, z), math.atan2(z, x)
            beira = r * (1 + 0.035 * math.sin(6 * a + (cutr or 0)))
            if d > beira:
                continue
            if cutr is not None and d > 1.5:
                da = abs((a - cutr + math.pi) % (2 * math.pi) - math.pi)
                if da * d < 0.35 + 0.17 * d:
                    continue
            cells[(x, z)] = "none"
    if r < 2:
        return cells
    cells[(0, 0)] = "hub"

    def ray(start, d0, ang, stop):
        """Casas a partir de start, saindo na direção d0 e tendendo ao ângulo ang."""
        path, (x, z), d = [], start, d0
        fx, fz = float(x), float(z)
        while True:
            x, z = x + DIRS8[d][0], z + DIRS8[d][1]
            if (x, z) not in cells or cells[(x, z)] != "none" or math.hypot(x, z) > stop:
                break
            path.append(((x, z), (d + 4) % 8))
            tx, tz = math.cos(ang), math.sin(ang)
            t = x * tx + z * tz + 1.0
            best = min(((d + s) % 8 for s in (0, -1, 1)),
                       key=lambda q: abs((x + DIRS8[q][0]) * tz - (z + DIRS8[q][1]) * tx) + 0.01 * ((q - d) % 8 != 0))
            d = best
        for i, (p, came) in enumerate(path):
            if i + 1 < len(path):
                nx, nz = path[i + 1][0]
                out = DIRS8.index((nx - p[0], nz - p[1]))
                cells[p] = vein_name(came, out)
            else:
                cells[p] = vein_name(came)
        return path

    forks = []
    for i in range(8):
        dx, dz = DIRS8[i]
        mains = ray((0, 0), i, math.atan2(dz, dx), r - 1.2)
        if r < 5:
            continue
        for p, _ in mains:                                   # a forquilha: o ramo enche o vão até a próxima
            if math.hypot(*p) >= r * 0.36:
                forks.append((p, i))
                break
    for p, i in forks:
        side = (i + 1) % 8
        if ray(p, side, math.atan2(DIRS8[i][1], DIRS8[i][0]) + math.pi / 8, r - 1.2):
            cells[p] = "fork_" + ("n", "ne", "e", "se", "s", "sw", "w", "nw")[i]
    return cells


def _put(sc, built, pos, cells, cell):
    x, z = cell
    here = lambda dx, dz: (x + dx, z + dz) in cells
    for sx, sz in QUARTERS:
        i = built["models"][quarter_key(sx, sz, not here(sx, 0), not here(0, sz),
                                        (x * 7 + z * 13) % built["nv"])]
        sc.model(i["model"], i["tex"], pos)
    if cells[cell] != "none":
        i = built["models"][f"vein_{cells[cell]}"]
        sc.model(i["model"], i["tex"], pos)


WATER = Image.new("RGBA", (16, 16), (52, 92, 110, 255))


def scene(built, cells, water=2):
    sc = S.Scene()
    k = max(max(abs(x), abs(z)) for x, z in cells) + water
    for x in range(-k, k + 1):
        for z in range(-k, k + 1):
            sc.cube((x, -1, z), WATER)
    for c in cells:
        _put(sc, built, (c[0], 0, c[1]), cells, c)
    return sc


def card(name, built, meta):
    rows = [ER.label(Image.new("RGB", (720, 2), (250, 248, 252)), f"{meta.get('name', name)}: {built['stats']}")]
    row = []
    for key in ("ne_full", "ne_edge_x", "ne_edge_z", "ne_corner", "icon"):
        i = built["models"][key]
        sc = S.Scene().model(i["model"], i["tex"], (0, 0, 0))
        row.append(ER.label(sc.render_fit(yaw=35, pitch=35, size=(170, 150)), key))
    rows.append(ER.hstack(row))
    one = scene(built, {(0, 0): "none"}, 1)
    small = scene(built, layout(2.5, None), 1)
    big = scene(built, layout(7, 70), 1)
    rows.append(ER.hstack([
        ER.label(one.render_fit(yaw=35, pitch=35, size=(230, 220)), "um bloco só"),
        ER.label(small.render_fit(yaw=20, pitch=40, size=(300, 220)), "raio 2,5"),
        ER.label(big.render_scale(57, yaw=20, pitch=30, size=(340, 220), center=(60, 2, 60)), "a beirada, a 6 blocos")]))
    rows.append(ER.hstack([
        ER.label(big.render_fit(yaw=0, pitch=90, size=(420, 420), margin=0.98), "raio 7, de cima"),
        ER.label(big.render_fit(yaw=25, pitch=28, size=(420, 420), bg=S.NIGHT, dim=0.3), "de noite")]))
    rows.append(ER.label(big.render_persp((-4.5, 1.7, 9.5), (1, 0.2, -2), size=(850, 380)), "da margem, na altura dos olhos"))
    return ER.vstack(rows)
