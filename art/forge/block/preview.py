"""Prévias dos blocos, offline.

- `tiled`: a textura repetida, para ver se a costura aparece (é o teste que mais pega erro).
- `cube`: um bloco isométrico com a luz de face do jogo (topo 1.0, norte/sul 0.8, leste/oeste 0.6).
- `scene`: um pedaço de parede com chão, que é como o bloco é visto de verdade; para planta e cacho,
  várias cópias no chão.
- `card`: a folha de conferência de um bloco (textura, repetição, cubo e cena).

Fidelidade: a luz por face é exata (são as constantes do jogo). A câmera é isométrica, não é a
perspectiva do jogo, e não há sombra de ambiente (o jogo tem oclusão suave nos cantos), então parede
e chão aparecem um pouco mais limpos aqui do que no jogo.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.pixel.preview import DARK_BG, LIGHT_BG, hstack, label, vstack, zoom

# Luz de face do Minecraft (ModelBlockRenderer / AmbientOcclusionFace).
SHADE = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6}
SKY = (156, 178, 204)
GROUND = (104, 112, 96)

C30 = math.cos(math.radians(30))
S30 = math.sin(math.radians(30))


def project(p, s, origin):
    """Isométrico: +x para a direita e para baixo, +z para a esquerda e para baixo, +y para cima."""
    x, y, z = p
    return (origin[0] + (x - z) * C30 * s, origin[1] + ((x + z) * S30 - y) * s)


def _tex(img):
    return img.convert("RGBA").load(), img.width


def _face_quads(face, bx, by, bz):
    """Para cada face devolve (canto, eixo_u, eixo_v) em coordenadas de mundo, com u e v de 0 a 1."""
    if face == "up":
        return (bx, by + 1, bz), (1, 0, 0), (0, 0, 1)
    if face == "down":
        return (bx, by, bz + 1), (1, 0, 0), (0, 0, -1)
    if face == "south":      # z = 1, aparece à esquerda
        return (bx, by + 1, bz + 1), (1, 0, 0), (0, -1, 0)
    if face == "north":
        return (bx + 1, by + 1, bz), (-1, 0, 0), (0, -1, 0)
    if face == "east":       # x = 1, aparece à direita
        return (bx + 1, by + 1, bz + 1), (0, 0, -1), (0, -1, 0)
    return (bx, by + 1, bz), (0, 0, 1), (0, -1, 0)


def draw_face(draw, img, face, block, s, origin, shade=None, alpha=False):
    px, n = _tex(img)
    sh = SHADE[face] if shade is None else shade
    corner, u, v = _face_quads(face, *block)
    for j in range(n):
        for i in range(n):
            col = px[i, j]
            if alpha and col[3] < 128:
                continue
            fu0, fu1 = i / n, (i + 1) / n
            fv0, fv1 = j / n, (j + 1) / n
            pts = []
            for fu, fv in ((fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1)):
                p = tuple(corner[k] + u[k] * fu + v[k] * fv for k in range(3))
                pts.append(project(p, s, origin))
            c = tuple(min(255, int(col[k] * sh)) for k in range(3))
            draw.polygon(pts, fill=c)


def faces_of(block_faces, kind):
    """{face do jogo: textura} a partir das faces do arquivo do bloco."""
    if kind in ("cube_all", "vein"):
        img = block_faces["all"]
        return {f: img for f in ("up", "down", "north", "south", "east", "west")}
    if kind == "cube_column":
        side, end = block_faces["side"], block_faces["end"]
        return {"up": end, "down": end, "north": side, "south": side, "east": side, "west": side}
    if kind == "cube_bottom_top":
        side = block_faces["side"]
        return {"up": block_faces["top"], "down": block_faces["bottom"],
                "north": side, "south": side, "east": side, "west": side}
    return {}


def cube(block_faces, kind, size=220, s=None, bg=LIGHT_BG):
    f = faces_of(block_faces, kind)
    s = s or size * 0.42
    out = Image.new("RGB", (size, size), bg)
    d = ImageDraw.Draw(out)
    origin = (size / 2, size * 0.62)
    for face in ("south", "east", "up"):
        draw_face(d, f[face], face, (0, 0, 0), s, origin)
    return out


def tiled(img, k=3, z=6, bg=LIGHT_BG):
    n = img.width
    sheet = Image.new("RGBA", (n * k, n * k))
    for j in range(k):
        for i in range(k):
            sheet.alpha_composite(img, (i * n, j * n))
    return zoom(sheet, z, bg, grid=False)


def scene(block_faces, kind, size=(420, 300), bg=SKY):
    """Parede de 4x3 com chão, ou um canteiro de plantas, do jeito que o bloco aparece no mundo."""
    out = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(out)
    s = 26
    origin = (size[0] * 0.5, size[1] * 0.66)
    floor = {"all": _floor_tile()}
    cross = kind in ("plant", "cluster")
    blocks = []
    for x in range(-2, 3):
        for z in range(-2, 3):
            blocks.append(((x, -1, z), floor, "cube_all"))
    spots = ()
    if cross:
        spots = ((-1, 0, -1), (0, 0, 0), (1, 0, -2), (-2, 0, 1), (1, 0, 1), (2, 0, -1), (0, 0, 2))
    elif kind == "cube_bottom_top":
        # Bloco de profissão: solto no chão, que é como ele aparece numa oficina.
        for pos in ((-1, 0, -1), (1, 0, 0), (0, 0, 2)):
            blocks.append((pos, block_faces, kind))
    else:
        for x in range(-2, 2):
            for y in range(0, 3):
                blocks.append(((x, y, -2), block_faces, kind))
    order = sorted(blocks, key=lambda b: b[0][0] + b[0][1] + b[0][2])
    for pos, fdict, k in order:
        f = faces_of(fdict, k)
        for face in ("south", "east", "up"):
            draw_face(d, f[face], face, pos, s, origin)
    if cross:
        plant = block_faces["plant"]
        for pos in sorted(spots, key=lambda p: p[0] + p[1] + p[2]):
            _draw_cross(d, plant, pos, s, origin)
    return out


def _draw_cross(d, img, block, s, origin):
    """As duas placas em X do modelo `cross`, com a luz de bloco plano (0,8)."""
    bx, by, bz = block
    a = 0.1464  # (1 - 1/sqrt(2)) / 2: o X do modelo cross
    quads = (((bx + a, by + 1, bz + a), (1 - 2 * a, 0, 1 - 2 * a)),
             ((bx + a, by + 1, bz + 1 - a), (1 - 2 * a, 0, -(1 - 2 * a))))
    px, n = _tex(img)
    for corner, u in quads:
        for j in range(n):
            for i in range(n):
                col = px[i, j]
                if col[3] < 128:
                    continue
                pts = []
                for fu, fv in ((i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n)):
                    p = (corner[0] + u[0] * fu, corner[1] - fv, corner[2] + u[2] * fu)
                    pts.append(project(p, s, origin))
                c = tuple(min(255, int(v * 0.85)) for v in col[:3])
                d.polygon(pts, fill=c)


_FLOOR = None


def _floor_tile():
    """Um chão neutro de 16x16 (não é bloco do mod; é só o palco da cena)."""
    global _FLOOR
    if _FLOOR is None:
        img = Image.new("RGBA", (16, 16))
        px = img.load()
        for y in range(16):
            for x in range(16):
                v = 92 + ((x * 7 + y * 13) % 5) * 4
                px[x, y] = (v - 10, v, v - 24, 255)
        _FLOOR = img
    return _FLOOR


def card(name, block_faces, kind, title):
    """Folha de conferência: cada face com zoom, a repetição 3x3, o cubo e a cena."""
    tiles = []
    for face, surface in block_faces.items():
        tiles.append(label(zoom(surface, 9, LIGHT_BG), f"{face}"))
    top = hstack(tiles)
    mids = [label(tiled(next(iter(block_faces.values())), 3, 6), "repetido 3x3")]
    if kind not in ("plant", "cluster"):
        mids.append(label(cube(block_faces, kind, 200), "cubo (luz do jogo)"))
    else:
        mids.append(label(zoom(next(iter(block_faces.values())), 9, DARK_BG), "fundo escuro"))
    mid = hstack(mids)
    bottom = label(scene(block_faces, kind), f"{title} - no mundo")
    return vstack([top, mid, bottom])


def overview(items):
    """Uma linha por bloco: cubo (ou planta) e nome."""
    tiles = []
    for name, faces, kind in items:
        if kind in ("plant", "cluster"):
            img = zoom(faces["plant"], 7, LIGHT_BG)
        else:
            img = cube(faces, kind, 130)
        tiles.append(label(img, name[:20]))
    rows = [hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]
    return vstack(rows)


# ============================================================================ V3 (cor livre, variantes; FORJA_ITENS_V3 5.4)

def _java_int(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >= 1 << 31 else v


def _java_long(v):
    v &= (1 << 64) - 1
    return v - (1 << 64) if v >= 1 << 63 else v


def block_seed(x, y, z):
    """Mth.getSeed(x, y, z) do jogo (conferido em Mth.java, 1.21.1)."""
    l = _java_long(_java_int(x * 3129871) ^ _java_long(z * 116129781) ^ y)
    l = _java_long(l * l * 42317861 + l * 11)
    return l >> 16


def variant_at(x, y, z, weights):
    """Índice da variante que o jogo desenha em (x, y, z): LegacyRandomSource semeado com getSeed(pos),
    primeiro nextLong(), |(int)| % peso total (WeightedBakedModel; a mesma conta de harvest/NodeShapes)."""
    total = sum(weights)
    if len(weights) == 1:
        return 0
    mask = (1 << 48) - 1
    seed = (block_seed(x, y, z) ^ 0x5DEECE66D) & mask

    def nxt(seed):
        seed = (seed * 0x5DEECE66D + 0xB) & mask
        return seed, _java_int(seed >> 16)
    seed, hi = nxt(seed)
    seed, lo = nxt(seed)
    w = abs(_java_int(_java_long((hi << 32) + lo))) % total
    for i, wi in enumerate(weights):
        w -= wi
        if w < 0:
            return i
    return 0


def wall(imgs, cols=5, rows=5, weights=None, shade=0.8, origin=(0, 64, 0)):
    """Parede vista de frente (face sul, luz 0,8): cada bloco com a variante que o jogo sortearia."""
    weights = weights or [1] * len(imgs)
    n = imgs[0].width
    out = Image.new("RGB", (cols * n, rows * n))
    for r in range(rows):
        for c in range(cols):
            v = variant_at(origin[0] + c, origin[1] + rows - 1 - r, origin[2], weights)
            out.paste(imgs[v].convert("RGB"), (c * n, r * n))
    if shade != 1.0:
        a = np.asarray(out).astype(float) * shade
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return out


def _big(img, z):
    return img.resize((img.width * z, img.height * z), Image.NEAREST)


def wall_lum(imgs, weights=None):
    """Brilho da parede 3x3 com variantes (para a repetição 16 do QA)."""
    from .qa import lum_rgba
    return lum_rgba(np.asarray(wall(imgs, 3, 3, weights, shade=1.0).convert("RGBA")))


VANILLA_WALLS = ("stone", "deepslate", "oak_planks")


def card_v3(name, variants, kind, title, installed=None, weights=None):
    """Cartão dos blocos V3. variants: [{face: img}] (uma por variante); installed: {face: img} da versão
    que está no jogo hoje (comparação), ou None.
    Linhas: faces de cada variante (zoom) e a instalada; parede 3x3 com variantes e o cubo; parede 5x5 ao
    lado de pedra, ardósia e carvalho vanilla (do jar); a parede reduzida a 25% (como se vê de longe) e a
    cena no mundo."""
    from forge.pixel.preview import vanilla
    faces = list(variants[0])
    tops = []
    for i, fv in enumerate(variants):
        for face in faces:
            tops.append(label(zoom(fv[face], 9, LIGHT_BG), f"v{i} {face}" if len(faces) > 1 else f"variante {i}"))
    if installed:
        for face, img in installed.items():
            tops.append(label(zoom(img, 9, LIGHT_BG), f"instalado hoje{' ' + face if len(installed) > 1 else ''}"))
    side = faces[0] if kind == "cube_all" or "side" not in faces else "side"
    side_imgs = [fv[side] for fv in variants]
    mid = hstack([label(_big(wall(side_imgs, 3, 3, weights, shade=1.0), 6), "parede 3x3 (variantes como no jogo)"),
                  label(cube(variants[0], kind, 200), "cubo (luz do jogo)")])
    walls = [label(_big(wall(side_imgs, 5, 5, weights), 3), title[:24])]
    for vn in VANILLA_WALLS:
        v = vanilla(vn)
        if v is not None:
            v = v.crop((0, 0, 16, 16))
            walls.append(label(_big(wall([v], 5, 5), 3), f"{vn} (vanilla)"))
    row3 = hstack(walls)
    big = wall(side_imgs, 12, 8, weights)
    far = big.resize((big.width // 4, big.height // 4), Image.BOX)
    far_v = []
    for vn in VANILLA_WALLS[:1]:
        v = vanilla(vn)
        if v is not None:
            vb = wall([v.crop((0, 0, 16, 16))], 12, 8)
            far_v.append(label(_big(vb.resize((vb.width // 4, vb.height // 4), Image.BOX), 3), f"{vn} de longe"))
    row4 = hstack([label(_big(far, 3), "de longe (25%, ampliado 3x)")] + far_v
                  + [label(scene(variants[0], kind), f"{title} - no mundo")])
    return vstack([hstack(tops), mid, row3, row4])
