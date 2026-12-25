"""Arrastão do Guerreiro: o laço de empurrar e a arrancada, cada arma do seu jeito (`art/forge/fichas/guerreiro_lote.md`).

`plow_drag_<jeito>` crava em 2 ticks e fica em laço (um passo a cada 3 ticks); `plow_rip_<jeito>` parte da mesma pose, afunda mais e
arranca no tick 2 dela (19 da skill). A ponta fica **dentro** do chão de verdade: `_enterra` acha a inclinação da arma que põe a ponta na
profundidade pedida, com o comprimento medido do modelo. Mãos e lâminas em direções do mundo (frente = (0, 0, −1)).
"""
import math

import numpy as np

from ...fx.skills.plow import CONST
from .. import golpe as G
from .. import previa as P
from .comum import junto, no_tronco

PLANT, PASSO = CONST["plant"], 3
HIT = CONST["rip"] - PLANT - CONST["drag"]              # 2: da última passada à arrancada
SOBE = 2.0
FIM = CONST["free"] - PLANT - CONST["drag"]
#: do punho à ponta, em blocos (medido nos modelos 3D da forja)
COMPRIMENTO = {"sword": 1.21, "shield": 1.21, "greatsword": 1.63, "axe": 1.26, "mace": 1.09, "spear": 1.72, "dagger": 0.86, "twin": 0.86,
               "katar": 0.67}
MAO, LAM, ESQ = (0.06, -0.95, -0.3), (0.0, -0.15, -1.0), (-0.05, -1.0, -0.08)
SOLTO = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), cabeca=(0, 0, 0), perna_d=(0, 0, 0), perna_e=(0, 0, 0))

#: `corpo` = (quadril, quadril_pos, tronco) empurrando; `mao` e `rumo` (para onde a arma aponta, visto de cima) no chão; `fundo` = quanto
#: a ponta entra; `esq` = a mão esquerda: número = pixels do cabo abaixo da direita, vetor = direção, None = espelha (armas em par)
JEITO = {
    "sword": dict(nota="As duas mãos no cabo, a ponta enterrada à frente, o corpo todo em cima dela.",
                  corpo=((14, 0, 0), (0, -2.8, -1), (26, -12, 0)), mao=(-0.12, -0.45, -0.89), rumo=(0, -1), fundo=0.17, esq=2.5,
                  descanso=dict(mao_d=MAO, lamina_d=LAM, mao_e=ESQ)),
    "shield": dict(nota="O escudo vai na frente como a pá do arado; a espada rasga o chão ao lado dele.",
                   corpo=((14, 0, 0), (0, -2.8, -1), (24, 14, 0)), mao=(0.2, -0.88, -0.42), rumo=(-0.1, -1), fundo=0.17,
                   esq=(0.25, -0.42, -0.87), descanso=dict(mao_d=MAO, lamina_d=LAM, mao_e=ESQ)),
    "greatsword": dict(nota="O ombro empurra; o espadão vem enterrado atrás do corpo e passa por baixo de tudo na arrancada.",
                       corpo=((14, 8, 0), (0, -3.0, -1.5), (24, 40, 0)), mao=(0.3, -0.92, 0.25), rumo=(0.12, 1), fundo=0.2, esq=2.5,
                       descanso=dict(mao_d=(0.12, -0.85, -0.5), lamina_d=(0, 0.35, -1))),
    "axe": dict(nota="O machado morde o chão pela cabeça e ele empurra o cabo.",
                corpo=((14, 0, 0), (0, -2.8, -1), (26, -12, 0)), mao=(-0.12, -0.38, -0.92), rumo=(0, -1), fundo=0.24, esq=2.5,
                descanso=dict(mao_d=MAO, lamina_d=LAM, mao_e=ESQ)),
    "mace": dict(nota="A maça vai de cabeça no chão, o cabo quase em pé, empurrada com os dois braços esticados.",
                 corpo=((14, 0, 0), (0, -2.8, -1), (28, -10, 0)), mao=(-0.12, -0.12, -0.98), rumo=(0, -1), fundo=0.22, esq=2.5,
                 descanso=dict(mao_d=MAO, lamina_d=LAM, mao_e=ESQ)),
    "spear": dict(nota="A lança vai à frente como um arado, a haste presa no quadril; no fim ela levanta como um forcado.",
                  corpo=((14, 0, 0), (0, -3.0, -1), (24, 22, 0)), mao=(0.22, -0.95, -0.2), rumo=(-0.16, -1), fundo=0.2, esq=-6.0,
                  descanso=dict(mao_d=(0.25, -0.92, 0.15), lamina_d=(0, 0.04, -1), mao_e=(-0.15, -0.6, -0.78))),
    "dagger": dict(nota="Quase de joelhos: a adaga é curta e o corpo tem de ir até o chão com ela.",
                   corpo=((20, 0, 0), (0, -4.6, -1.5), (36, -14, 0)), mao=(-0.1, -0.9, -0.42), rumo=(0, -1), fundo=0.14, esq=2.0,
                   descanso=dict(mao_d=MAO, lamina_d=LAM, mao_e=ESQ)),
    "twin": dict(nota="Uma lâmina em cada mão, as duas baixas: dois riscos, e o corte de baixo para cima abre em V.",
                 corpo=((20, 0, 0), (0, -4.6, -1.5), (36, 0, 0)), mao=(0.12, -0.88, -0.45), rumo=(0.08, -1), fundo=0.14, esq=None,
                 descanso=dict(mao_d=MAO, lamina_d=LAM, mao_e=(-MAO[0], *MAO[1:]), lamina_e=LAM)),
    "katar": dict(nota="Os dois punhos no chão, as pontas como garras; ele sai num gancho duplo.",
                  corpo=((22, 0, 0), (0, -5.0, -1.5), (40, 0, 0)), mao=(0.1, -0.9, -0.42), rumo=(0.06, -1), fundo=0.13, esq=None,
                  descanso=dict(mao_d=(0.12, -0.5, -0.86), lamina_d=(0, 0.2873, -0.9578), mao_e=(-0.12, -0.5, -0.86),
                                lamina_e=(0, 0.2873, -0.9578))),
}


def _u(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _punho(canais):
    """O punho e o rumo da lâmina direita no mundo (blocos; espaço da prévia) numa pose, pelas contas do jogo."""
    antes, avisos = P.ITENS, set(G.AVISOS)                   # as tentativas de `_enterra` não contam como aviso
    P.ITENS = {"d": ("iron_sword", 1.0), "e": None}
    try:
        g = G.Golpe("_mede", "plow", None, duracao=0)
        g.chave(0, **canais)
        ponta, punho = P.ponta(P.matrizes(P.pose_em(g.exportar(), 0)))
    finally:
        P.ITENS = antes
        G.AVISOS.intersection_update(avisos)
    return punho, _u(ponta - punho)


def _enterra(jeito, quadril, pos, tronco, mao, rumo, fundo):
    """A direção da arma (mundo) que deixa a ponta `fundo` blocos abaixo do chão."""
    L, h = COMPRIMENTO[jeito], np.hypot(*rumo)
    incl = 35.0
    for _ in range(9):
        a = math.radians(incl)
        v = (rumo[0] / h * math.cos(a), -math.sin(a), rumo[1] / h * math.cos(a))
        punho, u = _punho(dict(quadril=quadril, quadril_pos=pos, tronco=tronco, mao_d=no_tronco(_u(mao), tronco, quadril),
                               lamina_d=no_tronco(v, tronco, quadril)))
        falta = (punho + u * L)[1] + fundo                      # > 0: ainda alto
        incl = min(84.0, max(4.0, incl + math.degrees(falta / L) * 0.8))
    return v


def _pose(jeito, quadril, pos, tronco, mao, lamina, esq="jeito"):
    """Os canais de uma pose com mãos e lâmina no mundo."""
    T = lambda v: no_tronco(_u(v), tronco, quadril)             # noqa: E731
    c = dict(quadril=quadril, quadril_pos=pos, tronco=tronco, mao_d=T(mao), lamina_d=T(lamina))
    esq = JEITO[jeito]["esq"] if isinstance(esq, str) else esq
    if esq is None:
        c.update(mao_e=T((-mao[0], *mao[1:])), lamina_e=T((-lamina[0], *lamina[1:])))
    elif isinstance(esq, (int, float)):
        c["mao_e"] = junto(c["mao_d"], c["lamina_d"], esq)
    else:
        c["mao_e"] = T(esq)
    return c


def _empurra(jeito, desce=0.0, fundo=0.0, inclina=0.0):
    j = JEITO[jeito]
    q, (x, y, z), (p, w, r) = j["corpo"]
    corpo = (q, (x, y - desce, z), (p + inclina, w, r))
    return _pose(jeito, *corpo, j["mao"], _enterra(jeito, *corpo, j["mao"], j["rumo"], j["fundo"] + fundo))


def _pernas(jeito, a):
    p = JEITO[jeito]["corpo"][0][0]
    return dict(perna_d=(-p * 0.7 - a, 0, 3), perna_e=(-p * 0.7 + a, 0, -3))


def _solto(jeito):
    c = {**SOLTO, **JEITO[jeito]["descanso"]}
    if "mao_e" not in c:
        c["mao_e"] = junto(c["mao_d"], c["lamina_d"])
    return c


def arrasta(jeito):
    j = JEITO[jeito]
    g = G.Golpe(f"plow_drag_{jeito}", "plow", None, loop_desde=PLANT, duracao=PLANT + 2 * PASSO, nota=j["nota"])
    q, pos, (p, w, r) = j["corpo"]
    tras = j["rumo"][1] > 0
    olha = dict(cabeca=(-min(38, q[0] + p - 8), -w * 0.9, 0))
    g.chave(0, **_solto(jeito))
    #  ergue um palmo e enfia: a arma desce com o peso
    ergue = _pose(jeito, (2, 0, 0), (0, 0.2, 1.0), (-4, w * 0.6, 0), (0.25, -0.5, 0.75) if tras else (0.1, -0.05, -1),
                  (0.15, -0.1, 1) if tras else (0, -0.62, -0.78))
    g.chave(PLANT - 1.1, "easeOutSine", **ergue, cabeca=(4, -w * 0.5, 0), **_pernas(jeito, 14))
    fundo, alto = _empurra(jeito, 0.5), _empurra(jeito, -0.3)
    g.chave(PLANT, "easeInQuad", **fundo, **olha, **_pernas(jeito, 40))
    for i, lado in ((1, -1), (2, 1)):                   # o corpo ergue no meio da passada e cai no fim: anda como quem empurra carroça
        t = PLANT + PASSO * i
        g.chave(t - PASSO * 0.45, "easeInOutSine", **alto, **_pernas(jeito, -5 * lado))
        g.chave(t, "easeInSine", **fundo, **olha, **_pernas(jeito, 40 * lado))
    return g


#: a arrancada (mundo): (mão, lâmina) no tick da pancada e no alto
SAI = {
    "sword": (((-0.05, -0.2, -0.98), (0, 0.45, -0.9)), ((0.1, 0.8, -0.6), (0.05, 0.98, 0.25))),
    "spear": (((0.1, -0.62, -0.78), (-0.05, 0.42, -0.9)), ((0.1, 0.05, -1), (0, 0.86, -0.5))),
    "twin": (((0.25, -0.2, -0.95), (0.2, 0.5, -0.85)), ((0.62, 0.72, -0.35), (0.5, 0.86, 0.1))),
    "katar": (((0.18, -0.1, -0.98), (0.05, 0.6, -0.8)), ((0.35, 0.86, -0.4), (0.12, 0.98, -0.18))),
}


def arranca(jeito):
    j = JEITO[jeito]
    g = G.Golpe(f"plow_rip_{jeito}", "plow", None, duracao=FIM, nota=j["nota"])
    w = j["corpo"][2][1]
    tras = j["rumo"][1] > 0
    esq = {"esq": (-0.75, -0.3, -0.6)} if jeito == "shield" else {}
    g.chave(0, **_empurra(jeito, 0.5), **_pernas(jeito, -40))
    #  Chaves só em meios ticks: o arquivo guarda dois quadros por tick, e o que cai no meio deles se perde.
    (m1, l1), (m2, l2) = SAI.get(jeito, SAI["sword"])
    if tras:                                            # o espadão passa por baixo do corpo, dentro da terra, e sai na frente
        for t, corpo, mao, lam in (
                (0.5, ((14, 8, 0), (0, -4.0, -1.5), (28, 32, 0)), (0.28, -0.94, 0.1), (0.14, -0.62, 0.78)),
                (1.0, ((13, 6, 0), (0, -4.2, -1.8), (26, 20, 0)), (0.2, -0.9, -0.4), (0.12, -0.96, 0.05)),
                (1.5, ((10, 3, 0), (0, -3.6, -2.2), (16, 8, 0)), (0.1, -0.76, -0.64), (0.06, -0.4, -0.91))):
            g.chave(t, "linear", **_pose(jeito, *corpo, mao, lam), cabeca=(-20, -corpo[2][1] * 0.7, 0), **_pernas(jeito, -50))
    else:                                               # entra embaixo: o corpo desce e a ponta afunda mais
        g.chave(HIT - 1.0, "easeOutSine", **_empurra(jeito, 1.7, 0.12, 6), cabeca=(-26, -w * 0.7, 0), **_pernas(jeito, -50))
        if jeito in ("sword", "axe", "mace", "dagger"):         # sem esta, o pulso leva a lâmina para o lado em vez de para cima
            g.chave(HIT - 0.5, "linear", **_pose(jeito, (10, 0, 0), (0, -3.4, -2.0), (18, -7, 0), (-0.08, -0.42, -0.9), (0, -0.12, -0.99)),
                    cabeca=(-18, 6, 0), **_pernas(jeito, -48))
    g.chave(HIT, "linear", **_pose(jeito, (6, 0, 0), (0, -2.6, -2.6), (8, -4, 0), m1, l1, **esq),
            cabeca=(-10, 4, 0), perna_d=(-4, 0, 3), perna_e=(-44, 0, -3))
    topo = {**_pose(jeito, (-6, 0, 0), (0, 0.3, -2.0), (-16, -8, 0), m2, l2, **esq), "cabeca": (-8, 6, 0), "perna_d": (26, 0, 3),
            "perna_e": (-22, 0, -3)}
    g.chave(HIT + SOBE, "easeOutCubic", **topo)            # o arco leva 2 ticks inteiros: o rastro sai redondo
    g.chave(HIT + SOBE + CONST["freeze"], "linear", **topo)
    g.chave(FIM, "easeInOutSine", **_solto(jeito))
    return g


#: forma da prévia (`cena.ARMAS`) -> jeito
FORMA = {"espada": "sword", "espadao": "greatsword", "machado": "axe", "maca": "mace", "lanca": "spear", "adaga": "dagger",
         "adagas": "twin", "katar": "katar", "escudo": "shield"}


def golpes():
    return [arrasta(j) for j in JEITO] + [arranca(j) for j in JEITO]


NOTAS = "Arrastão do Guerreiro: nove laços de empurrar e nove arrancadas."
