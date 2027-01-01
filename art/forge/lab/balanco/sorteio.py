"""A conta do sorteio de equipamento (docs/REFINO.md 6.1): quanto uma peça boa bate a mais que a comum, e quantas peças até a primeira obra-prima.

    python -m forge.lab.balanco.sorteio       (da pasta art/)

Conta exata, lida do JSON do jogo. A arma é comparada no dano por segundo do personagem inteiro (ataque, Força, crítico e velocidade), na média e com
os melhores bônus no máximo; a régua é o refino: quanto +4 e +7 dão na mesma arma."""
from __future__ import annotations

import json
from itertools import combinations

from ..calc import DADOS
from .refino import _personagem, cresce

le = lambda p: json.loads((DADOS / p).read_text(encoding="utf-8"))
REGRA, BASE = le("roll/default.json"), le("combat/default.json")["base"]
TIERS = {t["id"]: t["stats"] for t in le("forge_workshop/default.json")["quality"]["tiers"]}
FORCA, INTELIGENCIA = le("attribute/strength.json")["per_point"]["physical_max"], le("attribute/intelligence.json")["per_point"]["magic_power"]
AGIL = le("attribute/agility.json")["per_point"]["attack_speed"]


def dps(corpo: float, arma: float, qualidade: str = "common", bonus: dict | None = None, refino: int = 0, magia: bool = False) -> float:
    """Dano por segundo relativo. Precisão e mana não entram: valem conforme o mob e a duração da luta."""
    b = bonus or {}
    poder = corpo + arma * TIERS[qualidade] * cresce(refino)
    if magia:
        return (poder + b.get("intelligence", 0) * INTELIGENCIA) * (1 + b.get("cast_speed", 0) / 100)
    golpe = poder + b.get("strength", 0) * FORCA
    return golpe * (1 + b.get("crit_chance", 0) / 100 * BASE["crit_bonus"] / 100) * (1 + (b.get("attack_speed", 0) + b.get("agility", 0) * AGIL) / 100)


def casos(linha: dict, quantos: int, corpo: float, arma: float, qualidade: str, magia: bool) -> tuple[float, float]:
    """(a média de todos os sorteios, com cada bônus no meio da faixa; o melhor sorteio, tudo no máximo), contra a mesma peça comum."""
    comum = dps(corpo, arma, magia=magia)
    jogos = list(combinations(linha["bonuses"], quantos)) or [()]
    medio = [dps(corpo, arma, qualidade, {b["stat"]: (b["min"] + b["max"]) / 2 for b in j}, magia=magia) / comum for j in jogos]
    cheio = [dps(corpo, arma, qualidade, {b["stat"]: b["max"] for b in j}, magia=magia) / comum for j in jogos]
    return sum(medio) / len(medio) - 1, max(cheio) - 1


def main() -> None:
    pesos = {q["id"]: q["weight"] for q in REGRA["qualities"]}
    for sorte in (0, 20):
        p = {q: w * (1 if q == "common" else 1 + sorte * REGRA["luck"] / 100) for q, w in pesos.items()}
        print(f"Sorte {sorte:2}: " + "  ".join(f"{q} {v / sum(p.values()):.1%}" for q, v in p.items()), f"  (uma obra-prima a cada {sum(p.values()) / p['masterwork']:.0f} peças)")
    for nome, familia, arma, atributo in (("arma de ferro", "mace", 4, "strength"), ("adaga de ferro", "dagger", 4, "strength"), ("Cajado do Galho", "staff", 11, "intelligence")):
        linha = next(l for l in REGRA["lines"] if ("focus" if familia == "staff" else "weapon") in l["types"] and familia in l.get("families", [familia]))
        magia = familia == "staff"
        for nivel in (6, 12, 20):
            corpo = _personagem(nivel, atributo)
            partes = []
            for q in REGRA["qualities"][1:]:
                medio, cheio = casos(linha, q["bonuses"], corpo, arma, q["id"], magia)
                partes.append(f"{q['id']} {medio:+5.1%} (máx {cheio:+5.1%})")
            comum = dps(corpo, arma, magia=magia)
            regua = "  ".join(f"+{r} {dps(corpo, arma, refino=r, magia=magia) / comum - 1:+.1%}" for r in (4, 7))
            print(f"  {nome:16} nível {nivel:2}: " + "  ".join(partes) + f"  | refino {regua}")


if __name__ == "__main__":
    main()
