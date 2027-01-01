"""A checagem de casas parecidas (mesa/repeticao.py): pega a cópia disfarçada e deixa passar as casas do ensaio, que
foram desenhadas uma a uma."""

import itertools

import pytest

from mesa.__main__ import VITRINES
from mesa.dados import carregar
from mesa.repeticao import CUIDADO, LIMITE, comparar, conferir, folha, forma_de, formas


def casa(w, d, h, telha="spruce", ala=None, parede="white_terracotta"):
    """Uma caixa com telhado em V, com ou sem uma ala."""
    b = {}
    for x in range(w):
        for z in range(d):
            for y in range(h):
                if x in (0, w - 1) or z in (0, d - 1):
                    b[(x, y, z)] = f"minecraft:{parede}"
            b[(x, h + min(x, w - 1 - x) + 1, z)] = f"minecraft:{telha}_stairs"
    for x, z in itertools.product(range(ala[0]), range(ala[1])) if ala else ():
        b[(w + x, h - 1, 2 + z)] = "minecraft:brick_slab"
        b[(w + x, 0, 2 + z)] = "minecraft:cobblestone"
    return b


@pytest.mark.parametrize("nome, copia", [
    ("telhado de outra cor", casa(9, 11, 5, "dark_oak")),
    ("dois blocos mais longa", casa(9, 13, 5)),
    ("menor", casa(7, 9, 4)),
    ("girada", {(z, y, x): s for (x, y, z), s in casa(9, 11, 5).items()}),
])
def test_pega_a_copia_disfarcada(nome, copia):
    assert comparar(forma_de("a", casa(9, 11, 5)), forma_de("b", copia)).nota >= LIMITE, nome


def test_forma_diferente_passa():
    a = forma_de("a", casa(9, 11, 5))
    for b in (casa(9, 11, 5, "dark_oak", ala=(7, 7)), casa(6, 18, 9)):
        assert comparar(a, forma_de("b", b)).nota < CUIDADO + 0.05


def test_ensaio(tmp_path):
    fs, pulou = formas(carregar(VITRINES / "ensaio"))
    assert not pulou and len(fs) >= 10
    pares = {frozenset((a.id, b.id)): comparar(a, b) for a, b in itertools.combinations(fs, 2)}
    iguais = {tuple(sorted(k)) for k, p in pares.items() if p.nota >= LIMITE}
    assert iguais == {("portao_leste", "portao_sul")}          # os portões da granja são o mesmo desenho, de propósito
    r = conferir(fs)
    assert r.ruins and folha(r, tmp_path / "f.png").exists()


def test_rua_em_fila():
    fs = [forma_de(f"c{i}", casa(5 + i, 9, 4), lugar="lugar:vau", pos=(20 * i, 0), rot=0) for i in range(5)]
    assert any("mesma rotação" in a for a in conferir(fs).avisos)
    for f in fs:
        f.rot = None                                            # de lote: cada uma foi escrita para o chão dela
    assert not any("mesma rotação" in a for a in conferir(fs).avisos)
