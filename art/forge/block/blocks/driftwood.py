"""Galho do Rio: madeira grande que a água lavou até ficar prateada, torta, maior que o bloco.

Desenhos (`look`): 0 galho com forquilha, 1 toco de raízes viradas para cima, 2 dois galhos cruzados com capim
preso, 3 tábua de barco quebrada, com o prego e o resto da corda.
"""
import numpy as np

from forge.block.blocks import _margem as M
from forge.block.blocks import _vau as V
from forge.core import Paint

META = dict(name="Galho do Rio", name_en="Driftwood", kind="shape", faces=["floor"], k=2, texture=256,
            looks=["forquilha", "toco", "cruzados", "tabua"], sound="wood", collision=False, outline="bounds",
            quantize="lab", max_colors=40,
            desc="Madeira que desceu o rio e encalhou, lavada até ficar cinza.")

PALHA = np.array([(74, 66, 40), (108, 96, 56), (142, 128, 76), (170, 156, 98)], float)
PREGO = np.array(V.RUST, float)


def capim(seed):
    """Card de fios de capim seco presos: arcos finos que caem dos dois lados."""
    def fn(c):
        X, Y, Z = (np.asarray(c[a], float) for a in "XYZ")
        lo, hi = c["cube"].frm, c["cube"].to
        em_x = hi[0] > lo[0]
        u = (X - lo[0]) if em_x else (Z - lo[2])
        W = (hi[0] - lo[0]) if em_x else (hi[2] - lo[2])
        v = Y - lo[1]
        H = hi[1] - lo[1]
        on = np.zeros(u.shape, bool)
        tom = np.full(u.shape, 2)
        r = np.random.default_rng([seed, 5])
        for j in range(7):
            cx = r.uniform(0.25, 0.75) * W
            alto = r.uniform(0.5, 1.0) * H
            vao = r.choice((-1, 1)) * r.uniform(1.5, W * 0.42)
            t = np.clip((u - cx) / vao, 0, 1)
            y = alto * (1 - t * t * 0.95)
            m = (((u - cx) * np.sign(vao)) >= 0) & (np.abs(u - cx) <= abs(vao)) & (np.abs(v - y) < 0.3 + 0.55 * (t > 0.6))
            on |= m
            tom = np.where(m, 1 + j % 3, tom)
        return Paint(rgb=PALHA[tom], alpha=on.astype(float))
    fn._face = True
    return fn


def _no(m, nome, x, y, z, w=1.5, h=1.0):
    """Nó: um toco de galho quebrado."""
    m.box("root", nome, (x - w / 2, y, z - w / 2), (x + w / 2, y + h, z + w / 2), M.madeira("y", tom=2.6, seed=41))


def forquilha(m):
    g = M.Galho(m, "t", (-14.0, 0.0, 3.0), seed=1)
    g.trecho(22.5, 6.0, 3.0, 2.5, sobra=0).trecho(0, 6.0, 4.0, 3.5)
    g.trecho(-22.5, 6.0, 4.5, 4.0)
    meio = g.p.copy()
    g.trecho(0, 5.0, 4.0, 3.5).trecho(22.5, 5.0, 3.0, 3.0)
    g.trecho(0, 5.0, 2.5, 2.0, sobe=-22.5)                               # a ponta que afunda na lama
    # o braço da forquilha: abre no plano e acaba levantado e quebrado
    b = M.Galho(m, "f", (meio[0] - 1.0, 0.5, meio[2]), seed=7)
    b.trecho(45, 5.0, 3.0).trecho(67.5, 4.5, 2.5)
    b.trecho(90, 5.0, 2.0, sobe=45)
    b.ramo("a").trecho(45, 2.5, 1.0)
    c = M.Galho(m, "c", (-6.5, 1.5, 1.5), seed=13)
    c.trecho(90, 4.5, 2.0, sobe=45).trecho(90, 3.0, 1.0, sobe=22.5)
    d = M.Galho(m, "d", (-3.0, 0.0, 1.0), seed=17)
    d.trecho(247.5, 4.0, 2.0).trecho(270, 3.0, 1.0)
    _no(m, "no", -1.0, 3.5, -0.5, 2.0, 1.0)


def toco(m):
    # o toco deitado, grosso, e o coto do tronco quebrado saindo para oeste
    g = M.Galho(m, "t", (-10.0, 0.0, 1.5), tom=2.8, seed=3)
    g.trecho(0, 6.0, 6.0, 5.5, sobra=0).trecho(22.5, 5.0, 7.0, 6.5).trecho(0, 3.0, 8.5, 7.5)
    m.box("root", "lasca", (-13.0, 2.5, 0.0), (-10.0, 5.0, 2.0), M.madeira("x", tom=3.4, seed=51))
    m.box("root", "lasca2", (-12.0, 0.5, -0.5), (-10.0, 2.5, 1.5), M.madeira("x", tom=2.2, seed=52))
    cx, cz = 4.0, -0.5
    # raízes: para cima, para os lados, cada uma dobrando num lugar
    r = M.Galho(m, "a", (cx, 5.5, cz - 0.5), seed=21)
    r.trecho(0, 6.0, 3.0, sobe=45).trecho(0, 5.0, 2.0, sobe=22.5).trecho(0, 3.5, 1.0, sobe=45)
    r = M.Galho(m, "b", (cx - 0.5, 6.0, cz - 1.5), seed=23)
    r.trecho(90, 5.0, 2.5, sobe=45).trecho(90, 4.5, 1.5, sobe=22.5).trecho(135, 3.0, 1.0)
    r = M.Galho(m, "c", (cx - 1.0, 6.5, cz + 1.0), seed=27)
    r.trecho(270, 4.0, 2.5, sobe=45).trecho(270, 4.0, 2.0, sobe=45).trecho(315, 3.5, 1.0)
    r = M.Galho(m, "d", (cx - 1.0, 2.0, cz - 2.0), seed=31)
    r.trecho(45, 5.0, 2.5).trecho(22.5, 5.0, 2.0).trecho(0, 4.0, 1.0, sobe=22.5)
    r = M.Galho(m, "e", (cx + 0.5, 1.0, cz + 2.5), seed=33)
    r.trecho(292.5, 5.0, 2.5).trecho(337.5, 4.0, 1.5).trecho(315, 3.0, 1.0)
    r = M.Galho(m, "f", (cx - 2.0, 6.0, cz), seed=37)
    r.trecho(180, 4.0, 2.0, sobe=45).trecho(180, 3.0, 1.0, sobe=22.5)


def cruzados(m):
    a = M.Galho(m, "a", (-13.0, 0.0, 7.0), seed=5)
    a.trecho(22.5, 7.0, 2.5, sobra=0).trecho(45, 6.0, 3.5, 3.0).trecho(22.5, 7.0, 3.0).trecho(45, 6.0, 2.0)
    a.trecho(22.5, 4.0, 1.0)
    # o de cima: sai do chão, monta no outro e segue no ar
    b = M.Galho(m, "b", (-11.0, 0.0, -8.5), tom=3.5, seed=9)
    b.trecho(-22.5, 6.0, 2.0, sobra=0).trecho(-45, 5.5, 3.0)
    b.trecho(0, 5.0, 3.0, sobe=22.5)
    b.p[1] -= 0.25
    b.trecho(-22.5, 5.0, 3.0).trecho(-45, 6.0, 2.5)
    b.ramo("x").trecho(22.5, 5.0, 1.0)
    c = M.Galho(m, "c", (-6.0, 0.0, -10.0), tom=3.5, seed=11)
    c.trecho(45, 4.5, 1.5, sobra=0).trecho(90, 2.5, 1.0)
    x, z = -0.5, 0.0
    m.card("root", "capim0", (x - 7, 0.0, z), (x + 7, 7.0, z), capim(1), pivot=(x, 0, z), rot=(0, 45, 0))
    m.card("root", "capim1", (x - 6, 0.0, z + 1.0), (x + 6, 6.0, z + 1.0), capim(2), pivot=(x, 0, z), rot=(0, -22.5, 0))
    m.card("root", "capim2", (x + 1.5, 0.0, z - 6), (x + 1.5, 6.0, z + 6), capim(3))


def tabua_paint(meio, seed, tom=3.0):
    """Tábua de barco: veio claro, a fresta comprida entre as duas fiadas e o piche velho nas bordas."""
    base = M.madeira("x", tom=tom, seed=seed, molhado=0.5)

    def fn(c):
        p = base(c)
        if c["face"] != "up":
            return p
        X, Z = np.asarray(c["wx"], float), np.asarray(c["wz"], float)
        rgb = np.asarray(p.rgb, float)
        fresta = np.abs(Z - meio - 0.35 * np.sin(X * 0.22)) < 0.3
        piche = np.abs(Z - meio) > 3.0
        rgb = np.where(piche[..., None], rgb * np.array((0.68, 0.66, 0.64)), rgb)
        rgb = np.where(fresta[..., None], M.PRATA[0], rgb)
        return p._replace(rgb=rgb)
    fn._face = True
    return fn


def tabua(m):
    # três trechos numa curva de casco, largos e finos; as pontas acabam em farpas de comprimentos diferentes
    meio = 0.5

    def ripa(nome, x0, x1, z0, z1, y0=0.0, y1=1.5, rot=(0, 0, 0), pivot=(0, 0, 0), tom=3.0, seed=0):
        m.box("root", nome, (x0, y0, z0), (x1, y1, z1), tabua_paint(meio, seed, tom), pivot=pivot, rot=rot)

    ripa("meio", -6.0, 7.0, -3.5, 4.5, seed=2)
    o = dict(rot=(0, -22.5, 0), pivot=(-6.0, 0.0, 1.0))
    ripa("oeste", -12.0, -5.5, -3.0, 4.0, y1=1.0, seed=3, **o)
    for i, (comp, z0, z1, alt) in enumerate(((4.5, -3.0, -1.0, 1.0), (1.0, -1.0, 1.0, 0.5), (3.0, 1.0, 2.5, 1.0),
                                             (0.5, 2.5, 4.0, 0.5))):
        ripa(f"fo{i}", -12.0 - comp, -12.0, z0, z1, y1=alt, tom=3.5, seed=4 + i, **o)
    # a ponta leste levanta: ficou apoiada numa pedra
    e = dict(rot=(0, 0, 22.5), pivot=(6.5, 0.0, 0.0))
    ripa("leste", 6.5, 12.0, -3.0, 3.5, seed=9, **e)
    for i, (comp, z0, z1, alt) in enumerate(((1.0, -3.0, -1.5, 1.0), (5.0, -1.5, 0.0, 1.5), (2.0, 0.0, 2.0, 0.5),
                                             (3.5, 2.0, 3.5, 1.0))):
        ripa(f"fl{i}", 12.0, 12.0 + comp, z0, z1, y1=alt, tom=3.5, seed=20 + i, **e)
    # o toco de uma costela do barco, ainda pregada atravessada
    ripa("costela", -2.0, 0.0, -5.0, 5.5, y0=1.5, y1=3.0, rot=(0, 22.5, 0), pivot=(-1.0, 0.0, 0.0), tom=1.8, seed=12)
    # o prego, torto, com a cabeça de ferrugem
    ferro = lambda c: Paint(rgb=PREGO[np.where(np.asarray(c["wy"]) > 5.0, 3, 1)])      # noqa: E731
    ferro._face = True
    m.box("root", "prego", (3.5, 1.0, -1.0), (4.5, 5.5, 0.0), ferro, pivot=(4.0, 1.5, -0.5), rot=(0, 0, -22.5))
    m.box("root", "cabeca", (3.0, 5.0, -1.5), (5.0, 6.0, 0.5), ferro, pivot=(4.0, 1.5, -0.5), rot=(0, 0, -22.5))
    # a corda: duas voltas desencontradas em volta da tábua e a ponta largada
    corda = M.corda("z")
    for i, (x, cz, giro) in enumerate(((-9.5, 2.0, -22.5), (-7.75, 1.25, -22.5))):
        yt = 2.0 + 0.5 * i
        m.box("root", f"volta{i}t", (x - 0.5, 1.0, cz - 4.0), (x + 0.5, yt, cz + 4.0), corda, pivot=(x, 1.0, cz),
              rot=(0, giro, 0))
        for lado in (-1, 1):
            m.box("root", f"volta{i}{'n' if lado < 0 else 's'}", (x - 0.75, 0.0, cz + lado * 4.0 - 0.5),
                  (x + 0.75, yt - 0.5, cz + lado * 4.0 + 0.5), M.corda("y"), pivot=(x, 1.0, cz),
                  rot=(0, giro, 0))
    m.box("root", "ponta0", (-8.75, 0.0, 6.0), (-7.75, 1.0, 10.0), corda, pivot=(-8.25, 0, 6.0), rot=(0, 22.5, 0))
    m.box("root", "ponta1", (-7.25, 0.0, 9.25), (-3.25, 1.0, 10.25), M.corda("x"),
          pivot=(-7.25, 0, 9.75), rot=(0, -22.5, 0))


def model(m, face, variant):
    (forquilha, toco, cruzados, tabua)[variant](m)
