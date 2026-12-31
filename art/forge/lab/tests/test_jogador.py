"""As métricas do jogador e as peças do cérebro da F4, contra casos com resposta conhecida."""
from __future__ import annotations

import math

from forge.lab import cerebro as C
from forge.lab import jogador as J


def luta(n, eventos, oportunidade=0.0, cerebro=None, motivo="tempo", vida=100.0):
    bot = [[0.5, 0, -7.5, 0, vida, 50, 100, 1, oportunidade, 0, 0.0] for _ in range(n)]
    h = {"id": "t", "mob": "oldstories:wolf", "arena": "plano", "bot": "cerebro" if cerebro else "inerte",
         "semente": 1, "bot_vida_max": 100.0}
    if cerebro:
        h["cerebro"] = cerebro
    return {
        "cabecalho": h,
        "bot": bot,
        "mobs": [{"tipo": "oldstories:wolf", "principal": True, "k0": 0, "vida_max": 30, "largura": 0.6,
                  "altura": 0.8, "linhas": [[0.5, 0, 0.5, 0, 30, 1, 0, -1] for _ in range(n)]}],
        "estados": ["-"],
        "eventos": eventos,
        "fim": {"motivo": motivo, "ticks": n},
    }


def test_sem_ameaca_nem_oportunidade_e_ar_morto_inteiro():
    j = J.analisar(luta(200, []))
    assert j.estados["ar_morto"] == 1.0
    assert j.ar_morto_max_s == 10.0


def test_oportunidade_sem_ameaca_e_janela():
    j = J.analisar(luta(200, [], oportunidade=0.2))
    assert j.estados["janela"] == 1.0


def test_pressao_olha_os_20_ticks_seguintes():
    ev = [{"t": 100, "tipo": "impacto", "golpe": "bite#1", "desfecho": "acertou", "no_bot": True, "ameaca": True,
           "dano_nominal": 10.0}]
    p = J.pressao(luta(200, ev), 100.0)
    assert p[79] == 0.0 and p[80] == 0.1 and p[99] == 0.1 and p[100] == 0.0
    j = J.analisar(luta(200, ev))
    assert math.isclose(j.estados["perigo"], 20 / 200)
    assert math.isclose(j.ar_morto_max_s, 100 / 20)      # ticks 0 a 79 (80) e 100 a 199 (100)


def test_impacto_sem_ameaca_nao_pressiona():
    ev = [{"t": 100, "tipo": "impacto", "golpe": "bite#1", "desfecho": "alcance", "no_bot": True, "ameaca": False,
           "dano_nominal": 10.0}]
    assert max(J.pressao(luta(200, ev), 100.0)) == 0.0


def test_placar_vitoria_e_dano():
    ev = [{"t": 10, "tipo": "dano_bot", "valor": 25.0}]
    j = J.analisar(luta(100, ev, motivo="vitoria"))
    assert math.isclose(j.placar, 1.75)
    j = J.analisar(luta(100, ev, motivo="derrota"))
    assert math.isclose(j.placar, 0.75)


def test_esquiva_conta_so_a_que_saiu_e_casa_pelo_inicio():
    ev = [{"t": 50, "tipo": "golpe", "mob": 0, "golpe": "bite"},
          {"t": 62, "tipo": "esquivou", "motivo": "desconhecido bite@50"},
          {"t": 62, "tipo": "esquiva_corpo"},
          {"t": 63, "tipo": "impacto", "mob": 0, "golpe": "bite#1", "desfecho": "bloqueado", "no_bot": True,
           "esquivando": True},
          {"t": 120, "tipo": "golpe", "mob": 0, "golpe": "bite"},
          {"t": 133, "tipo": "impacto", "mob": 0, "golpe": "bite#1", "desfecho": "acertou", "no_bot": True},
          {"t": 135, "tipo": "esquivou", "motivo": "desconhecido bite@120"},      # tarde: depois do impacto
          {"t": 135, "tipo": "esquiva_corpo"},
          {"t": 190, "tipo": "esquivou", "motivo": "desconhecido bite@180"}]      # o corpo recusou: não conta
    j = J.analisar(luta(300, ev, cerebro={"nivel": "novato", "estilo": "colado", "ponto": "meio"}))
    assert [(t, ok, dt) for t, _, ok, dt in j.esquivas] == [(62, True, 1), (135, False, -2)]


def test_previsao_da_esquiva_nos_extremos():
    p = {"reacao_ms": 450, "reacao_disp": 0.0, "erro": 0.0, "ping_ms": 0}
    # reação de 9 ticks, golpe percebido 1 tick depois de começar: a esquiva chega no tick 10 e cobre do 10 ao 14
    assert J.previsao_esquiva(p, 10, n=2000) > 0.6       # tremor 0 ou +1 (2/3): cobre; -1 vira 0
    assert J.previsao_esquiva(p, 9, n=2000) == 0.0       # o golpe veio antes da esquiva
    assert J.previsao_esquiva(p, 16, n=2000) == 0.0      # a janela (5 ticks) já fechou


def test_parametros_nos_extremos_da_faixa():
    bom = C.parametros("medio", "favoravel")
    ruim = C.parametros("medio", "desfavoravel")
    assert bom["reacao_ms"] == 280 and ruim["reacao_ms"] == 360
    assert bom["giro_gps"] == 600 and ruim["giro_gps"] == 400      # o lado bom do giro é o maior
    assert C.parametros("medio", "meio")["reacao_ms"] == 320
    assert C.parametros("oraculo")["memoria"] == "oraculo"


def test_personagem_de_referencia():
    assert C.personagem(6)["pontos"] == {"intelligence": 10, "vitality": 5}
    assert C.personagem(15)["pontos"] == {"intelligence": 28, "vitality": 14}
    assert C.personagem(1) == {"variante": "referencia", "pontos": {}, "equipamento": {}}
    assert C.personagem(2)["equipamento"] == {"mainhand": "oldstories:gnarled_staff"}


def test_kit_do_mago_derivado_do_json():
    kit = {s["tipo"]: s for s in C.kit("mage")}  # o mago: só três
    assert set(kit) == {"projetil", "area_propria", "defesa"}
    assert kit["projetil"]["alcance"] == 6.0 and kit["projetil"]["velocidade"] == 0.9
    assert kit["area_propria"]["conjuracao"] == 10 and kit["area_propria"]["recarga"] == 140


def test_conhecimento_do_decorou_em_centro_a_centro():
    c = C.conhecimento("stubble_reaper")
    assert c["reap"][0]["t"] == 22
    assert 3.0 < c["reap"][0]["alcance"] < 4.0
