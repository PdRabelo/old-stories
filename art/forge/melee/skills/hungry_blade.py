"""Prévia da Lâmina Faminta: o gesto e depois os dois primeiros golpes comuns da família, com a cura. De dentro de art/:
`python -m forge.melee.skills.hungry_blade [arma]`."""
import copy
import importlib
import sys

import numpy as np

from ...fx.skills import hungry_blade as S
from .. import cena as C
from ..golpes import hungry
from . import _sangue as X
from .blood_strike import FAM

LEAD, K = C.LEAD, S.CONST
NOTAS = {
    "espada": "A palma corre do guarda-mão à ponta e o risco nasce atrás dela.",
    "espadao": "A mão esquerda larga o cabo só para o gesto.",
    "machado": "O risco fica no gume, não no cabo.",
    "maca": "O risco fica na cabeça de ferro.",
    "lanca": "A mão aperta a ponta perto do ombro esquerdo; só a folha leva o risco.",
    "adaga": "O gesto mais curto, na altura do queixo.",
    "adagas": "Uma lâmina na outra; as duas ganham o risco.",
    "katar": "Os dois punhos se cruzam e abrem raspando.",
    "escudo": "O mesmo gesto da espada: a mão do escudo passa a borda dele no fio.",
}


def cena(forma, n=2):
    fam = FAM[forma]
    g = next(g for g in hungry.golpes() if g.nome == f"hungry_{fam}")
    combo = {q.indice: q for q in importlib.import_module(f"forge.melee.golpes.{fam}").golpes() if q.indice is not None}
    seq = [combo[k if k in combo else k % 2] for k in range(n)]
    inicio, t = [], LEAD + 16
    for q in seq:
        inicio.append(t)
        t += q.W + q.A + q.R
    acertos = [t0 + q.W for q, t0 in zip(seq, inicio)]
    para = inicio[-1] + seq[-1].fim + 8                           # aqui o estado acaba (na skill são 6 a 8 segundos)
    x = 2.5

    def pos(t):
        return (x + sum(0.22 * (1 - np.exp(-(t - q) / 2.5)) for q in acertos if t > q), 0, 0)

    def giro(t):
        k = max([np.exp(-(t - q) / 4) * min(1, t - q) for q in acertos if t > q] or [0])
        return (180, -12 * k, 0)
    c = C.Cena("hungry_blade", forma, total=para + 18, golpes=[(LEAD, g), *zip(inicio, seq)], mobs=[C.Mob(x, 0, pos, giro, tuple(acertos))],
               fases=[(LEAD, "gesto"), (LEAD + K["gesture"], "faminta"), *[(t0, f"golpe comum {i + 1}") for i, t0 in enumerate(inicio)], (para, "acaba")],
               picks=[LEAD + 3, LEAD + 6, LEAD + 8, LEAD + 10, acertos[0] + 1, acertos[0] + 3, acertos[0] + 6, acertos[0] + 8],
               lento=(LEAD, acertos[-1] + 12), centro=(1.0, 0.85, 0), ppb=150)
    fx = {f.ident[len("hungry_blade_"):]: f for f in S.fx()}
    mundo = S.world_textures()
    X.liso(c)
    sufixo = "_thin" if fam in S.THIN else ""
    lados = ("d", "e") if fam in ("dual_daggers", "katar") else ("d",)
    for lado in lados:
        linha = lambda t, p, q, lado=lado: X.fio(c, t, p, q, lado)             # noqa: E731
        X.preso(c, fx["draw" + sufixo], LEAD, linha, mundo)
        e = copy.copy(fx["edge" + sufixo])
        t0 = LEAD + K["gesture"] + 2
        e.hold = para - t0 - S.LACO
        for v0 in range(t0, para, S.LACO):                         # o laço, volta por volta; depois a saída
            volta = copy.copy(e)
            volta.layers = [{**l, "to": min(l["to"], para - v0 - 1)} for l in e.layers if l["type"] == "blade" and l["to"] < S.LACO
                            and l["from"] < para - v0]
            X.preso(c, volta, v0, linha, mundo)
        volta = copy.copy(e)
        volta.layers = [l for l in e.layers if l["type"] == "blade" and l["from"] >= S.LACO]
        X.preso(c, volta, para - S.LACO, linha, mundo)
        pingos = copy.copy(e)
        pingos.layers = [l for l in e.layers if l["type"] != "blade"]
        X.solta(c, pingos, t0, lambda t, linha=linha: linha(t, 0.65, 0.65)[0], para)
    if len(lados) == 1:
        onde = lambda t: c.mao(t, "e", 0.6)                                               # noqa: E731
    else:                                                          # onde os dois fios se cruzam: da base à ponta
        onde = lambda t: tuple((np.array(linha2(t, "d")) + linha2(t, "e")) / 2)           # noqa: E731

        def linha2(t, lado):
            u = min(1, max(0.1, (t - LEAD - K["touch"]) / (K["leave"] - K["touch"])))
            return X.fio(c, t, u, u, lado)[0]
    X.solta(c, fx["palm"], LEAD, onde)
    batida = -99
    for i, (g_, h0) in enumerate(zip(seq, acertos)):
        c.rastro(h0, h0 + g_.A, "e" if fam == "katar" and i % 2 else "d")
        if g_.offhand:
            c.rastro(h0 + g_.offhand["delay"], h0 + g_.offhand["delay"] + g_.A, "e", som=False)
        #  a outra mão também acerta e também cura: é o caso mais cheio
        for h, lado in ((h0, "e" if fam == "katar" and i % 2 else "d"), *(((h0 + g_.offhand["delay"], "e"),) if g_.offhand else ())):
            peito = lambda t: np.array(pos(t)) + (-0.05, 1.05, 0)                          # noqa: E731
            c.efeito("melee_hit_blunt" if fam == "mace" else f"melee_hit_{'dagger' if fam == 'dual_daggers' else fam}", h, peito(h) + (-0.2, 0.1, 0))
            X.ligado(c, fx["thread"], h, peito, lambda t, lado=lado: X.fio(c, t, 0.6, 0.6, lado, cabo=True)[0], mundo)
            X.preso(c, fx["swell" + sufixo], h + K["travel"], lambda t, p, q, lado=lado: X.fio(c, t, p, q, lado), mundo)
            if h - batida >= K["beat_every"]:                     # uma vez por segundo, como no jogo
                batida = h
                c.efeito(fx["drink"], h + K["travel"])
    return c


def fazer(forma):
    c = cena(*{"noite": ("espada",), "tres_adagas": ("adagas", 3), "tres_espadao": ("espadao", 3)}.get(forma, (forma,)))
    if forma.startswith("tres_"):
        c.arquivo, c.nome = forma, c.nome + ", três golpes"
        h = [t for t in c.mobs[0].leva]
        c.picks = [q + k for q in h for k in (2, 5, 7)][:8] if len(h) == 3 else c.picks
    if forma == "noite":
        c.noite, c.arquivo, c.nome = X.NOITE, "noite", "Espada, de noite"
    C.render(c, S)


def pagina():
    C.pagina("hungry_blade", "Lâmina Faminta", "A mão livre corre pelo fio em 10 ticks e deixa nele um risco roxo-escuro. Cada acerto puxa do mob um "
             "fio fino de sombra; o risco pulsa de leve e o coração bate (uma vez por segundo, no máximo). No vídeo o estado acaba logo depois do segundo golpe; na skill ele dura de 6 a 8 segundos.",
             C.NOVE, S, NOTAS, [("Três golpes seguidos: adagas duplas", "tres_adagas.mp4", "A arma mais rápida, com as duas mãos curando: o caso mais cheio."),
                                ("Três golpes seguidos: espadão", "tres_espadao.mp4", "A mais lenta e maior."),
                                ("De noite (espada)", "noite.mp4", "O roxo do risco segura a leitura no escuro.")])


def folha():
    ticks = {}
    for f in C.NOVE:
        c = cena(f)
        ticks[f] = [t - LEAD for t in (c.picks[3], c.picks[5], c.picks[6], c.picks[7])]
    return X.folha("hungry_blade", ticks, larg=560, corte=(0.1, 0.0, 0.85, 1))


def main():
    formas = sys.argv[1:] or [*C.NOVE, "noite", "tres_adagas", "tres_espadao"]
    C.todas(fazer, formas)
    if not sys.argv[1:]:
        pagina()
        print(folha())


if __name__ == "__main__":
    main()
