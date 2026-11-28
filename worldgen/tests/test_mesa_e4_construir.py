"""E4, sessão 2: as marcas viram terreno, obras no lugar e peças (docs/MESA_PAGINA.md, seção 4.1)."""

import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from mesa.__main__ import VITRINES
from mesa.dados import carregar, erros_marcas
from mesa.obra import lugar
from mesa.obra.lugar import NoLugar, assentar, construir_no_lugar, girar, preparar, procurar
from mesa.terreno.campo import Grade
from mesa.terreno.marcas import _celulas_linha, mascara_linha, plano
from mesa.terreno.relevo import Contexto, checar, deslocar, estrada, nivelar

CTX = Contexto(vitrine="teste", nivel_do_mar=63)
CONS = VITRINES / "campina" / "construcoes"


@pytest.fixture
def vitrine(tmp_path) -> Path:
    dst = tmp_path / "campina"
    shutil.copytree(VITRINES / "campina", dst, ignore=shutil.ignore_patterns("__pycache__"))
    return dst


def _marcas(pasta: Path, marcas: list):
    (pasta / "marcas.json").write_text(json.dumps({"formato": 1, "marcas": marcas}), encoding="utf-8")


# ------------------------------------------------------------------ marcas de terreno

def test_classes_de_terreno_checadas(vitrine):
    v = carregar(vitrine)
    q = [[10, 10], [40, 10], [40, 40]]
    ok = [{"id": "u0001", "tipo": "area", "classe": "nivelar", "autor": "usuario", "estado": "aceita",
           "pontos": q, "altura": 70, "borda": "arrimo"},
          {"id": "u0002", "tipo": "area", "classe": "elevar", "autor": "usuario", "estado": "aceita",
           "pontos": q, "quanto": 5, "largura": 6}]
    assert erros_marcas(v, ok) == []
    ruim = [{**ok[0], "borda": "muro"}, {**ok[1], "id": "u0003", "quanto": 99}]
    e = erros_marcas(v, ruim)
    assert any("borda" in x for x in e) and any("quanto" in x for x in e)


def test_nivelar_talude_e_arrimo():
    g = Grade.blocos(0, 0, 80, 80)
    X, Z = g.malha()
    h0 = 70 + 0.2 * X                                   # encosta subindo para leste
    poli = [[20, 20], [60, 20], [60, 60], [20, 60]]
    it = {"id": "n", "pincel": "nivelar", "pontos": poli, "altura": 75, "borda": "talude", "largura": 6}
    h = nivelar(h0.copy(), g, it, CTX)
    assert np.allclose(h[25:55, 25:55], 76.0)          # o y do chão é 75: primeiro ar em 76
    assert abs(h[40, 10] - h0[40, 10]) < 1e-6           # longe da borda, o chão de antes
    assert 0 < abs(h[40, 17] - h0[40, 17]) < abs(76 - h0[40, 17])   # o talude emenda
    it2 = {"id": "m", "pincel": "nivelar", "pontos": poli, "borda": "arrimo"}
    h2 = nivelar(h0.copy(), g, it2, CTX)
    assert it2["_alvo"] == pytest.approx(np.round(np.mean(h0[20:60, 20:60])), abs=1)   # sem altura: a média
    assert h2[40, 18] == h0[40, 18]                     # arrimo: nada muda do lado de fora


def test_deslocar_e_checar():
    g = Grade.blocos(0, 0, 60, 60)
    poli = [[15, 15], [45, 15], [45, 45], [15, 45]]
    h = deslocar(np.full(g.forma, 70.0), g, {"id": "d", "pincel": "deslocar", "pontos": poli, "quanto": -4,
                                             "largura": 6}, CTX)
    assert h[30, 30] == pytest.approx(66.0)
    assert h[2, 2] == pytest.approx(70.0)
    base = {"id": "b", "pincel": "base"}
    assert any("quanto" in e for e in checar([base, {"id": "d", "pincel": "deslocar", "pontos": poli}]))


def test_estrada_alisa_e_limita_a_rampa():
    g = Grade.blocos(0, 0, 120, 40)
    X, Z = g.malha()
    h0 = 70 + 3 * np.sin(X / 3.0) + np.where(X > 60, 12, 0)      # chão ondulado com um degrau de 12
    it = {"id": "e", "pincel": "estrada", "pontos": [[5, 20], [115, 20]], "largura": 5, "ombro": 4}
    h = estrada(h0.copy(), g, it, CTX)
    eixo = np.round(h[20, 5:115])
    assert np.abs(np.diff(eixo)).max() <= 1             # nenhum degrau maior que 1 no leito
    assert np.allclose(h[2, :], h0[2, :])               # longe da estrada, o chão de antes
    gg = Grade.pixels(0, 0, 16, 8, 3)                   # na grade grossa, a estrada não faz nada
    hh = np.full(gg.forma, 70.0)
    assert np.array_equal(estrada(hh.copy(), gg, it, CTX), hh)


# ------------------------------------------------------------------ o plano das marcas

def test_plano_das_marcas(vitrine):
    q = [[300, 300], [340, 300], [340, 340], [300, 340]]
    _marcas(vitrine, [
        {"id": "u0001", "tipo": "area", "classe": "nivelar", "autor": "usuario", "estado": "aceita", "pontos": q},
        {"id": "u0002", "tipo": "linha", "classe": "estrada", "autor": "usuario", "estado": "aceita",
         "pontos": [[200, 200], [260, 230]]},
        {"id": "u0003", "tipo": "area", "classe": "pasto", "autor": "usuario", "estado": "aceita", "pontos": q},
        {"id": "u0004", "tipo": "area", "classe": "assentamento", "autor": "usuario", "estado": "aceita",
         "pontos": q},
        {"id": "u0005", "tipo": "posicao", "alvo": "construcao:taverna", "autor": "usuario", "estado": "aceita",
         "pontos": [[500, 500]], "rotacao": 90},
        {"id": "ia0001", "tipo": "area", "classe": "elevar", "autor": "ia", "estado": "proposta", "pontos": q},
        {"id": "u0006", "tipo": "linha", "classe": "estrada", "autor": "usuario", "estado": "aceita",
         "pontos": [[10, 10], [11, 10]]},
    ])
    pl = plano(carregar(vitrine))
    pinceis = [(r["id"], r["pincel"]) for r in pl.relevo]
    assert ("marca_u0001", "nivelar") in pinceis and ("marca_u0002", "estrada") in pinceis
    assert pinceis[-1] == ("marca_u0002", "estrada")           # estradas no fim do relevo
    assert all(r["id"] != "marca_ia0001" for r in pl.relevo)    # proposta não entra
    assert [c["tipo"] for c in pl.chao] == ["pasto", "estrada"]
    assert pl.cercas[0]["fechada"]
    assert pl.propostas and pl.propostas[0]["sobre"] == "u0004"
    assert pl.obras[0].id == "taverna" and pl.obras[0].rot == 90
    assert "u0004" not in pl.usadas and "u0001" in pl.usadas
    assert any("u0006" in n for n in pl.notas)


def test_celulas_linha_ligadas_de_4():
    cel = _celulas_linha([[0, 0], [10, 7]])
    for a, b in zip(cel, cel[1:]):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
    m = mascara_linha((30, 30), [[2, 15], [27, 15]], 5)
    assert m[15, 10] and m[13, 10] and not m[10, 10]


# ------------------------------------------------------------------ a obra no lugar

def test_girar_igual_a_pagina():
    assert girar(1, 0, 90) == (0, 1)        # leste vira sul (sentido horário visto de cima)
    assert girar(0, 6, 90) == (-6, 0)       # a porta (sul) vira oeste
    assert girar(3, 4, 360) == (3, 4)


def test_assento_da_taverna_numa_encosta():
    nl = preparar(CONS / "taverna.py", {"id": "u0001", "pontos": [[100, 100]], "rotacao": 0})
    assert nl.pegada and nl.teste and nl.nivel_agua is None
    tz = tx = 200
    Z, X = np.mgrid[0:tz, 0:tx]
    h = 80.0 + 0.15 * (Z - 100)                        # encosta suave descendo para o norte, como o desenho
    nivel = np.full(h.shape, -np.inf)
    h1 = h.copy()
    assentar(nl, h1, nivel, 63)
    assert nl.y0 is not None and abs(nl.y0 - 80) <= 3
    # na pegada, o chão vira o do desenho
    for (x, z) in list(nl.pegada)[:50]:
        vx, vz = nl.na_vitrine(x, z)
        assert np.ceil(h1[vz, vx] - 0.5) - 1 == nl.teste[(x, z)] + nl.y0
    assert np.allclose(h1[:, :40], h[:, :40])          # longe da obra, nada muda
    chao = (np.ceil(h1 - 0.5) - 1).astype(np.int64)
    construir_no_lugar(nl, chao, chao, inspecionar=False)
    assert lugar.encaixe.LUGAR is None                 # o encaixe volta ao terreno de teste
    ys = [p[1] for p, s in nl.blocos.items() if s.name != "minecraft:air"]
    assert min(ys) < nl.y0 < max(ys)
    assert all(0 <= p[0] < tx and 0 <= p[2] < tz for p in nl.blocos)


def test_palafita_procura_agua():
    nl = preparar(CONS / "casa_palafita.py", {"id": "u0001", "pontos": [[100, 100]], "rotacao": 0})
    assert nl.nivel_agua == -2 and nl.agua_teste
    tz = tx = 200
    h = np.full((tz, tx), 66.0)                        # chão seco no y 65 em toda parte
    nivel = np.full(h.shape, -np.inf)
    # um rio a sul do lugar marcado (o remanso do desenho fica em z 6..21): a IA tem de achar
    h[128:160, :] = 61.0
    nivel[128:160, :] = 63
    assentar(nl, h, nivel, 0)
    assert any("terra seca" in a for a in nl.avisos)
    assert nl.sugestao is not None and nl.sugestao["pos"][1] > 110


def test_construir_registra_marcas(vitrine):
    from mesa.construir import registrar
    from mesa.terreno.marcas import Plano
    _marcas(vitrine, [
        {"id": "u0001", "tipo": "area", "classe": "praca", "autor": "usuario", "estado": "aceita",
         "pontos": [[10, 10], [20, 10], [20, 20]]},
        {"id": "u0002", "tipo": "posicao", "alvo": "construcao:taverna", "autor": "usuario", "estado": "aceita",
         "pontos": [[500, 500]], "rotacao": 0},
        {"id": "ia0001", "tipo": "alfinete", "autor": "ia", "estado": "proposta", "sobre": "u0002",
         "pontos": [[1, 1]], "texto": "velha"},
    ])
    pl = Plano(usadas=["u0001", "u0002"])
    nl = NoLugar(marca="u0002", id="taverna", arquivo=CONS / "taverna.py", pos=(500, 500), rot=0,
                 avisos=["o chão foge"], sugestao={"pos": [510, 500], "rot": 90, "nota": 1.0, "motivo": "x"})
    pl.obras.append(nl)
    print(registrar(carregar(vitrine), pl))
    ms = json.loads((vitrine / "marcas.json").read_text(encoding="utf-8"))["marcas"]
    por = {m["id"]: m for m in ms}
    assert por["u0001"]["estado"] == "feita" and por["u0002"]["estado"] == "feita"
    ia = [m for m in ms if m["autor"] == "ia"]
    assert len(ia) == 1 and ia[0]["tipo"] == "posicao" and ia[0]["rotacao"] == 90 and ia[0]["sobre"] == "u0002"
