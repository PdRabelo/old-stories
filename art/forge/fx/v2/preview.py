"""Prévia offline aproximada de um efeito V2 (6.1): quadros, GIF, cartão, vista de cima e orçamento.

O que é fiel: geometria, tempo e sorteios (a simulação é a conta do Java com o mesmo gerador), o sprite de
verdade de cada partícula, a cor por OKLab e a **mistura aditiva somada** (aditivo soma e satura; translúcido
cobre, de trás para a frente, antes do aditivo). O decalque sai no chão plano, com a textura de verdade (perto,
em 16 pixels por bloco), a mesma borda e as pegadas do andarilho (`PREVIEW["walker"]`, a caixa que anda).
A malha é a mesma superfície do jogo amostrada em pontos densos (cada face, a da frente e a de trás, vira uma
camada translúcida por pixel, ordenadas pela distância), com a textura de verdade, sem a luz direcional do
shader de entidade; os destroços são cubos e cartões da cor do chão da prévia. Raio: as mesmas linhas, brilho
largo borrado e núcleo fino, somados; luz: a textura de verdade somada; tela: a cor por cima do quadro (a câmera
da prévia conta como "perto"); tremor: o quadro deslocado ~3 pixels por grau, só para ver quando treme.
O que não é: brilho real na tela (sem bloom, névoa, luz do mundo nem shaders), tremor, som. O veredito final é
no jogo (`/osfx play <id> [raio] loop [lento]`).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..preview import FONT, FONT_BIG, Cam, _box, _ground, FIGURE, MOB, SKY
from . import sim
from .sim import Result

DECAL_PPB = 16           # pixels por bloco do decalque visto de cima (texturas da forja: 16 por bloco)

QUALITIES = (("alta", 1.0), ("média", 0.6), ("baixa", 0.3))
LIVE_WARN = 2000


class Painter:
    """Desenha partículas com o sprite delas, em ponto flutuante (0..1, sRGB como o framebuffer do jogo)."""

    def __init__(self, sprites, cam: Cam, size, seed=7, scale=1.0, ground=(0.592, 0.427, 0.302)):
        self.sprites, self.cam, self.size = sprites, cam, size
        self.ground_rgb = ground
        self.seed, self.scale = seed, scale
        self.cache = {}
        self.grids = {}
        bg = Image.new("RGB", size, SKY)
        d = ImageDraw.Draw(bg)
        _ground(d, cam, size)
        over = Image.new("RGBA", size, (0, 0, 0, 0))
        od = ImageDraw.Draw(over)
        _box(od, cam, (-1.6, 0, 0), (0.6, 1.8, 0.6), FIGURE, alpha=110)     # conjurador, atrás do efeito
        _box(od, cam, (0, 0, 2.6), (0.9, 1.3, 0.9), MOB, alpha=90)          # mob de referência ao lado
        self.background = np.asarray(Image.alpha_composite(bg.convert("RGBA"), over).convert("RGB"),
                                     np.float32) / 255.0

    def _sprite(self, frame, d, roll):
        r = int(round(roll / (math.pi / 8))) % 16 if d >= 4 else 0
        key = (frame, d, r)
        if key not in self.cache:
            img = _debris_sprite(frame) if frame.startswith("@") else self.sprites.image(frame)
            if img is None:
                img = Image.new("RGBA", (8, 8), (255, 0, 255, 255))   # sprite que falta: magenta
            img = img.resize((d, d), Image.NEAREST if d > img.width else Image.LANCZOS)      # ampliado fica em pixel, como no jogo
            if r:
                img = img.rotate(r * 22.5, Image.BILINEAR)
            a = np.asarray(img, np.float32) / 255.0
            self.cache[key] = (a[..., :3], a[..., 3:4])
        return self.cache[key]

    # ------------------------------------------------------------------------------------------ decalque

    def _grid(self, L, radius):
        """Vértices da malha (chão plano) no espaçamento da subdivisão: distância e ruído da borda, uma vez."""
        key = id(L)
        if key not in self.grids:
            n = L.subdiv
            ext = radius * L.radius.max() * (1 + L.noise) + 0.5
            k = int(math.ceil(ext * n))
            ax = np.arange(-k, k + 1) / n
            xs, zs = np.meshgrid(ax, ax)
            wob = np.array([[L.wobble(self.seed, x, z) for x in ax] for z in ax])
            self.grids[key] = (ax, np.hypot(xs, zs), wob, k / n)
        return self.grids[key]

    def _texture(self, ident):
        key = ("tex", ident)
        if key not in self.cache:
            img = self.sprites.texture(ident)
            if img is None:
                img = Image.new("RGBA", (2, 2), (255, 0, 255, 255))
            self.cache[key] = np.asarray(img.convert("RGBA"), np.float32) / 255.0
        return self.cache[key]

    def decal_top(self, frame_decals, radius, k=0, tick=0):
        """Os decalques do tick vistos de cima: imagem RGBA (0..1, não pré-multiplicada), a soma dos passes aditivos
        (RGB) e a extensão (blocos)."""
        out, ext = None, 0.0
        for L, t, prints in frame_decals:
            ax, dist, wob, e = self._grid(L, radius)
            ext = max(ext, e)
        if not frame_decals:
            return None, None, 0.0
        P = DECAL_PPB
        npx = int(round(2 * ext * P))
        px = (np.arange(npx) + 0.5) / P - ext
        X, Z = np.meshgrid(px, px)
        acc = np.zeros((npx, npx, 4), np.float32)
        add = np.zeros((npx, npx, 3), np.float32)
        for L, t, prints in frame_decals:
            ax, dist, wob, e = self._grid(L, radius)
            r = radius * L.radius.at(t)
            mask_v, rim_v = L.mask(dist, wob, r), L.rim(dist, wob, r)
            m = _bilinear(mask_v, ax, X, Z)
            f = _bilinear(rim_v, ax, X, Z)
            for pi, ps in enumerate(L.passes):
                alpha = L.pass_alpha(pi, t, self.seed, tick)
                if alpha <= 0.003:
                    continue
                tex = self._texture(ps["texture"])
                th, tw = tex.shape[:2]
                if ps["local"]:
                    half = ps["tile"] * radius
                    c, s = math.cos(ps["spin"] * k), math.sin(ps["spin"] * k)
                    u = 0.5 + (X * c + Z * s) / (2 * half)
                    v = 0.5 + (-X * s + Z * c) / (2 * half)
                else:
                    u = X / ps["tile"] + ps["scroll"][0] * k
                    v = Z / ps["tile"] + ps["scroll"][1] * k
                tx = np.floor((u - np.floor(u)) * tw).astype(int) % tw
                ty = np.floor((v - np.floor(v)) * th).astype(int) % th
                sample = tex[ty, tx]
                col = np.asarray(ps["color"].at(t), np.float32)
                rgb = sample[..., :3] * col
                a = sample[..., 3] * alpha * m
                if ps["rim"] == "tint":
                    rc = np.asarray(L.rim_color, np.float32)
                    col_f = col + (rc - col) * f[..., None]
                    rgb = sample[..., :3] * col_f
                elif ps["rim"] == "fade":
                    a = a * (1 - f)
                if ps["additive"]:
                    #  soma ONE, ONE: o RGB da textura (preta onde é transparente) vezes a cor × alfa do vértice
                    va = alpha * m * ((1 - f) if ps["rim"] == "fade" else 1)
                    add += rgb * va[..., None]
                else:
                    _over(acc, rgb, a)
            if L.prints and prints:
                self._prints(acc, L, prints, radius, r, ext)
        return acc, add, ext

    def _prints(self, acc, L, prints, radius, r, ext):
        pr = L.prints
        tex = self.sprites.texture(pr["texture"])
        if tex is None:
            return
        P = DECAL_PPB
        h = pr["size"]
        for x, z, yaw, age in prints:
            t = min(1.0, max(0.0, age / pr["life"]))
            m = float(L.mask(np.array([math.hypot(x, z)]), np.array([L.wobble(self.seed, x, z)]), r)[0])
            a = pr["alpha"].at(t) * m
            if a <= 0.003:
                continue
            w_px, l_px = max(1, int(round(1.2 * h * P))), max(1, int(round(2 * h * P)))
            spr = tex.convert("RGBA").resize((w_px, l_px), Image.NEAREST)
            spr = spr.rotate(math.degrees(math.atan2(-math.cos(yaw), -math.sin(yaw))), Image.NEAREST, expand=True)
            arr = np.asarray(spr, np.float32) / 255.0
            cx, cy = (x + ext) * P, (z + ext) * P
            x0, y0 = int(round(cx - arr.shape[1] / 2)), int(round(cy - arr.shape[0] / 2))
            H, W = acc.shape[:2]
            sx0, sy0 = max(0, -x0), max(0, -y0)
            x1, y1 = min(W, x0 + arr.shape[1]), min(H, y0 + arr.shape[0])
            if x1 <= max(0, x0) or y1 <= max(0, y0):
                continue
            sub = arr[sy0:sy0 + (y1 - max(0, y0)), sx0:sx0 + (x1 - max(0, x0))]
            col = np.asarray(pr["color"].at(t), np.float32)
            _over(acc[max(0, y0):y1, max(0, x0):x1], sub[..., :3] * col, sub[..., 3] * a)

    def ground(self, img, frame_decals, radius, walker=None, k=0, tick=0):
        """Decalque (deitado no chão da câmera) e o andarilho, por cima do fundo e antes das partículas."""
        top, add, ext = self.decal_top(frame_decals, radius, k, tick)
        h, w = img.shape[:2]
        if top is not None:
            P = DECAL_PPB
            cam = self.cam
            R = cam.R
            M = np.array([[R[0][0], R[0][2]], [R[1][0], R[1][2]]])
            Mi = np.linalg.inv(M)

            def world(sx, sy):
                a = (sx - w / 2) / cam.ppb + R[0][1] * cam.center[1]
                b = (h * 0.72 - sy) / cam.ppb + R[1][1] * cam.center[1]
                xz = Mi @ np.array([a, b])
                return (xz[0] + cam.center[0] + ext) * P, (xz[1] + cam.center[2] + ext) * P

            o, ex, ey = world(0, 0), world(1, 0), world(0, 1)
            coeffs = (ex[0] - o[0], ey[0] - o[0], o[0], ex[1] - o[1], ey[1] - o[1], o[1])
            src = Image.fromarray((np.clip(top, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
            warped = np.asarray(src.transform((w, h), Image.AFFINE, coeffs, Image.NEAREST), np.float32) / 255.0
            _over(img, warped[..., :3], warped[..., 3])
            if add is not None and add.max() > 0:
                srca = Image.fromarray((np.clip(add, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
                wa = np.asarray(srca.transform((w, h), Image.AFFINE, coeffs, Image.NEAREST), np.float32) / 255.0
                img += wa
                np.clip(img, 0, 1, out=img)
        if walker is not None:
            over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            _box(ImageDraw.Draw(over), self.cam, (walker[0], 0, walker[1]), (0.6, 1.8, 0.6), FIGURE, alpha=150)
            arr = np.asarray(over, np.float32) / 255.0
            _over(img, arr[..., :3], arr[..., 3])
        return img

    # ------------------------------------------------------------------------------------------ malha

    def meshes(self, img, frame_meshes, k, R0):
        """Malhas do tick (`FxMeshLayer`): pontos densos na superfície, uma camada por face (frente e trás) por
        malha, média por pixel, compostas da mais longe para a mais perto (o jogo não escreve profundidade)."""
        h, w = img.shape[:2]
        cam = self.cam
        subs = []
        for L, t in frame_meshes:
            if L.alpha.at(t) <= 0.003:
                continue
            R = R0 * self.scale * L.radius.at(t) * max(1.0, L.profile.max())
            H = L.height.at(t) * self.scale
            seg = int(min(4096, max(L.segments * 3, math.ceil(2 * math.pi * max(R, 0.1) * cam.ppb * 1.2))))
            rings = int(min(240, max(L.rings * 3, math.ceil(max(H, R) * cam.ppb * 1.2))))
            if L.form == "sheet":
                L.look = tuple(cam.R[2])
            pos, nrm, u, v, alpha = L.surface(t, k, self.seed, R0, self.scale, seg, rings)
            tex = self._texture(L.texture)
            th, tw = tex.shape[:2]
            tx = np.floor((u - np.floor(u)) * tw).astype(int) % tw
            ty = np.floor((v - np.floor(v)) * th).astype(int) % th
            sample = tex[ty, tx].reshape(-1, 4)
            col = np.asarray(L.color.at(t), np.float32)
            if L.ground_tint > 0:
                col = col * (1 + (np.asarray(self.ground_rgb, np.float32) - 1) * L.ground_tint)
            front = None
            if L.shaded:                                  # volume (`rim`, `soft`): só a parede da frente, como no jogo
                eye = np.asarray(cam.R[2], float) * 1e4
                col, alpha, front = L.shade(pos, col, alpha, eye, t)
                col, front = col.reshape(-1, 3).astype(np.float32), front.reshape(-1)
            rgb = sample[:, :3] * col
            a = sample[:, 3] * alpha.reshape(-1)
            pts = cam.project(pos.reshape(-1, 3))
            facing = nrm.reshape(-1, 3) @ cam.R[2] > 0
            add = L.blend == "additive"
            groups = (front,) if front is not None else (facing, ~facing) if L.form in MESH_TUBES or L.form == "sphere" else (np.ones(len(a), bool),)
            for sel in groups:
                if not sel.any():
                    continue
                px = np.round(pts[sel, 0]).astype(int)
                py = np.round(pts[sel, 1]).astype(int)
                acc_ca = np.zeros((h * w, 3), np.float32)
                acc_a = np.zeros(h * w, np.float32)
                cnt = np.zeros(h * w, np.float32)
                for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    x, y = px + dx, py + dy
                    ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
                    idx = y[ok] * w + x[ok]
                    aa = a[sel][ok]
                    acc_a += np.bincount(idx, weights=aa, minlength=h * w)
                    cnt += np.bincount(idx, minlength=h * w)
                    for ch in range(3):
                        acc_ca[:, ch] += np.bincount(idx, weights=aa * rgb[sel][ok, ch], minlength=h * w)
                hit = cnt > 0
                layer_a = np.where(hit, acc_a / np.maximum(cnt, 1), 0).reshape(h, w)
                layer_rgb = (acc_ca / np.maximum(acc_a, 1e-6)[:, None]).reshape(h, w, 3)
                subs.append((float(pts[sel, 2].mean()), add, layer_rgb, layer_a))
        for _, add, rgb, a in sorted(subs, key=lambda x: x[0]):
            if add:
                img += rgb * a[..., None]
            else:
                _over(img, rgb, a)
            np.clip(img, 0, 1, out=img)
        return img

    def ribbons(self, img, frame_ribbons):
        """Fitas do quadro (`FxRibbonLayer`): a tira virada para a câmera amostrada em pontos densos (como a malha),
        com a textura, a cor e o alfa ao longo dela; translúcida cobre, aditiva soma."""
        h, w = img.shape[:2]
        cam = self.cam
        view = np.asarray(cam.R[2], np.float64)
        for L, pts, length, now in frame_ribbons:
            P = np.asarray([p[:3] for p in pts], np.float64)
            S = np.asarray([p[3] for p in pts], np.float64)
            step = max(0.01, 0.7 / cam.ppb)
            n = max(2, int(math.ceil(length / step)) + 1)
            s = np.linspace(0.0, length, n)
            C = np.stack([np.interp(s, S, P[:, j]) for j in range(3)], axis=1)
            tan = np.gradient(C, axis=0)
            side = np.cross(tan, view)
            norm = np.linalg.norm(side, axis=1, keepdims=True)
            side = np.where(norm > 1e-9, side / np.maximum(norm, 1e-9), np.array([0.0, 1.0, 0.0]))
            u = s / max(length, 1e-6)
            half = np.maximum(0.0, np.asarray([L.width.at(x) for x in u])) * self.scale / 2
            m = max(3, int(math.ceil(2 * half.max() * cam.ppb * 1.4)) + 1)
            across = np.linspace(0.0, 1.0, m)
            pos = C[:, None, :] + side[:, None, :] * (half[:, None, None] * (across[None, :, None] * 2 - 1))
            tex = self._texture(L.texture)
            th, tw = tex.shape[:2]
            v = s / (L.uv_length * self.scale) - L.scroll * now
            tx = np.floor(np.broadcast_to(across[None, :], (n, m)) * (tw - 1e-6)).astype(int) % tw
            ty = np.floor((np.broadcast_to(v[:, None], (n, m)) % 1.0) * th).astype(int) % th
            sample = tex[ty, tx].reshape(-1, 4)
            col = np.asarray([L.color.at(x) for x in u], np.float32)
            al = np.clip(np.asarray([L.alpha.at(x) for x in u], np.float32), 0, 1)
            rgb = sample[:, :3] * np.repeat(col, m, axis=0)
            a = sample[:, 3] * np.repeat(al, m)
            pp = cam.project(pos.reshape(-1, 3))
            px = np.round(pp[:, 0]).astype(int)
            py = np.round(pp[:, 1]).astype(int)
            ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
            idx = py[ok] * w + px[ok]
            acc_a = np.bincount(idx, weights=a[ok], minlength=h * w)
            cnt = np.bincount(idx, minlength=h * w)
            acc = np.stack([np.bincount(idx, weights=a[ok] * rgb[ok, c], minlength=h * w) for c in range(3)], 1)
            layer_a = np.where(cnt > 0, acc_a / np.maximum(cnt, 1), 0).reshape(h, w).astype(np.float32)
            layer_rgb = (acc / np.maximum(acc_a, 1e-6)[:, None]).reshape(h, w, 3).astype(np.float32)
            if L.blend == "additive":
                img += layer_rgb * layer_a[..., None]
            else:
                _over(img, layer_rgb, layer_a)
            np.clip(img, 0, 1, out=img)
        return img

    def blades(self, img, frame_blades):
        """Rastros de lâmina do quadro (`FxBladeLayer`): a faixa punho-ponta pelas amostras, pontos densos com a
        textura (u do punho à ponta, v na idade), a cor e o alfa na idade; translúcida cobre, aditiva soma."""
        h, w = img.shape[:2]
        cam = self.cam
        for L, strip in frame_blades:
            if L.line > 0:                                  # tira virada para a câmera em cima do osso
                (a, b, u), = strip
                p, q = cam.project(np.asarray([a, b], np.float64))[:, :2]
                d, half = q - p, max(0.75, L.line * self.scale * cam.ppb / 2)
                size = np.hypot(*d)
                if size < 1:
                    continue
                y, x = np.mgrid[0:h, 0:w] + 0.5
                s = ((x - p[0]) * d[0] + (y - p[1]) * d[1]) / size ** 2
                v = ((y - p[1]) * d[0] - (x - p[0]) * d[1]) / size / half * 0.5 + 0.5
                ok = (s >= 0) & (s < 1) & (v >= 0) & (v < 1)
                tex = self._texture(L.texture)
                t = tex[(np.clip(v, 0, 0.999) * tex.shape[0]).astype(int), (np.clip(s, 0, 0.999) * tex.shape[1]).astype(int)]
                rgb = (t[..., :3] * np.asarray(L.color.at(u), np.float32)).astype(np.float32)
                al = np.where(ok, t[..., 3] * float(np.clip(L.alpha.at(u), 0, 1)), 0).astype(np.float32)
                if L.blend == "additive":
                    img += rgb * al[..., None]
                else:
                    _over(img, rgb, al)
                np.clip(img, 0, 1, out=img)
                continue
            A = np.asarray([s[0] for s in strip], np.float64)
            B = np.asarray([s[1] for s in strip], np.float64)
            age = np.asarray([s[2] for s in strip], np.float64)
            vee = np.asarray(L.vs(strip), np.float64)
            if L.edge:
                A, B = L.facing(A, B, np.asarray(getattr(cam, "eye", (0.0, 60.0, 60.0)), float))
            span = max(np.linalg.norm(B - A, axis=1).max(), 1e-3)
            path = np.linalg.norm(np.diff(B, axis=0), axis=1).max() * (len(B) - 1)     # o trecho mais rápido não fica pontilhado
            n = max(2, int(math.ceil(path * cam.ppb / 0.6)) + 1)
            m = max(3, int(math.ceil(span * cam.ppb / 0.6)) + 1)
            src = np.linspace(0.0, len(strip) - 1, n)
            j0 = np.floor(src).astype(int).clip(0, len(strip) - 2)
            f = (src - j0)[:, None]
            Ai = A[j0] * (1 - f) + A[j0 + 1] * f
            Bi = B[j0] * (1 - f) + B[j0 + 1] * f
            ai = age[j0] * (1 - f[:, 0]) + age[j0 + 1] * f[:, 0]
            across = np.linspace(0.0, 1.0, m)
            pos = Ai[:, None, :] + (Bi - Ai)[:, None, :] * across[None, :, None]
            tex = self._texture(L.texture)
            th, tw = tex.shape[:2]
            tx = np.floor(np.broadcast_to(across[None, :], (n, m)) * (tw - 1e-6)).astype(int) % tw
            vi = vee[j0] * (1 - f[:, 0]) + vee[j0 + 1] * f[:, 0]
            ty = np.floor(np.broadcast_to(vi[:, None], (n, m)).clip(0, 0.9999) * th).astype(int) % th
            sample = tex[ty, tx].reshape(-1, 4)
            col = np.asarray([L.color.at(x) for x in ai], np.float32)
            al = np.clip(np.asarray([L.alpha.at(x) for x in ai], np.float32), 0, 1)
            rgb = sample[:, :3] * np.repeat(col, m, axis=0)
            a = sample[:, 3] * np.repeat(al, m)
            pp = cam.project(pos.reshape(-1, 3))
            px = np.round(pp[:, 0]).astype(int)
            py = np.round(pp[:, 1]).astype(int)
            ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
            idx = py[ok] * w + px[ok]
            acc_a = np.bincount(idx, weights=a[ok], minlength=h * w)
            cnt = np.bincount(idx, minlength=h * w)
            acc = np.stack([np.bincount(idx, weights=a[ok] * rgb[ok, c], minlength=h * w) for c in range(3)], 1)
            layer_a = np.where(cnt > 0, acc_a / np.maximum(cnt, 1), 0).reshape(h, w).astype(np.float32)
            layer_rgb = (acc / np.maximum(acc_a, 1e-6)[:, None]).reshape(h, w, 3).astype(np.float32)
            if L.blend == "additive":
                img += layer_rgb * layer_a[..., None]
            else:
                _over(img, layer_rgb, layer_a)
            np.clip(img, 0, 1, out=img)
        return img

    # ------------------------------------------------------------------------------------------ raio e luz

    def bolts(self, img, frame_bolts):
        """Raios do tick (`FxBoltLayer`): brilho largo borrado e núcleo fino, somados."""
        h, w = img.shape[:2]
        ppb = self.cam.ppb
        for L, t, bolts in frame_bolts:
            a = max(0.0, L.alpha.at(t))
            if a <= 0.003:
                continue
            glow_rgb = np.asarray(L.color.at(t), np.float32)
            core_rgb = np.asarray(L.core, np.float32)
            for bolt in bolts:
                k = a * min(1.0, bolt.intensity)
                for line, wm in zip(bolt.lines, bolt.widths):
                    pts = self.cam.project(line)
                    xy = [(float(x), float(y)) for x, y in pts[:, :2]]
                    for width, rgb, gain, blur in (
                            (L.glow_w * self.scale * wm, glow_rgb, 0.55 * 0.6, 0.35),
                            (L.core_w * self.scale * max(0.5, wm), core_rgb, 0.85, 0.0)):
                        px = width * ppb
                        mask = Image.new("L", (w, h), 0)
                        ImageDraw.Draw(mask).line(xy, fill=255, width=max(1, int(round(px))), joint="curve")
                        if blur > 0:
                            mask = mask.filter(ImageFilter.GaussianBlur(max(0.6, px * blur)))
                        m = np.asarray(mask, np.float32) / 255.0
                        if px < 1:
                            m *= px
                        img += m[..., None] * rgb * (k * gain)
        np.clip(img, 0, 1, out=img)
        return img

    def lights(self, img, frame_lights):
        """Luzes do tick (`FxLightLayer`): a textura de verdade (soma `ONE, ONE`: o RGB conta, o alfa não)."""
        h, w = img.shape[:2]
        for item in frame_lights:
            L, t, a, strikes = item[:4]
            origin = item[4] if len(item) > 4 else (0.0, 0.0, 0.0)
            ang = item[5] if len(item) > 5 else 0.0
            d = max(2, int(round(L.size.at(t) * self.scale * self.cam.ppb)))
            step = round(math.degrees(ang) / 5) * 5 % 360 if ang else 0      # giro (spin) em degraus de 5 graus
            key = ("light", L.texture, d, step)
            if key not in self.cache:
                tex = self.sprites.texture(L.texture)
                if tex is None:
                    tex = Image.new("RGBA", (2, 2), (255, 0, 255, 255))
                tex = tex.convert("RGB").resize((d, d), Image.BILINEAR)
                if step:
                    tex = tex.rotate(-step, resample=Image.BILINEAR)     # o jogo gira no sentido horário
                self.cache[key] = np.asarray(tex, np.float32) / 255.0
            spr = self.cache[key]
            col = np.asarray(L.color.at(t), np.float32) * a
            o = L.offset
            centers = [(s[0] + o[0] * self.scale, s[1] + o[1] * self.scale, s[2] + o[2] * self.scale)
                       for s in strikes] if L.at_strikes else [(origin[0] + o[0] * self.scale,
                                                                  origin[1] + o[1] * self.scale,
                                                                  origin[2] + o[2] * self.scale)]
            if not centers:
                continue
            pts = self.cam.project(centers)
            for cx, cy in pts[:, :2]:
                x0, y0 = int(round(cx - d / 2)), int(round(cy - d / 2))
                sx0, sy0 = max(0, -x0), max(0, -y0)
                x1, y1 = min(w, x0 + d), min(h, y0 + d)
                if x1 <= max(0, x0) or y1 <= max(0, y0):
                    continue
                region = img[max(0, y0):y1, max(0, x0):x1]
                region += spr[sy0:sy0 + region.shape[0], sx0:sx0 + region.shape[1]] * col
        np.clip(img, 0, 1, out=img)
        return img

    def _side(self, img, L, a, col, turn):
        """`FxClient.side`: a textura (pintada para a borda esquerda) entra pelo lado em que a origem está."""
        h, w = img.shape[:2]
        b = int(round(h * L.band))
        tex = self.sprites.texture(L.texture) or Image.new("RGBA", (2, 2), (255, 0, 255, 255))
        for i, k in enumerate(L.sides(turn)):
            if k <= 0.003:
                continue
            im = tex.resize((b, h if i < 2 else w), Image.NEAREST)
            t = np.asarray(im, np.float32) / 255
            if i == 1:
                t = t[:, ::-1]
            if i == 2:
                t = np.transpose(t, (1, 0, 2))[::-1]
            reg = img[:, :b] if i == 0 else img[:, w - b:] if i == 1 else img[h - b:]
            al = t[..., 3:4] * a * k
            reg *= 1 - al
            reg += t[..., :3] * col * al

    def screens(self, img, frame_screens, turn=0.0, dist=None):
        """`turn`: graus entre a mira da câmera e a origem do efeito (camada com `from_side`); `dist`: blocos até ela (`range`)."""
        return self._screens(img, frame_screens, turn, dist)

    def _screens(self, img, frame_screens, turn, dist=None):
        """Sobreposição de tela (`FxScreenLayer`): a parte chapada e a vinheta (textura esticada no quadro)."""
        h, w = img.shape[:2]
        for L, t in frame_screens:
            if isinstance(L, sim.HueKeepLayer):          # pós-processamento: antes de toda sobreposição, como no jogo
                img = L.apply(img, t)
        for L, t in frame_screens:
            if isinstance(L, sim.HueKeepLayer):
                continue
            a = min(1.0, max(0.0, L.alpha.at(t))) * L.fall(dist, self.scale)
            if a <= 0.003:
                continue
            col = np.asarray(L.color.at(t), np.float32)
            if L.from_side:
                self._side(img, L, a, col, turn)
                continue
            flat = a if L.texture is None else a * (1 - L.vignette)
            if flat > 0.003:
                img *= 1 - flat
                img += col * flat
            if L.texture is not None and L.vignette > 0:
                key = ("screen", L.texture, w, h)
                if key not in self.cache:
                    tex = self.sprites.texture(L.texture) or Image.new("RGBA", (2, 2), (255, 0, 255, 255))
                    self.cache[key] = np.asarray(tex.resize((w, h), Image.BILINEAR), np.float32) / 255.0
                tex = self.cache[key]
                ta = tex[..., 3:4] * a * L.vignette
                img *= 1 - ta
                img += tex[..., :3] * col * ta
        np.clip(img, 0, 1, out=img)
        return img

    @staticmethod
    def shake(img, degrees, k):
        """Tremor: desloca o quadro ~3 pixels por grau, com o mesmo ruído de senos do `FxClient.onCameraAngles`."""
        if degrees <= 0.01:
            return img
        s = k / 20.0 * 7.0 * math.pi * 2
        yaw = 0.62 * math.sin(s + 0.3) + 0.38 * math.sin(s * 2.31 + 1.9)
        pitch = 0.6 * math.sin(s * 1.13 + 2.2) + 0.4 * math.sin(s * 2.73 + 0.7)
        dx, dy = int(round(yaw * degrees * 3)), int(round(pitch * degrees * 0.8 * 3))
        return np.roll(np.roll(img, dx, axis=1), dy, axis=0)

    def draw(self, parts, quality=1.0, frame_decals=(), radius=1.0, walker=None, k=0, frame_meshes=(),
             frame_bolts=(), frame_lights=(), frame_screens=(), shake=0.0, tick=0, frame_ribbons=(), frame_blades=()):
        img = self._draw(parts, quality, frame_decals, radius, walker, k, frame_meshes, tick, frame_ribbons)
        if frame_blades:
            img = self.blades(img, frame_blades)
        if frame_bolts:
            img = self.bolts(img, frame_bolts)
        if frame_lights:
            img = self.lights(img, frame_lights)
        if frame_screens:
            img = self.screens(img, frame_screens)
        return self.shake(img, shake, k)

    def _draw(self, parts, quality=1.0, frame_decals=(), radius=1.0, walker=None, k=0, frame_meshes=(), tick=0,
              frame_ribbons=()):
        img = self.background.copy()
        if frame_decals or walker is not None:
            img = self.ground(img, frame_decals, radius, walker, k, tick)
        if frame_meshes:
            img = self.meshes(img, frame_meshes, k, radius / max(1e-6, self.scale))
        if frame_ribbons:
            img = self.ribbons(img, frame_ribbons)
        h, w = img.shape[:2]
        keep = [p for p in parts if p[10] or p[9] < quality]
        if not keep:
            return img
        pts = self.cam.project([(p[0], p[1], p[2]) for p in keep])
        order = np.argsort(pts[:, 2])
        translucent = [i for i in order if not keep[i][7]]
        additive = [i for i in order if keep[i][7]]
        for group, add in ((translucent, False), (additive, True)):
            for i in group:
                x, y, z, size, rgb, alpha, frame, _, roll = keep[i][:9]
                if alpha <= 0 or size <= 0:
                    continue
                dpx = 2 * size * self.cam.ppb
                d = max(1, int(round(dpx)))
                weight = min(1.0, dpx * dpx) if dpx < 1 else 1.0     # partícula menor que um pixel
                tex, ta = self._sprite(frame, d, roll)
                cx, cy = pts[i][0], pts[i][1]
                x0, y0 = int(round(cx - d / 2)), int(round(cy - d / 2))
                sx0, sy0 = max(0, -x0), max(0, -y0)
                x1, y1 = min(w, x0 + d), min(h, y0 + d)
                if x1 <= max(0, x0) or y1 <= max(0, y0):
                    continue
                region = img[max(0, y0):y1, max(0, x0):x1]
                t = tex[sy0:sy0 + region.shape[0], sx0:sx0 + region.shape[1]]
                a = ta[sy0:sy0 + region.shape[0], sx0:sx0 + region.shape[1]]
                col = np.asarray(rgb, np.float32)
                if add:
                    region += t * col * (a * alpha * weight)
                else:
                    k = a * alpha * weight
                    region *= 1 - k
                    region += t * col * k
                np.clip(region, 0, 1, out=region)
        return img


MESH_TUBES = ("funnel", "cylinder", "cone")


def _debris_sprite(frame):
    """Sprite branco (a cor vem do chão da prévia) de um destroço: '@cube' (cubo visto de quina: três tons) ou
    '@plant' (tufo de folhas)."""
    s = 16
    a = np.zeros((s, s, 4), np.uint8)
    if frame == "@plant":
        y, x = np.mgrid[0:s, 0:s] + 0.5
        for cx, lean in ((5, -0.35), (8, 0.0), (11, 0.4)):
            blade = (np.abs(x - cx - (s - y) * lean) < 1.3 - (s - y) / s) & (y > 3)
            a[blade] = (255, 255, 255, 255)
        a[(y > 3) & (a[..., 3] > 0) & (y < 7)] = (230, 230, 230, 255)
        return Image.fromarray(a, "RGBA")
    a[:, :] = (255, 255, 255, 255)
    a[s // 2:, :] = (200, 200, 200, 255)
    a[:, s // 2:, :3] = (a[:, s // 2:, :3] * 0.8).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def _bilinear(grid, ax, X, Z):
    """Valor da malha de vértices (eixo `ax`, os dois eixos iguais) nos pontos (X, Z): a interpolação da placa."""
    n = len(ax)
    step = ax[1] - ax[0]
    fx = np.clip((X - ax[0]) / step, 0, n - 1 - 1e-6)
    fz = np.clip((Z - ax[0]) / step, 0, n - 1 - 1e-6)
    i, j = fx.astype(int), fz.astype(int)
    u, v = fx - i, fz - j
    g = grid
    return (g[j, i] * (1 - u) * (1 - v) + g[j, i + 1] * u * (1 - v) + g[j + 1, i] * (1 - u) * v
            + g[j + 1, i + 1] * u * v)


def _over(dst, rgb, a):
    """`dst` (RGB ou RGBA, 0..1) recebe `rgb` com alfa `a` por cima (translúcido comum)."""
    a = np.clip(a, 0, 1)[..., None]
    if dst.shape[-1] == 4:
        out_a = a + dst[..., 3:4] * (1 - a)
        safe = np.where(out_a > 1e-6, out_a, 1)
        dst[..., :3] = (rgb * a + dst[..., :3] * dst[..., 3:4] * (1 - a)) / safe
        dst[..., 3:4] = out_a
    else:
        dst[..., :3] = rgb * a + dst[..., :3] * (1 - a)


def _auto_cam(res: Result, view, size):
    reach = 1.5
    for f in res.frames:
        for p in f:
            reach = max(reach, abs(p[0]), abs(p[2]), p[1] * 0.8)
    for f in res.decals:
        for L, t, _pr in f:
            reach = max(reach, res.scale * view.get("radius", 1.0) * L.radius.max() * (1 + L.noise))
    for f in getattr(res, "ribbons", ()):
        for _L, pts, _len, _now in f:
            for p in pts:
                reach = max(reach, abs(p[0]), abs(p[2]), p[1] * 0.8)
    for f in getattr(res, "blades", ()):
        for _L, strip in f:
            for a, b, _age in strip:
                reach = max(reach, abs(b[0]), abs(b[2]), b[1] * 0.8)
    for f in res.meshes:
        for L, t in f:
            reach = max(reach, res.scale * view.get("radius", 1.0) * L.radius.at(t) * 1.1,
                        L.height.at(t) * res.scale * 0.55)
    ppb = view.get("ppb") or max(14.0, min(70.0, 0.42 * size[0] / reach))
    center = view.get("center", (0.0, view.get("height", 0.9), 0.0))
    return Cam(view.get("yaw", 38.0), view.get("pitch", 24.0), ppb, center, size)


def _tick_of(res: Result, k):
    """Tick do efeito no tick absoluto k (o piscar do decalque é sorteado pelo tick do efeito)."""
    return res.ticks[k] if k < len(getattr(res, "ticks", ())) else k


def frames(res: Result, sprites, view=None, size=(400, 300), quality=1.0, caption="", seed=7, radius=1.0):
    """`radius`: o raio da instância na prévia (o do efeito × escala), para o decalque."""
    view = dict(view or {})
    view.setdefault("radius", radius / max(1e-6, res.scale))
    cam = _auto_cam(res, view, size)
    painter = Painter(sprites, cam, size, seed=seed, scale=res.scale, ground=res.ground)
    out, lum = [], []
    for t, parts in enumerate(res.frames):
        dec = res.decals[t] if t < len(res.decals) else ()
        walker = res.walker[t] if t < len(res.walker) else None
        msh = res.meshes[t] if t < len(res.meshes) else ()
        pick = lambda lst: lst[t] if t < len(lst) else ()
        arr = painter.draw(parts, quality, dec, radius, walker, t, msh, pick(res.bolts), pick(res.lights),
                           pick(res.screens), res.shake[t] if t < len(res.shake) else 0.0, _tick_of(res, t),
                           pick(res.ribbons), pick(getattr(res, "blades", [])))
        lin = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)
        lum.append(float((lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean()))
        im = Image.fromarray((arr * 255 + 0.5).astype(np.uint8), "RGB")
        n = sum(1 for p in parts if p[10] or p[9] < quality)
        ImageDraw.Draw(im).text((6, 4), f"{caption}tick {t}  {n} vivas", fill=(230, 226, 240), font=FONT)
        out.append(im)
    return out, lum


def live_counts(res: Result):
    """Partículas vivas por tick em cada qualidade (as essenciais nunca saem)."""
    return {name: [sum(1 for p in f if p[10] or p[9] < q) for f in res.frames] for name, q in QUALITIES}


def budget_chart(res: Result, size=(800, 120)):
    img = Image.new("RGB", size, (22, 20, 30))
    d = ImageDraw.Draw(img)
    w, h = size
    counts = live_counts(res)
    peak = max(max(counts["alta"] + [1]), 1)
    top = max(peak, 1)
    n = len(res.frames)
    bx = (w - 20) / max(1, n)
    born_peak = max(res.born + [1])
    for i, b in enumerate(res.born):
        bh = (h - 30) * 0.35 * b / born_peak
        d.rectangle([10 + i * bx, h - 12 - bh, 10 + i * bx + max(1.0, bx - 1), h - 12], fill=(60, 70, 96))
    colors = {"alta": (236, 212, 138), "média": (79, 176, 179), "baixa": (201, 90, 140)}
    for name, series in counts.items():
        pts = [(10 + (i + 0.5) * bx, h - 12 - (h - 30) * v / top) for i, v in enumerate(series)]
        if len(pts) > 1:
            d.line(pts, fill=colors[name], width=2)
    if peak > LIVE_WARN:
        y = h - 12 - (h - 30) * LIVE_WARN / top
        d.line([10, y, w - 10, y], fill=(230, 80, 80))
    label = "   ".join(f"{k}: pico {max(v + [0])}" for k, v in counts.items())
    d.text((10, 2), f"vivas por tick  {label}   (barras: nascem por tick, pico {born_peak})",
           fill=(190, 186, 200), font=FONT)
    return img


def top_view(res: Result, radius, area=None, size=(240, 240)):
    """De cima: onde as partículas passaram (todos os ticks), contra o raio de projeto e a área de jogo. O
    decalque entra como a maior área que ele cobriu (contorno marrom)."""
    img = Image.new("RGB", size, (24, 30, 26))
    d = ImageDraw.Draw(img)
    reach = max([radius * 1.15, (area or 0) * 1.15, 1.0] +
                [max(abs(p[0]), abs(p[2])) for f in res.frames for p in f])
    s = (size[0] / 2 - 8) / reach
    cx, cy = size[0] / 2, size[1] / 2
    for k in range(-int(reach), int(reach) + 1):
        d.line([cx + k * s, 0, cx + k * s, size[1]], fill=(34, 42, 36))
        d.line([0, cy + k * s, size[0], cy + k * s], fill=(34, 42, 36))
    acc = np.zeros((size[1], size[0], 3), np.float32)
    for f in res.frames:
        for p in f:
            x, y = int(cx + p[0] * s), int(cy - p[2] * s)
            if 0 <= x < size[0] and 0 <= y < size[1]:
                acc[y, x] += np.asarray(p[4], np.float32) * 0.25
    base = np.asarray(img, np.float32) / 255.0
    img = Image.fromarray((np.clip(base + acc, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.ellipse([cx - radius * s, cy - radius * s, cx + radius * s, cy + radius * s], outline=(236, 212, 138))
    if area:
        d.ellipse([cx - area * s, cy - area * s, cx + area * s, cy + area * s], outline=(230, 80, 80))
    for L, rr in _decal_reach(res, radius):
        d.ellipse([cx - rr * s, cy - rr * s, cx + rr * s, cy + rr * s], outline=(160, 110, 70))
    d.line([cx, cy, cx + 0.8 * s, cy], fill=(200, 200, 220), width=2)       # frente
    d.text((6, 4), "de cima (amarelo: raio do efeito" + (", vermelho: área de jogo" if area else "") + ")",
           fill=(190, 186, 200), font=FONT)
    return img


def _decal_reach(res: Result, radius):
    """(camada, maior raio alcançado) de cada decalque da simulação."""
    best = {}
    for f in res.decals:
        for L, t, _pr in f:
            best[id(L)] = (L, max(best.get(id(L), (L, 0.0))[1], radius * L.radius.at(t)))
    return list(best.values())


def card(fx, res: Result, ims, top, sounds_text, picks=8, cols=4):
    n = len(ims)
    idx = sorted({min(n - 1, round(i * (n - 1) / max(1, picks - 1))) for i in range(picks)})
    chosen = [ims[i] for i in idx]
    fw, fh = chosen[0].size
    rows = math.ceil(len(chosen) / cols)
    width = fw * cols
    chart = budget_chart(res, (width - top.width, max(120, top.height)))
    text_h = 18 * max(1, len(sounds_text)) + 10
    out = Image.new("RGB", (width, 38 + fh * rows + chart.height + text_h), (18, 16, 24))
    d = ImageDraw.Draw(out)
    d.text((10, 8), f"{fx.id} — {fx.name}   relógio {res.clock} ticks + cauda {len(res.frames) - res.clock}"
                    f"   raio {fx.radius}   {res.total} partículas", fill=(236, 233, 240), font=FONT_BIG)
    for i, im in enumerate(chosen):
        out.paste(im, ((i % cols) * fw, 38 + (i // cols) * fh))
    y = 38 + fh * rows
    out.paste(chart, (0, y))
    out.paste(top, (chart.width, y))
    y += chart.height + 4
    for line in sounds_text or ["(sem som)"]:
        d.text((10, y), line, fill=(190, 186, 200), font=FONT)
        y += 18
    return out


def gif(ims, path, fps=20):
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0)
