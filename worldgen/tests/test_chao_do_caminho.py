"""O caminho e o barranco (terreno/relevo.py, montar.py, chao.py), a cortina do salgueiro (arvores.py) e o piso sem buraco (obra/encaixe.py)."""

import numpy as np

from mesa.obra import encaixe, natureza as nt
from mesa.obra.kit import Obra, S
from mesa.terreno import arvores, chao, montar
from mesa.terreno.agua import Agua
from mesa.terreno.campo import Grade
from mesa.terreno.relevo import Contexto, estrada
from osw.build.template import Template
from osw.core.seeds import Rng

CTX = Contexto(vitrine="teste", nivel_do_mar=63)
LINHA = {"id": "e", "pincel": "estrada", "pontos": [[10, 20], [90, 20]], "largura": 4, "ombro": 3}


def test_a_ponta_da_estrada_emenda_no_chao_que_ja_estava_la():
    g = Grade.blocos(0, 0, 100, 40)
    X, _ = g.malha()
    h0 = 70 + np.clip(X - 10, 0, 12) * 0.9                              # o morro começa logo na ponta: a média de 27 blocos subia a ponta
    h = estrada(h0.copy(), g, {**LINHA, "janela": 27}, CTX)
    assert abs(h[20, 10] - h0[20, 10]) <= 0.5


def test_a_folga_alarga_o_leito_plano():
    g = Grade.blocos(0, 0, 100, 40)
    _, Z = g.malha()
    h0 = 70 + Z * 0.5
    plano = lambda h: sum(abs(h[z, 50] - h[20, 50]) < 0.01 for z in range(40))
    assert plano(estrada(h0.copy(), g, {**LINHA, "folga": 1}, CTX)) >= plano(estrada(h0.copy(), g, LINHA, CTX)) + 2


def test_a_margem_cavada_depois_nao_deixa_fosso_na_estrada():
    g = Grade.blocos(0, 0, 100, 40)
    h = np.full(g.forma, 70.0)
    h[:, 48:52] = 66.0                                                  # a margem do rio comeu o leito, e ali é seco
    nivel = np.full(g.forma, -np.inf)
    nivel[:, 60:64] = 64.0                                              # aqui há água: a estrada não aterra o rio
    h[:, 60:64] = 62.0
    ag = Agua(rios=[], lagos=[], itens=[], nivel=nivel)
    fim = montar._estrada_na_margem(h.copy(), g, [LINHA], CTX, ag)
    assert fim[20, 49] >= 68.0 and fim[2, 49] == 66.0
    assert (fim[20, 60:64] == 62.0).all()


def _chao(y):
    n = len(y)
    z = lambda v=0: np.zeros((n, n), int) + v
    return chao.Chao((0, 0), y, z(-99), np.zeros((n, n), bool), z(), z(), z(), z(), z(), z(), z(9), paleta=["minecraft:grass_block"])


def test_a_quebra_do_morro_veste_o_degrau_e_planta_o_pe():
    y = np.full((48, 48), 64)
    y[:, 24:] = 65
    c = _chao(y)
    g = Grade.blocos(0, 0, 48, 48)
    X, Z = g.malha()
    q = {"pontos": [[2, 2], [46, 2], [46, 46], [2, 46]], "borda": 0, "topo": {"minecraft:moss_block": 1}, "pe": {"densidade": 1.0, "mistura": {"minecraft:fern": 1}}}
    chao._quebra(c, q, g, X, Z, X, Z, 7)
    musgo = c.topo == c.paleta.index("minecraft:moss_block")
    assert musgo[10:38, 24].all() and not musgo[10:38, 26:40].any() and not musgo[10:38, 10:23].any()      # só a coluna da quina
    assert (c.planta[10:38, 23] > 0).mean() > 0.4 and not (c.planta[10:38, 5:20] > 0).any()                 # só o pé


def test_a_cortina_do_salgueiro_tem_vao_por_onde_se_ve():
    t = Template()
    for x in range(-9, 10):
        for z in range(-9, 10):
            if x * x + z * z <= 81:
                t.set(x, 20, z, arvores._folha("minecraft:oak_leaves"))
    arvores._cortina(t, "minecraft:oak_leaves", 0.55, Rng(5))
    fios = {(x, z) for (x, y, z), s in t.blocks.items() if s.name.endswith("willow_curtain")}
    assert fios and len(fios) < 0.6 * 253
    baixo = {(x, z) for (x, y, z), s in t.blocks.items() if y < 15}
    assert 0 < len(baixo) < 0.5 * 253                                   # cai em cachos, e não como parede


def _terra(alturas):
    o = Obra("barranco")
    for (x, z), g in alturas.items():
        o.chao[x, z] = g
        for y in range(g - 3, g + 1):
            o.terreno[x, y, z] = S("grass_block", snowy=False) if y == g else S("dirt")
    return o


def test_o_buraco_entre_a_parede_e_o_barranco_se_fecha():
    alt = {(x, z): 0 for x in range(-8, 9) for z in range(-8, 9)}
    alt[2, 0] = alt[2, 1] = -3
    o = _terra(alt)
    for z in range(-1, 3):
        o.por(3, 0, z, S("cobblestone"))
    assert encaixe.buracos(o) == 2 and o.g(2, 0) == 0
    assert o.get(2, 0, 0).name == "minecraft:grass_block"                # com a pele do chão do lado
    assert encaixe.buracos(o) == 0


def test_a_escada_do_terreno_nao_para_na_beira_de_um_degrau():
    o = Obra("escada")
    for x in range(-2, 12):
        for z in range(-2, 3):
            o.chao[x, z] = 3 if x <= 1 else 0                            # o chão está a um passo, e logo depois cai
    encaixe.escada_de_terreno(o, 0, 0, "east", 4)
    alt = [max((y for y in range(-1, 6) if o.cheio(x, y, 0)), default=o.chao[x, 0]) for x in range(0, 9)]
    assert all(a - b <= 1 for a, b in zip(alt[1:], alt[2:])), alt


def test_o_galho_cai_no_seco():
    o = Obra("seco")
    o.agua_real = {(x, 0) for x in range(-2, 3)}
    for x in range(-6, 7):
        for z in range(-6, 7):
            o.chao[x, z] = 0
    x, z = nt.seco(o, 0, 0)
    assert (x, z) not in o.agua_real and abs(x) + abs(z) == 1


def test_a_encosta_de_dois_em_dois_nao_mostra_fita_de_terra():
    y = np.full((48, 48), 64)
    y[:, 24:] = 66
    c = _chao(y)
    g = Grade.blocos(0, 0, 48, 48)
    X, Z = g.malha()
    chao._quebra(c, {"pontos": [[2, 2], [46, 2], [46, 46], [2, 46]], "borda": 0, "topo": {"minecraft:grass_block": 1}, "saia": {"minecraft:moss_block": 1}}, g, X, Z, X, Z, 7)
    assert c.muda[20, 24] and (65, "minecraft:moss_block") in [(k, s.name) for k, s in chao.blocos_da_coluna(c, 20, 24)]
    assert not c.saia[20, 25] and not c.saia[20, 23]


def test_a_hera_cai_da_crista_presa_na_parede():
    y = np.full((48, 48), 64)
    y[:, 24:] = 70
    c = _chao(y)
    c.parede = np.where(np.arange(48)[None, :] == 24, 1, 0) * np.ones((48, 1), int)
    c.paredes = [{"nome": "p", "faixas": [{"blocos": {"minecraft:stone": 1}}], "hera": {"quanto": 2.0}}]
    X, Z = Grade.blocos(0, 0, 48, 48).malha()
    chao._hera(c, X, Z, X, Z, 3)
    fios = [[(k, s) for k, s in chao.blocos_da_coluna(c, z, 23) if s.name == "oldstories:ivy"] for z in range(4, 44)]
    assert all(f and max(k for k, _ in f) == 70 and min(k for k, _ in f) >= 65 for f in fios)
    assert len({len(f) for f in fios}) >= 3 and all(dict(s.props)["east"] == "true" and dict(s.props)["west"] == "false" for f in fios for _, s in f)
    assert not c.hera[:, 24].any() and not c.hera[:, :23].any()
