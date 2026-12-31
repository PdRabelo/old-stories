"""E4 do projeto Mesa: o servidor da página e a checagem das marcas."""

import json
import shutil
import threading
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pytest

from mesa.__main__ import VITRINES
from mesa.dados import carregar, erros_marcas
from mesa.pagina import Mesa, gravar_marcas, ler_marcas, servidor


@pytest.fixture
def vitrine(tmp_path) -> Path:
    dst = tmp_path / "ensaio"
    shutil.copytree(VITRINES / "ensaio", dst)
    (dst / "marcas.json").write_text('{"formato": 1, "marcas": []}\n', encoding="utf-8")
    return dst


@pytest.fixture
def url(vitrine, tmp_path):
    regiao = tmp_path / "regiao"
    regiao.mkdir()
    (regiao / "info.json").write_text('{"tamanho": [2048, 2048]}', encoding="utf-8")
    srv = servidor(Mesa(vitrine, regiao), 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _req(url, metodo="GET", corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    r = urllib.request.Request(url, data=dados, method=metodo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


ALF = {"id": "u0001", "tipo": "alfinete", "autor": "usuario", "estado": "aceita", "pontos": [[812, 640]],
       "texto": "ferraria aqui"}


def test_erros_marcas():
    v = carregar(VITRINES / "ensaio")
    assert erros_marcas(v, [ALF]) == []
    ruins = [
        {**ALF, "pontos": [[3000, 10]]},                                    # fora da vitrine
        {**ALF, "id": "u0002", "tipo": "area", "pontos": [[1, 1], [2, 2]]},  # poucos pontos
        {**ALF, "id": "u0003", "tipo": "linha", "classe": "ponte", "pontos": [[1, 1], [2, 2]]},
        {**ALF, "id": "u0004", "tipo": "posicao", "alvo": "construcao:nao_existe"},
        {**ALF, "id": "u0005", "tipo": "posicao", "alvo": "construcao:ferraria", "rotacao": 45},
        {**ALF, "id": "u0001"},                                               # id repetido
    ]
    erros = erros_marcas(v, [ALF] + ruins)
    assert len(erros) >= 6
    assert v.erros == []                      # a checagem não suja a vitrine


def test_api(url, vitrine):
    st, corpo = _req(url + "/api/arte")
    assert st == 200 and json.loads(corpo) == []
    st, corpo = _req(url + "/api/estado")
    est = json.loads(corpo)
    assert st == 200 and est["vitrine"]["id"] == "ensaio" and est["regiao"]
    assert est["classes"]["linha"][0] == "estrada"
    fer = next(c for c in est["construcoes"] if c["id"] == "ferraria")
    assert fer["tem_planta"] and any(o["id"] == "ferreiro" for o in fer["ocupantes"])

    st, corpo = _req(url + "/api/marcas")
    v0 = json.loads(corpo)["versao"]
    # grava
    st, corpo = _req(url + "/api/marcas", "PUT", {"base": v0, "marcas": [ALF]})
    assert st == 200
    v1 = json.loads(corpo)["versao"]
    assert ler_marcas(vitrine)["marcas"] == [ALF]
    # base velha: 409 com a versão atual (a página junta e grava de novo)
    st, corpo = _req(url + "/api/marcas", "PUT", {"base": v0, "marcas": []})
    assert st == 409 and json.loads(corpo)["versao"] == v1
    # inválida: 400 e o arquivo não muda
    st, corpo = _req(url + "/api/marcas", "PUT", {"base": v1, "marcas": [{**ALF, "tipo": "x"}]})
    assert st == 400 and json.loads(corpo)["erros"]
    assert ler_marcas(vitrine)["versao"] == v1
    # o arquivo segue válido (a checagem cruzada com os lugares acusa o lote u0012 que o teste tirou: é esperado)
    assert erros_marcas(carregar(vitrine), ler_marcas(vitrine)["marcas"]) == []
    # a camada História (Q3)
    st, corpo = _req(url + "/api/historia")
    hist = json.loads(corpo)
    assert st == 200 and any(n["id"] == "taverneiro" for n in hist["npcs"]) and hist["versao"]


def test_planta_e_arquivos(url):
    st, corpo = _req(url + "/api/planta/ferraria")
    p = json.loads(corpo)
    assert st == 200 and len(p["celulas"]) > 50 and p["altura"] > 5
    x0, z0, x1, z1 = p["caixa"]
    assert all(x0 <= x <= x1 and z0 <= z <= z1 for x, z, _ in p["celulas"])
    assert _req(url + "/api/planta/nao_existe")[0] == 404
    assert _req(url + "/")[0] == 200 and _req(url + "/mesa.js")[0] == 200
    assert _req(url + "/regiao/info.json")[0] == 200
    assert _req(url + "/regiao/../../marcas.json")[0] == 404


def test_gravar_marcas_legivel(tmp_path):
    p = tmp_path / "marcas.json"
    gravar_marcas(tmp_path, [ALF, {**ALF, "id": "u0002"}])
    linhas = p.read_text(encoding="utf-8").splitlines()
    assert len(linhas) == 4 and json.loads(p.read_text(encoding="utf-8"))["formato"] == 1


def test_superficie_bin(tmp_path):
    from types import SimpleNamespace
    from mesa.terreno.regiao import ALTURA_BASE, superficie_bin
    y = np.array([[60, 70], [-10, 80]])
    agua = np.array([[62, 0], [0, 0]])
    c = SimpleNamespace(y=y, agua=agua, molhado=np.array([[True, False], [False, False]]))
    a = np.fromfile(superficie_bin(c, tmp_path / "a.bin"), "<u2").reshape(2, 2).astype(int) - ALTURA_BASE
    assert a.tolist() == [[62, 70], [-10, 80]]
