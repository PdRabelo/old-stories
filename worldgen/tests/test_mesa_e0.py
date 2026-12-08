"""E0 do projeto Mesa: o formato de dados da vitrine."""

import shutil
from pathlib import Path

import pytest

from mesa.__main__ import VITRINES, main
from mesa.dados import carregar


def test_campina_valida():
    v = carregar(VITRINES / "ensaio")
    assert v.erros == []
    assert v.mundo(0, 0) == (-1024, -1024)
    ferraria = v.construcoes["ferraria"]
    assert ("ocupante:ferreiro", "mora_em") in ferraria.filhos
    assert ("construcao:ferraria", "lugar") in v.lugares["bancada"].filhos


def test_cli(capsys):
    assert main(["validar"]) == 0                          # a Campina nova (padrão)
    assert main(["--vitrine", "ensaio", "validar"]) == 0
    assert main(["--vitrine", "ensaio", "resumo"]) == 0
    assert "ferraria" in capsys.readouterr().out


@pytest.fixture
def copia(tmp_path) -> Path:
    dst = tmp_path / "ensaio"
    shutil.copytree(VITRINES / "ensaio", dst)
    return dst


def _troca(p: Path, a: str, b: str):
    p.write_text(p.read_text(encoding="utf-8").replace(a, b), encoding="utf-8")


def test_referencia_quebrada(copia):
    _troca(copia / "ocupantes" / "ferreiro.yaml", "construcao:ferraria", "construcao:forja")
    assert any("construcao:forja" in e for e in carregar(copia).erros)


def test_casa_sem_funcao(copia):
    _troca(copia / "construcoes" / "taverna.yaml", "funcao: taverna", "funcao: \"\"")
    assert any("nenhuma casa sem função" in e for e in carregar(copia).erros)


def test_casa_vazia_avisa(copia):
    (copia / "ocupantes" / "taverneiro.yaml").unlink()
    v = carregar(copia)
    assert v.erros == []
    assert any("construcao:taverna" in a for a in v.avisos)


def test_id_diferente_do_arquivo(copia):
    _troca(copia / "construcoes" / "taverna.yaml", "id: taverna", "id: estalagem")
    assert any("diferente do nome do arquivo" in e for e in carregar(copia).erros)


def test_posicao_fora_da_vitrine(copia):
    _troca(copia / "lugares" / "bancada.yaml", "tipo: bancada", "tipo: sitio")
    assert any("fora da vitrine" in e for e in carregar(copia).erros)


def test_marca(copia):
    (copia / "marcas.json").write_text(
        '{"formato": 1, "marcas": [{"id": "m1", "tipo": "linha", "autor": "usuario", "estado": "proposta",'
        ' "pontos": [[10, 10]]}]}', encoding="utf-8")
    assert any("pelo menos 2" in e for e in carregar(copia).erros)
