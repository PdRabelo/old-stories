"""Pano Pendurado (Vau): a mesma lona do Pano de Vela, solta. Porta de tenda, cortina de barco, toldo de feira.

A ideia: lona fina que cai de uma corda por ilhós, pesada e molhada na barra. O pano é uma sanfona de quatro tiras de
LARGURAS DIFERENTES (5,5 4,5 3,5 4,5 px) giradas a +-22,5 graus: dobra de verdade, que emenda de bloco em bloco porque as
larguras se compensam duas a duas. A costura (u = 4) é a do bloco cheio.

Desenhos (`look`): 0 inteiro (corda e barra num bloco só), 1 alto (corda; continua embaixo), 2 meio, 3 barra,
4 e 5 amarrado (dois blocos de alto, recolhido para um lado ou para o outro: a porta aberta da tenda),
6 toldo (esticado para a frente, com a sanefa caindo).
Empilha-se escolhendo o desenho: a peça precisa de `facing`, e a coluna (`pillar`) do jogo não gira.
"""
import math

import numpy as np

from forge.block.blocks import _sail as S
from forge.block.blocks import _vau as V
from forge.core import Paint, hash01

META = dict(name="Pano Pendurado", name_en="Hanging Canvas", kind="shape", faces=["ceiling"], k=2, sound="wool",
            looks=["inteiro", "alto", "meio", "barra", "amarrado", "amarrado à direita", "toldo"], collision=False,
            outline="bounds", texture=256, quantize="lab", max_colors=24,
            desc="Lona pendurada por ilhós, com a barra ainda molhada do rio.")

RAMP = np.array(S.SAIL, float)
STITCH = np.array(S.STITCH, float)
WIDTHS = (5.5, 4.5, 3.5, 4.5)
SIN, COS = math.sin(math.radians(22.5)), math.cos(math.radians(22.5))
_noise = np.vectorize(lambda a, b, s: hash01(int(a), int(b), 1, seed=s), otypes=[float], excluded={2})
TOP = 14.0                     # a beirada de cima da lona; a corda passa em y 15..16


def noise(u, v, seed):
    return _noise(np.floor(u * 2 + 40), np.floor(v * 2 + 80), seed)


def canvas(c, u, y, level):
    """A lona num ponto: u = px de pano ao longo do bloco (0..16), y = altura, level = posição na rampa (array)."""
    u = np.mod(u, 16.0)
    r = noise(u, y, 7)
    lv = level + np.where(r > 0.96, 0.5, 0) - np.where(r < 0.03, 0.5, 0)
    # a costura: a beirada de um pano por cima da do outro
    lv = np.where((u >= 4) & (u < 5), 5.4, lv)
    lv = np.where((u >= 5) & (u < 6), 2.4, lv)
    rgb = RAMP[np.clip(np.round(lv), 0, len(RAMP) - 1).astype(int)]
    ponto = (u >= 3.5) & (u < 6.0) & (np.mod(np.floor(y), 4) == 1)
    rgb = np.where(ponto[..., None], STITCH[1], rgb)
    return rgb


def strips():
    """-> [(cx, cz, ângulo, largura, u0)] da sanfona."""
    out, x, cz, u = [], -sum(WIDTHS) * COS / 2, 0.0, 0.0
    total = sum(WIDTHS)
    for i, w in enumerate(WIDTHS):
        s = 1 if i % 2 == 0 else -1
        if i:
            cz -= -s * SIN * (WIDTHS[i - 1] - w) / 2
        out.append((x + w * COS / 2, cz, 22.5 * s, w, u * 16 / total))
        x, u = x + w * COS, u + w
    return out


def sheet(m, y0, y1, paint_of, name="pano"):
    """As quatro tiras de y0 a y1. paint_of(i, u0, escala) -> pintura da tira."""
    scale = 16 / sum(WIDTHS)
    for i, (cx, cz, ang, w, u0) in enumerate(strips()):
        m.card("root", f"{name}{i}", (cx - w / 2, y0, cz), (cx + w / 2, y1, cz), paint_of(i, u0, scale),
               pivot=(cx, y1, cz), rot=(0, ang, 0))


def local_u(c, u0, scale):
    cube = c["cube"]
    return u0 + (np.asarray(c["X"], float) - cube.frm[0]) * scale, (np.asarray(c["X"], float) - cube.frm[0]) / (
        cube.to[0] - cube.frm[0])


def folds(i, s):
    """Posição na rampa da tira i em s (0..1 ao longo dela): uma na luz, uma na sombra, crista e sulco."""
    lit = i % 2 == 0
    lv = np.full(s.shape, 4.0 if lit else 3.0)
    lv = np.where(s < 0.16, lv + (1 if lit else -1), lv)
    lv = np.where(s > 0.84, lv - (1 if lit else -1), lv)
    return lv


def hang_paint(i, u0, scale, head, hem):
    """head: tem ilhós e bainha em cima. hem: tem a barra desfiada e molhada."""
    def fn(c):
        u, s = local_u(c, u0, scale)
        y = np.asarray(c["wy"], float)
        lv = folds(i, s)
        keep = np.ones(y.shape, bool)
        if head:                                     # o pano pesa em cada ilhó: um vinco claro desce dele
            d = np.abs(s - 0.5)
            lv = lv + np.where((d < 0.14) & (y < TOP - 1.5) & (y > TOP - 6.5 - i % 3), 0.8, 0)
            lv = lv - np.where((d > 0.34) & (y > TOP - 4), 0.8, 0)          # a barriga entre um ilhó e outro
        if hem:
            wet = 4.5 + 1.2 * np.sin(2 * np.pi * u / 16 + 1.0) + 0.6 * np.sin(6 * np.pi * u / 16)
            edge = 1.5 + 0.8 * np.sin(2 * np.pi * u / 16 - 0.6) + (0.5 if i == 2 else 0.0)
            edge = np.round(edge * 2) / 2
            lv = lv - np.where(y < wet + noise(u, u * 0, 35) - 0.5, 1.0, 0)
            lv = np.where((y >= edge + 1.0) & (y < edge + 1.5), lv - 1.0, lv)            # a costura da barra
            lv = np.where((y >= edge) & (y < edge + 0.5), lv + 0.8, lv)
            fio = noise(u, u * 0, 31)                                                    # cada fio, o seu comprimento
            keep = (y >= edge) | ((fio > 0.45) & (y >= edge - 0.5 - 1.5 * noise(u, u * 0, 32)))
        rgb = canvas(c, u, y, lv)
        if head:
            bainha = (y >= TOP - 2.0) & (y < TOP - 1.5)
            rgb = np.where(bainha[..., None], RAMP[2], rgb)
            rgb = np.where((y >= TOP - 0.5)[..., None], RAMP[5], rgb)
            anel = (np.abs(s - 0.5) * (c["cube"].to[0] - c["cube"].frm[0]) < 0.6) & (y >= TOP - 1.5) & (y < TOP - 0.5)
            rgb = np.where(anel[..., None], STITCH[0], rgb)
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True
    return fn


def rope(m, y=15.0, z=0.0, name="corda"):
    m.box("root", name, (-8.0, y, z - 0.5), (8.0, y + 1.0, z + 0.5), V.cord_paint("x", pitch=4.0))


def loops(m):
    """A volta de cordão de cada ilhó: um fio de meio pixel passado na corda."""
    for i, (cx, cz, *_r) in enumerate(strips()):
        x = round(cx * 2) / 2
        m.box("root", f"laco{i}", (x - 0.25, 13.5, cz - 0.75), (x + 0.25, 15.5, cz + 0.75),
              V.cord_paint("y", ramp=V.CORD[2:], pitch=2.0))


def hanging(m, head, hem):
    sheet(m, 0.0, TOP if head else 16.0, lambda i, u0, sc: hang_paint(i, u0, sc, head, hem))
    if head:
        rope(m)
        loops(m)


# ------------------------------------------------------------------------------------------- amarrado
TIE_Y, BOTTOM = -1.0, -14.0


def tied_edge(y):
    """A beirada solta do pano recolhido (o lado do batente é x = -8,3)."""
    above = np.clip((y - TIE_Y) / (TOP - TIE_Y), 0, 1)
    below = np.clip((TIE_Y - y) / (TIE_Y - BOTTOM), 0, 1)
    return np.where(y >= TIE_Y, -4.0 + 12.4 * above ** 0.62, -4.0 + 3.6 * below ** 0.75)


def tied_paint(i, u0, scale, side):
    def fn(c):
        u, s = local_u(c, u0, scale)
        x = np.asarray(c["wx"], float) * side
        y = np.asarray(c["wy"], float)
        xl, xr = -8.5, tied_edge(y)
        p = (x - xl) / np.maximum(xr - xl, 0.5)             # 0 no batente, 1 na beirada solta
        lv = folds(i, s)
        # as dobras correm todas para o nó
        for at, w in ((0.22, 0.07), (0.50, 0.08), (0.76, 0.07)):
            lv = lv - np.where(np.abs(p - at) < w, 1.3, 0) + np.where(np.abs(p - at - 2 * w) < w, 0.8, 0)
        lv = lv + np.where(p > 0.9, 1.0, 0)                  # a beirada dobrada pega a luz
        lv = lv - np.where(np.abs(y - TIE_Y) < 2.0, 1.0, 0)
        wet = BOTTOM + 4.0 + 1.5 * p
        lv = lv - np.where(y < wet, 1.5, 0)
        edge = np.round((BOTTOM + 1.0 + 1.6 * p + 0.5 * np.sin(u * 1.3)) * 2) / 2
        fio = noise(u, u * 0, 33)
        keep = (x <= xr) & ((y >= edge) | ((fio > 0.45) & (y >= edge - 0.5 - noise(u, u * 0, 34))))
        # a costura acompanha o recolher do pano
        rgb = RAMP[np.clip(np.round(lv), 0, 6).astype(int)]
        seam = np.abs(p - 0.36) < 0.5 / np.maximum(xr - xl, 1)
        rgb = np.where(seam[..., None], STITCH[np.where(np.mod(np.floor(y), 4) == 1, 0, 2)], rgb)
        bainha = (y >= TOP - 2.0) & (y < TOP - 1.5)
        rgb = np.where(bainha[..., None], RAMP[2], rgb)
        anel = (np.abs(s - 0.5) * (c["cube"].to[0] - c["cube"].frm[0]) < 0.6) & (y >= TOP - 1.5) & (y < TOP - 0.5)
        rgb = np.where(anel[..., None], STITCH[0], rgb)
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True
    return fn


def tied(m, side):
    sheet(m, BOTTOM - 1.0, TOP, lambda i, u0, sc: tied_paint(i, u0, sc, side))
    rope(m)
    loops(m)

    def box(name, x0, x1, y0, y1, z, paint):
        a, b = sorted((side * x0, side * x1))
        m.box("root", name, (a, y0, -z), (b, y1, z), paint)
    box("no", -8.0, -3.5, TIE_Y - 1.0, TIE_Y + 0.5, 1.5, V.cord_paint("x", pitch=2.0))
    box("no_volta", -6.0, -4.5, TIE_Y - 1.5, TIE_Y + 1.0, 2.0, V.cord_paint("y", pitch=2.0))
    box("ponta", -5.5, -4.5, TIE_Y - 5.5, TIE_Y - 1.5, 2.0, V.cord_paint("y", ramp=V.CORD[1:], pitch=2.0))
    box("torno", -8.5, -8.0, TIE_Y - 1.5, TIE_Y + 1.0, 1.0, V.cord_paint("y", ramp=V.WET_WOOD, pitch=4.0))


# ------------------------------------------------------------------------------------------- toldo
AW_LEN, AW_Y, AW_Z = 14.0, 15.0, 1.0


def awning(m):
    """Lona esticada para a frente, descendo a 22,5 graus, com a sanefa de bicos moles na ponta."""
    def top(c):
        u = np.asarray(c["X"], float) + 8.0
        d = AW_Z - np.asarray(c["Z"], float)                      # px desde a corda
        lv = 4.0 + np.where((np.mod(u + 1.0, 8) < 2.0) & (d > 2), 0.9, 0) - np.where((np.mod(u - 3.0, 8) < 1.5) & (d > 3), 0.9, 0)
        lv = lv - np.where(d < 1.5, 1.2, 0) + np.where(d > AW_LEN - 1.0, 0.9, 0)
        lv = lv - np.where((d > 5.0) & (d < 9.5) & (np.abs(np.mod(u - 12.5, 16) - 8) < 5.0), 0.8, 0)
        return Paint(rgb=canvas(c, u, d, lv))
    top._face = True
    m.card("root", "lona", (-8.0, AW_Y, AW_Z - AW_LEN), (8.0, AW_Y, AW_Z), top, pivot=(0, AW_Y, AW_Z), rot=(-22.5, 0, 0))
    fy = AW_Y - AW_LEN * SIN
    fz = AW_Z - AW_LEN * COS

    def flap(c):
        u = np.asarray(c["wx"], float) + 8.0
        d = fy - np.asarray(c["wy"], float)                       # px abaixo da dobra
        # duas barrigas moles por bloco, de larguras e fundos diferentes (bico lê como bandeirinha)
        w = np.mod(u, 16)
        deep = np.where(w < 9.5, 2.0 + 2.0 * np.abs(np.sin(np.pi * w / 9.5)) ** 0.6, 2.0 + 1.2 * np.abs(np.sin(np.pi * (w - 9.5) / 6.5)) ** 0.6)
        deep = np.round(deep * 2) / 2
        lv = np.full(u.shape, 3.0) - np.where(d > 1.5, 1.0, 0)
        lv = np.where(d > deep - 0.5, lv + 1.0, lv)
        lv = np.where(d < 0.5, 5.4, lv)
        rgb = canvas(c, u, d + 20, lv)
        rgb = np.where(((d >= 0.5) & (d < 1.0) & (np.mod(np.floor(u), 3) != 0))[..., None], STITCH[0], rgb)
        return Paint(rgb=rgb, alpha=(d <= deep).astype(float))
    flap._face = True
    y1 = math.ceil(fy * 2) / 2
    z = math.ceil(fz * 4) / 4
    m.card("root", "sanefa", (-8.0, y1 - 5.5, z), (8.0, y1, z), flap)
    rope(m, 15.0, 0.5, "corda")


def model(m, face, look):
    if look == 0:
        hanging(m, True, True)
    elif look == 1:
        hanging(m, True, False)
    elif look == 2:
        hanging(m, False, False)
    elif look == 3:
        hanging(m, False, True)
    elif look in (4, 5):
        tied(m, 1 if look == 4 else -1)
    else:
        awning(m)
