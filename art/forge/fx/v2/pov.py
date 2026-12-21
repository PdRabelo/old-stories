"""Prévia em primeira pessoa de um golpe de mob com efeitos V2 presos a ele (nasceu no Iai do Campeão Caído: o cartão
é ortográfico e visto de cima; o que decide a leitura é o que o jogador vê, do chão e de longe).

    python -m forge.fx.v2.pov <mob> <golpe> <skill> [--phase N] [--dist 12] [--side 0] [--tag nome]
        [--hall 12] [--eye 1.62] [--sheet 12,36,62]

Câmera em perspectiva (70 graus, olho a 1,62) a `dist` blocos do mob, `side` graus a partir da frente dele, olhando para
o peito; salão de pedra de 8 de altura, com paredes a `hall` blocos do mob (12, o salão de 24x24 do doc; maior se a
câmera ficar mais longe), que escondem as malhas de trás. Desenha o mob na animação de verdade e, dos cues `anchor: mob` do JSON, decalques,
luzes, partículas, telas, tremor e malhas `ring`/`disc`/`cylinder`. Sons: os do golpe e os dos efeitos. Não desenha
rastro de osso (`onmob` faz isso), as outras formas de malha nem oclusão por pilares.
Grava art/forge/out/fx/<skill>/pov/<mob>_<golpe>_<tag>.gif/.mp4 e devolve os quadros.
"""
from __future__ import annotations

import importlib
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

from forge import render as R
from forge.fx.v2 import onmob, sim
from forge.fx.v2.__main__ import OUT, load
from forge.fx.v2.compose import _sprites
from forge.fx.v2.preview import DECAL_PPB, Cam, Painter, _over, _tick_of

EYE = 1.62
CEIL = 8.0
BLEND = 2                    # ticks de transição do controlador: no tick N do JSON a animação está em (N - 2) / 20 s
UNITS = 32.0                 # unidades da geometria por bloco (kit de jogador, k = 2)


class Pov:
    def __init__(self, dist, side, size, fov=70.0, hall=12.0, eye=EYE):
        self.hall_half = hall
        a = math.radians(side)
        self.eye = np.array([dist * math.cos(a), eye, dist * math.sin(a)])
        f = np.array([0.0, 1.1, 0.0]) - self.eye
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0.0, 1.0, 0.0])
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.w, self.h = size
        self.foc = self.h / 2 / math.tan(math.radians(fov) / 2)
        xs, ys = np.meshgrid(np.arange(self.w) + 0.5, np.arange(self.h) + 0.5)
        self.rays = (self.f[None, None] + ((xs - self.w / 2) / self.foc)[..., None] * self.r
                     - ((ys - self.h / 2) / self.foc)[..., None] * self.u)      # profundidade 1 por unidade de t

    def project(self, p):
        q = np.asarray(p, float).reshape(-1, 3) - self.eye
        z = q @ self.f
        s = np.maximum(z, 1e-3)
        return np.c_[self.w / 2 + self.foc * (q @ self.r) / s, self.h / 2 - self.foc * (q @ self.u) / s, z]

    def plane(self, y):
        """(t, X, Z) de cada pixel no plano horizontal y (t = profundidade; inf se não cruza)."""
        dy = self.rays[..., 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (y - self.eye[1]) / dy
        t = np.where(np.isfinite(t) & (t > 0.05), t, np.inf)
        k = np.where(np.isfinite(t), t, 0)
        return t, self.eye[0] + self.rays[..., 0] * k, self.eye[2] + self.rays[..., 2] * k

    def hall(self):
        """O salão: chão e teto em blocos, paredes; escurece com a distância."""
        H = self.hall_half
        img = np.zeros((self.h, self.w, 3), np.float32)
        best = np.full((self.h, self.w), np.inf)
        base = np.array([0.36, 0.345, 0.33])
        tone = lambda a, b: 0.86 + 0.14 * ((np.floor(a) * 12.9898 + np.floor(b) * 78.233) * 0.7137 % 1.0)
        for y, g in ((0.0, 1.0), (CEIL, 0.55)):
            t, x, z = self.plane(y)
            ok = (np.abs(x) <= H) & (np.abs(z) <= H) & (t < best)
            edge = np.minimum(np.minimum(x % 1, 1 - x % 1), np.minimum(z % 1, 1 - z % 1)) < 0.03
            c = g * tone(x, z) * np.where(edge, 0.8, 1) / (1 + t / 45)
            img[ok], best[ok] = (base * c[..., None])[ok], t[ok]
        for ax in (0, 2):
            for side in (-H, H):
                with np.errstate(divide="ignore", invalid="ignore"):
                    t = (side - self.eye[ax]) / self.rays[..., ax]
                k = np.where(np.isfinite(t) & (t > 0), t, 1e6)
                y = self.eye[1] + self.rays[..., 1] * k
                o = self.eye[2 - ax] + self.rays[..., 2 - ax] * k
                ok = (k < best) & (y >= 0) & (y <= CEIL)
                c = 0.75 * tone(o, y) / (1 + k / 45)
                img[ok], best[ok] = (base * c[..., None])[ok], k[ok]
        return img


def _decals(img, pov, painter, decals, radius, k, tick, floor):
    top, add, ext = painter.decal_top(decals, radius, k, tick)
    if top is None:
        return
    t, x, z = floor
    i, j = ((z + ext) * DECAL_PPB).astype(int), ((x + ext) * DECAL_PPB).astype(int)
    ok = np.isfinite(t) & (i >= 0) & (j >= 0) & (i < top.shape[0]) & (j < top.shape[1])
    i, j = np.where(ok, i, 0), np.where(ok, j, 0)
    _over(img, top[i, j, :3], top[i, j, 3] * ok)
    img += add[i, j] * ok[..., None]


def _mesh(img, pov, painter, L, t, k, R0, scale, depth, near):
    """Uma malha, só a parte atrás (near=False) ou à frente (True) da profundidade `depth` (a do mob)."""
    a = max(0.0, min(1.0, L.alpha.at(t)))
    if a <= 0.003:
        return
    col = np.asarray(L.color.at(t), np.float32)
    tex = painter._texture(L.texture)
    rad, y0 = R0 * scale * L.radius.at(t), L.offset[1] * scale
    if L.form in ("ring", "disc"):
        dt, x, z = pov.plane(y0)
        h = (np.hypot(x, z) / rad - L.inner) / (1 - L.inner)
        ok = np.isfinite(dt) & (h >= 0) & (h <= 1) & ((dt < depth) == near)
        u = (np.arctan2(z, x) - L.spin * k) / math.tau * L.repeat[0] + L.scroll[0] * k
        v = -(h * L.repeat[1] + L.scroll[1] * k)
        hh = np.clip(h, 0, 1)
        s = tex[(v % 1.0 * tex.shape[0]).astype(int) % tex.shape[0], (u % 1.0 * tex.shape[1]).astype(int) % tex.shape[1]]
        al = a * L._fade(hh) * s[..., 3] * ok
        rgb = s[..., :3] * col
    elif L.form == "cylinder":
        S, H = 3, L.height.at(t) * scale
        n, al = 240, np.zeros((pov.h, pov.w), np.float32)
        an = np.arange(n + 1) / n * math.tau
        strips = max(1, L.rings) if max(L.fade) > 0 else 1
        level = lambda f: pov.project(np.c_[rad * np.cos(an), np.full(n + 1, y0 + H * f), rad * np.sin(an)])
        for s in range(strips):                                          # faixas na altura: o esmaecer das pontas
            mask = Image.new("L", (pov.w * S, pov.h * S), 0)
            d = ImageDraw.Draw(mask)
            lo, hi = level(s / strips), level((s + 1) / strips)
            for i in range(n):
                z = (lo[i, 2] + lo[i + 1, 2]) / 2
                mid = (an[i] + an[i + 1]) / 2
                inside = max(abs(math.cos(mid)), abs(math.sin(mid))) * rad <= pov.hall_half     # parede esconde
                if min(lo[i, 2], lo[i + 1, 2]) < 0.15 or (z < depth) != near or not inside:
                    continue
                d.polygon([tuple(p[:2] * S) for p in (lo[i], lo[i + 1], hi[i + 1], hi[i])], fill=255)
            k_fade = float(L._fade(np.array([(s + 0.5) / strips]))[0])
            al += np.asarray(mask.resize((pov.w, pov.h), Image.BOX), np.float32) / 255 * a * k_fade
        al = np.clip(al, 0, 1)
        rgb = np.broadcast_to(tex.reshape(-1, 4).mean(0)[:3] * col, (pov.h, pov.w, 3))
    else:
        return
    if L.blend == "additive":
        img += rgb * al[..., None]
    else:
        _over(img, rgb, al)


def _blit(img, spr, a, cx, cy, add, k):
    h, w = img.shape[:2]
    d = spr.shape[0]
    x0, y0 = int(round(cx - d / 2)), int(round(cy - d / 2))
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(w, x0 + d), min(h, y0 + d)
    if X1 <= X0 or Y1 <= Y0:
        return
    s = spr[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    al = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * k
    reg = img[Y0:Y1, X0:X1]
    if not add:
        reg *= 1 - al
    reg += s * al


def run(mob, attack, skill, phase=1, dist=12.0, side=0.0, tag=None, size=(640, 360), tail=30, hud=True,
        sheet=(), hall=12.0, eye=EYE):
    mod = load(skill)
    fxs = {f.ident: f for f in mod.fx()}
    sprites = _sprites(mod)
    model = importlib.import_module(f"forge.mobs.{mob}").mob_json(mob)["model"]
    atk = next(a for a in model["attacks"] if a.get("anim") == attack)
    move = model["boss"]["moves"].get(attack, {})
    L = int(atk["length_ticks"])
    total = L + tail
    pov = Pov(dist, side, size, hall=max(hall, dist + 1), eye=eye)
    room, floor = pov.hall(), pov.plane(0.0)

    d = OUT.parent / mob
    geo = R.Geo(str(d / f"{mob}.geo.json"))
    anims = R.Animations(str(d / f"{mob}.animation.json"))
    tex = Image.open(d / (f"{mob}_p{phase}.png" if phase > 1 else f"{mob}.png"))
    ppb = pov.foc / math.hypot(dist, eye - 1.1)
    box = int(math.ceil(5.0 * ppb)) // 2 * 2
    cam = R.Camera(side, math.degrees(math.atan2(eye - 1.1, dist)), ppb / UNITS, (0, UNITS, 0), (box, box))
    cx, cy, mob_z = pov.project([0.0, 1.0, 0.0])[0]

    def figure(tk):
        p = anims.pose(attack, max(0, min(tk, L - 1) - BLEND) / 20)
        try:
            p.update(anims.pose(f"phase{phase}", tk / 20 % anims.length(f"phase{phase}")))
        except KeyError:
            pass
        a, b = (np.asarray(R.render(geo, tex, p, cam, bg=(g, g, g), ground=False, ssaa=2).convert("RGB"), np.float32) / 255
                for g in (0, 255))
        al = np.clip(1 - (b - a).mean(-1, keepdims=True), 0, 1)
        return a / np.maximum(al, 1e-3) * 0.8, al

    plays, audio = [], [(s["tick"], s["sound"], s.get("volume", 1), s.get("pitch", 1)) for s in move.get("sounds", [])]
    for c in move.get("fx", []):
        ident = c["id"].replace("{phase}", str(phase)).split(":")[-1]
        if ident not in fxs:
            continue
        f = fxs[ident]
        audio += onmob._sounds_of(onmob._fx_def(skill, ident), c["tick"])
        if c.get("anchor", "mob") == "mob":
            res = sim.simulate(f, sprites.frames, seed=5, ground="#6f6b66")
            pt = Painter(sprites, Cam(0, 30, 20, (0, 0, 0), size), size, seed=5, scale=res.scale, ground=res.ground)
            plays.append((c["tick"], f, res, pt))

    frames = []
    for tk in range(total):
        img = room.copy()
        live = []
        for at, f, res, pt in plays:
            k = tk - at
            if 0 <= k < len(res.frames):
                live.append((f, res, pt, k, lambda lst, k=k: lst[k] if k < len(lst) else ()))
        for f, res, pt, k, pick in live:
            if pick(res.decals):
                _decals(img, pov, pt, pick(res.decals), f.radius * res.scale, k, _tick_of(res, k), floor)
        shake = 0.0
        for near in (False, True):
            for f, res, pt, k, pick in live:
                for M, t in pick(res.meshes):
                    _mesh(img, pov, pt, M, t, k, f.radius, res.scale, mob_z, near)
                todo = [(p[0:3], 2 * p[3], p[4], p[5], p[7], ("p", p[6], p[8])) for p in pick(res.frames)]
                for Li, t, a, _s, *_ in pick(res.lights):
                    todo.append((Li.offset, Li.size.at(t), Li.color.at(t), a, True, ("l", Li.texture)))
                if not todo:
                    continue
                q = pov.project([p[0] for p in todo])
                for i in np.argsort(-q[:, 2]):
                    _, s, rgb, a, add, spr = todo[i]
                    z = q[i, 2]
                    if z < 0.3 or (z < mob_z) != near or a <= 0.003:
                        continue
                    px = pov.foc * s / z
                    n = max(1, int(round(px)))
                    if n > 900:
                        continue
                    if spr[0] == "p":
                        rgb_s, al = pt._sprite(spr[1], n, spr[2])
                    else:
                        im = np.asarray(sprites.texture(spr[1]).convert("RGB").resize((n, n), Image.BILINEAR), np.float32) / 255
                        rgb_s, al = im, np.ones((n, n, 1), np.float32)
                    _blit(img, rgb_s * np.asarray(rgb, np.float32), al, q[i, 0], q[i, 1], add, a * min(1.0, px * px))
                np.clip(img, 0, 1, out=img)
            if not near:
                rgb, al = figure(tk)
                _blit(img, rgb, al, cx, cy, False, 1.0)
        np.clip(img, 0, 1, out=img)
        for f, res, pt, k, pick in live:
            if pick(res.screens):
                img = pt.screens(img, pick(res.screens))
            shake += res.shake[k] if k < len(res.shake) else 0.0
        img = Painter.shake(img, shake, tk)
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        if hud:
            ImageDraw.Draw(im).text((6, 4), f"{mob} {attack}  a {dist:g} blocos  tick {tk}", fill=(200, 196, 210))
        frames.append(im)

    out = OUT / skill / "pov"
    out.mkdir(parents=True, exist_ok=True)
    stem = out / f"{mob}_{attack}_{tag or f'{dist:g}b'.replace('.', '_')}"
    frames[0].save(stem.with_suffix(".gif"), save_all=True, append_images=frames[1:], duration=50, loop=0)
    from forge.sound import mix
    track, missing = mix.track(audio, len(frames), onmob._our_sounds(skill))
    mix.video(frames, track, stem.with_suffix(".mp4"))
    if missing:
        print("sons que faltam:", missing)
    print("ok", stem)
    if sheet:                                                # folha dos ticks que decidem, para julgar sem tocar o vídeo
        n = min(3, len(sheet))
        page = Image.new("RGB", (size[0] * n, size[1] * math.ceil(len(sheet) / n)))
        for i, tk in enumerate(sheet):
            page.paste(frames[min(tk, len(frames) - 1)], (i % n * size[0], i // n * size[1]))
        page.save(stem.with_suffix(".png"))
    return frames


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d
    run(argv[0], argv[1], argv[2], phase=opt("--phase", 1, int), dist=opt("--dist", 12.0), side=opt("--side", 0.0),
        tag=opt("--tag", None, str), hall=opt("--hall", 12.0), eye=opt("--eye", EYE),
        sheet=[int(x) for x in opt("--sheet", "", str).split(",") if x])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
