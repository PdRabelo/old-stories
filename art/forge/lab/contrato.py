"""O contrato de combate de cada mob (laboratório de combate; docs/LAB_COMBATE.md seção 7.3).

Contrato = padrões do patamar (contratos/patamares.json) + o que o mob sobrescreve (contratos/<mob>.json). Sem
arquivo do mob, o contrato nasce do que o projeto já tem: o patamar da coluna "Papel" do docs/BESTIARIO.md e a lição
da coluna "Lição" do docs/CAMPINA_MOBS.md. O agente não muda contrato (D9): só o usuário.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PASTA = AQUI / "contratos"
REPO = AQUI.parents[2]
BESTIARIO = REPO / "docs/BESTIARIO.md"
CAMPINA = REPO / "docs/CAMPINA_MOBS.md"
PATAMARES = ("comum", "elite", "mini-boss", "boss")


@dataclass
class Contrato:
    mob: str
    patamar: str
    numeros: dict
    licao: str = ""
    hipoteses: list = field(default_factory=list)
    assinatura: list = field(default_factory=list)
    assinatura_confirmada: bool = False
    encontro: str = "sozinho"
    origem: dict = field(default_factory=dict)      # de onde veio cada campo (arquivo, bestiário, padrão)

    def n(self, chave: str):
        return self.numeros.get(chave)


def _tabelas_md(texto: str):
    """Cada tabela markdown como (cabeçalho, linhas), com as células já limpas."""
    linhas = texto.splitlines()
    i = 0
    while i < len(linhas):
        if linhas[i].startswith("|") and i + 1 < len(linhas) and re.match(r"^\|[\s:|-]+\|$", linhas[i + 1].strip()):
            cab = [c.strip().lower() for c in linhas[i].strip().strip("|").split("|")]
            corpo = []
            j = i + 2
            while j < len(linhas) and linhas[j].startswith("|"):
                corpo.append([c.strip() for c in linhas[j].strip().strip("|").split("|")])
                j += 1
            yield cab, corpo
            i = j
        else:
            i += 1


def _coluna(cab: list[str], *nomes: str) -> int | None:
    for k, c in enumerate(cab):
        if any(c.startswith(n) for n in nomes):
            return k
    return None


def _ids(celula: str) -> list[str]:
    return re.findall(r"`([a-z0-9_]+)`", celula)


def do_bestiario(caminho: Path = BESTIARIO) -> dict[str, str]:
    """id -> patamar (a coluna "Papel" do índice do bestiário)."""
    out: dict[str, str] = {}
    if not caminho.exists():
        return out
    for cab, corpo in _tabelas_md(caminho.read_text(encoding="utf-8")):
        ci, cp = _coluna(cab, "id"), _coluna(cab, "papel")
        if ci is None or cp is None:
            continue
        for row in corpo:
            if len(row) <= max(ci, cp):
                continue
            papel = row[cp].strip().lower()
            for mob in _ids(row[ci]):
                if papel in PATAMARES:
                    out.setdefault(mob, papel)
    return out


def da_campina(caminho: Path = CAMPINA) -> dict[str, str]:
    """id -> lição (a coluna "Lição" das tabelas do docs/CAMPINA_MOBS.md)."""
    out: dict[str, str] = {}
    if not caminho.exists():
        return out
    for cab, corpo in _tabelas_md(caminho.read_text(encoding="utf-8")):
        ci, cl = _coluna(cab, "id"), _coluna(cab, "lição", "licao")
        if ci is None or cl is None:
            continue
        for row in corpo:
            if len(row) <= max(ci, cl):
                continue
            licao = row[cl].strip()
            if not licao or licao in ("—", "-"):
                continue
            for mob in _ids(row[ci]):
                out.setdefault(mob, licao)
    return out


def padroes() -> dict:
    d = json.loads((PASTA / "patamares.json").read_text(encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def carregar(mob: str, _cache: dict = {}) -> Contrato:
    if "bestiario" not in _cache:
        _cache["bestiario"] = do_bestiario()
        _cache["campina"] = da_campina()
        _cache["padroes"] = padroes()
    pads = _cache["padroes"]
    arq = PASTA / f"{mob}.json"
    proprio = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    origem = {}
    if "patamar" in proprio:
        patamar, origem["patamar"] = proprio["patamar"], f"contratos/{mob}.json"
    elif mob in _cache["bestiario"]:
        patamar, origem["patamar"] = _cache["bestiario"][mob], "BESTIARIO.md (coluna Papel)"
    else:
        patamar, origem["patamar"] = "comum", "padrão (o bestiário não declara o papel)"
    if patamar not in pads:
        origem["patamar"] += f"; '{patamar}' desconhecido, valeu 'comum'"
        patamar = "comum"
    if proprio.get("licao"):
        licao, origem["licao"] = proprio["licao"], f"contratos/{mob}.json"
    else:
        licao = _cache["campina"].get(mob, "")
        origem["licao"] = "CAMPINA_MOBS.md (coluna Lição)" if licao else "não declarada"
    numeros = dict(pads[patamar])
    numeros.update(proprio.get("numeros", {}))
    return Contrato(mob=mob, patamar=patamar, numeros=numeros, licao=licao,
                    hipoteses=proprio.get("hipoteses", []), assinatura=proprio.get("assinatura", []),
                    assinatura_confirmada=proprio.get("assinatura_confirmada", False),
                    encontro=proprio.get("encontro", "sozinho"), origem=origem)
