"""Golpe de Escudo do Guerreiro (`art/forge/fichas/guerreiro_lote.md`): o escudo recolhe no peito, o corpo entra com o ombro
esquerdo e a chapa bate de frente. Uma animação por arma de uma mão: o corpo e o escudo são os mesmos; a arma da direita
recua, equilibra ou aponta. O Revide usa estas. Tempos do `CONST` da skill.

`face(...)`: a chapa do escudo virada para onde se pede. O braço não dobra e o pulso só alcança 80°, então a chapa olha para
fora do braço: virada para a frente pede o braço atravessado **e** o ombro esquerdo à frente (tronco +40)."""
from functools import lru_cache

import numpy as np

from ...fx.skills.shield_bash import CONST
from .. import golpe as _g
from .. import rig
from .comum import GolpeMundo, no_tronco

HIT, FREEZE, FIM = CONST["hit"], CONST["freeze"], CONST["free"]
MAO, LAM, ESQ = (0.06, -0.95, -0.3), (0.0, -0.15, -1.0), (-0.05, -1.0, -0.08)
_MODELO = dict(rotation=(0.0, 90.0, 0.0), translation=(10.0, 6.0, 12.0), scale=(1.0, 1.0, 1.0))     # terceira pessoa, mão esquerda
_DIRS = np.random.default_rng(1).normal(size=(900, 3))
_DIRS /= np.linalg.norm(_DIRS, axis=1)[:, None]


@lru_cache(None)
def face(mao, tronco=(0, 0, 0), quadril=(0, 0, 0), frente=(0.0, 0.0, -1.0), cima=(0.0, 1.0, 0.0), pe=0.6):
    """O `lamina_e` (espaço do tronco) que deixa a chapa o mais perto de `frente`, em pé (`cima`, com peso `pe`). `mao` é o
    `mao_e` da chave; `frente` e `cima` são do mundo."""
    n0, u0 = np.array(no_tronco(frente, tronco, quadril)), np.array(no_tronco(cima, tronco, quadril))

    def nota(lam):
        Ra = _g.arm_from_aim(mao, lam, "e")
        m = rig.hand_to_item(True, (0, 0, 0), _g.item_pal(_g.pulso(Ra, lam, "e")), _MODELO)
        R = rig.FLIP @ rig.rot_part_from_a(Ra) @ m[:3, :3]
        return float(R[:, 2] @ n0 + pe * (R[:, 1] @ u0))

    def boa(lam):
        return 12 < np.degrees(np.arccos(np.clip(lam @ _g._unit(mao), -1, 1))) < 168
    melhor = max((d for d in _DIRS if boa(d)), key=nota)
    rng = np.random.default_rng(2)
    for passo in (0.12, 0.05, 0.02):
        for _ in range(60):
            c = _g._unit(melhor + rng.normal(0, passo, 3))
            if boa(c) and nota(c) > nota(melhor):
                melhor = c
    return tuple(float(x) for x in np.round(melhor, 4))


class G(GolpeMundo):
    """`frente`: para onde a chapa olha nesta chave (mundo); o `lamina_e` sai daí."""

    def chave(self, t, ease="easeInOutSine", frente=None, braco=None, **c):
        if braco is not None:
            c["mao_d"] = no_tronco(braco, c.get("tronco") or self._ultimo("tronco", t),
                                   c.get("quadril") or self._ultimo("quadril", t))
        super().chave(t, ease, **c)
        if frente is not None:
            k = self.chaves[-1].canais
            k["lamina_e"] = face(tuple(k["mao_e"]), tuple(c.get("tronco") or self._ultimo("tronco", t)),
                                 tuple(c.get("quadril") or self._ultimo("quadril", t)), tuple(frente))
        return self


#: a arma da direita: descanso, recolhida, no golpe, no fim da trava. `braco` = o braço direito no
#: mundo (o tronco gira 56° no golpe: no espaço dele a arma atravessava o corpo); `mao_d` = no tronco. A lâmina, no mundo.
ARMA = {
    "sword": ("A espada abre para o lado e para trás, com a ponta já no alvo: o próximo golpe está armado.",
              dict(mao_d=(0.55, -0.72, -0.1), lamina_d=(0.1, 0.35, -0.93)),
              dict(braco=(0.8, -0.42, 0.45), lamina_d=(-0.05, 0.62, -0.78)),
              dict(braco=(0.84, -0.36, 0.42), lamina_d=(-0.05, 0.45, -0.89))),
    "axe": ("O machado abre para trás e para cima, de contrapeso.",
            dict(mao_d=(0.6, -0.75, 0.1), lamina_d=(0.35, 0.75, -0.55)),
            dict(mao_d=(0.72, -0.05, 0.68), lamina_d=(0.35, 0.9, 0.25)),
            dict(mao_d=(0.74, 0.05, 0.66), lamina_d=(0.4, 0.85, 0.35))),
    "mace": ("A maça pesa: o braço pende para trás e a cabeça dela balança atrasada, quase no chão.",
             dict(mao_d=(0.4, -0.9, 0.1), lamina_d=(0.25, -0.35, -0.9)),
             dict(mao_d=(0.45, -0.72, 0.6), lamina_d=(0.35, -0.55, 0.75)),
             dict(mao_d=(0.48, -0.66, 0.66), lamina_d=(0.4, -0.25, 0.88))),
    "spear": ("A lança deita sob o braço e aponta por fora da borda do escudo: não sai da linha.",
              dict(mao_d=(0.5, -0.82, 0.1), lamina_d=(0.05, 0.12, -1.0)),
              dict(braco=(0.86, -0.42, 0.3), lamina_d=(0.04, 0.12, -1.0)),
              dict(braco=(0.87, -0.42, 0.26), lamina_d=(0.04, 0.08, -1.0))),
    "dagger": ("A adaga abre à altura do ombro, de ponta para o alvo, pronta para o vão que o escudo abre.",
               dict(mao_d=(0.5, -0.6, -0.4), lamina_d=(0.0, 0.4, -0.9)),
               dict(braco=(0.86, -0.1, 0.42), lamina_d=(-0.1, 0.4, -0.9)),
               dict(braco=(0.88, -0.02, 0.38), lamina_d=(-0.1, 0.25, -0.96))),
}
DESCANSO = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), cabeca=(0, 0, 0), perna_d=(0, 0, 0), perna_e=(0, 0, 0), mao_d=MAO,
                lamina_d=LAM, mao_e=ESQ)


def escudada(arma):
    nota, recolhe, bate, segura = ARMA[arma]
    g = G(f"bash_{arma}", "bash", None, duracao=FIM, nota=nota)
    g.chave(0, **DESCANSO, frente=(-1.0, 0.0, -0.1))
    #  recolhe: o peso vai para o pé de trás, o escudo cola no peito
    g.chave(2.4, "easeOutCubic", quadril=(-5, -8, 0), quadril_pos=(0, -1.6, 2.6), tronco=(-6, 6, 3), cabeca=(4, 0, 0),
            mao_e=(0.86, -0.36, -0.36), frente=(-0.35, 0.1, -0.95), perna_d=(16, 0, 3), perna_e=(-30, 0, -3), **recolhe)
    g.chave(3.0, "linear", quadril=(-5, -8, 0), quadril_pos=(0, -1.6, 2.8), tronco=(-7, 4, 3))
    #  bate: o ombro esquerdo entra, o pé da frente crava, a chapa vem de frente
    cheio = dict(quadril=(13, 16, 0), quadril_pos=(0, -2.4, -4.5), tronco=(12, 40, -4), cabeca=(-8, -46, 0),
                 mao_e=(0.52, 0.06, -0.85), frente=(0.0, 0.1, -1.0), perna_e=(-44, 0, -3), perna_d=(36, 0, 3))
    g.chave(HIT, "easeInQuad", **cheio, **bate)
    g.chave(HIT + FREEZE, "linear", **{**cheio, "quadril_pos": (0, -2.5, -4.8)}, **segura)
    g.chave(FIM, "easeInOutSine", **DESCANSO, frente=(-1.0, 0.0, -0.1))
    return g


def golpes():
    return [escudada(a) for a in ARMA]


NOTAS = "Golpe de Escudo do Guerreiro: cinco armas de uma mão, o mesmo escudo."
