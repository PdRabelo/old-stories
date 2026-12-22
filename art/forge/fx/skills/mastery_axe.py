"""Maestria de Machado (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.mastery("axe", "Machado", "oldstories:iron_war_axe", {"effect_stacks_axe": 2},
                     "O sangramento acumula até 5 vezes.")
