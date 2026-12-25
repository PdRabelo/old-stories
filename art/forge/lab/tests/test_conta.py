"""As checagens da conta: o piloto (Ceifador) e os alarmes falsos já corrigidos (regressão)."""
import pytest

from forge.lab import conta as C
from forge.lab import contrato as K
from forge.lab import quadros as Q


@pytest.fixture(scope="module")
def ceifador():
    return C.contar("stubble_reaper")


def _avisos(r, checagem):
    return [a for a in r.avisos if a.checagem == checagem]


def test_todos_os_mobs_passam_pela_conta():
    for mob in Q.todos():
        r = C.contar(mob)
        assert r.ficha.id == mob


def test_ceifador_emenda_chute_reap_fecha(ceifador):
    # a F1 dizia que não fechava (60%): era a conta sem o fantasma do servidor. Com o empurrão que o corpo recebe de
    # verdade (conferido no jogo na F2), o chute deixa o alvo a 2,2 e o reap alcança
    linha = next(e for e in ceifador.emendas if e["tipo"] == "spacing")
    assert linha["taxa"] == pytest.approx(1.0)
    assert not any("kick → reap" in a.alvo for a in _avisos(ceifador, "C1"))


def test_ceifador_reap_deixa_o_alvo_no_alcance_do_gancho(ceifador):
    # a F1 dizia "fora de tudo" (mais de 7 blocos); o jogo deixa o alvo a ~4,9, no alcance do gancho
    e = next(e for e in ceifador.ejecoes if e["golpe"] == "reap" and e["fase"] == 1)
    assert 4.5 < e["gap_repouso"] < 5.5
    assert "hook" in e["alcancam"]


def test_ceifador_nenhum_golpe_joga_o_alvo_para_fora_de_tudo(ceifador):
    # a F1 acusava: o ceifo duplo e o giro da fase 2 jogavam o alvo para onde nada alcançava, e a luta parava. No balanço
    # (BALANCO_COMBATE 7) todo golpe deixa o alvo ao alcance de algum outro
    assert [(e["golpe"], e["fase"]) for e in ceifador.ejecoes if not e["alcancam"]] == []


def test_ceifador_gancho_sai_de_longe_demais(ceifador):
    real = next(l["real"] for l in ceifador.faixas if l["golpe"] == "hook")
    assert 5.0 < real < 6.0
    assert any(a.alvo == "hook" for a in _avisos(ceifador, "C7"))


def test_ceifador_alcanca_quem_foge(ceifador):
    # perseguia a 3,58 b/s, mais devagar do que o jogador andando (4,32): bastava andar para trás e atirar
    assert ceifador.ficha.perseguicao * 20 > 5.61        # a corrida do jogador


def test_ceifador_licao_atras_esbarra_na_estaca(ceifador):
    assert any("stake" in a.texto for a in _avisos(ceifador, "C9"))


def test_lobo_bote_alcanca_a_faixa_inteira():
    # regressão: o atrito do primeiro tick do bote é o do chão (o lobo passava do alvo)
    r = C.contar("wolf")
    assert not any(a.alvo == "leap" for a in _avisos(r, "C7"))


def test_javali_investida_once_acerta():
    # regressão: os impactos "once" são tentativas do mesmo impacto, não uma sequência
    r = C.contar("mud_boar")
    assert not _avisos(r, "C0")
    assert not any("nenhum impacto" in a.texto for a in _avisos(r, "C7"))


def test_mordida_dupla_cai_na_invulnerabilidade_do_motor():
    r = C.contar("corrupted_wolf")
    assert any(a.alvo == "bite" for a in _avisos(r, "C0"))


def test_voador_fica_para_a_arena():
    r = C.contar("sky_bell")
    assert not r.bolsos and not r.faixas
    assert any("voador" in a.texto for a in r.achados if a.nivel == "info")


def test_contrato_do_arquivo_e_do_bestiario():
    assert K.carregar("stubble_reaper").patamar == "elite"
    assert K.carregar("stubble_reaper").origem["patamar"].startswith("contratos/")
    lobo = K.carregar("wolf")
    assert lobo.patamar == "comum" and "BESTIARIO" in lobo.origem["patamar"]
    assert "alcateia" in lobo.licao


def test_reacao_lognormal():
    assert C.p_reacao_ate("médio", 10_000) == pytest.approx(1.0, abs=1e-6)
    assert C.p_reacao_ate("médio", 0) == 0.0
    assert C.p_reacao_ate("bom", 300) > C.p_reacao_ate("médio", 300) > C.p_reacao_ate("novato", 300)
    assert C.p_janelas("novato", [], False) == 0.0
    assert C.p_janelas("bom", [(0, 40)], True) == pytest.approx(1.0, abs=1e-3)


def test_vigia_d10_cliente_limpo():
    # a F2 levou o impulso da esquiva para código comum (combat/DodgeImpulse): o pacote client não mexe mais no
    # movimento do jogador
    assert not C.vigia_cliente()
