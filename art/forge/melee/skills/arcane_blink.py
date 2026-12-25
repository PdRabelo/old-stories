"""Prévia do Piscar: `python -m forge.melee.skills.arcane_blink [uso|uso_b|rank5|primeira|noite|frente]` (rode antes o build).
`uso`: cercado por dois mobs, pisca 4 blocos para trás sem tirar a mira deles. `rank5`: duas cargas, 8 blocos, a primeira
atravessando um mob. `frente`: 5 blocos para o lado, a silhueta vista de lado.
`uso_b`: a cena de `uso` com o som candidato B (`K.SOM_B`), que não entra no build."""
import sys

import numpy as np

from .. import cena as C, mago
from ...sound import bank, mix
from ...fx.skills import arcane_blink as K
from ._arcano import NOITE, curva, mob, primeira

ID, LEAD, T = "arcane_blink", C.LEAD, K.CONST
PISCA, OUTRA = LEAD + 14, LEAD + 40


def persegue(x, z, alvo, quando, passo=0.13, para=1.2):
    """Bate no vazio onde o Mago estava e depois vai atrás dele."""
    base = mob(x, z, [quando + 1])
    comeca = quando + 14

    def pos(t):
        if t < comeca:
            return base.pos(t)
        p = np.array([x, 0.0, z])
        d = np.asarray(alvo, float) - p
        L = np.linalg.norm(d)
        return p + d / L * min(max(0.0, L - para), passo * (t - comeca))

    def giro(t):
        a = base.giro(t)
        d = np.asarray(alvo, float) - (x, 0, z)
        novo = float(np.degrees(np.arctan2(d[2], d[0])))
        dif = (novo - a[0] + 180) % 360 - 180
        return a[0] + dif * curva(t, [(comeca - 5, 0), (comeca, 1)]), a[1], a[2]
    return C.Mob(x, z, pos=pos, giro=giro)


def pisca(c, t, de, para, dist):
    de, para = np.asarray(de, float), np.asarray(para, float)
    fx = {f.ident: f for f in K.fx()}
    rumo = float(np.degrees(np.arctan2((para - de)[2], (para - de)[0])))
    c.efeito(fx["arcane_blink_out"], t, tuple(de))
    c.efeito(fx["arcane_blink_path"], t, tuple(de + (0, T["path_height"], 0)), vira=lambda _t: rumo, radius=float(dist))
    chega = fx["arcane_blink_in"]
    if c.forma != "primeira":                                       # a borda da tela é só de quem usa
        chega.layers = [q for q in chega.layers if q["type"] != "screen"]
    c.efeito(chega, t, tuple(para))


def cena(forma):
    kw = dict(size=(900, 500), forma=forma)
    if forma == "rank5":
        a, b, d = (0, 0, 0), (8, 0, 0), (8, 0, -8)
        c = mago.cena(ID, OUTRA + 34, mobs=[persegue(1.6, -0.25, b, PISCA), persegue(5.2, 0.4, d, PISCA + 8), mob(9.4, 0.7, [OUTRA + 1])],
                      centro=(4.6, -0.7, -2.4), vista=(24, 30), ppb=54, nome="Rank 5: 8 blocos, 2 cargas", **kw)
        c.anda = lambda t: a if t < PISCA else b if t < OUTRA else d
        pisca(c, PISCA, a, b, 8)
        pisca(c, OUTRA, b, d, 8)
        c.fases = [(PISCA, "1ª carga: atravessa os mobs"), (OUTRA, "2ª carga: para o lado")]
        c.picks = [PISCA - 2, PISCA, PISCA + 2, PISCA + 5, OUTRA - 1, OUTRA, OUTRA + 3, OUTRA + 7]
        c.lento = (PISCA - 3, OUTRA + 12)
        return c
    fim = (0, 0, 5) if forma == "frente" else (-4, 0, 0)
    c = mago.cena(ID, PISCA + 46, mobs=[persegue(1.35, 0.15, fim, PISCA), persegue(0.35, -1.45, fim, PISCA + 3)],
                  centro=(-1.4, 0.75, 0.0) if forma != "frente" else (0.4, 0.2, 2.9), vista=(24, 20) if forma != "frente" else (12, 24),
                  ppb=100 if forma != "frente" else 90,
                  nome={"uso": "Rank 1: 4 blocos para trás (som A)", "uso_b": "Rank 1: 4 blocos para trás (som B)", "noite": "Rank 1, de noite", "frente": "Para o lado"}.get(forma, "Rank 1"), **kw)
    if forma == "noite":
        c.noite = NOITE
    c.anda = lambda t: (0, 0, 0) if t < PISCA else fim
    pisca(c, PISCA, (0, 0, 0), fim, abs(fim[0]) or abs(fim[2]))
    c.fases = [(PISCA, "pisca"), (PISCA + T["ghost"], "livre")]
    c.picks = [PISCA - 1, PISCA, PISCA + 1, PISCA + 3, PISCA + 5, PISCA + 7, PISCA + 9, PISCA + 20]
    c.lento = (PISCA - 4, PISCA + 14)
    return c


def som_b():
    """{id: [variantes]} do candidato B, no lugar dos sons do build."""
    return {s.id: bank.render(s).audio for s in K.sounds(**K.SOM_B)}


def gesto(sons):
    """Saída e chegada juntas, com o atraso e os volumes do efeito; as 3 variantes em fila."""
    camadas = [q for f in K.fx() for q in f.layers if q["type"] == "sound"]
    saida, chegada = (next(q for q in camadas if q["sound"].endswith(fim)) for fim in ("_out", "_in"))
    toques = []
    for i in range(3):
        for q, atraso in ((saida, 0), (chegada, T["in_sound"])):
            toques.append((i * 24 + atraso, "v%d%s" % (i, q["sound"]), q["volume"], 1.0))
    nossos = {"v%d%s" % (i, q["sound"]): [sons[q["sound"]][i]] for i in range(3) for q in (saida, chegada)}
    return mix.track(toques, 72, nossos, extra_seconds=0.2)[0]


def sons_soltos():
    """Os dois candidatos sozinhos: o gesto inteiro e cada metade, em .ogg na pasta, e a tabela para a página."""
    out, linhas = C.P.OUT / ID, []
    for letra, nome, sons in (("a", "Som A, sopro puro (ligado)", C._our_sounds(ID)), ("b", "Som B, sopro com poeira de runas", som_b())):
        partes = [("gesto", "gesto inteiro", gesto(sons))]
        for metade, rotulo in (("out", "só a saída"), ("in", "só a chegada")):
            fila = [p for x in sons[f"oldstories:fx.arcane_blink_{metade}"] for p in (x, np.zeros(int(0.4 * mix.SR)))]
            partes.append((metade, rotulo, np.concatenate(fila)))
        for arq, rotulo, x in partes:
            bank.write_ogg(out / f"som_{letra}_{arq}.ogg", x)
            linhas.append(f'<tr><th>{nome}: {rotulo}</th><td><audio controls preload="none" src="som_{letra}_{arq}.ogg"></audio></td></tr>')
    pag = out / "index.html"
    texto = pag.read_text(encoding="utf-8")
    ini = texto.index("<h2>Sons novos, sozinhos</h2>")
    tabela = "<h2>Os dois sons, sozinhos</h2><p>Cada um toca as 3 variantes em fila.</p><table>" + "".join(linhas) + "</table>"
    corte = texto.index("<section>")
    pag.write_text(texto[:corte] + tabela + texto[corte:ini] + "</html>", encoding="utf-8")
    for velho in ("arcane_blink_out.ogg", "arcane_blink_in.ogg"):
        (out / velho).unlink(missing_ok=True)                       # iguais a som_a_out e som_a_in


def fazer(forma):
    if forma == "uso_b":
        antes = C._our_sounds
        C._our_sounds = lambda _skill: som_b()
        try:
            C.render(cena(forma), K)
        finally:
            C._our_sounds = antes
    elif forma == "primeira":
        primeira(cena(forma), K, "primeira", arfagem=-8)
    else:
        C.render(cena(forma), K)


def main(argv):
    formas = argv or ["uso", "uso_b", "rank5", "frente", "primeira", "noite"]
    C.todas(fazer, formas, 2) if len(formas) > 1 else fazer(formas[0])
    if not argv:
        C.pagina(ID, "Piscar", "Some e aparece no mesmo tick, na direção das teclas de andar. O corpo fica para trás feito de runas e se "
                 "desfaz em 0,4 s; o fio marca o caminho e um selo pequeno abre e fecha na chegada.", (), K, extras=[
                     ("Uso, com o SOM A (sopro puro, o ligado)", "uso.mp4", "Rank 1, tempo real: cercado, pisca 4 blocos de costas sem tirar a mira."),
                     ("Uso, com o SOM B (sopro com poeira de runas)", "uso_b.mp4", "A mesma cena; só o som muda."),
                     ("Uso, 4× mais lento", "uso_lento.gif", ""),
                     ("Rank 5 (som A)", "rank5.mp4", "8 blocos, atravessando os mobs, e a segunda carga em seguida."),
                     ("Para o lado (som A)", "frente.mp4", "A silhueta de outro ângulo."),
                     ("O que você vê (som A)", "primeira.mp4", "Primeira pessoa, de costas: só a borda da tela clareia, por 3 ticks."),
                     ("De noite (som A)", "noite.mp4", "")])
        sons_soltos()


if __name__ == "__main__":
    main(sys.argv[1:])
