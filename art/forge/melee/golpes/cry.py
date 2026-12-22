"""Brado do Guerreiro: duas batidas, o corpo recolhe e abre (`art/forge/fichas/skill_war_cry.md`). Seis gestos, pelo que
está na mão; o brado (tick `windup`) é o mesmo corpo em todos. Tempos do `CONST` da skill. Lâminas no mundo.

O braço do modelo não dobra: o "punho no peito" é o braço atravessado na frente do corpo, como uma saudação."""
from ...fx.skills.war_cry import CONST
from .comum import GolpeMundo, espelho_v, junto

W, (B1, B2), HOLD = CONST["windup"], CONST["beats"], CONST["hold"]
FIM = W + CONST["recover"]
SOLTA = W + CONST["freeze"]
MAO, LAM, ESQ = (0.06, -0.95, -0.3), (0.0, -0.15, -1.0), (-0.05, -1.0, -0.08)
PARADO = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), cabeca=(0, 0, 0), perna_d=(0, 0, 0),
              perna_e=(0, 0, 0), mao_d=MAO, lamina_d=LAM, mao_e=ESQ)
BASE = dict(perna_d=(12, 0, 5), perna_e=(-20, 0, -5))            # planta os pés, um à frente


def _gesto(nome, nota, descanso, longe, bate, recolhe, aberto, duas=False, corpo=None):
    """`longe` e `bate`: a arma antes e na hora de cada batida. `recolhe`: o corpo fecha. `aberto`: o brado.
    `corpo`: (tronco da 1ª, tronco da 2ª, descida da 1ª, descida da 2ª) nas batidas, quando o comum não serve."""
    g = GolpeMundo(f"cry_{nome}", "cry", None, duracao=FIM, nota=nota)

    def ch(t, ease, **c):
        g.chave(t, ease, **c)
        k = g.chaves[-1].canais
        if duas and "mao_d" in k and "mao_e" not in c:
            k["mao_e"] = junto(k["mao_d"], k["lamina_d"])

    descanso = {**PARADO, **descanso}
    if duas:
        descanso.pop("mao_e")
    ch(0, "easeInOutSine", **descanso)
    #  cada batida: arma lá atrás com o corpo junto, cai em pouco mais de 1 tick, trava `hold` ticks e só então volta
    t1, t2, d1, d2 = corpo or (14, 17, -1.9, -2.4)
    armado = dict(quadril=(-2, 0, 0), quadril_pos=(0, 0.2, 0.8), tronco=(-9, 0, 0), cabeca=(4, 0, 0))
    batido = dict(quadril=(7, 0, 0), quadril_pos=(0, d1, -0.8), tronco=(t1, 0, 0), cabeca=(-4, 0, 0))
    ch(B1 - 1.3, "easeOutCubic", **armado, **{**BASE, **longe})
    ch(B1, "easeInQuad", **batido, **bate)
    ch(B1 + HOLD, "linear", **batido, **bate)
    ch(B2 - 2.4, "easeInOutSine", **{**armado, "tronco": (-13, 0, 0), "quadril_pos": (0, 0.4, 1.0)}, **longe)
    ch(B2 - 1.3, "linear", **{**armado, "tronco": (-14, 0, 0), "quadril_pos": (0, 0.5, 1.1)}, **longe)
    ch(B2, "easeInQuad", **{**batido, "tronco": (t2, 0, 0), "quadril_pos": (0, d2, -1.0)}, **bate)
    ch(B2 + HOLD, "linear", **{**batido, "tronco": (t2, 0, 0), "quadril_pos": (0, d2, -1.0)}, **bate)
    ch(W - 2.6, "easeInOutSine", quadril=(9, 0, 0), quadril_pos=(0, -2.8, 0.6), tronco=(27, 0, 0), cabeca=(12, 0, 0),
       **recolhe)
    ch(W - 1.4, "linear", quadril=(9, 0, 0), quadril_pos=(0, -3.0, 0.6), tronco=(28, 0, 0), cabeca=(13, 0, 0), **recolhe)
    cheio = dict(quadril=(-4, 0, 0), quadril_pos=(0, -0.8, -1.4), tronco=(-12, 0, 0), cabeca=(-14, 0, 0), **aberto, **BASE)
    ch(W, "easeOutCubic", **cheio)
    ch(SOLTA, "linear", **{**cheio, "tronco": (-14, 0, 0)})
    ch(FIM, "easeInOutSine", **descanso)
    return g


ABERTO = dict(mao_d=(0.86, -0.42, 0.16), lamina_d=(0.75, 0.5, -0.45), mao_e=(-0.86, -0.42, 0.16))
FECHA = dict(mao_d=(-0.25, -0.75, -0.6), lamina_d=(-0.35, 0.7, -0.6), mao_e=(0.25, -0.75, -0.6))


def golpes():
    return [
        _gesto("shield", "O escudo vem à frente e a arma bate nele de lado, duas vezes; depois os dois braços abrem.", {},
               dict(mao_d=(0.85, -0.12, -0.5), lamina_d=(0.25, 0.7, -0.65), mao_e=(0.34, -0.26, -0.9)),
               dict(mao_d=(0.22, -0.3, -0.93), lamina_d=(-0.75, 0.5, -0.4), mao_e=(0.4, -0.22, -0.89)),
               dict(FECHA, mao_e=(0.2, -0.6, -0.78)), ABERTO),
        _gesto("chest", "O braço da arma bate atravessado no peito, a lâmina em pé; o outro punho fecha ao lado.", {},
               dict(mao_d=(0.35, -0.5, -0.8), lamina_d=(0.15, 0.95, -0.25), mao_e=(-0.3, -0.9, -0.2)),
               dict(mao_d=(-0.72, -0.42, -0.55), lamina_d=(-0.1, 0.98, -0.1), mao_e=(-0.35, -0.9, 0.2)),
               FECHA, ABERTO),
        _gesto("greatsword", "As duas mãos erguem o espadão de ponta para baixo e o cravam na terra, duas vezes; no brado ele o arranca "
               "e o ergue.",
               dict(mao_d=(0.12, -0.85, -0.5), lamina_d=(0, 0.35, -1)),
               dict(mao_d=(-0.2, 0.75, -0.62), lamina_d=(0.0, -0.74, -0.67)),
               dict(mao_d=(-0.2, 0.22, -0.95), lamina_d=(0.0, -0.86, -0.51)),
               dict(mao_d=(-0.2, 0.62, -0.76), lamina_d=(0.0, -0.86, -0.51)),
               dict(mao_d=(0.6, 0.72, -0.2), lamina_d=(0.35, 0.93, -0.1), mao_e=(-0.86, -0.42, 0.16)), duas=True,
               corpo=(8, 10, -1.4, -1.9)),
        _gesto("mace", "A maça sobe por trás do ombro e a cabeça dela cai no chão à frente, duas vezes; depois os dois braços abrem.", {},
               dict(mao_d=(0.35, 0.8, -0.1), lamina_d=(0.15, 0.75, 0.65), mao_e=(-0.45, -0.45, -0.75)),
               dict(mao_d=(0.15, -0.5, -0.85), lamina_d=(0.0, -0.68, -0.73), mao_e=(-0.55, -0.75, 0.35)),
               dict(FECHA, lamina_d=(-0.3, 0.3, -0.9)), ABERTO, corpo=(26, 30, -2.4, -2.9)),
        _gesto("spear", "O pé da lança bate no chão, a haste em pé; no brado ela abre com o braço.",
               dict(mao_d=(0.25, -0.92, 0.15), lamina_d=(0, 0.04, -1), mao_e=(-0.15, -0.6, -0.78)),
               dict(mao_d=(0.35, 0.45, -0.82), lamina_d=(0.02, 0.99, -0.12), mao_e=(-0.3, -0.9, -0.2)),
               dict(mao_d=(0.35, 0.02, -0.94), lamina_d=(0.02, 1.0, -0.02), mao_e=(-0.35, -0.9, 0.1)),
               dict(mao_d=(0.2, 0.05, -0.97), lamina_d=(0.0, 0.98, -0.2), mao_e=(0.25, -0.75, -0.6)),
               dict(ABERTO, lamina_d=(0.3, 0.95, 0.0))),
        _gesto("blade", "Uma lâmina bate na outra na frente do corpo; os braços abrem com as duas para fora.",
               dict(mao_e=espelho_v(MAO), lamina_e=LAM),
               dict(mao_d=(0.62, -0.2, -0.76), lamina_d=(0.1, 0.7, -0.7), mao_e=(-0.62, -0.2, -0.76), lamina_e=(-0.1, 0.7, -0.7)),
               dict(mao_d=(0.02, -0.25, -0.97), lamina_d=(-0.6, 0.7, -0.38), mao_e=(-0.02, -0.25, -0.97), lamina_e=(0.6, 0.7, -0.38)),
               dict(FECHA, lamina_e=(0.35, 0.7, -0.6)),
               dict(ABERTO, lamina_e=espelho_v(ABERTO["lamina_d"]))),
    ]


NOTAS = "Brado do Guerreiro: seis gestos."
