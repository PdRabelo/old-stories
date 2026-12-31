"""Átomos de condição e de efeito (docs/HISTORIA_MODELO.md seção 3).

Condição: uma lista em que todos os itens valem. Cada item é um átomo em texto curto ("nivel >= 3",
"quest road_threat concluida", "marco camp_cleared", "escolha mina = norte", "faccao guilda >= 20",
"classe mage", "classe mage+", "evento feira", "regiao campina <= inquieta", "moedas >= 10", "profissao smithing",
"profissao mining >= 10", "sem coleta", "sem oficio", "alugando ferreiro", "penhor ferreiro") ou um dicionário
{nao: <átomo ou lista>} / {qualquer: [átomos]}.

Efeito: "marco x", "xp 80", "moedas 20", "item minecraft:bread x3", "faccao guilda +10", "classe elementalist",
"inicia road_threat", "loja merchant", "evento feira", "regiao campina sitiada", "aprende smithing" (profissão,
docs/OFICIOS_FERRARIA.md seção 4), "aluga forja", "prorroga forja", "resgata penhor" (aluguel da forja do NPC que
fala, docs/OFICIOS_FERRARIA.md seção 15), ou {item: <id ou objeto>, x: 2}.

"alugando <npc>" vale com o contrato de aluguel ativo com aquele NPC; "penhor <npc>" vale quando ele guarda peças do
jogador no penhor. O id é o do NPC e o do forge_rental/<npc>.json.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

ESTADOS_QUEST = ("disponivel", "nao_iniciada", "ativa", "pronta", "concluida")
ESTADOS_REGIAO = ("prospera", "inquieta", "ameacada", "sitiada", "corrompida")

ID = r"[a-z0-9_]+"
NSID = r"[a-z0-9_.-]+:[a-z0-9_/.-]+"


class ErroDeSintaxe(ValueError):
    pass


@dataclass(frozen=True)
class Atomo:
    tipo: str            # nivel moedas quest marco escolha faccao classe evento regiao profissao vaga aluguel penhor
    alvo: str = ""       # id (quest, marco, escolha, facção, classe, evento, região)
    op: str = ""         # comparador, estado da quest, ou "+" na classe (com evoluções)
    valor: object = None  # número, opção da escolha ou estado da região
    texto: str = ""

    def __str__(self):
        return self.texto


@dataclass(frozen=True)
class Nao:
    itens: tuple
    texto: str = ""

    def __str__(self):
        return "nao: " + ", ".join(str(i) for i in self.itens)


@dataclass(frozen=True)
class Qualquer:
    itens: tuple
    texto: str = ""

    def __str__(self):
        return "qualquer: " + " | ".join(str(i) for i in self.itens)


_ATOMOS = [
    ("nivel", re.compile(r"^nivel\s*(>=|<=|==|>|<)\s*(\d+)$")),
    ("moedas", re.compile(r"^moedas\s*(>=|<=|==|>|<)\s*(\d+)$")),
    ("quest", re.compile(rf"^quest\s+({ID})\s+({'|'.join(ESTADOS_QUEST)})$")),
    ("marco", re.compile(rf"^marco\s+({ID})$")),
    ("escolha", re.compile(rf"^escolha\s+({ID})\s*=\s*({ID})$")),
    ("faccao", re.compile(rf"^faccao\s+({ID})\s*(>=|<=|==|>|<)\s*(-?\d+)$")),
    ("classe", re.compile(rf"^classe\s+({ID})(\+?)$")),
    ("evento", re.compile(rf"^evento\s+({ID})$")),
    ("regiao", re.compile(rf"^regiao\s+({ID})\s*(>=|<=|==)\s*({'|'.join(ESTADOS_REGIAO)})$")),
    ("profissao", re.compile(rf"^profissao\s+({ID})(?:\s*(>=)\s*(\d+))?$")),
    ("vaga", re.compile(r"^sem\s+(coleta|oficio)$")),
    ("aluguel", re.compile(rf"^alugando\s+({ID})$")),
    ("penhor", re.compile(rf"^penhor\s+({ID})$")),
]


def atomo(texto: str) -> Atomo:
    t = " ".join(str(texto).split())
    for tipo, rx in _ATOMOS:
        m = rx.match(t)
        if not m:
            continue
        g = m.groups()
        if tipo in ("nivel", "moedas"):
            return Atomo(tipo, "", g[0], int(g[1]), t)
        if tipo == "quest":
            return Atomo(tipo, g[0], g[1], None, t)
        if tipo in ("marco", "evento"):
            return Atomo(tipo, g[0], "", None, t)
        if tipo == "escolha":
            return Atomo(tipo, g[0], "=", g[1], t)
        if tipo == "faccao":
            return Atomo(tipo, g[0], g[1], int(g[2]), t)
        if tipo == "classe":
            return Atomo(tipo, g[0], g[1], None, t)
        if tipo == "regiao":
            return Atomo(tipo, g[0], g[1], g[2], t)
        if tipo == "profissao":       # "profissao x" (tem) ou "profissao x >= N" (nível)
            return Atomo(tipo, g[0], g[1] or "", int(g[2]) if g[2] else None, t)
        if tipo in ("vaga", "aluguel", "penhor"):   # slot livre; contrato ativo ou penhor com o NPC
            return Atomo(tipo, g[0], "", None, t)
    raise ErroDeSintaxe(f"condição desconhecida: {texto!r}")


def condicao(item):
    """Um item de uma lista de condição: texto, {nao: ...} ou {qualquer: [...]}."""
    if isinstance(item, str):
        return atomo(item)
    if isinstance(item, dict) and len(item) == 1:
        chave, valor = next(iter(item.items()))
        if chave == "nao":
            return Nao(tuple(condicoes(valor if isinstance(valor, list) else [valor])))
        if chave == "qualquer":
            if not isinstance(valor, list) or len(valor) < 2:
                raise ErroDeSintaxe("'qualquer' pede uma lista de pelo menos 2 condições")
            return Qualquer(tuple(condicoes(valor)))
    raise ErroDeSintaxe(f"condição inválida: {item!r} (use texto, {{nao: ...}} ou {{qualquer: [...]}})")


def condicoes(lista) -> list:
    if lista is None:
        return []
    if not isinstance(lista, list):
        raise ErroDeSintaxe(f"condição deve ser uma lista, veio {lista!r}")
    return [condicao(i) for i in lista]


def atomos(conds) -> list[Atomo]:
    """Todos os átomos de uma lista de condições, inclusive dentro de nao/qualquer."""
    out = []
    for c in conds:
        if isinstance(c, Atomo):
            out.append(c)
        else:
            out.extend(atomos(c.itens))
    return out


def atomos_positivos(conds) -> list[Atomo]:
    """Átomos que precisam valer (fora de nao/qualquer): os que o grafo de dependência usa como arestas fortes."""
    return [c for c in conds if isinstance(c, Atomo)]


# --------------------------------------------------------------------------------------------- efeitos

@dataclass(frozen=True)
class Efeito:
    tipo: str            # marco xp moedas item faccao classe inicia loja evento regiao profissao forja refino
    alvo: str = ""
    valor: object = None  # número, estado da região, ou (item, quantidade)
    texto: str = ""

    def __str__(self):
        return self.texto


_EFEITOS = [
    ("marco", re.compile(rf"^marco\s+({ID})$")),
    ("xp", re.compile(r"^xp\s+(\d+)$")),
    ("moedas", re.compile(r"^moedas\s+(\d+)$")),
    ("item", re.compile(rf"^item\s+({NSID})(?:\s+x(\d+))?$")),
    ("faccao", re.compile(rf"^faccao\s+({ID})\s+([+-]\d+)$")),
    ("classe", re.compile(rf"^classe\s+({ID})$")),
    ("inicia", re.compile(rf"^inicia\s+({ID})$")),
    ("loja", re.compile(rf"^loja\s+({ID})$")),
    ("evento", re.compile(rf"^evento\s+({ID})$")),
    ("regiao", re.compile(rf"^regiao\s+({ID})\s+({'|'.join(ESTADOS_REGIAO)})$")),
    ("profissao", re.compile(rf"^aprende\s+({ID})$")),
    ("forja", re.compile(r"^(aluga forja|prorroga forja|resgata penhor)$")),
    ("refino", re.compile(r"^(abre refino)$")),
]


def efeito(item) -> Efeito:
    if isinstance(item, dict):
        if set(item) - {"item", "x"} or "item" not in item:
            raise ErroDeSintaxe(f"efeito inválido: {item!r} (em forma de objeto só {{item: ..., x: N}})")
        obj = item["item"]
        x = int(item.get("x", 1))
        nome = obj if isinstance(obj, str) else obj.get("id", "?")
        return Efeito("item", nome, (obj, x), f"item {nome} x{x}")
    t = " ".join(str(item).split())
    for tipo, rx in _EFEITOS:
        m = rx.match(t)
        if not m:
            continue
        g = m.groups()
        if tipo in ("xp", "moedas"):
            return Efeito(tipo, "", int(g[0]), t)
        if tipo == "item":
            return Efeito(tipo, g[0], (g[0], int(g[1] or 1)), t)
        if tipo == "faccao":
            return Efeito(tipo, g[0], int(g[1]), t)
        if tipo == "regiao":
            return Efeito(tipo, g[0], g[1], t)
        if tipo == "forja":           # alvo = o verbo: aluga, prorroga, resgata
            return Efeito(tipo, g[0].split()[0], None, t)
        if tipo == "refino":
            return Efeito(tipo, "", None, t)
        return Efeito(tipo, g[0], None, t)
    raise ErroDeSintaxe(f"efeito desconhecido: {item!r}")


def efeitos(lista) -> list[Efeito]:
    if lista is None:
        return []
    if not isinstance(lista, list):
        raise ErroDeSintaxe(f"efeitos devem ser uma lista, veio {lista!r}")
    return [efeito(i) for i in lista]


def comparar(a, op, b) -> bool:
    return {">=": a >= b, "<=": a <= b, "==": a == b, ">": a > b, "<": a < b}[op]


def fato_de(e: Efeito) -> str | None:
    """O fato pessoal ou global que um efeito produz, como string (marco:x, evento:x)."""
    if e.tipo == "marco":
        return f"marco:{e.alvo}"
    if e.tipo == "evento":
        return f"evento:{e.alvo}"
    return None


# --------------------------------------------------------------------------------------------- interface do arco

TIPOS_DE_FATO = ("quest", "marco", "escolha", "faccao", "classe", "evento", "regiao", "profissao")


def chave_de_fato(texto) -> str:
    """O fato de um item de `consome`/`produz` do arco.yaml, sem o comparador nem o valor.

    "quest road_threat concluida" -> quest:road_threat, "marco x" -> marco:x, "escolha mina = norte" ->
    escolha:mina=norte, "escolha mina" -> escolha:mina (qualquer opção), "faccao guilda >= 20" e
    "faccao guilda +10" -> faccao:guilda, "classe mage+" -> classe:mage, "evento feira", "regiao campina ...".
    """
    t = " ".join(str(texto).replace("=", " = ").replace("> =", ">=").replace("< =", "<=").replace("= =", "==").split())
    partes = t.split()
    if len(partes) < 2 or partes[0] not in TIPOS_DE_FATO or not re.match(rf"^{ID}\+?$", partes[1]):
        raise ErroDeSintaxe(f"item de interface inválido: {texto!r} (use '<tipo> <id> ...', tipo um de "
                            f"{', '.join(TIPOS_DE_FATO)})")
    tipo, alvo = partes[0], partes[1].rstrip("+")
    if tipo == "escolha" and len(partes) >= 4 and partes[2] == "=":
        return f"escolha:{alvo}={partes[3]}"
    return f"{tipo}:{alvo}"


def chave_de_atomo(a: Atomo) -> str | None:
    """O fato que um átomo de condição lê (None para nível e moedas, que não são fatos)."""
    if a.tipo in ("nivel", "moedas", "vaga", "aluguel", "penhor"):
        return None
    if a.tipo == "escolha":
        return f"escolha:{a.alvo}={a.valor}"
    return f"{a.tipo}:{a.alvo}"


def chave_de_efeito(e: Efeito) -> str | None:
    """O fato que um efeito produz (None para xp, moedas, item, inicia e loja)."""
    if e.tipo in ("marco", "faccao", "classe", "evento", "regiao", "profissao"):
        return f"{e.tipo}:{e.alvo}"
    return None


def cobre(declarado: str, real: str) -> bool:
    """`escolha:mina` declarado cobre `escolha:mina=norte`."""
    return declarado == real or (declarado.startswith("escolha:") and "=" not in declarado
                                 and real.startswith(declarado + "="))
