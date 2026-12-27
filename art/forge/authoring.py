"""Authoring previews and warnings (docs/FORJA_MOBS_V3.md, Frente 3). Nothing here fails a build: these
are new previews (head close-up, silhouettes, side by side with a reference) and warnings in qa.txt.

Every warning has an id (to switch it off per mob with Model(waive={id: "why"})) and a scope (outside its
scope it does not run, and qa.txt says so). The body plan (Model(body=...)) decides the scopes: a warning
that assumes a shape (a biped thin from the front) never runs on another plan.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from . import render as R
from .core import srgb_to_oklab

ART = Path(__file__).resolve().parents[1]

# ---- thresholds. Calibrated on the validation set (docs/FORJA_MOBS_V3.md 3.2): the current wendigo_a3
# fires focal_point, skull_block and thin_front; the ash_scorpion fires nothing the eye does not confirm;
# the golem fires skull_block (and waives it). Measured values are recorded in that document.
FOCAL_MIN_SHARE = 0.0005    # attention pixels (lit or accent) visible: at least this share of the mob...
FOCAL_MIN_PX = 6            # ...and at least this many pixels, at the 240 px QA views
FOCAL_RATIO = 3.5           # paint contrast, centre / surround peak below this = uniform (no focal point)
FOCAL_CENTRE = 2            # box radii (px at the 240 px views) of the centre and of the surround
FOCAL_SURROUND = 12
HEAD_CONTRAST = 1.0         # head luminance std / body luminance std, 3/4 view
SKULL_BLOCK = 0.40          # largest cube of the head bone / volume of the cubes of that bone
THIN_FRONT = 0.60           # front / profile area of the silhouette MASS (biped only; see OPEN_FRAC)
OPEN_FRAC = 0.03            # opening radius for the mass silhouettes, as a share of the height

WARNINGS = {
    "focal_point": "todo mob",
    "head_contrast": "com cabeça",
    "skull_block": "com cabeça",
    "thin_front": "body=biped",
    "gait_lift": "marchas com pés medidos",
    "gait_rate": "marchas",
}

SKY = np.array([255, 0, 255], float)
QA_SIZE = (240, 240)


def check_waive(model):
    bad = [w for w in model.waive if w not in WARNINGS and not (w.startswith("mira ") and w[5:] in model.anims)]        # "mira <golpe>": ver weapon_aim_qa
    if bad:
        raise SystemExit(f"{model.id}: waive com aviso desconhecido {bad} (avisos: {', '.join(WARNINGS)})")


def verdict(model, wid, ok, text):
    """One qa.txt line for warning `wid`."""
    if wid in model.waive:
        return f"{wid}: {text} -> dispensado ({model.waive[wid]})"
    return f"{wid}: {text} " + ("OK" if ok else "<- aviso")


def out_of_scope(wid, why):
    return f"{wid}: não se aplica ({why})"


# ---------------------------------------------------------------- id textures and renders

def id_texture(tex, mask):
    """White where mask (texture-space bool) and opaque, black elsewhere; alpha kept (cards cut alike)."""
    a = np.asarray(tex.convert("RGBA")).copy()
    on = mask & (a[..., 3] > 0)
    a[..., :3] = 0
    a[on, :3] = 255
    return Image.fromarray(a, "RGBA")


def black_texture(tex):
    a = np.asarray(tex.convert("RGBA")).copy()
    a[..., :3] = 0
    return Image.fromarray(a, "RGBA")


def _cams(geo, views, size, only=None, margin=0.9):
    scale = min(R.fit_camera(geo, {}, *R.VIEWS[v], size, margin, only)[0] for v in views)
    pts = np.concatenate([P for P, *_ in R.build_triangles(geo, {}, only)])
    center = tuple((pts.max(0) + pts.min(0)) / 2)
    return {v: R.Camera(*R.VIEWS[v], scale, center, size) for v in views}


def _flat(geo, tex, cam, only=None):
    """Albedo render (no light) on the magenta sky -> (rgb float, mask)."""
    im = np.asarray(R.render(geo, tex, {}, cam, bg=tuple(SKY), ground=False, ssaa=1, only=only, flat=True), float)
    return im, np.abs(im - SKY).sum(2) > 0


def _box_mean(a, r):
    """Mean over a (2r+1)^2 window (edges clamped), via an integral image."""
    p = np.pad(a, r + 1, mode="edge")
    c = p.cumsum(0).cumsum(1)
    n = 2 * r + 1
    s = c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]
    return s[:a.shape[0], :a.shape[1]] / (n * n)


def _dilate(m, r):
    p = np.pad(m, r)
    out = np.zeros_like(m)
    H, W = m.shape
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= p[dy:dy + H, dx:dx + W]
    return out


def contrast_texture(model, tex):
    """Texture whose grey level is the local contrast of the paint: std of the lightness in a 3x3 window
    INSIDE each face (windows never cross into the neighbouring face of the atlas), 0.15 = white."""
    a = np.asarray(tex.convert("RGBA"))
    L = srgb_to_oklab(a[..., :3].astype(float))[..., 0]
    C = np.zeros(L.shape)
    for x, y, w, h in getattr(model, "face_rects", []):
        if w < 1 or h < 1:
            continue
        sub = L[y:y + h, x:x + w]
        mu = _box_mean(sub, 1)
        mu2 = _box_mean(sub * sub, 1)
        C[y:y + h, x:x + w] = np.sqrt(np.clip(mu2 - mu * mu, 0, None))
    out = a.copy()
    g = np.clip(C / 0.15 * 255, 0, 255).astype(np.uint8)
    out[..., 0] = out[..., 1] = out[..., 2] = g
    return Image.fromarray(out, "RGBA")


def _erode(m, r):
    p = np.pad(m, r)
    out = np.ones_like(m)
    H, W = m.shape
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out &= p[dy:dy + H, dx:dx + W]
    return out


# ---------------------------------------------------------------- previews

def focal_bone(model):
    """Where the focal point should be: Model(focus=...) if given (a concept whose focal point is not the
    head), else the head."""
    if model.focus:
        assert model.focus in model.bones, f"Model(focus={model.focus!r}): bone does not exist"
        return model.focus
    return model.head_bone()


def head_bone_or_focus(model):
    h = model.head_bone()
    if h:
        return h, "head"
    if model.focus:
        assert model.focus in model.bones, f"Model(focus={model.focus!r}): bone does not exist"
        return model.focus, "focus"
    return None, None


def previews(model, geo, tex, out):
    """04_head.png, 05_silhouette.png and (with Model(reference=...)) 00_vs_ref.png."""
    bone, kind = head_bone_or_focus(model)
    made = []
    if bone:
        sub = model.subtree(bone)
        views = ("3/4 right", "front", "right")
        cams = _cams(geo, views, (300, 300), only=sub, margin=0.8)
        ims = [R.label(R.render(geo, tex, {}, cams[v]), f"{kind} ({bone}): {v}") for v in views]
        R.sheet(ims, 3).save(out / "04_head.png")
        made.append("04_head.png")
    black = black_texture(tex)
    views = ("front", "right", "top")
    cams = _cams(geo, views, (300, 300))
    ims = []
    for v in views:
        cams[v].pitch = 89.9 if v == "top" else cams[v].pitch
        cam = R.Camera(cams[v].yaw if v != "top" else 0, cams[v].pitch, cams[v].scale, cams[v].center, cams[v].size)
        ims.append(R.label(R.render(geo, black, {}, cam, bg=(255, 255, 255), ground=False, ssaa=2, flat=True), v))
    R.sheet(ims, 3).save(out / "05_silhouette.png")
    made.append("05_silhouette.png")
    if model.reference:
        ref = Path(model.reference)
        ref = ref if ref.is_absolute() else ART / ref
        if ref.exists():
            r = Image.open(ref).convert("RGB")
            H = 480
            r = r.resize((max(1, round(r.width * H / r.height)), H), Image.LANCZOS)
            view = model.preview.get("ref_view", "3/4 right")
            cam = _cams(geo, (view,), (int(H * 0.9), H), margin=0.92)[view]
            mob = R.label(R.render(geo, tex, {}, cam), f"{model.id}: {view}")
            sheet = Image.new("RGB", (mob.width + r.width, H), (236, 233, 240))
            sheet.paste(mob, (0, 0))
            sheet.paste(R.label(r, f"referência: {ref.name}"), (mob.width, 0))
            sheet.save(out / "00_vs_ref.png")
            made.append("00_vs_ref.png")
    return made


# ---------------------------------------------------------------- warnings

def measures(model, geo, tex):
    """Numbers behind the authoring warnings (also used for the calibration table)."""
    res = {}
    glow = getattr(model, "_glow_img", None)
    tex_rgba = np.asarray(tex.convert("RGBA"))
    lit = np.zeros(tex_rgba.shape[:2], bool)
    if glow is not None:
        lit = np.asarray(glow.convert("RGBA"))[..., 3] > 0
    attention = id_texture(tex, lit | model.texel_accent)
    ctex = contrast_texture(model, tex)
    head, _ = head_bone_or_focus(model)
    fb = focal_bone(model)
    head_tex = id_texture(tex, np.isin(model.texel_bone, list(model.subtree(fb)))) if fb else None
    head_only = id_texture(tex, np.isin(model.texel_bone, list(model.subtree(head)))) if head else None
    cams = _cams(geo, ("front", "3/4 right"), QA_SIZE)
    vis, ratios, focal_in_head, hc = [], [], [], None
    for v, cam in cams.items():
        alb, mask = _flat(geo, tex, cam)
        att, _ = _flat(geo, attention, cam)
        att = (att[..., 0] > 127) & mask
        n_mob, n_att = int(mask.sum()), int(att.sum())
        vis.append((v, n_att, n_mob))
        L = srgb_to_oklab(np.clip(alb, 0, 255))[..., 0]
        inner = _erode(mask, 1)
        # contrast OF THE PAINT (measured inside each face in texture space, then seen from this view):
        # the border between a pale skull and dark fur is shape, not a focal point
        cm, _ = _flat(geo, ctex, cam)
        raw = np.where(inner, cm[..., 0] / 255.0, 0.0)
        # centre / surround: a FOCAL spot is much more contrasted than the region around it (a pale skull
        # with cracks all over is a region, not a point)
        cov = np.maximum(_box_mean(inner.astype(float), FOCAL_SURROUND), 1e-3)
        surround = _box_mean(raw, FOCAL_SURROUND) / cov
        C = _box_mean(raw, FOCAL_CENTRE) / np.maximum(_box_mean(inner.astype(float), FOCAL_CENTRE), 1e-3)
        C = np.where(inner, C / np.maximum(surround, 0.02), 0.0)
        if inner.sum() > 20:
            ratios.append((v, float(np.percentile(C[inner], 99.8))))
        if head_tex is not None:
            hd, _ = _flat(geo, head_tex, cam)
            hm = (hd[..., 0] > 127) & mask
            if hm.any():
                ys, xs = np.nonzero(hm)
                pad = 0.1 * max(np.ptp(ys), np.ptp(xs), 4)
                box = (xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad)
                if n_att >= max(FOCAL_MIN_PX, FOCAL_MIN_SHARE * n_mob):
                    dens = _box_mean(att.astype(float), 6)          # the densest cluster of attention
                    fy, fx = np.unravel_index(np.argmax(dens), dens.shape)
                else:
                    fy, fx = np.unravel_index(np.argmax(np.where(inner, C, -1)), C.shape)
                focal_in_head.append((v, box[0] <= fx <= box[2] and box[1] <= fy <= box[3]))
        if head_only is not None and v == "3/4 right":
            ho, _ = _flat(geo, head_only, cam)
            hm = (ho[..., 0] > 127) & mask
            body = mask & ~hm
            if body.sum() > 20 and hm.sum() > 20:
                hc = float(L[hm].std() / max(L[body].std(), 1e-4))
    res["attention"] = vis
    res["contrast_ratio"] = ratios
    res["focal_in_head"] = focal_in_head
    res["head_contrast"] = hc
    if head:
        vols = [float(np.prod(c.size)) for c in model.cubes if c.bone == head]
        res["skull_block"] = (max(vols) / sum(vols)) if vols and sum(vols) > 0 else None
    # silhouettes, front / profile, of the MASS: an opening (erode, then dilate) of OPEN_FRAC of the
    # height removes thin appendages (legs, antlers, fingers, cards) that would widen the front view
    black = black_texture(tex)
    cams = _cams(geo, ("front", "right"), QA_SIZE)
    ms = {v: _flat(geo, black, cam)[1] for v, cam in cams.items()}
    ys = np.nonzero(ms["right"])[0]
    r = max(1, round(OPEN_FRAC * (ys.max() - ys.min()))) if len(ys) else 1
    area = {v: int(_dilate(_erode(m, r), r).sum()) for v, m in ms.items()}
    res["thin_front"] = area["front"] / max(area["right"], 1)
    res["thin_front_raw"] = int(ms["front"].sum()) / max(int(ms["right"].sum()), 1)
    return res


def authoring_qa(model, geo, tex):
    """qa.txt lines for the authoring warnings."""
    check_waive(model)
    mz = measures(model, geo, tex)
    rep = []
    vis = mz["attention"]
    visible = any(n >= max(FOCAL_MIN_PX, FOCAL_MIN_SHARE * tot) for v, n, tot in vis)
    ratio = max((r for v, r in mz["contrast_ratio"]), default=0.0)
    uniform = ratio < FOCAL_RATIO
    head, kind = head_bone_or_focus(model)
    target = focal_bone(model)
    out_head = [v for v, inside in mz["focal_in_head"] if not inside]
    att = ", ".join(f"{v} {n}/{tot} px" for v, n, tot in vis)
    text = f"aceso/acento visível {att}; contraste da pintura centro/entorno {ratio:.2f} (uniforme < {FOCAL_RATIO})"
    ok = not (not visible and uniform)
    if ok and target and out_head:
        ok = False
        text += f"; o ponto focal cai fora da caixa de {target} em {', '.join(out_head)}"
    elif not ok:
        text += " (sem ponto focal)"
    rep.append(verdict(model, "focal_point", ok, text))
    if head and kind == "head":
        hc = mz["head_contrast"]
        if hc is None:
            rep.append(out_of_scope("head_contrast", "cabeça não visível na vista 3/4"))
        else:
            rep.append(verdict(model, "head_contrast", hc >= HEAD_CONTRAST,
                               f"desvio de luminância cabeça/corpo {hc:.2f} (mín {HEAD_CONTRAST})"
                               + ("" if hc >= HEAD_CONTRAST else " (a cabeça tem menos detalhe que o corpo)")))
        sb = mz.get("skull_block")
        rep.append(verdict(model, "skull_block", sb is None or sb <= SKULL_BLOCK,
                           f"maior cubo de {head} / cubos do osso {sb:.2f} (máx {SKULL_BLOCK})"
                           + ("" if sb is None or sb <= SKULL_BLOCK else " (cabeça é um bloco único)")))
    else:
        rep.append(out_of_scope("head_contrast", "sem osso de cabeça"))
        rep.append(out_of_scope("skull_block", "sem osso de cabeça"))
    tf = mz["thin_front"]
    if model.body == "biped":
        rep.append(verdict(model, "thin_front", tf >= THIN_FRONT,
                           f"silhueta frente/perfil {tf:.2f} (mín {THIN_FRONT})"
                           + ("" if tf >= THIN_FRONT else " (lê como palito de frente)")))
    else:
        rep.append(out_of_scope("thin_front", f"body={model.body or 'não declarado'}; frente/perfil {tf:.2f}"))
    return rep, mz
