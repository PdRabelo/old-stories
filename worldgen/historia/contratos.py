"""Contratos da Guilda (Q5, docs/HISTORIA_MODELO.md seção 13): o alvo de cada contrato, a quem se entrega, quais
contratos um quadro sorteia e o sorteio em si.

O sorteio é o mesmo do mod (`ContractBoards.draw` em Java), número a número: os dois usam o gerador de
`java.util.Random`, com semente `misturar(hash(quadro) * 31 + janela)`. Assim um teste aqui diz o que o jogo vai mostrar.
"""
from __future__ import annotations

from .carregar import Historia, Quadro, Quest

LIMITE_ATIVOS = 3          # contratos ativos por jogador (seção 13.3)


def alvo(q: Quest) -> str:
    """O que o contrato pede, para o sorteio não repetir: 'matar:oldstories:lobo', 'coletar:...', 'falar:npc'."""
    o = q.objetivos[0] if q.objetivos else None
    return f"{o.tipo}:{o.alvo}" if o else f"contrato:{q.id}"


def contratos_do_quadro(h: Historia, quadro: Quadro) -> list[str]:
    """Os ids que o quadro sorteia: a lista dele, ou todos os contratos vivos da região (em ordem de id)."""
    if quadro.contratos is not None:
        return list(quadro.contratos)
    return sorted(c.id for c in h.contratos.values() if c.regiao == quadro.regiao and not c.aposentada)


def quadros_do_contrato(h: Historia, cid: str) -> list[Quadro]:
    return [b for b in sorted(h.quadros.values(), key=lambda b: b.id) if cid in contratos_do_quadro(h, b)]


def entrega(h: Historia, q: Quest) -> tuple[str | None, str | None]:
    """(NPC que recebe, problema). Sem 'entrega' no contrato, vale o atendente do quadro que o sorteia."""
    if q.entrega:
        return q.entrega, None
    atendentes = {b.atendente for b in quadros_do_contrato(h, q.id)}
    if not atendentes:
        return None, "nenhum quadro sorteia este contrato e ele não tem 'entrega'"
    if None in atendentes:
        return None, "o quadro que o sorteia não tem 'atendente'; ponha 'entrega' no contrato ou 'atendente' no quadro"
    if len(atendentes) > 1:
        return None, (f"está em quadros com atendentes diferentes ({', '.join(sorted(atendentes))}); "
                      f"diga 'entrega' no contrato")
    return atendentes.pop(), None


# --------------------------------------------------------------------------------------------- sorteio

_MASK48 = (1 << 48) - 1


class JavaRandom:
    """java.util.Random (o mesmo gerador do mod)."""

    def __init__(self, seed: int):
        self.seed = (seed ^ 0x5DEECE66D) & _MASK48

    def _next(self, bits: int) -> int:
        self.seed = (self.seed * 0x5DEECE66D + 0xB) & _MASK48
        r = self.seed >> (48 - bits)
        return r - (1 << bits) if r >= 1 << (bits - 1) else r      # int de 32 bits com sinal

    def next_int(self, bound: int) -> int:
        if bound <= 0:
            raise ValueError("bound")
        if bound & -bound == bound:
            return (bound * (self._next(31) & 0x7FFFFFFF)) >> 31
        while True:
            bits = self._next(31) & 0x7FFFFFFF
            val = bits % bound
            if bits - val + (bound - 1) < 1 << 31:
                return val


def java_hash(s: str) -> int:
    h = 0
    for ch in s:
        h = (31 * h + ord(ch)) & 0xFFFFFFFF
    return h - (1 << 32) if h >= 1 << 31 else h


def _long(x: int) -> int:
    x &= (1 << 64) - 1
    return x - (1 << 64) if x >= 1 << 63 else x


def misturar(x: int) -> int:
    """splitmix64 (ContractBoards.mix): sementes vizinhas (janelas seguidas) dariam primeiros números parecidos
    no java.util.Random; misturadas, não."""
    m = (1 << 64) - 1
    z = (x + 0x9E3779B97F4A7C15) & m
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & m
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & m
    return _long(z ^ (z >> 31))


def semente(quadro: str, janela: int) -> int:
    return misturar(_long(java_hash(quadro) * 31 + janela))


def janela(epoca_segundos: int, horas: int, fuso_segundos: int = 0) -> int:
    """A janela de sorteio: troca a cada `horas` horas do relógio local do servidor (0 h, 6 h, 12 h, 18 h)."""
    return (epoca_segundos + fuso_segundos) // (horas * 3600)


def sortear(quadro: str, janela_: int, vagas: int, candidatos: list[tuple[str, str, int]],
            anteriores: set[str] = frozenset()) -> list[str | None]:
    """Uma vaga por vez: sem repetir alvo na mesma janela nem o alvo da janela anterior (se faltar, a regra da
    janela anterior cede; se ainda faltar, a vaga fica vazia). `candidatos` = [(id, alvo, peso)] já filtrados
    (vivos e com 'quando' valendo), na ordem de id."""
    rnd = JavaRandom(semente(quadro, janela_))
    usados: set[str] = set()
    out: list[str | None] = []
    for _ in range(vagas):
        opcoes = [c for c in candidatos if c[1] not in usados and c[1] not in anteriores]
        if not opcoes:
            opcoes = [c for c in candidatos if c[1] not in usados]
        if not opcoes:
            out.append(None)
            continue
        r = rnd.next_int(sum(c[2] for c in opcoes))
        for cid, a, peso in opcoes:
            if r < peso:
                out.append(cid)
                usados.add(a)
                break
            r -= peso
    return out
