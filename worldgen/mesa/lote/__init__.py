"""Lotes (E4b, docs/MESA_LOTE.md): construir sob medida para o lugar.

- ficha.py: a ficha do lugar (dados e imagens do chão, da água, das árvores e do entorno do lote);
- implantacao.py: a proposta tracejada da IA (plantas, caminhos, cercas, plantação) no marcas.json;
- folha.py: a folha do lote (o lugar inteiro com as obras, no relevo de verdade, antes e depois).

O lote é uma marca de área `classe: lote` com o programa no `texto` e a etapa em `etapa`. O lugar aprovado é
`lugares/<id>.yaml` com `lote: marca:<id>`; as construções dele apontam para o lugar.
"""

from __future__ import annotations

from pathlib import Path

from ..dados import ETAPAS_LOTE, lotes, partes_do_lote

OUT = Path(__file__).resolve().parents[2] / "out" / "lotes"


def achar(v, lote_id: str) -> dict:
    for m in lotes(v.marcas):
        if m["id"] == lote_id:
            return m
    raise KeyError(f"não há lote '{lote_id}' no marcas.json (uma área com classe 'lote')")


def lugar_do_lote(v, lote_id: str):
    """O lugar (Entidade) com lote: marca:<id>, ou None."""
    for lg in v.lugares.values():
        if lg.dados.get("lote") == f"marca:{lote_id}":
            return lg
    return None


def construcoes_do_lote(v, lote_id: str) -> list:
    """As construções (Entidade) do lugar do lote."""
    lg = lugar_do_lote(v, lote_id)
    if lg is None:
        return []
    return [c for c in v.construcoes.values() if c.dados.get("lugar") == lg.ref]


def mudar_etapa(v, lote_id: str, etapa: str) -> str:
    """Grava a etapa na marca do lote (relendo o marcas.json, como a página)."""
    import json
    from ..pagina import gravar_marcas
    if etapa not in ETAPAS_LOTE:
        raise ValueError(f"etapa '{etapa}' (use {', '.join(ETAPAS_LOTE)})")
    arq = v.pasta / "marcas.json"
    raw = json.loads(arq.read_text(encoding="utf-8"))
    marcas = raw.get("marcas", [])
    for m in marcas:
        if m.get("id") == lote_id and m.get("classe") == "lote":
            antes = m.get("etapa", "rabisco")
            m["etapa"] = etapa
            gravar_marcas(arq, marcas)
            return f"{lote_id}: etapa {antes} -> {etapa}"
    raise KeyError(f"não há lote '{lote_id}'")


__all__ = ["OUT", "achar", "lugar_do_lote", "construcoes_do_lote", "mudar_etapa", "partes_do_lote"]
