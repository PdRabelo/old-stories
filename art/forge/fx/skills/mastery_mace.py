"""Maestria de Maça (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.mastery("mace", "Maça", "oldstories:iron_mace", {"effect_ticks_mace": 5},
                     "O atordoamento dura mais.")
