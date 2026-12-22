"""Maestria de Espada (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.mastery("sword", "Espada", "oldstories:short_sword", {"effect_chance_sword": 15},
                     "A espada faz sangrar com mais frequência.")
