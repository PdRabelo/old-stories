"""Robustez (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.passive(
        "Robustez", "Mais vida máxima.", "oldstories:skill_sturdiness",
        {"max_health_percent": [4, 8, 12, 16, 20]},
        {5: {"combat_health_regen": 50}}, {5: "A vida também volta em combate, à metade do ritmo."})
