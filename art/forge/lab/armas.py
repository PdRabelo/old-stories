"""As armas que o laboratório põe na mão do personagem (docs/COMBATE_CORPO_A_CORPO.md 15.7).

Qualquer item com JSON de equipamento de arma e família de corpo a corpo serve; não há lista fixa. Um pedido é:

- um item: `iron_war_axe` (ou `outro_mod:item`);
- um padrão: `iron_*`, todos os itens de arma que casam;
- um conjunto com nome, de conjuntos_armas.json: `ferro`, `madeira`;
- qualquer um deles com a mão esquerda depois de "+": `iron_dagger+iron_dagger`, `short_sword+nada`. Sem o "+", arma de
  uma mão vai com escudo e a de duas mãos sem nada.

Requisito: sem ele o jogador não golpeia (MeleeServer.missingRequirement) e a luta mediria um personagem parado. Por
isso `cumprir` tira pontos de onde sobra para pagar o requisito; se o nível não tem pontos que cheguem, é erro.
"""
from __future__ import annotations

import fnmatch
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .golpes import FAMILIAS, REPO, _equipamento, familia

RECURSOS = REPO / "src/main/resources"
CONJUNTOS_ARQ = Path(__file__).resolve().parent / "conjuntos_armas.json"
ESCUDO = "minecraft:shield"
NADA = "nada"
BASE_ATRIBUTO = 1            # StatFormulas.BASE_ATTRIBUTE


class ArmaInvalida(ValueError):
    """Pedido de arma que não dá luta: item que não existe, que não é arma, ou requisito fora do alcance do nível."""


@dataclass(frozen=True)
class Arma:
    rotulo: str              # entra no id da luta (nome de arquivo): sem "." nem ":"
    mainhand: str
    offhand: str | None
    familia: str
    tier: int = 1
    numeros: dict = field(default_factory=dict, hash=False)

    def equipamento(self) -> dict:
        return {"mainhand": self.mainhand, **({"offhand": self.offhand} if self.offhand else {})}

    def json(self) -> dict:
        return asdict(self)


def _id(nome: str) -> str:
    return nome if ":" in nome else f"oldstories:{nome}"


def _curto(item: str) -> str:
    return item.removeprefix("oldstories:").replace(":", "_").replace(".", "_")


def _registrados() -> set[str]:
    """Os itens do mod que o jogo registra (o JSON que o ModItems lê)."""
    p = RECURSOS / "oldstories_items.json"
    return {f"oldstories:{i['id']}" for i in json.loads(p.read_text(encoding="utf-8"))["items"]}


def _familia_de(item: str) -> str | None:
    """A família de corpo a corpo do item, ou None se ele não é arma de corpo a corpo."""
    eq = _equipamento(item)
    if not eq or eq.get("type", "weapon") != "weapon" or not eq.get("family"):
        return None
    fam = eq["family"].split(":")[-1]
    return fam if (FAMILIAS / f"{fam}.json").exists() else None


def disponiveis() -> dict[str, str]:
    """Todo item de arma de corpo a corpo que o jogo registra → a família."""
    out = {}
    registrados = _registrados()
    for p in sorted((RECURSOS / "data").glob("*/oldstories/equipment/*.json")):
        item = f"{p.parents[2].name}:{p.stem}"
        fam = _familia_de(item)
        if fam and (not item.startswith("oldstories:") or item in registrados):
            out[item] = fam
    return out


def conjuntos() -> dict[str, list[str]]:
    d = json.loads(CONJUNTOS_ARQ.read_text(encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def _montar(main: str, off: str | None) -> Arma:
    fam = _familia_de(main)
    eq = _equipamento(main)
    if off is None:
        esq = ESCUDO if int(familia(fam).get("hands", 1)) < 2 else None
        rotulo = _curto(main)
    else:
        esq = None if off == NADA else ESCUDO if off == "escudo" else _id(off)
        rotulo = f"{_curto(main)}+{_curto(off)}"
        if esq and esq.startswith("oldstories:") and esq not in _registrados():
            raise ArmaInvalida(f"'{off}' (mão esquerda) não é um item registrado do mod")
        if esq and not _equipamento(esq):
            raise ArmaInvalida(f"'{off}' (mão esquerda) não tem JSON de equipamento")
        if esq and _familia_de(esq) == "dagger" and fam == "dagger":
            fam = "dual_daggers"
    return Arma(rotulo, main, esq, fam, int(eq.get("tier", 1)), dict(eq.get("stats", {})))


def resolver(pedidos: list[str]) -> list[Arma]:
    """Os pedidos na ordem em que vieram, sem repetir."""
    todos = disponiveis()
    out: dict[str, Arma] = {}
    for pedido in pedidos:
        for parte in conjuntos().get(pedido, [pedido]):
            main, _, off = parte.partition("+")
            casam = [i for i in todos if fnmatch.fnmatchcase(i, _id(main))]
            if not casam:
                raise ArmaInvalida(f"nenhuma arma de corpo a corpo registrada casa com '{main}'"
                                   + (f" (do conjunto '{pedido}')" if pedido != parte else "")
                                   + ".\nConjuntos: " + ", ".join(conjuntos())
                                   + "\nArmas: " + ", ".join(_curto(i) for i in todos))
            for item in casam:
                a = _montar(item, off or None)
                out.setdefault(a.rotulo, a)
    return list(out.values())


def uma(pedido: str) -> Arma:
    armas = resolver([pedido])
    if len(armas) != 1:
        raise ArmaInvalida(f"'{pedido}' são {len(armas)} armas; aqui vai uma só")
    return armas[0]


def cumprir(pontos: dict[str, int], equipamento: dict, classe: str) -> dict[str, int]:
    """Os pontos com os requisitos de atributo do equipamento pagos, tirando sempre de quem tem mais sobra. O total
    não muda. Sem nada a pagar, devolve os mesmos pontos."""
    minimo: dict[str, int] = {}
    for item in equipamento.values():
        req = (_equipamento(item) or {}).get("requires", {})
        classes = [c.split(":")[-1] for c in req.get("classes", [])]
        if classes and classe not in classes:
            raise ArmaInvalida(f"{item} pede a classe {' ou '.join(classes)}; o personagem é {classe}")
        for a, n in req.get("attributes", {}).items():
            minimo[a] = max(minimo.get(a, 0), int(n) - BASE_ATRIBUTO)
        algum = req.get("any", {})                                             # "um ou outro": paga o que está mais perto
        if algum:
            a = max(algum, key=lambda k: pontos.get(k, 0) - int(algum[k]))
            minimo[a] = max(minimo.get(a, 0), int(algum[a]) - BASE_ATRIBUTO)
    if all(pontos.get(a, 0) >= n for a, n in minimo.items()):
        return pontos
    if sum(n for n in minimo.values() if n > 0) > sum(pontos.values()):
        pede = ", ".join(f"{a} {n + BASE_ATRIBUTO}" for a, n in minimo.items())
        raise ArmaInvalida(f"{', '.join(equipamento.values())} pede {pede}, e o nível só dá "
                           f"{sum(pontos.values())} pontos")
    novo = dict(pontos)
    for a, n in minimo.items():
        while novo.get(a, 0) < n:
            doador = max((k for k in novo if k != a), key=lambda k: novo[k] - max(0, minimo.get(k, 0)))
            novo[doador] -= 1
            novo[a] = novo.get(a, 0) + 1
    return {k: v for k, v in novo.items() if v > 0}
