"""O laboratório aceita qualquer arma: resolver o pedido, a mão esquerda e o requisito pago com os mesmos pontos."""
from __future__ import annotations

import pytest

from forge.lab import armas as AR
from forge.lab import cerebro as C


def test_item_conjunto_e_padrao():
    assert [a.rotulo for a in AR.resolver(["iron_mace"])] == ["iron_mace"]
    ferro = {a.rotulo: a for a in AR.resolver(["ferro"])}
    assert {a.familia for a in ferro.values()} == {"sword", "greatsword", "axe", "mace", "spear", "dagger",
                                                   "dual_daggers", "katar"}
    assert {a.rotulo for a in AR.resolver(["iron_*"])} < set(ferro)
    assert len(AR.resolver(["iron_mace", "iron_*", "iron_mace"])) == len(AR.resolver(["iron_*"]))


def test_mao_esquerda():
    assert AR.uma("iron_mace").offhand == AR.ESCUDO
    assert AR.uma("iron_greatsword").offhand is None
    assert AR.uma("iron_mace+nada").offhand is None
    par = AR.uma("iron_dagger+iron_dagger")
    assert (par.familia, par.offhand) == ("dual_daggers", "oldstories:iron_dagger")


def test_pedido_invalido():
    for ruim in ("nao_existe", "gnarled_staff", "iron_mace+nao_existe"):
        with pytest.raises(AR.ArmaInvalida):
            AR.resolver([ruim])


def test_requisito_pago_sem_mudar_o_total():
    # nível 2: 3 pontos (força 2, vitalidade 1); o espadão pede força 4, a adaga agilidade 3
    esp = C.personagem(2, "lab_guerreiro", arma=AR.uma("iron_greatsword"))
    assert esp["pontos"] == {"strength": 3}
    ad = C.personagem(2, "lab_guerreiro", arma=AR.uma("iron_dagger"))["pontos"]
    assert ad["agility"] == 2 and sum(ad.values()) == 3
    # com folga, nada muda
    assert C.personagem(6, "lab_guerreiro", arma=AR.uma("iron_greatsword"))["pontos"] == C.pontos_de(6, "lab_guerreiro")
    with pytest.raises(AR.ArmaInvalida):
        C.personagem(1, "lab_guerreiro", arma=AR.uma("iron_greatsword"))


def test_todo_kit_de_arma_tem_o_golpe():
    for a in AR.resolver([i for i in AR.disponiveis()]):
        golpe = C.kit_completo("lab_guerreiro", 6, arma=a)[-1]
        assert golpe["tipo"] == "golpe" and golpe["id"] == f"oldstories:{a.familia}"
