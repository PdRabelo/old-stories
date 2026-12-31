"""O comportamento das skills do lote do Mago (ficha: `art/forge/fichas/mago_lote.md`; eventos: `docs/FORJA_EFEITOS_V2.md`, "Lote do
Mago"). Uma função por skill, que recebe o `CONST` do módulo visual:

    from forge.fx.skills import _mage_skills as m
    def skill():
        return m.water_bubble(CONST)

Os números que o módulo visual já tem vêm do `CONST` dele; o que só o jogo usa está aqui.
"""
from __future__ import annotations

SPELL, SWIFT, BURN = "oldstories:spell", "oldstories:vortex", "oldstories:burn"
#   SWIFT não respeita os ticks de proteção do vanilla: o golpe que vem 5 ticks depois de outro (Esmagar), ou no mesmo tick
#   (o estouro da bolha que a terra rompeu), se perderia inteiro
ONCE = 400               # hit_interval mais longo que a skill: um acerto só por mob


#: o gesto do corpo ao conjurar (forge/melee/golpes/staff.py)
STYLE = {"arcane_barrier": "ward", "arcane_blink": "ward", "stone_lance": "thrust", "tremor": "slam", "crush": "slam",
         "water_bubble": "thrust", "whirlwind": "raise"}


def _id(name):
    return f"oldstories:{name}"


def _status(ident, ticks, amplifier=0):
    out = {"id": ident if ":" in ident else _id(ident), "ticks": ticks}
    return {**out, "amplifier": amplifier} if amplifier else out


def _event(ident, kind, phase="active", tick=0, **kw):
    return {"id": ident, "phase": phase, "tick": tick, "type": kind, **kw}


def _skill(name, description, ident, mana, cooldown, target, phases, events, values, milestones, notes):
    """`mana` e `cooldown`: um número, ou um por rank."""
    first = lambda v: v[0] if isinstance(v, (list, tuple)) else v                       # noqa: E731
    ranked = {"cost.mana": mana, "cooldown_ticks": cooldown, **values}
    return {
        "name": name, "description": description, "icon": _id(f"skill_{ident}"), "cast_style": _id(STYLE[ident]), "cost": {"mana": first(mana)},
        "cooldown_ticks": first(cooldown), "target": target, "phases": phases, "events": events,
        "ranks": {"max": 5, "values": {k: list(v) for k, v in ranked.items() if isinstance(v, (list, tuple))},
                  "milestones": {str(k): v for k, v in milestones.items()}, "notes": {str(k): v for k, v in notes.items()}},
    }


# ================================================================================================== Arcano

def arcane_barrier(c):
    e = "events.shield"
    wide = _id(c["break_fx"][2])
    return _skill(
        "Barreira Arcana", "Uma casca de vidro rúnico absorve o dano. Quando a quebram, os cacos afastam quem está perto.",
        "arcane_barrier", c["mana"], c["cooldown"], {"type": "self", "radius": c["push_radius"][0]}, {"active": {"ticks": 1}},
        [_event("shield", "shield", amount={"power": c["shield_power"][0]}, duration_ticks=c["duration"][0],
                fx=_id("arcane_barrier_shell"), fx_hit=_id("arcane_barrier_hit"), fx_break=_id(c["break_fx"][0]),
                fx_stages=[{"below": round(c["cracked_at"], 4), "fx": _id("arcane_barrier_shell_cracked")},
                           {"below": round(c["failing_at"], 4), "fx": _id("arcane_barrier_shell_failing")}],
                break_push={"radius": c["push_radius"][0], "strength": [[0, 0.5], [1, 0.15]], "lift": 0.1, "max_speed": 0.5})],
        {f"{e}.amount.power": c["shield_power"], f"{e}.duration_ticks": c["duration"], f"{e}.break_push.radius": c["push_radius"]},
        {3: {f"{e}.fx_break": wide, f"{e}.break_push.strength": [[0, 0.7], [1, 0.3]], f"{e}.break_push.max_speed": 0.7},
         5: {f"{e}.break_mana": c["refund"]}},
        {3: "A quebra empurra a 4 blocos, e mais longe.", 5: "Quando a barreira quebra, você recupera 12 de mana."})


def arcane_blink(c):
    return _skill(
        "Piscar", "Você some e aparece alguns blocos adiante, para onde estiver andando. Não atravessa parede.",
        "arcane_blink", c["mana"], c["cooldown"], {"type": "self"}, {"active": {"ticks": 1}},
        [_event("blink", "blink", distance=c["distance"][0], through_mobs=False, fx_out=_id("arcane_blink_out"),
                fx_path=_id("arcane_blink_path"), fx_in=_id("arcane_blink_in"))],
        {"events.blink.distance": c["distance"]},
        {c["through_rank"]: {"events.blink.through_mobs": True}, c["charges_rank"]: {"charges": 2}},
        {c["through_rank"]: "Atravessa monstros no caminho.", c["charges_rank"]: "Guarda 2 usos."})


# ================================================================================================== Terra

def stone_lance(c):
    e = "events.lance"
    return _skill(
        "Lança de Pedra", "Segure para arrancar pedras do chão e montar a lança; solte para atirar. Cheia, ela bate mais e vai mais longe.",
        "stone_lance", c["mana"], c["cooldown"], {"type": "self", "lock": "release"},
        {"cast": {"ticks": c["charge"][0], "interruptible": True, "fx": _id("stone_lance_charge"), "on": "caster",
                  "charge": {"min_ticks": c["charge_min"], "hold_ticks": c["hold_max"], "power": c["power_min"],
                             "range": round(c["range_min"] / c["range"], 3), "scale": c["flight_scale"][0],
                             "fx_full": _id("stone_lance_hold"), "fx_ticks": c["charge_ref"]}},
         "active": {"ticks": 1}},
        [_event("throw", "fx", fx=_id("stone_lance_throw"), at="caster"),
         _event("lance", "projectile", element="earth", damage={"power": c["power"][0]}, speed=c["speed"], range=c["range"],
                muzzle=list(c["muzzle"]), pierce=c["pierce"][0], fx=_id("stone_lance_flight"), fx_pierce=_id("stone_lance_pierce"),
                fx_impact=_id("stone_lance_impact"), fx_stick=_id("stone_lance_body"))],
        {f"{e}.damage.power": c["power"], "phases.cast.ticks": c["charge"]},
        {3: {f"{e}.pierce": c["pierce"][2]},
         5: {f"{e}.status_full": _status("cracked", c["crack_ticks"], 14)}},
        {3: "Atravessa 2 alvos.", 5: "Cheia, deixa o alvo Rachado: 15% menos defesa por 5 s."})


def tremor(c):
    hit = {"every": 1, "shape": "zone", "height": 3.0, "hit_interval": ONCE}
    marcos = {r: {"phases.cast.fx": _id("tremor_cast" + c["suffix"][r - 1]), "events.wave.fx": _id("tremor_wave" + c["suffix"][r - 1])}
              for r in (2, 3, 4, 5)}
    marcos[3]["target.radius"] = c["radii"][2]
    marcos[5]["events.air.status.ticks"] = c["airborne"][4]
    return _skill(
        "Tremor", "Você bate o pé e uma onda de terra corre em linha, ferindo e jogando para o ar quem estiver no caminho.",
        "tremor", c["mana"], c["cooldown"], {"type": "self", "range": c["distance"][0], "radius": c["radii"][0]},
        {"cast": {"ticks": c["cast"], "interruptible": True, "fx": _id("tremor_cast"), "on": "caster"},
         "active": {"ticks": c["actives"][0]}, "recover": {"ticks": c["recover"]}},
        [_event("wave", "fx", fx=_id("tremor_wave"), at="caster"),
         _event("zone", "spawn_zone", fx=_id("tremor_zone"), at="caster"),
         _event("run", "move_zone", mode="straight", speed=c["speed"], blocked="end"),
         _event("hit", "damage", tick=c["hit_from"], amount={"power": c["power"][0]}, element="earth", damage_type=SPELL, **hit),
         _event("air", "status", tick=c["hit_from"], status=_status("airborne", c["airborne"][0]), **hit),
         _event("lift", "push", tick=c["hit_from"], strength=0.0, lift=c["knockup"], forward=c["shove"], max_speed=0.6, **hit)],
        {"events.hit.amount.power": c["power"], "target.range": c["distance"], "phases.active.ticks": c["actives"]},
        marcos, {3: "A onda fica com 4 blocos de largura.", 5: "Quem a onda levanta fica 2 segundos No ar."})

def crush(c):
    """A skill que a reação No ar + terra conjura no alvo (`reactions`)."""
    return {
        "name": "Esmagar", "description": "Terra em quem está No ar: punhos de pedra o cravam no chão.", "icon": _id("skill_crush"), "cast_style": _id(STYLE["crush"]),
        "cost": {"mana": 0}, "cooldown_ticks": 20, "target": {"type": "ground", "range": 16, "radius": c["radius"]},
        "phases": {"active": {"ticks": c["land"] + 1}},
        "events": [
            {**_event("fists", "fx", fx=_id("crush"), at="target", radius=c["radius"]), "if": "!large"},
            {**_event("fists_large", "fx", fx=_id("crush_large"), at="target", radius=c["radius_large"]), "if": "large"},
            _event("slam", "slam", shape="subject", delay=c["close"], speed=round(c["lift"] / c["drop"], 3), stun=c["stun"]),
            _event("hit", "damage", tick=c["land"], shape="subject", amount={"power": c["power"]}, element="earth", damage_type=SWIFT,
                   react=False)],
    }


def crush_reactions():
    return {"crush": {"when": {"status": _id("airborne"), "element": "earth"}, "consume": True, "cast": _id("crush"), "priority": 10}}


# ================================================================================================== Água

def water_bubble(c):
    e = "events.bubble.capture"
    presa = [t + c["rise_at"] + c["rise"] for t in c["hold"]]        # `hold` = já boiando; o `ticks` da captura conta do contato
    return _skill(
        "Bolha d'Água", "Uma bolha engole o primeiro monstro e o ergue. No fim ela estoura e molha todos em volta.",
        "water_bubble", c["mana"], c["cooldown"], {"type": "self"}, {"active": {"ticks": 1}},
        [_event("cast", "fx", fx=_id("water_bubble_cast"), at="caster"),
         _event("bubble", "projectile", element="water", speed=c["speed"], range=c["range"], muzzle=list(c["muzzle"]),
                fx=_id("water_bubble_flight"), capture={
                    "ticks": presa[0], "rise_delay": c["rise_at"], "rise_ticks": c["rise"], "fx": _id("water_bubble_hold"), "fx_tremble": _id("water_bubble_tremble"),
                    "tremble_ticks": c["tremble"], "margin": 0.1,            # corpo de 1,8 = raio 1, o de projeto do efeito
                    "burst": {"radius": c["radii"][0], "height": 3.0, "amount": {"power": c["power"][0]}, "element": "water",
                              "damage_type": SWIFT, "wet_ticks": c["wet_ticks"], "fx": _id("water_bubble_burst")},
                    "refused_status": _status("minecraft:slowness", c["boss_slow"], 1)})],
        {f"{e}.ticks": presa, f"{e}.burst.amount.power": c["power"], f"{e}.burst.radius": c["radii"]},
        {c["recast_rank"]: {f"{e}.recast": True, f"{e}.burst.fx": _id("water_bubble_burst_wide")},
         c["second_rank"]: {f"{e}.extra": 1, f"{e}.extra_range": c["second_range"]}},
        {c["recast_rank"]: "Use de novo para estourar na hora, de graça.",
         c["second_rank"]: "Prende também o monstro mais perto do primeiro."})


# ================================================================================================== Ar

#: o puxão do Redemoinho na borda, por rank (blocos/tick somados a cada 2 ticks)
PULL = [0.06, 0.07, 0.08, 0.09, 0.10]
AIR_TICKS = 40           # No ar: uma vez por mob e por conjuração; depois só o puxão
FLAMES = {"ticks": 80, "amplifier": 7}


def whirlwind(c, wildfire=36):
    """`wildfire`: o dano do Incêndio, em % do Poder Mágico (`wildfire.CONST`)."""
    zona = {"shape": "zone", "height": c["height"]}
    fogo = _status("burning", FLAMES["ticks"], FLAMES["amplifier"])
    return _skill(
        "Redemoinho", "Um ciclone baixo puxa e levanta quem está perto. Se pega alguém Queimando, vira fogo.",
        "whirlwind", c["mana"], c["cooldown"], {"type": "ground", "range": c["range"], "radius": c["radius"]},
        {"cast": {"ticks": c["cast"], "interruptible": True, "fx": _id("whirlwind_cast"), "on": "caster"},
         "active": {"ticks": c["active"][0]}},
        [_event("zone", "spawn_zone", fx=_id("whirlwind_zone"), at="target"),
         _event("fire", "transform_zone", every=1, status=_id("burning"), skills=[_id("fireball")], fx=_id("whirlwind_fire_zone"),
                mark="fire", height=c["height"], then=[
                    {"type": "fx", "fx": _id("whirlwind_ignite"), "at": "zone"},
                    {"type": "damage", **zona, "amount": {"power": wildfire}, "element": "fire", "damage_type": BURN, "react": False}]),
         _event("air", "status", every=1, **zona, status=_status("airborne", AIR_TICKS), hit_interval=ONCE),
         {**_event("burn", "status", every=1, **zona, status=fogo, hit_interval=40), "if": "fire"},
         _event("pull", "pull", every=2, **zona, strength=[[0, 0.0], [0.35, 0.04], [1, PULL[0]]], swirl=[[0, 0.03], [1, 0.05]],
                max_speed=0.45),
         _event("hit", "damage", every=c["every"], **zona, amount={"power": c["power"][0]}, element="wind", damage_type=SWIFT,
                react=False)],
        {"events.hit.amount.power": c["power"], "phases.active.ticks": c["active"], "events.pull.strength.2.1": PULL},
        {c["move_rank"]: {"events.+": _event("walk", "move_zone", mode="follow", speed=c["move_speed"], range=c["range"])},
         c["wide_rank"]: {"target.radius": c["radius_wide"], "events.zone.fx": _id("whirlwind_zone_wide"),
                          "events.fire.fx": _id("whirlwind_fire_zone_wide")}},
        {c["move_rank"]: "Anda devagar até o inimigo mais perto.", c["wide_rank"]: "Cresce para 3,5 blocos de raio."}) \
        | {"telegraph": {"fx": _id("whirlwind_mark")}}
