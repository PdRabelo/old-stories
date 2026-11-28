"""Família das drusas (ficha art/forge/fichas/item_veil_druse.md): a lapidação pintada, a ponta em bisel, as
pedras que agarram o cacho e as regras de coleta comuns. Cada tamanho (blocks/veil_druse*.py) só compõe os seus
arranjos; outro mineral usa a mesma base com outras rampas.

Coordenadas como no node.py: px do bloco, origem no centro do chão, frente em -Z. Peça grande (`big`) pode ir de
-24 a 24 em x e z e até 32 em y.

    prism: cristal de seção quadrada + ponta em BISEL, um cubo a 45 graus meio enterrado no topo:

              /\\          de lado a cumeeira é reta: por isso quem inclina para a frente usa o eixo z
             /  \\         (o bisel fica de frente para quem olha) e só os de trás usam o eixo x.
            |    |
            |    |         tilt +: eixo z puxa a ponta para -X; eixo x puxa para +Z (trás).
            |____|
"""
from __future__ import annotations

import math

import numpy as np

from forge.color import shade, srgb_to_oklab
from forge.elements import _h, surface

VEU = [(5, 16, 40), (7, 46, 80), (12, 90, 112), (34, 150, 150), (104, 220, 196), (238, 255, 248)]
ROCHA = [(22, 21, 30), (38, 36, 50), (58, 54, 72), (84, 79, 100), (118, 112, 134)]

# ângulo da caixa do bisel para cada inclinação: sempre a 45 graus do corpo e num ângulo que o formato aceita
TIP_ANGLE = {0.0: 45.0, 22.5: -22.5, -22.5: 22.5, 45.0: 0.0, -45.0: 0.0}

PULSE = dict(frames=12, frametime=6, interpolate=True)     # a respiração do mestre: 3,6 s por ciclo


def _ramp(ramp, t):
    """Cor da rampa (RGB do escuro ao claro) em t 0..1, interpolada em OKLab."""
    keys = srgb_to_oklab(np.array(ramp, float))
    x = np.clip(t, 0.0, 1.0) * (len(keys) - 1)
    return np.stack([np.interp(x, np.arange(len(keys)), keys[:, k]) for k in range(3)], axis=-1)


def _facet(ramp, master, tip=False):
    """A lapidação pintada, por cima do material crystal, em cada face.
    Do pé à ponta: azul-petróleo fundo até quase branco. Nas faces grandes: linhas de crescimento em V e planos
    de clivagem (quebram a chapa lisa). No mestre: o FANTASMA (um cristal menor visto por dentro, como no quartzo
    fantasma: a memória guardada no Véu), que respira com model.phase, e o único reflexo diagonal forte."""
    def post(c, f, lab):
        h, w = f.shape
        Y, X = np.mgrid[0:h, 0:w]
        u = np.clip(f.u, 0, 1)
        face = float(np.mean(f.I)) - 0.62                                       # a face é a lapidação
        if tip:                                                                 # ponta clara, sem estourar
            t = 0.70 + face * 0.34 + 0.10 * (1.0 - (X + Y) / max(1, w + h - 2))
        else:                                                                   # pé petróleo -> verde-água
            t = 0.16 + 0.52 * u ** 1.10 + 0.16 * np.clip((u - 0.80) / 0.20, 0, 1) + face * 0.40
        out = _ramp(ramp, t)
        phase = float(getattr(c["model"], "phase", 0.0))
        beat = math.sin(2 * math.pi * phase)
        inner = (X > 1) & (X < w - 2)
        cx = (w - 1) / 2.0
        if not tip and w >= 8 and h >= 12:
            step = 9 if h > 24 else 7
            row = Y + np.abs(X - cx * 1.2) * 0.55                               # crescimento: V largo e torto
            band = inner & (np.mod(row, step) < 1.0) & (np.mod(row // step, 3) != 1)
            out[band] = shade(out[band], 0.055)
            under = inner & (np.mod(row - 1, step) < 1.0) & (np.mod(row // step, 3) != 1)
            out[under] = shade(out[under], -0.045)
        if w >= 6 and h >= 8 and not tip:                                       # planos de clivagem
            for k, off in enumerate((0.30, 0.72)):
                line = (np.abs((Y - h * off) - (X - w / 2) * (0.9 if k else -0.6)) < 0.7) & inner
                out[line] = shade(out[line], -0.06)
        if master and not tip and w >= 6 and h >= 10:
            half = max(1.5, w * 0.24)                                           # o fantasma: ponta em cima
            top = h * 0.34
            dx = np.abs(X - cx + 0.5)
            edge_y = top + dx * 1.15
            body = (dx <= half) & (Y >= edge_y) & (Y < h - 2)
            fade = np.clip(1.0 - (Y - top) / max(1.0, h - top), 0, 1)
            out[body] = shade(out[body], (0.075 + 0.060 * beat) + (fade[body] * 0.15))
            rim = body & ((Y < edge_y + 1.5) | (dx > half - 1.0))
            out[rim] = shade(out[rim], (0.13 + 0.07 * beat) * (0.35 + 0.65 * fade[rim]))
            out = shade(out, 0.022 * beat)                                      # o cristal inteiro acompanha
            d = X + Y
            for a0, thick, sh in ((w, 2, 0.17), (w + 5, 1, 0.10)):              # o reflexo forte é só dele
                streak = (d >= a0) & (d < a0 + thick) & (X > 0) & (X < w - 1) & (Y < h * 0.42)
                out[streak] = shade(out[streak], sh)
        if w >= 5 and h >= 8:                                                   # poucas faíscas presas dentro
            spark = inner & (Y > 1) & (Y < h - 2) & (f.hash(23) > 0.987)
            out[spark] = shade(out[spark], 0.20)
        rim = (Y == 0) | (X == 0)
        low = (Y == h - 1) | (X == w - 1)
        out[low] = shade(out[low], -0.11)
        out[rim] = shade(out[rim], 0.09 if tip else 0.12)
        return out
    return post


def _rock_edges(c, f, lab):
    out = lab.copy()
    h, w = f.shape
    Y, X = np.mgrid[0:h, 0:w]
    low = (Y == h - 1) | (X == w - 1)
    out[low] = shade(out[low], -0.06)
    out[Y == 0] = shade(out[Y == 0], 0.08)
    return out


def _half(v, least=0.5):
    return max(least, round(v * 2) / 2)


def prism(m, name, base, h, w, tilt=0.0, ax="z", master=False, light=9, ramp=VEU):
    """Um cristal: corpo (luz parcial `light`) + bisel aceso. tilt em graus: 0, 22.5 ou 45 (eixo "x": só 22.5)."""
    bx, by, bz = base
    tilt = float(tilt)

    def gem(top, point=False):
        return surface("crystal", ramp, span=(by, by + h + w / 2), core=0.12, edges=False,
                       post=_facet(ramp, top, point))

    rot = (tilt, 0, 0) if ax == "x" else (0, 0, tilt)
    m.box("root", name, (bx - w / 2, by, bz - w / 2), (bx + w / 2, by + h, bz + w / 2), gem(master),
          pivot=base if tilt else None, rot=rot, tags=(f"light:{light}",))
    a = math.radians(tilt)
    tx, ty, tz = bx, by + h * math.cos(a), bz
    if ax == "z":
        tx = bx - h * math.sin(a)
    else:
        tz = bz + h * math.sin(a)
    s = math.floor(w / math.sqrt(2) * 2) / 2
    d = (w - 0.5) / 2
    ang = TIP_ANGLE[tilt]
    if ax == "x":
        lo, hi, r = (tx - d, ty - s / 2, tz - s / 2), (tx + d, ty + s / 2, tz + s / 2), (ang, 0, 0)
    else:
        lo, hi, r = (tx - s / 2, ty - s / 2, tz - d), (tx + s / 2, ty + s / 2, tz + d), (0, 0, ang)
    c = m.box("root", name + "_tip", lo, hi, gem(False, True), pivot=(tx, ty, tz), rot=r)
    c.tags.add("glow")


def stone(m, name, x, z, w, d, h, y=0.0, tilt=None, ramp=ROCHA):
    """Uma pedra. tilt=(eixo, ângulo) ou None."""
    rot, piv = (0, 0, 0), None
    if tilt:
        ax, ang = tilt
        rot = {"x": (ang, 0, 0), "y": (0, ang, 0), "z": (0, 0, ang)}[ax]
        piv = (x, y, z)
    m.box("root", name, (x - w / 2, y, z - d / 2), (x + w / 2, y + h, z + d / 2),
          surface("stone", ramp, clusters=0.28, post=_rock_edges), pivot=piv, rot=rot)


def collar(m, radius, n, size, seed, crest=1.6, side=0.3, center=(0.0, 0.0)):
    """Pedras agarrando o pé: alturas, tamanhos e giros diferentes. As cristas ficam nas laterais (`side`, o
    ângulo em radianos de uma delas; a outra é a oposta) e a frente fica aberta, com seixos soltos."""
    for i in range(n):
        a = 2 * math.pi * (i + 0.5 * _h(i, 1, seed=seed)) / n
        r = radius * (0.75 + 0.35 * _h(i, 2, seed=seed))
        w = size * (0.75 + 0.7 * _h(i, 3, seed=seed))
        d = size * (0.7 + 0.6 * _h(i, 4, seed=seed))
        h = size * (0.35 + 0.65 * _h(i, 5, seed=seed))
        lift = abs(math.cos(a - side))
        h *= 0.55 + crest * lift ** 2
        far = 1.35 if lift < 0.45 and _h(i, 7, seed=seed) > 0.62 else 1.0
        x = center[0] + round(r * far * math.cos(a) * 2) / 2
        z = center[1] + round(r * far * math.sin(a) * 2) / 2
        if far > 1.0:                                                   # falha na frente: só um seixo solto
            v = _half(size * 0.4, 1.0)
            stone(m, f"s{seed}p{i}", x, z, v, v, 1.0, y=0.013 * i, tilt=("y", -22.5))
            continue
        tilt = (None, ("y", -22.5), ("y", 22.5), ("y", -45.0))[int(_h(i, 6, seed=seed) * 4)]
        stone(m, f"s{seed}_{i}", x, z, _half(w, 1.0), _half(d, 1.0), _half(h, 1.0), y=0.011 * i, tilt=tilt)
        if i % 3 == 0:                                                  # degrau em cima de algumas
            stone(m, f"s{seed}_{i}b", x * 0.9 + center[0] * 0.1, z * 0.9 + center[1] * 0.1, _half(w * 0.55, 1.0),
                  _half(d * 0.55, 1.0), _half(h * 0.55, 1.0), y=_half(h, 1.0) + 0.011 * i - 0.25, tilt=tilt)


def crag(m, name, x, z, w, d, steps):
    """Paredão de pedra em degraus (só nas peças grandes)."""
    y = 0.0
    for i, h in enumerate(steps):
        k = 1.0 - 0.2 * i
        turn = (-22.5, 22.5, -45.0, None)[i % 4]
        stone(m, f"{name}{i}", x + 0.6 * i, z - 0.4 * i, _half(w * k, 1.0), _half(d * k, 1.0), h, y=y,
              tilt=("y", turn) if turn else None)
        y += h - 0.25


def meta(name, name_en, desc, *, light, weights, count, channel, xp, delay, faces, big=False, texture=128,
         min_level=10, chance=0.35, fragments=1):
    """META de um tamanho. Ferramenta, hospedeiros, veio, som e efeito são os mesmos em todos.
    min_level, chance (no nível mínimo) e fragments (o que cai se a extração falhar): OFICIOS_FERRARIA 13.2."""
    loot = [dict(item="oldstories:veil_crystal_ore", count=count)]
    return dict(
        name=name, name_en=name_en, kind="node", sound="crystal", light=light, stages=1,
        arrangements=len(weights), weights=list(weights), collision=True, sparkle="minecraft:glow",
        animate=dict(PULSE), big=big, texture=texture,
        harvest=dict(tool="#oldstories:harvest_tools/pickaxe", tier=1, channel_ticks=channel, xp=xp,
                     profession="oldstories:mining", profession_xp=8 * xp,
                     gathering=dict(min_level=min_level, purity=False,
                                    extraction=dict(chance_at_min=chance, per_level=0.04, per_dex=0.01, max=0.95,
                                                    fail_xp_factor=0.5, fail_sound="minecraft:block.glass.break")),
                     sound="minecraft:block.amethyst_cluster.break", fx="oldstories:veil_druse_harvest",
                     respawn=dict(radius=10, delay=delay, faces=list(faces),
                                  hosts=["#minecraft:base_stone_overworld", "oldstories:veil_vein_rock",
                                         "oldstories:stained_rock"],
                                  vein="oldstories:veil_vein_rock", vein_radius=6, seen_range=20)),
        loot=loot, fail_loot=[dict(item="oldstories:veil_druse_fragment", count=fragments)], desc=desc)
