"""Prévia do Avanço de Muralha: `python -m forge.melee.skills.bulwark_advance [forma]` (rode antes o build da skill).
Dois mobs levados até uma parede e prensados. `sem_parede`: o avanço inteiro e o fim normal."""
import sys

import numpy as np

from .. import cena as C
from ...fx.skills import bulwark_advance as K
from ..golpes import bulwark
from .shield_bash import ANIM, curva

ID, LEAD, T = "bulwark_advance", C.LEAD, K.CONST
ANDA, D = LEAD + T["plant"], T["distance"][0]
V = D / T["push"]
FIM = ANDA + T["push"]
PRENSA = ANDA + 16                      # a parede chega antes do fim
XP = V * (PRENSA - ANDA)
PAREDE = XP + T["gap"] + 0.3
NOTAS = {f: next(g.nota for g in bulwark.golpes() if g.nome == f"bulwark_push_{a}") for f, a in ANIM.items()}


def levado(x, z, ate, prensa):
    """O mob: parado até o escudo chegar, depois vai no passo dele, inclinado sobre a chapa."""
    pega = ANDA + (x - T["gap"]) / V

    def pos(t):
        u = min(max(t, pega), ate)
        px = x + V * (u - pega)
        if t > ate:
            px += 0.12 * min(1, (t - ate) / 2) if prensa else 0.7 * (1 - np.exp(-(t - ate) / 2.5))
        return np.array([px, 0.05 * abs(np.sin((u - pega) * np.pi / 5)) if pega < t < ate else 0.0, z])

    def giro(t):
        arf = curva(t, [(pega - 0.5, 0), (pega + 1, 16), (pega + 3, -9), (ate, -9),
                        *([(ate + 0.8, 7), (ate + 5, 7), (ate + 12, -6), (ate + 20, -8)] if prensa else [(ate + 2, 16), (ate + 9, 0)])])
        rola = curva(t, [(ate + 5, 0), (ate + 12, 7 if z > 0 else -7)]) if prensa else 0
        bal = 2.5 * np.sin((t - pega) * np.pi / 5) if pega < t < ate else 0
        return (180 + bal * 2, arf, rola + bal)
    return C.Mob(x, z, pos, giro, (int(round(pega)), *([ate] if prensa else []))), int(round(pega))


def rachadura(t):
    if not PRENSA <= t < PRENSA + T["crack"]:
        return []
    s = T["crack_size"] / 2
    x, z, y = PAREDE - 0.01, 0.0, T["crack_y"]
    f = K.crack_face().astype(float)
    n = f.shape[0]
    q = np.array([(x, y + s, z - s), (x, y + s, z + s), (x, y - s, z + s), (x, y - s, z - s)])
    return [(q, np.array([[0, 0], [n, 0], [n, n], [0, n]], float), np.array([-1.0, 0, 0]), f)]


def cena(forma, parede=True):
    g = {x.nome: x for x in bulwark.golpes()}
    a = ANIM[forma]
    ate = PRENSA if parede else FIM
    anda = lambda t: (V * (min(max(t, ANDA), ate) - ANDA), 0.0, 0.0)
    pares = [levado(1.75, -0.46, ate, parede), levado(2.15, 0.46, ate, parede)]
    fim = ate + (T["press_freeze"] + T["recover"] if parede else T["recover"])
    c = C.Cena(ID, forma, total=fim + 26, anda=anda, mobs=[m for m, _ in pares],
               golpes=[(LEAD, g[f"bulwark_push_{a}"]), (ate, g[f"bulwark_{'press' if parede else 'end'}_{a}"])],
               paredes=[(PAREDE, 0, -3, PAREDE + 1, 3, 2)] if parede else [], placas=rachadura if parede else None,
               area=C.linha(D + T["gap"], T["width"]),
               fases=[(LEAD, "planta"), (ANDA, "empurra"), (ate, "prensa" if parede else "freia"), (fim, "livre")],
               picks=[LEAD + 2, ANDA + 5, ANDA + 9, ate - 1, ate, ate + 2, ate + 6, fim + 6],
               lento=(LEAD - 1, fim + 8), centro=(2.6, 0.55, 0.0), vista=(-24, 20), ppb=104)
    fx = {f.ident: f for f in K.fx()}
    n = ate - ANDA
    fx["bulwark_advance_push"].hold = n // T["stride"] * T["stride"]
    c.efeito(fx["bulwark_advance_start"], LEAD)
    c.efeito(fx["bulwark_advance_push"], ANDA, motion={"start": (0, 0, 0), "velocity": (V, 0, 0), "ticks": n})
    for i in range(int(V * n)):
        c.efeito(fx["bulwark_advance_furrow"], ANDA + round((i + 0.5) / V), (i + 0.5, 0, 0))
    for m, t in pares:
        c.efeito(fx["bulwark_advance_hit"], t, (m.x - 0.35, 1.05, m.z))
    if parede:
        p = K.press()
        p.layers = [l for l in p.layers if l["type"] != "mesh"]         # a rachadura vai pela `placas`, atrás dos mobs
        c.efeito(p, ate, (PAREDE, 0, 0), vira=lambda t: 180)
    else:
        c.efeito(fx["bulwark_advance_stop"], ate, (V * n, 0, 0))
        c.forma, c.nome = "sem_parede", "Sem parede: termina no fim da distância"
    return c


def fazer(forma):
    C.render(cena("escudo", False) if forma == "sem_parede" else cena(forma), K)


def main(argv):
    formas = argv or [*C.COM_ESCUDO, "sem_parede"]
    C.todas(fazer, formas) if len(formas) > 1 else fazer(formas[0])
    if not argv:
        C.pagina(ID, "Avanço de Muralha", "Rank 1: até 4 blocos em 1 segundo, levando quem estiver na frente. A parede chega antes "
                 "do fim, e os dois são prensados nela.", C.COM_ESCUDO, K, NOTAS,
                 [("Sem parede", "sem_parede.mp4", "Os 4 blocos inteiros; no fim ele freia e os mobs ficam soltos."),
                  ("Sem parede, 4× mais lento", "sem_parede_lento.gif", "Em vermelho, a área de jogo.")])


if __name__ == "__main__":
    main(sys.argv[1:])
