"""Sangue Quente (`_warrior_passives.py`)."""
from forge.fx.skills import _warrior_passives as w


def fx():
    return []


def skill():
    return w.passive(
        "Sangue Quente", "Mais dano com menos da metade da vida, e o dobro disso com menos de um quarto.", "oldstories:skill_hot_blood",
        {"damage_below_half": [3, 6, 9, 12, 15], "damage_below_quarter": [3, 6, 9, 12, 15]},
        {5: {"attack_speed_below_quarter": 10}}, {5: "Com menos de um quarto da vida, você ataca 10% mais rápido."})
