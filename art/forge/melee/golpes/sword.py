"""Espada: corte horizontal, corte de volta, estocada; pesado = corte de cima com passo; carga = espada erguida.

Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
import numpy as np

from ..golpe import Golpe
from .comum import guia


FAMILIA = "sword"

# repouso: o braço da arma um pouco à frente, a lâmina para a frente (como o jogo segura o item)
MAO_REPOUSO = (0.06, -0.95, -0.3)
LAMINA_REPOUSO = (0.0, -0.15, -1.0)
ESQ_REPOUSO = (-0.05, -1.0, -0.08)

# o revés corta em diagonal, de cima à esquerda para baixo à direita: o eixo do giro
REVES = tuple(np.cross((-0.6, 0.55, -0.6), (0.65, -0.35, -0.65)) / np.linalg.norm(
    np.cross((-0.6, 0.55, -0.6), (0.65, -0.35, -0.65))))

# a espada erguida (carga e começo do pesado)
MAO_ALTO = (0.15, 0.95, 0.25)
LAMINA_ALTO = (0.05, -0.3, 1.0)


def repouso(g, t, ease="easeInOutSine"):
    return g.chave(t, ease, quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0),
                   mao_d=MAO_REPOUSO, lamina_d=LAMINA_REPOUSO, mao_e=ESQ_REPOUSO)


def corte_horizontal():
    g = Golpe("sword_1", FAMILIA, 0, nota="Da direita para a esquerda na altura do peito: o tronco enrola para a "
                                         "direita no preparo e solta; a mão livre vai à frente e recua no corte.")
    repouso(g, 0)
    g.chave(g.p("w"), "easeOutCubic", tronco=(0, 40, -4), quadril=(2, 8, 0),
            mao_d=(0.85, 0.15, 0.5), lamina_d=guia((0.85, 0.15, 0.5)), mao_e=(-0.35, -0.55, -0.75))
    g.chave(g.p("a", 0.5), "easeInQuad", tronco=(4, 0, 0), quadril=(6, 0, 0), quadril_pos=(0, 0, -1),
            mao_d=(0.6, -0.05, -0.8), lamina_d=guia((0.6, -0.05, -0.8)), mao_e=(-0.3, -0.8, -0.3))
    g.chave(g.p("a"), "easeOutQuad", tronco=(6, -35, 3), quadril=(7, -8, 0), quadril_pos=(0, 0, -1.5),
            mao_d=(-0.3, -0.1, -0.95), lamina_d=guia((-0.3, -0.1, -0.95)), mao_e=(-0.45, -0.75, 0.45))
    g.chave(g.p("r", 0.3), "easeOutCubic", tronco=(5, -40, 3),
            mao_d=(-0.6, -0.35, -0.7), lamina_d=guia((-0.6, -0.35, -0.7), atraso=0.3))
    repouso(g, g.p("r"))
    return g


def corte_de_volta():
    g = Golpe("sword_2", FAMILIA, 1, nota="O revés, da esquerda para a direita: a espada cruza o corpo no preparo "
                                         "e volta aberta; o tronco desenrola para a direita.")
    repouso(g, 0)
    eixo = REVES
    g.chave(g.p("w"), "easeOutCubic", tronco=(0, -38, 3), quadril=(2, -8, 0),
            mao_d=(-0.6, 0.55, -0.6), lamina_d=guia((-0.6, 0.55, -0.6), eixo, atraso=0.35),
            mao_e=(-0.4, -0.8, 0.35))
    g.chave(g.p("a", 0.5), "easeInQuad", tronco=(4, 0, 0), quadril=(6, 0, 0), quadril_pos=(0, 0, -1),
            mao_d=(0.05, 0.1, -1.0), lamina_d=guia((0.05, 0.1, -1.0), eixo), mao_e=(-0.35, -0.75, -0.4))
    g.chave(g.p("a"), "easeOutQuad", tronco=(6, 32, -3), quadril=(7, 8, 0), quadril_pos=(0, 0, -1.5),
            mao_d=(0.65, -0.35, -0.65), lamina_d=guia((0.65, -0.35, -0.65), eixo), mao_e=(-0.3, -0.6, -0.75))
    g.chave(g.p("r", 0.3), "easeOutCubic", tronco=(5, 38, -3),
            mao_d=(0.75, -0.55, -0.35), lamina_d=guia((0.75, -0.55, -0.35), eixo, atraso=0.3))
    repouso(g, g.p("r"))
    return g


def estocada():
    g = Golpe("sword_3", FAMILIA, 2, nota="Fecha a sequência: recolhe a espada junto à cintura, o corpo recua um "
                                         "pouco e avança numa estocada com o pé direito à frente.")
    repouso(g, 0)
    g.chave(g.p("w"), "easeOutCubic", tronco=(-2, 28, 0), quadril=(-4, 6, 0), quadril_pos=(0, 0, 1),
            mao_d=(0.35, -0.75, 0.55), lamina_d=(0.02, 0.05, -1.0), mao_e=(-0.3, -0.5, -0.8),
            perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    g.chave(g.p("a"), "easeOutBack", tronco=(6, -14, 0), quadril=(10, -4, 0), quadril_pos=(0, -0.8, -3),
            mao_d=(0.05, -0.7, -0.7), lamina_d=(0.0, 0.0, -1.0), mao_e=(-0.5, -0.7, 0.5),
            perna_d=(-26, 0, 2), perna_e=(18, 0, -2))
    g.chave(g.p("r", 0.35), "easeInOutSine", tronco=(5, -12, 0), quadril=(9, -3, 0), quadril_pos=(0, -0.8, -3),
            mao_d=(0.06, -0.75, -0.65), lamina_d=(0.0, -0.05, -1.0), perna_d=(-24, 0, 2), perna_e=(16, 0, -2))
    g.chave(g.p("r"), "easeInOutSine", quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0),
            mao_d=MAO_REPOUSO, lamina_d=LAMINA_REPOUSO, mao_e=ESQ_REPOUSO, perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    return g


def pesado():
    g = Golpe("sword_heavy", FAMILIA, -1, nota="Sai da espada erguida da carga: desce de cima com um passo do pé "
                                              "direito, o corpo todo cai junto; recuperação longa, ainda abaixado.")
    g.chave(0, tronco=(-8, 10, 0), quadril=(-4, 4, 0), quadril_pos=(0, 0, 1),
            mao_d=MAO_ALTO, lamina_d=LAMINA_ALTO, mao_e=(-0.3, 0.2, -0.9), perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    g.chave(g.p("w"), "easeOutCubic", tronco=(-12, 12, 0), quadril=(-6, 4, 0), quadril_pos=(0, 0.5, 1.5),
            mao_d=(0.15, 0.96, 0.25), lamina_d=(0.05, -0.4, 1.0), mao_e=(-0.3, 0.3, -0.85))
    g.chave(g.p("a", 0.45), "easeInQuad", tronco=(2, 4, 0), quadril=(4, 2, 0), quadril_pos=(0, 0, -1),
            mao_d=(0.1, 0.6, -0.8), lamina_d=(0.0, 1.0, 0.1), mao_e=(-0.4, -0.2, -0.85),
            perna_d=(-14, 0, 1), perna_e=(8, 0, -1))
    g.chave(g.p("a"), "easeOutQuad", tronco=(14, -4, 0), quadril=(14, -2, 0), quadril_pos=(0, -2, -3),
            mao_d=(0.05, -0.85, -0.5), lamina_d=(0.0, -0.4, -0.9), mao_e=(-0.55, -0.6, 0.5),
            perna_d=(-30, 0, 2), perna_e=(20, 0, -2))
    g.chave(g.p("r", 0.4), "easeOutSine", tronco=(12, -4, 0), quadril=(12, -2, 0), quadril_pos=(0, -2, -3),
            mao_d=(0.05, -0.9, -0.4), lamina_d=(0.0, -0.75, -0.65), perna_d=(-28, 0, 2), perna_e=(18, 0, -2))
    g.chave(g.p("r"), "easeInOutSine", quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0),
            mao_d=MAO_REPOUSO, lamina_d=LAMINA_REPOUSO, mao_e=ESQ_REPOUSO, perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    return g


def carga():
    g = Golpe("sword_charge", FAMILIA, None, loop_desde=4, duracao=12,
              nota="Segurando o botão: a espada sobe acima do ombro e fica tremendo de leve enquanto carrega.")
    repouso(g, 0)
    g.chave(4, "easeOutBack", tronco=(-8, 10, 0), quadril=(-4, 4, 0), quadril_pos=(0, 0, 1),
            mao_d=MAO_ALTO, lamina_d=LAMINA_ALTO, mao_e=(-0.3, 0.2, -0.9))
    g.chave(8, "easeInOutSine", tronco=(-9, 11, 0), mao_d=(0.17, 0.93, 0.3), lamina_d=(0.08, -0.25, 1.0))
    g.chave(12, "easeInOutSine", tronco=(-8, 10, 0), mao_d=MAO_ALTO, lamina_d=LAMINA_ALTO)
    return g


def golpes():
    return [corte_horizontal(), corte_de_volta(), estocada(), pesado(), carga()]


NOTAS = ("Espada (uma mão, libera o escudo). A sequência alterna corte e revés e fecha na estocada; o pesado sai da "
         "carga com a espada erguida.")
