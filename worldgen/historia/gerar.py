"""Compila a história para o JSON que o mod lê (quest/, npc/, dialogue/).

O diálogo de cada NPC é montado aqui (docs/HISTORIA_MODELO.md seção 4.5): os nós que o autor escreveu mais os nós
gerados de cada quest que o NPC oferece, recebe ou é alvo de "falar". A ordem das entradas é fixa:
entregar > objetivo de falar > lembrar > oferecer > entradas do autor; dentro de cada grupo, a quest mais funda na
cadeia vem primeiro. Ninguém escreve a escada de entry_points à mão.

O que o mod ainda não lê (o "Q2", seção 8 da spec) sai no JSON mesmo assim e fica listado em `Compilado.q2`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import condicoes as C
from .carregar import GESTOS, PLANOS, Historia, No, Quest
from .catalogo import Catalogo

NS = "oldstories"

ESTADO_JSON = {"nao_iniciada": "not_started", "ativa": "active", "pronta": "ready", "concluida": "completed"}


def rid(x: str) -> str:
    return x if ":" in x else f"{NS}:{x}"


@dataclass
class Compilado:
    arquivos: dict = field(default_factory=dict)   # "quest/x.json" -> objeto
    q2: dict = field(default_factory=dict)         # recurso do Q2 -> [onde]

    def precisa(self, recurso, onde):
        lista = self.q2.setdefault(recurso, [])
        if onde not in lista:
            lista.append(onde)


class _Gerador:
    def __init__(self, h: Historia, out: Compilado, cat: Catalogo | None = None):
        self.h = h
        self.out = out
        self.cat = cat
        self.onde = ""

    # ----- condições

    def q2(self, recurso):
        self.out.precisa(recurso, self.onde)

    def cond(self, c) -> list[dict]:
        if isinstance(c, C.Nao):
            if len(c.itens) == 1 and isinstance(c.itens[0], C.Atomo) and c.itens[0].tipo in ("marco", "escolha"):
                return [{"type": "not_flag", "flag": self.flag(c.itens[0])}]
            self.q2("condição not")
            return [{"type": "not", "conditions": self.conds(c.itens)}]
        if isinstance(c, C.Qualquer):
            self.q2("condição any_of")
            return [{"type": "any_of", "conditions": [self.um(i) for i in c.itens]}]
        a: C.Atomo = c
        if a.tipo == "nivel":
            n = a.valor
            return {">=": [{"type": "level_at_least", "level": n}], ">": [{"type": "level_at_least", "level": n + 1}],
                    "<": [{"type": "level_below", "level": n}], "<=": [{"type": "level_below", "level": n + 1}],
                    "==": [{"type": "level_at_least", "level": n}, {"type": "level_below", "level": n + 1}]}[a.op]
        if a.tipo == "moedas":
            n = a.valor
            if a.op in (">=", ">"):
                return [{"type": "money_at_least", "amount": n if a.op == ">=" else n + 1}]
            self.q2("condição not")
            limite = n if a.op == "<" else n + 1
            base = [{"type": "not", "conditions": [{"type": "money_at_least", "amount": limite}]}]
            return base if a.op != "==" else [{"type": "money_at_least", "amount": n}] + \
                [{"type": "not", "conditions": [{"type": "money_at_least", "amount": n + 1}]}]
        if a.tipo == "quest":
            q = rid(a.alvo)
            if a.op == "disponivel":
                return [{"type": "quest_available", "quest": q}]
            return [{"type": "quest_state", "quest": q, "state": ESTADO_JSON[a.op]}]
        if a.tipo in ("marco", "escolha"):
            return [{"type": "has_flag", "flag": self.flag(a)}]
        if a.tipo == "classe":
            classes = sorted(self.h.linhagem(a.alvo)) if a.op == "+" else [a.alvo]
            if len(classes) == 1:
                return [{"type": "class", "class": rid(classes[0])}]
            self.q2("condição any_of")
            return [{"type": "any_of", "conditions": [{"type": "class", "class": rid(x)} for x in classes]}]
        if a.tipo == "faccao":
            self.q2("facção (condição faction_at_least/faction_below)")
            n = a.valor
            return {">=": [{"type": "faction_at_least", "faction": a.alvo, "value": n}],
                    ">": [{"type": "faction_at_least", "faction": a.alvo, "value": n + 1}],
                    "<": [{"type": "faction_below", "faction": a.alvo, "value": n}],
                    "<=": [{"type": "faction_below", "faction": a.alvo, "value": n + 1}],
                    "==": [{"type": "faction_at_least", "faction": a.alvo, "value": n},
                           {"type": "faction_below", "faction": a.alvo, "value": n + 1}]}[a.op]
        if a.tipo == "evento":
            self.q2("evento global (condição global_event)")
            return [{"type": "global_event", "event": a.alvo}]
        if a.tipo == "regiao":
            self.q2("estado de região (condição region_state)")
            return [{"type": "region_state", "region": a.alvo, "op": a.op, "state": a.valor}]
        if a.tipo == "profissao":
            if a.op == ">=":
                return [{"type": "profession_level_at_least", "profession": rid(a.alvo), "level": a.valor}]
            return [{"type": "has_profession", "profession": rid(a.alvo)}]
        if a.tipo == "vaga":
            return [{"type": "profession_slot_free", "kind": "gathering" if a.alvo == "coleta" else "craft"}]
        if a.tipo == "aluguel":
            return [{"type": "forge_renting", "rental": rid(a.alvo)}]
        if a.tipo == "penhor":
            return [{"type": "forge_pawned", "rental": rid(a.alvo)}]
        raise ValueError(a)

    def um(self, c) -> dict:
        js = self.cond(c)
        if len(js) == 1:
            return js[0]
        self.q2("condição all_of")
        return {"type": "all_of", "conditions": js}

    def conds(self, lista) -> list[dict]:
        out = []
        for c in lista:
            out.extend(self.cond(c))
        return out

    @staticmethod
    def flag(a: C.Atomo) -> str:
        return f"marco:{a.alvo}" if a.tipo == "marco" else f"escolha:{a.alvo}={a.valor}"

    # ----- efeitos

    def acao(self, e: C.Efeito) -> dict:
        if e.tipo == "marco":
            return {"type": "set_flag", "flag": f"marco:{e.alvo}"}
        if e.tipo == "xp":
            return {"type": "give_xp", "amount": e.valor}
        if e.tipo == "moedas":
            return {"type": "give_money", "amount": e.valor}
        if e.tipo == "item":
            obj, x = e.valor
            return {"type": "give_item", "item": obj, "count": x}
        if e.tipo == "inicia":
            return {"type": "start_quest", "quest": rid(e.alvo)}
        if e.tipo == "loja":
            return {"type": "open_shop", "shop": rid(e.alvo)}
        if e.tipo == "faccao":
            self.q2("facção (ação faction_add)")
            return {"type": "faction_add", "faction": e.alvo, "amount": e.valor}
        if e.tipo == "classe":
            self.q2("ação set_class")
            return {"type": "set_class", "class": rid(e.alvo)}
        if e.tipo == "evento":
            self.q2("evento global (ação set_event)")
            return {"type": "set_event", "event": e.alvo}
        if e.tipo == "regiao":
            self.q2("estado de região (ação set_region_state)")
            return {"type": "set_region_state", "region": e.alvo, "state": e.valor}
        if e.tipo == "profissao":
            return {"type": "learn_profession", "profession": rid(e.alvo)}
        if e.tipo == "forja":         # a forja do NPC que fala (o mod lê o forge_rental dele)
            return {"type": {"aluga": "forge_rent", "prorroga": "forge_extend", "resgata": "forge_redeem"}[e.alvo]}
        if e.tipo == "refino":        # a bancada do NPC que fala (docs/REFINO.md)
            return {"type": "open_refine"}
        raise ValueError(e)

    # ----- quest

    def quest(self, q: Quest) -> dict:
        self.onde = f"quest:{q.id}"
        j: dict = {"name": q.titulo, "description": q.diario}
        req: dict = {}
        resto = []
        for c in q.requer:
            if isinstance(c, C.Atomo) and c.tipo == "nivel" and c.op in (">=", ">"):
                req["level"] = max(req.get("level", 1), c.valor + (1 if c.op == ">" else 0))
            elif isinstance(c, C.Atomo) and c.tipo == "quest" and c.op == "concluida":
                req.setdefault("quests", []).append(rid(c.alvo))
            elif isinstance(c, C.Atomo) and c.tipo == "classe" and c.op == "" and "class" not in req:
                req["class"] = rid(c.alvo)
            else:
                resto.append(c)
        if resto:
            self.q2("requisitos de quest além de nível/quest/classe (requires.conditions)")
            req["conditions"] = self.conds(resto)
        if req:
            j["requires"] = req
        objs = []
        for o in q.objetivos:
            if o.tipo == "matar":
                objs.append({"type": "kill", "mob": o.alvo, "count": o.x})
            elif o.tipo == "coletar":
                d = {"type": "collect", "item": o.alvo, "count": o.x}     # o mod conta pelo id do item
                if not o.consumir:
                    d["consume"] = False
                objs.append(d)
            elif o.tipo == "falar":
                objs.append({"type": "talk", "npc": rid(o.alvo)})
            elif o.tipo == "chegar":
                self.q2("objetivo reach")
                d = {"type": "reach", "place": o.alvo}
                vit = (self.h.regioes.get(q.regiao) or {}).get("vitrine")
                lugar = self.cat.lugar_no_mundo(vit, o.alvo) if (self.cat and vit) else None
                if lugar is None:
                    raise ValueError(f"quest:{q.id}: o lugar {o.alvo} não tem coordenada na mesa")
                d.update(label=lugar["label"], x=lugar["x"], z=lugar["z"], radius=lugar["radius"])
                objs.append(d)
            elif o.tipo == "entregar":
                self.q2("objetivo deliver")
                objs.append({"type": "deliver", "item": o.alvo, "count": o.x, "npc": rid(o.para or "")})
        j["objectives"] = objs
        if q.entrega:
            j["turn_in"] = rid(q.entrega)
        if q.oferece:
            j["giver"] = rid(q.oferece)
        rw: dict = {}
        acoes = []
        for e in q.recompensas:
            if e.tipo == "xp":
                rw["xp"] = rw.get("xp", 0) + e.valor
            elif e.tipo == "moedas":
                rw["coins"] = rw.get("coins", 0) + e.valor
            elif e.tipo == "item":
                obj, x = e.valor
                rw.setdefault("items", []).append({"item": obj, "count": x})
            elif e.tipo == "marco":
                rw.setdefault("flags", []).append(f"marco:{e.alvo}")
            elif e.tipo == "classe":
                rw["class"] = rid(e.alvo)
            elif e.tipo == "faccao":
                self.q2("facção (rewards.factions)")
                rw.setdefault("factions", {})[e.alvo] = rw.get("factions", {}).get(e.alvo, 0) + e.valor
            else:
                acoes.append(self.acao(e))
        for m in q.produz:
            rw.setdefault("flags", []).append(f"marco:{m}")
        if acoes:
            self.q2("ações na recompensa (rewards.actions)")
            rw["actions"] = acoes
        if rw:
            j["rewards"] = rw
        if q.aposentada:
            self.q2("quest aposentada (retired)")
            j["retired"] = True
        if q.oferta and q.oferta.ao_aceitar:     # aceitar pelo cartaz (fora do diálogo) roda o mesmo
            j["on_accept"] = [self.acao(e) for e in q.oferta.ao_aceitar]
        return j

    # ----- diálogo

    def ir(self, alvo: str | None) -> str | None:
        if not alvo:
            return None
        partes = alvo.split()
        if len(partes) == 2 and partes[0] == "oferta":
            return f"{partes[1]}.oferta"
        return alvo

    def opcoes_de(self, no: No) -> list[dict]:
        out = []
        for o in no.opcoes:
            d: dict = {"text": o.texto}
            if o.ir:
                d["next"] = self.ir(o.ir)
            if o.quando:
                d["conditions"] = self.conds(o.quando)
            if o.efeitos:
                d["actions"] = [self.acao(e) for e in o.efeitos]
            out.append(d)
        return out

    def no(self, no: No, gesto: str | None = None, plano: str | None = None) -> dict:
        return {"text": no.fala, **self.atuacao(no, gesto, plano), "options": self.opcoes_de(no)}

    @staticmethod
    def atuacao(fala, gesto: str | None = None, plano: str | None = None) -> dict:
        """O gesto e o plano que o autor pôs na fala; sem eles, o padrão daquele momento da quest (docs/CONVERSA.md)."""
        g, p = fala.gesto or gesto, fala.plano or plano
        return {**({"gesture": GESTOS[g]} if g in GESTOS else {}), **({"shot": PLANOS[p]} if p in PLANOS else {})}

    def dialogo(self, npc_id: str, profundidade: dict) -> dict:
        h = self.h
        npc = h.npcs[npc_id]
        self.onde = f"npc:{npc_id}"
        nodes = {nome: self.no(no) for nome, no in npc.nos.items()}
        vivas = [q for q in h.quests.values() if not q.aposentada]
        fundo = sorted(vivas, key=lambda q: (-profundidade.get(q.id, 0), q.id))
        entregas, falas, lembretes, ofertas = [], [], [], []
        for q in fundo:
            qid = rid(q.id)
            self.onde = f"quest:{q.id}"
            if q.oferece == npc_id and q.oferta:
                of = q.oferta
                aceitar = {"text": of.aceitar, "conditions": [{"type": "quest_available", "quest": qid}],
                           "actions": [{"type": "start_quest", "quest": qid}] + [self.acao(e) for e in of.ao_aceitar]}
                if q.aceito:
                    aceitar["next"] = f"{q.id}.aceito"
                    nodes[f"{q.id}.aceito"] = self.no(q.aceito, "assentir")
                opcoes = [aceitar]
                nivel = _nivel_minimo(q)
                if q.nao_pronto and nivel > 1:
                    opcoes.append({"text": q.nao_pronto.opcao, "next": f"{q.id}.nao_pronto",
                                   "conditions": [{"type": "quest_state", "quest": qid, "state": "not_started"},
                                                  {"type": "level_below", "level": nivel}]})
                    nodes[f"{q.id}.nao_pronto"] = {"text": q.nao_pronto.fala, **self.atuacao(q.nao_pronto, "negar"),
                                                   "options": [{"text": q.nao_pronto.resposta}]}
                if of.recusar:
                    opcoes.append({"text": str(of.recusar)})
                nodes[f"{q.id}.oferta"] = {"text": of.fala, **self.atuacao(of, "oferecer", "longe"), "options": opcoes}
                if of.entrada:
                    sem_nivel = [c for c in q.requer if not (isinstance(c, C.Atomo) and c.tipo == "nivel")]
                    ofertas.append({"node": f"{q.id}.oferta", "conditions":
                                    [{"type": "quest_state", "quest": qid, "state": "not_started"}]
                                    + self.conds(sem_nivel)})
            if q.entrega == npc_id and q.fala_entrega:
                en = q.fala_entrega
                pronta = [{"type": "quest_state", "quest": qid, "state": "ready"}]
                depois = f"{q.id}.entregue" if q.entregue else self.ir(en.ir)
                if q.entregue:
                    nodes[f"{q.id}.entregue"] = self.no(q.entregue, "reverencia", "perto")
                if q.escolha:
                    opcoes = []
                    for nome, oe in q.escolha.opcoes.items():
                        d = {"text": oe.texto, "conditions": pronta,
                             "actions": [{"type": "complete_quest", "quest": qid},
                                         {"type": "set_flag", "flag": f"escolha:{q.escolha.id}={nome}"}]
                             + [self.acao(e) for e in oe.efeitos]}
                        prox = self.ir(oe.ir) or depois
                        if prox:
                            d["next"] = prox
                        opcoes.append(d)
                else:
                    opcoes = [{"text": en.entregar, "conditions": pronta,
                               "actions": [{"type": "complete_quest", "quest": qid}]}]
                    if depois:
                        opcoes[0]["next"] = depois
                nodes[f"{q.id}.entrega"] = {"text": en.fala, **self.atuacao(en), "options": opcoes}
                entregas.append({"node": f"{q.id}.entrega", "conditions": pronta})
            quem_lembra = q.entrega or q.oferece
            if quem_lembra == npc_id and q.lembrete:
                nodes[f"{q.id}.lembrete"] = self.no(q.lembrete)
                lembretes.append({"node": f"{q.id}.lembrete",
                                  "conditions": [{"type": "quest_state", "quest": qid, "state": "active"}]})
            for o in q.objetivos:
                if o.tipo == "falar" and o.alvo == npc_id and o.no:
                    nome = f"{q.id}.falar_{npc_id}"
                    nodes[nome] = self.no(o.no)
                    falas.append({"node": nome,
                                  "conditions": [{"type": "quest_state", "quest": qid, "state": "active"}]})
        self.onde = f"npc:{npc_id}"
        autor = [{"node": self.ir(ir), "conditions": self.conds(quando)} for quando, ir in npc.entradas]
        entry = entregas + falas + lembretes + ofertas + autor
        j = {"start": self.ir(npc.inicio)}
        if entry:
            j["entry_points"] = entry
        j["nodes"] = nodes
        return j

    def npc(self, npc_id: str) -> dict:
        npc = self.h.npcs[npc_id]
        self.onde = f"npc:{npc_id}"
        j = {"name": npc.nome, "title": npc.titulo}
        if npc.aparencia:
            j["texture"] = npc.aparencia
        j["dialogue"] = rid(npc_id)
        if npc.faccao:
            j["faction"] = npc.faccao
        if npc.ocupante:
            self.q2("NPC com lugar vindo da mesa (occupant/position)")
            j["occupant"] = npc.ocupante
        if npc.visivel_quando:
            self.q2("NPC com visible_when")
            j["visible_when"] = self.conds(npc.visivel_quando)
        p = npc.posicao
        if npc.ocupante and not p and self.cat is not None:     # Q3: o posto da construção do ocupante
            p, _ = self.cat.lugar_do_ocupante(npc.ocupante)
        if p:
            self.q2("NPC com posição (position)")
            j["position"] = {"x": p["x"], "y": p["y"], "z": p["z"], "yaw": p["olhar"], "dimension": p["dimensao"]}
        if npc.camera:
            j["camera"] = {{"olhar": "yaw", "distancia": "distance", "altura": "height"}[k]: v for k, v in npc.camera.items()}
        if npc.aposentado:
            self.q2("NPC aposentado (retired)")
            j["retired"] = True
        return j

    def contrato(self, q: Quest) -> dict:
        """Contrato (Q5): a quest de sempre + 'contract' (peso e condições do mundo para o sorteio)."""
        from .contratos import entrega
        j = self.quest(q)
        self.onde = f"contrato:{q.id}"
        npc, _ = entrega(self.h, q)
        if npc:
            j["turn_in"] = rid(npc)
        c: dict = {"weight": q.peso}
        if q.quando:
            c["when"] = self.conds(q.quando)
        j["contract"] = c
        return j

    def quadro(self, b) -> dict:
        from .contratos import contratos_do_quadro
        j = {"name": b.nome, "slots": b.vagas, "hours": b.horas,
             "contracts": [rid(c) for c in contratos_do_quadro(self.h, b)]}
        if b.atendente:
            j["attendant"] = rid(b.atendente)
        return j

    def faccao(self, fid: str) -> dict:
        f = self.h.faccoes.get(fid) or {}
        faixas = f.get("faixas") or {}
        return {"name": str(f.get("nome") or fid), "bands": {str(int(k)): str(v) for k, v in faixas.items()}}


def _nivel_minimo(q: Quest) -> int:
    n = 1
    for c in q.requer:
        if isinstance(c, C.Atomo) and c.tipo == "nivel" and c.op in (">=", ">"):
            n = max(n, c.valor + (1 if c.op == ">" else 0))
    return n


def profundidades(h: Historia) -> dict:
    """Profundidade de cada quest na cadeia: 0 sem pré-requisito de quest/marco; senão 1 + a maior das anteriores."""
    produtor = {}
    for q in h.quests.values():
        for m in q.produz:
            produtor[f"marco:{m}"] = q.id
        for e in q.recompensas:
            if e.tipo == "marco":
                produtor[f"marco:{e.alvo}"] = q.id
        if q.escolha:
            for nome in q.escolha.opcoes:
                produtor[f"escolha:{q.escolha.id}={nome}"] = q.id
    antes = {}
    for q in h.quests.values():
        deps = set()
        for a in C.atomos(q.requer):
            if a.tipo == "quest" and a.alvo in h.quests:
                deps.add(a.alvo)
            elif a.tipo == "marco" and f"marco:{a.alvo}" in produtor:
                deps.add(produtor[f"marco:{a.alvo}"])
            elif a.tipo == "escolha" and f"escolha:{a.alvo}={a.valor}" in produtor:
                deps.add(produtor[f"escolha:{a.alvo}={a.valor}"])
        deps.discard(q.id)
        antes[q.id] = deps
    memo: dict = {}

    def prof(qid, pilha=()):
        if qid in memo:
            return memo[qid]
        if qid in pilha:          # ciclo: H02 reporta; aqui só não trava
            return 0
        d = 0 if not antes.get(qid) else 1 + max(prof(x, pilha + (qid,)) for x in antes[qid])
        memo[qid] = d
        return d

    return {qid: prof(qid) for qid in h.quests}


def compilar(h: Historia, cat: Catalogo | None = None) -> Compilado:
    """`cat` (o catálogo do mod e da mesa) é preciso para resolver lugares de objetivos 'chegar'."""
    out = Compilado()
    g = _Gerador(h, out, cat)
    prof = profundidades(h)
    for qid in sorted(h.quests):
        out.arquivos[f"quest/{qid}.json"] = g.quest(h.quests[qid])
    for cid in sorted(h.contratos):
        out.arquivos[f"quest/{cid}.json"] = g.contrato(h.contratos[cid])
    for bid in sorted(h.quadros):
        out.arquivos[f"board/{bid}.json"] = g.quadro(h.quadros[bid])
    for nid in sorted(h.npcs):
        out.arquivos[f"npc/{nid}.json"] = g.npc(nid)
        out.arquivos[f"dialogue/{nid}.json"] = g.dialogo(nid, prof)
    for fid in sorted(h.faccoes):
        out.arquivos[f"faction/{fid}.json"] = g.faccao(fid)
    return out


def escrever(comp: Compilado, saida: Path, manifesto: Path | None = None):
    """Escreve os arquivos. Com `manifesto`, apaga o que uma compilação anterior escreveu e sumiu desta."""
    saida = Path(saida)
    antigos = set()
    if manifesto and manifesto.exists():
        antigos = set(json.loads(manifesto.read_text(encoding="utf-8")))
    for rel, obj in comp.arquivos.items():
        p = saida / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for rel in sorted(antigos - set(comp.arquivos)):
        p = saida / rel
        if p.exists():
            p.unlink()
    if manifesto:
        manifesto.parent.mkdir(parents=True, exist_ok=True)
        manifesto.write_text(json.dumps(sorted(comp.arquivos), indent=1) + "\n", encoding="utf-8")
