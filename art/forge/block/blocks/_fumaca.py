"""O que o chapéu de chaminé (`chimney_pot`) e o respiro (`smoke_vent`) têm em comum: barro, argamassa, pedra,
fuligem que escorre e o buraco escuro.

Tudo em tons chapados e manchas largas. A fuligem é em degraus (três forças), em fios de 1 px de largura que
descem da boca: preta em cima, mais clara para baixo.
"""
import numpy as np

from forge.core import Paint, noise3

from ._madeira import local, pick

# do escuro ao claro; quentes, com a sombra puxando para o frio
CLAY = [(58, 36, 36), (90, 52, 42), (126, 74, 52), (160, 100, 66), (186, 132, 90)]
MORTAR = [(62, 58, 58), (92, 85, 76), (122, 112, 97), (150, 139, 119), (174, 163, 140)]
STONE = [(46, 46, 54), (68, 70, 74), (96, 96, 94), (124, 121, 110), (152, 146, 130)]
CHAR = [(26, 21, 25), (42, 33, 33), (62, 47, 40), (88, 66, 50), (118, 92, 66)]      # madeira queimada
SOOT = np.array((29, 24, 29), float)
HOLE = np.array((21, 16, 21), float)


def _h(i, seed):
    v = (np.asarray(i, np.int64) * 73856093) ^ (seed * 83492791)
    v = (v ^ (v >> 13)) * 1274126177
    return ((v ^ (v >> 16)) & 1023) / 1023.0


def soot(c, rgb, top, length, seed=0, force=1.0):
    """Escorre de `top` para baixo. length: comprimento médio (px); cada fio tem o seu."""
    n = c["n"]
    X, Y, Z = local(c)
    wy = np.broadcast_to(np.asarray(c["wy"], float), X.shape)
    u = np.asarray(c["wz"] if abs(n[0]) > 0.7 else c["wx"], float)
    u = np.broadcast_to(u, X.shape)
    col = np.floor(u + 0.25 * np.sign(n[0] + n[2])).astype(int)
    side = int(round(n[0] * 3 + n[2] * 7))
    L = length * (0.35 + 1.25 * _h(col + 31 * side, seed + 1) ** 2)
    d = (top - wy) / np.maximum(L, 0.5)
    mix = np.where(d < 0.38, 0.92, np.where(d < 0.72, 0.62, np.where(d < 1.05, 0.32, 0.0))) * force
    return rgb * (1 - mix[..., None]) + SOOT * mix[..., None]


def mat(ramp, tone=2.4, seed=0, top=None, length=5.0, patch=0.8, lip=0.6, force=1.0, inside=None, under=True):
    """Material chapado. top: altura da boca (a fuligem desce dali). inside=(cx, cz): as faces viradas para esse
    eixo são o dentro da boca (pretas). under: a face de baixo fica tisnada."""
    def fn(c):
        X, Y, Z = local(c)
        n = c["n"]
        t = tone + (noise3(X, Y, Z, 0.36, seed + 3) - 0.5) * patch * 2.4
        t = t + (0.5 if n[1] > 0.5 else -0.7 if n[1] < -0.5 else 0.0)
        if lip and abs(n[1]) < 0.5 and c["h"] > 2:
            py = np.asarray(c["py"])
            t = np.where(py == 0, t + lip, t)
        rgb = pick(ramp, t)
        if top is not None:
            if n[1] > 0.5:
                wy = np.broadcast_to(np.asarray(c["wy"], float), X.shape)
                rgb = np.where((wy > top - 1.2)[..., None], rgb * 0.5 + SOOT * 0.5, rgb)
            else:
                rgb = soot(c, rgb, top, length, seed, force)
        if inside is not None and abs(n[1]) < 0.5:
            toward = -(n[0] * (np.asarray(c["wx"], float) - inside[0]) + n[2] * (np.asarray(c["wz"], float) - inside[1]))
            if float(np.mean(toward)) > 0.2:
                rgb = np.broadcast_to(HOLE, rgb.shape)
        return Paint(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def dark(c):
    """O fundo da boca: preto quente, sem desenho."""
    return Paint(rgb=np.broadcast_to(HOLE, (c["h"], c["w"], 3)))


dark._face = True


def ring(m, name, cx, cz, a, y0, y1, paint, **kw):
    """Anel cheio de quina chanfrada (meia largura a): três caixas que só se encostam."""
    m.box("root", name, (cx - a + 1, y0, cz - a), (cx + a - 1, y1, cz + a), paint, **kw)
    m.box("root", name + "_w", (cx - a, y0, cz - a + 1), (cx - a + 1, y1, cz + a - 1), paint, **kw)
    m.box("root", name + "_e", (cx + a - 1, y0, cz - a + 1), (cx + a, y1, cz + a - 1), paint, **kw)


def lip(m, name, cx, cz, a, y0, tops, paint):
    """Boca oca: quatro paredes de 1 px, cada uma numa altura (tops = norte, sul, oeste, leste), e o preto dentro.
    Altura <= y0 = o caco que falta."""
    n, s, w, e = tops
    for nm, lo, hi, y1 in (("n", (cx - a + 1, cz - a), (cx + a - 1, cz - a + 1), n),
                           ("s", (cx - a + 1, cz + a - 1), (cx + a - 1, cz + a), s),
                           ("w", (cx - a, cz - a + 1), (cx - a + 1, cz + a - 1), w),
                           ("e", (cx + a - 1, cz - a + 1), (cx + a, cz + a - 1), e)):
        if y1 > y0:
            m.box("root", f"{name}_{nm}", (lo[0], y0, lo[1]), (hi[0], y1, hi[1]), paint)
    m.box("root", f"{name}_flue", (cx - a + 1, y0, cz - a + 1), (cx + a - 1, y0 + 0.5, cz + a - 1), dark)
