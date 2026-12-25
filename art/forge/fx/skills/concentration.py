"""Concentração (`concentration`), passiva do Mago (ficha em `art/forge/fichas/mago_lote.md`)."""
from forge.fx.skills._warrior_passives import passive


def fx():
    return []


def skill():
    return passive(
        "Concentração", "Golpe fraco não interrompe você, e a conjuração fica mais rápida.", "oldstories:skill_concentration",
        {"cast_interrupt_threshold": [3, 6, 9, 12, 15], "cast_speed": [2, 4, 6, 8, 10]},
        {5: {"cast_forgive": 1}}, {5: "Em cada conjuração, o primeiro golpe que interromperia não interrompe."})
