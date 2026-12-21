"""Adagas duplas (uma em cada mão): todo golpe é "pá-pá", a direita no ativo e a esquerda ``offhand.delay`` ticks
depois (o JSON da família manda o tempo). Pesado = corte em X; carga = agachado com as adagas cruzadas.

Cada mão tem as próprias chaves (mao_d/lamina_d e mao_e/lamina_e em tempos diferentes); o tronco é um só e vai de um
lado para o outro, levando a mão que corta e já armando a outra.

Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
from ..golpe import Golpe
from .comum import arco, eixo_por, espelho_v, guia
from .sword import LAMINA_REPOUSO, MAO_REPOUSO

FAMILIA = "dual_daggers"
ITENS = {"d": ("iron_sword", 0.62), "e": ("iron_sword", 0.62)}

ESQ_REPOUSO = espelho_v(MAO_REPOUSO)
LAMINA_E_REPOUSO = espelho_v(LAMINA_REPOUSO)


def repouso(g, t, ease="easeInOutSine", pernas=False):
    canais = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), mao_d=MAO_REPOUSO,
                  lamina_d=LAMINA_REPOUSO, mao_e=ESQ_REPOUSO, lamina_e=LAMINA_E_REPOUSO)
    if pernas:
        canais.update(perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    return g.chave(t, ease, **canais)


def mao(g, lado, t, ax, ang, ease="easeInOutSine", baixo=0.3, atraso=0.0):
    m = arco(ax, ang, baixo)
    return g.chave(t, ease, **{f"mao_{lado}": m, f"lamina_{lado}": guia(m, ax, atraso=atraso)})


def pa_pa(g, ax_d, ax_e, angs=(-80, 0, 55, 70), baixo=0.3):
    """As duas mãos: a direita corta no ativo, a esquerda ``delay`` ticks depois; cada uma volta ao repouso no fim."""
    a0, a1, a2, a3 = angs
    W, A, d = g.W, g.A, g.offhand["delay"]
    mao(g, "d", W, ax_d, a0, "easeOutCubic", baixo, 0.1)
    mao(g, "d", W + A * 0.5, ax_d, a1, "easeInQuad", baixo)
    mao(g, "d", W + A, ax_d, a2, "easeOutQuad", baixo)
    mao(g, "d", W + A + 1.2, ax_d, a3, "easeOutCubic", baixo, 0.3)
    # a esquerda arma enquanto a direita corta e solta logo depois
    g.chave(W, "easeOutCubic", mao_e=(-0.35, -0.55, -0.75), lamina_e=(-0.1, 0.1, -1.0))
    mao(g, "e", W + d - 0.8, ax_e, a0, "easeOutCubic", baixo, 0.1)
    mao(g, "e", W + d + A * 0.5, ax_e, a1, "easeInQuad", baixo)
    mao(g, "e", W + d + A, ax_e, a2, "easeOutQuad", baixo)
    mao(g, "e", min(g.fim - 1, W + d + A + 1.2), ax_e, a3, "easeOutCubic", baixo, 0.3)


def golpe_l(nome, indice, ax_d, ax_e, troncos, nota, pernas=None, baixo=0.3):
    g = Golpe(nome, FAMILIA, indice, nota=nota)
    repouso(g, 0, pernas=bool(pernas))
    pa_pa(g, ax_d, ax_e, baixo=baixo)
    W, A, d = g.W, g.A, g.offhand["delay"]
    for t, tronco, quadril in zip((W, W + A, W + d + A), *troncos):
        g.chave(t, "easeOutQuad", tronco=tronco, quadril=quadril)
    if pernas:
        for t, (pd, pe) in zip((W, W + A, W + d + A), pernas):
            g.chave(t, "easeOutQuad", perna_d=pd, perna_e=pe)
    repouso(g, g.fim, pernas=bool(pernas))
    return g


def corte_em_x():
    g = Golpe("dual_daggers_heavy", FAMILIA, -1, nota="As duas adagas sobem em V acima da cabeça e descem cruzando "
                                                     "na frente: a direita de cima à direita para baixo à esquerda, "
                                                     "a esquerda logo depois no sentido oposto; termina agachado com "
                                                     "os braços cruzados baixos.")
    ax_d = eixo_por((0, 0, -1), (-0.8, -1, 0))
    ax_e = eixo_por((0, 0, -1), (0.8, -1, 0))
    W, A, d = g.W, g.A, g.offhand["delay"]
    # sai do agachado da carga
    g.chave(0, quadril=(8, 0, 0), quadril_pos=(0, -1.5, 0.5), tronco=(6, 0, 0), mao_d=(-0.3, -0.45, -0.85),
            lamina_d=(0.4, 0.6, -0.5), mao_e=(0.3, -0.45, -0.85), lamina_e=(-0.4, 0.6, -0.5),
            perna_d=(10, 0, 0), perna_e=(-12, 0, 0))
    g.chave(W, "easeOutCubic", quadril=(-4, 0, 0), quadril_pos=(0, 0.8, 1), tronco=(-10, 0, 0),
            perna_d=(4, 0, 0), perna_e=(-4, 0, 0))
    mao(g, "d", W, ax_d, -120, "easeOutCubic", 0.25, 0.1)
    mao(g, "e", W, ax_e, -120, "easeOutCubic", 0.25, 0.1)
    mao(g, "d", W + A * 0.5, ax_d, 0, "easeInQuad", 0.25)
    mao(g, "d", W + A, ax_d, 60, "easeOutQuad", 0.25)
    mao(g, "d", W + A + 3, ax_d, 72, "easeOutCubic", 0.25, 0.3)
    mao(g, "e", W + d - 0.5, ax_e, -110, "easeInOutSine", 0.25, 0.1)
    mao(g, "e", W + d + A * 0.5, ax_e, 0, "easeInQuad", 0.25)
    mao(g, "e", W + d + A, ax_e, 60, "easeOutQuad", 0.25)
    mao(g, "e", W + d + A + 3, ax_e, 72, "easeOutCubic", 0.25, 0.3)
    g.chave(W + A, "easeOutQuad", quadril=(8, -4, 0), quadril_pos=(0, -1, -1.5), tronco=(10, -10, 0),
            perna_d=(-18, 0, 2), perna_e=(12, 0, -2))
    g.chave(W + d + A, "easeOutQuad", quadril=(14, 0, 0), quadril_pos=(0, -2.5, -2), tronco=(14, 6, 0),
            perna_d=(-24, 0, 3), perna_e=(16, 0, -3))
    g.chave(W + d + A + 4, "easeOutSine", quadril=(13, 0, 0), quadril_pos=(0, -2.3, -2), tronco=(12, 4, 0))
    repouso(g, g.fim, pernas=True)
    return g


def carga():
    g = Golpe("dual_daggers_charge", FAMILIA, None, loop_desde=4, duracao=12,
              nota="Segurando o botão: agacha com as duas adagas cruzadas na frente do peito, as pontas para cima e "
                   "para fora; balança baixo.")
    repouso(g, 0, pernas=True)
    g.chave(4, "easeOutBack", quadril=(8, 0, 0), quadril_pos=(0, -1.5, 0.5), tronco=(6, 0, 0),
            mao_d=(-0.3, -0.45, -0.85), lamina_d=(0.4, 0.6, -0.5), mao_e=(0.3, -0.45, -0.85),
            lamina_e=(-0.4, 0.6, -0.5), perna_d=(10, 0, 0), perna_e=(-12, 0, 0))
    g.chave(8, "easeInOutSine", quadril=(9, 0, 0), quadril_pos=(0, -1.8, 0.5), mao_d=(-0.32, -0.42, -0.85),
            mao_e=(0.32, -0.42, -0.85))
    g.chave(12, "easeInOutSine", quadril=(8, 0, 0), quadril_pos=(0, -1.5, 0.5), mao_d=(-0.3, -0.45, -0.85),
            mao_e=(0.3, -0.45, -0.85))
    return g


def golpes():
    horiz_d = eixo_por((0, 0, -1), (-1, -0.2, 0))
    horiz_e = eixo_por((0, 0, -1), (1, -0.2, 0))
    desce_d = eixo_por((0, 0, -1), (-0.8, -1, 0))
    desce_e = eixo_por((0, 0, -1), (0.8, -1, 0))
    reves_d = eixo_por((0, 0, -1), (1, 0.15, 0))
    reves_e = eixo_por((0, 0, -1), (-1, 0.15, 0))
    return [
        golpe_l("dual_daggers_1", 0, horiz_d, horiz_e,
                (((0, 22, -2), (3, -20, 2), (3, 20, -2)), ((0, 6, 0), (3, -5, 0), (3, 5, 0))),
                "Pá-pá na horizontal: a direita corta para a esquerda e o tronco já arma a esquerda, que volta "
                "para a direita."),
        golpe_l("dual_daggers_2", 1, desce_d, desce_e,
                (((-6, 18, -4), (8, -16, 3), (8, 16, -3)), ((-2, 5, 0), (5, -4, 0), (5, 4, 0))),
                "Pá-pá de cima: cada adaga desce em diagonal de fora para dentro, uma depois da outra.", baixo=0.25),
        golpe_l("dual_daggers_3", 2, reves_d, reves_e,
                (((2, -26, 3), (4, 22, -3), (6, -18, 3)), ((2, -6, 0), (4, 5, 0), (6, -4, 0))),
                "Fecha a sequência: os dois reveses, os braços cruzam no preparo e abrem, com um passo à frente.",
                pernas=(((6, 0, 0), (-6, 0, 0)), ((-14, 0, 2), (10, 0, -2)), ((-20, 0, 2), (14, 0, -2)))),
        corte_em_x(), carga()]


NOTAS = ("Adagas duplas (uma em cada mão). Cada golpe é pá-pá: a direita no ativo e a esquerda três ticks depois "
         "(rastro laranja). Horizontal, de cima, revés com passo; o pesado é o corte em X.")
