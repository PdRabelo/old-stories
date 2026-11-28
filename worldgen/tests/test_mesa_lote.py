"""E4b do projeto Mesa: lotes (docs/MESA_LOTE.md). Formato, partes, o chão real da obra (Sitio), a implantação e
o plano do construir (só lote aprovado)."""

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from mesa.__main__ import VITRINES
from mesa.dados import carregar, erros_marcas, lote_de, partes_do_lote
from mesa.obra.kit import Obra
from mesa.obra.lugar import Sitio

LOTE = {"id": "u0100", "tipo": "area", "classe": "lote", "autor": "usuario", "estado": "aceita", "etapa": "rabisco",
        "pontos": [[100, 100], [140, 100], [140, 130], [100, 130]], "texto": "casa e celeiro"}
DENTRO = {"id": "u0101", "tipo": "alfinete", "autor": "usuario", "estado": "aceita", "pontos": [[120, 115]],
          "texto": "celeiro aqui"}
FORA = {"id": "u0102", "tipo": "alfinete", "autor": "usuario", "estado": "aceita", "pontos": [[300, 300]]}
FEITA = {"id": "u0103", "tipo": "linha", "classe": "estrada", "autor": "usuario", "estado": "feita",
         "pontos": [[110, 110], [130, 120]]}
SOBRE = {"id": "ia0100", "tipo": "alfinete", "autor": "ia", "estado": "proposta", "sobre": "u0100",
         "pontos": [[500, 500]], "texto": "poço"}


@pytest.fixture
def vitrine(tmp_path) -> Path:
    dst = tmp_path / "campina"
    shutil.copytree(VITRINES / "campina", dst, ignore=shutil.ignore_patterns("__pycache__"))
    marcas = [LOTE, DENTRO, FORA, FEITA, SOBRE]
    (dst / "marcas.json").write_text(json.dumps({"formato": 1, "marcas": marcas}), encoding="utf-8")
    return dst


def test_formato_do_lote():
    v = carregar(VITRINES / "campina")
    assert erros_marcas(v, [LOTE]) == []
    assert erros_marcas(v, [{**LOTE, "etapa": "pronto"}])
    assert erros_marcas(v, [{**LOTE, "tipo": "linha"}])
    pos = {"id": "ia0001", "tipo": "posicao", "alvo": "construcao:ferraria", "autor": "ia", "estado": "proposta",
           "pontos": [[10, 10]]}
    assert erros_marcas(v, [{**pos, "caixa": [0, 0, 8, 6]}]) == []
    assert erros_marcas(v, [{**pos, "caixa": [8, 0, 0, 6]}])


def test_partes():
    marcas = [LOTE, DENTRO, FORA, FEITA, SOBRE]
    ids = {p["id"] for p in partes_do_lote(LOTE, marcas)}
    assert ids == {"u0101", "ia0100"}           # dentro + sobre; a feita e a de fora não
    assert lote_de(DENTRO, marcas) is LOTE
    assert lote_de(FORA, marcas) is None


def _chao(n=64, y=70):
    Y = np.full((n, n), y, dtype=np.int64)
    Y[:, 32:] = y + 3                                # um degrau de 3 no meio
    agua = np.full((n, n), -10_000, dtype=np.int64)
    agua[:5, :5] = y + 1                             # uma poça no canto (água acima do chão)
    Y[:5, :5] = y - 1
    return SimpleNamespace(y=Y, agua=agua)


def test_sitio_le_o_chao_real():
    c = _chao()
    s = Sitio(c, (28, 20), 0)
    assert s.y0 == 71                                # 1 acima do chão na origem
    s.assentar(0, 7, 0, 3, como="max")              # a caixa pega o degrau: o piso vai acima do alto
    assert s.y0 == 74
    o = Obra("teste")
    s.vestir(o, -4, 10, -4, 6)
    assert o.g(0, 0) == 70 - 74 and o.g(6, 0) == 73 - 74
    assert o.lugar is s and o.chao_teste == o.chao
    assert Sitio(c, (2, 2), 0, y0=70).molhado(0, 0)
    assert Sitio(c, (28, 20), 90, y0=71).vit(1, 0) == (28, 21)   # rotação: x da obra vira z da vitrine


def test_sitio_rotacao_chao():
    c = _chao()
    s = Sitio(c, (28, 20), 90, y0=71)
    # (0, 10) da obra -> girar(0, 10, 90) = (-10, 0) -> vitrine (18, 20): chão 70 -> local -1
    assert s.vit(0, 10) == (18, 20)
    assert s.chao(0, 10) == -1


def test_implantacao_e_posicoes(vitrine, tmp_path):
    from mesa.lote.implantacao import implantar, posicoes
    spec = tmp_path / "imp.yaml"
    spec.write_text("construcoes:\n  - {id: ferraria, x: 120, z: 112, rot: 90, caixa: [0, 0, 8, 6], por_que: p}\n"
                    "caminhos:\n  - {classe: trilha, pontos: [[110, 110], [100, 100]]}\n"
                    "alfinetes:\n  - {x: 130, z: 120, texto: poço}\n", encoding="utf-8")
    print(implantar(vitrine, "u0100", spec))
    v = carregar(vitrine)
    novas = [m for m in v.marcas if m.get("sobre") == "u0100"]
    assert len(novas) == 3 and all(m["estado"] == "proposta" and m["autor"] == "ia" for m in novas)
    assert not any(m["id"] == "ia0100" for m in v.marcas)          # a proposta antiga do lote saiu
    assert next(m for m in v.marcas if m["id"] == "u0100")["etapa"] == "implantacao"
    # aceita a posição e copia para o yaml
    marcas = json.loads((vitrine / "marcas.json").read_text(encoding="utf-8"))["marcas"]
    for m in marcas:
        if m.get("tipo") == "posicao" and m.get("sobre") == "u0100":
            m["estado"] = "aceita"
    (vitrine / "marcas.json").write_text(json.dumps({"formato": 1, "marcas": marcas}), encoding="utf-8")
    print(posicoes(vitrine, "u0100"))
    d = carregar(vitrine).construcoes["ferraria"].dados
    assert d["posicao"]["x"] == 120 and d["posicao"]["z"] == 112 and d["rotacao"] == 90


def test_plano_so_lote_aprovado(vitrine):
    from mesa.terreno.marcas import plano
    marcas = [LOTE, {**DENTRO}, {"id": "ia0200", "tipo": "linha", "classe": "cerca", "autor": "ia",
                                 "estado": "aceita", "sobre": "u0100", "pontos": [[100, 100], [120, 100]]}]
    (vitrine / "marcas.json").write_text(json.dumps({"formato": 1, "marcas": marcas}), encoding="utf-8")
    pl = plano(carregar(vitrine), obras=False)
    assert pl.cercas == [] and pl.obras_lote == []          # rabisco: nada do lote vai
    marcas[0] = {**LOTE, "etapa": "aprovado"}
    (vitrine / "marcas.json").write_text(json.dumps({"formato": 1, "marcas": marcas}), encoding="utf-8")
    pl = plano(carregar(vitrine), obras=False)
    assert [c["id"] for c in pl.cercas] == ["ia0200"]       # a proposta aceita vai; o alfinete do usuário não
    assert "u0101" not in pl.usadas
    assert any("nenhum lugar aponta" in n for n in pl.notas)
