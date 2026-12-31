"""Varal do Vau: toalhas e roupas de quem o rio trouxe, na mesma corda de salgueiro.

A corda faz barriga conforme o vão (forge/block/sag.py) e o pano balança com o vento, como os achados da árvore. O pano é
dobrado em sanfona: tiras verticais giradas a +-22,5 graus, cada uma um recorte do mesmo molde, para a dobra ter sombra de
verdade. Desenho 0 é só corda: o varal tem folga.
"""
import math

import numpy as np

from forge.block.blocks._rope import turns, twist
from forge.core import Paint, hash01


META = dict(name="Varal do Vau", name_en="Ford Clothesline", kind="shape", faces=["ceiling"], k=2,
            looks=["corda", "toalha", "túnica", "roupa de criança", "toalha listrada"],
            sway=dict(amplitude=9.0, period=55, pivot=13.25),
            sag=dict(per_block=0.9, max=7.0, load=0.75),
            sound="wool", collision=False, outline="bounds", texture=256, quantize="lab", max_colors=64,
            desc="Toalhas e roupas secando na corda de salgueiro, à espera de quem as reconheça.")

# panos lavados, do escuro ao claro
LINEN = [(128, 118, 98), (164, 154, 128), (196, 186, 158), (218, 209, 182), (236, 229, 205)]
BLUE = [(48, 60, 78), (68, 84, 104), (92, 110, 128), (120, 138, 152), (152, 168, 176)]
RED = [(84, 40, 36), (116, 58, 46), (148, 80, 60), (176, 108, 80), (200, 140, 104)]
OCHRE = [(104, 76, 36), (140, 104, 48), (176, 136, 66), (202, 166, 92), (224, 196, 128)]
SAGE = [(58, 76, 62), (82, 104, 82), (110, 134, 104), (142, 164, 128), (176, 194, 156)]
PEG = [(70, 50, 30), (112, 82, 48), (156, 118, 70), (192, 154, 98), (218, 186, 130)]

ROPE_Y = 12.5                       # o fundo da corda reta; o centro (13,25) é o pivô do balanço
TOP = ROPE_Y + 1.5                  # de onde o pano pende
COS = math.cos(math.radians(22.5))
_noise = np.vectorize(lambda a, b, seed: hash01(int(a), int(b), 1, seed=seed), otypes=[float], excluded={2})


def noise(u, v, seed):
    return _noise(np.floor(u * 2), np.floor(v * 2), seed)


def cloth_paint(ramp, shape, deco, cx, u0, tone, seed, length):
    """shape(s, v) -> onde há pano; s de -1 a 1 na largura do molde, v = px abaixo da corda."""
    R = np.array(ramp, float)

    def fn(c):
        local = np.asarray(c["wx"], float) - cx
        v = TOP - np.asarray(c["wy"], float)
        U = local + u0[0]
        s = U / u0[1] * 2 - 1
        keep = shape(s, v)
        lv = np.full(U.shape, 2 + tone)
        lv = lv + np.where(local * (1 if tone >= 0 else -1) > 0.9, 1, 0)          # a crista da dobra
        lv = lv - np.where(np.abs(local) > 1.4, 1, 0) * (tone < 0)                # o fundo do sulco
        r = noise(U, v, seed)
        lv = lv + np.where(r > 0.975, 1, 0) - np.where(r < 0.025, 1, 0)           # a trama
        lv = lv - np.where(v < 1.0, 1, 0)                                         # sombra sob a corda
        lv = lv - np.where(v > length - 3.0 - 1.5 * noise(U * 0.5, v * 0, seed + 3), 1, 0)   # ainda molhado embaixo
        below = ~shape(s, v + 0.75)
        lv = lv + np.where(below, 1, 0)                                           # bainha clara
        lv = lv - np.where(~shape(s, v + 1.25) & ~below, 1, 0)                    # a costura dela
        rgb = R[np.clip(lv, 0, 4).astype(int)]
        for mask, dramp, off in (deco(s, v) if deco else ()):
            rgb = np.where(mask[..., None], np.array(dramp, float)[np.clip(lv + off, 0, 4).astype(int)], rgb)
        return Paint(rgb=rgb, alpha=keep.astype(float))

    fn._face = True
    return fn


def folded(m, name, x, width, length, ramp, shape, deco=None, z=0.0, seed=1, strip=3.5):
    """O molde (width x length) pendurado em sanfona, centrado em x."""
    n = max(1, round(width / (strip * COS)))
    w = round(width / COS / n * 2) / 2
    step = w * COS
    for i in range(n):
        cx = x - step * n / 2 + step * (i + 0.5)
        ang = 22.5 if i % 2 == 0 else -22.5
        p = cloth_paint(ramp, shape, deco, cx, (w * (i + 0.5), n * w), 0 if i % 2 == 0 else -1, seed, length)
        m.card("root", f"{name}{i}", (cx - w / 2, TOP - length, z), (cx + w / 2, TOP, z), p,
               pivot=(cx, TOP, z), rot=(0, ang, 0))


def fold_over(m, x0, x1, ramp, seed=3):
    """A volta da toalha por cima da corda."""
    R = np.array(ramp, float)

    def fn(c):
        x, y = np.asarray(c["wx"], float), np.asarray(c["wy"], float)
        up = c["n"][1] > 0.9
        lv = np.full(x.shape, 3 if up else 2)
        lv = lv - np.where((np.floor(x * 0.75 + 20) % 3) == 0, 1, 0) + np.where(noise(x, y, seed) > 0.97, 1, 0)
        if not up:
            lv = lv - np.where(y < ROPE_Y + 0.5, 1, 0)
        return Paint(rgb=R[np.clip(lv, 0, 4)])

    fn._face = True
    m.box("root", "over", (x0, ROPE_Y - 0.5, -1.5), (x1, ROPE_Y + 2.0, 1.5), fn)


def peg(m, x, name):
    """Prendedor de galho rachado."""
    R = np.array(PEG, float)

    def fn(c):
        px, y = np.asarray(c["wx"], float), np.asarray(c["wy"], float)
        lv = np.where(y > ROPE_Y + 2.0, 4, 2)
        lv = np.where((y < ROPE_Y) & (np.abs(px - x) < 0.3), 0, lv)               # a racha
        lv = np.where((y >= ROPE_Y + 0.5) & (y < ROPE_Y + 1.5), 1, lv)            # a amarra
        return Paint(rgb=R[lv])

    fn._face = True
    m.box("root", name, (x - 0.75, ROPE_Y - 1.5, -1.75), (x + 0.75, ROPE_Y + 3.0, 1.75), fn)


def fringed(length, wave=0.6, phase=0.0):
    """Barra de toalha: levemente torta, com franja de fios nos últimos 1,5 px."""
    def shape(s, v):
        edge = length - wave * (0.5 + 0.5 * np.sin(s * 4.0 + phase))
        return (v <= edge - 1.5) | ((v <= edge) & (np.floor(s * 9 + 40) % 2 == 0))
    return shape


def bands(ramp, at, thick=1.0, off=0):
    return lambda s, v: [(np.abs(v - a) < thick / 2, ramp, off) for a in at]


def patch(ramp, s0, s1, v0, v1):
    def f(s, v):
        inside = (s > s0) & (s < s1) & (v > v0) & (v < v1)
        edge = (s < s0 + 0.16) | (s > s1 - 0.16) | (v < v0 + 0.6) | (v > v1 - 0.6)
        stitch = inside & edge & (np.floor(v * 2 + s * 12) % 2 == 0)
        return [(inside, ramp, 0), (stitch, LINEN, 2)]
    return f


def both(*fs):
    return lambda s, v: [t for f in fs for t in f(s, v)]


def towel(m, ramp, width, front, back, deco, seed, pegs):
    folded(m, "front", 0.0, width, front, ramp, fringed(front, phase=seed), deco, z=-1.5, seed=seed)
    folded(m, "back", 0.5, width - 1, back, ramp, fringed(back, phase=seed + 2), deco, z=1.5, seed=seed + 1)
    fold_over(m, -width / 2, width / 2, ramp, seed)
    for i, x in enumerate(pegs):
        peg(m, x, f"peg{i}")


def garment(m, ramp, width, length, deco=None, seed=1, sleeve=0.0):
    """Pendurada pelos ombros: decote, cintura, barra que abre e as mangas caídas."""
    def shape(s, v):
        half = np.where(v < length * 0.25, 0.80,
                        np.where(v < length * 0.6, 0.66, 0.66 + 0.34 * (v - length * 0.6) / (length * 0.4)))
        neck = (np.abs(s) < 0.30) & (v < 2.5 - 4 * np.abs(s))
        return (np.abs(s) <= half) & ~neck & (v <= length - 0.7 * (0.5 + 0.5 * np.sin(s * 9)))

    folded(m, "body", 0.0, width, length, ramp, shape, deco, seed=seed)
    R = np.array(ramp, float)

    def arm(c):
        v = TOP - np.asarray(c["wy"], float)
        lv = np.where(v < 2, 1, 2)
        lv = np.where(v > sleeve - 2.0, 3, lv)                                    # o punho
        lv = np.where(v > sleeve - 0.5, 1, lv)
        return Paint(rgb=R[lv.astype(int)])

    arm._face = True
    for side in (-1, 1):
        cx = side * (width * 0.40 + 0.5)
        m.box("root", f"sleeve{side}", (cx - 1.25, TOP - sleeve, -0.75), (cx + 1.25, TOP - 0.5, 0.75), arm,
              pivot=(cx, TOP - 0.5, 0), rot=(0, 0, side * 22.5))
    peg(m, -width * 0.27, "pegl")
    peg(m, width * 0.27, "pegr")


def cloth(m, look):
    if look == 1:                                                                 # toalha de linho, listra azul
        towel(m, LINEN, 10, 17, 9, bands(BLUE, (11.5, 13.5), 1.0), 2, (-3.0, 3.0))
    elif look == 2:                                                               # túnica remendada
        garment(m, BLUE, 12, 19, patch(OCHRE, 0.10, 0.55, 10.0, 14.0), seed=11, sleeve=10.5)
    elif look == 3:                                                               # vestido de criança
        garment(m, RED, 8, 12, bands(LINEN, (9.5,)), seed=4, sleeve=6.0)
    elif look == 4:                                                               # toalha grossa, de viagem
        towel(m, OCHRE, 9, 13, 11, both(bands(RED, (6.0, 9.5), 1.0), bands(SAGE, (7.75,), 1.0)), 7, (2.5,))


def line(m, x0, x1):
    m.box("root", "rope", (x0, ROPE_Y, -0.75), (x1, ROPE_Y + 1.5, 0.75), twist("x"))


def model(m, face, look):
    line(m, -8.0, 8.0)
    cloth(m, look)


def part(m, name):
    if name == "rope":
        line(m, -8.0, 0.0)
    elif name == "tie":                          # duas voltas na ponta, encostadas no poste
        for i, (x0, x1, w) in enumerate(((-8.0, -6.5, 3.5), (-6.5, -5.5, 3.0))):
            y = ROPE_Y + 0.75
            m.box("root", f"turn{i}", (x0, y - w / 2, -w / 2), (x1, y + w / 2, w / 2), turns("x", x1 - x0, x0, i))
    else:
        cloth(m, int(name.removeprefix("cloth_v")))
