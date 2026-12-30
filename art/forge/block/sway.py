"""Peça pendurada que balança com o vento (`shape` com META["sway"]): os achados do rio, a nepente.

A peça INTEIRA gira em volta do ponto de onde pende; não há parte separada para desenhar. No jogo é o
SwayShapeBlock + SwayPieceRenderer (block/Sway.java tem a mesma conta daqui): o modelo do blockstate é desenhado
girado, em dois eixos, e o vento é um só para o mundo (as rajadas atravessam a copa em ondas; chuva aumenta).

    META["sway"] = dict(amplitude=5.0,      # graus, na rajada. Leve (sapato, etiqueta) 6 a 8; pesado (sino) 2 a 3
                        period=70,          # ticks de um vaivém. Curto e leve 45; comprido e pesado 90
                        pivot=16.0,         # altura do ponto de onde pende, px do bloco (16 = o teto do bloco)
                        sound=dict(id="minecraft:block.wood.hit", volume=0.15, pitch=1.4, chance=0.04))   # opcional

Limites: kind="shape", só face ceiling, sem `motion`, `states`, `anvil`, `bench`, `seat`. Combina com `looks`.
A peça gira presa em cima: nada dela pode passar de y = 16 (entraria no bloco de cima ao inclinar).
"""
from __future__ import annotations

import math

from PIL import Image

from forge import elements_render as ER
from forge import render as R

from . import scene as S

LEAF = Image.new("RGBA", (16, 16), (96, 116, 72, 255))


def check_meta(name, meta):
    sw = meta["sway"]
    if meta["kind"] != "shape" or list(meta.get("faces", [])) != ["ceiling"]:
        raise SystemExit(f"{name}: sway só em shape de face ceiling")
    bad = [k for k in ("motion", "states", "anvil", "bench", "seat") if meta.get(k)]
    if bad:
        raise SystemExit(f"{name}: sway não combina com {bad}")
    if not 0 < sw["amplitude"] <= 15 or sw["period"] < 20:
        raise SystemExit(f"{name}: sway com amplitude de 0 a 15 graus e period de 20 ticks ou mais")
    return sw


def definition(name, meta):
    sw = check_meta(name, meta)
    out = dict(amplitude=float(sw["amplitude"]), period=float(sw["period"]), pivot=float(sw.get("pivot", 16.0)))
    if sw.get("sound"):
        s = sw["sound"]
        out["sound"] = dict(id=s["id"], volume=float(s["volume"]), pitch=float(s["pitch"]),
                            chance=float(s.get("chance", 0.04)))
    return out


def gust(t, x=0, z=0):
    wave = 0.5 + 0.5 * math.sin(t * 0.021 - x * 0.11 - z * 0.07)
    return 0.25 + 0.75 * wave * wave


def angles(sw, t, phase=0.0, x=0, z=0):
    """Os ângulos (em volta de X, em volta de Z) em graus no tick t: a mesma conta de Sway.angles."""
    force = sw["amplitude"] * gust(t, x, z)
    w = 2 * math.pi / sw["period"]
    return (force * (0.25 + 0.65 * math.sin(t * w + phase)),
            force * (0.35 + 0.65 * math.sin(t * w * 0.79 + phase * 1.7)))


def matrix(sw, ax, az):
    """Matriz (px do bloco) da peça girada, para Scene.model(..., M=)."""
    py = float(sw.get("pivot", 16.0))
    return (R.tr(8, py, 8) @ R.rx(math.radians(ax)) @ R.rz(math.radians(az)) @ R.tr(-8, -py, -8))


def card_rows(built, meta):
    """A peça parada e nos dois extremos da rajada: vê-se se algo entra no teto ou se solta da corda."""
    sw = meta["sway"]
    a = sw["amplitude"]
    key = built["keys"][0][0]
    info = built["models"][key]
    row = []
    for lbl, ax, az in (("parada", 0, 0), ("rajada", a * 0.9, a), ("rajada, volta", -a * 0.4, -a * 0.3)):
        sc = S.Scene()
        for x in (-1, 0, 1):
            sc.cube((x, 1, 0), LEAF)
        sc.model(info["model"], info["tex"], (0, 0, 0), M=matrix(sw, ax, az))
        row.append(ER.label(sc.render_scale(130, yaw=20, pitch=-8, size=(230, 250), center=(8, 8, 8)), lbl))
    return [ER.hstack(row)]
