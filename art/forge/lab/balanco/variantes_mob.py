"""Variantes de mob só do laboratório: o mesmo mob com alguns números trocados, lado a lado no mesmo lote.

Servem para duas perguntas: quanto uma peça da luta vale (o Campeão sem a sombra, sem os soldados) e qual de dois
números é melhor, com as mesmas sementes e as mesmas personas. `variantes_mob.json`:

    {"<mob>": {"<nome>": {"porque": "...", "valores": {caminho: valor}, "sombra": {caminho: valor}, "soldado": {...}}}}

Os caminhos são os de numeros.py, por cima do JSON instalado. `sombra` e `soldado` mudam o parceiro que o chefe solta: o
laboratório escreve uma cópia dele e aponta o chefe para ela. O id da variante é `<mob>_v_<nome>` e só existe no mundo do
laboratório (run-lab/lab/datapacks/labteste).
"""
from __future__ import annotations

import json
from pathlib import Path

from . import numeros as N

ARQ = Path(__file__).resolve().parent / "variantes_mob.json"


def ler() -> dict[str, dict]:
    if not ARQ.exists():
        return {}
    return {k: v for k, v in json.loads(ARQ.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def nome(mob: str, variante: str) -> str:
    return f"{mob}_v_{variante}" if variante else mob


def _mob(ident: str) -> dict:
    return json.loads((N.DADOS / "mob" / f"{ident}.json").read_text(encoding="utf-8"))


def _troca(d: dict, valores: dict) -> dict:
    for caminho, valor in valores.items():
        N._por(d, caminho, valor)
    return d


def _parceiros(d: dict) -> list[tuple[str, dict, str]]:
    """(papel, fase, chave) dos ids de mob que o chefe solta."""
    out = []
    for f in ((d.get("model") or {}).get("boss") or {}).get("phases", []):
        if f.get("shade_entity"):
            out.append(("sombra", f, "shade_entity"))
        if (f.get("summon") or {}).get("mob"):
            out.append(("soldado", f["summon"], "mob"))
    return out


def definicoes() -> dict[str, dict]:
    """id -> JSON de todas as variantes (e das cópias dos parceiros que elas mudam)."""
    out: dict[str, dict] = {}
    for mob, vs in ler().items():
        for v, e in vs.items():
            d = _troca(_mob(mob), e.get("valores", {}))
            for papel, dono, chave in _parceiros(d):
                if e.get(papel):
                    base = dono[chave].split(":")[-1]
                    out[nome(base, v)] = _troca(_mob(base), e[papel])
                    dono[chave] = f"oldstories:{nome(base, v)}"
            out[nome(mob, v)] = d
    return out
