"""Forja de blocos: texturas 16x16 que repetem (tileáveis) descritas em código.

Um bloco é um arquivo Python em `blocks/`. Ele descreve as faces do bloco como `Tile` (superfície que
repete) ou, para plantas, como `Sprite` da forja de pixel (16x16 com transparência e contorno).

Diferença em relação à forja de pixel: numa parede a textura se repete em todas as direções, então
**não pode haver luz do tile inteiro** (senão a parede vira um xadrez) nem contorno externo. A luz do
bloco é o próprio jogo que faz (topo 1.0, norte/sul 0.8, leste/oeste 0.6, baixo 0.5). O que o pixel faz
aqui é só a estrutura: tijolos, placas, tábuas, grão, veios, cada peça com seu tom e seu bisel.

Por isso toda forma e todo ruído deste módulo são **periódicos** (calculados no toroide), e o QA mede a
costura: a coluna da direita tem que casar com a da esquerda e a linha de baixo com a de cima.

Coordenadas: índice de pixel, x para a direita, y para baixo; o centro do pixel (x, y) fica em (x, y).

Cor livre (docs/FORJA_ITENS_V3.md 5.2): `Tile(name, color="free", material="brick")`. As mesmas operações
(`patches`, `fill`, `blob`, `mark`, `speckle`, `vary`), mas a rampa é qualquer cadeia de `forge.color.RampSet`
(nome da casa, lista de chaves, rampa derivada com `t.rs.ramp(...)` ou lista de RGB) e a posição na rampa
é contínua: no `bake` cada pixel vira a cor OKLab da rampa naquele ponto, com deslocamento de matiz (sombra
fria, luz quente), e só no fim a face inteira é quantizada em OKLab (mediana) para `max_colors` tons, que
por padrão é o teto da faixa do material (`MATERIAL_COLORS`). Cores forçadas (chave da paleta ou RGB) ficam
exatas e não votam na quantização. O modo `"ramp"` (padrão) continua idêntico byte a byte.

Técnicas V3 (5.3): `TileCanvas.clusters` (aglomerados em vez de grão), `patches(chips=, cracks=, joint="deep")`
(variação por peça e junta funda), `TileCanvas.grain_lines` (veio de madeira contínuo) e `META["variants"]`
(o `build(variant)` recebe o índice; o blockstate sorteia por posição).
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.color import RampSet, hue_shifted, lab_of, oklab_to_srgb, quantize_lab, srgb_to_oklab
from forge.pixel.core import COLORS, EMPTY, RAMPS, Canvas, Mask

# Faixa de tons por material (docs 5.2, conferida no vanilla: tijolos 9, tábuas 7, areia 6, pedra 4 a 9).
MATERIAL_COLORS = {"stone": (6, 10), "brick": (6, 10), "plank": (5, 8), "sand": (4, 6), "plaster": (4, 7)}

OFFSETS = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]


# ----------------------------------------------------------------------------- toroide

def roll(a, dx, dy):
    """Desloca com volta (toroide): out[y, x] = a[y - dy, x - dx]."""
    return np.roll(np.roll(a, dy, axis=0), dx, axis=1)


def grow_wrap(a, diagonal=False):
    out = a.copy()
    dirs = OFFSETS[1:] if diagonal else OFFSETS[1:5]
    for dx, dy in dirs:
        out = out | roll(a, dx, dy)
    return out


def distance_inside_wrap(mask: np.ndarray) -> np.ndarray:
    """Distância de cada pixel de dentro até o pixel de fora mais próximo, medida no toroide.
    Zero fora da máscara; se a máscara é tudo, devolve um valor grande (não existe borda)."""
    n = mask.shape[0]
    if mask.all():
        return np.full(mask.shape, float(n), float)
    iy, ix = np.nonzero(mask)
    oy, ox = np.nonzero(~mask)
    out = np.zeros(mask.shape, float)
    if len(iy) == 0:
        return out
    dx = np.abs(ix[:, None] - ox[None, :])
    dy = np.abs(iy[:, None] - oy[None, :])
    dx = np.minimum(dx, n - dx)
    dy = np.minimum(dy, n - dy)
    out[iy, ix] = np.hypot(dx, dy).min(axis=1)
    return out


def hash2(x, y, seed):
    """Ruído inteiro determinístico em [0, 1)."""
    h = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263
         + np.int64(int(seed) & 0xFFFFFFF) * np.int64(2654435761))
    h = (h ^ (h >> 13)) * np.int64(1274126177)
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF) / float(0x1000000)


def hash1(i, seed):
    return float(hash2(np.array([int(i)]), np.array([0]), seed)[0])


def components_wrap(lv):
    """Componentes 4-conexos de mesmo valor, no toroide. -> (ids (n, n), tamanhos {id: n})."""
    n = lv.shape[0]
    ids = np.full(lv.shape, -1, int)
    sizes = {}
    cur = 0
    for y in range(n):
        for x in range(lv.shape[1]):
            if ids[y, x] >= 0:
                continue
            ids[y, x] = cur
            stack, cnt = [(y, x)], 0
            while stack:
                cy, cx = stack.pop()
                cnt += 1
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = (cy + dy) % n, (cx + dx) % lv.shape[1]
                    if ids[ny, nx] < 0 and lv[ny, nx] == lv[y, x]:
                        ids[ny, nx] = cur
                        stack.append((ny, nx))
            sizes[cur] = cnt
            cur += 1
    return ids, sizes


def _merge_small(lv, min_size, rounds=4):
    """Pedaços com menos de `min_size` texels tomam o valor mais comum em volta deles."""
    lv = lv.copy()
    for _ in range(rounds):
        ids, sizes = components_wrap(lv)
        small = [c for c, k in sizes.items() if k < min_size]
        if not small:
            break
        for c in small:
            m = ids == c
            ring = grow_wrap(m) & ~m
            vals, counts = np.unique(lv[ring], return_counts=True)
            if len(vals):
                lv[m] = vals[np.argmax(counts)]
    return lv


# ----------------------------------------------------------------------------- formas periódicas

class TileCanvas(Canvas):
    """As formas do Canvas da forja de pixel, mas periódicas (a forma sai de um lado e volta do
    outro), mais estrutura e ruído que repetem: tijolos, tábuas, células e grão."""

    def _tiled(self, fn, *pts, **kw):
        m = self.empty()
        n = self.n
        for ox, oy in OFFSETS:
            moved = [(p[0] + ox * n, p[1] + oy * n) for p in pts]
            m = m | fn(*moved, **kw)
        return m

    def capsule(self, p0, p1, r):
        return self._tiled(lambda a, b: Canvas.capsule(self, a, b, r), p0, p1)

    def ellipse(self, c, r):
        return self._tiled(lambda a: Canvas.ellipse(self, a, r), c)

    def rect(self, x0, y0, x1, y1):
        return self._tiled(lambda a, b: Canvas.rect(self, a[0], a[1], b[0], b[1]), (x0, y0), (x1, y1))

    def poly(self, pts):
        return self._tiled(lambda *q: Canvas.poly(self, list(q)), *pts)

    def path(self, pts, r):
        m = self.empty()
        for a, b in zip(pts, pts[1:]):
            m = m | self.capsule(a, b, r)
        return m

    # ------------------------------------------------------------------ estrutura
    def bricks(self, bw=8, bh=4, offset=0.5, mortar=True):
        """Fiadas de tijolos. Devolve (labels, junta). bw e bh têm que dividir o tamanho; com
        deslocamento de meio tijolo o número de fiadas tem que ser par, senão não fecha na volta."""
        n = self.n
        assert n % bw == 0 and n % bh == 0, "tijolo tem que dividir o tamanho do tile"
        rows = n // bh
        assert offset in (0, 1) or rows % 2 == 0, "fiadas ímpares com deslocamento não repetem"
        labels = np.zeros((n, n), int)
        for y in range(n):
            row = y // bh
            shift = int(round(row * offset * bw)) % n
            for x in range(n):
                col = ((x + shift) % n) // bw
                labels[y, x] = 1 + row * (n // bw) + col
        if n // bw == 1:
            # tijolo da largura do tile: ele encosta em si mesmo na volta, então os labels não mudam
            # na junta vertical; ela é marcada à mão (com bw < n o label já muda ali, nada a fazer)
            Y, X = np.mgrid[0:n, 0:n]
            shift = (np.rint((Y // bh) * offset * bw).astype(int)) % n
            joint = ((X + shift) % bw) == 0
            labels, border = self._cut(labels, False)
            border = Mask(border.a | joint)
            if mortar:
                labels = labels.copy()
                labels[border.a] = 0
            return labels, border
        return self._cut(labels, mortar)

    def planks(self, height=8, seed=1, cuts=1, mortar=True, axis="y"):
        """Tábuas (faixas) com um corte por tábua. Devolve (labels, junta)."""
        n = self.n
        assert n % height == 0
        rows = n // height
        labels = np.zeros((n, n), int)
        for row in range(rows):
            start = int(hash1(row * 7 + 1, seed) * n)
            for k in range(n):
                pos = (start + k) % n
                piece = min(k * (cuts + 1) // n, cuts)
                for i in range(height):
                    y, x = row * height + i, pos
                    if axis == "y":
                        labels[y, x] = 1 + row * 16 + piece
                    else:
                        labels[x, y] = 1 + row * 16 + piece
        if cuts == 0:
            # tábua inteira (16): ela encosta em si mesma na volta, então o corte em `start` é marcado
            # à mão, como a junta vertical do tijolo da largura do tile
            joint = np.zeros((n, n), bool)
            for row in range(rows):
                start = int(hash1(row * 7 + 1, seed) * n)
                for i in range(height):
                    if axis == "y":
                        joint[row * height + i, start] = True
                    else:
                        joint[start, row * height + i] = True
            labels, border = self._cut(labels, False)
            border = Mask(border.a | joint)
            if mortar:
                labels = labels.copy()
                labels[border.a] = 0
            return labels, border
        return self._cut(labels, mortar)

    def bands(self, width=4, axis="x", phase=0):
        """Faixas paralelas (caneluras de coluna, ripas): devolve (labels, borda)."""
        n = self.n
        assert n % width == 0, "a faixa tem que dividir o tamanho do tile"
        Y, X = np.mgrid[0:n, 0:n]
        v = (X if axis == "x" else Y) + phase
        labels = 1 + (v % n) // width
        return self._cut(labels, False)

    def cells(self, count=7, seed=1, stretch=(1.0, 1.0), mortar=False):
        """Células de Worley periódicas (pedra rachada, placas). Devolve (labels, borda)."""
        n = self.n
        idx = np.arange(count)
        px = hash2(idx, np.zeros(count, int), seed) * n
        py = hash2(idx, np.ones(count, int), seed + 31) * n
        best = np.full((n, n), 1e9)
        labels = np.zeros((n, n), int)
        Y, X = np.mgrid[0:n, 0:n].astype(float)
        for i in range(count):
            dx = np.abs(X - px[i])
            dy = np.abs(Y - py[i])
            dx = np.minimum(dx, n - dx) / stretch[0]
            dy = np.minimum(dy, n - dy) / stretch[1]
            d = np.hypot(dx, dy)
            take = d < best
            best[take] = d[take]
            labels[take] = i + 1
        return self._cut(labels, mortar)

    def _cut(self, labels, mortar):
        """Marca como junta (label 0) os pixels que tocam outra peça em cima ou à esquerda."""
        border = np.zeros(labels.shape, bool)
        for dx, dy in ((1, 0), (0, 1)):
            border |= roll(labels, dx, dy) != labels
        if mortar:
            labels = labels.copy()
            labels[border] = 0
        return labels, Mask(border)

    def clusters(self, period=8, seed=1, levels=4, detail=0.45, min_size=2):
        """Aglomerados (o "pedregulho" do vanilla, 5.3): ruído de valor periódico de duas escalas (`period` e
        metade), cortado em `levels` níveis de população igual, e limpeza dos pedaços menores que `min_size`
        texels (viram o nível que mais os cerca). Devolve inteiros centrados em 0 (ex.: -1,5..1,5 com 4
        níveis), para `Tile.vary(campo, passo)`."""
        f = self._value_noise(period, seed) + detail * self._value_noise(max(period // 2, 1), seed + 5)
        f = f + 0.001 * self.random(seed + 9)                       # desempate estável
        qs = np.quantile(f, np.linspace(0, 1, levels + 1)[1:-1])
        lv = np.searchsorted(qs, f).astype(int)
        lv = _merge_small(lv, min_size)
        return lv - (levels - 1) / 2.0

    def grain_lines(self, labels, spacing=2.0, wave=0.7, waves=1, seed=1, axis="x"):
        """Veio de madeira (5.3): linhas contínuas ao longo da peça (eixo `axis`), com ondulação periódica
        (`waves` ondas inteiras por tile, então fecha na volta). Cada peça sorteia a fase, então o corte
        entre duas tábuas quebra o veio. Devolve um campo em -1..1: -1 em cima da linha escura, +1 no
        anel claro entre duas linhas, para `Tile.vary(campo, passo, mask=...)`."""
        n = self.n
        Y, X = np.mgrid[0:n, 0:n].astype(float)
        along, across = (X, Y) if axis == "x" else (Y, X)
        out = np.zeros((n, n))
        for i in np.unique(labels[labels > 0]):
            m = labels == i
            ph = hash1(int(i), seed) * 2 * np.pi
            off = hash1(int(i) + 101, seed) * spacing
            pos = across + off + wave * np.sin(2 * np.pi * waves * along / n + ph)
            ph2 = (pos / spacing) % 1.0                               # 0 = em cima da linha
            d = np.minimum(ph2, 1.0 - ph2) * spacing                 # distância à linha em texels
            out[m] = np.clip(1.0 - 2.0 * d[m] / max(spacing * 0.5, 1e-6), -1.0, 1.0) * -1.0
        return out

    def noise(self, period=4, seed=1, octaves=1):
        """Ruído de valor periódico em [0, 1); a rede tem lado `period` (tem que dividir o tile)."""
        out = np.zeros((self.n, self.n))
        amp, total = 1.0, 0.0
        for o in range(octaves):
            p = period // (2 ** o)
            if p < 1:
                break
            out = out + amp * self._value_noise(p, seed + o * 17)
            total += amp
            amp *= 0.5
        return out / max(total, 1e-9)

    def _value_noise(self, period, seed):
        n = self.n
        lat = max(n // period, 1)
        gi = np.arange(lat)
        g = hash2(np.repeat(gi, lat), np.tile(gi, lat), seed).reshape(lat, lat)
        Y, X = np.mgrid[0:n, 0:n].astype(float)
        fx, fy = X / period, Y / period
        x0, y0 = np.floor(fx).astype(int) % lat, np.floor(fy).astype(int) % lat
        x1, y1 = (x0 + 1) % lat, (y0 + 1) % lat
        tx, ty = fx - np.floor(fx), fy - np.floor(fy)
        sx, sy = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = g[y0, x0] * (1 - sx) + g[y0, x1] * sx
        b = g[y1, x0] * (1 - sx) + g[y1, x1] * sx
        return a * (1 - sy) + b * sy

    def grain(self, seed=1, density=0.5):
        """Máscara de pixels soltos (grão de areia, mica, poeira)."""
        Y, X = np.mgrid[0:self.n, 0:self.n]
        return Mask(hash2(X, Y, seed) < density)

    def random(self, seed=1):
        """Campo aleatório por pixel em [0, 1)."""
        Y, X = np.mgrid[0:self.n, 0:self.n]
        return hash2(X, Y, seed)

    def stripes(self, period=4, axis="y", width=1, phase=0):
        Y, X = np.mgrid[0:self.n, 0:self.n]
        v = Y if axis == "y" else X
        return Mask(((v + phase) % period) < width)

    def label(self, labels, value):
        return Mask(labels == value)

    def where(self, condition):
        """Máscara a partir de uma condição em array (ex.: c.where(ruido > 0.6))."""
        return Mask(np.asarray(condition))


# ----------------------------------------------------------------------------- tile

class Tile:
    """Uma face de bloco: 16x16 que repete, pintada por operações em ordem.

    Cada pixel guarda (rampa, posição na rampa em float). Modo "ramp": `bake()` arredonda e vira chave da
    paleta (trava de paleta). Modo "free": `bake()` amostra a rampa contínua em OKLab, com deslocamento de
    matiz, e quantiza a face no fim (ver o docstring do módulo).
    """

    def __init__(self, name, size=16, light=(-1.0, -1.0, 2.2), color="ramp", material=None,
                 max_colors=None, hue_shift=(-10, 6)):
        assert color in ("ramp", "free"), f"{name}: color={color!r} (use 'ramp' ou 'free')"
        self.name, self.n = name, size
        self.color, self.material, self.hue_shift = color, material, hue_shift
        if material is not None:
            assert material in MATERIAL_COLORS, f"{name}: material {material!r} fora de {sorted(MATERIAL_COLORS)}"
        self.max_colors = max_colors or (MATERIAL_COLORS[material][1] if material else 10)
        self.rs = RampSet()
        self.c = TileCanvas(size)
        L = np.array(light, float)
        self.L = L / np.linalg.norm(L)
        self.ramps: list = []
        self.rampid = np.full((size, size), -1, int)
        self.val = np.zeros((size, size), float)
        self.forced = np.full((size, size), "", dtype="<U1")
        self.fixed = np.zeros((size, size), bool)          # cor livre: texels com cor exata
        self.fixed_lab = np.zeros((size, size, 3), float)
        self.keys = None
        self.rgba = None

    @property
    def free(self):
        return self.color == "free"

    # ------------------------------------------------------------------ interno
    def _ramp(self, ramp):
        if self.free:
            self.rs.dense(ramp)                            # valida já (o erro aponta para a operação)
            ids = [repr(r) for r in self.ramps]
            if repr(ramp) not in ids:
                self.ramps.append(ramp)
                ids.append(repr(ramp))
            return ids.index(repr(ramp)), ramp
        if isinstance(ramp, str) and ramp in RAMPS:
            ramp = RAMPS[ramp]
        for k in ramp:
            assert k in COLORS, f"{self.name}: chave fora da paleta: {k!r}"
        if ramp not in self.ramps:
            self.ramps.append(ramp)
        return self.ramps.index(ramp), ramp

    def _paint(self, mask: np.ndarray, ramp, value):
        rid, _ = self._ramp(ramp)
        self.rampid[mask] = rid
        self.val[mask] = value[mask] if isinstance(value, np.ndarray) else value
        if self.free:
            self.fixed[mask] = False

    def _keys_of(self, ramp):
        if self.free:
            return ramp
        return RAMPS.get(ramp, ramp) if isinstance(ramp, str) else ramp

    def _steps(self, ramp):
        """Número de âncoras da rampa: as posições (level, bevel, tone...) são em passos de âncora."""
        if self.free:
            return len(self.rs.dense(ramp).labs)
        return len(self._keys_of(ramp))

    def _force(self, mask, colour):
        """Cor exata: chave da paleta (str) nos dois modos; RGB (r, g, b) só na cor livre."""
        if not self.free:
            self.forced[mask] = colour
            return
        lab = lab_of(colour) if isinstance(colour, str) else srgb_to_oklab(np.array(colour, float))
        self.fixed[mask] = True
        self.fixed_lab[mask] = lab

    # ------------------------------------------------------------------ operações
    def fill(self, ramp, level=0.5, grain=0.0, height=None, seed=1, mask=None):
        """Superfície amorfa (areia, terra, pedra lisa). `level` é a posição na rampa em 0..1,
        `grain` o ruído por pixel em passos de rampa e `height` um campo de altura periódico
        (array float) que vira luz por normal."""
        keys = self._keys_of(ramp)
        k = self._steps(ramp)
        v = np.full((self.n, self.n), level * (k - 1), float)
        if height is not None:
            v = v + self.normal_light(height) * (k - 1)
        if grain:
            v = v + (self.c.random(seed) - 0.5) * 2 * grain
        m = np.ones((self.n, self.n), bool) if mask is None else mask.a
        self._paint(m, keys, v)
        return self

    def patches(self, labels, ramp, level=0.5, bevel=1.0, tone=0.5, grain=0.25, seed=1,
                gap=None, gap_level=0.0, inner=0.0, chips=0.0, cracks=0.0, notch=1.0,
                joint="flat", deep=0.7, bevel_dark=None):
        """Peças (tijolos, tábuas, placas, células): cada peça ganha seu tom e um bisel de 1 px
        (claro em cima e à esquerda, escuro embaixo e à direita). `labels` vem de `bricks`, `planks`
        ou `cells`; o label 0 é a junta.

        `gap`: cor exata da junta, ou None para a junta usar a rampa em `gap_level`.
        `inner`: escurece o miolo da peça conforme a distância da borda (dá barriga).
        `bevel_dark`: força do lado escuro do bisel (padrão = `bevel`).
        Variação por peça (5.3): `chips` = fração das peças com lasca num canto (2 texels `notch` passos
        mais escuros), `cracks` = fração com rachadura curta (2 a 3 texels da borda para dentro).
        `joint="deep"`: junta funda em dois tons; a junta horizontal (com peça logo acima) recebe a sombra
        e fica `deep` passos mais escura que a vertical.
        """
        keys = self._keys_of(ramp)
        k = self._steps(ramp)
        n = self.n
        body = labels > 0
        v = np.full((n, n), level * (k - 1), float)
        if tone:
            for i in np.unique(labels[body]):
                v[labels == i] += (hash1(int(i), seed) - 0.5) * 2 * tone
        if bevel:
            up = (roll(labels, 0, 1) != labels) & body
            left = (roll(labels, 1, 0) != labels) & body
            down = (roll(labels, 0, -1) != labels) & body
            right = (roll(labels, -1, 0) != labels) & body
            bd = bevel if bevel_dark is None else bevel_dark
            v = v + bevel * (up | left) - bd * (down | right)
        if inner:
            d = np.zeros((n, n))
            for i in np.unique(labels[body]):
                m = labels == i
                d[m] = distance_inside_wrap(m)[m]
            v = v - inner * np.clip(d - 1, 0, 3) / 3.0
        if grain:
            v = v + (self.c.random(seed + 7) - 0.5) * 2 * grain
        if chips or cracks:
            v = v - notch * self._piece_marks(labels, chips, cracks, seed)
        self._paint(body, keys, v)
        if (~body).any():
            if gap is None:
                g = np.full((n, n), gap_level * (k - 1))
                if joint == "deep":
                    g = g - deep * (roll(body, 0, 1) & ~body)          # peça logo acima: sombra
                self._paint(~body, keys, g)
            else:
                self._force(~body, gap)
        return self

    def _piece_marks(self, labels, chips, cracks, seed):
        """0/1 das lascas e rachaduras sorteadas por peça (determinístico pelo seed)."""
        n = self.n
        out = np.zeros((n, n))
        dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
        for i in np.unique(labels[labels > 0]):
            m = labels == i
            outside = [~roll(m, -dx, -dy) for dx, dy in dirs]       # vizinho (x+dx, y+dy) fora da peça
            corner = m & ((outside[0] | outside[1]) & (outside[2] | outside[3]))
            if hash1(int(i) * 3 + 1, seed + 71) < chips:
                cand = np.argwhere(corner)
                if len(cand):
                    y, x = cand[int(hash1(int(i), seed + 72) * len(cand)) % len(cand)]
                    out[y, x] = 1
                    # o segundo texel corre ao longo da borda de cima/baixo da peça
                    sx = 1 if outside[1][y, x] else -1
                    yy, xx = y, (x + sx) % n
                    if m[yy, xx]:
                        out[yy, xx] = 1
            if hash1(int(i) * 3 + 2, seed + 73) < cracks:
                edge = m & np.logical_or.reduce(outside)
                cand = np.argwhere(edge & ~corner)
                if len(cand):
                    y, x = cand[int(hash1(int(i), seed + 74) * len(cand)) % len(cand)]
                    # entra na peça pelo lado oposto ao vizinho de fora, com um passo de lado
                    j = next(j for j in range(4) if outside[j][y, x])
                    dx, dy = -dirs[j][0], -dirs[j][1]
                    length = 2 + int(hash1(int(i), seed + 75) * 2)
                    side = 1 if hash1(int(i), seed + 76) < 0.5 else -1
                    for step in range(length):
                        if not m[y, x]:
                            break
                        out[y, x] = 1
                        y, x = (y + dy) % n, (x + dx) % n
                        if step == 0:
                            y, x = (y + dx * side) % n, (x + dy * side) % n
        return out

    def blob(self, mask: Mask, ramp, level=0.5, profile="round", depth=1.6, facets=None,
             normal=None, relief=1.0, grain=0.0, seed=1, shine=None, edge=None):
        """Inclusão com volume (veio de cristal, nó de madeira, chapéu de cogumelo): sombreada como
        na forja de pixel, mas com distância periódica, então pode atravessar a borda do tile.

        `level` é o tom médio na rampa (0..1) e `relief` o quanto a luz afasta dele."""
        keys = self._keys_of(ramp)
        k = self._steps(ramp)
        a = mask.a
        if not a.any():
            return self
        if normal is not None:
            nv = np.array(normal, float)
            I = np.full((self.n, self.n), float(nv @ self.L / np.linalg.norm(nv)))
        elif facets:
            I = np.full((self.n, self.n), float(np.array([0, 0, 1.0]) @ self.L))
            for fm, nv in facets:
                nv = np.array(nv, float)
                I[fm.a] = float(nv @ self.L / np.linalg.norm(nv))
        else:
            d = distance_inside_wrap(a)
            if profile == "flat":
                h = np.zeros_like(d)
            elif profile == "bevel":
                h = depth * np.minimum(d, 2.0) / 2.0
            else:
                R = max(d[a].max(), 1.0)
                u = np.clip(d / (R + 0.5), 0, 1)
                h = depth * R * np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)) / 2.0
                h[~a] = 0
            I = self.normal_light(h, raw=True)
        v = level * (k - 1) + (I - I[a].mean()) * relief * (k - 1)
        if grain:
            v = v + (self.c.random(seed + 3) - 0.5) * 2 * grain
        self._paint(a, keys, v)
        if shine:
            key = shine[0]
            count = shine[1] if len(shine) > 1 else 1
            cand = np.argwhere(a)
            for j in np.argsort(-I[a])[:count]:
                y, x = cand[j]
                one = np.zeros((self.n, self.n), bool)
                one[y, x] = True
                self._force(one, key)
        if edge:
            ring = grow_wrap(a, diagonal=True) & ~a
            self._force(ring, edge)
        return self

    def normal_light(self, height, raw=False):
        """Luz difusa de um campo de altura periódico. Com raw=False devolve o desvio em torno de 0."""
        h = np.asarray(height, float)
        gx = (roll(h, -1, 0) - roll(h, 1, 0)) / 2
        gy = (roll(h, 0, -1) - roll(h, 0, 1)) / 2
        N = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        N = N / np.linalg.norm(N, axis=-1, keepdims=True)
        I = N @ self.L
        return I if raw else I - I.mean()

    def mark(self, mask: Mask, change):
        """Desloca a posição na rampa (número) ou força uma cor (chave; RGB na cor livre)."""
        if isinstance(change, (str, tuple, list)):
            self._force(mask.a, change)
        else:
            self.val[mask.a] += change
        return self

    def vary(self, field, step=1.0, mask=None):
        """Soma `step * field` à posição na rampa (campo de `clusters` ou `grain_lines`), só na máscara."""
        f = np.asarray(field, float) * step
        if mask is None:
            self.val += f
        else:
            m = mask.a if isinstance(mask, Mask) else np.asarray(mask, bool)
            self.val[m] += f[m]
        return self

    def speckle(self, density, change, seed=1, mask=None):
        """Pontinhos: sal e pimenta na superfície (mica na pedra, grãos escuros na areia)."""
        m = self.c.grain(seed, density)
        if mask is not None:
            m = m & mask
        return self.mark(m, change)

    # ------------------------------------------------------------------ saída
    def bake(self):
        if self.free:
            return self._bake_free()
        n = self.n
        keys = np.full((n, n), EMPTY, dtype="<U1")
        idx = np.clip(np.rint(self.val), 0, None).astype(int)
        for rid, ramp in enumerate(self.ramps):
            m = self.rampid == rid
            if not m.any():
                continue
            take = np.minimum(idx, len(ramp) - 1)
            for y, x in np.argwhere(m):
                keys[y, x] = ramp[take[y, x]]
        forced = self.forced != ""
        keys[forced] = self.forced[forced]
        self.keys = keys
        return keys

    def _bake_free(self):
        n = self.n
        lab = np.zeros((n, n, 3))
        painted = np.zeros((n, n), bool)
        for rid, spec in enumerate(self.ramps):
            m = self.rampid == rid
            if not m.any():
                continue
            dense = self.rs.dense(spec)
            t = np.clip(self.val / max(len(dense.labs) - 1, 1), 0.0, 1.0)
            col = hue_shifted(dense.sample(t), t, self.hue_shift)
            lab[m] = col[m]
            painted |= m
        lab[self.fixed] = self.fixed_lab[self.fixed]
        opaque = painted | self.fixed
        rgba = np.zeros((n, n, 4), np.uint8)
        rgba[..., :3] = np.clip(np.rint(oklab_to_srgb(lab)), 0, 255).astype(np.uint8)
        rgba[..., 3] = np.where(opaque, 255, 0)
        rgba, self.n_colors = quantize_lab(rgba, self.max_colors, keep=self.fixed)
        self.rgba = rgba
        # "chaves" da cor livre: uma letra por cor distinta, do escuro ao claro (para o .txt)
        letters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        order = sorted({tuple(int(v) for v in c) for c in rgba[opaque][:, :3]},
                       key=lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])
        cols = {c: letters[j % len(letters)] for j, c in enumerate(order)}
        keys = np.full((n, n), EMPTY, dtype="<U1")
        for y, x in np.argwhere(opaque):
            keys[y, x] = cols[tuple(int(v) for v in rgba[y, x, :3])]
        self.keys = keys
        self.legend = {v: "#%02x%02x%02x" % k for k, v in cols.items()}
        return keys

    def image(self):
        keys = self.keys if self.keys is not None else self.bake()
        if self.free:
            return Image.fromarray(self.rgba, "RGBA")
        img = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        px = img.load()
        for y in range(self.n):
            for x in range(self.n):
                k = keys[y, x]
                if k != EMPTY:
                    px[x, y] = (*COLORS[k], 255)
        return img

    def array(self):
        """RGBA (n, n, 4) uint8 da face (os dois modos): é o que o QA mede."""
        return np.asarray(self.image().convert("RGBA"))

    def grid_text(self):
        keys = self.keys if self.keys is not None else self.bake()
        text = "\n".join("".join(row) for row in keys)
        if self.free:
            text += "\n# cores: " + " ".join(f"{k}={h}" for k, h in self.legend.items())
        return text
