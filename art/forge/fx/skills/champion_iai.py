"""Iai do Vão (`champion_iai`), R5 parte 2, efeito 8 da reforma do Campeão Caído (docs/CAMPEAO_REFORMA.md; ficha em
`art/forge/fichas/skill_champion_iai.md`, proposta B "seis notas" aprovada em 2026-12-17; atrás de um pilar continua
salvando).

Golpe de mob, sem `skill()`: `apply_champion` escreve os ids no JSON do mob e confere que os ticks daqui são os dele.

- `champion_iai_circle`: preso a ele do embainhar ao corte. O anel no raio seguro exato, seis encaixes; cada nota da
  caixinha acende uma marca (no chão e uma chama fina em pé, que se conta de longe); a tela escurece pelas beiradas.
- `champion_iai_cut`: o corte (arena de 24 blocos): o plano branco na altura do peito, o traço na tela, o baque 6
  ticks depois, a cinza.
- `champion_iai_blade`: o rastro do saque (aço claro, sem Mácula: é a técnica do homem).
- `champion_iai_hit`: em quem levou; a linha branca que se abre 6 ticks depois, com o baque.
"""
from __future__ import annotations

import math

import numpy as np

from forge.fx.v2 import Fx, column, cone, disc, ring, smooth, sphere
from forge.fx.skills import champion_strikes as CS
from forge.sound import Sound

CONST = {
    # ticks do golpe (os do JSON; apply_champion confere)
    "circle_at": 8,
    "sheath_at": 10,
    "notes": (14, 24, 34, 44, 53, 62),
    "cut_at": 62,
    "late": 6,               # o peso chega atrasado: baque, tremor e a linha do corpo abrindo
    "safe_radius": 2.0,
    "reach": 24.0,
    "cut_height": 1.3,
}
C = CONST["cut_at"] - CONST["circle_at"]                              # o corte no relógio do círculo
NOTES = [n - CONST["circle_at"] for n in CONST["notes"]]
COLD, WHITE = "#b9d2f2", "#ffffff"
SPARK, WISP, ASH, DROP = CS.SPARK, CS.WISP, CS.ASH, CS.DROP
RING_TILE = 1.1              # a textura cobre ±1,1 raio: sobra para o brilho do lado de fora do anel


def fx():
    return [circle(), cut(), iai_blade(), hit()]


def _steps(L, pairs):
    """Curva em ticks -> curva 0..1 da camada."""
    return [[round(min(L, t) / L, 4), v] for t, v in pairs]


def circle():
    L = C + 6
    f = Fx("champion_iai_circle", name="Iai: o círculo das seis notas", radius=CONST["safe_radius"], length=L + 1)
    pulse = [(0, 0.0), (5, 0.55)]
    for t in NOTES[:-1]:
        pulse += [(t - 1, 0.55), (t, 1.0), (t + 5, 0.55)]
    pulse += [(C - 1, 0.6), (C, 1.0), (C + 2, 0.8), (L, 0.0)]
    local = {"map": "forward", "tile": RING_TILE}
    passes = [
        # o chão de dentro mais escuro: o anel claro se lê também em pedra clara
        {"texture": "oldstories:iai_floor", **local, "color": "#0b0e16",
         "alpha": _steps(L, [(0, 0), (6, 0.45), (C, 0.5), (C + 3, 0), (L, 0)])},
        {"texture": "oldstories:iai_ring", **local, "blend": "additive", "color": COLD, "alpha": _steps(L, pulse)},
        {"texture": "oldstories:iai_sockets", **local, "blend": "additive", "color": COLD,
         "alpha": _steps(L, [(0, 0), (6, 0.35), (C, 0.35), (L, 0)])},
    ]
    for k, t in enumerate(NOTES):
        passes.append({"texture": f"oldstories:iai_mark_{k}", **local, "blend": "additive",
                       "color": [[0, WHITE], [1, WHITE]],
                       "alpha": _steps(L, [(0, 0), (t - 0.5, 0), (t, 1.0), (max(t, C) + 1, 1.0), (L, 0)])})
    f.decal("circulo", at=(0, L), essential=True, search=2, lift=0.018, subdiv=4,
            radius=_steps(L, [(0, 0.1), (5, RING_TILE), (L, RING_TILE)]),
            edge={"noise": 0.0, "scale": 1.0, "soft": 0.02}, passes=passes)
    # a chama fina em pé sobre cada marca: no chão, a 20 blocos, as marcas viram um risco e não se contam
    for k, t in enumerate(NOTES):
        x, z = mark_pos(k)
        n = L - t
        f.light(f"chama{k + 1}", at=(t, L), essential=True, texture="oldstories:iai_flame", offset=(x, 0.75, z),
                size=_steps(n, [(0, 0.7), (1.5, 2.1), (5, 1.5), (n, 1.5)]),
                color=COLD, alpha=_steps(n, [(0, 1.0), (max(1, C + 2 - t), 0.95), (n, 0)]))
    # o escuro: só nas beiradas, um degrau por nota; o véu do meio é leve (o círculo tem de continuar legível)
    dark = [(0, 0.0), (6, 0.4)]
    for i, t in enumerate(NOTES[:-1]):
        dark += [(t, 0.4 + 0.1 * i), (t + 3, 0.5 + 0.1 * i)]
    dark += [(C - 1, 0.95), (C, 0.0)]
    f.screen("beiradas", at=(0, C), texture="oldstories:iai_dark", vignette=1.0, range=(27, 34),
             color="#04060b", alpha=_steps(C, dark))
    f.screen("veu", at=(0, C), range=(27, 34), color="#04060b",
             alpha=_steps(C, [(0, 0), (NOTES[0], 0.05), (C - 6, 0.14), (C - 1, 0.14), (C, 0)]))
    f.sound("som_bainha", at=CONST["sheath_at"] - CONST["circle_at"], sound="oldstories:fx.champion_iai_sheath",
            volume=1.4, pitch_var=0.0, source="hostile")
    return f


def mark_angle(k):
    """15 graus fora da frente: de frente para ele (a vista comum) as seis ficam em colunas diferentes na tela; sem o
    giro a primeira cobria o corpo dele e a quarta sumia atrás."""
    return k / 6 * math.tau + math.radians(15)


def mark_pos(k, r=None):
    """A marca k, em volta no sentido do relógio: (frente, direita) em blocos."""
    a = mark_angle(k)
    r = CONST["safe_radius"] if r is None else r
    return round(math.cos(a) * r, 4), round(math.sin(a) * r, 4)


def cut():
    R, late, y = CONST["reach"], CONST["late"], CONST["cut_height"]
    f = Fx("champion_iai_cut", name="Iai: o corte", radius=R, length=44)
    # a linha de parede a parede: um aro fino em pé, visto de dentro é o horizonte que acende. Dois raios: 11,5 para o
    # salão de ~24x24 (as paredes escondem o de fora) e 23,5 para lugar aberto. Véu no plano cobria o chão de branco e
    # mais aros viravam um radar (prévia em primeira pessoa, `forge.fx.v2.pov`)
    for name, r, thick in (("linha", 11.5, 0.15), ("linha_longe", 23.5, 0.28)):
        f.mesh(name, at=(0, 4), essential=True, form="cylinder", segments=96, rings=1, radius=round(r / R, 4),
               height=[[0, thick], [0.4, thick * 0.7], [1, 0.01]], offset=(0, y, 0), texture="oldstories:iai_white",
               blend="additive", color=WHITE, alpha=[[0, 1], [0.6, 0.9], [1, 0]])
        f.mesh(f"{name}_brilho", at=(0, 4), form="cylinder", segments=96, rings=6, radius=round(r / R, 4),
               height=[[0, thick * 6], [1, thick * 3]], offset=(0, y - thick * 2.5, 0), texture="oldstories:iai_white",
               fade=(0.5, 0.5), blend="additive", color=COLD, alpha=[[0, 0.35], [1, 0]])
    f.light("lampejo", at=(0, 3), size=[[0, 5.0], [1, 1.5]], offset=(0, y, 0), color=WHITE, alpha=[[0, 0.8], [1, 0]])
    f.screen("clarao", at=(0, 3), flash=True, range=(R, R + 8), color=WHITE, alpha=[[0, 0.25], [1, 0]])
    for i, (a, b, al) in enumerate(((0, 0, 1.0), (1, 2, 1.0), (4, 5, 0.7))):
        f.screen(f"traco{i + 1}", at=(a, b), texture=f"oldstories:iai_slash_{i}", vignette=1.0, range=(R, R + 8),
                 color=WHITE, alpha=[[0, al], [1, al * 0.75]])
    f.particle("sopro", at=0, burst=30, sprite=WISP, frames="random", shape=ring(2.0), offset=(0, y - 0.2, 0),
               life=(8, 14), dir="out", speed=(0.5, 0.9), drag=0.84, size=[[0, 0.25], [1, 0.6]], size_var=0.3,
               color="#e6eefa", alpha=smooth([[0, 0.4], [1, 0]]))
    # o peso, atrasado
    f.camera_shake("tremor", at=(late, late + 12), intensity=smooth([[0, 1.8], [0.4, 0.8], [1, 0]]), range=(R, R + 8),
                   freq=9, roll=0.3)
    # a forma reparte o ângulo por igual entre as que nascem juntas: poucas por tick sairiam em raios; três levas
    for i, t in enumerate((late, late + 9, late + 18)):
        f.particle(f"cinza{i + 1}", at=t, burst=80, sprite=ASH, frames="random", shape=column(22, 5.0, yaw=1.5 * i),
                   offset=(0, 1.6, 0), life=(45, 75), drag=0.97, gravity=0.0016, spin=(-0.1, 0.1), roll=True,
                   collide=True, turbulence={"strength": 0.006, "scale": 1.5, "speed": 0.03},
                   size=[[0, 0.07], [1, 0.06]], size_var=0.4, color="#8d8793",
                   alpha=smooth([[0, 0], [0.15, 0.9], [0.8, 0.8], [1, 0]]))
    f.particle("brasas", at=late + 4, burst=24, sprite=SPARK, frames="random", blend="additive",
               shape=column(18, 3.5, yaw=4), offset=(0, 1.0, 0), life=(35, 60), drag=0.96, gravity=0.001,
               turbulence={"strength": 0.006, "scale": 1.2, "speed": 0.04}, size=[[0, 0.06], [1, 0.02]], size_var=0.3,
               color=[[0, CS.VIOLET_HOT], [1, CS.VIOLET]], alpha=smooth([[0, 0], [0.15, 0.9], [1, 0]]))
    f.sound("som_corte", at=0, sound="oldstories:fx.champion_iai_cut", volume=2.0, pitch_var=0.0, source="hostile")
    f.sound("som_baque", at=late, sound="oldstories:fx.champion_iai_boom", volume=2.0, pitch_var=0.0,
            source="hostile")
    return f


def iai_blade():
    """O rastro do saque (osso `sword`): só o aço claro da fase 1, com o fio branco."""
    f = Fx("champion_iai_blade", name="Iai: o saque", radius=1.0)
    CS._steel_layers(f, 1, 5)
    return f


def hit():
    late = CONST["late"]
    f = Fx("champion_iai_hit", name="Iai: acerto", radius=0.6, length=late + 4)
    f.light("linha", at=(0, late), essential=True, texture="oldstories:iai_slit", size=[[0, 1.2], [0.2, 2.2], [1, 1.9]],
            color=WHITE, alpha=[[0, 1], [0.8, 0.9], [1, 0.6]])
    f.particle("abre", at=late, burst=20, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=ring(0.25), life=(5, 9), dir="out", speed=(0.16, 0.34), spread=0.05, drag=0.86, gravity=0.03,
               collide=True, size=[[0, 0.08], [1, 0.03]], size_var=0.3, color=[[0, WHITE], [1, COLD]],
               alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("gotas", at=late, burst=10, sprite=DROP, frames="random", shape=cone(80, 0.1), life=(8, 14), dir="away",
               speed=(0.1, 0.2), gravity=0.05, collide=True, drag=0.94, size=[[0, 0.06], [1, 0.04]], size_var=0.3,
               color="#1a0f22", alpha=[[0, 0.95], [0.8, 0.9], [1, 0]])
    f.particle("macula", at=late, burst=8, sprite=WISP, frames="random", blend="additive", shape=sphere(0.2),
               life=(9, 15), dir="away", speed=(0.03, 0.07), drag=0.86, gravity=-0.006, size=[[0, 0.15], [1, 0.4]],
               size_var=0.3, color=[[0, CS.VIOLET_HOT], [1, CS.VIOLET_DEEP]], alpha=smooth([[0, 0.7], [1, 0]]))
    f.light("luz", at=(late, late + 2), size=[[0, 1.8], [1, 0.8]], color=WHITE, alpha=[[0, 0.5], [1, 0]])
    f.sound("som_acerto", at=0, sound="oldstories:fx.champion_hit", volume=0.6, pitch=0.85, pitch_var=0.04,
            source="hostile")
    return f


def sounds():
    return [
        Sound("champion_iai_sheath", "blade", kind="sheath", variants=1,
              subtitle=("A espada entra na bainha", "A sword is sheathed")),
        Sound("champion_iai_cut", "blade", kind="iai", variants=1, subtitle=("Um único corte", "A single cut")),
        Sound("champion_iai_boom", "impact_heavy", kind="hit", variants=1, weight=1.6,
              subtitle=("O peso do corte chega", "The weight of the cut lands")),
    ]


_STONE = "#6f6b66"
PREVIEW = {
    "champion_iai_circle": {"seed": 5, "ground": _STONE, "view": {"yaw": 30, "pitch": 32, "ppb": 62,
                                                                   "center": (0.0, 0.3, 0.0)}},
    "champion_iai_cut": {"seed": 5, "ground": _STONE, "view": {"yaw": 30, "pitch": 14, "ppb": 15,
                                                                "center": (0.0, 1.5, 0.0)}},
    "champion_iai_blade": {"seed": 5, "ground": _STONE},
    "champion_iai_hit": {"seed": 5, "ground": _STONE, "view": {"yaw": 25, "pitch": 12, "ppb": 90,
                                                                "center": (0.0, 0.0, 0.0)}},
}


# ================================================================================================== texturas
# Aditivas: preto onde é transparente, alfa cheio.


def _add(v):
    return CS._rgba(np.dstack([v] * 3), np.ones_like(v))


def _polar(n):
    """Posição (frente, direita) em blocos de cada texel do mapa do círculo, e a polar."""
    half = CONST["safe_radius"] * RING_TILE
    ax = ((np.arange(n) + 0.5) / n - 0.5) * 2 * half
    x, z = np.meshgrid(ax, ax)
    return x, z, np.hypot(x, z), np.arctan2(z, x)


N = 96                                                                # ~22 texels por bloco


def ring_texture():
    """O anel: um fio no raio seguro exato, com um brilho curto só para dentro (o lado de dentro é o seguro)."""
    _, _, r, a = _polar(N)
    R = CONST["safe_radius"]
    line = np.clip(1 - np.abs(r - (R - 0.05)) / 0.08, 0, 1) ** 0.6
    inner = 0.28 * np.clip(1 - (R - r) / 0.55, 0, 1) ** 2 * (r < R)
    gap = np.ones_like(r)                                             # o fio se interrompe em cada encaixe
    for k in range(6):
        d = np.abs((a - mark_angle(k) + math.pi) % math.tau - math.pi) * R
        gap = np.minimum(gap, np.clip((d - 0.2) / 0.05, 0, 1))
    return _add(np.maximum(line * gap, inner))


def floor_texture():
    _, _, r, _ = _polar(N)
    R = CONST["safe_radius"]
    return CS._rgba(np.ones((N, N, 3)), np.clip((R - r) / 0.25, 0, 1) * (0.55 + 0.45 * r / R))


def _diamond(k, grow=1.0):
    """Losango da marca k, comprido no sentido do raio: distância normalizada (1 na borda)."""
    x, z, _, _ = _polar(N)
    a = mark_angle(k)
    R = CONST["safe_radius"] - 0.06
    u = (x * math.cos(a) + z * math.sin(a)) - R                       # no raio
    v = -x * math.sin(a) + z * math.cos(a)                            # de través
    return (np.abs(u) / 0.27 + np.abs(v) / 0.15) / grow


def sockets_texture():
    v = np.zeros((N, N))
    for k in range(6):
        v = np.maximum(v, np.clip(1 - np.abs(_diamond(k) - 0.85) / 0.35, 0, 1))
    return _add(v)


def mark_texture(k):
    core = np.clip((1.0 - _diamond(k)) / 0.3, 0, 1)
    halo = 0.35 * np.clip(1 - _diamond(k, 2.4), 0, 1) ** 1.5
    return _add(np.maximum(core, halo))


def flame_texture(s=32):
    """Chama fina em pé: um fio que afina para cima, com brilho curto em volta."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    h = 1 - y / s                                                     # 0 embaixo, 1 em cima
    w = 1.5 * np.clip(1 - h, 0, 1) ** 0.6 * np.clip(h / 0.12, 0, 1) ** 0.5 + 0.35
    d = np.abs(x - s / 2)
    ends = np.clip(h / 0.06, 0, 1) * np.clip((1 - h) / 0.1, 0, 1)
    v = np.clip(1.25 - d / w, 0, 1) + 0.3 * np.clip(1 - d / 5.5, 0, 1) ** 2 * np.clip(1 - h, 0, 1)
    return _add(np.clip(v, 0, 1) * ends)


def slit_texture(s=32):
    """A linha no corpo: traço horizontal que afina nas pontas."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    u = np.abs(x - s / 2) / (s / 2)
    w = 1.1 * np.clip(1 - u, 0, 1) ** 0.7 + 0.01
    d = np.abs(y - s / 2)
    return _add(np.clip(np.clip(1.3 - d / w, 0, 1) + 0.25 * np.clip(1 - d / 4, 0, 1) ** 2 * (1 - u), 0, 1) * (u < 0.97))


def dark_texture(w=128, h=72):
    """O escuro das beiradas: fecha mais para o meio que a vinheta comum, com o centro limpo (é onde ele está)."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    d = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
    return CS._rgba(np.ones((h, w, 3)), np.clip((d - 0.22) / 0.78, 0, 1) ** 0.9)


def slash_frames(w=256, h=144):
    """O traço na tela: nasce de um canto, atravessa, e se desfaz em pedaços. Alfa no lugar do preto (camada de GUI)."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    ang = math.radians(-6)
    u = ((x - w / 2) * math.cos(ang) + (y - h * 0.47) * math.sin(ang)) / (w * 0.56)      # -1..1 ao longo
    d = np.abs(-(x - w / 2) * math.sin(ang) + (y - h * 0.47) * math.cos(ang))
    rng = np.random.default_rng(43)
    out = []
    for k in range(3):
        taper = np.clip(1 - np.abs(u), 0, 1) ** 0.5
        width = {0: 1.6, 1: 2.4, 2: 0.9}[k] * taper + 0.01
        a = np.clip(1.4 - d / width, 0, 1) + (0.22 if k < 2 else 0.0) * np.clip(1 - d / 9, 0, 1) ** 2 * taper
        if k == 0:
            a = a * np.clip((0.25 - u) / 0.15, 0, 1)                  # ainda não chegou do outro lado
        if k == 2:
            cuts = np.interp(u.ravel(), np.linspace(-1, 1, 40), rng.uniform(0, 1, 40)).reshape(u.shape)
            a = a * np.clip((cuts - 0.42) / 0.15, 0, 1)
        out.append(CS._rgba(np.ones((h, w, 3)), np.clip(a, 0, 1)))
    return out


def world_textures():
    out = {"fx/iai_ring": ring_texture(), "fx/iai_floor": floor_texture(), "fx/iai_sockets": sockets_texture(),
           "fx/iai_flame": flame_texture(), "fx/iai_slit": slit_texture(), "fx/iai_dark": dark_texture(),
           "fx/iai_white": _add(np.ones((4, 4)))}
    out.update({f"fx/iai_mark_{k}": mark_texture(k) for k in range(6)})
    out.update({f"fx/iai_slash_{i}": im for i, im in enumerate(slash_frames())})
    return out


# ================================================================================================== no mob


def apply_champion(data):
    """O JSON do campeão: os efeitos do Iai no lugar do som e da partícula vanilla, e o silêncio da trilha até o baque."""
    model = data["model"]
    move = model["boss"]["moves"]["iai"]
    atk = next(a for a in model["attacks"] if a["anim"] == "iai")
    h = atk["hits"][0]
    notes = tuple(sorted(s["tick"] for s in move["sounds"] if "champion_iai_" in s["sound"]))
    if h["tick"] != CONST["cut_at"] or notes != CONST["notes"]:
        raise ValueError(f"iai: ticks do golpe {h['tick']}/{notes}, do efeito {CONST['cut_at']}/{CONST['notes']}")
    if move["iai"]["safe_radius"] != CONST["safe_radius"] or h["reach"] != CONST["reach"]:
        raise ValueError("iai: raio seguro ou alcance do JSON diferente do desenho")
    move["sounds"] = [s for s in move["sounds"] if s["sound"].startswith("oldstories:")]
    move["iai"]["silence_to_tick"] = CONST["cut_at"] + CONST["late"]
    h.pop("particles", None)
    h.pop("sound", None)
    h["hit_fx"] = "champion_iai_hit"
    move["fx"] = [
        {"tick": CONST["circle_at"], "id": "champion_iai_circle", "anchor": "mob", "follow": True},
        {"tick": CONST["cut_at"], "id": "champion_iai_blade", "anchor": "bone", "bone": "sword",
         "offset": CS.CHAMPION_TIP},
        {"tick": CONST["cut_at"], "id": "champion_iai_cut", "anchor": "mob"},
    ]
    return data
