"""Os números do balanço (docs/BALANCO_COMBATE.md 6): uma camada por cima do que as forjas escrevem.

A forja desenha o golpe (a animação, em que tick bate, o efeito, o som); quanto ele dói, quanto custa e quanto espera é
decisão de balanço, e mora em `numeros.json`, com o porquê. O exportador das forjas chama `por_cima` ao gravar, então
refazer a arte de um mob não desfaz o balanço; `aplicar` escreve os mesmos valores nos JSON instalados sem mexer em mais
nada do arquivo (nem na formatação: outra sessão pode estar editando os sons).

Caminho de um valor: `model.attacks[kick].cooldown_ticks`. Entre colchetes, o `anim`, o `id` ou a posição na lista;
entre aspas simples, uma chave que tem ponto (`ranks.values.'events.strike.heavy'`).
Valor `{"$tira": true}` apaga a chave.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARQ = AQUI / "numeros.json"
DADOS = AQUI.parents[3] / "src" / "main" / "resources" / "data" / "oldstories" / "oldstories"
TIRA = {"$tira": True}
_PASSO = re.compile(r"'([^']+)'|([^.\[\]']+)|\[([^\]]+)\]")


def ler() -> dict[str, dict]:
    """arquivo ("mob/wolf") -> {"porque": texto, "valores": {caminho: valor}}"""
    if not ARQ.exists():
        return {}
    return {k: v for k, v in json.loads(ARQ.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def passos(caminho: str) -> list[tuple[str, str]]:
    """'a.b[x].c' -> [('k','a'), ('k','b'), ('i','x'), ('k','c')]"""
    return [("k", q or a) if q or a else ("i", b) for q, a, b in _PASSO.findall(caminho)]


def _posicao(lista: list, qual: str) -> int:
    for i, x in enumerate(lista):
        if isinstance(x, dict) and qual in (x.get("anim"), x.get("id"), x.get("skill")):
            return i
    if qual.lstrip("-").isdigit() and int(qual) < len(lista):
        return int(qual)
    raise KeyError(f"[{qual}] não existe na lista")


def pegar(d, caminho: str, padrao=None):
    """O valor no caminho, ou o padrão."""
    try:
        for t, p in passos(caminho):
            d = d[p] if t == "k" else d[_posicao(d, p)]
        return d
    except (KeyError, IndexError, TypeError):
        return padrao


def _por(d, caminho: str, valor) -> None:
    ps = passos(caminho)
    for t, p in ps[:-1]:
        d = d[p] if t == "k" else d[_posicao(d, p)]
    t, p = ps[-1]
    chave = p if t == "k" else _posicao(d, p)
    if valor == TIRA:
        if t == "k":
            d.pop(p, None)
        else:
            d.pop(chave)
    else:
        d[chave] = valor


def por_cima(arquivo: str, d: dict) -> dict:
    """Põe os números do balanço no dicionário que a forja vai gravar (muda e devolve o mesmo)."""
    for caminho, valor in ler().get(arquivo, {}).get("valores", {}).items():
        _por(d, caminho, valor)
    return d


# --- escrever no JSON instalado sem reformatar ----------------------------------------------------------------------

_DEC = json.JSONDecoder()
_BRANCO = re.compile(r"[ \t\r\n]*")


def _pula(s: str, i: int) -> int:
    return _BRANCO.match(s, i).end()


def _filhos(s: str, i: int):
    """Os filhos do objeto ou lista que começa em i: (chave ou posição, começo da chave, começo do valor, fim)."""
    fecha = "}" if s[i] == "{" else "]"
    obj = s[i] == "{"
    j, n, out = _pula(s, i + 1), 0, []
    while s[j] != fecha:
        k0 = j
        if obj:
            chave, j = _DEC.raw_decode(s, j)
            j = _pula(s, _pula(s, j) + 1)       # os dois pontos
        else:
            chave = n
        v0 = j
        _, j = _DEC.raw_decode(s, j)
        out.append((chave, k0, v0, j))
        n += 1
        j = _pula(s, j)
        if s[j] == ",":
            j = _pula(s, j + 1)
    return out


def escrever(texto: str, caminho: str, valor) -> str:
    """O texto do JSON com um valor trocado (ou criado, ou apagado); o resto fica byte a byte como estava."""
    ps = passos(caminho)
    i = _pula(texto, 0)
    for n, (t, p) in enumerate(ps):
        fs = _filhos(texto, i)
        if t == "i":
            lista, _ = _DEC.raw_decode(texto, i)
            p = _posicao(lista, p)
        achou = next((x for x in enumerate(fs) if x[1][0] == p), None)
        if n < len(ps) - 1:
            if achou is None:
                raise KeyError(f"{caminho}: falta '{p}'")
            i = achou[1][2]
            continue
        if achou is None:
            if valor == TIRA:
                return texto
            if t == "i":
                raise KeyError(f"{caminho}: falta [{p}]")
            novo = f"{json.dumps(p)}: {json.dumps(valor, ensure_ascii=False)}"
            j = i + 1
            branco = texto[j:_pula(texto, j)]
            return texto[:j] + branco + novo + ("," if fs else "") + (branco or " ") * bool(fs) + texto[_pula(texto, j):]
        pos, (_, k0, v0, fim) = achou
        if valor == TIRA:
            if pos + 1 < len(fs):
                return texto[:k0] + texto[fs[pos + 1][1]:]
            return texto[:fs[pos - 1][3] if pos else i + 1] + texto[fim:]
        velho, _ = _DEC.raw_decode(texto, v0)
        if velho == valor and type(velho) is type(valor):
            return texto
        return texto[:v0] + json.dumps(valor, ensure_ascii=False) + texto[fim:]
    return texto


def _grava(arq: Path, texto: str) -> None:
    for tentativa in range(6):
        try:
            with open(arq, "w", encoding="utf-8", newline="") as f:
                f.write(texto)
            return
        except OSError:
            if tentativa == 5:
                raise
            time.sleep(0.5)


def aplicar(so: list[str] | None = None, gravar: bool = True) -> list[tuple[str, str, object, object]]:
    """Escreve os números nos JSON instalados. Devolve o que mudou: (arquivo, caminho, antes, depois)."""
    mudou = []
    for arquivo, e in ler().items():
        if so and arquivo not in so and arquivo.split("/")[-1] not in so:
            continue
        arq = DADOS / f"{arquivo}.json"
        with open(arq, encoding="utf-8", newline="") as f:
            antes = f.read()
        texto = antes
        for caminho, valor in e.get("valores", {}).items():
            velho = pegar(json.loads(texto), caminho)
            novo = escrever(texto, caminho, valor)
            if novo != texto:
                mudou.append((arquivo, caminho, velho, None if valor == TIRA else valor))
                texto = novo
        if texto != antes:
            json.loads(texto)                   # nunca grava um arquivo quebrado
            if gravar:
                _grava(arq, texto)
    return mudou


def por(arquivo: str, valores: dict, porque: str | None = None) -> None:
    """Acrescenta números à camada (o laço do balanço e os scripts usam isto)."""
    tudo = json.loads(ARQ.read_text(encoding="utf-8")) if ARQ.exists() else {}
    e = tudo.setdefault(arquivo, {"porque": "", "valores": {}})
    e["valores"].update(valores)
    if porque:
        e["porque"] = porque
    _grava(ARQ, json.dumps(tudo, ensure_ascii=False, indent=2) + "\n")
