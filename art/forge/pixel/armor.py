"""Armadura vestida (META kind="armor", docs/REFINO.md 6.3): o modelo 3D no corpo do jogador, feito com o Model dos mobs.

O arquivo do item dá `build()` (o ícone, como em qualquer item) e `worn()`, que devolve o Model criado por `suit(id, slot)`.
Cada caixa vai no osso da parte do corpo que ela segue; o jogo encaixa o osso na parte já animada (andar, golpe, agachar, 1ª pessoa).

    python -m forge.pixel build <id>        ícone + out/pixel/armor/<id>_card.png (o jogador de referência em várias poses) + QA
    python -m forge.pixel conjunto <nome>   as peças com o mesmo META set="<nome>" juntas no corpo: out/pixel/armor/conjunto_<nome>.png
    python -m forge.pixel install <id>      geo/armor/<id>.geo.json, textures/armor/<id>.png, o ícone e o registro

Espaço de autoria, em pixels do modelo: +Y para cima, o jogador olha para -Z, +X é o lado DIREITO dele, pés em y = 0.

        cabeça  x -4..4   y 24..32  z -4..4        osso head   (pivô 0, 24, 0)
        tronco  x -4..4   y 12..24  z -2..2        osso body   (pivô 0, 24, 0)
        braço   x  4..8   y 12..24  z -2..2        osso rarm   (pivô 5, 22, 0); o esquerdo é o espelho (larm)
        perna   x  0..4   y  0..12  z -2..2        osso rleg e rboot (pivô 2, 12, 0); o esquerdo é o espelho (lleg, lboot)

A roupa da skin (segunda camada) sobra 0,25 px, e 0,5 na cabeça: a primeira camada da armadura fica a 0,5 do corpo (1 na cabeça).
Braço fino (skin estreita) tem x 4..7: manga fechada embaixo, sem depender da largura."""
from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from .. import render as R
from ..core import Model
from . import preview

OUT = Path(__file__).resolve().parents[1] / "out" / "pixel" / "armor"
# o nome do osso que o GeoArmorRenderer procura, e o pivô dele
BONES = {"head": ("armorHead", (0, 24, 0)), "body": ("armorBody", (0, 24, 0)), "rarm": ("armorRightArm", (5, 22, 0)),
         "larm": ("armorLeftArm", (-5, 22, 0)), "rleg": ("armorRightLeg", (2, 12, 0)), "lleg": ("armorLeftLeg", (-2, 12, 0)),
         "rboot": ("armorRightBoot", (2, 12, 0)), "lboot": ("armorLeftBoot", (-2, 12, 0))}
SLOTS = {"head": ("head",), "chest": ("body", "rarm", "larm"), "legs": ("rleg", "lleg"), "feet": ("rboot", "lboot")}
MAX_CUBES = 90


class Suit(Model):
    """O Model de uma peça vestida. put(parte, nome, x, y, z, tinta): a caixa em pares (de, até)."""

    def put(self, part, name, x, y, z, paint, **kw):
        return self.box(BONES[part][0], name, (x[0], y[0], z[0]), (x[1], y[1], z[1]), paint, **kw)


def suit(ident, slot, texture=128, k=2):
    m = Suit(ident, texture=texture, k=k, color="free")
    m.slot = slot
    for part in SLOTS[slot]:
        m.bone(BONES[part][0], pivot=BONES[part][1])
    return m


# ------------------------------------------------------------------------------------------------ o arquivo do jogo

def game_geo(geo: dict, k: int) -> dict:
    """A mesma peça em pixels do jogador: a geometria da forja dividida por k e o UV face a face (o UV em caixa da GeckoLib
    arredonda o tamanho para baixo e perderia as meias medidas)."""
    d = geo["minecraft:geometry"][0]
    src = R.Geo(geo)
    bones = []
    down = lambda v: [round(x / k, 4) for x in v]
    for b in d["bones"]:
        out = {"name": b["name"], "pivot": down(b["pivot"])}
        cubes = []
        for c, got in zip(b.get("cubes", []), src.bones[b["name"]]["cubes"]):
            u, v = got["uv"]
            w, h, t = (math.floor(x) for x in got["size"])
            uv = {"west": (u + t + w, v + t, t, h), "east": (u, v + t, t, h), "north": (u + t, v + t, w, h),
                  "south": (u + t + w + t, v + t, w, h), "up": (u + t, v, w, t), "down": (u + t + w, v + t, w, -t)}
            cube = {"origin": down(c["origin"]), "size": down(c["size"]),
                    "uv": {f: {"uv": [r[0], r[1]], "uv_size": [r[2], r[3]]} for f, r in uv.items()}}
            if "rotation" in c:
                cube["pivot"], cube["rotation"] = down(c["pivot"]), c["rotation"]
            if "inflate" in c:
                cube["inflate"] = round(c["inflate"] / k, 4)
            cubes.append(cube)
        if cubes:
            out["cubes"] = cubes
        bones.append(out)
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": d["description"]["identifier"], "texture_width": src.tw, "texture_height": src.th,
        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]}


# ------------------------------------------------------------------------------------------------ o jogador de referência

def _skin():
    jar = next((preview.REPO / "build/moddev/artifacts").glob("neoforge-*-client-extra-aka-minecraft-resources.jar"), None)
    if jar is None:
        return Image.new("RGBA", (64, 64), (196, 150, 120, 255))
    with zipfile.ZipFile(jar) as z, z.open("assets/minecraft/textures/entity/player/wide/steve.png") as f:
        return Image.open(f).convert("RGBA").copy()


def player():
    """O corpo do jogador do jogo, com a roupa da skin, nos mesmos ossos da armadura."""
    parts = [("head", (-4, 24, -4), (8, 8, 8), (0, 0), (32, 0), 0.5), ("body", (-4, 12, -2), (8, 12, 4), (16, 16), (16, 32), 0.25),
             ("rarm", (4, 12, -2), (4, 12, 4), (40, 16), (40, 32), 0.25), ("larm", (-8, 12, -2), (4, 12, 4), (32, 48), (48, 48), 0.25),
             ("rleg", (-0.1, 0, -2), (4, 12, 4), (0, 16), (0, 32), 0.25), ("lleg", (-3.9, 0, -2), (4, 12, 4), (16, 48), (0, 48), 0.25)]
    bones = []
    for part, o, s, uv, over, grow in parts:
        name, p = BONES[part]
        box = {"origin": [-(o[0] + s[0]), o[1], o[2]], "size": list(s)}
        bones.append({"name": name, "pivot": [-p[0], p[1], p[2]],
                      "cubes": [dict(box, uv=list(uv)), dict(box, uv=list(over), inflate=grow)]})
    return R.Geo({"minecraft:geometry": [{"description": {"texture_width": 64, "texture_height": 64}, "bones": bones}]})


def pose(**parts):
    """parte=(rx, ry, rz[, (x, y, z)]) em graus da forja (+rx: o pé ou a mão vai para a frente)."""
    out = {}
    for part, v in parts.items():
        move = np.array(v[3], float) if len(v) > 3 else np.zeros(3)
        for p in {"rleg": ("rleg", "rboot"), "lleg": ("lleg", "lboot")}.get(part, (part,)):
            out[BONES[p][0]] = (np.array([-v[0], -v[1], v[2]], float), move * [-1, 1, 1], np.ones(3))
    return out


REST = pose(rarm=(0, 0, 3), larm=(0, 0, -3))
WALK = pose(rarm=(-38, 0, 3), larm=(38, 0, -3), rleg=(40, 0, 0), lleg=(-40, 0, 0))
RUN = pose(rarm=(62, 0, 4), larm=(-62, 0, -4), rleg=(-66, 0, 0), lleg=(66, 0, 0))
SWING = pose(body=(0, 18, 0), rarm=(118, -24, 8), larm=(30, 10, -14), head=(0, 0, 0))
SNEAK = pose(body=(-28.6, 0, 0, (0, -3.2, 0)), head=(0, 0, 0, (0, -4.2, 0)), rarm=(-22.9, 0, 3, (0, -3.2, 0)),
             larm=(-22.9, 0, -3, (0, -3.2, 0)), rleg=(0, 0, 0, (0, 0, 4)), lleg=(0, 0, 0, (0, 0, 4)))
SHOTS = [("frente", 0, 8, REST), ("frente, 3/4", 35, 14, REST), ("costas", 180, 10, REST), ("costas, 3/4", 145, 14, REST),
         ("direita", 90, 8, REST), ("esquerda", -90, 8, REST), ("andando", -145, 16, WALK), ("correndo", 35, 12, RUN),
         ("golpe", 20, 12, SWING), ("golpe, costas", 160, 18, SWING), ("agachado", -40, 12, SNEAK), ("de cima", 150, 55, REST)]


def draw(pieces, at, yaw, pitch, size, scale, center, skin, body, alone=False, flat=False):
    """O jogador numa pose, com as peças [(geo, textura, k)] vestidas."""
    def over(img, zb, cam):
        for geo, tex, k in pieces:
            texa = np.asarray(tex.convert("RGBA"), float)
            th, tw = texa.shape[:2]
            for P, UV, n, _ in R.build_triangles(geo, {b: (r, p * k, s) for b, (r, p, s) in at.items()}):
                lit = 1.0 if flat else min(1.0, 0.4 + 0.6 * (max(0.0, n @ R._L0) + max(0.0, n @ R._L1)))

                def color(u, v, lit=lit, texa=texa, th=th, tw=tw):
                    t = texa[np.clip(np.floor(v - 1e-4), 0, th - 1).astype(int), np.clip(np.floor(u - 1e-4), 0, tw - 1).astype(int)]
                    return t[..., :3] * lit, t[..., 3] / 255.0
                R.raster_into(img, zb, cam.project(P / k), UV, color)
    return R.render(body, skin, at, R.Camera(yaw, pitch, scale, center, size), over=over, ground=not alone,
                    only=set() if alone else None, flat=flat)


def _overlaps(geo, k):
    """Faces de caixas retas do mesmo osso no mesmo plano, viradas para o mesmo lado e uma por cima da outra: tremem no jogo."""
    found = []
    for bone in geo.order:
        boxes = [(c["origin"] - c["inflate"], c["origin"] + c["size"] + c["inflate"], i)
                 for i, c in enumerate(geo.bones[bone]["cubes"]) if not c["rot"].any()]
        for n, (a0, a1, i) in enumerate(boxes):
            for b0, b1, j in boxes[n + 1:]:
                for ax in range(3):
                    o = [x for x in range(3) if x != ax]
                    w = [min(a1[x], b1[x]) - max(a0[x], b0[x]) for x in o]
                    if min(w) < 0.08 * k:
                        continue
                    for side, a, b in (("-", a0, b0), ("+", a1, b1)):
                        if abs(a[ax] - b[ax]) < 0.02 * k:
                            at = a[ax]
                            probe = [(max(a0[x], b0[x]) + min(a1[x], b1[x])) / 2 for x in range(3)]
                            probe[ax] = at + (0.01 if side == "+" else -0.01) * k
                            if any(all(c0[x] < probe[x] < c1[x] for x in range(3)) for c0, c1, m in boxes if m not in (i, j)):
                                continue                                           # o encontro está dentro de outra caixa
                            found.append((bone, i, j, side + "xyz"[ax]))
    return found


def build(name, mod, icon):
    """Grava out/pixel/armor/<id>.geo.json, .png e _card.png; devolve (erros, avisos, resumo)."""
    OUT.mkdir(parents=True, exist_ok=True)
    m = mod.worn()
    raw = m.geo_json()
    geo = R.Geo(raw)
    tex, _, _ = m.paint_texture(geo)
    (OUT / f"{name}.geo.json").write_text(json.dumps(game_geo(raw, m.k), indent=1) + "\n", encoding="utf-8")
    tex.save(OUT / f"{name}.png")
    errors, warnings = [], []
    if m.slot != mod.META["slot"]:
        errors.append(f"worn() é de {m.slot}, META diz {mod.META['slot']}")
    if len(m.cubes) > MAX_CUBES:
        warnings.append(f"{len(m.cubes)} caixas (> {MAX_CUBES}) no corpo de cada jogador à vista")
    names = {b: [c.name for c in m.cubes if c.bone == b] for b in geo.order}
    for bone, i, j, face in _overlaps(geo, m.k):
        errors.append(f"faces no mesmo plano: {names[bone][i]} e {names[bone][j]} ({face})")
    skin, body = _skin(), player()
    shots = [R.label(draw([(geo, tex, m.k)], at, yaw, pitch, (250, 330), 9.2, (0, 16, 0), skin, body), text)
             for text, yaw, pitch, at in SHOTS]
    far = [draw([(geo, tex, m.k)], at, yaw, pitch, (64, 84), 2.3, (0, 16, 0), skin, body) for _, yaw, pitch, at in SHOTS[:8]]
    strip = Image.new("RGB", (250 * 6, 90), (236, 233, 240))
    for i, im in enumerate(far):
        strip.paste(im, (10 + i * 74, 3))
    strip.paste(icon.resize((64, 64), Image.NEAREST), (620, 12), icon.resize((64, 64), Image.NEAREST))
    sheet = R.sheet(shots, 6)
    card = Image.new("RGB", (sheet.width, sheet.height + strip.height), (236, 233, 240))
    card.paste(sheet, (0, 0))
    card.paste(strip, (0, sheet.height))
    card.save(OUT / f"{name}_card.png")
    close = [R.label(draw([(geo, tex, m.k)], REST, yaw, 8, (620, 560), 32, (0, 18, 0), skin, body), text)
             for text, yaw in (("frente", 12), ("costas", 168))]
    R.sheet(close, 2).save(OUT / f"{name}_close.png")
    return errors, warnings, f"{len(m.cubes)} caixas, textura {tex.width}x{tex.height}"


def outfit(name, pieces):
    """O conjunto no corpo: seis poses grandes e os ícones. pieces = [(id, módulo, ícone)]."""
    worn = []
    for _, mod, _ in pieces:
        m = mod.worn()
        geo = R.Geo(m.geo_json())
        worn.append((geo, m.paint_texture(geo)[0], m.k))
    skin, body = _skin(), player()
    shots = [R.label(draw(worn, at, yaw, pitch, (330, 440), 12.5, (0, 16, 0), skin, body), text)
             for text, yaw, pitch, at in (SHOTS[1], SHOTS[3], SHOTS[0], SHOTS[2], SHOTS[7], SHOTS[6])]
    sheet = R.sheet(shots, 3)
    card = Image.new("RGB", (sheet.width, sheet.height + 110), (139, 139, 139))
    card.paste(sheet, (0, 0))
    for i, (_, _, icon) in enumerate(pieces):
        card.paste(icon.resize((96, 96), Image.NEAREST), (8 + i * 110, sheet.height + 7), icon.resize((96, 96), Image.NEAREST))
        card.paste(icon, (480 + i * 40, sheet.height + 40), icon)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"conjunto_{name}.png"
    card.save(path)
    return path, sum(len(w[0].bones[b]["cubes"]) for w in worn for b in w[0].order)
