"""Adaga (uma mão): quatro cortes curtos e rápidos (o último com passo); pesado = estocada agachada (a das costas);
carga = agachado com a adaga recolhida na cintura. Pouco corpo nos cortes: é o pulso e o ombro, não o tronco.

Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
from ..golpe import Golpe
from .axe import golpe_arco, repouso
from .comum import GolpeMundo, eixo_por

FAMILIA = "dagger"
ITENS = {"d": ("iron_sword", 0.62)}

CORTE = eixo_por((0, 0, -1), (-1, -0.25, 0))        # da direita para a esquerda, caindo um pouco
VOLTA = eixo_por((0, 0, -1), (1, 0.3, 0))           # da esquerda para a direita, subindo
DESCE = eixo_por((0, 0, -1), (-0.7, -1, 0))         # de cima à direita para baixo
LARGO = (0, 1, 0)                                    # o corte final, horizontal e largo

ESQ_GUARDA = (-0.3, -0.6, -0.75)
ESQ_TRAS = (-0.35, -0.8, 0.4)

AGACHADO = dict(quadril=(10, 6, 0), quadril_pos=(0, -1.8, 1), tronco=(6, 20, 0), mao_d=(0.35, -0.72, 0.6),
                mao_e=(-0.15, -0.5, -0.85), perna_d=(16, 0, 0), perna_e=(-22, 0, 0))


def corte(nome, indice, ax, angs, troncos, quadris, nota, baixo=0.3):
    g = Golpe(nome, FAMILIA, indice, nota=nota)
    repouso(g, 0)
    golpe_arco(g, ax, angs, baixo, troncos, quadris, (ESQ_GUARDA, ESQ_GUARDA, ESQ_TRAS),
               pos=((0, 0, 0.5), (0, 0, -0.5), (0, -0.3, -1), (0, -0.3, -1)))
    repouso(g, g.p("r"))
    return g


def corte_final():
    g = Golpe("dagger_4", FAMILIA, 3, nota="Fecha a sequência: um corte largo da direita para a esquerda com o "
                                          "corpo todo e um passo à frente; recuperação mais longa.")
    repouso(g, 0, pernas=True)
    golpe_arco(g, LARGO, (-110, 0, 75, 100), 0.3,
               ((0, 42, -4), (4, 0, 0), (6, -44, 4), (6, -50, 4)),
               ((2, 12, 0), (6, 0, 0), (8, -10, 0), (8, -12, 0)),
               ((-0.35, -0.5, -0.8), (-0.3, -0.75, -0.4), (-0.45, -0.7, 0.45)),
               pos=((0, -0.5, 1), (0, -1, -1.5), (0, -1.2, -2.5), (0, -1.2, -2.5)))
    g.chave(g.p("w"), perna_d=(8, 0, 0), perna_e=(-8, 0, 0))
    g.chave(g.p("a"), "easeOutQuad", perna_d=(-24, 0, 2), perna_e=(16, 0, -2))
    g.chave(g.p("r", 0.5), perna_d=(-22, 0, 2), perna_e=(14, 0, -2))
    repouso(g, g.p("r"), pernas=True)
    return g


def estocada():
    g = GolpeMundo("dagger_heavy", FAMILIA, -1, nota="Sai do agachado da carga: se joga para a frente e enfia a "
                                                    "adaga reta, de baixo para cima (a das costas); fica estendido "
                                                    "e volta.")
    g.chave(0, lamina_d=(0.0, 0.05, -1.0), **AGACHADO)
    g.chave(g.p("w"), "easeOutCubic", quadril=(12, 4, 0), quadril_pos=(0, -2, 1.5), tronco=(8, 24, 0),
            mao_d=(0.38, -0.7, 0.62), lamina_d=(0.0, 0.05, -1.0), mao_e=(-0.1, -0.45, -0.88))
    g.chave(g.p("a"), "easeOutBack", quadril=(14, -6, 0), quadril_pos=(0, -1.8, -3.5), tronco=(4, -22, 0),
            mao_d=(0.05, -0.3, -0.95), lamina_d=(0.0, 0.18, -1.0), mao_e=(-0.45, -0.7, 0.5),
            perna_d=(-34, 0, 2), perna_e=(26, 0, -2))
    g.chave(g.p("r", 0.4), "easeInOutSine", quadril=(12, -5, 0), quadril_pos=(0, -1.6, -3.2), tronco=(4, -20, 0),
            mao_d=(0.08, -0.36, -0.93), lamina_d=(0.0, 0.12, -1.0), perna_d=(-30, 0, 2), perna_e=(22, 0, -2))
    g.chave(g.p("r"), "easeInOutSine", quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0),
            mao_d=(0.06, -0.95, -0.3), lamina_d=(0.0, -0.15, -1.0), mao_e=(-0.05, -1.0, -0.08),
            perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    return g


def carga():
    g = GolpeMundo("dagger_charge", FAMILIA, None, loop_desde=4, duracao=12,
                   nota="Segurando o botão: agacha, a adaga recolhida na cintura apontando o alvo, a mão livre "
                        "adiante; o corpo balança baixo, pronto para o bote.")
    g.chave(0, quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), mao_d=(0.06, -0.95, -0.3),
            lamina_d=(0.0, -0.15, -1.0), mao_e=(-0.05, -1.0, -0.08), perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    g.chave(4, "easeOutBack", lamina_d=(0.0, 0.05, -1.0), **AGACHADO)
    g.chave(8, "easeInOutSine", quadril=(11, 6, 0), quadril_pos=(0, -2.1, 1), tronco=(7, 21, 0),
            mao_d=(0.36, -0.7, 0.62), lamina_d=(0.0, 0.05, -1.0))
    g.chave(12, "easeInOutSine", quadril=AGACHADO["quadril"], quadril_pos=AGACHADO["quadril_pos"],
            tronco=AGACHADO["tronco"], mao_d=AGACHADO["mao_d"], lamina_d=(0.0, 0.05, -1.0))
    return g


def golpes():
    return [
        corte("dagger_1", 0, CORTE, (-80, 0, 55, 70), ((0, 22, -3), (3, 2, 0), (4, -22, 2), (4, -26, 2)),
              ((0, 6, 0), (3, 0, 0), (4, -5, 0), (4, -6, 0)),
              "Corte curto da direita para a esquerda, caindo um pouco; pouco tronco, é o ombro."),
        corte("dagger_2", 1, VOLTA, (-85, 0, 55, 72), ((2, -24, 3), (3, -2, 0), (2, 22, -3), (2, 26, -3)),
              ((2, -6, 0), (3, 0, 0), (3, 5, 0), (3, 6, 0)),
              "A volta: da esquerda para a direita, subindo, com o dorso da mão na frente."),
        corte("dagger_3", 2, DESCE, (-95, 0, 55, 70), ((-4, 18, -4), (4, 2, 0), (8, -16, 3), (8, -20, 3)),
              ((-2, 5, 0), (4, 0, 0), (6, -4, 0), (6, -5, 0)),
              "De cima à direita para baixo, cortando em diagonal.", baixo=0.25),
        corte_final(), estocada(), carga()]


NOTAS = ("Adaga (uma mão, libera o escudo). Quatro cortes curtos que trocam de direção (direita, volta, de cima, e o "
         "largo com passo que fecha); o pesado é a estocada agachada, que vale o dobro pelas costas.")
