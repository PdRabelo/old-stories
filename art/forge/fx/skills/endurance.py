"""Fôlego (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.passive(
        "Fôlego", "Mais stamina, e ela volta mais rápido.", "oldstories:skill_endurance",
        {"max_stamina": [8, 16, 24, 32, 40], "stamina_regen_percent": [5, 10, 15, 20, 25]},
        {5: {"dodge_cost_reduction": 5}}, {5: "A esquiva custa 5 de stamina a menos."})
