"""Varal com barriga (`shape` de face ceiling com META["sag"] e META["sway"]; caso: `river_laundry`).

A corda cede conforme o VÃO: quantos blocos iguais estão em fila no mesmo eixo. O jogo conta os vizinhos na hora de
desenhar (block/Sag.java + SwayPieceRenderer), então não há estado novo nem nada para o worldgen atualizar. O pano
balança com o vento; a corda fica parada.

    META["sag"] = dict(per_block=0.9,    # px de barriga por bloco de vão
                       max=7.0,          # teto da barriga, px
                       load=0.75)        # o quanto o meio do bloco com pano desce a mais, px

O arquivo da peça define:
    model(m, face, look)   corda reta + pano: é o que vai no item, no cartão e no olho da mesa (que não fazem barriga)
    part(m, nome)          "rope": meio bloco de corda, x de -8 a 0;  "tie": a amarração na ponta -X do vão;
                           "cloth_v<look>": só o pano (e os prendedores) do desenho, para cada look a partir do 1

Cada meio bloco de corda é cisalhado (y desce em linha com x) para as pontas casarem; o pano é cisalhado igual, então a
barra de cima segue a corda e os fios do tecido continuam na vertical.
"""
from __future__ import annotations

import numpy as np

from forge import render as R

from . import scene as S
from . import sway as SW


def check_meta(name, meta):
    sg = meta["sag"]
    if not meta.get("sway") or not meta.get("looks"):
        raise SystemExit(f"{name}: sag pede sway e looks")
    if not (0 < sg["per_block"] and 0 < sg["max"] <= 12 and 0 <= sg["load"] <= 3):
        raise SystemExit(f"{name}: sag com per_block > 0, max de 0 a 12 e load de 0 a 3 px")
    return sg


def part_names(meta):
    return ["rope", "tie"] + [f"cloth_v{i}" for i in range(1, len(meta["looks"]))]


def build(name, mod, models, export, new_model):
    """Acrescenta as partes a `models` (o install copia tudo o que está lá). -> (erros, avisos)."""
    meta = mod.META
    check_meta(name, meta)
    errors, warnings = [], []
    for pname in part_names(meta):
        mn = f"{name}_sag_{pname}"

        def draw(phase, mn=mn, pname=pname):
            m = new_model(mn, int(meta.get("k", 1)), int(meta.get("texture", 64)))
            m.phase = phase
            mod.part(m, pname)
            return m

        info = export(mn, draw, meta, "shape", "ceiling")
        # sozinha a parte não toca apoio nenhum: a corda é que junta o conjunto
        errors += [e for e in info["errors"] if "solto no ar" not in e and "nada chega ao meio" not in e]
        warnings += [w for w in info["warnings"] if "sai do bloco" not in w]
        models[f"sag_{pname}"] = info
    return errors, warnings


def definition(name, meta):
    """O campo "sag" de oldstories_blocks.json (lido por block/Sag.java)."""
    sg = meta["sag"]
    ref = lambda p: f"oldstories:block/piece/{name}_sag_{p}"
    return dict(per_block=float(sg["per_block"]), max=float(sg["max"]), load=float(sg["load"]), rope=ref("rope"),
                tie=ref("tie"), cloth=[ref(f"cloth_v{i}") for i in range(1, len(meta["looks"]))])


# ---------------------------------------------------------------------------- prévia (a mesma conta do Java)

def _drop(px, s):
    return px * 4.0 * s * (1.0 - s)


def _shear(x0, y0, slope):
    """Leva (x, y) para (x + x0, y - y0 - slope * x), em px."""
    M = np.eye(4)
    M[1, 0] = -slope
    return R.tr(x0, -y0, 0) @ M


def put(sc, built, meta, looks, pos, angles=None):
    """Um varal de len(looks) blocos a partir de `pos`, ao longo do +X. angles(i) -> (graus em X, graus em Z)."""
    sg, pivot = meta["sag"], float(meta["sway"].get("pivot", 16.0))
    n = len(looks)
    depth = min(sg["max"], sg["per_block"] * n)
    x0, y0, z0 = pos

    def add(part, x, M):
        info = built["models"][f"sag_{part}"]
        sc.model(info["model"], info["tex"], (x, y0, z0), M=M)

    for i, look in enumerate(looks):
        a, b = _drop(depth, i / n), _drop(depth, (i + 1) / n)
        load = sg["load"] if look else 0.0
        mid = (a + b) / 2 + load
        add("rope", x0 + i, _shear(0, a, (mid - a) / 8))
        add("rope", x0 + i, _shear(8, mid, (b - mid) / 8))
        if i == 0:
            add("tie", x0 + i, _shear(0, a, (mid - a) / 8))
        if i == n - 1:
            turn = R.tr(0, 0, 8) @ R.ry(np.pi) @ R.tr(0, 0, -8)
            add("tie", x0 + i, R.tr(16, -b, 0) @ _shear(0, 0, -(b - mid) / 8) @ turn)
        if look:
            ax, az = angles(i) if angles else (0.0, 0.0)
            swing = (R.tr(8, pivot, 8) @ R.rx(np.radians(ax)) @ R.rz(np.radians(az * 0.25))
                     @ R.tr(-8, -pivot, -8))
            add(f"cloth_v{look}", x0 + i, _shear(0, a + load, (b - a) / 16) @ swing)
    return sc


SPAN = (1, 0, 2, 0, 4, 0, 3)      # o varal da cena do Vau: peça, vão, peça


def card_rows(built, meta):
    """O varal de 7 entre dois postes, parado e numa rajada, e um curto de 3."""
    from PIL import Image

    from forge import elements_render as ER

    post = Image.new("RGBA", (16, 16), (112, 84, 52, 255))
    a = meta["sway"]["amplitude"]
    rows = []
    for label, looks, angles in (("7 blocos, parado", SPAN, None),
                                 ("7 blocos, rajada", SPAN, lambda i: SW.angles(meta["sway"], 40 + i * 9, i * 1.9)),
                                 ("3 blocos", (4, 0, 3), None),
                                 ("1 bloco", (2,), None)):
        sc = S.Scene()
        for x in (-1, len(looks)):
            for y in range(-2, 1):
                sc.cube((x, y, 0), post)
        put(sc, built, meta, looks, (0, 0, 0), angles)
        rows.append([ER.label(sc.render_scale(72, yaw=12, pitch=-6, size=(680, 200),
                                              center=(8 * len(looks), -2, 8)), f"{label} (amplitude {a})")])
    return [ER.hstack(r) for r in rows]
