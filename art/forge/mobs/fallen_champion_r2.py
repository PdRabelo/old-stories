"""Prévias da reforma R2 do Campeão Caído (docs/CAMPEAO_REFORMA.md): movimento e animação.

    python -m forge.mobs.fallen_champion_r2            (da pasta art/, depois do `build fallen_champion`)
    python -m forge.mobs.fallen_champion_r2 combo_thrust strafe_r

Lê os arquivos exportados em art/forge/out/fallen_champion/ (geo, animação, textura e o mob.json) e grava em
art/forge/out/fallen_champion/r2/ um GIF por animação, com duas vistas lado a lado (de perfil e 3/4) e o CHÃO QUE
ANDA: pela root motion do golpe (model.root_motion do JSON) ou, numa marcha, pelo passo medido (model.gaits). Um pé
plantado tem de ficar parado sobre o mesmo ladrilho; se escorrega, patina. A animação de fase que toca junto no jogo
(o controlador de fase, por cima do corpo) entra por cima: a sombra some na fase 1, aparece no Eco da fase 2.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from forge import render as R

OUT = Path(__file__).resolve().parents[1] / "out" / "fallen_champion"
K = 2                                           # o campeão é k=2: a geometria exportada é 2x o model px

# animação -> animação de fase que toca junto (None = fase 1, sombra escondida)
PHASE_OF = {"possession": "phase_break2", "the_void": "phase_break3"}
PHASE2 = ("_echo", "cross_cut", "fissure")
PHASE3 = ("tired_idle", "iai", "kneel", "defeated")

DEFAULT = ["walk", "run", "walk_back", "strafe_l", "strafe_r", "backstep", "combo_thrust", "combo_sweep",
           "combo_thrust_echo", "riposte", "guard_broken", "fissure", "possession", "the_void", "idle", "guard"]


def phase_anim(name):
    if name in PHASE_OF:
        return PHASE_OF[name]
    if any(p in name for p in PHASE2):
        return "phase2"
    if name in PHASE3:
        return "phase3"
    return "phase1"


def root_fn(mob, name, anims):
    """-> fn(t) -> (x, z) em unidades da geometria (o deslocamento da entidade), ou None."""
    model = mob["model"]
    rows = model.get("root_motion", {}).get(name)
    if rows:
        ts = np.array([r[0] for r in rows], float)
        fw = np.array([r[1] for r in rows], float)
        rt = np.array([r[2] for r in rows], float)

        def f(t):
            tick = t * 20 + 2                       # hit_tick: 2 ticks de transição do controlador
            return (np.interp(tick, ts, rt) * 16 * K, -np.interp(tick, ts, fw) * 16 * K)
        return f
    for g in model.get("gaits", []):
        if g["anim"] == name:
            d = {"forward": (0, -1), "back": (0, 1), "right": (1, 0), "left": (-1, 0)}[g.get("dir", "forward")]
            v = g["stride"] * 16 / g["cycle"] * K       # unidades por segundo
            return lambda t: (d[0] * v * t, d[1] * v * t)
    return None


def frame(geo, tex, anims, name, overlay, t, root, views, size, scale, center):
    pose = anims.pose(name, t)
    if overlay:
        L2 = anims.length(overlay)
        pose.update(anims.pose(overlay, t % L2 if anims.anims[anims.find(overlay)].get("loop") else min(t, L2)))
    ims = []
    for yaw, pitch in views:
        cam = R.Camera(yaw, pitch, scale, center, size)
        ims.append(R.render(geo, tex, pose, cam, ssaa=1, ground_shift=None if root is None else root(t)))
    W = sum(im.width for im in ims)
    out = Image.new("RGB", (W, size[1] + 16), (236, 233, 240))
    x = 0
    for im in ims:
        out.paste(im, (x, 16))
        x += im.width
    ImageDraw.Draw(out).text((4, 2), f"{name}  {t:.2f}s" + (f"  (+{overlay})" if overlay else ""), fill=(40, 40, 50))
    return out


def slip(geo, anims, name, root, n_per_s=40):
    """Quanto cada pé escorrega NO MUNDO enquanto está apoiado, em model px: um ponto FIXO na sola (o meio da sola
    no repouso, levado pelo osso do pé) mais o que a entidade anda (raiz), contado só entre quadros em que a sola
    está no chão (até 0,3 px). -> {pé: (total, pior em px por tick)}. Zero = plantado de verdade."""
    L = anims.length(name)
    n = max(4, int(L * n_per_s))
    rest_tris = R.build_triangles(geo, {})
    rest_m = R.bone_matrices(geo, {})
    ref = {}
    for f in ("foot_r", "foot_l"):
        pts = [P for P, uv, nn, b in rest_tris if b == f]
        V = np.concatenate(pts)
        sole = V[V[:, 1] <= V[:, 1].min() + 0.3 * K].mean(0)
        ref[f] = np.linalg.inv(rest_m[f]) @ np.r_[sole, 1]
    prev, out = {}, {}
    for i in range(n + 1):
        t = L * i / n
        pose = anims.pose(name, t)
        mats = R.bone_matrices(geo, pose)
        tris = R.build_triangles(geo, pose)
        rx, rz = (0.0, 0.0) if root is None else root(t)
        for f in ("foot_r", "foot_l"):
            low = min(P[:, 1].min() for P, uv, nn, b in tris if b == f)
            w = (mats[f] @ ref[f])[:3]
            w = np.array([w[0] + rx, w[2] + rz]) / K
            on = low / K <= 0.3
            if f in prev and on and prev[f][1]:
                d = float(np.hypot(*(w - prev[f][0])))
                tot, worst = out.get(f, (0.0, 0.0))
                out[f] = (tot + d, max(worst, d * n / L / 20.0))
            prev[f] = (w, on)
    return out


def main(names):
    geo = R.Geo(str(OUT / "fallen_champion.geo.json"))
    anims = R.Animations(str(OUT / "fallen_champion.animation.json"))
    tex = Image.open(OUT / "fallen_champion.png")
    mob = json.loads((OUT / "fallen_champion.mob.json").read_text(encoding="utf-8"))
    dest = OUT / "r2"
    dest.mkdir(exist_ok=True)
    views = [(90, 20), (40, 18)]
    report = []
    for name in names or DEFAULT:
        overlay = phase_anim(name)
        try:
            anims.find(overlay)
        except Exception:
            overlay = None
        big = overlay in ("phase2", "phase_break2", "phase_break3")
        size, scale = ((380, 380), 2.0) if big else ((340, 300), 2.6)
        center = (0, 44, 0) if big else (0, 34, 0)
        root = root_fn(mob, name, anims)
        L = anims.length(name)
        n = max(2, int(round(L * 20)))
        frames = [frame(geo, tex, anims, name, overlay, L * i / n, root, views, size, scale, center) for i in range(n)]
        frames[0].save(dest / f"{name}.gif", save_all=True, append_images=frames[1:], duration=50, loop=0)
        sl = slip(geo, anims, name, root)
        line = f"{name}: " + ", ".join(f"{f} escorrega {tot:.1f} px (pior {w:.2f} px/tick)" for f, (tot, w) in sl.items())
        print(line)
        report.append(line)
    (dest / "escorregar.txt").write_text(chr(10).join(report), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
