"""Capim de brejo (Vau): a touceira da margem. Um pé só, de onde as lâminas sobem juntas e se abrem em fonte.

Ideia: uma fonte de lâminas finas, com palha nas pontas. O que a separa do capim do jogo: nasce de UM ponto (o vão
entre touceiras aparece), arqueia e cai para fora, e vista de cima é uma estrela irregular, não um X.

Como é feita:
  lâminas dos eixos      fitas em três trechos inclinados de verdade (volume de cima e de lado);
  lâminas das diagonais  um arco desenhado numa chapa em pé, com uma fita deitada no alto do arco (a vista de cima);
  miolo                  três chapas com brotos curtos e escuros: o pé cheio;
  espiga                 talo de meio pixel com grãos castanhos desencontrados (só em duas formas).

Formas (variantes, sorteadas pela posição): 0 e 1 baixas e largas; 2 alta (quase 2 blocos); 3 e 4 tombadas para um
lado (leste e sul); 5 com espigas.
"""
import math

import numpy as np

from forge.block.blocks import _plantas_agua as P
from forge.block.blocks import _vau as V
from forge.block.blocks.blooming_lily import plate
from forge.core import Paint

META = dict(name="Capim de Brejo", name_en="Marsh Tussock", kind="shape", faces=["floor"], k=2, variants=6,
            weights=[4, 4, 2, 2, 2, 1], sound="grass", collision=False, outline="bounds", quantize="lab",
            max_colors=32, texture=256,
            desc="Touceira de capim que abre em fonte na beira do rio, com palha nas pontas.")

# do pé à ponta: verde frio do conjunto, escuro embaixo
FOLHA = [(35, 78, 55), V.LEAF[2], (64, 118, 70), (78, 134, 78), (100, 153, 89), (128, 176, 106)]
FUNDA = [V.LEAF[1], (36, 80, 55), V.LEAF[2], (60, 112, 68), (74, 129, 76), (96, 148, 86)]
PALHA = [(78, 70, 44), (112, 98, 58), (146, 130, 76), (178, 162, 102), (202, 188, 132)]
GRAO = [(94, 62, 40), (126, 86, 50), (154, 112, 66), (182, 142, 90)]
VERDE_OLIVA = [V.STEM[1], V.STEM[2], V.STEM[3], (152, 160, 96)]


def _pintura(tom, ponta="palha", funda=False, seca=False):
    """Pé escuro, corpo num tom, ponta clara (ou de palha). `ponta` None = verde até o fim."""
    rampa = FUNDA if funda else FOLHA

    def fn(t, s, a, c):
        side = abs(c["n"][1]) < 0.5
        if seca:
            rgb = P.tons(PALHA, 0.6 + 2.6 * t + tom * 0.5)
        else:
            rgb = P.tons(rampa, np.where(t < 0.18, 0.4, np.where(t < 0.4, 1.6, np.where(t < 0.74, 2.8, 3.8))) + tom)
            if ponta == "palha":
                rgb = np.where((t > 0.88)[..., None], P.tons(PALHA, 3.4 + tom * 0.5),
                               np.where((t > 0.80)[..., None], P.tons(VERDE_OLIVA, 2.6 + tom), rgb))
        if side:
            rgb = rgb * 0.94
        return rgb, np.where((t > 0.88) & (a < -0.01), 0.0, 1.0)          # a ponta afina a um texel
    return fn


PORTE = 1.15


def lamina(m, nome, rumo, pe, trechos, tom=0.0, ponta="palha", seca=False, largura=1.0, funda=False):
    trechos = [(e, P.meio(c * PORTE)) for e, c in trechos]
    return P.fita(m, nome, rumo * 4, pe, trechos, _pintura(tom, ponta, funda, seca), largura=largura, grossura=0.5)


def _arco(alto, longe, queda, x0=0.0, n=160):
    """Curva que sai a prumo de (x0, 0), sobe até `alto` e cai `queda` px lá na ponta, `longe` px para o lado (com sinal)."""
    t = np.linspace(0, 1, n)
    fim = alto - queda
    c = alto + math.sqrt(max(alto * queda, 0.0))
    x = x0 + longe * (0.16 * 2 * t * (1 - t) + t ** 2)
    y = 2 * t * (1 - t) * c + t ** 2 * fim
    return x, y


def _no_chapa(tela, xs, ys, tom, ponta="palha", seca=False, grossa=0.52):
    def meia(t):
        return np.where(t < 0.45, grossa + 0.2, np.where(t < 0.84, grossa, 0.28))

    def cores(t, lado):
        fn = _pintura(tom + np.where(lado > 0, 0.5, 0.0), ponta, seca=seca)
        return fn(t, t, np.zeros(t.shape), {"n": (0, 0, 1)})[0]
    tela.linha(xs, ys, meia, cores)


def diagonal(m, nome, rumo, arcos, topo=True, pe=(0.0, 0.0)):
    """Chapa no rumo `rumo` (passos de 22,5, no relógio a partir do norte) com arcos para os dois lados.
    arcos = [(lado +1/-1, alto, longe, queda, tom, palha?)]. topo: fita deitada no alto do maior arco de cada lado."""
    arcos = [(l, alto * 1.08, longe * PORTE, queda * 1.08, tom, seca) for l, alto, longe, queda, tom, seca in arcos]
    alcance = max(a[2] for a in arcos)
    w = 2 * math.ceil(alcance + 1)
    h = math.ceil(max(a[1] for a in arcos) + 1)
    tela = P.Tela(m.k, w, h)
    for lado, alto, longe, queda, tom, seca in arcos:
        _no_chapa(tela, *_arco(alto, longe * lado, queda), tom, seca=seca)
    # a tela cresce para +u; o rumo em passos vira o giro do jogo (anti-horário): leste = 0
    P.chapa(m, nome, tela, pe[0], pe[1], (4 - rumo) * 22.5)
    if not topo:
        return
    # de cima: uma fita deitada no alto de cada um dos dois maiores arcos. Sem grossura, de lado some no arco
    for lado in (1, -1):
        meus = sorted((a for a in arcos if a[0] == lado), key=lambda a: -a[2])[:2]
        for q, (_, alto, longe, queda, tom, seca) in enumerate(meus):
            xs, ys = _arco(alto, longe, queda)
            i = int(ys.argmax())
            passo = rumo if lado > 0 else (rumo + 8) % 16
            y = ys[i] - 0.25
            # só onde o arco passa pela altura da fita: fora disso ela boia solta, vista quase de lado
            dentro = xs[(ys > y - 0.75) & (xs > 1.0)]
            if dentro.size < 2:
                continue
            x0, comp = float(dentro.min()), P.meio(min(6.0, dentro.max() - dentro.min()))
            for d in (0,):

                def paint(s, a, up, c, comp=comp, tom=tom, seca=seca, d=d):
                    t = np.clip(0.45 + 0.2 * d + 0.35 * s / comp, 0, 1)
                    rgb, _ = _pintura(tom, seca=seca)(t, s, a, c)
                    ponta = (s > comp - 1.0) | (s < 0.5)
                    return Paint(rgb=rgb, alpha=np.where(ponta & (a < -0.01), 0.0, 1.0))
                plate(m, f"{nome}_t{lado + 1}{q}{d}", pe, passo, x0, y + 0.03 * q, comp, 1.0, 0, paint, thick=0.0,
                      tags=("noshade",))


def miolo(m, nome, giro, brotos, pe=(0.0, 0.0), w=14):
    """Brotos curtos e densos que saem todos do mesmo pé. brotos = [(x da ponta, altura, tom, palha?)]."""
    brotos = [(px, alto * 1.12, tom, seca) for px, alto, tom, seca in brotos]
    h = math.ceil(max(b[1] for b in brotos) + 1)
    tela = P.Tela(m.k, w, h)
    for ponta_x, alto, tom, seca in sorted(brotos, key=lambda b: -b[1]):
        ponta_x = max(-w / 2 + 0.5, min(w / 2 - 0.5, ponta_x * 1.3))
        t = np.linspace(0, 1, 160)            # amostras juntas: ponta fina sem falhas
        xs = 0.22 * ponta_x * t + 0.78 * ponta_x * t ** 2.2
        ys = alto * (1.25 * t - 0.25 * t ** 2)

        def cores(tt, lado, tom=tom, seca=seca):
            if seca:
                return P.tons(PALHA, 0.4 + 2.2 * tt)
            return P.tons(FUNDA, np.where(tt < 0.3, 0.2, np.where(tt < 0.68, 2.0, 3.2)) + tom)
        tela.linha(xs, ys, lambda tt: np.where(tt < 0.5, 0.5, 0.3), cores)
    P.chapa(m, nome, tela, pe[0], pe[1], giro)


def _paniculo(k, seed):
    """Espiguetas: gotas de 2 texels que saem alternadas da ráquis, cada vez mais juntas até a ponta."""
    tela = P.Tela(k, 4, 8)
    rnd = np.random.default_rng([seed, 9])

    def pinta(ix, iy, cor):
        if 0 <= ix < tela.a.shape[1] and 0 <= iy < tela.a.shape[0]:
            tela.rgb[iy, ix] = cor
            tela.a[iy, ix] = True
    meio_x, alto = tela.a.shape[1] // 2, tela.a.shape[0]
    for iy in range(alto - 2):                                  # a ráquis
        pinta(meio_x, iy, np.array(VERDE_OLIVA[2], float))
    lado = 1 if seed % 2 else -1
    y = 1
    while y < alto - 3:
        x = meio_x + lado * (2 if y < alto - 9 and rnd.random() < 0.6 else 1)
        if abs(x - meio_x) == 2:
            pinta(meio_x + lado, y, np.array(VERDE_OLIVA[2], float))
        tom = int(rnd.integers(1, 3))
        pinta(x, y + 1, np.array(GRAO[tom], float))
        pinta(x, y + 2, np.array(GRAO[tom + 1], float))
        lado = -lado
        y += int(rnd.integers(1, 3))
    for d, t in ((-3, 1), (-2, 2), (-1, 3)):                     # a espigueta da ponta
        pinta(meio_x, alto + d, np.array(GRAO[t], float))
    return tela


def espiga(m, nome, x, z, alto, tomba=(0, 0), seed=0):
    """Talo de meio pixel, um pouco tombado, com a panícula castanha no alto (duas chapas cruzadas fora do esquadro)."""
    eixo, graus = tomba
    rot = (graus, 0, 0) if eixo == "x" else (0, 0, graus)
    kw = dict(pivot=(x, 0.0, z), rot=rot) if graus else {}
    alto = P.meio(alto)

    def talo(c):
        y = np.asarray(c["Y"], float)
        return Paint(rgb=P.tons(VERDE_OLIVA, np.where(y < alto * 0.35, 0, np.where(y < alto * 0.75, 1, 2))))
    talo._face = True
    m.box("root", f"{nome}_talo", (x - 0.25, 0, z - 0.25), (x + 0.25, alto - 7.5, z + 0.25), talo, tags=("noshade",), **kw)
    y0 = alto - 8.0
    tela = _paniculo(m.k, seed)
    tela2 = _paniculo(m.k, seed + 3)
    for i, t in enumerate((tela, tela2)):
        a, b = ((x - 2, y0, z), (x + 2, y0 + 8, z)) if i == 0 else ((x, y0, z - 2), (x, y0 + 8, z + 2))

        def fn(c, t=t, i=i):
            u = np.asarray(c["X" if i == 0 else "Z"], float) - (x if i == 0 else z)
            iu = np.clip(np.floor((u + 2.0) * m.k + 1e-6).astype(int), 0, t.a.shape[1] - 1)
            iv = np.clip(np.floor((np.asarray(c["Y"], float) - y0) * m.k + 1e-6).astype(int), 0, t.a.shape[0] - 1)
            return Paint(rgb=t.rgb[iv, iu], alpha=t.a[iv, iu].astype(float))
        fn._face = True
        m.box("root", f"{nome}_p{i}", a, b, fn, tags=("noshade",), **kw)


# ============================================================================ as formas
# rumos: 0 norte, 1 leste, 2 sul, 3 oeste. Cada lâmina: (rumo, pé (x, z), trechos, opções)

ARCO_LONGO = [(67.5, 5.0), (45, 3.5), (22.5, 2.5), (-22.5, 2.5), (-45, 2.5)]
ARCO_MEDIO = [(67.5, 5.5), (45, 2.5), (0, 2.0), (-45, 2.5)]
ARCO_ALTO = [(90, 5.0), (67.5, 4.5), (45, 2.0), (0, 2.0)]
DOBRADA = [(67.5, 5.5), (-45, 4.5)]
CURTA = [(67.5, 3.5), (45, 2.0), (0, 1.5)]


def _laminas(m, lista):
    for i, (rumo, pe, trechos, kw) in enumerate(lista):
        lamina(m, f"l{i}_", rumo, pe, trechos, **kw)


def baixa_a(m):
    _laminas(m, [
        (0, (-1.5, -0.5), ARCO_LONGO, {}),
        (0, (2.0, 0.5), CURTA, dict(tom=-0.6, ponta=None)),
        (1, (0.5, -2.0), ARCO_MEDIO, dict(tom=0.4)),
        (1, (-0.5, 1.5), DOBRADA, dict(seca=True)),
        (2, (1.0, 1.0), ARCO_LONGO, dict(tom=-0.4)),
        (2, (-2.0, 0.0), ARCO_ALTO, dict(tom=0.3, ponta=None)),
        (3, (0.0, 1.0), ARCO_MEDIO, {}),
        (3, (0.5, -1.5), [(90, 4.0), (45, 3.0), (-45, 2.5)], dict(tom=-0.3)),
    ])
    diagonal(m, "d0", 3, [(1, 8.0, 9.5, 4.5, 0.0, False), (-1, 10.0, 6.0, 1.5, 0.4, False),
                          (-1, 4.0, 7.0, 2.5, -0.8, False)])
    diagonal(m, "d1", 13, [(1, 7.0, 8.0, 5.0, -0.3, False), (-1, 6.0, 9.0, 4.0, 0.0, True)])
    diagonal(m, "d2", 7, [(1, 11.0, 5.0, 2.0, 0.2, False), (-1, 8.5, 8.5, 5.0, -0.2, False)], topo=True)
    miolo(m, "m0", 0, [(-4.0, 6.0, -0.3, False), (-1.5, 9.0, 0.3, False), (1.0, 7.0, 0.0, False),
                       (3.5, 5.0, -0.5, False), (4.5, 3.0, 0, True)], (0, 0.5))
    miolo(m, "m1", 67.5, [(-3.5, 5.0, 0, False), (-1.0, 7.5, -0.4, False), (2.0, 8.5, 0.4, False),
                          (4.0, 4.0, -0.6, False)], (0.5, 0))
    miolo(m, "m2", 135, [(-4.5, 3.5, -0.6, True), (-2.0, 6.5, 0.2, False), (1.5, 4.5, -0.3, False),
                         (3.0, 7.0, 0, False)], (-0.5, -0.5))


def baixa_b(m):
    _laminas(m, [
        (0, (1.0, 0.0), ARCO_MEDIO, dict(tom=-0.3)),
        (0, (-2.0, 1.0), DOBRADA, dict(seca=True)),
        (1, (0.0, 0.5), ARCO_LONGO, {}),
        (1, (-1.0, -2.0), CURTA, dict(tom=-0.7, ponta=None)),
        (2, (2.0, -0.5), ARCO_ALTO, dict(tom=0.4)),
        (2, (-0.5, 1.5), ARCO_MEDIO, dict(ponta=None)),
        (3, (0.0, -0.5), ARCO_LONGO, dict(tom=0.2)),
        (3, (1.0, 2.0), CURTA, dict(tom=-0.5)),
    ])
    diagonal(m, "d0", 2, [(1, 9.0, 8.5, 3.5, 0.3, False), (-1, 7.0, 9.0, 5.0, -0.3, False),
                          (1, 5.0, 5.0, 1.5, -0.9, False)])
    diagonal(m, "d1", 6, [(1, 7.5, 9.5, 5.0, 0.0, False), (-1, 11.0, 5.5, 2.0, 0.4, False)])
    diagonal(m, "d2", 11, [(1, 6.0, 7.0, 3.0, 0, True), (-1, 9.5, 7.5, 3.5, -0.2, False)])
    miolo(m, "m0", 22.5, [(-4.5, 5.0, -0.5, False), (-1.0, 8.0, 0.2, False), (2.5, 6.0, 0.0, False),
                          (4.5, 3.5, -0.4, True)], (0.3, -0.4))
    miolo(m, "m1", 90, [(-3.0, 7.5, 0.3, False), (0.5, 9.5, 0.0, False), (3.0, 5.0, -0.5, False),
                        (-4.5, 3.0, -0.7, False)], (-0.6, 0.2))
    miolo(m, "m2", 157.5, [(-3.5, 4.0, -0.4, False), (1.5, 7.0, 0.2, False), (4.0, 6.0, -0.2, False)], (0.4, 0.5))


def alta(m):
    _laminas(m, [
        (0, (-1.0, -0.5), [(90, 11.0), (67.5, 6.0), (45, 2.5), (0, 2.5), (-45, 3.0)], dict(tom=0.2)),
        (0, (2.0, 0.5), ARCO_LONGO, dict(tom=-0.6, ponta=None)),
        (1, (0.5, -1.0), [(90, 15.0), (67.5, 5.0), (45, 2.5), (0, 2.5), (-45, 3.0)], {}),
        (1, (-1.0, 2.0), [(67.5, 9.0), (45, 3.0), (0, 2.5), (-45, 4.0)], dict(tom=-0.3)),
        (2, (1.0, 0.5), [(90, 8.0), (67.5, 7.0), (45, 3.0), (-22.5, 4.0)], dict(tom=0.4)),
        (2, (-2.0, -0.5), [(67.5, 7.0), (-45, 7.0)], dict(seca=True)),
        (3, (0.0, 0.0), [(90, 12.0), (67.5, 7.0), (45, 2.5), (0, 2.5), (-45, 4.0)], dict(tom=0.1)),
        (3, (1.0, -2.0), [(67.5, 6.0), (45, 3.0), (-22.5, 3.0)], dict(tom=-0.5)),
    ])
    diagonal(m, "d0", 3, [(1, 21.0, 9.0, 6.0, 0.2, False), (-1, 15.0, 8.0, 5.0, -0.2, False),
                          (1, 9.0, 8.0, 4.0, -0.8, False)])
    diagonal(m, "d1", 13, [(1, 18.0, 7.0, 5.0, -0.3, False), (-1, 25.0, 5.0, 2.0, 0.4, False)])
    diagonal(m, "d2", 7, [(1, 23.0, 6.0, 3.0, 0.0, False), (-1, 13.0, 9.5, 7.0, 0, True)])
    miolo(m, "m0", 0, [(-4.0, 10.0, -0.3, False), (-1.5, 18.0, 0.3, False), (1.0, 14.0, 0.0, False),
                       (3.5, 8.0, -0.5, False), (4.5, 5.0, 0, True)], (0, 0.65))
    miolo(m, "m1", 67.5, [(-3.5, 9.0, 0, False), (-1.0, 16.0, -0.4, False), (2.0, 20.0, 0.4, False),
                          (4.0, 7.0, -0.6, False)], (0.5, 0))
    miolo(m, "m2", 135, [(-4.5, 6.0, -0.6, True), (-2.0, 13.0, 0.2, False), (1.5, 11.0, -0.3, False),
                         (3.0, 15.0, 0, False)], (-0.5, -0.5))


def tombada_leste(m):
    _laminas(m, [
        (1, (-1.0, -1.5), [(67.5, 7.0), (45, 3.5), (22.5, 3.0), (-22.5, 2.5), (-45, 3.0)], {}),
        (1, (0.0, 0.5), [(67.5, 5.0), (45, 4.0), (0, 4.5)], dict(tom=0.3)),
        (1, (-2.0, 2.0), [(45, 5.0), (22.5, 2.5), (0, 2.5), (-22.5, 3.0)], dict(tom=-0.4)),
        (1, (1.0, -3.0), [(45, 4.0), (-22.5, 4.0)], dict(seca=True)),
        (0, (1.0, 0.0), [(67.5, 5.0), (45, 2.5), (-22.5, 2.5)], dict(tom=-0.3)),
        (2, (2.0, 0.0), [(67.5, 6.0), (22.5, 3.0), (-45, 3.0)], {}),
        (3, (0.0, 0.0), CURTA, dict(tom=-0.6, ponta=None)),
        (3, (-0.5, 1.5), [(90, 4.0), (67.5, 3.0)], dict(tom=0.2)),
    ])
    diagonal(m, "d0", 3, [(1, 10.0, 11.0, 6.0, 0.2, False), (1, 13.0, 8.0, 2.5, 0.4, False),
                          (-1, 5.0, 4.0, 1.0, -0.6, False)])
    diagonal(m, "d1", 6, [(1, 9.0, 11.5, 6.5, -0.2, False), (1, 6.0, 9.0, 3.0, -0.6, False),
                          (-1, 4.5, 3.5, 0.5, 0, True)])
    miolo(m, "m0", 0, [(-2.5, 6.0, -0.4, False), (0.5, 10.0, 0.2, False), (3.0, 9.0, 0.0, False),
                       (5.0, 6.0, 0.3, False)], (0.5, 0.5))
    miolo(m, "m1", 45, [(-2.0, 7.0, -0.5, False), (2.5, 8.0, 0.0, False), (4.5, 5.0, 0, True)], (0, 0))
    miolo(m, "m2", 112.5, [(-3.0, 5.0, -0.4, False), (0.0, 7.5, 0.2, False), (2.5, 4.0, -0.6, False)], (0.8, -0.5))


def tombada_sul(m):
    _laminas(m, [
        (2, (1.5, -1.0), [(67.5, 6.5), (45, 4.0), (0, 2.5), (-22.5, 3.0)], {}),
        (2, (-1.0, 0.0), [(45, 6.0), (22.5, 2.5), (-22.5, 2.5), (-45, 2.5)], dict(tom=0.3)),
        (2, (0.5, -2.5), [(67.5, 4.0), (22.5, 4.0), (-22.5, 3.0)], dict(tom=-0.5)),
        (2, (-3.0, 0.5), [(45, 4.0), (-45, 3.0)], dict(seca=True)),
        (1, (0.0, 1.0), [(67.5, 5.5), (22.5, 3.0), (-45, 2.5)], dict(tom=0.2)),
        (3, (0.0, -0.5), [(67.5, 4.5), (45, 3.0), (-22.5, 2.5)], dict(tom=-0.3)),
        (0, (-1.0, 0.0), CURTA, dict(tom=-0.6, ponta=None)),
        (0, (1.0, 0.5), [(90, 4.0), (67.5, 3.5)], {}),
    ])
    diagonal(m, "d0", 7, [(1, 11.0, 10.0, 5.0, 0.2, False), (1, 7.0, 10.5, 5.0, -0.4, False),
                          (-1, 5.0, 3.5, 0.5, -0.6, False)])
    diagonal(m, "d1", 10, [(1, 12.0, 8.0, 3.0, 0.0, False), (1, 6.5, 9.0, 4.5, 0, True),
                           (-1, 6.0, 4.0, 1.0, -0.3, False)])
    miolo(m, "m0", 90, [(-2.5, 6.0, -0.4, False), (0.5, 10.5, 0.2, False), (3.0, 8.0, 0.0, False),
                        (-4.5, 4.0, 0.0, True)], (0.3, 0.6))
    miolo(m, "m1", 22.5, [(-3.0, 5.0, -0.5, False), (0.5, 8.0, 0.0, False), (3.0, 6.0, -0.3, False)], (0, 0.3))
    miolo(m, "m2", 157.5, [(-3.0, 7.0, 0.2, False), (1.0, 6.0, -0.2, False), (3.0, 4.0, -0.6, False)], (-0.6, 0.6))


def espigas(m):
    _laminas(m, [
        (0, (-1.5, 0.0), ARCO_MEDIO, dict(tom=-0.4)),
        (1, (0.5, -1.5), ARCO_LONGO, dict(tom=0.2)),
        (1, (-0.5, 1.5), CURTA, dict(tom=-0.6, ponta=None)),
        (2, (1.0, 0.5), ARCO_MEDIO, {}),
        (3, (0.0, 0.5), ARCO_LONGO, dict(tom=-0.2)),
        (3, (0.5, -2.0), DOBRADA, dict(seca=True)),
    ])
    diagonal(m, "d0", 3, [(1, 8.0, 8.5, 4.5, 0.0, False), (-1, 12.0, 6.0, 1.5, 0.3, False)])
    diagonal(m, "d1", 13, [(1, 9.0, 7.0, 4.0, -0.3, False), (-1, 6.0, 8.0, 3.5, 0, True)])
    miolo(m, "m0", 0, [(-4.0, 7.0, -0.3, False), (-1.0, 11.0, 0.3, False), (2.0, 8.0, 0.0, False),
                       (4.0, 5.0, -0.5, False)], (0, 0.5))
    miolo(m, "m1", 67.5, [(-3.5, 6.0, 0, False), (0.0, 9.5, -0.3, False), (3.0, 7.0, 0.2, False)], (0.5, 0))
    miolo(m, "m2", 135, [(-3.0, 5.0, -0.5, True), (-0.5, 8.0, 0.2, False), (3.0, 6.0, -0.2, False)], (-0.5, -0.5))
    espiga(m, "e0", -1.0, -0.75, 24.0, ("z", 0), 1)
    espiga(m, "e1", 1.25, 0.25, 20.0, ("z", -22.5), 2)
    espiga(m, "e2", -0.25, 1.25, 18.5, ("x", 22.5), 3)


FORMAS = (baixa_a, baixa_b, alta, tombada_leste, tombada_sul, espigas)


def model(m, face, variant):
    FORMAS[variant](m)
