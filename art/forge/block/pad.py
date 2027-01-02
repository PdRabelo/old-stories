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
        Nada passa de x, z = +-8: a vizinha treme. A beirada pode descer até y = -2: a água de baixo para em -1,8 e, sem
        isso, a folha paira.
        A caixa chamada `leaf` é o tampo (no item também) e só guarda de lado a face que cai na divisa do bloco (é o que tapa o vão contra
        tábua e pedra); as de dentro somem: feche a borda com a beirada.
    VEIN = dict(colors=[rgb do meio, rgb ao lado, ..., rgb da borda], glow=True)
        cor por distância à linha (a k=1: 1 texel por passo). len(colors) = meia largura em texels.
        Ou vein(name) -> imagem 32x32 RGBA, para desenhar à mão: o bloco ocupa os texels 8 a 23, norte em cima.
    rib(name) -> imagem 32x32 RGBA (opcional): a costela do avesso, no mesmo caminho da nervura, sem luz. Vai sob a folha,
        em y = META["under"].
    icon(m)   o item: uma folha inteira em miniatura, no mesmo Model.

layout(raio, corte) dá as casas de uma folha redonda com as nervuras: a prévia do cartão usa, e o mundo tem que
montar pela mesma regra (cada nervura muda de direção no máximo 45 graus de uma casa para a outra).
"""
from __future__ import annotations

import json
import math
import random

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
ICON_PITCH = 52                  # de quanto o item é visto de cima no inventário
WATER_Y = -1.78                  # a face da água do bloco de baixo, px
DEEPEST = -2.0                   # até onde a beirada desce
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
    """A nervura leva o nome no fim: textura que acaba em _n ou _s é mapa de relevo para os shaders, e some do atlas."""
    return f"{name}_{key[5:]}_vein" if key.startswith("vein_") else f"{name}_{key}"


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


def vein_image(mod, vname, under=False):
    if under:
        img = mod.rib(vname).convert("RGBA")
    elif hasattr(mod, "vein"):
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


def _vein_model(mname, meta, glow, img, rib=False):
    """Faixas da nervura por cima da folha. Com costela, a imagem é 32x64 e há uma chapa sem luz embaixo."""
    from .pieces import tex_ref
    y = float(meta.get("height", 1.5)) + VEIN_LIFT
    lo, hi = -SPILL, 16 + SPILL
    h = 2 if rib else 1
    u0, u1 = (8 - SPILL) / 2.0, (24 + SPILL) / 2.0
    # Limita a luz aos texels da nervura. A face transparente também se sobrepunha às folhas vizinhas.
    els = []
    alpha = np.asarray(img)[8:24, 8:24, 3] != 0
    for z, row in enumerate(alpha):
        edges = np.flatnonzero(np.diff(np.r_[False, row, False]))
        for x0, x1 in zip(edges[::2], edges[1::2]):
            el = {"from": [int(x0), y, z], "to": [int(x1), y, z + 1],
                  "faces": {"up": {"uv": [(x0 + 8) / 2, (z + 8) / (2 * h),
                                          (x1 + 8) / 2, (z + 9) / (2 * h)], "texture": "#0"}}}
            if glow:
                n = int(meta.get("vein_glow", 15))          # com 15 o shader trata a nervura como lâmpada e ela estoura no sol; abaixo disso ela só não apaga de noite
                el["neoforge_data"] = {"block_light": n, "sky_light": 15 if n == 15 else 0}
            els.append(el)
    if rib:                                   # a face de baixo lê o v ao contrário
        y = float(meta.get("under", 0)) - VEIN_LIFT
        els.append({"name": "rib", "from": [lo, y, lo], "to": [hi, y, hi],
                    "faces": {"down": {"uv": [u0, 8 + u1 / 2, u1, 8 + u0 / 2], "texture": "#0"}}})
    t = tex_ref(mname)
    return {"parent": "minecraft:block/block", "render_type": "minecraft:cutout", "ambientocclusion": False,
            "textures": {"0": t, "particle": t}, "elements": els}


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
        for el in info["model"]["elements"]:
            if el.get("name") == "leaf":
                (x0, _, z0), (x1, _, z1) = el["from"], el["to"]        # de lado só fica a face na divisa do bloco: contra uma tábua, sem ela, via-se a água por baixo da folha
                divisa = {"west": x0 <= 0, "east": x1 >= 16, "north": z0 <= 0, "south": z1 >= 16}
                el["faces"] = {f: d for f, d in el["faces"].items() if divisa.get(f, True)}
        errors.extend(e for e in info["errors"] if "coplanares" not in e)        # refeito já sem os lados do tampo
        errors.extend(f"{mn}: faces coplanares sobrepostas {q} (z-fighting)"
                      for q in PC.coplanar(info["model"]["elements"]))
        els = info["model"]["elements"]
        wet = min(e["from"][1] for e in els) >= DEEPEST and max(e["to"][1] for e in els) <= 16
        warnings.extend(w for w in info["warnings"] if not (wet and "sai do bloco" in w))   # em x e z, o QA abaixo acusa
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
    rib = hasattr(mod, "rib")
    for vn in VEINS:
        img = vein_image(mod, vn)
        if rib:
            both = Image.new("RGBA", (32, 64))
            both.paste(img, (0, 0))
            both.paste(vein_image(mod, vn, under=True), (0, 32))
            img = both
        mn = model_name(name, f"vein_{vn}")
        mj = _vein_model(mn, meta, glow, img, rib)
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
    # peça rasa: a vista padrão de bloco (30 graus) a mostraria quase de perfil
    return {"parent": f"oldstories:block/piece/{model_name(name, 'icon')}",
            "display": {"gui": {"rotation": [ICON_PITCH, 225, 0], "translation": [0, 3.5, 0], "scale": [0.72] * 3}}}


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
    while True:                                              # bico de um bloco só, no corte ou na beira: fora
        nubs = [c for c in cells if sum((c[0] + dx, c[1] + dz) in cells for dx, dz in DIRS8[::2]) < 2]
        if not nubs:
            break
        for c in nubs:
            del cells[c]
    cells[(0, 0)] = "hub"

    def ray(start, d0, ang, stop):
        """Casas a partir de start, saindo na direção d0 e tendendo ao ângulo ang."""
        path, (x, z), d = [], start, d0
        ox, oz = start                                       # a reta sai da forquilha: mirada no miolo, o ramo fazia um S
        while True:
            dx, dz = DIRS8[d]
            if dx and dz and not ((x + dx, z) in cells and (x, z + dz) in cells):
                break                                        # passaria por cima da beirada do canto de dentro
            x, z = x + DIRS8[d][0], z + DIRS8[d][1]
            if (x, z) not in cells or cells[(x, z)] != "none" or math.hypot(x, z) > stop:
                break
            path.append(((x, z), (d + 4) % 8))
            tx, tz = math.cos(ang), math.sin(ang)
            best = min(((d + s) % 8 for s in (0, -1, 1)),
                       key=lambda q: abs((x + DIRS8[q][0] - ox) * tz - (z + DIRS8[q][1] - oz) * tx) + 0.01 * ((q - d) % 8 != 0))
            d = best
        if start != (0, 0) and len(path) < 2:                # toco de ramo, não
            return []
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
        if ray(p, side, math.atan2(DIRS8[i][1], DIRS8[i][0]) + math.radians(28), r - 1.2):
            cells[p] = "fork_" + ("n", "ne", "e", "se", "s", "sw", "w", "nw")[i]
    return cells


def _put(sc, built, pos, cells, cell):
    x, z = cell
    here = lambda dx, dz: (x + dx, z + dz) in cells
    v = random.Random(x * 7919 + z).choices(range(built["nv"]), built["weights"])[0]          # o jogo também sorteia por posição e peso
    for sx, sz in QUARTERS:
        i = built["models"][quarter_key(sx, sz, not here(sx, 0), not here(0, sz),
                                        v)]
        sc.model(i["model"], i["tex"], pos)
    if cells[cell] != "none":
        i = built["models"][f"vein_{cells[cell]}"]
        sc.model(i["model"], i["tex"], pos)


WATER = Image.new("RGBA", (16, 16), (52, 92, 110, 255))


def _water():
    return {"elements": [{"from": [0, WATER_Y, 0], "to": [16, WATER_Y, 16],
                          "faces": {"up": {"uv": [0, 0, 16, 16], "texture": "#0"}}}]}


def scene(built, cells, water=2):
    """A folha na água (water: casas de água em volta; None: sem água, para ver o avesso)."""
    sc = S.Scene()
    if water is not None:
        k = max(max(abs(x), abs(z)) for x, z in cells) + water
        for x in range(-k, k + 1):
            for z in range(-k, k + 1):
                sc.model(_water(), WATER, (x, 0, z))
    for c in cells:
        _put(sc, built, (c[0], 0, c[1]), cells, c)
    return sc


def persp(sc, eye, target, size=(850, 380), fov=60, bg=S.SKY, dim=1.0, ssaa=2):
    """Como Scene.render_persp, com perspectiva correta por texel e recorte no plano do olho: numa chapa de um bloco
    inteiro vista rente, a outra dobra a textura e a nervura (0,15 px acima) some atrás da folha."""
    W, H = size[0] * ssaa, size[1] * ssaa
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    img = np.zeros((H, W, 3))
    img[:] = bg
    zb = np.zeros((H, W))                                    # 1/profundidade: maior = mais perto
    eyep = np.asarray(eye, float) * 16
    solid, glass = sc.items()
    V = S.look_at(eyep, np.asarray(target, float) * 16)
    for tris, tex, light in solid + glass:
        th, tw = tex.shape[:2]
        for P, UV, n, _, glow, face in tris:
            if (eyep - P[0]) @ n <= 0:                       # o jogo não desenha o verso de uma face
                continue
            Q = np.c_[(np.c_[P, np.ones(4)] @ V.T)[:, :3], UV]
            poly = []
            for a, b in zip(Q, np.roll(Q, -1, 0)):
                ia, ib = a[2] < -1, b[2] < -1
                if ia:
                    poly.append(a)
                if ia != ib:
                    poly.append(a + (b - a) * ((-1 - a[2]) / (b[2] - a[2])))
            if len(poly) < 3:
                continue
            Q = np.array(poly)
            w = -1 / Q[:, 2]
            sx, sy = W / 2 + f * Q[:, 0] * w, H / 2 - f * Q[:, 1] * w
            A = np.c_[w, Q[:, 3] * w, Q[:, 4] * w]
            lit = ER.light_of(n, light, glow, face) * (1.0 if glow else dim)
            for i in range(1, len(Q) - 1):
                t = [0, i, i + 1]
                x, y = sx[t], sy[t]
                x0, x1 = int(max(0, x.min())), int(min(W - 1, x.max() + 1))
                y0, y1 = int(max(0, y.min())), int(min(H - 1, y.max() + 1))
                den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
                if x0 > x1 or y0 > y1 or abs(den) < 1e-9:
                    continue
                X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                a = ((y[1] - y[2]) * (X - x[2]) + (x[2] - x[1]) * (Y - y[2])) / den
                b = ((y[2] - y[0]) * (X - x[2]) + (x[0] - x[2]) * (Y - y[2])) / den
                c = 1 - a - b
                d, u, v = (a * A[0, j] + b * A[i, j] + c * A[i + 1, j] for j in range(3))
                sub = zb[y0:y1 + 1, x0:x1 + 1]
                ok = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (d > sub)
                if not ok.any():
                    continue
                dd = np.where(ok, d, 1)
                iu = np.clip(np.where(ok, u, 0) / dd, 0, tw - 1).astype(int)
                iv = np.clip(np.where(ok, v, 0) / dd, 0, th - 1).astype(int)
                px = tex[iv, iu]
                ok &= px[..., 3] > 127
                sub[ok] = d[ok]
                img[y0:y1 + 1, x0:x1 + 1][ok] = px[..., :3][ok] * lit
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return out.resize(size, Image.LANCZOS) if ssaa > 1 else out


def card(name, built, meta):
    rows = [ER.label(Image.new("RGB", (720, 2), (250, 248, 252)), f"{meta.get('name', name)}: {built['stats']}")]
    row = []
    for key in ("ne_full", "ne_edge_x", "ne_edge_z", "ne_corner", "icon"):
        i = built["models"][key]
        sc = S.Scene().model(i["model"], i["tex"], (0, 0, 0))
        view = dict(yaw=45, pitch=ICON_PITCH) if key == "icon" else dict(yaw=35, pitch=35)
        row.append(ER.label(sc.render_fit(**view, size=(170, 150)), key))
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
    rows.append(ER.label(persp(big, (-4.5, 1.7, 9.5), (1, 0.2, -2)), "da margem, na altura dos olhos"))
    return ER.vstack(rows)
