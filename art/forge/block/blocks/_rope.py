"""O comum das duas cordas de salgueiro (`willow_rope`, em pé, e `willow_rope_line`, deitada): cor, torção, voltas, nó,
rabicho e fiapos. As duas saem das mesmas funções, só com o eixo trocado, então têm o mesmo tom, grossura e sentido.

O relevo da torção é um recorte: uma CAPA de 2,5 px com três cordões em hélice, vazada nos sulcos, sobre um MIOLO
escuro de 2 px (com 1,5 px, de raspão se via o céu entre a capa e o miolo). O sulco morde a silhueta (não é só risco
pintado) e custa dois elementos. A hélice dá a volta na peça sem emenda nas quinas e repete a cada
PITCH px; 16 é múltiplo de PITCH, então emenda de bloco em bloco.

Referencial local: `a` corre ao longo da corda; `u` e `v` são o corte, com centro em 0.
    eixo y (em pé):   a = y, u = z, v = x
    eixo x (deitada): a = x, u = y - LINE_Y, v = z
"""
import numpy as np

from forge.core import Paint, hash01 as _hash01

hash01 = np.vectorize(_hash01, otypes=[float], excluded={"seed"})

# CORD de _vau.py puxada de leve para o verde da casca, do escuro ao claro
ROPE = np.array([(64, 55, 34), (100, 86, 52), (131, 116, 71), (160, 144, 92), (188, 173, 120)], float)
W = 2.5             # grossura da corda
PITCH = 4.0         # px entre dois cordões vizinhos (divide 16)
STRANDS = 3
LINE_Y = 8.0        # altura do centro da corda deitada
FACE_SIGN = {"up": 1, "south": 1, "east": 1, "down": -1, "north": -1, "west": -1}
FACE_AXIS = {"up": "y", "down": "y", "south": "z", "north": "z", "east": "x", "west": "x"}


def _box(m, axis, name, a, u, v, paint, **kw):
    """Caixa no referencial da corda: a, u, v = (de, até)."""
    if axis == "y":
        return m.box("root", name, (v[0], a[0], u[0]), (v[1], a[1], u[1]), paint, **kw)
    return m.box("root", name, (a[0], u[0] + LINE_Y, v[0]), (a[1], u[1] + LINE_Y, v[1]), paint, **kw)


def _local(c, axis):
    """(a, s, n_faces): posição ao longo da corda e fração 0..1 da volta em torno dela; s None na ponta cortada."""
    X, Y, Z = (np.asarray(c[i], float) for i in "XYZ")
    f, t = c["cube"].frm, c["cube"].to
    fx, fy, fz = ((P - f[i]) / max(t[i] - f[i], 1e-6) for i, P in enumerate((X, Y, Z)))
    a, u, v = (Y, fz, fx) if axis == "y" else (X, fy, fz)
    fa, sg = FACE_AXIS[c["face"]], FACE_SIGN[c["face"]]
    if fa == axis:
        return a, None
    u_axis = "z" if axis == "y" else "y"
    if fa == u_axis:
        s = v if sg > 0 else 2 + (1 - v)
    else:
        s = 1 + (1 - u) if sg > 0 else 3 + u
    return a, s / 4.0


def _rgb(idx):
    return ROPE[np.clip(np.asarray(idx, int), 0, len(ROPE) - 1)]


def twist(axis, cut=False, dim=0, fray=None, thread=None):
    """Três cordões torcidos. cut: sulco vazado (mostra o miolo). dim: tons a menos. fray = (a do fio mais curto, a do
    mais comprido): desfia a ponta de baixo, coluna a coluna. thread = rampa de um cordão de outra cor: aí são quatro cordões, porque
    só 4 x PITCH divide 16 (com três, o cordão trocava de lugar na emenda dos blocos)."""
    n = 4 if thread is not None else STRANDS
    def fn(c):
        a, s = _local(c, axis)
        if s is None:
            return Paint(rgb=_rgb(np.full(a.shape, 1)), alpha=np.full(a.shape, 0.0 if fray else 1.0))
        t = (a / PITCH + n * s) % 1.0
        i = np.select([t < 0.16, t < 0.32, t < 0.48, t < 0.76, t < 0.9], [0, 1, 2, 3, 2], 1)
        r = hash01(np.floor(a * 2) % 32, np.floor(s * 40), 3, seed=7)       # fibra: uns texels fora do tom
        i = np.where((i == 3) & (r > 0.86), 4, np.where((i >= 2) & (r < 0.10), i - 1, i))
        alpha = np.where((t < 0.16) & cut, 0.0, 1.0)
        if fray:
            col = np.floor(s * 40)
            alpha = np.where(a < fray[1] + (fray[0] - fray[1]) * hash01(col, 5, 1, seed=11), 0.0, 1.0)
            i = np.where(hash01(col, 2, 2, seed=5) < 0.35, i - 1, i)
        rgb = _rgb(i - dim)
        if thread is not None:
            outro = np.floor(a / PITCH + n * s).astype(int) % n == 0
            rgb = np.where(outro[..., None], np.array(thread, float)[np.clip(np.asarray(i - dim, int), 0, len(thread) - 1)], rgb)
        return Paint(rgb=rgb, alpha=alpha)
    fn._face = True
    return fn


def turns(axis, h, a0, seed=0):
    """Voltas de corda em torno do eixo: uma a cada h px a partir de a0, com a torção riscada de través."""
    def fn(c):
        a, s = _local(c, axis)
        if s is None:
            X, Y, Z = (np.asarray(c[i], float) for i in "XYZ")
            d = (X + Z if axis == "y" else Y + Z) / 2.5
            return Paint(rgb=_rgb(np.where(d % 1.0 < 0.3, 1, 2)))
        r = ((a - a0) / h) % 1.0
        i = np.where(r < 0.3, 1, np.where(r < 0.8, 3, 2))
        i = np.where((s * 8 + r * 0.8 + seed * 0.37) % 1.0 < 0.28, np.maximum(i - 2, 1), i)
        return Paint(rgb=_rgb(i))
    fn._face = True
    return fn


def rope(m, axis, a0, a1, name="rope", w=W, thread=None):
    """Trecho de corda: miolo + capa vazada. O miolo fica 1/4 px para dentro, senão as pontas ficam no mesmo plano."""
    h, c = w / 2, (w - 0.5) / 2
    _box(m, axis, f"{name}_core", (a0 + 0.25, a1 - 0.25), (-c, c), (-c, c), core_paint)
    _box(m, axis, name, (a0, a1), (-h, h), (-h, h), twist(axis, cut=True, thread=thread))


def core_paint(c):
    return Paint(rgb=_rgb(np.zeros(np.shape(c["X"]), int)))


core_paint._face = True

# (a, lado, sobe): onde cada fiapo sai da corda
FIBERS = ((2.5, 1, 1), (7.0, -1, -1), (12.5, 1, -1))


def fibers(m, axis, a0, a1):
    """Fiapos: um plano a 45 graus quase todo vazio, com fios de 1 texel saindo da corda."""
    base = 0.0 if axis == "y" else -8.0

    def fn(c):
        X, Y, Z = (np.asarray(c[i], float) for i in "XYZ")
        a, d = (Y, X) if axis == "y" else (X, Y - LINE_Y)
        on = np.zeros(a.shape, bool)
        for fa, side, up in FIBERS:
            for step in range(2):
                da, dd = a - (base + fa + up * step * 0.5), d * side - (1.25 + step * 0.5)
                on |= (np.abs(da) < 0.26) & (np.abs(dd) < 0.26)
        return Paint(rgb=_rgb(np.full(a.shape, 3)), alpha=on.astype(float))
    fn._face = True
    if axis == "y":
        m.card("root", "fibers", (-2, a0, 0), (2, a1, 0), fn, pivot=(0, 0, 0), rot=(0, 45, 0))
    else:
        m.card("root", "fibers", (a0, LINE_Y - 2, 0), (a1, LINE_Y + 2, 0), fn, pivot=(0, LINE_Y, 0), rot=(45, 0, 0))


def tie(m, axis, end, side, tag=""):
    """A amarração junto do hospedeiro em a = end (side = +1: hospedeiro em +a): duas voltas encostadas nele, a segunda
    a 45 graus da primeira (o rolo sai redondo, sem degrau de coluna), e o nó: duas voltas inclinadas que se cruzam."""
    def at(d):
        return end - side * d

    def wrap(name, d, h, w, spin=0.0, tilt=0.0, seed=0):
        a = tuple(sorted((at(d), at(d + h))))
        mid = sum(a) / 2
        pivot = (0, mid, 0) if axis == "y" else (mid, LINE_Y, 0)
        rot = ((tilt, spin, 0) if axis == "y" else (spin, 0, tilt))
        _box(m, axis, name + tag, a, (-w / 2, w / 2), (-w / 2, w / 2), turns(axis, h, a[0], seed), pivot=pivot, rot=rot)

    wrap("turn_a", 0.0, 1.5, 5.0)
    wrap("turn_b", 1.5, 1.5, 4.5, spin=45, seed=1)
    wrap("knot_a", 3.0, 2.0, 4.0, tilt=22.5, seed=2)
    wrap("knot_b", 3.5, 1.5, 3.5, tilt=-22.5, seed=3)


def tail(m, name, x, y, z, length, tilt=0.0, axis="z", thread=None):
    """Rabicho: ponta de corda de 1,5 px que pende de (x, y, z) e termina desfiada."""
    rot = (0, 0, tilt) if axis == "z" else (tilt, 0, 0)
    m.box("root", name, (x - 0.75, y - length, z - 0.75), (x + 0.75, y, z + 0.75),
          twist("y", fray=(y - length + 1.5, y - length - 0.5), thread=thread), pivot=(x, y, z), rot=rot)
