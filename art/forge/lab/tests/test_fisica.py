"""A conta contra comportamentos conhecidos do motor do jogo (F1; a F2 confere de novo contra o jogo rodando)."""
import pytest

from forge.lab import fisica as F


def test_jogador_andando_e_correndo():
    assert F.blocos_por_segundo(F.velocidade_jogador()) == pytest.approx(4.317, abs=0.002)
    assert F.blocos_por_segundo(F.velocidade_jogador(True)) == pytest.approx(5.612, abs=0.002)


def test_pulo():
    altura, ar = F.pulo()
    assert altura == pytest.approx(1.2522, abs=0.0005)
    assert ar == 12


def test_mob_anda_43_vezes_speed_ao_quadrado():
    for atributo, mod in ((0.24, 1.2), (0.3, 1.15), (0.25, 1.0)):
        s = atributo * mod
        assert F.blocos_por_segundo(F.velocidade_mob(atributo, mod)) == pytest.approx(43.17 * s * s, rel=0.002)


def test_knockback_corta_pela_metade_e_soma():
    # LivingEntity.knockback: v/2 + força na direção; no chão o y vira min(0,4; y/2 + força)
    h, l, y = F.knockback((0.6, 0.0, 0.0), 0.5)
    assert (h, l) == pytest.approx((0.8, 0.0))
    assert y == pytest.approx(0.4)
    h, l, y = F.knockback((0.0, 0.0, 0.1), 0.2, no_chao=False)
    assert h == pytest.approx(0.2) and y == pytest.approx(0.1)          # no ar o y fica
    h, _, _ = F.knockback((0.0, 0.0, 0.0), 1.0, resistencia=0.5)
    assert h == pytest.approx(0.5)


def test_empurrao_do_dano_mais_o_do_json():
    # hurt() empurra 0,4; o applyPush corta pela metade e soma k: 0,2 + k
    for k in (0.05, 0.35, 0.8, 1.2):
        v = F.impacto(k)
        assert v[0] == pytest.approx(0.2 + k)
    assert F.impacto()[0] == pytest.approx(0.4)                         # só o do dano
    assert F.impacto(0.8, 0.2)[2] == pytest.approx(0.6)                 # 0,4 do chão + lift
    assert F.impacto(0.8, empurrao_do_dano=False)[0] == pytest.approx(0.8)


def test_voo_do_reap_do_ceifador():
    t = F.voo(F.impacto(0.8, 0.2))
    assert t.pouso == 16
    assert t.final == pytest.approx(5.88, abs=0.02)
    assert t.chao[0] and not t.chao[1]                                  # 1º tick com o atrito do chão, depois no ar


def test_o_corpo_recebe_um_passo_do_fantasma():
    # conferido no jogo real (F2, suíte de conformidade: cliente de verdade × bot com erro zero, empurrao_parado e
    # empurrao_fraco): o servidor monta (-0,99; 0,60), o fantasma anda um passo (-0,5405; 0,5096) e o pacote leva
    # 1/8000: o corpo recebe (-0,5405; 0,5095)
    v = F.recebido(F.impacto(0.8, 0.2, "out", resistencia=F.RESISTENCIA_REF))
    assert v[0] == pytest.approx(0.5405, abs=1e-9) and v[2] == pytest.approx(0.5095, abs=1e-9)
    t = F.voo(v)
    assert t.final == pytest.approx(3.0430, abs=2e-4)
    assert t.pouso == 14
    assert F.voo(F.recebido(F.impacto(0.35, 0.0, "out", resistencia=F.RESISTENCIA_REF))).final == pytest.approx(
        1.4162, abs=2e-4)
    assert F.ATRASO_EMPURRAO == 2


def test_atrito_do_primeiro_tick_e_o_do_chao():
    # o atrito do tick é o do estado de ANTES do passo: saindo do chão, o primeiro fator é 0,546
    t = F.voo((1.0, 0.0, 0.42))
    assert t.h[1] == pytest.approx(1.0)
    assert t.h[2] == pytest.approx(1.0 + 0.546)


def test_avanco_do_bote_igual_ao_groundtravel():
    assert F.avanco_lunge(1.0, 0.0, 1) == pytest.approx(1.0)
    assert F.avanco_lunge(1.0, 0.0, 2) == pytest.approx(1.546)
    assert F.avanco_lunge(1.0, 0.34, 4) == pytest.approx(1 + 0.546 + 0.546 * 0.91 + 0.546 * 0.91 ** 2)


def test_custo_de_esquivas_em_cadeia():
    r = F.RegrasEsquiva()
    assert F.custo_esquivas(r, [12, 12]) == [30.0, 45.0, 60.0]
    assert F.custo_esquivas(r, [40]) == [30.0, 30.0]                    # fora da janela de fadiga


def test_esquiva_substitui_a_velocidade():
    r = F.RegrasEsquiva()
    t = F.esquiva(r, segurando=False)
    assert t.h[1] == pytest.approx(1.1)                                 # o impulso, não somado
    assert t.pouso is not None and t.pouso <= 6


def test_alcance_do_impacto():
    assert F.alcance_impacto(0.6) == pytest.approx(2.04 ** 0.5 - 0.6 + 0.6)
