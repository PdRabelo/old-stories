"""A R3 do relevo (MESA_RELEVO.md, seção 8): o veredito de patamar do lote, o rascunho de patamar, os ganchos que
viram lote-rascunho, e a mesa (lista de relevos, aceitar e descartar, prévia de uma marca de terreno). Roda numa
cópia da Campina (a vitrine de verdade não muda)."""

import json
import shutil
import uuid
from pathlib import Path

import pytest
import yaml

from mesa.dados import carregar
from mesa.relevo import OUT
from mesa.relevo import integracao as I
from mesa.relevo import proposta as rp

RAIZ = Path(__file__).resolve().parents[1]
CAMPINA = RAIZ / "vitrines" / "campina"
LOTE = [[300, 500], [360, 500], [360, 560], [300, 560]]


@pytest.fixture
def vit(tmp_path):
    p = tmp_path / "campina"
    shutil.copytree(CAMPINA, p, ignore=shutil.ignore_patterns("relevo_*.yaml"))
    return p


@pytest.fixture
def rid():
    r = f"r3t_{uuid.uuid4().hex[:8]}"
    yield r
    shutil.rmtree(OUT / r, ignore_errors=True)


def _pat(nome, dentro, lado):
    return {"nome": nome, "y": 70, "dentro_do_lote": dentro, "caixa": [0, 0, lado - 1, lado - 1]}


def test_assentar():
    f = {"lote": "u9", "area": 1000, "patamares": [_pat("P1", 300, 20)]}
    a = I.assentar(f)
    assert a["bom"] and a["patamar"] == "P1" and a["precisa"] == 250
    f["patamares"] = [_pat("P1", 300, 6)]                 # grande mas estreito: não cabe casa
    assert not I.assentar(f)["bom"]
    f["patamares"] = []
    a = I.assentar(f)
    assert not a["bom"] and "mesa relevo patamar u9" in a["texto"]


def test_corta_divide_o_poligono():
    import numpy as np
    q = [[0, 0], [10, 0], [10, 10], [0, 10]]
    n, c = np.array([1.0, 0.0]), np.array([5.0, 5.0])
    a, b = I._corta(q, n, c, -1), I._corta(q, n, c, 1)
    assert max(p[0] for p in a) == 5 and min(p[0] for p in b) == 5
    assert len(a) == 4 and len(b) == 4


def _rascunho_com_lote(rid):
    (OUT / rid).mkdir(parents=True, exist_ok=True)
    spec = {"pedido": "teste", "caixa": [280, 480, 120, 120], "escolhida": "a",
            "variacoes": {"a": {"titulo": "patamar", "itens": [
                {"id": f"pat_{rid}", "pincel": "nivelar", "pontos": LOTE, "altura": 75, "borda": "talude",
                 "largura": 6}]}},
            "ganchos": [{"tipo": "area", "classe": "lote", "pontos": LOTE, "texto": "uma granja no patamar",
                         "por_que": "o patamar pede uma casa"}]}
    (OUT / rid / "proposta.yaml").write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")


def test_gancho_vira_lote_rascunho(vit, rid):
    _rascunho_com_lote(rid)
    rp.propor(carregar(vit), rid)
    v = carregar(vit)
    lts = I.lotes_rascunho(v, rid)
    assert len(lts) == 1 and lts[0]["etapa"] == "rabisco" and lts[0]["por_que"] == "o patamar pede uma casa"
    assert lts[0]["texto"] == "uma granja no patamar"
    r = I.relevo_no_lote(v, lts[0])
    assert r["origem"].startswith(f"gancho do relevo {rid}")
    assert any(p["id"] == f"pat_{rid}" and p["estado"] == "proposta" for p in r["pinceis"])
    linhas = rp.aceitar(v, rid)
    assert any(ln.startswith(f"lote-rascunho {lts[0]['id']}") for ln in linhas)
    assert any("mesa terreno" in ln for ln in linhas)
    assert any(ln.startswith("lote-rascunho") for ln in rp.lista(carregar(vit)))


def test_relevos_para_a_pagina(vit, rid):
    _rascunho_com_lote(rid)
    v = carregar(vit)
    r = next(x for x in I.relevos(v) if x["id"] == rid)
    assert r["estado"] == "rascunho" and r["caixa"] == [280, 480, 120, 120]
    rp.propor(v, rid)
    r = next(x for x in I.relevos(carregar(vit)) if x["id"] == rid)
    assert r["estado"] == "proposta" and r["variacao"]["titulo"] == "patamar"
    assert r["itens"][0]["pontos"] == LOTE and len(r["lotes"]) == 1


def _mesa(vit):
    from mesa.pagina import Mesa
    return Mesa(vit, RAIZ / "out" / "terreno" / "regiao")


def test_mesa_aceitar_e_descartar(vit, rid):
    _rascunho_com_lote(rid)
    rp.propor(carregar(vit), rid)
    m = _mesa(vit)
    assert any(r["id"] == rid for r in m.relevos()["relevos"])
    cod, resp = m.acao_relevo(rid, "descartar")
    assert cod == 200 and not (vit / "terreno" / f"relevo_{rid}.yaml").exists()
    assert not I.lotes_rascunho(carregar(vit), rid)
    rp.propor(carregar(vit), rid)
    cod, resp = m.acao_relevo(rid, "aceitar")
    assert cod == 200 and "estado: aceita" in (vit / "terreno" / f"relevo_{rid}.yaml").read_text(encoding="utf-8")
    cod, resp = m.acao_relevo(rid, "descartar")            # já aceito: recusa com a mensagem
    assert cod == 400 and "aceito" in resp["erros"][0]
    assert m.acao_relevo(rid, "apagar")[0] == 404


def test_mesa_previa_de_uma_marca(vit):
    arq = vit / "marcas.json"
    d = json.loads(arq.read_text(encoding="utf-8"))
    d["marcas"].append({"id": "ia9999", "tipo": "area", "classe": "elevar", "autor": "ia", "estado": "proposta",
                        "pontos": LOTE, "quanto": 8, "largura": 6})
    arq.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    m = _mesa(vit)
    m.relevo = vit / "_relevo"                             # as imagens da prévia ficam na cópia
    cod, info = m.previa({"x0": 260, "z0": 460, "largura": 140, "profundidade": 140, "marca": "ia9999"})
    assert cod == 200, info
    assert info["delta"]["sem"] == ["marca_ia9999"]
    assert 7 <= info["delta"]["sobe_ate"] <= 8.5 and info["delta"]["colunas"] > 3000


def test_rascunho_patamar(vit, rid, tmp_path, monkeypatch):
    """Da ficha do lote (um ficha.json mínimo): duas variações quando o chão cai, ids e alturas certos."""
    import mesa.lote as L
    monkeypatch.setattr(L, "OUT", tmp_path / "lotes")
    arq = vit / "marcas.json"
    d = json.loads(arq.read_text(encoding="utf-8"))
    d["marcas"].append({"id": "u9998", "tipo": "area", "classe": "lote", "autor": "usuario", "estado": "aceita",
                        "pontos": LOTE, "texto": "casa no barranco"})
    arq.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    # chão que cai para o leste: y = 90 - x/5 no recorte 280..379 x 480..579
    linhas = [" ".join(str(90 - (280 + x) // 5) for x in range(100)) for _ in range(100)]
    f = {"lote": "u9998", "area": 3600, "patamares": [], "alturas_lote": {"mediana": 25},
         "queda": {"para": "leste", "blocos_a_cada_10": 2.0},
         "recorte": {"x0": 280, "z0": 480, "x1": 379, "z1": 579}, "alturas": {"x0": 280, "z0": 480, "linhas": linhas}}
    (tmp_path / "lotes" / "u9998").mkdir(parents=True)
    (tmp_path / "lotes" / "u9998" / "ficha.json").write_text(json.dumps(f), encoding="utf-8")
    r = I.rascunho_patamar(carregar(vit), "u9998", rid)
    assert r["variacoes"] == ["a", "b"] and r["aviso"] is None
    spec = rp.ler(rid)
    assert spec["destaque"] is False and spec["alvo"] == "u9998" and spec["de"] == "leste"
    alto, baixo = spec["variacoes"]["b"]["itens"]
    assert alto["altura"] > baixo["altura"]
    assert max(p[0] for p in alto["pontos"]) <= 330 <= min(p[0] for p in baixo["pontos"])
    assert rp.checar(carregar(vit), rp._itens(spec["variacoes"]["a"], rid)) == []
    with pytest.raises(ValueError, match="já existe"):
        I.rascunho_patamar(carregar(vit), "u9998", rid)
