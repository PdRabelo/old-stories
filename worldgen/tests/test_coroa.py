"""A coroa em camadas (mesa/obra/coroa.py), a água que corre (mesa/obra/agua.py) e a obra assentada no morro natural (mesa/encravar.py)."""

import math

import numpy as np
import pytest

from mesa import encravar as en
from mesa.obra import agua
from mesa.obra.coroa import RampaEmVolta, aparece, carimbar, dentes, perfil, queda, torreao
from mesa.obra.inspetor import inspecionar
from mesa.obra.kit import Obra, S
from mesa.obra.porte import Tambor, chanfrar, vestir
from osw.build.template import State

AGUA = State("minecraft:water", (("level", "0"),))


# ------------------------------------------------------------------ a coroa

def test_perfil_passa_pelos_pontos_sem_barriga():
    f = perfil((0, 10), (4, 12), (8, 12), (20, 1))
    assert [f(t) for t in (0, 4, 8, 20)] == [10, 12, 12, 1] and f(-3) == 10 and f(99) == 1
    vals = [f(8 + k / 4) for k in range(49)]
    assert vals == sorted(vals, reverse=True) and max(f(k / 8) for k in range(160)) <= 12


def test_torreao_troca_de_corpo_e_nao_deixa_buraco():
    o = Obra("teste")
    topo = torreao(o, 0, 0, 0, 3.4, [dict(tipo="fuste", h=5, fam="stone_brick"), dict(tipo="anel", h=1, mais=1, fam="stone_brick", labio="waxed_cut_copper"),
                                     dict(tipo="cupula", h=7, raio=4, fam="deepslate_tile", curva=[(0, 1), (0.5, 0.7), (1, 0.1)]), dict(tipo="agulha", h=3, fam="waxed_cut_copper")])
    por_y = {y: {p for p in o.b if p[1] == y} for y in range(topo)}
    assert all(por_y.values()), "há um andar vazio no meio do torreão"
    assert max(math.hypot(x, z) for x, _, z in por_y[5]) > max(math.hypot(x, z) for x, _, z in por_y[2])      # o anel avança


def test_chanfrar_nao_inventa_escada_de_vidro():
    o, T = Obra("teste"), Tambor(0, 0, 8, 6)
    relevo = lambda v, y: 0.0 if y < 4 else 1.5 if y < 7 else None
    for fam, tem in (("light_blue_stained_glass", False), ("stone_brick", True)):
        o = Obra("teste")
        postos = vestir(o, T, T.colunas(11), 0, 8, relevo, lambda v, y, r: fam, oco=3)
        chanfrar(o, postos, cima=False)
        assert any(s.name.endswith("_stairs") for s in o.b.values()) is tem


def test_dentes_cobrem_a_volta_toda():
    o = Obra("teste")
    for x in range(-12, 13):
        for z in range(-12, 13):
            if math.hypot(x, z) < 12:
                o.por(x, 0, z, S("stone"))
    dentes(o, 0, 0, 10, 1, 4, lambda x, y, z, f: o.por(x, y, z, S("quartz_block")))
    giros = sorted(math.degrees(math.atan2(z, x)) % 360 for x, y, z in o.b if y == 1)
    assert len(giros) >= 12 and max(b - a for a, b in zip(giros, giros[1:] + [giros[0] + 360])) < 40


def test_rampa_em_volta_sobe_sem_degrau_alto():
    o, T = Obra("teste"), Tambor(0, 0, 12, 8)
    r = RampaEmVolta(T, 13, 16, 17.5, 0, 12, 90, 330)
    r.erguer(o, "stone_brick", "stone_brick", "waxed_cut_copper")
    alt = {(x, z): r.alturas(x, z)[0] for x, z, d in r.colunas() if r.alturas(x, z) and d <= 16}
    assert min(alt.values()) < 1 and max(alt.values()) > 11
    degraus = [abs(h - alt[c]) for (x, z), h in alt.items() for c in ((x + 1, z), (x, z + 1)) if c in alt and abs(h - alt[c]) < 6]
    assert max(degraus) <= 1
    assert {(x, math.ceil(h), z) for (x, z), h in alt.items()} <= o.passeio          # senão o inspetor toma a pista por telhado


def test_carimbar_gira_a_peca_para_os_quatro_lados():
    peca, o = Obra("peca"), Obra("teste")
    peca.por(0, 0, 5, S("oak_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
    for rot in (0, 90, 180, 270):
        carimbar(o, peca, rot)
    assert {p: s.get("facing") for p, s in o.b.items()} == {(0, 0, 5): "north", (-5, 0, 0): "east", (0, 0, -5): "south", (5, 0, 0): "west"}


def test_aparece_conta_so_o_que_se_ve():
    fogo = {(x, 10, z): S("magma_block") for x in range(-1, 2) for z in range(-1, 2)}
    assert aparece(fogo, (0.5, 1, 20), {"magma_block"}) > 0
    bandeja = {**fogo, **{(x, 9, z): S("stone") for x in range(-4, 5) for z in range(-4, 5)}, **{(x, y, 4): S("stone") for x in range(-6, 7) for y in (10, 11)}}
    assert aparece(bandeja, (0.5, 1, 20), {"magma_block"}) == 0                      # quem está ao pé só vê a bandeja
    assert aparece(bandeja, (0.5, 30, 20), {"magma_block"}) == 9


# ------------------------------------------------------------------ a água

def piso(raio, y=0, nome="stone"):
    return {(x, y, z): S(nome) for x in range(-raio, raio + 1) for z in range(-raio, raio + 1)}


def test_fonte_no_chao_plano_faz_o_losango_do_jogo():
    m = agua.correr({**piso(12), (0, 1, 0): AGUA})
    assert {p for p in m} == {(x, 1, z) for x in range(-7, 8) for z in range(-7, 8) if abs(x) + abs(z) <= 7}
    assert all(int(m[x, 1, z].get("level")) == abs(x) + abs(z) for x, _, z in m)


def test_agua_procura_o_buraco():
    b = {**piso(12), (0, 1, 0): AGUA}
    del b[3, 0, 0]
    m = agua.correr(b)
    assert (3, 0, 0) in m and (-1, 1, 0) not in m and (0, 1, 1) not in m             # a três passos da queda, ela só vai para lá


def test_laje_ao_lado_de_duas_fontes_enche_e_vaza():
    """O acidente da abadia: a mureta de dentro da bacia era de laje."""
    def bacia(mureta):
        b = piso(9)
        for x in range(-9, 10):
            for z in range(-9, 10):
                r = max(abs(x), abs(z))
                if r in (3, 4, 9):
                    b[x, 1, z] = AGUA if r == 4 else mureta if r == 3 else S("stone")
                elif 4 < r < 9:
                    b[x, 1, z] = AGUA
        return b
    laje = bacia(S("stone_slab", type="bottom", waterlogged=False))
    m = agua.correr(laje)
    assert (0, 1, 0) in m and m[3, 1, 0].get("waterlogged") == "true"
    assert len(agua.no_piso(laje, m)[0]) >= 9
    assert (0, 1, 0) not in agua.correr(bacia(S("stone")))


def test_coluna_de_queda_fica_de_pe_e_coluna_de_fonte_espalha():
    o = Obra("teste")
    for p, s in piso(8).items():
        o.por(*p, s)
    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        o.por(i, 12, j, S("stone"))                                                  # a boca que segura a fonte
        o.por(i, 1, j, S("stone"))                                                   # e o tanque que recebe
    o.por(0, 12, 0, AGUA)
    queda(o, 0, 0, 11, 2)
    o.por(0, 1, 0, AGUA)
    assert agua.escapou(o.b, agua.correr(o.b)) == []
    fontes = {**o.b, **{(0, y, 0): AGUA for y in range(2, 12)}}
    assert sum(map(len, agua.escapou(fontes, agua.correr(fontes)))) > 40


def test_assentar_deixa_a_agua_do_jogo_e_o_inspetor_acusa_o_piso():
    o = Obra("teste")
    for p, s in piso(9).items():
        o.por(*p, s)
    o.por(0, 1, 0, AGUA)
    assert agua.assentar(o) == 112 and agua.assentar(o) == 0
    assert [a.chave.split(":")[0] for a in inspecionar(o).avisos if a.grupo == "agua"] == ["escorre"]


def test_a_agua_leva_a_peca_sem_corpo_do_mod_e_a_casa_nao():
    """O capim de brejo da forja parecia parede para a conta, e no jogo a água o arrancava e vazava: 8 blocos fora do lugar na beira do lago."""
    from mesa.obra.kit import papel
    for peca, leva in ((papel("moita", face="floor", facing="north"), True), (S("stone"), False)):
        o = Obra("teste")
        for p, s in piso(8).items():
            o.por(*p, s)
        o.por(0, 1, 0, AGUA)
        o.por(1, 1, 0, peca)
        assert ((1, 1, 0) in agua.correr(o.b)) is leva


def test_cavar_abre_o_rego_ate_o_lago():
    o = Obra("teste")
    for x in range(-6, 7):
        for z in range(-6, 7):
            for y in range(-4, 1):
                o.por(x, y, z, S("stone"))
    for x in range(-6, 0):
        for z in range(-6, 7):
            for y in (-1, 0):
                o.ar(x, y, z)
            o.por(x, -2, z, AGUA)                                                     # o lago, dois abaixo da margem
    o.por(2, 1, 0, AGUA)
    espalha = len(agua.no_piso(o.b, agua.correr(o.b, o.terreno), o.terreno))
    assert espalha and agua.cavar(o, -2) > 0
    assert not [p for poca in agua.no_piso(o.b, agua.correr(o.b, o.terreno), o.terreno) for p in poca if p[1] > -1]


def test_agua_sem_beira_nao_trava():
    with pytest.raises(ValueError, match="não para"):
        agua.correr({(0, 0, 0): AGUA, **{(x, -60, z): S("stone") for x in range(-9, 10) for z in range(-9, 10)}}, teto=50)


# ------------------------------------------------------------------ encravar

def natural(n=121, f=lambda x, z: 70):
    topo = np.array([[f(x - 60, z - 60) for x in range(n)] for z in range(n)])
    grama = State("minecraft:grass_block", (("snowy", "false"),))
    return en.Natural(-60, -60, topo, {(x - 60, z - 60): grama for x in range(n) for z in range(n)}, {(20, 0): [71]})


def casa():
    o = Obra("teste")
    o.campo = 0
    for x in range(-5, 6):
        for z in range(-5, 6):
            o.por(x, 0, z, S("stone"))
            o.por(x, 1, z, S("bricks"))
    return o


def test_encravar_leva_o_chao_ao_morro_sem_corte():
    """O morro está seis blocos acima da obra de um lado e seis abaixo do outro: entre um e outro, nenhum degrau de mais de um bloco."""
    nat = natural(f=lambda x, z: 70 + round(x / 10))
    b = en.encravar(casa(), nat, (0, 0), 70, 20)
    topo = {(x, z): nat.em(x, z) for x in range(-45, 46) for z in range(-45, 46)}
    for (x, y, z), s in b.items():
        if (x, z) in topo and s != en.AR and "bricks" not in s.name:
            topo[x, z] = y if y > topo[x, z] or b.get((x, topo[x, z], z)) == en.AR else topo[x, z]
    assert all(abs(h - topo[x + 1, z]) <= 1 for (x, z), h in topo.items() if (x + 1, z) in topo)
    assert (40, 74, 0) not in b                                                      # fora da faixa o morro fica como nasceu


def test_encravar_nao_deixa_cova_na_faixa():
    """Dois chãos ruidosos: a faixa entre eles não fica com coluna funda nem calombo de uma só."""
    nat = natural(f=lambda x, z: 74 + round(2 * math.sin(x / 5) * math.cos(z / 7)))
    b = en.encravar(casa(), nat, (0, 0), 70, 20)
    topo = {(x, z): nat.em(x, z) for x in range(-40, 41) for z in range(-40, 41)}
    for c in topo:
        topo[c] = max((y for y in range(60, 90) if (s := b.get((c[0], y, c[1]))) is not None and s != en.AR), default=topo[c])
    for (x, z), h in topo.items():
        if 10 < max(abs(x), abs(z)) < 27:
            v = sorted(topo[c] for c in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)))
            assert v[1] <= h <= v[2] or v[0] == v[3], (x, z, h, v)


def test_encravar_limpa_o_morro_que_sobrou():
    b = en.encravar(casa(), natural(f=lambda x, z: 78), (0, 0), 70, 20)
    assert b[0, 71, 0].name == "minecraft:bricks" and all(b[0, y, 0] == en.AR for y in range(72, 79))


def test_fatias_guardam_tudo_e_cabem_no_place():
    b = en.encravar(casa(), natural(), (0, 0), 70, 20)
    f = en.fatias(b, 16)
    assert sum(len(t.blocks) for _, t in f) == len(b) and all(t.size()[0] <= 16 for _, t in f)


def test_esquecer_apaga_so_os_chunks_da_caixa(tmp_path):
    (tmp_path / "region").mkdir()
    arq = tmp_path / "region" / "r.0.0.mca"
    arq.write_bytes(b"\1\1\1\1" * 1024 + b"\0" * 8192)
    assert en.esquecer(tmp_path, (0, 0, 20, 5)) == 2
    indice = arq.read_bytes()[:4096]
    assert indice[:8] == b"\0" * 8 and indice[8:] == b"\1\1\1\1" * 1022


# ------------------------------------------------------------------ a prova

def test_a_abadia_da_gota_se_sustenta():
    """O que não pode falhar numa obra de 170 mil blocos: nada que o jogo não tenha ou derrube, nenhum piso alagado, um caminho a pé da margem
    à galeria (pela rampa) e à bacia (por dentro), e a gota à vista de quem chega."""
    from mesa.__main__ import VITRINES
    from mesa.obra import carregar_modulo, construir
    from mesa.obra.inspetor import Formas, Inspetor
    from mesa.olho.recursos import Recursos
    arq = VITRINES / "ensaio" / "construcoes" / "abadia_da_gota.py"
    mod, (o, _) = carregar_modulo(arq), construir(arq)
    i = Inspetor(o, Formas(Recursos()))
    ruins = [a.chave for a in i.rodar().avisos if a.chave.split(":")[0] in ("inexistente", "derruba", "escorre")]
    assert ruins == []
    assert any(h == 2 * (mod.BACIA + 1) for _, h, _ in i.ok) and any(h == 2 * (mod.GALERIA + 1) and x * x + z * z > 400 for x, h, z in i.ok)
    pista = {p for p in o.passeio if any((p[0], h, p[2]) in i.pos for h in (2 * p[1] - 1, 2 * p[1]))}
    a_pe = {p for p in pista if any((p[0], h, p[2]) in i.ok for h in (2 * p[1] - 1, 2 * p[1]))}
    assert len(a_pe) > 0.95 * len(pista) > 600
    tudo = {**o.terreno, **o.b}
    assert all(aparece(tudo, mod.VISTAS[v]["olho"], {"sea_lantern"}) > 0 for v in ("rua", "chegada", "longe"))
    assert min(y for _, y, _ in o.b) < mod.LAGO and max(y for _, y, _ in o.b) > 140
