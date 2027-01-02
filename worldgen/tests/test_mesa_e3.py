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
    return montar(carregar(VITRINES / "ensaio"))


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
    ag = campina.agua
    ilha = np.asarray(ag.lagos[0]["ilhotas"][0], dtype=float).mean(axis=0)
    x, z = int(ilha[0]), int(ilha[1])
    assert not np.isfinite(ag.nivel[z, x])
    assert campina.h[z, x] - 1 >= ag.lagos[0]["nivel"]


def test_poligonos_sao_a_agua_coluna_por_coluna(campina):
    """O que o jogo enche (os polígonos do pacote, pela regra do par-ímpar do Java) é exatamente a água que a
    ferramenta decidiu: sem fresta entre dois patamares e sem coluna a mais."""
    ag = campina.agua
    g = campo.Grade.blocos(0, 0, *campina.h.shape[::-1])
    pintado = np.full(campina.h.shape, -np.inf)
    for lk in ag.itens:
        p = np.asarray(lk.polygon)
        sl = g.janela(p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max())
        m = campo.dentro(campo.Grade(g.xs[sl[1]], g.zs[sl[0]]), p)
        pintado[sl] = np.where(m, np.maximum(pintado[sl], lk.level), pintado[sl])
    assert (pintado == ag.nivel).all()


def test_regras_da_agua(campina):
    """Sem encontro em alturas diferentes, sem queda tapada, sem escada de pocinhas e sem água pendurada."""
    from mesa.terreno import regras_agua as ra
    ag = campina.agua
    assert ra.encontros(ag) == []
    assert ra.bocas(campina.h, ag) == []
    assert ra.escada(ag) == []
    assert ra.placas(campina.h, ag) == []
    assert ra.fozes(ag, campina.ctx.nivel_do_mar) == []


def test_varzea_nao_come_o_paredao():
    """A água assenta no relevo desenhado: fora do canal ela não rebaixa o chão mais que o teto da várzea."""
    from mesa.terreno.agua import aplicar
    from mesa.terreno.relevo import Contexto
    g = campo.Grade.blocos(0, 0, 160, 160)
    h = np.where(g.malha()[1] < 80, 180.0, 90.0)
    rio = {"id": "salto", "pontos": [[80, 50], [80, 78], [80, 130]], "meandro": 0, "sinuosidade": 0,
           "variacao": 0, "vale": 1, "trechos": [{"de": 0, "largura": 6, "profundidade": 2}]}
    ag, h2 = aplicar(h.copy(), g, {"rios": [rio], "lagos": []}, Contexto(vitrine="t", nivel_do_mar=63))
    assert [a for _, a in ag.rios[0].quedas] == [90]
    longe = np.abs(g.malha()[0] - 80) > 18
    assert (h - h2)[longe].max() <= 1.5


def test_cenario_da_queda():
    """O relevo que leva a queda: rocha mais alta que a água dos dois lados da boca, a frente limpa até o pé e
    patamares (não um muro só) entre a boca e o pé."""
    from mesa.terreno import regras_agua
    from mesa.terreno.agua import aplicar
    from mesa.terreno.relevo import Contexto
    g = campo.Grade.blocos(0, 0, 200, 200)
    h = np.where(g.malha()[1] < 90, 120.0, 80.0)
    rio = {"id": "r", "pontos": [[100, 40], [100, 90], [100, 170]], "meandro": 0, "sinuosidade": 0, "vale": 1,
           "trechos": [{"de": 0, "largura": 7, "profundidade": 2}]}
    ag, h2 = aplicar(h.copy(), g, {"rios": [rio], "lagos": []}, Contexto(vitrine="t", nivel_do_mar=63))
    r = ag.rios[0]
    iq, alt = max(r.quedas, key=lambda q: q[1])
    x, z = r.centro[iq].astype(int)
    L = r.nivel[iq]
    for lado in (-1, 1):                                  # os ombros, logo ao lado da boca
        assert h2[z - 2:z + 2, x + lado * 9 - 3:x + lado * 9 + 3].max() - 1 > L + 1.5
    assert regras_agua.bocas(h2, ag) == []                # todo braço tem por onde cair
    pe = h2[z + 15:z + 21, x - 2:x + 3]                   # adiante dos lances (até 13 de prateleira), a água já está no pé
    assert np.median(pe) - 1 < r.nivel[iq + 1] + 2
    lados = h2[z - 5:z + 45, x + 8:x + 20] - 1            # as bancadas: alturas intermediárias de verdade
    meio = (lados > r.nivel[iq + 1] + alt * 0.25) & (lados < L - alt * 0.25)
    assert meio.sum() > 40
    assert ag.rocha.any()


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
