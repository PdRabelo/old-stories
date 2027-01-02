"""A água que tem forma (mesa/obra/cascata.py, mesa/terreno/queda.py, mesa/terreno/fundo.py) e a rocha de onde ela cai (mesa/obra/formacao.py).
Os números são os da vistoria de 2027-01-02: a cortina de 40 por 10 que o usuário reprovou, e o leito vazio fora do barco."""
import math
from types import SimpleNamespace as N

import numpy as np
import pytest

from mesa.obra import cascata
from mesa.obra.formacao import Massa
from mesa.obra.kit import Obra, S
from mesa.terreno import agua as ag, fundo, guarda, queda
from mesa.terreno.campo import Grade


# ------------------------------------------------------------------ medir

def cortina(larg, alto, recuo=lambda x: 0):
    """Água caindo `alto` blocos numa frente de `larg`, cada coluna com o seu recuo."""
    return {(x, y, recuo(x)): S("water", level=8) for x in range(larg) for y in range(alto)}


def test_medir_quedas_ve_a_cortina():
    (q,) = cascata.medir_quedas(cortina(12, 10))
    assert (q["largura"], q["altura"], q["parede"]) == (12, 10, 12)
    (q,) = cascata.medir_quedas(cortina(12, 10, lambda x: (x // 3) % 2))
    assert q["parede"] == 3                                                                  # a boca quebrada já não é parede
    assert cascata.medir_quedas(cortina(3, 2)) == []                                         # degrau de dois não é queda


# ------------------------------------------------------------------ a queda do relevo

def rio_que_cai(alt, meia=10.0, n=120):
    """Um planalto que despenca `alt` blocos no meio, com o rio atravessando."""
    g = Grade.blocos(0, 0, 90, n)
    X, Z = g.malha()
    h = np.where(Z < n / 2, 80.0 + alt, 80.0)
    ctx = N(nivel_do_mar=63, semente=lambda item, chave="": abs(hash_(f"{item.get('id')}{chave}")))
    item = {"id": "r", "pontos": [[45, 2], [45, n - 2]], "trechos": [{"de": 0, "largura": meia * 2, "profundidade": 2}], "meandro": 0, "sinuosidade": 0.0}
    return h, g, item, ctx


def hash_(t):
    import zlib
    return zlib.crc32(t.encode()) & 0x7FFFFFFF


def montar(alt, meia, com_lances, monkeypatch):
    h, g, item, ctx = rio_que_cai(alt, meia)
    if not com_lances:
        monkeypatch.setattr(queda, "lances", lambda *a, **k: False)
    a, h = ag.aplicar(h, g, {"rios": [item]}, ctx)
    gy = (np.ceil(h - 0.5) - 1).astype(np.int64)
    nv = np.where(np.isfinite(a.nivel), a.nivel, -9999).astype(np.int64)
    c = N(y=gy, agua=nv, molhado=nv > gy)
    return a, h, c


@pytest.mark.parametrize("alt", [5, 10, 24])
def test_a_queda_larga_vira_bracos_e_lances(alt, monkeypatch):
    a, h, c = montar(alt, 11.0, True, monkeypatch)
    q = max(queda.medir(c, a), key=lambda k: k["altura"])
    with monkeypatch.context() as m:
        lisa = max(queda.medir(montar(alt, 11.0, False, m)[2], montar(alt, 11.0, False, m)[0]), key=lambda k: k["altura"])
    assert q["niveis"] > lisa["niveis"]
    assert q["reta"] <= 7 and q["reta"] < lisa["reta"]
    cai = queda._quedas(c, 1, 1, 89, 119)
    assert len(cai) >= 6                                                                     # e a água continua caindo
    assert ag.Agua and not [s for s in __import__("mesa.terreno.regras_agua", fromlist=["bocas"]).bocas(h, a) if "tapada" in s]


def test_o_poco_recebe_a_agua_e_nada_vaza(monkeypatch):
    _, h, c = montar(12, 10.0, True, monkeypatch)
    top = np.where(c.molhado, c.agua, -9999)
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        viz = np.roll(top, (dz, dx), (0, 1))
        seco = ~c.molhado & (viz > -9999)
        seco[0], seco[-1], seco[:, 0], seco[:, -1] = False, False, False, False
        assert not (seco & (c.y < viz)).any()                                                # toda margem segura a água que encosta nela


def test_a_trepadeira_desce_da_quina_e_some_longe_da_agua():
    """Um paredão de dez com a água caindo no meio: há fio perto dela, todo ele encostado na rocha, e nenhum além do respingo."""
    n = 90
    y = np.full((n, n), 50, np.int64)
    y[:40] = 60
    agua = np.full((n, n), -9999, np.int64)
    c = N(y=y, agua=agua)
    o = Obra("queda")
    cai = {(x, 40): (51, 60) for x in range(43, 47)}
    queda._pendurar(o, c, agua > y, cai, 18)
    fios = [p for p, s in o.b.items() if s.name == "minecraft:vine"]
    assert len(fios) > 30 and all(z == 40 and 51 <= h <= 60 for _, h, z in fios)
    assert max(abs(x - 45) for x, _, _ in fios) <= 20 and not {(x, z) for x, _, z in fios} & set(cai)


# ------------------------------------------------------------------ o fundo

def leito(n=60, fundura=6):
    y = np.full((n, n), 60 - fundura, np.int64)
    agua = np.full((n, n), 60, np.int64)
    return N(y=y, agua=agua, molhado=np.ones((n, n), bool), planta=np.zeros((n, n), np.int64))


def test_fundo_enche_o_leito_e_respeita_o_que_ja_esta_la():
    c = leito()
    casco = {(x, 55, z): S("spruce_planks") for x in range(20, 28) for z in range(20, 28)}
    v = N(vegetacao={"fundo": {"trechos": [{"id": "r", "caixa": [0, 0, 60, 60], "passo": 9}]}}, semente=1)
    ((nome, bl),) = fundo.pecas(v, c, [casco])
    assert nome == "fundo_r" and bl
    assert not {(x, z) for x, _, z in bl} & {(x, z) for x, _, z in casco}
    assert max(y for _, y, _ in bl) <= 59                                                    # ninguém bate a cabeça
    m = fundo.medir(bl, lambda x, z: (54, 60), (0, 0, 60, 60))
    cheias = [f for f, _ in m.values() if f > 0.1]
    assert len(cheias) > 0.4 * len(m)
    assert not [f for f, _ in fundo.medir({(x, 55, z): S("kelp") for x in range(60) for z in range(60)}, lambda x, z: (54, 60), (0, 0, 60, 60)).values() if f]


def test_o_raso_tem_o_seu_canteiro_e_respeita_o_junco_da_margem():
    """Água de um ou dois blocos: nada de matacão, e a coluna em que o chão já pôs junco fica como está."""
    c = leito(fundura=2)
    c.y[:, 30:] = 59                                                                         # metade com um bloco só
    c.planta[:, :8] = 1
    v = N(vegetacao={"fundo": {"trechos": [{"id": "r", "caixa": [0, 0, 60, 60], "passo": 8}]}}, semente=1)
    ((_, bl),) = fundo.pecas(v, c, [])
    nomes = {s.name.split(":")[1] for (x, y, z), s in bl.items() if y > c.y[z, x]}
    assert nomes <= {"seagrass", "river_clam", "river_reed"} and len(nomes) == 3
    assert not [p for p, s in bl.items() if s.name.endswith("river_clam") and (p[0], p[1] - 1, p[2]) in bl and bl[p[0], p[1] - 1, p[2]].name.endswith("river_clam")]
    assert min(x for x, _, _ in bl) >= 8 and len({(x, z) for x, _, z in bl}) > 300


def test_fundo_acusa_o_tipo_que_nao_existe():
    assert fundo.checar({"fundo": {"trechos": [{"id": "r", "caixa": [0, 0, 1, 1], "pesos": {"sereia": 1}}]}})
    assert not fundo.checar({"fundo": {"trechos": [{"id": "r", "caixa": [0, 0, 1, 1], "pesos": {"recife": 1}}]}})


# ------------------------------------------------------------------ a rocha

def test_formacao_tem_vao_e_nao_deixa_pedra_no_ar():
    o = Obra("t")
    for x in range(-24, 25):
        for z in range(-12, 13):
            o.chao[x, z] = 0
    m = Massa(o, (-24, 24), (0, 30), (-12, 12))
    m.monte((-14, 0), [(0, 6), (22, 4)]).monte((14, 0), [(0, 6), (18, 4)]).arco((-14, 14, 0), (14, 12, 0), 8, 2.2)
    m.camadas().aspero()
    m.assentar(lambda x, y, z: S("stone"))
    assert not o.cheio(0, 2, 0) and any(o.cheio(0, y, 0) for y in range(12, 28))             # passa-se por baixo, e há pedra em cima
    cheias = {p for p in o.b if o.cheio(*p)}
    fila, visto = [p for p in cheias if p[1] <= 1], set()
    while fila:
        p = fila.pop()
        if p in visto:
            continue
        visto.add(p)
        fila += [q for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)) if (q := tuple(a + b for a, b in zip(p, d))) in cheias and q not in visto]
    assert visto == cheias


# ------------------------------------------------------------------ a guarda

def test_guarda_devolve_igual_e_so_com_a_mesma_chave(tmp_path, monkeypatch):
    monkeypatch.setattr(guarda, "PASTA", tmp_path)
    monkeypatch.delenv("MESA_SEM_CACHE", raising=False)
    v = {"a": np.arange(9000, dtype=np.int64).reshape(90, 100) % 300, "b": [1, "x"]}
    k = guarda.resumo(v)
    guarda.guardar("t", k, v, extra=[3])
    r = guarda.buscar("t", k)
    assert r["a"].dtype == np.int64 and (r["a"] == v["a"]).all() and r["b"] == v["b"]
    assert guarda.buscar("t", "outra") is None
    assert guarda.buscar("t", k, vale=lambda e: e != [3]) is None
    v["a"][50, 50] += 1
    assert guarda.resumo(v) != k                                                             # um bloco diferente no meio do mapa já é outra chave


def test_acender_so_poe_luz_onde_a_agua_cobre():
    """Uma parede de doze com a queda na frente: a luz entra na pedra de trás, e nenhuma fica à mostra no ar."""
    o = Obra("queda")
    for x in range(-6, 7):
        for z in range(-6, 7):
            o.terreno[x, 0, z] = S("stone")
            o.chao[x, z] = 0
    for x in range(-3, 4):
        for y in range(1, 15):
            for z in (-2, -1):
                o.por(x, y, z, S("stone"))
                o.rochedo.add((x, y, z))
    for x in (-1, 0, 1):
        for y in range(1, 14):
            o.por(x, y, 0, S("water", level=8))
    n = cascata.acender(o, 4)
    luz = [p for p, s in o.b.items() if "froglight" in s.name]
    assert n == len(luz) >= 2 and all(o.b[x, y, z + 1].name == "minecraft:water" for x, y, z in luz)


def test_braco_de_queda_represado_nao_serve():
    """A água de cima que para num barranco não cai: o desenho da boca é medido e refeito (2027-01-02)."""
    from mesa.terreno import queda
    nv = np.full((6, 8), 10.0)
    nv[3:] = 4.0
    hs = np.where(nv == 10.0, 9.0, 3.0)
    meu = np.ones(nv.shape, bool)
    esq, dir_ = np.zeros(nv.shape, bool), np.zeros(nv.shape, bool)
    esq[:, :4], dir_[:, 4:] = True, True
    assert queda._sai(hs, nv, meu, 10, [esq, dir_])[:2] == (True, True)
    hs[3, 4:], nv[3, 4:] = 11.0, -np.inf                       # a rocha fecha a frente do braço da direita
    assert queda._sai(hs, nv, meu, 10, [esq, dir_])[1] is False
