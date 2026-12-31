"""A conta do refino (docs/REFINO.md): quanto custa chegar a cada nível, quantas armas quebram e quanto a arma cresce.

    python -m forge.lab.balanco.refino        (da pasta art/)

Conta exata (cadeia de Markov), sem sorteio. Os números de baixo são a PROPOSTA; quando o sistema existir, eles moram no JSON do jogo e
isto passa a ler de lá."""
from __future__ import annotations

import json

import numpy as np

from ..calc import DADOS

#: para o nível n: (chance, o que a falha faz, minério, moedas, quanto os números do item somam)
#: falha: "fica", "desce" (um nível), "quebra"
PASSOS = {
    1: (1.00, "fica", 1, 5, 0.03), 2: (0.95, "fica", 1, 8, 0.03), 3: (0.90, "fica", 1, 12, 0.03), 4: (0.85, "fica", 1, 16, 0.03),
    5: (0.75, "desce", 2, 30, 0.04), 6: (0.65, "desce", 2, 40, 0.04), 7: (0.55, "desce", 2, 55, 0.04),
    8: (0.45, "quebra", 4, 90, 0.05), 9: (0.35, "quebra", 4, 130, 0.05), 10: (0.25, "quebra", 4, 180, 0.06),
}
FERREIRO = 0.10          # o mais que um ferreiro jogador soma à chance (nível e passada perfeita)


def caminho(ate: int, protege: int = 99, bonus: float = 0.0, de: int = 0) -> dict:
    """O gasto médio para levar uma arma até `ate`. `protege`: usa o item raro nas tentativas a partir deste nível (a arma fica onde está em vez
    de quebrar). Quebrou = começa outra do zero. Resolve E = custo + soma(p * E do próximo estado)."""
    n = ate                                                       # estados 0..ate-1
    A, custo = np.eye(n), np.zeros((n, 5))                         # minério, moedas, tentativas, raros, quebras
    for i in range(n):
        p, falha, minerio, moedas, _ = PASSOS[i + 1]
        p = min(1.0, p + bonus)
        guarda = falha == "quebra" and i + 1 >= protege
        custo[i] = (minerio, moedas, 1, guarda, (1 - p) * (falha == "quebra" and not guarda))
        if i + 1 < n:
            A[i, i + 1] -= p
        volta = i if falha == "fica" or guarda else i - 1 if falha == "desce" else 0
        A[i, volta] -= 1 - p
    e = np.linalg.solve(A, custo)[de]
    return dict(zip(("minerio", "moedas", "tentativas", "raros", "quebras"), e))


def cresce(nivel: int) -> float:
    return 1 + sum(PASSOS[k][4] for k in range(1, nivel + 1))


def _personagem(nivel: int, atributo: str) -> dict:
    """O dano por ponto de poder do personagem de referência: dois terços dos pontos no atributo principal."""
    regra = json.loads((DADOS / "combat" / "default.json").read_text(encoding="utf-8"))
    soma = json.loads((DADOS / "attribute" / f"{atributo}.json").read_text(encoding="utf-8"))["per_point"]
    pontos = 1 + round((nivel - 1) * 3 * 2 / 3)
    return regra["base"].get("physical_max", 0) + pontos * soma["physical_max"] if atributo == "strength" else pontos * soma["magic_power"]


def main() -> None:
    print("até   sem proteção: minério moedas tentativas armas perdidas | item raro do +8 em diante: minério moedas raros | ferreiro (+10 pontos), com raro")
    for n in (4, 5, 7, 8, 9, 10):
        a, b, c = caminho(n), caminho(n, 8), caminho(n, 8, FERREIRO)
        print(f"+{n:<3} {a['minerio']:8.0f} {a['moedas']:8.0f} {a['tentativas']:8.1f} {a['quebras']:8.1f} | {b['minerio']:6.0f} {b['moedas']:7.0f} {b['raros']:5.1f}"
              f" | {c['minerio']:6.0f} {c['moedas']:7.0f} {c['raros']:5.1f}")
    print("\nquanto o golpe cresce (dano do personagem inteiro, não só da arma)")
    for nome, base, atr in (("ferro, ataque 4", 4, "strength"), ("aço, ataque 5", 5, "strength"), ("Galho, Poder 11", 11, "intelligence"),
                            ("Chamuscado, Poder 13", 13, "intelligence")):
        for nivel in (6, 12, 20):
            corpo = _personagem(nivel, atr)
            # quantos níveis de personagem dão o mesmo tanto de dano
            um = (_personagem(nivel + 3, atr) - corpo) / 3
            linha = [f"+{r}: {base * (cresce(r) - 1) / (corpo + base):4.0%} (~{base * (cresce(r) - 1) / um:.1f} nv)" for r in (4, 7, 10)]
            print(f"  {nome:22} nível {nivel:2}: " + "  ".join(linha))


if __name__ == "__main__":
    main()
