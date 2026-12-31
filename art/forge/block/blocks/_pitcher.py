"""O jarro de nepente comum às duas nepentes do Vau (`hanging_pitcher` e `ground_pitcher`): barriga em camadas,
gargalo, colar grosso (peristômio), poça âmbar, tampa curva, asas da frente, cipó em gancho e folha em fita.

O que faz ler PLANTA, e não lanterna nem vaso:
  - nada de eixo reto: as camadas da barriga andam em z (o jarro tem costas e frente), a boca é OBLÍQUA (a frente
    mais baixa que as costas) e a tampa é uma folha curva em três trechos, presa só nas costas;
  - a barriga é PELE: o único âmbar claro é a poça na boca. O líquido só aquece o verde por dentro, em três tons fundos de
    contorno irregular. Mancha clara por face, mesmo recortada, lê como janela de lanterna;
  - manchas de vinho que atravessam as camadas (ruído nas coordenadas do jarro, não da caixa).

Referencial do jarro (Frame): x para os lados, y para cima, frente em -Z, na origem do jarro. `turn` gira em quartos de
volta (0 = norte, 1 = oeste, 2 = sul, 3 = leste) e `lean` tomba o jarro inteiro no plano dele. O modelo só aceita rotação
num eixo: tombo, boca e tampa giram todos no mesmo eixo (X do jarro), então os ângulos se somam.

    direções dos trechos (chain): 0 = frente, 90 = para cima, 180 = costas, 270 = para baixo; passos de 22,5
"""
import math

import numpy as np

from forge.block.blocks import _vau as V
from forge.color import srgb_to_oklab, to_rgb
from forge.core import Paint

EPS = 1 / 64
_AXES = (((0, -1), (1, 0)), ((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1)))   # (direção, lado de cima) em (y, z)


# ---------------------------------------------------------------------------- cor

def ramp(colors, t, steps=9):
    """Cor da rampa em t (0..1), em degraus: poucos tons em formas grandes."""
    keys = srgb_to_oklab(np.array(colors, float))
    x = np.round(np.clip(t, 0, 1) * (steps - 1)) / (steps - 1) * (len(keys) - 1)
    return np.clip(to_rgb(np.stack([np.interp(x, np.arange(len(keys)), keys[:, i]) for i in range(3)], -1)), 0, 255)


def put(rgb, mask, colors, t, steps=9):
    t = np.broadcast_to(np.asarray(t, float), mask.shape)
    rgb[mask] = ramp(colors, t[mask], steps)


def _hash(i, j, k, seed):
    h = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 2147483647
         + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(p, scale, seed=0):
    """Ruído suave 3D (0..1) nas coordenadas do jarro: a mancha atravessa de uma caixa para a outra."""
    q = np.asarray(p, float) / np.asarray(scale, float) + 57.3
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) \
                    * (f[..., 2] if c else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed)
    return out


# ---------------------------------------------------------------------------- referencial

def _rot(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])     # em (y, z): giro +X


class Frame:
    def __init__(self, m, prefix, at=(0.0, 0.0, 0.0), turn=0, lean=0.0, pivot=(0.0, 0.0)):
        self.m, self.prefix, self.at, self.turn = m, prefix, np.array(at, float), turn % 4
        self.lean, self.pivot = float(lean), np.array(pivot, float)

    def _world(self, v):
        x, y, z = v
        x, z = ((x, z), (z, -x), (-x, -z), (-z, x))[self.turn]
        return np.array([x, y, z], float)

    def _local(self, X, Y, Z):
        X, Y, Z = X - self.at[0], Y - self.at[1], Z - self.at[2]
        x, z = ((X, Z), (-Z, X), (-X, -Z), (Z, -X))[self.turn]
        return x, Y, z

    def box(self, name, lo, hi, paint, rot=0.0, pivot=(0.0, 0.0), tags=(), inflate=0.0):
        """Caixa nas coordenadas do jarro; rot = giro (graus) em volta do X do jarro no ponto pivot (y, z).
        paint(p, n, c) -> rgb ou (rgb, alfa), com p e n nas coordenadas da caixa antes de girar."""
        R1, R2 = _rot(rot), _rot(self.lean)
        q, b = np.array(pivot, float), self.pivot
        t = R2 @ (q - R1 @ q) + b - R2 @ b                       # yz' = R2 R1 yz + t
        total = rot + self.lean
        shift = np.zeros(3)
        lo, hi = np.array(lo, float), np.array(hi, float)
        kw = {}
        if abs(total) < 1e-6:
            shift[1:] = t
        else:
            o = np.linalg.solve(np.eye(2) - _rot(total), t)
            sign, axis = ((1, 0), (-1, 2), (-1, 0), (1, 2))[self.turn]
            r = [0.0, 0.0, 0.0]
            r[axis] = sign * total
            kw = dict(pivot=tuple(self._world((0, o[0], o[1])) + self.at), rot=tuple(r))
        c1, c2 = self._world(lo + shift) + self.at, self._world(hi + shift) + self.at
        size = np.round((hi - lo) * 2) / 2
        w_lo = np.minimum(c1, c2)
        w_size = np.abs(np.round(self._world(size), 6))

        def fn(c):
            x, y, z = self._local(c["X"], c["Y"], c["Z"])
            p = np.stack([x, y - shift[1], z - shift[2]], -1)
            fn_ = {"north": (0, 0, -1), "south": (0, 0, 1), "up": (0, 1, 0), "down": (0, -1, 0)}.get(c["face"])
            if fn_ is None:                                      # leste ou oeste: decide pelo lado da caixa
                fn_ = (1 if float(np.mean(c["X"])) > (w_lo[0] + w_size[0] / 2) else -1, 0, 0)
            nx, _, nz = Frame._local(_ORIGIN[self.turn], *[np.float64(v) for v in fn_])
            out = paint(p, np.array([nx, fn_[1], nz], float), c)
            rgb, alpha = out if isinstance(out, tuple) else (out, None)
            return Paint(rgb=rgb, alpha=alpha)
        fn._face = True
        return self.m.box("root", f"{self.prefix}_{name}", tuple(w_lo), tuple(w_lo + w_size), fn, tags=tags,
                          inflate=inflate, **kw)

    def chain(self, name, start, segs, paint, thick=1.0, width=1.0, tags=(), base=0.0):
        """Fita ou cipó em trechos no plano do jarro. start=(x, y, z); segs = [(direção, comprimento[, largura[,
        grossura]])]. paint(s, x, up, c): s = px desde o começo, x = lateral, up = lado da normal (+1 = de cima quando a
        direção é 0). Devolve (y, z) do fim."""
        x0, y, z = start
        s0 = 0.0
        total = sum(q[1] for q in segs)
        for i, q in enumerate(segs):
            d, length = q[0] % 360, q[1]
            w = q[2] if len(q) > 2 else width
            th = q[3] if len(q) > 3 else thick
            k = int(round((d + self.lean + 0.01) / 90.0)) % 4       # o tombo do jarro também conta no limite de 45
            res = (d - 90 * k + 180) % 360 - 180
            t0, t1 = base - th / 2, base + th / 2
            # direção e lado de cima de cada base, em (y, z)
            dv, uv = _AXES[k]
            pts = [np.array((y, z)) + np.array(dv) * a + np.array(uv) * b for a in ((0, length) if th > 0.5 else (-0.25, length + 0.25))
                   for b in (t0, t1)]
            lo, hi = np.min(pts, 0), np.max(pts, 0)

            def pt(p, n, c, y=y, z=z, dv=dv, uv=uv, s0=s0):
                s = s0 + (p[..., 1] - y) * dv[0] + (p[..., 2] - z) * dv[1]
                return paint(s, p[..., 0] - x0, float(n[1] * uv[0] + n[2] * uv[1]), n, c, total)
            self.box(f"{name}{i}", (x0 - w / 2, lo[0], lo[1]), (x0 + w / 2, hi[0], hi[1]), pt, rot=res, pivot=(y, z),
                     tags=tags, inflate=-EPS * ((len(segs) - 1 - i) % 2))
            a = math.radians(d)
            y, z, s0 = y + math.sin(a) * length, z - math.cos(a) * length, s0 + length
        return y, z


class _O:                                                         # só o giro, sem o deslocamento
    def __init__(self, turn):
        self.turn, self.at = turn, np.zeros(3)


_ORIGIN = [_O(t) for t in range(4)]


# ---------------------------------------------------------------------------- pinturas

def stem_paint(p0=0.0, wine=0.25, seed=3):
    """Cipó: verde escuro com nó mais claro e um lado de vinho."""
    def fn(s, x, up, n, c, total):
        t = 0.60 + 0.12 * up + 0.12 * np.sin(s * 1.9 + p0) - 0.10 * abs(n[0])
        rgb = ramp(V.STEM, t, 7)
        q = np.stack([x * 0, s, x * 0 + up], -1)
        put(rgb, noise(q, 1.7, seed) < wine, V.MAROON, 0.38 + 0.15 * up)
        return rgb
    return fn


def node_paint(seed=6):
    """O nó de onde saem os cipós: a mesma casca, sem sentido de comprimento."""
    def fn(p, n, c):
        rgb = ramp(V.STEM, 0.52 + 0.16 * n[1] + 0.10 * np.sin(p[..., 0] * 2.1 + p[..., 1] * 1.3), 7)
        put(rgb, noise(p, 1.7, seed) < 0.3, V.MAROON, 0.42)
        return rgb
    return fn


def leaf_outline(s, total, wmax, blunt=0.35):
    """Meia largura da folha em s: nasce estreita, alarga depressa e termina em ponta."""
    u = np.clip(s / total, 0, 1)
    return wmax / 2 * np.clip(np.minimum((u + 0.10) / 0.35, 1.0), 0, 1) ** 0.6 * np.clip((1.02 - u) / 0.45, 0, 1) ** blunt


def leaf_paint(wmax, seed=0, tone=0.0, colors=V.LEAF_YOUNG):
    """Folha larga em fita (plano sem grossura): nervura clara, nervuras tortas saindo dela, borda de vinho."""
    def fn(s, x, up, n, c, total):
        half = leaf_outline(s, total, wmax)
        ax = np.abs(x)
        edge = half - ax
        u = s / total
        t = 0.34 + tone + 0.20 * u + (0.04 if up > 0 else 0.0) + 0.06 * np.where(x > 0, 1, -1)
        rgb = ramp(colors, t)
        put(rgb, (np.mod(s - ax * 0.9 + (x > 0) * 0.9, 2.5) < 0.5) & (ax > 0.5), colors, t - 0.10)
        q = np.stack([x, s, x * 0], -1)
        put(rgb, (noise(q, (1.6, 2.4, 1), 40 + seed) > 0.80) & (ax > 0.5), V.MAROON, 0.44)
        put(rgb, ax < 0.5, colors, t + 0.24)
        put(rgb, (edge < 0.6) & (u > 0.88), V.MAROON, 0.50)
        return rgb, ((edge > 0) & (abs(up) > 0.5)).astype(float)
    return fn


class Body:
    """Medidas de um jarro. layers = [(altura, meia largura, z do centro)] de baixo para cima; belly = (y0, y1, r, z) da
    camada em que se vê o líquido; mouth = meia largura do colar."""

    def __init__(self, layers, belly, mouth, tilt=22.5, collar=1.5, seed=0, lid=None, lid_w=4.0, rise=0.0, wing=1.5,
                 wing_x=1.25, young=0.0):
        self.layers, self.ib, self.mouth, self.tilt, self.collar = layers, belly, mouth, tilt, collar
        self.lid_w, self.rise = lid_w, rise
        self.seed, self.lid, self.wing, self.wing_x, self.young = seed, lid, wing, wing_x, young
        ys = np.cumsum([0] + [q[0] for q in layers])
        self.y = ys
        self.top = float(ys[-1])
        self.by0, self.by1 = float(ys[belly]), float(ys[belly + 1])
        self.zt = layers[-1][2]

    def front(self, y):
        """z da frente e meia largura na altura y (degraus)."""
        i = np.clip(np.searchsorted(self.y, y, side="right") - 1, 0, len(self.layers) - 1)
        r = np.array([q[1] for q in self.layers])[i]
        z = np.array([q[2] for q in self.layers])[i]
        return z - r, r


# o calor da luz passando pela pele: verde -> oliva -> oliva-âmbar, no máximo metade do brilho da boca
WARM = [(50, 92, 46), (76, 106, 46), (108, 112, 46), (142, 122, 50)]


def _rib(lat, y):
    """Nervura no sentido do jarro, ondulada e fora do centro (no meio ela parte a luz em dois olhos)."""
    return np.mod(lat + 0.35 * np.sin(y * 0.6) + 41.0, 2.5) < 0.5


def body_paint(b):
    def fn(p, n, c):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        lat = x if abs(n[2]) > 0.5 else z
        u = np.clip(y / b.top, 0, 1.15)
        t = 0.40 + 0.26 * u + (0.02 if n[1] > 0.5 else 0.10 if n[1] < -0.5 else 0.0)
        blend = np.round(np.clip(0.10 + 0.55 * u + b.young, 0, 1) * 5)[..., None] / 5
        rgb = ramp(V.LEAF, t) * (1 - blend) + ramp(V.LEAF_YOUNG, t - 0.04) * blend
        blot = noise(p, (2.0, 3.4, 2.0), b.seed)
        lim = 0.78 - 0.13 * u ** 2
        put(rgb, blot > lim, V.MAROON, 0.50 + 0.10 * u)
        put(rgb, blot > lim + 0.09, V.MAROON, 0.34 + 0.10 * u)
        if abs(n[1]) < 0.5:
            rib = _rib(lat, y)
            rgb[rib] = rgb[rib] * 0.82 + np.array((150, 190, 104.0)) * 0.18
        # calor discreto no baixo da barriga: mancha contínua em volta do jarro todo (ruído no espaço, não por face)
        h = b.by1 - b.by0
        mid = b.by0 + 0.12 * h
        g = 0.95 - 0.9 * np.where(y > mid, (y - mid) / (h + 0.5), (mid - y) / (0.4 * h + 2.0)) ** 2
        g = g + 2.6 * (noise(p, (2.6, 4.2, 2.6), b.seed + 3) - 0.60)
        for lim, tone in ((0.30, 0.36), (0.62, 0.68), (1.00, 0.97)):
            put(rgb, (g > lim) & (blot <= 0.80), WARM, tone)
        return rgb
    return fn


def pulse(c):
    return math.sin(2 * math.pi * float(getattr(c["model"], "phase", 0.0)))


def pool_paint(b, w):
    """A boca: a poça acesa na frente (o ponto focal) e a parede de dentro subindo nas costas, cada vez mais funda."""
    def fn(p, n, c):
        x, z = p[..., 0], p[..., 2] - b.zt
        v = (z + w) / (2 * w)                                                      # 0 = frente, 1 = costas
        beat = 0.05 * pulse(c)
        shore = 0.64 - 0.10 * (x / w) ** 2
        t = 0.88 - 0.10 * np.abs(v - 0.30) * 3 + beat
        rgb = ramp(V.AMBER, t, 11)
        glint = np.abs(x + 0.5 + (v - 0.3) * 2) + np.abs(v - 0.25) * w * 1.6 < w * 0.42
        put(rgb, glint, V.AMBER, 1.0, 11)
        wall = v > shore
        put(rgb, wall, V.AMBER, 0.50 - 1.1 * (v - shore) + beat, 11)
        if n[1] < 0.5:                                                             # por baixo e dos lados não há luz
            put(rgb, np.ones(x.shape, bool), V.MAROON, 0.16)
        return rgb
    return fn


def collar_paint(b):
    """Peristômio: lábio grosso e molhado, com riscos finos de vinho escuro que correm para dentro da boca."""
    R = b.mouth

    def fn(p, n, c):
        x, z = p[..., 0], p[..., 2] - b.zt
        r = np.maximum(np.maximum(np.abs(x), np.abs(z)), (np.abs(x) + np.abs(z)) / 1.42)
        ang = np.arctan2(x, z) / (2 * np.pi)
        count = max(10, round(R * 5))
        stripe = np.mod(ang * count + 0.25, 1.0) < 0.34
        t = np.full(x.shape, 0.56 + (0.06 if n[1] > 0.5 else -0.06 if n[1] < -0.5 else 0.0))
        rgb = ramp(V.MAROON, t)
        if n[1] > 0.5:
            put(rgb, r > R - 0.55, V.MAROON, 0.44)
            put(rgb, (r > R - 1.05) & (r < R - 0.5), V.MAROON, 0.80)
        elif abs(n[1]) < 0.5:
            put(rgb, p[..., 1] > b.top + b.rise + b.collar - 0.5, V.MAROON, 0.74)
            put(rgb, p[..., 1] < b.top + b.rise + 0.5, V.MAROON, 0.42)
        put(rgb, stripe, V.MAROON, t - 0.24)
        return rgb
    return fn


def lid_outline(s, total, wmax):
    """Meia largura da tampa: haste curta, coração largo, ponta redonda."""
    u = np.clip(s / total, 0, 1)
    return wmax / 2 * np.sqrt(np.clip(1 - ((u - 0.58) / np.where(u < 0.58, 0.66, 0.43)) ** 2, 0, 1)) + 0.25


def lid_paint(b, wmax):
    """Tampa: por cima, folha verde nova com nervuras e manchas de vinho; por baixo, vinho aquecido pela luz da poça."""
    def fn(s, x, up, n, c, total):
        ax = np.abs(x)
        u = np.clip(s / total, 0, 1)
        half = np.where(s < b.lid[0][1], wmax, lid_outline(s, total, wmax))
        rim = (abs(n[0]) > 0.5) & (half > ax - 0.6)                                  # de perfil a beirada não some
        alpha = (((ax < half) & (abs(up) > 0.5)) | rim).astype(float)
        q = np.stack([x, s, x * 0 + 9], -1)
        if up < 0:                                                                 # o lado que olha para a boca
            warm = np.clip(1.0 - 0.75 * u - 0.55 * ax / wmax, 0, 1)                  # mais quente junto da poça
            rgb = ramp(V.MAROON, 0.40 + 0.50 * warm, 7)
            put(rgb, (np.mod(s - ax * 0.8, 2.0) < 0.5) & (ax >= 0.5) & (warm < 0.6), V.MAROON, 0.34 + 0.30 * warm, 7)
        else:
            t = 0.40 + 0.18 * u
            rgb = ramp(V.LEAF_YOUNG, t)
            put(rgb, (np.mod(s - ax * 0.8, 2.0) < 0.5) & (ax >= 0.5), V.LEAF_YOUNG, t - 0.16)
            put(rgb, noise(q, (1.6, 1.8, 1), b.seed + 21) > 0.62, V.MAROON, 0.50)
            put(rgb, ax < 0.5, V.LEAF_YOUNG, t + 0.14)
        put(rgb, ax > half - 0.6, V.MAROON, 0.48 if up < 0 else 0.56)
        return rgb, alpha
    return fn


def wing_paint(b, y0, y1):
    """Asa: lâmina fina na frente, franjada na beirada. O recorte segue o perfil da barriga."""
    def fn(p, n, c):
        y, z = p[..., 1], p[..., 2]
        f = np.interp(y, (b.y[:-1] + b.y[1:]) / 2, [q[2] - q[1] for q in b.layers])
        real, _ = b.front(y)
        u = np.clip((y - y0) / (y1 - y0), 0, 1)
        w = b.wing * np.sin(np.pi * np.clip(u * 0.94 + 0.02, 0, 1)) ** 0.8
        out = np.minimum(f, real) - z
        rgb = ramp(V.LEAF_YOUNG, 0.30 + 0.25 * u)
        put(rgb, (out > w - 0.5) & (abs(n[0]) > 0.5), V.MAROON, 0.50 + 0.15 * u)
        return rgb, ((out < w) & (abs(n[1]) < 0.5)).astype(float)
    return fn


# ---------------------------------------------------------------------------- o jarro

def pitcher(f, b):
    """Desenha o jarro b no Frame f (a base da primeira camada fica em y = 0)."""
    skin = body_paint(b)
    for i, (h, r, z) in enumerate(b.layers):
        y0, y1 = b.y[i], b.y[i + 1]
        if r < 1.5:
            parts = [(r, r)]
        elif r < 4.5:
            k = 0.5 if r <= 2 else 1.0 if r <= 3 else 1.5
            parts = [(r, r - k), (r - k, r)]
        else:
            parts = [(r, r * 0.5), (r - 1.0, r - 1.0), (r * 0.5, r)]
            parts = [(round(p * 2) / 2, round(q * 2) / 2) for p, q in parts]
        for j, (rx, rz) in enumerate(parts):
            f.box(f"body{i}{'abc'[j]}", (-rx, y0, z - rz), (rx, y1, z + rz), skin, inflate=-EPS * j,
                  tags=("light:6",) if i == b.ib else ())
    lit = ("glow", "noshade")
    # asas
    if b.wing:
        wy0, wy1 = float(b.y[max(1, b.ib - 1)]), b.top - 0.5
        zf = min(q[2] - q[1] for q in b.layers) - b.wing - 0.5
        zf = math.floor(zf * 2) / 2
        wp = wing_paint(b, wy0, wy1)
        n_h = math.floor((wy1 - wy0) * 2) / 2
        for s in (-1, 1):
            f.box(f"wing{'ab'[s > 0]}", (s * b.wing_x - 0.25, wy0, zf), (s * b.wing_x + 0.25, wy0 + n_h, b.zt), wp, inflate=-3 * EPS)
    # boca oblíqua: tudo gira em volta do centro do alto do gargalo
    R, y, z, tl, h = b.mouth, b.top + b.rise, b.zt, -b.tilt, b.collar
    piv = (y, z)
    rn = b.layers[-1][1] + 0.25
    if b.tilt > 30:                                                                # a nuca sobe reta atrás e só o gargalo tomba: sem quina
        f.box("nape", (-rn + 0.5, b.top, z + 0.25), (rn - 0.5, y + 1.0, z + rn - 0.5), skin)
        f.box("throat", (-rn, y - 1.5, z - rn), (rn, y + 0.5, z + rn), skin, rot=tl, pivot=piv)
    else:
        f.box("throat", (-rn, y - 2.0, z - rn), (rn, y + 0.5, z + rn), skin, rot=tl, pivot=piv)
    t = 1.5 if R >= 3 else 1.0
    wi = R - t
    yp = y + max(h - 0.6, 0.62)                                                  # sempre acima do gargalo
    f.box("pool", (-wi, yp - 0.5, z - wi), (wi, yp, z + wi), pool_paint(b, wi), rot=tl, pivot=piv, tags=lit)
    cp = collar_paint(b)
    corners = R > 2
    e, d = R - t - (0.5 if corners else 0.0), R - 0.5
    kw = dict(rot=tl, pivot=piv)
    f.box("lip_f", (-e, y, z - R), (e, y + h, z - R + t), cp, **kw)
    f.box("lip_b", (-e, y, z + R - t), (e, y + h, z + R), cp, **kw)
    f.box("lip_w", (-R, y, z - e), (-R + t, y + h, z + e), cp, **kw)
    f.box("lip_e", (R - t, y, z - e), (R, y + h, z + e), cp, **kw)
    for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)) if corners else ()):          # os cantos arredondam a boca
        xs, zs = sorted((sx * d, sx * (d - t))), sorted((sz * d, sz * (d - t)))
        f.box(f"lip{i}", (xs[0], y, z + zs[0]), (xs[1], y + h, z + zs[1]), cp, inflate=-EPS, **kw)
    # tampa, presa nas costas do colar
    if b.lid:
        a = math.radians(tl)
        dy, dz = h - 0.5, R - 0.75
        hy, hz = y + dy * math.cos(a) - dz * math.sin(a), z + dy * math.sin(a) + dz * math.cos(a)
        wmax = b.lid_w
        lp = lid_paint(b, wmax)
        total, s0, segs = sum(q[1] for q in b.lid), 0.0, []
        for d, l in b.lid:                                                         # cada trecho só da largura que usa
            half = lid_outline(np.linspace(s0, s0 + l, 9), total, wmax)
            half = float(half[4] if s0 == 0 else half.max())                       # a haste é inteira, sem recorte
            segs.append((d, l, min(wmax, math.ceil(half * 4) / 2), 0.5))
            s0 += l
        f.chain("lid", (0.0, hy, hz), segs, lp)
    return f


def vine(f, x, z, segs, top, paint, y=0.6, width=1.0):
    """Cipó que nasce no fundo do jarro (y, z), faz o gancho (segs, de baixo para cima) e sobe até `top` (o teto, nas
    coordenadas do jarro). O último trecho é calculado para acabar exatamente no teto. Devolve o z em que chega lá."""
    dy = sum(math.sin(math.radians(q[0])) * q[1] for q in segs)
    last = math.floor((top - y - dy) * 2 + 0.999) / 2
    return f.chain("vine", (x, top - dy - last, z), list(segs) + [(90, last, width, width)], paint)[1]


def blade(f, name, start, segs, w, seed=0, tone=0.0, colors=V.LEAF_YOUNG):
    """Folha larga em fita: segs = [(direção, comprimento)]."""
    f.chain(name, start, [(d, l, w, 0.5) for d, l in segs], leaf_paint(w, seed, tone, colors))
