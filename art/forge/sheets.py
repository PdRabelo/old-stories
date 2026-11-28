"""Frame export shared by the pixel forge, the block forge and (later) the FX forge V2
(docs/FORJA_ITENS_V3.md 2.1, section 7 and 7.1).

Shared module: imports only numpy and Pillow.

    animated_texture(frames, frametime, interpolate=False, order=None) -> (Image, mcmeta dict)
        frames: list of RGBA images of the same size; stacked vertically, the game's format
        (<texture>.png + <texture>.png.mcmeta).
    particle_sheet(frames, ident) -> ({"<ident>_<n>.png": Image}, particle json dict)
        one PNG per frame plus assets/oldstories/particles/<ident>.json.
    cycle_qa(frames, silhouette=True, order=None) -> (errors, warnings, stats)
        the loop must close (last frame joins the first; error), mean change per frame (warnings), and
        no frame may have pixels outside the silhouette of frame 0 (error).
    gif(frames, path, frametime, order) -> preview GIF at game speed.

Every animated texture must close its cycle: paint as a function of t in 0..1 with t = i / frames.
interpolate=True only for soft colour (liquid), never for pixel art with shape.
"""
from __future__ import annotations

import numpy as np
from PIL import Image


def animated_texture(frames, frametime=3, interpolate=False, order=None):
    """Stacks the frames vertically. -> (Image, mcmeta dict)."""
    if not frames:
        raise ValueError("animated_texture: nenhum quadro")
    w, h = frames[0].size
    assert all(f.size == (w, h) for f in frames), "quadros de tamanhos diferentes"
    sheet = Image.new("RGBA", (w, h * len(frames)))
    for i, f in enumerate(frames):
        sheet.paste(f.convert("RGBA"), (0, i * h))
    anim = {"frametime": int(frametime)}
    if interpolate:
        anim["interpolate"] = True
    if order is not None:
        anim["frames"] = list(order)
    if w != h:
        anim["width"], anim["height"] = w, h
    return sheet, {"animation": anim}


def particle_sheet(frames, ident, namespace="oldstories"):
    """One PNG per frame and the particle definition. -> (dict name -> Image, json dict)."""
    files = {f"{ident}_{i}.png": f.convert("RGBA") for i, f in enumerate(frames)}
    return files, {"textures": [f"{namespace}:{ident}_{i}" for i in range(len(frames))]}


# thresholds (calibrated in step 5 against vanilla water: ~4-8 of mean RGB change per frame over the
# whole texture is already lively; small items animate a few texels, so their mean is far lower)
STILL_CHANGE = 0.05      # below this mean change per frame the animation will not be seen
BOIL_CHANGE = 8.0        # above this the texture "boils"
WRAP_FACTOR = 2.2        # the wrap (last -> first) may change at most this x the mean step (+1)


def expand_order(n_frames, order=None):
    """Playback sequence of frame indices from an mcmeta frames list (ints or {"index", "time"});
    a held frame counts once (holding adds no change)."""
    if order is None:
        return list(range(n_frames))
    return [o["index"] if isinstance(o, dict) else int(o) for o in order]


def cycle_qa(frames, silhouette=True, order=None, calm=True):
    """The loop must close, mean change per frame within limits and no frame with pixels outside the
    silhouette of frame 0. frames: distinct frames; order: the mcmeta frames list (playback order).
    calm=False skips the 'boils' warning (particle flipbooks change a lot per frame by nature).
    -> (errors, warnings, stats)."""
    arrs = [np.asarray(f.convert("RGBA"), float) for f in frames]
    seq = [arrs[i] for i in expand_order(len(arrs), order)]
    errors, warnings = [], []
    diffs = [np.abs(seq[(i + 1) % len(seq)] - seq[i])[..., :3].mean() for i in range(len(seq))]
    steps = diffs[:-1] or diffs
    step = float(np.mean(steps)) if steps else 0.0
    wrap = float(diffs[-1]) if diffs else 0.0
    stats = {"frames": len(arrs), "sequence": len(seq), "mean_change": round(step, 3),
             "wrap_change": round(wrap, 3)}
    if silhouette and arrs:
        base = arrs[0][..., 3] > 0
        for i, a in enumerate(arrs[1:], 1):
            out = (a[..., 3] > 0) & ~base
            if out.any():
                errors.append(f"quadro {i}: {int(out.sum())} pixels fora da silhueta do quadro 0")
    if len(seq) > 1:
        if wrap > step * WRAP_FACTOR + 1:
            errors.append(f"o último quadro não emenda no primeiro: {wrap:.2f} contra {step:.2f} por quadro")
        if max(diffs) < STILL_CHANGE:
            warnings.append("quadros quase iguais: a animação não vai aparecer")
        if calm and step > BOIL_CHANGE:
            warnings.append(f"mudança de {step:.1f} por quadro (> {BOIL_CHANGE:g}): vai ferver")
    return errors, warnings, stats


def gif(frames, path, frametime=3, order=None, scale=8, bg=(250, 248, 252)):
    """Preview GIF at game speed (1 tick = 50 ms), frames zoomed `scale`x on a light background."""
    seq = []
    for o in (order if order is not None else range(len(frames))):
        idx, time = (o["index"], o.get("time", frametime)) if isinstance(o, dict) else (int(o), frametime)
        im = frames[idx].convert("RGBA")
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        canvas = Image.new("RGBA", im.size, bg + (255,))
        canvas.alpha_composite(im)
        seq.append((canvas.convert("RGB"), time * 50))
    seq[0][0].save(path, save_all=True, append_images=[s for s, _ in seq[1:]],
                   duration=[d for _, d in seq], loop=0, disposal=1)
