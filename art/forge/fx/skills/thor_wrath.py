"""Ira de Thor (`thor_wrath`), passo 7 da FORJA_EFEITOS_V2 (seção 10.3): uma tempestade presa numa área, com raios
que não param de cair, fogo onde eles tocam e a área estourando de luz.

Jogo (`skill()`): conjuração longa (2,5 s, interrompível) com o círculo mágico no chão mostrando a área exata
(telegrafia); depois, zona de raio 6,5 por 4 s: o estouro da chegada fere forte no tick 0 e a tempestade fere a cada
4 ticks (`oldstories:storm`, que acerta mesmo dentro da janela de invulnerabilidade), com 15% de chance de cegar por
3 s. Jogadores não são afetados (regra de afetar). Fora das barras de classe.

Visual (`fx()`), tudo das mesmas constantes, em quatro fases (lidas do GIF de referência do usuário):
1. `thor_wrath_telegraph` + `thor_wrath_cast` (conjuração): círculo mágico no chão (decalque que segue o relevo, duas
   texturas aditivas girando em sentidos opostos) com filetes de eletricidade correndo pelo anel; o conjurador acende
   aos poucos (luz que cresce, faíscas subindo em espiral, arcos nos pés) com um zumbido.
2. Chegada (zona, ticks 0..19): um raio grosso no centro, clarão branco e laranja que toma a área e a tela de quem
   está perto, tremor forte, estouro de trovão.
3. Tempestade (trecho que se repete enquanto a zona existe, 20..59): nuvem escura girando sobre a área (malha), com
   veias de luz por dentro; raios contínuos que tremem no lugar (refeitos a cada 2 ticks) e pulam de lugar a cada
   9; fogo, brasas e faíscas onde eles tocam, com uma luz em cada ponto; o chão da área aceso e chamuscado; luz
   somada no centro (a área "estoura"); tela escurecida nas bordas; tremor em pulsos; laços de estalos e de fogo,
   trovões rolando.
4. Cauda (60..79, depois que a zona some): o fogo cede, sobram arcos azuis curtos estalando no chão e se apagando.

Clarão: o QA mede transições fortes de luz; a tempestade passa do limite de propósito (é a fantasia da skill). Com
"reduzir clarões" (`/osfx claroes reduzir`) a tela de clarão some, as luzes ficam até 50% e nada pisca.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.skills.tornado import _periodic, _quant, _rgba, _shear
from forge.fx.v2 import Fx, column, disc, point, ring, smooth, spiral, strikes
from forge.sound import Sound

CONST = {
    "radius": 6.5,          # área de jogo = raio de projeto do visual (o original é 13x13 células)
    "cast": 50,             # conjuração: 2,5 s, com o círculo mágico
    "active": 80,           # tempestade: 4 s
    "recover": 20,
    "hit_every": 4,         # cadência do dano da tempestade (por alvo)
    "impact": 0,            # tick da chegada: dano forte, raio grosso, clarão, tremor (mesmo tick no dano e no visual)
    "cloud": 9.0,           # altura da nuvem (blocos): de onde os raios descem
    "bolt_life": 9,         # ticks de cada raio no mesmo lugar (o tremor pulsa no mesmo passo)
    # visual da zona: chegada (0..19), trecho que se repete enquanto a zona existe (20..59), cauda (60..79)
    "storm_from": 6,
    "zone_sustain": (20, 60),
    "zone_length": 80,
    "cast_tail": 10,        # o círculo e o brilho do conjurador somem em 0,5 s quando a conjuração acaba
    "circle_grow": 12,      # o círculo cresce e acende até aqui; daí até o fim da conjuração é o trecho em laço
    "glow_rise": 30,        # o conjurador acende até aqui; daí até o fim da conjuração é o trecho em laço
}

GLOW = "oldstories:fx_glow"
SPARK = "oldstories:veil_spark"
FLAME = "oldstories:thor_flame"
CIRCLE = "oldstories:thor_circle"
RUNES = "oldstories:thor_runes"
CLOUD = "oldstories:storm_cloud"
VEINS = "oldstories:storm_veins"
LIT = "oldstories:storm_ground"
SCORCH = "oldstories:storm_scorch"
VIGNETTE = "oldstories:screen_vignette"

BLUE = "#8fb8ff"
WHITE_HOT = "#f4f8ff"


# ================================================================================================== efeitos


def fx():
    return [zone(), telegraph(), cast()]


def zone():
    c = CONST
    r = c["radius"]
    a, b = c["zone_sustain"]
    end = c["zone_length"] - 1
    T = lambda tick: round(tick / end, 4)          # tick da zona -> tempo da camada que dura a zona inteira
    H = c["cloud"]
    s0 = c["storm_from"]
    imp = c["impact"]
    S = lambda tick: round((tick - s0) / (b - 1 - s0), 4)     # tick -> tempo das camadas da tempestade (s0..b-1)

    z = Fx("thor_wrath_zone", name="Ira de Thor", radius=r, length=c["zone_length"], sustain=(a, b))

    # ---- 2. chegada: raio grosso no centro, clarão, tremor, trovão
    z.bolt("raio_chegada", at=(imp, imp + 6), essential=True, mode="strike", count=1, life=7, refresh=1,
           pulse=[[0, 1], [0.5, 0.85], [1, 0.2]], reach=0.12, top={"height": H - 0.35, "spread": 0.1},
           segments=6, jitter=0.24, branch={"count": 5, "length": 0.28, "spread": 0.9, "width": 0.5},
           width=(0.2, 1.6), color=[[0, "#ffffff"], [1, "#ffd28a"]], core="#ffffff", flicker=0.15)
    z.light("clarao", at=(imp, imp + 16), size=smooth([[0, 6], [0.12, 26], [1, 12]]), offset=(0, 2.0, 0),
            depth=False,
            color=[[0, "#ffffff"], [0.35, "#ffe2b0"], [1, "#ff9a40"]], alpha=smooth([[0, 1], [0.3, 0.85], [1, 0]]))
    z.screen("clarao_tela", at=(imp, imp + 10), flash=True, range=(r + 1, r * 3.4),
             color=[[0, "#ffffff"], [0.4, "#ffe0b0"], [1, "#ff9a40"]], alpha=[[0, 0.85], [0.35, 0.45], [1, 0]])
    z.camera_shake("tremor_chegada", at=(imp, imp + 16), intensity=smooth([[0, 3.5], [0.4, 1.2], [1, 0]]),
                   range=(r + 1, r * 4.5), freq=8, roll=0.6)
    z.particle("estouro", at=imp, burst=70, essential=True, sprite=SPARK, frames="life", blend="additive",
               bright=True, shape=disc(r * 0.18), offset=(0, 0.3, 0), life=(8, 14), dir="out", speed=(0.35, 0.7),
               spread=0.06, drag=0.86, gravity=0.02, size=[[0, 0.2], [1, 0.06]],
               color=[[0, "#ffffff"], [0.5, "#ffd890"], [1, "#ff7a30"]], alpha=[[0, 1], [1, 0]])
    z.particle("poeira_chegada", at=imp, burst=40, sprite=GLOW, frames="random", shape=ring(r * 0.2),
               offset=(0, 0.2, 0), life=(18, 26), dir="out", speed=(0.12, 0.25), drag=0.9,
               size=[[0, 0.6], [1, 1.3]], color="#3a3430", alpha=[[0, 0.45], [1, 0]])
    z.sound("som_trovao", at=imp, sound="oldstories:fx.thor_crack", volume=1.6, pitch_var=0.04)
    z.sound("som_trovao_jogo", at=imp, sound="minecraft:entity.lightning_bolt.thunder", volume=1.2, pitch=0.85)
    z.sound("som_impacto_jogo", at=imp, sound="minecraft:entity.lightning_bolt.impact", volume=1.0, pitch=0.8)

    # ---- 3. tempestade: nuvem, raios contínuos, fogo onde tocam, chão aceso
    z.mesh("nuvem", at=(0, end), essential=True, form="disc", segments=36, rings=6, inner=0.0,
           radius=smooth([[0, 0.3], [T(10), 1.2], [T(b), 1.2], [T(b + 14), 0.8], [1, 0.5]]),
           offset=(0, H, 0), spin=0.045, texture=CLOUD, repeat=(3, 1), scroll=(0, 0.012), blend="translucent",
           depth=True, color="#3a3d4c", alpha=smooth([[0, 0], [T(8), 0.9], [T(b), 0.9], [1, 0]]), fade=(0.0, 0.4))
    z.mesh("nuvem_baixa", at=(0, end), form="disc", segments=32, rings=5, inner=0.0,
           radius=smooth([[0, 0.25], [T(12), 1.0], [T(b), 1.0], [T(b + 12), 0.6], [1, 0.4]]),
           offset=(0, H - 0.7, 0), spin=0.08, texture=CLOUD, repeat=(2, 1), scroll=(0, 0.02), blend="translucent",
           depth=True, color="#4a4d5e", alpha=smooth([[0, 0], [T(12), 0.55], [T(b), 0.55], [1, 0]]), fade=(0.0, 0.5))
    z.mesh("veias", at=(s0, end), form="disc", segments=32, rings=5, inner=0.0,
           radius=smooth([[0, 0.4], [0.2, 1.05], [0.75, 1.05], [1, 0.5]]), offset=(0, H - 0.8, 0), spin=0.06,
           texture=VEINS, repeat=(4, 2), scroll=(0.01, 0.03), blend="additive", color="#7f9cff",
           alpha=smooth([[0, 0], [0.1, 0.55], [0.72, 0.55], [1, 0]]), fade=(0.0, 0.5))
    z.bolt("raios", at=(s0, b - 1), essential=True, mode="strike", count=[[0, 2], [S(a), 5], [1, 5]],
           life=c["bolt_life"], refresh=2, pulse=[[0, 1], [0.35, 0.8], [0.6, 0.35], [0.78, 0], [1, 0]],
           reach=0.92, top={"height": H - 0.35, "spread": 0.8}, segments=5, jitter=0.3,
           branch={"count": 2.2, "length": 0.32, "spread": 0.85, "width": 0.55},
           width=(0.075, 0.65), color=[[0, "#b4ceff"], [1, BLUE]], core=WHITE_HOT, flicker=0.35)
    #  onde o raio toca: faíscas na hora, labareda que sobe, brasas que voam e caem, uma luz em cada ponto
    z.particle("faiscas", at=(s0, b - 1), rate=3, sprite=SPARK, frames="life", blend="additive", bright=True,
               shape=strikes(0.15), offset=(0, 0.1, 0), life=(5, 9), dir="out", speed=(0.18, 0.35), spread=0.08,
               drag=0.85, gravity=0.03, size=[[0, 0.14], [1, 0.05]],
               color=[[0, "#ffffff"], [1, "#9cc0ff"]], alpha=[[0, 1], [1, 0]])
    z.particle("labareda", at=(s0, b - 1), rate=2, essential=True, sprite=FLAME, frames="life", blend="additive",
               bright=True, shape=strikes(0.4), offset=(0, 0.05, 0), life=(12, 18), dir="up", speed=(0.03, 0.06),
               drag=0.93, gravity=-0.004, turbulence={"strength": 0.012, "scale": 1.2, "speed": 0.15},
               size=[[0, 0.3], [0.35, 0.55], [1, 0.25]], size_var=0.25,
               color=[[0, "#fff3c0"], [0.35, "#ffb040"], [1, "#b02810"]], alpha=[[0, 0.9], [0.6, 0.7], [1, 0]])
    z.particle("brasas", at=(s0, b - 1), rate=1.4, sprite=GLOW, frames="random", blend="additive", bright=True,
               shape=strikes(0.3), offset=(0, 0.15, 0), life=(22, 36), dir="up", speed=(0.12, 0.22), spread=0.07,
               drag=0.97, gravity=0.012, collide=True, size=[[0, 0.07], [1, 0.04]],
               color=[[0, "#ffd070"], [1, "#ff4a10"]], alpha=[[0, 1], [0.8, 0.8], [1, 0]])
    z.light("luz_toque", at=(s0, b - 1), anchor="strikes", size=5.5, offset=(0, 0.7, 0), depth=False,
            color="#ffd2a0", alpha=0.5, flicker=0.4)
    z.light("luz_nuvem", at=(s0, b - 1), anchor="roots", size=5.0, offset=(0, -1.3, 0), depth=False,
            color="#a8c4ff", alpha=0.55, flicker=0.35)
    z.light("superexposicao", at=(s0, end), size=smooth([[0, 10], [0.15, 22], [0.75, 22], [1, 12]]),
            offset=(0, 2.5, 0), depth=False, color=[[0, "#c8d4ff"], [0.5, "#ffd0a0"], [1, "#6f8cff"]],
            alpha=smooth([[0, 0], [0.1, 0.4], [0.72, 0.4], [1, 0]]), flicker=0.25)
    z.decal("chao", at=(0, end), essential=True, radius=smooth([[0, 0.15], [T(6), 1.0], [T(b), 1.0], [1, 0.9]]),
            edge={"noise": 0.1, "scale": 2.0, "soft": 0.6}, rim={"width": 1.0, "color": "#ff9a50"}, subdiv=2,
            passes=[{"texture": SCORCH, "tile": 3, "color": "#ffffff",
                     "alpha": smooth([[0, 0], [T(8), 0.55], [T(b + 10), 0.55], [1, 0]]), "rim": "fade"},
                    {"texture": LIT, "tile": 4, "scroll": (0.006, 0.004), "blend": "additive",
                     "color": [[0, "#ffe0b0"], [T(b), "#ffb066"], [1, "#6f8cff"]],
                     "alpha": smooth([[0, 0], [T(4), 0.9], [T(14), 0.5], [T(b), 0.5], [1, 0]]), "flicker": 0.35,
                     "rim": "tint"}])
    z.screen("escurece", at=(s0, end), texture=VIGNETTE, vignette=1.0, range=(r, r * 2.6), color="#0c1024",
             alpha=smooth([[0, 0], [0.12, 0.4], [0.72, 0.4], [1, 0]]))
    z.camera_shake("tremor_tempestade", at=(s0, b - 1), intensity=0.9, range=(r, r * 3.5), freq=9, roll=0.3,
                   pulse={"every": c["bolt_life"], "decay": 2.5, "floor": 0.25})
    z.sound("som_estalos", at=(s0, b - 1), loop=True, sound="oldstories:fx.thor_arcs", volume=1.0)
    z.sound("som_fogo", at=(s0 + 4, b - 1), loop=True, sound="oldstories:fx.thor_fire", volume=0.8)
    z.sound("som_raio", at=(s0, b - 1), every=c["bolt_life"], sound="oldstories:fx.thor_strike", volume=0.9,
            pitch_var=0.15, offset=(0, 1, 0))
    z.sound("som_rolando", at=(a, b - 1), every=20, sound="oldstories:fx.thor_roll", volume=0.9, pitch_var=0.1,
            offset=(0, H * 0.6, 0))

    # ---- 4. cauda: arcos azuis estalando no chão e se apagando, as últimas brasas
    z.bolt("arcos_cauda", at=(b, b + 16), mode="arc", count=[[0, 5], [0.6, 3], [1, 0]], life=5, refresh=1,
           pulse=[[0, 1], [0.5, 0.6], [1, 0]], reach=0.85, length=(0.8, 2.2), bow=0.5, segments=4, jitter=0.32,
           width=(0.045, 0.32), color="#6f9cff", core="#e0ecff", flicker=0.5, alpha=smooth([[0, 1], [1, 0.3]]))
    z.particle("brasas_cauda", at=(b, b + 14), rate=[[0, 6], [1, 0]], sprite=GLOW, frames="random",
               blend="additive", bright=True, shape=disc(r * 0.85), offset=(0, 0.1, 0), life=(14, 24), dir="up",
               speed=(0.02, 0.06), gravity=-0.002, size=[[0, 0.06], [1, 0.03]],
               color=[[0, "#ffb050"], [1, "#a02008"]], alpha=[[0, 0.9], [1, 0]])
    z.particle("fumaca", at=(b, b + 12), rate=[[0, 3], [1, 0]], sprite=GLOW, frames="random", shape=disc(r * 0.8),
               offset=(0, 0.4, 0), life=(28, 40), dir="up", speed=(0.02, 0.05), drag=0.96,
               size=[[0, 0.7], [1, 1.6]], color="#2c2a2c", alpha=smooth([[0, 0], [0.2, 0.35], [1, 0]]))
    z.sound("som_cauda", at=b, sound="oldstories:fx.thor_tail", volume=0.8, pitch_var=0.05)
    return z


def telegraph():
    """Círculo mágico no chão durante a conjuração: a área exata (a telegrafia é uma zona: some se a conjuração for
    interrompida; quando ela acaba, o círculo se apaga em `cast_tail` ticks)."""
    c = CONST
    r = c["radius"]
    n = c["cast"]
    g = c["circle_grow"]
    t = Fx("thor_wrath_telegraph", name="Ira de Thor: círculo", radius=r, length=n + c["cast_tail"],
           sustain=(g, n), hold=0)
    T = lambda tick: round(tick / (n + c["cast_tail"] - 1), 4)
    t.decal("circulo", at=(0, n + c["cast_tail"] - 1), essential=True,
            radius=smooth([[0, 0.2], [T(8), 1.02], [1, 1.02]]), edge={"noise": 0.0, "soft": 0.15},
            rim={"width": 0.2, "color": "#ffffff"}, subdiv=4,
            passes=[{"texture": CIRCLE, "map": "local", "tile": 1.0, "spin": 0.012, "blend": "additive",
                     "color": [[0, "#5f8cff"], [T(g), "#b8d0ff"], [T(n), "#b8d0ff"], [1, "#ffffff"]],
                     "alpha": smooth([[0, 0], [T(g), 0.95], [T(n), 0.95], [1, 0]])},
                    {"texture": RUNES, "map": "local", "tile": 1.0, "spin": -0.03, "blend": "additive",
                     "color": "#9cc0ff", "alpha": smooth([[0, 0], [T(g), 0.85], [T(n), 0.85], [1, 0]]),
                     "flicker": 0.15}])
    t.bolt("filetes", at=(4, n - 1), essential=True, mode="ring", count=[[0, 1], [round((g - 4) / (n - 5), 4), 4],
           [1, 4]], life=6, refresh=1,
           pulse=[[0, 1], [0.7, 0.8], [1, 0]], reach=0.95, length=(35, 80), bow=0.12, segments=3, jitter=0.25,
           width=(0.035, 0.26), color=BLUE, core="#e8f0ff", flicker=0.4)
    t.particle("faiscas_anel", at=(0, n - 1), rate=[[0, 2], [round(g / (n - 1), 4), 6], [1, 6]], sprite=SPARK, frames="life", blend="additive",
               bright=True, shape=ring(r * 0.95), offset=(0, 0.1, 0), life=(6, 11), dir="up", speed=(0.02, 0.06),
               drag=0.9, size=[[0, 0.1], [1, 0.04]], color=[[0, "#ffffff"], [1, BLUE]], alpha=[[0, 1], [1, 0]])
    t.particle("sobe_dentro", at=(g, n - 1), rate=3, sprite=GLOW, frames="random", blend="additive", bright=True,
               shape=disc(r * 0.9), offset=(0, 0.1, 0), life=(16, 24), dir="up", speed=(0.03, 0.07),
               size=[[0, 0.05], [1, 0.03]], color=BLUE, alpha=smooth([[0, 0], [0.3, 0.8], [1, 0]]))
    return t


def cast():
    """No conjurador (preso a ele): a luz que sobe aos poucos, faíscas em espiral, arcos nos pés, zumbido."""
    c = CONST
    n = c["cast"]
    k = n + c["cast_tail"] - 1
    T = lambda tick: round(tick / k, 4)
    rise = c["glow_rise"]
    #  segurado até o servidor soltar (fim da conjuração: saída) ou parar (interrompida: some); "hold" é a reserva
    #  se o pacote não chegar, e o tempo que o /osfx play e a prévia seguram
    f = Fx("thor_wrath_cast", name="Ira de Thor: conjuração", radius=1.0, length=k + 1, sustain=(rise, n), hold=40)
    f.light("acende", at=(0, k), offset=(0, 1.1, 0), size=smooth([[0, 0.6], [T(rise), 3.4], [T(n), 3.6], [1, 1.0]]),
            color=[[0, "#6f8cff"], [T(rise), "#e8f0ff"], [T(n), "#f0f4ff"], [1, "#ffffff"]],
            alpha=smooth([[0, 0], [T(rise), 0.85], [T(n), 0.9], [1, 0]]), flicker=0.2)
    f.particle("espiral", at=(0, n - 1), rate=[[0, 1], [round(rise / (n - 1), 4), 6], [1, 6]], essential=True, sprite=SPARK, frames="life", blend="additive",
               bright=True, shape=column(0.7, 0.2), offset=(0, 0.1, 0), life=(14, 20),
               vortex={"spin": 0.25, "pull": 0.02, "lift": 0.11}, size=[[0, 0.1], [1, 0.04]],
               color=[[0, BLUE], [1, "#ffffff"]], alpha=[[0, 0], [0.2, 1], [1, 0]])
    f.bolt("arcos_pes", at=(10, n - 1), mode="arc", count=[[0, 0], [0.3, 1], [round((rise - 10) / (n - 11), 4), 3],
           [1, 3]], life=4, refresh=1,
           pulse=[[0, 1], [1, 0.2]], reach=0.7, length=(0.4, 0.9), bow=0.35, segments=3, jitter=0.3,
           width=(0.025, 0.2), color=BLUE, core="#e8f0ff", flicker=0.5)
    f.particle("solta", at=n, burst=24, sprite=SPARK, frames="life", blend="additive", bright=True,
               shape=point(), offset=(0, 1.1, 0), life=(6, 10), dir="up", speed=(0.25, 0.45), spread=0.12,
               size=[[0, 0.14], [1, 0.05]], color="#ffffff", alpha=[[0, 1], [1, 0]])
    f.sound("som_carga", at=0, sound="oldstories:fx.thor_charge", volume=0.8)
    f.sound("som_zumbido", at=(0, n - 1), loop=True, sound="oldstories:fx.thor_hum", volume=0.9)
    return f


def skill():
    c = CONST
    storm = {"phase": "active", "every": c["hit_every"], "type": "damage", "shape": "zone",
             "amount": {"base": 3, "per": {"int": 0.7}}, "element": "wind", "damage_type": "oldstories:storm",
             "hit_interval": c["hit_every"],
             "status": {"id": "minecraft:blindness", "chance": 0.15, "ticks": 60}}
    return {
        "name": "Ira de Thor",
        "icon": "minecraft:lightning_rod",
        "cast_style": "oldstories:raise",
        "cost": {"mana": 90},
        "cooldown_ticks": 200,
        "target": {"type": "ground", "range": 18, "radius": c["radius"]},
        "telegraph": {"fx": "oldstories:thor_wrath_telegraph"},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True, "fx": "oldstories:thor_wrath_cast", "on": "caster"},
            "active": {"ticks": c["active"], "zone": "oldstories:thor_wrath_zone"},
            "recover": {"ticks": c["recover"]},
        },
        "events": [
            #  a chegada: o raio grosso cai no tick c["impact"] do visual da zona
            {"phase": "active", "tick": c["impact"], "type": "damage", "shape": "zone",
             "amount": {"base": 8, "per": {"int": 1.5}}, "element": "wind", "damage_type": "oldstories:storm",
             "hit_interval": 1},
            #  a tempestade: a partir do primeiro intervalo depois da chegada
            dict(storm, tick=c["impact"] + c["hit_every"]),
        ],
    }


def sounds():
    return [
        Sound("thor_charge", "magic_shimmer", kind="burst", variants=2, brightness=0.8,
              subtitle=("Carga elétrica", "Electric charge gathers")),
        Sound("thor_hum", "electric_hum", kind="loop", variants=1, seconds=4.0, freq=70.0, harsh=0.45,
              subtitle=("Zumbido elétrico", "Electric hum")),
        Sound("thor_crack", "thunder_crack", kind="near", variants=3, distance=0.15,
              subtitle=("Trovão estoura", "Thunder cracks")),
        Sound("thor_roll", "thunder_roll", kind="roll", variants=3, distance=0.5,
              subtitle=("Trovão rola", "Thunder rolls")),
        Sound("thor_arcs", "electric_arc", kind="loop", variants=1, seconds=4.0, intensity=1.2,
              subtitle=("Arcos elétricos estalam", "Electric arcs crackle")),
        Sound("thor_strike", "electric_arc", kind="strike", variants=4, gain_db=2.2,
              subtitle=("Raio cai", "Lightning strikes")),
        Sound("thor_fire", "fire_roar", kind="loop", variants=1, seconds=4.0, size=1.2,
              subtitle=("Fogo ruge", "Fire roars")),
        Sound("thor_tail", "electric_arc", kind="burst", variants=2, intensity=0.7,
              subtitle=("Arcos se apagam", "Arcs fizzle out")),
    ]


PREVIEW = {
    "thor_wrath_zone": {"seed": 5, "view": {"height": 4.4, "pitch": 14, "ppb": 18}, "area": CONST["radius"],
                        "ground": "#6d6152"},
    "thor_wrath_telegraph": {"seed": 5, "view": {"height": 0.5, "pitch": 42, "ppb": 20}, "area": CONST["radius"],
                             "ground": "#6d6152"},
    "thor_wrath_cast": {"seed": 5, "view": {"height": 1.0, "pitch": 14, "ppb": 60}},
}


# ================================================================================================== texturas


def _polar(n):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    dx, dy = (x - n / 2) / (n / 2), (y - n / 2) / (n / 2)
    return np.hypot(dx, dy), np.arctan2(dy, dx)


def _line_ring(d, r, w):
    """Anel fino de raio r (fração) e meia largura w, com borda macia de um texel."""
    return np.clip(1 - np.abs(d - r) / w, 0, 1)


def thor_circle(n=256):
    """Círculo mágico (aditivo: branco no preto; a cor vem da camada): três anéis, uma estrela de oito pontas feita
    de dois quadrados girados, marcas radiais em volta e um anel interno com dentes. Desenhado em resolução dupla e
    reduzido (linhas limpas)."""
    s = n * 2
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    c = s / 2
    R = s / 2

    def circle(fr, width):
        rr = R * fr
        d.ellipse((c - rr, c - rr, c + rr, c + rr), outline=255, width=width)

    circle(0.95, 5)
    circle(0.88, 3)
    circle(0.56, 4)
    circle(0.18, 3)
    for k in range(48):                                    # marcas entre os dois anéis de fora
        a = k / 48 * math.tau
        r0, r1 = (0.885, 0.945) if k % 4 else (0.84, 0.95)
        d.line((c + math.cos(a) * R * r0, c + math.sin(a) * R * r0, c + math.cos(a) * R * r1,
                c + math.sin(a) * R * r1), fill=255, width=3 if k % 4 else 5)
    for rot in (0, math.pi / 4):                           # estrela de oito pontas: dois quadrados
        pts = [(c + math.cos(rot + k * math.pi / 2) * R * 0.86, c + math.sin(rot + k * math.pi / 2) * R * 0.86)
               for k in range(4)]
        d.line(pts + pts[:1], fill=255, width=4)
    for k in range(8):                                     # raios do centro às pontas da estrela de dentro
        a = k / 8 * math.tau + math.pi / 8
        d.line((c + math.cos(a) * R * 0.18, c + math.sin(a) * R * 0.18, c + math.cos(a) * R * 0.56,
                c + math.sin(a) * R * 0.56), fill=200, width=3)
    for k in range(24):                                    # dentes no anel do meio
        a = k / 24 * math.tau
        p = [(c + math.cos(a - 0.05) * R * 0.56, c + math.sin(a - 0.05) * R * 0.56),
             (c + math.cos(a) * R * 0.62, c + math.sin(a) * R * 0.62),
             (c + math.cos(a + 0.05) * R * 0.56, c + math.sin(a + 0.05) * R * 0.56)]
        d.polygon(p, fill=255)
    img = img.resize((n, n), Image.LANCZOS)
    v = np.asarray(img, np.float32) / 255.0
    dist, _ = _polar(n)
    v = np.maximum(v, 0.18 * np.clip(1 - np.abs(dist - 0.92) / 0.05, 0, 1))      # brilho suave no aro
    v = np.where(dist > 0.99, 0, v)
    return _additive(v)


def thor_runes(n=256, seed=71):
    """Anel de runas (gira ao contrário do círculo): glifos retos e angulosos inventados, em faixa entre 0,64 e 0,8 do
    raio, separados por pontos."""
    rng = np.random.default_rng(seed)
    s = n * 2
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    c = s / 2
    R = s / 2
    count = 22
    for k in range(count):
        a0 = k / count * math.tau
        span = math.tau / count * 0.62

        def P(fa, fr):
            a = a0 + span * fa
            return (c + math.cos(a) * R * fr, c + math.sin(a) * R * fr)

        strokes = rng.integers(2, 5)
        d.line((P(0.5, 0.65), P(0.5, 0.79)), fill=255, width=4)           # haste
        for _ in range(strokes):
            f0, f1 = rng.uniform(0.0, 1.0, 2)
            r0, r1 = rng.choice([0.65, 0.7, 0.74, 0.79], 2, replace=False)
            d.line((P(f0, r0), P(f1, r1)), fill=255, width=3)
        dot = P(1.25, 0.72)
        d.ellipse((dot[0] - 4, dot[1] - 4, dot[0] + 4, dot[1] + 4), fill=255)
    img = img.resize((n, n), Image.LANCZOS)
    v = np.asarray(img, np.float32) / 255.0
    dist, _ = _polar(n)
    v = np.maximum(v, 0.9 * _line_ring(dist, 0.62, 0.008) + 0.9 * _line_ring(dist, 0.815, 0.008))
    return _additive(np.where(dist > 0.99, 0, v))


def _additive(v):
    """Textura de soma: o brilho no RGB (preto = nada), alfa cheio."""
    rgb = np.dstack([v * 255] * 3)
    return _rgba(rgb, np.ones_like(v))


def storm_cloud(w=64, h=64, seed=72):
    """Nuvem de tempestade em volta (u) e do centro para fora (v): massas largas e escuras, rasgadas em espiral, com
    buracos. A cor (cinza azulado escuro) vem da camada."""
    rng = np.random.default_rng(seed)
    n = 0.55 * _periodic(w, h, 3, 3, rng) + 0.3 * _periodic(w, h, 6, 6, rng) + 0.15 * _periodic(w, h, 12, 10, rng)
    n = (n - n.min()) / (n.max() - n.min())
    n = _shear(n, 1.0)
    a = np.clip((n - 0.18) / 0.55, 0, 1) ** 0.8
    a = _quant(a, 6) * 0.95
    shade = 150 + 105 * _quant(_shear(_periodic(w, h, 4, 4, rng), 1.0), 4)
    return _rgba(np.dstack([shade, shade, shade * 1.05]), a)


def storm_veins(w=64, h=64, seed=73):
    """Veias de luz dentro da nuvem (aditiva): fios finos e quebrados, que emendam nos dois sentidos."""
    rng = np.random.default_rng(seed)
    n = _periodic(w, h, 5, 5, rng) + 0.5 * _periodic(w, h, 11, 11, rng)
    n = (n - n.min()) / (n.max() - n.min())
    vein = np.clip(1 - np.abs(n - 0.5) / 0.035, 0, 1)
    gate = np.clip((_periodic(w, h, 3, 3, rng) - 0.45) / 0.2, 0, 1)
    return _additive(_quant(vein * gate, 5))


def storm_ground(w=64, h=64, seed=74):
    """Chão aceso (aditivo, repete pelo mundo): rachaduras de luz e manchas de brasa, preto no resto."""
    rng = np.random.default_rng(seed)
    n = _periodic(w, h, 4, 4, rng) + 0.6 * _periodic(w, h, 9, 9, rng)
    n = (n - n.min()) / (n.max() - n.min())
    crack = np.clip(1 - np.abs(n - 0.5) / 0.05, 0, 1) ** 1.3
    glow = np.clip((_periodic(w, h, 3, 3, rng) - 0.35) / 0.5, 0, 1) * 0.45
    return _additive(_quant(np.clip(crack * 0.9 + glow, 0, 1), 6))


def storm_scorch(w=32, h=32, seed=75):
    """Chamuscado (translúcido, repete pelo mundo): manchas escuras de queimado com borda irregular."""
    rng = np.random.default_rng(seed)
    n = 0.6 * _periodic(w, h, 3, 3, rng) + 0.4 * _periodic(w, h, 7, 7, rng)
    n = (n - n.min()) / (n.max() - n.min())
    a = _quant(np.clip((n - 0.3) / 0.5, 0, 1), 4) * 0.85
    shade = 26 + 22 * _quant(_periodic(w, h, 5, 5, rng), 3)
    return _rgba(np.dstack([shade * 1.1, shade * 0.95, shade * 0.85]), a)


def flame_frames(s=16, seed=76):
    """Labareda (6 quadros pela vida): língua de fogo que nasce baixa, cresce, se divide em duas e se apaga. Branca
    (a cor vem da camada); o alfa tem o núcleo cheio e a borda quantizada."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    shapes = [(0.45, 0.32, 0.0), (0.7, 0.36, 0.0), (0.85, 0.34, 0.05), (0.9, 0.3, 0.18), (0.75, 0.24, 0.25),
              (0.5, 0.16, 0.3)]
    for i, (height, width, split) in enumerate(shapes):
        a = np.zeros((s, s))
        for side in ((-1, 1) if split else (0,)):
            cx = s / 2 + side * split * s
            h = height * s
            base = s - 1.5
            t = np.clip((base - y) / h, 0, 1)                  # 0 na base, 1 na ponta
            half = width * s * (1 - t) ** 0.7 * (0.7 + 0.3 * np.sin(t * 3.0))
            sway = math.sin(i * 1.3 + side) * 1.2 * t
            inside = np.clip(1 - np.abs(x - cx - sway) / np.maximum(half, 0.3), 0, 1)
            inside = np.where((y <= base) & (y >= base - h), inside, 0)
            a = np.maximum(a, inside)
        a = a + rng.uniform(-0.08, 0.08, a.shape) * (a > 0)
        a = _quant(np.clip(a * 1.4, 0, 1), 4)
        v = np.clip(0.75 + 0.25 * a, 0, 1) * 255
        out.append(_rgba(np.dstack([v, v, v]), a))
    return out


def textures():
    return {"thor_flame": flame_frames()}


def world_textures():
    return {"fx/thor_circle": thor_circle(), "fx/thor_runes": thor_runes(), "fx/storm_cloud": storm_cloud(),
            "fx/storm_veins": storm_veins(), "fx/storm_ground": storm_ground(), "fx/storm_scorch": storm_scorch()}
