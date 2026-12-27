"""Palco em perspectiva: a skill inteira num campo com mobs, vista de qualquer olho (primeira pessoa inclusive).

Nasceu na Linha de Ley (a mira que arrasta só se julga em primeira pessoa) e serve o Enxame Rúnico. Quem usa monta uma lista de
`Play` (efeito, tick, lugar, rumo, raio) e uma câmera por tick:

    from forge.fx.v2.stage import Stage, Play, View, ZOMBIE
    st = Stage("ley_line", size=(854, 480))
    st.render(total=60, view=lambda t: View(eye, look), figures=lambda t: [...], plays=[...], out="primeira_pessoa")

Desenha `sheet`, `mesh`, `ribbon`, partícula, luz, decalque, tela e tremor, com profundidade contra o chão e os mobs. Fiel em forma, tempo
e tamanho na tela; não tem luz do mundo nem bloom. `python -m forge.fx.v2.stage <skill>` roda o `stage()` do módulo da skill."""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.v2 import sim
from forge.fx.v2.__main__ import OUT, load
from forge.fx.v2.compose import _sprites
from forge.fx.v2 import preview
from forge.fx.v2.preview import Cam, Painter, _over, _tick_of

DECAL_PPB = 40            # o decalque visto de perto: a textura local tem muito mais que 16 pixels por bloco

SKY = np.array([0.60, 0.70, 0.80], np.float32)
#  partes (centro x, base y, centro z, largura, altura, fundura, cor), o corpo olhando para -x
ZOMBIE = [(0, 0, -0.125, .25, .75, .25, (62, 66, 110)), (0, 0, .125, .25, .75, .25, (56, 60, 102)), (0, .75, 0, .25, .75, .5, (44, 112, 112)),
          (-.32, 1.22, -.375, .72, .25, .25, (92, 128, 74)), (-.32, 1.22, .375, .72, .25, .25, (86, 120, 70)),
          (0, 1.5, 0, .5, .5, .5, (96, 134, 78))]
MAGE = [(0, 0, -0.125, .25, .75, .25, (52, 42, 74)), (0, 0, .125, .25, .75, .25, (48, 38, 70)), (0, .75, 0, .3, .75, .5, (84, 64, 120)),
        (0, .8, -.36, .25, .7, .22, (74, 56, 108)), (.28, 1.2, .36, .7, .22, .22, (74, 56, 108)), (0, 1.5, 0, .5, .5, .5, (104, 82, 146))]


@dataclass
class View:
    eye: tuple
    look: tuple
    fov: float = 70.0


@dataclass
class Figure:
    at: tuple
    parts: list = field(default_factory=lambda: ZOMBIE)
    yaw: float = 0.0
    hurt: float = 0.0


@dataclass
class Play:
    ident: str
    tick: int
    at: tuple = (0.0, 0.0, 0.0)
    yaw: float = 0.0                 # radianos: a frente do efeito no mundo (0 = +x)
    radius: float | None = None
    stop: int | None = None          # tick do palco em que é cortado
    hold: int | None = None
    motion: dict | None = None
    live: object = None              # f(t) -> (at, yaw, raio): o efeito que o cliente refaz a cada quadro (a mira)
    path: object = None              # pontos do mundo (ou f(t) -> pontos): o risco que as folhas seguem e onde a forma `sources` nasce
    seed: int = 5
    sound: bool = True
    volume: float = 1.0


class _Camera:
    def __init__(self, v: View, size):
        self.w, self.h = size
        self.eye = np.asarray(v.eye, float)
        f = np.asarray(v.look, float) - self.eye
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, (0, 1, 0))
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.foc = self.h / 2 / math.tan(math.radians(v.fov) / 2)
        x, y = np.meshgrid(np.arange(self.w) + 0.5, np.arange(self.h) + 0.5)
        self.rays = (self.f + ((x - self.w / 2) / self.foc)[..., None] * self.r
                     - ((y - self.h / 2) / self.foc)[..., None] * self.u)

    def project(self, p):
        q = np.asarray(p, float).reshape(-1, 3) - self.eye
        z = q @ self.f
        s = np.maximum(z, 1e-3)
        return np.c_[self.w / 2 + self.foc * (q @ self.r) / s, self.h / 2 - self.foc * (q @ self.u) / s, z]


def _hash(a, b, c=0):
    v = np.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return v - np.floor(v)


def _world(cam, figures, dusk):
    img = np.empty((cam.h, cam.w, 3), np.float32)
    up = np.clip(cam.rays[..., 1] / np.linalg.norm(cam.rays, axis=-1), 0, 1)[..., None]
    img[:] = SKY * (1 - 0.35 * up)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(cam.rays[..., 1] < -1e-4, -cam.eye[1] / cam.rays[..., 1], np.inf)
    ok = np.isfinite(t)
    k = np.where(ok, t, 0)
    x, z = cam.eye[0] + cam.rays[..., 0] * k, cam.eye[2] + cam.rays[..., 2] * k
    px = 0.88 + 0.2 * _hash(np.floor(x * 16) % 16, np.floor(z * 16) % 16)
    tone = 0.95 + 0.08 * _hash(np.floor(x), np.floor(z), 3)
    edge = np.minimum(np.minimum(x % 1, 1 - x % 1), np.minimum(z % 1, 1 - z % 1)) < 0.02
    near = np.exp(-k / 22)
    g = np.array([0.36, 0.53, 0.24]) * (((px - 1) * near + 1) * tone * np.where(edge, 0.88, 1))[..., None]
    haze = np.clip((k - 18) / 60, 0, 0.85)[..., None]
    img[ok] = (g * (1 - haze) + SKY * haze)[ok]
    zb = np.where(ok, t, 1e6).astype(np.float32)
    for f in figures:
        c, s = math.cos(f.yaw), math.sin(f.yaw)
        o = cam.eye - np.asarray(f.at, float)
        o = np.array([o[0] * c + o[2] * s, o[1], -o[0] * s + o[2] * c])
        corners = [(x, y, z) for x in (-.8, .8) for y in (0, 2) for z in (-.6, .6)]
        p = cam.project(np.asarray([(q[0] * c - q[2] * s, q[1], q[0] * s + q[2] * c) for q in corners]) + np.asarray(f.at))
        if p[:, 2].max() < 0.1:
            continue
        x0, x1 = (0, cam.w) if p[:, 2].min() < 0.2 else np.clip([p[:, 0].min() - 2, p[:, 0].max() + 2], 0, cam.w).astype(int)
        y0, y1 = (0, cam.h) if p[:, 2].min() < 0.2 else np.clip([p[:, 1].min() - 2, p[:, 1].max() + 2], 0, cam.h).astype(int)
        if x1 <= x0 or y1 <= y0:
            continue
        R = cam.rays[y0:y1, x0:x1]
        d = np.stack([R[..., 0] * c + R[..., 2] * s, R[..., 1], -R[..., 0] * s + R[..., 2] * c], -1)
        d = np.where(np.abs(d) < 1e-6, 1e-6, d)
        for n, (cx, by, cz, w, h, dp, rgb) in enumerate(f.parts):
            lo, hi = np.array([cx - w / 2, by, cz - dp / 2]), np.array([cx + w / 2, by + h, cz + dp / 2])
            a, b = (lo - o) / d, (hi - o) / d
            near_, far = np.minimum(a, b), np.maximum(a, b)
            ti, te = near_.max(-1), far.min(-1)
            hit = (ti < te) & (ti > 0.05) & (ti < zb[y0:y1, x0:x1])
            if not hit.any():
                continue
            ax = near_.argmax(-1)
            q = o + d * ti[..., None]
            cell = np.floor(q * 16 + 1e-4)
            shade = np.choose(ax, [0.86, 1.0, 0.7]) * (0.9 + 0.2 * _hash(cell[..., 0] * (ax != 0) + n, cell[..., 1] * (ax != 1), cell[..., 2] * (ax != 2)))
            col = np.asarray(rgb, np.float32) / 255 * shade[..., None]
            if n == 5:                                                          # o rosto
                fx, fy = np.floor((q[..., 2] - cz) * 16 + 8), np.floor((q[..., 1] - by) * 16)
                eye = (ax == 0) & (fy >= 6) & (fy < 8) & (((fx >= 2) & (fx < 6)) | ((fx >= 10) & (fx < 14))) & (d[..., 0] > 0)
                col = np.where(eye[..., None], np.array([0.06, 0.07, 0.06]), col)
            if f.hurt:
                col = col * (1 - f.hurt * 0.55) + np.array([0.85, 0.12, 0.1]) * f.hurt * 0.55
            img[y0:y1, x0:x1][hit] = col[hit]
            zb[y0:y1, x0:x1][hit] = ti[hit]
        #  sombra redonda no chão
        dist = np.hypot(x - f.at[0], z - f.at[2])
        sh = (dist < 0.5) & ok & (np.abs(zb - k) < 1e-3)
        img[sh] *= (0.55 + 0.45 * np.clip(dist / 0.5, 0, 1))[sh][:, None]
    return (img * dusk).astype(np.float32), zb


def _spin(p, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    p = np.asarray(p, float)
    return np.stack([p[..., 0] * c - p[..., 2] * s, p[..., 1], p[..., 0] * s + p[..., 2] * c], -1)


def _splat(img, zb, cam, pos, rgb, a, add):
    """Pontos densos -> média por pixel, com teste de profundidade."""
    p = cam.project(pos)
    ok = (p[:, 2] > 0.12) & (a > 1e-4) & np.isfinite(p).all(1)
    px, py, z, rgb, a0 = p[ok, 0], p[ok, 1], p[ok, 2], rgb[ok], a[ok]
    ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
    k = (ix >= 0) & (ix < cam.w) & (iy >= 0) & (iy < cam.h)
    if not k.any():
        return
    ix, iy, z, rgb, a0 = ix[k], iy[k], z[k], rgb[k], a0[k]
    x0, y0, W, H = ix.min(), iy.min(), ix.max() - ix.min() + 1, iy.max() - iy.min() + 1          # só o retângulo tocado
    vis = z < zb[iy, ix] + 0.05
    idx, n = ((iy - y0) * W + ix - x0)[vis], W * H
    m = np.maximum(np.bincount(idx, minlength=n), 1)
    A = (np.bincount(idx, weights=a0[vis], minlength=n) / m).reshape(H, W).astype(np.float32)
    C = np.stack([np.bincount(idx, weights=(a0 * rgb[:, c])[vis], minlength=n) / m for c in range(3)], 1).reshape(H, W, 3).astype(np.float32)
    part = img[y0:y0 + H, x0:x0 + W]
    if add:
        part += C
    else:
        _over(part, C / np.maximum(A, 1e-6)[..., None], A)


def _size(cam, pts, span):
    """Quantos pontos por eixo para não pontilhar: a extensão projetada."""
    p = cam.project(pts.reshape(-1, 3)).reshape(*pts.shape[:2], 3)
    p[..., :2] = np.clip(p[..., :2], -cam.w, 2 * cam.w)
    across = np.abs(np.diff(p[..., :2], axis=0)).sum(-1).sum(0).max()
    along = np.abs(np.diff(p[..., :2], axis=1)).sum(-1).sum(1).max()
    return int(min(3000, max(8, along * span))), int(min(900, max(3, across * span)))


class Stage:
    fine = 1.6                                                                  # pontos por pixel das malhas; 1,2 no rascunho
    def __init__(self, skill, size=(854, 480), dusk=0.72, mod=None):
        self.skill, self.size, self.dusk = skill, size, dusk
        self.mod = mod or load(skill)
        self.fxs = {f.ident: f for f in self.mod.fx()}
        self.sprites = _sprites(self.mod)
        #  `own_view: false`: some na primeira pessoa de quem conjura
        self.hidden = {i: {l["name"] for l in f.layers if l.get("own_view") is False} for i, f in self.fxs.items()}
        self.own = False

    def _texture(self, pt, ident, u, v):
        tex = pt._texture(ident)
        th, tw = tex.shape[:2]
        return tex[np.floor((v - np.floor(v)) * th).astype(int) % th, np.floor((u - np.floor(u)) * tw).astype(int) % tw]

    def _effect(self, img, zb, cam, p, res, pt, k, t):
        f = self.fxs[p.ident]
        at, yaw, radius = p.live(t) if p.live else (p.at, p.yaw, p.radius)
        at = np.asarray(at, float)
        scale = (radius / f.radius) if radius else 1.0
        put = lambda q: _spin(q, yaw) + at                                      # noqa: E731
        eye = _spin(cam.eye - at, -yaw)
        pick = lambda lst: lst[k] if k < len(lst) else ()                         # noqa: E731
        if pick(res.decals):
            keep, preview.DECAL_PPB = preview.DECAL_PPB, DECAL_PPB
            top, add, ext = pt.decal_top(pick(res.decals), f.radius * scale, k, _tick_of(res, k))
            preview.DECAL_PPB = keep
            if top is not None:
                with np.errstate(divide="ignore", invalid="ignore"):
                    d = np.where(cam.rays[..., 1] < -1e-4, (at[1] - cam.eye[1]) / cam.rays[..., 1], 1e7)
                q = _spin(cam.eye + cam.rays * np.minimum(d, 1e4)[..., None] - at, -yaw)
                i, j = np.floor((q[..., 2] + ext) * DECAL_PPB).astype(int), np.floor((q[..., 0] + ext) * DECAL_PPB).astype(int)
                ok = (d < zb + 0.05) & (i >= 0) & (j >= 0) & (i < top.shape[0]) & (j < top.shape[1])
                i, j = np.where(ok, i, 0), np.where(ok, j, 0)
                _over(img, top[i, j, :3], top[i, j, 3] * ok)
                img += add[i, j] * ok[..., None]
        path = p.path(t) if callable(p.path) else p.path
        for L, tt in pick(res.meshes):
            if L.form == "sheet":
                L.path = None if path is None else _spin(np.asarray(path, float) - at, -yaw)
            if L.alpha.at(tt) <= 0.003:
                continue
            if L.form == "sheet":
                L.look = {"eye": eye}
            args = (tt, k, pt.seed, f.radius, scale)
            seg, rings = _size(cam, put(L.surface(*args, 32, 4)[0]), self.fine)
            pos, nrm, u, v, al = L.surface(*args, seg, rings)
            s = self._texture(pt, L.texture, u, v).reshape(-1, 4)
            P = put(pos).reshape(-1, 3)
            if getattr(L, "clear", (0, 0))[1] > 0:
                near, far = L.clear
                al = al * float(np.clip((np.linalg.norm(np.asarray(at, float) - cam.eye) - near) / (far - near), 0, 1))
            if L.tether or L.rim is not None:                                     # colada na câmera a tinta some, como no jogo
                al = al * np.clip((np.linalg.norm(P - cam.eye, axis=1) - 0.35) / 0.8, 0, 1).reshape(al.shape)
            if L.shaded:                                                          # volume: silhueta e só a parede da frente
                c, al, face = L.shade(pos, L.color.at(tt), al, eye, tt)
                rgb, a, sel = s[:, :3] * c.reshape(-1, 3).astype(np.float32), s[:, 3] * al.reshape(-1), face.reshape(-1)
                _splat(img, zb, cam, P[sel], rgb[sel], a[sel], L.blend == "additive")
                continue
            rgb, a = s[:, :3] * np.asarray(L.color.at(tt), np.float32), s[:, 3] * al.reshape(-1)
            if L.form in ("funnel", "cylinder", "cone", "sphere"):
                face = np.einsum("ij,ij->i", _spin(nrm, yaw).reshape(-1, 3), cam.eye - P) > 0
                for sel in (~face, face):
                    _splat(img, zb, cam, P[sel], rgb[sel], a[sel], L.blend == "additive")
            else:
                _splat(img, zb, cam, P, rgb, a, L.blend == "additive")
        for L, pts, length, now in pick(res.ribbons):
            P = put(np.asarray([q[:3] for q in pts], float))
            S = np.asarray([q[3] for q in pts], float)
            pp = cam.project(P)
            if pp[:, 2].min() < 0.15:
                continue
            n = int(min(1500, max(6, np.hypot(*np.diff(pp[:, :2], axis=0).T).sum() * 1.6)))
            s = np.linspace(0, length, n)
            C = np.stack([np.interp(s, S, P[:, j]) for j in range(3)], 1)
            side = np.cross(np.gradient(C, axis=0), cam.eye - C)
            side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
            uu = s / max(length, 1e-6)
            half = np.maximum(0, np.array([L.width.at(x) for x in uu])) / 2
            m = int(max(3, half.max() * 2 * cam.foc / max(0.3, pp[:, 2].min()) * 1.6))
            ac = np.linspace(0, 1, m)
            pos = C[:, None] + side[:, None] * (half[:, None, None] * (ac[None, :, None] * 2 - 1))
            U, V = np.broadcast_to(ac * (1 - 1e-6), (n, m)), np.broadcast_to((s / L.uv_length - L.scroll * now)[:, None], (n, m))
            smp = self._texture(pt, L.texture, U, V).reshape(-1, 4)
            col = np.repeat(np.array([L.color.at(x) for x in uu], np.float32), m, 0)
            al = np.repeat(np.array([L.alpha.at(x) for x in uu], np.float32), m)
            #  a fita some colada na câmera, como no jogo
            al = al * np.clip((np.linalg.norm(pos.reshape(-1, 3) - cam.eye, axis=1) - 0.4) / 0.8, 0, 1)
            _splat(img, zb, cam, pos.reshape(-1, 3), smp[:, :3] * col, smp[:, 3] * al, L.blend == "additive")
        todo = [(q[0:3], 2 * q[3], q[4], q[5], q[7], ("p", q[6], q[8])) for q in pick(res.frames)
                if not (self.own and q[11] in self.hidden[p.ident])]
        for item in pick(res.lights):
            L, tt, a = item[:3]
            o = np.asarray(item[4] if len(item) > 4 else (0, 0, 0), float) + np.asarray(L.offset, float)
            todo.append((o, L.size.at(tt), L.color.at(tt), a, True, ("l", L.texture, item[5] if len(item) > 5 else 0, L.d.get("depth", True))))
        if todo:
            W = put(np.asarray([np.asarray(q[0], float) for q in todo]))
            pr = cam.project(W)
            for i in np.argsort(-pr[:, 2]):
                _, s, rgb, a, add, spr = todo[i]
                z = pr[i, 2]
                if z < 0.3 or a <= 0.003:
                    continue
                px = cam.foc * s / z
                n = max(1, int(round(px)))
                if n > 700:
                    continue
                if spr[0] == "p":
                    tx, ta = pt._sprite(spr[1], n, spr[2])
                else:
                    im = self.sprites.texture(spr[1]).convert("RGB").resize((n, n), Image.BILINEAR)
                    if spr[2]:
                        im = im.rotate(-math.degrees(spr[2]), Image.BILINEAR)
                    tx, ta = np.asarray(im, np.float32) / 255, np.ones((n, n, 1), np.float32)
                x0, y0 = int(round(pr[i, 0] - n / 2)), int(round(pr[i, 1] - n / 2))
                X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(cam.w, x0 + n), min(cam.h, y0 + n)
                if X1 <= X0 or Y1 <= Y0:
                    continue
                vis = (z < zb[Y0:Y1, X0:X1] + 0.05)[..., None] if spr[0] == "p" or spr[3] else 1.0
                cut = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
                al = ta[cut] * a * min(1.0, px * px) * vis
                reg = img[Y0:Y1, X0:X1]
                if not add:
                    reg *= 1 - al
                reg += tx[cut] * np.asarray(rgb, np.float32) * al
        return pick(res.screens), res.shake[k] if k < len(res.shake) else 0.0

    def render(self, total, view, figures, plays, out, picks=(), label=None, crosshair=False, extra_sounds=()):
        from forge.sound import bank, mix
        self.own = crosshair
        runs = []
        for n, p in enumerate(plays):
            f = self.fxs[p.ident]
            old = f.hold
            if p.hold is not None and f.sustain:
                f.hold = p.hold
            res = sim.simulate(f, self.sprites.frames, seed=p.seed + n, radius=p.radius, ground="#5f8f3a", motion=p.motion,
                               sources=[] if p.path is None or callable(p.path) else [tuple(np.subtract(q, p.at)) for q in p.path])
            f.hold = old
            runs.append((p, res, Painter(self.sprites, Cam(0, 30, 20, (0, 0, 0), (8, 8)), (8, 8), seed=p.seed + n, scale=res.scale)))
        frames, last, base = [], None, None
        for t in range(total):
            v, figs = view(t), figures(t)
            key = repr((v, [(f.at, f.yaw, round(f.hurt, 2)) for f in figs]))
            cam = _Camera(v, self.size)
            if key != last:
                base, last = _world(cam, figs, self.dusk), key
            img, zb = base[0].copy(), base[1]
            shake, screens = 0.0, []
            for p, res, pt in runs:
                k = t - p.tick
                if 0 <= k < len(res.frames) and (p.stop is None or t < p.stop):
                    s, q = self._effect(img, zb, cam, p, res, pt, k, t)
                    screens.append((pt, s))
                    shake += q
            np.clip(img, 0, 1, out=img)
            for pt, s in screens:
                if s:
                    img = pt.screens(img, s)
            img = Painter.shake(img, shake, t)
            im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
            d = ImageDraw.Draw(im)
            if crosshair:
                cx, cy = self.size[0] // 2, self.size[1] // 2
                d.line((cx - 7, cy, cx + 7, cy), fill=(235, 235, 235), width=2)
                d.line((cx, cy - 7, cx, cy + 7), fill=(235, 235, 235), width=2)
            if label:
                d.text((8, self.size[1] - 18), label(t), fill=(235, 230, 245))
            frames.append(im)
        hits = [(s.tick + p.tick, s.sound, s.volume * p.volume, s.pitch,
                 None if s.until is None else min(s.until + p.tick, p.stop or 10 ** 6))
                for p, res, _ in runs if p.sound for s in res.sounds if p.stop is None or s.tick + p.tick < p.stop]
        ours = {r.sound.id: r.audio for r in (bank.render(s) for s in self.mod.sounds())}
        audio, missing = mix.track(hits + list(extra_sounds), len(frames), ours)
        path = OUT / self.skill / f"{self.skill}_{out}.mp4"
        path.parent.mkdir(parents=True, exist_ok=True)
        mix.video(frames, audio, path)
        if picks:
            cols = 3
            W, H = self.size
            sheet = Image.new("RGB", (W * cols, H * math.ceil(len(picks) / cols)))
            for i, t in enumerate(picks):
                sheet.paste(frames[min(t, total - 1)], (i % cols * W, i // cols * H))
            sheet.save(path.with_suffix(".png"))
        print("ok", path, f"(sem som: {missing})" if missing else "")
        return frames


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    load(argv[0]).stage(*argv[1:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
