"""A obra que não mudou sai guardada, e qualquer coisa que ela leu, mudando, a faz rodar de novo (mesa/obra/guardada.py)."""
from types import SimpleNamespace as N

import numpy as np

from mesa.obra import guardada
from mesa.obra.kit import S


def _chao(n=60):
    return N(y=np.full((n, n), 60, np.int64), agua=np.full((n, n), -9999, np.int64), paleta=["a", "b"], topo=np.zeros((n, n), np.int64))


def _obra(pasta, texto="x = 1\n"):
    a = pasta / "casa.py"
    a.write_text(texto, encoding="utf8")
    return N(id="casa", arquivo=a, pos=(30, 30), rot=0, y0=None, blocos={(1, 2, 3): S("stone")}, pegada={(1, 3)}, piso=60, postos=[], inspecao=["um aviso"])


def _vazia(ol):
    return N(**{**vars(ol), "blocos": None, "pegada": None, "piso": None, "postos": None, "inspecao": None})


def test_guarda_e_volta_igual_ate_o_que_ela_leu_mudar(tmp_path, monkeypatch):
    monkeypatch.setattr(guardada, "PASTA", tmp_path / "cache")
    c, ol = _chao(), _obra(tmp_path)
    arv = N(plantadas=[N(x=32, z=30, y=60, especie="carvalho")])
    lido = N(lido=(20, 20, 40, 40), mata=8)
    assert not guardada.buscar(_vazia(ol), c, arv, True)
    guardada.guardar(ol, lido, c, arv, True)
    nova = _vazia(ol)
    assert guardada.buscar(nova, c, arv, True) and nova.blocos == ol.blocos and nova.inspecao == ["um aviso"]

    longe = _chao()
    longe.y[50, 50] = 70                                                   # fora do que ela olhou
    assert guardada.buscar(_vazia(ol), longe, arv, True)
    longe.paleta, longe.topo = ["b", "a"], np.ones_like(longe.topo)        # a mesma grama com outro número
    assert guardada.buscar(_vazia(ol), longe, arv, True)

    perto = _chao()
    perto.y[30, 30] = 61
    assert not guardada.buscar(_vazia(ol), perto, arv, True), "o chão embaixo mudou"
    outra = _chao()
    outra.topo[30, 30] = 1
    assert not guardada.buscar(_vazia(ol), outra, arv, True), "a pele do chão mudou"
    assert not guardada.buscar(_vazia(ol), c, N(plantadas=[]), True), "a árvore que ela desviava sumiu"
    ol.arquivo.write_text("x = 2\n", encoding="utf8")
    assert not guardada.buscar(_vazia(ol), c, arv, True), "o arquivo da obra mudou"


def test_sem_inspecao_nao_serve_a_quem_pede_inspecao(tmp_path, monkeypatch):
    monkeypatch.setattr(guardada, "PASTA", tmp_path / "cache")
    c, ol = _chao(), _obra(tmp_path)
    guardada.guardar(ol, N(lido=(20, 20, 40, 40), mata=-1), c, None, False)
    assert guardada.buscar(_vazia(ol), c, None, False) and not guardada.buscar(_vazia(ol), c, None, True)
