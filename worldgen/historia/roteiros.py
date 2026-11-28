"""Roteiros: jogadas de teste da história (docs/HISTORIA_MODELO.md seção 6, H16).

Rodam no motor (cópia das regras do mod) sobre o JSON compilado, passando pelo diálogo de verdade: "aceitar"
procura no diálogo do NPC um caminho de opções visíveis que comece a quest; "concluir" cumpre os objetivos e
procura o caminho que entrega. Se o diálogo gerado não oferece a quest, o roteiro falha.

Passos:    nivel N | aceitar Q | concluir Q | escolher E = O | falar NPC | matar MOB | ganhar ITEM [xN]
           | evento E | regiao R ESTADO
Esperado:  disponivel Q | nao disponivel Q | nao_iniciada|ativa|pronta|concluida Q | npc X diz "trecho"
           | marco M | nao marco M | escolha E = O | classe C | faccao F >= N | evento E
"""
from __future__ import annotations

import re
from collections import deque

from .motor import Dados, Estado, Motor
from .problemas import ERRO, Problema


class FalhaDeRoteiro(Exception):
    pass


def _q(x):
    return x if ":" in x else f"oldstories:{x}"


def _caminho(m: Motor, npc: str, quer) -> Motor | None:
    """Abre a conversa com o NPC e procura (em largura) uma opção visível cujas ações satisfazem `quer`.
    Devolve o motor depois de aplicar o caminho inteiro, ou None."""
    m0 = m.copia()
    entrada = m0.abrir(npc)
    if entrada is None:
        return None
    fila = deque([(m0, entrada, 0)])
    vistos = set()
    while fila:
        mm, no, prof = fila.popleft()
        if (no, mm.s.chave()) in vistos or prof > 10:
            continue
        vistos.add((no, mm.s.chave()))
        for o in mm.opcoes(npc, no):
            m2 = mm.copia()
            alvo = quer(o)
            r = m2.escolher(npc, o)
            if r is False:
                continue
            if alvo:
                return m2
            if r:
                fila.append((m2, r, prof + 1))
    return None


def _acoes(o):
    return o.get("actions", [])


def _aceitar(m: Motor, qid: str) -> Motor:
    q = m.d.quests.get(qid)
    if q is None:
        raise FalhaDeRoteiro(f"a quest {qid} não existe")
    if not m.disponivel(qid):
        raise FalhaDeRoteiro(f"{qid} não está disponível (estado {m.estado(qid)})")
    npcs = [q["giver"]] if "giver" in q else sorted(m.d.npcs)
    for npc in npcs:
        r = _caminho(m, npc, lambda o: any(a["type"] == "start_quest" and a["quest"] == qid for a in _acoes(o)))
        if r:
            return r
    raise FalhaDeRoteiro(f"nenhum diálogo ({', '.join(npcs)}) oferece {qid} agora")


def _cumprir(m: Motor, qid: str):
    q = m.d.quests[qid]
    for i, o in enumerate(q["objectives"]):
        falta = o.get("count", 1) - m.progresso(qid, i)
        for _ in range(max(falta, 0)):
            if m.estado(qid) not in ("active", "ready"):
                return
            if o["type"] == "kill":
                m.ao_matar(o["mob"])
            elif o["type"] == "collect":
                m.ganhar_item(o["item"] if isinstance(o["item"], str) else o["item"]["id"])
            elif o["type"] == "deliver":
                m.ganhar_item(o["item"], o.get("count", 1))
                if m.abrir(o["npc"]) is None:
                    raise FalhaDeRoteiro(f"{qid}: o NPC {o['npc']} que recebe não existe")
                break
            elif o["type"] == "talk":
                if m.abrir(o["npc"]) is None:
                    raise FalhaDeRoteiro(f"{qid}: o NPC {o['npc']} do objetivo não existe")
            elif o["type"] == "reach":
                m.ao_chegar(o["place"])


def _entregar(m: Motor, qid: str, escolha: str | None) -> Motor:
    q = m.d.quests[qid]
    if "turn_in" not in q:
        if m.estado(qid) != "completed":
            raise FalhaDeRoteiro(f"{qid} não se completou sozinha")
        return m

    def quer(o):
        acs = _acoes(o)
        if not any(a["type"] == "complete_quest" and a["quest"] == qid for a in acs):
            return False
        flags = [a["flag"] for a in acs if a["type"] == "set_flag" and a["flag"].startswith("escolha:")]
        if escolha is None:
            if flags:
                raise FalhaDeRoteiro(f"{qid} termina numa escolha: use 'escolher'")
            return True
        return escolha in flags

    r = _caminho(m, q["turn_in"], quer)
    if r is None:
        raise FalhaDeRoteiro(f"o diálogo de {q['turn_in']} não entrega {qid}"
                             + (f" com {escolha}" if escolha else "") + f" (estado {m.estado(qid)})")
    return r


def _quest_da_escolha(m: Motor, esc: str) -> str | None:
    for dlg in m.d.dialogos.values():
        for node in dlg["nodes"].values():
            for o in node.get("options", []):
                acs = _acoes(o)
                if any(a["type"] == "set_flag" and a["flag"] == esc for a in acs):
                    for a in acs:
                        if a["type"] == "complete_quest":
                            return a["quest"]
    return None


def passo(m: Motor, texto: str) -> Motor:
    t = " ".join(str(texto).split())
    if mm := re.match(r"^nivel (\d+)$", t):
        m.s.nivel = int(mm.group(1))
        return m
    if mm := re.match(r"^aceitar (\S+)$", t):
        return _aceitar(m, _q(mm.group(1)))
    if mm := re.match(r"^concluir (\S+)$", t):
        qid = _q(mm.group(1))
        if m.estado(qid) == "not_started":
            m = _aceitar(m, qid)
        _cumprir(m, qid)
        return _entregar(m, qid, None)
    if mm := re.match(r"^escolher (\w+) ?= ?(\w+)$", t):
        esc = f"escolha:{mm.group(1)}={mm.group(2)}"
        qid = _quest_da_escolha(m, esc)
        if qid is None:
            raise FalhaDeRoteiro(f"nenhuma entrega grava {esc}")
        if m.estado(qid) == "not_started":
            m = _aceitar(m, qid)
        _cumprir(m, qid)
        return _entregar(m, qid, esc)
    if mm := re.match(r"^falar (\S+)$", t):
        if m.abrir(_q(mm.group(1))) is None:
            raise FalhaDeRoteiro(f"o NPC {mm.group(1)} não existe")
        return m
    if mm := re.match(r"^matar (\S+)$", t):
        m.ao_matar(mm.group(1))
        return m
    if mm := re.match(r"^ganhar (\S+)(?: x(\d+))?$", t):
        m.ganhar_item(mm.group(1), int(mm.group(2) or 1))
        return m
    if mm := re.match(r"^evento (\w+)$", t):
        m.s.eventos.add(mm.group(1))
        return m
    if mm := re.match(r"^regiao (\w+) (\w+)$", t):
        m.s.regioes[mm.group(1)] = mm.group(2)
        return m
    raise FalhaDeRoteiro(f"passo desconhecido: {texto!r}")


def esperado(m: Motor, texto: str):
    t = " ".join(str(texto).split())
    if mm := re.match(r"^(nao )?disponivel (\S+)$", t):
        v = m.disponivel(_q(mm.group(2)))
        if v == bool(mm.group(1)):
            raise FalhaDeRoteiro(f"esperava {t}; estado de {mm.group(2)}: {m.estado(_q(mm.group(2)))}")
        return
    if mm := re.match(r"^(nao_iniciada|ativa|pronta|concluida) (\S+)$", t):
        st = {"nao_iniciada": "not_started", "ativa": "active", "pronta": "ready", "concluida": "completed"}
        atual = m.estado(_q(mm.group(2)))
        if atual != st[mm.group(1)]:
            raise FalhaDeRoteiro(f"esperava {t}; está {atual}")
        return
    if mm := re.match(r'^npc (\S+) diz "(.+)"$', t):
        m2 = m.copia()
        npc = _q(mm.group(1))
        no = m2.abrir(npc)
        if no is None:
            raise FalhaDeRoteiro(f"o NPC {mm.group(1)} não existe")
        fala = m2.dialogo(npc)["nodes"][no]["text"]
        if mm.group(2) not in fala:
            raise FalhaDeRoteiro(f"{mm.group(1)} diz {fala[:90]!r}, sem {mm.group(2)!r}")
        return
    if mm := re.match(r"^(nao )?marco (\w+)$", t):
        tem = f"marco:{mm.group(2)}" in m.s.flags or mm.group(2) in m.s.flags
        if tem == bool(mm.group(1)):
            raise FalhaDeRoteiro(f"esperava {t}")
        return
    if mm := re.match(r"^escolha (\w+) ?= ?(\w+)$", t):
        if f"escolha:{mm.group(1)}={mm.group(2)}" not in m.s.flags:
            raise FalhaDeRoteiro(f"esperava {t}")
        return
    if mm := re.match(r"^classe (\w+)$", t):
        if m.s.classe != _q(mm.group(1)):
            raise FalhaDeRoteiro(f"esperava classe {mm.group(1)}; é {m.s.classe}")
        return
    if mm := re.match(r"^faccao (\w+) >= (-?\d+)$", t):
        if m.s.faccoes.get(mm.group(1), 0) < int(mm.group(2)):
            raise FalhaDeRoteiro(f"esperava {t}; tem {m.s.faccoes.get(mm.group(1), 0)}")
        return
    if mm := re.match(r"^evento (\w+)$", t):
        if mm.group(1) not in m.s.eventos:
            raise FalhaDeRoteiro(f"esperava {t}")
        return
    raise FalhaDeRoteiro(f"esperado desconhecido: {texto!r}")


def rodar(roteiro, dados: Dados, classe_padrao: str) -> list[Problema]:
    onde = f"roteiro:{roteiro.id}"
    m = Motor(dados, Estado(classe=_q(roteiro.classe or classe_padrao)))
    try:
        for i, p in enumerate(roteiro.passos):
            try:
                m = passo(m, p)
            except FalhaDeRoteiro as e:
                raise FalhaDeRoteiro(f"passo {i + 1} ({p}): {e}") from None
        for e in roteiro.esperado:
            esperado(m, e)
    except FalhaDeRoteiro as e:
        return [Problema("H16", ERRO, onde, str(e))]
    return []
