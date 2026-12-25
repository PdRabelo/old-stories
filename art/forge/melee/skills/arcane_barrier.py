"""Prévia da Barreira Arcana: `python -m forge.melee.skills.arcane_barrier [uso|rank5|expira|primeira|noite]`
(rode antes o build da skill). Três golpes absorvidos, a casca cada vez mais rachada, e o quarto a quebra."""
import sys

from .. import cena as C, mago
from ...fx.skills import arcane_barrier as K
from ._arcano import NOITE, mob, primeira

ID, LEAD, T = "arcane_barrier", C.LEAD, K.CONST
BATE = [LEAD + t for t in (18, 34, 50)]
QUEBRA = LEAD + 66
#: o que cada golpe deixa: 72% (ainda cheia), 45% (rachada), 20% (cedendo)
ESTADOS = (("", 0, 34), ("_cracked", 34, 50), ("_failing", 50, 66))


def cena(forma):
    r5, expira = forma == "rank5", forma == "expira"
    raio = T["push_radius"][4 if r5 else 0]
    if expira:
        dura = T["duration"][0]
        total, mobs = LEAD + dura + 24, [mob(1.35, -0.25, [LEAD + 40])]
    else:
        total = QUEBRA + 34
        longe = 3.4 if r5 else 1.9
        mobs = [mob(1.3, -0.3, BATE + [QUEBRA], QUEBRA, longe), mob(-0.9, 1.5, (), QUEBRA, longe * 0.85),
                mob(0.5, -2.0, (), QUEBRA, longe * 0.75)]
        if r5:
            mobs += [mob(-1.9, -1.1, (), QUEBRA, longe * 0.7), mob(2.4, 2.4, (), QUEBRA, longe * 0.45)]
        mobs.append(C.Mob(3.5 if not r5 else 4.5, 1.2 if not r5 else -1.2, fora=True))
    c = mago.cena(ID, total, area=C.circulo(raio), mobs=mobs, centro=(0.3, 0.75, 0.0), vista=(28, 22),
                  ppb=84 if r5 else 104, size=(900, 520), forma=forma,
                  nome={"uso": "Rank 1", "rank5": "Rank 5: 4 blocos", "expira": "Rank 1: acaba sem quebrar",
                        "noite": "Rank 1, de noite"}.get(forma, forma))
    if forma == "noite":
        c.noite = NOITE
    fx = {f.ident: f for f in K.fx()}
    if expira:
        casca = fx["arcane_barrier_shell"]
        casca.hold = dura - casca.sustain[1]
        c.efeito(casca, LEAD)
        c.efeito(fx["arcane_barrier_hit"], LEAD + 40)
        c.fases = [(LEAD, "fecha"), (LEAD + 6, "protegido"), (LEAD + 40, "golpe"), (LEAD + 48, "protegido"), (LEAD + dura, "acabou: sem empurrão")]
        c.picks = [LEAD + q for q in (1, 3, 6, 40, 60, dura - 1, dura + 4, dura + 8)]
        c.lento = (LEAD + dura - 6, LEAD + dura + 14)
        return c
    for nome, de, ate in ESTADOS:
        c.efeito(K.shell(nome, (de, ate - 1)), LEAD)
    for b in BATE:
        c.efeito(fx["arcane_barrier_hit"], b)
    c.efeito(fx[T["break_fx"][4 if r5 else 0]], QUEBRA)
    c.fases = [(LEAD, "fecha"), (LEAD + 6, "protegido"), (BATE[0], "golpe: 72%"), (BATE[1], "golpe: 45%, rachada"),
               (BATE[2], "golpe: 20%, cedendo"), (QUEBRA, "quebra e empurra")]
    c.picks = [LEAD + 3, BATE[0] - 4, BATE[0], BATE[1] + 8, BATE[2] + 8, QUEBRA, QUEBRA + 3, QUEBRA + 7]
    c.lento = (QUEBRA - 20, QUEBRA + 18)
    return c


def fazer(forma):
    if forma == "primeira":
        c = cena("uso")
        c.picks = [LEAD + 3, LEAD + 12, BATE[0], BATE[0] + 3, BATE[1] + 8, BATE[2] + 8, QUEBRA, QUEBRA + 4]
        primeira(c, K, "primeira", arfagem=-8)
    else:
        C.render(cena(forma), K)


def main(argv):
    formas = argv or ["uso", "rank5", "expira", "primeira", "noite"]
    C.todas(fazer, formas, 2) if len(formas) > 1 else fazer(formas[0])
    if not argv:
        C.pagina(ID, "Barreira Arcana", "Rank 1: 6 segundos de escudo. O mob bate três vezes: só as facetas do lado dele acendem e a "
                 "casca racha; no quarto golpe ela quebra e empurra quem está a até 3 blocos.", (), K, extras=[
                     ("Uso", "uso.mp4", "Tempo real, com som. O mob azulado está fora da área."),
                     ("Uso, 4× mais lento", "uso_lento.gif", "Em vermelho, a área do empurrão."),
                     ("Rank 5", "rank5.mp4", "Do rank 3 em diante: 4 blocos e joga mais longe. No 5, quebrar devolve 12 de mana."),
                     ("Acaba sem quebrar", "expira.mp4", "A casca se apaga: sem cacos, sem som e sem empurrão."),
                     ("O que você vê", "primeira.mp4", "Primeira pessoa: a casca por dentro, quase transparente."),
                     ("De noite", "noite.mp4", "")])


if __name__ == "__main__":
    main(sys.argv[1:])
