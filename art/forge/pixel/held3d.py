"""Held 3D items (kind="held3d", docs/FORJA_ITENS_V3.md 4.2 to 4.5): the item file defines model3d() ->
dict(model=Model(k=2, color="free"), hold="blade"|"staff"|"held", grip=(x, y, z), display={override}).

    python -m forge.pixel 3d <nome ...>      (rodar de dentro de art/)

Writes in art/forge/out/pixel/3d/: <nome>.json (the 3D element model, models/item/3d/<nome>.json once
installed), <nome>.png (its texture, textures/item/3d/<nome>.png), <nome>_glowmask.png when it glows,
<nome>_card.png (all perspectives) and <nome>.txt (QA). Installation (separate_transforms) is step 4.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from .. import elements as E
from .. import elements_render as ER
from ..color import srgb_to_oklab
from . import preview

OUT = Path(__file__).resolve().parents[1] / "out" / "pixel"
MEAN_DE_WARN = 0.10            # OKLab distance: mean colour of the icon vs the 3D model as seen (3/4)
VANILLA_HELD = {"blade": "iron_sword", "staff": "iron_sword", "held": "iron_sword"}


def build3d(name, mod, icon, variant=None):
    """Returns (errors, warnings, stats). variant: index of META["variants"] (name is then <id>_<variant>):
    model3d(variant=i) draws it, and it is written as its own model (install adds the overrides)."""
    spec = mod.model3d() if variant is None else mod.model3d(variant=variant)
    m = spec["model"]
    out = OUT / "3d"
    out.mkdir(parents=True, exist_ok=True)
    tex_ref = f"oldstories:item/3d/{name}"
    model, tex, glow, rep = E.held_model(m, spec["hold"], spec["grip"], tex_ref, spec.get("display"))
    errors, warnings = list(rep["errors"]), list(rep["warnings"])
    (out / f"{name}.json").write_text(json.dumps(model, indent=1) + "\n", encoding="utf-8")
    tex.save(out / f"{name}.png")
    gp = out / f"{name}_glowmask.png"
    if glow.getbbox():
        glow.save(gp)
    elif gp.exists():
        gp.unlink()
    # the 3D and the icon are the same object: compare mean colours (OKLab)
    a = srgb_to_oklab(E.mean_colour(icon))
    b = srgb_to_oklab(ER.view_mean(model, tex))
    de = float(np.linalg.norm(a - b))
    if de > MEAN_DE_WARN:
        warnings.append(f"cor média do 3D longe da do ícone (ΔE OKLab {de:.3f} > {MEAN_DE_WARN})")
    glowing = sum(1 for el in model["elements"] if "neoforge_data" in el)
    stats = f"{len(model['elements'])} elementos, textura {rep['tex'][0]}x{rep['tex'][1]}, " \
            f"{glowing} com brilho, ΔE ícone/3D {de:.3f}"
    if spec.get("halo"):
        eh, sth = export_halo(name, m, spec, model, tex, out)
        errors += eh
        stats += f", {sth}"
    else:
        for f in out.glob(f"{name}_halo*"):
            f.unlink()
    anim = mod.META.get("animate") if variant is None else None
    if anim:
        ea, wa, sta = animate3d(name, mod, model, tex, spec, out)
        errors += ea
        warnings += [f"animação: {w}" for w in wa]
        stats += f", animação {sta}"
    vanilla = [(v, preview.vanilla(v)) for v in mod.META.get("compare", [])]
    vanilla = [(n, im) for n, im in vanilla if im is not None]
    held = preview.vanilla(VANILLA_HELD.get(spec["hold"], "iron_sword"))
    notes = [f"erro: {e}" for e in errors] + [f"aviso: {w}" for w in warnings] + \
            ["1ª pessoa aproximada; brilho na mão (neoforge_data) verificar no jogo; ajuste fino do display no jogo"]
    ER.card(name, model, tex, icon, vanilla, held, mod.META.get("name"), notes).save(out / f"{name}_card.png")
    lines = [f"{name}: {stats}"] + [f"  erro: {e}" for e in errors] + [f"  aviso: {w}" for w in warnings] + \
            [f"  nota: {n}" for n in rep["notes"]]
    (out / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return errors, warnings, stats


def animate3d(name, mod, model0, tex0, spec0, out):
    """Animated 3D texture (FORJA_ITENS_V3 section 7): model3d(t) for t = i/frames, the SAME geometry in
    every frame (error otherwise: only the texture may move), frames stacked into <name>_anim.png +
    .mcmeta (what install copies to textures/item/3d/), a GIF of the 3D close-up at game speed and the
    cycle QA. No quantisation in the 3D texture, so the still texels are identical in every frame."""
    from .. import sheets
    from .anim import anim_order, export_animation
    anim = mod.META["animate"]
    frames, errors = [tex0], []
    for i in range(1, anim["frames"]):
        spec = mod.model3d(t=i / anim["frames"])
        model, tex, _, rep = E.held_model(spec["model"], spec["hold"], spec["grip"],
                                          model0["textures"]["0"], spec.get("display"))
        if model["elements"] != model0["elements"] or tex.size != tex0.size:
            errors.append(f"quadro {i}: a geometria mudou (só a textura pode animar)")
        frames.append(tex)
    ea, wa, st = export_animation(name, frames, mod.META, out)
    # close-up 3/4 of every frame, at game speed
    t0 = ER.tex_array(tex0)
    tris = ER.triangles(model0, (t0.shape[1], t0.shape[0]))
    pts = np.concatenate([P for P, *_ in tris])
    cam = ER.fit(pts, 35, 20, (220, 300))
    views = [ER.draw([(ER.triangles(model0, (t0.shape[1], t0.shape[0])), ER.tex_array(f), "entity")], cam)
             for f in frames]
    sheets.gif(views, out / f"{name}_anim3d.gif", anim.get("frametime", 3),
               anim_order(anim), scale=1)
    return errors + ea, wa, f"{st['frames']} quadros, {st['mean_change']}/quadro"


def export_halo(name, m, spec, model, tex, out):
    """Halo in the hand (the sky_bell's glow, drawn by the item model): <name>_halo.json (glow cards),
    <name>_halo.png (frame 0) and <name>_halo_anim.png + .mcmeta (the pulse, interpolated), and
    <name>_halo_preview.png: the 3/4 close-up with the glow ADDED on top (approximate: no occlusion by the
    staff; the game hides the glow behind it). -> (errors, stats)."""
    from .. import sheets
    h = spec["halo"]
    off = E.grip_offset(m, spec["hold"], spec["grip"])
    hm, errors = E.halo_model(h["halos"], off, f"oldstories:item/3d/{name}_halo")
    (out / f"{name}_halo.json").write_text(json.dumps(hm, indent=1) + "\n", encoding="utf-8")
    frames = E.halo_texture(h["color"], h["frames"], pulse=h["pulse"], flare=h["flare"])
    frames[0].save(out / f"{name}_halo.png")
    sheet, mcmeta = sheets.animated_texture(frames, h["frametime"], interpolate=True)
    sheet.save(out / f"{name}_halo_anim.png")
    (out / f"{name}_halo_anim.png.mcmeta").write_text(json.dumps(mcmeta, indent=2) + "\n", encoding="utf-8")
    ec, wc, st = sheets.cycle_qa(frames, silhouette=False)   # degradê: a borda acende na onda, de propósito
    errors += [f"halo: {e}" for e in ec]
    # preview: body as the game lights it, glow summed on top, at rest and at the swell
    t0 = ER.tex_array(tex)
    tris = ER.triangles(model, (t0.shape[1], t0.shape[0]))
    pts = np.concatenate([P for P, *_ in tris])
    tiles = []
    for yaw, label in ((35, "3/4"), (100, "perfil")):
        cam = ER.fit(pts, yaw, 20, (220, 300))
        body = np.asarray(ER.draw([(tris, t0, "entity")], cam, bg=(40, 44, 52)).convert("RGB"), float)
        for k, tag in ((0, "repouso"), (int(0.7 * h["frames"]), "onda forte")):
            ht = ER.tex_array(frames[k])
            ht[..., 3] = 255.0                       # additive: the intensity is in the RGB, nothing is cut
            glow = np.zeros_like(body)
            for el in hm["elements"]:                # each card on its own, summed (additive, no depth)
                htris = ER.triangles(dict(hm, elements=[el]), (ht.shape[1], ht.shape[0]))
                glow += np.asarray(ER.draw([(htris, ht, "flat")], cam, bg=(0, 0, 0)).convert("RGB"), float)
            img = Image.fromarray(np.clip(body + glow, 0, 255).astype(np.uint8))
            tiles.append(ER.label(img, f"halo {label}, {tag} (aprox.)"))
    ER.hstack(tiles).save(out / f"{name}_halo_preview.png")
    return errors, f"halo {len(hm['elements'])} cartões, pulso {st['mean_change']}/quadro"
