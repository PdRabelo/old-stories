"""Espada curta de ferro (lote da ferraria, O3 de docs/OFICIOS_FERRARIA.md; ficha art/forge/fichas/item_short_sword.md).
Gládio de forja: lâmina em folha com cintura e barriga, ponta em ogiva, base escura de carepa com a marca do
ferreiro, guarda de ferro curvada para a lâmina com botões, cabo de couro e pomo em roda. k=2 como o resto do mod,
em poucos tons chapados. A versão de ferro velado (veiled_short_sword.py) reaproveita forma, pintura e ícone.

A lâmina são três camadas finas recortadas por alpha (folha = fio, corpo recuado, crista): as faces largas
recebem o perfil, as laterais ficam transparentes. É o que dá curva e ponta sem caixas em escada."""
import numpy as np

from forge.core import Model, Paint
from forge.pixel.core import Sprite


def cols(*h):
    return np.array([[int(s[i:i + 2], 16) for i in (0, 2, 4)] for s in h], float)


#            0         1         2         3         4         5         6         7
STEEL = cols("272a36", "3a3f4e", "505767", "6b7384", "8b94a3", "adb6c1", "ced5da", "eef0ea")
SCALE = cols("171318", "251f23", "3a3032", "52454a")                       # carepa do fogo
IRON = cols("191920", "282932", "3b3d48", "535662", "70747f", "969aa2")    # guarda, virolas e pomo
LEATHER = cols("22120d", "3d2015", "5a301d", "7a452a", "98603b")

META = dict(name="Espada curta de ferro", name_en="Iron Short Sword", kind="held3d", out="item/short_sword.png",
            focus=(14, 17), compare=["iron_sword", "guild_sword"],
            desc="Feita à mão numa forja de vila. Curta, larga e com a marca de quem a forjou.")


def face(fn):
    """fn(X, Y, Z, ctx) -> (rgb, alpha) ou (rgb, alpha, glow), por texel, em coordenadas do modelo."""
    def paint(c):
        rgb, a, *glow = fn(c["wx"], c["wy"], c["wz"], c)
        return Paint(rgb=rgb, alpha=a.astype(float), glow=glow[0] if glow else False)
    paint._face = True
    return paint


# ---------------------------------------------------------------- lâmina: uma linha por fileira de texels
# meia largura em texels (0,5 px), uma entrada por fileira, da base à ponta
HALF = np.array([4] * 8 + [3] * 10 + [4] * 5 + [5] * 8 + [4] * 3 + [3] * 3 + [2] * 3 + [1] * 2)
N = len(HALF)
LEN = N * 0.5
# altura da carepa (em fileiras) por distância ao fio, em cada face: borda irregular escolhida à mão
SCALE_H = {1: (8, 10, 10), -1: (9, 10, 12)}
# marca do ferreiro: um talho de punção atravessado na carepa (fileira, coluna com sinal; -1 e 0 = junto do eixo)
MARK = ((3, -2), (4, -1), (5, 0), (6, 1))


def texel(X, Y):
    i = int(np.floor(abs(X) * 2))              # coluna a partir do eixo (0 = junto da crista)
    j = int(min(max(np.floor(Y * 2), 0), N - 1))
    return i, j, 1 if X > 0 else -1


def blade_rgb(X, Y, steel, scale):
    i, j, s = texel(X, Y)
    d = HALF[j] - 1 - i                        # 0 = fio
    lit = s > 0                                # +X do modelo = esquerda de quem olha = lado da luz
    glint = 25 <= j - (i * s) <= 28            # um reflexo inclinado na barriga
    glint2 = 11 <= j - (i * s) <= 12
    if d >= 1 and j < SCALE_H[s][min(d - 1, 2)]:
        if (j, i if s > 0 else -1 - i) in MARK:
            return steel[5]
        v = (2 if lit else 1) + (1 if j in (7, 8) and i >= 1 else 0) - (1 if j == 0 else 0)
        return scale[v]
    if d <= 0:                                 # fio amolado
        v = 7 if lit else 5
        if (lit and j in (14, 15)) or (not lit and j in (20, 21)):
            v -= 2                             # falhas do uso
        return steel[v]
    if i == 0 and 8 <= j <= N - 6:             # crista: duas águas
        return steel[(6 if lit else 1) + (1 if glint else 0)]
    if d == 1:                                 # chanfro
        return steel[(5 if lit else 3) + (1 if glint else 0)]
    v = 3 if lit else 2
    if j > 28:
        v += 1
    if glint or glint2:
        v += 1
    return steel[v]


def layer(color, inset, jmin=0, jmax=N, maxcol=99):
    """Camada recortada. color(X, Y) -> rgb ou (rgb, brilha)."""
    def fn(X, Y, Z, c):
        h, w = X.shape
        rgb = np.zeros((h, w, 3)); a = np.zeros((h, w), bool); g = np.zeros((h, w), bool)
        for y in range(h):
            for x in range(w):
                i, j, _ = texel(X[y, x], Y[y, x])
                out = color(X[y, x], Y[y, x])
                if isinstance(out, tuple):
                    rgb[y, x], g[y, x] = out
                else:
                    rgb[y, x] = out
                if c["face"] in ("north", "south"):
                    a[y, x] = i < HALF[j] - inset and jmin <= j < jmax and i < maxcol
        return rgb, a, g & a
    return face(fn)


# ---------------------------------------------------------------- ferro e couro: tons chapados, quina de 1 texel
def iron_rgb(c, shape, base):
    h, w = shape
    v = np.full((h, w), base) + {"up": 1, "down": -1}.get(c["face"], 0)
    jj, ii = np.mgrid[0:h, 0:w]
    if h > 1:
        v = np.where(jj == 0, v + 1, v)
        v = np.where((jj == h - 1) & (h > 2), v - 1, v)
    if w > 3 and c["face"] in ("north", "south"):
        v = np.where(ii == 0, v + 1, v)
    return IRON[np.clip(v, 0, 5)]


def iron(base):
    return face(lambda X, Y, Z, c: (iron_rgb(c, X.shape, base), np.ones(X.shape, bool)))


def leather(X, Y, Z, c):
    phase = np.floor((Y + 0.4 * X) * 2).astype(int) % 3       # voltas de 3 texels: sombra, luz, meio
    return LEATHER[np.choose(phase, [1, 3, 2])], np.ones(X.shape, bool)


def box(m, name, x, y, z, paint, **kw):
    return m.box("root", name, (x[0], y[0], z[0]), (x[1], y[1], z[1]), paint, **kw)


def sym(m, name, hx, y, hz, paint, **kw):
    return box(m, name, (-hx, hx), y, (-hz, hz), paint, **kw)


def octo(m, name, hx, y, paint, inflate=0.0):
    sym(m, name, hx, y, hx, paint, inflate=inflate)
    sym(m, name + "_45", hx, y, hx, paint, pivot=(0, y[0], 0), rot=(0, 45, 0), inflate=inflate - 0.015)


def diamond(m, name, cx, cy, side, hz, paint, inflate=0.0):
    h = side / 2
    box(m, name, (cx - h, cx + h), (cy - h, cy + h), (-hz, hz), paint, pivot=(cx, cy, 0), rot=(0, 0, 45),
        inflate=inflate)


def blade_boxes(m, steel=STEEL, scale=SCALE):
    color = lambda X, Y: blade_rgb(X, Y, steel, scale)
    sym(m, "sheet", 2.5, (0, LEN), 0.25, layer(color, 0))
    sym(m, "body", 2.0, (0, LEN - 1.5), 0.5, layer(color, 1))
    sym(m, "spine", 0.5, (4.0, LEN - 3.0), 0.75, layer(color, 1, jmin=8, jmax=N - 6, maxcol=1))


def hilt_boxes(m):
    main, light, dark = iron(2), iron(3), iron(1)
    sym(m, "g_core", 2.0, (-1.5, 0.0), 1.0, main)
    sym(m, "g_lip", 2.0, (0.0, 0.5), 0.75, dark, inflate=-0.02)
    for s, n in ((1, "r"), (-1, "l")):
        x = (1.5, 3.5) if s > 0 else (-3.5, -1.5)
        box(m, f"g_arm_{n}", x, (-1.25, -0.25), (-0.75, 0.75), main, pivot=(s * 1.5, -0.75, 0),
            rot=(0, 0, s * 22.5), inflate=-0.03)
        x2 = (3.0, 4.5) if s > 0 else (-4.5, -3.0)
        box(m, f"g_tip_{n}", x2, (-0.25, 0.75), (-0.5, 0.5), light, pivot=(s * 3.0, 0.25, 0),
            rot=(0, 0, s * 45), inflate=-0.04)
        diamond(m, f"g_bud_{n}", s * 4.2, 1.25, 1.0, 0.75, light, inflate=-0.02)
    diamond(m, "g_boss", 0, -0.75, 1.5, 1.25, light, inflate=-0.05)
    sym(m, "g_rivet", 0.25, (-1.0, -0.5), 1.5, iron(4))

    octo(m, "ferrule_t", 1.0, (-2.0, -1.5), light)
    octo(m, "grip", 0.75, (-6.0, -2.0), face(leather))
    octo(m, "ferrule_b", 1.0, (-6.5, -6.0), light, inflate=-0.01)

    cy, R = -8.25, 1.75

    def wheel(X, Y, Z, c):
        base = iron_rgb(c, X.shape, 2)
        if c["face"] in ("north", "south"):
            r = np.hypot(X, Y - cy)
            lit = (X + (Y - cy)) > 0
            base = np.where((r > 1.2)[..., None], IRON[np.where(lit, 4, 2)], base)
            base = np.where((r <= 1.2)[..., None], IRON[np.where(lit, 1, 0)], base)
        return base, np.ones(X.shape, bool)
    rows = ((-1.75, -1.25, 0.75), (-1.25, -0.75, 1.25), (-0.75, 0.75, 1.75), (0.75, 1.25, 1.25), (1.25, 1.75, 0.75))
    for n, (y0, y1, w) in enumerate(rows):
        sym(m, f"pom{n}", w, (cy + y0, cy + y1), 0.75, face(wheel))
    diamond(m, "pom_boss", 0, cy, 1.0, 1.0, light)
    sym(m, "peen", 0.5, (cy - R - 0.5, cy - R), 0.5, light)


def model3d():
    """Alinhada ao +Y: lâmina para cima, guarda em y=0. Inclinação na mão pelo display (hold="blade")."""
    m = Model("short_sword", texture=128, k=2, color="free")
    m.bone("root")
    blade_boxes(m)
    hilt_boxes(m)
    return dict(model=m, hold="blade", grip=(0, -4.0, 0), display=None)


# ---------------------------------------------------------------- ícone 32x32, texel a texel na diagonal
# a = quanto se anda da guarda para a ponta, b = quanto se sai do eixo (b < 0 = em cima à esquerda, lado da luz)
ORIGIN = (12, 19)                        # texel no meio da guarda
# meia largura da lâmina (em passos de b) por a, de 2 até a ponta (34): base, cintura, barriga, ogiva
ICON_HALF = {a: w for lo, hi, w in ((2, 7, 4), (8, 15, 3), (16, 18, 4), (19, 25, 5), (26, 28, 4), (29, 31, 3),
                                    (32, 33, 2), (34, 34, 0)) for a in range(lo, hi + 1)}
ICON_SCALE = {-1: 7, 1: 9, -2: 7, 2: 8, -3: 6, 3: 8, 0: 8}                 # até que a vai a carepa, por b
ICON_MARK = ((3, 1), (4, 0), (5, -1), (6, -2))


def icon_pixels(steel=STEEL, scale=SCALE, vein=None):
    """{(x, y): rgb}. vein(a, b) -> rgb ou None troca a crista (ferro velado)."""
    px, parts = {}, {}
    ox, oy = ORIGIN

    def put(x, y, rgb, part):
        px[(x, y)] = tuple(int(v) for v in rgb)
        parts[(x, y)] = part

    for y in range(32):
        for x in range(32):
            a = (x - ox) - (y - oy)
            b = (x - ox) + (y - oy)
            w = ICON_HALF.get(a)
            if w is not None and abs(b) <= w:
                lit, d = b < 0, w - abs(b)
                v = vein(a, b) if vein else None
                if v is not None:
                    put(x, y, v, "blade")
                elif d >= 1 and a <= ICON_SCALE.get(b, 7):
                    mark = (a, b) in ICON_MARK
                    put(x, y, steel[5] if mark else scale[3 if lit else 1], "blade")
                elif d <= 0 or a >= 34:
                    nick = (lit and a == 12) or (not lit and a == 22)
                    put(x, y, steel[(7 if b <= 0 else 5) - (2 if nick else 0)], "blade")
                elif b == 0:
                    put(x, y, steel[6], "blade")
                elif b == 1:
                    put(x, y, steel[1], "blade")
                else:
                    glint = 1 if 22 <= a - b <= 25 else 0
                    v = (5 if d == 1 else 3) if lit else (3 if d == 1 else 2)
                    put(x, y, steel[v + glint], "blade")
            # guarda: curva para a lâmina nas pontas
            bend = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 1, 7: 2, 8: 3}.get(abs(b))
            if bend is not None and -2 + bend <= a <= 1 + bend:
                top = a >= bend
                put(x, y, IRON[(4 if top else 2) + (1 if b < -1 else 0) - (1 if b > 3 else 0)], "iron")
            # cabo e virolas
            if -11 <= a <= -3 and abs(b) <= 2:
                if a in (-3, -11):
                    put(x, y, IRON[4 if b < 0 else 2], "iron")
                else:
                    phase = (a + (b + 2) // 2) % 3
                    put(x, y, LEATHER[[1, 3, 2][phase] + (1 if b < -1 else 0) - (1 if b > 1 else 0)], "grip")
    # botões da guarda
    for sb in (-1, 1):
        bx, by = ox + (sb * 8 + 4) // 2, oy + (sb * 8 - 4) // 2
        for dx, dy, v in ((0, 0, 4), (1, 0, 3), (0, 1, 3), (0, -1, 5), (-1, 0, 5)):
            put(bx + dx, by + dy, IRON[v - (1 if sb > 0 else 0)], "iron")
    # pomo em roda e o botão da espiga
    cx, cy = ox - 8, oy + 8
    for y in range(cy - 3, cy + 4):
        for x in range(cx - 3, cx + 4):
            r = np.hypot(x - cx, y - cy)
            lit = (x - cx) + (y - cy) < 0
            if r <= 2.9:
                put(x, y, IRON[(4 if lit else 2) if r > 1.5 else (1 if lit else 0)], "iron")
    put(cx, cy, IRON[4], "iron")
    put(cx - 2, cy + 2, IRON[3], "iron")
    # contorno seletivo: cada texel de fora pega o tom escuro da parte em que encosta
    ink = {"blade": (STEEL[0], scale[0]), "iron": (IRON[0], IRON[0]), "grip": (LEATHER[0], LEATHER[0])}
    for (x, y), part in list(parts.items()):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in px:
                px[q] = tuple(int(v) for v in ink[part][1 if dx + dy > 0 else 0])
    return px


def draw_icon(s, px):
    groups = {}
    for p, rgb in px.items():
        assert 0 <= p[0] < 32 and 0 <= p[1] < 32, p
        groups.setdefault(rgb, []).append(p)
    for rgb, pts in groups.items():
        s.touch(s.c.at(*pts), rgb)
    return s


def build():
    return draw_icon(Sprite("short_sword", size=32, color="free", focus=META["focus"], max_colors=32), icon_pixels())
