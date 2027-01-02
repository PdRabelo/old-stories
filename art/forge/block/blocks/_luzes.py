"""O comum das luzes do caminho (`river_cairn`, `shell_lamp`, `reed_lantern`, `glow_snail`): a chama pequena e a
pedra rolada. A chama e o brilho mudam só na pintura, com `m.phase` (0 a 1, o ciclo fecha)."""
import numpy as np

from forge.block.blocks import _vau as V
from forge.core import Paint, noise3

TAU = 2 * np.pi
AMBER = np.array(V.AMBER, float)
EPS = 1.0 / 64


def pulso(c, atraso=0.0):
    """-1..1, que fecha o ciclo: duas ondas, para o tremor não parecer relógio."""
    p = c["model"].phase + atraso
    return 0.7 * np.sin(TAU * p) + 0.3 * np.sin(TAU * 2 * p + 1.3)


def _chama_paint(atraso):
    def fn(c):
        w, h = c["w"], c["h"]
        u = (np.asarray(c["px"], float) + 0.5) / w * 2 - 1
        v = 1 - (np.asarray(c["py"], float) + 0.5) / h
        k = pulso(c, atraso)
        alto = 0.90 + 0.10 * pulso(c, atraso + 0.31)
        t = v / alto
        u = u - 0.38 * k * np.clip(t - 0.35, 0, 1)
        meia = np.where(t < 0.3, 0.55 + t * 1.2, 0.92 * np.clip(1 - ((t - 0.3) / 0.72) ** 2, 0, 1) ** 0.5)
        on = (np.abs(u) <= meia) & (t <= 1.0)
        i = np.where(t > 0.72, 1, np.where(np.abs(u) > meia * 0.55, 2, 3))
        i = np.where((np.abs(u) < 0.4) & (t > 0.12) & (t < 0.48), 4, i)
        return Paint(rgb=AMBER[i], alpha=on.astype(float), glow=on)
    fn._face = True
    return fn


def chama(m, nome, x, y, z, w=2.0, h=3.0, atraso=0.0):
    """Duas chapas cruzadas com o pé em (x, y, z)."""
    p = _chama_paint(atraso)
    for i, ang in enumerate((45.0, -45.0)):
        m.card("root", f"{nome}{i}", (x - w / 2, y, z), (x + w / 2, y + h, z), p, pivot=(x, y, z), rot=(0, ang, 0),
               tags=("glow",))


# do molhado ao alto
CINZA = np.array([(58, 55, 54), (90, 86, 80), (118, 112, 102), (140, 134, 121), (164, 158, 143)], float)
PARDA = np.array([(62, 52, 45), (96, 82, 68), (124, 108, 90), (148, 131, 108), (170, 154, 128)], float)
VERDE = np.array([(47, 54, 49), (76, 85, 74), (100, 109, 93), (121, 129, 110), (145, 150, 128)], float)
MUSGO = np.array([(74, 90, 54), (88, 108, 56), (112, 130, 66)], float)


def pedra_paint(ramp, y0, y1, musgo=0.0, seed=0):
    def fn(c):
        wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
        n = np.asarray(c["n"], float)
        alt = (wy - y0) / max(y1 - y0, 0.5)
        if n[1] > 0.7:
            i = np.full(wx.shape, 3)
            i = np.where(noise3(wx, wy, wz, 0.45, seed) > 0.62, 4, i)
        elif n[1] < -0.7:
            i = np.zeros(wx.shape, int)
        else:
            i = np.where(alt > 0.66, 3, np.where(alt > 0.3, 2, 1))
        rgb = ramp[i.astype(int)]
        if musgo:
            g = noise3(wx, wy * 0.6, wz, 0.5, seed + 7)
            on = (g > 1.0 - musgo) & ((n[1] > 0.7) | ((alt > 0.72) & (g > 1.08 - musgo)))
            rgb = np.where(on[..., None], MUSGO[np.where(n[1] > 0.7, 1 + (g > 0.72), 0).astype(int)], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def aquecida(ramp, fonte, forca=1.0, alcance=7.0, seed=0):
    """A mesma pedra, banhada pela vela em `fonte`: quanto mais perto, mais âmbar. Treme com a chama."""
    def fn(c):
        wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
        d = np.sqrt((wx - fonte[0]) ** 2 + (wy - fonte[1]) ** 2 + (wz - fonte[2]) ** 2)
        k = np.clip(1.0 - (d - 1.5) / alcance, 0, 1) ** 1.3 * forca * (1.0 + 0.10 * pulso(c))
        k = np.floor(np.clip(k, 0, 1) * 5 + 0.5) / 5
        base = ramp[np.where(noise3(wx, wy, wz, 0.6, seed) > 0.55, 3, 2).astype(int)]
        quente = AMBER[1] * 0.45 + AMBER[2] * 0.55
        rgb = base * (1 - k[..., None]) + quente * k[..., None]
        rgb = np.where((k > 0.8)[..., None], AMBER[3] * 0.6 + AMBER[2] * 0.4, rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def seixo(m, nome, x, y, z, w, h, d, ramp, rot=(0, 0, 0), musgo=0.0, seed=0, paint=None):
    """Pedra rolada e chata, de w x h x d com o pé em (x, y, z): corpo em duas caixas cruzadas (quina comida), tampa e
    sola menores. rot gira a pedra inteira em volta do próprio meio (um eixo só)."""
    p = paint or pedra_paint(ramp, y, y + h, musgo, seed)
    piv = (x, y + h / 2, z)
    e = EPS * (2 + seed % 5) / 4

    def caixa(s, lx, lz, a, b, dx=0.0, dz=0.0, inf=0.0):
        m.box("root", f"{nome}_{s}", (x + dx - lx / 2, a, z + dz - lz / 2), (x + dx + lx / 2, b, z + dz + lz / 2), p,
              pivot=piv, rot=rot, inflate=e + inf)

    base, alto = y + 0.5, y + h - 0.5
    caixa("sola", w - 2, d - 2, y, base)
    caixa("a", w, d - 1.5, base, alto)
    caixa("b", w - 1.5, d, base, alto, inf=-EPS / 4)
    caixa("tampa", w - 2.5, d - 2, alto, y + h, dx=0.5 if seed % 2 else -0.5)
