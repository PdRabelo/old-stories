"""Arremesso do Guerreiro: agarra, ergue, segura mirando e joga (`art/forge/fichas/guerreiro_lote.md`). Tempos do `CONST` da skill.

Seis jeitos de segurar, pelo que está nas mãos, e a ombrada. O corpo do mob não está aqui: quem o prende à mão é a prévia
(`melee/skills/hurl.py`, `PEGA`) e, no jogo, o Java. O modelo não dobra o joelho: o agachamento é o quadril que desce com as pernas
abertas em tesoura. Lâminas no mundo (frente = (0, 0, −1)); a mão no espaço do tronco.
"""
from ...fx.skills.hurl import CONST
from .comum import GolpeMundo, junto

GRAB, UP, THROW, FIM = CONST["grab"], CONST["up"], CONST["throw"], CONST["free"]
OMBRO = CONST["shoulder"]
MAO, LAM, ESQ = (0.06, -0.95, -0.3), (0.0, -0.15, -1.0), (-0.05, -1.0, -0.08)
SOLTO = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), cabeca=(0, 0, 0), perna_d=(0, 0, 0), perna_e=(0, 0, 0))

#: por jeito de segurar: `solto` = a pose parada da família; `baixa` = a arma enquanto a esquerda trabalha (mão, lâmina);
#: `atras` = a arma no arremesso (contrapeso); `alto`, `arma`, `joga` = o braço esquerdo no alto, recuado e soltando;
#: `le` = a lâmina da mão esquerda nesses momentos (armas em par)
JEITO = {
    "one": dict(nota="A mão esquerda fecha no peito, o corpo desce para pegar o peso e sobe com ele; a arma fica baixa.",
                solto=dict(mao_d=MAO, lamina_d=LAM, mao_e=ESQ),
                baixa=((0.42, -0.9, 0.05), (0.3, -0.3, -0.9)), atras=((0.7, -0.6, 0.4), (0.5, 0.25, 0.8))),
    "greatsword": dict(nota="O espadão desce na mão direita, a ponta para trás rente ao chão; ele ergue com a outra.",
                       solto=dict(mao_d=(0.12, -0.85, -0.5), lamina_d=(0, 0.35, -1), mao_e=None),
                       baixa=((0.4, -0.9, 0.12), (0.35, 0.04, 0.93)), atras=((0.72, -0.55, 0.42), (0.55, 0.3, 0.78))),
    "spear": dict(nota="A lança fica deitada na mão direita, junto do quadril, na linha da mira.",
                  solto=dict(mao_d=(0.25, -0.92, 0.15), lamina_d=(0, 0.04, -1), mao_e=(-0.15, -0.6, -0.78)),
                  baixa=((0.42, -0.9, 0.05), (0.1, 0.02, -1)), atras=((0.62, -0.7, 0.35), (0.3, 0.28, -0.9))),
    "shield": dict(nota="O braço do escudo dá a volta no corpo e o prende contra o ombro; ele joga com o escudo empurrando.",
                   solto=dict(mao_d=MAO, lamina_d=LAM, mao_e=ESQ),
                   baixa=((0.42, -0.9, 0.05), (0.3, -0.3, -0.9)), atras=((0.7, -0.6, 0.4), (0.5, 0.25, 0.8)),
                   alto=(-0.3, 0.32, -0.9), arma=(-0.5, 0.5, -0.7), joga=(0.0, 0.5, -0.86)),
    "twin": dict(nota="As lâminas não largam a mão: ele prende o corpo com o antebraço, a adaga virada para fora.",
                 solto=dict(mao_d=MAO, lamina_d=LAM, mao_e=(-MAO[0], *MAO[1:]), lamina_e=LAM),
                 baixa=((0.42, -0.9, 0.05), (0.3, -0.3, -0.9)), atras=((0.7, -0.6, 0.4), (0.5, 0.25, 0.8)),
                 alto=(-0.22, 0.66, -0.72), arma=(-0.35, 0.8, -0.4), joga=(0.0, 0.55, -0.84),
                 le=((-0.92, 0.3, -0.25), (-0.95, 0.25, -0.2), (-0.85, 0.2, -0.5))),
    "katar": dict(nota="Prende com o antebraço, os dois katares afastados do corpo; joga como um soco.",
                  solto=dict(mao_d=(0.12, -0.5, -0.86), lamina_d=(0, 0.2873, -0.9578), mao_e=(-0.12, -0.5, -0.86),
                             lamina_e=(0, 0.2873, -0.9578)),
                  baixa=((0.45, -0.82, -0.3), (0.3, -0.35, -0.88)), atras=((0.7, -0.55, 0.45), (0.45, 0.1, 0.88)),
                  alto=(-0.22, 0.66, -0.72), arma=(-0.35, 0.8, -0.4), joga=(0.0, 0.55, -0.84),
                  le=((-0.9, 0.35, -0.3), (-0.8, 0.45, -0.4), (-0.7, 0.3, -0.65))),
}


def _pernas(d, e):
    return dict(perna_d=(d, 0, 4), perna_e=(e, 0, -4))


def agarra(jeito):
    j = JEITO[jeito]
    g = GolpeMundo(f"hurl_{jeito}", "hurl", None, duracao=FIM, nota=j["nota"])
    solto = {**SOLTO, **{k: v for k, v in j["solto"].items() if v is not None}}
    alto, arma, joga = j.get("alto", (-0.16, 0.96, -0.2)), j.get("arma", (-0.3, 0.86, 0.42)), j.get("joga", (-0.05, 0.62, -0.78))
    le = j.get("le")
    par = lambda i: {} if le is None else {"lamina_e": le[i]}      # noqa: E731
    baixa = dict(zip(("mao_d", "lamina_d"), j["baixa"]))
    atras = dict(zip(("mao_d", "lamina_d"), j["atras"]))

    def ch(t, ease, **c):
        g.chave(t, ease, **c)
        k = g.chaves[-1].canais
        if j["solto"].get("mao_e", 0) is None and "mao_e" not in k:         # o espadão volta às duas mãos
            k["mao_e"] = junto(k["mao_d"], k["lamina_d"])

    ch(0, "easeInOutSine", **solto)
    #  recolhe e dá o passo: o ombro esquerdo passa na frente e a mão fecha
    ch(GRAB * 0.45, "easeOutSine", quadril=(2, 0, 0), quadril_pos=(0, -1.2, 0.8), tronco=(8, -20, 0), cabeca=(-6, 14, 0),
       mao_e=(-0.55, -0.55, 0.3), **baixa, **par(0), **_pernas(16, -22))
    ch(GRAB, "easeInQuad", quadril=(9, 0, 0), quadril_pos=(0, -2.6, -3.4), tronco=(14, 30, 0), cabeca=(-10, -20, 0),
       mao_e=(0.08, -0.08, -1.0), **baixa, **par(0), **_pernas(30, -46))
    #  puxa para baixo: o corpo inteiro entra debaixo do peso
    ch(GRAB + 1.2, "easeOutSine", quadril=(8, 0, 0), quadril_pos=(0, -4.6, -1.0), tronco=(26, 16, 0), cabeca=(-18, -10, 0),
       mao_e=(0.02, -0.2, -0.98), **par(0), **_pernas(44, -56))
    #  e sobe com ele; no fim, o peso assenta e empurra o corpo de volta
    ch(UP, "easeInOutQuad", quadril=(-3, 0, 0), quadril_pos=(0, -0.6, 0.6), tronco=(-10, -4, 7), cabeca=(4, 2, 5), mao_e=alto,
       **par(1), **_pernas(16, -26))
    ch(UP + 1.6, "easeInOutSine", quadril=(0, 0, 0), quadril_pos=(0, -3.0, 0.3), tronco=(-5, 0, 11), cabeca=(3, 0, 4), mao_e=alto,
       **par(1), **_pernas(32, -40))
    ch(UP + 3.2, "easeInOutSine", quadril_pos=(0, -2.0, 0.2), tronco=(-4, 0, 9), mao_e=alto, **baixa, **par(1), **_pernas(24, -34))
    #  recua para jogar
    ch(THROW - 1.1, "easeInOutSine", quadril=(-6, -6, 0), quadril_pos=(0, -3.0, 2.2), tronco=(-16, -26, 8), cabeca=(12, 22, 0),
       mao_e=arma, **baixa, **par(1), **_pernas(34, -34))
    solta = dict(quadril=(12, 4, 0), quadril_pos=(0, -2.0, -4.4), tronco=(14, 28, 0), cabeca=(-16, -22, 0), **_pernas(-46, 40))
    ch(THROW, "easeInQuad", **solta, mao_e=joga, **atras, **par(2))
    ch(THROW + 2.5, "easeOutCubic", **{**solta, "tronco": (32, 40, 0), "quadril_pos": (0, -3.4, -4.8)},
       mao_e=(0.3, -0.35, -0.88), **atras, **par(2))
    ch(FIM, "easeInOutSine", **solto)
    return g


def ombrada():
    """Mob grande ou chefe: o ombro esquerdo entra inteiro, o braço fechado no peito. Um gesto só para todas as armas."""
    g = GolpeMundo("hurl_shoulder", "hurl", None, duracao=FIM - 4,
                   nota="Grande demais para erguer: ele fecha o braço, abaixa e entra com o ombro.")
    baixa = dict(mao_d=(0.5, -0.8, 0.35), lamina_d=(0.4, -0.05, 0.9))
    g.chave(0, **SOLTO, mao_d=MAO, lamina_d=LAM, mao_e=ESQ)
    g.chave(OMBRO - 1.5, "easeOutCubic", quadril=(4, -10, 0), quadril_pos=(0, -3.2, 3.2), tronco=(14, -34, 0), cabeca=(-8, 30, 0),
            mao_e=(0.35, -0.6, -0.72), **baixa, **_pernas(40, -30))
    bate = dict(quadril=(16, 26, 0), quadril_pos=(0, -3.0, -6.5), tronco=(20, 46, -10), cabeca=(-14, -50, 0),
                mao_e=(0.62, -0.5, -0.6), **baixa, **_pernas(26, -56))
    g.chave(OMBRO, "easeInQuad", **bate)
    g.chave(OMBRO + 3, "linear", **bate)                            # o choque: nada se mexe
    g.chave(OMBRO + 5, "easeOutSine", **{**bate, "quadril_pos": (0, -2.6, -4.5), "tronco": (14, 34, -6)})
    g.chave(FIM - 4, "easeInOutSine", **SOLTO, mao_d=MAO, lamina_d=LAM, mao_e=ESQ)
    return g


#: forma da prévia (`cena.ARMAS`) -> jeito
FORMA = {"espada": "one", "espadao": "greatsword", "machado": "one", "maca": "one", "lanca": "spear", "adaga": "one",
         "adagas": "twin", "katar": "katar", "escudo": "shield"}


def golpes():
    return [agarra(j) for j in JEITO] + [ombrada()]


NOTAS = "Arremesso do Guerreiro: seis jeitos de segurar e a ombrada."
