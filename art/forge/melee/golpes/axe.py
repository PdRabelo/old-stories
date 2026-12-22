"""Machado (uma mão): diagonal, diagonal de volta, por cima; pesado = golpe que crava; carga = machado atrás da cabeça.
Mais peso que a espada: preparo mais aberto, o corpo cai no golpe, o fim fica baixo.

Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
from ..golpe import Golpe
from .comum import arco, eixo_por, guia
from .sword import ESQ_REPOUSO, LAMINA_REPOUSO, MAO_REPOUSO

FAMILIA = "axe"
ITENS = {"d": ("iron_axe", 1.1, 180)}      # 180: parado, o gume olha para baixo (display do ford_axe e iron_war_axe)
GUME = (180,)                              # no golpe a arma roda na mão e o gume vai na frente

DIAG = eixo_por((0, 0, -1), (-1, -0.95, 0))      # de cima à direita para baixo à esquerda
DIAG_VOLTA = eixo_por((0, 0, -1), (1, -0.95, 0))  # de cima à esquerda para baixo à direita
VERTICAL = eixo_por((0, 0, -1), (0, -1, 0))       # de cima para baixo, na frente


def repouso(g, t, ease="easeInOutSine", pernas=False):
    canais = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0),
                  mao_d=MAO_REPOUSO, lamina_d=LAMINA_REPOUSO, mao_e=ESQ_REPOUSO)
    if pernas:
        canais.update(perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    return g.chave(t, ease, **canais)


def gume(g, do_descanso=False):
    """O gume na frente. Do descanso, a arma vira na mão durante o preparo; depois fica virada até o fim do golpe, para
    a sequência emendar sem o cabo rodopiar. Quem desvira é a saída para o descanso (MeleeAnimator, FADE_OUT)."""
    if do_descanso:
        g.chave(0, giro_d=(0,))
        g.chave(g.p("w", 0.8), "easeInOutSine", giro_d=GUME)
    else:
        g.chave(0, giro_d=GUME)


def golpe_arco(g, ax, angs, baixo, troncos, quadris, esq, atraso_fim=0.3, pos=None):
    """Preparo, meio do ativo, fim do ativo e o embalo da recuperação, com a lâmina guiando o giro."""
    (a0, a1, a2, a3), (t0, t1, t2, t3), (q0, q1, q2, q3) = angs, troncos, quadris
    pos = pos or ((0, 0, 1), (0, -0.5, -1), (0, -1, -1.5), (0, -1, -1.5))
    m = [arco(ax, a, baixo) for a in (a0, a1, a2, a3)]
    g.chave(g.p("w"), "easeOutCubic", tronco=t0, quadril=q0, quadril_pos=pos[0], mao_d=m[0],
            lamina_d=guia(m[0], ax, atraso=0.1), mao_e=esq[0])
    g.chave(g.p("a", 0.5), "easeInQuad", tronco=t1, quadril=q1, quadril_pos=pos[1], mao_d=m[1],
            lamina_d=guia(m[1], ax), mao_e=esq[1])
    g.chave(g.p("a"), "easeOutQuad", tronco=t2, quadril=q2, quadril_pos=pos[2], mao_d=m[2],
            lamina_d=guia(m[2], ax), mao_e=esq[2])
    g.chave(g.p("r", 0.3), "easeOutCubic", tronco=t3, quadril=q3, quadril_pos=pos[3], mao_d=m[3],
            lamina_d=guia(m[3], ax, atraso=atraso_fim))


def diagonal():
    g = Golpe("axe_1", FAMILIA, 0, nota="De cima à direita para baixo à esquerda: o machado sobe atrás do ombro "
                                       "direito, o tronco enrola e cai junto no golpe; a mão livre vai à frente "
                                       "e recua.")
    repouso(g, 0)
    golpe_arco(g, DIAG, (-125, 0, 65, 90), 0.3,
               ((-6, 38, -8), (4, 5, 0), (12, -30, 6), (12, -36, 6)),
               ((0, 10, 0), (6, 2, 0), (10, -8, 0), (10, -9, 0)),
               ((-0.35, -0.45, -0.8), (-0.3, -0.75, -0.4), (-0.4, -0.75, 0.45)))
    repouso(g, g.p("r"))
    gume(g, do_descanso=True)
    return g


def diagonal_de_volta():
    g = Golpe("axe_2", FAMILIA, 1, nota="O revés: o machado cruza por cima do ombro esquerdo no preparo e desce "
                                       "para baixo à direita; o pé direito pisa à frente no golpe.")
    repouso(g, 0, pernas=True)
    golpe_arco(g, DIAG_VOLTA, (-120, 0, 65, 88), 0.3,
               ((-4, -38, 6), (4, -5, 0), (12, 32, -6), (12, 38, -6)),
               ((0, -10, 0), (6, -2, 0), (10, 8, 0), (10, 9, 0)),
               ((-0.4, -0.8, 0.35), (-0.3, -0.75, -0.4), (-0.3, -0.6, -0.75)))
    g.chave(g.p("w"), perna_d=(6, 0, 0), perna_e=(-6, 0, 0))
    g.chave(g.p("a"), "easeOutQuad", perna_d=(-22, 0, 2), perna_e=(14, 0, -2))
    g.chave(g.p("r", 0.5), perna_d=(-20, 0, 2), perna_e=(12, 0, -2))
    repouso(g, g.p("r"), pernas=True)
    gume(g)
    return g


def por_cima():
    g = Golpe("axe_3", FAMILIA, 2, nota="Fecha a sequência: o machado vai atrás da cabeça e desce reto na frente, "
                                       "o tronco dobra no golpe; fim baixo e pesado.")
    repouso(g, 0, pernas=True)
    golpe_arco(g, VERTICAL, (-155, -20, 50, 62), 0.15,
               ((-14, 6, 0), (2, 2, 0), (18, 0, 0), (19, 0, 0)),
               ((-6, 2, 0), (4, 0, 0), (12, 0, 0), (12, 0, 0)),
               ((-0.3, 0.1, -0.9), (-0.35, -0.5, -0.75), (-0.45, -0.7, 0.45)),
               pos=((0, 0.5, 1.5), (0, 0, -0.5), (0, -2, -2), (0, -2, -2)))
    g.chave(g.p("w"), perna_d=(4, 0, 0), perna_e=(-8, 0, 0))
    g.chave(g.p("a"), "easeOutQuad", perna_d=(-16, 0, 2), perna_e=(10, 0, -2))
    g.chave(g.p("r", 0.5), perna_d=(-16, 0, 2), perna_e=(10, 0, -2))
    repouso(g, g.p("r"), pernas=True)
    gume(g)
    return g


def pesado():
    g = Golpe("axe_heavy", FAMILIA, -1, nota="Sai do machado atrás da cabeça: o corpo sobe na ponta dos pés e cai "
                                            "com tudo, passo largo, o machado crava baixo na frente e fica preso "
                                            "um instante; a recuperação arranca de volta.")
    m0 = arco(VERTICAL, -160, 0.15)
    g.chave(0, tronco=(-14, 8, 0), quadril=(-6, 3, 0), quadril_pos=(0, 0, 1), mao_d=m0,
            lamina_d=guia(m0, VERTICAL, atraso=0.1), mao_e=(-0.3, 0.1, -0.9), perna_d=(4, 0, 0), perna_e=(-6, 0, 0))
    m1 = arco(VERTICAL, -168, 0.15)
    g.chave(g.p("w"), "easeOutCubic", tronco=(-20, 8, 0), quadril=(-8, 3, 0), quadril_pos=(0, 1.2, 1.5), mao_d=m1,
            lamina_d=guia(m1, VERTICAL, atraso=0.1), mao_e=(-0.3, 0.3, -0.85))
    m2 = arco(VERTICAL, -10, 0.15)
    g.chave(g.p("a", 0.5), "easeInQuad", tronco=(4, 2, 0), quadril=(4, 0, 0), quadril_pos=(0, 0, -1), mao_d=m2,
            lamina_d=guia(m2, VERTICAL), mao_e=(-0.4, -0.4, -0.8), perna_d=(-16, 0, 1), perna_e=(10, 0, -1))
    m3 = arco(VERTICAL, 58, 0.15)
    g.chave(g.p("a"), "easeOutQuad", tronco=(22, -2, 0), quadril=(16, 0, 0), quadril_pos=(0, -3.2, -3), mao_d=m3,
            lamina_d=guia(m3, VERTICAL), mao_e=(-0.55, -0.65, 0.45), perna_d=(-34, 0, 3), perna_e=(24, 0, -3))
    # preso: o machado não sai do lugar, só o corpo cede
    g.chave(g.p("r", 0.35), "easeOutSine", tronco=(20, -2, 0), quadril=(15, 0, 0), quadril_pos=(0, -3, -3),
            mao_d=m3, lamina_d=guia(m3, VERTICAL), perna_d=(-32, 0, 3), perna_e=(22, 0, -3))
    m4 = arco(VERTICAL, 35, 0.15)
    g.chave(g.p("r", 0.6), "easeInBack", tronco=(6, 4, 0), quadril=(6, 0, 0), quadril_pos=(0, -1.5, -1.5),
            mao_d=m4, lamina_d=guia(m4, VERTICAL, atraso=-0.3), perna_d=(-20, 0, 2), perna_e=(12, 0, -2))
    repouso(g, g.p("r"), pernas=True)
    gume(g)
    return g


def carga():
    g = Golpe("axe_charge", FAMILIA, None, loop_desde=5, duracao=13,
              nota="Segurando o botão: o machado vai para trás da cabeça, o pé esquerdo à frente, a mão livre "
                   "apontando o alvo; balança de leve enquanto carrega.")
    repouso(g, 0, pernas=True)
    m0 = arco(VERTICAL, -160, 0.15)
    g.chave(5, "easeOutBack", tronco=(-14, 8, 0), quadril=(-6, 3, 0), quadril_pos=(0, 0, 1), mao_d=m0,
            lamina_d=guia(m0, VERTICAL, atraso=0.1), mao_e=(-0.3, 0.1, -0.9), perna_d=(4, 0, 0), perna_e=(-6, 0, 0))
    m1 = arco(VERTICAL, -165, 0.15)
    g.chave(9, "easeInOutSine", tronco=(-16, 9, 0), mao_d=m1, lamina_d=guia(m1, VERTICAL, atraso=0.15))
    g.chave(13, "easeInOutSine", tronco=(-14, 8, 0), mao_d=m0, lamina_d=guia(m0, VERTICAL, atraso=0.1))
    g.chave(0, giro_d=(0,)).chave(4, "easeInOutSine", giro_d=GUME)
    return g


def golpes():
    return [diagonal(), diagonal_de_volta(), por_cima(), pesado(), carga()]


NOTAS = ("Machado (uma mão, libera o escudo). Duas diagonais que se cruzam (direita, depois esquerda) e o golpe por "
         "cima que fecha; o pesado sai da carga com o machado atrás da cabeça e crava baixo na frente.")
