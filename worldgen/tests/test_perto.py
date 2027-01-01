"""As regras de quem anda pela obra (mesa/obra/perto.py), o arremate e os cantos de mobília (docs/MESA_PERTO.md).

O método é uma casa sã, que passa sem um aviso, e um defeito de cada vez: cada regra tem de ver o dela. Uma casa limpa que deixa de sair limpa é
falso positivo; um defeito que não aparece é a regra que morreu."""

import math
from collections import Counter

import pytest

from mesa.obra import arremate, mobilia
from mesa.obra.inspetor import inspecionar
from mesa.obra.kit import Obra, S, papel
from mesa.obra.mobilia import Canto
from mesa.obra.modulos import acabar, porta
from mesa.obra.porte import caracol, corrimao
from mesa.olho.recursos import Recursos, SemRecurso

try:
    REC = Recursos()
except SemRecurso:
    pytest.skip("sem o jar do jogo: as formas de verdade é que decidem aqui", allow_module_level=True)

PEDRA, TABUA, PISO = S("stone_bricks"), S("spruce_planks"), S("polished_andesite")


def chao(o, x0, z0, x1, z1, y=-1):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            o.por(x, y, z, S("grass_block", snowy=False))


def casa(mobilia_=True, vida=True) -> Obra:
    """Um quarto de 9 x 7 (x 1..9, z 1..7): piso em y=0, paredes até y=4 com pilastra a cada quatro, teto de tábua com vigas, porta no sul."""
    o = Obra("casa")
    chao(o, -6, -6, 16, 14)
    for x in range(0, 11):
        for z in range(0, 9):
            o.por(x, 0, z, PISO if (x + z) % 3 else S("andesite"))
            o.por(x, 5, z, TABUA)
            if x in (0, 10) or z in (0, 8):
                for y in range(1, 5):
                    o.por(x, y, z, S("stripped_spruce_log", axis="y") if x % 5 == 0 and z % 4 == 0 else PEDRA)
    o.esvaziar(1, 1, 1, 9, 4, 7)
    for z in (2, 6):
        for x in range(1, 10):
            o.por(x, 4, z, S("stripped_spruce_log", axis="x"))
    porta(o, 5, 1, 8, "south")
    o.por(5, 0, 9, S("stone_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
    for z in (2, 3):
        o.por(0, 2, z, S("glass_pane"))
    for x in (3, 7):
        o.por(x, 3, 2, S("lantern", hanging=True, waterlogged=False))
        o.por(x, 3, 6, S("lantern", hanging=True, waterlogged=False))
    if mobilia_:
        mobilia.cama(Canto(o, 1, 1, 1, "south"), cor="green", tapete="green")
        mobilia.cama(Canto(o, 8, 1, 1, "south"), cor="brown")
        mobilia.mesa_posta(Canto(o, 4, 1, 7, "north"), larg=3)
        mobilia.deposito(Canto(o, 9, 1, 7, "north"), larg=3)
        mobilia.tapete(o, 4, 3, 6, 4, 1, "red")
        o.por(1, 3, 4, papel("lanterna_parede", face="wall", facing="east"))
        o.por(9, 3, 4, papel("lanterna_parede", face="wall", facing="west"))
    if vida:
        o.vida("o quarto", 5, 1, 4, "dormir", "dois irmãos", "a banqueta largada no meio do caminho", prova=(1, 1, 1))
    o.pisos = [1]
    acabar(o)
    return o


def regras(o, perto=True) -> Counter:
    return Counter(a.chave.split(":")[0] for a in inspecionar(o, REC, perto=perto).avisos)


def test_a_casa_sa_passa_sem_um_aviso():
    rel = inspecionar(casa(), REC, perto=True)
    assert rel.limpo, rel.texto()


# ------------------------------------------------------------------ um defeito de cada vez
def vidro_em_pe_sozinho(o):
    o.por(5, 1, 5, S("glass_pane"))


def vidro_na_quina(o):
    """A parede que dobra em diagonal: a vidraça encosta de um lado, e do outro só a quina."""
    for y in (0, 1, 2):
        for x, z in ((13, 2), (13, 3), (14, 5), (14, 6)):
            o.por(x, y, z, PEDRA)
        o.por(13, y, 4, S("glass_pane") if y == 1 else PEDRA)


def chao_de_terra(o):
    for x in range(4, 8):
        o.por(x, 0, 5, S("grass_block", snowy=False))


def porao_sem_guarda(o):
    """Um alçapão esquecido: três colunas de piso que faltam, com o porão embaixo."""
    for y in range(-8, 0):
        for x in range(3, 8):
            for z in range(2, 7):
                o.por(x, y, z, PEDRA) if y == -8 or x in (3, 7) or z in (2, 6) else o.ar(x, y, z)
    for x in (4, 5, 6):
        o.ar(x, 1, 4)
        o.ar(x, 0, 4)


def banco_de_escada(o):
    for x in (4, 5, 6):
        o.por(x, 1, 1, S("spruce_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))


def mesa_de_laje(o):
    o.por(5, 1, 1, S("spruce_slab", type="top", waterlogged=False))


def barril_do_jogo(o):
    o.por(5, 1, 1, S("barrel", facing="up", open=False))


def esteio_curto(o):
    """A estaca que para meio bloco antes da tábua que devia segurar."""
    for x in (12, 13, 14):
        o.por(x, 2, 4, S("spruce_slab", type="top", waterlogged=False))
    for y in (0, 1):
        o.por(13, y, 4, S("spruce_log", axis="y"))


def passagem_crua(o):
    """Um corredor de um por dois, três de fundo, aberto na parede do leste, e outro cômodo do lado de lá."""
    for x in range(10, 20):
        for z in range(0, 9):
            o.por(x, 0, z, PISO if (x + z) % 3 else S("andesite"))
            o.por(x, 5, z, TABUA)
            for y in range(1, 5):
                if x <= 12 or x == 19 or z in (0, 8):
                    o.por(x, y, z, PEDRA)
                else:
                    o.ar(x, y, z)
    for x in range(10, 13):
        for y in (1, 2):
            o.ar(x, y, 4)


DEFEITOS = [(vidro_em_pe_sozinho, "vidro"), (vidro_na_quina, "vidro"), (chao_de_terra, "terra"), (porao_sem_guarda, "buraco"), (banco_de_escada, "improviso"),
            (mesa_de_laje, "improviso"), (barril_do_jogo, "trocar"), (esteio_curto, "apoio"), (passagem_crua, "crua")]


@pytest.mark.parametrize("defeito, regra", DEFEITOS, ids=[d.__name__ for d, _ in DEFEITOS])
def test_cada_regra_ve_o_seu_defeito(defeito, regra):
    o = casa()
    defeito(o)
    acabar(o)
    assert regras(o)[regra] >= 1, inspecionar(o, REC, perto=True).texto()
    assert regras(o, perto=False)[regra] == 0                                     # é das regras de perto, e não do inspetor de sempre


def test_comodo_sem_movel_sem_dono_e_sem_prova():
    assert {"vazio", "sem_dono"} <= regras(casa(mobilia_=False, vida=False)).keys()
    o = casa()
    o.vidas[0] = o.vidas[0].__class__(**{**vars(o.vidas[0]), "prova": (5, 3, 4)})
    assert regras(o) == {"sem_prova": 1}
    o = casa()
    o.vidas[0] = o.vidas[0].__class__(**{**vars(o.vidas[0]), "uso": "ler"})                 # diz que é de ler, e não tem estante
    assert regras(o)["falta_estante"] == 1
    o = casa()
    o.vida("o sótão", 5, 9, 4, "dormir", "ninguém", "um cômodo que não existe", prova=(1, 1, 1))
    assert regras(o) == {"perdida": 1}


def test_a_regra_de_heranca_conta_e_nao_cobra():
    o = casa(mobilia_=False, vida=False)
    rel = inspecionar(o, REC, perto="heranca")
    assert not any(a.chave.startswith(("vazio", "sem_dono")) for a in rel.avisos) and rel.heranca


def test_telhado_da_cor_do_proprio_beiral():
    """A telha nova da botica sumia no beiral de carvalho escuro: textura boa, e de longe uma massa só."""
    def com(beiral):
        o = casa()
        for x in range(-1, 12):
            for z in range(-1, 10):
                o.por(x, 6, z, S("oldstories:wet_shingle") if (x + z) % 3 else S(beiral))
        return o
    assert regras(com("dark_oak_planks"))["apagado"] == 1
    assert regras(com("tuff_bricks"))["apagado"] == 0


def test_cubo_de_luz_solto_e_embutido():
    o = casa()
    o.por(5, 3, 4, S("sea_lantern"))                                              # boiando no meio do quarto
    assert regras(o)["lampada"] == 1
    o = casa()
    o.por(5, 0, 4, S("sea_lantern"))                                              # no lugar de uma laje do piso
    assert regras(o)["lampada"] == 0


def test_camera_dentro_da_parede():
    from mesa.obra.inspetor import Formas, Inspetor
    from mesa.percorrer import tapadas
    i = Inspetor(casa(), Formas(REC))
    i.rodar(False)
    vistas = {"boa": dict(olho=[5.5, 2.6, 6.5], alvo=[5, 2, 1]), "dentro": dict(olho=[0.5, 2.6, 5.5], alvo=[5, 2, 4]), "de_cara": dict(olho=[8.5, 2.6, 4.5], alvo=[14, 2.6, 4.5])}
    assert tapadas(i, vistas) == ["dentro", "de_cara"]


def salao_alto(luz_em_cima=False, pilastra=False, so_no_sul=False):
    """Um salão de 13 x 13 com 18 de altura, lanterna só na altura da mão (so_no_sul: três paredes sem nada)."""
    o = Obra("salao")
    chao(o, -6, -6, 20, 20)
    for x in range(0, 15):
        for z in range(0, 15):
            o.por(x, 0, z, PISO if (x + z) % 3 else S("andesite"))
            o.por(x, 19, z, TABUA)
            if x in (0, 14) or z in (0, 14):
                for y in range(1, 19):
                    o.por(x, y, z, S("stripped_spruce_log", axis="y") if pilastra and (x + z) % 4 == 2 else PEDRA)
    o.esvaziar(1, 1, 1, 13, 18, 13)
    porta(o, 7, 1, 14, "south")
    o.por(7, 0, 15, S("stone_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
    for k in (3, 7, 11):
        for y in (3, 12) if luz_em_cima else (3,):
            o.por(k - 1 if k == 7 else k, y, 13, papel("lanterna_parede", face="wall", facing="north"))
            if so_no_sul:
                continue
            o.por(k, y, 1, papel("lanterna_parede", face="wall", facing="south"))
            o.por(1, y, k, papel("lanterna_parede", face="wall", facing="east"))
            o.por(13, y, k, papel("lanterna_parede", face="wall", facing="west"))
    o.pisos = [1]
    acabar(o)
    return o


def test_salao_com_o_alto_no_escuro():
    o = salao_alto()
    assert regras(o)["breu"] == 1 and regras(o)["escuro"] == 0                        # o piso claro nunca acusou isto
    assert regras(salao_alto(luz_em_cima=True))["breu"] == 0
    assert arremate.arrematar(o)["luz_alta"] >= 2 and regras(o)["breu"] == 0


def test_parede_de_uma_cara_so_virando_a_quina():
    assert regras(salao_alto(so_no_sul=True))["muro"] == 1                           # as três paredes são uma só para quem passa
    assert regras(salao_alto())["muro"] == 0                                          # lampião a cada quatro veste
    assert regras(salao_alto(so_no_sul=True, pilastra=True))["muro"] == 0


# ------------------------------------------------------------------ o arremate
def torre_de_caracol():
    """Um salão redondo com um andar em anel (y=15) e uma escada de caracol no furo dele."""
    o = Obra("torre")
    chao(o, -14, -14, 14, 14)
    for x in range(-10, 11):
        for z in range(-10, 11):
            r = math.hypot(x, z)
            if 5.5 < r <= 10:
                o.por(x, 15, z, PEDRA)
            if 9 < r <= 10.4:
                for y in range(0, 20):
                    o.por(x, y, z, PEDRA)
            if r <= 10.4:
                o.por(x, 20, z, PEDRA)
    for y in range(0, 3):
        for x in (0, 1):
            o.ar(x, y, 9)
            o.ar(x, y, 10)
    o.pisos = [0, 16]
    g = caracol(o, 0, 0, 2.6, 5.5, 0, 16, "dark_oak", passo=9.5)
    corrimao(o, 0, 0, g, S("dark_oak_planks"), "dark_oak_fence")
    return o


def alcance(o):
    i, _ = arremate.andar(o, perto=False)
    return i.ok


def test_guarda_corpo_do_anel_nao_fecha_a_escada():
    o = torre_de_caracol()
    antes = {p for p in alcance(o) if p[1] == 32}
    assert antes and regras(o)["beira"] >= 1
    feitos = arremate.arrematar(o, guarda="oak_fence", luz=False)
    depois = {p for p in alcance(o) if p[1] == 32}
    assert feitos["guarda"] >= 12 and len(depois) >= 0.75 * len(antes)                 # a cerca toma a beira, e o andar continua lá
    r = regras(o)
    assert r["beira"] == r["buraco"] == r["quina"] == 0


def test_arremate_conserta_vidro_buraco_apoio_e_luz():
    o = casa()
    vidro_em_pe_sozinho(o)
    esteio_curto(o)
    for x in (4, 5):
        o.ar(x, 1, 4)
        o.ar(x, 0, 4)
        for y in range(-7, 0):
            o.ar(x, y, 4)
    acabar(o)
    assert {"vidro", "apoio", "buraco"} <= regras(o).keys()
    feitos = arremate.arrematar(o)
    assert feitos["vidro"] == 1 and feitos["apoio"] == 1 and feitos["buraco"] == 2
    assert not {"vidro", "apoio", "buraco"} & regras(o).keys()


def test_parapeito_fino_do_mod_segura_e_escada_nao():
    """O corrimão da forja corre pelo meio do bloco, e quem olha por cima dele fica na mesma célula; degrau nenhum segura ninguém de lado."""
    def terraco(peca):
        o = Obra("terraço")
        chao(o, -4, -4, 14, 14)
        for x in range(0, 9):
            for z in range(0, 9):
                o.por(x, 8, z, PEDRA)
                o.por(x, 14, z, PEDRA)
                if x == 0 or z in (0, 8):
                    for y in range(-1, 14):
                        o.por(x, y, z, PEDRA)
        o.chegada(4, 9, 4)
        if peca is not None:
            for z in range(1, 8):
                o.por(8, 9, z, peca)
        o.passeio |= {(x, y, z) for x in range(1, 9) for z in range(1, 8) for y in (9, 10)}
        acabar(o)
        return regras(o)["beira"]
    assert terraco(None) == 1
    assert terraco(papel("parapeito", facing="east")) == 0
    assert terraco(S("spruce_stairs", facing="east", half="bottom", shape="straight", waterlogged=False)) == 1


# ------------------------------------------------------------------ a casa dentro do lugar
def test_carimbar_leva_quem_mora_na_casa():
    from mesa.obra.coroa import carimbar
    peca, o = casa(), Obra("lugar")
    peca.comodo("quarto", 1, 1, 1, 9, 4, 7)
    peca.falta("cadeira", 5, 1, 4, "sentar")
    peca.aceitar("caminho:1,2,3", "de propósito")
    chao(o, -30, -30, 30, 30)
    carimbar(o, peca, 90, (0, 0, 0))
    v = o.vidas[0]
    assert v.nome == "o quarto" and v.onde == (-4, 1, 5) and v.prova == (-1, 1, 1)
    assert o.comodos["quarto"] == (-7, 1, 1, -1, 4, 9) and o.faltas == [("cadeira", (-4, 1, 5), "sentar")]
    assert o.aceitos == {"caminho:-3,2,1": "de propósito"}
    inteira = Obra("lugar")
    chao(inteira, -30, -30, 30, 30)
    carimbar(inteira, casa(), 90, (0, 0, 0))
    inteira.pisos = [1]
    acabar(inteira)
    assert regras(inteira) == {}                                                  # girada e posta noutro lugar, continua sã e com dono


def test_trava_da_quadra_so_passa_com_motivo():
    from mesa.quadra import ErroQuadra, travar
    travar({"casa": []})
    with pytest.raises(ErroQuadra):
        travar({"casa": ["vidro"]})
    travar({"casa": ["vidro"]}, "a janela é quebrada na história")


# ------------------------------------------------------------------ os blocos do mod
def test_cumeeira_da_forja_entra_sozinha():
    """Os três telhados do mod tinham cumeeira própria, e nenhuma obra a usava: agora o arremate põe."""
    def telhado(largo):
        o = Obra("telhado")
        for x in range(0, 9):
            for k in range(0, 4):
                for z in {k, 2 * 3 + largo - 1 - k}:
                    o.por(x, 5 + k, z, S("oldstories:wet_shingle"))
            for z in range(3, 3 + largo):
                o.por(x, 8, z, S("oldstories:wet_shingle"))
        return o
    for largo in (1, 2):
        o = telhado(largo)
        feitos = Counter()
        arremate._cumes(o, None, feitos)
        cume = {p: s for p, s in o.b.items() if s.name == "oldstories:wet_shingle_ridge"}
        assert set(cume) == {(x, 9, z) for x in range(9) for z in range(3, 3 + largo)} and feitos["cume"] == 9 * largo
        acabar(o)
        assert o.b[0, 9, 3].get("part") == "end_a" and o.b[4, 9, 3].get("part") == "middle" and o.b[8, 9, 3].get("axis") == "x"
    plano = Obra("terraço")                                                       # o terraço não tem linha mais alta
    for x in range(8):
        for z in range(8):
            plano.por(x, 5, z, S("oldstories:wet_shingle"))
    arremate._cumes(plano, None, feitos := Counter())
    assert not feitos


def test_casa_sem_peca_do_mod_e_catalogo():
    from mesa import blocos
    o = casa()
    for p, s in list(o.b.items()):
        if s.name.startswith("oldstories:"):
            o.b[p] = S("oak_planks")
    assert regras(o)["sem_mod"] == 1 and regras(casa())["sem_mod"] == 0
    por = {b["bloco"]: b for _, bs in blocos.catalogo() for b in bs}
    assert por["tavern_bench"]["papel"] == ["banco"] and por["tavern_bench"]["obras"]
    assert "ridge" in por["wet_shingle"]["formas"] and not por["wet_shingle"]["sem_uso"]
    assert "papel sem bloco" in blocos.texto(True)


def test_o_bloco_que_faltava_entra_sozinho_quando_a_forja_o_instala():
    o = Obra("x")
    o.falta("bloco_que_ninguem_fez", 1, 1, 1, "o cofre", facing="south")
    o.falta("wall_lantern", 2, 1, 1, "a luz", facing="south", face="wall")
    o.falta("wall_lantern", 3, 1, 1, "sem as propriedades, continua sendo um pedido")
    assert [f[1] for f in o.faltas] == [(1, 1, 1), (3, 1, 1)]
    assert o.get(2, 1, 1).name == "oldstories:wall_lantern"
