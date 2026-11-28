"""Cena de blocos para as prévias da forja (FORJA_ITENS_V3 5.7): vários blocos e peças juntos, com a luz de
face do jogo, em câmera ortográfica (cartões) ou em perspectiva (vitrine).

    sc = Scene()
    sc.cube((0, 0, 1), stone_img)                        # bloco cheio (uma imagem ou {face: imagem})
    sc.model(model_json, tex_img, (0, 0, 0), y=90)       # modelo de elementos, girado como o blockstate
    sc.glass(model_json, tex_img, (1, 0, 0))             # translúcido: misturado por cima, no fim
    img = sc.render_fit(yaw=35, pitch=25, size=(300, 300))
    img = sc.render_persp(eye=(...), target=(...), size=(640, 400), fov=60)

Coordenadas em blocos; o bloco (x, y, z) ocupa de 16x a 16x+16 em px, como no jogo. Faces entre dois cubos
cheios vizinhos não são desenhadas. `dim` escurece tudo o que não brilha (luz baixa); elementos com
`neoforge_data` (block_light 15) continuam acesos, como no jogo.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge import elements_render as ER
from forge import render as R

DIRS = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
        "east": (1, 0, 0)}
SKY = (150, 182, 214)
NIGHT = (22, 24, 36)


def rot_y(deg):
    """A rotação y do blockstate (BlockModelRotation: Ry(-y)) em volta do centro do bloco, em px."""
    return R.tr(8, 8, 8) @ R.ry(-math.radians(deg)) @ R.tr(-8, -8, -8)


def rot_xy(x_deg, y_deg):
    return R.tr(8, 8, 8) @ R.ry(-math.radians(y_deg)) @ R.rx(-math.radians(x_deg)) @ R.tr(-8, -8, -8)


def _arr(img):
    return ER.tex_array(img) if isinstance(img, Image.Image) else img


def look_at(eye, target, up=(0.0, 1.0, 0.0)):
    """Matriz de vista (olho na origem olhando -Z, +Y para cima), em px."""
    eye, target, up = (np.asarray(v, float) for v in (eye, target, up))
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    V = np.eye(4)
    V[0, :3], V[1, :3], V[2, :3] = r, u, -f
    V[:3, 3] = -V[:3, :3] @ eye
    return V


class Scene:
    def __init__(self):
        self.cubes = {}            # (x, y, z) -> {face: RGBA array}
        self.models = []           # (model_json, RGBA array, M, translucent)

    # ---- montagem
    def cube(self, pos, img):
        faces = img if isinstance(img, dict) else {f: img for f in DIRS}
        if isinstance(img, dict) and "side" in img:
            faces = {f: img.get("end", img["side"]) if f in ("up", "down") else img["side"] for f in DIRS}
        self.cubes[tuple(pos)] = {f: _arr(v) for f, v in faces.items()}
        return self

    def model(self, model_json, tex, pos, y=0, x=0, M=None):
        T = R.tr(16 * pos[0], 16 * pos[1], 16 * pos[2]) @ (rot_xy(x, y) if M is None else M)
        self.models.append((model_json, _arr(tex), T, False))
        return self

    def glass(self, model_json, tex, pos, y=0, x=0):
        T = R.tr(16 * pos[0], 16 * pos[1], 16 * pos[2]) @ rot_xy(x, y)
        self.models.append((model_json, _arr(tex), T, True))
        return self

    # ---- geometria
    def _cube_items(self, V):
        out = []
        for pos, faces in self.cubes.items():
            for face, d in DIRS.items():
                if tuple(p + q for p, q in zip(pos, d)) in self.cubes:
                    continue
                el = {"from": [0, 0, 0], "to": [16, 16, 16], "faces": {face: {"uv": [0, 0, 16, 16]}}}
                t = faces[face]
                M = V @ R.tr(16 * pos[0], 16 * pos[1], 16 * pos[2])
                out.append((ER.triangles({"elements": [el]}, (t.shape[1], t.shape[0]), M), t, "block"))
        return out

    def items(self, V=None):
        V = np.eye(4) if V is None else V
        solid = self._cube_items(V)
        glass = []
        for mj, t, T, translucent in self.models:
            it = (ER.triangles(mj, (t.shape[1], t.shape[0]), V @ T), t, "block")
            (glass if translucent else solid).append(it)
        return solid, glass

    def points(self):
        solid, glass = self.items()
        pts = [P for tris, *_ in solid + glass for P, *_ in tris]
        return np.concatenate(pts) if pts else np.zeros((1, 3))

    # ---- desenho
    def render(self, cam, V=None, bg=SKY, dim=1.0, ssaa=2):
        solid, glass = self.items(V)
        img = ER.draw(solid, cam, bg=bg, ssaa=ssaa, dim=dim) if not glass else None
        if glass:
            img = _draw_with_glass(solid, glass, cam, bg, dim, ssaa)
        return img

    def render_fit(self, yaw=35, pitch=25, size=(300, 300), margin=0.86, bg=SKY, dim=1.0):
        cam = ER.fit(self.points(), yaw, pitch, size, margin)
        return self.render(cam, bg=bg, dim=dim)

    def render_scale(self, px_per_block, yaw=0, pitch=0, size=(200, 200), center=None, bg=SKY, dim=1.0, ssaa=2):
        """Ortográfica com escala fixa (px de tela por bloco): simula a distância (≈57 px a 6 blocos e ≈21 a
        16 blocos numa tela de 480 px de altura com FOV 70)."""
        pts = self.points()
        c = (pts.min(0) + pts.max(0)) / 2 if center is None else np.asarray(center, float)
        cam = R.Camera(yaw, pitch, px_per_block / 16.0, tuple(c), size)
        return self.render(cam, bg=bg, dim=dim, ssaa=ssaa)

    def render_persp(self, eye, target, size=(640, 400), fov=60, bg=SKY, dim=1.0, ssaa=2):
        V = look_at(np.asarray(eye, float) * 16, np.asarray(target, float) * 16)
        return self.render(ER.Persp(fov, size), V=V, bg=bg, dim=dim, ssaa=ssaa)


def _draw_with_glass(solid, glass, cam, bg, dim, ssaa):
    """Opaco primeiro (com z-buffer), depois o translúcido de trás para a frente, misturado por alfa sem
    escrever profundidade (como o RenderType translucent do jogo)."""
    W, H = cam.size
    cam2 = ER._scaled(cam, ssaa)
    img = np.zeros((H * ssaa, W * ssaa, 3), float)
    img[:] = bg
    zb = np.full((H * ssaa, W * ssaa), -1e9)
    for tris, tex, light in solid:
        _raster_items(img, zb, cam2, tris, tex, light, dim, blend=False)
    quads = []
    for tris, tex, light in glass:
        for q in tris:
            S = cam2.project(q[0])
            quads.append((S[:, 2].mean(), q, tex, light))
    quads.sort(key=lambda e: e[0])                       # longe (z menor) primeiro
    for _, q, tex, light in quads:
        _raster_items(img, zb, cam2, [q], tex, light, dim, blend=True)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return out.resize((W, H), Image.LANCZOS) if ssaa > 1 else out


def _raster_items(img, zb, cam2, tris, tex, light, dim, blend):
    th, tw = tex.shape[:2]
    for P, UV, n, name, glow, face in tris:
        lit = ER.light_of(n, light, glow, face) * (1.0 if glow else dim)
        S = cam2.project(P)
        _raster(img, zb, S, UV, tex, tw, th, lit, blend)


def _raster(img, zb, S, UV, tex, tw, th, lit, blend):
    H2, W2 = zb.shape
    for tri in ((0, 1, 2), (0, 2, 3)):
        s, uv = S[list(tri)], UV[list(tri)]
        xmin, xmax = int(max(0, math.floor(s[:, 0].min()))), int(min(W2 - 1, math.ceil(s[:, 0].max())))
        ymin, ymax = int(max(0, math.floor(s[:, 1].min()))), int(min(H2 - 1, math.ceil(s[:, 1].max())))
        if xmin > xmax or ymin > ymax:
            continue
        (x0, y0, _), (x1, y1, _), (x2, y2, _) = s
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        xs, ys = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
        a = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / den
        b = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / den
        c = 1 - a - b
        m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        z = a * s[0, 2] + b * s[1, 2] + c * s[2, 2]
        sub = zb[ymin:ymax + 1, xmin:xmax + 1]
        m &= z > sub
        if not m.any():
            continue
        u = a * uv[0, 0] + b * uv[1, 0] + c * uv[2, 0]
        v = a * uv[0, 1] + b * uv[1, 1] + c * uv[2, 1]
        iu = np.clip(np.floor(u - 1e-4 * np.sign(u)), 0, tw - 1).astype(int)
        iv = np.clip(np.floor(v - 1e-4 * np.sign(v)), 0, th - 1).astype(int)
        t = tex[iv, iu]
        al = t[..., 3] / 255.0
        col = t[..., :3] * lit
        reg = img[ymin:ymax + 1, xmin:xmax + 1]
        if blend:
            m &= al > 0.01
            reg[m] = reg[m] * (1 - al[m, None]) + col[m] * al[m, None]
        else:
            m &= al > 0.5
            sub[m] = z[m]
            reg[m] = col[m]


def nearest(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)
