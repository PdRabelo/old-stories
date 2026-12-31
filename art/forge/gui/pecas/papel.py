"""As peças do caderno: a capa e as páginas, as fitas, os lugares, os botões, a ficha e os miúdos.

Papel é tinta sobre folha: contorno sépia, um tom de sombra, e o vermelho dos cartazes só para o escolhido e o botão principal."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .pintura import *  # noqa: F401,F403
from .pintura import Peca, borda, fbm, imagem, mul, relevo, ruido

# o livro na tela de 960x540: capa, páginas e fitas (o layout.json leva estes números)
LIVRO = (40, 20, 864, 500)                                                      # x, y, largura, altura
MARGEM = 14                                                                     # do couro até a folha
FITA_W, FITA_H, FITA_PASSO, FITA_Y = 62, 42, 58, 64
# as pautas do livro-caixa: a primeira linha, o passo, quantas, e onde caem as colunas (x, y de cima, y de baixo)
PAUTA_Y, PAUTA, PAUTA_N = 108, 34, 11
PAUTA_X = ((66, 460), (484, 878))
PAUTA_COLUNAS = ((262, 108, 278), (262, 312, 482), (788, 108, 448))
PANO_VERDE = [(10, 16, 14), (18, 30, 25), (28, 46, 37), (40, 64, 50), (56, 84, 64), (84, 114, 88)]


def folha(w, h, semente, rampa=PAPEL, queima=9, alfa=None, lisa=False):
    """Uma folha: tom que varia devagar, fibras e a beirada escurecida pelo tempo. Baixo contraste no meio, onde se lê.
    lisa: sem as manchas, para a peça que estica (a mancha repetida denuncia o ladrilho)."""
    rng = np.random.default_rng(semente)
    n = fbm(h, w, ((46, 1.0), (17, 0.8), (6, 0.5), (2, 0.35)), rng)
    n = (n - n.mean()) / n.std()
    idx = np.full((h, w), 3)
    if lisa:
        n[:] = 0
    idx[n > 1.35] = 4
    rgb = np.array(rampa, float)[idx]
    rgb[n < -1.1] = np.array(mul(rampa[3], 0.972))
    b = borda(h, w) + (ruido(h, w, 9, rng) - 0.5) * 9 + (ruido(h, w, 3, rng) - 0.5) * 3
    q = [np.array(c, float) for c in rampa]
    for lim, cor in ((queima, q[3] * 0.4 + q[2] * 0.6), (queima * 0.62, q[2]), (queima * 0.32, q[2] * 0.4 + q[1] * 0.6), (queima * 0.1, q[1] * 0.6 + q[0] * 0.4)):
        rgb[b < lim] = cor                                                      # queimado de quente, nunca cinza
    for _ in range(w * h // 1500):                                              # fibras
        x, y, t = rng.integers(2, w - 7), rng.integers(2, h - 3), rng.integers(3, 6)
        inc = rng.integers(-1, 2)
        for i in range(t):
            yy = min(h - 1, max(0, y + (i * inc) // 3))
            rgb[yy, x + i] = rgb[yy, x + i] * (0.955 if rng.random() < 0.7 else 1.03)
    for _ in range(max(1, w * h // 26000)):                                     # ferrugem do papel: pontinhos juntos
        cx, cy = rng.integers(8, w - 8), rng.integers(8, h - 8)
        for _ in range(rng.integers(2, 6)):
            x, y = cx + rng.integers(-4, 5), cy + rng.integers(-4, 5)
            rgb[y, x] = rgb[y, x] * 0.9
    return imagem(rgb.clip(0, 255), alfa)


def _couro(w, h, rng):
    """Altura do couro: grão miúdo, com a moldura em baixo relevo e a beirada arredondada."""
    b = borda(h, w).astype(float)
    alt = np.minimum(b, 5) * 1.1 + ruido(h, w, 3, rng) * 1.5 + ruido(h, w, 7, rng) * 1.1
    alt[(b >= 8) & (b <= 9)] -= 1.6                                             # o friso, por baixo da costura
    return alt


def _cantoneira(rng, larg=MARGEM - 3, braco=44):
    """Chapa de latão que veste o canto da capa em L, sem entrar na folha: pontas em gota, friso gravado e três cravos."""
    t = braco + 2
    y, x = np.mgrid[0:t, 0:t].astype(float)
    m = np.zeros((t, t), bool)
    for u, v in ((x, y), (y, x)):                                               # os dois braços
        fim = braco - 9 + 9 * np.sqrt(np.clip(1 - ((v - larg / 2) / (larg / 2 + 0.5)) ** 2, 0, 1))
        m |= (v < larg) & (u < fim)
    m |= (np.hypot(x - larg, y - larg) < 5.5) & (x < larg + 4) & (y < larg + 4)
    d = np.full((t, t), 9.0)
    pad = np.pad(m, 4)
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            fora = ~np.roll(np.roll(pad, dy, 0), dx, 1)[4:-4, 4:-4]
            d[fora] = np.minimum(d[fora], np.hypot(dx, dy))
    alt = np.minimum(d, 3) * 1.1 + ruido(t, t, 5, rng) * 0.35
    alt[(d > 2.6) & (d < 3.7)] -= 0.8                                           # o friso
    for cx, cy in ((5.5, 5.5), (braco - 11, 5.5), (5.5, braco - 11)):
        r = np.hypot(x - cx, y - cy)
        alt = np.where(r < 2.9, 3 + 1.9 * np.sqrt(np.clip(1 - (r / 2.9) ** 2, 0, 1)), alt)
    rgb = relevo(alt, LATAO[1:], 0.5, 0.2)
    rgb[(d <= 1.0) & m] = LATAO[0]
    return rgb, m


def _livro(capa, semente, pauta=False):
    """Um livro aberto, sem as fitas: a capa, o miolo de folhas, as duas páginas e a lombada."""
    _, _, w, h = LIVRO
    rng = np.random.default_rng(semente)
    rgb = relevo(_couro(w, h, rng), capa, 0.52, 0.12).astype(float)
    b = borda(h, w)
    rgb[b == 0] = NOITE
    rgb[b == 1] = capa[0]
    im = imagem(rgb)
    d = ImageDraw.Draw(im)
    for x in range(52, w - 54, 9):                                              # a costura: ponto, furo e a sombra dele
        for y in (6, h - 8):
            d.line([x, y, x + 4, y], fill=(*OCRE, 255))
            d.line([x, y + 1, x + 4, y + 1], fill=(*capa[0], 255))
            d.point([(x - 1, y), (x + 5, y)], fill=(*capa[0], 255))
    for y in range(52, h - 54, 9):
        for x in (6, w - 8):
            d.line([x, y, x, y + 4], fill=(*OCRE, 255))
            d.line([x + 1, y, x + 1, y + 4], fill=(*capa[0], 255))
    c, dentro = _cantoneira(rng)
    t = len(c)
    base = np.asarray(im).copy()
    for fy in (False, True):
        for fx in (False, True):
            k, m = c, dentro
            if fx:
                k, m = k[:, ::-1], m[:, ::-1]
            if fy:
                k, m = k[::-1], m[::-1]
            y0, x0 = (h - t - 1 if fy else 1), (w - t - 1 if fx else 1)
            base[y0:y0 + t, x0:x0 + t][m] = np.dstack([k, np.full(k.shape[:2], 255)])[m]
    im = Image.fromarray(base.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    M, meio = MARGEM, w // 2
    d.rectangle([M - 2, M - 2, w - M + 1, h - M + 1], fill=(*capa[0], 255))     # a sombra do miolo no couro
    for k in range(5):                                                          # as folhas de baixo, uma por linha
        tom = PAPEL[(1, 0, 2, 0, 1)[k]]
        d.rectangle([M + k, M + k // 2, w - M - 1 - k, h - M - 1 - k], fill=(*tom, 255))
    pw, ph = meio - M - 5, h - 2 * M - 7
    im.alpha_composite(folha(pw, ph, semente * 3), (M + 5, M + 2))
    im.alpha_composite(folha(pw, ph, semente * 3 + 1), (meio, M + 2))
    if pauta:
        _pautas(im)
    a = np.asarray(im).astype(float).copy()                                    # a lombada: as páginas mergulham
    for k in range(26):
        f = round(0.70 * (1 - k / 26) ** 2.2 * 16) / 16                         # em degraus, para não virar degradê
        for x in (meio - 1 - k, meio + k):
            a[M + 2:M + 2 + ph, x, :3] = a[M + 2:M + 2 + ph, x, :3] * (1 - f) + np.array(INK[1]) * 0.8 * f
    a[M + 2:M + 2 + ph, meio - 1:meio + 1, :3] = capa[0]
    for y in range(M + 22, M + ph - 12, 30):                                    # a linha que costura o miolo
        a[y:y + 9, meio - 1, :3] = PAPEL[1]
    return Peca(Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA"))


def caderno():
    return _livro(COURO, 7)


def _pautas(im):
    """O livro-caixa: linhas deitadas em azul lavado, o traço vermelho das colunas e a conta fechada em baixo com dois riscos."""
    rng, (lx, ly) = np.random.default_rng(5), LIVRO[:2]
    a = np.asarray(im).astype(float).copy()

    def risco(x0, y0, x1, y1, cor, forca):
        n = max(x1 - x0, y1 - y0)
        for i in range(n):                                                      # tinta de pena: ora mais, ora menos
            x, y = (x0 + i, y0) if x1 > x0 else (x0, y0 + i)
            f = forca * (0.55 if rng.random() < 0.14 else 1)
            a[y - ly, x - lx, :3] = a[y - ly, x - lx, :3] * (1 - f) + np.array(cor) * f

    azul, verm = (104, 128, 140), (158, 62, 44)
    for x0, x1 in PAUTA_X:
        for k in range(PAUTA_N + 1):
            risco(x0, PAUTA_Y + k * PAUTA, x1, 0, azul, 0.42)
    for x, y0, y1 in PAUTA_COLUNAS:
        risco(x, y0, 0, y1, verm, 0.55)
        risco(x + 2, y0, 0, y1, verm, 0.30)
    im.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA"))


def livro_caixa():
    """O livro do mercador: pano verde gasto no lugar do couro, e as páginas pautadas."""
    return _livro(PANO_VERDE, 11, True)


AVENTAL = [(16, 11, 10), (27, 19, 16), (41, 29, 23), (57, 41, 32), (76, 55, 42), (104, 77, 57)]                       # couro de avental, curtido na fuligem


def livro_ferreiro():
    """O livro da ferraria: o couro do avental no lugar da capa, e as páginas com dedo de fuligem e furo de brasa."""
    p = _livro(AVENTAL, 23)
    a = np.asarray(p.im).astype(float).copy()
    rng = np.random.default_rng(12)
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]

    def dedo(cx, cy, forca, giro):
        """Uma digital: elipse com as linhas do dedo."""
        u = (x - cx) * np.cos(giro) + (y - cy) * np.sin(giro)
        v = -(x - cx) * np.sin(giro) + (y - cy) * np.cos(giro)
        q = np.hypot(u / 9.0, v / 13.0)
        m = (q < 1) & ((np.hypot(u, v * 0.7 + 5).astype(int) % 3) != 0)
        f = np.where(m, forca * (1 - q ** 3), 0)[..., None]
        a[..., :3] = a[..., :3] * (1 - f) + np.array(AVENTAL[1]) * f

    for cx, cy, forca, giro in ((36, 452, 0.42, 0.5), (56, 463, 0.30, 0.3), (74, 470, 0.18, 0.2), (832, 446, 0.34, -0.5), (440, 30, 0.16, 0.1)):
        dedo(cx, cy, forca, giro)
    for cx, cy, r in ((402, 470, 3.2), (392, 461, 1.6), (842, 32, 2.6), (30, 214, 2.2), (836, 300, 1.5)):                 # brasa: o furo, a beira preta e o queimado em volta
        q = np.hypot(x - cx, y - cy) + rng.random(x.shape) * 0.8
        a[(q < r + 4), :3] *= 0.86
        a[(q < r + 2), :3] = np.array(PAPEL[0]) * 0.6
        a[(q < r + 1), :3] = AVENTAL[1]
        a[q < r - 0.6, :3] = AVENTAL[0]
    return Peca(Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA"))


def bigorna():
    """A gravura da bigorna no cepo: contorno a pena e sombra em traço deitado, como as ilustrações dos cartazes."""
    w, h = 236, 108
    y, x = np.mgrid[0:h, 0:w].astype(float)

    def poli(pts):
        im = Image.new("L", (w * 4, h * 4))
        ImageDraw.Draw(im).polygon([(px * 4, py * 4) for px, py in pts], fill=255)
        return np.asarray(im.resize((w, h), Image.BOX)) > 127

    mesa = poli([(66, 4), (196, 4), (196, 22), (66, 22)])
    chifre = poli([(66, 5), (50, 7), (32, 12), (16, 20), (20, 23), (40, 26), (56, 30), (66, 32)])
    corpo_ = poli([(66, 22), (196, 22), (190, 30), (168, 34), (154, 42), (150, 54), (156, 64), (172, 70), (172, 78), (74, 78), (74, 70), (92, 64), (100, 54), (96, 42), (80, 34), (66, 32)])
    cepo = poli([(58, 79), (188, 79), (194, 107), (52, 107)])
    luz = np.zeros((h, w))                                                      # 0 claro, 1 escuro
    luz[mesa] = 0.16 + 0.5 * ((y[mesa] - 4) / 18) ** 2
    luz[chifre] = np.clip(0.1 + (y[chifre] - 8 - (66 - x[chifre]) * 0.22) / 18, 0.1, 0.9)
    luz[corpo_] = np.clip(0.42 + np.abs(x[corpo_] - 112) / 110 + (y[corpo_] < 36) * 0.22 - (y[corpo_] > 64) * 0.2, 0, 1)
    luz[cepo] = np.clip(0.3 + np.abs(x[cepo] - 112) / 120, 0, 1)
    tudo = mesa | chifre | corpo_ | cepo
    ferro = mesa | chifre | corpo_
    onda = np.where(ferro, y + (x - 118) * 0.02, y + 1.2 * np.sin(x / 9.0))     # no ferro o traço é reto; na madeira a mão treme
    risco = (onda % 4) / 4
    luz[ferro] = np.clip(luz[ferro] * 1.05 + 0.12, 0, 1)
    tinta = tudo & (risco < luz * 0.95)
    tinta |= corpo_ & (((x + onda) % 4) < 1.1) & (luz > 0.5)                    # traço cruzado: ferro, e não madeira
    veio = cepo & ((np.abs((x - 122) * (1 - (y - 79) * 0.004)) % 11) < 1.1)
    tinta = (tinta & ~cepo) | (cepo & ((risco < luz * 0.5) | veio))
    furo = (np.abs(x - 182) < 3) & (y >= 5) & (y < 9)
    s = np.zeros((h, w, 3))
    al = np.zeros((h, w))
    s[tudo], al[tudo] = mul(PAPEL[4], 1.0), 0.72                                # o papel um pouco mais claro dentro do desenho
    s[ferro] = mul(PAPEL[1], 0.90)
    s[tinta], al[tinta] = INK[2], 1
    s[tinta & ferro] = INK[1]
    s[tinta & (luz > 0.72)] = INK[0]
    s[furo & mesa], al[furo & mesa] = INK[0], 1
    for m in (mesa, chifre, corpo_, cepo):
        fora = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        s[fora], al[fora] = INK[0], 1
    chao = (y > 104) & ~tudo & (np.abs(x - 122) < 112 - (y - 104) * 4) & ((x + 3 * y).astype(int) % 7 < 5)
    s[chao], al[chao] = INK[2], 0.8
    return Peca(imagem(s, al))


def rebites():
    """A correia do refino: couro costurado, e o rebite de cada nível: o furo, o próximo, o batido (aço) e o que acabou de entrar."""
    out = {}
    rng = np.random.default_rng(4)
    h, w = 32, 64
    alt = np.minimum(borda(h, w), 3) * 1.0 + ruido(h, w, 3, rng) * 0.9
    s = relevo(alt, AVENTAL, 0.55, 0.14)
    b = borda(h, w)
    s[b == 0] = AVENTAL[0]
    im = imagem(s)
    d = ImageDraw.Draw(im)
    for xx in range(8, w - 8, 6):
        for yy in (4, h - 5):
            d.line([xx, yy, xx + 2, yy], fill=(*OCRE, 255))
    for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        im.putpixel(p, (0, 0, 0, 0))
    out["correia"] = Peca(im, 8)
    t = 18
    y, x = np.mgrid[0:t, 0:t] - (t - 1) / 2
    r = np.hypot(x, y)
    aco = [(28, 28, 34), (74, 76, 86), (120, 124, 134), (170, 174, 180), (222, 224, 224)]
    quente = [(110, 40, 14), (196, 92, 24), (240, 160, 56), (252, 214, 120), (255, 246, 208)]

    def cabeca(rampa):
        k = np.clip(2.0 - (x + 1.2 * y) / 4.2, 0, 4).round().astype(int)
        s = np.array(rampa, float)[k]
        s[r > 6.6] = rampa[0]
        s[(r > 5.2) & (r <= 6.6) & (x + y > 2)] = rampa[1]
        return s

    for nome, rampa in (("rebite", aco), ("rebite_quente", quente)):
        out[nome] = Peca(imagem(cabeca(rampa), r <= 7.6))
    s = np.zeros((t, t, 3))
    s[:] = AVENTAL[0]
    s[(r > 3.4) & (x + y > 0)] = AVENTAL[4]
    s[(r > 3.4) & (x + y <= 0)] = AVENTAL[1]
    out["rebite_furo"] = Peca(imagem(s, r <= 4.6))
    s = s.copy()
    s[(r > 6.0)] = (214, 160, 70)
    out["rebite_proximo"] = Peca(imagem(s, (r <= 4.6) | ((r > 6.4) & (r <= 7.6))))
    # o couro diz o que a falha faz ali: gasto e com o furo corrido (o rebite escorrega de volta), ou queimado e rachado (a peça parte)
    w, h = 37, 26
    y, x = np.mgrid[0:h, 0:w].astype(float)
    n = fbm(h, w, ((9, 1.0), (4, 0.6)), rng)
    s = np.zeros((h, w, 3))
    s[:] = (150, 100, 44)
    s[n > 0.55] = (186, 132, 64)
    out["trecho_desce"] = Peca(imagem(s, np.where(n > 0.42, 0.62, 0.34)))
    for v in range(3):
        n = fbm(h, w, ((9, 1.0), (4, 0.6)), rng)
        s = np.zeros((h, w, 3))
        s[:] = (46, 14, 11)
        s[n > 0.56] = (84, 26, 17)
        a = np.where(n > 0.4, 0.88, 0.66)
        im = imagem(s, a)
        d = ImageDraw.Draw(im)
        for cx0, dy in ((0, 1), (w - 1, -1)):                                   # a rachadura atravessa o couro de um lado e de outro do furo
            px, py = cx0 + rng.integers(-1, 2) + (3 if cx0 == 0 else -3), 0 if dy > 0 else h - 1
            while 0 <= py < h:
                nx, ny = px + int(rng.integers(-4, 5)), py + dy * int(rng.integers(3, 6))
                nx = min(9, max(0, nx)) if cx0 == 0 else max(w - 10, min(w - 1, nx))
                d.line([px + 1, py, nx + 1, ny], fill=(226, 96, 40, 255))
                d.line([px, py, nx, ny], fill=(16, 6, 6, 255), width=2)
                px, py = nx, ny
        out[f"trecho_quebra_{v}"] = Peca(im)
    y, x = np.mgrid[0:t, 0:t] - (t - 1) / 2
    r = np.hypot(x, y)
    cano = np.minimum(np.hypot(x, y), np.hypot(x + 5, y))                       # o furo alongado para trás
    cano = np.where((x > -5) & (x < 0), np.abs(y), cano)
    s = np.zeros((t, t, 3))
    s[:] = AVENTAL[0]
    s[cano > 3.2] = (222, 168, 84)
    out["furo_desce"] = Peca(imagem(s, cano <= 4.4))
    ang = np.arctan2(y, x)
    raia = (np.abs(((ang * 3 / (2 * np.pi) + 0.18) % 1) - 0.5) < 0.16 - 0.014 * r) & (r < 8.8)
    s = np.zeros((t, t, 3))
    s[:] = (14, 5, 5)
    s[(r > 3.4) & (r <= 4.6) & (x + y > 0)] = (196, 78, 34)
    out["furo_quebra"] = Peca(imagem(s, (r <= 4.6) | raia))
    out.update(sorte())
    # o clarão do golpe que pegou: anéis de luz, em degraus. O jogo tinge
    t = 176
    y, x = np.mgrid[0:t, 0:t] - (t - 1) / 2
    ang, r = np.arctan2(y, x), np.hypot(x, y)
    raio = 70 * (0.62 + 0.22 * np.cos(ang * 4) ** 8 + 0.12 * np.cos(ang * 6 + 1) ** 6)
    a = np.clip(1 - r / raio, 0, 1) ** 1.3
    a = np.round(a * 7) / 7
    s = np.full((t, t, 3), 255.0)
    out["clarao"] = Peca(imagem(s, a * 0.9))
    return out


def fita(ativa=False, mouse=False):
    """A fita que marca a página: pano com trama, bainha e a ponta em V. Sai de baixo da folha, à esquerda."""
    w, h = (FITA_W, FITA_H) if ativa else (FITA_W - 12, FITA_H)
    y, x = np.mgrid[0:h, 0:w]
    base = 0.64 if ativa else 0.50 if mouse else 0.30
    onda = 1.8 * np.sin(x / 9.0 + 0.4)                                          # o pano faz uma onda só
    s = relevo(onda, PANO, base, 0.5).astype(float)
    s[(x + 2 * y) % 4 == 0] *= 0.94                                             # a trama
    s[(x + 2 * y) % 4 == 2] *= 1.04
    for yy in (0, h - 1):
        s[yy] = PANO[0]
    s[3, :] = s[3, :] * 0.8
    s[h - 4, :] = s[h - 4, :] * 0.8
    s[4, :] = np.minimum(255, s[4, :] * 1.18)
    for k in range(10):                                                         # a sombra da folha em cima do pano
        s[:, k] *= round((0.45 + 0.055 * k) * 10) / 10
    corte = 9
    ponta = w - np.minimum(np.arange(h), h - 1 - np.arange(h)) * corte / (h / 2)
    m = x < ponta[:, None]
    beira = m & ~np.pad(m, ((0, 0), (0, 1)))[:, 1:]
    s[beira] = PANO[0]
    return Peca(imagem(s.clip(0, 255), m))


CERTO = [(38, 64, 34), (62, 98, 52), (90, 132, 70), (128, 168, 96)]
FICA = [(104, 94, 78), (146, 134, 112), (176, 164, 138), (200, 188, 160)]
DESCE = [(112, 70, 16), (170, 112, 34), (206, 148, 58), (232, 186, 98)]
QUEBRA = [(74, 14, 12), (134, 30, 22), (176, 50, 34), (222, 104, 58)]
SEGURA = [(96, 60, 28), (156, 108, 52), (200, 152, 82), (236, 204, 140)]


def sorte():
    """A faixa da sorte: cada lado com a cor e o desenho do que acontece, o ponteiro que corre nela, a moldura do resultado e o escudo."""
    out, h, w = {}, 12, 24
    y, x = np.mgrid[0:h, 0:w]
    desenho = {"certa": (CERTO, (x - y) % 12 < 2, None), "fica": (FICA, (x % 6 == 2) & (y % 6 == 3), None),
               "desce": (DESCE, (np.abs(x % 12 - 6) + 3 == y % 12) | (np.abs(x % 12 - 6) + 4 == y % 12), None),   # setas para trás e para baixo
               "quebra": (QUEBRA, None, np.abs(((y * 7) // 3 + (y // 3) * 5 + (y // 5) * 3) % 12 - x % 12)),
               "segura": (SEGURA, (np.abs(x % 12 - 5.5) + np.maximum(0, y - 5) * 0.9 < 4.4) & (y > 1) & (y < 10), None)}
    for nome, (r, marca, racha) in desenho.items():
        s = np.zeros((h, w, 3))
        s[:] = r[1]
        s[y < 2] = r[2]
        s[y > h - 3] = r[0]
        if marca is not None:
            s[marca] = r[3] if nome == "segura" else r[0] if nome == "desce" else r[2]
        if racha is not None:
            s[racha == 1] = r[3]
            s[racha == 0] = (26, 8, 8)
        out["faixa_" + nome] = Peca(imagem(s), repete=True)
        im = _lugar(r[0], r[1], 0.96 if nome != "fica" else 0.90)
        d = ImageDraw.Draw(im)
        d.rectangle([1, 1, 38, 38], outline=(*r[1], 255))
        d.rectangle([2, 2, 37, 37], outline=(*r[2], 255))
        out["carta_" + nome] = Peca(im, 5)
    im = Image.new("RGBA", (24, 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 23, 17], outline=(*INK[0], 255))
    d.rectangle([1, 1, 22, 16], outline=(*LATAO[2], 255))
    d.rectangle([2, 2, 21, 15], outline=(*INK[0], 255))
    out["faixa_moldura"] = Peca(im, 4)
    # o ponteiro: uma cunha de aço em brasa na ponta
    w, h = 15, 34
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (14, 0), (8, 12), (8, h - 1), (6, h - 1), (6, 12)], fill=(*INK[0], 255))
    d.polygon([(2, 1), (12, 1), (7, 10)], fill=(214, 218, 222, 255))
    d.polygon([(7, 1), (12, 1), (7, 10)], fill=(140, 146, 156, 255))
    d.line([7, 10, 7, h - 2], fill=(255, 244, 206, 255))
    out["ponteiro"] = Peca(im)
    # o escudo onde o Fragmento se encaixa: vazio é só o tracejado
    w, h = 60, 66
    y, x = np.mgrid[0:h, 0:w].astype(float)
    meio = np.where(y < 30, 28.0, 28.0 * np.sqrt(np.clip(1 - ((y - 30) / 34.5) ** 2, 0, 1)))
    dist = np.minimum(meio - np.abs(x - (w - 1) / 2), y - 1.0)
    dist = np.where(y > 30, np.minimum(dist, (64.5 - y) * 0.8), dist)
    for nome, r, fundo in (("escudo", INK[2], 0.0), ("escudo_mouse", DESCE[1], 0.35), ("escudo_cheio", None, 1.0)):
        s = np.zeros((h, w, 3))
        s[:] = mul(PAPEL[3], 1.03)
        a = np.where(dist > 0, fundo, 0.0)
        if r is None:
            s = relevo(np.clip(dist, 0, 6) * 0.9, LATAO[1:], 0.5, 0.24).astype(float)
            s[dist > 6] = mul(PAPEL[3], 0.86)
            s[(dist > 6) & (dist <= 7)] = LATAO[0]
            s[(dist > 0) & (dist <= 1.2)] = LATAO[0]
        else:
            traco = (dist > 0) & (dist <= 2) & (((x + y).astype(int) // 5) % 2 == 0)
            s[traco] = r
            a = np.where(traco, 1.0, a)
        out[nome] = Peca(imagem(s, a))
    # o pavio em volta do botão: apagado pede para segurar; aceso é quanto já queimou
    for nome, c0, c1 in (("pavio", (40, 18, 14), (92, 30, 20)), ("pavio_aceso", (236, 120, 36), (255, 226, 140))):
        im = Image.new("RGBA", (32, 32))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 31, 31], outline=(*c0, 255))
        d.rectangle([1, 1, 30, 30], outline=(*c1, 255), width=2)
        d.rectangle([3, 3, 28, 28], outline=(*c0, 255))
        for p in ((0, 0), (31, 0), (0, 31), (31, 31)):
            im.putpixel(p, (0, 0, 0, 0))
        out[nome] = Peca(im, 5)
    # a trinca que se abre na peça enquanto se segura
    rng, im = np.random.default_rng(31), Image.new("RGBA", (150, 60))
    d = ImageDraw.Draw(im)
    for lado in (-1, 1):
        for ramo in range(3):
            px, py = 75, 30
            for passo in range(7 - ramo * 2):
                nx, ny = px + lado * int(rng.integers(5, 13)), py + int(rng.integers(-4, 5)) + (ramo - 1) * 2
                d.line([px, py, nx, ny], fill=(255, 150, 50, 255), width=3)
                d.line([px, py, nx, ny], fill=(255, 238, 180, 255), width=1)
                px, py = nx, ny
    out["trinca"] = Peca(im)
    return out


def _lugar(linha, dentro, fundo=0.905, t=40, dupla=True, sombra=True):
    im = Image.new("RGBA", (t, t), (*mul(PAPEL[3], fundo), 255))
    a = np.asarray(im).astype(float).copy()
    if sombra:                                                                  # afundado: escuro em cima e à esquerda
        a[3:5, 3:-3, :3] *= 0.90
        a[3:-3, 3:5, :3] *= 0.93
        a[-4:-3, 3:-3, :3] *= 1.05
        a[3:-3, -4:-3, :3] *= 1.04
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, t - 1, t - 1], outline=(*linha, 255))
    d.rectangle([1, 1, t - 2, t - 2], outline=(*mul(PAPEL[3], 0.97), 255))
    if dupla:
        d.rectangle([2, 2, t - 3, t - 3], outline=(*dentro, 255))
    for x, y in ((0, 0), (t - 1, 0), (0, t - 1), (t - 1, t - 1)):               # canto comido, como a moldura do cartaz
        im.putpixel((x, y), (*PAPEL[3], 0))
    return im


def lugares():
    """O lugar de item ou de skill, em cada estado."""
    claro = mul(PAPEL[3], 0.76)
    out = {"lugar": _lugar(INK[1], claro), "lugar_mouse": _lugar(INK[0], INK[2], 1.03),
           "lugar_escolhido": _lugar(RED, RED, 0.94), "lugar_combina": _lugar(OCRE, (206, 150, 58), 0.99)}
    im = _lugar(INK[2], mul(PAPEL[3], 0.80), 0.86, sombra=False)                # não aceita o que está na mão
    a = np.asarray(im).copy()
    y, x = np.mgrid[0:40, 0:40]
    m = ((x + y) % 5 == 0) & (borda(40, 40) > 3)
    a[m, :3] = mul(PAPEL[3], 0.76)
    out["lugar_fechado"] = Image.fromarray(a, "RGBA")
    im = _lugar(INK[2], PAPEL[3], 1.0, dupla=False, sombra=False)               # solta aqui: tracejado
    a = np.asarray(im).copy()
    b = borda(40, 40)
    m = (b == 2) & (((x + y) // 4) % 2 == 0)
    a[m, :3] = RED
    out["lugar_solta"] = Image.fromarray(a, "RGBA")
    return {k: Peca(v, 5) for k, v in out.items()}


def passivas():
    """O lugar da skill passiva: o mesmo, de cantos cortados."""
    out = {}
    for nome, p in lugares().items():
        if nome in ("lugar", "lugar_mouse", "lugar_escolhido", "lugar_fechado"):
            a, t, c = np.asarray(p.im).copy(), 40, 7
            y, x = np.mgrid[0:t, 0:t]
            q = np.minimum(np.minimum(x + y, (t - 1 - x) + y), np.minimum(x + (t - 1 - y), (t - 1 - x) + (t - 1 - y)))
            linha, dentro = a[20, 0].copy(), a[20, 2].copy()
            a[q < c] = 0
            a[q == c] = linha
            a[q == c + 1] = linha                                               # na diagonal o traço de um px falha
            a[(q == c + 3) & (borda(t, t) > 2)] = dentro
            out[nome.replace("lugar", "passiva")] = Peca(Image.fromarray(a, "RGBA"), 10)
    return out


def botoes():
    """O principal é pano vermelho com bainha; o outro é só tinta. Quatro estados cada."""
    out = {}
    for nome, base, dy in (("", 0.55, 0), ("_mouse", 0.72, 0), ("_aperto", 0.36, 1), ("_apagado", 0.5, 0)):
        w, h = 48, 26
        y, x = np.mgrid[0:h, 0:w]
        alt = np.minimum(borda(h, w), 3) * (0.9 if not dy else -0.9)
        rampa = PANO if nome != "_apagado" else [mul(PAPEL[0], k) for k in (0.72, 0.84, 0.95, 1.03, 1.1)]
        s = relevo(alt, rampa, base, 0.16)
        s[(x + 2 * y) % 4 == 0] = (s[(x + 2 * y) % 4 == 0] * 0.95).astype(np.uint8)
        b = borda(h, w)
        s[b == 0] = rampa[0]
        im = imagem(s)
        d = ImageDraw.Draw(im)
        for xx in range(4, w - 4, 4):                                           # a bainha: um ponto sim, um não
            for yy in (3, h - 4):
                d.line([xx, yy, xx + 1, yy], fill=(*mul(rampa[4], 0.92), 255))
        for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
            im.putpixel((cx, cy), (0, 0, 0, 0))
        out["botao" + nome] = Peca(im, 8)
    for nome, linha, fundo in (("", INK[1], None), ("_mouse", INK[0], mul(PAPEL[3], 1.04)), ("_aperto", INK[0], mul(PAPEL[3], 0.86)),
                               ("_apagado", INK[3], None)):
        im = Image.new("RGBA", (48, 26), (*fundo, 255) if fundo else (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 47, 25], outline=(*linha, 255))
        d.rectangle([2, 2, 45, 23], outline=(*mul(PAPEL[3], 0.80), 255))
        for cx, cy in ((0, 0), (47, 0), (0, 25), (47, 25)):
            im.putpixel((cx, cy), (0, 0, 0, 0))
        out["botao_tinta" + nome] = Peca(im, 8)
    return out


def ficha():
    """O bilhete preso na página: papel mais velho, beirada irregular e a sombra dele. É também a dica do mouse."""
    t = 96
    rng = np.random.default_rng(31)
    b = borda(t, t).astype(float)
    n = (ruido(t, t, 6, rng) - 0.5) * 2.6 + (ruido(t, t, 2, rng) - 0.5) * 1.2
    m = b + n > 2.0
    im = folha(t, t, 33, VELHO, 7, lisa=True)
    a = np.asarray(im).copy()
    beira = m & (b + n <= 3.2)
    a[beira, :3] = VELHO[0]
    a[~m] = 0
    sombra = np.zeros((t, t, 4), np.uint8)
    s = np.roll(np.roll(m, 2, 0), 1, 1)
    sombra[s] = (*INK[0], 80)
    out = Image.fromarray(sombra, "RGBA")
    out.alpha_composite(Image.fromarray(a, "RGBA"))
    return Peca(out, 14)


def folha_solta():
    """A página arrancada: papel do caderno, beirada rasgada e sombra. O cartaz de perto, a fala de quem conversa e a morte."""
    t = 160
    rng = np.random.default_rng(44)
    b = borda(t, t).astype(float)
    n = (ruido(t, t, 11, rng) - 0.5) * 4.2 + (ruido(t, t, 4, rng) - 0.5) * 2.6 + (ruido(t, t, 2, rng) - 0.5) * 1.2
    m = b + n > 3.4
    im = folha(t, t, 45, PAPEL, 13, lisa=True)
    a = np.asarray(im).copy()
    a[m & (b + n <= 4.6), :3] = PAPEL[0]
    a[m & (b + n > 4.6) & (b + n <= 6.2), :3] = PAPEL[4]                        # a fibra clara do rasgo
    a[~m] = 0
    sombra = np.zeros((t, t, 4), np.uint8)
    for d, alfa in ((3, 46), (2, 60)):
        s = np.roll(np.roll(m, d, 0), d - 1, 1)
        sombra[s] = (*INK[0], alfa)
    out = Image.fromarray(sombra, "RGBA")
    out.alpha_composite(Image.fromarray(a, "RGBA"))
    return Peca(out, 24)


def retrato():
    """O quadro de quem fala: a folha lavada de sépia, a hachura nos cantos e a moldura dos cartazes."""
    t = 116
    y, x = np.mgrid[0:t, 0:t]
    q = np.hypot((x - t / 2) / 1.05, y - t * 0.42) / (t * 0.62)
    s = np.zeros((t, t, 3))
    s[:] = mul(PAPEL[1], 0.93)
    s[((x + 2 * y) % 6 < 2) & (q > 0.66)] *= 0.84
    s[((x - 2 * y) % 7 < 2) & (q > 0.92)] *= 0.78
    b = borda(t, t)
    s[b < 6] = PAPEL[3]
    s[(b == 0) | (b == 5)] = INK[0]
    s[b == 2] = INK[2]
    a = np.ones((t, t))
    a[(b == 0) & (np.minimum(x, t - 1 - x) + np.minimum(y, t - 1 - y) == 0)] = 0
    return Peca(imagem(s.clip(0, 255), a))


def realce():
    """O traço de giz atrás da linha debaixo do mouse."""
    w, h = 64, 32
    rng = np.random.default_rng(9)
    b = borda(h, w).astype(float) + (ruido(h, w, 5, rng) - 0.5) * 3.4
    a = np.where(b > 1.4, 0.26, 0) * np.where((np.mgrid[0:h, 0:w][0] + np.mgrid[0:h, 0:w][1] // 3) % 5 == 0, 0.72, 1)
    return Peca(imagem(np.full((h, w, 3), OCRE), a), 8)


def alfinete():
    """A cabeça de cera que prega o cartaz na página."""
    im = Image.new("RGBA", (13, 14))
    for y in range(14):
        for x in range(13):
            r = np.hypot(x - 5.5, y - 5.5)
            if np.hypot(x - 7.5, y - 8) <= 5:
                im.putpixel((x, y), (*INK[0], 90))
            if r <= 5.2:
                im.putpixel((x, y), (*PANO[0 if r > 4.3 else 4 if x + y < 9 else 2 if x + y < 14 else 1], 255))
    im.putpixel((4, 3), (248, 206, 186, 255))
    im.putpixel((3, 4), (248, 206, 186, 255))
    return Peca(im)


def lacre():
    """Cera pingada e batida: a borda que escorreu, o fundo liso e a estrela de quatro pontas em relevo."""
    t, cera = 26, [(62, 10, 11), (104, 20, 17), (140, 32, 25), (172, 50, 38), (214, 98, 78)]
    y, x = np.mgrid[0:t, 0:t] - (t - 1) / 2
    ang, q = np.arctan2(y, x), np.hypot(x, y)
    raio = 11.2 + 0.8 * np.sin(ang * 5 + 1) + 0.6 * np.sin(ang * 3 + 2)
    s = np.zeros((t, t, 3))
    s[:] = cera[2]
    aro = (q > 7.6) & (raio - q > 1)
    s[aro & (x + y < -3)] = cera[3]
    s[aro & (x + y > 6)] = cera[1]
    s[(q > 6.8) & (q <= 7.6)] = cera[1]
    s[(q > 6.8) & (q <= 7.6) & (x + y > 3)] = cera[3]
    u, v = np.abs(x), np.abs(y)
    est = np.minimum(u, v) * 2.4 + np.maximum(u, v) < 6.0
    s[np.roll(np.roll(est, 1, 0), 1, 1)] = cera[1]
    s[est] = cera[3]
    s[est & (x + y < -1)] = cera[4]
    s[(raio - q <= 1)] = cera[0]
    return Peca(imagem(s, q <= raio))


def miudos():
    out = {}
    # letra na chapinha de tinta
    im = Image.new("RGBA", (15, 14), (*INK[0], 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 14, 13], outline=(*INK[1], 255))
    d.line([1, 12, 13, 12], fill=(*(24, 15, 11), 255))
    for p in ((0, 0), (14, 0), (0, 13), (14, 13)):
        im.putpixel(p, (0, 0, 0, 0))
    out["tecla"] = Peca(im, 4)
    # a tecla grande da página de teclas: tampa e a saia em baixo
    for nome, topo, saia, linha in (("tecla_grande", PAPEL[4], PAPEL[1], INK[0]), ("tecla_grande_mouse", (246, 238, 214), PAPEL[1], INK[0]),
                                    ("tecla_grande_escolhida", PAPEL[4], (196, 120, 96), RED), ("tecla_grande_andar", INK[1], INK[0], INK[0])):
        t = 46
        im = Image.new("RGBA", (t, t), (*saia, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, t - 1, t - 1], outline=(*linha, 255))
        d.rectangle([2, 1, t - 3, t - 7], fill=(*mul(topo, 0.985), 255))
        d.line([3, 1, t - 4, 1], fill=(*mul(topo, 1.12), 255))
        d.line([2, t - 7, t - 3, t - 7], fill=(*mul(topo, 0.82), 255))
        d.rectangle([4, 3, t - 5, t - 9], outline=(*mul(topo, 0.90 if nome != "tecla_grande_andar" else 1.25), 255))
        for p in ((0, 0), (t - 1, 0), (0, t - 1), (t - 1, t - 1)):
            im.putpixel(p, (0, 0, 0, 0))
        out[nome] = Peca(im, 9)
    # régua dupla e o losango do meio
    im = Image.new("RGBA", (24, 3))
    d = ImageDraw.Draw(im)
    d.line([0, 0, 23, 0], fill=(*INK[1], 255))
    d.line([0, 2, 23, 2], fill=(*INK[3], 255))
    out["regua"] = Peca(im, repete=True)
    im = Image.new("RGBA", (11, 11))
    for y in range(11):
        for x in range(11):
            k = abs(x - 5) + abs(y - 5)
            if k <= 5:
                im.putpixel((x, y), (*(INK[1] if k == 5 or k <= 2 else PAPEL[3]), 255))
    out["regua_ponta"] = Peca(im)
    # rolagem: um risco e o pino de latão
    im = Image.new("RGBA", (9, 24))
    d = ImageDraw.Draw(im)
    d.line([4, 0, 4, 23], fill=(*INK[2], 255))
    d.line([5, 0, 5, 23], fill=(*mul(PAPEL[3], 0.88), 255))
    out["rolagem"] = Peca(im, repete=True)
    y, x = np.mgrid[0:26, 0:9]
    alt = np.minimum(borda(26, 9), 2) * 1.0
    alt[(y > 8) & (y < 17) & (y % 3 == 0) & (borda(26, 9) > 1)] -= 0.8
    s = relevo(alt, LATAO[1:], 0.5, 0.26)
    s[borda(26, 9) == 0] = LATAO[0]
    out["rolagem_pino"] = Peca(imagem(s), 4)
    # caixa de marcar
    for nome, marca in (("caixa", False), ("caixa_marcada", True)):
        im = _lugar(INK[1], mul(PAPEL[3], 0.8), 0.95, 13, dupla=False, sombra=False)
        if marca:
            d = ImageDraw.Draw(im)
            d.line([3, 6, 5, 9], fill=(*RED, 255), width=2)
            d.line([5, 9, 10, 2], fill=(*RED, 255), width=2)
        out[nome] = Peca(im)
    # medidor a tinta (experiência, ofício) e o cheio, hachurado
    im = Image.new("RGBA", (40, 9), (*mul(PAPEL[3], 0.90), 255))
    ImageDraw.Draw(im).rectangle([0, 0, 39, 8], outline=(*INK[1], 255))
    out["medidor"] = Peca(im, 3)
    im = Image.new("RGBA", (12, 5), (*INK[2], 255))
    for y in range(5):
        for x in range(12):
            if (x + y) % 4 == 0:
                im.putpixel((x, y), (*INK[1], 255))
    out["medidor_cheio"] = Peca(im, repete=True)
    # lacre de cera e o pingo que avisa "tem ponto para gastar"
    cera = [(70, 12, 12), (112, 22, 18), (146, 34, 26), (184, 58, 44)]
    out["lacre"] = lacre()
    im = Image.new("RGBA", (11, 11))
    for yy in range(11):
        for xx in range(11):
            r = ((xx - 5) ** 2 + (yy - 5) ** 2) ** 0.5
            if r <= 5.2:
                im.putpixel((xx, yy), (*cera[0 if r > 4.2 else 3 if xx + yy < 9 else 2 if xx + yy < 13 else 1], 255))
    for q in ((3, 3), (4, 3), (3, 4)):
        im.putpixel(q, (*(248, 196, 176), 255))
    out["aviso"] = Peca(im)
    return out


RAIO = 88                                                                       # do hexágono dos atributos, do centro à ponta
ANEIS = 4


def ponta(cx, cy, k, raio):
    """A ponta k do hexágono, em pé: 0 em cima, seguindo o relógio."""
    a = np.radians(60 * k - 90)
    return round(cx + raio * np.cos(a)), round(cy + raio * np.sin(a))


def hexagono():
    """A teia dos atributos: anéis, raios e um losango em cada ponta. O recheio é do jogo, que sabe os números."""
    w, h = 173, 197
    cx, cy = w // 2, h // 2
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    pol = lambda r: [ponta(cx, cy, k, r) for k in range(6)]
    d.polygon(pol(RAIO), fill=(*PAPEL[1], 96))
    d.polygon(pol(RAIO * 0.75), fill=(*PAPEL[4], 110))
    d.polygon(pol(RAIO * 0.5), fill=(*PAPEL[1], 96))
    d.polygon(pol(RAIO * 0.25), fill=(*PAPEL[4], 110))
    for k in range(6):
        d.line([(cx, cy), ponta(cx, cy, k, RAIO)], fill=(*mul(PAPEL[0], 0.86), 255))
    for i in range(1, ANEIS):
        d.polygon(pol(RAIO * i / ANEIS), outline=(*mul(PAPEL[0], 0.86), 255))
    d.polygon(pol(RAIO + 3), outline=(*INK[2], 255))
    d.polygon(pol(RAIO), outline=(*INK[1], 255))
    for k in range(6):
        x, y = ponta(cx, cy, k, RAIO + 3)
        for r, cor in ((4, INK[0]), (3, PAPEL[4]), (1, INK[0])):
            d.polygon([(x - r, y), (x, y - r), (x + r, y), (x, y + r)], fill=(*cor, 255))
    return Peca(im)


def pedestal():
    """O chão do personagem: a sombra que segura o 3D no papel, os dois anéis e as setas de girar. Os traços da rosa são do
    jogo, porque giram com o modelo."""
    w, h = 221, 71
    x, y, achata = w // 2, h // 2, float(np.sin(np.radians(13)))
    im = Image.new("RGBA", (w, h))
    for k in range(7, 0, -1):
        camada = Image.new("RGBA", im.size)
        rx = 9 * k
        ImageDraw.Draw(camada).ellipse([x - rx, y - rx * achata * 1.3, x + rx, y + rx * achata * 1.3], fill=(*INK[0], 26))
        im.alpha_composite(camada)
    d = ImageDraw.Draw(im)
    for r in (74, 82):
        d.ellipse([x - r, y - r * achata, x + r, y + r * achata], outline=(*INK[2 if r == 74 else 1], 255))
    for s in (-1, 1):
        px = x + s * 98
        d.arc([x - 98, y - 98 * achata, x + 98, y + 98 * achata], 8 if s > 0 else 140, 40 if s > 0 else 172, fill=(*INK[1], 255), width=2)
        d.polygon([(px - 5, y + 4), (px + 5, y + 4), (px + s, y - 5)], fill=(*INK[1], 255))
    return Peca(im)


def rato():
    """O mouse grande da página das teclas: tinta sobre a folha. O que cada botão faz é do jogo."""
    w, h = 77, 123
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 30, fill=(*PAPEL[4], 255), outline=(*INK[0], 255), width=2)
    d.rounded_rectangle([4, 4, w - 5, h - 5], 26, outline=(*mul(PAPEL[3], 0.86), 255))
    d.line([2, 52, w - 3, 52], fill=(*INK[1], 255))
    d.line([w // 2, 2, w // 2, 52], fill=(*INK[1], 255))
    d.rounded_rectangle([w // 2 - 5, 14, w // 2 + 5, 36], 4, fill=(*INK[1], 255))
    return Peca(im)


def rato_lado():
    """Um botão lateral, à esquerda do mouse."""
    im = Image.new("RGBA", (11, 21))
    ImageDraw.Draw(im).rectangle([0, 0, 10, 20], fill=(*VERDE, 255), outline=(*INK[0], 255))
    return Peca(im)


def pecas():
    out = {"hexagono": hexagono(), "pedestal": pedestal(), "rato": rato(), "rato_lado": rato_lado(), "fita": fita(), "fita_mouse": fita(mouse=True), "fita_aberta": fita(True), "ficha": ficha(),
           "folha_solta": folha_solta(), "retrato": retrato(), "realce": realce(), "alfinete": alfinete(), "bigorna": bigorna()}
    out.update(rebites())
    out.update(lugares())
    out.update(passivas())
    out.update(botoes())
    out.update(miudos())
    return out
