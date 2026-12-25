"""Prévia do Esmagar: `python -m forge.melee.skills.crush [cena ...]` (rode antes o build de `crush`, `stone_lance` e `tremor`).
`uso`: a reação sozinha num mob no ar. `combo`: Tremor, Lança, Esmagar. `rank5`: o Tremor e o Esmagar no rank 5, num mob grande."""
import sys

import numpy as np

from .. import cena as C, mago
from ...fx.skills import crush as K, stone_lance as L, tremor as Q
from . import stone_lance as PL, tremor as PT
from ._jogador import primeira_pessoa

ID, LEAD, T = "crush", C.LEAD, K.CONST
MODS = (Q, L)



def pregado(x, z, t0, sobe, escala=1.0, levas=()):
    """No ar desde `sobe`; o Esmagar pega em `t0`, desce em `drop` e fica deitado."""
    pega, chao = t0 + T["close"], t0 + T["land"]

    def pos(t):
        if t < pega:
            k = np.clip((t - sobe) / 6, 0, 1)
            y = T["lift"] * (1 - (1 - k) ** 2)
        else:
            y = T["lift"] * (1 - np.clip((t - pega) / T["drop"], 0, 1) ** 1.6)
        return np.array([x, y - (0.12 if t >= chao else 0), z])

    def giro(t):
        if t < pega:
            return (180.0, 0.0, 7 * np.sin(t * 0.35) if t > sobe else 0.0)
        return (180.0, float(np.interp(t, [pega, chao, chao + 14, chao + 22], [0, 12, 12, 0])), 0.0)
    return C.Mob(x, z, pos, giro, (*levas, chao), escala)


def esmaga(c, t0, x, z=0.0, tag=""):
    f = {g.ident: g for g in K.fx()}["crush" + tag]
    c.efeito(f, t0, (x, 0, z))


def uso(nome="uso", noite=None):
    c = mago.cena(ID, 70, nome="Esmagar", forma=nome, noite=noite, area=C.circulo(1.0, 4.5), centro=(3.0, 0.7, 0.0), vista=(-32, 18), ppb=98,
                  size=(960, 520))
    t0 = LEAD + 8
    c.terra_noite = True
    c.mobs = [pregado(4.5, 0.0, t0, -10)]
    esmaga(c, t0, 4.5)
    c.fases = [(LEAD, "No ar"), (t0, "os punhos se fecham"), (t0 + T["close"], "descem"), (t0 + T["land"], "pregado"), (t0 + T["burst"], "os punhos quebram")]
    c.picks = [t0 + 1, t0 + 3, t0 + 4, t0 + 6, t0 + 7, t0 + 9, t0 + 12, t0 + 18]
    c.lento = (LEAD, t0 + 30)
    return c


def combo(nome="combo", rank=1, tag=""):
    """Tremor (1 s), o mob sobe; a Lança já carregada bate nele no ar; a reação responde no mesmo tick."""
    x = 5.6
    largo = Q.CONST["radii"][rank - 1]
    c = mago.cena(ID, 150, nome="Tremor, Lança, Esmagar" + (f" (rank {rank})" if rank > 1 else ""), forma=nome,
                  area=C.linha(Q.CONST["distance"][rank - 1], 2 * largo), centro=(3.9, 1.0, 0.0), vista=(-30, 20), ppb=84, size=(1040, 540))
    onda = LEAD + Q.CONST["cast"]
    PT.tremor(c, LEAD, rank)
    sobe = onda + int(x - largo)
    n = L.CONST["charge"][rank - 1]
    esc = 1.6 if tag else 1.0
    #  a recarga global é 0,6 s: a Lança começa 12 ticks depois de soltar o Tremor e sai antes de encher
    solta, bate, _ = PL.lanca(c, onda + 12, (x - 0.3 * esc, 1.0 + 1.0 * esc ** 0.5, 0.0), min(n, 14), cheia=n, fim="esmaga")
    c.mobs = [pregado(x, 0.0, bate, sobe, esc, (sobe, bate))]
    if rank == 5:
        c.mobs += [PT.erguido(8.4, 1.4, onda + 6, 40), PT.erguido(9.6, -1.3, onda + 8, 40)]
    esmaga(c, bate, x, tag=tag)
    c.fases = [(LEAD, "Tremor: conjura"), (onda, "onda"), (sobe, "No ar"), (onda + 12, "Lança: carga"), (solta, "voa"), (bate, "ESMAGAR"),
               (bate + T["burst"], "pregado no chão")]
    c.picks = [onda + 4, onda + 20, solta + 1, bate + 2, bate + T["close"], bate + T["land"], bate + 10, bate + 17]
    c.lento = (onda, bate + 26)
    return c


CENAS = {"uso": uso, "combo": combo, "rank5": lambda: combo("rank5", 5, "_large"), "noite": lambda: uso("noite", PL.NOITE)}


def fazer(nome):
    if nome == "primeira":
        c = combo()
        primeira_pessoa(c, K, "primeira", arfagem=-4, texturas_de=MODS, malhas=True, picks=c.picks)
    else:
        C.render(CENAS[nome](), K, MODS)


def main(argv):
    nomes = argv or [*CENAS, "primeira"]
    C.todas(fazer, nomes, 2) if len(nomes) > 1 else fazer(nomes[0])
    if not argv:
        pagina()


def pagina():
    C.pagina(ID, "Esmagar", "No ar + golpe de terra: duos punhos de pedra pegam o mob no ar e o pregam no chão.", (), K,
             extras=[("Tremor, Lança, Esmagar", "combo.mp4", "O combo inteiro, no tempo do jogo."),
                     ("O combo, 4× mais lento", "combo_lento.gif", "Em vermelho, a faixa do Tremor."),
                     ("Esmagar de perto", "uso.mp4", "Os punhos ficam à vista por 3 ticks, batem no quarto, descem em 3 e quebram 4 depois."),
                     ("De perto, 4× mais lento", "uso_lento.gif", "Em vermelho, o tamanho do corpo."),
                     ("Rank 5, mob grande", "rank5.mp4", "O Tremor de 14 blocos e a versão de porte grande."),
                     ("O que você vê", "primeira.mp4", "Primeira pessoa: os punhos vêm dos lados, o mob aparece entre elas."),
                     ("De noite", "noite.mp4", "Pedra não brilha.")])


if __name__ == "__main__":
    main(sys.argv[1:])
