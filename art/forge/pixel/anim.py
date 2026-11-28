"""Animated textures of the pixel forge (FORJA_ITENS_V3 section 7), shared by the icon (__main__) and the
3D texture (held3d). The frame stacking and the cycle QA live in forge.sheets."""
from __future__ import annotations

import json


def anim_order(anim):
    """mcmeta frames list: explicit `order`, or `hold` (ticks frame 0 stays still before the rest)."""
    if anim.get("order") is not None:
        return list(anim["order"])
    if anim.get("hold"):
        return [{"index": 0, "time": int(anim["hold"])}] + list(range(1, anim["frames"]))
    return None


def export_animation(name, frames, meta, out):
    """Animated texture (section 7): <name>_anim.png (frames stacked), <name>_anim.png.mcmeta,
    <name>_anim.gif (game speed) and the cycle QA. -> (errors, warnings, stats)."""
    from .. import sheets
    anim = meta["animate"]
    order = anim_order(anim)
    sheet, mcmeta = sheets.animated_texture(frames, anim.get("frametime", 3), anim.get("interpolate", False), order)
    sheet.save(out / f"{name}_anim.png")
    (out / f"{name}_anim.png.mcmeta").write_text(json.dumps(mcmeta, indent=2) + "\n", encoding="utf-8")
    sheets.gif(frames, out / f"{name}_anim.gif", anim.get("frametime", 3), order,
               scale=max(2, 256 // frames[0].width))
    flip = bool(anim.get("flipbook"))     # partícula: a forma muda e a mudança por quadro é grande por natureza
    return sheets.cycle_qa(frames, silhouette=not flip, order=order, calm=not flip)
