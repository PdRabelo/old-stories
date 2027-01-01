"""Saco de Dormir (Vau): o leito de quem dorme onde o rio deixa. Esteira de junco, manta de retalhos, um rolo de pano
por travesseiro. Troca o tapete.

A ideia: dois blocos de comprido (o jogador deita e cabe), com UMA ponta da manta virada mostrando o forro claro. O
forro é o ponto focal; o resto são cores lavadas.

Desenhos (`look`): 0 estendido, 1 enrolado e amarrado, 2 desfeito (alguém levantou agora).
O bloco é o pé do leito; o resto avança para longe de quem o pôs (z de -9 a 23).
"""
import numpy as np

from forge.block.blocks import _vau as V
from forge.core import Paint, hash01

META = dict(name="Saco de Dormir", name_en="Bedroll", kind="shape", faces=["floor"], k=2, sound="wool",
            looks=["estendido", "enrolado", "desfeito"], collision=False, texture=256, quantize="lab", max_colors=48,
            look_box={0: (1, 0, 0, 15, 3, 31), 1: (1, 0, 3, 15, 9, 15), 2: (0, 0, 0, 16, 4, 31)},
            desc="Esteira de junco e manta de retalhos. Quem dorme aqui parte cedo.")

# junco seco, do vão à crista (pardo-esverdeado: palha amarela lê como feno)
REED = [(68, 58, 38), (100, 87, 54), (130, 115, 72), (156, 140, 92), (180, 165, 114), (200, 186, 136)]
# retalhos lavados: três tons cada
TERRA = [(100, 54, 44), (128, 72, 56), (154, 94, 70)]
OCHRE = [(128, 100, 56), (156, 124, 72), (180, 148, 92)]
SAGE = [(72, 90, 74), (94, 114, 92), (118, 138, 110)]
BLUE = [(66, 78, 94), (86, 101, 116), (108, 124, 136)]
LINEN = [(150, 136, 108), (184, 170, 138), (210, 197, 163), (228, 217, 186)]

_noise = np.vectorize(lambda a, b, s: hash01(int(a), int(b), 1, seed=s), otypes=[float], excluded={2})


def noise(u, v, s):
    return _noise(np.floor(u * 2 + 100), np.floor(v * 2 + 100), s)


def xz(c):
    return np.asarray(c["X"], float), np.asarray(c["Y"], float), np.asarray(c["Z"], float)


# ------------------------------------------------------------------------------------------- esteira
def reed_paint(i, z0, z1):
    """Um feixe de juncos deitado no comprimento, com o seu tom e duas amarras de cordão."""
    R, C = np.array(REED, float), np.array(V.CORD, float)
    base = (3.0, 2.3, 3.4, 2.6, 3.1, 2.2, 3.2)[i]

    def fn(c):
        x, y, z = xz(c)
        up = c["n"][1] > 0.9
        lx = x - c["cube"].frm[0]
        w = c["cube"].to[0] - c["cube"].frm[0]
        lv = np.full(x.shape, base if up else 1.4)
        if up:
            lv = lv + np.where(lx < 0.5, 0.9, 0) - np.where(lx > w - 0.5, 1.1, 0)           # o feixe é roliço
            lv = lv + np.where(noise(x, np.floor(z / 3), 5 + i) > 0.82, 0.8, 0)
            lv = np.where((z < z0 + 0.5) | (z > z1 - 0.5), 1.2, lv)                           # a ponta cortada
        rgb = R[np.clip(np.round(lv), 0, 5).astype(int)]
        for at in (-5.5, 7.0, 19.0):
            tie = np.abs(z - at) < 0.5
            rgb = np.where(tie[..., None], C[np.where(lx < w / 2, 2, 1)], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


# as pontas desencontradas de cada feixe
REEDS = [(-8.0, 21.0), (-9.0, 22.5), (-7.5, 23.0), (-8.5, 21.5), (-9.0, 23.0), (-7.5, 22.0), (-8.5, 21.0)]


def mat(m):
    for i, (z0, z1) in enumerate(REEDS):
        x0 = -7.0 + 2.0 * i
        m.box("root", f"junco{i}", (x0, 0.0, z0), (x0 + 2.0, 0.5, z1), reed_paint(i, z0, z1))


# ------------------------------------------------------------------------------------------- manta
# (x0, z0, x1, z1, rampa): os retalhos, por cima uns dos outros na ordem
PATCHES = [(-9, -10, 9, 16, TERRA), (-9, -10, -1.5, -0.5, OCHRE), (2.0, -10, 9, 3.0, SAGE), (-9, 6.5, -3.5, 16, BLUE),
           (-1.5, 2.0, 4.0, 9.0, LINEN[:3]), (4.0, 9.0, 9, 16, OCHRE), (-3.5, 9.0, 1.5, 16, SAGE)]


def quilt_paint(keep=None, shift=(0.0, 0.0), flat=0):
    """A manta em (x, z). keep(x, z) -> onde há manta (para o canto virado). shift: arrasta os retalhos (manta puxada)."""
    L = np.array(LINEN, float)

    def fn(c):
        x, y, z = xz(c)
        up = c["n"][1] > 0.9
        u, v = x - shift[0], z - shift[1]
        if not up and abs(c["n"][2]) < 0.9:
            u = x - shift[0]
        lv = np.full(x.shape, 1 + flat)
        rgb = np.zeros(x.shape + (3,))
        idx = np.zeros(x.shape, int)
        for n, (x0, z0, x1, z1, ramp) in enumerate(PATCHES):
            inside = (u >= x0) & (u < x1) & (v >= z0) & (v < z1)
            idx = np.where(inside, n, idx)
        for n, (x0, z0, x1, z1, ramp) in enumerate(PATCHES):
            R = np.array(ramp, float)
            here = idx == n
            edge = (u < x0 + 0.5) | (v < z0 + 0.5) | (u >= x1 - 0.5) | (v >= z1 - 0.5)
            t = lv + np.where(noise(u, v, 11 + n) > 0.97, 1, 0) - np.where(noise(u, v, 21 + n) < 0.03, 1, 0)
            col = R[np.clip(t, 0, 2).astype(int)]
            if n:
                col = np.where(edge[..., None], R[0], col)
                stitch = edge & (np.mod(np.floor((u + v) * 1.0), 3) == 0)
                col = np.where(stitch[..., None], L[1], col)
            rgb = np.where(here[..., None], col, rgb)
        if not up:
            rgb = rgb * np.where((y < 1.0)[..., None], 0.80, 0.92)
        alpha = np.ones(x.shape) if keep is None else keep(x, z).astype(float)
        return Paint(rgb=rgb, alpha=alpha)
    fn._face = True
    return fn


def lining_paint(keep=None, fold=None, low=0, creases=False, stitch=None):
    """O forro claro (a ponta virada e o avesso da manta puxada)."""
    L = np.array(LINEN, float)

    def fn(c):
        x, y, z = xz(c)
        up = c["n"][1] > 0.9
        lv = np.full(x.shape, (2 if up else 1) - low)
        lv = lv + np.where(noise(x, z, 41) > 0.95, 1, 0) - np.where(noise(x, z, 42) < 0.05, 1, 0)
        if creases:                                                  # vincos tortos no pano largado
            w = np.mod(z + 0.5 * x + 1.5 * np.sin(x * 0.9), 5.0)
            lv = np.where(up & (w < 0.6), lv - 1, np.where(up & (w < 1.2), lv + 1, lv))
        if fold is not None:
            d = fold(x, z)
            lv = np.where((d > -0.8) & (d <= 0.1), np.minimum(lv + 1, 3), np.minimum(lv, 2))            # a dobra pega a luz
        rgb = L[np.clip(lv.astype(int), 0, 3)]
        if stitch is not None:
            rgb = np.where((stitch(x, z) & up)[..., None], np.array(TERRA[1], float), rgb)
        alpha = np.ones(x.shape) if keep is None else keep(x, z).astype(float)
        return Paint(rgb=rgb, alpha=alpha)
    fn._face = True
    return fn


# ------------------------------------------------------------------------------------------- rolos
def roll_paint(ramp, center, rings, stripes=None, seed=1):
    """Rolo deitado em X: tiras no corpo e a espiral nas pontas. center=(y, z); rings: cores das voltas na ponta."""
    R = np.array(ramp, float)

    def fn(c):
        x, y, z = xz(c)
        dy, dz = y - center[0], z - center[1]
        if abs(c["n"][0]) > 0.9:
            r = np.hypot(dy, dz) + np.arctan2(dy, dz) / (2 * np.pi)       # espiral
            cols = np.array(rings, float)
            return Paint(rgb=cols[np.floor(r * 1.4).astype(int) % len(cols)])
        up = c["n"][1]
        lv = np.full(x.shape, (2 + (1 if up > 0.5 else (-1 if up < -0.3 else 0))))
        lv = lv - np.where(noise(x, y + z, seed) > 0.9, 1, 0)
        rgb = R[np.clip(lv, 0, len(R) - 1)]
        if stripes:
            rgb = stripes(x, y, z, lv, rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


SECTION = {1.5: [(-1.5, -0.5, 2), (-0.5, 0.5, 2.5), (0.5, 1.5, 2)],
           2.0: [(-2, -1, 1.5), (-1, 1, 2), (1, 2, 1.5)],
           4.0: [(-4, -3, 2), (-3, -1.5, 3.5), (-1.5, 1.5, 4), (1.5, 3, 3.5), (3, 4, 2)]}


def roll(m, name, x0, x1, y, z, r, paint, inflate=0.0):
    """Rolo deitado em X, seção redonda em degraus. Com `inflate`, é a amarra que abraça o rolo."""
    for i, (a, b, half) in enumerate(SECTION[r]):
        m.box("root", f"{name}_{i}", (x0, y + a, z - half), (x1, y + b, z + half), paint,
              inflate=inflate + (i / 64 if inflate else 0.0))


def pillow(m, x0, x1, y, z, name="travesseiro", ties=(-2.5,), r=1.5):
    paint = roll_paint(LINEN, (y, z), [LINEN[2], LINEN[0], LINEN[1]],
                       lambda X, Y, Z, lv, rgb: np.where((np.mod(np.floor(X + 20), 9) == 0)[..., None],
                                                         np.array(BLUE[2], float), rgb), seed=51)
    roll(m, name, x0, x1, y, z, r, paint)
    for i, at in enumerate(ties):
        roll(m, f"{name}_no{i}", at, at + 0.5, y, z, r, V.cord_paint("y", ramp=V.CORD[1:4]), inflate=0.25)


# ------------------------------------------------------------------------------------------- desenhos
def spread(m):
    mat(m)
    # o canto de cima está virado: a manta falta além da diagonal, e a ponta deita por cima mostrando o forro
    x0, x1, z0, z1 = -6.5, 7.0, -6.0, 12.0
    cut = 7.5

    def keep(x, z):
        return ~(((x1 - x) + (z1 - z)) < cut)
    m.box("root", "manta", (x0, 0.5, z0), (x1, 1.5, z1), quilt_paint(keep))

    def flap(x, z):
        d = (x1 - x) + (z1 - z)
        apex = (x - (x1 - cut)) + (z - (z1 - cut)) < 2.2                 # a ponta de pano é romba
        return (x >= x1 - cut) & (z >= z1 - cut) & (d >= cut - 0.25) & ~apex

    def hem(x, z):
        return ((x - (x1 - cut) > 0.8) & (x - (x1 - cut) < 1.4) | (z - (z1 - cut) > 0.8) & (z - (z1 - cut) < 1.4)) \
            & (np.mod(np.floor(x + z), 3) != 0)
    m.box("root", "ponta", (x1 - cut, 1.5, z1 - cut), (x1, 2.0, z1),
          lining_paint(flap, lambda x, z: (cut - 0.25) - ((x1 - x) + (z1 - z)), stitch=hem))
    # duas rugas e a beirada que escorre para a esteira
    m.box("root", "ruga0", (-6.0, 1.5, 0.5), (1.0, 2.0, 2.0), quilt_paint(flat=1))
    m.box("root", "ruga1", (-2.0, 1.5, -4.0), (5.5, 2.0, -3.0), quilt_paint(flat=1))
    m.box("root", "aba", (-7.5, 0.0, -3.0), (-6.5, 1.0, 7.0), quilt_paint(), inflate=1 / 64)
    pillow(m, -5.0, 5.0, 2.0, 17.5)


# as faixas da manta vistas no rolo: (até onde em x, rampa)
BANDS = [(-3.5, SAGE), (-0.5, TERRA), (1.0, LINEN[:3]), (4.0, OCHRE), (6.0, BLUE), (9.0, TERRA)]


def rolled(m):
    """A manta enrolada e amarrada em cima da ponta da esteira. Fica de viés, para a espiral aparecer de frente."""
    L = np.array(LINEN, float)

    def quilt(c):
        x, y, z = xz(c)
        dz = z
        if abs(c["n"][0]) > 0.9:                                     # a ponta: as voltas da manta e do forro
            r = np.hypot(y - 4.0, dz) + np.arctan2(y - 4.0, dz) / (2 * np.pi)
            cols = np.array([LINEN[2], TERRA[1], TERRA[0], LINEN[1], SAGE[1], SAGE[0]], float)
            return Paint(rgb=cols[np.floor(r * 1.3).astype(int) % len(cols)])
        # o x antes do giro, para as faixas ficarem de través no rolo
        h = (y - 0.25) / 8.0                                         # 0 no chão, 1 no alto: é o que arredonda
        lv = np.where(h > 0.62, 2, np.where(h > 0.3, 1, 0))
        rgb = np.zeros(x.shape + (3,))
        lo = -99.0
        for n, (hi, ramp) in enumerate(BANDS):
            R = np.array(ramp, float)
            here = (x >= lo) & (x < hi)
            t = lv + np.where(noise(x, y + z, 61 + n) > 0.94, 1, 0) - np.where(noise(x, y + z, 71 + n) < 0.05, 1, 0)
            col = R[np.clip(t, 0, 2)]
            col = np.where(((x - lo < 0.5) & (n > 0))[..., None], R[0] * 0.85, col)
            col = np.where(((x - lo >= 0.5) & (x - lo < 1.0) & (np.mod(np.floor(y + z), 3) == 0) & (n > 0))[..., None], L[1], col)
            rgb = np.where(here[..., None], col, rgb)
            lo = hi
        rgb = rgb * np.where(h > 0.85, 1.08, np.where(h < 0.12, 0.72, 1.0))[..., None]
        return Paint(rgb=np.clip(rgb, 0, 255))
    quilt._face = True

    turn = dict(pivot=(0.0, 4.0, 0.0), rot=(0, 22.5, 0))
    for i, (a, b, half) in enumerate(SECTION[4.0]):
        m.box("root", f"rolo_{i}", (-6.0, 4.0 + a, -half), (6.0, 4.0 + b, half), quilt, **turn)
    for j, at in enumerate((-4.5, 3.0)):
        for i, (a, b, half) in enumerate(SECTION[4.0]):
            m.box("root", f"amarra{j}_{i}", (at, 4.0 + a, -half), (at + 1.0, 4.0 + b, half),
                  V.cord_paint("y", ramp=V.CORD[:3]), inflate=0.25 + i / 64, **turn)
    # o nó e a ponta do cordão
    m.box("root", "no", (-5.0, 8.25, -1.0), (-3.0, 9.25, 0.5), V.cord_paint("x", pitch=2.0), **turn)
    m.box("root", "fio", (-4.25, 3.5, -5.0), (-3.75, 6.0, -4.5), V.cord_paint("y", pitch=2.0), **turn)
    m.box("root", "fio_alto", (-4.25, 6.0, -5.0), (-3.75, 6.5, -3.5), V.cord_paint("y", pitch=2.0), **turn)
    # a ponta da manta que escapou para a frente
    m.box("root", "escapa", (-2.0, 0.5, -6.0), (4.0, 1.0, -2.0), soft(quilt_paint(shift=(1.0, -4.0))), **turn)
    # a esteira aberta por baixo e para trás, e o travesseiro ao lado dela
    for i, (x0, z1) in enumerate(((-6.5, 8.5), (-4.5, 9.5), (-2.5, 8.0), (-0.5, 9.0), (1.5, 7.5), (3.5, 8.5), (5.5, 7.0))):
        m.box("root", f"sobra{i}", (x0, 0.0, -4.0), (x0 + 2.0, 0.5, z1), reed_paint(i, -4.0, z1))
    pillow(m, -4.0, 3.0, 2.0, 6.5, name="fardo", ties=())


def soft(paint):
    """Come os cantos das faces de cima e de baixo: o monte de pano não tem quina."""
    def fn(c):
        p = paint(c)
        if abs(c["n"][1]) < 0.9:
            return p
        x, y, z = xz(c)
        cube = c["cube"]
        dx = np.minimum(x - cube.frm[0], cube.to[0] - x)
        dz = np.minimum(z - cube.frm[2], cube.to[2] - z)
        a = np.ones(x.shape) if p.alpha is None else p.alpha
        return p._replace(alpha=a * (dx + dz > 1.6))
    fn._face = True
    return fn


def unmade(m):
    mat(m)
    # o lençol onde o corpo estava: pano vincado, mais baixo de tom que a manta
    m.box("root", "lencol", (-5.0, 0.5, -1.0), (1.0, 1.0, 13.0), soft(lining_paint(low=1, creases=True)))
    # a manta jogada para um lado, embolada: montes pequenos de alturas e giros diferentes
    def hump(name, x0, y0, z0, x1, y1, z1, ang=0.0, shift=(4.0, 0.0), flat=0, lining=False):
        p = lining_paint(low=0) if lining else quilt_paint(shift=shift, flat=flat)
        m.box("root", name, (x0, y0, z0), (x1, y1, z1), soft(p), pivot=((x0 + x1) / 2, y0, (z0 + z1) / 2), rot=(0, ang, 0))
    hump("base", 1.0, 0.5, -6.0, 8.5, 1.5, 11.0)
    hump("m0", 2.0, 1.5, -4.0, 7.0, 3.0, 2.0, 22.5, (4.0, 2.0))
    hump("m1", 3.5, 1.5, 1.5, 9.5, 2.5, 7.5, -22.5, (1.0, 4.0))
    hump("m2", 3.5, 3.0, -2.0, 6.0, 4.0, 1.5, -22.5, (6.0, 0.0), 1)
    hump("m3", 1.5, 1.5, 5.5, 5.5, 3.5, 10.0, 45.0, (3.0, -6.0))
    hump("m4", 4.0, 1.5, -7.5, 7.5, 2.0, -3.5, 45.0, (-1.0, 0.0))
    # a ponta virada mostrando o forro, e o pano que escorreu para o chão
    hump("avesso", -0.5, 1.0, -0.5, 3.5, 2.0, 5.5, 22.5, lining=True)
    m.box("root", "cai", (9.0, 0.0, -2.0), (11.0, 1.0, 5.0), soft(quilt_paint(shift=(4.0, -1.0))),
          pivot=(10, 0, 1.5), rot=(0, 22.5, 0))
    m.box("root", "cai_liga", (7.5, 0.0, -1.0), (9.0, 1.0, 3.0), quilt_paint(shift=(4.0, -1.0)), inflate=1 / 64)
    # o travesseiro fora do lugar, amassado
    pillow_paint = roll_paint(LINEN, (1.75, 17.5), [LINEN[2], LINEN[0], LINEN[1]], None, seed=51)
    m.box("root", "trav", (-6.5, 0.5, 15.5), (3.5, 2.0, 19.5), soft(pillow_paint), pivot=(-1.5, 0.5, 17.5), rot=(0, 22.5, 0))
    m.box("root", "trav_alto", (-5.5, 2.0, 16.0), (-1.0, 3.0, 19.0), soft(pillow_paint), pivot=(-1.5, 0.5, 17.5), rot=(0, 22.5, 0))


def model(m, face, look):
    (spread, rolled, unmade)[look](m)
