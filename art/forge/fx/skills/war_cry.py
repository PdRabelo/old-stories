"""Brado (`war_cry`), Guerreiro (docs/CLASSE_GUERREIRO.md §4; ficha em `art/forge/fichas/skill_war_cry.md`): bate a arma
duas vezes, abre o peito, e uma onda de poeira corre pelo chão; cada mob que ela alcança passa a mirar o Guerreiro.

Poeira da cor do chão, tingida de vermelho, e a marca vermelha de sangue nos provocados; nada de magia (G5).
- `war_cry_ready` (nos pés, no preparo): a poeira que ele puxa.
- `war_cry_beat_shield`, `_chest`, `_spear`, `_greatsword`, `_mace`, `_blade` (nos pés, em cada batida): conforme o que está na mão.
- `war_cry_wave` (nos pés, no brado): o estouro e a onda. Tudo escala com o raio do rank e chega à borda em `travel` ticks.
- `war_cry_mark` (preso ao mob provocado, pelo efeito de status).
Prévia com o jogador: `python -m forge.melee.brado`.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth
from forge.sound import Sound

from .crushing_blow import CHIPS, PUFF, SPARKS

CONST = {
    "windup": 20, "beats": (4, 12), "hold": 2, "freeze": 4, "recover": 9,     # batida, batida, brado: 8 ticks entre cada
    "travel": 7,                                # ticks da onda até a borda, em qualquer rank
    "radius": [10, 11, 12, 13, 14], "taunt": [60, 70, 80, 90, 100],
    "guard": 120, "reduction": [10, 12.5, 15, 17.5, 20], "per_mob": 2, "per_mob_max": 5,
    "stamina": 15, "cooldown": [400, 380, 360, 340, 320], "slow": 40,
}
R = CONST["radius"][0]
BLOOD, BLOOD_HOT = "#a51a16", "#e0352b"
#  a poeira do brado: terra tingida de sangue (sem brilho: não é magia)
RED_PUFF = {**PUFF, "color": [[0, "#c8402f"], [0.5, "#a8382b"], [1, "#7d3a2c"]], "ground_tint": 0.12}


def fx():
    return [ready()] + [beat(k) for k in ("shield", "chest", "spear", "greatsword", "mace", "blade")] + [wave(), mark()]


def _vanilla(f, name, at, sound, volume, pitch, **kw):
    f.sound(name, at=at, sound="minecraft:" + sound, volume=volume, pitch=pitch, pitch_var=0.05, source="player", **kw)


#  o corpo de cada batida, em gravação do jogo: evento, volume, tom (nunca acima do original)
GRAVADO = {
    "shield": (("item.shield.block", 0.9, 0.7), ("entity.zombie.attack_wooden_door", 0.4, 0.75)),
    "chest": (("entity.player.attack.strong", 0.9, 0.65), ("item.armor.equip_leather", 1.0, 0.65)),
    "blade": (("item.trident.hit_ground", 0.7, 0.8), ("item.mace.smash_air", 0.6, 0.8)),
    "greatsword": (("item.trident.hit_ground", 0.8, 0.65),),                 # por cima do "ground": o aço entra na terra
    "mace": (("item.mace.smash_ground_heavy", 0.45, 0.85),),                 # idem: a cabeça de ferro
    "ground": (("item.mace.smash_ground", 0.9, 0.7), ("block.deepslate.break", 0.8, 0.6)),
}


def ready():
    n = CONST["windup"]
    f = Fx("war_cry_ready", name="Brado: preparo", radius=1.0, length=n)
    f.particle("puxa", at=(n - 7, n - 1), rate=[[0, 3], [1, 10]], essential=True, shape=ring(1.7), offset=(0, 0.1, 0),
               life=(5, 8), dir="in", speed=(0.14, 0.22), size=[[0, 0.12], [1, 0.26]], drag=0.95,
               **{k: v for k, v in RED_PUFF.items() if k != "alpha"}, alpha=smooth([[0, 0], [0.4, 0.65], [1, 0]]))
    return f


def beat(kind):
    nome = {"shield": "no escudo", "chest": "no peito", "spear": "da lança no chão", "greatsword": "do espadão cravado no chão", "mace": "da maça no chão", "blade": "lâmina com lâmina"}[kind]
    chao = {"spear": (0.62, 0.08, 0.54), "greatsword": (1.06, 0.08, 0.19), "mace": (1.24, 0.08, 0.32)}.get(kind)    # onde a arma toca (medido na animação)
    f = Fx(f"war_cry_beat_{kind}", name=f"Brado: batida {nome}", radius=1.0, length=8)
    if kind in ("shield", "blade"):
        f.particle("faiscas", at=0, burst=26 if kind == "shield" else 34, essential=True, shape=cone(70, 0.1),
                   offset=(0.75, 1.15, 0), life=(4, 7), dir="away", speed=(0.12, 0.34), spread=0.08, drag=0.88, **SPARKS)
    elif kind == "chest":
        f.particle("po", at=0, burst=18, essential=True, shape=cone(60, 0.15), offset=(0.35, 1.2, 0), life=(5, 9),
                   dir="away", speed=(0.06, 0.2), drag=0.86, size=[[0, 0.1], [1, 0.32]], **PUFF)
    else:
        f.particle("po", at=0, burst=30, essential=True, shape=ring(0.18), offset=chao, life=(6, 11), dir="out",
                   speed=(0.12, 0.34), drag=0.84, size=[[0, 0.16], [1, 0.5]], **PUFF)
        f.particle("lascas", at=0, burst=16, shape=disc(0.3), offset=chao, life=(6, 11), dir="up",
                   speed=(0.14, 0.32), spread=0.4, **CHIPS)
    #  o corpo inteiro vai junto: o pé crava e a câmera sente
    f.particle("pe", at=0, burst=14, shape=ring(0.4), offset=(0.15, 0.08, 0), life=(7, 12), dir="out", speed=(0.08, 0.2),
               drag=0.84, size=[[0, 0.12], [1, 0.36]], **PUFF)
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.3], [1, 0]], range=(3, 8), freq=9, roll=0.4)
    som = "ground" if chao else kind
    f.sound("som_batida", at=0, sound=f"oldstories:fx.war_cry_beat_{som}", volume=1.0, pitch_var=0.04, source="player")
    for i, (evento, vol, tom) in enumerate(GRAVADO[som] + GRAVADO.get(kind, ()) * (som != kind)):
        _vanilla(f, f"som_{i + 1}", 0, evento, vol, tom)
    if chao:
        _vanilla(f, "som_chao", 0, "block.rooted_dirt.break", 1.0, 0.6, surface="break")
    return f


def wave():
    n = CONST["travel"]
    f = Fx("war_cry_wave", name="Brado: a onda", radius=R, length=26)
    end = n + 5
    corre = [[0, 0.06], [round(n / end, 4), 1.0], [1, 1.0]]
    #  a frente: uma mancha leve de sangue que segue o relevo e para no raio exato (o vermelho somado
    #  ao verde do pasto vira laranja: por isso quem dá a cor é a parede translúcida)
    f.decal("frente", at=(0, end), essential=True, radius=corre, edge={"noise": 0.012, "scale": 1.6, "soft": 0.12},
            rim={"width": 1.1, "color": "#8e0c10"}, subdiv=2, search=3, lift=0.03,
            passes=[{"texture": "oldstories:cry_wash", "map": "local", "tile": 1.0, "color": "#7a1610",
                     "rim": "tint", "alpha": smooth([[0, 0.34], [0.58, 0.17], [1, 0]])},
                    {"texture": "oldstories:cry_wash", "map": "local", "tile": 1.0, "blend": "additive", "color": "#000000",
                     "rim": "tint", "alpha": smooth([[0, 0.3], [0.58, 0.26], [1, 0]])}])
    #  a parede baixa de poeira logo atrás dela
    f.mesh("parede", at=(0, n + 3), form="cylinder", segments=56, rings=3, radius=[[0, 0.05], [n / (n + 3), 0.985], [1, 1.0]],
           height=smooth([[0, 1.7], [0.5, 1.25], [1, 0.4]]), offset=(0, 0.02, 0), texture="oldstories:cry_dust",
           repeat=(5, 1), blend="translucent", color="#b3201a", fade=(0.0, 0.45),
           alpha=smooth([[0, 1.0], [0.65, 0.95], [1, 0]]))
    #  as moitas que ela levanta por onde passa: punhados em arcos soltos, nunca um anel repartido por igual
    rng = np.random.default_rng(17)
    for k in range(1, n + 1):
        r = R * k / n
        for i in range(2 + k // 2):
            arco = float(rng.uniform(70, 130) / max(2.0, r))
            f.particle(f"moita_{k}_{i}", at=k, burst=int(rng.integers(6, 12)), essential=k == n,
                       shape=ring(round(r * float(rng.uniform(0.9, 0.99)), 2), arc=round(arco, 1),
                                  yaw=round(float(rng.uniform(0, 360)), 1)),
                       offset=(0, 0.16, 0), life=(8, 15), dir="out", speed=(0.06, 0.34), spread=0.09, drag=0.85,
                       size=[[0, 0.2], [1, round(float(rng.uniform(0.55, 0.95)), 2)]], **RED_PUFF)
    f.particle("estouro", at=0, burst=48, shape=ring(0.45), offset=(0, 0.2, 0), life=(9, 15), dir="out", speed=(0.25, 0.5),
               spread=0.1, drag=0.8, size=[[0, 0.2], [1, 0.9]], **RED_PUFF)
    f.particle("lascas", at=0, burst=20, shape=disc(1.3), offset=(0, 0.1, 0), life=(10, 17), dir="up", speed=(0.14, 0.32),
               spread=0.5, **CHIPS)
    f.particle("segunda", at=4, burst=26, shape=ring(1.2), offset=(0, 0.12, 0), life=(9, 15), dir="out", speed=(0.18, 0.34),
               drag=0.86, size=[[0, 0.14], [1, 0.42]], **RED_PUFF)
    f.camera_shake("tremor", at=(0, 11), intensity=smooth([[0, 2.4], [0.4, 1.1], [1, 0]]), range=(4, 12), freq=7, roll=0.3)
    f.sound("som_brado", at=0, sound="oldstories:fx.war_cry_blast", volume=1.0, pitch_var=0.03, source="player")
    f.sound("som_grave", at=0, sound="oldstories:fx.war_cry_weight", volume=1.0, pitch_var=0.03, source="player")
    _vanilla(f, "som_peso", 0, "item.mace.smash_ground_heavy", 0.9, 0.6)
    _vanilla(f, "som_ar", 0, "entity.wind_charge.wind_burst", 0.45, 0.5)
    _vanilla(f, "som_terra", 0, "block.rooted_dirt.break", 0.7, 0.55, surface="break")
    return f


def mark():
    """A marca do provocado: uma coroa baixa de riscos em V, em volta do alto da cabeça. É malha, não luz: vermelho de
    verdade à luz do dia, e com volume de qualquer lado. O raio de projeto é o corpo de 1,8 bloco."""
    f = Fx("war_cry_mark", name="Provocado", radius=1.0, length=34, sustain=(4, 24))
    comum = dict(form="funnel", segments=24, rings=1, profile=[[0, 0.45], [1, 1.0]], texture="oldstories:cry_mark",
                 repeat=(3, 1), spin=0.035, blend="emissive")
    f.mesh("entra", at=(0, 3), essential=True, radius=smooth([[0, 0.75], [1, 0.36]]), height=0.42,
           offset=(0, 2.05, 0), color=BLOOD_HOT, alpha=smooth([[0, 0], [0.4, 1], [1, 1]]), **comum)
    f.mesh("fica", at=(4, 23), essential=True, radius=0.36, height=0.42, offset=(0, 2.05, 0), color="#c9241d", alpha=1.0,
           **comum)
    f.mesh("some", at=(24, 33), essential=True, radius=[[0, 0.36], [1, 0.3]], height=0.42, offset=(0, 2.05, 0),
           color=BLOOD, alpha=smooth([[0, 1], [1, 0]]), **comum)
    return f


def status_fx():
    return {"taunted": {"fx": "oldstories:war_cry_mark"}}


def skill():
    c = CONST

    def forma(anim, batida):
        return {"events.body.anim": f"oldstories:cry_{anim}", "events.body.beat_fx": f"oldstories:war_cry_beat_{batida}"}

    return {
        "name": "Brado",
        "description": "Bate a arma duas vezes e brada: os mobs em volta que ouvem passam a mirar só em você por alguns "
                       "segundos, e você toma menos dano por 6 segundos, menos ainda a cada mob provocado além do primeiro. "
                       "Esquivar no preparo cancela sem custo.",
        "icon": "oldstories:skill_war_cry",
        "cost": {"stamina": c["stamina"]},
        "cooldown_ticks": c["cooldown"][0],
        "target": {"type": "self"},
        "phases": {"cast": {"ticks": c["windup"], "interruptible": False, "fx": "oldstories:war_cry_ready"},
                   "active": {"ticks": 1}},
        "events": [
            {"id": "body", "phase": "active", "tick": 0, "type": "gesture", "anim": "oldstories:cry_chest",
             "windup": c["windup"], "freeze": c["freeze"], "recover": c["recover"], "beats": list(c["beats"]),
             "beat_fx": "oldstories:war_cry_beat_chest", "break_push": 0.7},
            {"id": "taunt", "phase": "active", "tick": 0, "type": "taunt", "radius": c["radius"][0], "height": 6,
             "ticks": c["taunt"][0], "travel": c["travel"], "boss": 0.5, "voices": 5, "fx": "oldstories:war_cry_wave",
             "guard": {"ticks": c["guard"], "percent": c["reduction"][0], "per_mob": c["per_mob"],
                       "per_mob_max": c["per_mob_max"], "allies": False}},
        ],
        "ranks": {
            "max": 5,
            "values": {
                "events.taunt.radius": c["radius"],
                "events.taunt.ticks": c["taunt"],
                "events.taunt.guard.percent": c["reduction"],
                "cooldown_ticks": c["cooldown"],
            },
            "milestones": {
                "3": {"events.taunt.status": {"id": "minecraft:slowness", "ticks": c["slow"]}},
                "5": {"events.taunt.guard.allies": True},
            },
            "notes": {
                "3": "Os provocados ficam 15% mais lentos por 2 segundos.",
                "5": "Os aliados no raio também tomam menos dano.",
            },
        },
        "forms": {
            "shield": forma("shield", "shield"),
            "sword": forma("chest", "chest"), "axe": forma("chest", "chest"), "dagger": forma("chest", "chest"),
            "mace": forma("mace", "mace"), "greatsword": forma("greatsword", "greatsword"), "spear": forma("spear", "spear"),
            "dual_daggers": forma("blade", "blade"), "katar": forma("blade", "blade"),
        },
    }


def sounds():
    k = {"variants": 4, "gain_db": -3.5}
    return [
        Sound("war_cry_beat_shield", "cry", kind="shield", subtitle=("Arma bate no escudo", "Weapon beats on shield"), **k),
        Sound("war_cry_beat_chest", "cry", kind="chest", subtitle=("Punho bate no peito", "Fist beats on chest"), **k),
        Sound("war_cry_beat_ground", "cry", kind="ground", subtitle=("Arma bate no chão", "Weapon pounds the ground"), **k),
        Sound("war_cry_beat_blade", "cry", kind="blade", subtitle=("Lâminas se batem", "Blades clash"), **k),
        Sound("war_cry_blast", "cry", kind="blast", variants=4, gain_db=-2.0, subtitle=("Guerreiro brada", "Warrior bellows")),
        Sound("war_cry_weight", "cry", kind="weight", variants=4, gain_db=-1.0, subtitle=("O chão responde", "The ground answers")),
    ]


# ================================================================================================== texturas


def dust_texture(seed=6):
    """Poeira em pé que emenda dos lados: moitas desiguais, cheias embaixo e rasgadas em cima."""
    rng, w, h = np.random.default_rng(seed), 128, 16      # 5 voltas em 63 blocos: pixel quadrado de ~0,1 bloco
    y, x = np.mgrid[0:h, 0:w] + 0.5
    a = np.zeros((h, w))
    for _ in range(46):
        cx, cy, r = rng.uniform(0, w), h - rng.exponential(3.0), rng.uniform(2.5, 6.5)
        dx = np.abs(x - cx)
        d = np.hypot(np.minimum(dx, w - dx), (y - cy) * 1.2) / r
        a = np.maximum(a, np.clip(1.15 - d, 0, 1) * rng.uniform(0.45, 0.95))
    a = np.round(a * 6) / 6                              # degraus de pixel, não névoa lisa
    tone = 200 + 45 * a[..., None] + rng.uniform(-10, 10, (h, w, 1))
    rgb = np.clip(tone * np.array([1.0, 0.97, 0.92]), 0, 255)
    return Image.fromarray(np.dstack([rgb, a * 235]).round().astype(np.uint8), "RGBA")


def mark_texture():
    """Um V de dois riscos que não se encostam: grosso no alto, afiado embaixo, com o fio de cima mais claro."""
    w, h = 16, 16
    out = np.zeros((h, w, 4))
    for y in range(1, 16):
        t = (y - 1) / 14                                # 0 no alto, 1 na ponta
        for lado in (-1, 1):
            meio = 8 + lado * (5.6 - 4.4 * t)
            larg = 1.9 * (1 - t) ** 0.7 + 0.45
            if lado == 1 and y > 13:                     # um risco mais curto: foi feito à mão
                continue
            for x in range(w):
                if abs(x + 0.5 - meio) <= larg:
                    out[y, x] = (*((255, 255, 255) if (x + 0.5 - meio) * lado < larg - 1.3 else (150, 140, 140)), 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def _icon(shape, tone):
    """Ícone 18×18 com contorno escuro, dobrado para 36."""
    pad = np.pad(shape, 1)
    rim = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~shape
    out = np.zeros((18, 18, 4), np.uint8)
    out[shape, :3], out[shape, 3] = tone[shape], 255
    out[rim] = (34, 18, 18, 255)
    return Image.fromarray(out, "RGBA").resize((36, 36), Image.NEAREST)


def taunted_icon():
    a = np.array(mark_texture())
    s = np.zeros((18, 18), bool)
    s[1:17, 1:17] = a[..., 3] > 0
    y = np.mgrid[0:18, 0:18][0][..., None] / 17
    return _icon(s, (np.array([236, 70, 54]) * (1 - y) + np.array([130, 18, 18]) * y).astype(np.uint8))


def braced_icon():
    """Firme: um peitoral de aço, a luz vindo do alto à esquerda."""
    y, x = np.mgrid[0:18, 0:18] + 0.5
    d = np.abs(x - 9)
    s = (y > 3) & (y < 15) & (d < np.where(y < 7, 6.4, 5.2 - 0.12 * np.maximum(0, y - 7) ** 1.5)) & ~((y < 5.5) & (d < 2.4))
    luz = np.clip(0.95 - 0.03 * (y - 3) - 0.045 * (x - 4), 0.3, 1.0)
    luz = np.where(d < 0.6, luz * 0.62, luz)            # a quilha do peito
    luz = np.where((y > 10) & (y < 11), luz * 0.7, luz)  # a emenda da barriga
    return _icon(s, (luz[..., None] * np.array([206, 212, 220])).astype(np.uint8))


def world_textures():
    return {"fx/cry_wash": Image.new("RGBA", (16, 16), (255, 255, 255, 255)), "fx/cry_dust": dust_texture(),
            "fx/cry_mark": mark_texture(), "mob_effect/taunted": taunted_icon(), "mob_effect/braced": braced_icon()}


_G = "#7d6a48"
_PERTO = {"yaw": 24, "pitch": 20, "ppb": 70, "center": (0.3, 0.8, 0.0)}
PREVIEW = {
    "war_cry_ready": {"seed": 5, "ground": _G, "view": _PERTO},
    **{f"war_cry_beat_{k}": {"seed": 5, "ground": _G, "view": _PERTO} for k in ("shield", "chest", "spear", "greatsword", "mace", "blade")},
    "war_cry_wave": {"seed": 5, "ground": _G, "radius": R, "view": {"yaw": 24, "pitch": 32, "ppb": 21, "center": (0, 0.3, 0)}},
    "war_cry_mark": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 10, "ppb": 90, "center": (0, 1.4, 0)}},
}
