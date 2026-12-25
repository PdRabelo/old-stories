"""Salto Esmagador do Guerreiro (`art/forge/fichas/guerreiro_lote.md`): agacha, arranca, **para no alto** com a arma atrás da
cabeça e despenca em cima dela. Um arquivo só por forma, do tick 0 ao `free` do `CONST` da skill. A altura e o caminho não estão
aqui: são a tabela por tick do `CONST`, que o jogo aplica à entidade.

Tudo é dado pelo que se vê: `(braço, arma)` em graus no mundo a partir da frente (0 = reto à frente, 90 = para baixo, −90 = para
cima, −135 = para cima e para trás)."""
import math

from ...fx.skills.crushing_leap import CONST, FALL
from .. import golpe as G
from . import axe, dagger, dual_daggers, greatsword, katar, mace, spear, sword
from .comum import espelho_v, junto, no_tronco
from .crushing import _descanso

AGACHA, BATE, SOLTA, FIM = CONST["crouch"], CONST["impact"], CONST["impact"] + CONST["freeze"], CONST["free"]


def _dir(graus, lado):
    a = math.radians(graus)
    return (lado, -math.sin(a), -math.cos(a))


#  o corpo em cada momento, igual para todas as armas
CORPO = {
    "agacha": dict(quadril=(14, 0, 0), quadril_pos=(0, -3.6, 1.0), tronco=(26, 0, 0), cabeca=(-20, 0, 0), perna_d=(-58, 0, 4),
                   perna_e=(28, 0, -4)),
    "arranca": dict(quadril=(4, 0, 0), quadril_pos=(0, 0.6, -1.0), tronco=(-4, 0, 0), cabeca=(0, 0, 0), perna_d=(14, 0, 2),
                    perna_e=(26, 0, -2)),
    "alto": dict(quadril=(-10, 0, 0), quadril_pos=(0, 0.4, 0), tronco=(-14, 0, 0), cabeca=(18, 0, 0), perna_d=(-46, 0, 4),
                 perna_e=(22, 0, -3)),
    "estica": dict(quadril=(-15, 0, 0), quadril_pos=(0, 0.8, 0.8), tronco=(-20, 0, 0), cabeca=(30, 0, 0), perna_d=(-54, 0, 5),
                   perna_e=(34, 0, -4)),
    "passa": dict(quadril=(10, 0, 0), quadril_pos=(0, 0.4, -0.4), tronco=(6, 0, 0), cabeca=(10, 0, 0), perna_d=(-22, 0, 4),
                  perna_e=(18, 0, -4)),
    "crava": dict(quadril=(6, 0, 0), quadril_pos=(0, -3.4, -0.6), tronco=(30, 0, 0), cabeca=(-14, 0, 0), perna_d=(-62, 0, 6),
                  perna_e=(44, 0, -6)),
}
LIVRE = {"agacha": (-0.5, -0.55, 0.65), "arranca": (-0.55, 0.2, -0.8), "alto": (-0.75, 0.35, -0.55), "estica": (-0.85, 0.3, -0.45),
         "passa": (-0.6, 0.1, -0.8), "crava": (-0.8, -0.5, 0.3)}         # a mão livre: contrapeso, e aponta o alvo no alto
ESCUDO = {"agacha": (-0.1, -0.35, -0.93), "arranca": (-0.15, -0.1, -0.98), "alto": (-0.12, -0.22, -0.97),
          "estica": (-0.12, -0.28, -0.96), "passa": (-0.1, -0.35, -0.93), "crava": (-0.35, -0.3, -0.9)}


def salto(nome, mod, nota, armas, lado=0.12, duas=False, par=False, esquerda=LIVRE, afunda=0.0, descanso=None):
    """`armas`: {momento: (braço, arma)} em graus. `duas`: as duas mãos no cabo. `par`: a mão esquerda espelha a direita."""
    g = G.Golpe(f"leap_{nome}", "leap", None, duracao=FIM, nota=nota)
    repouso = descanso or _descanso(mod)
    repouso = {**repouso, "cabeca": (0, 0, 0)}

    def pose(momento):
        c = dict(CORPO[momento])
        braco, arma = armas[momento]
        no = lambda v: no_tronco(v, c["tronco"], c["quadril"])                       # noqa: E731
        c["mao_d"], c["lamina_d"] = no(_dir(braco, lado)), no(_dir(arma, lado * 0.4))
        if duas:
            c["mao_e"] = junto(c["mao_d"], c["lamina_d"])
        elif par:
            c["mao_e"], c["lamina_e"] = espelho_v(c["mao_d"]), espelho_v(c["lamina_d"])
        else:
            c["mao_e"] = no(esquerda[momento])
        if afunda and momento == "crava":
            x, y, z = c["quadril_pos"]
            c["quadril_pos"] = (x, y + afunda, z)
        return c

    g.chave(0, **repouso)
    g.chave(AGACHA - 0.4, "easeOutCubic", **pose("agacha"))
    g.chave(AGACHA + 1.6, "easeOutQuad", **pose("arranca"))
    g.chave(FALL - 2.5, "easeInOutSine", **pose("alto"))
    g.chave(FALL + 1, "easeInOutSine", **pose("estica"))              # no alto ele ainda estica: é a mola
    g.chave(BATE - 1.5, "easeInQuad", **pose("passa"))
    crava = pose("crava")
    g.chave(BATE, "easeInQuad", **crava)
    g.chave(SOLTA, "linear", **crava)
    g.chave(FIM, "easeInOutSine", **repouso)
    return g


CIMA = {"agacha": (118, 40), "arranca": (-40, -80), "alto": (-112, -168), "estica": (-122, -196), "passa": (-62, -78),
        "crava": (44, 58)}
PONTA = {"agacha": (100, 30), "arranca": (-50, 40), "alto": (-92, 62), "estica": (-108, 52), "passa": (-66, 72), "crava": (30, 86)}


def golpes():
    machado = salto("axe", axe, "O machado vai atrás da cabeça e cai de gume.", {**CIMA, "crava": (38, 54)})
    machado.chave(0, giro_d=(0,)).chave(7, "easeInOutSine", giro_d=axe.GUME).chave(FIM - 3, giro_d=axe.GUME)
    machado.chave(FIM, "easeInOutSine", giro_d=(0,))
    return [
        salto("sword", sword, "A espada sobe com ele, para atrás da cabeça e desce na linha do corpo.", CIMA),
        salto("shield", sword, "O escudo vai na frente do salto inteiro; a espada cai por cima dele.", CIMA, lado=0.22, esquerda=ESCUDO),
        salto("greatsword", greatsword, "As duas mãos no cabo: o espadão some atrás das costas e desce com o corpo todo.",
              {**CIMA, "agacha": (75, 40), "crava": (36, 54)}, lado=0.0, duas=True),
        machado,
        salto("mace", mace, "A maça sobe por trás do ombro; é ela que puxa o corpo para baixo.", {**CIMA, "crava": (42, 60)}),
        salto("spear", spear, "A lança vira de ponta para o chão no alto, e ele cai em cima dela.", PONTA, lado=0.05),
        salto("dagger", dagger, "A adaga vira de ponta para baixo e entra no chão com o punho.",
              {**PONTA, "crava": (62, 92)}, afunda=-1.0),
        salto("dual_daggers", dual_daggers, "As duas adagas de ponta para baixo, uma de cada lado.",
              {**PONTA, "crava": (62, 92)}, lado=0.3, par=True, afunda=-1.0),
        salto("katar", katar, "Os dois punhos erguidos caem juntos, lâmina na frente.",
              {"agacha": (110, 88), "arranca": (-50, -30), "alto": (-118, -96), "estica": (-128, -106), "passa": (-60, -40), "crava": (62, 80)},
              lado=0.28, par=True, afunda=-1.0),
    ]


NOTAS = "Salto Esmagador do Guerreiro: nove quedas."
