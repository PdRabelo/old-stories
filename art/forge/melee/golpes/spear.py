"""Lança (uma mão): estocada por baixo, estocada por cima, estocada longa; pesado = estocada com avanço; carga = lança
recolhida na cintura. A lança fica na linha do alvo o tempo todo (a haste aponta para a frente); quem anda é o braço
e o corpo. As lâminas daqui são dadas no MUNDO (``GolpeMundo``), não no tronco.

Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
from .comum import GolpeMundo as Golpe

FAMILIA = "spear"
ITENS = {"d": ("trident", 1.9)}

# guarda: a mão na cintura, a haste para a frente; a mão livre adiante, aberta
MAO_GUARDA = (0.25, -0.92, 0.15)
HASTE = (0.0, 0.04, -1.0)
ESQ_GUARDA = (-0.15, -0.6, -0.78)


def guarda(g, t, ease="easeInOutSine"):
    return g.chave(t, ease, quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), mao_d=MAO_GUARDA,
                   lamina_d=HASTE, mao_e=ESQ_GUARDA, perna_d=(0, 0, 0), perna_e=(0, 0, 0))


def estocada():
    g = Golpe("spear_1", FAMILIA, 0, nota="Por baixo: recolhe a lança junto ao quadril com o ombro direito para trás "
                                         "e solta reto, o ombro vai à frente e o pé direito avança meio passo.")
    guarda(g, 0)
    g.chave(g.p("w"), "easeOutCubic", tronco=(-2, 28, 0), quadril=(0, 8, 0), quadril_pos=(0, 0, 1.5),
            mao_d=(0.35, -0.72, 0.6), lamina_d=(0.02, 0.02, -1.0), mao_e=(-0.2, -0.45, -0.85),
            perna_d=(6, 0, 0), perna_e=(-6, 0, 0))
    g.chave(g.p("a"), "easeOutBack", tronco=(6, -22, 0), quadril=(6, -6, 0), quadril_pos=(0, -0.5, -2.5),
            mao_d=(0.08, -0.42, -0.9), lamina_d=(0.0, -0.02, -1.0), mao_e=(-0.45, -0.75, 0.4),
            perna_d=(-18, 0, 1), perna_e=(12, 0, -1))
    g.chave(g.p("r", 0.35), "easeInOutSine", tronco=(5, -20, 0), quadril=(5, -5, 0), quadril_pos=(0, -0.5, -2.3),
            mao_d=(0.1, -0.48, -0.87), lamina_d=(0.0, -0.03, -1.0))
    guarda(g, g.p("r"))
    return g


def estocada_por_cima():
    g = Golpe("spear_2", FAMILIA, 1, nota="Por cima: a lança sobe ao lado da cabeça, o braço alto, e desce numa "
                                         "estocada inclinada para baixo, o corpo inteiro empurrando.")
    guarda(g, 0)
    g.chave(g.p("w"), "easeOutCubic", tronco=(-6, 24, -4), quadril=(-2, 8, 0), quadril_pos=(0, 0.3, 1.5),
            mao_d=(0.45, 0.55, 0.7), lamina_d=(0.0, -0.08, -1.0), mao_e=(-0.25, -0.2, -0.95),
            perna_d=(8, 0, 0), perna_e=(-10, 0, 0))
    g.chave(g.p("a"), "easeOutBack", tronco=(10, -18, 2), quadril=(8, -6, 0), quadril_pos=(0, -0.8, -2.5),
            mao_d=(0.18, 0.35, -0.92), lamina_d=(0.0, -0.18, -1.0), mao_e=(-0.4, -0.75, 0.45),
            perna_d=(-16, 0, 1), perna_e=(12, 0, -1))
    g.chave(g.p("r", 0.35), "easeInOutSine", tronco=(9, -16, 2), quadril=(7, -5, 0), quadril_pos=(0, -0.8, -2.3),
            mao_d=(0.2, 0.3, -0.93), lamina_d=(0.0, -0.2, -1.0))
    guarda(g, g.p("r"))
    return g


def estocada_longa():
    g = Golpe("spear_3", FAMILIA, 2, nota="Fecha a sequência: recolhe fundo e se joga numa estocada longa, perna "
                                         "direita bem à frente, o corpo baixo e o braço todo esticado; a mão livre "
                                         "vai para trás de contrapeso.")
    guarda(g, 0)
    g.chave(g.p("w"), "easeOutCubic", tronco=(-4, 34, 0), quadril=(-2, 10, 0), quadril_pos=(0, 0, 2),
            mao_d=(0.38, -0.65, 0.65), lamina_d=(0.02, 0.03, -1.0), mao_e=(-0.2, -0.35, -0.9),
            perna_d=(8, 0, 0), perna_e=(-8, 0, 0))
    g.chave(g.p("a"), "easeOutBack", tronco=(10, -26, 0), quadril=(12, -8, 0), quadril_pos=(0, -2, -4),
            mao_d=(0.06, -0.3, -0.95), lamina_d=(0.0, -0.06, -1.0), mao_e=(-0.55, -0.55, 0.6),
            perna_d=(-34, 0, 2), perna_e=(24, 0, -2))
    g.chave(g.p("r", 0.4), "easeInOutSine", tronco=(9, -24, 0), quadril=(11, -7, 0), quadril_pos=(0, -2, -3.8),
            mao_d=(0.08, -0.36, -0.93), lamina_d=(0.0, -0.08, -1.0), perna_d=(-32, 0, 2), perna_e=(22, 0, -2))
    guarda(g, g.p("r"))
    return g


def avanco():
    g = Golpe("spear_heavy", FAMILIA, -1, nota="Sai da lança recolhida: o corpo se inclina e corre três blocos com a "
                                              "lança firme na linha, a mão livre segurando a haste à frente; as "
                                              "pernas trocam no avanço e freiam na recuperação.")
    g.chave(0, tronco=(4, 24, 0), quadril=(4, 8, 0), quadril_pos=(0, -1, 1.5), mao_d=(0.35, -0.72, 0.6),
            lamina_d=(0.0, 0.03, -1.0), mao_e=(-0.1, -0.5, -0.86), perna_d=(10, 0, 0), perna_e=(-10, 0, 0))
    g.chave(g.p("w"), "easeOutCubic", tronco=(10, 18, 0), quadril=(10, 6, 0), quadril_pos=(0, -1.5, 0),
            mao_d=(0.3, -0.7, 0.4), lamina_d=(0.0, 0.02, -1.0), mao_e=(0.05, -0.45, -0.89),
            perna_d=(-20, 0, 0), perna_e=(18, 0, 0))
    g.chave(g.p("a", 0.33), "linear", tronco=(12, -6, 0), quadril=(14, -2, 0), quadril_pos=(0, -1.2, -2),
            mao_d=(0.12, -0.55, -0.83), lamina_d=(0.0, 0.0, -1.0), mao_e=(0.1, -0.35, -0.93),
            perna_d=(22, 0, 0), perna_e=(-26, 0, 0))
    g.chave(g.p("a", 0.66), "linear", quadril_pos=(0, -1.5, -2.5), perna_d=(-26, 0, 0), perna_e=(22, 0, 0))
    g.chave(g.p("a"), "easeOutQuad", tronco=(12, -12, 0), quadril=(14, -4, 0), quadril_pos=(0, -1.8, -3),
            mao_d=(0.06, -0.42, -0.9), lamina_d=(0.0, -0.02, -1.0), mao_e=(0.12, -0.3, -0.95),
            perna_d=(-30, 0, 2), perna_e=(22, 0, -2))
    g.chave(g.p("r", 0.35), "easeOutSine", tronco=(4, -10, 0), quadril=(2, -3, 0), quadril_pos=(0, -1.2, -2),
            mao_d=(0.08, -0.48, -0.87), lamina_d=(0.0, -0.03, -1.0), perna_d=(-28, 0, 2), perna_e=(20, 0, -2))
    guarda(g, g.p("r"))
    return g


def carga():
    g = Golpe("spear_charge", FAMILIA, None, loop_desde=5, duracao=13,
              nota="Segurando o botão: o corpo abaixa e gira o ombro para trás, a lança recolhida na cintura em "
                   "linha com o alvo, a mão livre mirando.")
    guarda(g, 0)
    g.chave(5, "easeOutBack", tronco=(4, 24, 0), quadril=(4, 8, 0), quadril_pos=(0, -1, 1.5),
            mao_d=(0.35, -0.72, 0.6), lamina_d=(0.0, 0.03, -1.0), mao_e=(-0.1, -0.5, -0.86),
            perna_d=(10, 0, 0), perna_e=(-10, 0, 0))
    g.chave(9, "easeInOutSine", tronco=(5, 26, 0), quadril_pos=(0, -1.3, 1.6), mao_d=(0.37, -0.7, 0.62),
            lamina_d=(0.0, 0.03, -1.0))
    g.chave(13, "easeInOutSine", tronco=(4, 24, 0), quadril_pos=(0, -1, 1.5), mao_d=(0.35, -0.72, 0.6),
            lamina_d=(0.0, 0.03, -1.0))
    return g


def golpes():
    return [estocada(), estocada_por_cima(), estocada_longa(), avanco(), carga()]


NOTAS = ("Lança (uma mão, libera o escudo). Três estocadas que variam a altura (por baixo, por cima, longa e baixa); "
         "o pesado corre com a lança na linha. A haste fica sempre apontada para a frente: o golpe é o braço e o "
         "corpo indo e voltando.")
