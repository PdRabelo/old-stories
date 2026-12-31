"""A calculadora de balanço (docs/CLASSES_MAGO.md 10.1): o personagem igual ao do jogo, a contagem de acertos igual à
do motor, a simulação com as contas que dá para fazer de cabeça."""
import pytest

from forge.lab import calc as K


def test_personagem_nivel_5_igual_ao_jogo():
    # 12 pontos de atributo, 2/3 em INT (8) + a base 1; o Cajado de balsa (INT 3) dá 11 de Poder e 10 de mana
    p = K.personagem(5)
    assert p.atributos["intelligence"] == 9
    assert p.poder == pytest.approx(9 * 0.7 + 11)
    assert p.mana_max == pytest.approx(50 + 3 * 4 + 8 * 9 + 10)
    assert p.regen == pytest.approx(1.0 + 0.2 * 9)


def test_valor_soma_as_formas():
    p = K.personagem(5)
    assert K.valor({"base": 5, "per_int": 1.0}, p) == pytest.approx(14)
    assert K.valor({"base": 3, "per": {"int": 0.6}}, p) == pytest.approx(3 + 5.4)
    assert K.valor({"power": 50}, p) == pytest.approx(0.5 * p.poder)
    assert K.valor(7, p) == 7


def test_disparos_e_intervalo_como_o_motor():
    # Ira de Thor: a cada 4 ticks a partir do 4, fase ativa de 80 ticks, intervalo 4: 19 acertos no alvo parado
    assert len(K.no_mesmo_alvo(K.disparos({"tick": 4, "every": 4}, 80), 4)) == 19
    # Tremor: a cada tick, intervalo 200: um acerto só
    assert K.no_mesmo_alvo(K.disparos({"tick": 2, "every": 1}, 10), 200) == [2]
    # sem "every": só o tick dele, se couber na fase
    assert K.disparos({"tick": 12}, 16) == [12]
    assert K.disparos({"tick": 20}, 16) == []


def test_skills_do_json():
    f = K.Fonte()
    thor = f.skill("oldstories:thor_wrath", 1)
    assert [len(a.momentos) for a in thor.acertos] == [1, 19]
    blast = f.skill("oldstories:arcane_blast", 1)
    assert [a.momentos for a in blast.acertos] == [[0], [12]]
    assert blast.conjuracao == 10 and blast.recarga == 140
    jato = f.skill("oldstories:water_jet", 1)
    assert jato.acertos[0].status == {"oldstories:wet": 160}
    barreira = f.skill("oldstories:arcane_barrier", 1)
    assert barreira.escudo and barreira.dano(K.personagem(5)) == 0


def test_build_gasta_na_ordem_e_pula_o_que_nao_da():
    b = K.Build("oldstories:mage", 5, ["oldstories:arcane_blast", "oldstories:arcane_bolt", "oldstories:arcane_bolt",
                                       "oldstories:arcane_blast", "oldstories:fireball", "oldstories:arcane_bolt"])
    ranks, sobra, pulados = b.ranks(5, K.Fonte())
    # Explosão pede Projétil 2: pulada no começo, entra depois dos dois pontos no Projétil
    assert ranks == {"oldstories:arcane_bolt": 2, "oldstories:arcane_blast": 1}
    assert sobra == 0
    assert "oldstories:arcane_blast" in pulados


def test_spam_sozinho_no_regime_e_a_regeneracao():
    # só uma skill de spam (4 de mana, 14 de dano, sem recarga): depois de secar, cada 4 de mana regenerada vira um tiro
    #  montada aqui (o Projétil de verdade mudou na C4): 4 de mana, 14 de dano, sem recarga
    p = K.personagem(5)
    bolt = K.SkillCalc("bolt", "Projétil", 1, 1, 4, 0, 0, [K.Acerto(14, [0], False, "arcane")])
    luta = K.simular(p, [bolt], K.REGIME_ATE, combos=False)
    assert luta.dps(K.REGIME_DE, K.REGIME_ATE) == pytest.approx(p.regen / 4 * 14, rel=0.03)
    # cheio, ele solta um tiro a cada recarga global: 14 / 0,6 s
    assert luta.dps(0, 20 * K.GCD) == pytest.approx(14 / (K.GCD / 20))
    assert luta.secou is not None


def test_reacao_consome_o_estado_e_soma_o_dano():
    p = K.personagem(5)
    molha = K.SkillCalc("molha", "Molha", 1, 1, 0, 40, 0, [K.Acerto(10, [0], False, "water", {"oldstories:wet": 100})])
    pedra = K.SkillCalc("pedra", "Pedra", 1, 1, 0, 40, 0, [K.Acerto(10, [0], False, "earth")])
    lama = K.SkillCalc("lama", "Lama", 1, 1, 0, 0, 0, [K.Acerto(50, [0], True, "none")])
    reac = [K.Reacao("mud", "oldstories:wet", "earth", True, lama)]
    com = K.simular(p, [molha, pedra], 200, combos=True, reac=reac)
    sem = K.simular(p, [molha, pedra], 200, combos=False, reac=reac)
    assert com.por_skill.get("↳ Lama", 0) > 0
    assert sem.por_skill.get("↳ Lama", 0) == 0
    assert com.dano() > sem.dano()
