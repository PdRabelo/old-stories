"""Maestria de Escudo (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.passive(
        "Maestria de Escudo", "Bloquear com o escudo custa menos stamina e deixa passar menos dano.", "oldstories:ford_shield",
        {"block_cost_reduction": [6, 12, 18, 24, 30], "block_bonus": [3, 6, 9, 12, 15]},
        {3: {"guard_break_reduction": 50}, 5: {"block_arc_bonus": 30}},
        {3: "A guarda quebrada dura a metade do tempo.", 5: "O bloqueio cobre 30° a mais."})
