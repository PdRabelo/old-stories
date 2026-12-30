"""Broto enrolado (Vau): samambaia nova do tamanho de gente. Talo que sobe em curva e se fecha numa espiral.

O que faz ler BROTO, e não bengala nem báculo:
  - o talo não acaba e começa um aro: a mesma fita afina sem parar do pé ao miolo, por mais de uma volta;
  - o dorso inteiro leva a "crina": penugem ferrugem no meio e folhinhas fechadas dos dois lados, uma por trecho, que
    serrilham a silhueta e dão largura à espiral vista de perfil;
  - cor em rampa única: pé escuro, miolo verde-claro.

Direções (as do `_pitcher.Frame`): 0 = frente, 90 = para cima, e a espiral roda para baixo (ângulo decrescente), então o
lado de fora é sempre o lado "de cima" do trecho.

Desenhos (`look`): 0 alto (um broto), 1 casal (alto e baixo, em planos cruzados), 2 moita (três baixos e uma fronde aberta).
"""
import math

import numpy as np

from forge.block.blocks import _pitcher as N
from forge.block.blocks import _vau as V

META = dict(name="Broto enrolado", name_en="Giant fiddlehead", kind="shape", faces=["floor"], k=2,
            looks=["alto", "casal", "moita"], sound="grass", collision=False, outline="bounds",
            quantize="lab", max_colors=40, texture=128,
            desc="Broto de samambaia do tamanho de gente, enrolado em espiral, com penugem ferrugem no dorso.")

GREEN = [V.LEAF[0], V.LEAF[1], (46, 92, 50), (76, 128, 56), (116, 166, 68), (160, 202, 92), (204, 230, 138)]
FUZZ = [(66, 36, 24), (104, 58, 32), (146, 86, 44), (184, 122, 68)]
EPS = N.EPS


def half(v, lo=0.5):
    return max(lo, round(v * 2) / 2)


def spiral(R, turns, shrink, step, th, d0=90.0, tip=1.0):
    """Trechos (direção, comprimento, grossura) de uma espiral que perde `shrink` do raio por volta."""
    out, n = [], int(round(turns * 360 / step))
    for i in range(n):
        v = i * step / 360
        r = R * shrink ** v
        out.append((d0 - step * (i + 1), half(r * math.radians(step)), half(th + (tip - th) * (i / (n - 1)) ** 0.8, 1.0)))
    d, L, _ = out[-1]
    out[-1] = (d, max(L, tip + 0.5), tip + 1.0)                   # a ponta fechada enche o miolo
    return out


def rachis(s, up, n, total, th, seed):
    u = np.clip(s / total, 0, 1)
    t = 0.20 + 0.66 * u ** 1.1
    if abs(n[0]) > 0.5:                                          # de lado: dorso escuro, ventre claro (separa as voltas)
        t = t + np.where(up > 0.2, -0.10, 0.0) + np.where(up < -0.3, 0.10, 0.0)
    else:
        t = t + (0.05 if np.mean(up) > 0 else -0.12)
    rgb = N.ramp(GREEN, t, 13)
    q = np.stack([s * 0 + n[0] * 3, s, up * 1.2], -1)
    N.put(rgb, (N.noise(q, (0.7, 0.9, 0.7), seed) > 0.74 + 0.35 * u), FUZZ, 0.45 + 0.2 * u)
    return rgb


def crest(s, x, n, L0, L1, w, total, up):
    """Crina: penugem no meio do dorso; de cada lado uma folhinha fechada por trecho, com vão até a próxima."""
    u = np.clip(s / total, 0, 1)
    v = (s - L0) / (L1 - L0)
    ax = np.abs(x)
    leaf = ax > w / 2 - 0.25
    t = 0.40 + 0.46 * u - 0.16 * v
    rgb = N.ramp(GREEN, t, 13)
    N.put(rgb, leaf & (v < 0.30), GREEN, t + 0.14, 13)
    tuft = N.noise(np.stack([x, s, x * 0], -1), (0.8, 1.1, 1), 7)
    N.put(rgb, ~leaf, FUZZ, 0.30 + 0.45 * tuft + 0.15 * u, 5)
    alpha = np.where(leaf, v < 0.78, True)
    return rgb, alpha.astype(float)


def sprout(m, prefix, at, turn, stem, coil, w, seed=0, crest_from=0, crest_to=99, out=1.0):
    """Um broto: stem = [(direção, comprimento, grossura)], coil = spiral(...). Largura w no pé, afina com a grossura."""
    f = N.Frame(m, prefix, at, turn)
    segs = list(stem) + list(coil)
    total = sum(q[1] for q in segs)
    y = z = s0 = 0.0
    th0 = segs[0][2]
    for i, (d, L, th) in enumerate(segs):
        wi = half(w * (0.35 + 0.65 * th / th0), 1.0)
        k = int(round((d + 0.01) / 90.0)) % 4
        res = (d - 90 * k + 180) % 360 - 180
        dv, uv = N._AXES[k]
        nxt = abs(segs[i + 1][0] - d) if i + 1 < len(segs) else 0
        ext = math.ceil(th / 2 * math.tan(math.radians(nxt / 2)) * 4) / 4 if nxt else 0.0

        def box(name, a0, a1, b0, b1, hw, paint, infl, y=y, z=z, dv=dv, uv=uv, s0=s0):
            a1 = a0 + half(a1 - a0)
            pts = [np.array((y, z)) + np.array(dv) * a + np.array(uv) * b for a in (a0, a1) for b in (b0, b1)]
            lo, hi = np.min(pts, 0), np.max(pts, 0)

            def fn(p, n, c):
                dy, dz = p[..., 1] - y, p[..., 2] - z
                s = s0 + dy * dv[0] + dz * dv[1]
                return paint(s, p[..., 0], dy * uv[0] + dz * uv[1], n)
            f.box(name, (-hw, lo[0], lo[1]), (hw, hi[0], hi[1]), fn, rot=res, pivot=(y, z), inflate=infl)
        box(f"s{i}", 0.0, L + ext, -th / 2, th / 2, wi / 2,
            lambda s, x, b, n, th=th: rachis(s, b / (th / 2), n, total, th, seed), -EPS * (i % 3))
        j = i - len(stem)
        CR = 0.5 if th0 >= 3 else 0.25                          # broto pequeno: serrilha mais baixa, senão lê engrenagem
        if crest_from <= j < crest_to:
            o = (out - 0.5 * (j % 3 == 1)) if th > 1.5 else 0.5
            box(f"c{i}", 0.0, L + (0.0 if L < 2 else 0.25), th / 2 - 1.0 + CR, th / 2 + CR, wi / 2 + o,
                lambda s, x, b, n, s0=s0, L=L, wi=wi: crest(s, x, n, s0, s0 + L, wi, total, b), -EPS * (3 + i % 3))
        a = math.radians(d)
        y, z, s0 = y + math.sin(a) * L, z - math.cos(a) * L, s0 + L


def scale_paint(s, x, up, n, c, total):
    """Escama seca do pé: ponta ferrugem."""
    u = s / total
    rgb = N.ramp(FUZZ, 0.25 + 0.6 * u + (0.08 if up > 0 else -0.05), 6)
    return rgb, ((np.abs(x) < N.leaf_outline(s, total, 3.0)) & (abs(up) > 0.5)).astype(float)


def scales(m, prefix, spots):
    for i, (turn, at, a, b) in enumerate(spots):
        N.Frame(m, f"{prefix}{i}", at, turn).chain("e", (0.0, 0.0, 0.0), [(67.5, a, 3.0, 0.5), (45, b, 3.0, 0.5)], scale_paint)


def frond(m, prefix, at, turn, segs, w):
    """Fronde já aberta: fita recortada em pinas que encurtam até a ponta."""
    def paint(s, x, up, n, c, total):
        u = np.clip(s / total, 0, 1)
        ax = np.abs(x)
        reach = w / 2 * np.clip((u + 0.05) / 0.3, 0, 1) ** 0.7 * np.clip((1.03 - u) / 0.7, 0, 1) ** 0.8
        q = np.mod(s - ax * 0.7, 2.5)
        t = 0.32 + 0.24 * u + (0.05 if up > 0 else -0.05) + np.where(q < 0.5, 0.10, 0.0) + 0.05 * (x > 0)
        rgb = N.ramp(GREEN, t, 13)
        N.put(rgb, ax < 0.5, FUZZ, 0.55)
        return rgb, (((ax < 0.5) | ((ax < reach) & (q < 2.0))) & (abs(up) > 0.5)).astype(float)
    N.Frame(m, prefix, at, turn).chain("f", (0.0, 0.0, 0.0), [(d, l, w, 0.5) for d, l in segs], paint)


def tall(m):
    sprout(m, "a", (2.0, 0.0, 0.0), 1, [(90, 3.0, 3.0), (112.5, 4.0, 3.0), (112.5, 4.5, 3.0), (90, 4.0, 3.0), (90, 3.0, 3.0)],
           spiral(7.0, 1.75, 0.40, 22.5, 3.0), 3.0, crest_from=-1, crest_to=18, out=1.5)
    scales(m, "p", [(0, (1.5, 0, -1.0), 3.0, 1.5), (1, (0.5, 0, 0.5), 2.0, 1.5), (3, (3.0, 0, -0.5), 3.0, 1.0)])


def pair(m):
    sprout(m, "a", (4.5, 0.0, 3.5), 1, [(90, 5.0, 3.0), (112.5, 5.0, 3.0), (90, 6.0, 3.0)],
           spiral(5.6, 0.875, 0.42, 22.5, 3.0, tip=1.5)[:-1] + [(90 - 315, 1.0, 1.5)] + spiral(2.6, 0.625, 0.45, 45, 1.5, d0=90 - 315), 3.0, seed=2,
           crest_from=0, crest_to=12, out=1.5)
    sprout(m, "b", (-4.5, 0.0, 1.5), 0, [(90, 3.0, 2.5), (112.5, 3.0, 2.5), (90, 2.5, 2.5)],
           spiral(3.8, 1.375, 0.42, 45, 2.5), 2.5, seed=5, crest_from=0, crest_to=8, out=1.0)
    scales(m, "p", [(0, (4.0, 0, 2.5), 2.5, 1.5)])


def clump(m):
    sprout(m, "a", (2.5, 0.0, 4.5), 1, [(90, 10.0, 2.0)], spiral(3.4, 1.375, 0.42, 45, 2.0), 2.5, seed=2,
           crest_to=7)
    sprout(m, "b", (-5.0, 0.0, 1.0), 0, [(112.5, 3.0, 2.0), (90, 3.0, 2.0)], spiral(2.8, 1.25, 0.42, 45, 2.0), 2.5, seed=5,
           crest_to=6)
    sprout(m, "c", (-2.5, 0.0, -5.0), 3, [(90, 3.0, 2.0)], spiral(2.6, 1.25, 0.42, 45, 2.0), 2.0, seed=8, crest_to=4)
    frond(m, "d", (3.0, 0.0, 2.0), 3, [(67.5, 4.0), (45, 3.5), (22.5, 3.0), (0, 2.5), (337.5, 2.5)], 9.0)


def model(m, face, variant):
    (tall, pair, clump)[variant](m)
