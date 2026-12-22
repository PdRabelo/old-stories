"""Golpe Esmagador do Guerreiro: preparo e golpe num arquivo só por forma (`art/forge/fichas/skill_crushing_blow.md`).

Parte do pesado de cada família (as poses já aprovadas) e muda o tempo e o exagero: do descanso ao alto em 5 ticks, segura
esticando até o 8, desce em 2 e **crava**: `freeze` ticks sem nenhum movimento, e só então solta. Os tempos vêm do `CONST`
da skill. A trava está na animação: não depende da pausa no impacto do cliente.
"""
import copy
import math

from ...fx.skills.crushing_blow import CONST
from .. import golpe as G
from .comum import GolpeMundo, no_tronco
from . import axe, dagger, dual_daggers, greatsword, katar, mace, spear, sword

HASTE = (0.0, 0.0, -1.0)
W, FREEZE = CONST["windup"], CONST["freeze"]
FIM = W + CONST["recover"]
RIP = W + CONST["rip_delay"]


def _pesado(mod):
    return next(g for g in mod.golpes() if g.indice == -1)


def _descanso(mod):
    """A pose parada da família: a última chave de cada canal do pesado."""
    g, out = _pesado(mod), {}
    for k in sorted(g.chaves, key=lambda k: k.t):
        out.update(k.canais)
    return {c: v for c, v in out.items() if c != "giro_d"}


def _mais(canais, tronco=1.0, dy=0.0, dz=0.0):
    c = dict(canais)
    if "tronco" in c:
        p, y, r = c["tronco"]
        c["tronco"] = (p * tronco, y, r)
    if "quadril_pos" in c:
        x, y, z = c["quadril_pos"]
        c["quadril_pos"] = (x, y + dy, z + dz)
    return c


def _corpo(tronco, quadril, braco, arma, lado=0.1):
    """Uma pose pelo que se vê: `braco` e `arma` em graus no mundo a partir da frente (0 = reto à frente, 90 = para baixo,
    − = para cima). O corpo dobrado não engana a conta: no pesado, o arco no espaço do tronco leva a arma para trás."""
    def v(g):
        a = math.radians(g)
        return no_tronco((lado, -math.sin(a), -math.cos(a)), tronco, quadril)
    return dict(tronco=tronco, quadril=quadril, mao_d=v(braco), lamina_d=v(arma))


def _novo(nome, duracao=FIM, nota="", mundo=False):
    return (GolpeMundo if mundo else G.Golpe)(f"crushing_{nome}", "crushing", None, duracao=duracao, nota=nota)


def esmaga(mod, nome, nota, alto=1.5, baixo=1.15, sobe=0.8, afunda=-0.8, pulo=0.0, crava=None):
    """Do pesado de cima (espada, espadão, maça): 0 descanso, 5 no alto, 8 esticado, 10 cravado, 14 solta."""
    h = _pesado(mod)
    ks = sorted((k for k in h.chaves if "tronco" in k.canais), key=lambda k: k.t)
    ergue, estica, passa, bate = ks[0], ks[1], ks[2], ks[3]
    pernas = {}
    for k in sorted(h.chaves, key=lambda k: k.t):                   # as pernas do pesado, chave a chave
        pernas[k.t] = {c: v for c, v in k.canais.items() if c.startswith("perna")}
    cheio = {**bate.canais, **pernas.get(bate.t, {}), **(crava or {})}
    g = _novo(nome, nota=nota)
    g.chave(0, **_descanso(mod))
    g.chave(5, "easeOutCubic", **ergue.canais)
    g.chave(8, "easeOutSine", **_mais(estica.canais, alto, sobe + pulo, 0.6))
    g.chave(9.2, "easeInQuad", **_mais(passa.canais, 1.0, pulo * 0.6))
    c = _mais(cheio, baixo, afunda)
    g.chave(W, "easeInQuad", **c)
    g.chave(W + FREEZE, "linear", **c)                              # cravado: nada se mexe
    g.chave(FIM, "easeInOutSine", **_descanso(mod))
    return g


def machado():
    g = esmaga(axe, "axe", "Vai atrás da cabeça, o corpo estica e cai: o machado crava e prende. O Guerreiro planta o pé e "
                           "arranca para trás com o corpo inteiro.", baixo=1.0,
               crava=_corpo((18, -10, 0), (12, -4, 0), -10, 3))
    fim = g.chaves.pop()
    cravado = g.chaves.pop()
    g.chave(RIP - 1.6, "linear", **cravado.canais)
    g.chave(RIP, "easeInQuad", **_corpo((-6, 12, 0), (-4, 4, 0), 42, -8, 0.2), quadril_pos=(0, -1.4, 1.0),
            mao_e=(-0.6, -0.5, -0.6), perna_d=(-34, 0, 3), perna_e=(14, 0, -3))
    g.chave(RIP + 1.6, "easeOutCubic", **_corpo((-18, 28, 4), (-6, 8, 0), 88, -48, 0.25), quadril_pos=(0, -0.8, 2.6),
            mao_e=(-0.75, -0.4, -0.5), perna_d=(-34, 0, 3), perna_e=(6, 0, -3))
    g.chave(FIM + 2, "easeInOutSine", **fim.canais)
    g.duracao = FIM + 2
    g.chave(0, giro_d=(0,)).chave(5, "easeInOutSine", giro_d=axe.GUME)
    return g


def lanca():
    """Recolhe, espera, e atravessa: a haste nunca sai da linha."""
    h = _pesado(spear)
    ks = sorted(h.chaves, key=lambda k: k.t)
    recolhe, arranca, passo, troca, crava = (k.canais for k in ks[:5])
    g = _novo("spear", nota="O corpo abaixa e o ombro vai todo para trás; dois passos num estalo e a lança atravessa a fila. "
                            "Fica estendido, imóvel, com a haste na linha.", mundo=True)
    g.chave(0, **_descanso(spear))
    g.chave(5, "easeOutCubic", **_mais({**recolhe, "lamina_d": HASTE}, 1.6, -0.8, 1.2))
    g.chave(8, "easeOutSine", **_mais({**recolhe, "tronco": (8, 34, 0), "mao_d": (0.4, -0.62, 0.72), "lamina_d": HASTE}, 1.0, -1.6, 2.2))
    g.chave(8.7, "easeInQuad", **{**arranca, "lamina_d": HASTE})
    g.chave(9.4, "linear", **{**passo, **troca, "lamina_d": HASTE, "quadril_pos": (0, -2.0, -2.5)})
    c = dict(crava, tronco=(14, -26, 0), quadril=(15, -8, 0), quadril_pos=(0, -3.0, -4.0), mao_d=(0.05, 0.15, -0.98),
             lamina_d=HASTE, mao_e=(-0.55, -0.5, 0.65), perna_d=(-40, 0, 2), perna_e=(32, 0, -2))
    g.chave(W, "easeOutQuad", **c)
    g.chave(W + FREEZE, "linear", **c)
    g.chave(FIM, "easeInOutSine", **_descanso(spear))
    return g


def emenda(mod, nome, nota):
    """Adaga, adagas duplas e katar: o preparo é o da skill, o golpe é o pesado da família, começando a bater no tick W."""
    h = _pesado(mod)
    g = _novo(nome, W + h.A + h.R, nota)
    g.chave(0, **_descanso(mod))
    for k in h.chaves:
        t = 2.5 + 3 * k.t / h.W if k.t <= h.W else k.t - h.W + W
        g.chaves.append(G.Chave(t, copy.deepcopy(_mais(k.canais, 1.4, -0.6) if k.t <= h.W else k.canais), k.ease))
    ultimo = {}
    for k in sorted(g.chaves, key=lambda k: k.t):
        if k.t <= 8.01:
            ultimo.update(k.canais)
    g.chave(W - 0.4, "easeOutSine", **_mais(ultimo, 1.25, -0.4))
    return g


def golpes():
    return [
        esmaga(sword, "sword", "A espada sobe reta, o corpo estica; um passo e ela desce na linha do alvo até o chão."),
        esmaga(greatsword, "greatsword", "As duas mãos no alto, na ponta dos pés; o espadão desce com o corpo inteiro e fica "
                                         "enterrado.", alto=1.7, baixo=1.3, sobe=1.4, afunda=-1.4),
        machado(),
        esmaga(mace, "mace", "Um pulo de verdade com a maça no alto e o corpo todo cai em cima dela.", alto=1.4, baixo=1.15,
               afunda=-0.6, pulo=5.5, crava=_corpo((27, 0, 0), (16, 0, 0), 46, 62)),
        lanca(),
        emenda(dagger, "dagger", "Agacha e recolhe a adaga; o bote é a estocada do pesado."),
        emenda(dual_daggers, "dual_daggers", "As duas adagas se cruzam no peito; o golpe é o corte em X do pesado."),
        emenda(katar, "katar", "Recolhe os dois punhos; o golpe são as três estocadas do pesado."),
    ]
