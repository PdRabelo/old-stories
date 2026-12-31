"""O /relevo (MESA_RELEVO.md, R1): propostas de pincel fora do construir, croquis das variações, propor, aceitar
(com `substitui`), descartar e a ficha. Roda numa cópia da Campina (a vitrine de verdade não muda)."""

import shutil
import uuid
from pathlib import Path

import pytest
import yaml

from mesa.dados import carregar
from mesa.relevo import OUT
from mesa.relevo import proposta as rp
from mesa.relevo.proposta import _tirar_bloco
from mesa.terreno.montar import _itens
from mesa.terreno.previa import com_propostas

CAMPINA = Path(__file__).resolve().parents[1] / "vitrines" / "ensaio"
OMBRO = {"id": "ombro_teste", "pincel": "planalto", "topo": 110, "borda": "penhasco",
         "pontos": [[330, 470], [560, 450], [600, 600], [420, 660], [320, 600]]}


@pytest.fixture
def vit(tmp_path):
    p = tmp_path / "ensaio"
    shutil.copytree(CAMPINA, p, ignore=shutil.ignore_patterns("relevo_*.yaml"))
    return p


@pytest.fixture
def rid():
    r = f"teste_{uuid.uuid4().hex[:8]}"
    yield r
    shutil.rmtree(OUT / r, ignore_errors=True)


def _arquivo(vit, itens):
    (vit / "terreno" / "relevo_x.yaml").write_text(yaml.safe_dump({"itens": itens}), encoding="utf-8")


def test_proposta_so_a_previa_ve(vit):
    _arquivo(vit, [dict(OMBRO, estado="proposta", substitui=["colina_oeste"])])
    v = carregar(vit)
    assert not v.erros, v.erros
    assert [it["id"] for it in v.terreno_propostas] == ["ombro_teste"]
    construir = {it["id"] for it in _itens(v)[0]}
    assert "ombro_teste" not in construir and "colina_oeste" in construir
    previa = [it["id"] for it in com_propostas(v)]
    assert previa[-1] == "ombro_teste" and "colina_oeste" not in previa


def test_substitui_o_que_nao_existe_e_erro(vit):
    _arquivo(vit, [dict(OMBRO, estado="proposta", substitui=["nao_existe"])])
    assert any("nao_existe" in e for e in carregar(vit).erros)


def test_tirar_bloco_leva_os_comentarios_e_deixa_o_resto():
    texto = ("itens:\n  - id: a\n    pincel: base\n\n  # o b\n  # duas linhas\n  - id: b\n    pincel: colina\n"
             "    pontos: [[1, 2]]\n\n  # o c\n  - id: c\n    pincel: colina\n")
    novo, tirado = _tirar_bloco(texto, "b")
    assert tirado.startswith("  # o b") and "pontos" in tirado and "id: c" not in tirado
    d = yaml.safe_load(novo)
    assert [it["id"] for it in d["itens"]] == ["a", "c"]
    assert "# o c" in novo
    assert _tirar_bloco(texto, "z") == (texto, None)


def _rascunho(rid, caixa=(380, 440, 160, 160)):
    (OUT / rid).mkdir(parents=True, exist_ok=True)
    spec = {"pedido": "teste", "caixa": list(caixa), "escolhida": "a",
            "variacoes": {"a": {"titulo": "ombro", "frase": "f", "itens": [dict(OMBRO, substitui=["colina_oeste"])]},
                          "b": {"titulo": "baixada", "substitui": ["colina_oeste"],
                                "itens": [{"id": "baixada_teste", "pincel": "deslocar", "quanto": -6, "largura": 20,
                                           "pontos": [[300, 420], [600, 420], [620, 660], [300, 660]]}]}},
            "ganchos": [{"tipo": "linha", "classe": "trilha", "pontos": [[420, 700], [450, 640]], "por_que": "subida"},
                        {"tipo": "alfinete", "x": 440, "z": 530, "texto": "mirante"}]}
    (OUT / rid / "proposta.yaml").write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")


def test_croquis_uma_previa_por_variacao(vit, rid):
    _rascunho(rid)
    r = rp.croquis(carregar(vit), rid)
    assert r["folha"].exists()
    assert set(r["variacoes"]) == {"a", "b"}
    assert r["variacoes"]["a"]["delta"]["sobe_ate"] > 10      # o ombro sobe
    assert r["variacoes"]["b"]["delta"]["sobe_ate"] <= 0.5    # a baixada só desce


def test_variacao_com_id_repetido_nao_passa(vit, rid):
    _rascunho(rid)
    spec = rp.ler(rid)
    spec["variacoes"]["a"]["itens"][0]["id"] = "colina_oeste"
    (OUT / rid / "proposta.yaml").write_text(yaml.safe_dump(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="já vale"):
        rp.croquis(carregar(vit), rid)


def test_propor_aceitar(vit, rid):
    _rascunho(rid)
    linhas = rp.propor(carregar(vit), rid)
    assert "2 gancho" in linhas[1]
    v = carregar(vit)
    assert [it["id"] for it in v.terreno_propostas] == ["ombro_teste"]
    ganchos = [m for m in v.marcas if m.get("relevo") == rid]
    assert len(ganchos) == 2 and all(m["estado"] == "proposta" and m["autor"] == "ia" for m in ganchos)
    # propor de novo troca os ganchos, não duplica
    rp.propor(v, rid)
    assert len([m for m in carregar(vit).marcas if m.get("relevo") == rid]) == 2
    rp.aceitar(carregar(vit), rid)
    v = carregar(vit)
    assert not v.erros, v.erros
    ids = {it["id"] for it in _itens(v)[0]}
    assert "ombro_teste" in ids and "colina_oeste" not in ids and not v.terreno_propostas
    assert "- id: colina_oeste" not in (vit / "terreno" / "formas.yaml").read_text(encoding="utf-8")
    assert "#   - id: colina_oeste" in (vit / "terreno" / f"relevo_{rid}.yaml").read_text(encoding="utf-8")
    assert all(m["estado"] == "aceita" for m in v.marcas if m.get("relevo") == rid)
    with pytest.raises(ValueError, match="aceito"):
        rp.descartar(v, rid)


def test_descartar(vit, rid):
    _rascunho(rid)
    antes = (vit / "marcas.json").read_text(encoding="utf-8")
    rp.propor(carregar(vit), rid)
    rp.descartar(carregar(vit), rid)
    assert not (vit / "terreno" / f"relevo_{rid}.yaml").exists()
    assert (vit / "marcas.json").read_text(encoding="utf-8") == antes


@pytest.mark.skipif(not (Path(__file__).resolve().parents[1] / "out" / "terreno" / "lugar" / "ensaio" / "meta.json").exists(),
                    reason="sem o lugar guardado (rode mesa construir)")
def test_ficha(vit, rid):
    from mesa.relevo.ficha import fazer
    r = fazer(carregar(vit), rid, ["colina_oeste"], sem_previa=True)
    f = r["ficha"]
    assert any(p["id"] == "colina_oeste" for p in f["pinceis"])
    assert f["grade"]["linhas"] and f["patamares"]
    assert (r["pasta"] / "ficha.md").exists() and (r["pasta"] / "mapa.png").exists()


def test_parede_pinta_a_face_igual_no_jogo_e_na_previa():
    """A pele das paredes (parede.py): a face do paredão sai com a mistura do chao.yaml, e o jogo
    (chao.blocos_da_coluna) e a prévia (parede.escolher) escolhem o mesmo bloco."""
    import numpy as np
    from mesa.terreno import parede as P
    from mesa.terreno.chao import Chao, blocos_da_coluna
    sp = {"faixas": [{"blocos": {"minecraft:andesite": 1}, "altura": 3}, {"blocos": {"minecraft:calcite": 1}, "altura": 2}],
          "verde": {"minecraft:azalea_leaves": 1}, "verde_frac": 0.2}
    n = 6
    y = np.full((n, n), 80)
    y[:, :3] = 140
    z = lambda: np.zeros((n, n), np.int64)  # noqa: E731
    c = Chao(origem=(0, 0), y=y, agua=np.full((n, n), -10000), ingreme=np.zeros((n, n), bool), bioma=z(), topo=z(),
             padrao=z(), planta=z(), alto=z(), tipo=z(), dist_agua=z(), paleta=["minecraft:grass_block"])
    c.parede = z()
    c.parede[:, 2] = 1
    c.paredes = [{"nome": "t", **sp}]
    assert c.muda[:, 2].all()
    b = blocos_da_coluna(c, 3, 2)
    assert [yy for yy, _ in b] == list(range(81, 140))         # do vizinho + 1 até abaixo da borda de cima
    nomes = {s.name for _, s in b}
    assert {"minecraft:andesite", "minecraft:calcite", "minecraft:azalea_leaves"} <= nomes
    assert all(dict(s.props).get("persistent") == "true" for _, s in b if s.name.endswith("_leaves"))
    k = P.escolher(sp, 2, np.arange(81, 140), 3, P.deslocamento(sp, 2, 3))
    assert [P.nomes(sp)[q] for q in k] == [s.name for _, s in b]
