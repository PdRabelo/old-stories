"""A erosão da mesa (mesa/terreno/erosao.py): a água desce, o recorte é igual ao todo, o que vem depois não refaz a
conta, e os rios sugeridos correm da nascente para a foz."""

from __future__ import annotations

import numpy as np
import pytest
import yaml

from mesa.terreno import erosao, incremental
from mesa.terreno.campo import Grade
from mesa.terreno.relevo import Contexto, checar, relevo, relevo_recorte

TAM = (512, 512)
CTX = Contexto(vitrine="prova", nivel_do_mar=63, tamanho=TAM)
ESQUELETO = [
    {"id": "chao", "pincel": "base", "altura": 80, "ondulacao": 10, "comprimento": 200},
    {"id": "mesa", "pincel": "planalto", "pontos": [[260, -300], [900, -300], [900, 900], [300, 900]], "altura": 36, "borda": 40},
    {"id": "costa", "pincel": "mar", "pontos": [[-400, -400], [60, -400], [90, 250], [50, 900], [-400, 900]], "praia": 20},
]
AGUA = {"id": "agua", "pincel": "erosao", "passos": 40, "queda": {"para": "oeste", "blocos": 20},
        "camadas": [{"topo": 112, "espessura": 10, "fator": 0.3}], "estratos": {"passo": 6}}
MARCO = {"id": "morro", "pincel": "colina", "pontos": [[180, 200]], "raio": 40, "altura": 14}


@pytest.fixture(autouse=True)
def cache(tmp_path_factory, monkeypatch):
    monkeypatch.setattr(erosao, "PASTA", tmp_path_factory.getbasetemp() / "erosao")


def test_recorte_igual_ao_todo_e_agua_desce():
    itens = [*ESQUELETO, AGUA, MARCO]
    assert checar(itens) == []
    g = Grade.blocos(0, 0, *TAM)
    h = relevo(g, itens, CTX)
    assert np.isfinite(h).all() and 20 < h.min() and h.max() < 200
    assert np.allclose(relevo_recorte(150, 130, 120, 110, itens, CTX), h[130:240, 150:270], atol=1e-6)
    e = erosao.erodir(AGUA, ESQUELETO, CTX)
    rc, a = e.escorre.reshape(-1), e.area.reshape(-1)
    vai = np.nonzero(rc >= 0)[0]
    assert (a[rc[vai]] >= a[vai]).all()                                 # rio abaixo só junta água
    assert (e.cheia.reshape(-1)[rc[vai]] <= e.cheia.reshape(-1)[vai]).all()     # e nunca sobe
    foz = rc < 0
    assert a[foz].sum() == pytest.approx(e.celula ** 2 * a.size, rel=1e-3)      # nenhuma gota some
    assert not np.allclose(e.antes, e.depois, atol=2)


def test_so_o_esqueleto_refaz_a_conta(monkeypatch):
    erosao.erodir(AGUA, ESQUELETO, CTX)
    monkeypatch.setattr(erosao.subprocess, "run", lambda *a, **k: pytest.fail("refez a erosão sem precisar"))
    relevo_recorte(150, 150, 64, 64, [*ESQUELETO, AGUA, dict(MARCO, altura=30)], CTX)
    assert erosao.chave(AGUA, ESQUELETO, CTX) != erosao.chave(dict(AGUA, passos=41), ESQUELETO, CTX)
    # o incremental: marco depois da erosão mexe só na janela dele; esqueleto, em tudo
    antes, depois = [*ESQUELETO, AGUA, MARCO], [*ESQUELETO, AGUA, dict(MARCO, altura=30)]
    assert incremental.janela_que_muda(antes, depois) not in (None, ())
    outro = [dict(ESQUELETO[0]), dict(ESQUELETO[1], altura=30), ESQUELETO[2], AGUA, MARCO]
    assert incremental.janela_que_muda(antes, outro) is None
    assert incremental.janela_que_muda(antes, [*ESQUELETO, MARCO]) is None


def test_rios_da_nascente_a_foz():
    e = erosao.erodir(AGUA, ESQUELETO, CTX)
    lista = erosao.rios(e, TAM, 63, area_min=8000, comprimento_min=80)
    assert lista and lista[0]["area"] == max(r["area"] for r in lista)

    def cheia(p):
        return e.cheia[int((p[1] - e.z0) / e.celula + 0.5), int((p[0] - e.x0) / e.celula + 0.5)]

    for r in lista:
        assert cheia(r["pontos"][0]) > cheia(r["pontos"][-1])
        if r["entra_em"] >= 0:                      # o afluente chega no rio de quem recebe
            assert r["pontos"][-1] == erosao._mais_perto(lista[r["entra_em"]]["pontos"], r["pontos"][-1])
    itens = yaml.safe_load(erosao.rios_yaml(lista))["itens"]
    assert [i["id"] for i in itens] == [f"rio_{k + 1}" for k in range(len(lista))]
    assert all(i["trechos"][0]["de"] == 0 and len(i["pontos"]) >= 2 for i in itens)


def test_talude_da_area_deixa_o_paredao_em_pe():
    def ingreme(it):
        h = erosao.erodir(it, ESQUELETO, CTX).depois[60:120, 100:140]          # a escarpa da mesa
        return np.abs(np.gradient(h, 4.0, axis=1)).max()
    reta = dict(AGUA, talude_varia=0)
    pe = dict(reta, areas=[{"pontos": [[150, -100], [420, -100], [420, 400], [150, 400]], "talude": 8}])
    assert ingreme(reta) < 1.8 and ingreme(pe) > 2 * ingreme(reta)


def test_rio_nao_encosta_nele_mesmo():
    t = np.linspace(0, 1, 200)
    grampo = [(400 * a, 0) for a in t] + [(400 - 380 * a, 30) for a in t] + [(20, 30 + 300 * a) for a in t]
    p = erosao._sem_laco(grampo, 16)
    assert tuple(p[0]) == (0, 0) and np.allclose(p[-1], (20, 330))
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    d = np.hypot(p[:, None, 0] - p[None, :, 0], p[:, None, 1] - p[None, :, 1])
    assert not ((d < 2 * 16) & (s[:, None] - s[None] > 200)).any()


def test_checar_explica():
    ruim = dict(AGUA, saidas=["cima"], camadas=[{"topo": 100}], areas=[{"pontos": [[0, 0]]}], celula=1, queda={"para": "x"})
    erros = "\n".join(checar([*ESQUELETO, ruim]))
    for t in ("saidas", "espessura", "areas[0]", "celula", "queda"):
        assert t in erros
    with pytest.raises(RuntimeError, match="não tem para onde sair"):
        erosao.erodir(AGUA, ESQUELETO[:1], Contexto(vitrine="p", nivel_do_mar=63, tamanho=(128, 128)))


@pytest.mark.parametrize("forca", [0.5, 2.0])
def test_o_alto_fica_na_altura_desenhada(forca):
    e = erosao.erodir(dict(AGUA, passos=90, soergue=1.0, forca=forca), ESQUELETO, CTX)
    alto = (e.antes > 100) & (e.area < 2000)                # longe dos córregos
    d = (e.depois - e.antes)[alto]
    assert abs(np.median(d)) < 4 and np.percentile(d, 95) < 8, "a erosão cava, não levanta"
