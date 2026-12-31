"""Cepo de raiz (família mace; ficha art/forge/fichas/item_armas_vau.md). A bola de raiz de um arbusto de margem, com
as raízes serradas em tocos de tamanhos diferentes, a madeira clara aparecendo nos cortes; o cabo é o próprio tronco,
que engrossa para cima. O topo foi ao fogo para endurecer."""
import numpy as np

from forge.core import Model
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Cepo de Raiz", name_en="Root Cudgel", kind="held3d", out="item/ford_mace.png",
            focus=(21, 9), compare=["mace", "iron_mace"],
            desc="Deu mais trabalho para arrancar do barranco do que vai dar para usar.")


def _char(X, Y, Z):
    return (Y - 16.5 + 0.35 * X) * 2


def model3d():
    m = Model("ford_mace", texture=128, k=2, color="free")
    m.bone("root")
    root = V.wood(V.HEART, seed=31, char=_char)

    def stub(name, x, y, z, side, seed, pivot, rot):
        ax = "x" if side in ("east", "west") else "y"
        O.box(m, name, x, y, z, V.capped(V.wood(V.HEART, seed=seed, axis=ax), side), pivot=pivot, rot=rot)
    # a bola: volumes desencontrados, nenhum centrado no cabo
    O.box(m, "ball_a", (-3.0, 3.0), (11.5, 17.5), (-2.5, 2.5), root)
    O.box(m, "ball_b", (-2.0, 3.5), (12.5, 18.5), (-2.0, 3.0), root, pivot=(0.5, 15, 0.5), rot=(0, 45, 0))
    O.box(m, "ball_c", (-3.5, 1.0), (10.5, 15.0), (-3.0, 1.0), root, pivot=(-1, 13, -1), rot=(0, 22.5, 0))
    O.box(m, "ball_t", (-1.5, 2.5), (17.5, 19.5), (-1.5, 2.0), root, inflate=-0.01)
    # os tocos: cada um com a sua grossura, comprimento e inclinação
    stub("stub_e", (2.5, 6.5), (13.0, 15.5), (-1.0, 1.5), "east", 32, (2.5, 14, 0), (0, 0, 22.5))
    stub("stub_w", (-5.5, -2.5), (15.0, 17.0), (-1.5, 0.5), "west", 33, (-2.5, 16, 0), (0, 0, -22.5))
    stub("stub_w2", (-5.0, -2.5), (11.0, 12.5), (0.0, 1.5), "west", 34, (-2.5, 12, 0), (0, 0, 22.5))
    stub("stub_s", (-0.5, 1.5), (12.5, 15.0), (2.5, 5.5), "south", 35, (0, 14, 2.5), (-22.5, 0, 0))
    stub("stub_n", (-1.5, 0.5), (15.0, 17.0), (-5.0, -2.5), "north", 36, (0, 16, -2.5), (22.5, 0, 0))
    O.box(m, "stub_t", (0.5, 2.5), (18.0, 21.0), (-0.5, 1.5), V.wood(V.HEART, seed=37, char=lambda X, Y, Z: 0 * X + 5),
          pivot=(1, 18, 0), rot=(0, 0, -22.5))
    # o tronco, da raiz ao punho, clareando onde a casca saiu
    V.pole(m, "neck", [(7.5, 11.5, 1.5, 0.0), (3.0, 7.5, 1.0, 0.0)], V.wood(V.HEART, seed=38, base=4))
    V.pole(m, "haft", [(-8.0, 3.0, 0.75, 0.0)], V.wood(seed=39))
    O.octo(m, "band", 1.25, (2.5, 4.0), V.rope(), inflate=0.01)
    O.octo(m, "wrap", 1.0, (-6.5, -1.5), V.rope(), inflate=0.02)
    O.octo(m, "end", 1.0, (-9.0, -7.5), V.wood(seed=40))
    O.box(m, "tail", (1.0, 1.5), (-0.5, 3.0), (0.5, 1.0), V.rope(), pivot=(1.0, 3.0, 0.75), rot=(0, 0, 22.5))
    return dict(model=m, hold="blade", grip=(0, -3.5, 0), display=None)


def build():
    ic = O.Icon((12, 19))
    V.strip(ic, -14, 4, -1, 1, seed=39)
    V.strip(ic, 5, 12, lambda a: -1 - (a > 8), lambda a: 1 + (a > 8), V.HEART, "heart", 4, seed=38)
    cx, cy = 20, 11

    def stub(ang, r1, w):
        """Toco saindo da bola no ângulo dado, com o corte claro na ponta."""
        ux, uy = np.cos(np.radians(ang)), -np.sin(np.radians(ang))
        for y in range(32):
            for x in range(32):
                dx, dy = x - cx, y - cy
                t, s = dx * ux + dy * uy, -dx * uy + dy * ux
                if not (3 <= t <= r1 and abs(s) <= w):
                    continue
                if t > r1 - 1.6:
                    ic.put(x, y, V.CUT[3 if abs(s) < w - 0.9 else 2], "cut")
                else:
                    ic.put(x, y, V.HEART[4 if dx + dy < 0 else 2], "heart")
    stub(140, 8.6, 1.6)
    stub(200, 6.8, 1.1)
    stub(-15, 8.4, 1.7)
    stub(-68, 7.6, 1.2)
    for y in range(32):
        for x in range(32):
            dx, dy = x - cx, y - cy
            if np.hypot(dx, dy * 1.05) + 0.5 * np.sin(np.arctan2(dy, dx) * 3 + 1) > 5.4:
                continue
            lit = (-dx - dy) / 7.0
            d = (dx - dy) - 3 + (1 if x % 3 == 0 else 0)          # tostado para o lado da ponta
            if d > 0:
                ic.put(x, y, V.CHAR[4 if d <= 1 else 3 if d <= 2 else (2 if lit > 0.3 else 1)], "char")
            else:
                v = 3 + (1 if lit > 0.45 else -1 if lit < -0.4 else 0) - (1 if (x * 3 + y * 5) % 11 == 0 else 0)
                ic.put(x, y, V.HEART[v], "heart")
    V.rope_icon(ic, 3, 5, 2, skew=-1)
    V.rope_icon(ic, -11, -3, 2)
    V.strip(ic, -16, -14, -2, 2, seed=40)
    return V.draw("ford_mace", META, ic)
