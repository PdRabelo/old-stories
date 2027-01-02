"""As leis do lugar: cada uma pega o defeito e deixa passar o que é de verdade."""
import pytest

from mesa import leis
from mesa.terreno import plantas as forja
from osw.build.template import State

S = State.of
GRAMA, TABUA, AGUA = S("minecraft:grass_block"), S("minecraft:spruce_planks"), S("minecraft:water", level=0)
FOLHA = S(forja.FOLHA, north=False, south=False, east=False, west=False, vein="none")


def chao(n=9, agua=()):
    b = {(x, 0, z): GRAMA for x in range(n) for z in range(n)}
    for x, z in agua:
        b[x, 0, z] = AGUA
        b[x, -1, z] = S("minecraft:sand")
    return b


def julga(camadas, lei, base=None):
    lg = leis.Lugar.montar(base or chao(), camadas, solo=lambda x, z: 0 if (base or {}).get((x, 0, z)) != AGUA else -1)
    return leis.Juiz(lg).julgar((lei,))


def test_posse_acusa_a_peca_cortada_e_cala_a_madeira_que_se_funde():
    raiz = {(4, 1, z): S("minecraft:oak_log", axis="z") for z in range(2, 6)}
    vaso = {(4, 1, 4): S("minecraft:lantern", hanging=False)}
    (i,) = julga([("cena", vaso), ("arvore:a", raiz)], "posse")
    assert (i.quem, i.com, i.onde) == ("cena", "arvore:a", (4, 1, 4))
    assert not julga([("casa", {(4, 1, 4): TABUA}), ("arvore:a", raiz)], "posse")
    # ninguém apagou nada: cada um na sua célula
    assert not julga([("cena", {(5, 1, 4): vaso[4, 1, 4]}), ("arvore:a", raiz)], "posse")


def test_apoio_e_o_da_forma_e_nao_o_do_bloco_vizinho():
    agua = [(x, z) for x in range(2, 7) for z in range(2, 7)]
    base = chao(agua=agua)
    boia = {(4, 1, 4): FOLHA}
    vaso = S("minecraft:potted_blue_orchid")
    assert not julga([("folha:f", boia)], "apoio", base)
    (i,) = julga([("folha:f", boia), ("altar", {(4, 2, 4): vaso})], "apoio", base)
    assert i.quem == "altar" and "no ar" in i.texto
    assert not julga([("altar", {(4, 1, 4): TABUA, (4, 2, 4): vaso})], "apoio", base)


def test_inteireza_acusa_a_petala_sozinha():
    inteiro = {(4 + dx, 1, 4 + dz): S(forja.LOTUS, face="floor", facing=f, look=k) for dx, dz, f, k in forja.LOTUS_PARTES}
    assert not julga([("flor", inteiro)], "inteireza")
    so = dict(list(inteiro.items())[:1])
    assert len(julga([("flor", so)], "inteireza")) == 1


def test_vao_acusa_o_buraco_no_piso_e_cala_a_escada():
    piso = {(x, 1, z): TABUA for x in range(1, 8) for z in range(1, 8) if (x, z) != (4, 4)}
    agua = [(x, z) for x in range(2, 7) for z in range(2, 7)]
    base = chao(agua=agua)
    achado = julga([("cais", piso)], "vao", base)
    assert [(i.quem, i.onde) for i in achado] == [("cais", (4, 1, 4))]
    desce = piso | {(4, 0, 4): S("minecraft:ladder", facing="north")}
    assert not julga([("cais", desce)], "vao", base)
    assert not julga([("cais", piso | {(4, 1, 4): TABUA})], "vao", base)


def test_vao_cala_o_rego_a_beira_rasa_e_o_nicho_na_rocha():
    """Água que corre, a margem em que se molha o pé e o degrau natural não são armadilha; a fresta funda na pedra é."""
    PEDRA = S("minecraft:stone")
    laje = {(x, y, z): PEDRA for x in range(1, 8) for z in range(1, 8) for y in (1, 2, 3, 4)}
    fresta = {p: s for p, s in laje.items() if not (p[0] == 4 and p[2] == 4 and p[1] > 1)}
    escada = {(1, 1, 0): PEDRA, (2, 1, 0): PEDRA, (2, 2, 0): PEDRA, (3, 1, 0): PEDRA, (3, 2, 0): PEDRA, (3, 3, 0): PEDRA}
    assert len(julga([("morro", fresta | escada)], "vao")) == 1
    rego = {p: s for p, s in laje.items() if not (p[0] == 4 and p[1] == 4)} | {(4, 2, z): AGUA for z in range(1, 8)}
    rego = {p: s for p, s in rego.items() if not (p[0] == 4 and p[1] == 3)}
    assert not julga([("morro", rego | escada)], "vao")
    nicho = {p: s for p, s in laje.items() if not (p[0] == 4 and p[2] == 4 and p[1] > 2) and not (p[0] == 5 and p[2] == 4 and p[1] > 3)}
    assert not julga([("morro", nicho | escada)], "vao")


def test_aceite_pede_lei_que_existe_e_motivo(monkeypatch):
    from types import SimpleNamespace as N
    monkeypatch.setattr("mesa.cenas.biblioteca", lambda: {})
    v = N(vegetacao={"arvores": {"nenufares": [{"id": "f", "aceita": {"posse": "a pedra racha a folha de propósito"}}]}}, construcoes={})
    assert leis.aceites(v) == {"folha:f$": {"posse": "a pedra racha a folha de propósito"}}
    for errado in ({"beleza": "é bonito"}, {"posse": ""}, "posse"):
        v.vegetacao["arvores"]["nenufares"][0]["aceita"] = errado
        with pytest.raises(ValueError):
            leis.aceites(v)


def test_alcapao_aberto_e_lamina_e_nao_piso():
    roda = S("minecraft:dark_oak_trapdoor", facing="north", half="bottom", open=True, powered=False, waterlogged=False)
    assert not leis.Juiz(leis.Lugar.montar(chao(), [("carroca", {(4, 1, 4): roda})]))._pisa((4, 1, 4))
    assert leis.Juiz(leis.Lugar.montar(chao(), [("carroca", {(4, 1, 4): TABUA})]))._pisa((4, 1, 4))


def test_inteireza_acusa_a_bolsa_de_ar_e_o_bloco_que_nao_existe():
    fundo = chao(agua=[(x, z) for x in range(2, 7) for z in range(2, 7)])
    degrau = S("minecraft:spruce_stairs", facing="west", half="bottom", shape="straight", waterlogged=False)
    (i,) = julga([("cais", {(4, 0, 4): degrau})], "inteireza", fundo)
    assert "bolsa de ar" in i.texto
    assert not julga([("cais", {(4, 0, 4): degrau.with_(waterlogged=True)})], "inteireza", fundo)
    assert not julga([("cais", {(4, 0, 4): TABUA})], "inteireza", fundo)
    assert julga([("telhado", {(4, 1, 4): S("minecraft:mangrove")})], "inteireza")


def test_a_roda_encostada_na_parede_nao_esta_no_ar():
    parede = {(4, y, 4): TABUA for y in (1, 2)}
    roda = lambda lado: {(4, 2, 5): S("oldstories:cart_wheel", face="wall", facing=lado)}
    assert not julga([("casa", parede), ("cena", roda("south"))], "apoio")
    (i,) = julga([("casa", parede), ("cena", roda("north"))], "apoio")
    assert i.quem == "cena"
