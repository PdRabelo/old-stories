"""Cânone: o que o usuário aprovou não muda de estrutura (docs/HISTORIA_MODELO.md seção 5, H12).

`historia/canone.lock.json`:
    {"pecas": {"quest:x": {"assinatura": {...}, "textos": "<sha1>", "fatos": ["marco:y", ...]}, ...},
     "historico": [{"data": "...", "acao": "canonizar|descanonizar", "alvo": "...", "motivo": "..."}]}

Só o usuário roda `canonizar` e `descanonizar`; o agente nunca.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path

from .carregar import Historia, No, Npc, Quest
from .problemas import AVISO, ERRO, Problema


def _s(lista):
    return sorted(str(x) for x in lista)


def _opcoes(no: No | None):
    if no is None:
        return None
    return [{"quando": _s(o.quando), "ir": o.ir, "efeitos": _s(o.efeitos)} for o in no.opcoes]


def assinatura_quest(q: Quest) -> dict:
    return {
        "requer": _s(q.requer), "produz": _s(q.produz), "recompensas": _s(q.recompensas),
        "oferece": q.oferece, "entrega": q.entrega, "global": q.global_, "tipo": q.tipo,
        "objetivos": [{"tipo": o.tipo, "alvo": o.alvo, "x": o.x, "onde": o.onde, "para": o.para,
                       "opcoes": _opcoes(o.no)} for o in q.objetivos],
        "escolha": None if not q.escolha else {
            "id": q.escolha.id,
            "opcoes": {n: {"efeitos": _s(o.efeitos), "ir": o.ir} for n, o in sorted(q.escolha.opcoes.items())}},
        "oferta": None if not q.oferta else {"entrada": q.oferta.entrada, "ao_aceitar": _s(q.oferta.ao_aceitar)},
        "entrega_ir": q.fala_entrega.ir if q.fala_entrega else None,
        "aceito": _opcoes(q.aceito), "lembrete": _opcoes(q.lembrete), "entregue": _opcoes(q.entregue),
    }


def textos_quest(q: Quest) -> str:
    partes = [q.titulo, q.diario]
    for no in (q.aceito, q.lembrete, q.entregue):
        if no:
            partes += [no.fala] + [o.texto for o in no.opcoes]
    if q.oferta:
        partes += [q.oferta.fala, q.oferta.aceitar, str(q.oferta.recusar)]
    if q.fala_entrega:
        partes += [q.fala_entrega.fala, q.fala_entrega.entregar]
    if q.nao_pronto:
        partes += [q.nao_pronto.opcao, q.nao_pronto.fala, q.nao_pronto.resposta]
    return hashlib.sha1("\n".join(partes).encode("utf-8")).hexdigest()[:12]


def assinatura_npc(n: Npc) -> dict:
    return {
        "faccao": n.faccao, "ocupante": n.ocupante, "visivel_quando": _s(n.visivel_quando), "loja": n.loja,
        "inicio": n.inicio, "aposentado": n.aposentado,
        "entradas": [{"quando": _s(q), "ir": ir} for q, ir in n.entradas],
        "nos": {nome: _opcoes(no) for nome, no in sorted(n.nos.items())},
    }


def textos_npc(n: Npc) -> str:
    partes = [n.nome, n.titulo]
    for nome, no in sorted(n.nos.items()):
        partes += [nome, no.fala] + [o.texto for o in no.opcoes]
    return hashlib.sha1("\n".join(partes).encode("utf-8")).hexdigest()[:12]


def fatos_de_quest(q: Quest) -> list[str]:
    out = [f"marco:{m}" for m in q.produz] + [f"marco:{e.alvo}" for e in q.recompensas if e.tipo == "marco"]
    if q.escolha:
        out += [f"escolha:{q.escolha.id}={n}" for n in q.escolha.opcoes]
        for o in q.escolha.opcoes.values():
            out += [f"marco:{e.alvo}" for e in o.efeitos if e.tipo == "marco"]
    return sorted(set(out))


def fatos_de_npc(n: Npc) -> list[str]:
    return sorted({f"marco:{e.alvo}" for no in n.nos.values() for o in no.opcoes for e in o.efeitos
                   if e.tipo == "marco"})


def peca(h: Historia, chave: str):
    tipo, i = chave.split(":", 1)
    return (h.quests if tipo == "quest" else h.npcs).get(i)


def registro(h: Historia, chave: str) -> dict:
    p = peca(h, chave)
    if chave.startswith("quest:"):
        return {"assinatura": assinatura_quest(p), "textos": textos_quest(p), "fatos": fatos_de_quest(p)}
    return {"assinatura": assinatura_npc(p), "textos": textos_npc(p), "fatos": fatos_de_npc(p)}


def alvos(h: Historia, alvo: str) -> list[str]:
    """Um alvo vira peças: quest, npc, "regiao/arco" ou região inteira."""
    if alvo in h.quests:
        return [f"quest:{alvo}"]
    if alvo in h.npcs:
        return [f"npc:{alvo}"]
    if alvo in h.arcos:
        return [f"quest:{q.id}" for q in h.quests.values() if q.arco == alvo]
    if alvo in h.regioes:
        return [f"quest:{q.id}" for q in h.quests.values() if q.regiao == alvo] + \
            [f"npc:{n.id}" for n in h.npcs.values() if n.regiao == alvo]
    raise KeyError(f"'{alvo}' não é quest, NPC, arco (regiao/arco) nem região")


def _gravar(h: Historia, lock: dict):
    (h.raiz / "canone.lock.json").write_text(json.dumps(lock, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def canonizar(h: Historia, alvo: str) -> list[str]:
    lock = h.canone or {"pecas": {}, "historico": []}
    chaves = alvos(h, alvo)
    for c in chaves:
        lock["pecas"][c] = registro(h, c)
    lock.setdefault("historico", []).append(
        {"data": datetime.date.today().isoformat(), "acao": "canonizar", "alvo": alvo, "pecas": chaves})
    _gravar(h, lock)
    h.canone = lock
    return chaves


def descanonizar(h: Historia, alvo: str, motivo: str) -> list[str]:
    if not motivo:
        raise ValueError("descanonizar pede um motivo")
    lock = h.canone or {"pecas": {}, "historico": []}
    chaves = [c for c in lock["pecas"] if c == alvo or c.split(":", 1)[1] == alvo]
    if not chaves:
        try:
            chaves = [c for c in alvos(h, alvo) if c in lock["pecas"]]
        except KeyError:
            chaves = []
    for c in chaves:
        del lock["pecas"][c]
    lock.setdefault("historico", []).append(
        {"data": datetime.date.today().isoformat(), "acao": "descanonizar", "alvo": alvo, "pecas": chaves,
         "motivo": motivo})
    _gravar(h, lock)
    h.canone = lock
    return chaves


def verificar_canone(h: Historia, produtores: dict) -> list[Problema]:
    """H12. `produtores`: fato -> [chaves das peças que o produzem]."""
    out = []
    pecas = (h.canone or {}).get("pecas", {})
    for chave, reg in sorted(pecas.items()):
        p = peca(h, chave)
        if p is None:
            out.append(Problema("H12", ERRO, chave, "peça canônica sumiu (aposente em vez de apagar)"))
            continue
        atual = registro(h, chave)
        if atual["assinatura"] != reg["assinatura"]:
            mudou = sorted(k for k in atual["assinatura"] if atual["assinatura"][k] != reg["assinatura"].get(k))
            out.append(Problema("H12", ERRO, chave,
                                f"estrutura canônica mudou ({', '.join(mudou)}); só o usuário descanoniza"))
        elif atual["textos"] != reg["textos"]:
            out.append(Problema("H12", AVISO, chave, "texto de peça canônica mudou (permitido; confira o tom)"))
        for f in reg["fatos"]:
            for outro in produtores.get(f, []):
                if outro != chave:
                    out.append(Problema("H12", ERRO, outro,
                                        f"produz {f}, que é fato canônico de {chave}; só o dono produz"))
    return out
