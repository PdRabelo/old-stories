"""Comum às armas de ofício (ficha art/forge/fichas/item_armas_oficio.md): a linha do Gládio de forja
(short_sword.py) para as outras famílias do corpo a corpo. Começa com "_": não é item, o build e o install pulam.

As rampas são as do gládio (copiadas, para refazer o gládio não quebrar estas). As peças finas (lâmina, cabeça de
machado, folha da lança) são **placas**: caixas finas cujas faces largas (norte/sul) recebem o perfil por alpha e
as laterais ficam transparentes, como a lâmina do gládio. Empilhar duas ou três placas de espessuras e recuos
diferentes dá o fio, o corpo e a crista.

Ícone: 32x32 texel a texel na diagonal, como o do gládio. a = quanto se anda do punho para a ponta (sobe à direita),
b = quanto se sai do eixo (b < 0 = em cima à esquerda, o lado da luz). a e b têm a mesma paridade."""
import numpy as np

from forge.core import Paint


def cols(*h):
    return np.array([[int(s[i:i + 2], 16) for i in (0, 2, 4)] for s in h], float)


#            0         1         2         3         4         5         6         7
STEEL = cols("272a36", "3a3f4e", "505767", "6b7384", "8b94a3", "adb6c1", "ced5da", "eef0ea")
SCALE = cols("171318", "251f23", "3a3032", "52454a")                       # carepa do fogo
IRON = cols("191920", "282932", "3b3d48", "535662", "70747f", "969aa2")    # ferragens
LEATHER = cols("22120d", "3d2015", "5a301d", "7a452a", "98603b")
# freixo: madeira clara de veio reto (cabos de machado e haste de lança)
ASH = cols("2a1d16", "45301f", "634529", "805c36", "9c7646", "b8925c")
STEEL_MARK = STEEL[5]


# ---------------------------------------------------------------- pintura por face
def face(fn):
    """fn(X, Y, Z, ctx) -> (rgb, alpha) ou (rgb, alpha, glow), por texel, em coordenadas do modelo (mundo)."""
    def paint(c):
        rgb, a, *glow = fn(c["wx"], c["wy"], c["wz"], c)
        return Paint(rgb=rgb, alpha=np.asarray(a).astype(float), glow=glow[0] if glow else False)
    paint._face = True
    return paint


def solid(fn):
    """fn(X, Y, Z, ctx) -> rgb; opaco em todas as faces."""
    return face(lambda X, Y, Z, c: (fn(X, Y, Z, c), np.ones(X.shape, bool)))


def plate(fn):
    """Placa: fn(X, Y, ctx) -> (rgb (h, w, 3), alpha (h, w) bool), só nas faces norte e sul; laterais transparentes."""
    def f(X, Y, Z, c):
        if c["face"] not in ("north", "south"):
            return np.zeros(X.shape + (3,)), np.zeros(X.shape, bool)
        rgb, a = fn(X, Y, c)
        return rgb, a
    return face(f)


def iron_rgb(c, shape, base, ramp=IRON):
    """Tons chapados com quina de 1 texel (o ferro do gládio)."""
    h, w = shape
    v = np.full((h, w), base) + {"up": 1, "down": -1}.get(c["face"], 0)
    jj, ii = np.mgrid[0:h, 0:w]
    if h > 1:
        v = np.where(jj == 0, v + 1, v)
        v = np.where((jj == h - 1) & (h > 2), v - 1, v)
    if w > 3 and c["face"] in ("north", "south"):
        v = np.where(ii == 0, v + 1, v)
    return ramp[np.clip(v, 0, len(ramp) - 1)]


def iron(base, ramp=IRON):
    return solid(lambda X, Y, Z, c: iron_rgb(c, X.shape, base, ramp))


def leather_along(axis="y", tilt=0.4):
    """Couro enrolado: voltas de 3 texels (sombra, luz, meio) ao longo do eixo do cabo."""
    def fn(X, Y, Z, c):
        u, w = (Y, X) if axis == "y" else (X, Y)
        phase = np.floor((u + tilt * w) * 2).astype(int) % 3
        return LEATHER[np.choose(phase, [1, 3, 2])]
    return solid(fn)


leather = leather_along("y")


def ash_along(axis="y", seed=0):
    """Freixo: veio reto ao longo do eixo, chapado. Faixas de 1 texel em três tons; a face da luz (+X, cima) clareia."""
    def fn(X, Y, Z, c):
        across = {"north": X, "south": X, "east": Z, "west": Z, "up": X, "down": X}[c["face"]] if axis == "y" else Y
        k = np.floor(across * 2 + 0.5).astype(int)
        stripe = (k * 7 + seed) % 5                         # veio: 0..4
        v = np.choose(np.clip(stripe, 0, 4), [3, 2, 3, 4, 3])
        along = Y if axis == "y" else X
        knot = (np.floor(along * 2).astype(int) * 13 + k * 5 + seed) % 23 == 0
        v = np.where(knot, 1, v)
        lit = {"east": 1, "up": 1, "west": -1, "down": -1}.get(c["face"], 0)
        return ASH[np.clip(v + lit, 0, 5)]
    return solid(fn)


# ---------------------------------------------------------------- caixas
def box(m, name, x, y, z, paint, **kw):
    return m.box("root", name, (x[0], y[0], z[0]), (x[1], y[1], z[1]), paint, **kw)


def sym(m, name, hx, y, hz, paint, **kw):
    return box(m, name, (-hx, hx), y, (-hz, hz), paint, **kw)


def octo(m, name, hx, y, paint, inflate=0.0, cx=0.0):
    box(m, name, (cx - hx, cx + hx), y, (-hx, hx), paint, inflate=inflate)
    box(m, name + "_45", (cx - hx, cx + hx), y, (-hx, hx), paint, pivot=(cx, y[0], 0), rot=(0, 45, 0),
        inflate=inflate - 0.015)


def diamond(m, name, cx, cy, side, hz, paint, inflate=0.0):
    h = side / 2
    box(m, name, (cx - h, cx + h), (cy - h, cy + h), (-hz, hz), paint, pivot=(cx, cy, 0), rot=(0, 0, 45),
        inflate=inflate)


def wheel_pommel(m, cy, light, prefix="pom"):
    """O pomo em roda do gládio, centrado em (0, cy): roda de 3,5 px, botão no meio e a espiga rebatida embaixo."""
    R = 1.75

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
        sym(m, f"{prefix}{n}", w, (cy + y0, cy + y1), 0.75, face(wheel))
    diamond(m, f"{prefix}_boss", 0, cy, 1.0, 1.0, light)
    sym(m, f"{prefix}_peen", 0.5, (cy - R - 0.5, cy - R), 0.5, light)


# ---------------------------------------------------------------- ícone na diagonal
class Icon:
    """Ícone 32x32 desenhado em (a, b) a partir de um texel de origem. put() por cima do que já há."""

    def __init__(self, origin):
        self.ox, self.oy = origin
        self.px: dict = {}
        self.parts: dict = {}

    def ab(self, x, y):
        return (x - self.ox) - (y - self.oy), (x - self.ox) + (y - self.oy)

    def xy(self, a, b):
        """O texel de (a, b); a e b com a mesma paridade."""
        return self.ox + (a + b) // 2, self.oy + (b - a) // 2

    def put(self, x, y, rgb, part):
        self.px[(x, y)] = tuple(int(v) for v in rgb)
        self.parts[(x, y)] = part

    def put_ab(self, a, b, rgb, part):
        self.put(*self.xy(a, b), rgb, part)

    def each(self):
        for y in range(32):
            for x in range(32):
                yield x, y, *self.ab(x, y)

    def outline(self, ink):
        """Contorno seletivo: cada texel de fora pega o tom escuro da parte em que encosta. ink[part] = (luz, sombra)."""
        for (x, y), part in list(self.parts.items()):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q not in self.px:
                    self.px[q] = tuple(int(v) for v in ink[part][1 if dx + dy > 0 else 0])
        return self.px


INK = {"blade": (STEEL[0], SCALE[0]), "iron": (IRON[0], IRON[0]), "grip": (LEATHER[0], LEATHER[0]),
       "wood": (ASH[0], ASH[0])}


def draw_icon(s, px):
    groups = {}
    for p, rgb in px.items():
        assert 0 <= p[0] < 32 and 0 <= p[1] < 32, p
        groups.setdefault(rgb, []).append(p)
    for rgb, pts in groups.items():
        s.touch(s.c.at(*pts), rgb)
    return s


def grip_icon(ic, a0, a1, half=2, bands=(), ferrules=()):
    """Cabo de couro na diagonal de a0 a a1 (meia largura em b), com virolas de ferro nas fileiras de `ferrules`."""
    for x, y, a, b in ic.each():
        if a0 <= a <= a1 and abs(b) <= half:
            if a in ferrules:
                ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
            else:
                phase = (a + (b + 2) // 2) % 3
                ic.put(x, y, LEATHER[[1, 3, 2][phase] + (1 if b < -1 else 0) - (1 if b > 1 else 0)], "grip")


def wheel_icon(ic, cx, cy):
    """O pomo em roda do gládio, no ícone, centrado no texel (cx, cy)."""
    for y in range(cy - 3, cy + 4):
        for x in range(cx - 3, cx + 4):
            r = np.hypot(x - cx, y - cy)
            lit = (x - cx) + (y - cy) < 0
            if r <= 2.9:
                ic.put(x, y, IRON[(4 if lit else 2) if r > 1.5 else (1 if lit else 0)], "iron")
    ic.put(cx, cy, IRON[4], "iron")
    ic.put(cx - 2, cy + 2, IRON[3], "iron")


# ---------------------------------------------------------------- pose na mão
def display_scaled(third=None, first=None, hold="blade"):
    """O display de `hold` com outra escala na 3ª e na 1ª pessoa, mantendo o punho onde a pose padrão o põe (arma
    maior que o limite do formato deixa: espadão, lança). Vai no `display` do model3d()."""
    from forge import elements as E
    out = {}
    for persp, s in (("thirdperson_righthand", third), ("firstperson_righthand", first)):
        if s is None:
            continue
        b = E.HOLDS[hold][persp]
        t = np.array(b["translation"], float)
        R = E._rot_xyz(b["rotation"])
        g = np.array(E.GRIP_AT[hold], float) - 8.0
        t2 = t + R @ ((b["scale"] - s) * g)
        out[persp] = dict(rotation=list(b["rotation"]), translation=[float(v) for v in t2], scale=s)
    return out


def plate_local(fn, faces=("north", "south"), u="X"):
    """Placa em coordenadas locais do cubo (antes da rotação): fn(U, Y, ctx) -> (rgb, alpha), U = a coordenada local
    `u` ("X" ou "Z"), só nas faces dadas; as outras transparentes. Para placas giradas (aletas da maça)."""
    def paint(c):
        if c["face"] not in faces:
            return Paint(rgb=np.zeros(c["X"].shape + (3,)), alpha=np.zeros(c["X"].shape))
        rgb, a = fn(c[u], c["Y"], c)
        return Paint(rgb=rgb, alpha=np.asarray(a).astype(float))
    paint._face = True
    return paint
