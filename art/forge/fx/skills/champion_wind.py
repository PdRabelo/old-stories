"""O vento do Campeão (`champion_wind`): as meias-luas do Leque de Vento e o passo-relâmpago. Segunda volta do parecer (2026-12-26): a meia-lua
antiga eram cinco fitas chapadas (parecia vassoura) e o passo, uma faixa cinza.

- `champion_edge_charge_N` (no fio da espada): o ar junta na lâmina antes do leque; é o aviso, e sai de onde o golpe nasce.
- `champion_crescent_N_a/b/c` (presa à onda que anda): uma lâmina de ar comprimido **de verdade**: duas paredes cônicas que se encontram num
  gume (`cylinder` cujo perfil incha no meio), recortadas em lua pela textura. De frente vê-se o gume e a cunha; de lado, o corpo. Cada salva
  é inclinada como o corte que a soltou: a desce para um lado, b para o outro, c vem em pé, mais rápida.
- `champion_crescent_break`: o gume quebra na parede ou no fim do alcance.
- `champion_step_N` (preso a ele no passo): o corpo vira borrão. Panos da capa que ficam para trás, riscos de velocidade na altura do ombro,
  da mão e do joelho, e o chão varrido."""
from __future__ import annotations

import math

import numpy as np

from forge.fx.skills import _ink as INK
from forge.fx.skills import champion_hazards as CH
from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rift as RF
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "volleys": (17, 23, 29),     # os três cortes do leque (`projectiles[].tick`)
    "charge": 10,                # o ar começa a juntar
    "width": 1.2,                # largura do dano da onda
    "arc": 80.0,                 # meia abertura da lua, em graus
    "size": 0.98,                # raio da lua: 2 blocos de ponta a ponta
    "dash": 4,
}
PHASES = (1, 2, 3)
TILT = {"a": 38.0, "b": -38.0, "c": 90.0}
SPARK, WISP, DUST, CHIP = CS.SPARK, CS.WISP, CH.DUST, CH.CHIP
PLAIN, LINES = "oldstories:iai_white", RF.LINES
_steps = CI._steps
#  corpo, beirada, luz
TONE = {1: ("#aab4bc", "#ffffff", "#f2f8ff"), 2: ("#6a4a88", "#f3e4ff", "#ead2ff"), 3: ("#1a0d26", "#c77bff", "#d9a6ff")}


def fx():
    out = []
    for n in PHASES:
        out += [charge(n), step(n)] + [crescent(n, k) for k in TILT]
    return out + [crescent_break()]


def _plane(k):
    """O plano da lua inclinada: (eixo para o qual a altura da malha aponta, direção de ponta a ponta). O eixo tem z > 0 para a frente do
    movimento cair sempre no mesmo lugar da textura (u = 0,75)."""
    q = math.radians(TILT[k])
    y, z = math.cos(q), -math.sin(q)
    if z < 0:
        y, z = -y, -z
    return (0.0, round(y, 4), round(z, 4)), (0.0, round(-z, 4), round(y, 4))


def crescent(n, k):
    body, rim, light = TONE[n]
    big = 1.12 if k == "c" else 1.0
    R = CONST["size"] * big
    axis, tip = _plane(k)
    back = -0.68 * R                                                                 # o centro da curva fica atrás: a barriga vai na frente
    f = Fx(f"champion_crescent_{n}_{k}", name=f"Campeão: meia-lua de vento (fase {n})", radius=1.0, length=7, sustain=(2, 4), hold=20)
    L = 7
    born = [(0, 0.45), (2, 1.0), (4, 1.0), (L, 1.12)]
    show = [(0, 0.6), (1, 1), (4, 1), (L, 0)]
    arc = dict(at=(0, L), axis=axis, offset=(round(back, 3), 0, 0))
    h = 0.34
    f.mesh("lamina", form="cylinder", essential=True, segments=72, rings=8, radius=_steps(L, [(t, v * R) for t, v in born]), height=h, along=-h / 2,
           profile=[[0, 0.60], [0.25, 0.78], [0.5, 1.0], [0.75, 0.78], [1, 0.60]], texture="oldstories:wind_moon", blend="translucent", bright=True, color=body,
           rim={"color": rim, "strength": 0.95, "power": 1.5}, alpha=_steps(L, [(t, 0.96 * v) for t, v in show]), **arc)
    f.mesh("gume", form="cylinder", essential=True, segments=72, rings=2, radius=_steps(L, [(t, v * R * 1.025) for t, v in born]), height=0.07, along=-0.035,
           texture="oldstories:wind_moon_edge", blend="additive", color=light, alpha=_steps(L, show), **arc)
    #  o ar que ela empurra: um véu no mesmo plano, que morre para dentro
    f.mesh("veu", form="ring", essential=True, segments=72, rings=5, inner=0.30, radius=_steps(L, [(t, v * R * 1.0) for t, v in born]),
           texture="oldstories:wind_moon_veil", blend="additive", color=light, alpha=_steps(L, [(t, 0.55 * v) for t, v in show]), **arc)
    #  as pontas riscam o ar
    for i, s in enumerate((1, -1)):
        e = math.radians(CONST["arc"] - 6)
        off = (back + R * math.cos(e), s * R * math.sin(e) * tip[1], s * R * math.sin(e) * tip[2])
        f.ribbon(f"ponta{i + 1}", at=(0, L), essential=i == 0, age=3.5, max_length=2.2, min_step=0.1, offset=tuple(round(v, 3) for v in off),
                 width=smooth([[0, 0.03], [0.15, 0.06], [1, 0.0]]), color=[[0, light], [1, body]], alpha=smooth([[0, 0.7], [1, 0]]), texture=CS.STREAK,
                 uv_length=1.6, blend="additive")
    f.ribbon("miolo", at=(0, L), age=3.0, max_length=2.4, min_step=0.1, offset=(-0.35, 0, 0), width=smooth([[0, 0.1], [0.3, 0.3], [1, 0.05]]), color=light,
             alpha=smooth([[0, 0.28], [1, 0]]), texture=CS.STREAK, uv_length=1.2, scroll=0.3, blend="additive")
    low = -0.95 if k == "c" else -0.75
    f.particle("poeira", at=(0, 4), rate=2.2, along_path=True, inherit=0.22, sprite=DUST, frames="random", shape=disc(0.35), offset=(-0.2, -1.02, 0),
               life=(10, 18), dir="up", speed=(0.02, 0.07), drag=0.88, size=[[0, 0.22], [1, 0.6]], size_var=0.35, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.42], [1, 0]]))
    f.particle("fagulhas", at=(0, 4), rate=2.5 if k == "c" else 1.0, along_path=True, inherit=0.5, essential=k == "c", sprite=SPARK if k == "c" else CHIP,
               frames="random", blend="additive" if k == "c" else "translucent", shape=sphere(0.12), offset=(0.05, low, 0), life=(6, 11), dir="up",
               speed=(0.05, 0.16), spread=0.6, gravity=0.03, drag=0.93, size=[[0, 0.08], [1, 0.03]], size_var=0.4, color=light if k == "c" else "#ffffff",
               ground_tint=0.0 if k == "c" else 1.0, alpha=[[0, 1], [1, 0]])
    if n >= 2:
        INK.fume(f, "mancha", (0, 4), 1.4 if n == 2 else 2.4, sphere(0.35), dir="back", speed=(0.0, 0.04), offset=(-0.4, 0, 0), size=(0.18, 0.5), life=(7, 12),
                 alpha=0.6, along_path=True)
    return f


def crescent_break():
    """O gume quebra: estala em aro e o ar solto vai para a frente."""
    f = Fx("champion_crescent_break", name="Campeão: a meia-lua quebra", radius=1.0, length=18)
    f.mesh("aro", at=(0, 5), form="ring", essential=True, segments=40, rings=3, inner=0.78, axis=(1.0, 0.0, 0.0), radius=_steps(5, [(0, 0.35), (2, 1.05), (5, 1.4)]),
           ripple={"amp": 0.07, "lobes": 7, "speed": 0.4}, texture=INK.WAVE, repeat=(3, 1), blend="additive", color="#eef2f8", alpha=_steps(5, [(0, 0.9), (5, 0)]))
    f.particle("cacos", at=0, burst=16, essential=True, sprite=SPARK, frames="random", blend="additive", shape=sphere(0.35), life=(5, 10), dir="away", speed=(0.12, 0.34),
               spread=0.3, drag=0.85, gravity=0.012, collide=True, size=[[0, 0.12], [1, 0.02]], size_var=0.5, color=[[0, "#ffffff"], [1, "#b9c4d6"]], alpha=[[0, 1], [1, 0]])
    f.particle("sopro", at=0, burst=9, sprite=WISP, frames="random", shape=cone(75, 0.25), life=(8, 13), dir="away", speed=(0.07, 0.18), drag=0.85,
               size=[[0, 0.2], [1, 0.6]], size_var=0.35, color="#e6e9ee", alpha=smooth([[0, 0.45], [1, 0]]))
    f.particle("poeira", at=0, burst=8, sprite=DUST, frames="random", shape=ring(0.4), offset=(0, -0.95, 0), life=(12, 19), dir="out", speed=(0.05, 0.13), drag=0.87,
               size=[[0, 0.25], [1, 0.65]], size_var=0.35, color="#ffffff", ground_tint=0.85, alpha=smooth([[0, 0.45], [1, 0]]))
    return f


def charge(n):
    """O ar junta na lâmina: o fio acende da guarda para a ponta e pisca a cada corte."""
    a, cuts = CONST["charge"], [t - CONST["charge"] for t in CONST["volleys"]]
    L = cuts[-1] + 2
    light = TONE[n][2]
    f = Fx(f"champion_edge_charge_{n}", name=f"Campeão: o ar junta na espada (fase {n})", radius=1.0, length=L + 8)
    lit = [(0, 0.0), (cuts[0] - 3, 0.55)]
    for t in cuts:
        lit += [(t - 1, 1.0), (t + 1, 0.25), (t + 3, 0.6)]
    lit = [q for q in lit if q[0] < L] + [(L, 0.0)]
    grow = _steps(L, [(0, 0.05), (cuts[0] - 1, 1.0), (L, 1.0)])
    f.blade("fio", at=(0, L), essential=True, line=0.24, inner=0.18, outer=1.05, lift=0.14, grow=grow, color=light, alpha=_steps(L, lit), texture="oldstories:wind_wire",
            blend="additive")
    f.blade("sopro", at=(0, L), line=0.75, inner=0.15, outer=1.2, lift=0.08, grow=grow, color=light, alpha=_steps(L, [(t, 0.7 * v) for t, v in lit]),
            texture="oldstories:wind_sheath", blend="additive")
    f.particle("junta", at=(0, cuts[0] - 2), rate=[[0, 2], [1, 7]], essential=True, sprite=WISP, frames="random", shape=sphere(1.15, inner=0.8), life=(5, 7), dir="in",
               speed=(0.13, 0.19), drag=1.0, size=[[0, 0.3], [1, 0.05]], size_var=0.35, color="#eef3f8" if n == 1 else [[0, "#4a2363"], [1, "#ecd2ff"]],
               alpha=smooth([[0, 0], [0.4, 0.4], [1, 0.9]]))
    return f


def step(n):
    """O passo-relâmpago, preso a ele."""
    to = CONST["dash"] + 1
    light = TONE[n][2]
    f = Fx(f"champion_step_{n}", name=f"Campeão: passo-relâmpago (fase {n})", radius=1.0, length=to + 14)
    cloth = {1: ("#4a3d36", "#1f1a1c"), 2: ("#2c1a38", "#0c0711"), 3: ("#150a1e", "#050208")}[n]
    for i, (y, z, w, age) in enumerate(((1.25, 0.0, 1.0, 6.0), (0.75, -0.32, 0.7, 5.0), (1.65, 0.26, 0.55, 5.0))):
        f.ribbon(f"pano{i + 1}", at=(0, to), essential=i == 0, age=age, max_length=8.0, min_step=0.1, offset=(-0.25, y, z),
                 width=smooth([[0, 0.3 * w], [0.12, w], [0.6, 0.7 * w], [1, 0.08]]), color=[[0, cloth[0]], [1, cloth[1]]],
                 alpha=smooth([[0, 0.95], [0.6, 0.85], [1, 0]]), texture="oldstories:rite_rag", uv_length=2.4)
    for i, (y, z, w, age) in enumerate(((1.45, 0.34, 0.05, 4.0), (0.95, -0.5, 0.034, 3.0), (0.45, 0.2, 0.04, 2.5), (1.75, -0.12, 0.028, 3.5))):
        f.ribbon(f"risco{i + 1}", at=(0, to), essential=i < 2, age=age, max_length=9.0, min_step=0.1, offset=(0.1, y, z), width=smooth([[0, 0.2 * w], [0.1, w], [1, 0.0]]),
                 color=[[0, "#ffffff"], [0.4, light], [1, light]], alpha=smooth([[0, 0.8], [0.4, 0.35], [1, 0]]), texture=PLAIN, uv_length=1.0, blend="additive")
    f.particle("arranca", at=0, burst=18, essential=True, sprite=DUST, frames="random", shape=ring(0.35), offset=(0, 0.1, 0), life=(11, 18), dir="out", speed=(0.08, 0.2),
               drag=0.85, size=[[0, 0.25], [1, 0.75]], size_var=0.35, color="#ffffff", ground_tint=0.85, alpha=smooth([[0, 0.55], [1, 0]]))
    f.particle("varre", at=(0, to), rate=9, along_path=True, inherit=0.12, essential=True, sprite=DUST, frames="random", shape=disc(0.35), offset=(0, 0.1, 0), life=(11, 19),
               dir="up", speed=(0.03, 0.11), spread=0.6, drag=0.88, size=[[0, 0.2], [1, 0.65]], size_var=0.35, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.5], [1, 0]]))
    f.particle("cascalho", at=(0, to), rate=5, along_path=True, inherit=0.2, sprite=CHIP, frames="random", shape=disc(0.3), offset=(0, 0.1, 0), life=(8, 15), dir="up",
               speed=(0.09, 0.22), spread=0.6, gravity=0.045, collide=True, size=[[0, 0.08], [1, 0.06]], size_var=0.5, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("freia", at=CONST["dash"], burst=14, sprite=SPARK, frames="random", blend="additive", shape=disc(0.25), offset=(0.3, 0.08, 0), life=(5, 10), dir="forward",
               speed=(0.14, 0.34), spread=0.4, drag=0.86, gravity=0.025, collide=True, size=[[0, 0.09], [1, 0.02]], size_var=0.4,
               color=[[0, "#ffffff"], [0.5, CS.SPARK_WARM if n == 1 else light], [1, "#a0502a" if n == 1 else CS.VIOLET]], alpha=[[0, 1], [1, 0]])
    if n >= 2:
        INK.fume(f, "fumo", (0, to), 5 if n == 2 else 8, sphere(0.4), dir="none", speed=(0.0, 0.02), offset=(0, 1.0, 0), size=(0.25, 0.75), life=(9, 16), alpha=0.7,
                 along_path=True, inherit=0.1)
    f.screen("vento", flash=True, at=(1, to + 4), range=(1.6, 3.2), texture="oldstories:wind_gust", color="#ffffff" if n == 1 else light, alpha=_steps(to + 3, [(0, 0), (2, 0.55), (to + 3, 0)]))
    f.sound("som_passo", at=0, sound="oldstories:fx.champion_dash", volume=0.85, pitch_var=0.06, source="hostile")
    return f


def sounds():
    return [Sound("champion_crescent", "champion_wind", kind="crescent", variants=3, gain_db=-5.0, subtitle=("Vento cortante", "Cutting wind")),
            Sound("champion_shade_crescent", "champion_wind", kind="shade", variants=3, gain_db=-5.0, subtitle=("Onda de sombra", "Shade wave"))]


# ================================================================================================== texturas


def _moon(w=192, h=40, tight=1.0):
    """Quanto cada texel está dentro da lua: 1 no meio, 0 fora; `e` = 0 na frente, 1 nas pontas; `d` = 0 no gume, 1 na borda de dentro."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None])
    e = np.abs((u - 0.75 + 0.5) % 1.0 - 0.5) * 360 / CONST["arc"]
    wide = np.clip(1 - np.clip(e, 0, 1) ** 2, 0, 1) ** 0.75 * tight
    d = np.abs(v - 0.5) * 2 / np.maximum(wide, 1e-3)
    return u, v, e, d


def _moon_body():
    """As duas paredes da cunha: riscos no sentido da curva, claros junto do gume, e a borda de dentro desfiada."""
    u, v, e, d = _moon()
    h, w = u.shape
    side = np.abs(v - 0.5)
    streak = INK._wrap_noise(h, w, 81, 8)[:, :1] * 0  # mantém a forma
    rng = np.random.default_rng(83)
    rows = np.convolve(rng.random(h + 2), np.ones(2) / 2, "valid")[:h]
    rows = 0.5 * (rows + rows[::-1])                                                # as duas paredes iguais
    nz = INK._wrap_noise(h, w, 87, 8)
    rag = d < 1.0 - 0.38 * nz * (0.4 + 0.6 * np.clip(e, 0, 1))
    lum = np.clip(0.42 + 0.35 * rows[:, None] + 0.25 * nz + 0.55 * np.clip(1 - side / 0.10, 0, 1) + streak, 0, 1)
    a = (rag & (e < 1)) * np.clip((1.02 - d) / 0.25, 0.35, 1)
    return CS._rgba(np.dstack([lum] * 3), a)


def _moon_edge():
    u, v, e, d = _moon(h=8)
    lum = np.clip(1 - e, 0, 1) ** 0.35 * (e < 1) * np.clip(1.2 - np.abs(v - 0.5) * 1.6, 0, 1)
    return CS._rgba(np.dstack([lum] * 3), np.ones_like(lum))


def _moon_veil(w=192, h=48):
    """O véu (v = 0 fora, no gume): riscos concêntricos que se apagam para dentro e nas pontas."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None])
    e = np.abs((u - 0.75 + 0.5) % 1.0 - 0.5) * 360 / CONST["arc"]
    rng = np.random.default_rng(91)
    rows = np.clip(rng.random(h) * 1.5 - 0.45, 0, 1)
    nz = INK._wrap_noise(h, w, 93, 8)
    wide = np.clip(1 - np.clip(e, 0, 1) ** 2, 0, 1) ** 0.75
    lum = np.clip(1 - v / np.maximum(wide, 1e-3), 0, 1) ** 1.3 * (0.25 + 0.75 * rows[:, None]) * np.clip(nz * 2 - 0.35, 0.1, 1) * (e < 1)
    return CS._rgba(np.dstack([np.clip(lum, 0, 1)] * 3), np.ones_like(lum))


def _sheath(w=96, h=24):
    """O ar enrolado na lâmina (u da guarda à ponta): fiapos oblíquos que correm para a ponta."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None])
    lum = np.zeros((h, w))
    for k, amp, ph in ((3.0, 0.32, 0.2), (3.0, 0.32, 0.7), (4.5, 0.22, 0.45)):
        c = 0.5 + amp * np.sin(math.tau * (k * u + ph)) * (1 - 0.6 * u)
        lum = np.maximum(lum, np.clip(1 - np.abs(v - c) / 0.07, 0, 1) * np.clip(np.sin(math.tau * (k * u + ph) + 1.2) * 0.7 + 0.5, 0, 1))
    return CS._rgba(np.dstack([lum * np.clip(u * 6, 0, 1) * np.clip((1 - u) * 5, 0, 1)] * 3), np.ones((h, w)))


def _wire(w=96, h=8):
    """O fio aceso da espada (u da guarda à ponta): cheio no meio, com nós de luz irregulares."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None])
    rng = np.random.default_rng(95)
    knots = np.interp(np.arange(w), np.arange(0, w + 8, 8), rng.uniform(0.45, 1.0, w // 8 + 1))[None, :]
    lum = np.clip(1.15 - np.abs(v - 0.5) * 2 / (0.35 + 0.6 * knots), 0, 1) * np.clip(u * 8, 0, 1) * np.clip((1 - u) * 10, 0, 1)
    return CS._rgba(np.dstack([lum] * 3), np.ones_like(lum))


def _gust(n=128):
    """Riscos de vento que atravessam a tela de quem leva o passo de raspão."""
    rng = np.random.default_rng(97)
    lum = np.zeros((n, n))
    x = np.arange(n)
    for _ in range(38):
        y = int(rng.uniform(0.04, 0.96) * n)
        c, ln = rng.uniform(0, 1) * n, rng.uniform(0.12, 0.45) * n
        k = rng.uniform(0.25, 0.9) * (0.35 + 0.65 * abs(y / n * 2 - 1))             # o meio da tela fica limpo
        lum[y] = np.maximum(lum[y], k * np.clip(1 - np.abs(x - c) / ln, 0, 1) ** 1.4)
    return CS._rgba(np.ones((n, n, 3)), lum)


def world_textures():
    return {"fx/wind_moon": _moon_body(), "fx/wind_moon_edge": _moon_edge(), "fx/wind_moon_veil": _moon_veil(), "fx/wind_sheath": _sheath(), "fx/wind_wire": _wire(), "fx/wind_gust": _gust()}


_STONE = "#6f6b66"
_FLY = {"start": (-5.0, 1.1, 0.0), "velocity": (0.7, 0.0, 0.0), "ticks": 14}
PREVIEW = {"champion_crescent_break": {"seed": 5, "ground": _STONE, "view": {"yaw": 40, "pitch": 14, "ppb": 80, "center": (0.0, 0.2, 0.0)}}}
for _n in PHASES:
    PREVIEW[f"champion_edge_charge_{_n}"] = {"seed": 5, "view": {"yaw": 20, "pitch": 30, "ppb": 70, "center": (0.6, 1.2, 0.0)}}
    PREVIEW[f"champion_step_{_n}"] = {"seed": 5, "ground": _STONE, "view": {"yaw": 25, "pitch": 25, "ppb": 40, "center": (0.0, 0.8, 0.0)},
                                      "motion": {"start": (-4.5, 0.0, 0.0), "velocity": (2.0, 0.0, 0.0), "ticks": CONST["dash"]}}
    for _k in TILT:
        PREVIEW[f"champion_crescent_{_n}_{_k}"] = {"seed": 5, "ground": _STONE, "view": {"yaw": 60, "pitch": 14, "ppb": 60, "center": (0.0, 0.9, 0.0)}, "motion": _FLY}


# ================================================================================================== nos mobs


def apply_champion(data):
    moves = data["model"]["boss"]["moves"]
    first = CONST["volleys"]
    for name in ("wind_fan", "wind_fan_echo"):
        mv = moves[name]
        waves = mv["projectiles"]
        CR._check(f"{name}: salvas", tuple(w["tick"] for w in waves[:3]), first)
        for i, w in enumerate(waves):
            CR._check(f"{name}: largura da meia-lua", w["width"], CONST["width"])
            w["fx"] = f"champion_crescent_{{phase}}_{'abc'[i % 3]}"
            w["end_fx"] = "champion_crescent_break"
        mv["fx"] = sorted([*mv.get("fx", ()), {"tick": CONST["charge"], "id": "champion_edge_charge_{phase}", "anchor": "bone", "bone": "sword",
                                              "offset": CS.CHAMPION_TIP}], key=lambda c: c["tick"])
    for mv in moves.values():
        for c in mv.get("fx", ()):
            if c["id"].startswith("champion_dash_"):
                c["id"] = "champion_step_{phase}"
    return data
