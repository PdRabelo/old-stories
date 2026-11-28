"""E3 sessão 2 do projeto Mesa: chão por área, árvores e olho de região (docs/MESA_TERRENO.md, seção 4)."""

import math

import numpy as np
import pytest

from mesa.__main__ import VITRINES
from mesa.dados import carregar
from mesa.terreno import arvores, chao, regiao


def test_branco_estavel_por_coluna():
    X, Z = np.meshgrid(np.arange(-50, 50), np.arange(10, 60))
    a = chao.branco(X, Z, 7)
    assert ((a >= 0) & (a < 1)).all()
    # o mesmo bloco dá o mesmo valor, qualquer que seja a grade em volta
    assert chao.branco(np.array([3]), np.array([20]), 7)[0] == a[10, 53]
    assert abs(a.mean() - 0.5) < 0.03


def test_misturar_segue_os_pesos():
    X, Z = np.meshgrid(np.arange(400.0), np.arange(400.0))
    k, nomes = chao.misturar(X, Z, {"a": 3, "b": 1}, 11, 12.0, 0.3)
    frac = (k == nomes.index("a")).mean()
    assert 0.6 < frac < 0.9


def test_checar_vegetacao():
    veg = {"chao": {"padrao": "nada", "tipos": {"campo": {"topo": {"minecraft:grass_block": 1}}},
                    "areas": [{"id": "x", "tipo": "campo"}]},
           "arvores": {"especies": {"pinheiro": {"gerador": "abeto"}},
                       "bosques": [{"id": "b", "especies": [["carvalho", 1]]}]}}
    e = chao.checar(veg) + arvores.checar(veg)
    assert any("padrao" in x for x in e)
    assert any("pontos" in x for x in e)
    assert any("abeto" in x for x in e)
    assert any("carvalho" in x for x in e)


@pytest.mark.parametrize("ger", ["carvalho", "betula", "macieira", "salgueiro", "galhada"])
def test_geradores_de_arvore(ger):
    from osw.core.seeds import Rng
    sp = {"gerador": ger, "tronco": "minecraft:oak_log", "folha": "minecraft:oak_leaves",
          "flor": "minecraft:flowering_azalea_leaves",
          "log": "minecraft:oak_log", "leaves": "minecraft:oak_leaves", "height": [10, 14], "trunk": [1, 1],
          "root_length": 4, "choro": 0.4}
    for i in range(6):
        t = arvores._gerar(sp, Rng("teste", ger, i))
        assert t.get(0, 0, 0).name == "minecraft:oak_log", "o tronco nasce na coluna (0, *, 0)"
        assert t.get(0, -arvores.RAIZ, 0) is not None, "o tronco desce no chão"
        folhas = [s for s in t.blocks.values() if "leaves" in s.name]
        assert folhas and all(s.get("persistent") == "true" for s in folhas), "folha não seca"
        assert all(s.name != "minecraft:air" for s in t.blocks.values())


def test_pintor_o_da_frente_fica(tmp_path):
    """Dois blocos lado a lado: no px em que o sprite de trás e o da frente se sobrepõem, fica o da frente,
    mesmo quando o de trás é desenhado numa passada (px do sprite) posterior."""
    cena = regiao._Cena()
    tras, frente = cena.sprite("t"), cena.sprite("f")
    cena.add([0], [0], [0], tras)
    cena.add([1], [0], [0], frente)      # x + 1: à frente (mais perto da câmera a sudeste)
    n = 2
    cor = np.zeros((n, regiao.SH, regiao.SW, 3), np.uint8)
    cor[0] = (255, 0, 0)
    cor[1] = (0, 0, 255)
    alfa = np.ones((n, regiao.SH, regiao.SW), bool)
    at = regiao.Atlas(cena.estados, cor, alfa)
    W, H, (du, dv) = regiao.desenhar(cena, at, tmp_path)
    from PIL import Image
    img = np.asarray(Image.open(tmp_path / "0" / "0_0.jpg")).astype(int)
    # o sprite da frente começa A px à direita e B px abaixo: o canto dele tem que ser azul
    u, v = du + regiao.A * 1 - regiao.A + 2, dv + regiao.B * 1 - regiao.C + 2
    r, g, b = img[v, u]
    assert b > 150 and r < 100


# ------------------------------------------------------------------ a Campina

@pytest.fixture(scope="module")
def vestida():
    from mesa.terreno.montar import montar, vestir
    t = montar(carregar(VITRINES / "campina"))
    c, a = vestir(t)
    return t, c, a


def test_chao_respeita_agua_e_encosta(vestida):
    t, c, a = vestida
    nomes = np.array(c.plantas, dtype=object)[c.planta]
    vit = nomes == chao.VITORIA
    assert not (c.molhado & (c.planta > 0) & ~vit).any(), "planta de terra na água"
    assert c.molhado[vit].all(), "vitória-régia fora da água"
    assert not (c.ingreme & (c.planta > 0) & ~vit).any(), "planta na encosta de pedra"
    # a peça de chão nunca troca o topo de encosta nem de coluna com água
    muda_topo = (c.topo != c.padrao) & ~c.ingreme & ~c.molhado
    assert not (muda_topo & (c.molhado | c.ingreme)).any()
    # cana sempre encostada na água
    cana = np.argwhere(nomes == chao.CANA)
    for i, j in cana[:: max(1, len(cana) // 300)]:
        assert any(c.agua[i + di, j + dj] >= c.y[i, j] for di, dj in ((0, 1), (0, -1), (1, 0), (-1, 0)))


def test_praia_em_resolucao_de_bloco(vestida):
    t, c, a = vestida
    areia = np.array(c.paleta, dtype=object)[c.topo] == "minecraft:sand"
    praia = c.tipo == c.tipos.index("praia")
    assert praia.sum() > 5000
    assert (c.y[praia] <= t.ctx.nivel_do_mar - 1 + 3).all(), "praia só perto do nível do mar"
    assert areia[praia].mean() > 0.8


def test_arvores_em_chao_bom(vestida):
    t, c, a = vestida
    assert len(a.plantadas) > 1000
    marco = [p for p in a.plantadas if p.grupo == "carvalho_do_marco"]
    assert len(marco) == 1
    praia = c.tipos.index("praia")
    for p in a.plantadas:
        assert not c.molhado[p.z, p.x] and not c.ingreme[p.z, p.x] and c.tipo[p.z, p.x] != praia
    sps = arvores.especies(carregar(VITRINES / "campina").vegetacao)
    pts = np.array([(p.x, p.z) for p in a.plantadas], float)
    dist = np.array([float(sps[p.especie].get("distancia", 3)) for p in a.plantadas])
    for k in range(0, len(pts), 7):        # amostra: ninguém mais perto que a distância de qualquer um dos dois
        d = np.hypot(*(pts - pts[k]).T)
        d[k] = 1e9
        assert (d >= np.minimum(dist, dist[k]) - 1e-6).all()


def test_pecas_sem_ar_e_no_lugar(vestida):
    t, c, a = vestida
    from mesa.terreno.pacote import mundo
    w = mundo(t, (c, a))
    pc = [p for p in w.items.pieces if "/chao/" in p.id]
    pa = [p for p in w.items.pieces if "/arvore/" in p.id]
    assert pc and len(pa) == len(a.plantadas)
    assert all(p.template in w.templates for p in w.items.pieces)
    assert not any(p.reserve for p in pc + pa)
    # uma coluna qualquer que muda: o bloco da peça cai no y do chão do jogo
    i, j = np.argwhere(c.muda & (c.topo != c.padrao) & ~c.molhado & ~c.ingreme)[0]
    blocos = chao.blocos_da_coluna(c, i, j)
    assert blocos[0][0] == c.y[i, j]
    assert all(s.name != "minecraft:air" for _, s in blocos)


def test_galhada_nasce_rente_ao_chao():
    """A camada do chão do gerador do osw fica em y = -1: nada do tronco flutua (sessão 3)."""
    from osw.core.seeds import Rng
    sp = {"gerador": "galhada", "log": "minecraft:oak_log", "leaves": "minecraft:oak_leaves",
          "height": [12, 16], "trunk": [1, 2], "roots": [3, 5], "root_length": 5}
    for i in range(5):
        t = arvores._gerar(sp, Rng("rente", i))
        assert t.get(0, -1, 0) is not None and t.get(0, 0, 0) is not None
        # raiz em aleta: a tora mais baixa acima do chão encosta no chão (nada solto no ar em y >= 0 sem apoio)
        for (x, y, z), st in t.blocks.items():
            if st.name.endswith("_log") and y == 0:
                assert t.get(x, -1, z) is not None, "raiz flutuando"


def test_agua_nao_derrama_nem_faz_degrau_no_lago(vestida):
    """Sessão 3: o rio em estirões, o rio no nível do lago e o dique. A água do pacote quase nunca encosta em
    chão seco mais baixo que ela (sobram só as emendas de corredeira), e cada lago tem um nível só."""
    t, c, a = vestida
    from mesa.terreno.campo import Grade, dentro
    top, y = c.agua, c.y
    tem = top > y
    vaza = np.zeros_like(tem)
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        yt, tt = np.roll(y, (dz, dx), (0, 1)), np.roll(top, (dz, dx), (0, 1))
        vaza |= tem & (yt < top) & ~(tt > yt)
    vaza[:2], vaza[-2:], vaza[:, :2], vaza[:, -2:] = False, False, False, False
    assert vaza.sum() < 60, f"{vaza.sum()} colunas de água encostam em chão seco mais baixo"
    g = Grade.blocos(0, 0, *c.y.shape[::-1])
    for lg in t.agua.lagos:
        m = dentro(g, lg["contorno"]) & tem & (top >= t.ctx.nivel_do_mar)
        assert set(np.unique(top[m]).tolist()) <= {lg["nivel"], lg["nivel"] - 1}, lg["id"]
    for r in t.agua.rios:
        assert len(np.unique(r.nivel)) < len(r.nivel) / 15, f"{r.id}: degraus demais"
