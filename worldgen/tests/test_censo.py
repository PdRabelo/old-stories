"""O censo (mesa/censo.py): nenhuma casa sem dono, propósito, fornecedor e freguês; e o que nasce dele valida."""

from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest
import yaml

from mesa import censo
from mesa.__main__ import VITRINES, main
from mesa.dados import carregar

VAU = yaml.safe_load("""
lugar: lugar:vau
estado: aprovado
assinatura: balseiro
casas:
  - id: casa_do_pescador
    proposito: pesca
    quando: agora
    jogador: [contrato, aprender]
    de_fora: barco virado no telhado, servindo de varanda
    aconteceu: o filho mais velho foi embora e o quarto dele virou depósito de rede
    segredo: solta o peixe grande de volta e não conta a ninguém
    moradores: [{id: pescador_velho, oficio: pescador}]
    recebe: [{de: natureza, o_que: peixe}]
    entorno: [barco, rede]
  - id: casa_do_peixeiro
    proposito: peixaria
    quando: agora
    jogador: [comprar, rumor]
    de_fora: balcão aberto para a rua, com gelo e um peixe de madeira pendurado
    aconteceu: a enchente levou a frente; a nova é de outra madeira
    segredo: deve dinheiro ao balseiro
    moradores: [{id: peixeiro, oficio: peixeiro}, {id: filha_do_peixeiro}]
    recebe: [{de: casa_do_pescador, o_que: peixe}]
    vende: [jogador]
    entorno: [tina, gato]
    incomodo: cheiro
  - id: casa_da_balsa
    proposito: travessia
    quando: depois
    enquanto: conta os rumores da outra margem e entrega a quest da corda
    jogador: [viajar, quest]
    de_fora: a roda da balsa, maior que a porta
    aconteceu: a corda arrebentou uma vez e a marca ficou na parede
    segredo: cobra dobrado de quem usa armadura
    moradores: [{id: balseiro, oficio: balseiro}]
    recebe: [{de: casa_do_peixeiro, o_que: peixe seco}]
    vende: [jogador]
    entorno: [corda, lenha]
""")


@pytest.fixture
def copia(tmp_path) -> Path:
    dst = tmp_path / "ensaio"
    shutil.copytree(VITRINES / "ensaio", dst, ignore=shutil.ignore_patterns("__pycache__"))
    (dst / "lugares" / "vau.yaml").write_text("id: vau\ntipo: vila\nestado: ficha\nposicao: {x: 700, z: 1700}\nligacoes: []\n")
    return dst


def _grava(copia: Path, dados: dict, lugar="vau") -> Path:
    arq = copia / "lugares" / lugar / "censo.yaml"
    arq.parent.mkdir(exist_ok=True)
    arq.write_text(yaml.safe_dump(dados, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return arq


def test_censo_bom_cria_as_fichas(copia, capsys):
    _grava(copia, VAU)
    v = carregar(copia)
    assert v.erros == []
    (c,) = censo.checar(v)
    assert c.erros == [] and c.avisos == []
    assert c.fornece()["casa_do_pescador"] == [("casa_do_peixeiro", "peixe")]
    assert main(["--vitrine", str(copia), "censo", "vau", "--criar"]) == 0
    assert "peixe (casa_do_pescador)" in capsys.readouterr().out
    v = carregar(copia)
    assert v.erros == []
    assert v.construcoes["casa_da_balsa"].dados["funcao"] == "travessia"
    assert v.ocupantes["pescador_velho"].dados["ligacoes"][0]["para"] == "ocupante:peixeiro"
    assert v.ocupantes["filha_do_peixeiro"].dados["trabalha_em"] is None
    # de novo, não toca em nada
    arq = copia / "ocupantes" / "peixeiro.yaml"
    arq.write_text(arq.read_text(encoding="utf-8") + "# meu\n", encoding="utf-8")
    assert censo.criar(v, censo.checar(v)[0]) == [] and arq.read_text(encoding="utf-8").endswith("# meu\n")


@pytest.mark.parametrize("casa, muda, diz", [
    (1, {"recebe": []}, "sem fornecedor"),
    (2, {"vende": []}, "sem freguês"),
    (1, {"recebe": [{"de": "casa_do_boi", "o_que": "couro"}]}, "não é casa daqui"),
    (1, {"jogador": []}, "não faz nada ali"),
    (2, {"enquanto": None}, "o que já funciona hoje"),
    (1, {"proposito": "pesca"}, "mesmo propósito"),
    (1, {"moradores": [{"id": "viuva"}]}, "ninguém com ofício"),
    (1, {"moradores": [{"id": "balseiro", "oficio": "peixeiro"}]}, "mora em"),
    (1, {"de_fora": "barco virado no telhado, servindo de varandinha"}, "quase igual"),
    (2, {"moradores": [{"id": "barqueiro", "oficio": "barqueiro"}]}, "não é o ofício de ninguém"),
])
def test_o_que_o_censo_recusa(copia, casa, muda, diz):
    d = copy.deepcopy(VAU)
    d["casas"][casa].update(muda)
    _grava(copia, d)
    erros = carregar(copia).erros
    assert any(diz in e for e in erros), erros


def test_oficio_assinatura_e_so_de_um(copia):
    _grava(copia, VAU)
    (copia / "lugares" / "porto.yaml").write_text("id: porto\ntipo: vila\nestado: ficha\nposicao: {x: 300, z: 700}\nligacoes: []\n")
    d = copy.deepcopy(VAU)
    d.update(lugar="lugar:porto", assinatura="pescador")
    for h in d["casas"]:
        h["id"] = "porto_" + h["id"]
        for m in h["moradores"]:
            m["id"] = "porto_" + m["id"]
        for r in h["recebe"]:
            r["de"] = r["de"] if r["de"] == "natureza" else "porto_" + r["de"]
    _grava(copia, d, "porto")
    erros = carregar(copia).erros
    assert any("ofício-assinatura de vau" in e for e in erros) and any("ofício-assinatura de porto" in e for e in erros)


def test_casa_fora_do_censo_e_censo_em_rascunho(copia):
    _grava(copia, dict(VAU, estado="rascunho"))
    t = copia / "construcoes" / "taverna.yaml"
    d = yaml.safe_load(t.read_text(encoding="utf-8"))
    t.write_text(yaml.safe_dump({**d, "lugar": "lugar:vau", "posicao": {"x": 700, "z": 1700}}, allow_unicode=True), encoding="utf-8")
    erros = carregar(copia).erros
    assert any("não está no censo" in e for e in erros) and any("ainda em rascunho" in e for e in erros)
    with pytest.raises(ValueError, match="quem aprova é o usuário"):
        v = carregar(copia)
        censo.criar(v, censo.ler(v)[0])
