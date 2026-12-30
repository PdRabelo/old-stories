"""O pincel das peças: ruído, relevo iluminado por rampa e a peça que estica (a `nine_slice` do Minecraft)."""
from __future__ import annotations

import json

import numpy as np
from PIL import Image

from forge.gui.boss_bar import BRASS, HIDE, STEEL
from forge.poster.ink import CREAM, INK, RED

NOITE = (18, 14, 20)                                                            # o contorno do metal
PAPEL = [(186, 164, 122), (208, 189, 148), (222, 206, 167), (232, 218, 182), (238, 227, 196)]
VELHO = [(150, 118, 72), (186, 154, 102), (208, 180, 126), (222, 200, 152), (231, 213, 170)]   # o papel da ficha
COURO = [(22, 12, 12), (36, 20, 19), (52, 28, 25), (70, 37, 32), (92, 50, 41), (122, 72, 56)]
ACO = [(26, 26, 33), *STEEL]
LATAO = [(34, 20, 14), *BRASS, (252, 234, 178)]
PANO = [(62, 12, 12), (92, 20, 17), (120, 28, 21), (146, 38, 27), (176, 58, 40)]            # a fita e o botão vermelho
VERDE, OCRE, FERRUGEM = (62, 98, 52), (158, 104, 30), (122, 54, 40)


def mul(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def ruido(h, w, passo, rng):
    """Ruído suave (0 a 1) com manchas de uns `passo` pixels."""
    gh, gw = int(h / passo) + 3, int(w / passo) + 3
    g = rng.random((gh, gw))
    y, x = np.mgrid[0:h, 0:w] / passo
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
    b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def fbm(h, w, passos, rng):
    t = sum(ruido(h, w, p, rng) * k for p, k in passos)
    return t / sum(k for _, k in passos)


def borda(h, w):
    """Distância até a beirada (0 na linha de fora)."""
    y, x = np.mgrid[0:h, 0:w]
    return np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))


def relevo(alt, rampa, base=0.5, forca=0.18, luz=(-0.7, -1.0)):
    """Mapa de altura -> cor. A luz vem de cima, um pouco da esquerda, como nos itens."""
    gy, gx = np.gradient(alt.astype(float))
    s = np.clip(base + forca * (gx * -luz[0] + gy * -luz[1]), 0, 1)              # subida virada para a luz clareia
    r = np.array(rampa, np.uint8)
    return r[np.clip((s * len(rampa)).astype(int), 0, len(rampa) - 1)]


def imagem(rgb, alfa=None):
    h, w = rgb.shape[:2]
    a = np.full((h, w), 255, np.uint8) if alfa is None else (np.asarray(alfa) * 255).clip(0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a]).astype(np.uint8), "RGBA")


class Peca:
    """Um sprite da interface. `borda`: estica como a nine_slice do Minecraft (cantos fixos, lados e miolo repetidos).
    `repete`: repete inteira. Sem nenhum dos dois, tamanho único."""

    def __init__(self, im, borda=None, repete=False):
        self.im, self.borda, self.repete = im.convert("RGBA"), borda, repete

    def mcmeta(self):
        w, h = self.im.size
        if self.borda:
            return {"gui": {"scaling": {"type": "nine_slice", "width": w, "height": h, "border": self.borda}}}
        return {"gui": {"scaling": {"type": "tile", "width": w, "height": h}}} if self.repete else None

    @staticmethod
    def ler(png):
        im, meta = Image.open(png), png.with_name(png.name + ".mcmeta")
        e = json.loads(meta.read_text())["gui"]["scaling"] if meta.exists() else {}
        return Peca(im, e.get("border"), e.get("type") == "tile")

    def em(self, w=None, h=None):
        """A peça no tamanho pedido, montada como o jogo monta."""
        im = self.im
        sw, sh = im.size
        w, h = w or sw, h or sh
        if (w, h) == (sw, sh):
            return im
        out = Image.new("RGBA", (w, h))
        if self.repete:
            for y in range(0, h, sh):
                for x in range(0, w, sw):
                    out.paste(im, (x, y))
            return out
        assert self.borda, "peça de tamanho único não estica"
        b = min(self.borda, w // 2, h // 2)
        xs = [(0, b, 0, b), (b, sw - b, b, w - b), (sw - b, sw, w - b, w)]
        ys = [(0, b, 0, b), (b, sh - b, b, h - b), (sh - b, sh, h - b, h)]
        for sy0, sy1, dy0, dy1 in ys:
            for sx0, sx1, dx0, dx1 in xs:
                pedaco = im.crop((sx0, sy0, sx1, sy1))
                for y in range(dy0, dy1, max(1, sy1 - sy0)):
                    for x in range(dx0, dx1, max(1, sx1 - sx0)):
                        out.paste(pedaco.crop((0, 0, min(sx1 - sx0, dx1 - x), min(sy1 - sy0, dy1 - y))), (x, y))
        return out


__all__ = [n for n in dir() if not n.startswith("_")]
