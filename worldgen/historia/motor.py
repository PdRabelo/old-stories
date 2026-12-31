"""Uma cópia em Python das regras do mod para quests e diálogos (QuestManager, DialogueManager, condições e ações).

Roda sobre o JSON compilado (ou sobre o JSON escrito à mão no mod), para:
- os roteiros (docs/HISTORIA_MODELO.md seção 6, H16);
- a comparação entre o diálogo gerado e o escrito à mão (`python -m historia comparar`).

Inclui as condições e ações do Q2 (facção, evento global, região, not/any_of/all_of, set_class...): este arquivo é
também a referência de comportamento para o Java do Q2.
"""
from __future__ import annotations

import copy
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

REGIOES = ("prospera", "inquieta", "ameacada", "sitiada", "corrompida")


def _id(obj) -> str:
    return obj if isinstance(obj, str) else str(obj.get("id", "?"))


PROFISSOES = Path(__file__).resolve().parents[2] / "src/main/resources/data/oldstories/oldstories/profession"


def _tipo_de_profissao(pid: str) -> str:
    """"gathering" ou "craft", do JSON da profissão no mod (sem o arquivo: o próprio id, um slot só dela)."""
    p = PROFISSOES / f"{pid.split(':', 1)[-1]}.json"
    try:
        return str(json.loads(p.read_text(encoding="utf-8")).get("kind") or pid)
    except (OSError, ValueError):
        return pid


@dataclass
class Dados:
    quests: dict = field(default_factory=dict)     # "oldstories:x" -> json
    npcs: dict = field(default_factory=dict)
    dialogos: dict = field(default_factory=dict)
    quadros: dict = field(default_factory=dict)    # "oldstories:x" -> json do quadro de contratos (Q5)

    @staticmethod
    def de_arquivos(arquivos: dict) -> "Dados":
        d = Dados()
        for rel, obj in arquivos.items():
            pasta, nome = rel.split("/", 1)
            alvo = {"quest": d.quests, "npc": d.npcs, "dialogue": d.dialogos, "board": d.quadros}.get(pasta)
            if alvo is not None:
                alvo[f"oldstories:{nome[:-5]}"] = obj
        return d

    @staticmethod
    def de_pasta(pasta: Path, so: set | None = None) -> "Dados":
        """Lê quest/, npc/ e dialogue/ de uma pasta de dados do mod (só os ids em `so`, se dado)."""
        arquivos = {}
        for sub in ("quest", "npc", "dialogue", "board"):
            for p in sorted((Path(pasta) / sub).glob("*.json")):
                rel = f"{sub}/{p.name}"
                if so is None or rel in so:
                    arquivos[rel] = json.loads(p.read_text(encoding="utf-8"))
        return Dados.de_arquivos(arquivos)


@dataclass
class Estado:
    nivel: int = 1
    classe: str = "oldstories:mage"
    flags: set = field(default_factory=set)
    quests: dict = field(default_factory=dict)     # id -> {"concluida": bool, "obj": [int]}
    inventario: Counter = field(default_factory=Counter)
    moedas: int = 0
    xp: int = 0
    faccoes: dict = field(default_factory=dict)
    eventos: set = field(default_factory=set)      # global
    regioes: dict = field(default_factory=dict)    # global
    contratos_feitos: Counter = field(default_factory=Counter)   # contrato -> vezes entregue (QuestLog.contracts)
    profissoes: dict = field(default_factory=dict)  # "gathering"/"craft" -> "oldstories:x" (nível 1 no motor)

    def chave(self):
        return (self.nivel, self.classe, frozenset(self.flags),
                frozenset((k, v["concluida"], tuple(v["obj"])) for k, v in self.quests.items()),
                frozenset((k, v) for k, v in self.inventario.items() if v),
                frozenset(self.faccoes.items()), frozenset(self.eventos), frozenset(self.regioes.items()),
                frozenset(self.profissoes.items()))


class Motor:
    def __init__(self, dados: Dados, estado: Estado | None = None):
        self.d = dados
        self.s = estado or Estado()

    def copia(self) -> "Motor":
        return Motor(self.d, copy.deepcopy(self.s))

    # ----- quests

    def estado(self, qid) -> str:
        r = self.s.quests.get(qid)
        if r is None:
            return "not_started"
        if r["concluida"]:
            return "completed"
        return "ready" if self.pronta(qid) else "active"

    def progresso(self, qid, i) -> int:
        q = self.d.quests[qid]
        o = q["objectives"][i]
        req = o.get("count", 1)
        if o["type"] == "collect":
            return min(self.s.inventario[_id(o["item"])], req)
        return min(self.s.quests[qid]["obj"][i], req)

    def pronta(self, qid) -> bool:
        q = self.d.quests.get(qid)
        if q is None or qid not in self.s.quests:
            return False
        return all(self.progresso(qid, i) >= o.get("count", 1) for i, o in enumerate(q["objectives"]))

    def disponivel(self, qid) -> bool:
        q = self.d.quests.get(qid)
        if q is None or q.get("retired") or self.estado(qid) != "not_started":
            return False
        r = q.get("requires", {})
        if self.s.nivel < r.get("level", 1):
            return False
        if "class" in r and r["class"] != self.s.classe:
            return False
        if any(self.estado(x) != "completed" for x in r.get("quests", [])):
            return False
        return self.todas(r.get("conditions", []))

    def comecar(self, qid) -> bool:
        if not self.disponivel(qid):
            return False
        self.s.quests[qid] = {"concluida": False, "obj": [0] * len(self.d.quests[qid]["objectives"])}
        self._auto(qid)
        return True

    def concluir(self, qid) -> bool:
        q = self.d.quests.get(qid)
        if q is None or self.estado(qid) != "ready":
            return False
        for o in q["objectives"]:
            if o["type"] == "collect" and o.get("consume", True):
                self.s.inventario[_id(o["item"])] -= o.get("count", 1)
        if "contract" in q:              # contrato: sai das ativas e só conta; pode voltar no quadro
            del self.s.quests[qid]
            self.s.contratos_feitos[qid] += 1
        else:
            self.s.quests[qid]["concluida"] = True
        rw = q.get("rewards", {})
        self.s.xp += rw.get("xp", 0)
        self.s.moedas += rw.get("coins", 0)
        for it in rw.get("items", []):
            self.s.inventario[_id(it["item"])] += it.get("count", 1)
        self.s.flags.update(rw.get("flags", []))
        if "class" in rw:
            self.s.classe = rw["class"]
        for f, n in rw.get("factions", {}).items():
            self.s.faccoes[f] = self.s.faccoes.get(f, 0) + n
        for a in rw.get("actions", []):
            self.aplicar(a)
        return True

    # ----- contratos (Q5)

    def contratos_ativos(self) -> list[str]:
        return [qid for qid, r in self.s.quests.items()
                if not r["concluida"] and "contract" in self.d.quests.get(qid, {})]

    def aceitar_contrato(self, qid) -> str | None:
        """Pega o contrato no quadro (QuestManager.acceptContract). Devolve None ou o motivo da recusa."""
        q = self.d.quests.get(qid)
        if q is None or "contract" not in q:
            return "nao_e_contrato"
        if qid in self.s.quests:
            return "ja_ativo"
        if len(self.contratos_ativos()) >= 3:
            return "limite"
        if not self.disponivel(qid):
            return "requisito"
        self.s.quests[qid] = {"concluida": False, "obj": [0] * len(q["objectives"])}
        self._auto(qid)
        return None

    def desistir(self, qid) -> bool:
        if qid not in self.contratos_ativos():
            return False
        del self.s.quests[qid]
        return True

    def candidatos(self, quadro) -> list[tuple[str, str, int]]:
        """(id, alvo, peso) dos contratos que entram no sorteio agora (vivos e com 'when' valendo no mundo)."""
        out = []
        for qid in self.d.quadros[quadro].get("contracts", []):
            q = self.d.quests.get(qid)
            if q is None or q.get("retired") or "contract" not in q:
                continue
            if not self.todas(q["contract"].get("when", [])):
                continue
            o = q["objectives"][0]
            chave = {"kill": "mob", "collect": "item", "talk": "npc", "reach": "place", "deliver": "item"}[o["type"]]
            out.append((qid, f"{o['type']}:{_id(o[chave])}", q["contract"].get("weight", 1)))
        return out

    def sorteio(self, quadro, janela, anteriores=frozenset()) -> list[str | None]:
        from .contratos import sortear
        b = self.d.quadros[quadro]
        return sortear(quadro, janela, b.get("slots", 4), self.candidatos(quadro), set(anteriores))

    def _auto(self, qid):
        q = self.d.quests[qid]
        if "turn_in" not in q and self.estado(qid) == "ready":
            self.concluir(qid)

    def _avancar(self, casa):
        for qid in list(self.s.quests):
            if self.s.quests[qid]["concluida"] or qid not in self.d.quests:
                continue
            for i, o in enumerate(self.d.quests[qid]["objectives"]):
                if casa(o) and self.s.quests[qid]["obj"][i] < o.get("count", 1):
                    self.s.quests[qid]["obj"][i] += 1
            self._auto(qid)

    def ao_falar(self, npc):
        self._avancar(lambda o: o["type"] == "talk" and o.get("npc") == npc)
        # entregar: com os itens no inventário, eles saem e o objetivo conta (QuestManager.deliver)
        for qid in list(self.s.quests):
            r = self.s.quests[qid]
            if r["concluida"] or qid not in self.d.quests:
                continue
            mudou = False
            for i, o in enumerate(self.d.quests[qid]["objectives"]):
                req = o.get("count", 1)
                if o["type"] == "deliver" and o.get("npc") == npc and r["obj"][i] < req \
                        and self.s.inventario[_id(o["item"])] >= req:
                    self.s.inventario[_id(o["item"])] -= req
                    r["obj"][i] = req
                    mudou = True
            if mudou:
                self._auto(qid)
        # contrato pronto entregue a quem recebe (QuestManager.onTalk): sem diálogo, ao abrir a conversa
        for qid in self.contratos_ativos():
            if self.d.quests[qid].get("turn_in") == npc and self.estado(qid) == "ready":
                self.concluir(qid)

    def ao_matar(self, mob):
        self._avancar(lambda o: o["type"] == "kill" and o.get("mob") == mob)

    def ao_chegar(self, lugar):
        self._avancar(lambda o: o["type"] == "reach" and o.get("place") == lugar)

    def ganhar_item(self, item, n=1):
        self.s.inventario[item] += n
        for qid in list(self.s.quests):
            if not self.s.quests[qid]["concluida"] and qid in self.d.quests:
                self._auto(qid)

    # ----- condições

    def todas(self, conds) -> bool:
        return all(self.cond(c) for c in conds)

    def cond(self, c) -> bool:
        t = c["type"]
        s = self.s
        if t == "level_at_least":
            return s.nivel >= c["level"]
        if t == "level_below":
            return s.nivel < c["level"]
        if t == "class":
            return s.classe == c["class"]
        if t == "has_flag":
            return c["flag"] in s.flags
        if t == "not_flag":
            return c["flag"] not in s.flags
        if t == "money_at_least":
            return s.moedas >= c["amount"]
        if t == "quest_available":
            return self.disponivel(c["quest"])
        if t == "quest_state":
            st = self.estado(c["quest"])
            want = c["state"]
            return st in ("active", "ready") if want == "active" else st == want
        if t == "not":
            return not self.todas(c["conditions"])
        if t == "any_of":
            return any(self.cond(x) for x in c["conditions"])
        if t == "all_of":
            return self.todas(c["conditions"])
        if t == "faction_at_least":
            return s.faccoes.get(c["faction"], 0) >= c["value"]
        if t == "faction_below":
            return s.faccoes.get(c["faction"], 0) < c["value"]
        if t == "global_event":
            return c["event"] in s.eventos
        if t == "region_state":
            atual = REGIOES.index(s.regioes.get(c["region"], "prospera"))
            alvo = REGIOES.index(c["state"])
            return {">=": atual >= alvo, "<=": atual <= alvo, "==": atual == alvo}[c["op"]]
        if t == "has_profession":
            return c["profession"] in s.profissoes.values()
        if t == "profession_level_at_least":     # o motor não joga: toda profissão está no nível 1
            return c["profession"] in s.profissoes.values() and c["level"] <= 1
        if t == "profession_slot_free":
            return c["kind"] not in s.profissoes
        if t in ("forge_renting", "forge_pawned"):  # o motor não aluga forja: sem contrato e sem penhor
            return False
        raise ValueError(f"condição desconhecida no motor: {t}")

    # ----- ações

    def pode(self, a) -> bool:
        if a["type"] == "start_quest":
            return self.disponivel(a["quest"])
        if a["type"] == "complete_quest":
            return self.estado(a["quest"]) == "ready"
        if a["type"] == "learn_profession":
            p = a["profession"]
            return p not in self.s.profissoes.values() and _tipo_de_profissao(p) not in self.s.profissoes
        return True

    def aplicar(self, a):
        t = a["type"]
        s = self.s
        if t == "set_flag":
            s.flags.add(a["flag"])
        elif t == "clear_flag":
            s.flags.discard(a["flag"])
        elif t == "give_item":
            self.ganhar_item(_id(a["item"]), a.get("count", 1))
        elif t == "give_xp":
            s.xp += a["amount"]
        elif t == "give_money":
            s.moedas += a["amount"]
        elif t == "start_quest":
            self.comecar(a["quest"])
        elif t == "complete_quest":
            self.concluir(a["quest"])
        elif t in ("open_shop", "forge_rent", "forge_extend", "forge_redeem", "open_refine"):
            pass
        elif t == "faction_add":
            s.faccoes[a["faction"]] = s.faccoes.get(a["faction"], 0) + a["amount"]
        elif t == "set_class":
            s.classe = a["class"]
        elif t == "set_event":
            s.eventos.add(a["event"])
        elif t == "set_region_state":
            s.regioes[a["region"]] = a["state"]
        elif t == "learn_profession":
            tipo = _tipo_de_profissao(a["profession"])
            if tipo not in s.profissoes and a["profession"] not in s.profissoes.values():
                s.profissoes[tipo] = a["profession"]
        else:
            raise ValueError(f"ação desconhecida no motor: {t}")

    # ----- diálogo

    def dialogo(self, npc):
        n = self.d.npcs.get(npc)
        if n is None:
            return None
        return self.d.dialogos.get(n.get("dialogue", ""))

    def abrir(self, npc) -> str | None:
        """Abre a conversa: conta "falar com" e devolve o nó de entrada."""
        dlg = self.dialogo(npc)
        if dlg is None:
            return None
        self.ao_falar(npc)
        for e in dlg.get("entry_points", []):
            if self.todas(e.get("conditions", [])):
                return e["node"]
        return dlg["start"]

    def opcoes(self, npc, no) -> list[dict]:
        dlg = self.dialogo(npc)
        node = dlg["nodes"].get(no)
        if node is None:
            return []
        return [o for o in node.get("options", []) if self.todas(o.get("conditions", []))]

    def escolher(self, npc, opcao) -> str | None | bool:
        """Aplica a opção; devolve o próximo nó, None (encerra) ou False (ação não pode acontecer)."""
        if not all(self.pode(a) for a in opcao.get("actions", [])):
            return False
        for a in opcao.get("actions", []):
            self.aplicar(a)
        return opcao.get("next")
