"""Folha de variantes da Mácula do Campeão Caído (R1 da reforma, docs/CAMPEAO_REFORMA.md).

    cd art && python -m forge.mobs.fallen_champion_variants [A B C]

Para cada variante: constrói o campeão com `CORRUPTION = <v>`, e desenha o homem sozinho (a sombra escondida) nas três
fases (a textura da fase + a pose do controlador de fase, por cima da guarda parada) em quatro vistas, mais um close
do tronco na fase 3. Saída em art/forge/out/fallen_champion/variantes/<v>.png e closes.png.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from forge import render as R
from forge.mobs import fallen_champion as FC
from forge.mobs import fallen_macula as MAC

OUT = Path(__file__).resolve().parents[1] / "out" / "fallen_champion" / "variantes"
VIEWS = ("front", "3/4 right", "back", "3/4 left")
SIZE = (300, 340)


def pose_for(anims, stage):
    pose = dict(anims.pose("idle", 0.6))
    pose.update(anims.pose(f"phase{stage}", 0.0))
    pose["shade_root"] = (np.zeros(3), np.zeros(3), np.zeros(3))      # o homem sozinho
    return pose


def title(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, img.width, 22), fill=(40, 30, 50))
    d.text((8, 5), text, fill=(240, 236, 244))
    return img


def build_variant(v):
    FC.CORRUPTION = v
    m = FC.build()
    files = m.build(OUT / f"_build_{v}")
    geo = R.Geo(files["geo"])
    anims = R.Animations(files["anim"])
    tex = {1: Image.open(files["tex"])}
    for st in (2, 3):
        tex[st] = Image.open(Path(files["tex"]).with_name(f"{m.id}_p{st}.png"))
    return geo, anims, tex


def sheet(v, geo, anims, tex):
    rows = []
    pose3 = pose_for(anims, 3)
    scale = min(R.fit_camera(geo, pose3, *R.VIEWS[w], SIZE, margin=0.85)[0] for w in VIEWS)
    pts = np.concatenate([P for P, *_ in R.build_triangles(geo, pose3)])
    center = tuple((pts.max(0) + pts.min(0)) / 2)
    for st in (1, 2, 3):
        pose = pose_for(anims, st)
        ims = [R.label(R.render(geo, tex[st], pose, R.Camera(*R.VIEWS[w], scale, center, SIZE)), f"fase {st}, {w}")
               for w in VIEWS]
        rows.append(R.sheet(ims, len(VIEWS)))
    w, h = rows[0].size
    out = Image.new("RGB", (w, h * 3 + 24), (236, 233, 240))
    title(out, MAC.VARIANTS[v]["title"])
    for i, r in enumerate(rows):
        out.paste(r, (0, 24 + i * h))
    return out


def close(geo, anims, tex, v):
    pose = pose_for(anims, 3)
    ims = []
    for w in ("front", "3/4 left", "back"):
        yaw, pitch = R.VIEWS[w]
        ims.append(R.label(R.render(geo, tex[3], pose, R.Camera(yaw, pitch, 9.0, (0, 44, 0), (300, 300))),
                           f"{v} fase 3, {w}"))
    return R.sheet(ims, 3)


def shade_sheet():
    """A sombra nova sozinha (champion_shade): contato em 6 vistas e close do elmo e do peito."""
    from forge.mobs import champion_shade as CS
    m = CS.build()
    files = m.build(OUT / "_build_shade")
    geo, tex = R.Geo(files["geo"]), Image.open(files["tex"])
    anims = R.Animations(files["anim"])
    pose = anims.pose("idle", 0.4)
    R.contact_sheet(geo, tex, pose=pose).save(OUT / "sombra.png")
    ims = []
    for w in ("front", "3/4 right", "3/4 left"):
        yaw, pitch = R.VIEWS[w]
        ims.append(R.label(R.render(geo, tex, pose, R.Camera(yaw, pitch, 7.0 * m.k / 2, (0, 86, 12), (360, 360))),
                           f"sombra, {w}"))
    R.sheet(ims, 3).save(OUT / "sombra_close.png")
    print("ok", OUT / "sombra.png")


def together(v="A"):
    """A fase 2 como o jogador vê: o campeão com a sombra presa às costas, de frente, 3/4 e de lado."""
    geo, anims, tex = build_variant(v)
    pose = dict(anims.pose("idle", 0.6))
    pose.update(anims.pose("phase2", 0.4))
    ims = []
    for w in ("front", "3/4 right", "right", "3/4 left"):
        yaw, pitch = R.VIEWS[w]
        sc, ce = R.fit_camera(geo, pose, yaw, pitch, (320, 400), margin=0.9)
        ims.append(R.label(R.render(geo, tex[2], pose, R.Camera(yaw, pitch, sc, ce, (320, 400))), f"fase 2, {w}"))
    R.sheet(ims, 4).save(OUT / "fase2_junto.png")
    print("ok", OUT / "fase2_junto.png")


def main(variants):
    if variants == ["together"]:
        OUT.mkdir(parents=True, exist_ok=True)
        together()
        return
    if variants == ["shade"]:
        OUT.mkdir(parents=True, exist_ok=True)
        shade_sheet()
        return
    OUT.mkdir(parents=True, exist_ok=True)
    closes = []
    for v in variants:
        geo, anims, tex = build_variant(v)
        sheet(v, geo, anims, tex).save(OUT / f"{v}.png")
        closes.append(close(geo, anims, tex, v))
        print("ok", OUT / f"{v}.png")
    R.sheet(closes, 1).save(OUT / "closes.png")
    FC.CORRUPTION = "A"


if __name__ == "__main__":
    main(sys.argv[1:] or ["A", "B", "C"])
