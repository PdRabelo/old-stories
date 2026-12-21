"""Maça (uma mão): pancada, pancada de volta; pesado = martelada no chão; carga = maça erguida no alto.
Pancada é de cima, por cima do ombro, quase vertical; a volta é um revés na altura do peito. A martelada pula e cai.

Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
from ..golpe import Golpe
from .axe import golpe_arco, repouso
from .comum import arco, eixo_por, guia

FAMILIA = "mace"
ITENS = {"d": ("mace", 1.1)}

PANCADA = eixo_por((0, 0, -1), (-0.55, -1, 0))   # por cima do ombro direito, quase vertical
REVES = eixo_por((0, 0, -1), (1, -0.12, 0))       # da esquerda para a direita, na altura do peito
VERTICAL = eixo_por((0, 0, -1), (0, -1, 0))


def pancada():
    g = Golpe("mace_1", FAMILIA, 0, nota="Por cima do ombro direito, descendo quase reto: a maça cai pelo peso, o "
                                        "tronco acompanha e o pé esquerdo firma à frente.")
    repouso(g, 0, pernas=True)
    golpe_arco(g, PANCADA, (-135, -5, 60, 80), 0.2,
               ((-10, 30, -6), (4, 6, 0), (16, -18, 4), (16, -22, 4)),
               ((-2, 8, 0), (6, 2, 0), (12, -6, 0), (12, -7, 0)),
               ((-0.35, -0.3, -0.85), (-0.3, -0.7, -0.5), (-0.4, -0.75, 0.4)),
               pos=((0, 0.3, 1), (0, -0.5, -1), (0, -1.5, -1.5), (0, -1.5, -1.5)))
    g.chave(g.p("w"), perna_d=(6, 0, 0), perna_e=(-12, 0, 0))
    g.chave(g.p("a"), "easeOutQuad", perna_d=(8, 0, 2), perna_e=(-18, 0, -2))
    repouso(g, g.p("r"), pernas=True)
    return g


def pancada_de_volta():
    g = Golpe("mace_2", FAMILIA, 1, nota="O revés na altura do peito: a maça cruza o corpo até o ombro esquerdo e "
                                        "volta aberta para a direita, o pé direito pisa à frente; fim aberto e "
                                        "longo (é o golpe que fecha).")
    repouso(g, 0, pernas=True)
    golpe_arco(g, REVES, (-125, 0, 70, 95), 0.15,
               ((0, -48, 4), (4, -4, 0), (6, 40, -4), (6, 48, -4)),
               ((2, -12, 0), (4, -2, 0), (6, 10, 0), (6, 12, 0)),
               ((-0.45, -0.8, 0.3), (-0.3, -0.75, -0.45), (-0.3, -0.55, -0.8)))
    g.chave(g.p("w"), perna_d=(10, 0, 0), perna_e=(-6, 0, 0))
    g.chave(g.p("a"), "easeOutQuad", perna_d=(-24, 0, 2), perna_e=(16, 0, -2))
    g.chave(g.p("r", 0.55), perna_d=(-22, 0, 2), perna_e=(14, 0, -2))
    repouso(g, g.p("r"), pernas=True)
    return g


def martelada():
    g = Golpe("mace_heavy", FAMILIA, -1, nota="Sai da maça erguida: um pulinho no preparo, cai agachado com as "
                                             "pernas abertas e a maça bate no chão à frente (o círculo); a "
                                             "recuperação levanta devagar.")
    m0 = arco(VERTICAL, -175, 0.08)
    g.chave(0, tronco=(-10, 4, 0), quadril=(-4, 2, 0), quadril_pos=(0, 0, 0.5), mao_d=m0,
            lamina_d=guia(m0, VERTICAL, atraso=0.2), mao_e=(-0.55, 0.1, -0.6), perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    m1 = arco(VERTICAL, -178, 0.08)
    g.chave(g.p("w"), "easeOutQuad", tronco=(-16, 4, 0), quadril=(-6, 2, 0), quadril_pos=(0, 2.5, 1), mao_d=m1,
            lamina_d=guia(m1, VERTICAL, atraso=0.2), mao_e=(-0.6, 0.35, -0.5), perna_d=(10, 0, 4),
            perna_e=(10, 0, -4))
    m2 = arco(VERTICAL, -20, 0.1)
    g.chave(g.p("a", 0.4), "easeInQuad", tronco=(6, 0, 0), quadril=(6, 0, 0), quadril_pos=(0, 0.5, -1), mao_d=m2,
            lamina_d=guia(m2, VERTICAL), mao_e=(-0.6, -0.3, -0.6), perna_d=(-8, 0, 6), perna_e=(-8, 0, -6))
    m3 = arco(VERTICAL, 62, 0.1)
    g.chave(g.p("a"), "easeOutQuart", tronco=(24, 0, 0), quadril=(14, 0, 0), quadril_pos=(0, -3.5, -2.5),
            mao_d=m3, lamina_d=guia(m3, VERTICAL), mao_e=(-0.75, -0.6, -0.1), perna_d=(-26, 0, 10),
            perna_e=(-26, 0, -10))
    g.chave(g.p("r", 0.45), "easeOutSine", tronco=(22, 0, 0), quadril=(13, 0, 0), quadril_pos=(0, -3.3, -2.5),
            mao_d=m3, lamina_d=guia(m3, VERTICAL), perna_d=(-24, 0, 10), perna_e=(-24, 0, -10))
    repouso(g, g.p("r"), pernas=True)
    return g


def carga():
    g = Golpe("mace_charge", FAMILIA, None, loop_desde=5, duracao=13,
              nota="Segurando o botão: a maça sobe reta acima da cabeça, a mão livre aberta para o lado; o corpo "
                   "arqueia para trás e respira.")
    repouso(g, 0, pernas=True)
    m0 = arco(VERTICAL, -175, 0.08)
    g.chave(5, "easeOutBack", tronco=(-10, 4, 0), quadril=(-4, 2, 0), quadril_pos=(0, 0, 0.5), mao_d=m0,
            lamina_d=guia(m0, VERTICAL, atraso=0.2), mao_e=(-0.55, 0.1, -0.6), perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    m1 = arco(VERTICAL, -170, 0.08)
    g.chave(9, "easeInOutSine", tronco=(-12, 5, 0), mao_d=m1, lamina_d=guia(m1, VERTICAL, atraso=0.25))
    g.chave(13, "easeInOutSine", tronco=(-10, 4, 0), mao_d=m0, lamina_d=guia(m0, VERTICAL, atraso=0.2))
    return g


def golpes():
    return [pancada(), pancada_de_volta(), martelada(), carga()]


NOTAS = ("Maça (uma mão, libera o escudo). Pancada de cima por cima do ombro e revés na altura do peito; o pesado "
         "pula e martela o chão à frente (o círculo da área).")
