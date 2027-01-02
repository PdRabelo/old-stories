"""A densidade do lugar e o passeio (mesa/densidade.py, mesa/passeio.py), e o chão que não atrapalha quem anda (mesa/terreno/chao.py)."""
import math
from types import SimpleNamespace

import numpy as np

from mesa import densidade, passeio
from mesa.terreno import chao, gigantes
from mesa.terreno.campo import Grade
from osw.build.template import State
from osw.core.seeds import Rng

S = State.of


def _campo(assunto, lado=40):
    tem = np.zeros((lado, lado), bool)
    nomes = [[set() for _ in range(lado)] for _ in range(lado)]
    for (i, j), n in assunto.items():
        tem[j, i] = True
        nomes[j][i].add(n)
    return densidade.Campo(0, 0, tem, tem.copy(), nomes)


def test_comum_e_chao_capim_e_folhagem_e_nao_o_que_tem_forma():
    assert all(densidade.comum(n) for n in ("minecraft:grass_block", "minecraft:oak_leaves", "minecraft:short_grass", "oldstories:river_reed"))
    assert not any(densidade.comum(n) for n in ("oldstories:giant_fiddlehead", "minecraft:oak_wood", "oldstories:hanging_fish"))


def test_cobertura_conta_so_o_que_esta_em_volta_e_variedade_conta_nomes():
    f = _campo({(i, j): f"c{(i + j) % 3}" for i in range(10) for j in range(10)})
    dentro, longe = f.em(20, 20), f.em(140, 140)
    assert dentro[0] > 0.95 and dentro[1] == 3
    assert longe == (0.0, 0, 0.0)
    assert 0.3 < f.em(40, 20)[0] < 0.7, "na beira do que existe, metade"


def test_agua_que_nao_se_salta_no_caminho_e_nado():
    f = densidade.Campo(0, 0, np.zeros((10, 10), bool), np.zeros((10, 10), bool), [], np.ones((40, 40), bool))
    f.seco[:, 10:20] = False
    f.seco[:, 30:32] = False                                                                  # dois blocos se saltam
    linha = [(x, 20) for x in range(0, 40, densidade.PASSO)]
    (de, ate, n), = densidade.a_nado(f, linha)
    assert 9 <= n <= 11 and 10 <= de[0] < 12 and 18 <= ate[0] < 20
    f.seco[21, 10:20] = True                                                                  # a prancha um bloco ao lado da linha serve
    assert densidade.a_nado(f, linha) == []


def test_cubo_em_pe_na_trilha_e_tropeco_e_com_laje_deixa_de_ser():
    barro = np.full((40, 40), 63)
    barro[:, 20:] = 64
    f = densidade.Campo(0, 0, np.zeros((10, 10), bool), np.zeros((10, 10), bool), [], np.ones((40, 40), bool), barro)
    linha = [(x, 20) for x in range(0, 40, densidade.PASSO)]
    assert densidade.tropecos(f, linha) == [(20, 20)]
    barro[:, 19] = -99                                                                        # a laje por cima: a coluna deixa de ser barro nu
    assert densidade.tropecos(f, linha) == []


def test_caminho_vira_passos_iguais_mesmo_na_dobra():
    v = SimpleNamespace(marcas=[{"id": "t", "tipo": "linha", "classe": "trilha", "pontos": [[20, 20], [50, 20], [50, 61]]},
                                {"id": "rio", "tipo": "linha", "classe": "rio", "pontos": [[0, 0], [90, 90]]}])
    out = densidade.caminhos(v, {"percurso": []}, (0, 0, 100, 100))
    assert list(out) == ["t"]
    ps = out["t"]
    andado = [(x - 20) + (z - 20) for x, z in ps]
    assert np.allclose(np.diff(andado), densidade.PASSO)


def test_passeio_nao_repete_a_linha_que_anda_junto_e_olha_para_a_frente():
    marca = lambda i, z: {"id": i, "tipo": "linha", "classe": "trilha", "pontos": [[20, z], [120, z]]}
    v = SimpleNamespace(marcas=[marca("a", 50), marca("colada", 52), marca("outra", 90)])
    c = SimpleNamespace(y=np.full((140, 140), 63), agua=np.full((140, 140), -99))
    b = {(x, 63, z): S("minecraft:grass_block") for x in range(140) for z in range(140)}
    cams = passeio.cameras(v, {"percurso": []}, (c,), b, (0, 0, 140, 140), 16)
    assert {n.split("_")[0] for n in cams} == {"a", "outra"}
    assert all(d["alvo"][0] > d["olho"][0] and abs(d["olho"][1] - (64 + passeio.OLHO)) < 1e-6 for d in cams.values())


def test_em_pe_sobe_na_ponte_e_nao_no_telhado():
    c = SimpleNamespace(y=np.full((3, 3), 58), agua=np.full((3, 3), 62))
    ponte = {(1, 64, 1): S("minecraft:spruce_planks")}
    assert passeio.em_pe(ponte, c, 1, 1) == 65 + passeio.OLHO
    alto = {(1, 74, 1): S("minecraft:spruce_planks")}
    assert passeio.em_pe(alto, c, 1, 1) < 64, "a nado, e não em cima do que está doze blocos acima"


# ------------------------------------------------------------------ o chão

TIPO = {"topo": {"minecraft:grass_block": 1}, "miolo": {"topo": {"minecraft:packed_mud": 1}, "quanto": 0.5}, "livre": 2,
        "degrau": {"minecraft:mud_brick_slab": 1}}


def _trilha(y=None, n=40):
    c = chao.Chao((0, 0), np.full((n, n), 63) if y is None else y, *(np.zeros((n, n), int) - 99, np.zeros((n, n), bool)),
                  *(np.zeros((n, n), int) for _ in range(6)), np.full((n, n), 99), paleta=["minecraft:grass_block"], tipos=["trilha"])
    g = Grade.blocos(0, 0, n, n)
    X, Z = np.meshgrid(g.xs, g.zs)
    a = {"tipo": "trilha", "linha": [[0, 20], [n, 20]], "largura": 5}
    chao._gastar(c, a, TIPO, g, X, Z, X, Z, np.abs(Z - 20) < 2.5, 7)
    return c, g, X, Z


def test_miolo_e_faixa_continua_num_barro_so():
    c, *_ = _trilha()
    m = c.topo == c.idx("minecraft:packed_mud")
    assert m[20].all() and not m[:17].any() and not m[24:].any()


def test_planta_alta_sai_de_perto_do_leito_e_fica_longe_dele():
    c, g, *_ = _trilha()
    alta = next(iter(chao.ALTAS))
    c.planta[:], c.alto[:] = c.idx_planta(alta), 1
    chao._limpar_passagem(c, {"trilha": TIPO}, g, {})
    assert not c.planta[16:24].any(), "o leito e dois blocos de cada lado"
    assert c.planta[:14].all() and c.planta[27:].all()


def test_meio_degrau_atravessa_a_trilha_onde_ela_sobe():
    y = np.full((40, 40), 63)
    y[:, 22:] = 64                                         # sobe um bloco no meio da linha
    y[20:, :] += 1                                         # e o barranco ao lado: este não é degrau de quem anda
    c, g, X, Z = _trilha(y)
    chao._degraus(c, {"trilha": TIPO}, X, Z, 3)
    laje = c.planta == c.idx_planta("minecraft:mud_brick_slab")
    assert set(np.nonzero(laje[:, 1:])[1] + 1) == {21}
    assert laje[:, 21].sum() == (c.leito[:, 21] > 0).sum(), "na largura toda"


def test_folha_velha_tem_canteiro_e_rombo_e_deixa_o_passo_livre():
    it = {"em": [100, 100], "raio": 11, "vida": {"canteiros": 4, "ilhotas": 1, "rombos": 3, "troncos": 1}, "passo": [[88, 100], [112, 100]]}
    lisa = gigantes.nenufar({k: v for k, v in it.items() if k != "vida"}, Rng(3, "f"))
    viva = gigantes.nenufar(it, Rng(3, "f"))
    mudou = {p for p in set(lisa.blocks) | set(viva.blocks) if lisa.blocks.get(p) != viva.blocks.get(p)}
    assert len({(x, z) for x, _, z in mudou}) > 25
    no_passo = [(x, y, z) for x, y, z in mudou if abs(z) < 1.5 and abs(x) <= 11 and y >= 0]
    assert not no_passo, no_passo[:5]
