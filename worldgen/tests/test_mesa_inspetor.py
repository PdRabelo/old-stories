"""O inspetor da mesa (MESA_INSPETOR.md 3.2), numa casinha de pedra feita à mão. As formas vêm do nome (sem o
jar), para o teste não depender do Gradle; o fim roda as duas casas de verdade com o jar, se ele existir."""

from pathlib import Path

import pytest

from mesa import obra as ob
from mesa.obra.inspetor import Formas, Inspetor, inspecionar
from mesa.obra.kit import Obra, S
from mesa.obra.modulos import acabar, porta

VITRINE = Path(__file__).resolve().parents[1] / "vitrines" / "campina"
PEDRA = S("stone_bricks")


def casinha(degrau=True, janela=True, luz=False, fundo=5) -> Obra:
    """Cômodo de 5 x `fundo` (x 1..5, z 1..fundo), piso em y=0, paredes até y=4, laje de teto em y=5, porta no
    sul (z = fundo + 1)."""
    o = Obra("casinha")
    zs = fundo + 1
    for x in range(0, 7):
        for z in range(0, zs + 1):
            o.por(x, 0, z, PEDRA)
            o.por(x, 5, z, PEDRA)
            if x in (0, 6) or z in (0, zs):
                for y in range(1, 5):
                    o.por(x, y, z, PEDRA)
    o.esvaziar(1, 1, 1, 5, 4, fundo)
    porta(o, 3, 1, zs, "south")
    if degrau:
        o.por(3, 0, zs + 1, S("stone_brick_stairs", facing="north", half="bottom", shape="straight",
                              waterlogged=False))
    if janela:
        for z in (2, 3, 4):
            o.por(0, 2, z, S("glass_pane"))
    if luz:
        o.por(3, 4, 3, S("lantern", hanging=True, waterlogged=False))
    o.por(1, 1, 1, S("red_bed", facing="south", part="head", occupied=False))
    o.por(1, 1, 2, S("red_bed", facing="south", part="foot", occupied=False))
    o.pisos = [1]
    acabar(o)
    return o


def grupos(rel, g):
    return [a for a in rel.avisos if a.grupo == g]


def test_casinha_boa_sai_limpa():
    rel = inspecionar(casinha(luz=True))
    assert rel.limpo, rel.texto()


def test_soleira_de_um_bloco_e_comodo_so_pulando():
    rel = inspecionar(casinha(degrau=False, luz=True))
    chaves = [a.chave for a in rel.avisos]
    assert "porta:3,1,6:south:soleira" in chaves
    assert any("só pulando" in a.texto for a in grupos(rel, "caminho"))
    assert any(a.chave == "alvo:1,1,1" for a in rel.avisos)            # a cama fica fora de alcance


def test_lanterna_sem_apoio_e_porta_tapada():
    o = casinha(luz=True)
    o.por(4, 3, 4, S("lantern", hanging=True, waterlogged=False))       # pendurada no ar
    o.por(3, 1, 5, S("barrel", facing="up", open=False))                # na frente da porta, por dentro
    rel = inspecionar(o)
    textos = " | ".join(a.texto for a in rel.avisos)
    assert "lanterna pendurada sem bloco em cima" in textos
    assert any(a.chave == "porta:3,1,6:north:tapada" for a in rel.avisos), textos


def test_escuro_longe_da_porta_sem_janela_nem_luz():
    assert not grupos(inspecionar(casinha(janela=False)), "escuro")      # a luz do dia entra pela porta
    rel = inspecionar(casinha(janela=False, fundo=14))
    esc = grupos(rel, "escuro")
    assert esc and "z 1.." in esc[0].texto                                # o fundo, longe da porta
    o = casinha(janela=False, fundo=14)
    for z in (3, 9):
        o.por(3, 4, z, S("lantern", hanging=True, waterlogged=False))
    assert not grupos(inspecionar(o), "escuro")


def test_invasao_de_comodo_e_aceite():
    o = casinha(luz=True)
    o.comodo("sala", 1, 1, 1, 5, 4, 5)
    o.dono[(1, 1, 1)] = o.dono[(1, 1, 2)] = "sala"                      # a cama é da sala
    o.dono[(3, 4, 3)] = "sala"                                           # a lanterna também
    o.por(5, 4, 5, S("stone_brick_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
    rel = inspecionar(o)
    inv = grupos(rel, "invasao")
    assert len(inv) == 1 and "sala" in inv[0].texto
    o.aceitar(inv[0].chave, "teste")
    rel = inspecionar(o)
    assert not grupos(rel, "invasao") and rel.aceitos


def test_por_com_comodo_registra_o_dono():
    o = Obra("x")
    o.por(0, 0, 0, PEDRA, comodo="sala")
    assert o.dono[(0, 0, 0)] == "sala"
    o.por(0, 0, 0, PEDRA)                                                # repor sem dono tira o dono
    assert (0, 0, 0) not in o.dono


def test_formas_pelo_nome():
    f = Formas()
    assert f.info(S("stone_bricks"))["fatias"] == {0, 1}
    assert f.info(S("stone_brick_slab", type="bottom", waterlogged=False))["fatias"] == {0}
    assert f.info(S("oak_fence", north="true", south="true", east="false", west="false",
                    waterlogged=False))["fatias"] == {0, 1, 2}            # cerca sobe 1,5
    assert f.info(S("spruce_door", facing="north", half="lower", hinge="left", open=False,
                    powered=False))["fatias"] == set()                    # porta abre
    aberta = S("spruce_trapdoor", facing="south", half="bottom", open=True, powered=False, waterlogged=False)
    assert f.info(aberta)["fatias"] == set()                              # persiana encostada na borda


def test_as_casas_de_verdade_rodam_com_o_jar():
    recursos = pytest.importorskip("mesa.olho.recursos")
    try:
        rec = recursos.Recursos()
    except recursos.SemRecurso:
        pytest.skip("jar de recursos do jogo ausente")
    for nome in ("ferraria", "taverna"):
        o, _ = ob.construir(VITRINE / "construcoes" / f"{nome}.py")
        r1 = Inspetor(o, Formas(rec)).rodar()
        assert r1.texto().startswith(f"inspetor: {nome}")
        assert [a.chave for a in r1.avisos] == [a.chave for a in inspecionar(o, rec).avisos]   # fixo
