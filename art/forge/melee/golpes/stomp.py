"""O pisão do Inabalável: um tranco curto (11 ticks) por cima do que o corpo estiver fazendo. Não trava nada: o joelho sobe, a
bota desce no `stomp` do `CONST` e o peso assenta. A arma só acompanha; quem muda por forma é o jeito de segurar.
`d` = direção no mundo (direita, cima, −frente)."""
from ...fx.skills.unshakable import CONST
from .. import golpe as G
from . import axe, dagger, dual_daggers, greatsword, katar, mace, spear, sword
from .comum import espelho_v, junto, no_tronco
from .crushing import _descanso

PISA, FIM = CONST["stomp"], CONST["free"]
SOBE = dict(quadril=(-3, 0, 0), quadril_pos=(0, 0.3, 0.6), tronco=(-7, 0, 0), cabeca=(5, 0, 0), perna_d=(-62, 0, 4), perna_e=(4, 0, -3))
BATE = dict(quadril=(4, 0, 0), quadril_pos=(0, -2.4, -0.4), tronco=(15, 0, 0), cabeca=(-9, 0, 0), perna_d=(-30, 0, 9),
            perna_e=(26, 0, -9))


def pisao(nome, mod, nota, alto, baixo, duas=False, par=False, livre=((-0.45, -0.75, -0.4), (-0.62, -0.75, 0.2))):
    """`alto` e `baixo`: (mão, lâmina) com o joelho erguido e na pisada. `livre`: a outra mão nos dois momentos."""
    g = G.Golpe(f"stomp_{nome}", "stomp", None, duracao=FIM, nota=nota)
    repouso = {**_descanso(mod), "cabeca": (0, 0, 0)}

    def pose(corpo, arma, esq):
        c = dict(corpo)
        no = lambda v: no_tronco(v, c["tronco"], c["quadril"])                       # noqa: E731
        c["mao_d"], c["lamina_d"] = no(arma[0]), no(arma[1])
        if duas:
            c["mao_e"] = junto(c["mao_d"], c["lamina_d"])
        elif par:
            c["mao_e"], c["lamina_e"] = espelho_v(c["mao_d"]), espelho_v(c["lamina_d"])
        else:
            c["mao_e"] = no(esq)
        return c

    bate = pose(BATE, baixo, livre[1])
    g.chave(0, **repouso)
    g.chave(PISA - 0.8, "easeOutCubic", **pose(SOBE, alto, livre[0]))
    g.chave(PISA, "easeInQuad", **bate)
    g.chave(PISA + 2.5, "linear", **bate)
    g.chave(FIM, "easeInOutSine", **repouso)
    return g


UMA = (((0.35, -0.7, -0.6), (0.15, 0.35, -0.92)), ((0.62, -0.75, -0.2), (0.45, -0.1, -0.9)))
ESCUDO = ((-0.2, -0.35, -0.9), (-0.25, -0.5, -0.85))


def golpes():
    return [
        pisao("sword", sword, "O joelho sobe, a bota racha o chão; a espada abre para o lado com o peso.", *UMA),
        pisao("shield", sword, "O escudo fica à frente e desce junto com a bota.", *UMA, livre=ESCUDO),
        pisao("greatsword", greatsword, "O espadão nas duas mãos, atravessado na frente, cai um palmo com o corpo.",
              ((0.0, -0.45, -0.9), (0.0, 0.75, -0.66)), ((0.0, -0.8, -0.6), (0.0, 0.5, -0.87)), duas=True),
        pisao("axe", axe, "O machado abre para o lado e pesa.", *UMA),
        pisao("mace", mace, "A maça abre para o lado e pesa.", *UMA),
        pisao("spear", spear, "A haste em pé: o pé da lança bate no chão junto com a bota.",
              ((0.35, -0.35, -0.87), (0.02, 0.99, -0.12)), ((0.4, -0.72, -0.57), (0.05, 0.99, -0.1))),
        pisao("dagger", dagger, "O punho da adaga fecha e desce com o corpo.", *UMA),
        pisao("dual_daggers", dual_daggers, "Os dois braços abrem com o peso.", *UMA, par=True),
        pisao("katar", katar, "Os dois punhos descem fechados, lâminas à frente.",
              ((0.35, -0.6, -0.72), (0.2, -0.2, -0.96)), ((0.6, -0.75, -0.28), (0.4, -0.45, -0.8)), par=True),
    ]


NOTAS = "Pisão do Inabalável: nove jeitos de segurar."
