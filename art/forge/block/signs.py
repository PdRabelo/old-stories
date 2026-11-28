r"""Placas de ofício do Reino: o motor comum da família (`*_sign`). Cada bloco só desenha o emblema.

Placa de rua perpendicular à parede: braço de ferro com tirante por cima, duas correntes, tábua caiada de
29 x 24 px com aro e cantoneiras de ferro cravadas; o ofício pintado em pigmento negro, como xilogravura, nas
duas faces.

        parede
          ##\.
          ##  \.                        tirante
          ##____\.____________________@ braço
                 |                 |    correntes
               [#=====================#]  cantoneira + aro de ferro
               |        emblema        |  cal ocre sobre tábuas
               [#=====================#]

Emblema: `art = Art()`; formas em texels num campo de 54 x 44 (x para a direita, y para baixo). Desenha-se com
`art.poly/rect/line/disc/ring` (superamostrado: diagonais e curvas saem limpas). Cada chamada de `art.ink()` fecha
uma FIGURA: ela ganha um filete de cal em volta, que a separa da figura de baixo. `art.carve()` risca de cal por
dentro da tinta (o entalhe da xilogravura).

    def emblem():
        a = Art()
        with a.ink() as d:
            d.disc(27, 22, 10)
        with a.carve() as d:
            d.line([(20, 22), (34, 22)], 1)
        return a.image()
"""
from __future__ import annotations

from contextlib import contextmanager

import numpy as np
from PIL import Image, ImageDraw

from forge.core import Paint

from . import parts as P

W, H = 54, 44                       # campo da placa em texels (27 x 22 px, k=2)
SS = 6                              # superamostragem do desenho

INK = (26, 19, 16)
INK_WORN = (48, 36, 28)
# cal ocre, escuro -> claro (a cor da opção B aprovada)
LIME = [(112, 92, 64), (132, 112, 82), (154, 134, 100), (174, 154, 118), (188, 170, 134), (200, 184, 150)]
RIVET = [(60, 58, 56), (90, 88, 84), (128, 124, 116), (160, 154, 144), (188, 180, 168)]

META = dict(kind="shape", faces=["wall"], k=2, sound="wood", collision=False)

Z0, Z1 = -23.5, 5.5                 # a tábua no eixo z (a parede fica em z = 8)
Y0, Y1 = -11.0, 13.0
ARM_Y = 15.0


def _noise(x, y, seed):
    return (((x * 73856093) ^ (y * 19349663) ^ (seed * 83492791)) % 997) / 997.0


class _Pen:
    def __init__(self):
        self.img = Image.new("L", (W * SS, H * SS), 0)
        self.d = ImageDraw.Draw(self.img)

    @staticmethod
    def _p(pts):
        return [(x * SS, y * SS) for x, y in pts]

    def poly(self, pts, fill=255):
        self.d.polygon(self._p(pts), fill=fill)

    def rect(self, x0, y0, x1, y1, fill=255):
        """De (x0, y0) a (x1, y1), sem incluir a borda direita e a de baixo."""
        self.d.rectangle([x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1], fill=fill)

    def line(self, pts, width, fill=255, round_ends=False):
        self.d.line(self._p(pts), fill=fill, width=int(width * SS), joint="curve")
        if round_ends:
            for x, y in (pts[0], pts[-1]):
                self.disc(x, y, width / 2, fill)

    def disc(self, x, y, r, fill=255):
        self.d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=fill)

    def ellipse(self, x0, y0, x1, y1, fill=255):
        self.d.ellipse([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill)

    def ring(self, x, y, r, width, fill=255):
        self.d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], outline=fill,
                       width=int(width * SS))

    def arc(self, x0, y0, x1, y1, a0, a1, width, fill=255):
        self.d.arc([x0 * SS, y0 * SS, x1 * SS, y1 * SS], a0, a1, fill=fill, width=int(width * SS))

    def mask(self, cover=0.5):
        a = np.asarray(self.img, float).reshape(H, SS, W, SS).mean((1, 3))
        return a >= 255 * cover


class Art:
    """Pilha de figuras do emblema: tinta (com filete de cal em volta) e entalhe."""

    def __init__(self):
        self.tint = np.zeros((H, W), bool)
        self.cut = np.zeros((H, W), bool)       # cal limpa: filete e entalhe

    @contextmanager
    def ink(self, halo=True, cover=0.5):
        pen = _Pen()
        yield pen
        m = pen.mask(cover)
        if halo:
            pad = np.pad(m, 1)
            around = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~m
            self.tint[around] = False
            self.cut[around] = True
        self.tint[m] = True
        self.cut[m] = False

    @contextmanager
    def carve(self, cover=0.4):
        pen = _Pen()
        yield pen
        m = pen.mask(cover) & self.tint
        self.tint[m] = False
        self.cut[m] = True

    def image(self):
        return _paint(self.tint, self.cut)


def _lime_field(seed=1):
    """Cal sobre quatro tábuas deitadas: frestas fracas, manchas, sujeira embaixo."""
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        plank = y // 11
        for x in range(W):
            t = 4
            if _noise((x + plank * 5) // 6, y // 3, seed) > 0.72:
                t = 3
            if _noise(x // 4, y // 2, seed + 8) > 0.88:
                t = 5
            if _noise(x, y, seed + 3) > 0.95:
                t -= 1
            if y % 11 == 10 and _noise(x // 5, plank, seed + 5) > 0.22:
                t = 2                                            # fresta entre as tábuas
            if y % 11 == 0 and plank and t == 4 and _noise(x // 3, plank, seed + 6) > 0.5:
                t = 5                                            # quina de cima da tábua pega luz
            if y > H - 10 and _noise(x // 3, y // 2, seed + 2) > 0.55 + (H - y) * 0.03:
                t -= 1                                           # respingo e escorrido embaixo
            if min(x, W - 1 - x) < 2 or min(y, H - 1 - y) < 2:
                t -= 1                                           # sombra do aro
            img[y, x] = LIME[max(0, min(5, t))]
    return img


def _paint(tint, cut):
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = _lime_field()
    out[..., 3] = 255
    out[cut, :3] = LIME[4]
    pad = np.pad(tint, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    for y, x in zip(*np.nonzero(tint)):
        worn = _noise(x // 2, y, 11) > (0.965 if inner[y, x] else 0.84)       # tinta gasta, mais na borda
        out[y, x, :3] = INK_WORN if worn else INK
    return out


def _world_sprite(spr, base):
    """O campo pintado pela posição no mundo, nas faces oeste e leste (o desenho lê igual dos dois lados)."""
    fz0, fz1, fy1 = Z0 + 1.0, Z1 - 1.0, Y1 - 1.0

    def fn(c):
        out = base(c)
        n = np.asarray(c["n"], float)
        if abs(n[0]) < 0.9:
            return out
        z = np.asarray(c["wz"], float)
        u = (z - fz0) * 2 if n[0] < 0 else (fz1 - z) * 2
        v = (fy1 - np.asarray(c["wy"], float)) * 2
        iu = np.clip(np.floor(u).astype(int), 0, spr.shape[1] - 1)
        iv = np.clip(np.floor(v).astype(int), 0, spr.shape[0] - 1)
        return out._replace(rgb=spr[iv, iu, :3].astype(float))
    fn._face = True
    return fn


def _hardware(m, wall_z=8.0):
    iz, iy = P.iron(axis="z"), P.iron(axis="y")
    zt = wall_z - 32.0                                              # ponta do braço: 2 blocos da parede
    m.box("root", "wall_plate", (-1.5, ARM_Y - 4.0, wall_z - 0.5), (1.5, ARM_Y + 12.0, wall_z), iy)
    m.box("root", "arm", (-0.5, ARM_Y, zt), (0.5, ARM_Y + 1.0, wall_z - 0.5), iz)
    top = ARM_Y + 11.0                                              # tirante a 45 graus, do alto da chapa ao braço
    m.box("root", "stay", (-0.5, top - 14.0, wall_z - 1.0), (0.5, top, wall_z - 0.5), iy,
          pivot=(0.0, top, wall_z - 0.5), rot=(-P.BRACE_ROT, 0, 0))
    # voluta dentro do triângulo do tirante, de pé sobre o braço
    for name, lo, hi in (("scroll_a", (-4.5, 1.0), (-0.5, 1.5)), ("scroll_b", (-4.5, 1.5), (-4.0, 4.0)),
                         ("scroll_c", (-4.0, 3.5), (-2.0, 4.0)), ("scroll_d", (-2.5, 2.5), (-2.0, 3.5))):
        m.box("root", name, (-0.5, ARM_Y + lo[1], wall_z + lo[0] - 0.0), (0.5, ARM_Y + hi[1], wall_z + hi[0]), iz)
    m.box("root", "curl0", (-0.5, ARM_Y + 1.0, zt), (0.5, ARM_Y + 3.0, zt + 1.0), iz)
    m.box("root", "curl1", (-0.5, ARM_Y + 2.5, zt + 1.0), (0.5, ARM_Y + 3.0, zt + 3.0), iz)
    m.box("root", "knob", (-0.5, ARM_Y - 1.5, zt), (0.5, ARM_Y, zt + 1.0), iz)
    for i, z in enumerate((Z1 - 3.5, Z0 + 3.5)):
        P.chain(m, "root", f"chain{i}", top=(0.0, ARM_Y, z), length=ARM_Y - Y1, link=1.0)


def trade_sign(m, emblem):
    """A placa inteira. emblem: RGBA 54 x 44 (o que `Art.image()` devolve)."""
    _hardware(m)
    fr = P.iron(axis="z")
    fy = P.iron(axis="y")
    m.box("root", "rim_top", (-1.0, Y1 - 1.0, Z0), (1.0, Y1, Z1), fr)
    m.box("root", "rim_bottom", (-1.0, Y0, Z0), (1.0, Y0 + 1.0, Z1), fr)
    m.box("root", "rim_near", (-1.0, Y0 + 1.0, Z1 - 1.0), (1.0, Y1 - 1.0, Z1), fy)
    m.box("root", "rim_far", (-1.0, Y0 + 1.0, Z0), (1.0, Y1 - 1.0, Z0 + 1.0), fy)
    face = _world_sprite(emblem, P.wood(P.WOOD_DARK, "z"))
    m.box("root", "field", (-0.5, Y0 + 1.0, Z0 + 1.0), (0.5, Y1 - 1.0, Z1 - 1.0), face)
    rivet = P.iron(RIVET)
    for i, (z, sz) in enumerate(((Z0, 1), (Z1, -1))):
        for j, (y, sy) in enumerate(((Y0, 1), (Y1, -1))):
            za, zb = sorted((z - 0.5 * sz, z + 2.0 * sz))           # cantoneira: 0,5 px para fora do aro
            ya, yb = sorted((y - 0.5 * sy, y + 2.0 * sy))
            m.box("root", f"corner{i}{j}", (-1.5, ya, za), (1.5, yb, zb), fy)
            za, zb = sorted((z + 0.5 * sz, z + 1.5 * sz))
            ya, yb = sorted((y + 0.5 * sy, y + 1.5 * sy))
            m.box("root", f"rivet{i}{j}", (-2.0, ya, za), (2.0, yb, zb), rivet)
