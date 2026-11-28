"""Compara dois conjuntos de dados do mod (o gerado e o escrito à mão) pelo comportamento, não pelo texto do JSON.

Explora os estados de jogo alcançáveis (começar, cumprir objetivos, entregar, subir de nível, marcos de diálogo) e,
em cada estado, abre a conversa com cada NPC nas duas versões e desce por todas as opções visíveis, aplicando as
ações. Se as duas árvores (falas, opções, ações) são iguais em todo estado, as versões são equivalentes para o
jogador. Os nomes dos nós não importam; o prefixo "marco:" das flags também não (a migração é do Q2).
"""
from __future__ import annotations

import json
from collections import deque

from .motor import Dados, Estado, Motor

MAX_ESTADOS = 20000


def _norm_flag(f: str) -> str:
    return f.split(":", 1)[1] if f.startswith("marco:") else f


def _norm(obj):
    """JSON com as flags normalizadas, para comparar ações e quests."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k == "flag" and isinstance(v, str):
                out[k] = _norm_flag(v)
            elif k == "flags" and isinstance(v, list):
                out[k] = sorted(_norm_flag(x) for x in v)
            else:
                out[k] = _norm(v)
        return out
    if isinstance(obj, list):
        return [_norm(x) for x in obj]
    return obj


def _sem_estado(s: Estado) -> Estado:
    s2 = Estado(**{k: v for k, v in s.__dict__.items()})
    return s2


def _flags_normalizadas(m: Motor) -> Motor:
    m.s.flags = {_norm_flag(f) for f in m.s.flags}
    return m


def arvore(m: Motor, npc: str, profundidade=12):
    """A conversa inteira a partir da entrada, como estrutura comparável."""
    m = m.copia()
    no = m.abrir(npc)
    if no is None:
        return None
    return _no(m, npc, no, (), profundidade)


def _no(m: Motor, npc, no, caminho, prof):
    dlg = m.dialogo(npc)
    node = dlg["nodes"].get(no)
    if node is None:
        return {"erro": f"nó inexistente {no}"}
    texto = node["text"]
    if texto in caminho or prof == 0:
        return {"volta": texto}
    opcoes = []
    for o in m.opcoes(npc, no):
        m2 = m.copia()
        r = m2.escolher(npc, o)
        item = {"texto": o["text"], "acoes": _norm(o.get("actions", []))}
        if r is False:
            item["resultado"] = "indisponivel"
        elif r is None:
            item["resultado"] = "encerra"
        else:
            item["resultado"] = _no(m2, npc, r, caminho + (texto,), prof - 1)
        opcoes.append(item)
    return {"fala": texto, "opcoes": opcoes}


def _niveis(*dados: Dados) -> list[int]:
    ns = {1}

    def varre(o):
        if isinstance(o, dict):
            if o.get("type") == "level_at_least":
                ns.add(o["level"])
            if o.get("type") == "level_below":
                ns.add(o["level"] - 1)
                ns.add(o["level"])
            if "level" in o and isinstance(o.get("level"), int) and "type" not in o:
                ns.add(o["level"])
            for v in o.values():
                varre(v)
        elif isinstance(o, list):
            for v in o:
                varre(v)

    for d in dados:
        varre(d.quests)
        varre(d.dialogos)
    return sorted(n for n in ns if n >= 1)


def _flags_de_dialogo(*dados: Dados) -> set:
    out = set()
    for d in dados:
        for dlg in d.dialogos.values():
            for node in dlg["nodes"].values():
                for o in node.get("options", []):
                    for a in o.get("actions", []):
                        if a["type"] == "set_flag":
                            out.add(_norm_flag(a["flag"]))
    return out


def estados(dados: Dados, extra: list[Dados], classe_inicial="oldstories:mage") -> list[Estado]:
    """Estados alcançáveis pelas regras das quests (sem passar pelo diálogo)."""
    niveis = _niveis(dados, *extra)
    flags = _flags_de_dialogo(dados, *extra)
    inicio = Estado(nivel=1, classe=classe_inicial)
    vistos = {inicio.chave()}
    fila = deque([inicio])
    out = []
    while fila and len(out) < MAX_ESTADOS:
        s = fila.popleft()
        out.append(s)
        filhos = []
        m = Motor(dados, s)
        for qid, q in dados.quests.items():
            st = m.estado(qid)
            if st == "not_started" and m.disponivel(qid):
                m2 = m.copia()
                m2.comecar(qid)
                filhos.append(m2.s)
            elif st == "active":
                for i, o in enumerate(q["objectives"]):
                    if m.progresso(qid, i) >= o.get("count", 1):
                        continue
                    m2 = m.copia()
                    if o["type"] == "collect":
                        m2.ganhar_item(o["item"] if isinstance(o["item"], str) else o["item"]["id"],
                                       o.get("count", 1) - m.progresso(qid, i))
                    elif o["type"] == "deliver":
                        m2.ganhar_item(o["item"], o.get("count", 1))
                        m2.ao_falar(o["npc"])
                    else:
                        m2.s.quests[qid]["obj"][i] = o.get("count", 1)
                        m2._auto(qid)
                    filhos.append(m2.s)
            elif st == "ready" and "turn_in" in q:
                m2 = m.copia()
                m2.concluir(qid)
                filhos.append(m2.s)
        maiores = [n for n in niveis if n > s.nivel]
        if maiores:
            m2 = m.copia()
            m2.s.nivel = maiores[0]
            filhos.append(m2.s)
        for f in sorted(flags - {_norm_flag(x) for x in s.flags}):
            m2 = m.copia()
            m2.s.flags.add(f)
            filhos.append(m2.s)
        for f in filhos:
            f.flags = {_norm_flag(x) for x in f.flags}
            k = f.chave()
            if k not in vistos:
                vistos.add(k)
                fila.append(f)
    return out


def _descreve(s: Estado) -> str:
    qs = ", ".join(f"{k.split(':')[1]}={'concluida' if v['concluida'] else 'obj' + str(v['obj'])}"
                   for k, v in sorted(s.quests.items())) or "nenhuma quest"
    inv = ", ".join(f"{k}x{v}" for k, v in sorted(s.inventario.items()) if v)
    return f"nível {s.nivel}, {s.classe.split(':')[1]}, {qs}" + (f", inv {inv}" if inv else "") + \
        (f", flags {sorted(s.flags)}" if s.flags else "")


def _diff(a, b, caminho="") -> str | None:
    if type(a) is not type(b):
        return f"{caminho}: {json.dumps(a, ensure_ascii=False)[:160]} ≠ {json.dumps(b, ensure_ascii=False)[:160]}"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{caminho}.{k}: só em {'gerado' if k in b else 'referência'}"
            d = _diff(a[k], b[k], f"{caminho}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            ta = [x.get("texto") if isinstance(x, dict) else x for x in a]
            tb = [x.get("texto") if isinstance(x, dict) else x for x in b]
            return f"{caminho}: {len(a)} itens {ta} ≠ {len(b)} itens {tb}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = _diff(x, y, f"{caminho}[{i}]")
            if d:
                return d
        return None
    return None if a == b else f"{caminho}: {a!r} ≠ {b!r}"


IGNORAR_NA_QUEST = {"giver", "on_accept"}     # on_accept: só o aceite pelo cartaz (Q5); no diálogo já está na opção


def comparar(ref: Dados, novo: Dados) -> list[str]:
    """Lista de diferenças (vazia = equivalentes)."""
    out = []
    for nome, a, b in (("quest", ref.quests, novo.quests), ("npc", ref.npcs, novo.npcs)):
        for k in sorted(set(a) ^ set(b)):
            out.append(f"{nome} {k}: só em {'gerado' if k in b else 'referência'}")
    for qid in sorted(set(ref.quests) & set(novo.quests)):
        a = _norm({k: v for k, v in ref.quests[qid].items() if k not in IGNORAR_NA_QUEST})
        b = _norm({k: v for k, v in novo.quests[qid].items() if k not in IGNORAR_NA_QUEST})
        a.setdefault("requires", {}), b.setdefault("requires", {})
        d = _diff(a, b, qid)
        if d:
            out.append(f"quest diferente: {d}")
    for nid in sorted(set(ref.npcs) & set(novo.npcs)):
        a = {k: v for k, v in ref.npcs[nid].items() if k in ("name", "title", "texture")}
        b = {k: v for k, v in novo.npcs[nid].items() if k in ("name", "title", "texture")}
        if a != b:
            out.append(f"npc diferente: {nid}: {a} ≠ {b}")
    npcs = sorted(set(ref.npcs) & set(novo.npcs))
    vistos = set()
    for s in estados(ref, [novo]):
        for nid in npcs:
            ta = arvore(_flags_normalizadas(Motor(ref, _copia(s))), nid)
            tb = arvore(_flags_ao_gerado(Motor(novo, _copia(s)), novo), nid)
            d = _diff(ta, tb, f"{nid.split(':')[1]}")
            if d and (nid, d) not in vistos:
                vistos.add((nid, d))
                out.append(f"diálogo diferente em [{_descreve(s)}]: {d}")
    return out


def _copia(s: Estado) -> Estado:
    import copy
    return copy.deepcopy(s)


def _flags_ao_gerado(m: Motor, dados: Dados) -> Motor:
    """No estado normalizado as flags não têm "marco:"; o gerado as usa com o prefixo: põe de volta."""
    usadas = set()

    def varre(o):
        if isinstance(o, dict):
            if isinstance(o.get("flag"), str):
                usadas.add(o["flag"])
            for v in o.values():
                varre(v)
        elif isinstance(o, list):
            for v in o:
                varre(v)

    varre(dados.dialogos)
    varre(dados.quests)
    novo = set()
    for f in m.s.flags:
        novo.add(f"marco:{f}" if f"marco:{f}" in usadas else f)
    m.s.flags = novo
    return m
