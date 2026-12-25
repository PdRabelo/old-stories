"""Ranks de skill (docs/CLASSES_MAGO.md seção 5): a mesma conta do `SkillRanks.java`.

O bloco "ranks" do JSON da skill:

    "ranks": {
      "max": 5,
      "values": {"events.bolt.range": [6, 8, 10, 12, 14]},
      "milestones": {"3": {"events.bolt.pierce": 1}},
      "notes": {"3": "Atravessa o primeiro alvo."}
    }

Cada rank vira um JSON de skill completo: o resto do arquivo, os valores daquele rank e os marcos até ele.
Caminhos com ponto; numa lista, o índice ou o "id" do elemento; nos marcos, "+" acrescenta no fim da lista.
Em `values` o campo tem de existir (pega erro de digitação); os marcos podem criar campos e eventos.
`notes` é o texto de cada marco para a dica da árvore de skills (o jogador não lê o remendo de JSON).
A forja usa isto na QA (cada rank passa pela conferência) e a calculadora (C3) para os números por rank.
"""
from __future__ import annotations

import copy

MAX_RANK = 20


def shape_errors(ranks) -> list[str]:
    """O que está errado no formato do bloco (vazio = ok). Mesmas regras do Java."""
    if not isinstance(ranks, dict):
        return ["ranks: tem de ser um objeto"]
    err = []
    for k in ranks:
        if k not in ("max", "values", "milestones", "notes"):
            err.append(f"ranks.{k}: campo desconhecido (aceita max, values, milestones, notes)")
    mx = ranks.get("max")
    if not isinstance(mx, int) or not 1 <= mx <= MAX_RANK:
        return err + [f"ranks.max: inteiro de 1 a {MAX_RANK}"]
    for path, vals in (ranks.get("values") or {}).items():
        if not isinstance(vals, list) or len(vals) != mx:
            n = len(vals) if isinstance(vals, list) else "?"
            err.append(f"ranks.values \"{path}\" tem {n} números; precisa de {mx} (um por rank)")
        elif not all(isinstance(v, (int, float)) for v in vals):
            err.append(f"ranks.values \"{path}\": só números")
    for key, patch in (ranks.get("milestones") or {}).items():
        try:
            r = int(key)
        except ValueError:
            err.append(f"ranks.milestones: a chave \"{key}\" não é um rank")
            continue
        if not 1 <= r <= mx:
            err.append(f"ranks.milestones: o rank {key} passa do máximo {mx}")
        if not isinstance(patch, dict):
            err.append(f"ranks.milestones.{key}: tem de ser um objeto {{caminho: valor}}")
    for key, note in (ranks.get("notes") or {}).items():
        try:
            r = int(key)
        except ValueError:
            err.append(f"ranks.notes: a chave \"{key}\" não é um rank")
            continue
        if not 1 <= r <= mx:
            err.append(f"ranks.notes: o rank {key} passa do máximo {mx}")
        if not isinstance(note, str):
            err.append(f"ranks.notes.{key}: tem de ser um texto")
    return err


def missing_notes(ranks: dict) -> list[str]:
    """Ranks com marco e sem nota: a dica da árvore não terá o que dizer (aviso, não erro). Marco que só troca o visual
    (`events.<id>.fx` e o que há dentro) não aparece na dica e não pede nota."""
    notes = ranks.get("notes") or {}
    marks = ranks.get("milestones") or {}
    return [k for k in sorted(marks, key=int) if not str(notes.get(k, "")).strip()
            and not all(".fx." in path or path.endswith(".fx") for path in marks[k])]


def apply(base: dict, ranks: dict, rank: int) -> dict:
    """O JSON da skill naquele rank. ValueError com a mensagem se um caminho não existir."""
    out = copy.deepcopy(base)
    for path, vals in (ranks.get("values") or {}).items():
        v = vals[rank - 1]
        _set(out, path, int(v) if float(v).is_integer() else v, must_exist=True)
    for key in sorted((ranks.get("milestones") or {}), key=int):
        if int(key) <= rank:
            for path, value in ranks["milestones"][key].items():
                _set(out, path, copy.deepcopy(value), must_exist=False)
    return out


def expand(skill: dict) -> list[dict]:
    """A skill em cada rank (sem o bloco "ranks"); skill sem ranks vira uma lista de um."""
    ranks = skill.get("ranks")
    base = {k: v for k, v in skill.items() if k != "ranks"}
    if not ranks:
        return [base]
    return [apply(base, ranks, r) for r in range(1, ranks["max"] + 1)]


def _set(root: dict, path: str, value, must_exist: bool):
    parts = path.split(".")
    node = root
    for part in parts[:-1]:
        node = _child(node, part, path, must_exist)
    last = parts[-1]
    if isinstance(node, dict):
        if must_exist and last not in node:
            raise ValueError(f"o campo \"{path}\" não existe na skill")
        node[last] = value
    elif isinstance(node, list):
        if last == "+":
            if must_exist:
                raise ValueError(f"\"+\" só vale nos marcos ({path})")
            node.append(value)
        else:
            node[_index(node, last, path)] = value
    else:
        raise ValueError(f"\"{path}\" passa por um valor que não é objeto nem lista")


def _child(node, part, path, must_exist):
    if isinstance(node, dict):
        if part not in node:
            if must_exist:
                raise ValueError(f"o campo \"{path}\" não existe na skill (falta \"{part}\")")
            node[part] = {}
        return node[part]
    if isinstance(node, list):
        return node[_index(node, part, path)]
    raise ValueError(f"\"{path}\" passa por um valor que não é objeto nem lista")


def _index(lst: list, part: str, path: str) -> int:
    try:
        i = int(part)
    except ValueError:
        for i, el in enumerate(lst):
            if isinstance(el, dict) and str(el.get("id")) == part:
                return i
        raise ValueError(f"\"{path}\": nenhum elemento da lista tem \"id\": \"{part}\"")
    if not 0 <= i < len(lst):
        raise ValueError(f"\"{path}\": a lista não tem o índice {i}")
    return i
