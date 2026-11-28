"""Lamaçal (`mud_pool`), passo 5 da FORJA_EFEITOS_V2 (seção 10.1): lama espessa brota do chão, se espalha, prende
quem pisa e seca.

Jogo (`skill()`): zona de raio 3 por 6 s no ponto mirado; quem está dentro fica muito lento (lentidão IV) e
Enlameado (pula 50% menos, `oldstories:muddy`), renovados a cada 5 ticks; o Enlameado dura 2 s depois de sair (as
pernas continuam sujas). Sem dano. Conjura-se pela mira (`/oldstories skill test oldstories:mud_pool`) e pela
reação `reaction/mud.json`: golpe de terra em alvo Molhado consome o Molhado e conjura o Lamaçal aos pés do alvo.

Visual (`fx()`), tudo das mesmas constantes:
- `mud_pool_zone`: decalque que segue o relevo e escorre nos degraus, cresce do centro em 0,5 s com borda irregular
  e mais clara (lama mais seca), brilho molhado que corre devagar, bolhas grandes, raras e lentas que estouram,
  respingos e pegadas em quem anda dentro; na saída a cor clareia, racha e some. Som: brotar (sucção grave), laço
  de borbulhar espesso e passos de sucção.
- `muddy_body` (status Enlameado, preso ao corpo): lama pingando das pernas e torrões caindo a cada passo; a tinta
  marrom nas pernas é do `status_fx()`.
- `wet_body` (status Molhado): gotas pingando do corpo todo e tinta azulada leve; substitui as partículas que o
  servidor mandava.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, column, disc, smooth, steps
from forge.sound import Sound

CONST = {
    "radius": 3.0,          # área de jogo = raio de projeto do decalque
    "cast": 10,             # conjuração pela mira (a reação sai sem conjuração)
    "active": 120,          # zona viva: 6 s
    "recover": 5,
    "every": 5,             # status renovado em quem está dentro
    "slow_amp": 3,          # lentidão IV
    "slow_ticks": 15,
    "muddy_amp": 1,         # Enlameado II: pulo -50%
    "muddy_ticks": 40,      # 2 s de pernas sujas depois de sair
    # visual da zona: brota (0..9), trecho que se repete enquanto a zona existe (10..49), seca e some (50..79)
    "grow": 10,
    "zone_sustain": (10, 50),
    "zone_length": 80,
}

GLOW = "oldstories:fx_glow"
DROP = "oldstories:mud_drop"
BUBBLE = "oldstories:mud_bubble"
WATER = "oldstories:water_drip"

MUD_DARK = (46, 32, 22)
MUD_MID = (91, 65, 44)
MUD_LIGHT = (138, 106, 74)
MUD_HI = (201, 179, 154)


# ================================================================================================== efeitos


def fx():
    c = CONST
    r = c["radius"]
    a, b = c["zone_sustain"]
    end = c["zone_length"] - 1
    T = lambda tick: round(tick / end, 4)          # tick da zona -> tempo da camada do decalque (0..end)

    z = Fx("mud_pool_zone", name="Lamaçal", radius=r, length=c["zone_length"], sustain=(a, b),
           steps={"stride": 0.75, "reach": 1.05})
    z.decal("lama", at=(0, end), essential=True,
            radius=smooth([[0, 0.05], [T(c["grow"]), 1], [T(b + 14), 1], [1, 0.82]]),
            edge={"noise": 0.24, "scale": 1.25, "soft": 0.32}, rim={"width": 0.55, "color": "#d8c6ae"},
            search=3, lift=0.015, subdiv=4, drip=True,
            passes=[
                {"texture": "oldstories:mud_pool", "tile": 2, "rim": "tint",
                 "color": [[0, "#8e7e70"], [T(b), "#8e7e70"], [T(b + 12), "#e6d8c4"], [1, "#f0e4d2"]],
                 "alpha": [[0, 1], [T(b + 16), 1], [1, 0]]},
                {"texture": "oldstories:mud_shine", "tile": 3, "scroll": [0.0035, 0.0012], "rim": "fade",
                 "color": "#fff4e2", "alpha": [[0, 0.3], [T(b), 0.3], [T(b + 6), 0]]},
                {"texture": "oldstories:mud_cracks", "tile": 3, "rim": "none",
                 "color": "#ffffff", "alpha": [[0, 0], [T(b + 5), 0], [T(b + 13), 0.9], [T(b + 18), 0.9], [1, 0]]},
            ],
            prints={"texture": "oldstories:mud_print", "size": 0.17, "life": 100, "color": "#ffffff",
                    "alpha": [[0, 0.85], [0.6, 0.6], [1, 0]]})
    #  brota: torrões jogados para cima no começo
    z.particle("torroes", at=(0, 5), rate=[[0, 6], [1, 0]], burst=10, sprite=DROP, frames="random",
               shape=disc(r * 0.35), offset=(0, 0.05, 0), life=(14, 22), dir="up", speed=(0.18, 0.34),
               spread=0.07, gravity=0.05, drag=0.98, collide=True,
               size=[[0, 0.11], [1, 0.08]], size_var=0.3, color="#ffffff", alpha=[[0, 1], [0.85, 1], [1, 0]])
    #  bolhas grandes, raras e lentas (incham e estouram: a folha faz o estouro)
    z.particle("bolhas", at=(4, b - 1), rate=0.13, sprite=BUBBLE, frames="life",
               shape=disc(r * 0.82), offset=(0, 0.04, 0), life=(30, 42),
               size=[[0, 0.2], [1, 0.24]], size_var=0.25, color="#ffffff", alpha=1, roll=False)
    #  respingo grosso no pé de quem anda dentro
    z.particle("respingo", at=(0, b + 5), rate=5, sprite=DROP, frames="random",
               shape=steps(0.12), offset=(0, 0.06, 0), life=(10, 16), dir="up", speed=(0.08, 0.16),
               spread=0.05, gravity=0.04, collide=True,
               size=[[0, 0.07], [1, 0.05]], size_var=0.3, color="#ffffff", alpha=[[0, 1], [0.8, 1], [1, 0]])
    #  secando: pó claro subindo das rachaduras
    z.particle("po", at=(b + 6, b + 18), rate=1.6, sprite=GLOW, frames="random",
               shape=disc(r * 0.9), offset=(0, 0.05, 0), life=(18, 26), dir="up", speed=(0.01, 0.025),
               turbulence={"strength": 0.004, "scale": 1.2, "speed": 0.05},
               size=[[0, 0.12], [1, 0.3]], color="#bca78c", alpha=smooth([[0, 0], [0.3, 0.35], [1, 0]]))
    z.sound("som_brota", at=0, sound="oldstories:fx.mud_emerge", volume=1.0, pitch=1.0, pitch_var=0.05,
            source="player")
    z.sound("som_laco", at=(a, b - 1), loop=True, sound="oldstories:fx.mud_loop", volume=0.75)
    z.sound("som_passo", at=(0, b + 5), trigger="steps", sound="oldstories:fx.mud_step", volume=0.7,
            pitch_var=0.08)
    z.sound("som_racha", at=b + 8, sound="minecraft:block.mud.break", volume=0.45, pitch=0.8, pitch_var=0.05,
            source="block")

    #  status Enlameado no corpo: lama pingando das pernas, torrões a cada passo
    m = Fx("muddy_body", name="Enlameado (corpo)", radius=1.0, length=30, sustain=(0, 20),
           steps={"stride": 0.8, "reach": 0.2})
    m.particle("pinga", at=(0, 19), rate=0.45, sprite=DROP, frames="random",
               shape=column(0.22, 0.4), offset=(0, 0.08, 0), life=(10, 16), gravity=0.035, collide=True,
               size=[[0, 0.045], [1, 0.035]], size_var=0.3, color="#ffffff", alpha=[[0, 1], [0.8, 1], [1, 0]])
    m.particle("torrao", at=(0, 19), rate=2, sprite=DROP, frames="random",
               shape=steps(0.1), offset=(0, 0.12, 0), life=(8, 12), dir="up", speed=(0.03, 0.06),
               spread=0.03, gravity=0.04, collide=True,
               size=[[0, 0.06], [1, 0.045]], size_var=0.3, color="#ffffff", alpha=[[0, 1], [1, 0]])
    m.particle("ultimas", at=(20, 29), rate=[[0, 0.4], [1, 0]], sprite=DROP, frames="random",
               shape=column(0.22, 0.3), offset=(0, 0.06, 0), life=(10, 14), gravity=0.035, collide=True,
               size=0.04, color="#ffffff", alpha=[[0, 1], [1, 0]])

    #  status Molhado no corpo: gotas pingando do corpo todo
    w = Fx("wet_body", name="Molhado (corpo)", radius=1.0, length=24, sustain=(0, 20))
    w.particle("gotas", at=(0, 19), rate=0.7, sprite=WATER, frames="random",
               shape=column(0.28, 1.4), offset=(0, 0.25, 0), life=(10, 16), gravity=0.045, collide=True,
               size=[[0, 0.035], [1, 0.03]], size_var=0.25, color="#ffffff", alpha=[[0, 0.9], [0.8, 0.9], [1, 0]])
    w.particle("ultimas", at=(20, 23), rate=0.5, sprite=WATER, frames="random",
               shape=column(0.28, 1.0), offset=(0, 0.25, 0), life=(10, 14), gravity=0.045, collide=True,
               size=0.03, color="#ffffff", alpha=[[0, 0.9], [1, 0]])
    return [z, m, w]


def status_fx():
    return {
        "muddy": {"tint": {"color": "#4a3424", "alpha": 0.82, "below": 0.27, "fade": 0.14},
                  "fx": "oldstories:muddy_body"},
        "wet": {"tint": {"color": "#7d9ccf", "alpha": 0.22, "below": 1.0, "fade": 0.05},
                "fx": "oldstories:wet_body"},
    }


def reactions():
    return {"mud": {"when": {"status": "oldstories:wet", "element": "earth"}, "consume": True,
                    "cast": "oldstories:mud_pool", "merge_distance": 1.5}}


def skill():
    c = CONST
    return {
        "name": "Lamaçal",
        "icon": "minecraft:mud",
        "cost": {"mana": 25},
        "cooldown_ticks": 160,
        "target": {"type": "ground", "range": 16, "radius": c["radius"]},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True},
            "active": {"ticks": c["active"], "zone": "oldstories:mud_pool_zone"},
            "recover": {"ticks": c["recover"]},
        },
        "events": [
            {"phase": "active", "every": c["every"], "type": "status", "shape": "zone",
             "status": {"id": "minecraft:slowness", "ticks": c["slow_ticks"], "amplifier": c["slow_amp"]}},
            {"phase": "active", "every": c["every"], "type": "status", "shape": "zone",
             "status": {"id": "oldstories:muddy", "ticks": c["muddy_ticks"], "amplifier": c["muddy_amp"]}},
        ],
    }


def sounds():
    return [
        Sound("mud_emerge", "mud", kind="emerge", variants=3, subtitle=("Lama brota", "Mud wells up")),
        Sound("mud_loop", "mud", kind="loop", variants=1, subtitle=("Lama borbulha", "Mud bubbles")),
        Sound("mud_step", "mud", kind="step", variants=4, subtitle=("Passo na lama", "Squelching step")),
    ]


PREVIEW = {
    "mud_pool_zone": {"seed": 5, "view": {"height": 0.6, "pitch": 34}, "area": CONST["radius"],
                      "walker": {"path": [[-2.4, -1.2], [2.2, 1.4]], "speed": 0.1, "from": 14, "width": 0.6}},
    "muddy_body": {"seed": 5, "view": {"height": 0.5}, "radius": 1.0},
    "wet_body": {"seed": 5, "view": {"height": 0.9}, "radius": 1.0},
}


# ================================================================================================== texturas


def _periodic_noise(size, cells, rng):
    """Ruído de valor que emenda nas bordas (lattice cells×cells com volta), suave."""
    lat = rng.random((cells, cells))
    t = (np.arange(size) + 0.5) * cells / size
    i0 = np.floor(t).astype(int)
    f = t - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % cells
    i0 %= cells
    a = lat[np.ix_(i0, i0)]
    b = lat[np.ix_(i0, i1)]
    c = lat[np.ix_(i1, i0)]
    d = lat[np.ix_(i1, i1)]
    fy, fx = f[:, None], f[None, :]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _ramp(v, stops):
    """v (0..1) -> RGB pelos pontos [(v, (r, g, b)), ...] (linear)."""
    out = np.zeros(v.shape + (3,), np.float32)
    xs = [s[0] for s in stops]
    for ch in range(3):
        out[..., ch] = np.interp(v, xs, [s[1][ch] for s in stops])
    return out


def _quant(v, levels):
    return np.round(v * (levels - 1)) / (levels - 1)


def _rgba(rgb, alpha):
    a = np.clip(alpha, 0, 1)
    arr = np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def mud_tile(size=32, seed=11):
    """Lama: 2 blocos por repetição (16 pixels por bloco). Tom médio: a cor do passe escurece no centro (molhada)
    e a borda mistura para a cor seca."""
    rng = np.random.default_rng(seed)
    n = 0.5 * _periodic_noise(size, 4, rng) + 0.32 * _periodic_noise(size, 8, rng) + 0.18 * _periodic_noise(size, 16, rng)
    n = (n - n.min()) / (n.max() - n.min())
    v = _quant(n, 6)
    rgb = _ramp(v, [(0, MUD_DARK), (0.45, MUD_MID), (0.8, MUD_LIGHT), (1, (158, 124, 90))])
    #  grãos: areia e palha, poucos pixels mais claros
    grit = rng.random((size, size)) < 0.035
    rgb[grit] = np.minimum(rgb[grit] * 1.35 + 10, 255)
    #  poças: onde o ruído grosso é baixo, mais escuro e liso
    pool = _periodic_noise(size, 4, np.random.default_rng(seed + 1)) < 0.3
    rgb[pool] = rgb[pool] * 0.8
    return _rgba(rgb, np.ones((size, size)))


def mud_shine(size=32, seed=12):
    """Brilho molhado: poucas manchas claras e alongadas, quase tudo transparente (rola devagar por cima)."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] + 0.5
    a = np.zeros((size, size))
    for _ in range(5):
        cx, cy = rng.random() * size, rng.random() * size
        ang = rng.random() * math.pi
        L, W = rng.uniform(2.6, 4.2), rng.uniform(1.4, 2.2)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                dx, dy = x - cx - ox, y - cy - oy
                u = dx * math.cos(ang) + dy * math.sin(ang)
                v = -dx * math.sin(ang) + dy * math.cos(ang)
                a = np.maximum(a, np.exp(-(u / L) ** 2 - (v / W) ** 2))
    a = _quant(np.clip(a * 1.1 - 0.15, 0, 1), 4) * 0.8
    rgb = np.dstack([np.full((size, size), c, np.float32) for c in (255, 246, 230)])
    return _rgba(rgb, a)


def mud_cracks(size=48, seed=13, cells=9):
    """Rachaduras da lama seca: bordas de Voronoi na volta (emendam), escuras e tortas (a posição é empurrada por
    ruído antes da conta, a rachadura não sai reta). 3 blocos por repetição."""
    rng = np.random.default_rng(seed)
    pts = rng.random((cells, 2)) * size
    y, x = np.mgrid[0:size, 0:size] + 0.5
    x = x + (_periodic_noise(size, 6, rng) - 0.5) * 5
    y = y + (_periodic_noise(size, 6, rng) - 0.5) * 5
    d = []
    for px, py in pts:
        dx = np.abs(x - px)
        dy = np.abs(y - py)
        dx = np.minimum(dx, size - dx)
        dy = np.minimum(dy, size - dy)
        d.append(np.hypot(dx, dy))
    d = np.sort(np.stack(d), axis=0)
    edge = (d[1] - d[0]) < 0.9
    a = np.where(edge, 0.85, 0.0)
    #  lascas: lado claro da rachadura (a placa seca levanta), fraco
    lip = ((d[1] - d[0]) >= 0.9) & ((d[1] - d[0]) < 1.7)
    rgb = np.zeros((size, size, 3), np.float32)
    rgb[edge] = (34, 23, 15)
    rgb[lip] = (200, 182, 156)
    a = np.where(lip, 0.14, a)
    return _rgba(rgb, a)


def mud_print(w=8, h=16):
    """Pegada: oval com a ponta (dedos) em cima (v = 0 vai para a frente do passo)."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    cx = w / 2
    #  sola: elipse alongada, um pouco mais larga em cima
    width = (w / 2 - 0.6) * (0.75 + 0.25 * (1 - y / h))
    inside = (np.abs(x - cx) / width) ** 2 + ((y - h * 0.47) / (h * 0.47)) ** 2 <= 1
    rim = (np.abs(x - cx) / (width + 0.8)) ** 2 + ((y - h * 0.47) / (h * 0.47 + 0.8)) ** 2 <= 1
    rgb = np.zeros((h, w, 3), np.float32)
    rgb[:] = (26, 17, 11)
    rgb[rim & ~inside] = (160, 130, 98)
    a = np.where(inside, 0.85, np.where(rim, 0.55, 0.0))
    return _rgba(rgb, a)


def muddy_icon():
    """Ícone do efeito Enlameado (36x36, desenhado em 18 e dobrado, como o de Molhado)."""
    s = 18
    y, x = np.mgrid[0:s, 0:s] + 0.5
    blob = ((x - 9) / 6.2) ** 2 + ((y - 10.5) / 4.6) ** 2 <= 1
    drip1 = (np.abs(x - 6.5) < 1.1) & (y > 10) & (y < 16)
    drip2 = (np.abs(x - 11.5) < 1.0) & (y > 11) & (y < 15)
    shape = blob | drip1 | drip2
    rgb = np.zeros((s, s, 3), np.float32)
    shade = np.clip((y - 6) / 10, 0, 1)
    rgb[...] = _ramp(shade, [(0, MUD_LIGHT), (0.5, MUD_MID), (1, MUD_DARK)])
    hi = ((x - 7) / 2.2) ** 2 + ((y - 8.2) / 1.1) ** 2 <= 1
    rgb[hi] = MUD_HI
    #  contorno escuro
    pad = np.pad(shape, 1)
    near = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    outline = near & ~shape
    rgb[outline] = (28, 19, 12)
    a = np.where(shape | outline, 1.0, 0.0)
    return _rgba(rgb, a).resize((36, 36), Image.NEAREST)


def _sphere_shade(x, y, cx, cy, r):
    """Domo: luz de cima à esquerda, borda escura."""
    nx, ny = (x - cx) / r, (y - cy) / r
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    return np.clip(0.55 * nz - 0.35 * nx - 0.45 * ny + 0.2, 0, 1)


def bubble_frames(s=16):
    """Bolha de lama: 6 quadros inchando devagar, 2 de estouro (anel de gotas e restos)."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    frames = []
    for rr in (2.2, 3.2, 4.2, 5.1, 5.9, 6.4):
        cx, cy = s / 2, s - 2 - rr * 0.55       # domo: metade enterrada (assenta no chão do sprite)
        inside = ((x - cx) / rr) ** 2 + ((y - cy) / (rr * 0.8)) ** 2 <= 1
        inside &= y <= s - 2
        light = _sphere_shade(x, y, cx, cy - rr * 0.2, rr)
        rgb = _ramp(_quant(light, 5), [(0, MUD_DARK), (0.5, MUD_MID), (0.85, MUD_LIGHT), (1, MUD_HI)])
        spec = ((x - (cx - rr * 0.38)) / max(0.8, rr * 0.22)) ** 2 + ((y - (cy - rr * 0.45)) / 0.7) ** 2 <= 1
        rgb[spec & inside] = (230, 216, 196)
        frames.append(_rgba(rgb, np.where(inside, 1.0, 0.0)))
    for k, (ring, size, alpha) in enumerate(((5.0, 1.3, 1.0), (6.6, 0.9, 0.7))):
        a = np.zeros((s, s))
        rgb = np.zeros((s, s, 3), np.float32)
        rgb[:] = MUD_MID
        for i in range(9):
            ang = i / 9 * math.tau + k * 0.3
            px, py = s / 2 + math.cos(ang) * ring, s / 2 + 1.5 + math.sin(ang) * ring * 0.6
            dot = (x - px) ** 2 + (y - py) ** 2 <= size ** 2
            a[dot] = alpha
            rgb[dot & (y < py)] = MUD_LIGHT
        frames.append(_rgba(rgb, a))
    return frames


def drop_frames(s=8, seed=21):
    """Torrões e gotas de lama (quadro sorteado): bolotas escuras com um pixel de brilho."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    for _ in range(4):
        rx, ry = rng.uniform(2.2, 3.4), rng.uniform(2.0, 3.0)
        cx, cy = s / 2 + rng.uniform(-0.4, 0.4), s / 2 + rng.uniform(-0.4, 0.4)
        wob = 1 + 0.18 * np.sin(np.arctan2(y - cy, x - cx) * 3 + rng.random() * 6)
        inside = ((x - cx) / (rx * wob)) ** 2 + ((y - cy) / (ry * wob)) ** 2 <= 1
        light = _sphere_shade(x, y, cx, cy, max(rx, ry))
        rgb = _ramp(_quant(light, 4), [(0, MUD_DARK), (0.6, MUD_MID), (1, MUD_LIGHT)])
        hx, hy = int(cx - rx * 0.4), int(cy - ry * 0.45)
        if inside[hy, hx]:
            rgb[hy, hx] = MUD_HI
        out.append(_rgba(rgb, np.where(inside, 1.0, 0.0)))
    return out


def water_frames(s=8):
    """Gota d'água caindo: azul-clara translúcida, ponta em cima."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    for stretch in (1.0, 1.25):
        cy = s * 0.6
        r = 2.1
        body = ((x - s / 2) / r) ** 2 + ((y - cy) / (r * stretch)) ** 2 <= 1
        tip = (np.abs(x - s / 2) < (y - (cy - r * stretch * 2.1)) * 0.55) & (y < cy)
        shape = body | tip
        rgb = np.zeros((s, s, 3), np.float32)
        rgb[:] = (120, 170, 235)
        rgb[(x < s / 2) & (y < cy)] = (205, 228, 255)
        out.append(_rgba(rgb, np.where(shape, 0.85, 0.0)))
    return out


def textures():
    return {"mud_bubble": bubble_frames(), "mud_drop": drop_frames(), "water_drip": water_frames()}


def world_textures():
    return {"fx/mud_pool": mud_tile(), "fx/mud_shine": mud_shine(), "fx/mud_cracks": mud_cracks(),
            "fx/mud_print": mud_print(), "mob_effect/muddy": muddy_icon()}
