"""Ícones a tinta dos cartazes. Arte 32x29, desenhada 2x (64x58 px de cartaz, a mesma caixa do retrato).
Todos saem na tinta sépia dos retratos (pedido do usuário). Cada função desenha em cores ou direto nos tons
DARK/MID/LIGHT/PALE; tinta() converte pelo brilho."""
from PIL import Image, ImageDraw

K = (43, 28, 20, 255)
W, H = 32, 29
EYE = (255, 250, 230, 255)  # olho aceso: fica claro e cheio na tinta
# desenho direto na tinta: cada um cai num tom de tinta() (escuro, medio, claro, papel com reticula)
DARK, MID, LIGHT, PALE = (60, 40, 24, 255), (100, 74, 50, 255), (150, 120, 84, 255), (230, 214, 180, 255)
# rampas: escuro, medio, claro
SEPIA = [(84, 55, 34, 255), (130, 95, 60, 255), (178, 145, 100, 255)]
BONE = [(160, 134, 98, 255), (206, 186, 146, 255), (238, 224, 188, 255)]
RED = [(92, 18, 12, 255), (134, 32, 22, 255), (180, 64, 44, 255)]
GREEN = [(36, 62, 40, 255), (62, 96, 54, 255), (108, 138, 76, 255)]
BLUE = [(36, 52, 80, 255), (62, 88, 122, 255), (118, 146, 170, 255)]
KRAFT = [(122, 86, 50, 255), (164, 122, 74, 255), (196, 156, 102, 255)]
STEEL = [(86, 86, 92, 255), (136, 138, 144, 255), (192, 194, 196, 255)]
GOLD = [(134, 92, 24, 255), (184, 134, 40, 255), (226, 184, 82, 255)]


def new():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def outline(im):
    out = im.copy()
    for y in range(H):
        for x in range(W):
            if im.getpixel((x, y))[3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                X, Y = x + dx, y + dy
                if 0 <= X < W and 0 <= Y < H and im.getpixel((X, Y))[3]:
                    out.putpixel((x, y), K)
                    break
    return out


def outline_fora(im):
    """contorno só no que ainda não tem: para desenho feito pixel a pixel, que já traz o seu (só a foice ganha)."""
    out = im.copy()
    for y in range(H):
        for x in range(18, W):
            if not im.getpixel((x, y))[3] and any(
                    18 <= x + dx < W and 0 <= y + dy < H and im.getpixel((x + dx, y + dy))[3]
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), K)
    return out


def caveira():
    im, d = new()
    for a, b in (((3, 21), (28, 27)), ((28, 21), (3, 27))):
        d.line([a, b], fill=BONE[1], width=3)
        for x, y in (a, b):
            d.ellipse([x - 2, y - 2, x + 1, y + 1], fill=BONE[1])
    d.ellipse([7, 1, 24, 18], fill=BONE[1])
    d.rectangle([11, 15, 20, 22], fill=BONE[1])
    d.arc([9, 3, 22, 16], 180, 270, fill=BONE[2], width=2)
    for x in (10, 18):
        d.ellipse([x, 8, x + 4, 13], fill=K)
    d.polygon([(15, 14), (14, 17), (17, 17), (16, 14)], fill=K)
    for x in (13, 15, 17):
        d.line([x, 19, x, 22], fill=K)
    d.line([12, 19, 19, 19], fill=BONE[0])
    return outline(im)


def garras():
    im, d = new()
    for x, top, bot in ((8, 3, 24), (16, 1, 27), (24, 4, 23)):
        mx, my = x + 1, (top + bot) // 2
        d.polygon([(x + 6, top), (mx + 1, my), (x - 6, bot), (mx - 1, my - 1)], fill=RED[1])
        d.line([(x + 4, top + 3), (mx - 1, my), (x - 4, bot - 3)], fill=RED[0])
    for x, y in ((4, 27), (27, 25), (21, 27), (29, 20)):
        d.rectangle([x, y, x + 1, y + 1], fill=RED[1])
    return outline(im)


def covil():
    im, d = new()
    d.polygon([(1, 27), (3, 15), (7, 12), (9, 5), (15, 2), (21, 4), (25, 11), (29, 14), (31, 27)], fill=SEPIA[1])
    for poly in ([(9, 5), (15, 2), (13, 8), (8, 11)], [(21, 4), (25, 11), (20, 9)], [(3, 15), (7, 12), (6, 21)]):
        d.polygon(poly, fill=SEPIA[2])
    d.polygon([(25, 11), (29, 14), (31, 27), (24, 27), (24, 17)], fill=SEPIA[0])
    d.polygon([(8, 27), (9, 17), (12, 12), (16, 10), (20, 12), (23, 17), (24, 27)], fill=K)
    for x, y in ((12, 19), (18, 19)):
        d.rectangle([x, y, x + 1, y + 1], fill=EYE)
    for x in (11, 15, 20):
        d.polygon([(x, 12), (x + 2, 12), (x + 1, 15)], fill=SEPIA[0])
    d.line([(4, 27), (9, 25)], fill=BONE[2], width=2)
    d.ellipse([2, 24, 5, 27], fill=BONE[1])
    return outline(im)


def pacote():
    """embrulho largo e baixo de papel pardo: barbante em cruz com pontas curtas (sem laço, que vira presente) e
    um rótulo de endereço."""
    im, d = new()
    d.polygon([(2, 12), (8, 6), (30, 6), (24, 12)], fill=PALE)             # topo
    d.polygon([(24, 12), (30, 6), (30, 20), (24, 26)], fill=MID)           # lado
    d.rectangle([2, 12, 24, 26], fill=LIGHT)                               # frente
    d.line([(2, 12), (24, 12), (24, 26)], fill=K)
    d.line([(24, 12), (30, 6)], fill=K)
    d.line([(9, 12), (9, 26)], fill=DARK, width=2)
    d.line([(9, 12), (15, 6)], fill=DARK, width=2)
    d.line([(2, 19), (24, 19)], fill=DARK, width=2)
    d.line([(24, 19), (30, 13)], fill=DARK, width=2)
    d.rectangle([8, 18, 11, 21], fill=K)                                   # nó e as duas pontas
    d.line([(11, 21), (13, 24)], fill=DARK)
    d.line([(8, 21), (6, 24)], fill=DARK)
    d.rectangle([14, 21, 22, 24], fill=PALE)                               # rótulo
    d.line([(15, 22), (20, 22)], fill=DARK)
    d.line([(15, 24), (18, 24)], fill=DARK)
    d.line([(14, 9), (21, 9)], fill=MID)                                   # dobra do papel no topo
    return outline(im)


def colheita():
    """feixe de trigo (três espigas separadas, amarradas), desenhado pixel a pixel, e a foice ao lado."""
    im, d = new()
    trigo = [
          "........k.........",
          ".......klk........",
          "..k....klk....k...",
          ".klk..kllmk..klk..",
          ".klk...klk...klk..",
          "kllmk.kllmk.kllmk.",
          ".klk...klk...klk..",
          "kllmk.kllmk.kllmk.",
          ".klk...klk...klk..",
          "kllmk..kmk..kllmk.",
          ".klk....m....klk..",
          "..km....m....mk...",
          "...m....m....m....",
          "...km...m...mk....",
          "....m...m...m.....",
          "....km..m..mk.....",
          ".....m..m..m......",
          ".....kmkmkmk......",
          "....kddddddddk....",
          "....kppppppppk....",
          "....kddddddddk....",
          ".....kmkmkmk......",
          ".....m..m..m......",
          "....mk..m..km.....",
          "....m...m...m.....",
          "...mk..km...km....",
          "...k...kk....k...."]
    tons = {"k": K, "d": DARK, "m": MID, "l": LIGHT, "p": PALE}
    for y, row in enumerate(trigo):
        for x, c in enumerate(row):
            if c in tons:
                im.putpixel((x, y + 1), tons[c])
    d.polygon([(25, 17), (30, 12), (31, 7), (28, 3), (22, 1), (20, 3), (25, 4), (27, 7), (27, 11), (24, 15)],
              fill=LIGHT)                                                     # lâmina
    d.line([(22, 3), (26, 4), (28, 7), (28, 11), (25, 15)], fill=PALE)
    d.line([(24, 18), (21, 27)], fill=DARK, width=3)                          # cabo
    d.line([(23, 15), (27, 18)], fill=K, width=2)                             # virola
    return outline_fora(im)


def minerio():
    """picareta de cabeça em arco no alto e, separada dela, uma pedra com cristais no canto."""
    im, d = new()
    d.line([(11, 7), (3, 26)], fill=DARK, width=3)                            # cabo
    d.polygon([(1, 10), (5, 5), (11, 2), (18, 3), (24, 6), (28, 11), (22, 9), (17, 7), (11, 7), (6, 8)],
              fill=LIGHT)                                                     # cabeça
    d.line([(3, 8), (7, 5), (11, 3), (18, 4), (23, 6), (26, 9)], fill=PALE)
    d.polygon([(9, 2), (14, 3), (13, 9), (8, 8)], fill=MID)                   # olho do cabo
    d.polygon([(14, 28), (17, 24), (23, 23), (29, 25), (31, 28)], fill=MID)   # pedra
    for pts in ([(17, 24), (18, 19), (21, 18), (22, 24)], [(23, 23), (26, 14), (29, 17), (28, 24)]):
        d.polygon(pts, fill=PALE)
        d.line(pts + [pts[0]], fill=K)
    d.line([(20, 20), (20, 23)], fill=MID)
    d.line([(27, 17), (25, 22)], fill=MID)
    return outline(im)


def mapa():
    im, d = new()
    d.polygon([(2, 5), (11, 2), (20, 5), (29, 2), (29, 23), (20, 26), (11, 23), (2, 26)], fill=BONE[1])
    d.polygon([(11, 2), (20, 5), (20, 26), (11, 23)], fill=BONE[0])
    for x, y in ((5, 21), (8, 19), (10, 16), (13, 15), (16, 16), (18, 13), (20, 11)):
        d.rectangle([x, y, x + 1, y], fill=K)
    for a, b in (((21, 6), (27, 12)), ((27, 6), (21, 12))):
        d.line([a, b], fill=RED[1], width=2)
    for x, y in ((5, 9), (8, 11)):
        d.polygon([(x - 2, y + 3), (x, y - 1), (x + 2, y + 3)], fill=SEPIA[1])
    d.line([(22, 19), (26, 18)], fill=BLUE[1])
    d.line([(21, 21), (27, 20)], fill=BLUE[1])
    return outline(im)


def carta():
    im, d = new()
    d.rectangle([2, 6, 29, 24], fill=BONE[2])
    d.polygon([(2, 24), (13, 15), (18, 15), (29, 24)], fill=BONE[1])
    d.polygon([(2, 6), (29, 6), (16, 17), (15, 17)], fill=BONE[1])
    d.line([(2, 6), (15, 17), (16, 17), (29, 6)], fill=SEPIA[1])
    d.line([(2, 24), (12, 15)], fill=SEPIA[2])
    d.line([(29, 24), (19, 15)], fill=SEPIA[2])
    d.polygon([(14, 19), (11, 28), (14, 26), (15, 28), (16, 20)], fill=RED[0])
    d.polygon([(17, 19), (20, 28), (18, 26), (16, 28), (15, 20)], fill=RED[0])
    d.ellipse([11, 12, 20, 21], fill=RED[1])
    d.ellipse([13, 14, 18, 19], outline=RED[2])
    return outline(im)


def escolta():
    """viajante de trouxa no ombro e, separado dele, um guarda com escudo e lanca."""
    im, d = new()
    d.line([(2, 12), (11, 17)], fill=KRAFT[0], width=1)
    d.ellipse([0, 7, 5, 13], fill=KRAFT[2])
    d.ellipse([5, 8, 11, 15], fill=SEPIA[1])
    d.rectangle([8, 11, 10, 13], fill=BONE[1])
    d.polygon([(5, 16), (11, 16), (13, 24), (4, 24)], fill=SEPIA[0])
    d.line([(6, 24), (5, 28)], fill=SEPIA[0], width=2)
    d.line([(10, 24), (12, 28)], fill=SEPIA[0], width=2)
    d.line([(29, 3), (29, 28)], fill=KRAFT[0], width=1)
    d.polygon([(29, 0), (27, 4), (29, 6), (31, 4)], fill=STEEL[2])
    d.pieslice([19, 3, 27, 13], 180, 360, fill=STEEL[2])
    d.rectangle([20, 9, 26, 12], fill=BONE[1])
    d.line([(21, 10), (25, 10)], fill=K)
    d.polygon([(19, 14), (27, 14), (28, 24), (18, 24)], fill=BLUE[1])
    d.line([(20, 24), (20, 28)], fill=BLUE[0], width=2)
    d.line([(25, 24), (25, 28)], fill=BLUE[0], width=2)
    d.polygon([(15, 14), (22, 14), (22, 20), (19, 23), (18, 23), (15, 20)], fill=GOLD[1])
    d.polygon([(17, 16), (20, 16), (20, 19), (18, 21), (17, 19)], fill=RED[1])
    return outline(im)


def rumor():
    """balao de fala com um ponto de interrogacao grande."""
    im, d = new()
    d.ellipse([2, 1, 29, 22], fill=BONE[2])
    d.polygon([(8, 18), (4, 28), (16, 21)], fill=BONE[2])
    q = [".####.", "##..##", "##..##", "....##", "...##.", "..##..", "......", "..##..", "..##.."]
    for j, row in enumerate(q):
        for i, c in enumerate(row):
            if c == "#":
                d.rectangle([10 + i * 2, 3 + j * 2, 11 + i * 2, 4 + j * 2], fill=SEPIA[0])
    return outline(im)


def guilda():
    """escudo com espadas cruzadas (o emblema definitivo da Guilda ainda nao existe)."""
    im, d = new()
    for a, b in (((3, 2), (27, 26)), ((28, 2), (4, 26))):
        d.line([a, b], fill=STEEL[2], width=2)
    for x, y, s in ((24, 23, 1), (7, 23, -1)):
        d.line([(x - 3 * s, y + 2), (x + 2 * s, y - 3)], fill=GOLD[1], width=2)
    d.polygon([(8, 6), (23, 6), (23, 17), (16, 25), (15, 25), (8, 17)], fill=GOLD[1])
    d.polygon([(10, 8), (21, 8), (21, 16), (16, 22), (15, 22), (10, 16)], fill=BLUE[1])
    d.polygon([(15, 10), (17, 13), (20, 14), (17, 16), (16, 19), (14, 16), (11, 14), (14, 13)], fill=GOLD[2])
    return outline(im)


def coleta():
    """saco de estopa amarrado, com o que se juntou caindo pela boca (reserva quando o item nao tem desenho)."""
    im, d = new()
    d.polygon([(7, 27), (4, 21), (5, 15), (10, 10), (21, 10), (26, 15), (27, 21), (24, 27)], fill=LIGHT)
    d.polygon([(21, 10), (26, 15), (27, 21), (24, 27), (20, 27), (23, 20), (22, 14)], fill=MID)
    d.polygon([(10, 10), (8, 4), (13, 6), (16, 3), (19, 6), (23, 4), (21, 10)], fill=LIGHT)
    d.rectangle([10, 10, 21, 11], fill=DARK)
    d.line([(12, 11), (9, 16)], fill=DARK, width=1)
    d.line([(13, 11), (13, 17)], fill=DARK, width=1)
    for x, y in ((9, 21), (14, 23), (12, 18), (18, 20)):
        d.line([(x, y), (x + 2, y)], fill=MID)
    for box in ([26, 24, 30, 28], [1, 23, 5, 27]):
        d.ellipse(box, fill=PALE)
        d.arc(box, 20, 160, fill=MID)
    return outline(im)


# id: (nome na folha, funcao)
ICONES = {
    "caveira": ("Caveira (reserva do Procurado)", caveira),
    "garras": ("Extermínio", garras),
    "covil": ("Limpar covil", covil),
    "pacote": ("Entrega", pacote),
    "colheita": ("Colheita", colheita),
    "minerio": ("Mineração", minerio),
    "mapa": ("Exploração", mapa),
    "carta": ("Mensagem", carta),
    "escolta": ("Escolta", escolta),
    "rumor": ("Rumor", rumor),
    "guilda": ("Guilda (provisório)", guilda),
    "coleta": ("Coleta", coleta),
}


def tinta(im):
    """mesma tinta dos retratos: 3 tons de sepia e o claro vira papel com reticula."""
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if not a:
                continue
            if (r, g, b, a) == K:
                out.putpixel((x, y), K)
                continue
            if (r, g, b, a) == EYE:
                out.putpixel((x, y), (236, 214, 166, 255))
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum < 68:
                out.putpixel((x, y), (84, 55, 34, 255))
            elif lum < 112:
                out.putpixel((x, y), (130, 95, 60, 255))
            elif lum < 165:
                out.putpixel((x, y), (178, 145, 100, 220))
            elif (x + y) % 2 == 0:
                out.putpixel((x, y), (178, 145, 100, 110))
    return out


def icone(ident, scale=2):
    """o icone pronto, em px de cartaz (arte 2x)."""
    im = tinta(ICONES[ident][1]())
    return im.resize((W * scale, H * scale), Image.NEAREST)


def icone_de_item(textura, scale=3):
    """textura 16x16 de um item na mesma tinta (tipo 'coleta'): 4 tons pelo brilho do proprio item e contorno."""
    src = textura.convert("RGBA").crop((0, 0, 16, 16))
    lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b, a in src.getdata() if a > 127]
    lo, hi = min(lum), max(lum)
    cores = (DARK, MID, LIGHT, PALE)
    arte = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            r, g, b, a = src.getpixel((x, y))
            if a > 127:
                t = (0.299 * r + 0.587 * g + 0.114 * b - lo) / max(1.0, hi - lo)
                arte.putpixel((x + 1, y + 1), cores[min(3, int(t * 4))])
    com = arte.copy()
    for y in range(18):
        for x in range(18):
            if not arte.getpixel((x, y))[3] and any(
                    0 <= x + dx < 18 and 0 <= y + dy < 18 and arte.getpixel((x + dx, y + dy))[3]
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                com.putpixel((x, y), K)
    com = tinta(com)
    return com.resize((18 * scale, 18 * scale), Image.NEAREST)
