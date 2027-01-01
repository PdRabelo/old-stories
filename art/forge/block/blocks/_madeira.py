"""O que a roda de carroça, o cesto, a persiana e a floreira têm em comum: madeira gasta em TONS CHAPADOS (sem veio em
listras nem ruído), ferro velho e a folha pequena recortada.

A madeira daqui tem um tom por peça, manchas largas ao longo da fibra, a quina de cima gasta e a ponta cortada mais
escura: o desenho vem da forma (ripa, raio, vara), não da textura.
"""
import numpy as np

from forge.core import Paint, noise3

# do escuro ao claro; quentes, com a sombra puxando para o frio
TIMBER = [(38, 29, 28), (62, 46, 36), (92, 70, 50), (124, 98, 70), (156, 130, 94), (188, 164, 124)]
IRON_OLD = [(32, 29, 34), (50, 45, 48), (72, 66, 66), (100, 92, 88), (140, 130, 120)]


def pick(ramp, t):
    """Cor da rampa no índice t, em meios passos: poucos tons, manchas limpas."""
    R = np.array(ramp, float)
    t = np.clip(np.round(np.asarray(t, float) * 2) / 2, 0, len(R) - 1)
    i = np.floor(t).astype(int)
    j = np.minimum(i + 1, len(R) - 1)
    f = (t - i)[..., None]
    return R[i] * (1 - f) + R[j] * f


def local(c):
    """(X, Y, Z) do desenho, na forma da face."""
    return tuple(np.broadcast_to(np.asarray(c[a], float), (c["h"], c["w"])) for a in "XYZ")


def wood(ramp=TIMBER, tone=2.5, axis=0, seed=0, patch=0.9, edge=0.6, ends=-0.8, post=None):
    """axis: eixo local (0 X, 1 Y, 2 Z) ao longo da fibra. post(c, t, rgb) -> rgb ou (rgb, alpha): marcas da peça."""
    def fn(c):
        P = local(c)
        n = c["n"]
        q = [P[i] * (0.14 if i == axis else 0.75) for i in range(3)]
        t = tone + (noise3(*q, 1.0, seed + 3) - 0.5) * patch * 2
        t = t + (0.4 if n[1] > 0.5 else -0.3 if n[1] < -0.5 else 0.0)
        size = c["cube"].size
        lf = c["face"]
        end_face = (axis == 0 and lf in ("east", "west")) or (axis == 1 and lf in ("up", "down")) \
            or (axis == 2 and lf in ("north", "south"))
        if end_face:
            t = t + ends
        elif edge and lf not in ("up", "down") and c["h"] > 2 and size[1] > 1.0:
            py = np.asarray(c["py"])
            t = np.where(py == 0, t + edge, t)
        rgb = pick(ramp, t)
        alpha = None
        if post:
            out = post(dict(c, P=P), t, rgb)
            if isinstance(out, tuple):
                rgb, alpha = out
            else:
                rgb = out
        return Paint(rgb=rgb, alpha=alpha)
    fn._face = True
    return fn


def iron(tone=1.8, seed=0, rust=0.45, edge=0.8, rust_ramp=None, post=None):
    """Ferro batido que já viu água: manchas de ferrugem e a quina polida pelo uso."""
    from ._vau import RUST
    ramp = rust_ramp or RUST

    def fn(c):
        X, Y, Z = local(c)
        t = tone + (noise3(X, Y, Z, 0.55, seed + 1) - 0.5) * 1.2
        t = t + (0.4 if c["n"][1] > 0.5 else 0.0)
        e = np.asarray(c["edge"])
        if min(c["h"], c["w"]) > 2:
            t = np.where((e < 1) & (noise3(X, Y, Z, 0.9, seed + 7) > 0.52), t + edge, t)
        rgb = pick(IRON_OLD, t)
        g = noise3(X, Y, Z, 0.34, seed + 11)
        m = g > 1.0 - rust
        rgb[m] = pick(ramp, 1.2 + (g - 0.6) * 5)[m]
        if post:
            rgb = post(dict(c, P=(X, Y, Z)), t, rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def leaf(ramp, tone=2.0, flip=False, round_=False):
    """Folha pequena recortada numa chapa: bico nas duas pontas ao longo do lado maior, metade clara, metade escura."""
    def fn(c):
        w, h = c["w"], c["h"]
        px, py = np.asarray(c["px"], float), np.asarray(c["py"], float)
        u = (px + 0.5) / w * 2 - 1
        v = (py + 0.5) / h * 2 - 1
        if h > w:
            u, v = v, u
        if round_:
            inside = u * u + v * v <= 1.25
        else:
            inside = np.abs(v) <= np.clip(1.15 - u * u, 0, 1) + 0.15
        t = tone + np.where((v < 0) != flip, 0.9, 0.0) + np.where(u > 0.4, 0.5, 0.0)
        return Paint(rgb=pick(ramp, t), alpha=inside.astype(float))
    fn._face = True
    return fn


def flat(color):
    """Cor chapada (miolo de flor, terra, fresta)."""
    def fn(c):
        return Paint(rgb=np.broadcast_to(np.array(color, float), (c["h"], c["w"], 3)))
    fn._face = True
    return fn
