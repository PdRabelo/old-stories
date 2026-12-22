"""Investida (`warrior_charge`), a primeira skill ativa do Guerreiro (docs/CLASSE_GUERREIRO.md §4; ficha em
`art/forge/fichas/skill_warrior_charge.md`): abaixa o corpo, dispara em linha reta e descarrega a arma no fim.

Peso em movimento: aço, poeira e faísca, nenhuma cor de magia (G5). Frente = +X.
- `warrior_charge_start` (nos pés, no arranque): o chão estoura para trás.
- `warrior_charge_run` (preso ao jogador na corrida): dois fios de poeira baixa e riscos de vento nos ombros.
- `warrior_charge_run_drag`: o mesmo, com a lâmina do espadão riscando o chão.
- `warrior_charge_stop` (nos pés, na freada): a poeira alcança o jogador e passa por ele em leque; sulcos no chão.
- `warrior_charge_shield` (no peito do alvo): a pancada do escudo.
- `warrior_charge_cross` (no alvo): os dois riscos cruzados das adagas duplas.
- `warrior_charge_hit_greatsword`, `_mace`: o acerto dessas duas (o pesado delas ergue o chão, aqui não cabe).
O acerto das outras armas é o do pesado dela (`melee_heavy_<família>`).
Prévia com o jogador: `python -m forge.melee.investida`.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, smooth, sphere
from forge.sound import Sound

CONST = {
    "start": 2,             # ticks do arranque, antes de andar
    "speed": 0.9,           # blocos por tick
    "distance": 5.0,        # rank 1
    "distances": [5, 5.5, 6, 6.5, 7],
    "power": [150, 170, 190, 210, 230],          # % do golpe da arma
    "stamina": [20, 20, 22, 22, 24],
    "cooldown": [160, 150, 140, 130, 120],
    "gap": 1.0,             # blocos de folga até o mob em que para
    "behind": 2.0,          # adagas duplas: blocos depois do mob atravessado
    "path_width": 1.5,      # espadão: a largura que a lâmina varre na corrida
    "strike_delay": 1,      # da freada ao golpe
    "recover": 8,
    "skid": 40,             # sulcos no chão
}
HOLD = 40                   # o servidor solta a corrida na chegada; isto é só o teto (a do rank 5 é mais longa)
CONST["run"] = int(np.ceil(CONST["distance"] / CONST["speed"]))      # 6 ticks no rank 1

DUST = "oldstories:dust_puff"
CHIP = "oldstories:stone_chip"
SPARK = "oldstories:steel_spark"
SKID = "oldstories:skid_marks"
SLASH = ("oldstories:cross_slash_0", "oldstories:cross_slash_1")

HOT, WARM, COOL = "#fff1d6", "#ffb35a", "#b0502a"
DUST_ALPHA = smooth([[0, 0.0], [0.1, 0.9], [0.5, 0.55], [1, 0]])


def fx():
    return [start(), run(False), run(True), stop(), shield(), cross(), heavy_hit("greatsword"), heavy_hit("mace")]


def _step(f, name, at, volume, pitch):
    """O passo do bloco pisado, como o do jogo, mais alto e um pouco mais grave (corrida com peso). O usuário reprovou
    os passos sintetizados: "não parecem passos"."""
    for i, tom in enumerate((1.0, 0.86)):           # dois passos do bloco juntos: a sola e o peso
        f.sound(f"{name}_{i}", at=at, sound="minecraft:block.grass.step", surface="step", volume=volume,
                pitch=round(pitch * tom, 2), pitch_var=0.06, source="player")


def start():
    f = Fx("warrior_charge_start", name="Investida: arranque", radius=1.0, length=3)
    f.particle("leque", at=(0, 1), rate=20, essential=True, sprite=DUST, frames="random",
               shape=cone(38, 0.35, yaw=180), offset=(-0.15, 0.22, 0), life=(9, 16), dir="away",
               speed=(0.12, 0.32), drag=0.84, gravity=-0.002, collide=True, size=[[0, 0.17], [1, 0.5]], size_var=0.35,
               color="#ffffff", ground_tint=0.85, alpha=DUST_ALPHA)
    f.particle("torroes", at=0, burst=16, sprite=CHIP, frames="random", shape=cone(30, 0.2, yaw=180),
               offset=(-0.1, 0.25, 0), life=(10, 17), dir="away", speed=(0.14, 0.3), gravity=0.045, drag=0.96,
               collide=True, size=[[0, 0.07], [1, 0.06]], size_var=0.4, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    _step(f, "som_pe", 0, 1.0, 0.8)
    f.sound("som_torrao", at=0, sound="minecraft:block.grass.break", surface="break", volume=0.35, pitch=0.8,
            pitch_var=0.06, source="player")
    return f


def run(drag):
    ident = "warrior_charge_run" + ("_drag" if drag else "")
    f = Fx(ident, name="Investida: corrida" + (" (espadão)" if drag else ""), radius=1.0, length=6, sustain=(0, 3),
           hold=HOLD)
    for lado, z in (("esq", -0.24), ("dir", 0.24)):
        f.particle(f"fio_{lado}", at=(0, 2), rate=7, essential=True, along_path=True, sprite=DUST, frames="random",
                   shape=sphere(0.07), offset=(-0.25, 0.1, z), life=(10, 17), dir="up", speed=(0.004, 0.02),
                   spread=0.02, inherit=0.08, drag=0.88, size=[[0, 0.12], [1, 0.36]], size_var=0.35, color="#ffffff",
                   ground_tint=0.85, alpha=DUST_ALPHA)
        f.ribbon(f"vento_{lado}", at=(0, 2), age=3.0, max_length=2.2, min_step=0.1, offset=(-0.35, 1.25, z * 1.5),
                 width=smooth([[0, 0.015], [0.3, 0.045], [1, 0.01]]), color="#e9e4da",
                 alpha=smooth([[0, 0.0], [0.2, 0.4], [1, 0]]), texture="oldstories:thrust_streak", uv_length=1.6)
    f.particle("torroes", at=(0, 2), rate=1.5, along_path=True, sprite=CHIP, frames="random", shape=sphere(0.15),
               offset=(-0.2, 0.12, 0), life=(8, 13), dir="up", speed=(0.08, 0.16), spread=0.06, gravity=0.045,
               collide=True, size=[[0, 0.055], [1, 0.05]], size_var=0.4, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    _step(f, "som_passo", 0, 0.8, 0.9)              # o laço tem 3 ticks, uma passada da animação: um passo por volta
    if drag:
        f.particle("faiscas", at=(0, 2), rate=9, essential=True, along_path=True, sprite=SPARK, frames="random",
                   blend="additive", shape=cone(32, 0.1, yaw=180), offset=(-1.0, 0.1, 0.45), life=(5, 10),
                   dir="away", speed=(0.08, 0.22), spread=0.05, gravity=0.03, drag=0.9, collide=True,
                   size=[[0, 0.06], [1, 0.025]], size_var=0.35, color=[[0, HOT], [0.5, WARM], [1, COOL]],
                   alpha=[[0, 1], [0.7, 0.9], [1, 0]])
        f.sound("som_lamina", at=0, sound="oldstories:fx.warrior_charge_drag", volume=0.35, pitch_var=0.05,
                source="player")
    return f


def stop():
    end = CONST["skid"] - 1
    f = Fx("warrior_charge_stop", name="Investida: freada", radius=1.0, length=CONST["skid"])
    f.particle("onda", at=(0, 1), rate=30, essential=True, sprite=DUST, frames="random", shape=cone(30, 0.7),
               offset=(-1.0, 0.25, 0), life=(10, 18), dir="away", speed=(0.36, 0.78), drag=0.85, gravity=-0.002,
               collide=True, size=[[0, 0.18], [1, 0.62]], size_var=0.35, color="#ffffff", ground_tint=0.85,
               alpha=DUST_ALPHA)
    f.particle("torroes", at=0, burst=14, sprite=CHIP, frames="random", shape=cone(40, 0.2), offset=(0.15, 0.2, 0),
               life=(10, 18), dir="away", speed=(0.12, 0.26), gravity=0.045, drag=0.96, collide=True,
               size=[[0, 0.065], [1, 0.055]], size_var=0.4, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("assenta", at=(2, 7), rate=2, sprite=DUST, frames="random", shape=disc(0.9), offset=(0.3, 0.12, 0),
               life=(12, 20), dir="up", speed=(0.003, 0.012), drag=0.92, size=[[0, 0.15], [1, 0.36]], size_var=0.3,
               color="#ffffff", ground_tint=0.85, alpha=smooth([[0, 0], [0.25, 0.3], [1, 0]]))
    f.decal("sulcos", at=(0, end), search=2, lift=0.012, subdiv=4, radius=1.15,
            edge={"noise": 0.05, "scale": 1.0, "soft": 0.12},
            passes=[{"texture": SKID, "map": "forward", "tile": 1.15, "color": "#ffffff",
                     "alpha": smooth([[0, 0.75], [0.6, 0.6], [1, 0]])}])
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 0.7], [1, 0]], range=(3, 8), freq=9, roll=0.3)
    _step(f, "som_pe", 0, 1.0, 0.75)
    f.sound("som_freada", at=0, sound="oldstories:fx.warrior_charge_stop", volume=0.35, pitch_var=0.05,
            source="player")
    return f


def shield():
    f = Fx("warrior_charge_shield", name="Investida: escudada", radius=0.8, length=4)
    f.particle("faiscas", at=0, burst=22, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=cone(75, 0.15), life=(5, 9), dir="away", speed=(0.14, 0.32), spread=0.04, drag=0.87, gravity=0.04,
               collide=True, size=[[0, 0.07], [1, 0.03]], size_var=0.3, color=[[0, HOT], [0.5, WARM], [1, COOL]],
               alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("ar", at=0, burst=16, essential=True, sprite=DUST, frames="random", shape=sphere(0.25), life=(5, 9),
               dir="away", speed=(0.12, 0.2), drag=0.8, size=[[0, 0.1], [1, 0.3]], size_var=0.3, color="#efe9de",
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.light("luz", at=(0, 1), size=[[0, 1.6], [1, 0.8]], color=HOT, alpha=[[0, 0.4], [1, 0]])
    f.camera_shake("tremor", at=(0, 5), intensity=[[0, 1.4], [1, 0]], range=(3, 8), freq=8, roll=0.4)
    f.sound("som_escudo", at=0, sound="oldstories:fx.warrior_charge_shield", volume=1.0, pitch_var=0.05,
            source="player")
    f.sound("som_aro", at=0, sound="minecraft:item.shield.block", volume=0.6, pitch=0.8, pitch_var=0.05,
            source="player")
    return f


def heavy_hit(family):
    """O acerto do espadão e da maça: o pesado deles ergue o chão (é o golpe de cima), e aqui ninguém bate no chão."""
    from forge.melee import sons
    leve = {"greatsword": "melee_hit_greatsword", "mace": "melee_hit_blunt"}[family]
    f = Fx(f"warrior_charge_hit_{family}", name="Investida: acerto " + {"greatsword": "do espadão",
                                                                        "mace": "da maça"}[family], radius=0.8, length=6)
    f.particle("faiscas", at=0, burst=24, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=cone(65, 0.12), life=(5, 9), dir="away", speed=(0.16, 0.36), spread=0.05, drag=0.87, gravity=0.04,
               collide=True, size=[[0, 0.075], [1, 0.03]], size_var=0.3, color=[[0, HOT], [0.5, WARM], [1, COOL]],
               alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("ar", at=0, burst=10, sprite=DUST, frames="random", shape=sphere(0.2), life=(5, 8), dir="away",
               speed=(0.1, 0.18), drag=0.8, size=[[0, 0.1], [1, 0.28]], size_var=0.3, color="#efe9de",
               alpha=smooth([[0, 0.5], [1, 0]]))
    f.light("luz", at=(0, 1), size=[[0, 1.7], [1, 0.9]], color=HOT, alpha=[[0, 0.4], [1, 0]])
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.2], [1, 0]], range=(3, 7), freq=9, roll=0.3)
    _, som, vol = sons.ACERTO[leve]
    f.sound("som_acerto", at=0, sound=som.id, volume=round(vol * sons.RECUO_B, 2), pitch=0.92, pitch_var=0.05,
            source="player")
    for i, (evento, v, tom) in enumerate(sons.GRAVADO[leve]):
        f.sound(f"som_acerto_{i + 1}", at=0, sound="minecraft:" + evento, volume=v, pitch=round(tom * 0.92, 2),
                pitch_var=0.05, source="player")
    return f


def cross():
    """Dois riscos finos que ficam no ar sobre o mob; o segundo um tick depois do primeiro."""
    f = Fx("warrior_charge_cross", name="Investida: corte cruzado", radius=0.8, length=12)
    for i, tex in enumerate(SLASH):
        f.light(f"risco_{i}", at=(i, 9 + i), texture=tex,
                size=[[0, 0.9], [0.15, 1.25], [1, 1.35]], color=[[0, "#ffffff"], [0.3, HOT], [1, "#8f8a86"]],
                alpha=smooth([[0, 1], [0.35, 0.75], [1, 0]]))
    f.particle("faiscas", at=(0, 1), rate=9, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=sphere(0.15), life=(5, 9), dir="away", speed=(0.12, 0.26), drag=0.87, gravity=0.035, collide=True,
               size=[[0, 0.06], [1, 0.025]], size_var=0.3, color=[[0, HOT], [0.5, WARM], [1, COOL]],
               alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    return f


def skill():
    c = CONST
    fim = c["strike_delay"] + c["recover"] + 1

    def corre(nome):
        return {"id": f"oldstories:charge_{nome}", "length": 8, "loop_from": 2}

    def chega(nome):
        return {"id": f"oldstories:charge_{nome}", "length": fim}

    return {
        "name": "Investida",
        "description": "Dispara em linha reta e descarrega a arma no primeiro inimigo. O jeito muda com a arma: o escudo "
                       "empurra e atordoa, o espadão corta todos no caminho, as adagas duplas atravessam o alvo.",
        "icon": "oldstories:skill_warrior_charge",
        "cost": {"stamina": c["stamina"][0]},
        "cooldown_ticks": c["cooldown"][0],
        "target": {"type": "self"},
        "phases": {"active": {"ticks": 1}},
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:warrior_charge_start", "at": "caster"},
            {"id": "dash", "phase": "active", "tick": 0, "type": "dash", "delay": c["start"], "speed": c["speed"],
             "distance": c["distances"][0], "stop": "target", "gap": c["gap"],
             "fx_run": "oldstories:warrior_charge_run", "fx_stop": "oldstories:warrior_charge_stop",
             "run_anim": corre("lean"), "strike_anim": chega("strike"), "strike_delay": c["strike_delay"],
             "recover": c["recover"], "trail": "blade",
             "strike": {"power": c["power"][0], "power_mul": 1, "shape": {"type": "arc", "angle": 90, "range": 3},
                        "max_targets": 3, "controls": []}},
        ],
        "ranks": {
            "max": 5,
            "values": {
                "events.dash.strike.power": c["power"],
                "events.dash.distance": c["distances"],
                "cost.stamina": c["stamina"],
                "cooldown_ticks": c["cooldown"],
            },
            "milestones": {
                "3": {"events.dash.strike.controls.+": {"push": 0.5, "stun": 10, "max_size": "small"}},
                "5": {"charges": 2},
            },
            "notes": {
                "3": "A chegada derruba os inimigos pequenos.",
                "5": "Duas cargas: guarda uma segunda Investida (a recarga enche uma por vez).",
            },
        },
        #  o que muda com a arma na mão (G7); "shield" = escudo na outra mão, e vale antes da família
        "forms": {
            "shield": {
                "events.dash.strike.power_mul": 0.8,
                "events.dash.strike.controls.+": {"push": 2, "stun": 10, "max_size": "medium"},
                "events.dash.strike.hit_fx": "oldstories:warrior_charge_shield",
                "events.dash.run_anim": corre("guard"), "events.dash.strike_anim": chega("bash"),
                "events.dash.trail": "none",
            },
            "greatsword": {
                "events.dash.stop": "none", "events.dash.pass_width": c["path_width"],
                "events.dash.strike.max_targets": 16,
                "events.dash.strike.hit_fx": "oldstories:warrior_charge_hit_greatsword",
                "events.dash.fx_run": "oldstories:warrior_charge_run_drag",
                "events.dash.run_anim": corre("low"), "events.dash.strike_anim": chega("sweep"),
                #  a lâmina longa chega à frente um tick depois das outras
                "events.dash.strike_delay": c["strike_delay"] + 1, "events.dash.recover": c["recover"] - 1,
            },
            "dual_daggers": {
                "events.dash.stop": "behind", "events.dash.behind": c["behind"], "events.dash.pass_width": 0.6,
                "events.dash.strike.power_mul": 1.5,            # atravessou: conta como pelas costas
                "events.dash.strike.mark_fx": "oldstories:warrior_charge_cross",
                "events.dash.run_anim": corre("twin"), "events.dash.strike_anim": chega("cross"),
                "events.dash.trail": "sound",
            },
            "spear": {"events.dash.run_anim": corre("spear"), "events.dash.strike_anim": chega("thrust")},
            "mace": {"events.dash.strike.hit_fx": "oldstories:warrior_charge_hit_mace"},
        },
    }


def sounds():
    k = {"variants": 4, "gain_db": -6.0}
    return [
        Sound("warrior_charge_stop", "steps", kind="skid", subtitle=("Guerreiro freia", "Warrior skids"), **k),
        Sound("warrior_charge_drag", "steps", kind="drag", subtitle=("Lâmina risca o chão", "Blade drags"), **k),
        Sound("warrior_charge_shield", "steps", kind="bash", subtitle=("Escudo golpeia", "Shield bashes"), **k),
    ]


# ================================================================================================== texturas


def skid_texture(s=48, seed=11):
    """Dois sulcos ao longo da frente (u), rasos no começo e fundos no fim, com a terra empurrada adiante."""
    rng = np.random.default_rng(seed)
    v, u = (np.mgrid[0:s, 0:s] + 0.5) / s
    a, light = np.zeros((s, s)), np.zeros((s, s))
    for c, u0, u1 in ((0.38, 0.14, 0.62), (0.62, 0.26, 0.74)):
        along = np.clip((u - u0) / (u1 - u0), 0, 1)
        wob = c + 0.012 * np.sin(u * 19 + c * 40)
        half = 0.028 + 0.026 * along
        inside = (np.abs(v - wob) < half) & (u > u0) & (u < u1)
        a[inside] = (0.35 + 0.55 * along)[inside]
        lip = (np.abs(np.abs(v - wob) - half - 0.012) < 0.013) & (u > u0 + 0.08) & (u < u1)
        a[lip & ~inside] = 0.45
        light[lip & ~inside] = 1
        heap = (np.hypot((u - u1 - 0.03) / 0.05, (v - wob) / 0.075) < 1) & (rng.random((s, s)) < 0.75)
        a[heap], light[heap] = 0.6, 1
    a *= rng.uniform(0.75, 1.0, (s, s))
    dark, clear = np.array([38, 28, 20.0]), np.array([120, 96, 70.0])
    rgb = dark + (clear - dark) * light[..., None]
    return Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), "RGBA")


def slash_texture(flip, s=64):
    """Um risco fino em diagonal, ponta dos dois lados e miolo branco (somado: preto = nada)."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    if flip:
        x = -x
    along, side = (x + y) / np.sqrt(2), (x - y) / np.sqrt(2)
    side = side + 0.10 * (1 - along ** 2) - 0.05
    taper = np.clip(1 - np.abs(along) / 0.95, 0, 1) ** 0.6
    core = np.clip(1 - np.abs(side) / (0.028 * taper + 1e-6), 0, 1)
    halo = np.clip(1 - np.abs(side) / (0.11 * taper + 1e-6), 0, 1) ** 2 * 0.4
    val = np.clip(core + halo, 0, 1) * (taper > 0)
    rgb = np.dstack([val * 255, val * 250, val * 240])
    return Image.fromarray(np.dstack([rgb, np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")


def world_textures():
    return {"fx/skid_marks": skid_texture(), "fx/cross_slash_0": slash_texture(False),
            "fx/cross_slash_1": slash_texture(True)}


_VIEW = {"yaw": 24, "pitch": 20, "ppb": 52, "center": (0.0, 0.5, 0.0)}
_RUN = {"seed": 5, "ground": "#7d6a48", "view": {**_VIEW, "ppb": 44},
        "motion": {"start": (-2.5, 0, 0), "velocity": (CONST["speed"], 0, 0), "ticks": CONST["run"]}}
PREVIEW = {
    "warrior_charge_start": {"seed": 5, "ground": "#7d6a48", "view": _VIEW},
    "warrior_charge_run": _RUN,
    "warrior_charge_run_drag": _RUN,
    "warrior_charge_stop": {"seed": 5, "ground": "#7d6a48", "view": _VIEW},
    "warrior_charge_shield": {"seed": 5, "view": _VIEW},
    "warrior_charge_cross": {"seed": 5, "view": _VIEW},
    "warrior_charge_hit_greatsword": {"seed": 5, "view": _VIEW},
    "warrior_charge_hit_mace": {"seed": 5, "view": _VIEW},
}
