"""As passivas do Guerreiro (docs/CLASSE_GUERREIRO.md seção 4). Só números no personagem: sem visual nem som.

Cada skill é um módulo de uma linha (`mastery_sword.py`, `endurance.py`...) que chama `mastery` ou escreve a sua tabela
com `passive`. As chaves são as de `CharacterStats` (Java).
"""
from __future__ import annotations


def passive(name, description, icon, stats, milestones=None, notes=None):
    """`stats`: {chave: [um número por rank]}. `milestones`: {rank: {chave: valor}}, com a nota de cada um."""
    ranks = {"max": 5, "values": {f"passive.stats.{k}": v for k, v in stats.items()}}
    if milestones:
        ranks["milestones"] = {str(r): {f"passive.stats.{k}": v for k, v in patch.items()}
                               for r, patch in milestones.items()}
        ranks["notes"] = {str(r): t for r, t in notes.items()}
    return {
        "name": name,
        "description": description,
        "icon": icon,
        "passive": {"stats": {k: v[0] for k, v in stats.items()}},
        "ranks": ranks,
    }


def mastery(family, weapon, icon, bonus, note):
    """Maestria de arma: dano e velocidade só com a família; no rank 5 o efeito da arma fica mais forte (`bonus`)."""
    return passive(f"Maestria de {weapon}", f"{weapon} na mão: mais dano e golpes mais rápidos.", icon,
                   {f"damage_{family}": [4, 8, 12, 16, 20], f"attack_speed_{family}": [2, 4, 6, 8, 10]},
                   {5: bonus}, {5: note})
