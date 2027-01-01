"""Alga acesa (Vau): planta submersa que sobe do leito até quase a superfície, com vesículas que brilham verde-água.

Ideia: um talo ondulado com fitas compridas e escuras, e poucas bolhas acesas presas nele. De dia vale pelo desenho
das fitas; de noite o leito fica com pontos de luz calmos.

Só acendem as vesículas e a ponta (o botão do topo e os dois brotos novos). A folha não acende.

A emenda. O talo principal sai de y = 0 e chega a y = 16 sempre no mesmo lugar (TALO), em qualquer parte e variante;
o balanço dele fica entre as bordas. As fitas nascem no talo e podem passar por cima do bloco vizinho: é o que esconde
a emenda. `top` para abaixo de y = 14 (a lâmina da água fica em 14,2) e abre as fitas quase deitadas: vistas da
margem, são uma estrela escura com o botão aceso no meio.

Como é feita (o modelo só gira num eixo): fitas nos quatro eixos em trechos inclinados; nas diagonais, uma chapa em
pé com a fita desenhada ondulando.
"""
import math

import numpy as np

from forge.block.blocks import _plantas_agua as P
from forge.block.blocks import _vau as V
from forge.core import Paint

META = dict(name="Alga Acesa", name_en="Glowing Waterweed", kind="pillar", variants=3, collision=False,
            waterlog=True, light_parts={"single": 8, "base": 7, "top": 8}, sound="grass", k=2, texture=256,
            quantize="lab", max_colors=32,
            desc="Alga de fitas escuras com pequenas bolhas que brilham no fundo do rio.")

# a folha é escura e fria; a nervura, um degrau acima
ALGA = [(15, 42, 40), (22, 57, 49), V.LEAF[1], (40, 88, 63), (56, 108, 72)]
TALO_COR = [(20, 38, 30), (30, 52, 38), (44, 70, 46), V.STEM[2]]
TALO = (-0.75, 0.5)                                    # x, z do talo principal nas bordas do bloco
LEVE = {0: ("z", -22.5), 1: ("x", 22.5), 2: ("z", 22.5)}   # para que lado o talo balança em cada variante


# ============================================================================ peças

def caminho(variant, y):
    """(x, z) do talo principal na altura y: reto, vai para um lado, volta, reto."""
    eixo, ang = LEVE[variant]
    s = math.tan(math.radians(ang))
    y1, h = 4.0, 4.16
    d = 0.0 if y <= y1 else (y - y1) * s if y <= y1 + h else (y1 + 2 * h - y) * s if y <= y1 + 2 * h else 0.0
    # rot +22,5 em z leva o alto para -x; em x, para +z
    return (TALO[0] - d, TALO[1]) if eixo == "z" else (TALO[0], TALO[1] + d)


def _talo_paint(c):
    y = np.asarray(c["wy"], float)
    nos = np.mod(y + 0.5, 4.0) < 0.75                  # os nós, de onde saem as folhas
    return Paint(rgb=P.tons(TALO_COR, np.where(nos, 2.6, 1.4) + (0.4 if abs(c["n"][2]) > 0.5 else 0.0)))


_talo_paint._face = True


def talo(m, variant, ate=16.0):
    """Talo em quatro trechos; `ate` corta no alto."""
    eixo, ang = LEVE[variant]
    x, z = TALO
    L = 4.5
    trechos = [((x, 0.0, z), 4.0, 0.0), ((x, 4.0, z), L, ang),
               ((*caminho(variant, 8.16)[:1], 8.16, caminho(variant, 8.16)[1]), L, -ang), ((x, 12.0, z), 4.0, 0.0)]
    for i, ((px, py, pz), comp, a) in enumerate(trechos):
        if py >= ate - 0.5:
            break
        comp = min(comp, P.meio(ate - py))
        kw = dict(pivot=(px, py, pz), rot=(a, 0, 0) if eixo == "x" else (0, 0, a)) if a else {}
        m.box("root", f"talo{i}", (px - 0.5, py, pz - 0.5), (px + 0.5, py + comp, pz + 0.5), _talo_paint,
              tags=("noshade",), inflate=-0.02 * i, **kw)


def _onda(comp, fase, larga=1.0):
    """Centro e meia largura da fita em s px do pé: ondula e afina na ponta."""
    def f(s):
        t = np.clip(s / comp, 0, 1)
        centro = 0.95 * np.sin(s * 2 * math.pi / 11.0 + fase) * np.clip(s / 3.0, 0, 1)
        meia = larga * np.where(t < 0.08, 0.55, np.where(t < 0.66, 1.15, np.where(t < 0.88, 0.85, 0.4)))
        return centro, meia, t
    return f


def _cor_folha(t, dentro, meia, tom, novo=False):
    i = np.where(t < 0.2, 0.8, np.where(t < 0.62, 1.8, 2.6)) + tom
    i = i + np.where(np.abs(dentro) < 0.28, 1.0, 0.0)              # a nervura
    return P.tons([V.AQUA[0], (32, 112, 102), V.AQUA[1], (70, 170, 150), V.AQUA[2]] if novo else ALGA, i)


def fita_eixo(m, nome, passo, y, variant, trechos, fase=0.0, tom=0.0, larga=1.0, novo=False, tags=("noshade",)):
    """Fita num dos quatro eixos (passo 0, 4, 8, 12), saindo do talo na altura y."""
    comp = sum(c for _, c in trechos)
    onda = _onda(comp, fase, larga)
    pe = caminho(variant, y)

    def pintura(t, s, a, c):
        centro, meia, _ = onda(s)
        d = a - centro
        return _cor_folha(t, d, meia, tom, novo), (np.abs(d) <= meia).astype(float)
    P.fita(m, nome, passo, pe, trechos, pintura, largura=5.0, grossura=0.0, y=y, tags=tags, folga=0.5)
    # a mesma fita numa chapa em pé no plano do arco: sem ela, de lado a fita deitada vira um arame
    rho, alto = [0.0], [0.0]
    for e, c in trechos:
        for _ in range(12):
            rho.append(rho[-1] + math.cos(math.radians(e)) * c / 12)
            alto.append(alto[-1] + math.sin(math.radians(e)) * c / 12)
    rho, alto = np.array(rho), np.array(alto)
    s = np.linspace(0, comp, len(rho))
    centro, meia, _ = onda(s)
    nx, ny = -np.gradient(alto), np.gradient(rho)                  # a normal do arco, no plano dele
    n = np.hypot(nx, ny)
    xs, ys = rho + nx / n * centro * 0.7, alto + ny / n * centro * 0.7
    y0 = max(0.0, math.floor(y - 1.5))
    w, h = 2 * math.ceil(xs.max() + 1.5), math.ceil(ys.max() + (y - y0) + 2)
    tela = P.Tela(m.k, w, h)

    def cores(tt, lado):
        return _cor_folha(tt, np.where(lado > 0, 0.0, 1.0), None, tom, novo)
    tela.linha(xs, ys + (y - y0), lambda tt: np.interp(tt * comp, s, meia) * 0.75, cores)
    fx, fz = {0: (0.07, 0.0), 8: (-0.09, 0.0), 4: (0.0, 0.11), 12: (0.0, -0.13)}[passo % 16]    # cada uma no seu plano
    if nome.startswith("r"):                                      # as da roseta dividem o rumo com as grandes
        fx, fz = fx * 3, fz * 3
    P.chapa(m, f"{nome}_r", tela, pe[0] + fx, pe[1] + fz, (4 - passo) * 22.5, y0=y0, tags=tags)


def fita_diagonal(m, nome, rumo, y, variant, longe, sobe, fase=0.0, tom=0.0, larga=0.85):
    """Fita numa chapa em pé no rumo `rumo` (passos de 22,5), do talo para fora, subindo `sobe` px."""
    w = 2 * math.ceil(longe * 1.35 + 2)
    h = math.ceil(sobe + 3)
    y0 = max(0.0, math.floor(y - 1.5))
    tela = P.Tela(m.k, w, h)
    t = np.linspace(0, 1, 90)
    longe *= 1.35
    xs = longe * t ** 0.85 + 0.8 * np.sin(t * 5.5 + fase) * np.clip(t * 4, 0, 1)
    ys = (y - y0) + sobe * (0.35 * t + 0.65 * t ** 1.6) + 0.5 * np.sin(t * 9 + fase) * t

    def meia(tt):
        return larga * np.where(tt < 0.08, 0.5, np.where(tt < 0.66, 1.05, np.where(tt < 0.88, 0.75, 0.3)))

    def cores(tt, lado):
        return _cor_folha(tt, np.where(lado > 0, 0.0, 1.0), None, tom)
    tela.linha(xs, ys, meia, cores)
    x, z = caminho(variant, y)
    P.chapa(m, nome, tela, x, z, (4 - rumo) * 22.5, y0=y0)


def vesicula(m, nome, y, rumo, variant, tam=1.0, longe=0.9):
    """Bolha acesa colada no talo (rumo em passos de 22,5, no relógio a partir do norte)."""
    x, z = caminho(variant, y)
    a = math.radians(rumo * 22.5)
    x += math.sin(a) * longe
    z += -math.cos(a) * longe
    x, z = round(x * 4) / 4, round(z * 4) / 4

    def paint(c):
        Y = np.asarray(c["Y"], float)
        i = np.where(Y > y + tam * 0.25, 2.0, 1.0)
        if c["n"][1] > 0.5:
            i = np.full(Y.shape, 3.0)
        elif c["n"][1] < -0.5:
            i = np.full(Y.shape, 1.0)
        else:                                                   # um texel de reflexo no canto de cima
            U = np.asarray(c["X" if abs(c["n"][2]) > 0.5 else "Z"], float)
            i = np.where((Y > y + tam * 0.5 - 0.5) & (U < (x if abs(c["n"][2]) > 0.5 else z)), 3.0, i)
        return Paint(rgb=P.tons(V.AQUA, i))
    paint._face = True
    r = tam / 2
    m.box("root", nome, (x - r, y - r, z - r), (x + r, y + r, z + r), paint, tags=("light:13", "noshade"))
    m.box("root", f"{nome}_p", (x - r + 0.5 * (tam > 1), y + r, z - r), (x - r + 0.5 * (tam > 1) + 0.5, y + r + 0.5, z - r + 0.5),
          paint, tags=("light:13", "noshade"))


def botao(m, y, variant):
    """A ponta: uma bolha em gota sobre o talo e dois brotos novos, finos, que saem dela."""
    x, z = caminho(variant, y)

    def paint(c):
        t = np.clip((np.asarray(c["Y"], float) - y) / 3.0, 0, 1)
        i = np.where(t < 0.3, 1.2, np.where(t < 0.7, 2.0, 3.0))
        if c["n"][1] > 0.5:
            i = i + 0.6
        return Paint(rgb=P.tons(V.AQUA, i))
    paint._face = True
    tags = ("light:12", "noshade")
    m.box("root", "bojo", (x - 0.75, y, z - 0.75), (x + 0.75, y + 1.5, z + 0.75), paint, tags=tags)
    m.box("root", "gota", (x - 0.5, y + 1.5, z - 0.5), (x + 0.5, y + 2.5, z + 0.5), paint, tags=tags)
    m.box("root", "bico", (x, y + 2.5, z - 0.5), (x + 0.5, y + 3.0, z), paint, tags=tags)
    giro = (0, 4, 12)[variant]
    for i, (passo, f) in enumerate((((giro + 4) % 16, 0.4), ((giro + 12) % 16, 2.2))):
        pe = (x, z)
        comp = 4.0 - i
        onda = _onda(comp, f, 0.55)

        def pintura(t, s, a, c, onda=onda):
            centro, meia, _ = onda(s)
            d = a - centro * 0.5
            return _cor_folha(t, d, meia, 0.6, True), (np.abs(d) <= meia).astype(float)
        P.fita(m, f"broto{i}_", passo, pe, [(67.5, comp * 0.5), (45, comp * 0.5)], pintura, largura=3.0, grossura=0.0,
               y=y + 0.5, rho=0.5, tags=("light:10", "noshade"))


# ============================================================================ partes
# rumos em passos de 22,5 (0 norte, 4 leste). A corrente do rio puxa para o leste: as fitas de lá são mais compridas.

ALTA = [(67.5, 7.0), (45, 5.0), (67.5, 4.0), (45, 2.5)]
CAIDA = [(45, 5.0), (67.5, 5.0), (45, 3.0), (22.5, 4.0)]
CURTA = [(45, 4.0), (67.5, 4.5), (45, 2.5)]
RENTE = [(45, 4.0), (22.5, 5.0), (0, 4.5)]


def meio_do_rio(m, variant):
    talo(m, variant)
    if variant == 0:
        fita_eixo(m, "f0_", 4, 1.5, variant, ALTA, 0.0, 0.2)
        fita_eixo(m, "f1_", 12, 6.5, variant, CURTA, 2.0, -0.3)
        fita_diagonal(m, "d0", 9, 4.0, variant, 5.5, 9.0, 1.0)
        fita_diagonal(m, "d1", 2, 9.0, variant, 6.0, 7.5, 3.0, 0.3)
        fita_eixo(m, "f2_", 0, 11.0, variant, CURTA, 4.0, 0.1)
        bolhas = [(5.5, 6, 1.0), (7.0, 5, 1.0), (13.0, 13, 1.5)]
    elif variant == 1:
        fita_eixo(m, "f0_", 8, 3.0, variant, ALTA, 1.5, -0.1)
        fita_eixo(m, "f1_", 4, 8.5, variant, CAIDA, 3.5, 0.3)
        fita_diagonal(m, "d0", 14, 0.5, variant, 5.0, 10.0, 0.5, -0.3)
        fita_diagonal(m, "d1", 6, 6.0, variant, 6.5, 8.0, 2.5)
        fita_eixo(m, "f2_", 12, 11.5, variant, CURTA, 5.0, 0.2)
        bolhas = [(3.5, 12, 1.5), (10.0, 2, 1.0), (11.5, 1, 1.0)]
    else:
        fita_eixo(m, "f0_", 12, 2.0, variant, CURTA, 2.6, -0.2)
        fita_eixo(m, "f1_", 0, 5.0, variant, ALTA, 0.8, 0.0)
        fita_eixo(m, "f2_", 4, 9.5, variant, CAIDA, 4.5, 0.4)
        fita_diagonal(m, "d0", 5, 1.0, variant, 5.0, 8.0, 2.0)
        fita_diagonal(m, "d1", 11, 11.0, variant, 5.5, 6.5, 4.0, -0.2)
        bolhas = [(8.0, 8, 1.0), (9.5, 9, 1.0), (2.5, 2, 1.0)]
    for i, (y, rumo, tam) in enumerate(bolhas):
        vesicula(m, f"b{i}", y, rumo, variant, tam, 0.5 + tam / 2 - 0.1)


def roseta(m, variant, part):
    """O pé no leito: fitas curtas e escuras que se deitam em volta."""
    lados = {0: ((0, 1.0), (12, 3.0), (8, 0.2)), 1: ((4, 2.0), (12, 0.5), (0, 4.0)), 2: ((8, 1.5), (4, 3.6), (12, 2.4))}
    for i, (passo, fase) in enumerate(lados[variant]):
        fita_eixo(m, f"r{i}_", passo, 0.0 + 0.04 * i, variant, [(45, 3.0), (22.5, 2.5 + i * 0.5)], fase, -0.9, 0.9)
    fita_diagonal(m, "rd", (6, 10, 14)[variant], 0.0, variant, 5.0, 3.5, 1.0, -0.8)


def topo_do_rio(m, variant):
    talo(m, variant, 9.0)
    if variant == 0:
        fita_eixo(m, "f0_", 4, 4.0, variant, RENTE, 0.0, 0.3)
        fita_eixo(m, "f1_", 12, 6.0, variant, RENTE[:2], 2.4, 0.0)
        fita_eixo(m, "f2_", 8, 2.0, variant, CURTA, 4.0, -0.2)
        fita_diagonal(m, "d0", 2, 5.0, variant, 7.0, 5.0, 1.0, 0.2)
        fita_diagonal(m, "d1", 10, 1.0, variant, 6.0, 8.5, 3.0)
        bolhas = [(5.5, 6, 1.0), (3.25, 5, 1.0)]
    elif variant == 1:
        fita_eixo(m, "f0_", 0, 5.0, variant, RENTE, 1.4, 0.2)
        fita_eixo(m, "f1_", 8, 3.5, variant, RENTE, 3.3, 0.0)
        fita_eixo(m, "f2_", 4, 1.0, variant, CURTA, 5.1, -0.3)
        fita_diagonal(m, "d0", 13, 6.0, variant, 6.5, 4.5, 2.0, 0.3)
        fita_diagonal(m, "d1", 6, 2.0, variant, 6.0, 8.0, 4.0)
        bolhas = [(6.5, 10, 1.5)]
    else:
        fita_eixo(m, "f0_", 12, 4.5, variant, RENTE, 0.6, 0.1)
        fita_eixo(m, "f1_", 4, 6.5, variant, RENTE[:2], 2.9, 0.3)
        fita_eixo(m, "f2_", 0, 1.5, variant, CURTA, 4.4, -0.2)
        fita_diagonal(m, "d0", 7, 4.0, variant, 7.0, 6.0, 1.6)
        fita_diagonal(m, "d1", 14, 2.5, variant, 5.5, 7.0, 3.6, -0.2)
        bolhas = [(4.0, 2, 1.0), (7.0, 13, 1.0)]
    for i, (y, rumo, tam) in enumerate(bolhas):
        vesicula(m, f"b{i}", y, rumo, variant, tam, 0.5 + tam / 2 - 0.1)
    botao(m, 9.0, variant)


def sozinha(m, variant):
    """Um pé só no leito: a roseta, um talo curto com o botão e duas fitas compridas que sobem."""
    talo(m, variant, 8.0)
    roseta(m, variant, "single")
    if variant == 0:
        fita_eixo(m, "f0_", 4, 2.0, variant, ALTA, 0.0, 0.2)
        fita_eixo(m, "f1_", 12, 2.5, variant, [(22.5, 3.5), (45, 2.5)], 2.4, -0.1)     # a baixa, esparramada
        fita_diagonal(m, "d0", 2, 5.0, variant, 2.5, 10.0, 1.0, 0.2)                   # a do meio, quase a prumo
        bolhas = [(4.75, 7, 1.0), (2.75, 9, 1.0)]
    elif variant == 1:
        fita_eixo(m, "f0_", 8, 3.0, variant, ALTA, 1.4, 0.1)
        fita_eixo(m, "f1_", 0, 1.5, variant, CURTA, 3.3, -0.2)
        fita_diagonal(m, "d0", 5, 4.0, variant, 6.0, 7.0, 2.0)
        bolhas = [(5.0, 13, 1.5)]
    else:
        fita_eixo(m, "f0_", 12, 2.5, variant, ALTA, 0.6, 0.2)
        fita_eixo(m, "f1_", 4, 3.5, variant, RENTE, 2.9, 0.0)
        fita_diagonal(m, "d0", 11, 1.0, variant, 3.5, 5.0, 1.6)
        bolhas = [(5.5, 10, 1.0), (2.5, 3, 1.0)]
    for i, (y, rumo, tam) in enumerate(bolhas):
        vesicula(m, f"b{i}", y, rumo, variant, tam, 0.5 + tam / 2 - 0.1)
    botao(m, 8.0, variant)


def model(m, part, variant):
    if part == "single":
        sozinha(m, variant)
    elif part == "top":
        topo_do_rio(m, variant)
    else:
        meio_do_rio(m, variant)
        if part == "base":
            roseta(m, variant, part)
