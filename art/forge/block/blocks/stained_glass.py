"""Vitral (prova da fábrica, FORJA_ITENS_V3 5.7.3): janela de vidro tingido em losangos de chumbo, com caixilho
de madeira escura. Janelas iguais emendam: o caixilho só existe onde a janela acaba, e a malha de chumbo e as
cores continuam de um bloco ao outro (uma vidraça grande, sem grade).

Prova: ctm com as duas camadas, translúcido. Receita (RECEITAS.md, "vidro e parede", vidro tingido / vitral):
    pattern  folha 64x64 (4x4 blocos): malha de chumbo em losango (opaca, período 8, fecha em cada bloco) sobre
             vidro de cor (alfa ~0,5, reflexo do glass_block que fecha em 16 texels): campo safira, uma roseta
             (âmbar, rubi, esmeralda) e uma flor pequena (vidro claro e âmbar) por folha. Os losangos
             atravessam a borda do bloco: a janela grande é uma vidraça só. A folha é 4x4 e não 2x2 porque a
             roseta precisa de campo em volta para ler (em 2x2 virava faixas diagonais, cara de losango de
             arlequim)
    connect  connect_set(caixilho) sem miolo: madeira escura de 1 px por fora e o filete de chumbo de 1 px por
             dentro (o chumbo do caixilho e o da malha são a mesma cor, então a malha "nasce" do caixilho), mais
             um botão âmbar nos cantos do desenho `single` (só aparece nos 4 cantos da janela inteira)
Ponto focal: a roseta (âmbar no meio de rubi); o campo azul, o chumbo e a madeira ficam escuros e calmos.
Janela 1x1: `isolated` = a roseta centrada (recorte da folha em volta dela); numa janela maior o padrão segue
a posição (módulo 4), sem centrar.

Revisão 2026-11-26: no jogo ele tremia com a câmera; era o motor ctm desenhando o padrão e o caixilho como
quads translúcidos coplanares (a ordem mudava ao girar). O install agora compõe as duas camadas numa folha só.
"""
import numpy as np
from PIL import Image

from forge.block.ctm import connect_set, material_tile

META = dict(name="Vitral", name_en="Stained glass window", kind="ctm", sound="glass", glass=True,
            render_type="minecraft:translucent",
            desc="Vidro tingido em losangos de chumbo, com caixilho de madeira. Vitrais iguais emendam.")

# vidro de vitral (escuro -> claro); a cor lê pela luz que passa, então rampas saturadas e não muito escuras
SAPPHIRE = [(18, 30, 74), (30, 52, 120), (48, 82, 168), (92, 128, 206), (168, 196, 238)]
RUBY = [(70, 14, 22), (116, 24, 34), (162, 40, 46), (204, 82, 78), (238, 150, 136)]
AMBER = [(120, 66, 10), (176, 108, 20), (222, 156, 40), (246, 200, 92), (255, 236, 170)]
EMERALD = [(14, 54, 34), (24, 88, 56), (40, 128, 80), (92, 172, 120), (170, 220, 180)]
LEAD = (34, 34, 40, 255)
WOOD = [(24, 16, 12), (38, 26, 18), (54, 38, 26), (72, 52, 36), (92, 68, 46)]

PERIOD = 8          # lado da malha de losangos (texels); 16 é múltiplo, então a malha fecha em cada bloco
OPACITY = 0.52      # alfa do vidro de cor (o chumbo e o caixilho são opacos)
BLOCKS = 4          # a folha do padrão cobre 4x4 blocos (64x64): a roseta precisa de espaço em volta para ler

# vidro claro quente (o "vidro velho" entre as cores): deixa ver através e dá respiro ao desenho
CLEAR = [(96, 92, 72), (140, 136, 112), (186, 182, 156), (222, 218, 194), (246, 244, 228)]
COLORS = (SAPPHIRE, RUBY, AMBER, EMERALD, CLEAR)
ALPHA = (OPACITY, OPACITY, OPACITY, OPACITY, 0.34)
FIELD, ROSE, HEART, LEAF, LIGHT = range(5)


def cell_color(i, j, n):
    """Cor do losango (i, j) numa folha de n x n losangos: campo safira; roseta grande em (0, 0) (coração
    âmbar, pétalas de rubi, folhas de esmeralda, pontas de rubi) e uma flor pequena em (n/2, n/2) (centro de
    vidro claro, pétalas âmbar)."""
    h = n // 2
    di, dj = (i + h) % n - h, (j + h) % n - h            # distância à roseta, com volta
    ei, ej = (i % n) - h, (j % n) - h                    # distância à flor pequena
    d = abs(di) + abs(dj)
    if d == 0:
        return HEART
    if d == 1:
        return ROSE
    if abs(di) == 1 and abs(dj) == 1:
        return LEAF
    if d == 2:
        return ROSE                                      # as 4 pontas da roseta
    e = abs(ei) + abs(ej)
    if e == 0:
        return LIGHT
    if e == 1:
        return HEART
    return FIELD


def _glass_sheet():
    """Vidro colorido por losango, com o reflexo do material glass_block (contínuo entre blocos)."""
    size = 16 * BLOCKS
    tiles = [np.asarray(material_tile("glass_block", ramp, size=size, seed=3 + i, opacity=al, streaks=True,
                                      rim=False), float) for i, (ramp, al) in enumerate(zip(COLORS, ALPHA))]
    yy, xx = np.mgrid[0:size, 0:size]
    # coordenadas do losango: a = x + y, b = x - y; chumbo nos múltiplos de PERIOD
    a, b = xx + yy + 0.5, xx - yy + size + 0.5
    n = size // PERIOD                                    # losangos por período da folha, em cada direção
    ii = np.floor(a / PERIOD).astype(int) % n
    jj = np.floor(b / PERIOD).astype(int) % n
    idx = np.vectorize(lambda i, j: cell_color(i, j, n))(ii, jj)
    out = np.zeros((size, size, 4), float)
    for k, t in enumerate(tiles):
        out[idx == k] = t[idx == k]
    # cada losango um pouco mais claro na metade de cima (a luz vem de cima)
    fa = (a % PERIOD) / PERIOD
    out[..., :3] *= (1.0 + 0.12 * (0.5 - fa))[..., None]
    lead = ((xx + yy) % PERIOD == 0) | ((xx - yy) % PERIOD == 0)
    out[lead] = LEAD
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def _frame():
    """Régua horizontal do caixilho (16x16; connect_set usa as 2 linhas de cima e as 2 de baixo): madeira
    escura com veio por fora, filete de chumbo por dentro."""
    wood = np.asarray(material_tile("wood", WOOD, size=16, seed=7, contrast=0.3), np.uint8).copy()
    wood[..., 3] = 255
    wood[1] = LEAD
    wood[14] = LEAD
    return Image.fromarray(wood, "RGBA")


def _corner_jewels(connect):
    """Um botão âmbar com aro de chumbo nos 4 cantos de dentro do caixilho, só no desenho `single`: no método
    compacto o quadrante `single` só aparece onde a janela acaba nos dois lados, então os botões marcam os
    cantos da janela inteira, de qualquer tamanho."""
    img = np.asarray(connect["single"]).copy()
    for cx in (2, 13):
        for cy in (2, 13):
            img[cy, cx] = (246, 190, 70, 235)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                x, y = cx + dx, cy + dy
                if 2 <= x <= 13 and 2 <= y <= 13:
                    img[y, x] = LEAD
    connect["single"] = Image.fromarray(img, "RGBA")
    return connect


def _rose_tile(sheet):
    """16x16 centrado no coração da roseta (losango (0, 0): a = x + y em 0..8, perto de x = 4, y = 0 da
    folha, com volta)."""
    a = np.roll(np.asarray(sheet), (8, 4), axis=(0, 1))
    return Image.fromarray(a[0:16, 0:16].copy(), "RGBA")


def build():
    connect = _corner_jewels(connect_set(_frame(), None, None, width=2))
    sheet = _glass_sheet()
    return dict(pattern=(sheet, (BLOCKS, BLOCKS)), connect=connect, isolated=_rose_tile(sheet))
