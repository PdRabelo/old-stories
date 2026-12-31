"""Os símbolos da interface: uma cor só (a máscara é branca e o jogo tinge), sem item, arma nem classe. Ícone colorido na tela é
sempre um item ou uma skill de verdade; o que é da interface é símbolo."""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.pixel.core import Canvas, Mask

from .pintura import Peca


def _astro(c, p, r, k=0.62):
    """Estrela de quatro pontas de lado côncavo."""
    return Mask((np.abs(c.X - p[0]) / r) ** k + (np.abs(c.Y - p[1]) / r) ** k <= 1)


def _roda(c, pts, g, centro):
    a = np.radians(g)
    return [(centro[0] + (x - centro[0]) * np.cos(a) - (y - centro[1]) * np.sin(a),
             centro[1] + (x - centro[0]) * np.sin(a) + (y - centro[1]) * np.cos(a)) for x, y in pts]


# a palma aberta: à mão, porque dedo feito por conta gruda no vizinho
MAO = """
.........##...........
.....##..##..##.......
....####.##.####......
....####.##.####......
....####.##.####..#...
....####.##.####.###..
....####.##.####.###..
....####.##.####.###..
....####.##.####.###..
....####.##.####.###..
....############.###..
##..################..
####.###############..
#####.##############..
.####.##############..
..#################...
..#################...
...################...
....##############....
.....############.....
......##########......
......##########......
......##########......
"""
MAO_PEQUENA = """
......##.......
...##.##.##....
...##.##.##....
...##.##.##.##.
...##.##.##.##.
...##.##.##.##.
...##.##.##.##.
...########.##.
##.###########.
###.##########.
.###.#########.
..############.
...##########..
....########...
.....######....
.....######....
"""


def fitas():
    c, out = Canvas(26), {}
    out["personagem"] = c.ellipse((12.5, 7.6), (4.9, 5.6)) | (c.ellipse((12.5, 24.6), (10.6, 9.6)) & c.rect(0, 0, 25, 23)) - c.ellipse((12.5, 12.4), (4.2, 3.2))
    out["skills"] = _astro(c, (11, 14), 11.4, 0.68) | _astro(c, (22, 5), 3.4, 0.66) | _astro(c, (4, 4), 3.4, 0.66) | _astro(c, (21, 22), 2.2, 0.8)
    base = c.rect(1, 5, 24, 21) - c.at((1, 5), (24, 5), (1, 21), (24, 21))
    # tampas de tecla recortadas do corpo: três fileiras e a barra de espaço
    teclas = c.empty()
    for y, xs in ((7, (3, 7, 11, 15, 19)), (11, (4, 8, 12, 16, 20))):
        for x in xs:
            teclas = teclas | c.rect(x, y, x + 2, y + 2)
    teclas = teclas | c.rect(3, 15, 5, 18) | c.rect(7, 15, 18, 18) | c.rect(20, 15, 22, 18)
    out["teclas"] = base - teclas
    # a pena: a lâmina curva, os dentes, a haste e a linha escrita
    pena = c.poly([(24, 1), (23.6, 6), (21, 11), (16.6, 15.6), (10.6, 18.4), (8.4, 17.4), (8.8, 13), (12, 8), (17, 3.6)])
    pena = pena - c.path([(9.2, 17.6), (14.5, 11), (21.4, 4)], 0.3) - c.poly([(19.6, 13.4), (16, 11.6), (18.6, 14.8)]) - c.poly([(15.4, 17.2), (12.6, 14.4), (13.4, 18.4)])
    out["diario"] = pena | c.path([(9.4, 16.8), (5.6, 20.8), (3.6, 23)], 0.75) | c.rect(8, 23, 23, 23) | c.rect(11, 20, 23, 20)
    cabo = c.capsule((8.6, 10.4), (21.4, 23), 1.75)
    cabeca = c.poly(_roda(c, [(2.6, 4.4), (16.6, 4.4), (16.6, 11.8), (2.6, 11.8)], -43, (9.6, 8.1)))
    bico = c.poly(_roda(c, [(16.4, 5.2), (19.4, 6.4), (19.4, 9.8), (16.4, 11.0)], -43, (9.6, 8.1)))
    out["oficios"] = (cabo - cabeca.grow()) | cabeca | bico
    bolsa = c.poly([(5, 10), (7, 6), (18, 6), (21, 10), (21, 22), (5, 22)])
    alca = c.rect(10, 2, 16, 8) - c.rect(12, 4, 14, 7)
    out["bag"] = (bolsa | alca | c.rect(3, 12, 5, 20) | c.rect(21, 12, 23, 20)) - c.rect(8, 13, 18, 14) - c.rect(12, 16, 14, 19)
    mapa = c.poly([(1.5, 5), (8.6, 2), (8.6, 20.6), (1.5, 23.6)]) | c.poly([(9.5, 2), (16.6, 5), (16.6, 23.6), (9.5, 20.6)]) | \
        c.poly([(17.5, 5), (24.6, 2), (24.6, 20.6), (17.5, 23.6)])
    trilha = c.at((4, 18), (5, 18), (6, 16), (7, 15), (10, 14), (11, 13), (12, 13), (14, 12), (15, 11))
    x = c.path([(19, 7), (23, 11)], 0.6) | c.path([(23, 7), (19, 11)], 0.6)
    out["mapa"] = mapa - trilha - x
    return out


def lugares():
    """O que cabe no lugar vazio. As mãos são mãos, e não uma espada: o Mago também tem duas."""
    c, out = Canvas(28), {}
    elmo = (c.ellipse((13.5, 12.5), (9.6, 10.4)) & c.rect(0, 0, 27, 14)) | c.rect(4, 14, 23, 23)
    out["cabeca"] = elmo - c.rect(8, 13, 12, 16) - c.rect(15, 13, 19, 16) - c.rect(13, 13, 14, 23) - c.poly([(3, 24.5), (3, 20), (7.5, 24.5)]) - c.poly([(24.5, 24.5), (24.5, 20), (20, 24.5)])
    peito = c.poly([(4, 4.5), (9.5, 3), (11, 6.4), (16, 6.4), (17.5, 3), (23, 4.5), (25.6, 10.6), (21.4, 13), (21, 24.5), (6, 24.5), (5.6, 13), (1.4, 10.6)])
    out["peito"] = peito - c.rect(13, 10, 14, 24) - c.at((9, 13), (10, 14), (11, 14), (12, 13), (15, 13), (16, 14), (17, 14), (18, 13))
    out["pernas"] = c.poly([(6, 3), (21.5, 3), (23, 25), (15.8, 25), (14.4, 11), (13.1, 11), (11.7, 25), (4.5, 25)]) - c.rect(6, 6, 21, 6) - c.rect(5, 16, 10, 16) - c.rect(17, 16, 22, 16)
    bota = c.poly([(3.5, 5), (10.6, 5), (10.6, 17), (12.6, 19.6), (12.6, 23.5), (2.5, 23.5), (2.5, 17)]) - c.rect(3, 8, 10, 8) - c.rect(2, 21, 12, 21)
    out["pes"] = bota | bota.flip_x()
    corrente = Mask(np.abs(np.hypot((c.X - 13.5) / 9.4, (c.Y - 5.0) / 11.2) - 1) < 0.075) & c.rect(0, 4, 27, 27)
    out["amuleto"] = (corrente - Mask(((c.X.astype(int) + c.Y.astype(int)) % 4 == 0) & (c.Y < 13))) | c.ellipse((13.5, 20), 4.6) - c.ellipse((13.5, 20), 2.4) | c.ellipse((13.5, 20), 1.0)
    aro = c.ellipse((13.5, 17.6), 8.2) - c.ellipse((13.5, 17.6), 5.6)
    pedra = c.poly([(13.5, 1.6), (18.6, 5.2), (13.5, 10.4), (8.4, 5.2)])
    out["anel"] = (aro - pedra.grow()) | pedra - c.path([(10, 5), (17, 5)], 0.3)
    m = c.stencil(MAO, origin=(3, 2))
    out["mao_direita"], out["mao_esquerda"] = m, m.flip_x()
    out["picareta"] = c.capsule((6, 23), (18.5, 9.5), 1.4) | (Mask(np.abs(np.hypot(c.X - 8.6, c.Y - 19.4) - 16.2) < 1.7) & c.poly([(8, -3), (30, -3), (30, 19), (15, 12)]))
    lam = (c.ellipse((13, 11), 10) - c.ellipse((10.4, 13.2), 9.4)) & c.poly([(0, 0), (28, 0), (28, 20), (20, 20), (4, 6)])
    out["foice"] = lam | (c.capsule((20.6, 18.4), (14.6, 25.4), 1.7) - lam.grow())
    cab = c.poly(_roda(c, [(9.4, 4.4), (24.4, 4.4), (24.4, 12.4), (9.4, 12.4)], 45, (17, 8.4)))
    out["martelo"] = (c.capsule((16, 9.6), (4.6, 23.6), 1.5) - cab.grow()) | cab
    out["vara"] = c.capsule((4, 24.5), (21, 3), 0.85) | c.path([(21, 3), (23.4, 5), (24, 16)], 0.4) | c.path([(24, 16), (24, 20), (21.6, 21.4), (20.4, 19)], 0.6) | c.ellipse((8.4, 19.8), 2.1)
    return out


def luta():
    c, out = Canvas(20), {}
    escudo = c.poly([(1.5, 2), (9.5, 0.6), (17.5, 2), (17.5, 9), (14.8, 14.4), (9.5, 18.8), (4.2, 14.4), (1.5, 9)])
    out["guarda"] = escudo - (escudo - escudo.edge()) | (escudo - escudo.grow()) | _dentro(escudo, 2)
    racha = c.path([(10.4, 0), (8.4, 4.4), (11.2, 8.2), (8.2, 12.2), (10.2, 19)], 0.95)
    a = _dentro(escudo, 0) - racha
    out["aberto"] = a
    risco = (c.ellipse((2, 2), 16.6) - c.ellipse((-0.6, -0.6), 17.2)) & c.rect(0, 0, 19, 19)
    out["golpe"] = risco | _astro(c, (6, 6), 5.4, 0.7)
    out["esquiva"] = c.path([(2, 4), (7, 9.5), (2, 15)], 1.1) | c.path([(8, 4), (13, 9.5), (8, 15)], 1.1) | c.path([(14, 4), (18, 9.5), (14, 15)], 0.7)
    out["usar"] = c.stencil(MAO_PEQUENA, origin=(2, 2))
    out["pular"] = c.poly([(9.5, 1), (16.5, 8.4), (12, 8.4), (12, 14), (7, 14), (7, 8.4), (2.5, 8.4)]) | c.rect(3, 17, 16, 18)
    return out


def _dentro(m, n):
    """A máscara encolhida `n` pixels."""
    for _ in range(n):
        m = m - m.edge()
    return m


def miudos():
    c, out = Canvas(13), {}
    out["fechar"] = c.path([(2, 2), (10, 10)], 0.95) | c.path([(10, 2), (2, 10)], 0.95)
    out["direita"] = c.poly([(3, 1), (10.5, 6), (3, 11.5)])
    out["esquerda"] = out["direita"].flip_x().shift(-1, 0)
    out["cima"] = c.poly([(6, 2.2), (11.6, 10), (0.4, 10)])
    out["baixo"] = c.poly([(0.4, 2.5), (11.6, 2.5), (6, 10.2)])
    out["cadeado"] = c.rect(2, 6, 10, 11) - c.at((6, 8), (6, 9)) | (c.ellipse((6, 5), 3.6) - c.ellipse((6, 5), 2.2)) & c.rect(0, 0, 12, 6)
    out["mais"] = c.rect(5, 2, 6, 9) | c.rect(2, 5, 9, 6)
    out["menos"] = c.rect(2, 5, 9, 6)
    out["arrumar"] = c.rect(1, 2, 11, 3) | c.rect(1, 6, 8, 7) | c.rect(1, 10, 5, 11)
    volta = (c.ellipse((6, 6), 5.2) - c.ellipse((6, 6), 3.6)) - c.poly([(6, 6), (13, 6.4), (13, -1), (7.4, -1)])
    out["girar"] = volta | c.poly([(6.6, -1), (11.2, 2.2), (6.6, 5)])
    out["busca"] = c.ellipse((5, 5), 4.4) - c.ellipse((5, 5), 2.8) | c.capsule((8.4, 8.4), (11, 11), 0.9)
    out["visto"] = c.path([(1.6, 6.4), (4.6, 9.8), (10.8, 2)], 0.95)
    out["alvo"] = c.ellipse((6, 6), 5.4) - c.ellipse((6, 6), 4.0) | c.rect(5, 5, 7, 7)
    return out


def mouse():
    """O botão do mouse aceso, para escrever a tecla."""
    c, out = Canvas(19), {}
    corpo = (c.ellipse((7, 7), 6.6) & c.rect(0, 0, 14, 7)) | c.rect(1, 7, 13, 11) | (c.ellipse((7, 11), 6.6) & c.rect(0, 11, 14, 18))
    linha = corpo.edge() | (corpo & (c.rect(0, 8, 14, 8) | c.rect(7, 0, 7, 8)))
    esq, dir_ = corpo & c.rect(0, 0, 6, 7), corpo & c.rect(8, 0, 14, 7)
    out["esquerdo"], out["direito"], out["roda"] = linha | esq, linha | dir_, linha | c.rect(6, 3, 8, 7)
    out["lado1"], out["lado2"] = linha | c.rect(0, 12, 3, 15), linha | c.rect(0, 8, 3, 11)
    return out


GRUPOS = {"fita": fitas, "lugar": lugares, "luta": luta, "miudo": miudos, "mouse": mouse}


def pecas():
    """nome -> peça, com o grupo na frente ("fita_diario"). A tela é cortada na largura do desenho; a altura fica a do grupo."""
    out = {}
    for g, f in GRUPOS.items():
        for n, m in f().items():
            a = np.zeros((*m.a.shape, 4), np.uint8)
            a[m.a] = 255
            out[f"{g}_{n}"] = Peca(Image.fromarray(a, "RGBA"))
    return out


def tinge(im, cor, alfa=255):
    a = np.asarray(im).copy()
    a[..., :3] = cor
    a[..., 3] = (a[..., 3].astype(int) * alfa // 255).astype(np.uint8)
    return Image.fromarray(a, "RGBA")
