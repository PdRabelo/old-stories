"""Golpe de Sangue do Guerreiro (`fx/skills/blood_strike.py`): o contrário do Golpe Esmagador. O braço da arma cai **para trás
e para baixo**, estendido, para o sangue correr do ombro à ponta; o golpe **sobe**. A maça é a exceção do contato: o mesmo braço
baixo dá a volta inteira por trás e cai no chão. Mãos e lâminas dadas no MUNDO (frente = (0, 0, -1), direita = +x)."""
from ...fx.skills.blood_strike import CONST
from .. import golpe as G
from .comum import espelho_v, junto, no_tronco
from .crushing import _descanso
from . import axe, dagger, dual_daggers, greatsword, katar, mace, spear, sword

W, FIM = CONST["windup"], CONST["free"]
#  o preparo: ombro direito lá atrás, corpo baixo, a perna de trás dobra
BAIXO = dict(quadril=(8, 16, 0), quadril_pos=(0, -2.4, 1.4), perna_d=(24, 0, 4), perna_e=(-26, 0, -4))
FUNDO = dict(quadril=(9, 20, 0), quadril_pos=(0, -3.0, 2.2), perna_d=(30, 0, 5), perna_e=(-30, 0, -5))
ABRE = dict(quadril=(4, -10, 0), quadril_pos=(0, -0.8, -2.6), perna_d=(-28, 0, 3), perna_e=(24, 0, -3))
BOTE = dict(quadril=(13, -8, 0), quadril_pos=(0, -3.0, -4.0), perna_d=(-40, 0, 2), perna_e=(32, 0, -2))


class Fluxo:
    """Um Golpe em que cada pose vem no mundo; o tronco e o quadril da própria chave fazem a conta."""

    def __init__(self, nome, mod, nota, duas=False, dur=FIM, prefixo="blood"):
        self.g = G.Golpe(f"{prefixo}_{nome}", prefixo, None, duracao=dur, nota=nota)
        self.mod, self.duas, self.dur = mod, duas, dur
        self.g.chave(0, **_descanso(mod))

    def em(self, t, ease, tronco, corpo, mao=None, lam=None, mao_e=None, lam_e=None, **mais):
        q = corpo.get("quadril", (0, 0, 0))
        c = dict(tronco=tronco, **corpo, **mais)
        for nome, v in (("mao_d", mao), ("lamina_d", lam), ("mao_e", mao_e), ("lamina_e", lam_e)):
            if v is not None:
                c[nome] = no_tronco(v, tronco, q)
        if self.duas:
            c["mao_e"] = junto(c["mao_d"], c["lamina_d"])
        self.g.chave(t, ease, **c)
        return self

    def trava(self, t):
        """Ninguém se mexe da última chave até `t`."""
        u = {}
        for k in sorted(self.g.chaves, key=lambda k: k.t):
            u.update(k.canais)
        u.pop("giro_d", None)
        self.g.chave(t, "linear", **u)
        return self

    def solta(self):
        self.g.chave(self.dur, "easeInOutSine", **_descanso(self.mod))
        return self.g


def _corte(nome, mod, nota, passa, fim, tronco_fim=(-4, -34, 0), duas=False, tras=((0.42, -0.72, 0.55), (0.3, -0.34, 0.89)),
           esq=((-0.35, -0.55, -0.76), (-0.55, -0.7, 0.45))):
    """O corte que sobe: 0 descanso, 3,5 embaixo e atrás, 4,8 esticado, 5,9 na frente, 7,1 em cima, trava 3, 16 livre."""
    def e(v):
        return {} if duas else {"mao_e": v}
    f = Fluxo(nome, mod, nota, duas)
    f.em(3.5, "easeOutCubic", (12, 34, 0), BAIXO, *tras, **e(esq[0]))
    f.em(4.8, "easeOutSine", (14, 44, 0), FUNDO, *tras, **e(esq[0]))
    f.em(5.9, "easeInQuad", (9, -2, 0), {**ABRE, "quadril_pos": (0, -2.2, -1.6)}, *passa, **e((-0.6, -0.6, -0.3)))
    f.em(7.1, "easeOutQuad", tronco_fim, ABRE, *fim, **e(esq[1]))
    return f.trava(7.1 + CONST["freeze"]).solta()


def _estocada(nome, mod, nota):
    """Lança e adaga: a ponta fica na linha, baixa; o bote entra subindo."""
    f = Fluxo(nome, mod, nota)
    y, s = (0.02, 0.04) if nome == "spear" else (0.1, 0.2)
    f.em(3.5, "easeOutCubic", (10, 40, 0), BAIXO, (0.4, -0.72, 0.56), (0.0, -0.16, -0.98), (-0.3, -0.45, -0.84))
    f.em(5.2, "easeOutSine", (12, 50, 0), FUNDO, (0.36, -0.66, 0.66), (0.0, -0.2, -0.98), (-0.25, -0.4, -0.88))
    f.em(W, "easeInQuad", (12, -30, 0), BOTE, (0.04, y, -1.0), (0.0, s, -1.0), (-0.45, -0.6, 0.66))
    f.em(W + 1, "easeOutQuad", (11, -34, 0), BOTE, (0.02, y + 0.05, -1.0), (0.0, s + 0.03, -1.0), (-0.45, -0.6, 0.66))
    return f.trava(W + 1 + CONST["freeze"]).solta()


def _maca():
    f = Fluxo("mace", mace, "O braço cai para trás com a maça pesando na ponta; ela dá a volta inteira por trás do ombro e "
                            "esmaga o sangue no chão.")
    f.em(3.2, "easeOutCubic", (12, 34, 0), BAIXO, (0.42, -0.72, 0.55), (0.3, -0.34, 0.89), (-0.35, -0.55, -0.76))
    f.em(4.4, "easeInOutSine", (4, 36, 0), FUNDO, (0.5, -0.1, 0.86), (0.3, 0.3, 0.9), (-0.35, -0.4, -0.85))
    f.em(5.2, "linear", (-8, 14, 0), dict(BAIXO, quadril=(-2, 6, 0), quadril_pos=(0, 0.6, 0)), (0.25, 0.95, 0.1),
         (0.1, 0.8, 0.6), (-0.4, -0.2, -0.9))
    f.em(W, "easeInQuad", (30, -8, 0), dict(BOTE, quadril=(16, -4, 0)), (0.1, -0.66, -0.75), (0.0, -0.86, -0.5), (-0.6, -0.55, 0.55))
    return f.trava(W + CONST["freeze"] + 1).solta()


def _duplas():
    """A direita sobe da direita no 6, a esquerda da esquerda no 9: o X fica aberto no ar."""
    tras, tlam = (0.5, -0.7, 0.5), (0.35, -0.35, 0.87)
    alto, alam = (-0.45, 0.24, -0.86), (-0.8, 0.45, -0.4)
    meio, mlam = (0.45, -0.4, -0.8), (0.75, -0.05, -0.66)
    et = (espelho_v(tras), espelho_v(tlam))
    f = Fluxo("dual_daggers", dual_daggers, "Os dois braços caem para trás; uma adaga sobe, a outra a cruza.")
    f.em(3.5, "easeOutCubic", (16, 8, 0), dict(BAIXO, quadril=(8, 4, 0)), tras, tlam, *et)
    f.em(5.0, "easeOutSine", (20, 14, 0), dict(FUNDO, quadril=(9, 6, 0)), tras, tlam, *et)
    f.em(5.9, "easeInQuad", (8, 0, 0), ABRE, meio, mlam, *et)
    f.em(7.2, "easeOutQuad", (0, -22, 0), ABRE, alto, alam, *et)
    f.em(8.1, "linear", (0, -24, 0), ABRE, alto, alam, *et)
    f.em(8.9, "easeInQuad", (4, 0, 0), dict(ABRE, quadril=(4, 4, 0)), (-0.2, 0.22, -0.95), alam, espelho_v(meio), espelho_v(mlam))
    f.em(10.3, "easeOutQuad", (-6, 16, 0), dict(ABRE, quadril=(2, 8, 0)), (-0.22, 0.2, -0.95), alam, espelho_v(alto), espelho_v(alam))
    return f.trava(13).solta()


def _katar():
    """Três socos que sobem: 6, 9 e 12. Direita, esquerda, e a direita mais funda."""
    rec, soco = (0.42, -0.74, 0.52), (0.05, 0.12, -1.0)
    sl, rl = (0.0, 0.3, -0.95), (0.0, -0.2, -0.98)
    f = Fluxo("katar", katar, "Os punhos caem para trás; três estocadas que sobem, alternando.", dur=FIM + 2)
    f.em(3.5, "easeOutCubic", (14, 14, 0), dict(BAIXO, quadril=(8, 8, 0)), rec, rl, espelho_v(rec), rl)
    f.em(5.2, "easeOutSine", (16, 24, 0), dict(FUNDO, quadril=(9, 12, 0)), rec, rl, espelho_v(rec), rl)
    d, e = dict(ABRE, quadril=(8, -8, 0)), dict(ABRE, quadril=(8, 8, 0))
    f.em(6, "easeInQuad", (8, -26, 0), d, soco, sl, espelho_v(rec), rl)
    f.em(7.4, "linear", (8, -28, 0), d, soco, sl, espelho_v(rec), rl)
    f.em(9, "easeInQuad", (8, 26, 0), e, rec, rl, espelho_v(soco), sl)
    f.em(10.4, "linear", (8, 28, 0), e, rec, rl, espelho_v(soco), sl)
    f.em(12, "easeInQuad", (12, -34, 0), BOTE, (0.03, 0.2, -0.98), sl, espelho_v(rec), rl)
    return f.trava(12 + CONST["freeze"]).solta()


def golpes():
    return [
        _corte("sword", sword, "A espada arrasta o sangue de baixo e atrás e sobe na diagonal até o outro ombro.",
               ((0.42, -0.42, -0.8), (0.72, -0.1, -0.68)), ((-0.5, 0.2, -0.84), (-0.82, 0.38, -0.42))),
        _corte("greatsword", greatsword, "O espadão pende atrás do quadril; as duas mãos o arrancam do chão e o corte sobe na linha.",
               ((0.02, -0.5, -0.87), (0.0, -0.12, -0.99)), ((0.0, 0.55, -0.83), (0.0, 0.88, -0.47)), (-10, -8, 0), True,
               ((0.2, -0.86, 0.3), (0.3, -0.26, 0.92))),
        _corte("axe", axe, "O machado sobe de trás da perna e abre o alvo de baixo para cima.",
               ((0.1, -0.55, -0.83), (0.24, -0.2, -0.95)), ((-0.14, 0.55, -0.82), (-0.3, 0.9, -0.3)), (-12, -18, 0)),
        _maca(),
        _estocada("spear", spear, "A lança fica na linha, baixa, com o braço todo atrás; três passos e ela atravessa subindo."),
        _estocada("dagger", dagger, "O braço esconde a adaga atrás da coxa; o bote entra por baixo da guarda."),
        _duplas(),
        _katar(),
    ]


NOTAS = "Golpe de Sangue do Guerreiro: oito animações, uma por família (espada e escudo usa a da espada)."
