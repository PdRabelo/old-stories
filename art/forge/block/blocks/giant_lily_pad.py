"""Folha de nenúfar gigante (Victoria do Vau): discos de 5 a 28 blocos boiando no remanso, em que se anda e se monta feira.

Silhueta: um prato raso de beirada virada para cima, vinho por fora e verde-claro por dentro. Ponto focal: as nervuras que
abrem do miolo, saliência verde-clara de dia e a luz verde-água do Vau de noite. O resto fica calmo, porque se vê às centenas.

Como emenda (motor: pad.py):
  tampo    almofadas entre nervurinhas, um mosaico de 16 px que se fecha sobre si mesmo. Os arranjos só trocam o miolo do
           bloco: a orla é a mesma, então qualquer um casa com qualquer um. O tampo não tem risco nenhum por causa de quarto
           nem de bloco. Três arranjos são folha sã; os outros quatro, mais raros, são o que o tempo faz nela: mancha de
           ocre, orvalho empoçado, furo de bicho e folhinha de salgueiro caída. É o que tira a praça do verde de um tom só.
  beirada  1 px de parede, de y = -2 (dentro d'água: a água para em -1,8, e sem isto a folha paira) a 5,5 ou 6. As pontas
           de cada trecho têm sempre a mesma altura (LIP), no quarto reto e no canto; só o meio cede meio pixel.
  canto    quarto de círculo de raio 8 em volta do meio do bloco: um bloco sozinho é uma folha redonda. O tampo do canto é
           uma caixa só, recortada por alfa embaixo da parede.
  nervura  curvas que entram e saem do bloco na direção exata do lado (Bézier), todas com a mesma largura na borda. O
           avesso tem a costela correspondente, vinho-claro e sem luz.
"""
import math

import numpy as np
from PIL import Image

from forge.core import Paint

from .. import pad as PAD
from ._vau import AQUA, LEAF, LEAF_YOUNG, MAROON

TOP, UNDER, DEEP, LIP = 1.5, -0.5, -2.0, 6.0

META = dict(kind="pad", name="Folha de Nenúfar Gigante", name_en="Giant Lily Pad", sound="grass", k=1,
            height=TOP, under=UNDER, light=0, light_vein=10, vein_glow=6, variants=7, weights=[4, 4, 4, 1, 1, 1, 2])

# O tampo é oliva de folha velha. No verde frio do Vau (LEAF), chapado e com shader, a praça inteira leu "campo de minigolfe" para dois críticos cegos (2027-01-01).
TOPO = [(40, 62, 34), (58, 88, 44), (74, 108, 54), (98, 130, 66), (134, 158, 86)]
OCRE = [(70, 54, 32), (104, 84, 42), (134, 118, 56), (156, 148, 74)]                                # onde a folha envelhece


def mix(a, b, t):
    return tuple(int(round(p + (q - p) * t)) for p, q in zip(a, b))


# ============================================================================ o tecido da folha

# meio das almofadas no quadrado de 16 px que se repete: as da orla são de todos, as do miolo de cada arranjo
RIM_CELLS = [(0.8, 1.6), (7.4, -0.9), (-0.9, 9.2)]
CORE_CELLS = [[(6.2, 5.6), (12.0, 7.4), (6.6, 11.6)],
              [(5.4, 6.4), (10.9, 5.8), (10.2, 11.0), (5.2, 11.4)],
              [(7.4, 6.2), (11.9, 10.6), (5.4, 11.0)]]


def cells(x, z, variant):
    """(distância à nervurinha, lado da luz -1..1, número da almofada) em px do bloco; período de 16 px."""
    base = RIM_CELLS + CORE_CELLS[variant % 3]
    pts = np.array([(px + 16 * i, pz + 16 * j) for i in (-1, 0, 1) for j in (-1, 0, 1) for px, pz in base])
    ids = np.array(list(range(len(base))) * 9)
    u, w = np.mod(x + 8.0, 16.0), np.mod(z + 8.0, 16.0)
    dx, dz = u[..., None] - pts[:, 0], w[..., None] - pts[:, 1]
    d = np.hypot(dx, dz)
    o = np.argsort(d, -1)
    i0, i1 = o[..., 0], o[..., 1]
    take = lambda a, i: np.take_along_axis(a, i[..., None], -1)[..., 0]
    gap = np.linalg.norm(pts[i0] - pts[i1], axis=-1)
    edge = (take(d, i1) ** 2 - take(d, i0) ** 2) / (2 * gap)
    lit = -(take(dx, i0) + 0.55 * take(dz, i0)) / 3.6
    return edge, lit, ids[i0]


# nervurinha (CLARA: escura, o tampo lia como calçada de pedra), lado da sombra, almofada, lado da luz
TISSUE = np.array([mix(TOPO[2], TOPO[3], 0.38), mix(TOPO[1], TOPO[2], 0.45), TOPO[2], mix(TOPO[2], TOPO[3], 0.2)], float)
BELLY = np.array([mix(MAROON[0], MAROON[1], 0.65), MAROON[1], mix(MAROON[1], MAROON[2], 0.45),
                  mix(MAROON[1], MAROON[2], 0.8)], float)


def _bolha(x, z, cx, cz, r, torto):
    """< 1 dentro de uma mancha torta de raio r, que nunca chega à orla do bloco."""
    a = np.arctan2(z - cz, x - cx)
    return np.hypot(x - cx, z - cz) / (r * (1 + 0.22 * np.sin(2 * a + torto) + 0.16 * np.sin(3 * a - 2 * torto)))


FOLHINHAS = [(-4.5, -3.5, 0.9), (2.5, -5.0, 2.3), (4.5, 2.5, 0.4), (-2.0, 4.5, 1.7)]                # x, z, giro
FUROS = [(-2.6, -3.0, 1.7, 0.4), (3.4, 0.6, 1.2, 2.0), (-0.8, 3.8, 0.9, 4.0)]                     # x, z, raio, torto


def idade(rgb, x, z, variant):
    """(cor, alfa ou None) do tampo depois do tempo."""
    def por(onde, cor, t=1.0):
        nonlocal rgb
        rgb = np.where(onde[..., None], np.rint(rgb * (1 - t) + np.array(cor, float) * t), rgb)
    if variant == 3:                                                                             # ocre com o meio seco
        d = _bolha(x, z, -0.8, 0.6, 5.0, 0.7)
        por(d < 1.25, OCRE[3], 0.35)
        por(d < 1.0, OCRE[2], 0.75)
        por(d < 0.62, OCRE[1], 0.8)
        por(d < 0.25, OCRE[0], 0.8)
    elif variant == 4:                                                                           # orvalho: funda e escura, com um fio de luz
        d = np.minimum(_bolha(x, z, 1.2, -1.0, 4.2, 2.2), _bolha(x, z, -4.0, 4.0, 1.7, 0.5))
        por(d < 1.0, mix(TOPO[1], AQUA[0], 0.35))
        por((d < 0.86) & (d > 0.6) & (x + z < 0), mix(TOPO[3], AQUA[2], 0.45))
    elif variant == 5:
        d = np.min([_bolha(x, z, *f) for f in FUROS], 0)
        por(d < 1.75, OCRE[2], 0.55)
        por(d < 1.35, OCRE[0], 0.8)
        return rgb, np.where(d < 1.0, 0.0, 1.0)
    elif variant == 6:                                                                           # folhas estreitas do salgueiro
        for cx, cz, g in FOLHINHAS:
            u, w = (x - cx) * math.cos(g) + (z - cz) * math.sin(g), -(x - cx) * math.sin(g) + (z - cz) * math.cos(g)
            por((np.abs(u) < 2.4) & (w > 0.3) & (w < 1.2), TOPO[0], 0.7)                         # a sombra dela
            por((np.abs(u) < 2.4) & (np.abs(w) < 0.6), OCRE[3] if u.size and cx < 3 else OCRE[2])
    return rgb, None


def tissue(variant, open_x=False, open_z=False, sx=1, sz=1, cut=None):
    """O tampo por cima, o avesso por baixo. Perto da beirada o tecido clareia: é onde a folha dobra."""
    def fn(c):
        x, z = np.asarray(c["wx"], float), np.asarray(c["wz"], float)
        edge, lit, _ = cells(x, z, variant)
        if c["n"][1] < -0.5:
            i = np.where(edge < 0.55, 3, np.where(edge < 1.05, 2, np.where(edge < 1.8, 1, 0)))
            rgb = BELLY[i]
        else:
            i = np.where(edge < 0.4, 0, np.where(lit > 0.35, 3, np.where(lit < -0.5, 1, 2)))
            rgb = TISSUE[i]
            ax, az = np.abs(x), np.abs(z)
            r = np.hypot(ax, az) if open_x and open_z else ax if open_x else az if open_z else ax * 0
            for lim, t in ((5.0, 0.16), (6.0, 0.34)):
                rgb = np.where((r > lim)[..., None], np.rint(rgb * (1 - t) + np.array(LEAF_YOUNG[2], float) * t), rgb)
            rgb, furo = idade(rgb, x, z, variant)
        a = None if cut is None else cut(x, z)
        if variant == 5:                                                                         # o furo atravessa: por cima e pelo avesso
            furo = idade(rgb, x, z, variant)[1]
            a = furo if a is None else a * furo
        return Paint(rgb=rgb, alpha=a)
    fn._face = True
    return fn


# ============================================================================ a beirada

WINE = [mix(c, LEAF[1], t) for c, t in ((MAROON[0], 0.05), (MAROON[1], 0.22), (MAROON[2], 0.28), (MAROON[3], 0.3))]
OUT = [WINE[0], mix(WINE[0], WINE[1], 0.6), WINE[1], mix(WINE[1], WINE[2], 0.55), WINE[2], mix(WINE[2], WINE[3], 0.6)]
IN = [mix(LEAF_YOUNG[0], LEAF_YOUNG[1], 0.45), mix(LEAF_YOUNG[0], LEAF_YOUNG[1], 0.9),
      mix(LEAF_YOUNG[1], LEAF_YOUNG[2], 0.5), LEAF_YOUNG[2]]
CREST = mix(mix(LEAF_YOUNG[2], LEAF_YOUNG[3], 0.35), MAROON[4], 0.2)


def lip_paint(top, sx, sz, ends=0, wet=UNDER):
    """Vinho nas faces que olham para fora do quarto, verde-claro nas que olham para dentro, crista rosada."""
    def fn(c):
        n = np.asarray(c["n"], float)
        x, y, z = (np.asarray(c[k], float) for k in ("wx", "wy", "wz"))
        if n[1] > 0.5:
            rgb = np.broadcast_to(np.array(CREST, float), x.shape + (3,))
        elif n[1] < -0.5:
            rgb = np.broadcast_to(np.array(OUT[1], float), x.shape + (3,))
        elif n[0] * sx * (ends != 2) + n[2] * sz * (ends != 0) > 0:
            along = np.abs(z if abs(n[0]) > 0.5 else x)
            down = top - y
            i = np.where(down < 1, 5, np.where(down < 2, 4, np.where(down < 4, 3, np.where(down < 6, 2, 1))))
            rib = np.isin(np.floor(along), (2, 6))              # as costelas do avesso sobem pela parede
            i = np.where(rib & (down > 2), i + 1, i)
            rgb = np.array(OUT, float)[i]
        else:
            down = top - y
            rgb = np.array(IN, float)[np.where(down < 1, 3, np.where(down < 2, 2, np.where(down < 3.5, 1, 0)))]
            rgb = np.where((y < wet)[..., None], np.array(OUT[1], float), rgb)      # sob a folha, a parede é vinho
        return Paint(rgb=rgb)
    fn._face = True
    return fn


# trechos da beirada reta ao longo da borda, do meio do bloco para fora: (de, até, quanto cede)
WAVES = [[(0, 3, 0), (3, 6, 0.5), (6, 8, 0)], [(0, 8, 0)], [(0, 2, 0), (2, 6, 0.5), (6, 8, 0)]]
# o canto: colunas de 1 px sobre o círculo de raio 8 (x0, x1, z0, z1), e quanto cada uma cede
ARC = [(7, 8, 0, 3, 0), (6, 7, 3, 5, 0.5), (5, 6, 5, 6, 0.5), (3, 5, 6, 7, 0.5), (0, 3, 7, 8, 0)]
ROW = [7, 7, 7, 6, 6, 5, 3, 0]            # até onde vai o tampo em cada fileira do canto, sem a parede


def _q(sx, sz, x0, x1, z0, z1):
    xs, zs = sorted((sx * x0, sx * x1)), sorted((sz * z0, sz * z1))
    return xs[0], xs[1], zs[0], zs[1]


def _wall(m, name, sx, sz, x0, x1, z0, z1, drop, ends):
    """ends: que lados olham para a água: 0 = só em X, 1 = os dois (canto), 2 = só em Z. A ponta que sobra no canto de
    dentro da escada é verde como o resto da parede de dentro."""
    a, b, c, d = _q(sx, sz, x0, x1, z0, z1)
    top = LIP - drop
    m.box("root", name, (a, DEEP + (0.0 if drop == 0 else 0.5), c), (b, top, d), lip_paint(top, sx, sz, ends))


def leaf(m, sx, sz, open_x, open_z, variant):
    cut = None
    if open_x and open_z:
        cut = lambda x, z: np.where(np.abs(x) < np.array(ROW)[np.clip(np.abs(z).astype(int), 0, 7)], 1.0, 0.0)
    a, b, c, d = _q(sx, sz, 0, 7 if open_x else 8, 0, 7 if open_z else 8)
    m.box("root", "leaf", (a, UNDER, c), (b, TOP, d), tissue(variant, open_x, open_z, sx, sz, cut))
    if open_x and open_z:
        for i, (x0, x1, z0, z1, drop) in enumerate(ARC):
            _wall(m, f"lip{i}", sx, sz, x0, x1, z0, z1, drop, 1)
    elif open_x or open_z:
        for i, (t0, t1, drop) in enumerate(WAVES[variant % 3]):
            _wall(m, f"lip{i}", sx, sz, *((7, 8, t0, t1) if open_x else (t0, t1, 7, 8)), drop, 0 if open_x else 2)


# ============================================================================ a nervura

# Mais clara que isto, com shader e sol, ela vira risco de quadra pintado no chão e rouba a cena de quem está em cima da folha (dois críticos cegos, 2027-01-01)
GLOW = [mix(TOPO[3], AQUA[2], 0.16), mix(TOPO[3], TOPO[4], 0.55), mix(TOPO[1], TOPO[2], 0.1),
        mix(TOPO[1], TOPO[2], 0.35)]           # crista, encosta da luz, encosta da sombra, pé
RIB = [MAROON[3], MAROON[4], mix(MAROON[2], MAROON[3], 0.3), MAROON[0]]
HALF = 2.1                                    # meia largura, px


def _end(i):
    """Onde a nervura cruza a borda do bloco, e um ponto adiante, na mesma direção."""
    dx, dz = PAD.DIRS8[i]
    return np.array((dx, dz), float) * 8, np.array((dx, dz), float) * 12


def _strokes(name):
    dirs = PAD.VEINS[name]
    if name == "hub" or len(dirs) == 1:
        pairs = [(i, None) for i in dirs]
    elif len(dirs) == 3:
        back, on, side = dirs
        pairs = [(back, on), (back, side)]
    else:
        pairs = [dirs]
    out = []
    for a, b in pairs:
        ea, fa = _end(a)
        if b is None:
            out.append(np.linspace(fa, (0, 0), 60))
            continue
        eb, fb = _end(b)
        t = np.linspace(0, 1, 60)[:, None]
        meio = ((1 - t) ** 2 * ea + t ** 2 * eb) * 0.8
        reto = eb - ea
        lado = np.array([-reto[1], reto[0]]) / np.hypot(*reto)
        meio = meio + lado * 1.3 * np.sin(2 * np.pi * t) * np.sin(np.pi * t) ** 2             # a nervura serpenteia dentro do bloco e cruza a borda no lugar de sempre
        out.append(np.concatenate([[fa], meio, [fb]]))                                      # reta na borda, curva no meio
    return out


def _vein(name, ramp):
    g = np.arange(32) - 15.5
    X, Z = np.meshgrid(g, g)
    P = np.stack([X, Z], -1)
    best, off = np.full(X.shape, 99.0), np.zeros(X.shape + (2,))
    for line in _strokes(name):
        for p, q in zip(line[:-1], line[1:]):
            v = q - p
            t = np.clip(((P - p) @ v) / max(v @ v, 1e-9), 0, 1)
            o = P - (p + t[..., None] * v)
            d = np.hypot(o[..., 0], o[..., 1])
            near = d < best - 1e-9
            best, off = np.where(near, d, best), np.where(near[..., None], o, off)
    half = np.full(X.shape, HALF)
    dirs = PAD.VEINS[name]
    if len(dirs) == 1:                                       # a ponta some no tecido
        dx, dz = PAD.DIRS8[dirs[0]]
        half = np.clip(((X * dx + Z * dz) / math.hypot(dx, dz) + 1.0) / 5.0, 0, 1) * HALF
    side = -(off[..., 0] + 0.55 * off[..., 1])
    i = np.where(best < 0.75, 0, np.where(best < 1.8, np.where(side > 0, 1, 2), 3))
    if name == "hub":
        r = np.hypot(X, Z)
        i = np.where(r < 2.2, 0, np.where(r < 3.6, np.where(-(X + 0.55 * Z) > 0, 1, 2), i))
        best = np.where(r < 3.6, 0, best)
    a = np.zeros((32, 32, 4), np.uint8)
    a[..., :3] = np.array(ramp, np.uint8)[i]
    a[..., 3] = np.where(best < half, 255, 0)
    a[a[..., 3] == 0] = 0
    return Image.fromarray(a, "RGBA")


def vein(name):
    return _vein(name, GLOW)


def rib(name):
    """A costela do avesso, no mesmo caminho da nervura."""
    return _vein(name, RIB)


# ============================================================================ o item

def icon(m):
    """A folha inteira, com o corte em V para a direita de quem olha o inventário. 15 px: o meio cai num texel e os raios têm 1."""
    n = 15
    g = np.arange(n) - 7
    X, Z = np.meshgrid(g, g)
    r = np.hypot(X, Z)
    notch = (X + Z < -2) & (np.abs(X - Z) <= 0.45 * -(X + Z) - 0.4)             # noroeste
    disc = (r < 7.5) & ~notch
    P = np.pad(r < 7.5, 1)
    wall = disc & ~(P[:-2, 1:-1] & P[2:, 1:-1] & P[1:-1, :-2] & P[1:-1, 2:])
    spoke = ((X == 0) | (Z == 0) | (np.abs(X) == np.abs(Z))) & (r < 6)
    at = lambda c, grid: grid[np.clip(np.floor(np.asarray(c["wz"]) + 7.5).astype(int), 0, n - 1),
                              np.clip(np.floor(np.asarray(c["wx"]) + 7.5).astype(int), 0, n - 1)]

    def paint(c):
        x = np.asarray(c["wx"], float)
        if c["n"][1] < -0.5:
            return Paint(rgb=np.broadcast_to(np.array(BELLY[2]), x.shape + (3,)), alpha=at(c, disc) * 1.0)
        if c["n"][1] < 0.5:
            return Paint(rgb=np.broadcast_to(np.array(OUT[2], float), x.shape + (3,)))
        rgb = np.where((at(c, r) > 4.6)[..., None], np.array(mix(TOPO[2], TOPO[3], 0.7), float), TISSUE[3])
        rgb = np.where(at(c, spoke)[..., None], np.array(GLOW[0], float), rgb)
        rgb = np.where((at(c, r) < 1)[..., None], np.array(GLOW[1], float), rgb)
        return Paint(rgb=rgb, alpha=at(c, disc) * 1.0)
    paint._face = True

    def runs(grid):
        """Retângulos de 1 px de largura que cobrem o desenho, os mais compridos que couberem."""
        left = grid.copy()
        for j in range(n):
            for i in range(n):
                if left[j, i]:
                    w = next((k for k in range(1, n - i) if not left[j, i + k]), n - i)
                    h = next((k for k in range(1, n - j) if not left[j + k, i]), n - j)
                    w, h = (w, 1) if w >= h else (1, h)
                    left[j:j + h, i:i + w] = False
                    yield i - 7.5, j - 7.5, w, h

    m.box("root", "leaf", (-7.5, 0.5, -7.5), (7.5, 1.5, 7.5), paint)
    for i, (x, z, w, h) in enumerate(runs(wall)):
        m.box("root", f"lip{i}", (x, 0, z), (x + w, 3, z + h),
              lip_paint(3, 1 if x + w / 2 > 0 else -1, 1 if z + h / 2 > 0 else -1, 1))
