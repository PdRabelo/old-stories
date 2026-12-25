"""Golpe Esmagador (`crushing_blow`), Guerreiro (docs/CLASSE_GUERREIRO.md §4; ficha em
`art/forge/fichas/skill_crushing_blow.md`): ergue a arma, segura meio segundo e descarrega, cada arma do seu jeito.

Aço, poeira, pedra e sangue vermelho; nenhuma cor de magia (G5). Frente = +X. A trava do corpo no impacto está na
animação (`melee/golpes/crushing.py`); aqui mora o que continua se mexendo.
- `crushing_blow_ready` (nos pés, no preparo): poeira que se junta; couro e metal se retesando.
- `crushing_blow_glint` (na arma, no preparo): o brilho que corre do punho à ponta. A instância anda pela lâmina.
- `crushing_blow_sword`, `_greatsword`, `_mace`, `_spear` (nos pés, no impacto): a forma no chão.
- `crushing_blow_stab` (nos pés): o som e o tranco da adaga, das adagas duplas e do katar.
- `crushing_blow_axe` e `_axe_rip` (no peito do alvo): a cravada e a arrancada; `_axe_stain` (nos pés dele): o respingo.
- `crushing_blow_hit_greatsword`, `_hit_mace` (no alvo): o acerto dessas duas (o pesado delas ergue o chão em cada mob).
- `_greatsword_wide`, `_mace_wide`: a área do rank 3 (o `ground_wave` mede em blocos e não cresce com o raio).
O acerto das outras armas é o do pesado (`melee_heavy_<família>`). Prévia com o jogador: `python -m forge.melee.esmagador`.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, line, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "windup": 10,           # rank 1
    "glint": 5,             # o brilho sai do punho neste tick e chega à ponta em 3
    "freeze": 4,            # o corpo cravado, imóvel
    "recover": 12,
    "mark": 60,             # a marca no chão
    "rift_speed": 1.4,      # blocos por tick
    "rip_delay": 6,         # machado: da cravada à arrancada
    "sword": 5.0, "greatsword": 7.0, "mace": 3.5, "spear": 6.5, "axe": 4.2,     # alcance ou raio, rank 1
    "wide": 1.3,            # rank 3
    "sword_step": 1.0, "spear_step": 2.0,
    #  por rank
    "windups": [10, 10, 9, 9, 8], "heavy": [1.3, 1.45, 1.6, 1.75, 1.9],     # potência, vezes o pesado da arma
    "stamina": [25, 25, 27, 27, 30], "cooldown": [200, 190, 180, 170, 160],
}

DUST, CHIP = "oldstories:dust_puff", "oldstories:stone_chip"
SPARK, DROP = "oldstories:steel_spark", "oldstories:macula_drop"
HOT, WARM, COOL = "#fff1d6", "#ffb35a", "#b0502a"
BLOOD = [[0, "#a51a16"], [1, "#5e0d0d"]]
DUST_ALPHA = smooth([[0, 0.0], [0.1, 0.9], [0.5, 0.55], [1, 0]])
CHIP_ALPHA = [[0, 1], [0.85, 1], [1, 0]]
SPARKS = dict(sprite=SPARK, frames="random", blend="additive", gravity=0.04, collide=True, size_var=0.3,
              size=[[0, 0.07], [1, 0.03]], color=[[0, HOT], [0.5, WARM], [1, COOL]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
CHIPS = dict(sprite=CHIP, frames="random", gravity=0.045, drag=0.96, collide=True, size=[[0, 0.08], [1, 0.07]],
             size_var=0.45, color="#ffffff", ground_tint=1.0, alpha=CHIP_ALPHA)
PUFF = dict(sprite=DUST, frames="random", gravity=-0.002, collide=True, size_var=0.35, color="#ffffff",
            ground_tint=0.85, alpha=DUST_ALPHA)


def fx():
    return [ready(), glint(), sword(), greatsword(), greatsword(True), mace(), mace(True), spear(),
            axe(), axe_rip(), axe_stain(), stab(), hit("greatsword"), hit("mace")]


def _vanilla(f, name, at, sound, volume, pitch, **kw):
    f.sound(name, at=at, sound="minecraft:" + sound, volume=volume, pitch=pitch, pitch_var=0.05, source="player", **kw)


def _ground(f, name, at, volume, pitch, x=0.0):
    """O bloco de verdade quebrando, no ponto (o jogo troca pelo som do bloco pisado)."""
    _vanilla(f, name, at, "block.rooted_dirt.break", volume, pitch, surface="break", offset=(x, 0.1, 0))


def _mark(f, texture, grow=1, start=0.0):
    """A marca: aparece da origem para fora em `grow` ticks (a máscara do decalque abre) e some no fim."""
    end = CONST["mark"] - 1
    f.decal("marca", at=(0, end), essential=True, search=2, lift=0.014, subdiv=2,
            radius=[[0, start], [round(grow / end, 4), 1.0], [1, 1.0]], edge={"noise": 0.0, "soft": 0.3},
            passes=[{"texture": f"oldstories:{texture}", "map": "forward", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 0.95], [0.6, 0.85], [1, 0]])}])


# ================================================================================================== preparo


def ready():
    n = CONST["windup"]
    f = Fx("crushing_blow_ready", name="Golpe Esmagador: preparo", radius=1.0, length=n)
    f.particle("junta", at=(0, n - 3), rate=[[0, 3], [1, 7]], essential=True, shape=ring(1.15), offset=(0, 0.08, 0),
               life=(7, 11), dir="in", speed=(0.08, 0.13), size=[[0, 0.1], [1, 0.24]], drag=0.95,
               **{k: v for k, v in PUFF.items() if k != "alpha"}, alpha=smooth([[0, 0], [0.4, 0.6], [1, 0]]))
    f.particle("pedrinhas", at=(4, n - 1), rate=1.6, shape=disc(0.7), offset=(0, 0.05, 0), life=(5, 8), dir="up",
               speed=(0.05, 0.1), **{**CHIPS, "size": [[0, 0.05], [1, 0.045]]})
    f.sound("som_preparo", at=0, sound="oldstories:fx.crushing_blow_ready", volume=0.7, pitch_var=0.05, source="player")
    _vanilla(f, "som_couro", 0, "item.armor.equip_leather", 0.8, 0.8)
    _vanilla(f, "som_metal", 5, "item.armor.equip_chain", 0.4, 0.8)
    return f


def glint():
    """O fio de luz do punho à ponta e a estrela onde ele acaba. Branco de aço, sem cor."""
    f = Fx("crushing_blow_glint", name="Golpe Esmagador: brilho da arma", radius=1.0, length=5)
    f.ribbon("fio", at=(0, 4), age=2.2, max_length=1.1, min_step=0.02, width=smooth([[0, 0.12], [0.5, 0.08], [1, 0.0]]),
             color="#ffffff", alpha=smooth([[0, 1.0], [1, 0]]), texture="oldstories:thrust_streak", uv_length=2.0,
             blend="additive", bright=True)
    f.light("estrela", at=(2, 4), texture="oldstories:steel_star", essential=True,
            size=smooth([[0, 0.35], [0.35, 1.25], [1, 0.2]]), color="#fffaf0", alpha=smooth([[0, 0.7], [0.35, 1], [1, 0]]),
            spin=0.1)
    return f


# ================================================================================================== impacto


def sword():
    r = CONST["sword"]
    f = Fx("crushing_blow_sword", name="Golpe Esmagador: espada", radius=r, length=CONST["mark"])
    _mark(f, "cleave_line", 1, 0.6)
    f.particle("faiscas", at=0, burst=54, essential=True, shape=line(r - 0.9), offset=(r / 2 + 0.4, 0.06, 0), life=(5, 10),
               dir="up", speed=(0.08, 0.26), spread=0.1, drag=0.9, **SPARKS)
    f.particle("poeira", at=0, burst=34, shape=line(r - 0.8), offset=(r / 2 + 0.4, 0.1, 0), life=(8, 15), dir="up",
               speed=(0.02, 0.1), spread=0.25, drag=0.86, size=[[0, 0.1], [1, 0.34]], **PUFF)
    f.particle("torroes", at=0, burst=18, shape=line(r - 1.0), offset=(r / 2 + 0.4, 0.08, 0), life=(9, 15), dir="up",
               speed=(0.12, 0.24), spread=0.35, **CHIPS)
    f.camera_shake("tremor", at=(0, 5), intensity=[[0, 1.1], [1, 0]], range=(3, 8), freq=10, roll=0.3)
    f.sound("som_corte", at=0, sound="oldstories:fx.crushing_blow_cleave", volume=1.0, pitch_var=0.05, source="player")
    _ground(f, "som_chao", 1, 0.8, 0.95, 2.0)
    _vanilla(f, "som_ponta", 0, "item.trident.hit_ground", 0.7, 0.9)
    return f


def greatsword(wide=False):
    r = CONST["greatsword"] * (CONST["wide"] if wide else 1)
    v = CONST["rift_speed"]
    n = int(math.ceil(r / v))
    f = Fx("crushing_blow_greatsword" + ("_wide" if wide else ""), radius=r, length=CONST["mark"],
           name="Golpe Esmagador: espadão" + (" (rank 3)" if wide else ""))
    _mark(f, "cleave_rift", n, 0.22)
    f.ground_wave("bordas", at=0, speed=v, start=1.0, length=r - 0.6, width=1.0 * (1.3 if wide else 1), search=1, lag=0.4,
                  life=8, rise=smooth([[0, 0], [0.25, 1], [0.6, 0.8], [1, 0]]), height=0.27, jitter=0.5, tilt=0.12)
    for k in range(n):                                  # a crista: a cada tick, o trecho onde a rachadura está
        x = min(r - 0.4, 1.0 + v * k)
        forca = 1.25 - 0.45 * k / n
        for lado, yaw in (("e", -90), ("d", 90)):
            f.particle(f"cortina_{lado}{k}", at=k, burst=11, essential=True, shape=cone(42, 0.35, yaw=yaw),
                       offset=(x, 0.15, 0), life=(9, 17), dir="away", speed=(0.08 * forca, 0.24 * forca), drag=0.85,
                       size=[[0, 0.18], [1, 0.62]], **PUFF)
        f.particle(f"torroes_{k}", at=k, burst=9, shape=disc(0.6), offset=(x, 0.12, 0), life=(10, 18), dir="up",
                   speed=(0.18 * forca, 0.36 * forca), spread=0.4, **{**CHIPS, "size": [[0, 0.12], [1, 0.1]]})
    f.camera_shake("tremor", at=(0, n + 5), intensity=smooth([[0, 2.2], [0.4, 1.2], [1, 0]]), range=(4, 12), freq=9,
                   roll=0.4)
    f.sound("som_racha", at=0, sound="oldstories:fx.crushing_blow_rift", volume=1.0, pitch_var=0.05, source="player",
            offset=(2.0, 0, 0))
    _vanilla(f, "som_peso", 0, "item.mace.smash_ground", 0.35, 0.95)
    for k in range(1, n, 2):                            # entre um estalo e outro do nosso, sem somar no impacto
        x = 1.0 + v * k
        _ground(f, f"som_chao_{k}", k, round(0.8 - 0.08 * k, 2), round(0.8 + 0.04 * k, 2), x)
        _vanilla(f, f"som_pedra_{k}", k, "block.stone.break", round(1.0 - 0.1 * k, 2), round(0.75 + 0.05 * k, 2), offset=(x, 0, 0))
    return f


def _stop_at(dist, drag):
    """Velocidade para uma partícula com arrasto parar a `dist` blocos (licoes.md: o arrasto vem antes do passo)."""
    return dist * (1 - drag) / drag


def mace(wide=False):
    r = CONST["mace"] * (CONST["wide"] if wide else 1)
    f = Fx("crushing_blow_mace" + ("_wide" if wide else ""), name="Golpe Esmagador: maça" + (" (rank 3)" if wide else ""),
           radius=r, length=CONST["mark"])
    _mark(f, "cleave_star", 3, 0.25)
    f.ground_wave("anel_chao", at=0, mode="ring", speed=1.2, start=0.9, length=r, search=1, life=8,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.25, edge=0.7, jitter=0.35, tilt=0.12)
    v = _stop_at(r - 0.6, 0.78)
    f.particle("anel", at=0, burst=84, essential=True, shape=ring(0.5), offset=(0, 0.14, 0), life=(11, 16), dir="out",
               speed=(v * 0.88, v * 1.02), drag=0.78, size=[[0, 0.2], [1, 0.6]], **PUFF)
    f.particle("miolo", at=0, burst=22, shape=disc(0.9), offset=(0.3, 0.12, 0), life=(8, 15), dir="up", speed=(0.03, 0.12),
               spread=0.2, drag=0.86, size=[[0, 0.2], [1, 0.55]], **PUFF)
    f.particle("torroes", at=0, burst=30, shape=disc(r * 0.6), offset=(0, 0.1, 0), life=(10, 18), dir="up",
               speed=(0.18, 0.36), spread=0.45, **{**CHIPS, "size": [[0, 0.11], [1, 0.09]]})
    f.camera_shake("tremor", at=(0, 9), intensity=smooth([[0, 2.4], [0.35, 1.0], [1, 0]]), range=(4, 12), freq=9, roll=0.4)
    f.sound("som_anel", at=0, sound="oldstories:fx.crushing_blow_ring", volume=1.0, pitch_var=0.05, source="player")
    _vanilla(f, "som_peso", 0, "item.mace.smash_ground_heavy", 0.4, 1.0)
    _ground(f, "som_chao", 1, 0.8, 0.8)
    _ground(f, "som_volta", 6, 0.45, 0.95, 1.5)
    return f


def spear():
    r = CONST["spear"]
    f = Fx("crushing_blow_spear", name="Golpe Esmagador: lança", radius=r, length=CONST["mark"])
    f.decal("pes", at=(0, 39), search=2, lift=0.012, subdiv=2, radius=0.2, edge={"noise": 0.05, "scale": 1.0, "soft": 0.12},
            passes=[{"texture": "oldstories:cleave_drag", "map": "forward", "tile": 0.2, "color": "#ffffff",
                     "alpha": smooth([[0, 0.8], [0.6, 0.6], [1, 0]])}])
    f.particle("passagem", at=0, burst=40, essential=True, shape=line(r - 1.4), offset=(r / 2 + 0.4, 1.05, 0), life=(5, 9),
               dir="forward", speed=(0.12, 0.4), spread=0.03, drag=0.84, size=[[0, 0.07], [1, 0.22]],
               **{**PUFF, "ground_tint": 0.0, "color": "#efe9de", "alpha": smooth([[0, 0.55], [1, 0]])})
    f.particle("saida", at=1, burst=20, shape=cone(26, 0.2), offset=(r - 0.8, 1.05, 0), life=(5, 9), dir="away",
               speed=(0.15, 0.4), drag=0.82, size=[[0, 0.08], [1, 0.3]],
               **{**PUFF, "ground_tint": 0.0, "color": "#efe9de", "alpha": smooth([[0, 0.6], [1, 0]])})
    f.particle("poeira_pes", at=0, burst=20, shape=cone(35, 0.5), offset=(-0.6, 0.2, 0), life=(9, 15), dir="away",
               speed=(0.12, 0.34), drag=0.84, size=[[0, 0.15], [1, 0.5]], **PUFF)
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.0], [1, 0]], range=(3, 8), freq=11, roll=0.2)
    f.sound("som_ponta", at=0, sound="oldstories:fx.crushing_blow_pierce", volume=1.0, pitch_var=0.05, source="player")
    _vanilla(f, "som_vento", 0, "item.trident.throw", 0.6, 0.95)
    _ground(f, "som_pes", 1, 0.5, 0.9)
    return f


# ================================================================================================== no alvo


def _blood(f, name, at, burst, yaw, speed, angle=38, size=0.085):
    f.particle(name, at=at, burst=burst, essential=True, sprite=DROP, frames="random", shape=cone(angle, 0.12, yaw=yaw),
               life=(8, 15), dir="away", speed=speed, spread=0.04, drag=0.93, gravity=0.05, collide=True,
               size=[[0, size], [1, size * 0.7]], size_var=0.45, color=BLOOD, alpha=[[0, 1], [0.8, 0.95], [1, 0]])


def axe():
    f = Fx("crushing_blow_axe", name="Golpe Esmagador: machado crava", radius=0.8, length=8)
    _blood(f, "lascas", 0, 16, 0, (0.08, 0.2), 60, 0.07)
    f.particle("faiscas", at=0, burst=14, shape=cone(60, 0.1), life=(4, 8), dir="away", speed=(0.14, 0.3), spread=0.05,
               drag=0.87, **SPARKS)
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.3], [1, 0]], range=(3, 7), freq=9, roll=0.3)
    f.sound("som_crava", at=0, sound="oldstories:fx.crushing_blow_chop", volume=1.0, pitch_var=0.05, source="player")
    return f


def stab():
    """Adaga, adagas duplas e katar: o corpo é o do pesado; o que diz que foi a skill é o som e um tranco curto."""
    f = Fx("crushing_blow_stab", name="Golpe Esmagador: armas curtas", radius=2.4, length=10)
    f.particle("poeira_pes", at=0, burst=12, shape=cone(35, 0.4), offset=(-0.3, 0.12, 0), life=(8, 13), dir="away",
               speed=(0.08, 0.2), drag=0.84, size=[[0, 0.1], [1, 0.34]], **PUFF)
    f.camera_shake("tremor", at=(0, 3), intensity=[[0, 0.8], [1, 0]], range=(2, 6), freq=11, roll=0.2)
    f.sound("som_entra", at=1, sound="oldstories:fx.crushing_blow_stab", volume=1.0, pitch_var=0.05, source="player")
    return f


def axe_rip():
    """A arrancada: o jorro sai para o lado do Guerreiro, em leque para cima."""
    f = Fx("crushing_blow_axe_rip", name="Golpe Esmagador: machado arranca", radius=0.8, length=10)
    for k, (n, v) in enumerate((((26), (0.16, 0.36)), ((14), (0.1, 0.26)))):
        _blood(f, f"jorro_{k}", k, n, 180, v, 34, 0.1)
    f.particle("nevoa", at=0, burst=12, sprite=DUST, frames="random", shape=cone(40, 0.15, yaw=180), life=(5, 9), dir="away",
               speed=(0.08, 0.2), drag=0.84, size=[[0, 0.1], [1, 0.32]], size_var=0.3, color="#7a1512",
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.5], [1, 0]], range=(3, 7), freq=9, roll=0.5)
    f.sound("som_rasgo", at=0, sound="oldstories:fx.crushing_blow_rip", volume=1.0, pitch_var=0.05, source="player")
    _vanilla(f, "som_lasca", 0, "item.axe.strip", 1.0, 0.75)
    _vanilla(f, "som_carne", 0, "block.honey_block.break", 1.0, 0.8)
    return f


def axe_stain():
    f = Fx("crushing_blow_axe_stain", name="Golpe Esmagador: respingo", radius=1.1, length=CONST["mark"])
    end = CONST["mark"] - 1
    f.decal("respingo", at=(0, end), search=2, lift=0.013, subdiv=4, radius=[[0, 0.4], [0.06, 1], [1, 1]],
            edge={"noise": 0.0, "soft": 0.15},
            passes=[{"texture": "oldstories:blood_splat", "map": "forward", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 0.85], [0.65, 0.75], [1, 0]])}])
    return f


def hit(family):
    from forge.melee import sons
    chave = {"greatsword": "melee_hit_greatsword", "mace": "melee_hit_blunt"}[family]
    f = Fx(f"crushing_blow_hit_{family}", radius=0.8, length=6,
           name="Golpe Esmagador: acerto " + {"greatsword": "do espadão", "mace": "da maça"}[family])
    f.particle("faiscas", at=0, burst=20, essential=True, shape=cone(65, 0.12), life=(5, 9), dir="away",
               speed=(0.14, 0.32), spread=0.05, drag=0.87, **SPARKS)
    f.particle("ar", at=0, burst=10, shape=sphere(0.2), life=(5, 8), dir="away", speed=(0.1, 0.18), drag=0.8,
               size=[[0, 0.1], [1, 0.28]],
               **{**PUFF, "ground_tint": 0.0, "color": "#efe9de", "alpha": smooth([[0, 0.5], [1, 0]])})
    _, som, vol = sons.ACERTO[chave]
    f.sound("som_acerto", at=0, sound=som.id, volume=round(vol * sons.RECUO_B * 0.8, 2), pitch=0.92, pitch_var=0.05,
            source="player")
    for i, (evento, v, tom) in enumerate(sons.GRAVADO[chave]):
        _vanilla(f, f"som_acerto_{i + 1}", 0, evento, round(v * 0.8, 2), round(tom * 0.92, 2))
    return f


def skill():
    c = CONST

    def corpo(anim, **kw):
        return {"events.strike.body.anim": f"oldstories:crushing_{anim}",
                **{f"events.strike.body.{k}": v for k, v in kw.items()}}

    def area(**shape):
        return {"events.strike.shape": shape}

    def fxs(**kw):
        return {f"events.strike.{k}": f"oldstories:crushing_blow_{v}" for k, v in kw.items()}

    return {
        "name": "Golpe Esmagador",
        "description": "Ergue a arma e descarrega tudo num golpe, com o efeito dela garantido. O jeito muda com a arma: o "
                       "espadão racha o chão, a maça atordoa em volta, o machado crava e arranca. Esquivar no preparo "
                       "cancela sem custo.",
        "icon": "oldstories:skill_crushing_blow",
        "cost": {"stamina": c["stamina"][0]},
        "cooldown_ticks": c["cooldown"][0],
        "target": {"type": "self"},
        "phases": {"cast": {"ticks": c["windups"][0], "interruptible": False, "fx": "oldstories:crushing_blow_ready"},
                   "active": {"ticks": 1}},
        "events": [
            #  sem "shape" = o golpe pesado da arma na mão (adaga, adagas duplas, katar e qualquer família nova)
            {"id": "strike", "phase": "active", "tick": 0, "type": "windup_strike", "heavy": c["heavy"][0], "power_mul": 1,
             "area": 1, "effect": {"mul": 1},
             "body": {"anim": "oldstories:crushing_sword", "windup": c["windup"], "freeze": c["freeze"],
                      "recover": c["recover"], "step": 0, "glint_fx": "oldstories:crushing_blow_glint",
                      "glint_at": c["glint"], "break_push": 0.7}},
        ],
        "ranks": {
            "max": 5,
            "values": {
                "events.strike.heavy": c["heavy"],
                "phases.cast.ticks": c["windups"],
                "cost.stamina": c["stamina"],
                "cooldown_ticks": c["cooldown"],
            },
            "milestones": {
                "3": {"events.strike.area": c["wide"]},
                "5": {"events.strike.effect.mul": 2},
            },
            "notes": {
                "3": "A área do golpe cresce 30%.",
                "5": "O efeito da arma vem em dobro.",
            },
        },
        "forms": {
            #  speed acima do alcance: a linha inteira no mesmo tick, seguindo o chão
            "sword": {**corpo("sword", step=c["sword_step"]), **area(type="line", width=1, range=c["sword"]),
                      "events.strike.speed": 16, **fxs(fx="sword")},
            "greatsword": {**corpo("greatsword"), **area(type="line", width=2, range=c["greatsword"]),
                           "events.strike.speed": c["rift_speed"], "events.strike.max_targets": 16,
                           "events.strike.effect.distance": 3,
                           **fxs(fx="greatsword", wide_fx="greatsword_wide", hit_fx="hit_greatsword")},
            "axe": {**corpo("axe", recover=c["recover"] + 2), **area(type="arc", angle=45, range=c["axe"]),
                    "events.strike.max_targets": 1, "events.strike.power_mul": 0.5, **fxs(mark_fx="axe"),
                    "events.strike.again": {"delay": c["rip_delay"], "range": 5.5, "fx": "oldstories:crushing_blow_axe_rip",
                                            "ground_fx": "oldstories:crushing_blow_axe_stain"}},
            "mace": {**corpo("mace"), **area(type="circle", radius=c["mace"], offset=0), "events.strike.max_targets": 16,
                     "events.strike.effect.ticks": 20, **fxs(fx="mace", wide_fx="mace_wide", hit_fx="hit_mace")},
            "spear": {**corpo("spear", step=c["spear_step"]), **area(type="line", width=1, range=c["spear"]),
                      "events.strike.max_targets": 5, "events.strike.effect.percent": 60, **fxs(fx="spear")},
            #  o pesado da própria arma; a forma troca a animação e põe o som
            **{a: {**corpo(a), **fxs(fx="stab")} for a in ("dagger", "dual_daggers", "katar")},
        },
    }


def sounds():
    k = {"variants": 4, "gain_db": -4.0}
    p = ("Ponta estala o ar", "Point cracks the air")
    return [
        Sound("crushing_blow_ready", "crushing", kind="ready", subtitle=("Guerreiro retesa", "Warrior braces"), **k),
        Sound("crushing_blow_cleave", "crushing", kind="sword", subtitle=("Lâmina fende o chão", "Blade splits the ground"), **k),
        Sound("crushing_blow_rift", "crushing", kind="greatsword", subtitle=("Chão racha", "Ground cracks"), **{**k, "gain_db": -2.0}),
        Sound("crushing_blow_ring", "crushing", kind="mace", subtitle=("Chão estremece", "Ground shudders"), **{**k, "gain_db": -2.0}),
        Sound("crushing_blow_chop", "crushing", kind="axe", subtitle=("Machado racha", "Axe splits"), **k),
        Sound("crushing_blow_rip", "crushing", kind="rip", subtitle=("Machado arranca", "Axe tears free"), **k),
        Sound("crushing_blow_pierce", "crushing", kind="spear", subtitle=p, **k),
        Sound("crushing_blow_stab", "crushing", kind="stab", subtitle=("Lâmina entra até o cabo", "Blade sinks to the hilt"), **k),
    ]


# ================================================================================================== texturas
# 16 pixels por bloco, como o mundo. A frente é o `u`; a origem fica no centro da textura.

PPB = 16
DEEP, WALL, LIP = np.array([24, 17, 13.0]), np.array([58, 42, 30.0]), np.array([138, 112, 82.0])


class _Canvas:
    def __init__(self, blocks):
        self.s = int(round(blocks * PPB))
        self.depth = np.zeros((self.s, self.s))        # 0 nada, 1 beira solta, 2 parede, 3 fundo
        self.yy, self.xx = np.mgrid[0:self.s, 0:self.s] + 0.5

    def stroke(self, pts, widths, lip=1.0):
        """Traço em blocos a partir da origem; `widths` = meia largura em cada ponto."""
        P = np.asarray(pts, float) * PPB + self.s / 2
        W = np.asarray(widths, float) * PPB
        for (a, wa), (b, wb) in zip(zip(P, W), zip(P[1:], W[1:])):
            d = b - a
            t = np.clip(((self.xx - a[0]) * d[0] + (self.yy - a[1]) * d[1]) / max(1e-6, d @ d), 0, 1)
            dist = np.hypot(self.xx - a[0] - t * d[0], self.yy - a[1] - t * d[1])
            w = wa + (wb - wa) * t
            for level, reach in ((1, w + lip), (2, w), (3, w - 1.0)):
                self.depth = np.where((dist <= reach) & (reach > 0.3), np.maximum(self.depth, level), self.depth)

    def image(self, rng):
        rgb = np.zeros((self.s, self.s, 3))
        a = np.zeros((self.s, self.s))
        for level, cor, alfa in ((1, LIP, 0.55), (2, WALL, 0.9), (3, DEEP, 1.0)):
            m = self.depth == level
            rgb[m], a[m] = cor, alfa
        a[(self.depth == 1) & (rng.random(a.shape) < 0.38)] = 0      # a beira solta falha: terra, não contorno
        rgb *= rng.uniform(0.88, 1.1, a.shape)[..., None]
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def _walk(rng, x0, x1, step, sway, pull=0.35):
    """Caminho que segue a frente aos trancos: passos desiguais, volta devagar para o eixo."""
    pts, x, z = [(x0, 0.0)], x0, 0.0
    while x < x1:
        x = min(x1, x + step * rng.uniform(0.5, 1.6))
        z = z * (1 - pull) + rng.uniform(-sway, sway)
        pts.append((x, z))
    return pts


def line_texture(seed=5):
    """A fenda da espada: reta, limpa, funda no meio e fina nas pontas."""
    rng, r = np.random.default_rng(seed), CONST["sword"]
    c = _Canvas(2 * r)
    pts = _walk(rng, 0.55, r - 0.12, 0.5, 0.035)
    n = len(pts)
    c.stroke(pts, [0.02 + 0.115 * math.sin(math.pi * min(1, 0.12 + 0.88 * i / (n - 1))) ** 0.6 for i in range(n)])
    for i in rng.choice(np.arange(2, n - 1), 4, replace=False):
        x, z = pts[i]
        s = rng.choice([-1, 1])
        c.stroke([(x, z), (x + rng.uniform(0.15, 0.35), z + s * rng.uniform(0.15, 0.4))], [0.05, 0.0], 0.6)
    return c.image(rng)


def rift_texture(seed=12):
    """A rachadura do espadão: larga no golpe, em zigue-zague, com ramos que saem para a frente."""
    rng, r = np.random.default_rng(seed), CONST["greatsword"]
    c = _Canvas(2 * r)
    pts = _walk(rng, 0.7, r - 0.15, 0.62, 0.34)
    n = len(pts)
    c.stroke(pts, [0.27 * (1 - i / (n - 1)) ** 0.7 * rng.uniform(0.75, 1.2) + 0.035 for i in range(n)], 1.5)
    for i in range(1, n - 1):
        if rng.random() < 0.8:
            x, z = pts[i]
            s = rng.choice([-1, 1])
            branch, w = [(x, z)], 0.1 * (1 - 0.5 * i / n)
            for _ in range(rng.integers(2, 4)):
                x += rng.uniform(0.15, 0.5)
                z += s * rng.uniform(0.12, 0.34)
                branch.append((x, float(np.clip(z, -1, 1))))
            c.stroke(branch, np.linspace(w, 0.0, len(branch)), 0.8)
    return c.image(rng)


def star_texture(seed=8):
    """A estrela da maça: o miolo esmagado e raios desiguais, uns até a borda, outros curtos."""
    rng, r = np.random.default_rng(seed), CONST["mace"]
    c = _Canvas(2 * r)
    a = rng.uniform(0, 6.28)
    k = 11
    for i in range(k):
        a += 2 * math.pi / k * rng.uniform(0.6, 1.4)
        end = r * (rng.uniform(0.86, 0.97) if i % 2 == 0 else rng.uniform(0.4, 0.7))
        ang, d, pts = a, 0.25, [(0.25 * math.cos(a), 0.25 * math.sin(a))]
        while d < end:
            d = min(end, d + rng.uniform(0.25, 0.65))
            ang = a + (ang - a) * 0.6 + rng.uniform(-0.17, 0.17)
            pts.append((d * math.cos(ang), d * math.sin(ang)))
        c.stroke(pts, 0.17 * (1 - np.linspace(0, 1, len(pts))) ** 0.8 + 0.012, 1.2)
        if len(pts) > 4 and rng.random() < 0.7:
            x, z = pts[len(pts) // 2]
            b = a + rng.choice([-1, 1]) * rng.uniform(0.5, 0.9)
            L = rng.uniform(0.4, 0.8)
            c.stroke([(x, z), (x + L * math.cos(b), z + L * math.sin(b))], [0.06, 0.0], 0.7)
    for _ in range(7):                                  # placas soltas em volta do ponto do golpe
        b, d = rng.uniform(0, 6.28), rng.uniform(0.3, 0.75)
        t = b + rng.uniform(1.0, 2.0)
        x, z = d * math.cos(b), d * math.sin(b)
        c.stroke([(x, z), (x + 0.45 * math.cos(t), z + 0.45 * math.sin(t))], [0.07, 0.03], 0.9)
    return c.image(rng)


def drag_texture(seed=4):
    """Os dois pés da lança freando depois do avanço."""
    rng = np.random.default_rng(seed)
    c = _Canvas(2.6)
    for z, x0, x1 in ((-0.16, -1.0, -0.05), (0.17, -0.8, 0.22)):
        pts = _walk(rng, x0, x1, 0.3, 0.02)
        pts = [(x, z + dz) for x, dz in pts]
        c.stroke(pts, np.linspace(0.0, 0.085, len(pts)), 0.9)
    return c.image(rng)


def splat_texture(seed=21):
    """Respingo: uma poça miúda e gotas alongadas para trás (−u, o lado do Guerreiro), nunca um círculo."""
    rng = np.random.default_rng(seed)
    s = int(2.2 * PPB)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / PPB - 1.1
    a = np.zeros((s, s))
    for _ in range(5):
        cx, cy, r = rng.uniform(-0.2, 0.15), rng.uniform(-0.16, 0.16), rng.uniform(0.09, 0.2)
        a[np.hypot(x - cx, (y - cy) * 1.2) < r] = 0.9
    for _ in range(26):
        ang = math.pi + rng.normal(0, 0.55)
        d = rng.uniform(0.25, 1.0)
        cx, cy = d * math.cos(ang), d * math.sin(ang)
        u = (x - cx) * math.cos(ang) + (y - cy) * math.sin(ang)
        v = -(x - cx) * math.sin(ang) + (y - cy) * math.cos(ang)
        a[np.hypot(u / (0.05 + 0.07 * d), v / 0.045) < 1] = 0.85
    tone = rng.uniform(0.8, 1.1, (s, s))
    rgb = np.array([104, 14, 12.0]) * tone[..., None]
    return Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), "RGBA")


def star_glint(s=64):
    """Estrela de quatro pontas do aço (somada: preto = nada), a haste vertical mais comprida."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    def ray(u, v, w):
        t = np.clip(1 - np.abs(u) / 0.95, 0, 1)
        return np.clip(1 - np.abs(v) / (w * t + 1e-6), 0, 1) * t
    val = np.clip(ray(y, x, 0.09) + 0.75 * ray(x * 1.5, y, 0.08) + np.clip(1 - np.hypot(x, y) / 0.3, 0, 1) ** 2 * 0.8, 0, 1)
    rgb = np.dstack([val * 255, val * 252, val * 244])
    return Image.fromarray(np.dstack([rgb, np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")


def world_textures():
    return {"fx/cleave_line": line_texture(), "fx/cleave_rift": rift_texture(), "fx/cleave_star": star_texture(),
            "fx/cleave_drag": drag_texture(), "fx/blood_splat": splat_texture(), "fx/steel_star": star_glint()}


_G = "#7d6a48"
_TARGET = {"yaw": 24, "pitch": 20, "ppb": 60, "center": (0.0, 0.3, 0.0)}


def _long(r, ppb):
    return {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 28, "ppb": ppb, "center": (r / 2, 0.3, 0.0)}}


PREVIEW = {
    "crushing_blow_ready": {"seed": 5, "ground": _G, "view": _TARGET},
    "crushing_blow_glint": {"seed": 5, "view": _TARGET,
                            "motion": {"start": (-0.4, 0.4, 0), "velocity": (0.3, 0.25, 0), "ticks": 3}},
    "crushing_blow_sword": _long(5, 44),
    "crushing_blow_greatsword": _long(7, 36),
    "crushing_blow_greatsword_wide": _long(9, 28),
    "crushing_blow_mace": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 34, "ppb": 40, "center": (0, 0.3, 0)}},
    "crushing_blow_mace_wide": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 34, "ppb": 32, "center": (0, 0.3, 0)}},
    "crushing_blow_spear": _long(6.5, 38),
    "crushing_blow_stab": {"seed": 5, "ground": _G, "view": _TARGET},
    "crushing_blow_axe": {"seed": 5, "view": _TARGET},
    "crushing_blow_axe_rip": {"seed": 5, "view": _TARGET},
    "crushing_blow_axe_stain": {"seed": 5, "ground": _G, "view": {**_TARGET, "pitch": 45}},
    "crushing_blow_hit_greatsword": {"seed": 5, "view": _TARGET},
    "crushing_blow_hit_mace": {"seed": 5, "view": _TARGET},
}
