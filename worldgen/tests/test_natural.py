"""A noite, a mata e a régua da natureza (mesa/terreno/luzes.py, mesa/terreno/tortas.py, mesa/natural.py), e o que dá forma à pedra depois da água
(mesa/obra/formacao.py `quebrar_face`, mesa/obra/natureza.py). Os limites são os da vistoria de 2027-01-02."""
import math
from types import SimpleNamespace as N

import numpy as np
import pytest

from mesa import natural
from mesa.obra import formacao, natureza as nt
from mesa.obra.kit import Obra, S
from mesa.terreno import luzes, tortas
from osw.core.seeds import Rng


# ------------------------------------------------------------------ a noite

def campo(n=160, rio=False):
    agua = np.full((n, n), -9999, np.int64)
    if rio:
        agua[60:70] = 62
    return N(y=np.full((n, n), 60, np.int64), agua=agua, molhado=agua > 60, planta=np.zeros((n, n), np.int64), plantas=[""], tem_agua=lambda x, z: bool(agua[z, x] > 60))


def vitrine(**trecho):
    return N(vegetacao={"luzes": {"trechos": [{"id": "r", "linha": [[10, 80], [150, 80]], "escuro": 9, **trecho}]}}, marcas=[], semente=1)


def luzes_de(bl):
    return sorted((x, z, s.name) for (x, y, z), s in bl.items() if s.name.split(":")[1] in ("river_cairn", "shell_lamp", "reed_lantern", "glow_snail", "ground_pitcher"))


def test_a_estrada_no_escuro_ganha_luz_so_onde_falta():
    c, v = campo(), vitrine()
    ((nome, bl),) = luzes.pecas(v, c, [])
    postas = luzes_de(bl)
    linha = luzes.linha_de(v, v.vegetacao["luzes"]["trechos"][0])
    chao = lambda x, z: 60
    assert nome == "luz_r" and luzes.breu(luzes.clareza(linha, chao, []))[0] == len(linha)
    assert luzes.breu(luzes.clareza(linha, chao, luzes.acesas(c, [bl], (0, 0, 160, 160))))[0] <= 9
    assert all(abs(z - 80) >= 2 for _, z, _ in postas)                                       # ninguém põe lanterna no meio da pista
    vaos = np.diff([x for x, _, _ in postas])
    assert len(set(vaos.tolist())) > 2                                                       # não é passo fixo
    acesa = {(x, 62, 78): S("sea_lantern") for x in range(10, 150, 6)}
    assert not luzes.pecas(v, c, [acesa])[0][1]                                              # onde já há luz não entra mais nenhuma


def test_luzes_vizinhas_nunca_sao_a_mesma_peca():
    ((_, bl),) = luzes.pecas(vitrine(tipos={"candeia": 3, "marco": 2, "lanterna_junco": 2}), campo(), [])
    nomes = [n for _, _, n in luzes_de(bl)]
    assert len(nomes) > 4 and all(a != b for a, b in zip(nomes, nomes[1:]))


def test_luzes_acusa_trecho_sem_linha_e_peca_que_nao_existe():
    assert luzes.checar({"luzes": {"trechos": [{"id": "r"}]}})
    assert luzes.checar({"luzes": {"trechos": [{"id": "r", "marca": "a", "tipos": {"sol": 1}}]}})


# ------------------------------------------------------------------ a mata

@pytest.mark.parametrize("jeito", tortas.JEITOS)
def test_a_arvore_diferente_fica_em_pe(jeito):
    sp = {"jeito": jeito, "height": [13, 17], "folhas": {"minecraft:oak_leaves": 1}}
    for k in range(4):
        t = tortas.torta(sp, Rng(7, jeito, k))
        assert t.blocks == tortas.torta(sp, Rng(7, jeito, k)).blocks                         # a semente manda
        pau = {p for p, s in t.blocks.items() if s.name.endswith(("_wood", "_log"))}
        fila, visto = [p for p in pau if p[1] <= 0], set()
        while fila:
            p = fila.pop()
            if p not in visto:
                visto.add(p)
                fila += [q for i in (-1, 0, 1) for j in (-1, 0, 1) for h in (-1, 0, 1) if (q := (p[0] + i, p[1] + j, p[2] + h)) in pau and q not in visto]
        assert len(visto) >= 0.97 * len(pau)
        assert sum(s.name.endswith("_leaves") for s in t.blocks.values()) > 60
        if jeito == "palafita":
            assert sum((x, 2, z) not in t.blocks for x in (-1, 0, 1) for z in (-1, 0, 1)) >= 5      # passa-se por baixo


def test_mistura_conta_silhueta_e_nao_especie():
    a = lambda e, k: N(x=10 * (k % 6), z=10 * (k // 6), especie=e, variante=k)
    velha = [a(("carvalho", "carvalho_jovem", "carvalho", "salgueiro")[k % 4] if k % 8 else "carvalho", k) for k in range(24)]
    jeito = lambda p: p.especie.split("_")[0]
    n, parte, quantas = tortas.mistura(velha, (25, 20), 60, jeito)
    assert n == 24 and parte > natural.IGUAL and quantas == 2
    nova = [a(("carvalho", "vento", "salgueiro", "candelabro")[k % 4], k) for k in range(24)]
    assert tortas.mistura(nova, (25, 20), 60, jeito)[1] <= natural.IGUAL
    assert tortas.mistura([], (0, 0)) == (0, 0.0, 0)


# ------------------------------------------------------------------ a régua

def test_avisos_so_no_que_passou_do_limite():
    bom = dict(fundo={(0, 0): (0.3, 5), (9, 0): (0.2, 4), (18, 0): (0.0, 0)}, quedas=[dict(em=(1, 2), largura=6, altura=12, parede=4)], mata=[((0, 0), 12, 0.5, 5)],
               noite=[("rua", 90, 8, (1, 1), 7)], repete={"shell_lamp": (8, 0.12, (0, 0)), "tied_canoe": (3, 0.5, (0, 0))})
    assert natural.avisos(bom) == []
    ruim = dict(fundo={(0, 0): (0.0, 0), (9, 0): (0.0, 0), (18, 0): (0.3, 3)}, quedas=[dict(em=(1, 2), largura=40, altura=10, parede=40)], mata=[((0, 0), 12, 0.86, 2)],
                noite=[("capital", 90, 41, (1, 1), 13)], repete={"ground_pitcher": (9, 0.4, (0, 0))})
    assert [a.split()[0] for a in natural.avisos(ruim)] == ["FUNDO", "CORTINA", "IGUAL", "BREU", "REPETE"]


def test_assunto_junto_conta_uma_vez():
    c = campo(60)
    b = {(10 + i, 61, 10): S("oldstories:kingdom_barrel") for i in range(3)} | {(40, 61, 40): S("oldstories:kingdom_barrel"), (20, 61, 20): S("stone"), (21, 61, 20): S("oldstories:marsh_tussock")}
    assert {n: len(p) for n, p in natural.assuntos(c, b).items()} == {"kingdom_barrel": 2}


# ------------------------------------------------------------------ a pedra depois da água

def paredao(alto=14, agua=False):
    o = Obra("t")
    for x in range(-2, 32):
        for z in range(-8, 12):
            o.chao[x, z] = 0
    for x in range(30):
        for z in range(-6, 1):
            for y in range(1, alto + 1):
                o.por(x, y, z, S("stone"))
                o.rochedo.add((x, y, z))
    if agua:
        for y in range(1, alto + 1):
            o.por(15, y, 1, S("water", level=8))
    return o


def test_quebrar_face_poe_banca_na_parede_lisa_e_longe_da_agua():
    o = paredao(agua=True)
    n = formacao.quebrar_face(o, lambda x, y, z: S("stone"))
    novas = [p for p in o.b if p[2] == 1 and o.b[p].name == "minecraft:stone"]
    assert n >= len(novas) > 20
    assert all(math.dist((p[0],), (15,)) > 1 for p in novas)
    alturas = {y for _, y, _ in novas}
    assert len(alturas) > 3                                                                  # não é uma fiada só
    baixo = paredao(4)
    assert formacao.quebrar_face(baixo, lambda x, y, z: S("stone")) == 0                     # parede baixa não precisa


def test_pedra_solta_sai_e_o_corpo_fica():
    o = paredao(6)
    for p in ((10, 12, 5), (10, 13, 5)):
        o.por(*p, S("stone"))
        o.rochedo.add(p)
    assert nt.sem_pedra_solta(o) == 2 and o.cheio(3, 3, 0) and not o.cheio(10, 12, 5)


def test_cabe_tufo_pede_o_espaco_que_o_desenho_ocupa():
    o = Obra("t")
    assert nt.cabe_tufo(o, "broto", 0, 1, 0)
    o.por(1, 1, 0, S("stone"))
    assert not nt.cabe_tufo(o, "broto", 0, 1, 0) and nt.cabe_tufo(o, "moita", 0, 1, 0)


def test_o_sorteio_da_mata_lembra_do_que_ja_plantou():
    """Três quintos de carvalho na ficha: em volta de ponto nenhum o carvalho passa muito disso, e a mata continua sendo de carvalho."""
    from mesa.terreno import arvores
    carvalho = {"gerador": "galhada", "log": "minecraft:oak_log", "leaves": "minecraft:oak_leaves", "height": 7, "trunk": 1, "root_length": 3, "distancia": 5, "variantes": 2}
    sps = {"a": carvalho, "b": {**carvalho, "height": 9}, "c": {**carvalho, "log": "minecraft:birch_log", "leaves": "minecraft:birch_leaves"},
           "d": {**carvalho, "cortina": 0.3}}
    assert arvores.silhueta(sps["a"]) == arvores.silhueta(sps["b"]) and len({arvores.silhueta(s) for s in sps.values()}) == 3
    n = 400
    chao = N(y=np.full((n, n), 60, np.int64), agua=np.full((n, n), -9999, np.int64), molhado=np.zeros((n, n), bool), ingreme=np.zeros((n, n), bool), tipos=["relva"],
             tipo=np.zeros((n, n), np.int64), dist_agua=np.full((n, n), 99, np.int64), sem_arvore=None)
    veg = {"arvores": {"especies": sps, "bosques": [{"id": "m", "especies": [["a", 2], ["b", 1], ["c", 1], ["d", 1]], "espaco": 10, "densidade": 0.9,
                                                     "pontos": [[50, 50], [350, 50], [350, 350], [50, 350]]}]}}
    ps = arvores.plantar(chao, veg, "t").plantadas
    partes = [tortas.mistura(ps, (x, z), 48, lambda a: arvores.silhueta(sps[a.especie]))[1] for x in range(90, 320, 32) for z in range(90, 320, 32)]
    todas = sum(p.especie in "ab" for p in ps) / len(ps)
    assert len(ps) > 400 and 0.5 < todas < 0.68 and max(partes) <= natural.IGUAL


def test_terra_de_alicerce_vira_pedra_e_talude_fica():
    o = Obra("t")
    for x in range(-6, 7):
        for z in range(-6, 7):
            o.terreno[x, 0, z] = S("grass_block")
            o.chao[x, z] = 0
    for p in ((0, 1, 0), (0, 2, 0)):                          # um pilar de terra no gramado
        o.por(*p, S("dirt"))
    for z in range(-3, 4):                                    # e um degrau de talude, encostado no barranco de trás
        o.por(4, 1, z, S("grass_block"))
        o.por(5, 1, z, S("dirt"))
        o.por(5, 2, z, S("grass_block"))
    formacao.sem_terra_nua(o, lambda x, y, z: S("tuff"))
    assert o.b[0, 1, 0].name == "minecraft:tuff" and "dirt" not in o.b[0, 2, 0].name
    assert o.b[4, 1, 0].name == "minecraft:grass_block"


def test_tronco_tombado_nao_fica_com_a_ponta_no_ar():
    """Um barranco de cinco blocos a leste: o molde que deitaria a ponta por cima dele vira para outro lado."""
    from mesa.terreno import arvores
    from osw.build.template import Template
    from osw.core.seeds import Rng
    t = Template()
    for x in range(0, 9):
        t.set(x, 0 if x in (0, 8) else 1, 0, S("oak_log", axis="x"))
    n = 200
    y = np.full((n, n), 60, np.int64)
    y[:, 100:] = 55
    chao = N(y=y, agua=np.full((n, n), -9999, np.int64), molhado=np.zeros((n, n), bool), ingreme=np.zeros((n, n), bool), tipos=["relva"],
             tipo=np.zeros((n, n), np.int64), dist_agua=np.full((n, n), 99, np.int64), sem_arvore=None)
    p = arvores._Plantio(chao, {"tronco": {"distancia": 1}}, 7)
    p.var["tronco"] = p.out.variantes["tronco"] = [arvores._girar(t, k) for k in range(4)]
    vira = [p.no_ar("tronco", k, 95, 100, 60) for k in range(4)]
    assert sorted(vira) == [0, 0, 0, 5]
    for i in range(12):
        assert p.plantar(95, 60 + 6 * i, "tronco", "g", Rng(i))
    assert all(p.no_ar("tronco", a.variante, a.x, a.z, a.y) <= 1 for a in p.out.plantadas)
