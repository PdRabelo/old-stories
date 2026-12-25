"""Prévia do Golpe de Escudo: `python -m forge.melee.skills.shield_bash [forma]` (rode antes o build da skill).
Um mob parado e outro que estava armando um golpe (o segundo leva o estalo branco). `rank5`: o arco de 180°."""
import sys

import numpy as np

from .. import cena as C
from ...fx.skills import shield_bash as K
from ..golpes import bash

ID, LEAD, T = "shield_bash", C.LEAD, K.CONST
HIT = LEAD + T["hit"]
ANIM = {f: C.ARMAS[f][3] for f in C.COM_ESCUDO}
NOTAS = {f: next(g.nota for g in bash.golpes() if g.nome == f"bash_{a}") for f, a in ANIM.items()}


def passo(t):
    """O passo de 1 bloco: sai no fim do recuo e chega com o golpe."""
    u = min(1.0, max(0.0, (t - (HIT - 1.5)) / 1.5))
    return (T["step"] * u * u, 0.0, 0.0)


def curva(t, pontos):
    return float(np.interp(t, [p[0] for p in pontos], [p[1] for p in pontos]))


def alvo(x, z, armava, bate=HIT):
    """O mob: no golpe voa 1,5 bloco para longe do Guerreiro, a cabeça para trás. `armava`: já descia o golpe dele."""
    d = np.array([x - T["step"], 0.0, z])
    d /= np.linalg.norm(d)
    olha = 180 + float(np.degrees(np.arctan2(-d[2], d[0]))) * 0.6

    def pos(t):
        k = max(0.0, t - bate)
        p = np.array([x, 0.0, z]) + d * T["push"] * (1 - np.exp(-k / 2.2))
        if armava and t < bate:
            p = p + d * curva(t, [(bate - 9, 0), (bate - 3, 0.3), (bate - 1, 0.2), (bate, 0)])
        p[1] = 0.16 * np.sin(np.pi * min(1.0, k / 4))
        return p

    def giro(t):
        arf = curva(t, [(bate, 0), (bate + 1, 26), (bate + 5, 20), (bate + 12, 6), (bate + 18, 0)])
        gui = 0.0
        if armava:
            arf = curva(t, [(bate - 9, 0), (bate - 3, 20), (bate - 1.5, 22), (bate - 0.2, -14), (bate + 1, 34), (bate + 7, 24),
                            (bate + 16, 6), (bate + 22, 0)])
            gui = curva(t, [(bate - 9, 0), (bate - 3, 38), (bate - 1.5, 42), (bate - 0.2, -6), (bate + 1, 24), (bate + 9, 14),
                            (bate + 20, 0)])
        return (olha + gui, arf, 0.0)
    return C.Mob(x, z, pos, giro, (bate,))


def cena(forma, r5=False):
    g = next(g for g in bash.golpes() if g.nome == f"bash_{ANIM[forma]}")
    x0 = T["step"]
    mobs = [alvo(3.35, 1.15, False), alvo(2.45, -0.95, True)]
    if r5:
        mobs += [alvo(1.5, -2.5, False), alvo(1.4, 2.3, False)]
    else:
        mobs.append(C.Mob(5.4, 0.3, fora=True))
    c = C.Cena(ID, forma, total=HIT + 34, golpes=[(LEAD, g)], anda=passo, mobs=mobs,
               area=C.arco(T["arc_wide"] if r5 else T["arc"], T["range"], x0),
               fases=[(LEAD, "recua"), (HIT, "bate"), (HIT + T["freeze"], "recupera"), (LEAD + T["free"], "livre")],
               picks=[LEAD + 2, LEAD + 3, HIT, HIT + 1, HIT + 2, HIT + 3, HIT + 6, LEAD + T["free"]],
               lento=(LEAD - 2, HIT + 16), centro=(2.4, 0.35, 0.0), vista=(4, 22), ppb=104)
    fx = {f.ident: f for f in K.fx()}
    c.efeito(fx["shield_bash_fan" + ("_wide" if r5 else "")], HIT, (x0, 0, 0))
    for i, m in enumerate(m for m in mobs if not m.fora):
        o = np.array([m.x, 0, m.z])
        o = o - 0.35 * (o - (x0, 0, 0)) / np.linalg.norm(o - (x0, 0, 0))
        h = K.hit()
        if i:                                                   # no jogo cada mob toca o seu; juntos no mesmo tick, soa como um
            h.layers = [l for l in h.layers if l["type"] != "sound"]
        c.efeito(h, HIT, (o[0], 1.15, o[2]))
        if i == 1:
            c.efeito(fx["shield_bash_cut"], HIT, (o[0], 1.15, o[2]))
    if r5:
        c.forma, c.nome = "rank5", "Rank 5, arco de 180°"
    return c


def fazer(forma):
    C.render(cena("escudo", True) if forma == "rank5" else cena(forma), K)


def main(argv):
    formas = argv or [*C.COM_ESCUDO, "rank5"]
    C.todas(fazer, formas) if len(formas) > 1 else fazer(formas[0])
    if not argv:
        C.pagina(ID, "Golpe de Escudo", "Rank 1. O mob do fundo estava armando um golpe: leva também o estalo branco e o "
                 "tinido, que só tocam quando a skill corta. O da frente estava parado. O azulado está fora do alcance.",
                 C.COM_ESCUDO, K, NOTAS,
                 [("Rank 5: 180°", "rank5.mp4", "O mesmo golpe; o arco pega também quem está dos lados."),
                  ("Rank 5, 4× mais lento", "rank5_lento.gif", "Em vermelho, a área de jogo.")])


if __name__ == "__main__":
    main(sys.argv[1:])
