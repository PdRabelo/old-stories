"""Furacão (`tornado`), passo 6 da FORJA_EFEITOS_V2 (seção 10.2): um funil de vento que anda devagar, levanta mobs
e arrasta destroços do chão por onde passa.

Jogo (`skill()`): zona de raio 3 que nasce no ponto mirado e anda errante, devagar, por 7 s. Puxa para o centro (mais
forte na borda, para arrastar quem está perto) e para cima (mais forte perto do eixo), com giro; dano baixo a cada
10 ticks (`oldstories:vortex`, que acerta mesmo dentro da janela de invulnerabilidade). Mobs pesados resistem pela
resistência a empurrão; jogadores não são afetados (regra de afetar). Conjuração de 0,75 s com telegrafia: poeira
girando em círculo no chão, com a área exata.

Visual (`fx()`), tudo das mesmas constantes:
- `tornado_zone`: funil de três malhas encaixadas (núcleo, véu de fora e olho de dentro) girando em velocidades
  diferentes, com faixas de vento subindo em espiral (UV correndo), torção, ondulação da parede e o eixo balançando
  (o topo mais que a base); saia de poeira no chão (disco); poeira da cor do chão na base e subindo pelo funil;
  destroços em órbita com a textura dos blocos por onde ele passa, e plantas arrancadas (grama, flores) nos campos;
  tremor de câmera leve para quem está perto (passo 7).
  Na saída o funil sobe, afina e some, e os destroços são cuspidos para fora.
- `tornado_telegraph`: a área exata no chão durante a conjuração.
Som: brotar (rajada que se forma), laço de vento girando (o uivo pulsa na rotação do funil), rajadas e batidas de
destroços ao longo da vida, e o vento morrendo na saída.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, column, disc, ring, smooth, spiral
from forge.sound import Sound

CONST = {
    "radius": 3.0,          # área de jogo (puxão e dano) = raio de projeto do visual
    "cast": 15,             # conjuração com telegrafia
    "active": 140,          # zona viva: 7 s
    "recover": 10,
    "hit_every": 10,        # dano e cadência por alvo
    "pull_every": 2,
    "height": 8.0,          # altura do funil (blocos)
    "area_height": 6.0,     # até onde o puxão e o dano alcançam acima do chão da zona
    # visual da zona: forma (0..19), trecho que se repete enquanto a zona existe (20..59), sobe e some (60..79)
    "form": 18,
    "zone_sustain": (20, 60),
    "zone_length": 80,
}

DUST = "oldstories:dust_puff"
STREAKS = "oldstories:wind_streaks"
WISPS = "oldstories:wind_wisps"
GLOW = "oldstories:fx_glow"


# ================================================================================================== efeitos


def fx():
    c = CONST
    r = c["radius"]
    a, b = c["zone_sustain"]
    end = c["zone_length"] - 1
    T = lambda tick: round(tick / end, 4)          # tick da zona -> tempo da camada que dura a zona inteira
    H = c["height"]
    grow = c["form"]

    z = Fx("tornado_zone", name="Furacão", radius=r, length=c["zone_length"], sustain=(a, b))
    #  as três malhas do funil: mesmo balanço (a fase é da instância), giros diferentes
    sway = {"amp": 0.75, "freq": 0.45, "speed": 0.06}
    radius = smooth([[0, 0.25], [T(grow), 1], [T(b), 1], [T(b + 12), 0.55], [1, 0.3]])
    height = smooth([[0, 1.2], [T(grow - 2), H], [T(b), H], [1, H * 1.25]])
    z.mesh("nucleo", at=(0, end), essential=True, form="funnel", segments=28, rings=12,
           radius=radius, height=height,
           profile=smooth([[0, 0.11], [0.25, 0.22], [0.6, 0.55], [1, 1.0]]),
           spin=0.32, twist=0.22, sway=sway, ripple={"amp": 0.07, "lobes": 3, "speed": 0.25},
           texture=STREAKS, repeat=(3, 2), scroll=(0, -0.045), blend="translucent",
           color="#d9d1c5", alpha=smooth([[0, 0], [T(10), 0.6], [T(b), 0.6], [1, 0]]), fade=(0.06, 0.3),
           ground_tint=0.35)
    z.mesh("veu", at=(0, end), form="funnel", segments=24, rings=10,
           radius=radius, height=height,
           profile=smooth([[0, 0.2], [0.3, 0.42], [1, 1.22]]),
           spin=0.2, twist=0.16, sway=sway, ripple={"amp": 0.12, "lobes": 4, "speed": -0.18},
           texture=WISPS, repeat=(2, 1), scroll=(0.01, -0.025), blend="translucent",
           color="#e6e0d6", alpha=smooth([[0, 0], [T(14), 0.32], [T(b), 0.32], [T(b + 14), 0]]),
           fade=(0.12, 0.35), ground_tint=0.25)
    z.mesh("olho", at=(0, end), form="funnel", segments=20, rings=10,
           radius=radius, height=height,
           profile=smooth([[0, 0.05], [0.4, 0.13], [1, 0.62]]),
           spin=0.55, twist=0.4, sway=sway,
           texture=STREAKS, repeat=(4, 3), scroll=(0, -0.08), blend="translucent",
           color="#f4f1ea", alpha=smooth([[0, 0], [T(12), 0.38], [T(b), 0.38], [T(b + 10), 0]]),
           fade=(0.1, 0.25), ground_tint=0.15)
    z.mesh("saia", at=(0, end), form="disc", segments=28, rings=4, inner=0.12,
           radius=smooth([[0, 0.2], [T(grow), 1.0], [T(b), 1.0], [T(b + 10), 0.6], [1, 0.4]]),
           offset=(0, 0.06, 0), spin=0.26,
           texture=WISPS, repeat=(3, 1), scroll=(0, 0.03), blend="translucent",
           color="#ffffff", alpha=smooth([[0, 0], [T(8), 0.5], [T(b), 0.5], [T(b + 12), 0]]), fade=(0.0, 0.55),
           ground_tint=0.9)
    #  poeira da cor do chão: anel na base (marca a área de jogo) e subindo pelo funil
    z.particle("poeira_base", at=(2, b - 1), rate=7, essential=True, sprite=DUST, frames="random",
               shape=ring(r * 0.92), offset=(0, 0.15, 0), life=(18, 26),
               vortex={"spin": 0.11, "pull": 0.035, "lift": 0.02}, drag=0.96,
               size=[[0, 0.28], [1, 0.7]], size_var=0.3, color="#ffffff", ground_tint=0.85,
               alpha=smooth([[0, 0], [0.25, 0.55], [1, 0]]))
    z.particle("poeira_sobe", at=(4, b - 1), rate=3, sprite=DUST, frames="random",
               shape=column(r * 0.28, 0.6), offset=(0, 0.2, 0), life=(28, 40),
               vortex={"spin": 0.26, "pull": 0.0, "lift": 0.11}, drag=0.97,
               turbulence={"strength": 0.01, "scale": 1.5, "speed": 0.08},
               size=[[0, 0.3], [1, 0.9]], size_var=0.3, color="#ffffff", ground_tint=0.7,
               alpha=smooth([[0, 0], [0.2, 0.4], [1, 0]]))
    #  nasce: rajada de poeira para fora
    z.particle("brota", at=0, burst=36, sprite=DUST, frames="random",
               shape=disc(r * 0.4), offset=(0, 0.15, 0), life=(16, 24), dir="out", speed=(0.12, 0.22),
               drag=0.9, size=[[0, 0.3], [1, 0.8]], color="#ffffff", ground_tint=0.85,
               alpha=smooth([[0, 0.6], [1, 0]]))
    #  some: o funil cospe a poeira e sobe
    z.particle("saida", at=b + 2, burst=40, sprite=DUST, frames="random",
               shape=spiral(r * 0.5, H * 0.7, turns=2), offset=(0, 0.3, 0), life=(18, 28), dir="out",
               speed=(0.1, 0.2), drag=0.93, gravity=-0.004,
               size=[[0, 0.35], [1, 0.9]], color="#ffffff", ground_tint=0.6, alpha=smooth([[0, 0.5], [1, 0]]))
    #  destroços com a textura do chão: entram pela borda, sobem em espiral, são cuspidos para fora
    z.block_debris("destrocos", at=(10, b + 3), rate=[[0, 0.8], [0.15, 1.4], [1, 1.4]],
                   pick={"radius": 1.0, "search": 3, "plants": 0.45},
                   life=(42, 70), size=(0.06, 0.13),
                   radius=smooth([[0, 1.0], [0.2, 0.5], [0.75, 0.78], [1, 1.5]]),
                   height=smooth([[0, 0.0], [0.25, 1.4], [0.75, 5.4], [1, 2.2]]),
                   spin=(0.16, 0.3), tumble=(0.15, 0.45),
                   alpha=[[0, 0], [0.05, 1], [0.85, 1], [1, 0]], fallback="minecraft:dirt")
    #  tremor leve perto (10.2): cresce com o funil, some na saída; só para quem está a poucos raios
    z.camera_shake("tremor", at=(0, end), intensity=smooth([[0, 0], [T(grow), 0.35], [T(b), 0.35], [T(b + 10), 0]]),
                   range=(r, r * 4), freq=5, roll=0.2)
    z.sound("som_forma", at=0, sound="oldstories:fx.tornado_form", volume=1.0, pitch_var=0.05)
    z.sound("som_laco", at=(6, b - 1), loop=True, sound="oldstories:fx.tornado_loop", volume=1.0)
    z.sound("som_rajada", at=(a, b - 1), every=30, sound="oldstories:fx.tornado_gust", volume=0.6,
            pitch_var=0.12, offset=(0, 3, 0))
    z.sound("som_destrocos", at=(14, b - 1), every=22, sound="oldstories:fx.tornado_debris", volume=0.55,
            pitch_var=0.15, offset=(0, 1.5, 0))
    z.sound("som_saida", at=b, sound="oldstories:fx.tornado_gust", volume=0.9, pitch=0.8, pitch_var=0.05,
            offset=(0, 3, 0))

    t = Fx("tornado_telegraph", name="Furacão: telegrafia", radius=r, length=c["cast"] + 6,
           sustain=(0, c["cast"]))
    t.particle("anel", at=(0, c["cast"] - 1), rate=9, essential=True, sprite=DUST, frames="random",
               shape=ring(r), offset=(0, 0.1, 0), life=(10, 14),
               vortex={"spin": 0.09, "pull": 0.0, "lift": 0.0},
               size=[[0, 0.15], [1, 0.3]], color="#ffffff", ground_tint=0.85,
               alpha=smooth([[0, 0], [0.3, 0.6], [1, 0]]))
    t.particle("dentro", at=(0, c["cast"] - 1), rate=2, sprite=DUST, frames="random",
               shape=disc(r * 0.85), offset=(0, 0.1, 0), life=(12, 18),
               vortex={"spin": 0.12, "pull": 0.05, "lift": 0.0},
               size=[[0, 0.12], [1, 0.25]], color="#ffffff", ground_tint=0.85,
               alpha=smooth([[0, 0], [0.3, 0.35], [1, 0]]))
    return [z, t]


def skill():
    c = CONST
    return {
        "name": "Furacão",
        "icon": "minecraft:wind_charge",
        "cast_style": "oldstories:raise",
        "cost": {"mana": 45},
        "cooldown_ticks": 240,
        "target": {"type": "ground", "range": 18, "radius": c["radius"]},
        "telegraph": {"fx": "oldstories:tornado_telegraph"},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True},
            "active": {"ticks": c["active"], "zone": "oldstories:tornado_zone"},
            "recover": {"ticks": c["recover"]},
        },
        "events": [
            {"phase": "active", "tick": 0, "type": "move_zone", "mode": "wander", "speed": 0.06, "turn": 0.08},
            {"phase": "active", "every": c["hit_every"], "type": "damage", "shape": "zone",
             "height": c["area_height"], "amount": {"base": 2, "per": {"int": 0.4}}, "element": "wind",
             "damage_type": "oldstories:vortex", "hit_interval": c["hit_every"]},
            {"phase": "active", "every": c["pull_every"], "type": "pull", "shape": "zone",
             "height": c["area_height"],
             #  a gravidade tira ~0,16 a cada 2 ticks: o lift só ergue onde passa disso. lift_height faz quem sobe
             #  flutuar a ~3,5 blocos (onde lift x lift_height empata com a gravidade) em vez de sair pelo topo e cair
             "strength": [[0, 0.02], [0.3, 0.07], [1, 0.12]],
             "lift": [[0, 0.32], [0.5, 0.26], [0.8, 0.14], [1, 0.04]],
             "lift_height": [[0, 1], [0.4, 0.8], [0.6, 0.55], [1, 0.2]],
             "swirl": [[0, 0.06], [1, 0.04]], "max_speed": 0.45},
        ],
    }


def sounds():
    return [
        Sound("tornado_form", "whoosh", kind="pass", variants=2, seconds=1.6, speed=0.7, pitch=0.6,
              subtitle=("Vento se forma", "Wind gathers")),
        Sound("tornado_loop", "wind", kind="tornado", variants=1, seconds=6.0, speed=1.25, size=1.4,
              rotation=1.1, subtitle=("Furacão uiva", "Tornado howls")),
        Sound("tornado_gust", "wind", kind="gust", variants=3, speed=1.1, size=1.2,
              subtitle=("Rajada de vento", "Gust of wind")),
        Sound("tornado_debris", "debris", kind="clatter", variants=4, seconds=1.4, rate=7.0,
              subtitle=("Destroços batem", "Debris clatters")),
    ]


PREVIEW = {
    "tornado_zone": {"seed": 9, "view": {"height": 2.6, "pitch": 14, "ppb": 22}, "area": CONST["radius"],
                     "ground": "#976d4d", "plants": "#6a9a3c"},
    "tornado_telegraph": {"seed": 9, "view": {"height": 0.8, "pitch": 30}, "area": CONST["radius"],
                          "ground": "#976d4d"},
}


# ================================================================================================== texturas


def _periodic(w, h, cu, cv, rng):
    """Ruído de valor que emenda nas bordas, com cu células em x e cv em y (alongado quando cu != cv)."""
    lat = rng.random((cv, cu))
    tx = (np.arange(w) + 0.5) * cu / w
    ty = (np.arange(h) + 0.5) * cv / h
    ix0 = np.floor(tx).astype(int)
    iy0 = np.floor(ty).astype(int)
    fx = tx - ix0
    fy = ty - iy0
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    ix1, iy1 = (ix0 + 1) % cu, (iy0 + 1) % cv
    ix0 %= cu
    iy0 %= cv
    a = lat[np.ix_(iy0, ix0)]
    b = lat[np.ix_(iy0, ix1)]
    c = lat[np.ix_(iy1, ix0)]
    d = lat[np.ix_(iy1, ix1)]
    fx, fy = fx[None, :], fy[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _quant(v, levels):
    return np.round(v * (levels - 1)) / (levels - 1)


def _rgba(rgb, alpha):
    arr = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _shear(img_arr, shift):
    """Desloca cada linha em x proporcional à altura (faixas inclinadas), com volta: continua emendando."""
    h = img_arr.shape[0]
    out = np.empty_like(img_arr)
    for y in range(h):
        out[y] = np.roll(img_arr[y], int(round(shift * y / h * img_arr.shape[1])), axis=0)
    return out


def wind_streaks(w=64, h=64, seed=31):
    """Faixas de vento (u = em volta do funil, v = altura): riscos longos em volta, finos na altura, inclinados
    (sobem em espiral), com fios claros por cima. Quase branco: a cor vem da camada. Emenda nos dois sentidos."""
    rng = np.random.default_rng(seed)
    band = 0.6 * _periodic(w, h, 2, 14, rng) + 0.4 * _periodic(w, h, 4, 26, rng)
    band = (band - band.min()) / (band.max() - band.min())
    streak = np.clip((band - 0.42) / 0.4, 0, 1) ** 1.4
    thin = np.clip((_periodic(w, h, 3, 40, rng) - 0.72) / 0.18, 0, 1)
    a = np.maximum(streak * 0.75, thin * 0.9)
    a = _shear(a, 1.0)
    a = _quant(a, 6)
    shade = 225 + 30 * _quant(_shear(_periodic(w, h, 2, 8, rng), 1.0), 4)
    rgb = np.dstack([shade, shade * 0.985, shade * 0.96])
    return _rgba(rgb, a)


def wind_wisps(w=64, h=64, seed=32):
    """Véu de poeira (véu do funil e saia no chão): manchas largas e macias, alongadas em volta, bem transparentes."""
    rng = np.random.default_rng(seed)
    n = 0.55 * _periodic(w, h, 3, 5, rng) + 0.3 * _periodic(w, h, 6, 10, rng) + 0.15 * _periodic(w, h, 12, 20, rng)
    n = (n - n.min()) / (n.max() - n.min())
    a = np.clip((n - 0.35) / 0.5, 0, 1) ** 1.2
    a = _quant(_shear(a, 0.5), 5) * 0.85
    rgb = np.dstack([np.full((h, w), c, np.float32) for c in (240, 234, 224)])
    return _rgba(rgb, a)


def dust_frames(s=16, seed=33):
    """Lufadas de poeira: bolotas macias e irregulares, brancas (a cor vem do chão), 4 quadros sorteados."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    for _ in range(4):
        a = np.zeros((s, s))
        for _blob in range(4):
            cx, cy = s / 2 + rng.uniform(-2.6, 2.6), s / 2 + rng.uniform(-2.2, 2.2)
            rr = rng.uniform(2.6, 4.4)
            a = np.maximum(a, np.clip(1 - np.hypot(x - cx, y - cy) / rr, 0, 1))
        a = _quant(np.clip(a * 1.3, 0, 1) ** 0.9, 4) * 0.9
        light = np.clip(1.0 - (y - s / 2) / s * 0.5 - (x - s / 2) / s * 0.2, 0.7, 1.0)
        rgb = np.dstack([light * 255, light * 250, light * 244])
        out.append(_rgba(rgb, a))
    return out


def textures():
    return {"dust_puff": dust_frames()}


def world_textures():
    return {"fx/wind_streaks": wind_streaks(), "fx/wind_wisps": wind_wisps()}
