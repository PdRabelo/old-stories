"""Perigos do Campeão (`champion_hazards`), R5 parte 2, efeitos 2 a 7 da reforma do Campeão Caído
(docs/CAMPEAO_REFORMA.md; ficha em `art/forge/fichas/skill_champion_hazards.md`, aprovada em 2026-12-10).

Golpe de mob, sem `skill()`: a forja dos mobs escreve os ids no JSON (`apply_champion`/`apply_shade` no fim deste
arquivo). Família visual do efeito 1 (`champion_strikes`): fase 1 aço claro e poeira, fase 2 borda violeta, fase 3
escuro com brasas ("{phase}" nos ids).

- `champion_line_risk_N`: um trecho (1 bloco) do risco no chão da linha do passo; nasce quando a linha trava e acende
  até o fim do efeito, que o Java alinha com o tick do corte (`line_marker.fx_ticks`). Sem som (o raspar é um som
  marcado do golpe: tocado uma vez, não um por trecho).
- `champion_line_cut_N`: o rasgo num trecho (um trecho por tick ao longo da linha: `line_hits.fx_delay`).
- `champion_dash_N`: preso a ele no passo-relâmpago: fita no peito, poeira dos pés, o sopro.
- `champion_crescent_N` (preso à zona da meia-lua) e `champion_crescent_end`.
- `champion_fissure` (pontual na saída: o chão subindo) e `champion_fissure_crest` (preso à zona da fenda).
- `champion_scar` (preso à zona da cicatriz) e `champion_scar_blast`.
- `champion_cross_burst`: o X da cruz, trecho a trecho, todos juntos.
- `champion_land_N`: o pouso do salto.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, line, ring, smooth, sphere
from forge.fx.skills import champion_strikes as CS
from forge.sound import Sound

CONST = {
    "risk_len": 36,          # duração de projeto do risco (a espera mais longa: a cruz, trava 13 -> corte 46 = 33)
    "cut_delay": 1.0,        # ticks entre um trecho do rasgo e o próximo (1 bloco por tick)
    "segment": 1.0,          # blocos por trecho das linhas
    "scar_delay": 20,        # a cicatriz estoura 20 ticks depois (o "delay_ticks" do JSON)
    "fissure_speed": 0.5,    # blocos/tick (10 blocos/s no JSON)
    "fissure_range": 12.0,
    "crescent_width": 1.2,
    "land_reach": 4.0,
}
PHASES = (1, 2, 3)

DUST = "oldstories:dust_puff"
CHIP = "oldstories:stone_chip"
SPARK = CS.SPARK
WISP = CS.WISP
SHARD = "oldstories:glass_shard"
SCAR = "oldstories:scar_crack"
RISK = "oldstories:line_risk"
SCORCH = "oldstories:line_scorch"
CRACK = "oldstories:tremor_crack"
STREAK = CS.STREAK
VIOLET, VIOLET_HOT, VIOLET_DEEP = CS.VIOLET, CS.VIOLET_HOT, CS.VIOLET_DEEP
STEEL_LIGHT, SPARK_HOT, SPARK_WARM = CS.STEEL_LIGHT, CS.SPARK_HOT, CS.SPARK_WARM


def _glow(n):
    """A cor acesa da fase: aço branco-quente, aço com violeta, violeta."""
    return {1: "#fff1d6", 2: "#e7c9ff", 3: VIOLET_HOT}[n]


# ================================================================================================== efeitos


def fx():
    out = []
    for n in PHASES:
        out += [line_risk(n), line_cut(n), dash(n), crescent(n), land(n)]
    out += [crescent_end(), fissure(), fissure_crest(), scar(), scar_blast(), cross_burst()]
    return out


def line_risk(n):
    """Um trecho do risco: uma linha fina riscada no chão (decalque girado para a linha) que escurece e, nos últimos
    ticks, acende por dentro e solta faíscas; poeirinha subindo devagar o tempo todo."""
    L = CONST["risk_len"]
    T = lambda tick: round(tick / L, 4)
    f = Fx(f"champion_line_risk_{n}", name=f"Campeão: risco da linha (fase {n})", radius=0.6, length=L + 2)
    f.decal("risco", at=(0, L), essential=True, search=3, lift=0.014, subdiv=4,
            radius=smooth([[0, 0.85], [T(4), 0.94], [1, 0.94]]), edge={"noise": 0.0, "scale": 1.4, "soft": 0.01},
            passes=[{"texture": RISK, "map": "forward", "tile": 1.0, "color": "#1c1a1e" if n < 3 else "#120c16",
                     "alpha": smooth([[0, 0], [T(4), 0.75], [1, 0.9]])},
                    {"texture": RISK, "map": "forward", "tile": 1.0, "blend": "additive",
                     "color": [[0, _glow(n)], [1, "#ffffff"]],
                     "alpha": [[0, 0], [T(12), 0.08], [T(L - 8), 0.3], [T(L - 2), 1.0], [1, 0.6]]}])
    f.particle("poeira", at=(2, L - 4), rate=0.12, sprite=DUST, frames="random", shape=disc(0.5),
               offset=(0, 0.05, 0), life=(14, 22), dir="up", speed=(0.005, 0.015), drag=0.9,
               size=[[0, 0.12], [1, 0.3]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.35], [1, 0]]))
    f.particle("faiscas", at=(L - 5, L), rate=1.2, sprite=SPARK, frames="random", blend="additive",
               shape=disc(0.5), offset=(0, 0.05, 0), life=(3, 6), dir="up", speed=(0.04, 0.1), drag=0.85,
               gravity=0.01, size=[[0, 0.05], [1, 0.02]], color=_glow(n), alpha=[[0, 1], [1, 0]])
    if n >= 2:
        f.particle("fiapos", at=(8, L), rate=0.2 if n == 2 else 0.35, sprite=WISP, frames="random",
                   blend="additive", shape=disc(0.5), offset=(0, 0.05, 0), life=(8, 14), dir="up",
                   speed=(0.01, 0.03), drag=0.9, size=[[0, 0.1], [1, 0.25]], size_var=0.3,
                   color=[[0, VIOLET], [1, VIOLET_DEEP]], alpha=smooth([[0, 0.5], [1, 0]]))
    return f


def line_cut(n):
    """Um trecho do rasgo: uma lâmina de luz rente ao chão (faíscas esticadas para cima e para os lados), poeira dos
    dois lados, lampejo curto e a cicatriz queimada no chão que some em ~2 s."""
    L = 44
    T = lambda tick: round(tick / L, 4)
    f = Fx(f"champion_line_cut_{n}", name=f"Campeão: rasgo da linha (fase {n})", radius=0.6, length=L)
    f.particle("lamina", at=0, burst=7, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=line(1.0), offset=(0, 0.1, 0), life=(3, 5), dir="up", speed=(0.25, 0.45), spread=0.15,
               drag=0.75, size=[[0, 0.09], [1, 0.03]], size_var=0.3, color=[[0, "#ffffff"], [1, _glow(n)]],
               alpha=[[0, 1], [1, 0]])
    f.particle("poeira", at=0, burst=6, essential=True, sprite=DUST, frames="random", shape=line(1.0),
               offset=(0, 0.08, 0), life=(12, 20), dir="up", speed=(0.05, 0.12), spread=0.8, drag=0.86,
               size=[[0, 0.25], [1, 0.55]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.55], [1, 0]]))
    f.particle("lascas", at=0, burst=3, sprite=CHIP, frames="random", shape=line(1.0), offset=(0, 0.1, 0),
               life=(8, 14), dir="up", speed=(0.12, 0.22), spread=0.4, gravity=0.05, collide=True,
               size=[[0, 0.07], [1, 0.06]], size_var=0.3, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [1, 0]])
    f.light("luz", at=(0, 1), size=[[0, 1.2], [1, 0.6]], color=_glow(n), alpha=[[0, 0.35], [1, 0]])
    f.decal("cicatriz", at=(0, L - 1), search=3, lift=0.016, subdiv=4, radius=0.94,
            edge={"noise": 0.0, "scale": 1.4, "soft": 0.01},
            passes=[{"texture": SCORCH, "map": "forward", "tile": 1.0, "color": "#141216",
                     "alpha": smooth([[0, 0.85], [0.6, 0.6], [1, 0]])},
                    {"texture": SCORCH, "map": "forward", "tile": 1.0, "blend": "additive", "color": _glow(n),
                     "alpha": smooth([[0, 0.8], [T(8), 0.2], [1, 0]])}])
    if n >= 2:
        f.particle("fiapos", at=0, burst=3 if n == 2 else 5, sprite=WISP, frames="random", blend="additive",
                   shape=line(1.0), offset=(0, 0.1, 0), life=(8, 13), dir="up", speed=(0.04, 0.08), drag=0.88,
                   size=[[0, 0.12], [1, 0.3]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
                   alpha=smooth([[0, 0.7], [1, 0]]))
    return f


def dash(n):
    """O passo-relâmpago (preso a ele, nos pés): uma fita na altura do peito pelo caminho (o borrão do corpo), poeira
    levantada atrás dos pés, fiapos nas fases 2 e 3; o sopro."""
    to = 5
    f = Fx(f"champion_dash_{n}", name=f"Campeão: passo-relâmpago (fase {n})", radius=1.0)
    body = [[0, "#d9d4cc"], [1, "#6f6b74"]] if n < 3 else [[0, "#3a3640"], [1, "#1d1a22"]]
    f.ribbon("borrao", at=(0, to), essential=True, age=5.0, max_length=9.0, min_step=0.2,
             width=smooth([[0, 0.9], [0.3, 0.7], [1, 0.1]]), color=body, alpha=smooth([[0, 0.45], [1, 0]]),
             texture=STREAK, uv_length=2.0, offset=(0, 1.1, 0))
    f.ribbon("fio", at=(0, to), age=3.0, max_length=6.0, min_step=0.2, width=smooth([[0, 0.12], [1, 0.03]]),
             color=_glow(n), alpha=smooth([[0, 0.8], [1, 0]]), texture=STREAK, uv_length=1.5, blend="additive",
             offset=(0, 1.0, 0))
    f.particle("poeira", at=(0, to), rate=4, along_path=True, inherit=0.1, sprite=DUST, frames="random",
               shape=disc(0.3), offset=(0, 0.1, 0), life=(12, 20), dir="up", speed=(0.02, 0.06), drag=0.88,
               size=[[0, 0.25], [1, 0.6]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.5], [1, 0]]))
    if n >= 2:
        f.particle("fiapos", at=(0, to), rate=3, along_path=True, sprite=WISP, frames="random", blend="additive",
                   shape=sphere(0.3), offset=(0, 1.0, 0), life=(8, 14), drag=0.9, gravity=-0.004,
                   size=[[0, 0.12], [1, 0.3]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
                   alpha=smooth([[0, 0.6], [1, 0]]))
    f.sound("som_passo", at=0, sound="oldstories:fx.champion_dash", volume=0.72, pitch_var=0.06, source="hostile")
    return f


_CRESCENT = [(0.35, 0.0), (0.15, 0.32), (0.15, -0.32), (-0.2, 0.58), (-0.2, -0.58)]   # (frente, lado) × largura


def crescent(n):
    """A meia-lua (presa à zona que anda com ela, na altura do peito): cinco fitas de vento formando o crescente (o meio
    à frente, as pontas para trás), riscos de vento soltos e poeira levantada do chão embaixo."""
    w = CONST["crescent_width"]
    f = Fx(f"champion_crescent_{n}", name=f"Campeão: meia-lua de vento (fase {n})", radius=0.6, length=4,
           sustain=(0, 2), hold=20)
    for i, (fw, sd) in enumerate(_CRESCENT):
        edge = i >= 3
        f.ribbon(f"vento{i}", at=(0, 2), essential=i == 0 or not edge, age=4.0 if not edge else 3.0,
                 max_length=3.2, min_step=0.15, width=smooth([[0, 0.26 if not edge else 0.16], [1, 0.04]]),
                 color=[[0, "#ffffff"], [1, "#cfd6dc"]] if n == 1 else [[0, "#f3e8ff"], [1, VIOLET]],
                 alpha=smooth([[0, 0.95], [1, 0]]), texture=STREAK, uv_length=1.2, scroll=0.4,
                 offset=(fw * w, 0, sd * w))
    f.particle("riscos", at=(0, 2), rate=3, along_path=True, inherit=0.4, sprite=WISP, frames="random",
               shape=sphere(0.3), life=(5, 9), drag=0.85, size=[[0, 0.12], [1, 0.3]], size_var=0.3,
               color="#ffffff" if n == 1 else "#ead9ff", alpha=smooth([[0, 0.45], [1, 0]]))
    f.particle("poeira", at=(0, 2), rate=2, along_path=True, inherit=0.15, sprite=DUST, frames="random",
               shape=disc(0.5), offset=(0, -1.05, 0), life=(14, 22), dir="up", speed=(0.03, 0.07), drag=0.88,
               size=[[0, 0.3], [1, 0.7]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.45], [1, 0]]))
    return f


def crescent_end():
    """A meia-lua se desfaz: sopro de fiapos para a frente e para os lados, poeira."""
    f = Fx("champion_crescent_end", name="Campeão: meia-lua se desfaz", radius=0.8, length=2)
    f.particle("sopro", at=0, burst=12, essential=True, sprite=WISP, frames="random", shape=cone(70, 0.2),
               life=(8, 12), dir="away", speed=(0.08, 0.16), drag=0.85, size=[[0, 0.2], [1, 0.5]], size_var=0.3,
               color="#ffffff", alpha=smooth([[0, 0.5], [1, 0]]))
    f.particle("poeira", at=0, burst=6, sprite=DUST, frames="random", shape=sphere(0.4), life=(12, 18),
               dir="away", speed=(0.03, 0.06), drag=0.88, size=[[0, 0.3], [1, 0.6]], size_var=0.3, color="#ffffff",
               ground_tint=0.8, alpha=smooth([[0, 0.4], [1, 0]]))
    return f


def fissure():
    """A fenda (pontual na saída, virada para ela): o chão de verdade subindo em linha na velocidade da fenda, com a
    rachadura ficando no topo de cada coluna."""
    c = CONST
    # o relógio do efeito cobre a onda inteira (como o tremor_wave): 12 blocos a 0,5/tick + a vida da coluna + a
    # rachadura; com 4 ticks a instância acabava e o chão parava de subir a ~2 blocos (o bug da primeira prévia)
    tail = math.ceil((c["fissure_range"] - 0.5) / c["fissure_speed"] + 0.3 * 0.95 + 10 + 60)
    f = Fx("champion_fissure", name="Campeão: fenda", radius=1.0, length=tail)
    f.ground_wave("chao", at=0, essential=True, speed=c["fissure_speed"], start=0.5, length=c["fissure_range"],
                  width=0.45, search=2, lag=0.3, life=10, rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.55,
                  jitter=0.3, tilt=0.18, crack={"texture": CRACK, "life": 60, "alpha": smooth([[0, 0.9], [0.6, 0.8],
                                                                                              [1, 0]])})
    return f


def fissure_crest():
    """A crista da fenda (presa à zona que anda com ela): lascas, poeira e faíscas violeta."""
    f = Fx("champion_fissure_crest", name="Campeão: crista da fenda", radius=0.5, length=4, sustain=(0, 2), hold=24)
    f.particle("lascas", at=(0, 2), rate=2.5, along_path=True, sprite=CHIP, frames="random", shape=disc(0.35),
               offset=(0, 0.15, 0), life=(8, 14), dir="up", speed=(0.12, 0.24), spread=0.4, gravity=0.05,
               collide=True, size=[[0, 0.08], [1, 0.07]], size_var=0.3, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [1, 0]], essential=True)
    f.particle("poeira", at=(0, 2), rate=2, along_path=True, sprite=DUST, frames="random", shape=disc(0.4),
               offset=(0, 0.1, 0), life=(14, 22), dir="up", speed=(0.03, 0.06), drag=0.88,
               size=[[0, 0.3], [1, 0.65]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.5], [1, 0]]))
    f.particle("faiscas", at=(0, 2), rate=1.5, along_path=True, sprite=SPARK, frames="random", blend="additive",
               shape=disc(0.3), offset=(0, 0.15, 0), life=(4, 8), dir="up", speed=(0.08, 0.16), drag=0.85,
               gravity=0.02, size=[[0, 0.05], [1, 0.02]], color=[[0, VIOLET_HOT], [1, VIOLET]],
               alpha=[[0, 1], [1, 0]])
    return f


def scar():
    """A cicatriz no ar (presa à zona parada, os 20 ticks até estourar): um risco de vidro violeta suspenso que pulsa
    cada vez mais rápido e treme, com uma luz que pulsa junto e cinzas finas em volta; o vidro vibrando."""
    D = CONST["scar_delay"]
    beat = [[0, 0.55], [0.2, 0.75], [0.3, 0.55], [0.5, 0.82], [0.57, 0.55], [0.72, 0.9], [0.77, 0.55], [0.87, 0.95],
            [0.9, 0.6], [0.96, 1.0], [1, 1.0]]
    f = Fx("champion_scar", name="Campeão: cicatriz no ar", radius=0.6, length=D + 1)
    f.particle("risco", at=0, burst=1, essential=True, sprite=SCAR, frames="random", blend="additive",
               shape=sphere(0.0), life=(D + 1, D + 1), size=[[0, 0.2], [0.1, 0.8], [1, 0.9]],
               color=[[0, VIOLET_HOT], [1, "#ffffff"]], alpha=beat)
    f.light("luz", at=(0, D), size=[[0, 0.6], [0.1, 1.4], [1, 1.8]], color=VIOLET_HOT,
            alpha=[[t, a * 0.45] for t, a in beat])
    f.particle("cinzas", at=(0, D - 2), rate=0.6, sprite=WISP, frames="random", blend="additive", shape=sphere(0.4),
               life=(8, 12), drag=0.9, turbulence={"strength": 0.01, "scale": 0.6, "speed": 0.05},
               size=[[0, 0.06], [1, 0.14]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.sound("som_vidro", at=0, sound="oldstories:fx.champion_scar_hum", volume=0.3, pitch_var=0.14,
            source="hostile")
    return f


def scar_blast():
    """O estouro da cicatriz (raio = o do estouro): estilhaços de vidro violeta caindo, lampejo, fumaça; o vidro."""
    f = Fx("champion_scar_blast", name="Campeão: cicatriz estoura", radius=1.5, length=3)
    f.particle("cacos", at=0, burst=22, essential=True, sprite=SHARD, frames="random", shape=sphere(0.2),
               life=(10, 18), dir="away", speed=(0.12, 0.3), gravity=0.04, drag=0.94, collide=True,
               spin=(-0.4, 0.4), roll=True, size=[[0, 0.1], [1, 0.08]], size_var=0.35,
               color=[[0, "#f1ddff"], [1, VIOLET]], alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.particle("lampejo", at=0, burst=1, essential=True, sprite=SPARK, blend="additive", shape=sphere(0.0),
               life=(3, 3), size=[[0, 1.2], [1, 0.4]], color=VIOLET_HOT, alpha=[[0, 1], [1, 0]])
    f.particle("fumaca", at=0, burst=10, sprite=WISP, frames="random", shape=sphere(0.5), life=(12, 18),
               dir="away", speed=(0.03, 0.07), drag=0.86, gravity=-0.004, size=[[0, 0.3], [1, 0.8]], size_var=0.3,
               color=[[0, "#3a2350"], [1, "#160e1c"]], alpha=smooth([[0, 0.6], [1, 0]]))
    f.light("luz", at=(0, 2), size=[[0, 3.0], [1, 1.0]], color=VIOLET_HOT, alpha=[[0, 0.6], [1, 0]])
    f.sound("som_estilhaco", at=0, sound="oldstories:fx.champion_shatter", volume=0.65, pitch_var=0.14,
            source="hostile")
    return f


def cross_burst():
    """Um trecho do X da cruz (todos os trechos das duas linhas juntos): coluna de fumaça violeta subindo, estilhaços,
    brasas, lampejo, e o X queimado no chão (a cicatriz violeta do trecho) que some em ~3 s."""
    L = 60
    T = lambda tick: round(tick / L, 4)
    f = Fx("champion_cross_burst", name="Campeão: a cruz explode", radius=0.6, length=L)
    f.particle("coluna", at=0, burst=10, essential=True, sprite=WISP, frames="random", shape=line(1.0),
               offset=(0, 0.2, 0), life=(16, 24), dir="up", speed=(0.1, 0.2), drag=0.9, gravity=-0.006,
               size=[[0, 0.45], [1, 1.1]], size_var=0.3, color=[[0, "#4a2a66"], [1, "#160e1c"]],
               alpha=smooth([[0, 0.8], [1, 0]]))
    f.particle("chama", at=0, burst=8, essential=True, sprite=WISP, frames="random", blend="additive",
               shape=line(1.0), offset=(0, 0.2, 0), life=(7, 12), dir="up", speed=(0.14, 0.26), drag=0.85,
               size=[[0, 0.3], [1, 0.6]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
               alpha=smooth([[0, 1.0], [1, 0]]))
    f.particle("cacos", at=0, burst=4, sprite=SHARD, frames="random", shape=line(1.0), offset=(0, 0.2, 0),
               life=(10, 16), dir="up", speed=(0.15, 0.3), spread=0.5, gravity=0.05, collide=True,
               spin=(-0.4, 0.4), roll=True, size=[[0, 0.09], [1, 0.07]], color=[[0, "#f1ddff"], [1, VIOLET]],
               alpha=[[0, 1], [1, 0]])
    f.particle("brasas", at=0, burst=4, sprite=SPARK, frames="random", blend="additive", shape=line(1.0),
               offset=(0, 0.3, 0), life=(12, 20), dir="up", speed=(0.04, 0.1), drag=0.92, gravity=-0.002,
               size=[[0, 0.05], [1, 0.02]], color=[[0, VIOLET_HOT], [1, VIOLET]], alpha=smooth([[0, 1], [1, 0]]))
    f.light("luz", at=(0, 2), size=[[0, 1.6], [1, 0.8]], color=VIOLET_HOT, alpha=[[0, 0.4], [1, 0]])
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 0.6], [1, 0]], range=[3, 10])
    f.decal("x", at=(0, L - 1), search=3, lift=0.016, subdiv=4, radius=0.94,
            edge={"noise": 0.0, "scale": 1.4, "soft": 0.01},
            passes=[{"texture": SCORCH, "map": "forward", "tile": 1.0, "color": "#120c16",
                     "alpha": smooth([[0, 0.9], [0.6, 0.6], [1, 0]])},
                    {"texture": SCORCH, "map": "forward", "tile": 1.0, "blend": "additive", "color": VIOLET_HOT,
                     "alpha": smooth([[0, 1.0], [T(12), 0.35], [1, 0]])}])
    return f


def land(n):
    """O pouso do salto: anel de chão de verdade levantando, poeira em anel, lascas, faíscas da lâmina no chão, tremor
    curto; o baque."""
    R = CONST["land_reach"]
    f = Fx(f"champion_land_{n}", name=f"Campeão: pouso (fase {n})", radius=R, length=4)
    f.ground_wave("anel", at=0, essential=True, mode="ring", speed=1.0, start=0.0, length=R, search=2, life=12,
                  rise=[[0, 0], [0.25, 1], [0.65, 1], [1, 0]], height=0.8, edge=0.4, jitter=0.15, tilt=0.12)
    f.particle("poeira", at=0, burst=28, essential=True, sprite=DUST, frames="random", shape=ring(0.8),
               offset=(0, 0.1, 0), life=(16, 26), dir="out", speed=(0.14, 0.24), drag=0.88,
               size=[[0, 0.35], [1, 0.8]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.particle("lascas", at=0, burst=24, sprite=CHIP, frames="random", shape=disc(R - 0.5), offset=(0, 0.1, 0),
               life=(10, 16), dir="up", speed=(0.15, 0.28), spread=0.5, gravity=0.05, collide=True,
               size=[[0, 0.08], [1, 0.07]], size_var=0.35, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("faiscas", at=0, burst=12, sprite=SPARK, frames="random", blend="additive", shape=cone(60, 0.2),
               offset=(0.6, 0.1, 0), life=(4, 8), dir="away", speed=(0.18, 0.32), drag=0.85, gravity=0.04,
               size=[[0, 0.06], [1, 0.02]], color=[[0, "#ffffff"], [1, _glow(n)]], alpha=[[0, 1], [1, 0]])
    if n >= 2:
        f.particle("fiapos", at=0, burst=10 if n == 2 else 16, sprite=WISP, frames="random", blend="additive",
                   shape=ring(0.6), offset=(0, 0.2, 0), life=(10, 16), dir="out", speed=(0.06, 0.12), drag=0.88,
                   size=[[0, 0.15], [1, 0.4]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
                   alpha=smooth([[0, 0.6], [1, 0]]))
    f.camera_shake("tremor", at=(0, 6), intensity=[[0, 1.4], [1, 0]], range=[4, 12])
    f.sound("som_pouso", at=0, sound="oldstories:fx.champion_land", volume=1.0, pitch_var=0.06, source="hostile")
    return f


def sounds():
    def s(name, kind, gain, pt, en):
        return Sound(name, "champion_hazards", kind=kind, variants=3, gain_db=gain, subtitle=(pt, en))
    return [
        s("champion_line_scrape", "scrape", -8.0, "Aço risca a pedra", "Steel scrapes stone"),
        s("champion_line_scrape_short", "scrape_short", -8.0, "Aço risca a pedra", "Steel scrapes stone"),
        s("champion_line_tear", "tear", -3.0, "O corte rasga", "A cut tears"),
        s("champion_dash", "dash", -5.5, "Passo-relâmpago", "Lightning step"),
        s("champion_crescent", "crescent", -7.0, "Vento cortante", "Cutting wind"),
        s("champion_fissure", "fissure", -4.0, "O chão racha", "The ground splits"),
        s("champion_scar_hum", "scar_hum", -5.0, "Vidro vibra no ar", "Glass hums"),
        s("champion_shade_crescent", "shade_crescent", -7.0, "Onda de sombra", "Shade wave"),
        s("champion_shatter", "shatter", -7.0, "Vidro estilhaça", "Glass shatters"),
        s("champion_land", "land", -3.5, "Pouso pesado", "Heavy landing"),
    ]


_GROUND = "#5f8f3a"
_LINE_VIEW = {"yaw": 30, "pitch": 45, "ppb": 120, "center": (0.0, 0.1, 0.0)}
PREVIEW = {}
for _n in PHASES:
    PREVIEW[f"champion_line_risk_{_n}"] = {"seed": 5, "view": _LINE_VIEW, "ground": _GROUND}
    PREVIEW[f"champion_line_cut_{_n}"] = {"seed": 5, "view": _LINE_VIEW, "ground": _GROUND}
    PREVIEW[f"champion_dash_{_n}"] = {"seed": 5, "ground": _GROUND,
                                       "view": {"yaw": 25, "pitch": 25, "ppb": 40, "center": (0.0, 0.8, 0.0)},
                                       "motion": {"start": (-4.5, 0.0, 0.0), "velocity": (2.0, 0.0, 0.0), "ticks": 5}}
    PREVIEW[f"champion_crescent_{_n}"] = {"seed": 5, "ground": _GROUND,
                                          "view": {"yaw": 25, "pitch": 35, "ppb": 40, "center": (0.0, 0.8, 0.0)},
                                          "motion": {"start": (-5.0, 1.1, 0.0), "velocity": (0.7, 0.0, 0.0),
                                                     "ticks": 14}}
    PREVIEW[f"champion_land_{_n}"] = {"seed": 5, "ground": _GROUND,
                                      "view": {"yaw": 28, "pitch": 30, "ppb": 30, "center": (0.0, 0.4, 0.0)}}
PREVIEW["champion_crescent_end"] = {"seed": 5, "ground": _GROUND, "view": {"yaw": 30, "pitch": 20, "ppb": 70,
                                                                             "center": (0.4, 1.0, 0.0)}}
PREVIEW["champion_fissure"] = {"seed": 5, "ground": _GROUND, "view": {"yaw": 35, "pitch": 35, "ppb": 22,
                                                                        "center": (5.0, 0.3, 0.0)}}
PREVIEW["champion_fissure_crest"] = {"seed": 5, "ground": _GROUND,
                                     "view": {"yaw": 30, "pitch": 30, "ppb": 40, "center": (0.0, 0.4, 0.0)},
                                     "motion": {"start": (-4.0, 0.05, 0.0), "velocity": (0.5, 0.0, 0.0), "ticks": 18}}
PREVIEW["champion_scar"] = {"seed": 5, "view": {"yaw": 20, "pitch": 10, "ppb": 90, "center": (0.0, 0.0, 0.0)}}
PREVIEW["champion_scar_blast"] = {"seed": 5, "ground": _GROUND,
                                  "view": {"yaw": 25, "pitch": 15, "ppb": 50, "center": (0.0, 0.0, 0.0)}}
PREVIEW["champion_cross_burst"] = {"seed": 5, "ground": _GROUND,
                                   "view": {"yaw": 30, "pitch": 30, "ppb": 70, "center": (0.0, 0.6, 0.0)}}


# ================================================================================================== texturas


# o raio do decalque é FRAÇÃO do raio do efeito (0,6): 0,94 × 0,6 = 0,56 bloco, o trecho inteiro e a emenda
def _seam(s=32):
    """Emenda dos trechos: a textura cobre 1,2 bloco (tile 1 × raio 0,6) e os trechos estão a 1 bloco; nas pontas
    (|x| de 0,48 a 0,52 bloco) o alfa cai em rampa, e a rampa do vizinho sobe no mesmo lugar: a soma fica constante."""
    x = ((np.arange(s) + 0.5) / s - 0.5) * 1.2
    return np.clip((0.52 - np.abs(x)) / 0.04, 0, 1)


def risk_texture(s=32):
    """O risco do chão (mapa "forward": u na frente da linha). Constante em u: os trechos (um por bloco) se emendam
    sem costura; a variação fica só de través (v): borda macia, fenda mais escura e fina no centro."""
    v = (np.arange(s) + 0.5) / s
    d = np.abs(v - 0.5)
    a = np.clip(1 - d / 0.075, 0, 1) ** 0.7
    core = np.clip(1 - d / 0.025, 0, 1)
    seam = _seam(s)[None, :]
    a = a[:, None] * seam
    lum = ((0.7 + 0.3 * core) * np.clip(1 - d / 0.075, 0, 1) ** 0.7)[:, None] * seam
    return CS._rgba(np.dstack([lum] * 3), a)          # preto fora do risco: o passe somado não acende o quadrado


def scorch_texture(s=32):
    """A cicatriz queimada do rasgo e da cruz: faixa mais larga que o risco, com veio claro no meio; constante em u
    (emenda sem costura de um trecho para o outro)."""
    v = (np.arange(s) + 0.5) / s
    d = np.abs(v - 0.5)
    a = np.clip(1 - d / 0.15, 0, 1) ** 0.6
    core = np.clip(1 - d / 0.04, 0, 1)
    seam = _seam(s)[None, :]
    A = a[:, None] * seam
    lum = ((0.55 + 0.45 * core) * a)[:, None] * seam
    return CS._rgba(np.dstack([lum] * 3), A)


def scar_frames(n=3, s=16):
    """O risco de vidro no ar (somado): um traço diagonal com rachaduras saindo dele, núcleo claro."""
    rng = np.random.default_rng(91)
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    for k in range(n):
        a = np.zeros((s, s))
        ang = rng.uniform(0.6, 1.0)
        dx, dy = math.cos(ang), math.sin(ang)
        d = np.abs((x - s / 2) * dy - (y - s / 2) * dx)
        along = np.abs((x - s / 2) * dx + (y - s / 2) * dy)
        a = np.maximum(a, np.clip(1 - d / 0.9, 0, 1) * np.clip(1 - along / (s * 0.45), 0, 1))
        for _ in range(4):
            t0 = rng.uniform(-s * 0.3, s * 0.3)
            bx, by = s / 2 + dx * t0, s / 2 + dy * t0
            ba = ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.3)
            ex, ey = math.cos(ba), math.sin(ba)
            db = np.abs((x - bx) * ey - (y - by) * ex)
            ab = (x - bx) * ex + (y - by) * ey
            a = np.maximum(a, 0.7 * np.clip(1 - db / 0.6, 0, 1) * (ab > 0) * np.clip(1 - ab / rng.uniform(2.5, 4.5), 0, 1))
        rgb = np.dstack([a] * 3)
        out.append(CS._rgba(rgb, np.ones((s, s))))
    return out


def shard_frames(n=4, s=6):
    """Caco de vidro: triângulo pequeno com uma face clara."""
    rng = np.random.default_rng(97)
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    for k in range(n):
        p = rng.uniform(0.5, s - 0.5, (3, 2))
        def side(a, b):
            return (x - a[0]) * (b[1] - a[1]) - (y - a[1]) * (b[0] - a[0])
        s1, s2, s3 = side(p[0], p[1]), side(p[1], p[2]), side(p[2], p[0])
        inside = ((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))
        a = inside.astype(float)
        a[s // 2, s // 2] = 1
        light = 0.7 + 0.3 * (x / s)
        out.append(CS._rgba(np.dstack([light] * 3), a))
    return out


def textures():
    return {"scar_crack": scar_frames(), "glass_shard": shard_frames()}


def world_textures():
    return {"fx/line_risk": risk_texture(), "fx/line_scorch": scorch_texture()}


# ================================================================================================== nos mobs


def _snd(sid, volume=1.0, pitch=1.0):
    return {"sound": f"oldstories:fx.{sid}", "volume": volume, "pitch": pitch, "pitch_jitter": 0.05}


def _lines(move, risk, cut, burst=None, with_dash=True, dash_id=None):
    """Linha do passo: o risco (fim no corte), o rasgo trecho a trecho (ou a explosão da cruz), o raspar marcado na
    trava de cada passo, o sopro do passo (cue preso ao mob)."""
    marker = move.get("line_marker")
    if marker is not None:
        marker.pop("particle", None)
        marker["fx"] = risk
        marker["fx_spacing"] = CONST["segment"]
        marker["fx_ticks"] = CONST["risk_len"]
    heard = set()
    for lh in move.get("line_hits", []):
        lh.pop("particles", None)
        lh["fx"] = burst or cut
        lh["fx_spacing"] = CONST["segment"]
        lh["fx_delay"] = 0.0 if burst else CONST["cut_delay"]
        lh.pop("sound", None)
        if lh["tick"] not in heard:
            lh["sound"] = _snd("champion_line_tear", 1.0, 0.95 if burst is None else 0.8)
        heard.add(lh["tick"])
    dashes = ([move["dash"]] if "dash" in move else []) + move.get("dashes", [])
    sounds = [s for s in move.get("sounds", []) if str(s.get("sound", "")).startswith("oldstories:")]
    for d in dashes:
        sounds.append({"tick": d["lock_tick"], **_snd("champion_line_scrape", 0.8)})
    if sounds or "sounds" in move:
        move["sounds"] = sounds
    if with_dash:
        cues = move.setdefault("fx", [])
        for d in dashes:
            cues.append({"tick": d["start_tick"], "id": dash_id or "champion_dash_{phase}", "anchor": "mob",
                         "follow": True})


def apply_champion(data):
    moves = data["model"]["boss"]["moves"]
    for name in ("delayed_cut", "pillar_ricochet"):
        if name in moves:
            _lines(moves[name], "champion_line_risk_{phase}", "champion_line_cut_{phase}")
    if "cross_cut" in moves:
        _lines(moves["cross_cut"], "champion_line_risk_{phase}", None, burst="champion_cross_burst")
    for name, m in moves.items():
        #  no leque do Eco a segunda metade é a da sombra
        own = len(m.get("projectiles", [])) // 2 if name.endswith("_echo") else len(m.get("projectiles", []))
        for i, w in enumerate(m.get("projectiles", [])):
            w.pop("particles", None)
            w["fx"] = "champion_crescent_{phase}"
            w["end_fx"] = "champion_crescent_end"
            w["sound"] = _snd("champion_crescent" if i < own else "champion_shade_crescent", 1.0)
        for w in m.get("fissures", []):
            w.pop("particles", None)
            w["launch_fx"] = "champion_fissure"
            w["fx"] = "champion_fissure_crest"
            w["sound"] = _snd("champion_fissure", 1.4, 0.8)
        for sc in m.get("scars", []):
            sc["fx"] = "champion_scar"
            sc["blast_fx"] = "champion_scar_blast"
            assert sc.get("delay_ticks", 20) == CONST["scar_delay"], "a cicatriz tem 20 ticks de projeto"
        if "leap" in m:
            m["leap"]["land_fx"] = "champion_land_{phase}"
    return data


def apply_shade(data):
    """O mergulho da sombra usa a linha da fase 3 (escura e violeta) e o sopro de fumaça dela."""
    moves = data["model"]["boss"]["moves"]
    if "dive_cut" in moves:
        _lines(moves["dive_cut"], "champion_line_risk_3", "champion_line_cut_3", with_dash=False)
        for c in moves["dive_cut"].get("sounds", []):     # trava no tick 11, corte no 18: o risco curto cala antes
            if c["sound"].endswith(".champion_line_scrape"):
                c["sound"] += "_short"
    return data
