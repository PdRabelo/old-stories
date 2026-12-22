"""Segundo Fôlego (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.passive(
        "Segundo Fôlego", "Matar um inimigo devolve stamina.", "oldstories:skill_second_wind",
        {"stamina_on_kill": [6, 9, 12, 15, 18]},
        {5: {"stamina_on_skill_kill": 18}}, {5: "Matar com uma skill devolve o dobro."})
