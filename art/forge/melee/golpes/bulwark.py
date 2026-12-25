"""Avanço de Muralha do Guerreiro (`art/forge/fichas/guerreiro_lote.md`): três partes por arma de uma mão.

`bulwark_push_<arma>`: planta (0 a `plant`) e anda em laço, um passo pesado a cada `stride` ticks. `bulwark_press_<arma>`: a prensa na
parede, com a trava. `bulwark_end_<arma>`: o avanço que acaba sem parede. As duas últimas partem da pose do laço. Tempos do `CONST`."""
from ...fx.skills.bulwark_advance import CONST
from .bash import DESCANSO, G

PLANT, PASSO, FREEZE, SOLTA = CONST["plant"], CONST["stride"], CONST["press_freeze"], CONST["recover"]
LADO = (-1.0, 0.0, -0.1)
#: atrás do escudo: baixo, inclinado, o ombro esquerdo na chapa
MURALHA = dict(quadril=(16, 16, 0), tronco=(13, 38, -3), cabeca=(-12, -42, 0), mao_e=(0.55, 0.05, -0.84), frente=(0.0, 0.12, -1.0))
Y, Z = -3.2, -2.0
#: a arma da direita: (nota, no avanço, na prensa). `braco` e lâmina no mundo.
ARMA = {
    "sword": ("A espada vai alta e atrás, quase em pé; na prensa ela deita e avança por cima do ombro.",
              dict(braco=(0.72, -0.1, 0.68), lamina_d=(0.12, 0.84, -0.5)), dict(braco=(0.86, 0.3, -0.1), lamina_d=(-0.1, 0.25, -0.96))),
    "axe": ("O machado vai baixo, arrastado atrás; na prensa a cabeça dele sobe com o tranco.",
            dict(braco=(0.5, -0.72, 0.5), lamina_d=(0.25, -0.12, 0.96)), dict(braco=(0.55, -0.3, 0.78), lamina_d=(0.3, 0.6, 0.72))),
    "mace": ("A maça vai no ombro, a cabeça para trás; na prensa ela despenca do lado.",
             dict(braco=(0.66, 0.05, -0.4), lamina_d=(0.12, 0.72, 0.68)), dict(braco=(0.8, -0.5, -0.1), lamina_d=(0.25, -0.35, -0.9))),
    "spear": ("A lança deita ao lado do escudo, a ponta rente à borda dele; na prensa a mão corre e ela entra.",
              dict(braco=(0.72, -0.4, 0.62), lamina_d=(0.03, 0.08, -1.0)), dict(braco=(0.86, -0.42, -0.25), lamina_d=(0.03, 0.02, -1.0))),
    "dagger": ("A adaga vai junto do quadril; na prensa ela sobe por fora da borda, procurando o vão.",
               dict(braco=(0.72, -0.62, 0.35), lamina_d=(0.0, 0.3, -0.95)), dict(braco=(0.9, 0.05, -0.35), lamina_d=(-0.35, 0.12, -0.93))),
}


def _pernas(a):
    p = MURALHA["quadril"][0]
    return dict(perna_d=(-p * 0.7 - a, 0, 3), perna_e=(-p * 0.7 + a, 0, -3))


def _pose(arma, passo=30, y=0.0, z=0.0, **extra):
    return {**MURALHA, **ARMA[arma][1], **_pernas(passo), "quadril_pos": (0, Y + y, Z + z), **extra}


def empurra(arma):
    g = G(f"bulwark_push_{arma}", "bulwark", None, loop_desde=PLANT, duracao=PLANT + 2 * PASSO, nota=ARMA[arma][0])
    g.chave(0, **DESCANSO, frente=LADO)
    g.chave(PLANT, "easeInOutQuad", **_pose(arma))
    for i, a in ((1, -30), (2, 30)):                        # o corpo sobe pouco e cai no passo; o pé demora no chão
        t = PLANT + i * PASSO
        g.chave(t - PASSO * 0.45, "easeInOutSine", quadril_pos=(0, Y + 1.1, Z - 0.7), quadril=(15, 16 + (3 if a < 0 else -3), 0))
        g.chave(t, "easeInQuad", **_pose(arma, a))
    return g


def prensa(arma):
    g = G(f"bulwark_press_{arma}", "bulwark", None, duracao=FREEZE + SOLTA, nota="A chapa encosta e o corpo inteiro continua: para, "
                                                                                 "esmaga, e só então solta.")
    g.chave(0, **_pose(arma, 20))
    cheio = {**MURALHA, **ARMA[arma][2], "quadril": (24, 18, 0), "tronco": (16, 42, -6), "cabeca": (-18, -46, 0),
             "quadril_pos": (0, Y - 0.9, Z - 3.4), "perna_d": (34, 0, 4), "perna_e": (-46, 0, -4)}
    g.chave(0.8, "easeOutQuad", **cheio)
    g.chave(FREEZE, "linear", **{**cheio, "quadril_pos": (0, Y - 1.1, Z - 3.7)})
    g.chave(FREEZE + 3, "easeInOutSine", **{**_pose(arma, 14), "quadril": (4, 8, 0), "tronco": (4, 26, 0), "quadril_pos": (0, -1.6, 0.6)})
    g.chave(FREEZE + SOLTA, "easeInOutSine", **DESCANSO, frente=LADO)
    return g


def acaba(arma):
    g = G(f"bulwark_end_{arma}", "bulwark", None, duracao=SOLTA, nota="O pé da frente freia e ele se ergue atrás do escudo.")
    g.chave(0, **_pose(arma, -30))
    g.chave(1.6, "easeOutQuad", **_pose(arma, -38, -0.6, -1.4, quadril=(8, 14, 0), tronco=(6, 34, -2)))
    g.chave(3.2, "linear", **_pose(arma, -38, -0.6, -1.4, quadril=(7, 14, 0), tronco=(5, 33, -2)))
    g.chave(SOLTA, "easeInOutSine", **DESCANSO, frente=LADO)
    return g


def golpes():
    return [f(a) for a in ARMA for f in (empurra, prensa, acaba)]


NOTAS = "Avanço de Muralha do Guerreiro: laço, prensa e fim, em cinco armas de uma mão."
