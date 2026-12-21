"""Texturas e paleta da família arcana **antiga** (verde-água, a migração V2 de 2026-11-27), tiradas do
`arcane_bolt.py` quando o Projétil foi repintado na C4 (branco e lilás, docs/CLASSES_MAGO.md). A Explosão e a Barreira
ainda usam isto até a vez delas na C4; depois, este módulo some.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

GLOW = "oldstories:fx_glow"
CORE = "oldstories:arcane_core"
RUNE = "oldstories:arcane_rune"
SPARK = "oldstories:arcane_spark"
DUST = "oldstories:dust_puff"
TRAIL = "oldstories:arcane_bolt_trail"
GLYPH = "oldstories:arcane_glyph"

LIGHT = "#9be3d6"
BODY = "#4fb0b3"
DEEP = "#2a6f7f"
HOT = "#eafffb"


def _img(v, rgb=(255, 255, 255)):
    """Máscara 0..1 -> RGBA branco (ou `rgb`) com alfa = máscara."""
    a = (np.clip(v, 0, 1) * 255).round().astype(np.uint8)
    arr = np.dstack([np.full(v.shape + (1,), c, np.uint8)[..., 0] for c in rgb] + [a])
    return Image.fromarray(arr, "RGBA")


def core_frames(n=2, s=16):
    """Núcleo: disco de borda dura com miolo quase branco e uma coroa fina de pontas (a 2ª quadro, girada)."""
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    d = np.hypot(x - s / 2, y - s / 2) / (s / 2)
    ang = np.arctan2(y - s / 2, x - s / 2)
    for k in range(n):
        spikes = 1 + 0.18 * np.cos(4 * (ang + k * math.pi / 4))
        disc = np.clip((0.72 * spikes - d) / 0.1, 0, 1)
        core = np.clip(1 - d / 0.4, 0, 1) ** 0.7
        halo = np.clip(1 - d, 0, 1) ** 2 * 0.5
        a = np.clip(np.maximum(disc * 0.8, halo) + core * 0.4, 0, 1)
        out.append(_img(a))
    return out


def rune_frames(n=4, s=16, seed=41):
    """Runas pequenas e angulosas: três a cinco traços retos num quadrado, sempre com um traço maior."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        big = Image.new("L", (s * 8, s * 8), 0)
        d = ImageDraw.Draw(big)
        pts = [(rng.integers(2, 6) * s, rng.integers(1, 7) * s) for _ in range(2)]
        pts = [(rng.integers(2, 14), rng.integers(1, 15)) for _ in range(5)]
        cur = pts[0]
        d.line([(cur[0] * 8, cur[1] * 8)], fill=255)
        for p in pts[1:rng.integers(3, 6)]:
            if rng.random() < 0.5:
                p = (p[0], cur[1])                      # só traços retos: horizontais, verticais, diagonais
            elif rng.random() < 0.5:
                p = (cur[0], p[1])
            d.line([(cur[0] * 8, cur[1] * 8), (p[0] * 8, p[1] * 8)], fill=255, width=9)
            cur = p
        d.line([(s * 4, s * 1), (s * 4, s * 7)], fill=180, width=7)   # espinha vertical, mais fraca
        img = big.resize((s, s), Image.LANCZOS)
        v = np.asarray(img, np.float32) / 255.0
        out.append(_img(np.clip(v * 1.3, 0, 1)))
    return out


def spark_frames(n=3, s=8):
    """Estrela de quatro pontas (a segunda e a terceira, mais finas e inclinadas)."""
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    dx, dy = (x - s / 2) / (s / 2), (y - s / 2) / (s / 2)
    for k in range(n):
        th = k * math.pi / 8
        u = dx * math.cos(th) + dy * math.sin(th)
        v = -dx * math.sin(th) + dy * math.cos(th)
        arm = np.maximum(np.clip(1 - np.abs(v) / (0.16 - 0.03 * k), 0, 1) * np.clip(1 - np.abs(u), 0, 1),
                         np.clip(1 - np.abs(u) / (0.16 - 0.03 * k), 0, 1) * np.clip(1 - np.abs(v), 0, 1))
        out.append(_img(np.clip(arm * 1.2 + np.clip(1 - np.hypot(dx, dy) / 0.3, 0, 1) * 0.6, 0, 1)))
    return out


def trail_texture(w=16, h=32):
    """Fio de luz (aditivo: preto onde é transparente): u atravessa, v corre ao longo. Um fio fino de miolo claro que
    zigueza de lado a lado (ciclo inteiro em `h`, emenda ao rolar), mais um brilho largo e fraco em volta."""
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    tri = np.abs(((V * 3) % 1) * 2 - 1)                       # triângulo 0..1, três zigues por volta
    cx = 0.5 + (tri - 0.5) * 0.45
    line = np.clip(1 - np.abs(U - cx) / 0.09, 0, 1)
    glow = np.clip(1 - np.abs(U - 0.5) / 0.5, 0, 1) ** 2 * 0.35
    pulse = 0.65 + 0.35 * np.sin(2 * math.pi * V)
    a = np.clip((line * 1.1 + glow) * pulse, 0, 1)
    rgb = np.dstack([a * 235, a * 255, a * 250])
    return Image.fromarray(np.dstack([rgb, np.full_like(a, 255)]).round().astype(np.uint8), "RGBA")


def glyph_texture(n=128):
    """Círculo arcano pequeno (aditivo: branco no preto): aro duplo com cortes, triângulo e quadrado girados e um
    ponto central."""
    s = n * 2
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    c = s / 2
    R = s / 2

    def circ(fr, w):
        r = R * fr
        d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=w)

    circ(0.94, 9)
    circ(0.8, 6)
    for k in range(3):                                          # cortes no aro de fora (apaga trechos)
        a = k * math.tau / 3 + 0.4
        d.arc((c - R * 0.94, c - R * 0.94, c + R * 0.94, c + R * 0.94), math.degrees(a) - 8, math.degrees(a) + 8,
              fill=0, width=9)
    for sides, rot, r in ((3, -math.pi / 2, 0.8), (4, math.pi / 4, 0.8)):
        pts = [(c + math.cos(rot + k * math.tau / sides) * R * r, c + math.sin(rot + k * math.tau / sides) * R * r)
               for k in range(sides)]
        d.line(pts + pts[:1], fill=255, width=7)
    d.ellipse((c - R * 0.07, c - R * 0.07, c + R * 0.07, c + R * 0.07), fill=255)
    img = img.resize((n, n), Image.LANCZOS)
    v = np.asarray(img, np.float32) / 255.0
    y, x = np.mgrid[0:n, 0:n] + 0.5
    dist = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    v = np.where(dist > 0.99, 0, np.maximum(v, 0.15 * np.clip(1 - np.abs(dist - 0.9) / 0.06, 0, 1)))
    rgb = np.dstack([v * 235, v * 255, v * 250])
    return Image.fromarray(np.dstack([rgb, np.full_like(v, 255)]).round().astype(np.uint8), "RGBA")


def _additive_cool(v):
    """Máscara 0..1 -> RGBA aditivo (preto onde é transparente), tom frio como o `arcane_glyph`."""
    v = np.clip(v, 0, 1)
    rgb = np.dstack([v * 235, v * 255, v * 250])
    return Image.fromarray(np.dstack([rgb, np.full_like(v, 255)]).round().astype(np.uint8), "RGBA")


def _polar(n):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    dx, dy = (x - n / 2) / (n / 2), (y - n / 2) / (n / 2)
    return np.hypot(dx, dy), np.arctan2(dy, dx)


def wash_texture(n=8):
    """(Da Explosão antiga; a Barreira usa até a vez dela.) Branco liso aditivo: o decalque do anel só revela o disco com ele e pinta a borda."""
    return _additive_cool(np.ones((n, n), np.float32))


def circle_texture(n=256):
    """(Da Explosão antiga; a Barreira usa até a vez dela.) Círculo de telegrafia (aditivo): o aro fino de borda em 0,97 (a área exata do jogo), um aro interno com
    marcas, a estrela de oito pontas inscrita e quatro pontos cardeais."""
    s = n * 2
    img = Image.new("L", (s, s), 0)
    dr = ImageDraw.Draw(img)
    c = s / 2
    R = s / 2

    def circ(fr, w):
        r = R * fr
        dr.ellipse((c - r, c - r, c + r, c + r), outline=255, width=w)

    circ(0.97, 9)
    circ(0.9, 4)
    for k in range(48):                                    # marcas entre os dois aros
        t = k * math.tau / 48
        w = 5 if k % 4 else 8
        dr.line([(c + math.cos(t) * R * 0.9, c + math.sin(t) * R * 0.9),
                 (c + math.cos(t) * R * (0.97 if k % 4 else 0.945), c + math.sin(t) * R * (0.97 if k % 4 else 0.945))],
                fill=255, width=w)
    for rot in (0, math.pi / 4):                           # estrela de oito pontas = dois quadrados
        pts = [(c + math.cos(rot + k * math.pi / 2) * R * 0.72, c + math.sin(rot + k * math.pi / 2) * R * 0.72)
               for k in range(4)]
        dr.line(pts + pts[:1], fill=255, width=5)
    circ(0.46, 4)
    for k in range(4):
        t = k * math.pi / 2
        x, y = c + math.cos(t) * R * 0.55, c + math.sin(t) * R * 0.55
        dr.ellipse((x - 9, y - 9, x + 9, y + 9), fill=255)
    img = img.resize((n, n), Image.LANCZOS)
    v = np.asarray(img, np.float32) / 255.0
    d, _ = _polar(n)
    v = np.where(d > 0.995, 0, v)
    return _additive_cool(v)



def textures():
    return {"arcane_core": core_frames(), "arcane_rune": rune_frames(), "arcane_spark": spark_frames()}


def world_textures():
    return {"fx/arcane_bolt_trail": trail_texture(), "fx/arcane_glyph": glyph_texture()}
