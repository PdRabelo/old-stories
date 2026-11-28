"""Enxaimel (lote C2, caso de teste do `ctm`: padrão multibloco + borda conectada): reboco de cal cor de creme
com vigas de carvalho escuro. O padrão 2x2 desenha um painel com o X (cruz de Santo André), o montante à
esquerda, a frechal em cima e uma travessa no meio que passa pelo cruzamento do X; a borda conectada fecha a
parede com vigas em volta, em qualquer tamanho.

Revisão 2 (feedback do jogo, 2026-11-26: "branca demais, falta detalhe"; o tremido era o motor ctm):
- reboco creme quente e mais escuro (não branco), com escorrido de chuva sob as vigas, sujeira na base de
  da parede (um buraco de reboco caído mostrando o pau-a-pique foi testado: a 16 px lia como mancha);
- vigas de 3 px com veio, luz na aresta de cima e sombra de 1 px no reboco embaixo/à direita;
- cavilhas (pinos de madeira, 1 texel escuro) nos encontros das vigas;
- diagonal com 1 px de antisserrilhado (meio-tom entre a viga e o reboco), sem a escada dura de 2 px.

Receita (RECEITAS.md, "vidro e parede"): o desenho grande está no padrão (o X que nenhum bloco sozinho mostra);
a borda só existe onde a parede acaba, então uma parede 5x3 tem moldura e Xs sem costura.
"""
import numpy as np
from PIL import Image

from forge.block.core import Tile
from forge.block.ctm import connect_set

META = dict(name="Enxaimel", name_en="Half-timber wall", kind="ctm", sound="wood",
            render_type="minecraft:cutout", desc="Reboco de cal com vigas escuras em X. Emenda em paredes.")

PLASTER = [(128, 114, 90), (162, 148, 120), (194, 180, 150), (216, 204, 176), (232, 224, 200)]
BEAM = [(24, 16, 12), (38, 26, 18), (56, 38, 26), (76, 54, 36), (98, 72, 50)]
N = 32
W = 3              # largura das vigas (texels)


def _plaster(n):
    t = Tile("half_timber_plaster", size=n, color="free", material="plaster", hue_shift=(-6, 8))
    t.fill(PLASTER, level=0.55)
    t.vary(t.c.clusters(period=8, seed=5, levels=3, min_size=4), 0.3)
    t.vary(t.c.noise(period=4, seed=11), 0.18)
    t.speckle(0.03, -0.9, seed=9)
    t.speckle(0.015, 0.6, seed=21)
    t.bake()
    return np.asarray(t.image().convert("RGBA")).astype(float)


def _wood(n, axis="x", seed=1):
    t = Tile("half_timber_beam", size=n, color="free", material="plank", hue_shift=(-8, 6))
    t.fill(BEAM, level=0.52)
    t.vary(t.c.grain_lines(np.ones((n, n), int), spacing=2.0, wave=0.6, seed=seed, axis=axis), 0.5)
    t.vary(t.c.clusters(period=4, seed=seed + 3, levels=3, min_size=2), 0.22)
    t.bake()
    return np.asarray(t.image().convert("RGBA")).astype(float)


def _coverage(fn, n, ss=4):
    """Fração de cada texel dentro da forma (fn(x, y) -> bool em coordenadas contínuas), com ss x ss amostras."""
    o = (np.arange(ss) + 0.5) / ss
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    acc = np.zeros((n, n))
    for dy in o:
        for dx in o:
            acc += fn(xx + dx, yy + dy)
    return acc / (ss * ss)


def pattern():
    """Folha 32x32 (2x2 blocos): montante (x 0-2), frechal (y 0-2) e o X de canto a canto. (Uma travessa no
    meio foi testada: com o padrão 2x2 ela cai em todo bloco e a parede vira escada.)"""
    n = N
    img = _plaster(n)
    wood_h, wood_v = _wood(n, "x", 3), _wood(n, "y", 4)
    yy, xx = np.mgrid[0:n, 0:n]
    # reboco: escorrido sob a frechal e a travessa, sujeira na base de cada meio painel
    streak = ((xx * 7 + 3) % 5 == 0) & (((yy - W) % 16) < 4 + (xx * 13 % 4))
    img[streak, :3] *= 0.9
    d = 31 - yy
    img[d < 4, :3] *= (0.84 + 0.04 * d[d < 4])[:, None]
    # vigas
    h = W / 2.0
    d1 = _coverage(lambda x, y: np.abs(x - y) / np.sqrt(2) <= h - 0.25, n)
    d2 = _coverage(lambda x, y: np.abs(x + y - n) / np.sqrt(2) <= h - 0.25, n)
    diag = np.maximum(d1, d2)
    post = xx < W
    rail = yy < W
    straight = post | rail
    beam = straight | (diag >= 0.5)
    # sombra de 1 texel no reboco embaixo e à direita das vigas
    shadow = np.zeros_like(beam)
    shadow[1:, 1:] = beam[:-1, :-1]
    shadow[1:, :] |= beam[:-1, :]
    shadow &= ~beam
    img[shadow, :3] *= 0.74
    # diagonal: inteira onde cobre >= 75%, meio-tom (antisserrilhado) entre 30% e 75%
    full = diag >= 0.75
    half_m = (diag >= 0.3) & ~full & ~straight
    img[full] = wood_h[full]
    img[half_m, :3] = img[half_m, :3] * 0.45 + wood_h[half_m, :3] * 0.55
    img[post] = wood_v[post]
    img[rail] = wood_h[rail]
    # luz na aresta de cima das vigas horizontais e à esquerda do montante
    img[yy == 0, :3] = np.minimum(img[yy == 0, :3] * 1.25, 255)
    img[(xx == 0) & ~rail, :3] = np.minimum(img[(xx == 0) & ~rail, :3] * 1.2, 255)
    # cavilhas: pinos nos encontros (canto, pés e cabeças das diagonais, cruzamento do X)
    for x, y in ((1, 1), (3, 1), (1, 3), (29, 1), (1, 29), (16, 15), (15, 16)):
        img[y, x, :3] = (18, 12, 9)
    out = Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8), "RGBA")
    return out.convert("RGB").quantize(40, method=Image.Quantize.MEDIANCUT).convert("RGBA")


def build():
    frame_h = Image.fromarray(np.clip(_wood(16, "x", 7), 0, 255).astype(np.uint8), "RGBA")
    frame_v = Image.fromarray(np.clip(_wood(16, "y", 8), 0, 255).astype(np.uint8), "RGBA")
    return dict(pattern=(pattern(), (2, 2)), connect=connect_set(frame_h, frame_v, None, width=2))
