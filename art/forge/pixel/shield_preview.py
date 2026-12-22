"""Prévia de escudo (hold="shield"): o que o cartão comum não mostra. O jogador de referência com o escudo na mão
ESQUERDA, parado e erguido, de frente, de lado e por trás; a 1ª pessoa da mão esquerda nas duas poses; a frente, o
verso e o perfil de perto.

    python -m forge.pixel.shield_preview <id>      (de dentro de art/; grava out/pixel/<id>_escudo.png)"""
import math
import sys

import numpy as np

from .. import elements as E
from .. import elements_render as ER
from .. import render as R
from .held3d import OUT
from .__main__ import load


def _arm(left, raised):
    """Ângulos do braço (HumanoidModel): segurando item, ou poseBlockingArm com a cabeça reta."""
    s = 1 if left else -1
    x, y = (-54.0, 30.0 * s) if raised else (ER.ARM_ITEM_X, 0.0)
    return R.ry(math.radians(y)) @ R.rx(math.radians(x))


def third(model, tex, yaw, raised, pitch=10, size=(250, 300)):
    t = ER.tex_array(tex)
    parts = ER.player_tris()
    W = ER.W_PLAYER
    A = W @ R.tr(5, 2, 0) @ _arm(True, raised)
    parts[3] = (ER._box_tris((-1, -2, -2), (3, 10, 2), A, "arm"), ER.SKIN, "entity")
    M = A @ R.rx(math.radians(-90)) @ R.ry(math.radians(180)) @ R.tr(-1, 2, -10) @ \
        ER.display_matrix(model["display"]["thirdperson_lefthand"], True) @ R.tr(-8, -8, -8)
    items = parts + [(ER.triangles(model, (t.shape[1], t.shape[0]), M), t, "entity")]
    cam = ER.fit(np.array([[-15, 0, -12], [15, 34, 12]], float), yaw, pitch, size)
    return ER.draw(items, cam)


def first(model, tex, size=(480, 270)):
    t = ER.tex_array(tex)
    M = ER.first_person_matrix(model["display"]["firstperson_lefthand"], True)
    im = ER.draw([(ER.triangles(model, (t.shape[1], t.shape[0]), M), t, "entity")], ER.Persp(70.0, size),
                 bg=(150, 176, 205))
    cx, cy = size[0] // 2, size[1] // 2
    for d in range(-5, 6):
        im.putpixel((cx + d, cy), (255, 255, 255))
        im.putpixel((cx, cy + d), (255, 255, 255))
    return im


def sheet(name):
    mod = load(name)
    models = []
    for i in (0, 1):
        s = mod.model3d(variant=i)
        model, tex, _, rep = E.held_model(s["model"], s["hold"], s["grip"], "oldstories:item/3d/x", s.get("display"))
        models.append((model, tex, rep))
    model, tex, rep = models[0]
    t = ER.tex_array(tex)
    tris = ER.triangles(model, (t.shape[1], t.shape[0]))
    pts = np.concatenate([P for P, *_ in tris])
    close = [ER.label(ER.draw([(tris, t, "entity")], ER.fit(pts, y, p, (270, 400))), txt) for y, p, txt in
             ((180, 0, "frente"), (215, 15, "frente 3/4"), (145, 15, "frente, outro lado"), (90, 0, "perfil"),
              (0, 0, "verso"), (35, 15, "verso 3/4"))]
    rows = [ER.hstack(close)]
    for (m, tx, _), pose in zip(models, ("parado", "erguido")):
        rows.append(ER.hstack([ER.label(third(m, tx, y, pose == "erguido"), f"{pose}, {txt}") for y, txt in
                               ((0, "de frente"), (-40, "3/4 do lado do escudo"), (-90, "de lado"), (180, "por trás"))]
                              + [ER.label(first(m, tx), f"{pose}, 1ª pessoa, mão esquerda (aprox.)")]))
    out = OUT / f"{name}_escudo.png"
    ER.vstack(rows).save(out)
    print(out, len(model["elements"]), "elementos", rep["errors"], rep["warnings"])


if __name__ == "__main__":
    for n in sys.argv[1:]:
        sheet(n)
