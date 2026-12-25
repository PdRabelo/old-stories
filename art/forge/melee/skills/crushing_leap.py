"""Prévia do Salto Esmagador: `python -m forge.melee.skills.crushing_leap [forma]` (rode antes o build da skill).
Quatro mobs em volta do ponto e um fora do raio. `rank5`: distância 5 e raio 3. `primeira`: o que o jogador vê."""
import sys

import numpy as np

from .. import cena as C
from ...fx.skills import crushing_blow, crushing_leap as K
from ..golpes import leap
from ._jogador import primeira_pessoa

ID, LEAD, T = "crushing_leap", C.LEAD, K.CONST
HIT = LEAD + T["impact"]
ANIM = {"espada": "sword", "espadao": "greatsword", "machado": "axe", "maca": "mace", "lanca": "spear", "adaga": "dagger",
        "adagas": "dual_daggers", "katar": "katar", "escudo": "shield"}
NOTAS = {f: next(g.nota for g in leap.golpes() if g.nome == f"leap_{a}") for f, a in ANIM.items()}


def _tab(nome, k):
    v = T[nome]
    return float(np.interp(min(max(k, 0), len(v) - 1), range(len(v)), v))


def salta(dist):
    return lambda t: (dist * _tab("path", t - LEAD), _tab("height", t - LEAD), 0.0)


def curva(t, pontos):
    return float(np.interp(t, [p[0] for p in pontos], [p[1] for p in pontos]))


def alvo(x, z, centro, fora=False, rank=1):
    if fora:
        return C.Mob(x, z, giro=lambda t: (180.0, 0.0, 0.0), fora=True)
    d = np.array([x - centro, 0.0, z])
    d /= np.linalg.norm(d)
    olha = float(np.degrees(np.arctan2(-d[2], -d[0])))         # de frente para o ponto da queda

    def pos(t):
        k = min(1.0, max(0.0, (t - HIT) / 7))
        p = np.array([x, 0.0, z]) + d * T["push"] * (1 - (1 - k) ** 1.7)
        p[1] = 0.3 * 4 * k * (1 - k)
        return p

    def giro(t):
        cai = curva(t, [(HIT, 0), (HIT + 2, 25), (HIT + 7, 84), (HIT + 7 + T["down"] - 3, 84), (HIT + 11 + T["down"], 0)])
        return (olha, cai, 0.0)
    return C.Mob(x, z, pos, giro, (HIT,))


def cena(forma, r5=False):
    g = next(g for g in leap.golpes() if g.nome == f"leap_{ANIM[forma]}")
    n = 4 if r5 else 0
    d, r = T["distances"][n], T["radii"][n]
    mobs = [alvo(d + x, z, d) for x, z in ((1.75, 0.8), (-0.5, -1.8), (1.5, -1.2), (-1.5, 1.2))]
    mobs.append(alvo(d + r + 0.95, -0.3, d, fora=True))
    c = C.Cena(ID, forma, total=HIT + 40, golpes=[(LEAD, g)], anda=salta(d), mobs=mobs, area=C.circulo(r, d),
               fases=[(LEAD, "agacha"), (LEAD + T["crouch"] + 1, "salta"), (LEAD + K.FALL - 2, "alto"), (LEAD + K.FALL, "despenca"),
                      (HIT, "impacto"), (HIT + T["freeze"], "recupera"), (LEAD + T["free"], "livre")],
               picks=[LEAD + 3, LEAD + 6, LEAD + 10, HIT - 2, HIT, HIT + 2, HIT + 5, LEAD + T["free"]],
               lento=(LEAD - 1, HIT + 24), centro=(d * 0.78, 0.5, 0.0), vista=(24, 25), ppb=84 if r5 else 96, size=(1000, 560))
    fx = {f.ident: f for f in K.fx()}
    marca = fx["crushing_leap_mark"]
    marca.radius = r                                       # no jogo: o raio do rank
    c.efeito(marca, LEAD, (d, 0, 0))
    c.efeito(fx["crushing_leap_jump"], LEAD + T["crouch"], (0, 0, 0))
    q = T["crouch"]
    c.efeito(fx["crushing_leap_air"], LEAD + q, (0, 0, 0),
             motion={"ticks": T["impact"] - q, "path": [(d * p, h, 0) for p, h in zip(T["path"][q:], T["height"][q:])]})
    if forma not in ("lanca", "adaga", "adagas"):          # de ponta para baixo a lâmina não varre área: quem risca é a queda
        c.rastro(HIT - 3, HIT, som=False)
        if forma == "katar":
            c.rastro(HIT - 3, HIT, "e", som=False)
    c.efeito(fx["crushing_leap_impact" + ("_max" if r5 else "")], HIT, (d, 0, 0))
    for i, m in enumerate(m for m in mobs if not m.fora):
        h = K.hit()
        if i:
            h.layers = [l for l in h.layers if l["type"] != "sound"]
        c.efeito(h, HIT, (m.x, 1.0, m.z))
    if r5:
        c.forma, c.nome = "rank5", "Rank 5, 5 blocos, raio 3"
    return c


def fazer(forma):
    if forma == "primeira":
        c = cena("maca")
        primeira_pessoa(c, K, "primeira", arfagem=-20, texturas_de=(crushing_blow,),
                        picks=[LEAD + 1, LEAD + 6, LEAD + 10, HIT - 2, HIT - 1, HIT, HIT + 3, HIT + 12])
    else:
        C.render(cena("maca", True) if forma == "rank5" else cena(forma), K, (crushing_blow,))


def main(argv):
    formas = argv or [*C.NOVE, "rank5", "primeira"]
    C.todas(fazer, formas) if len(formas) > 1 else fazer(formas[0])
    if not argv:
        C.pagina(ID, "Salto Esmagador", "Rank 1: 4 blocos, raio 2,5, 2 de altura. O círculo já está no chão no primeiro tick; a "
                 "sombra cresce e ele cai."
                 " O azulado está fora do raio.", C.NOVE, K, NOTAS,
                 [("O que você vê", "primeira.mp4", "Primeira pessoa com a maça; a câmera não gira."),
                  ("Rank 5: 5 blocos, raio 3", "rank5.mp4", "A mesma queda, mais longe e mais larga."),
                  ("Rank 5, 4× mais lento", "rank5_lento.gif", "Em vermelho, a área de jogo.")])


if __name__ == "__main__":
    main(sys.argv[1:])
