"""Furacão em Marcha (`tornado_march`): o mesmo furacão do `tornado.py`, só que nasce aos pés do mago e avança em
linha reta na direção da mira, levantando o que encontra pelo caminho. O `tornado` (zona errante no ponto mirado)
fica guardado para uso futuro (zona de controle).

Jogo (`skill()`): conjuração de 0,75 s (sem telegrafia: o que se lê é a direção, e o funil nasce no mago); a zona
nasce aos pés do conjurador e anda a `speed` blocos por tick por `active` ticks (~15 blocos), na direção em que ele
mirava ao começar a conjurar. Esbarrou em parede ou buraco fundo: se desfaz ali (toca a saída). Puxão, ergue e dano
são os mesmos do `tornado` (mesmas constantes): quem está no caminho é arrastado para dentro, sobe, gira junto e cai
quando ele passa ou acaba.

Visual e som: os do `tornado` (`oldstories:tornado_zone`), já instalados; este módulo não gera efeito próprio.
"""
from __future__ import annotations

from forge.fx.skills import tornado

CONST = {
    "radius": tornado.CONST["radius"],
    "cast": tornado.CONST["cast"],
    "active": 100,          # 5 s andando
    "recover": 10,
    "speed": 0.15,          # blocos por tick (3 por segundo): ~15 blocos no total
}


def fx():
    return []


def skill():
    c = CONST
    base = tornado.skill()
    pull_damage = [e for e in base["events"] if e["type"] in ("damage", "pull")]
    return {
        "name": "Furacão em Marcha",
        "icon": "minecraft:wind_charge",
        "cost": {"mana": 45},
        "cooldown_ticks": 200,
        "target": {"type": "self", "radius": c["radius"]},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True},
            "active": {"ticks": c["active"]},
            "recover": {"ticks": c["recover"]},
        },
        "events": [
            {"phase": "active", "tick": 0, "type": "spawn_zone", "fx": "oldstories:tornado_zone", "at": "caster"},
            {"phase": "active", "tick": 0, "type": "move_zone", "mode": "straight", "speed": c["speed"],
             "blocked": "end"},
            *pull_damage,
        ],
    }
