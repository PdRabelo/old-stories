"""O /relevo (MESA_RELEVO.md, R1): do pedido em palavras aos pincéis aceitos, passando pela prévia.

    python -m mesa relevo lista                     os pedidos de relevo (marcas classe relevo) e as propostas
    python -m mesa relevo ficha <id> [alvo]         o lugar: out/relevo/<id>/ficha.md, ficha.json, mapa.png, atual/
    python -m mesa relevo croquis <id>              uma prévia por variação do proposta.yaml: croquis.png
    python -m mesa relevo propor <id> [--variacao a]  a variação escolhida vira terreno/relevo_<id>.yaml (proposta)
    python -m mesa relevo aceitar <id>              as propostas passam a valer (o construir as vê)
    python -m mesa relevo descartar <id>            tira as propostas (pincéis e ganchos) do relevo
    python -m mesa relevo patamar <lote>            rascunho de patamar de um lote sem patamar bom (R3, integracao.py)

O `alvo` é uma marca da mesa (de preferência uma área `classe: relevo`, com o pedido no texto), um item de terreno
ou uma caixa `x0 z0 largura profundidade`; sem ele, o próprio `<id>` é o alvo. O rascunho da IA fica em
out/relevo/<id>/proposta.yaml (formato em `mesa/relevo/proposta.py`); só os pincéis propostos entram na vitrine,
com `estado: proposta`: a prévia (e a tecla E da mesa) os mostra, o `construir` não, até o `aceitar`.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..terreno.previa import OUT  # out/relevo

__all__ = ["OUT", "alvo_de", "arquivo_da_vitrine", "pasta"]


def pasta(rid: str) -> Path:
    p = OUT / rid
    p.mkdir(parents=True, exist_ok=True)
    return p


def arquivo_da_vitrine(v, rid: str) -> Path:
    return v.pasta / "terreno" / f"relevo_{rid}.yaml"


def _marca(v, mid: str):
    return next((m for m in v.marcas if m.get("id") == mid), None)


def alvo_de(v, rid: str, alvo: list[str] | None, margem: int = 48) -> dict:
    """{caixa: [x0, z0, w, d], contorno, pedido, marca, item} do alvo. Sem alvo, o da última ficha, ou o próprio id."""
    from ..terreno.previa import caixa_de
    if not alvo:
        f = OUT / rid / "ficha.json"
        if f.exists():
            a = json.loads(f.read_text(encoding="utf-8"))["alvo"]
            return a
        alvo = [rid]
    if len(alvo) == 4:
        x0, z0, w, d = (int(float(x)) for x in alvo)
        return {"caixa": [x0, z0, w, d], "contorno": None, "pedido": None, "marca": None, "item": None}
    if len(alvo) != 1:
        raise ValueError("alvo: uma marca, um item de terreno ou x0 z0 largura profundidade")
    x0, z0, w, d = caixa_de(v, alvo[0], margem)
    m = _marca(v, alvo[0])
    out = {"caixa": [x0, z0, w, d], "contorno": None, "pedido": None, "marca": None, "item": None}
    if m is not None:
        out.update(marca=m["id"], pedido=m.get("texto") or None,
                   contorno=m["pontos"] if m.get("tipo") == "area" else None)
    else:
        out["item"] = alvo[0]
    return out
