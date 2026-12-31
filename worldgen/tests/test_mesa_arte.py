"""Testes sintéticos sem o save e sem abrir o cliente."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest
import yaml
from PIL import Image

from mesa import arte, composicao as co, foto
from mesa.dados import carregar
from mesa.__main__ import VITRINES
from osw.build.template import State
from osw.core.anvil import Chunk


@pytest.fixture
def p():
    vista = dict(olho=[16.5, 8.5, 10.5], alvo=[16.5, 8.5, 20.5], intencao="torre livre", metas={"visivel": [90, 100]})
    return dict(marco="torre", materiais=["minecraft:stone"], flora_local=["oldstories:willow_curtain"],
                caixa=[14, 6, 20, 19, 11, 21], planos=[4, 9], alcance=14, vistas={"chegada": vista},
                fotos=["longe"])


@pytest.fixture
def vitrine(p, tmp_path, monkeypatch):
    monkeypatch.setattr(arte, "FICHAS", tmp_path / "avaliacoes")
    monkeypatch.setattr(arte, "SAIDA", tmp_path / "out/avaliacoes")
    pasta = arte.FICHAS / "ensaio/arte"
    pasta.mkdir(parents=True)
    (pasta / "torre.yaml").write_text(yaml.safe_dump(p))
    (tmp_path / "fotos.yaml").write_text("itens: [{id: longe, de: [16, 10], para: [16, 20]}]")
    return SimpleNamespace(id="ensaio", config=dict(tamanho={"x": 40, "z": 40}), terreno=[], pasta=tmp_path)


def montagem():
    g = np.zeros((40, 40), int)
    terreno = SimpleNamespace(y=g-100, agua=g-100, planta=g)
    blocos = {(x, y, 20): State("minecraft:stone") for x in range(14, 19) for y in range(6, 11)}
    return terreno, SimpleNamespace(plantadas=[]), [("torre", blocos)]


def test_composicao_com_e_sem_anteparo(p, vitrine):
    s = co.Cena(p, vitrine.config["tamanho"])
    t, a, pecas = montagem()
    s.da_montagem(vitrine, t, a, pecas)
    antes = arte.medir(p, s)
    m = antes["medidas"]
    assert 0 < m["chegada.marco"] < 50
    assert m["chegada.visivel"] == m["chegada.recorte"] == 100
    assert m["chegada.fundo"] == m["chegada.marco"]
    assert not antes["avisos"]
    folha = State("oldstories:willow_curtain")
    pecas.append(("cortina", {(x, y, 13): folha for x in range(15, 18) for y in range(7, 10)}))
    s.da_montagem(vitrine, t, a, pecas)
    depois = arte.medir(p, s)
    m = depois["medidas"]
    assert m["chegada.visivel"] == m["chegada.marco"] == 0
    assert m["chegada.perto"] == m["chegada.flora_local"] > 0
    assert "chegada.recorte" not in m
    assert depois["avisos"]
    assert abs(sum(m["chegada."+k] for k in ("aberto", "perto", "meio", "fundo")) - 100) < .03


@pytest.mark.parametrize("piso, aviso", [(6, None), (5, None), (3, "acima do chão"), (8, "dentro de um bloco")])
def test_camera_fora_da_altura_do_jogador(p, vitrine, piso, aviso):
    x, y, z = p["vistas"]["chegada"]["olho"]
    s = co.Cena(p, vitrine.config["tamanho"])
    t, a, pecas = montagem()
    pecas.append(("piso", {(int(x), int(y)-8+piso, int(z)): State("minecraft:stone")}))
    s.da_montagem(vitrine, t, a, pecas)
    avisos = [k for k in arte.medir(p, s)["avisos"] if "a câmera está" in k]
    assert [aviso in k for k in avisos] == ([True] if aviso else [])


def test_contorno_em_fundo_proximo_e_distante():
    t = np.array([[1, 1 | co.MARCO, 1]], dtype=np.uint8)
    m, _ = co.leitura(t, np.array([[13., 10., 25.]]), t > 1, [3, 15])
    assert m["recorte"] == 50
    assert m["visivel"] == 100


def test_desvios_checados_em_conjunto(p, vitrine):
    p["vistas"]["chegada"].update(desvios=[[2, 0], [-2, 0]], metas={"marco": [0, 100], "agua": [1, 90]})
    s = co.Cena(p, vitrine.config["tamanho"])
    s.da_montagem(vitrine, *montagem())
    r = arte.resumo(arte.medir(p, s))
    assert r["medidas"]["chegada.metas_juntas"] == 0
    assert r["medidas"]["chegada.marco.max"] >= r["medidas"]["chegada.marco.min"] > 0
    assert len(r["vistas"][0]["amostras"]) == 3
    assert "imagem" not in r["vistas"][0]
    assert any("nenhuma das 3" in aviso for aviso in r["avisos"])


def test_do_save_equivale_a_montagem_com_origem_negativa(p, vitrine, monkeypatch):
    origem = {"x": -35, "z": -21}
    def chunk(save, cx, cz):
        b = np.zeros((32, 16, 16), np.int32)
        for x, y, z in montagem()[2][0][1]:
            i, j = x + origem["x"], z + origem["z"]
            if (i//16, j//16) == (cx, cz):
                b[y+8, j % 16, i % 16] = 1
        return Chunk(cx, cz, -8, b, [State("minecraft:air"), State("minecraft:stone")])
    s = co.Cena(p, vitrine.config["tamanho"])
    s.da_montagem(vitrine, *montagem())
    antes = arte.medir(p, s)
    monkeypatch.setattr(co.anvil, "ler_chunk", chunk)
    save = co.Cena(p, vitrine.config["tamanho"])
    save.do_save(None, origem)
    assert arte.medir(p, save) == antes
    s.grade.fill(co.AUSENTE)
    with pytest.raises(ValueError, match="faltam chunks"):
        arte.medir(p, s)


def test_automatico_e_painel(vitrine, p):
    assert not list(arte.validar(vitrine))
    arte.automatico(vitrine, montagem=montagem())
    antes = arte.painel(vitrine, arte.SAIDA)[0]["leituras"][0]
    assert antes["fonte"] == "previa" and antes["vistas"][0]["imagem"]
    arte.automatico(vitrine, montagem=montagem()[:2]+([],))
    depois = arte.painel(vitrine, arte.SAIDA)[0]["leituras"][0]
    assert depois["comparacao"]["diferencas"]["chegada.marco"] < 0
    assert "chegada.visivel" in depois["comparacao"]["sem_leitura"]
    assert arte.diferenca(antes, dict(depois, fonte="save")) is None
    assert arte.diferenca(antes, dict(depois, ficha="outra")) is None
    assert arte.painel(SimpleNamespace(id='outra'), arte.SAIDA) == []


def test_ficha_invalida_nao_finge_sucesso(p, vitrine):
    p["vistas"]["chegada"]["metas"] = {"inexistente": [10, 30]}
    arte.fichas(vitrine)[0].write_text(yaml.safe_dump(p))
    assert "meta inválida" in next(arte.validar(vitrine))
    arte.automatico(vitrine, montagem=montagem())
    assert "erro" in arte.painel(vitrine, arte.SAIDA)[0]


def test_foto_compara_so_mesma_camera_e_fonte(vitrine, tmp_path):
    ponto = foto.pontos(vitrine)[0]
    caminho = tmp_path / "foto.png"
    im = Image.new("RGB", (16, 9), "black")
    im.paste("white", (0, 0, 8, 9))
    im.save(caminho)
    arte.automatico(vitrine, fotos=[(ponto, caminho)], fonte="save")
    r = arte.painel(vitrine, arte.SAIDA)[0]["leituras"][0]
    assert r["medidas"] == dict(contraste=100, croma=0, sombras=50, luzes=50)
    assert arte.medir_foto(replace(ponto, hora=17000), caminho, "save")["ficha"] != r["ficha"]
    arte.automatico(vitrine, fotos=[(ponto, caminho)], fonte="montar")
    assert arte.painel(vitrine, arte.SAIDA)[0]["leituras"][0]["comparacao"] is None


def test_campina():
    assert not list(arte.validar(carregar(VITRINES / "campina")))
