"""Comum às armas do vau (ficha art/forge/fichas/item_armas_vau.md): utensílios de uma vila de pescadores virados
arma, em madeira. Começa com "_": não é item, o build e o install pulam.

O que une o conjunto: madeira clara lavada pela água, o gume **tostado** no fogo, corda de rede e nenhum metal.
As peças são cheias (caixas com as seis faces pintadas), não placas como as de ferro: madeira tem espessura.

    wood(ramp, char)   veio irregular em poucos tons ao longo de Y (ou de X); `char(X, Y, Z)` devolve quantos texels
                       para dentro do tostado está cada ponto (<= 0 = madeira limpa), sempre em coordenadas do cubo
                       antes da rotação, para o veio acompanhar o galho inclinado
    rope()             voltas de corda em diagonal
    boards(m, rows)    tábua de contorno livre: uma caixa por trecho (y0, y1, x0, x1)

Ícone: em (a, b) como o de _oficio (a = do punho para a ponta, b < 0 = lado da luz = +X do modelo)."""
import numpy as np

from forge.core import Paint
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import cols

#            0         1         2         3         4         5
WOOD = cols("30271f", "594a3a", "7f6c54", "a18c6c", "bfa986", "dccaa6")    # freixo lavado, bege acinzentado
HEART = cols("23120f", "40221a", "5e3426", "7c4a35", "986349", "b17d5c")   # cerne: cunha e raiz
CHAR = cols("100d0d", "1e1716", "33241d", "553524", "835333")              # tostado: do carvão à queimadura
ROPE = cols("4d3d20", "7e6632", "b29650", "d8c07c", "eedda6")              # corda de rede crua
FLOAT = cols("4f2415", "84421f", "b0622d", "cd8747", "dfa766")             # a boia, ocre desbotado
CUT = cols("7b5a3b", "b58f60", "d9b98a", "ecd6ac")                         # madeira serrada, por dentro


def _hash(a, b, seed):
    n = (np.asarray(a).astype(np.int64) * 374761393 + np.asarray(b).astype(np.int64) * 668265263 + seed * 1274126177)
    n = ((n ^ (n >> 13)) & 0xffffffff) * 1103515245
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def local(fn):
    """fn(X, Y, Z, ctx) -> rgb, em coordenadas do cubo antes da rotação; opaco."""
    def paint(c):
        rgb = fn(c["X"], c["Y"], c["Z"], c)
        return Paint(rgb=rgb, alpha=np.ones(rgb.shape[:2]))
    paint._face = True
    return paint


def grain(col, u, seed):
    """Tom do veio (-1, 0, +1): traços compridos de tamanho e começo diferentes em cada coluna."""
    off = np.floor(_hash(col, 0, seed) * 9)
    seg = np.floor((u + off) / 7.0)
    h = _hash(col, seg, seed + 3)
    return np.where(h < 0.24, -1, np.where(h > 0.84, 1, 0))


def char_rgb(out, d, col, u, seed):
    """O tostado por cima: d = texels para dentro (>0). Queimadura clara na borda, carvão no fundo."""
    out = out.copy()
    d = d + np.floor(_hash(col, 7, seed) * 2.99) - 1                        # a borda sobe e desce por coluna
    deep = np.where(_hash(col, np.floor(u / 5.0), seed + 9) > 0.8, 2, 1)
    v = np.where(d > 3, deep, np.where(d > 1.5, 3, 4)).astype(int)
    m = d > 0
    out[m] = CHAR[v][m]
    return out


def wood(ramp=WOOD, base=3, seed=0, char=None, axis="y", post=None):
    def fn(X, Y, Z, c):
        f = c["face"]
        if axis == "y":
            u, across = Y * 2, X if f in ("north", "south", "up", "down") else Z
        else:
            u, across = X * 2, Y if f in ("north", "south", "east", "west") else Z
        col = np.floor(across * 2).astype(int) + {"north": 0, "south": 17, "east": 31, "west": 47}.get(f, 61)
        lit = {"east": 1, "up": 1, "west": -1, "down": -1}.get(f, 0)
        v = np.clip(base + lit + grain(col, u, seed), 1, len(ramp) - 1).astype(int)
        out = ramp[v]
        if char is not None:
            out = char_rgb(out, np.broadcast_to(char(X, Y, Z), X.shape), col, u, seed)
        if post is not None:
            out = post(X, Y, Z, c, out.copy())
        return out
    return local(fn)


def rope(axis="y", tilt=0.0, ramp=ROPE, seed=0):
    """Corda: voltas de 3 texels (vão escuro, corpo, luz). Com `tilt`, inclinadas: só em face larga; em cabo oitavado
    a inclinação vira xadrez. Um fio puxado aqui e ali quebra a repetição."""
    def fn(X, Y, Z, c):
        u = Y if axis == "y" else X
        w = {"north": X, "south": -X, "east": -Z, "west": Z}.get(c["face"], X) if axis == "y" else Y
        k = np.floor((u + tilt * w) * 2).astype(int) % 3
        lit = {"west": -1, "down": -1}.get(c["face"], 0)
        h = _hash(np.floor(u * 2), np.floor(w * 2) + 13 * len(c["face"]), seed + 5)
        pull = np.where(k == 0, 0, np.where(h > 0.88, 1, np.where(h < 0.12, -1, 0)))
        return ramp[np.clip(np.choose(k, [1, 2, 3]) + lit + pull, 0, 4)]
    return local(fn)


def capped(inner, side):
    """A pintura `inner` em todas as faces menos `side`, que mostra a madeira serrada com um anel."""
    def paint(c):
        if c["face"] != side:
            return inner(c)
        a, b = {"east": ("Y", "Z"), "west": ("Y", "Z"), "up": ("X", "Z"), "down": ("X", "Z")}.get(side, ("X", "Y"))
        r = np.maximum(np.abs(c[a] - c[a].mean()), np.abs(c[b] - c[b].mean()))
        k = np.clip(np.floor(r * 2 + 0.01).astype(int), 0, 3)
        rgb = CUT[np.choose(k, [1, 3, 2, 3])]
        return Paint(rgb=rgb, alpha=np.ones(rgb.shape[:2]))
    paint._face = True
    return paint


def scraped(seed=0):
    """O fio raspado do tostado: a madeira queimada volta a aparecer, clara, com falhas."""
    def fn(X, Y, Z, c):
        h = _hash(np.floor(Y * 2 / 3), np.floor(X * 2), seed)
        return np.where((h < 0.2)[..., None], CHAR[3], np.where((h > 0.6)[..., None], CUT[1], CHAR[4] * 0.5 + CUT[1] * 0.5))
    return local(fn)


def boards(m, name, rows, hz, paint, **kw):
    for n, (y0, y1, x0, x1) in enumerate(rows):
        O.box(m, f"{name}{n}", (x0, x1), (y0, y1), (-hz, hz), paint, **kw)


def pole(m, name, segs, paint, inflate=0.0):
    """Haste torta: trechos (y0, y1, meia largura, desvio em x), cada um oitavado."""
    for n, (y0, y1, r, cx) in enumerate(segs):
        O.octo(m, f"{name}{n}", r, (y0, y1), paint, cx=cx, inflate=inflate - 0.003 * (n % 2))


# ---------------------------------------------------------------- ícone
_SHADE = cols("1c1613", "2e2413")
INK = dict(O.INK, wood=(WOOD[0], _SHADE[0]), heart=(HEART[0], HEART[0]), char=(CHAR[0], CHAR[0]),
           rope=(ROPE[0], _SHADE[1]), float=(FLOAT[0], FLOAT[0]), cut=(HEART[0], HEART[0]))


def strip(ic, a0, a1, lo, hi, ramp=WOOD, part="wood", base=3, char=None, seed=0):
    """Uma peça de madeira ao longo de a: lo..hi em b (número ou função de a), luz em lo e sombra em hi.
    char(a, b) = quanto para dentro do tostado."""
    def at(v, a):
        return v(a) if callable(v) else v
    for x, y, a, b in ic.each():
        if not a0 <= a <= a1 or not at(lo, a) <= b <= at(hi, a):
            continue
        l, h = at(lo, a), at(hi, a)
        v = base + int(grain(np.array(b), np.array(float(a)), seed))
        if h - l >= 2:
            rim = 1 if h - l > 5 else 0
            v += 1 if b <= l + rim else -1 if b >= h - rim else 0
        rgb, p = ramp[int(np.clip(v, 1, len(ramp) - 1))], part
        d = char(a, b) if char else 0
        if d > 0:
            rgb = CHAR[4 if d <= 1 else 3 if d <= 2 else (2 if b <= l + 0.99 else 1)]
            p = "char" if d > 1 else part
        ic.put(x, y, rgb, p)


def rope_icon(ic, a0, a1, half, skew=1, cb=0):
    for x, y, a, b in ic.each():
        if a0 <= a <= a1 and abs(b - cb) <= half:
            k = (a + skew * ((b + 20) // 2)) % 4
            v = [1, 2, 3, 3][k] + (1 if b < cb and k == 3 else 0) - (1 if b >= cb + half and k else 0)
            ic.put(x, y, ROPE[v], "rope")


def draw(name, meta, ic):
    """Fecha o ícone: corta o que passou da margem de 2 px (contorno mais uma folga) e contorna."""
    for q in [q for q in ic.px if not (2 <= q[0] <= 29 and 2 <= q[1] <= 29)]:
        del ic.px[q], ic.parts[q]
    return O.draw_icon(Sprite(name, size=32, color="free", focus=meta["focus"], max_colors=32), ic.outline(INK))
