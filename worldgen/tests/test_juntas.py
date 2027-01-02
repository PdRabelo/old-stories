"""As leis da junta (mesa/juntas.py): cada uma é um defeito que o usuário achou a pé em 2027-01-02. O certo passa calado, o errado acusa."""
import pytest

from mesa import leis
from mesa.obra.kit import Obra, S as K, papel
from mesa.obra.modulos import acabar
from mesa.olho.recursos import SemRecurso
from osw.build.template import State, rotate_state

S = State.of
GRAMA, TABUA = S("minecraft:grass_block"), S("minecraft:spruce_planks")
CERCA = dict(north=False, south=False, east=False, west=False, waterlogged=False)
try:
    from mesa.olho.recursos import Recursos
    Recursos()
except SemRecurso:
    pytest.skip("sem o jar do jogo não há forma para julgar", allow_module_level=True)


def julga(blocos, lei, n=14, quem="casa"):
    base = {(x, 0, z): GRAMA for x in range(n) for z in range(n)}
    return leis.Juiz(leis.Lugar.montar(base, [(quem, blocos)], solo=lambda x, z: 0)).julgar((lei,))


def varal(postes=(2, 7)):
    b = {(x, y, 4): S("minecraft:spruce_fence", **CERCA) for x in postes for y in (1, 2)}
    for x in range(3, 7):
        b[x, 2, 4] = S("oldstories:willow_rope_line", axis="x", part="middle", look=0)
    return b


def test_ponta_acusa_o_varal_sem_poste():
    assert not julga(varal(), "ponta")
    assert len(julga(varal(postes=(2,)), "ponta")) == 1


def porta(x, dobra, f="north"):
    return {(x, 1 + k, 4): S("minecraft:spruce_door", facing=f, half=h, hinge=dobra, open=False, powered=False) for k, h in enumerate(("lower", "upper"))}


def test_par_acusa_a_dobradica_no_meio_do_vao():
    certo, errado = {**porta(4, "left"), **porta(5, "right")}, {**porta(4, "right"), **porta(5, "left")}
    assert not julga(certo, "par")
    assert len(julga(errado, "par")) == 1


def test_acabar_vira_a_dobradica_sozinho():
    o = Obra("t")
    for p, s in {**porta(4, "right"), **porta(5, "left")}.items():
        o.por(*p, s)
    acabar(o)
    assert [o.get(x, 1, 4).get("hinge") for x in (4, 5)] == ["left", "right"]


def test_barranco_acusa_a_terra_em_pe_e_cala_o_talude():
    em_pe = {(x, y, 4): S("minecraft:dirt") for x in (3, 4, 5) for y in (1, 2, 3)}
    talude = {(6 + a, y, 6 + b): S("minecraft:dirt") for a in range(-4, 5) for b in range(-4, 5) for y in range(1, 4 - max(abs(a) - 1, abs(b) - 1, 0))}
    assert julga(em_pe, "barranco")
    assert not julga(talude, "barranco")


def test_fogo_acusa_a_fogueira_a_mostra_no_telhado():
    lar = S("minecraft:campfire", facing="north", lit=True, signal_fire=False, waterlogged=False)
    telhado = {(x, 6, z): TABUA for x in range(2, 7) for z in range(2, 7)}
    (i,) = julga({**telhado, (4, 7, 4): lar}, "fogo")
    assert "à vista" in i.texto
    fechada = {(4 + a, 7, 4 + b): S("minecraft:bricks") for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    assert not julga({**telhado, (4, 7, 4): lar, **fechada}, "fogo")
    assert not julga({(4, 1, 4): lar}, "fogo")                                              # no chão é fogueira de verdade


def quarto(aberto: bool):
    """Uma porta com parede dos dois lados; `aberto`: só a moldura, e dá para andar em volta."""
    b = {**porta(6, "left")}
    for y in (1, 2, 3):
        b[5, y, 4] = b[7, y, 4] = TABUA
    b[6, 3, 4] = TABUA
    if not aberto:
        for x in range(2, 11):
            for y in (1, 2, 3):
                for z in (4, 10):
                    if (x, y, z) not in b and not (z == 4 and x == 6):
                        b[x, y, z] = TABUA
        for z in range(4, 11):
            for y in (1, 2, 3):
                b[2, y, z] = b[10, y, z] = TABUA
    return b


def test_moldura_acusa_a_porta_que_nao_fecha_nada():
    (i,) = julga(quarto(aberto=True), "moldura", n=20)
    assert "a volta nela" in i.texto
    assert not julga(quarto(aberto=False), "moldura", n=20)


def test_rede_de_uma_largura_so_le_como_fio():
    parede = {(x, y, 4): TABUA for x in range(2, 9) for y in range(1, 5)}
    rede = lambda x, parte: {(x, 2, 5): S("oldstories:fishing_net", facing="south", part=parte)}
    assert julga({**parede, **rede(4, "single")}, "rede")
    assert not julga({**parede, **rede(4, "left"), **rede(5, "right")}, "rede")


def test_girar_a_viga_troca_as_pontas():
    a = S("oldstories:willow_rope_line", axis="x", part="end_a", look=0)
    um = rotate_state(a)
    dois = rotate_state(um)
    assert um.get("axis") == "z" and um.get("part") == "end_a"                              # o oeste vira o norte: continua a primeira
    assert dois.get("axis") == "x" and dois.get("part") == "end_b"                          # o norte vira o leste: é a outra ponta
    assert rotate_state(rotate_state(dois)) == a
