"""Último Suspiro do Guerreiro (`fx/skills/last_breath.py`): um tranco de 8 ticks por cima do que ele estiver fazendo. A mão livre
vem ao peito e os joelhos cedem; a arma vira apoio ou pende. Não prende: qualquer golpe ou passo o corta."""
from ...fx.skills.last_breath import CONST
from .blood import Fluxo
from . import axe, dagger, dual_daggers, greatsword, katar, mace, spear, sword

FIM = CONST["jolt"]
CEDE = dict(quadril=(9, -4, 0), quadril_pos=(0, -3.2, 0.6), perna_d=(-34, 0, 4), perna_e=(26, 0, -4))
VOLTA = dict(quadril=(5, -2, 0), quadril_pos=(0, -1.8, 0.4), perna_d=(-20, 0, 3), perna_e=(16, 0, -3))
PEITO = (0.72, -0.5, -0.62)                       # o braço livre atravessado, a palma no meio do peito
PENDE = ((0.2, -0.97, 0.05), (0.05, -0.5, -0.86))


def _tranco(nome, mod, nota, mao, lam, lam_e=None):
    e = {} if lam_e is None else {"lam_e": lam_e}
    f = Fluxo(nome, mod, nota, dur=FIM, prefixo="breath")
    f.em(1.6, "easeOutCubic", (24, -10, 0), dict(CEDE, cabeca=(18, 0, 0)), mao, lam, PEITO, **e)
    f.em(4.2, "easeInOutSine", (18, -8, 0), dict(VOLTA, cabeca=(6, 0, 0)), mao, lam, PEITO, **e)
    return f.solta()


def golpes():
    return [
        _tranco("sword", sword, "A mão no peito, os joelhos cedem; a espada pende.", *PENDE),
        _tranco("greatsword", greatsword, "A ponta do espadão crava e segura o corpo.", (0.12, -0.62, -0.78), (0.0, -0.98, -0.2)),
        _tranco("axe", axe, "A mão no peito; o machado pende ao lado da perna.", *PENDE),
        _tranco("mace", mace, "O peso da maça puxa o ombro para baixo.", (0.24, -0.97, 0.05), (0.08, -0.72, -0.69)),
        _tranco("spear", spear, "A lança vira bengala: a haste em pé e o corpo pendurado nela.", (0.32, -0.3, -0.9), (0.02, 1.0, -0.1)),
        _tranco("dagger", dagger, "A mão no peito; a adaga pende.", *PENDE),
        _tranco("dual_daggers", dual_daggers, "O punho esquerdo vem ao peito com a adaga em pé.", *PENDE, lam_e=(0.1, 0.95, -0.3)),
        _tranco("katar", katar, "O punho esquerdo vem ao peito, a lâmina para cima.", *PENDE, lam_e=(0.1, 0.95, -0.3)),
    ]


NOTAS = "Último Suspiro do Guerreiro: oito trancos de 8 ticks (espada e escudo usa o da espada)."
