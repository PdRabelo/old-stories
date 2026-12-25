"""Prévia do Tremor por rank: `python -m forge.melee.skills.tremor [cena ...]` (rode antes o build).
`uso`: rank 1, 10 blocos por 3. `rank3`: 12 por 4. `rank5`: 14 por 4, e 2 s No ar."""
import math
import sys

import numpy as np

from .. import cena as C, mago
from ...fx.skills import tremor as K
from . import stone_lance as PL
from ._jogador import primeira_pessoa

ID, LEAD, T = "tremor", C.LEAD, K.CONST


def tremor(c, t0, rank=1):
    """Conjuração, onda e crista do rank a partir do tick `t0`."""
    fx = {f.ident: f for f in K.fx()}
    s, n, onda = T["suffix"][rank - 1], T["actives"][rank - 1], t0 + T["cast"]
    fx["tremor_cast" + s].hold = 10
    c.efeito(fx["tremor_cast" + s], t0)
    c.efeito(fx["tremor_wave" + s], onda)
    fx["tremor_zone"].hold = n - T["active"]
    c.efeito(fx["tremor_zone"], onda, motion={"velocity": (T["speed"], 0, 0), "ticks": n}, radius=T["radii"][rank - 1])


def erguido(x, z, t, fica=T["airborne"][0]):
    """Sobe 1 bloco quando a crista chega e fica No ar."""
    def pos(q):
        k = (q - t) / fica
        y = 0.0 if k <= 0 or k >= 1.12 else 1 - (1 - min(1, (q - t) / 6)) ** 2 if k < 0.85 else (1.12 - k) / 0.27
        return np.array([x + 0.25 * min(1.0, max(0.0, (q - t) / 6)), y, z])
    return C.Mob(x, z, pos, lambda q: (180.0, 0.0, 8 * math.sin(q * 0.35 + x) if t < q < t + fica else 0.0), (t,))


def cena(rank, nome, noite=None):
    r, d = T["radii"][rank - 1], T["distance"][rank - 1]
    c = mago.cena(ID, 92, nome=f"Rank {rank}: {d} blocos, {2 * r:g} de largura", forma=nome, noite=noite, area=C.linha(d, 2 * r),
                  centro=(d * 0.5, 0.3, 0.0), vista=(28, 26), ppb=54 if rank == 5 else 62, size=(1000, 460))
    c.terra_noite = True
    onda, fica = LEAD + T["cast"], T["airborne"][rank - 1]
    pts = [(4, -0.6), (7, 0.7), (d - 1, -0.3)] + ([(10, -1.3)] if rank == 5 else [])
    c.mobs = [erguido(x, z, onda + max(2, int(round(x - r))), fica) for x, z in pts] + [C.Mob(6.0, r + 1.2, fora=True)]
    tremor(c, LEAD, rank)
    c.fases = [(LEAD, "conjura: o caminho treme"), (onda, "a onda corre"), (onda + T["actives"][rank - 1], "No ar")]
    c.picks = [LEAD + 8, LEAD + 18, onda + 1, onda + 4, onda + 7, onda + d - 1, onda + d + 4, onda + 30]
    c.lento = (LEAD + 12, onda + 24)
    return c


CENAS = {"uso": lambda: cena(1, "uso"), "rank3": lambda: cena(3, "rank3"), "rank5": lambda: cena(5, "rank5"),
         "noite": lambda: cena(5, "noite", PL.NOITE)}


def fazer(nome):
    if nome == "primeira":
        c = cena(3, "primeira")
        primeira_pessoa(c, K, "primeira", arfagem=-14, picks=c.picks)
    else:
        C.render(CENAS[nome](), K)


def main(argv):
    nomes = argv or [*CENAS, "primeira"]
    C.todas(fazer, nomes, 2) if len(nomes) > 1 else fazer(nomes[0])
    if not argv:
        pagina()


def pagina():
    C.pagina(ID, "Tremor", "O visual é o que já está no jogo; os ranks mudam o tamanho e, no 5, o tempo No ar.", (), K,
             extras=[("Rank 1", "uso.mp4", "10 blocos por 3. O azulado está fora da faixa."),
                     ("Rank 3", "rank3.mp4", "12 blocos por 4."),
                     ("Rank 5", "rank5.mp4", "Uma onda, 14 blocos por 4. Quem ela levanta fica 2 s No ar."),
                     ("Rank 5, 4× mais lento", "rank5_lento.gif", "Em vermelho, a área da onda."),
                     ("O que você vê, rank 3", "primeira.mp4", "Primeira pessoa."),
                     ("De noite, rank 5", "noite.mp4", "Terra não brilha.")])


if __name__ == "__main__":
    main(sys.argv[1:])
