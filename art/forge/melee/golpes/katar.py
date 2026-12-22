"""Katar (par, ocupa as duas mãos, uma em cada): socos com lâmina. Jab de direita, gancho de esquerda, estocada dupla com passo; pesado = três estocadas
alternando as mãos; carga = punhos recolhidos, agachado. A lâmina da katar sai na linha do soco: o pulso dobra até
perto do braço (o jogo segura o item de lado; o pulso alcança até ~15°).

As lâminas daqui são dadas no MUNDO (``GolpeMundo``): o soco vai na linha do alvo enquanto o tronco gira.
Direções no espaço do tronco (A): x + = direita, y + = cima, z − = frente. Pernas: pitch − leva o pé para a frente.
"""
from .comum import GolpeMundo, espelho_r, espelho_v

FAMILIA = "katar"
ITENS = {"d": ("iron_sword", 0.5), "e": ("iron_sword", 0.5)}

# guarda de boxe: os dois punhos na frente do peito, as lâminas para a frente e um pouco para cima
GUARDA_D = (0.12, -0.5, -0.86)
GUARDA_E = (-0.12, -0.5, -0.86)
LAMINA = (0.0, 0.3, -1.0)
RECOLHE_D = (0.32, -0.75, 0.55)      # o punho atrás, junto à costela
RECOLHE_E = (-0.32, -0.75, 0.55)
SOCO_D = (0.04, -0.12, -0.99)
SOCO_E = (-0.04, -0.12, -0.99)
LAMINA_SOCO = (0.0, 0.14, -1.0)


class Golpe(GolpeMundo):
    """A katar da esquerda: onde a chave põe a mão esquerda sem dizer a lâmina, ela segue o punho (atrás, soco ou guarda)."""

    def chave(self, t, ease="easeInOutSine", **canais):
        m = canais.get("mao_e")
        if m is not None and "lamina_e" not in canais:
            canais["lamina_e"] = (0.0, 0.05, -1.0) if m[2] > 0 else LAMINA_SOCO if m[1] > -0.3 else LAMINA
        return super().chave(t, ease, **canais)


def espelhar(g):
    """O mesmo golpe com a outra mão."""
    troca = {"mao_d": "mao_e", "mao_e": "mao_d", "lamina_d": "lamina_e", "lamina_e": "lamina_d", "perna_d": "perna_e",
             "perna_e": "perna_d"}
    for k in g.chaves:
        k.canais = {troca.get(c, c): (espelho_r if c in ("tronco", "quadril", "perna_d", "perna_e") else espelho_v)(v)
                    for c, v in k.canais.items()}
    return g


def guarda(g, t, ease="easeInOutSine", pernas=False):
    canais = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), mao_d=GUARDA_D, lamina_d=LAMINA,
                  mao_e=GUARDA_E)
    if pernas:
        canais.update(perna_d=(0, 0, 0), perna_e=(0, 0, 0))
    return g.chave(t, ease, **canais)


def jab():
    g = Golpe("katar_1", FAMILIA, 0, nota="Jab de direita: o punho recolhe junto à costela com o ombro para trás e "
                                         "sai reto na linha do alvo; a esquerda fica na guarda.")
    guarda(g, 0)
    g.chave(g.p("w"), "easeOutCubic", tronco=(0, 18, 0), quadril=(0, 5, 0), quadril_pos=(0, 0, 0.8),
            mao_d=RECOLHE_D, lamina_d=(0.0, 0.05, -1.0), mao_e=(-0.15, -0.45, -0.88))
    g.chave(g.p("a"), "easeOutBack", tronco=(4, -24, 0), quadril=(3, -6, 0), quadril_pos=(0, 0, -1.5),
            mao_d=SOCO_D, lamina_d=LAMINA_SOCO, mao_e=(-0.25, -0.6, -0.6))
    g.chave(g.p("r", 0.4), "easeInOutSine", tronco=(3, -20, 0), quadril=(3, -5, 0), quadril_pos=(0, 0, -1.3),
            mao_d=(0.05, -0.18, -0.98), lamina_d=LAMINA_SOCO)
    guarda(g, g.p("r"))
    return g


def gancho():
    g = Golpe("katar_2", FAMILIA, 1, nota="Gancho de esquerda: o punho abre para o lado e fecha por fora até a linha "
                                         "do alvo, com o tronco todo girando; a lâmina entra de lado.")
    guarda(g, 0)
    g.chave(g.p("w"), "easeOutCubic", tronco=(0, 30, -3), quadril=(2, 8, 0), quadril_pos=(0, -0.5, 0.5),
            mao_d=(0.85, -0.45, 0.1), lamina_d=(-0.4, 0.1, -1.0), mao_e=(-0.15, -0.45, -0.88))
    g.chave(g.p("a", 0.5), "easeInQuad", tronco=(3, 0, 0), quadril=(3, 0, 0), quadril_pos=(0, -0.5, -0.8),
            mao_d=(0.55, -0.3, -0.78), lamina_d=(-0.3, 0.15, -1.0))
    g.chave(g.p("a"), "easeOutQuad", tronco=(5, -32, 3), quadril=(4, -8, 0), quadril_pos=(0, -0.5, -1.5),
            mao_d=(0.02, -0.15, -0.99), lamina_d=(-0.1, 0.14, -1.0), mao_e=(-0.3, -0.65, -0.45))
    g.chave(g.p("r", 0.4), "easeOutSine", tronco=(4, -36, 3), quadril=(4, -9, 0), mao_d=(-0.1, -0.2, -0.97),
            lamina_d=(-0.2, 0.12, -1.0))
    guarda(g, g.p("r"))
    return espelhar(g)


def estocada_dupla():
    g = Golpe("katar_3", FAMILIA, 2, nota="Fecha a sequência: os dois punhos recolhem e saem juntos, com um passo "
                                         "do pé direito; o corpo inteiro vai atrás.")
    guarda(g, 0, pernas=True)
    g.chave(g.p("w"), "easeOutCubic", tronco=(-4, 0, 0), quadril=(-2, 0, 0), quadril_pos=(0, -0.5, 1),
            mao_d=RECOLHE_D, lamina_d=(0.0, 0.05, -1.0), mao_e=RECOLHE_E, perna_d=(6, 0, 0), perna_e=(-6, 0, 0))
    g.chave(g.p("a"), "easeOutBack", tronco=(8, 0, 0), quadril=(8, 0, 0), quadril_pos=(0, -1, -3),
            mao_d=(0.12, -0.15, -0.98), lamina_d=LAMINA_SOCO, mao_e=(-0.12, -0.15, -0.98),
            perna_d=(-26, 0, 2), perna_e=(18, 0, -2))
    g.chave(g.p("r", 0.45), "easeInOutSine", tronco=(7, 0, 0), quadril=(7, 0, 0), quadril_pos=(0, -1, -2.8),
            mao_d=(0.13, -0.2, -0.97), lamina_d=LAMINA_SOCO, mao_e=(-0.13, -0.2, -0.97),
            perna_d=(-24, 0, 2), perna_e=(16, 0, -2))
    guarda(g, g.p("r"), pernas=True)
    return g


def tres_estocadas():
    g = Golpe("katar_heavy", FAMILIA, -1, nota="Três estocadas no ativo (uma por acerto), alternando direita, "
                                              "esquerda, direita, os pés plantados e o tronco trocando de lado a "
                                              "cada uma; a última fica estendida.")
    W, A = g.W, g.A
    n = g.strikes
    passo = A / n
    g.chave(0, quadril=(8, 4, 0), quadril_pos=(0, -1.5, 0.8), tronco=(4, 10, 0), mao_d=RECOLHE_D,
            lamina_d=(0.0, 0.05, -1.0), mao_e=(-0.28, -0.7, 0.5), perna_d=(10, 0, 0), perna_e=(-14, 0, 0))
    g.chave(W, "easeOutCubic", quadril=(6, 6, 0), quadril_pos=(0, -1.2, 0.5), tronco=(2, 16, 0),
            mao_d=RECOLHE_D, lamina_d=(0.0, 0.05, -1.0), mao_e=(-0.2, -0.5, -0.84))
    for i in range(n):
        t0 = W + i * passo
        direita = i % 2 == 0
        if direita:
            g.chave(t0 + passo * 0.45, "easeOutBack", tronco=(4, -20, 0), quadril=(5, -5, 0),
                    quadril_pos=(0, -1.2, -1.5), mao_d=SOCO_D, lamina_d=LAMINA_SOCO, mao_e=RECOLHE_E)
        else:
            g.chave(t0 + passo * 0.45, "easeOutBack", tronco=(4, 20, 0), quadril=(5, 5, 0),
                    quadril_pos=(0, -1.2, -1.5), mao_d=RECOLHE_D, lamina_d=(0.0, 0.05, -1.0), mao_e=SOCO_E)
        if i < n - 1:
            g.chave(t0 + passo * 0.85, "easeInOutSine", tronco=(3, 0, 0), quadril=(4, 0, 0),
                    quadril_pos=(0, -1.2, -0.8))
    g.chave(W + A + g.R * 0.4, "easeOutSine", tronco=(4, -22, 0), quadril=(5, -6, 0), quadril_pos=(0, -1.2, -1.6),
            mao_d=(0.05, -0.16, -0.98), lamina_d=LAMINA_SOCO)
    guarda(g, g.fim, pernas=True)
    return g


def carga():
    g = Golpe("katar_charge", FAMILIA, None, loop_desde=4, duracao=12,
              nota="Segurando o botão: agacha de lado, a direita recolhida na costela e a esquerda na guarda, "
                   "pronto para as três; o corpo pulsa baixo.")
    guarda(g, 0, pernas=True)
    g.chave(4, "easeOutBack", quadril=(8, 4, 0), quadril_pos=(0, -1.5, 0.8), tronco=(4, 10, 0), mao_d=RECOLHE_D,
            lamina_d=(0.0, 0.05, -1.0), mao_e=(-0.28, -0.7, 0.5), perna_d=(10, 0, 0), perna_e=(-14, 0, 0))
    g.chave(8, "easeInOutSine", quadril=(9, 4, 0), quadril_pos=(0, -1.8, 0.8), tronco=(5, 12, 0),
            mao_d=(0.33, -0.73, 0.57), lamina_d=(0.0, 0.05, -1.0))
    g.chave(12, "easeInOutSine", quadril=(8, 4, 0), quadril_pos=(0, -1.5, 0.8), tronco=(4, 10, 0),
            mao_d=RECOLHE_D, lamina_d=(0.0, 0.05, -1.0))
    return g


def golpes():
    return [jab(), gancho(), estocada_dupla(), tres_estocadas(), carga()]


NOTAS = ("Katar (par, ocupa as duas mãos, uma em cada). Jab de direita, gancho de esquerda e estocada dupla com passo; "
         "o pesado são três estocadas alternando as mãos, uma por acerto.")
