"""Prévia do Inabalável: `python -m forge.melee.skills.unshakable [forma]` (rode antes o build da skill).
Um mob acerta o Guerreiro duas vezes: ele fica vermelho (o dano entra) e não sai do lugar. `rank5`: o empurrão ao ativar.
`primeira`: o que o jogador vê."""
import sys

import numpy as np

from .. import cena as C
from ..golpes import stomp
from .. import rig
from ...fx.skills import crushing_blow, unshakable as K
from ._jogador import primeira_pessoa

ID, LEAD, T = "unshakable", C.LEAD, K.CONST
PISA, DURA = LEAD + T["stomp"], T["duration"][0]
BATE = (LEAD + 32, LEAD + 62)                               # os dois golpes do mob
ANIM = {"espada": "sword", "espadao": "greatsword", "machado": "axe", "maca": "mace", "lanca": "spear", "adaga": "dagger",
        "adagas": "dual_daggers", "katar": "katar", "escudo": "shield"}
NOTAS = {f: next(g.nota for g in stomp.golpes() if g.nome == f"stomp_{a}") for f, a in ANIM.items()}


def curva(t, pontos):
    return float(np.interp(t, [p[0] for p in pontos], [p[1] for p in pontos]))


def agressor(x, z):
    """Arma o golpe, avança com o corpo e **ele** é que volta: a força não tem para onde ir."""
    d = np.array([-x, 0.0, -z]) / np.hypot(x, z)
    olha = float(np.degrees(np.arctan2(d[2], d[0])))

    def faixa(t, chaves):
        return sum(curva(t - b, chaves) for b in BATE)
    return C.Mob(x, z, pos=lambda t: np.array([x, 0.0, z]) + d * faixa(t, [(-9, 0), (-3, -0.35), (0, 0.55), (2, 0.4), (7, -0.25), (14, 0)]),
                 giro=lambda t: (olha + faixa(t, [(-9, 0), (-3, 35), (0, -18), (3, -6), (12, 0)]),
                                 faixa(t, [(-9, 0), (-3, 14), (0, -24), (2, -4), (5, 16), (12, 0)]), 0.0))


def empurrado(x, z):
    d = np.array([x, 0.0, z]) / np.hypot(x, z)
    olha = float(np.degrees(np.arctan2(-d[2], -d[0])))

    def pos(t):
        k = max(0.0, t - PISA)
        p = np.array([x, 0.0, z]) + d * T["push"] * (1 - np.exp(-k / 2.6))
        p[1] = 0.18 * np.sin(np.pi * min(1.0, k / 5))
        return p
    return C.Mob(x, z, pos, lambda t: (olha, curva(t, [(PISA, 0), (PISA + 2, 20), (PISA + 9, 6), (PISA + 15, 0)]), 0.0))


def cena(forma, r5=False, dono=False):
    g = next(g for g in stomp.golpes() if g.nome == f"stomp_{ANIM[forma]}")
    if r5:
        mobs = [empurrado(1.7, 0.5), empurrado(-1.2, -1.9), empurrado(0.6, 2.9), empurrado(3.1, -1.7), C.Mob(4.9, 0.9, fora=True)]
    else:
        mobs = [agressor(1.95, -0.75)]
    dura = 40 if r5 else DURA
    c = C.Cena(ID, forma, total=LEAD + dura + 24, golpes=[(LEAD, g)], mobs=mobs, area=C.circulo(T["push_radius"]) if r5 else None,
               fases=[(LEAD, "pisão"), (LEAD + T["free"], "inabalável")] +
               ([] if r5 else [x for b in BATE for x in ((b, "recusa"), (b + 8, "inabalável"))]) + [(LEAD + dura, "acabou")],
               picks=[LEAD + 1, PISA, PISA + 2, PISA + 5, PISA + 9, LEAD + 26, LEAD + 36, LEAD + 50] if r5 else
               [LEAD + 1, PISA, LEAD + 18, BATE[0] - 2, BATE[0], BATE[0] + 2, BATE[1] + 1, LEAD + DURA + 16],
               lento=(LEAD - 1, LEAD + 26) if r5 else (BATE[0] - 9, BATE[0] + 14),
               centro=(0.4, 0.5, 0.0) if r5 else (0.7, 0.95, 0.0), vista=(24, 24) if r5 else (62, 14), ppb=66 if r5 else 150,
               size=(900, 520))
    if not r5:
        c.veu = lambda t: (1.35, 0.55, 0.5) if any(0 <= t - b < 5 for b in BATE) else None
    fx = {f.ident: f for f in K.fx()}
    c.efeito(fx["unshakable_stomp"], PISA)
    corpo = fx["unshakable_body"]
    corpo.hold = dura - corpo.sustain[1]           # solta no tick em que o estado acaba
    if not dono:                                           # a borda da tela é só de quem usa
        corpo.layers = [q for q in corpo.layers if q["type"] != "screen"]
    c.efeito(corpo, LEAD)
    for x, y, z in K.EYES:
        olho = K.eye()
        olho.hold = dura - olho.sustain[1]

        def onde(t, p=np.array([x * rig.PX, y * rig.PX, z * rig.PX, 1.0])):
            R, o = c.corpo(t)
            return R @ (c.mats(t)["head"] @ p)[:3] + o
        c.efeito(olho, LEAD, segue=onde)
    if r5:
        c.efeito(fx["unshakable_wave"], PISA)
        c.forma, c.nome = "rank5", "Rank 5, empurra a até 4 blocos"
    else:
        for b in BATE:
            c.efeito(fx["unshakable_refuse"], b)
            c.extra_sons.append((b, "minecraft:entity.player.hurt", 0.6, 1.0, None))
    return c


def fazer(forma):
    if forma == "primeira":
        c = cena("espada", dono=True)
        primeira_pessoa(c, K, "primeira", arfagem=-8, texturas_de=(crushing_blow,))
    else:
        C.render(cena("espada", True) if forma == "rank5" else cena(forma), K, (crushing_blow,))


def main(argv):
    formas = argv or [*C.NOVE, "rank5", "primeira"]
    C.todas(fazer, formas) if len(formas) > 1 else fazer(formas[0])
    if not argv:
        C.pagina(ID, "Inabalável", "Rank 1: 5 segundos. O mob acerta duas vezes: o Guerreiro fica vermelho (o dano entra) e não sai "
                 "do lugar; cada empurrão recusado estala nos dois pés. No fim, os olhos apagam e o vapor para.", C.NOVE, K, NOTAS,
                 [("O que você vê", "primeira.mp4", "Primeira pessoa: só vapor na borda da tela."),
                  ("Rank 5: o empurrão", "rank5.mp4", "Ao ativar, quem está a até 4 blocos vai 2 para trás."),
                  ("Rank 5, 4× mais lento", "rank5_lento.gif", "Em vermelho, a área de jogo.")])


if __name__ == "__main__":
    main(sys.argv[1:])
