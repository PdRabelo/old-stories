"""Efeito de status no corpo de mobs de verdade: o modelo, a pose e o tamanho do jogo, com a partícula escondida pelo
corpo como no jogo (mesmo z-buffer). O cartão comum desenha o efeito solto e não mostra se o modelo o engole.

    python -m forge.fx.v2.onbody <skill> <efeito> [mob ...] [--tint #ff7a2a,0.24[,below,fade[,dirt]]] [--yaw 40] [--gif] [--name corpos]

Sem mobs: um conjunto de formas diferentes (`FORMAS`). `humano` = caixa do jogador (saqueadores, NPCs). Escala igual à do
Java (`FxClient.statusTick`: altura da entidade / 1,8). Imprime, por mob, quanto do efeito o corpo esconde. Grava
out/fx/<skill>/onbody/<efeito>_<name>.png (3 momentos por mob; o último, por trás) e, com --gif, o .gif de todos juntos.
Só partículas: malha, luz e decalque não são desenhados.
"""
from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image, ImageDraw

from forge import render as R
from forge.fx.v2 import sim
from forge.fx.v2.__main__ import OUT, load
from forge.fx.v2.compose import _sprites
from forge.fx.v2.onmob import ASSETS

DATA = ASSETS.parents[1] / "data/oldstories/oldstories/mob"
FORMAS = ["humano", "wolf", "mud_boar", "bog_toad", "ash_scorpion", "ford_pike", "wheel_hermit", "eave_gargoyle",
          "tower_gargoyle", "wendigo", "sky_bell", "crypt_watcher"]
BG = (96, 128, 74)
SS = 2


def _human():
    """Caixas do modelo do jogador (32 px = 1,8 bloco no jogo: render_scale 0,9375)."""
    parts = [((-4, 24, -4), (8, 8, 8)), ((-4, 12, -2), (8, 12, 4)), ((-8, 12, -2), (4, 12, 4)), ((4, 12, -2), (4, 12, 4)),
             ((-4, 0, -2), (4, 12, 4)), ((0, 0, -2), (4, 12, 4))]
    geo = {"minecraft:geometry": [{"description": {"texture_width": 64, "texture_height": 64}, "bones": [
        {"name": "root", "pivot": [0, 0, 0], "cubes": [{"origin": o, "size": s, "uv": [0, 0]} for o, s in parts]}]}]}
    return R.Geo(geo), Image.new("RGBA", (64, 64), (150, 140, 132, 255)), {}, 0.6, 1.8, 0.9375


def body(mob):
    """(geo, textura, pose, largura, altura, escala do modelo), como o jogo desenha."""
    if mob == "humano":
        return _human()
    d = json.loads((DATA / f"{mob}.json").read_text(encoding="utf-8"))
    m, k = d["model"], float(d.get("scale", 1.0))
    ident = m["geo"].split(":")[-1]
    geo = R.Geo(ASSETS / f"geo/entity/{ident}.geo.json")
    tex = Image.open(ASSETS / d["texture"].split(":")[-1]).convert("RGBA")
    pose = R.Animations(ASSETS / f"animations/entity/{ident}.animation.json").pose("idle", 0.4)
    return geo, tex, pose, m["width"] * k, m["height"] * k, m.get("render_scale", 1.0) * k


def _hash(x, y, salt):
    m = 0xFFFFFFFF
    h = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263 + salt * 1274126177) & m
    h = ((h ^ (h >> 13)) * 1274126177) & m
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535


def _noise(x, y, salt):
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash(ix, iy, salt) * (1 - fx) + _hash(ix + 1, iy, salt) * fx
    b = _hash(ix, iy + 1, salt) * (1 - fx) + _hash(ix + 1, iy + 1, salt) * fx
    return a * (1 - fy) + b * fy


def dirt(tex, color, amount):
    """`DirtTextures.make`: (cor, alfa) da pele suja, no recorte da textura."""
    t = np.asarray(tex.convert("RGBA"), float)
    h, w = t.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    cell = 4.0 if w > 64 else 2.0
    n = _noise(x / cell, y / cell, 1) * 0.68 + _noise(x / cell * 2.3, y / cell * 2.3, 2) * 0.32
    lum = (t[..., 0] * 0.3 + t[..., 1] * 0.59 + t[..., 2] * 0.11) / 255
    tone = 0.8 + 0.12 * (_hash(x, y, 3) * 3.99).astype(int) + (lum - 0.4) * 0.5
    tone = np.where((n < amount) & (n > amount - 0.05), tone * 0.78, tone)
    return np.clip(np.array(color) * tone[..., None], 0, 1) * 255, np.where(n < amount, 1.0, 0.5)


def _tinted(tex, tint):
    if tint[4] > 0:
        t = np.asarray(tex.convert("RGBA"), float).copy()
        rgb, a = dirt(tex, sim.ColorCurve(tint[0]).at(0), tint[4])
        a = a[..., None] * tint[1]
        t[..., :3] = t[..., :3] * (1 - a) + rgb * a
        return Image.fromarray(t.round().astype(np.uint8), "RGBA")
    rgb, a = np.array(sim.ColorCurve(tint[0]).at(0)), tint[1]
    t = np.asarray(tex, float).copy()
    t[..., :3] = t[..., :3] * (1 - a) + t[..., :3] * rgb * a
    return Image.fromarray(t.round().astype(np.uint8), "RGBA")


class Scene:
    """O mob parado numa câmera, pronto para receber as partículas de cada tick."""

    def __init__(self, mob, yaw, size, tint=None):
        self.mob = mob
        geo, tex, pose, self.w, self.h, rs = body(mob)
        self.geo, self.pose = geo, pose
        self.unit = 16 / rs                                  # bloco -> unidade da geometria
        scale, center = R.fit_camera(geo, pose, yaw, 14, size, margin=0.62)
        self.cam = R.Camera(yaw, 14, scale, center, size)
        keep = {}
        shot = lambda t: R.render(geo, t, pose, self.cam, bg=BG, ssaa=SS,
                                  over=lambda img, zb, cam: keep.update(img=img.copy(), zb=zb.copy(), cam=cam))
        shot(tex)
        if tint:
            plain = keep["img"]
            shot(_tinted(tex, tint))
            #  a altura de cada pixel, pela câmera ortográfica, e o alfa que cai como na `StatusTintLayer`
            cam, zb = keep["cam"], keep["zb"]
            py, px = np.mgrid[0:zb.shape[0], 0:zb.shape[1]] + 0.5
            qx, qy = (px - zb.shape[1] / 2) / cam.scale, (zb.shape[0] / 2 - py) / cam.scale
            up = qx * cam.R[0, 1] + qy * cam.R[1, 1] + zb * cam.R[2, 1] + cam.center[1]
            below, fade = tint[2:4]
            f = np.clip((up / self.unit / self.h - below) / fade, 0, 1)
            k = np.ones_like(f) if below >= 1 else 1 - f * f * (3 - 2 * f)
            keep["img"] = plain + (keep["img"] - plain) * k[..., None]
        self.img, self.zb, self.cam2 = keep["img"] / 255.0, keep["zb"], keep["cam"]

    def draw(self, parts, sprites, cache):
        img, seen, total = self.img.copy(), 0.0, 0.0
        if parts:
            pts = self.cam2.project(np.array([p[:3] for p in parts], float) * self.unit)
            for i in sorted(range(len(parts)), key=lambda i: (parts[i][7], pts[i][2])):
                _, _, _, size, rgb, alpha, frame, add, _ = parts[i][:9]
                d = max(1, int(round(2 * size * self.unit * self.cam2.scale)))
                if alpha <= 0 or size <= 0:
                    continue
                if (frame, d) not in cache:
                    im = sprites.image(frame) or Image.new("RGBA", (8, 8), (255, 0, 255, 255))
                    cache[frame, d] = np.asarray(im.resize((d, d), Image.NEAREST), float) / 255
                t = cache[frame, d]
                x0, y0 = int(round(pts[i][0] - d / 2)), int(round(pts[i][1] - d / 2))
                a0, b0 = max(0, y0), max(0, x0)
                a1, b1 = min(img.shape[0], y0 + d), min(img.shape[1], x0 + d)
                if a1 <= a0 or b1 <= b0:
                    continue
                t = t[a0 - y0:a1 - y0, b0 - x0:b1 - x0]
                free = pts[i][2] > self.zb[a0:a1, b0:b1]
                k = t[..., 3:] * alpha
                total += k.sum()
                seen += (k[..., 0] * free).sum()
                k = k * free[..., None]
                reg = img[a0:a1, b0:b1]
                reg[:] = np.clip(reg * (1 if add else 1 - k) + t[..., :3] * np.asarray(rgb) * k, 0, 1)
        out = Image.fromarray((img * 255).round().astype(np.uint8))
        return out.resize(self.cam.size, Image.LANCZOS), seen, total


def run(skill, effect, mobs, yaw=40, tint=None, gif=False, name="corpos", size=(300, 300)):
    mod = load(skill)
    fx = {f.ident: f for f in mod.fx()}[effect]
    sprites, cache = _sprites(mod), {}
    rows, films = [], []
    for n, mob in enumerate(mobs):
        views = [Scene(mob, y, size, tint) for y in (yaw, yaw + 180)]
        s = views[0]
        res = sim.simulate(fx, sprites.frames, seed=11 + n, radius=fx.radius * max(0.2, s.h) / 1.8, **fit(s))
        a, b = fx.sustain[0] + 8, max(fx.sustain[0] + 9, len(res.frames) - 40)
        ticks = [int(t) for t in np.linspace(a, b, 3)]
        row = [views[k == 2].draw(res.frames[t], sprites, cache)[0] for k, t in enumerate(ticks)]
        shares = [v.draw(res.frames[t], sprites, cache)[1:] for v in views for t in range(a, b, 5)]
        hidden = 1 - sum(x for x, _ in shares) / max(1e-9, sum(y for _, y in shares))
        ImageDraw.Draw(row[0]).text((6, 5), f"{mob}  {s.w:.2f} x {s.h:.2f}  escondido {hidden:.0%}", fill=(255, 255, 255))
        print(f"{mob:16s} {s.w:.2f} x {s.h:.2f}  escondido pelo corpo: {hidden:.0%}")
        rows.append(row)
        if gif:
            films.append([s.draw(res.frames[t], sprites, cache)[0] for t in range(a, a + 40)])
    W, H = size
    per = 2                                                   # mobs por linha
    sheet = Image.new("RGB", (W * 3 * per + 8, H * -(-len(rows) // per)), (20, 20, 28))
    for i, row in enumerate(rows):
        for j, im in enumerate(row):
            sheet.paste(im, ((i % per) * (W * 3 + 8) + j * W, (i // per) * H))
    out = OUT / skill / "onbody" / f"{effect}_{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print("ok", out)
    if gif:
        ims = []
        for t in range(40):
            im = Image.new("RGB", (W * 4, H * -(-len(films) // 4)), (20, 20, 28))
            for i, film in enumerate(films):
                im.paste(film[t], ((i % 4) * W, (i // 4) * H))
                ImageDraw.Draw(im).text(((i % 4) * W + 6, (i // 4) * H + 5), mobs[i], fill=(255, 255, 255))
            ims.append(im)
        ims[0].save(out.with_suffix(".gif"), save_all=True, append_images=ims[1:], duration=50, loop=0)
        print("ok", out.with_suffix(".gif"))


def fit(scene, n=600):
    """A pele do modelo na pose, como o `BodySkin` colhe: pontos sorteados pela área, mais em cima que embaixo."""
    out = {"body": sim.body_scale(scene.w, scene.h), "body_height": scene.h}
    if scene.mob == "humano":
        return out
    rng = np.random.default_rng(3)
    quads = [(P / scene.unit, nrm) for P, _, nrm, _ in R.build_triangles(scene.geo, scene.pose)]
    w = np.array([np.linalg.norm(np.cross(P[1] - P[0], P[3] - P[0])) * (1 + 0.8 * k[1]) for P, k in quads])
    pts = []
    for i in rng.choice(len(quads), n, p=w / w.sum()):
        P, k = quads[i]
        u, v = rng.random(2)
        pts.append((tuple(P[0] + (P[1] - P[0]) * u + (P[3] - P[0]) * v + k * 0.03), tuple(k)))
    return {**out, "skin": pts}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    opt = lambda k, d, f=str: f(argv[argv.index(k) + 1]) if k in argv else d
    vals = {argv.index(k) + 1 for k in ("--tint", "--yaw", "--name") if k in argv}
    mobs = [a for i, a in enumerate(argv[2:], 2) if not a.startswith("--") and i not in vals]
    tint = opt("--tint", None)
    if tint:
        c, *n = tint.split(",")
        tint = (c, *(float(v) for v in n), *(0.5, 1.0, 0.05, 0.0)[len(n):])
    run(argv[0], argv[1], mobs or FORMAS, yaw=opt("--yaw", 40, float), tint=tint, gif="--gif" in argv,
        name=opt("--name", "corpos"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
