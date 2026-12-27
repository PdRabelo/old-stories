"""Os distritos da vitrine (mesa/distritos.py): tudo junto na leitura, cada coisa no seu arquivo na escrita, e ninguém
mexe no que é do vizinho."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from mesa import distritos
from mesa.__main__ import VITRINES
from mesa.dados import carregar
from mesa.terreno.montar import CAMPINA, _biomas_dos_distritos

VAU = """id: vau
nome: Várzea do Vau
lei: as plantas da água cresceram do tamanho de casas
contorno: [[0, 0], [1024, 0], [1024, 1024], [0, 1024]]
bioma: oldstories:campina_costa
chao: brejo_do_vau
borda: 60
"""
CINZA = "id: cinza\nnome: Terra de cinza\ncontorno: [[1024, 0], [2048, 0], [2048, 1024], [1024, 1024]]\n"


@pytest.fixture
def copia(tmp_path) -> Path:
    dst = tmp_path / "ensaio"
    shutil.copytree(VITRINES / "ensaio", dst, ignore=shutil.ignore_patterns("__pycache__"))
    for d, texto in (("vau", VAU), ("cinza", CINZA)):
        for sub in ("terreno", "agua", "vegetacao", "lugares", "construcoes", "ocupantes"):
            (dst / "distritos" / d / sub).mkdir(parents=True)
        (dst / "distritos" / d / "distrito.yaml").write_text(texto, encoding="utf-8")
    vau = dst / "distritos" / "vau"
    (vau / "terreno" / "formas.yaml").write_text("itens:\n  - {id: vau_monte, pincel: colina, pontos: [[300, 300]], raio: 40, altura: 6}\n")
    (vau / "vegetacao" / "chao.yaml").write_text("tipos:\n  brejo_do_vau: {topo: {minecraft:mud: 1}}\n"
                                                 "areas:\n  - {id: vau_lama, tipo: lama, centro: [300, 300], raio: 40}\n")
    (vau / "agua" / "lagos.yaml").write_text("itens: []\n")
    return dst


def _troca(p: Path, a: str, b: str):
    t = p.read_text(encoding="utf-8")
    assert a in t
    p.write_text(t.replace(a, b), encoding="utf-8")


def test_sem_distritos_nada_muda():
    v = carregar(VITRINES / "ensaio")
    assert v.distritos == {} and all("_distrito" not in it for it in v.terreno)


def test_le_tudo_junto(copia):
    antes = carregar(VITRINES / "ensaio")
    v = carregar(copia)
    assert v.erros == []
    assert list(v.distritos) == ["cinza", "vau"]
    assert [it["id"] for it in v.terreno] == [it["id"] for it in antes.terreno] + ["vau_monte"]    # por cima da região
    assert v.terreno[-1]["_arquivo"] == "distritos/vau/terreno/formas.yaml"
    assert distritos.caminho_terreno(copia, v.terreno[-1]["_arquivo"]).exists()
    areas = v.vegetacao["chao"]["areas"]
    assert areas[0]["id"] == "distrito_vau" and areas[0]["borda"] == 60 and areas[-1]["id"] == "vau_lama"
    assert len(areas) == len(antes.vegetacao["chao"]["areas"]) + 2


def test_marca_vai_para_o_distrito_dela(copia):
    ms = distritos.ler_marcas(copia)
    v0 = distritos.versao_marcas(copia)
    v1 = distritos.gravar_marcas(copia, ms)
    assert v1 != v0
    do = {d: {m["id"] for m in json.loads((p / "marcas.json").read_text(encoding="utf-8"))["marcas"]}
          for d, p in distritos.pastas(copia) if (p / "marcas.json").exists()}
    assert do["vau"] and sum(map(len, do.values())) == len(ms)
    assert sorted(m["id"] for m in distritos.ler_marcas(copia)) == sorted(m["id"] for m in ms)
    assert carregar(copia).erros == []
    # gravar de novo não toca em nada; uma marca nova no vau só mexe no arquivo do vau
    arqs = {d: p / "marcas.json" for d, p in distritos.pastas(copia) if (p / "marcas.json").exists()}
    antes = {d: a.stat().st_mtime_ns for d, a in arqs.items()}
    assert distritos.gravar_marcas(copia, distritos.ler_marcas(copia)) == v1
    nova = {"id": "u9999", "tipo": "alfinete", "autor": "usuario", "estado": "aceita", "pontos": [[500, 500]], "texto": "x"}
    distritos.gravar_marcas(copia, [*distritos.ler_marcas(copia), nova])
    assert [d for d, a in arqs.items() if a.stat().st_mtime_ns != antes[d]] == ["vau"]


def test_construcao_mora_no_distrito(copia):
    for ext in (".py", ".yaml"):
        shutil.move(copia / "construcoes" / f"taverna{ext}", copia / "distritos" / "vau" / "construcoes" / f"taverna{ext}")
    v = carregar(copia)
    assert v.construcoes["taverna"].distrito == "vau"
    assert distritos.obra(copia, "taverna") == copia / "distritos" / "vau" / "construcoes" / "taverna.py"
    from mesa.obra.lugar import _vitrine_do_yaml
    assert _vitrine_do_yaml(distritos.obra(copia, "taverna")) == "ensaio"
    shutil.copy(copia / "distritos" / "vau" / "construcoes" / "taverna.yaml", copia / "construcoes" / "taverna.yaml")
    assert any("existe em duas pastas" in e for e in carregar(copia).erros)


@pytest.mark.parametrize("arq, a, b, diz", [
    ("vau/terreno/formas.yaml", "[[300, 300]]", "[[1500, 300]]", "sai do distrito"),
    ("vau/terreno/formas.yaml", "pincel: colina, pontos: [[300, 300]], raio: 40, altura: 6", "pincel: erosao", "região inteira"),
    ("vau/vegetacao/chao.yaml", "tipos:\n", "padrao: lama\ntipos:\n", "região inteira"),
    ("vau/vegetacao/chao.yaml", "brejo_do_vau:", "campo:", "já definido"),
    ("vau/distrito.yaml", "campina_costa", "nao_existe", "design/biomes"),
    ("vau/distrito.yaml", "id: vau", "id: varzea", "nome da pasta"),
    ("cinza/distrito.yaml", "[[1024, 0]", "[[700, 0]", "em cima do distrito"),
])
def test_o_que_o_distrito_nao_pode(copia, arq, a, b, diz):
    _troca(copia / "distritos" / arq, a, b)
    erros = carregar(copia).erros
    assert any(diz in e for e in erros), erros


def test_bioma_do_distrito_so_troca_a_campina(copia):
    v = carregar(copia)
    b = np.zeros((128, 128), dtype=np.int64)
    b[:, :4] = 3
    _biomas_dos_distritos(b, v.distritos, ["oldstories:campina", "s", "oldstories:campina_costa", "mar"])
    assert (b[:, :4] == 3).all() and (b[8:40, 8:40] == 2).all() and (b[80:] [:, 8:] == CAMPINA).all()
