"""Retratos a tinta dos mobs, tirados do próprio modelo do jogo (data/.../mob/<id>.json + geo + textura).

Padrão (sem linha em MOBS): osso 'head' e tudo que pende dele, de frente; sem 'head', o corpo inteiro.
Ajuste por mob = uma linha em MOBS:
    whole=True   corpo inteiro
    yaw, pitch   ângulo em graus (yaw 0 = de frente; pitch > 0 = visto de cima)
    zoom         > 1 aproxima e corta as pontas (chifres)
    weak="..."   o retrato não explica o mob: o cartaz usa o ícone do tipo até o motivo sumir
"""
import io
import json
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from forge import render as R

from .ink import INK

REPO = Path(__file__).resolve().parents[3]
RES = REPO / "src/main/resources"
MOB_DIR = RES / "data/oldstories/oldstories/mob"
GEO_DIR = RES / "assets/oldstories/geo/entity"

SIZE_LARGE = (64, 58)       # caixa da imagem no 1x2
SIZE_SMALL = (64, 52)       # área da imagem no 1x1

MOBS = {
    "ash_scorpion": dict(whole=True, yaw=0, pitch=40),
    "eave_gargoyle": dict(yaw=38, pitch=8),                  # de três quartos para não repetir a de torre
    "corrupted_wolf": dict(whole=True, yaw=35, pitch=18, weak="textura picada: o lobo não se reconhece"),
    "espirito_cristal": dict(whole=True, yaw=20, pitch=30, weak="corpo quase plano no modelo"),
    "bandit": dict(yaw=14, weak="usa a pele de jogador vanilla: não parece bandido"),
    "bandit_archer": dict(yaw=14, weak="usa a pele de jogador vanilla: não parece bandido"),
    "bandit_captain": dict(yaw=14, weak="usa a pele de jogador vanilla: não parece bandido"),
}

_SKY = (255, 0, 255)
_jar = None


def vanilla_png(path):
    """PNG de assets/minecraft/<path> lido do jar de recursos do jogo."""
    global _jar
    if _jar is None:
        jars = sorted((REPO / "build/moddev/artifacts").glob("neoforge-*-client-extra-aka-minecraft-resources.jar"))
        if not jars:
            raise SystemExit("cartaz: jar de recursos do jogo não encontrado em build/moddev/artifacts")
        _jar = zipfile.ZipFile(jars[-1])
    return Image.open(io.BytesIO(_jar.read(f"assets/minecraft/{path}"))).convert("RGBA")


def mob_ids():
    return sorted(p.stem for p in MOB_DIR.glob("*.json"))


def mob_data(ident):
    return json.loads((MOB_DIR / f"{ident}.json").read_text(encoding="utf-8"))


def _humanoid(texture):
    """busto de jogador (cabeça, chapéu, tronco, braços) para mob que usa pele de jogador."""
    def cube(origin, size, uv, inflate=0):
        return {"origin": origin, "size": size, "uv": uv, "inflate": inflate}
    bones = [
        {"name": "body", "pivot": [0, 24, 0], "cubes": [
            cube([-4, 17, -2], [8, 7, 4], [16, 16]), cube([-8, 17, -2], [4, 7, 4], [40, 16]),
            cube([4, 17, -2], [4, 7, 4], [32, 48])]},
        {"name": "head", "parent": "body", "pivot": [0, 24, 0], "cubes": [
            cube([-4, 24, -4], [8, 8, 8], [0, 0]), cube([-4, 24, -4], [8, 8, 8], [32, 0], 0.5)]},
    ]
    geo = R.Geo({"minecraft:geometry": [{"description": {"texture_width": 64, "texture_height": 64},
                                         "bones": bones}]})
    return geo, texture


def _load(ident):
    data = mob_data(ident)
    namespace, path = data["texture"].split(":")
    geo_path = GEO_DIR / f"{ident}.geo.json"
    if not geo_path.exists():
        tex = (vanilla_png(path) if namespace == "minecraft"
               else Image.open(RES / "assets" / namespace / path).convert("RGBA"))
        geo, tex = _humanoid(tex)
        return geo, tex, None
    geo = R.Geo(geo_path)
    tex = Image.open(RES / "assets" / namespace / path).convert("RGBA")
    raw = json.loads(geo_path.read_text(encoding="utf-8"))
    parent = {b["name"]: b.get("parent") for b in raw["minecraft:geometry"][0]["bones"]}
    head = set()
    for name in parent:
        node = name
        while node:
            if node == "head":
                head.add(name)
                break
            node = parent.get(node)
    return geo, tex, head or None


def ink(geo, tex, size, bones=None, yaw=4, pitch=6, zoom=1.0):
    """render -> 4 tons de sépia: contorno escuro, o claro vira papel com retícula."""
    w, h = size
    ss = 6
    canvas = (w * ss, h * ss)
    scale, center = R.fit_camera(geo, {}, yaw, pitch, canvas, margin=0.96, only=bones)
    cam = R.Camera(yaw, pitch, scale * zoom, tuple(center), canvas)
    big = np.asarray(R.render(geo, tex, {}, cam, bg=_SKY, ground=False, ssaa=1, only=bones), float)
    mask = (np.abs(big - _SKY).sum(2) > 0).astype(float)
    lum = (big @ [0.299, 0.587, 0.114]) * mask

    def block(a):
        return a.reshape(h, ss, w, ss).sum((1, 3))

    coverage = block(mask) / ss ** 2
    light = block(lum) / np.maximum(block(mask), 1)
    inside = coverage > 0.42
    out = np.zeros((h, w, 4), np.uint8)
    if not inside.any():
        return Image.fromarray(out, "RGBA")
    lo, hi = np.percentile(light[inside], [4, 96])
    tone = np.digitize(np.clip((light - lo) / (hi - lo + 1e-6), 0, 1), [0.22, 0.45, 0.68])
    for y in range(h):
        for x in range(w):
            if not inside[y, x]:
                continue
            edge = any(not (0 <= y + dy < h and 0 <= x + dx < w and inside[y + dy, x + dx])
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge:
                out[y, x] = (*INK[0], 255)
            elif tone[y, x] < 3:
                out[y, x] = (*INK[tone[y, x]], (255, 255, 220)[tone[y, x]])
            elif (x + y) % 2 == 0:
                out[y, x] = (*INK[3], 110)
    return Image.fromarray(out, "RGBA")


def portrait(ident, size=SIZE_LARGE):
    cfg = MOBS.get(ident, {})
    geo, tex, head = _load(ident)
    bones = None if cfg.get("whole") else head
    return ink(geo, tex, size, bones=bones, yaw=cfg.get("yaw", 4), pitch=cfg.get("pitch", 6),
               zoom=cfg.get("zoom", 1.0))


def weak(ident):
    """motivo pelo qual o retrato não deve ir ao cartaz, ou None."""
    return MOBS.get(ident, {}).get("weak")
