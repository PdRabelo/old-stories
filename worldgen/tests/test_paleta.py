"""Escolher bloco pela cor da textura (mesa/obra/paleta.py): a distância entre dois blocos e onde uma obra vira remendo."""

import pytest

from mesa.__main__ import main
from mesa.obra import paleta as P
from mesa.obra.detalhe import linha
from mesa.obra.kit import Obra, S


def test_a_cor_nao_segue_o_nome():
    assert P.distancia("birch_planks", "spruce_planks") > 2 * P.OUTRO                # as duas são "tábua", e no olho são dois materiais
    assert P.distancia("spruce_planks", "stripped_spruce_log") < P.PARECIDO
    assert P.cor("mud_bricks")[2] > 6 > P.cor("stone_bricks")[2]                     # a pedra do jogo é fria; o barro é quente


@pytest.mark.parametrize("peca, base", [("stone_brick_stairs", "stone_bricks"), ("spruce_slab", "spruce_planks"), ("mud_brick_wall", "mud_bricks"),
                                        ("waxed_cut_copper_stairs", "waxed_cut_copper"), ("cobblestone_stairs", "cobblestone")])
def test_a_peca_herda_a_cor_do_bloco(peca, base):
    assert P.cor(peca) == P.cor(base) is not None


def test_bloco_sem_cor_nao_entra_na_conta():
    assert P.cor("glass_pane") is None and P.distancia("glass_pane", "stone") == 0


def test_perto_mistura_e_linha_separa():
    assert all(d <= P.PARECIDO for d, _ in P.perto("spruce_planks"))
    L = P.cor("spruce_planks")[0]
    assert all(abs(P.cor(n)[0] - L) >= P.OUTRO for _, n in P.linha("spruce_planks"))


def parede(f, larg=12, alto=10):
    return {(x, y, 0): S(f(x, y)) for x in range(larg) for y in range(alto)}


def test_remendo_linha_e_campo():
    lisa = P.costuras(parede(lambda x, y: "spruce_planks"))
    remendo = P.costuras(parede(lambda x, y: "birch_planks" if 4 <= x <= 5 and 4 <= y <= 5 else "spruce_planks"))
    risco = P.costuras(parede(lambda x, y: "birch_planks" if y == 5 else "spruce_planks"))
    campos = P.costuras(parede(lambda x, y: "birch_planks" if y > 4 else "spruce_planks"))
    assert lisa["contraste"] == 0 and lisa["pares"] == []
    assert remendo["mancha"] > 0.9 and remendo["pares"][0][:2] == ("minecraft:birch_planks", "minecraft:spruce_planks")
    assert risco["linha"] > 0.9 and campos["campo"] > 0.9


def test_a_troca_na_quebra_da_forma_desenha():
    """O mesmo par de blocos: na quina de um pilar que avança ele é desenho; no meio da parede lisa, não."""
    b = parede(lambda x, y: "spruce_planks")
    b |= {(x, y, 1): S("birch_planks") for x in (5, 6) for y in range(10)}
    c = P.costuras(b)
    assert c["quebra"] > 0.8 and c["mancha"] == 0                                    # o resto é o topo do muro, em linha


def test_a_linha_da_obra_diz_qual_par_faz_remendo():
    o = Obra("teste")
    for (x, y, z), s in parede(lambda x, y: "birch_planks" if (x // 2 + y // 2) % 3 == 0 else "spruce_planks").items():
        o.por(x, y, z, s)
    assert "birch com spruce" in linha(o)


def test_comando(capsys):
    assert main(["paleta", "birch_planks", "spruce_planks"]) == 0 and "outro material" in capsys.readouterr().out
    assert main(["paleta", "mud_bricks"]) == 0 and "mistura com ele" in capsys.readouterr().out
    assert main(["paleta", "glass_pane"]) == 1
