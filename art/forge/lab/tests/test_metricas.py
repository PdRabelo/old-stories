"""As métricas da arena (F3) contra lutas sintéticas com resposta conhecida."""
from __future__ import annotations

from forge.lab import metricas as M


def luta(mob_linhas, eventos, bot=None, bot_tipo="inerte", ticks=None, k0=0, motivo="tempo"):
    n = ticks or len(mob_linhas) + k0
    return {
        "cabecalho": {"id": "t", "mob": "oldstories:wolf", "arena": "plano", "bot": bot_tipo, "semente": 1,
                      "bot_vida_max": 100.0},
        "bot": bot or [[0.5, 0, -7.5, 0, 100, 50, 100, 1]] * n,
        "mobs": [{"tipo": "oldstories:wolf", "principal": True, "k0": k0, "vida_max": 30, "largura": 0.6,
                  "altura": 0.8, "linhas": mob_linhas}],
        "estados": ["-", "bite"],
        "eventos": eventos,
        "fim": {"motivo": motivo, "ticks": n},
    }


def parado_longe(n, flags=1 | 2 | 4):
    return [[0.5, 0, 10.5, 0, 30, flags, 0, -1] for _ in range(n)]


def test_travado_quer_andar_e_nao_anda():
    r = M.analisar(luta(parado_longe(120), []))
    assert any(d.tipo == "travado" for d in r.defeitos)


def test_parado_sem_querer_andar_nao_e_travado():
    r = M.analisar(luta(parado_longe(120, flags=1), []))
    assert not any(d.tipo == "travado" for d in r.defeitos)


def test_oscila():
    linhas = []
    x = 0.5
    for i in range(60):
        x += 0.1 if (i // 5) % 2 == 0 else -0.1      # vai e volta meio bloco a cada 5 ticks
        linhas.append([x, 0, 10.5, 0, 30, 1 | 2, 0, -1])
    r = M.analisar(luta(linhas, []))
    assert any(d.tipo == "oscila" for d in r.defeitos)


def test_tremido_nao_oscila():
    linhas = [[0.5 + (0.03 if i % 2 else -0.03), 0, 10.5, 0, 30, 1 | 2, 0, -1] for i in range(60)]
    assert not any(d.tipo == "oscila" for d in M.analisar(luta(linhas, [])).defeitos)


def test_ameacas_por_minuto_e_maior_trecho():
    ev = []
    for t in (100, 200, 300, 400):
        ev.append({"t": t - 10, "tipo": "golpe", "mob": 0, "golpe": "bite", "indice": 0, "no_bot": True})
        ev.append({"t": t, "tipo": "impacto", "mob": 0, "golpe": "bite#1", "desfecho": "acertou", "no_bot": True,
                   "ameaca": True})
    r = M.analisar(luta(parado_longe(1200 + 1, flags=1), ev))
    assert r.aggro == 0
    assert r.ameacas == 4
    assert abs(r.ameacas_min - 4 / (1201 / 1200)) < 0.01
    assert r.maior_sem_ameaca_s == (1201 - 400) / 20


def test_investida_que_encosta_no_fim_nao_e_erro():
    ev = [{"t": 10, "tipo": "golpe", "mob": 0, "golpe": "charge", "indice": 0, "no_bot": True}]
    ev += [{"t": 20 + i, "tipo": "impacto", "mob": 0, "golpe": f"charge#{i + 1}", "desfecho": "alcance",
            "falta": 3.0 - i * 0.5, "no_bot": True, "ameaca": False} for i in range(5)]
    ev += [{"t": 25, "tipo": "impacto", "mob": 0, "golpe": "charge#6", "desfecho": "acertou", "no_bot": True,
            "ameaca": True}]
    r = M.analisar(luta(parado_longe(100, 1), ev))
    assert not any(d.tipo == "erra_parado" for d in r.defeitos)
    assert r.ameacas == 1


def test_erra_parado_so_com_o_inerte():
    ev = [{"t": 40, "tipo": "golpe", "mob": 0, "golpe": "bite", "indice": 0, "no_bot": True},
          {"t": 50, "tipo": "impacto", "mob": 0, "golpe": "bite#1", "desfecho": "alcance", "falta": 0.4,
           "no_bot": True}]
    assert any(d.tipo == "erra_parado" for d in M.analisar(luta(parado_longe(100, 1), ev)).defeitos)
    assert not any(d.tipo == "erra_parado"
                   for d in M.analisar(luta(parado_longe(100, 1), ev, bot_tipo="fujao")).defeitos)


def test_alvo_perdido_mas_nao_quando_desistiu():
    perto = [[0.5, 0, 2.5, 0, 30, 0, 0, -1] for _ in range(100)]     # a 10 do bot, dentro do follow_range
    linhas = parado_longe(20, 1) + perto
    assert any(d.tipo == "alvo_perdido" for d in M.analisar(luta(linhas, [])).defeitos)
    ev = [{"t": 20, "tipo": "nota", "mob": 0, "texto": "desistiu"}]
    longe = luta(parado_longe(20, 1) + parado_longe(100, 0), [])
    # a 18 blocos (fora do follow_range) largar o alvo é do motor, não defeito
    assert not any(d.tipo == "alvo_perdido" for d in M.analisar(longe).defeitos)
    assert not any(d.tipo == "alvo_perdido" for d in M.analisar(luta(linhas, ev)).defeitos)


def test_volta_para_casa_sob_ataque():
    ev = [{"t": 30, "tipo": "dano_mob", "mob": 0, "valor": 5, "fonte": "indirectMagic", "do_bot": True},
          {"t": 60, "tipo": "nota", "mob": 0, "texto": "desistiu"}]
    r = M.analisar(luta(parado_longe(100, 1), ev, bot_tipo="parado"))
    assert any(d.tipo == "volta_sob_ataque" for d in r.defeitos)


def test_luta_invalida_vira_defeito_e_nao_conta():
    d = luta(parado_longe(100), [])
    d["fim"]["invalida"] = "congelou 3 tick(s) de participante"
    r = M.analisar(d)
    assert r.invalida and [x.tipo for x in r.defeitos] == ["luta_invalida"]
