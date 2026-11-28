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
                                                            {"id": "b", "pincel": "dragao"}]))
    # vulcão e câmara (prova de conceito do /relevo)
    assert any("topo" in e for e in checar_relevo([{"id": "a", "pincel": "base"},
                                                   {"id": "v", "pincel": "vulcao", "pontos": [[0, 0]]}]))
    assert any("raio" in e for e in checar_relevo([{"id": "a", "pincel": "base"},
                                                   {"id": "c", "pincel": "camara", "centro": [0, 0], "piso": 80}]))


def test_vulcao_e_camara():
    import numpy as np
    from mesa.terreno.campo import Grade
    from mesa.terreno.relevo import Contexto, relevo
    from osw.core.cavemodel import chamber_air
    from osw.core.items import Chamber
    ctx = Contexto(vitrine="t", nivel_do_mar=63)
    itens = [{"id": "b", "pincel": "base", "altura": 70, "ondulacao": 0, "miudo": 0},
             {"id": "v", "pincel": "vulcao", "pontos": [[100, 100]], "raio": 80, "pe": 70, "topo": 150,
              "cratera": 15, "profundidade": 12}]
    h = relevo(Grade.blocos(0, 0, 200, 200), itens, ctx)
    X, Z = np.meshgrid(np.arange(200) + 0.5, np.arange(200) + 0.5)
    anel = np.abs(np.hypot(X - 100, Z - 100) - 16) < 3
    borda = h[anel].max()
    assert borda > 148 and h[100, 100] < borda - 8          # cratera abaixo da borda
    meio = np.abs(np.hypot(X - 100, Z - 100) - 40) < 2
    assert abs(h[5, 5] - 70) < 1.0 and h[meio].mean() > 90    # a saia emenda no chão; a encosta sobe
    c = Chamber(id="g", center=(100.0, 85.0, 100.0), radius=(20.0, 10.0, 20.0), floor=80)
    ar = chamber_air(c, None, np.array([100, 100, 100]), np.array([80, 81, 96]), np.array([100, 100, 100]))
    assert list(ar) == [False, True, False]                  # piso fica, acima do piso é ar, teto fica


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
    """Dentro de cada patamar, o leito fica abaixo da água; logo fora do canal, o chão segura a água
    (mesa/terreno/regras_agua.py)."""
    from mesa.terreno.regras_agua import leito_e_margem
    t = campina
    assert leito_e_margem(t.h, t.agua, t.ctx.nivel_do_mar) == []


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
