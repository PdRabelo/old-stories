"""Previews for pixel sprites.

- zoom: the sprite enlarged with a faint pixel grid, on light and dark backgrounds.
- slots: the sprite drawn the way the GUI draws an item/generated model (flat, exact colors, 1 texel =
  gui_scale screen pixels) inside vanilla inventory slots (#8B8B8B with #373737/#FFFFFF bevel on a
  #C6C6C6 panel) and on a dark HUD strip, at gui scale 2 and 3.
- voxel: the extruded 1-texel-thick model that ItemModelGenerator builds, lit with Minecraft's two
  item/entity diffuse lights (0.4 ambient + 0.6 per light). Camera is approximate (not a hand pose).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PANEL = (198, 198, 198)
SLOT = (139, 139, 139)
SLOT_DARK = (55, 55, 55)
SLOT_LIGHT = (255, 255, 255)
HUD = (32, 28, 36)
LIGHT_BG = (236, 233, 240)
DARK_BG = (38, 34, 44)


def _font(size=12):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def zoom(img, s=12, bg=LIGHT_BG, grid=True):
    n = img.width
    base = Image.new("RGBA", (n * s, n * s), (*bg, 255))
    big = img.resize((n * s, n * s), Image.NEAREST)
    base.alpha_composite(big)
    if grid:
        d = ImageDraw.Draw(base)
        g = tuple(min(255, c + 14) if sum(bg) < 300 else max(0, c - 14) for c in bg)
        for i in range(1, n):
            d.line([(i * s, 0), (i * s, n * s)], fill=(*g, 90))
            d.line([(0, i * s), (n * s, i * s)], fill=(*g, 90))
    return base.convert("RGB")


def slot_tile(img, gs):
    """One vanilla inventory slot (18x18 GUI px) with the item, at gui scale gs."""
    t = Image.new("RGB", (18, 18), PANEL)
    d = ImageDraw.Draw(t)
    d.rectangle([0, 0, 17, 17], fill=SLOT)
    d.line([(0, 0), (16, 0)], fill=SLOT_DARK)
    d.line([(0, 0), (0, 16)], fill=SLOT_DARK)
    d.line([(1, 17), (17, 17)], fill=SLOT_LIGHT)
    d.line([(17, 1), (17, 17)], fill=SLOT_LIGHT)
    t = t.convert("RGBA")
    item = img if img.width == 16 else img.resize((16, 16), Image.NEAREST)
    t.alpha_composite(item, (1, 1))
    return t.resize((18 * gs, 18 * gs), Image.NEAREST)


def strip(imgs, gs, bg):
    pad = 2 * gs
    w = len(imgs) * (18 * gs + pad) + pad
    out = Image.new("RGBA", (w, 18 * gs + 2 * pad), (*bg, 255))
    for i, im in enumerate(imgs):
        if bg == HUD:
            t = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
            d = ImageDraw.Draw(t)
            d.rectangle([0, 0, 17, 17], fill=(20, 18, 24, 255), outline=(70, 66, 80, 255))
            item = im if im.width == 16 else im.resize((16, 16), Image.NEAREST)
            t.alpha_composite(item, (1, 1))
            tile = t.resize((18 * gs, 18 * gs), Image.NEAREST)
        else:
            tile = slot_tile(im, gs)
        out.alpha_composite(tile, (pad + i * (18 * gs + pad), pad))
    return out.convert("RGB")


# ---------------------------------------------------------------------------- voxel

def _rot(yaw, pitch, roll=0.0):
    y, p, r = map(math.radians, (yaw, pitch, roll))
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    Rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz


L0 = np.array([0.2, 1.0, -0.7]); L0 /= np.linalg.norm(L0)
L1 = np.array([-0.2, 1.0, 0.7]); L1 /= np.linalg.norm(L1)


def voxel(img, size=300, yaw=-35, pitch=22, roll=0, bg=LIGHT_BG):
    a = np.array(img)
    n = a.shape[0]
    R = _rot(yaw, pitch, roll)
    s = size * 0.7 / n
    faces = []
    op = a[:, :, 3] > 0

    def add(quad, normal, col):
        q = np.array(quad, float) @ R.T
        nn = R @ np.array(normal, float)
        if nn[2] <= 0:   # back-facing (camera looks down -Z, toward +Z is the viewer)
            return
        shade = min(1.0, 0.4 + 0.6 * (max(0, nn @ L0) + max(0, nn @ L1)))
        c = tuple(int(v * shade) for v in col[:3])
        faces.append((q[:, 2].mean(), q, c))

    for y in range(n):
        for x in range(n):
            if not op[y, x]:
                continue
            col = a[y, x]
            X0, X1 = x - n / 2, x + 1 - n / 2
            Y0, Y1 = n / 2 - y - 1, n / 2 - y
            Z0, Z1 = -0.5, 0.5
            add([(X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1), (X0, Y1, Z1)], (0, 0, 1), col)
            add([(X1, Y0, Z0), (X0, Y0, Z0), (X0, Y1, Z0), (X1, Y1, Z0)], (0, 0, -1), col)
            if x == 0 or not op[y, x - 1]:
                add([(X0, Y0, Z0), (X0, Y0, Z1), (X0, Y1, Z1), (X0, Y1, Z0)], (-1, 0, 0), col)
            if x == n - 1 or not op[y, x + 1]:
                add([(X1, Y0, Z1), (X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1)], (1, 0, 0), col)
            if y == 0 or not op[y - 1, x]:
                add([(X0, Y1, Z1), (X1, Y1, Z1), (X1, Y1, Z0), (X0, Y1, Z0)], (0, 1, 0), col)
            if y == n - 1 or not op[y + 1, x]:
                add([(X0, Y0, Z0), (X1, Y0, Z0), (X1, Y0, Z1), (X0, Y0, Z1)], (0, -1, 0), col)
    out = Image.new("RGB", (size, size), bg)
    d = ImageDraw.Draw(out)
    for _, q, c in sorted(faces, key=lambda f: f[0]):
        pts = [(size / 2 + p[0] * s, size / 2 - p[1] * s) for p in q]
        d.polygon(pts, fill=c)
    return out


# ---------------------------------------------------------------------------- sheets

def label(img, text, h=18):
    tw = int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(text, font=_font(12))) + 8
    out = Image.new("RGB", (max(img.width, tw), img.height + h), (250, 248, 252))
    out.paste(img, (0, h))
    ImageDraw.Draw(out).text((4, 2), text, fill=(30, 26, 36), font=_font(12))
    return out


def hstack(imgs, gap=8, bg=(250, 248, 252)):
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    h = max(i.height for i in imgs)
    out = Image.new("RGB", (w, h), bg)
    x = 0
    for i in imgs:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def vstack(imgs, gap=8, bg=(250, 248, 252)):
    w = max(i.width for i in imgs)
    h = sum(i.height for i in imgs) + gap * (len(imgs) - 1)
    out = Image.new("RGB", (w, h), bg)
    y = 0
    for i in imgs:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def item_card(name, img, title):
    z = 10 if img.width <= 16 else 9
    parts = [label(zoom(img, z, LIGHT_BG), title),
             label(zoom(img, z, DARK_BG), "fundo escuro"),
             label(voxel(img, 16 * z), "3D extrudado (aprox.)")]
    return hstack(parts)


def overview(imgs):
    rows = [label(strip(imgs, 3, PANEL), "inventário, GUI 3x"),
            label(strip(imgs, 2, PANEL), "inventário, GUI 2x"),
            label(strip(imgs, 3, HUD), "barra escura, GUI 3x")]
    return vstack(rows)


# ============================================================================ V3 (32x32, free colour)

import glob
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
VANILLA_DEFAULT = {"handheld": ["iron_sword", "stick"], "held3d": ["iron_sword", "blaze_rod"],
                   "item": ["bread", "potion"], "skill": ["experience_bottle"], "effect": []}
_vanilla_cache = {}


def vanilla(name, folders=("item", "block")):
    """A vanilla item texture from the game's resources jar (preview only, never copied to src/)."""
    if (name, folders) in _vanilla_cache:
        return _vanilla_cache[(name, folders)]
    jars = glob.glob(str(REPO / "build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar"))
    img = None
    if jars:
        with zipfile.ZipFile(jars[0]) as z:
            for folder in folders:
                p = f"assets/minecraft/textures/{folder}/{name}.png"
                if p in z.namelist():
                    with z.open(p) as f:
                        img = Image.open(f).convert("RGBA")
                        img.load()
                    if img.height > img.width:                 # animated: first frame
                        img = img.crop((0, 0, img.width, img.width))
                    break
    _vanilla_cache[(name, folders)] = img
    return img


def slot_v3(img, gs, dark=False):
    """One slot at GUI scale gs, drawn at SCREEN resolution: the item covers 16 GUI px = 16*gs screen px,
    sampled nearest like the game (a 32x32 icon at gs=3 gets uneven columns, as in the game)."""
    t = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    if dark:
        d.rectangle([0, 0, 17, 17], fill=(20, 18, 24, 255), outline=(70, 66, 80, 255))
    else:
        d.rectangle([0, 0, 17, 17], fill=(*SLOT, 255))
        d.line([(0, 0), (16, 0)], fill=SLOT_DARK)
        d.line([(0, 0), (0, 16)], fill=SLOT_DARK)
        d.line([(1, 17), (17, 17)], fill=SLOT_LIGHT)
        d.line([(17, 1), (17, 17)], fill=SLOT_LIGHT)
    t = t.resize((18 * gs, 18 * gs), Image.NEAREST)
    if img is not None:
        t.alpha_composite(img.convert("RGBA").resize((16 * gs, 16 * gs), Image.NEAREST), (gs, gs))
    return t


def slots_row(imgs, gs, dark=False):
    bg = HUD if dark else PANEL
    pad = 2 * gs
    out = Image.new("RGBA", (len(imgs) * (18 * gs + pad) + pad, 18 * gs + 2 * pad), (*bg, 255))
    for i, im in enumerate(imgs):
        out.alpha_composite(slot_v3(im, gs, dark), (pad + i * (18 * gs + pad), pad))
    return out.convert("RGB")


def silhouette_img(mask_or_img, s=1, bg=LIGHT_BG, fg=(20, 18, 24)):
    a = np.asarray(mask_or_img)
    m = a[..., 3] > 0 if a.ndim == 3 else a.astype(bool)
    out = np.empty(m.shape + (3,), np.uint8)
    out[:] = bg
    out[m] = fg
    im = Image.fromarray(out, "RGB")
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def mark_focus(img, focus, s, color=(255, 60, 160)):
    if not focus:
        return img
    im = img.copy()
    d = ImageDraw.Draw(im)
    x, y = focus
    r = 5 * s
    d.ellipse([(x + 0.5) * s - r, (y + 0.5) * s - r, (x + 0.5) * s + r, (y + 0.5) * s + r], outline=color, width=2)
    return im


def item_card_v3(name, img, meta, installed=None):
    """V3 card: zoom on light and dark (focus ring), silhouette at 1x and 3x, the icon in slots next to
    vanilla items of the same kind at GUI 2x, 3x and 4x, on the light inventory and on a dark strip;
    the extruded 3D (2D items) and, if any, the icon installed today."""
    z = 8 if img.width <= 36 else 6
    title = meta.get("name", name)
    top = [label(mark_focus(zoom(img, z, LIGHT_BG), meta.get("focus"), z), title),
           label(zoom(img, z, DARK_BG), "fundo escuro"),
           label(vstack([silhouette_img(img, 1), silhouette_img(img, 3), silhouette_img(img, 3, DARK_BG, (236, 233, 240))], 6),
                 "silhueta 1x/3x"),
           label(voxel(img, img.width * z), "3D extrudado (aprox.)")]
    refs = [vanilla(v) for v in meta.get("compare", VANILLA_DEFAULT.get(meta.get("kind"), []))]
    refs = [r for r in refs if r is not None]
    row = [img] + refs + ([installed] if installed is not None else [])
    cap = "este | vanilla: " + ", ".join(meta.get("compare", VANILLA_DEFAULT.get(meta.get("kind"), []))) + \
          (" | instalado hoje" if installed is not None else "")
    strips = [label(slots_row(row, gs, False), f"inventário GUI {gs}x — {cap}") for gs in (2, 3, 4)]
    strips.append(label(slots_row(row, 3, True), "barra escura GUI 3x"))
    return vstack([hstack(top), vstack(strips)])


def silhouettes_card(name, masks):
    """Silhouette options side by side: black on light and dark, at 1x and 3x, and in slots."""
    cols = []
    for key, m in masks.items():
        a = m.a if hasattr(m, "a") else np.asarray(m, bool)
        rgba = np.zeros(a.shape + (4,), np.uint8)
        rgba[a] = (20, 18, 24, 255)
        im = Image.fromarray(rgba, "RGBA")
        col = vstack([silhouette_img(a, 6), hstack([silhouette_img(a, 1), silhouette_img(a, 3),
                                                     silhouette_img(a, 3, DARK_BG, (236, 233, 240))], 6),
                      slots_row([im], 3, False)], 6)
        cols.append(label(col, f"{name}: {key}"))
    return hstack(cols, 16)


def frame_card(fam, frame):
    """A frame family alone: back + ring zoomed on light and dark, the window outlined, and in slots."""
    from .frames import compose
    shown = compose(frame, None)
    z = 8
    win = zoom(shown, z, LIGHT_BG)
    d = ImageDraw.Draw(win)
    x0, y0, x1, y1 = frame["window"]
    d.rectangle([x0 * z, y0 * z, (x1 + 1) * z - 1, (y1 + 1) * z - 1], outline=(255, 60, 160), width=2)
    top = [label(win, f"moldura {fam} (janela do conteúdo)"), label(zoom(frame["ring"], z, DARK_BG), "só o aro (camada de cima)")]
    if frame["back"] is not None:
        top.append(label(zoom(frame["back"], z, DARK_BG), "só a placa (camada de baixo)"))
    return vstack([hstack(top), label(slots_row([shown], 3), "GUI 3x"), label(slots_row([shown], 4, True), "barra escura GUI 4x")])


def skill_card(name, content, shown, frame, meta, installed=None, others=()):
    """Skill icon (3.6): what the game shows (back + content + ring) with the focus ring, the content
    alone (the layer this file paints), its silhouette, and the composed icon in slots at GUI 2x, 3x
    and 4x next to the icon installed today and the other skill icons installed (the family it joins)."""
    z = 8
    title = meta.get("name", name)
    top = [label(mark_focus(zoom(shown, z, LIGHT_BG), meta.get("focus"), z), f"{title} (como no jogo)"),
           label(zoom(content, z, DARK_BG), "só o conteúdo (layer do arquivo)"),
           label(vstack([silhouette_img(content, 1), silhouette_img(content, 3),
                         silhouette_img(content, 3, DARK_BG, (236, 233, 240))], 6), "silhueta 1x/3x")]
    row = [shown] + ([installed] if installed is not None else [])
    cap = "este" + (" | instalado hoje" if installed is not None else "")
    strips = [label(slots_row(row, gs, False), f"inventário GUI {gs}x — {cap}") for gs in (2, 3, 4)]
    strips.append(label(slots_row(row + list(others), 3, True),
                        "barra de skills (escura) GUI 3x — este | instalado hoje | outras skills instaladas"))
    return vstack([hstack(top), vstack(strips)])


EFFECT_COMPARE = ["water_breathing", "slowness", "poison", "regeneration"]


def effect_box(img, gs):
    """The effect as the HUD draws it (Gui.renderEffects): an 18x18 GUI icon inside a 24x24 box, at
    GUI scale gs, nearest sampling (a 36x36 icon is exact at gs 2 and 4)."""
    box = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(box)
    d.rectangle([0, 0, 23, 23], fill=(139, 139, 139, 230), outline=(40, 40, 40, 255))
    d.line([(1, 1), (22, 1)], fill=(198, 198, 198, 255))
    d.line([(1, 1), (1, 22)], fill=(198, 198, 198, 255))
    box = box.resize((24 * gs, 24 * gs), Image.NEAREST)
    if img is not None:
        box.alpha_composite(img.convert("RGBA").resize((18 * gs, 18 * gs), Image.NEAREST), (3 * gs, 3 * gs))
    return box


def effect_card(name, img, meta, installed=None):
    """Effect icon (36x36): zoom on light (focus) and dark, silhouette, and the HUD box at GUI 2x, 3x and
    4x next to vanilla effects (from the jar) and to the icon installed today."""
    z = 7
    top = [label(mark_focus(zoom(img, z, LIGHT_BG), meta.get("focus"), z), meta.get("name", name)),
           label(zoom(img, z, DARK_BG), "fundo escuro"),
           label(vstack([silhouette_img(img, 1), silhouette_img(img, 3)], 6), "silhueta 1x/3x")]
    refs = [vanilla(v, ("mob_effect",)) for v in meta.get("compare", EFFECT_COMPARE)]
    row = [img] + [r for r in refs if r is not None] + ([installed] if installed is not None else [])
    cap = "este | vanilla: " + ", ".join(meta.get("compare", EFFECT_COMPARE)) + (" | instalado hoje" if installed is not None else "")
    strips = []
    for gs in (2, 3, 4):
        boxes = [effect_box(im, gs) for im in row]
        strips.append(label(hstack(boxes, 2 * gs, HUD), f"HUD GUI {gs}x — {cap}"))
    return vstack([hstack(top), vstack(strips)])
