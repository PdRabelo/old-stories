"""Candeia de Concha: meia concha de mexilhão gigante cheia de óleo, com um pavio.

A luz: refletida. A parede de trás da concha é alta e forrada de nácar, que devolve a chama para a frente; por fora
a casca é escura.

Desenhos (`look`): no chão, 0 sobre uma forquilha de galho, 1 numa pedra baixa, 2 três conchas em alturas diferentes;
na parede, presa por um laço de corda num prego de madeira, em três inclinações.
"""
import math

import numpy as np

from forge.block.blocks import _luzes as L
from forge.block.blocks import _margem as M
from forge.block.blocks import _vau as V
from forge.core import Paint, noise3

META = dict(name="Candeia de Concha", name_en="Shell Lamp", kind="shape", faces=["floor", "wall"], k=2, texture=256,
            looks=["um", "dois", "tres"], sound="stone", light=11, collision=False, outline="bounds",
            quantize="lab", max_colors=56, animate=dict(frames=6, frametime=5, interpolate=True),
            desc="Meio mexilhão do rio cheio de óleo; a madrepérola espalha a chama.")

CASCA = np.array([(40, 36, 42), (56, 48, 50), (76, 62, 54), (102, 86, 68)], float)
NACAR = np.array([(178, 150, 126), (214, 192, 168), (232, 216, 192), (246, 236, 212)], float)
ROSA = np.array((226, 184, 180), float)
AGUA = np.array((176, 214, 196), float)
OLEO = np.array([(96, 52, 16), (142, 82, 22), (188, 120, 34), (236, 176, 70)], float)

# (meia largura, altura das costas) de trecho em trecho, da dobradiça (-X) ao bojo (+X)
GRANDE = (1.0, [(1.0, 2.0), (2.0, 3.0), (2.5, 4.0), (3.0, 4.5), (3.5, 5.0), (3.5, 5.5), (3.5, 5.5), (3.0, 5.0),
                (2.5, 4.0), (1.5, 2.5)], 1.5)
PEQUENA = (1.0, [(1.0, 1.5), (1.5, 2.5), (2.0, 3.0), (2.5, 3.5), (2.5, 3.5), (2.0, 3.0), (1.0, 2.0)], 1.0)


def _casca(x0, y0):
    """Por fora: faixas de crescimento em volta da dobradiça."""
    def fn(c):
        wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
        d = np.hypot(wx - x0, (wy - y0) * 1.7) + 0.5 * noise3(wx, wy, wz, 0.35, 3)
        i = np.where((d % 3.0) < 0.9, 2, 1)
        i = np.where((d % 7.0) < 0.8, 3, i)
        if c["n"][1] < -0.7:
            i = np.zeros(wx.shape, int)
        return Paint(rgb=CASCA[i])
    fn._face = True
    return fn


def _nacar(x0, y0, fogo, forte=1.0):
    """Madrepérola: perolado quente, com faixas pálidas de rosa e verde-água; doura perto da chama."""
    def fn(c):
        wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
        d = np.hypot((wx - x0) * 0.75, wy - y0) + 0.6 * noise3(wx, wy, wz, 0.3, 11)
        rgb = np.array(NACAR[np.where((d % 4.0) < 1.3, 2, 1)], float)
        fase = d % 5.5
        rgb = np.where(((fase > 2.2) & (fase < 3.2))[..., None], ROSA, rgb)
        rgb = np.where(((fase > 4.2) & (fase < 5.3))[..., None], AGUA, rgb)
        perto = np.clip(1.0 - (np.hypot(wx - fogo[0], wy - fogo[1]) - 1.0) / 6.0, 0, 1)
        perto = np.floor(perto * 4 + 0.5) / 4 * forte * (1.0 + 0.10 * L.pulso(c))
        k = np.clip(perto, 0, 1)[..., None] * 0.62
        rgb = rgb * (1 - k) + L.AMBER[3] * k
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _beira(dentro, fora, n_dentro, topo):
    """O lábio: nácar na face de dentro e na borda de cima, casca por fora."""
    def fn(c):
        n = c["n"]
        if n[2] * n_dentro > 0.7:
            return dentro(c)
        if topo and n[1] > 0.7:
            wx = np.asarray(c["wx"], float)
            return Paint(rgb=np.broadcast_to(NACAR[2], wx.shape + (3,)))
        return fora(c)
    fn._face = True
    return fn


def _oleo(fogo):
    def fn(c):
        wx, wz = np.asarray(c["wx"], float), np.asarray(c["wz"], float)
        d = np.hypot(wx - fogo[0], (wz - fogo[2]) * 1.4) + 0.25 * L.pulso(c)
        i = np.where(d < 1.5, 3, np.where(d < 3.0, 2, np.where(d < 5.0, 1, 0)))
        return Paint(rgb=OLEO[i])
    fn._face = True
    return fn


def concha(m, nome, cx, y0, cz, forma=GRANDE, roll=0.0, atraso=0.0, h_chama=3.5):
    """Concha com o meio em (cx, cz) e o fundo em y0; roll inclina a peça toda em volta do eixo Z. A chama fica em pé."""
    passo, trechos, labio = forma
    n = len(trechos)
    x_ini = cx - n * passo / 2
    piv = (cx, y0 + 1.5, cz)
    rot = (0.0, 0.0, roll)
    fx = cx + passo * (n * 0.18)
    fz = cz - 0.5
    a = math.radians(roll)
    dx, dy = fx - cx, (y0 + 1.0) - piv[1]
    fogo = (cx + dx * math.cos(a) - dy * math.sin(a), piv[1] + dx * math.sin(a) + dy * math.cos(a), fz)
    fora = _casca(x_ini, y0)
    dentro = _nacar(cx + 0.5, y0, fogo)
    oleo = _oleo(fogo)

    def cx_(s, frm, to, p, tags=()):
        m.box("root", f"{nome}_{s}", frm, to, p, pivot=piv, rot=rot, tags=tags)

    for i, (w, costas) in enumerate(trechos):
        a0, a1 = x_ini + i * passo, x_ini + (i + 1) * passo
        cx_(f"f{i}", (a0, y0, cz - w), (a1, y0 + 0.5, cz + w), fora)
        lt = min(1.0, w)
        cx_(f"l{i}", (a0, y0 + 0.5, cz - w), (a1, y0 + labio, cz - w + lt), _beira(dentro, fora, 1.0, True), ("light:9",))
        cx_(f"c{i}", (a0, y0 + 0.5, cz + w - 0.5), (a1, y0 + costas, cz + w), _beira(dentro, fora, -1.0, True))
        cx_(f"n{i}", (a0, y0 + 0.5, cz + w - 1.0), (a1, y0 + max(1.0, costas - 0.5), cz + w - 0.5), dentro,
            ("light:11",))
        if 0 < i < n - 1 and w >= 1.5:
            cx_(f"o{i}", (a0, y0 + 0.5, cz - w + 1.0), (a1, y0 + 1.0, cz + w - 1.0), oleo, ("light:12",))
        if i in (0, n - 1) and w >= 1.5:
            ex = a0 if i == 0 else a1 - 0.5
            cx_(f"e{i}", (ex, y0 + 0.5, cz - w + 1.0), (ex + 0.5, y0 + labio, cz + w - 1.0), dentro, ("light:9",))
    pavio = lambda c: Paint(rgb=np.broadcast_to(np.array((56, 38, 30), float), np.shape(c["wx"]) + (3,)))  # noqa: E731
    pavio._face = True
    m.box("root", f"{nome}_pavio", (fogo[0] - 0.25, fogo[1] - 0.25, fz - 0.25), (fogo[0] + 0.25, fogo[1] + 0.75, fz + 0.25),
          pavio)
    L.chama(m, f"{nome}_fogo", fogo[0], fogo[1] + 0.75, fz, w=round(h_chama * 1.44) / 2, h=h_chama, atraso=atraso)


def _pau(m, nome, x, z, y0, y1, w=1.5, rot=(0, 0, 0), tom=3.0, seed=0):
    m.box("root", nome, (x - w / 2, y0, z - w / 2), (x + w / 2, y1, z + w / 2),
          M.madeira("y", tom=tom, seed=seed, molhado=1.0), pivot=(x, y0, z), rot=rot)


def forquilha(m):
    L.seixo(m, "calco", -1.5, 0.0, 0.5, 4.5, 2.0, 4.0, L.CINZA, musgo=0.4, seed=2)
    _pau(m, "tronco", 0.0, 0.0, 0.0, 5.0, w=2.0, seed=3)
    _pau(m, "bra_e", -0.25, 0.0, 4.0, 9.5, rot=(0, 0, 45), seed=5, tom=3.4)
    _pau(m, "bra_d", 0.25, 0.0, 4.0, 9.5, rot=(0, 0, -45), seed=7)
    _pau(m, "toco", 0.75, 0.0, 2.0, 5.0, w=1.0, rot=(0, 0, -45), seed=9, tom=2.4)
    m.box("root", "laco", (-1.25, 4.0, -1.25), (1.25, 5.5, 1.25), V.cord_paint("y", pitch=2.0))
    concha(m, "c", 0.0, 7.5, 0.0)


def pedra(m):
    L.seixo(m, "p", 0.0, 0.0, 0.5, 11.0, 3.5, 9.0, L.PARDA, musgo=0.4, seed=4)
    L.seixo(m, "q", 5.0, 0.0, -4.0, 4.0, 2.0, 3.5, L.CINZA, rot=(0, 22.5, 0), seed=6)
    concha(m, "c", -0.5, 3.5, 0.5)


def tres(m):
    concha(m, "a", -3.5, 0.0, -2.5, PEQUENA, h_chama=3.0)
    L.seixo(m, "p", 4.0, 0.0, 0.0, 5.5, 3.5, 5.0, L.CINZA, musgo=0.35, seed=1)
    concha(m, "b", 4.0, 3.5, 0.0, PEQUENA, atraso=0.37, h_chama=3.0)
    _pau(m, "estaca", -1.5, 3.5, 0.0, 8.0, w=1.5, seed=11)
    concha(m, "c", -1.5, 8.0, 3.5, PEQUENA, atraso=0.71, h_chama=3.0)


def _laco(alvos, topo):
    """Dois fios retos do prego às pontas da concha, pintados numa chapa."""
    def fn(c):
        wx, wy = np.asarray(c["wx"], float), np.asarray(c["wy"], float)
        on = np.zeros(wx.shape, bool)
        tom = np.full(wx.shape, 2)
        for ax, ay in alvos:
            vx, vy = ax - topo[0], ay - topo[1]
            t = np.clip(((wx - topo[0]) * vx + (wy - topo[1]) * vy) / (vx * vx + vy * vy), 0, 1)
            d = np.hypot(wx - topo[0] - t * vx, wy - topo[1] - t * vy)
            hit = d < 0.36
            on |= hit
            tom = np.where(hit, np.where((t * math.hypot(vx, vy)) % 2.0 < 1.0, 3, 1), tom)
        return Paint(rgb=np.array(V.CORD, float)[tom], alpha=on.astype(float))
    fn._face = True
    return fn


def parede(m, roll):
    y0, cz = 4.0, 4.5
    concha(m, "c", 0.0, y0, cz, roll=roll)
    a = math.radians(roll)
    alvos = []
    for ex, ey in ((-5.5, 1.0), (5.5, 1.5)):
        dy = ey - 1.5
        alvos.append((ex * math.cos(a) - dy * math.sin(a), y0 + 1.5 + ex * math.sin(a) + dy * math.cos(a)))
    topo = (0.0, 14.0)
    m.card("root", "fios", (-7.0, y0 - 2.0, cz + 0.25), (7.0, 14.0, cz + 0.25), _laco(alvos, topo))
    m.box("root", "prego", (-0.75, 13.0, cz - 1.5), (0.75, 14.5, 8.0), M.madeira("z", tom=2.6, seed=13, molhado=0))
    m.box("root", "no", (-1.25, 12.75, cz - 1.0), (1.25, 14.75, cz + 0.5), V.cord_paint("x", pitch=2.0))


def model(m, face, variant):
    if face == "floor":
        (forquilha, pedra, tres)[variant](m)
    else:
        parede(m, (0.0, 22.5, -22.5)[variant])
