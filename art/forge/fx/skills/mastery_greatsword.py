"""Maestria de Espadão (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.mastery("greatsword", "Espadão", "oldstories:iron_greatsword", {"effect_distance_greatsword": 50},
                     "Derrubar empurra 50% mais longe.")
