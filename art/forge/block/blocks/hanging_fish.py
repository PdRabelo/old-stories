"""Peixe de vara (Vau, ficha art/forge/fichas/item_hanging_fish.md): o que Veyra pendura no forno e Kaelor no jirau.

Três desenhos (`look`): 0 o peixe aberto pelo dorso, escalado em duas varetas, carne para um lado e pele para o outro; 1 o par, amarrado pelo rabo, um mais
baixo que o outro; 2 a fieira de miúdos, enfiados pela guelra num junco.
A carne (`meat`) já pegou cor de fumaça na beira e guarda o rosado perto da espinha. Quem olha de frente vê laranja, quem olha de trás vê prata.
"""
import numpy as np

from forge.block.blocks import _vau as V
from forge.block.blocks._madeira import flat, local, pick, wood
from forge.core import Paint, noise3

META = dict(name="Peixe de Vara", name_en="Hanging Fish", kind="shape", faces=["ceiling"], k=2, sound="wool", texture=128,
            looks=["aberto", "par", "fieira"], collision=False, outline="bounds", quantize="lab", max_colors=48, hang="cord",
            sway=dict(amplitude=3.0, period=90, pivot=16.0),
            desc="Aberto, salgado e pendurado na fumaça. Dura o inverno, se ninguém passar com fome.")

SKIN = [(36, 44, 58), (58, 74, 88), (92, 112, 120), (136, 152, 152), (186, 196, 186), (222, 224, 206)]
MEAT = [(104, 44, 30), (150, 70, 42), (190, 100, 58), (218, 136, 84), (236, 172, 120), (246, 204, 160)]
BONE = [(150, 112, 84), (196, 160, 124), (226, 202, 168)]
TWIG = [(58, 42, 32), (88, 66, 46), (122, 94, 64), (152, 122, 86)]

# (y de cima, y de baixo, meia largura) do peixe aberto, do rabo (em cima) à cabeça
ROWS = ((11.0, 10.0, 1.5), (10.0, 8.5, 2.5), (8.5, 6.0, 3.5), (6.0, 2.5, 4.5), (2.5, 0.5, 4.0), (0.5, -1.0, 3.0))


def flesh(side, seed=0):
    """Por dentro: carne com as marcas da costela descendo da espinha; por fora: pele, escura no dorso e prata na barriga."""
    def fn(c):
        X, Y, Z = local(c)
        n = c["n"]
        d = np.abs(X)                                                # da espinha para a beira
        if n[2] < -0.5:
            meia = np.select([Y > a_ for _, a_, _ in ROWS], [w for *_, w in ROWS], ROWS[-1][2])
            t = 3.2 + 0.9 * (noise3(X, Y, Z, 0.5, seed + 3) - 0.5) - 1.3 * (d > meia - 0.75) - 0.7 * (d < 0.9)
            rib = ((Y + d * 0.7) / 1.5) % 1.0 < 0.34
            return Paint(rgb=pick(MEAT, np.where(rib & (d > 0.6) & (d < meia - 0.75), t + 1.0, t)))
        if n[2] > 0.5:
            t = np.where(d < 1.0, 0.8, np.where(d < 2.2, 1.8, 3.0))
            esc = (np.floor(X * 2) + np.floor(Y * 2)) % 3 == 0       # escama: um texel em três, um tom acima
            return Paint(rgb=pick(SKIN, t + 0.5 * esc))
        return Paint(rgb=pick(MEAT, np.full(d.shape, 1.2)))
    fn._face = True
    return fn


def tailfin(ramp, tone, up=True):
    """A cauda em V, recortada na chapa, com os raios."""
    def fn(c):
        w, h = c["w"], c["h"]
        px, py = np.asarray(c["px"], float), np.asarray(c["py"], float)
        u = (h - py - 0.5) / h if up else (py + 0.5) / h             # 0 no pé, 1 na ponta
        v = np.abs((px + 0.5) / w * 2 - 1)
        on = (v <= 0.3 + 0.75 * u) & ~((u > 0.55) & (v < (u - 0.55) * 1.3))
        return Paint(rgb=pick(ramp, tone + 0.8 * (px.astype(int) % 2) - 0.8 * (u > 0.8)), alpha=on.astype(float))
    fn._face = True
    return fn


def flat_eye(ramp, tone, y, x):
    base = wood(ramp, tone, axis=1, patch=0.5, edge=0.0)

    def fn(c):
        p = base(c)
        X, Y, Z = local(c)
        rgb = np.array(p.rgb, float)
        if abs(c["n"][2]) > 0.5:
            olho = (np.abs(Y - y) < 0.3) & (np.abs(np.abs(X) - x) < 0.3)
            rgb[olho] = (20, 18, 24)
            rgb[(np.abs(Y - y - 0.5) < 0.3) & (np.abs(np.abs(X) - x) < 0.3)] = (226, 216, 180)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def opened(m):
    V.cord(m, "cordao", 0.0, 0.25, 13.0, 16.0)
    m.box("root", "no", (-1.0, 11.5, -0.75), (1.0, 13.0, 1.25), V.cord_paint("x", pitch=2.0))
    m.card("root", "cauda", (-3.0, 12.0, 0.25), (3.0, 15.0, 0.25), tailfin(SKIN, 1.2))
    for s, lado in ((1, "e"), (-1, "w")):                             # as duas bandas, abertas como um livro para a frente
        kw = dict(pivot=(0, 0, 0.5), rot=(0, 22.5 * s, 0))
        for k, (y1, y0, w) in enumerate(ROWS):
            a, b = sorted((0.0, s * w))
            m.box("root", f"banda_{lado}{k}", (a, y0, 0.0), (b, y1, 1.0), flesh(s, k), **kw)
        a, b = sorted((s * 0.5, s * 2.5))
        m.box("root", f"cara_{lado}", (a, -3.0, 0.0), (b, -1.0, 1.0), flat_eye(SKIN, 1.6, -1.75, 1.75), **kw)
        a, b = sorted((s * 4.5, s * 6.0))
        m.card("root", f"nadadeira_{lado}", (a, 3.0, 0.5), (b, 5.5, 0.5), tailfin(SKIN, 1.4, up=False), **kw)
    m.box("root", "espinha", (-0.5, -2.0, -0.25), (0.5, 11.5, 0.75), wood(BONE, 1.0, axis=1, patch=0.8, edge=0.0))
    for k, (y, w, g) in enumerate(((8.0, 7.5, 0.0), (3.5, 10.0, 0.0))):  # as varetas que o seguram aberto
        m.box("root", f"vareta{k}", (-w / 2, y, -1.75), (w / 2, y + 0.5, -1.25), wood(TWIG, 2.0, axis=0, seed=k))


def whole(m, tag, x, z, top, s=1.0, spin=0.0, tilt=0.0):
    """Um peixe inteiro, de cabeça para baixo, visto de lado: dorso de um lado, barriga do outro."""
    kw = dict(pivot=(x, top, z), rot=(0, spin, tilt))
    q = lambda v: round(v * s * 2) / 2

    def skin(c):
        X, Y, Z = local(c)
        d = X - x
        t = np.where(d < -q(0.75), 1.0, np.where(d > q(0.75), 4.2, 2.8))
        esc = (np.floor(X * 2) + 2 * np.floor(Y * 2)) % 4 == 0
        t = np.where(esc & (d <= q(0.75)), t + 0.6, t)
        return Paint(rgb=pick(SKIN, t - (0.5 if abs(c["n"][2]) < 0.5 else 0)))
    skin._face = True
    m.card("root", f"{tag}_cauda", (x - q(2.0), top - q(2.5), z), (x + q(2.0), top, z), tailfin(SKIN, 1.2), **kw)
    y = top - q(2.0)
    for k, (h, a, b, e) in enumerate(((1.0, -0.5, 0.5, 0.5), (2.0, -1.5, 1.0, 0.75), (3.0, -2.0, 2.0, 1.0), (1.5, -1.5, 2.0, 1.0))):
        m.box("root", f"{tag}_corpo{k}", (x + q(a), y - q(h), z - q(e)), (x + q(b), y, z + q(e)), skin, **kw)
        y -= q(h)
    ey = y - 0.75
    m.box("root", f"{tag}_cabeca", (x - q(1.0), y - q(2.0), z - q(0.75)), (x + q(1.5), y, z + q(0.75)), flat_eye(SKIN, 1.9, ey, 99), **kw)
    m.box("root", f"{tag}_olho", (x - 0.25, ey - 0.25, z - q(0.75) - 0.25), (x + 0.25, ey + 0.25, z + q(0.75) + 0.25), flat((20, 18, 24)), **kw)
    m.card("root", f"{tag}_dorsal", (x - q(3.5), top - q(7.5), z), (x - q(2.0), top - q(4.5), z), tailfin(SKIN, 0.8, up=False), **kw)


def pair(m):
    V.cord(m, "cordao", 0.0, 0.0, 14.0, 16.0)
    m.box("root", "trave", (-3.5, 13.5, -0.25), (3.5, 14.5, 0.75), wood(TWIG, 2.0, axis=0))
    V.cord(m, "cordao_a", -2.0, 0.0, 12.0, 15.0)
    V.cord(m, "cordao_b", 2.25, 0.5, 9.0, 15.0)
    whole(m, "a", -2.0, 0.0, 13.5, 1.0, spin=22.5)
    whole(m, "b", 2.25, 0.5, 10.5, 1.0, spin=-45.0)
    for n, x, z, y in (("a", -2.0, 0.0, 11.5), ("b", 2.25, 0.5, 8.5)):
        m.box("root", f"volta_{n}", (x - 1.0, y, z - 1.0), (x + 1.0, y + 1.0, z + 1.0), V.cord_paint("x", pitch=2.0))


def string(m):
    """A fieira: o junco desce no meio e cada miúdo sai dele para um lado, cabeça em cima."""
    V.cord(m, "junco", 0.0, 0.0, -1.0, 16.0)
    m.box("root", "trava", (-1.5, -1.5, -0.25), (1.5, -0.5, 0.75), wood(TWIG, 2.0, axis=0))
    for k, (y, s, spin) in enumerate(((11.5, 1, 0), (9.0, -1, 0), (6.5, 1, 90), (4.5, -1, 90), (2.0, 1, 0))):
        small(m, f"m{k}", y, s, spin)


def small(m, tag, y, s, spin):
    """Um miúdo: cabeça no junco, corpo caindo a 45 graus para o lado `s` do eixo x (spin 0) ou z (spin 90)."""
    em_x = spin == 0
    rot = (0, 0, 45.0 * s) if em_x else (-45.0 * s, 0, 0)
    kw = dict(pivot=(0, y, 0), rot=rot)

    def skin(c):
        X, Y, Z = local(c)
        d = (X if em_x else Z) * s
        t = np.where(d > 0.4, 1.0, np.where(d > -0.6, 2.8, 4.4))
        return Paint(rgb=pick(SKIN, t))
    skin._face = True
    for k, (y1, y0, w, e) in enumerate(((1.0, -1.0, 1.0, 0.5), (-1.0, -4.0, 1.5, 0.75), (-4.0, -5.5, 1.0, 0.5))):
        lo, hi = ((-w, y + y0, -e), (w, y + y1, e)) if em_x else ((-e, y + y0, -w), (e, y + y1, w))
        m.box("root", f"{tag}_{k}", lo, hi, skin, **kw)
    lo, hi = ((-1.5, y - 8.0, 0.0), (1.5, y - 5.5, 0.0)) if em_x else ((0.0, y - 8.0, -1.5), (0.0, y - 5.5, 1.5))
    m.card("root", f"{tag}_cauda", lo, hi, tailfin(SKIN, 1.4, up=False), **kw)


def model(m, face, look):
    (opened, pair, string)[look](m)
