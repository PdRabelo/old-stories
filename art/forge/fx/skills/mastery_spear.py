"""Maestria de Lança (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.mastery("spear", "Lança", "oldstories:iron_spear", {"effect_percent_spear": 15},
                     "A lança ignora 45% da defesa.")
