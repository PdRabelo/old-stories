"""Fluxo de Mana (`mana_flow`), passiva do Mago (ficha em `art/forge/fichas/mago_lote.md`)."""
from forge.fx.skills._warrior_passives import passive

CALM_TICKS = 40          # sem conjurar por 2 s


def fx():
    return []


def skill():
    return passive(
        "Fluxo de Mana", "A mana volta mais depressa, em combate também.", "oldstories:skill_mana_flow",
        {"mana_regen": [0.4, 0.8, 1.2, 1.6, 2.0]},
        {5: {"mana_calm_ticks": CALM_TICKS, "mana_calm_bonus": 100}},
        {5: "Depois de 2 s sem conjurar, a mana volta em dobro."})
