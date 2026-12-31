"""Esboço das telas do caderno e da HUD de luta (docs/INTERFACE_COMBATE.md). É prévia de conversa, não é arte final e nada vai ao mod.

    cd art && python -m forge.gui.rascunho_caderno [personagem teclas luta combos girar]    -> docs/referencias/interface/{personagem,teclas,luta,combos}.png e girar.gif

Usa o que já existe: papel, tinta e letreiro dos cartazes (`forge.poster`), aço e latão da barra do Campeão (`boss_bar`) e os ícones
instalados. O jogador é o modelo 3D do jogo com as armas 3D do mod na mão, pelas contas da prévia dos golpes (`forge.melee`); precisa de
um build feito, por causa da pele padrão. A tela é 960x540 (2 texels por unidade de interface numa tela 1080p em escala 4), ampliada 2x no
fim; o modelo entra depois da ampliação, na resolução da tela, como no jogo."""
from __future__ import annotations

import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from forge.gui.boss_bar import BRASS, HIDE, STEEL
from forge.melee import previa, rig
from forge.melee.esmagador import _arma, _modelo
from forge.poster import font
from forge.poster.ink import CREAM, INK, RED
from forge.render import Camera, raster_into

RAIZ = Path(__file__).resolve().parents[3]
TEX = RAIZ / "src/main/resources/assets/oldstories/textures"
OUT = RAIZ / "docs/referencias/interface"
W, H, ART = 960, 540, 3
PAPEL, SLOT = (232, 218, 182), 40
VERDE, OCRE = (62, 98, 52), (158, 104, 30)


def mul(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def corpo(tam=14, negrito=False):
    for nome in (("constanb.ttf", "georgiab.ttf") if negrito else ("constan.ttf", "georgia.ttf")):
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            pass
    return ImageFont.load_default()


def texto(im, x, y, s, cor=INK[0], tam=14, ancora="la", negrito=False):
    """Texto corrido. Substitui a fonte de corpo que ainda vai ser desenhada."""
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((x, y), s, font=corpo(tam, negrito), fill=(*cor, 255), anchor=ancora)


def folha(w, h, semente, base=PAPEL):
    """A folha dos cartazes (`paper._sheet`), num tamanho de página: manchas de tom em pixels de 3 e a borda queimada."""
    rnd = random.Random(semente)
    aw, ah = w // ART, h // ART
    im = Image.new("RGBA", (aw, ah), (*base, 255))
    for _ in range(aw * ah // 14):
        x, y, f = rnd.randrange(aw), rnd.randrange(ah), rnd.choice((0.955, 0.955, 1.035))
        for dx, dy in [(0, 0), (1, 0), (0, 1)][:rnd.randint(2, 3)]:
            if x + dx < aw and y + dy < ah:
                im.putpixel((x + dx, y + dy), (*mul(base, f), 255))
    for y in range(ah):
        for x in range(aw):
            b = min(x, y, aw - 1 - x, ah - 1 - y)
            if b < 3:
                im.putpixel((x, y), (*mul(im.getpixel((x, y))[:3], (0.80, 0.90, 0.96)[b]), 255))
    return im.resize((aw * ART, ah * ART), Image.NEAREST)


def icone(nome, tam=32):
    im = Image.open(TEX / "item" / f"{nome}.png").convert("RGBA")
    im = im.crop((0, 0, im.width, im.width))                                   # a textura animada: só o primeiro quadro
    return im.resize((tam, tam), Image.NEAREST)


def sepia(im, claro=False):
    """O desenho a tinta de um ícone: os 4 tons do cartaz."""
    out = Image.new("RGBA", im.size)
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a > 40:
                lum = (r * 3 + g * 6 + b) // 10
                out.putpixel((x, y), (*INK[min(3, lum // 56)], 90 if claro else 255))
    return out


def fundo(luta=False):
    """O mundo atrás: só para julgar contraste."""
    rnd = random.Random(4)
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(0, H, 6):
        k = y / H
        d.rectangle([0, y, W, y + 5], fill=(int(30 + 26 * k), int(28 + 20 * k), int(36 + 10 * k)) if luta
                    else (int(58 + 30 * k), int(70 + 20 * k), int(74 - 14 * k)))
    if luta:
        for x in range(40, W, 176):                                            # as colunas do salão
            for yy in range(60, 372, 24):
                t = rnd.randint(-5, 5)
                d.rectangle([x, yy, x + 55, yy + 22], fill=(58 + t, 54 + t, 62 + t))
            d.rectangle([x - 8, 48, x + 63, 62], fill=(70, 65, 74))
            d.rectangle([x - 8, 356, x + 63, 372], fill=(70, 65, 74))
        for y in range(372, H, 28):
            for x in range(-(y % 56), W, 56):
                t = rnd.randint(-5, 5)
                d.rectangle([x, y, x + 54, y + 26], fill=(50 + t, 46 + t, 50 + t))
    else:
        for x in range(0, W, 24):
            topo = 300 + rnd.randint(-2, 2) * 12
            d.rectangle([x, topo, x + 23, H], fill=(50, 66 + rnd.randint(-4, 4), 40))
        im = Image.blend(im, Image.new("RGBA", im.size, (14, 12, 12, 255)), 0.55)
    return im


# --- peças do papel -------------------------------------------------------------------------------------------------

MIUDOS = {   # contorno do lugar vazio, a tinta apagada
    "cabeca": "..#####..|.#######.|#########|#########|##.....##|##.#.#.##|##.#.#.##|.#.....#.",
    "peito": "##.....##|###...###|#########|.#######.|.#######.|.#######.|.#######.|..#####..",
    "pernas": ".#######.|.#######.|.###.###.|.###.###.|.###.###.|.###.###.|.###.###.|.###.###.",
    "pes": ".........|.##...##.|.##...##.|.##...##.|.##...##.|###...###|####.####|####.####",
    "amuleto": "#.......#|#.......#|.#.....#.|..#...#..|...#.#...|...###...|..#####..|...###...",
    "anel": "...###...|...###...|..#####..|.##...##.|.#.....#.|.#.....#.|.##...##.|..#####..",
    "foice": ".#####...|#....##..|......##.|......##.|.....##..|....##...|...##....|..##.....",
    "vara": "........#|.......#.|......#.#|.....#..#|....#...#|...#....#|..#....##|.#.....##",
}


# Os símbolos da interface: uma cor só, sem item, arma nem classe. Ícone colorido na tela é sempre um item ou skill de verdade.
SIMBOLOS = {
    "personagem": "....#####....|...#######...|...#######...|...#######...|...#######...|....#####....|.....###.....|...#######...|"
                  ".###########.|#############|#############|#############|#############",
    "skills": "......#....#.|......#...###|.....###...#.|.....###.....|....#####....|..#########..|#############|..#########..|"
              "....#####....|.....###.....|.#...###.....|###...#......|.#....#......",
    "teclas": "###############|#.............#|#.##.##.##.##.#|#.##.##.##.##.#|#.............#|#.##.##.##.##.#|#.##.##.##.##.#|"
              "#.............#|#.##.#####.##.#|#.##.#####.##.#|#.............#|###############",
    "diario": "...........##|.........####|.......#####.|......###.##.|.....###.###.|....###.###..|...###.####..|...##.####...|"
              "...#.####....|...####......|..#..........|.#...........|#..##########",
    "oficios": "......###.....|.....#####....|....######....|...######.....|..######......|.######.......|########......|"
               "#####.###.....|####...###....|.##.....###...|.........###..|..........###.|...........###|............##",
    "golpe": ".........##|........###|.......###.|......###..|.....###...|#...###....|##.###.....|.####......|..###......|.##.##.....|##...##....",
    "guarda": "#####.#####|#####.#####|#####.#####|#####.#####|...........|#####.#####|.####.####.|.####.####.|..###.###..|...##.##...|"
              "....#.#....",
    "aberto": "######.####|#####..####|####..#####|####.######|####..#####|#####..####|.#####.###.|.####..###.|..###.###..|...##.##...|"
              ".....#.....",
}


def miudo(im, nome, x, y, cor=INK[3], esc=3):
    d = ImageDraw.Draw(im)
    for j, l in enumerate({**MIUDOS, **SIMBOLOS}[nome].split("|")):
        for i, c in enumerate(l):
            if c == "#":
                d.rectangle([x + i * esc, y + j * esc, x + i * esc + esc - 1, y + j * esc + esc - 1], fill=(*cor, 255))


def slot(im, x, y, item=None, vazio=None, n=None, tam=SLOT, realce=None):
    """O lugar de item no papel: moldura dupla a tinta (a do cartaz grande), fundo um tom mais escuro."""
    d = ImageDraw.Draw(im)
    d.rectangle([x, y, x + tam - 1, y + tam - 1], fill=(*mul(PAPEL, 0.90), 255), outline=(*(realce or INK[1]), 255))
    d.rectangle([x + 2, y + 2, x + tam - 3, y + tam - 3], outline=(*(realce or mul(PAPEL, 0.74)), 255))
    if item:
        im.alpha_composite(icone(item), (x + (tam - 32) // 2, y + (tam - 32) // 2))
    elif vazio:
        miudo(im, vazio, x + (tam - 27) // 2, y + (tam - 24) // 2, mul(PAPEL, 0.72))
    if n:
        conta(im, x + tam - 4, y + tam - 4, n)


def conta(im, x, y, n, cor=INK[0], halo=PAPEL):
    """A quantidade, no canto de baixo à direita (x, y), com contorno para não sumir no ícone."""
    s = str(n)
    x -= font.width(s)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            font.draw(im, x + dx, y - 9 + dy, s, halo)
    font.draw(im, x, y - 9, s, cor)


def tecla(im, x, y, s, metal=False):
    """A tecla escrita: chapinha de tinta (papel) ou de latão (luta)."""
    w = max(14, font.width(s) + 8)
    d = ImageDraw.Draw(im)
    d.rectangle([x - w // 2, y, x - w // 2 + w - 1, y + 13], fill=(*(STEEL[0] if metal else INK[0]), 255),
                outline=(*(BRASS[2] if metal else INK[1]), 255))
    font.draw(im, 0, y + 2, s, BRASS[4] if metal else CREAM, center=x)
    return w


def regua(im, x0, x1, y, s=None):
    d = ImageDraw.Draw(im)
    d.line([x0, y, x1, y], fill=(*INK[1], 255))
    d.line([x0, y + 2, x1, y + 2], fill=(*INK[3], 255))
    if s:
        w = font.width(s) + 12
        c = (x0 + x1) // 2
        d.rectangle([c - w // 2, y - 6, c + w // 2, y + 8], fill=(*PAPEL, 255))
        font.draw(im, 0, y - 4, s, INK[0], center=c)


def caderno(aba):
    """O livro aberto: capa de couro costurada, duas páginas, a lombada e as fitas (abas)."""
    im = fundo()
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 42, 24, 900, 516
    for i, nome in enumerate(("PERSONAGEM", "SKILLS", "TECLAS", "DIÁRIO", "OFÍCIOS")):   # as fitas saem da página da direita
        y, ativa = 66 + i * 58, nome == aba
        cor = RED if ativa else mul(RED, 0.55)
        fim = 946 if ativa else 934
        d.rectangle([880, y, fim, y + 41], fill=(*cor, 255))
        d.polygon([(fim, y), (fim + 9, y), (fim, y + 20), (fim + 9, y + 41), (fim, y + 41)], fill=(*cor, 255))
        d.line([880, y + 3, fim, y + 3], fill=(*mul(cor, 1.35), 255))
        d.line([880, y + 38, fim, y + 38], fill=(*mul(cor, 0.7), 255))
        sim = nome.lower().replace("á", "a").replace("í", "i")
        linhas = SIMBOLOS[sim].split("|")
        x = 921 - len(linhas[0]) + (5 if ativa else 0)
        miudo(im, sim, x + 1, y + 21 - len(linhas) + 1, mul(cor, 0.55), 2)      # a sombra do carimbo
        miudo(im, sim, x, y + 21 - len(linhas), CREAM if ativa else mul(CREAM, 0.80), 2)
    d.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], fill=(16, 9, 8, 255))
    rnd = random.Random(9)
    for y in range(y0, y1, 3):                                                 # couro
        for x in range(x0, x1, 3):
            d.rectangle([x, y, x + 2, y + 2], fill=(*HIDE[1 if rnd.random() < 0.8 else 2], 255))
    for x in range(x0 + 12, x1 - 12, 12):                                      # costura
        for y in (y0 + 3, y1 - 6):
            d.rectangle([x, y, x + 5, y + 1], fill=(*BRASS[2], 255))
    for cx, sx in ((x0, 1), (x1 - 1, -1)):                                      # cantoneiras de latão
        for cy, sy in ((y0, 1), (y1 - 1, -1)):
            for k in range(24):
                d.line([cx + sx * k, cy, cx + sx * k, cy + sy * (23 - k)], fill=(*BRASS[1 if k > 19 else 2], 255))
            d.rectangle([cx + sx * 6 - 1, cy + sy * 6 - 1, cx + sx * 6 + 1, cy + sy * 6 + 1], fill=(*BRASS[4], 255))
    lp = (x1 - x0 - 24) // 2
    for i, sem in enumerate((21, 22)):
        im.alpha_composite(folha(lp, y1 - y0 - 24, sem), (x0 + 12 + i * lp, y0 + 12))
    meio = (x0 + x1) // 2
    for k in range(18):                                                        # a sombra da lombada
        for s in (-1, 1):
            tira = Image.new("RGBA", (1, y1 - y0 - 27), (*INK[0], int(120 * (1 - k / 18) ** 2)))
            im.alpha_composite(tira, (meio + s * k, y0 + 13))
    return im


POSE = {"right_arm": (-18, 0, 4), "left_arm": (-18, 0, -4)}                    # segurar um item: a pose parada do Minecraft
PES, BLOCO, INCLINA = (263, 336), 104, 13                                      # o pé na tela (960x540), pixels por bloco, inclinação

#: o que o jogador veste no esboço: classe, arma, mão esquerda, duas mãos?
CONJUNTOS = {
    "escudo": ("Guerreiro, nível 50", "steel_short_sword", "ford_shield", False),
    "espadao": ("Guerreiro, nível 50", "ford_greatsword", None, True),
    "cajado": ("Mago, nível 50", "armillary_staff", None, False),
}


CAIXA = (56, 60, 470, 372)                                                    # onde o modelo é desenhado (960x540)
LUGARES = [(72, 112 + i * 56) for i in range(4)] + [(414, 112 + i * 56) for i in range(3)]


@lru_cache(None)
def corpo3d(conjunto):
    """As faces do jogador parado, com a arma e o escudo do mod na mão."""
    _, arma, esquerda, _ = CONJUNTOS[conjunto]
    previa.configurar()
    m = previa.matrizes({k: {"rotation": np.array(v, float)} for k, v in POSE.items() if k == "right_arm" or esquerda})
    faces = list(previa._faces({**m, "item_d": None})) + list(_arma(arma, m, {}))
    if esquerda:
        fs, disp = _modelo(esquerda)
        M = m["left_arm"] @ rig.hand_to_item(True, display=disp["thirdperson_lefthand"])
        for V, uv, n, t in fs:
            nn = M[:3, :3] @ n
            faces.append(((np.c_[V, np.ones(4)] @ M.T)[:, :3], uv, nn / np.linalg.norm(nn), t))
    return faces


def modelo(im, conjunto, giro, esc, suave=2):
    """O jogador 3D girado, por cima de `im` (a tela já ampliada `esc` vezes). A luz é a das telas do Minecraft: presa à tela, não ao corpo,
    então a frente nunca fica no escuro ao girar. Os lugares de equipar ficam na frente do modelo: uma arma grande não pode cobri-los."""
    x0, y0, x1, y1 = CAIXA
    k = esc * suave
    cw, ch = (x1 - x0) * k, (y1 - y0) * k
    cam = Camera(giro, INCLINA, BLOCO * k / 16, (0, 0, 0), (cw, ch))
    img, zb = np.zeros((ch, cw, 3)), np.full((ch, cw), -1e9)
    luzes = [np.array(v) / np.linalg.norm(v) for v in ((0.2, 1.0, 1.0), (-0.2, 1.0, 0.0))]
    for P, uv, n, tex in corpo3d(conjunto):
        v = cam.R @ n
        luz = min(1.0, 0.4 + 0.6 * sum(max(0.0, float(v @ q)) for q in luzes))
        th, tw = tex.shape[:2]

        def cor(a, b, luz=luz, tex=tex, tw=tw, th=th):
            t = tex[np.clip(np.floor(b - 1e-4), 0, th - 1).astype(int), np.clip(np.floor(a - 1e-4), 0, tw - 1).astype(int)]
            return t[..., :3] * luz, t[..., 3] / 255.0
        q = cam.project(P * 16.0)
        q[:, 0] += (PES[0] - (x0 + x1) / 2) * k
        q[:, 1] += (PES[1] - (y0 + y1) / 2) * k
        raster_into(img, zb, q, uv, cor)
    alfa = np.where(zb > -1e8, 1.0, 0.0)
    fora = np.dstack([img, alfa * 255]).clip(0, 255).astype(np.uint8)
    lugares = [im.crop([c * esc for c in (x, y, x + SLOT, y + SLOT)]) for x, y in LUGARES]
    im.alpha_composite(Image.fromarray(fora, "RGBA").resize((cw // suave, ch // suave), Image.BOX), (x0 * esc, y0 * esc))
    for (x, y), l in zip(LUGARES, lugares):
        im.paste(l, (x * esc, y * esc))
    return im


def base(im, giro):
    """O chão do modelo: a rosa a tinta gira junto com ele e é a alça de arrastar; a sombra segura o 3D no papel."""
    d = ImageDraw.Draw(im)
    x, y = PES
    achata = math.sin(math.radians(INCLINA))
    for k in range(7, 0, -1):
        camada = Image.new("RGBA", im.size)
        rx = 9 * k
        ImageDraw.Draw(camada).ellipse([x - rx, y - rx * achata * 1.3, x + rx, y + rx * achata * 1.3], fill=(*INK[0], 26))
        im.alpha_composite(camada)
    for r in (74, 82):
        d.ellipse([x - r, y - r * achata, x + r, y + r * achata], outline=(*INK[2 if r == 74 else 1], 255))
    for i in range(24):
        a = math.radians(i * 15 + giro)
        r0 = 64 if i % 6 == 0 else 70
        d.line([x + r0 * math.sin(a), y + r0 * math.cos(a) * achata, x + 82 * math.sin(a), y + 82 * math.cos(a) * achata], fill=(*INK[1], 255),
               width=2 if i % 6 == 0 else 1)
    for s in (-1, 1):                                                          # as setas de girar
        px = x + s * 98
        d.arc([x - 98, y - 98 * achata, x + 98, y + 98 * achata], 8 if s > 0 else 140, 40 if s > 0 else 172, fill=(*INK[1], 255), width=2)
        d.polygon([(px - 5, y + 4), (px + 5, y + 4), (px + s, y - 5)], fill=(*INK[1], 255))
    return im


@lru_cache(None)
def personagem(conjunto="escudo"):
    """A tela sem o modelo nem a rosa do chão, que mudam com o giro (`base`, `modelo`)."""
    classe, arma, esquerda, duas = CONJUNTOS[conjunto]
    im = caderno("PERSONAGEM")
    d = ImageDraw.Draw(im)
    e0, e1, d0, d1 = 70, 456, 488, 874                                       # as margens das duas páginas
    ce, cd = (e0 + e1) // 2, (d0 + d1) // 2
    font.draw(im, 0, 50, "O TOCADO", INK[0], 2, center=ce)
    texto(im, ce, 75, classe, INK[1], 15, "ma")
    regua(im, e0, e1, 98)
    for i, (v, s) in enumerate((("cabeca", "Cabeça"), ("peito", "Peito"), ("pernas", "Pernas"), ("pes", "Pés"))):
        slot(im, e0 + 2, 112 + i * 56, vazio=v)
        texto(im, e0 + 22, 153 + i * 56, s, INK[1], 12, "ma")
    for i, (v, s) in enumerate((("amuleto", "Amuleto"), ("anel", "Anel"), ("anel", "Anel"))):
        slot(im, e1 - 42, 112 + i * 56, vazio=v)
        texto(im, e1 - 22, 153 + i * 56, s, INK[1], 12, "ma")
    slot(im, ce - 142, 356, arma, tam=46, realce=RED)
    slot(im, ce + 96, 356, esquerda, vazio=None if esquerda or duas else "guarda", tam=46)
    if duas:                                                                   # a arma de duas mãos ocupa os dois lugares
        apagada = icone(arma)
        apagada.putalpha(apagada.getchannel("A").point(lambda v: v * 80 // 255))
        im.alpha_composite(apagada, (ce + 103, 363))
    texto(im, ce - 119, 404, "Mão direita", INK[1], 12, "ma")
    texto(im, ce + 119, 404, "Duas mãos" if duas else "Mão esquerda", INK[1], 12, "ma")
    texto(im, ce, 372, "Arraste para girar", INK[2], 13, "ma")
    regua(im, e0, e1, 424)
    for i, (a, b) in enumerate((("Vida", "443"), ("Ataque", "41"), ("Defesa", "12"), ("Crítico", "8%"))):
        x = e0 + 48 + i * 97
        font.draw(im, 0, 436, b, INK[0], 2, center=x)
        texto(im, x, 460, a, INK[1], 13, "ma")

    font.draw(im, 0, 50, "MOCHILA", INK[0], 2, center=cd)
    for i, s in enumerate(("Tudo", "Equipar", "Consumir", "Material", "Missão")):
        x = d0 + 38 + i * 77
        if i == 0:
            d.rectangle([x - 30, 75, x + 30, 92], fill=(*RED, 255))
        texto(im, x, 76, s, CREAM if i == 0 else INK[1], 14, "ma")
    regua(im, d0, d1, 98)
    itens = [("potion_life", 6), ("travel_bread", 12), ("iron_ingot", 34), ("veil_dust", 18), ("iron_war_axe", None), ("ford_dagger", None),
             ("steel_ingot", 9), ("metal_scrap", 41), ("salt", 7), ("quench_oil", 3), ("armillary_staff", None), ("veil_druse_fragment", 5)]
    for k in range(27):
        nome, n = itens[k] if k < len(itens) else (None, None)
        slot(im, d0 + 4 + (k % 9) * 42, 110 + (k // 9) * 42, nome, n=n, realce=RED if k == 4 else None)
    regua(im, d0, d1, 250, "NO CINTO")
    for i, (it, n, t) in enumerate((("potion_life", 4, "Z"), ("travel_bread", 5, "X"), (None, None, "4"), (None, None, "5"))):
        slot(im, d0 + 4 + i * 44, 266, it, n=n)
        tecla(im, d0 + 24 + i * 44, 309, t)
    for i, (it, v) in enumerate((("harvest_pick", None), (None, "foice"), ("smith_hammer", None), (None, "vara"))):
        slot(im, d1 - 176 + i * 44, 266, it, vazio=v)
    texto(im, d1 - 90, 308, "Ferramentas: vão à mão sozinhas", INK[1], 13, "ma")
    nota = folha(384, 126, 31, (222, 200, 152))                               # a ficha do item, um bilhete preso
    im.alpha_composite(nota, (d0 + 2, 336))
    d.rectangle([cd - 5, 332, cd + 4, 341], fill=(*mul(RED, 0.8), 255), outline=(*INK[0], 255))
    im.alpha_composite(icone("iron_war_axe", 64), (d0 + 14, 354))
    font.draw(im, d0 + 92, 352, "MACHADO DE FERRO", INK[0])
    texto(im, d0 + 92, 367, "Machado de uma mão, tier 1", INK[1], 14)
    texto(im, d0 + 92, 387, "Ataque físico 4", INK[0], 14)
    texto(im, d0 + 214, 387, "1 a menos que o da mão", RED, 14)
    texto(im, d0 + 92, 405, "Faz sangrar, e o sangue acumula", INK[0], 14)
    texto(im, d0 + 92, 425, "Força 3", VERDE, 14)
    texto(im, d0 + 160, 425, "Durabilidade 212 de 250", INK[1], 14)
    moeda = Image.open(TEX / "gui/coin.png").convert("RGBA").resize((16, 16), Image.NEAREST)
    im.alpha_composite(moeda, (d0 + 6, 474))
    font.draw(im, d0 + 28, 477, "1284", INK[0])
    texto(im, d1 - 4, 474, "12 de 27 lugares", INK[1], 14, "ra")
    return im


def teclas():
    im = caderno("TECLAS")
    d = ImageDraw.Draw(im)
    e0, e1, d0, d1 = 70, 456, 488, 874
    ce, cd = (e0 + e1) // 2, (d0 + d1) // 2
    font.draw(im, 0, 50, "TECLAS", INK[0], 2, center=ce)
    texto(im, ce, 75, "Arraste uma skill para uma tecla", INK[1], 15, "ma")
    regua(im, e0, e1, 98)
    P, T = 50, 46
    postas = {"1": ("skill_war_cry", None), "2": ("skill_hungry_blade", None), "3": ("skill_last_breath", None),
              "Q": ("skill_hurl", "skill_crushing_leap"), "E": ("skill_warrior_charge", "skill_crushing_blow"),
              "R": ("skill_plow", "skill_blood_strike"), "C": ("skill_unshakable", None), "V": (None, None)}
    cinto = {"4": None, "5": None, "Z": "potion_life", "X": "travel_bread"}
    dedo = {"1": "A", "Q": "A", "Z": "A", "2": "W", "3": "W", "X": "S", "E": "D", "R": "D", "C": "D", "V": "D", "4": "D", "5": "D", "F": "D"}
    linhas = (("12345", 0), ("QWER", 24), ("ASDF", 36), ("ZXCV", 60))
    for j, (ls, dx) in enumerate(linhas):
        for i, c in enumerate(ls):
            x, y = e0 + 26 + dx + i * P, 116 + j * P
            anda = c in "WASD"
            d.rectangle([x, y, x + T - 1, y + T - 1], fill=(*(INK[1] if anda else mul(PAPEL, 0.92)), 255), outline=(*INK[0], 255))
            d.rectangle([x + 2, y + 2, x + T - 3, y + T - 5], outline=(*(INK[2] if anda else mul(PAPEL, 0.76)), 255))
            if anda:
                font.draw(im, 0, y + 14, c, CREAM, 2, center=x + T // 2)
                continue
            a, b = postas.get(c, (cinto.get(c), None))
            if a:
                im.alpha_composite(icone(a), (x + 7, y + 6))
            if b:
                d.rectangle([x + T - 21, y + T - 21, x + T - 1, y + T - 1], fill=(*mul(PAPEL, 0.97), 255), outline=(*RED, 255))
                im.alpha_composite(icone(b, 32).resize((16, 16), Image.LANCZOS), (x + T - 19, y + T - 19))
            if c == "F":
                texto(im, x + T // 2, y + 17, "Usar", INK[0], 14, "ma")
            d.rectangle([x - 2, y - 2, x + 10, y + 11], fill=(*INK[0], 255))
            font.draw(im, 0, y + 1, c, CREAM, center=x + 5)
            if c in dedo:                                                      # a marca do dedo que ela tira do andar
                d.rectangle([x + 13, y - 1, x + 19, y + 3], fill=(*(OCRE if dedo[c] != "D" else (122, 54, 40)), 255))
    x, y = e0 + 26, 116 + 4 * P                                                # polegar
    for s, w, r in (("ALT", 74, "Esquiva"), ("ESPAÇO", 168, "Pular")):
        d.rectangle([x, y, x + w, y + 34], fill=(*mul(PAPEL, 0.92), 255), outline=(*INK[0], 255))
        d.rectangle([x + 2, y + 2, x + w - 2, y + 31], outline=(*mul(PAPEL, 0.76), 255))
        texto(im, x + w // 2, y + 13, r, INK[0], 14, "ma")
        w0 = font.width(s) + 6
        d.rectangle([x - 2, y - 2, x + w0, y + 11], fill=(*INK[0], 255))
        font.draw(im, x + 2, y + 1, s, CREAM)
        x += w + 6
    mx, my = e1 - 90, 184                                                      # o mouse
    d.rounded_rectangle([mx, my, mx + 72, my + 118], 30, fill=(*mul(PAPEL, 0.92), 255), outline=(*INK[0], 255), width=2)
    d.line([mx + 1, my + 48, mx + 71, my + 48], fill=(*INK[1], 255))
    d.line([mx + 36, my + 1, mx + 36, my + 48], fill=(*INK[1], 255))
    d.rounded_rectangle([mx + 31, my + 14, mx + 41, my + 34], 4, fill=(*INK[1], 255))
    miudo(im, "golpe", mx + 8, my + 18, INK[0], 2)
    miudo(im, "guarda", mx + 43, my + 18, INK[0], 2)
    for i in (0, 1):
        d.rectangle([mx - 7, my + 56 + i * 24, mx + 3, my + 76 + i * 24], fill=(*VERDE, 255), outline=(*INK[0], 255))
    texto(im, mx + 38, my + 66, "2 livres", VERDE, 13, "ma")
    regua(im, e0, e1, 370, "QUE DEDO CADA TECLA TIRA")
    for i, (cor, s) in enumerate((((122, 54, 40), "Indicador: enquanto aperta, não anda para a direita"),
                                  (OCRE, "Anelar e médio: perde a esquerda, a frente ou o recuo"),
                                  (VERDE, "Mouse e polegar: livres, o melhor lugar"))):
        d.rectangle([e0 + 4, 389 + i * 20, e0 + 14, 399 + i * 20], fill=(*cor, 255))
        texto(im, e0 + 22, 385 + i * 20, s, INK[0], 14)
    d.rectangle([e0 + 2, 456, e0 + 184, 480], fill=(*RED, 255))
    texto(im, e0 + 93, 460, "Tenho botões laterais", CREAM, 14, "ma")
    d.rectangle([e1 - 184, 456, e1 - 2, 480], outline=(*INK[1], 255))
    texto(im, e1 - 93, 460, "Voltar ao sugerido", INK[1], 14, "ma")

    font.draw(im, 0, 50, "SKILLS APRENDIDAS", INK[0], 2, center=cd)
    texto(im, cd, 75, "Toda tecla leva uma skill, ou duas", INK[1], 15, "ma")
    regua(im, d0, d1, 98)
    todas = ["skill_warrior_charge", "skill_crushing_blow", "skill_war_cry", "skill_hurl", "skill_plow", "skill_crushing_leap", "skill_blood_strike",
             "skill_hungry_blade", "skill_last_breath", "skill_unshakable", "skill_shield_bash", "skill_bulwark_advance"]
    onde = ["E", "E", "1", "Q", "R", "Q", "R", "2", "3", "C", None, None]
    for k, (s, t) in enumerate(zip(todas, onde)):
        x, y = d0 + 18 + (k % 6) * 60, 112 + (k // 6) * 64
        slot(im, x, y, s, tam=44, realce=RED if k in (0, 1) else None)
        if t:
            tecla(im, x + 22, y + 46, t)
    regua(im, d0, d1, 252, "A TECLA E")
    for i, (s, n, sub) in enumerate((("skill_warrior_charge", "Investida", "abre"), ("skill_crushing_blow", "Golpe Esmagador", "arremata"))):
        x = d0 + 40 + i * 196
        slot(im, x + 26, 272, s, tam=56, realce=RED)
        im.alpha_composite(icone(s, 32), (x + 38, 284))
        texto(im, x + 54, 332, n, INK[0], 15, "ma", True)
        texto(im, x + 54, 350, sub, INK[1], 14, "ma")
    d.line([cd - 34, 300, cd + 34, 300], fill=(*INK[0], 255), width=3)
    d.polygon([(cd + 26, 290), (cd + 42, 300), (cd + 26, 311)], fill=(*INK[0], 255))
    for i, l in enumerate(("Primeiro toque: Investida.", "Segundo toque: Golpe Esmagador, no alvo aberto.",
                           "Recarregou a primeira, a tecla volta para ela.")):
        texto(im, d0 + 22, 384 + i * 21, l, INK[0], 15)
    texto(im, d0 + 22, 458, "Quem prefere uma skill por tecla deixa a segunda vazia.", INK[1], 14)
    return im


# --- peças do metal -------------------------------------------------------------------------------------------------

def casa(im, x, y, s, tecla_, recarga=0.0, seg=None, acesa=False, tam=SLOT):
    """O lugar de skill na luta: aço escuro, filete de latão, a segunda skill na orelha de cima."""
    d = ImageDraw.Draw(im)
    if acesa:
        for k, a in ((5, 50), (4, 90), (3, 150)):
            im.alpha_composite(Image.new("RGBA", (tam + 2 * k, tam + 2 * k), (*BRASS[3], a)), (x - k, y - k))
    d.rectangle([x - 2, y - 2, x + tam + 1, y + tam + 1], fill=(18, 14, 20, 255))
    d.rectangle([x - 1, y - 1, x + tam, y + tam], outline=(*(BRASS[4] if acesa else STEEL[1]), 255))
    d.rectangle([x, y, x + tam - 1, y + tam - 1], fill=(30, 29, 36, 255))
    if s:
        im.alpha_composite(icone(s), (x + (tam - 32) // 2, y + (tam - 32) // 2))
    if recarga:
        h = int(tam * recarga)
        im.alpha_composite(Image.new("RGBA", (tam, h), (10, 9, 14, 185)), (x, y + tam - h))
    if seg:
        font.draw(im, 0, y + tam // 2 - 9, seg, (240, 236, 226), 2, center=x + tam // 2)
    if tecla_:
        tecla(im, x + tam // 2, y + tam - 4, tecla_, True)


def orelha(im, x, y, s, recarga=0.0, tam=SLOT):
    """A outra skill da tecla, no canto de cima; escurecida pelo que falta da recarga dela."""
    ImageDraw.Draw(im).rectangle([x + tam - 11, y - 9, x + tam + 9, y + 11], fill=(18, 14, 20, 255), outline=(*BRASS[2], 255))
    im.alpha_composite(icone(s, 32).resize((16, 16), Image.LANCZOS), (x + tam - 9, y - 7))
    if recarga:
        h = round(18 * recarga)
        im.alpha_composite(Image.new("RGBA", (18, h), (10, 9, 14, 185)), (x + tam - 10, y + 10 - h))


def barra(im, x, y, w, h, cheio, cor, s=None, vira=False):
    d = ImageDraw.Draw(im)
    d.rectangle([x - 2, y - 2, x + w + 1, y + h + 1], fill=(18, 14, 20, 255))
    d.rectangle([x - 1, y - 1, x + w, y + h], outline=(*STEEL[2], 255))
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(28, 25, 32, 255))
    k = int(w * cheio)
    a = x + w - k if vira else x
    for j in range(h):
        d.line([a, y + j, a + k - 1, y + j], fill=(*mul(cor, 1.35 if j < 2 else 1.0 if j < h * 0.6 else 0.72), 255))
    ponta = x - 6 if not vira else x + w + 1
    d.rectangle([ponta, y - 3, ponta + 4, y + h + 2], fill=(*BRASS[2], 255), outline=(18, 14, 20, 255))
    if s:
        font.draw(im, 0, y + (h - 9) // 2, s, (244, 240, 230), center=x + w // 2)


def luta():
    im = fundo(True)
    d = ImageDraw.Draw(im)
    c = W // 2
    f = Image.open(TEX / "gui/boss_bar.png").convert("RGBA")                    # a barra do Campeão, a que já está no jogo
    im.alpha_composite(f.crop((0, 0, 240, 15)).resize((480, 30), Image.NEAREST), (c - 240, 30))
    im.alpha_composite(f.crop((0, 16, 34 + 130, 31)).resize((328, 30), Image.NEAREST), (c - 240, 30))
    font.draw(im, 0, 14, "O CAMPEÃO CAÍDO", (232, 224, 208), center=c + 20)
    vulto = Image.new("RGBA", (W, H))                                          # o vulto do chefe, só para a escala
    v = ImageDraw.Draw(vulto)
    bx, by, e = c - 40, 132, 5
    for r in ((4, 0, 11, 7), (4, 8, 11, 19), (0, 8, 3, 19), (12, 8, 15, 19), (4, 20, 7, 31), (8, 20, 11, 31), (-2, 12, -1, 38), (3, 8, 12, 27)):
        v.rectangle([bx + r[0] * e, by + r[1] * e, bx + (r[2] + 1) * e - 1, by + (r[3] + 1) * e - 1], fill=(20, 16, 24, 255))
    v.rectangle([bx + 5 * e, by + 4 * e, bx + 6 * e, by + 4 * e + 3], fill=(233, 190, 250, 255))
    v.rectangle([bx + 9 * e, by + 4 * e, bx + 10 * e, by + 4 * e + 3], fill=(233, 190, 250, 255))
    im.alpha_composite(vulto)
    miudo(im, "aberto", c - 10, 103, (18, 14, 20), 2)                           # guarda quebrada: dá para arrematar
    miudo(im, "aberto", c - 11, 102, BRASS[4], 2)
    my = 296                                                                   # perto da mira, o que decide a esquiva
    for a, b in (((c - 7, my), (c - 3, my)), ((c + 3, my), (c + 7, my)), ((c, my - 7), (c, my - 3)), ((c, my + 3), (c, my + 7))):
        d.line([a, b], fill=(240, 240, 236, 255), width=2)
    d.arc([c - 26, my - 26, c + 26, my + 26], 35, 145, fill=(18, 14, 20, 255), width=6)
    d.arc([c - 25, my - 25, c + 25, my + 25], 60, 144, fill=(224, 184, 58, 255), width=4)

    y = 474
    larg = 8 * 46 + 2 * 14 - 6
    x0 = c - larg // 2
    d.rectangle([x0 - 14, y - 10, x0 + larg + 13, y + 52], fill=(24, 21, 28, 225), outline=(18, 14, 20, 255))
    d.rectangle([x0 - 12, y - 8, x0 + larg + 11, y + 50], outline=(*BRASS[1], 255))
    x = x0
    # tecla: (mostra, tecla, recarga, segundos, a outra skill, recarga da outra, acesa)
    grupos = ((("skill_war_cry", "1", 0, None, None, 0, False), ("skill_hungry_blade", "2", 0.55, "11", None, 0, False),
               ("skill_last_breath", "3", 0, None, None, 0, False)),
              (("skill_hurl", "Q", 0, None, "skill_crushing_leap", 0, False), ("skill_crushing_blow", "E", 0, None, "skill_warrior_charge", 0.85, True),
               ("skill_blood_strike", "R", 0, None, "skill_plow", 0.4, True)),
              (("skill_unshakable", "C", 0, None, None, 0, False), (None, "V", 0, None, None, 0, False)))
    orelhas = []
    for g in grupos:
        for s, t, r, n, outra, ro, acesa in g:
            casa(im, x, y, s, t, r, n, acesa)
            if outra:
                orelhas.append((x, outra, ro))
            x += 46
        x += 14
    for xo, outra, ro in orelhas:
        orelha(im, xo, y, outra, ro)
    barra(im, x0 - 8, y - 32, larg // 2 + 2, 14, 0.62, (179, 38, 30), "275 / 443")
    barra(im, c + 10, y - 32, larg // 2 + 2, 14, 0.55, (224, 184, 58), "68 / 124", True)
    for i, (s, t, n) in enumerate((("potion_life", "Z", 4), ("travel_bread", "X", 5))):
        xx = x0 + larg + 34 + i * 44
        casa(im, xx, y + 4, s, t, tam=36)
        conta(im, xx + 35, y + 15, n, (244, 240, 230), (18, 14, 20))
    casa(im, x0 - 74, y + 4, None, None, tam=36)
    miudo(im, "guarda", x0 - 67, y + 8, BRASS[4], 2)
    d.rounded_rectangle([x0 - 63, y + 33, x0 - 49, y + 51], 6, fill=(*STEEL[0], 255), outline=(*BRASS[2], 255))
    d.rectangle([x0 - 55, y + 35, x0 - 51, y + 41], fill=(*BRASS[4], 255))
    return im


def combos():
    """Três momentos da barra do Mago: a tecla só muda pelo toque do jogador, e o que combina com o estado do alvo acende."""
    im = Image.new("RGBA", (W, 384), (34, 31, 38, 255))
    d = ImageDraw.Draw(im)
    claro, fraco = (240, 236, 226), (176, 168, 156)
    TREMOR, FOGO, AR = "skill_tremor", "skill_fireball", "skill_whirlwind"
    # tecla: (mostra, recarga, segundos, a outra skill, recarga da outra, estado que ela aproveita)
    parada = {"M": ("skill_wind_blade",), "1": ("skill_arcane_bolt",), "2": ("skill_arcane_barrier",), "3": (None,),
              "Q": ("skill_water_bubble", 0, None, TREMOR), "E": (FOGO, 0, None, AR), "R": ("skill_arcane_blast", 0, None, "skill_ley_line"),
              "C": ("skill_stone_lance",), "V": ("skill_rune_swarm",)}
    momentos = (
        ("TUDO PRONTO", ("Cada tecla mostra a primeira.", "A segunda espera na orelha."), (), {}),
        ("A BOLA DE FOGO ACERTOU", ("O alvo queima, e vento combina.", "Duas opções: E ou botão direito."), ("burning",),
         {"E": (AR, 0, None, FOGO, 0.8, "burning"), "M": ("skill_wind_blade", 0, None, None, 0, "burning")}),
        ("A BOLHA PRENDEU", ("O alvo está no ar: terra esmaga,", "e o Enxame dói mais. Três opções."), ("airborne",),
         {"Q": (TREMOR, 0, None, "skill_water_bubble", 0.8, "airborne"), "C": ("skill_stone_lance", 0, None, None, 0, "airborne"),
          "V": ("skill_rune_swarm", 0, None, None, 0, "airborne")}))

    def estado(nome, x, y):
        d.rectangle([x, y, x + 19, y + 19], fill=(18, 14, 20, 255), outline=(*BRASS[4], 255))
        im.alpha_composite(Image.open(TEX / "mob_effect" / f"{nome}.png").convert("RGBA").resize((16, 16), Image.LANCZOS), (x + 2, y + 2))
    for i, (titulo, linhas, estados, muda) in enumerate(momentos):
        y = 14 + i * 124
        d.rectangle([12, y, W - 13, y + 111], fill=(24, 21, 28, 255), outline=(*BRASS[1], 255))
        font.draw(im, 30, y + 26, f"{i + 1}. {titulo}", BRASS[4])
        for k, l in enumerate(linhas):
            texto(im, 30, y + 46 + k * 19, l, claro, 14)
        bx, by = 296, y + 38                                                   # o alvo, com o que está nele
        for r in ((8, 0, 23, 15), (8, 16, 23, 39), (0, 16, 7, 37), (24, 16, 31, 37), (8, 40, 23, 63)):
            d.rectangle([bx + r[0], by + r[1], bx + r[2], by + r[3]], fill=(84, 78, 92, 255))
        for k, e in enumerate(estados):
            estado(e, bx + 16 - 11 * len(estados) + k * 22 + 1, y + 12)
        x, y0 = 372, y + 38
        orelhas, cantos = [], []
        for grupo in ("M", "123", "QER", "CV"):
            for t in grupo:
                v = muda.get(t, parada[t])
                s, r, n, outra, ro, est = (*v, *(None, 0, None, None, 0, None)[len(v):])
                casa(im, x, y0, s, None if t == "M" else t, r, n, bool(est))
                if t == "M":
                    d.rounded_rectangle([x + 13, y0 + 30, x + 27, y0 + 48], 6, fill=(*STEEL[0], 255), outline=(*BRASS[2], 255))
                    d.rectangle([x + 21, y0 + 32, x + 25, y0 + 38], fill=(*BRASS[4], 255))
                if outra:
                    orelhas.append((x, outra, ro))
                if est:
                    cantos.append((est, x - 9))
                x += 58
            x += 14
        for xo, outra, ro in orelhas:
            orelha(im, xo, y0, outra, ro)
        for est, xo in cantos:
            estado(est, xo, y0 - 9)
    return im


def ampliar(im):
    return im.convert("RGBA").resize((im.width * 2, im.height * 2), Image.NEAREST)


def com_modelo(conjunto="escudo", giro=-28):
    return modelo(ampliar(base(personagem(conjunto).copy(), giro)), conjunto, giro, 2)


def _quadro(cg):
    c, g = cg
    return modelo(base(personagem(c).copy(), g), c, g, 1, 3).convert("RGB").crop((54, 40, 470, 424))


def girar():
    """A página da esquerda com o modelo dando uma volta em cada conjunto."""
    voltas = [(c, g - 28) for c in CONJUNTOS for g in range(0, 360, 12)]
    with ProcessPoolExecutor(3) as ex:
        quadros = list(ex.map(_quadro, voltas, chunksize=30))
    n = len(quadros) // len(CONJUNTOS)
    paleta = Image.new("RGB", (quadros[0].width, quadros[0].height * len(CONJUNTOS)))
    for i in range(len(CONJUNTOS)):
        paleta.paste(quadros[i * n + 4], (0, i * quadros[0].height))
    paleta = paleta.quantize(200, dither=Image.Dither.NONE)
    qs = [q.quantize(palette=paleta, dither=Image.Dither.NONE) for q in quadros]
    qs[0].save(OUT / "girar.gif", save_all=True, append_images=qs[1:], duration=80, loop=0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    telas = {"personagem": com_modelo, "teclas": lambda: ampliar(teclas()), "luta": lambda: ampliar(luta()),
             "combos": lambda: ampliar(combos())}
    for nome in sys.argv[1:] or (*telas, "girar"):
        if nome == "girar":
            girar()
        else:
            telas[nome]().convert("RGB").save(OUT / f"{nome}.png", optimize=True)
        print(OUT / nome)


if __name__ == "__main__":
    main()
