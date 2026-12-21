"""Espadão (duas mãos): arco largo, arco de volta; pesado = golpe de cima que racha o chão; carga = espadão erguido
por cima da cabeça. As duas mãos no cabo o tempo todo (``junto``); os giros são do corpo inteiro, com passo.

Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
from ..golpe import Golpe
from .comum import arco, eixo_por, guia, junto

FAMILIA = "greatsword"
ITENS = {"d": ("netherite_sword", 1.55)}

# guarda: as duas mãos baixas na frente, a lâmina para a frente e para cima
MAO_GUARDA = (0.12, -0.85, -0.5)
LAMINA_GUARDA = (0.0, 0.35, -1.0)

# erguido por cima da cabeça (carga e começo do pesado): a lâmina cai para trás das costas
MAO_ALTO = (0.08, 0.95, 0.3)
LAMINA_ALTO = (0.0, -0.45, 1.0)


def maos(g, t, ease="easeInOutSine", mao=None, lamina=None, recuo=2.5, **canais):
    """Uma chave com as duas mãos no cabo."""
    return g.chave(t, ease, mao_d=mao, lamina_d=lamina, mao_e=junto(mao, lamina, recuo), **canais)


def guarda(g, t, ease="easeInOutSine"):
    return maos(g, t, ease, MAO_GUARDA, LAMINA_GUARDA, quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0),
                perna_d=(0, 0, 0), perna_e=(0, 0, 0))


def arco_largo():
    g = Golpe("greatsword_1", FAMILIA, 0, nota="Da direita para a esquerda, meia-volta inteira na altura da cintura: "
                                              "o corpo enrola todo para a direita com o pé esquerdo à frente e "
                                              "desenrola; o peso da lâmina leva o tronco além do fim do arco.")
    ax = (0, 1, 0)
    ini, mid, fim, fim2 = arco(ax, -115, 0.3), arco(ax, 0, 0.35), arco(ax, 70, 0.35), arco(ax, 105, 0.4)
    guarda(g, 0)
    maos(g, g.p("w"), "easeOutCubic", ini, guia(ini, ax, atraso=0.15), tronco=(2, 55, -4), quadril=(2, 14, 0),
         quadril_pos=(0, -0.5, 1), perna_d=(10, 0, 2), perna_e=(-14, 0, -2))
    maos(g, g.p("a", 0.45), "easeInQuad", mid, guia(mid, ax), tronco=(6, 5, 0), quadril=(6, 2, 0),
         quadril_pos=(0, -1, -1))
    maos(g, g.p("a"), "easeOutQuad", fim, guia(fim, ax), tronco=(8, -50, 4), quadril=(8, -12, 0),
         quadril_pos=(0, -1.2, -2), perna_d=(4, 0, 2), perna_e=(-20, 0, -2))
    maos(g, g.p("r", 0.35), "easeOutCubic", fim2, guia(fim2, ax, atraso=0.3), tronco=(8, -62, 4),
         quadril=(8, -15, 0))
    guarda(g, g.p("r"))
    return g


def arco_de_volta():
    g = Golpe("greatsword_2", FAMILIA, 1, nota="A volta, da esquerda para a direita e subindo: sai baixo do lado "
                                              "esquerdo (onde o primeiro acabou), o pé direito pisa à frente e a "
                                              "lâmina termina alta do lado direito. Recuperação longa, ainda aberto.")
    ax = eixo_por((0, 0, -1), (1, 0.45, 0))
    ini, mid, fim, fim2 = arco(ax, -120, 0.3), arco(ax, 0, 0.35), arco(ax, 70, 0.35), arco(ax, 100, 0.4)
    guarda(g, 0)
    maos(g, g.p("w"), "easeOutCubic", ini, guia(ini, ax, atraso=0.2), tronco=(6, -55, 4), quadril=(4, -14, 0),
         quadril_pos=(0, -1, 1), perna_d=(12, 0, 2), perna_e=(-8, 0, -2))
    maos(g, g.p("a", 0.45), "easeInQuad", mid, guia(mid, ax), tronco=(4, -5, 0), quadril=(4, -2, 0),
         quadril_pos=(0, -1, -1), perna_d=(-14, 0, 2), perna_e=(10, 0, -2))
    maos(g, g.p("a"), "easeOutQuad", fim, guia(fim, ax), tronco=(-2, 50, -4), quadril=(2, 12, 0),
         quadril_pos=(0, -0.5, -2.5), perna_d=(-24, 0, 2), perna_e=(16, 0, -2))
    maos(g, g.p("r", 0.3), "easeOutCubic", fim2, guia(fim2, ax, atraso=0.3), tronco=(-4, 58, -4),
         quadril=(0, 14, 0))
    maos(g, g.p("r", 0.6), "easeInOutSine", fim2, guia(fim2, ax, atraso=0.35), tronco=(-2, 52, -4),
         quadril=(0, 12, 0), quadril_pos=(0, -0.3, -2), perna_d=(-20, 0, 2), perna_e=(12, 0, -2))
    guarda(g, g.p("r"))
    return g


def pesado():
    g = Golpe("greatsword_heavy", FAMILIA, -1, nota="Sai do espadão erguido da carga: o corpo estica na ponta dos "
                                                   "pés e desce tudo de uma vez; a lâmina bate no chão à frente, o "
                                                   "corpo agachado em passo largo, e fica cravada antes de subir.")
    maos(g, 0, "easeInOutSine", MAO_ALTO, LAMINA_ALTO, tronco=(-10, 8, 0), quadril=(-4, 3, 0),
         quadril_pos=(0, 0, 1), perna_d=(6, 0, 0), perna_e=(-6, 0, 0))
    maos(g, g.p("w"), "easeOutCubic", (0.06, 0.98, 0.2), (0.0, -0.6, 1.0), tronco=(-16, 6, 0), quadril=(-8, 2, 0),
         quadril_pos=(0, 1, 1.5), perna_d=(8, 0, 0), perna_e=(-8, 0, 0))
    maos(g, g.p("a", 0.4), "easeInQuad", (0.05, 0.55, -0.85), (0.0, 1.0, 0.15), tronco=(4, 2, 0),
         quadril=(4, 0, 0), quadril_pos=(0, 0, -1), perna_d=(-14, 0, 1), perna_e=(8, 0, -1))
    maos(g, g.p("a"), "easeOutQuad", (0.04, -0.7, -0.72), (0.0, -0.12, -1.0), tronco=(18, 0, 0),
         quadril=(16, 0, 0), quadril_pos=(0, -3, -3), perna_d=(-34, 0, 3), perna_e=(24, 0, -3))
    maos(g, g.p("r", 0.45), "easeOutSine", (0.04, -0.75, -0.66), (0.0, -0.2, -1.0), tronco=(16, 0, 0),
         quadril=(15, 0, 0), quadril_pos=(0, -3, -3), perna_d=(-32, 0, 3), perna_e=(22, 0, -3))
    guarda(g, g.p("r"))
    return g


def carga():
    g = Golpe("greatsword_charge", FAMILIA, None, loop_desde=6, duracao=16,
              nota="Segurando o botão: o espadão sobe com as duas mãos por cima da cabeça, a lâmina caída nas "
                   "costas, o pé esquerdo à frente; respira devagar enquanto carrega.")
    guarda(g, 0)
    maos(g, 6, "easeOutBack", MAO_ALTO, LAMINA_ALTO, tronco=(-10, 8, 0), quadril=(-4, 3, 0),
         quadril_pos=(0, 0, 1), perna_d=(6, 0, 0), perna_e=(-6, 0, 0))
    maos(g, 11, "easeInOutSine", (0.1, 0.93, 0.34), (0.03, -0.4, 1.0), tronco=(-12, 9, 0),
         quadril_pos=(0, 0.3, 1))
    maos(g, 16, "easeInOutSine", MAO_ALTO, LAMINA_ALTO, tronco=(-10, 8, 0), quadril_pos=(0, 0, 1))
    return g


def golpes():
    return [arco_largo(), arco_de_volta(), pesado(), carga()]


NOTAS = ("Espadão (duas mãos, sem escudo). Dois arcos largos que se emendam (direita → esquerda, depois esquerda → "
         "direita subindo) e o pesado de cima que racha o chão. As duas mãos no cabo; o braço não dobra no cotovelo, "
         "então a mão esquerda chega ao cabo até onde a reta deixa.")
