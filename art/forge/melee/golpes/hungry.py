"""Lâmina Faminta do Guerreiro (`fx/skills/hungry_blade.py`): a mão livre passa pelo fio, do cabo à ponta, e sacode o sangue. O
braço do modelo não dobra: a arma vem atravessada na frente do peito e a mão esquerda mira, chave a chave, o ponto do gume onde
ela está (`_toca`). Nas adagas duplas e no katar, uma lâmina corre na outra. 10 ticks presos e 3 para assentar."""
import numpy as np

from ...fx.skills.hungry_blade import CONST
from .. import golpe as G
from .blood import Fluxo
from .comum import BRACO, _u, espelho_v, no_tronco
from . import axe, dagger, dual_daggers, greatsword, katar, mace, spear, sword

A, B, FIM = CONST["touch"], CONST["leave"], CONST["gesture"]
DUR = FIM + 3
PLANTA = dict(quadril=(3, 6, 0), quadril_pos=(0, -1.0, 0.4), perna_d=(10, 0, 4), perna_e=(-14, 0, -4))
FUNDO = dict(quadril=(6, 2, 0), quadril_pos=(0, -1.8, 0.2), perna_d=(12, 0, 4), perna_e=(-18, 0, -4))
SACODE = dict(quadril=(-1, -8, 0), quadril_pos=(0, -0.8, -0.8), perna_d=(8, 0, 4), perna_e=(-16, 0, -4))


def _toca(mao, lam, s):
    """A direção (no mundo, com o tronco parado) da mão esquerda até o ponto do gume a `s` pixels do punho."""
    p = G.SHOULDER["d"] + BRACO * _u(mao) + s * _u(lam) - G.SHOULDER["e"]
    return tuple(p / np.linalg.norm(p))


def _gesto(nome, mod, nota, mao, lam, s0, s1, sobe=0.0):
    """`mao`, `lam`: a arma atravessada na frente do peito. `s0`, `s1`: de onde a onde a mão passa no gume."""
    f = Fluxo(nome, mod, nota, dur=DUR, prefixo="hungry")
    t0, t1 = (6, 10, 0), (10, 22, 0)
    q = PLANTA["quadril"]
    #  as mãos são dadas no espaço do tronco (é ele que as junta): a conta de `_toca` vale com qualquer giro do corpo

    def ch(t, ease, tronco, corpo, m, l, e):
        c = dict(tronco=tronco, **corpo, mao_d=m, lamina_d=l, mao_e=e)
        f.g.chave(t, ease, **c)
    ch(A, "easeOutCubic", t0, dict(PLANTA, cabeca=(14, 0, 0)), mao, lam, _toca(mao, lam, s0))
    meio = tuple(np.asarray(mao) + (0.0, sobe / 2, 0.0))
    ch((A + B) / 2 + 0.6, "easeInSine", (8, 15, 0), dict(PLANTA, cabeca=(16, 4, 0)), meio, lam, _toca(meio, lam, (s0 + s1) * 0.46))
    alto = tuple(np.asarray(mao) + (0.0, sobe, 0.0))
    ch(B, "easeOutQuad", t1, dict(FUNDO, cabeca=(12, 8, 0)), alto, lam, _toca(alto, lam, s1))
    #  a mão sai da ponta e abre para o lado, sacudindo; a arma desce pronta
    ab = no_tronco((-0.88, -0.1, -0.46), (-4, -14, 0), SACODE["quadril"])
    ch(B + 1.6, "easeOutCubic", (-4, -14, 0), dict(SACODE, cabeca=(0, 4, 0)), no_tronco((0.45, -0.6, -0.66), (-4, -14, 0), q),
       no_tronco((0.3, 0.25, -0.92), (-4, -14, 0), q), ab)
    return f.solta()


def _par(nome, mod, nota):
    """Uma lâmina na outra: cruzadas nos punhos, os braços abrem e os fios correm até as pontas."""
    f = Fluxo(nome, mod, nota, dur=DUR, prefixo="hungry")

    def ch(t, ease, tronco, corpo, m, l):
        f.g.chave(t, ease, tronco=tronco, **corpo, mao_d=m, lamina_d=l, mao_e=espelho_v(m), lamina_e=espelho_v(l))
    ch(A, "easeOutCubic", (12, 0, 0), dict(FUNDO, quadril=(6, 0, 0), cabeca=(12, 0, 0)), (-0.3, -0.2, -0.93), (-0.62, 0.78, -0.12))
    ch(A + 2.6, "easeInSine", (10, 0, 0), dict(PLANTA, quadril=(4, 0, 0), cabeca=(10, 0, 0)), (0.1, -0.16, -0.98), (-0.66, 0.74, -0.1))
    ch(B, "easeInQuad", (0, 0, 0), dict(PLANTA, quadril=(0, 0, 0), cabeca=(4, 0, 0)), (0.62, -0.1, -0.78), (-0.6, 0.8, -0.05))
    ch(B + 1.6, "easeOutCubic", (-6, 0, 0), dict(SACODE, quadril=(-2, 0, 0), cabeca=(0, 0, 0)), (0.8, -0.4, -0.45), (0.45, 0.35, -0.82))
    return f.solta()


ATRAVES = ((-0.32, -0.28, -0.9), (-0.82, 0.5, 0.12))


def golpes():
    return [
        _gesto("sword", sword, "A espada atravessa o peito; a palma corre do guarda-mão à ponta e sacode.", *ATRAVES, 5, 17),
        _gesto("greatsword", greatsword, "O espadão deita no braço; a mão esquerda larga o cabo e corre a lâmina larga.",
               (-0.2, -0.4, -0.88), (-0.86, 0.42, 0.24), 5, 20),
        _gesto("axe", axe, "O cabo atravessado; a mão passa só no gume da cabeça.", (-0.15, -0.35, -0.92), (-0.8, 0.55, 0.12), 9, 18, 0.05),
        _gesto("mace", mace, "A mão cobre a cabeça da maça e a esfrega de baixo para cima.", (-0.1, -0.38, -0.92), (-0.72, 0.66, 0.2), 9, 17, 0.1),
        _gesto("spear", spear, "A lança vem para o ombro esquerdo; a mão aperta a ponta e puxa.", (0.35, -0.5, -0.78), (-0.78, 0.6, 0.02), 15, 25, 0.1),
        _gesto("dagger", dagger, "Curto: a adaga no nível do queixo, um puxão só.", (-0.4, -0.12, -0.9), (-0.8, 0.52, 0.2), 4, 13),
        _par("dual_daggers", dual_daggers, "As adagas cruzadas correm uma na outra, dos guarda-mãos às pontas."),
        _par("katar", katar, "Os dois punhos se cruzam e os fios se raspam ao abrir."),
    ]


NOTAS = "Lâmina Faminta do Guerreiro: oito gestos de 10 ticks (espada e escudo usa o da espada)."
