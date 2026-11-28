"""E3 do projeto Mesa: terreno e rio da vitrine (docs/MESA_TERRENO.md)."""

import json

import numpy as np
import pytest

from mesa.__main__ import VITRINES
from mesa.dados import carregar
from mesa.terreno import campo
from mesa.terreno.relevo import checar as checar_relevo
from osw.core.geom import point_in_polygon, polyline_nearest


def test_dist_linha_igual_a_forca_bruta():
    g = campo.Grade.blocos(0, 0, 60, 40)
    pts = [(3.0, 5.0), (30.0, 20.0), (55.0, 8.0)]
    d, s = campo.dist_linha(g, pts, 1e9)
    X, Z = g.malha()
    bruto, seg, t = polyline_nearest(X, Z, pts)
    assert np.allclose(d, bruto)
    assert np.allclose(s, seg + t)


def test_dentro_igual_ao_java():
    g = campo.Grade.blocos(0, 0, 50, 50)
    poli = [(5, 5), (40, 8), (45, 40), (20, 30), (8, 44)]
    X, Z = g.malha()
    assert (campo.dentro(g, poli) == point_in_polygon(X, Z, poli)).all()


def test_checar_pinceis():
    assert checar_relevo([{"id": "a", "pincel": "base"}]) == []
    erros = checar_relevo([{"id": "a", "pincel": "colina", "pontos": [[0, 0]]}])
    assert any("altura" in e for e in erros) and any("base" in e for e in erros)
    assert any("desconhecido" in e for e in checar_relevo([{"id": "a", "pincel": "base"},
                                                            {"id": "b", "pincel": "vulcao"}]))


@pytest.fixture(scope="module")
def campina():
    from mesa.terreno.montar import montar
    return montar(carregar(VITRINES / "campina"))


def test_rio_desce_e_chega_ao_mar(campina):
    rio = campina.agua.rios[0]
    assert (np.diff(rio.nivel) <= 0).all(), "a água nunca sobe"
    assert rio.nivel[-1] == campina.ctx.nivel_do_mar - 1
    # a cachoeira grande: queda perto do ponto de controle 6 (a face oeste do planalto)
    i4 = rio.controle[6]
    queda = rio.nivel[max(i4 - 150, 0)] - rio.nivel[min(i4 + 150, len(rio.nivel) - 1)]
    assert queda >= 20


def test_agua_do_rio_nao_vaza(campina):
    """Dentro de cada patamar, o leito fica abaixo da água; logo fora do canal, o chão segura a água."""
    t = campina
    for rio in campina.agua.rios:
        _sem_vazar(t, rio)


def _sem_vazar(t, rio):
    nrm = campo.normais(rio.centro)
    for i in range(0, len(rio.centro), 40):
        L = rio.nivel[i]
        if L < t.ctx.nivel_do_mar:
            continue
        x, z = rio.centro[i]
        assert t.h[int(z), int(x)] - 1 < L, f"leito seco no bloco {i}"
        for lado in (1, -1):
            px, pz = rio.centro[i] + nrm[i] * lado * (rio.largura[i] / 2 + 1.5)
            if t.agua.nivel[int(pz), int(px)] >= L:
                continue        # dentro de um lago: a margem está debaixo d'água
            assert t.h[int(pz), int(px)] - 1 >= L, f"margem baixa no bloco {i}"


def test_afluentes_chegam_no_nivel_do_principal(campina):
    """Nenhum rio termina abaixo da água em que desemboca (senão cava um buraco no principal)."""
    principal = campina.agua.rios[0]
    for rio in campina.agua.rios[1:]:
        fim = rio.centro[-1]
        j = int(np.argmin(np.hypot(*(principal.centro - fim).T)))
        if np.hypot(*(principal.centro[j] - fim)) < 20:
            assert rio.nivel[-1] >= principal.nivel[j] - 1, rio.id


def test_ilhota_fica_fora_da_agua(campina):
    lago = next(lk for lk in campina.agua.itens if lk.id == "lago_do_oeste")
    ilha = np.asarray(campina.agua.lagos[0]["ilhotas"][0], dtype=float).mean(axis=0)
    assert not point_in_polygon(np.array([ilha[0]]), np.array([ilha[1]]), lago.polygon)[0]
    assert campina.h[int(ilha[1]), int(ilha[0])] - 1 >= lago.level


def test_pacote(campina, tmp_path):
    from mesa.terreno.pacote import exportar, mundo
    w = mundo(campina)
    ox, oz = campina.origem
    xs = np.array([300, 1024, 1500, 600, 1800])
    zs = np.array([300, 1024, 600, 1150, 1500])
    assert np.allclose(w.height(xs + ox, zs + oz), campina.h[zs, xs], atol=1 / 16)
    b = campina.vitrine.config["mundo"]["bancada"]
    assert w.height(np.array([b["x"] + 100]), np.array([b["z"] + 100]))[0] == b["y"] + 1
    mudou = exportar(campina, tmp_path)
    pkg = tmp_path / "oldstories" / "worldgen"
    assert len(list((pkg / "patch").glob("*.u16"))) == 16
    assert json.loads((pkg / "biomes.json").read_text())[0] == "oldstories:campina"
    assert mudou and (pkg / "golden.json").exists()
