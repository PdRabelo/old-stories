"""As peças da luta: aço escuro com filete de latão, o mesmo da barra do Campeão.

O fundo do lugar é quase preto para o ícone saltar; dourado aceso só quer dizer uma coisa, "esta combina agora"."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .pintura import *  # noqa: F401,F403
from .pintura import Peca, borda, imagem, relevo

POCO = [(20, 19, 25), (27, 26, 33), (34, 33, 41)]
VIDA = [(74, 12, 14), (122, 22, 20), (168, 34, 27), (206, 58, 42), (238, 112, 84)]
MANA = [(20, 28, 84), (32, 50, 132), (48, 78, 184), (84, 124, 222), (150, 186, 246)]
FOLEGO = [(94, 60, 14), (150, 104, 24), (204, 156, 42), (236, 196, 78), (252, 232, 150)]
ESCUDO = [(70, 84, 96), (112, 132, 146), (158, 180, 192), (202, 218, 224), (238, 246, 246)]
CONJURO = [(58, 40, 84), (98, 72, 138), (150, 118, 196), (196, 170, 234), (236, 224, 252)]


def placa():
    """O fundo da barra: chapa de aço escovado, contorno, chanfro, um filete de latão embutido e um cravo por canto."""
    t = 72
    rng = np.random.default_rng(12)
    b = borda(t, t).astype(float)
    y, x = np.mgrid[0:t, 0:t].astype(float)
    alt = np.minimum(b, 3) * 1.0
    alt[(b >= 5) & (b < 7)] -= 1.0
    s = relevo(alt, [(16, 15, 20), (24, 23, 30), (33, 33, 41), (46, 47, 57), (66, 70, 81)], 0.5, 0.24).astype(float)
    risco = np.repeat(rng.random((t, t // 6)), 6, 1)[:, :t]                       # escovado: riscos deitados, curtos
    s[(risco > 0.86) & (b > 7)] *= 1.16
    s[(risco < 0.12) & (b > 7)] *= 0.88
    s[b == 0] = NOITE
    fil = (b >= 5) & (b < 6)
    s[fil] = LATAO[2]
    s[fil & ((x < y) | (y < 8))] = LATAO[3]
    s[(b >= 6) & (b < 7)] = (14, 13, 17)
    for cx, cy in ((9.5, 9.5), (t - 10.5, 9.5), (9.5, t - 10.5), (t - 10.5, t - 10.5)):       # o cravo, com a chapinha dele
        lx, ly = np.abs(x - cx), np.abs(y - cy)
        chapa = lx + ly < 7.5
        s[chapa] = LATAO[2]
        s[chapa & (lx + ly > 6)] = LATAO[0]
        r = np.hypot(x - cx, y - cy)
        k = relevo(np.where(r < 3.2, 3 * np.sqrt(np.clip(1 - (r / 3.2) ** 2, 0, 1)), 0), LATAO[1:], 0.5, 0.2)
        s[r < 3.2] = k[r < 3.2]
    return Peca(imagem(s.clip(0, 255)), 18)


def casa(tom=0, linha=None):
    """O lugar de skill ou de item: um poço no aço."""
    t = 44
    b = borda(t, t)
    y, x = np.mgrid[0:t, 0:t]
    s = np.zeros((t, t, 3))
    s[:] = POCO[1]
    s[y < 14] = POCO[0]
    s[y > 31] = POCO[2]
    s *= 1 + tom
    s[(b == 3)] = (12, 11, 15)                                                  # a sombra de dentro
    s[(b == 3) & (y > t - 5)] = POCO[2]
    s[b == 0] = NOITE
    claro, escuro = linha or (ACO[3], ACO[1])
    s[b == 1] = claro
    s[(b == 1) & ((x + y) > t)] = escuro
    s[b == 2] = escuro
    s[(b == 2) & ((x + y) > t)] = ACO[2] if not linha else claro
    a = np.ones((t, t))
    a[(borda(t, t) == 0) & ((x + y == 0) | (x + y == 2 * t - 2) | (np.abs(x - y) == t - 1))] = 0
    return Peca(imagem(s.clip(0, 255), a), 6)


def acesa():
    """Por cima da casa quando a skill combina com o estado do alvo: moldura de latão polido e o clarão em volta."""
    t, f = 60, 8
    b = borda(t, t) - f
    y, x = np.mgrid[0:t, 0:t]
    rgb, a = np.zeros((t, t, 3)), np.zeros((t, t))
    fora = b < 0
    q = np.hypot(np.maximum(0, np.maximum(f - x, x - (t - 1 - f))), np.maximum(0, np.maximum(f - y, y - (t - 1 - f))))
    rgb[fora] = LATAO[4]
    a[fora] = (np.clip(1 - q / 8.5, 0, 1) ** 1.7 * 0.62)[fora]
    a = np.round(a * 9) / 9
    for k, cor in enumerate((LATAO[1], LATAO[5], LATAO[6], LATAO[4])):
        rgb[b == k], a[b == k] = cor, 1
    rgb[(b == 1) & (x + y > t)] = LATAO[4]
    rgb[(b == 2) & (x + y > t)] = LATAO[5]
    return Peca(imagem(rgb.clip(0, 255), a), 14)


def veus():
    """Por cima do ícone: apertada, sem mana e o brilho de quando volta da recarga (4 quadros deitados)."""
    out = {}
    t = 38
    b = borda(t, t)
    a = np.where(b == 0, 0.75, np.where(b == 1, 0.35, 0.0))
    out["aperto"] = Peca(imagem(np.full((t, t, 3), (240, 243, 243)), a), 4)
    y, x = np.mgrid[0:t, 0:t]
    s = np.zeros((t, t, 3))
    s[:] = (34, 52, 140)
    a = np.where((x + y) % 4 < 2, 0.62, 0.46)
    out["sem_mana"] = Peca(imagem(s, a), 4)
    tira = np.zeros((t, t * 4, 4), np.uint8)
    for q in range(4):
        d = (x + y) - (4 + q * 22)
        f = np.where(np.abs(d) < 3, 0.85, np.where(np.abs(d) < 8, 0.38, 0.0))
        tira[:, q * t:(q + 1) * t] = np.dstack([np.full((t, t, 3), (255, 246, 214)), f * 255]).astype(np.uint8)
    out["brilho"] = Peca(Image.fromarray(tira, "RGBA"))
    return out


def moldurinha(cor):
    """A orelha (a outra skill da tecla), o estado do alvo e os do próprio jogador: 20x20, ícone de 16."""
    t = 20
    b = borda(t, t)
    s = np.zeros((t, t, 3))
    s[:] = POCO[0]
    s[b == 0] = NOITE
    y, x = np.mgrid[0:t, 0:t]
    s[b == 1] = cor[1]
    s[(b == 1) & (x + y < t)] = cor[0]
    return Peca(imagem(s), 3)


def vitais():
    """Medalhão do nível e três sulcos na mesma guarda de aço."""
    im = Image.new("RGBA", (216, 54))
    d = ImageDraw.Draw(im)
    for i, cor in enumerate((NOITE, ACO[4], ACO[2], ACO[1])):
        d.polygon([(23, 1 + i), (207 - i, 1 + i), (215 - i, 9 + i), (215 - i, 38 - i),
                   (201 - i, 52 - i), (23, 52 - i)], fill=cor)
    d.line((34, 3, 205, 3), fill=BRASS[3])
    d.line((34, 50, 200, 50), fill=BRASS[2])
    for y, w, h in ((6, 162, 14), (24, 162, 14), (42, 150, 5)):
        d.rectangle((45, y - 1, 46 + w, y + h + 1), fill=ACO[2])
        d.rectangle((45, y - 1, 46 + w, y + h), fill=NOITE)
        d.rectangle((46, y + 2, 45 + w, y + h - 1), fill=(35, 30, 40))
    for x, y in ((211, 13), (211, 31), (201, 44)):
        d.polygon([(x, y - 2), (x + 2, y), (x, y + 2), (x - 2, y)], fill=BRASS[2])
        d.point((x, y - 1), fill=BRASS[4])
    for i, cor in enumerate((NOITE, BRASS[2], BRASS[4], BRASS[1], NOITE, ACO[3], ACO[1], NOITE)):
        d.polygon([(23, i), (46 - i, 20), (46 - i, 32), (23, 53 - i), (i, 32), (i, 20)], fill=cor)
    for y, sign in ((6, 1), (47, -1)):
        for i in range(5):
            d.line((19 + i, y, 23, y + sign * (4 - i), 27 - i, y), fill=BRASS[4 - i])
        d.line((23, y + sign * 6, 23, y + sign * 9), fill=BRASS[3])
    xp = Image.new("RGBA", (8, 5))
    pen = ImageDraw.Draw(xp)
    for y, cor in enumerate(("#bcffe7", "#61d8b8", "#34b397", "#228479", "#155359")):
        pen.line((0, y, 7, y), fill=cor)
    return {"vitais": Peca(im), "experiencia": Peca(xp, repete=True)}


def barras():
    out = {}
    t, h = 48, 20
    b = borda(h, t)
    y, x = np.mgrid[0:h, 0:t]
    s = np.zeros((h, t, 3))
    s[:] = (24, 22, 29)
    s[y < 7] = (17, 15, 21)
    s[b == 0] = NOITE
    s[b == 1] = ACO[4]
    s[(b == 1) & (y > h // 2)] = ACO[2]
    s[b == 2] = (12, 11, 15)
    out["barra"] = Peca(imagem(s), 5)
    for nome, r in (("vida", VIDA), ("mana", MANA), ("folego", FOLEGO), ("escudo", ESCUDO), ("conjuro", CONJURO)):
        w, hh = 32, 14
        rng = np.random.default_rng(len(nome))
        faixa = [4, 3, 3, 2, 2, 2, 2, 2, 1, 1, 1, 1, 0, 0]
        s = np.array(r, float)[np.array(faixa)][:, None, :].repeat(w, 1)
        for _ in range(7):                                                      # riscos de brilho deitados, como na lâmina
            yy, xx, n = rng.integers(2, 11), rng.integers(0, w - 8), rng.integers(4, 9)
            s[yy, xx:xx + n] *= 1.09
        out[f"barra_{nome}"] = Peca(imagem(s.clip(0, 255)), repete=True)
    s = np.array([(236, 206, 172)] * 14, float)[:, None, :].repeat(8, 1)
    out["barra_rastro"] = Peca(imagem(s), repete=True)
    yy, xx = np.mgrid[0:26, 0:10].astype(float)                                 # a ponteira de latão
    bb = borda(26, 10)
    alt = 3.0 * np.sqrt(np.clip(1 - ((xx - 4.5) / 5.2) ** 2, 0, 1)) + np.where(np.abs(yy - 12.5) < 3.4, 0.0, np.where(np.abs(yy - 12.5) < 4.6, -1.0, 0))
    s = relevo(alt, LATAO[1:], 0.52, 0.24)
    s[bb == 0] = LATAO[0]
    im = imagem(s)
    for q in ((0, 0), (9, 0), (0, 25), (9, 25)):
        im.putpixel(q, (0, 0, 0, 0))
    out["barra_ponta"] = Peca(im)
    return out


def arco():
    """O fôlego embaixo da mira: a calha vazia e o cheio, que o jogo corta pelo ângulo."""
    w, h, c = 64, 24, (31.5, -9.0)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    r = np.hypot(x - c[0], y - c[1])
    ang = np.degrees(np.arctan2(y - c[1], x - c[0]))
    dentro = (ang > 30) & (ang < 150)
    out = {}
    calha = dentro & (np.abs(r - 27) < 3.4)
    s = np.zeros((h, w, 3))
    s[:] = NOITE
    s[np.abs(r - 27) < 2.2] = (40, 37, 46)
    miolo = (ang > 32.5) & (ang < 147.5) & (np.abs(r - 27) < 2.2)
    s[calha & ~miolo] = NOITE
    out["arco"] = Peca(imagem(s, np.where(calha, 0.88, 0)))
    s = np.array(FOLEGO, float)[np.clip(3 - np.round((r - 27) * 0.8), 1, 4).astype(int)]
    out["arco_cheio"] = Peca(imagem(s, miolo))
    s = np.array(VIDA, float)[np.clip(3 - np.round((r - 27) * 0.8), 1, 4).astype(int)]
    out["arco_pouco"] = Peca(imagem(s, miolo))
    return out


def chapa():
    """A tecla escrita, na luta."""
    w, h = 17, 15
    b = borda(h, w)
    y, x = np.mgrid[0:h, 0:w]
    s = np.zeros((h, w, 3))
    s[:] = ACO[1]
    s[y < 5] = ACO[2]
    s[b == 0] = NOITE
    s[b == 1] = LATAO[3]
    s[(b == 1) & (y > h // 2)] = LATAO[2]
    im = imagem(s)
    for q in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        im.putpixel(q, (0, 0, 0, 0))
    return Peca(im, 4)


COBRE = [(62, 26, 12), (128, 58, 22), (196, 98, 34), (240, 150, 64), (255, 206, 130)]
GELO = [(20, 40, 62), (36, 82, 120), (62, 132, 178), (112, 186, 224), (190, 232, 250)]


def alvos():
    """Onde o martelo cai: chapa quadrada = golpe plano, losango = golpe de borda. A cor e a forma dizem a mesma coisa."""
    out, t = {}, 23
    y, x = np.mgrid[0:t, 0:t]
    c = t // 2
    for nome, r, d in (("plano", COBRE, np.maximum(np.abs(x - c), np.abs(y - c)) * 1.3), ("borda", GELO, np.abs(x - c) + np.abs(y - c))):
        k = 11.0 - d
        s = relevo(np.minimum(np.maximum(k, 0), 4) * 1.1, r, 0.5, 0.22).astype(float)
        s[k <= 1] = NOITE
        s[(k > 1) & (k <= 2.3)] = r[4]
        s[(k > 5.5)] = r[1]
        s[(k > 7.5)] = r[4]
        out["alvo_" + nome] = Peca(imagem(s, k > 0))
    return out


def amolar():
    """O rebolo: o poço em pé, a faixa do ângulo certo e o ponteiro."""
    out, t = {}, 20
    b = borda(t, t)
    s = np.zeros((t, t, 3))
    s[:] = POCO[1]
    s[b == 0], s[b == 1], s[b == 2] = NOITE, ACO[4], ACO[2]
    s[b == 3] = (12, 11, 15)
    out["poco"] = Peca(imagem(s), 5)
    y, x = np.mgrid[0:12, 0:12]
    s = np.zeros((12, 12, 3))
    s[:] = FOLEGO[2]
    s[(x + y) % 6 < 2] = FOLEGO[1]
    out["faixa"] = Peca(imagem(s, np.full((12, 12), 0.85)), repete=True)
    w, h = 40, 13
    y, x = np.mgrid[0:h, 0:w]
    k = np.minimum(x, w - 1 - x)                                                # duas setas de latão e o fio entre elas
    seta = np.abs(y - 6) <= 6 - k * 0.62
    fio = (np.abs(y - 6) <= 1) & (k > 8)
    s = relevo(np.where(seta, 3 - np.abs(y - 6) * 0.4, 0), LATAO[1:], 0.55, 0.24)
    s[fio] = (244, 240, 230)
    contorno = (seta | (np.abs(y - 6) <= 2) & (k > 8)) & ~fio
    s[contorno & ~np.roll(seta, 1, 0) | contorno & ~np.roll(seta, -1, 0)] = NOITE
    s[(k == 0) & seta] = NOITE
    out["ponteiro"] = Peca(imagem(s, seta | contorno | fio))
    return out


def pecas():
    out = {"placa": placa(), "casa": casa(), "casa_vazia": casa(-0.25, (ACO[2], ACO[1])), "acesa": acesa(), "tecla": chapa(),
           "orelha": moldurinha((LATAO[4], LATAO[2])), "estado": moldurinha((LATAO[6], LATAO[5])),
           "estado_ruim": moldurinha((VIDA[4], VIDA[2]))}
    out.update(veus())
    out.update(barras())
    out.update(vitais())
    out.update(arco())
    out.update(alvos())
    out.update(amolar())
    return out
