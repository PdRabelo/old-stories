"""Estaca de Amarração: tronco grosso de cais, batido em cima, com a corda de casca dando três voltas.

A seção de 8 px é feita de cinco fatias que não se sobrepõem; o veio é amostrado pela posição no bloco, então a coluna
emenda para baixo dentro da água. A corda só no topo, o lodo só embaixo.
"""
import numpy as np

from forge.block.blocks import _margem as M
from forge.core import Paint

META = dict(name="Estaca de Amarração", name_en="Mooring Post", kind="pillar", variants=3, waterlog=True, k=2,
            texture=256, sound="wood", quantize="lab", max_colors=40,
            desc="Tronco fincado na beira, gasto de tanto segurar barco.")

# fatias da seção: (z0, z1, meia largura em x)
SECAO = [(-4.0, -3.0, 2.0), (-3.0, -2.0, 3.0), (-2.0, 2.0, 4.0), (2.0, 3.0, 3.0), (3.0, 4.0, 2.0)]
# rachas: por variante, (face, coluna em texels, y0, y1)
RACHAS = [
    [("n", -1, 3.0, 11.0), ("e", 2, 5.5, 14.0), ("s", 1, 2.0, 6.5), ("w", -4, 8.0, 13.5)],
    [("n", 2, 6.0, 14.0), ("w", 0, 2.0, 9.0), ("s", -3, 7.5, 12.0), ("e", -5, 3.0, 6.0)],
    [("s", 0, 3.0, 13.0), ("e", -1, 2.0, 7.0), ("n", -4, 9.0, 14.0), ("w", 3, 4.0, 10.5)],
]
VOLTAS = [  # altura de partida e subida de cada volta: entre elas a madeira aparece
    ((6.0, 0.25), (8.5, -0.1), (10.75, 0.15)),
    ((5.5, -0.1), (7.75, 0.25), (10.5, -0.15)),
    ((6.5, 0.15), (8.5, 0.1), (11.25, -0.25)),
]


def tronco(variant, lodo=0.0):
    """Madeira de cais pela posição no mundo: veio em colunas, rachas, e o lodo até `lodo` px com a linha-d'água."""
    base = M.madeira("y", M.CAIS, tom=3.1, seed=5, molhado=0, mundo=True)

    def fn(c):
        p = base(c)
        face = c["face"]
        if face in ("up", "down"):                                    # anéis gastos e o miolo afundado
            wx, wz = np.asarray(c["wx"], float), np.asarray(c["wz"], float)
            d = np.hypot(wx, wz) + 0.4 * np.sin(wx * 1.7 + wz)
            i = np.where(d < 1.0, 2, np.where((d % 1.6) < 0.6, 3, 4))
            i = np.where(d > 3.4, 5, i)                               # a borda batida, esbranquiçada
            racha = (np.abs(wz - 0.5 * wx - 0.3) < 0.3) & (wx > -1.0)
            return Paint(rgb=M.CAIS[np.where(racha, 0, i)])
        wy = np.asarray(c["wy"], float)
        u = np.floor((np.asarray(c["wx" if face in ("north", "south") else "wz"], float)) * 2 + 1e-6)
        rgb = np.asarray(p.rgb, float)
        for f, col, y0, y1 in RACHAS[variant]:
            if face[0] == f:
                torto = col + ((wy > (y0 + y1) / 2).astype(int))
                m = (u == torto) & (wy > y0) & (wy < y1)
                rgb = np.where(m[..., None], M.CAIS[1], rgb)
        if lodo:
            fid = "nsew".index(face[0])
            h = M.hash01(u, fid, 43 + variant)
            alto = lodo + np.round(3.0 * h - 1.5) + np.where(M.hash01(u, fid, 47) > 0.85, 2.0, 0.0)
            molhada = (wy < alto + 1.5)
            rgb = np.where(molhada[..., None], rgb * np.array((0.62, 0.66, 0.62)), rgb)
            tom = np.where(wy > alto - 1.0, 2, np.where(h < 0.4, 0, 1))
            rgb = np.where((wy < alto)[..., None], M.LODO[tom], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _fatias(m, nome, y0, y1, p, recuo=0.0, cortes=(0.0, 0.0, 0.0, 0.0, 0.0)):
    for i, (z0, z1, mx) in enumerate(SECAO):
        a, b = max(z0, -4.0 + recuo), min(z1, 4.0 - recuo)
        meia = mx - recuo
        alto = y1 - cortes[i]
        if b > a and meia > 0 and alto > y0:
            m.box("root", f"{nome}{i}", (-meia, y0, a), (meia, alto, b), p)


def _topo(m, variant, p):
    """Chanfrado e batido: o tronco perde meio pixel de cada lado, abre um ressalto desigual e acaba torto."""
    _fatias(m, "ombro", 13.0, 14.0, p, recuo=0.0, cortes=[(0.5, 0, 0, 0, 0), (0, 0, 0, 0, 0.5),
                                                          (0, 0.5, 0, 0, 0)][variant])
    _fatias(m, "chanfro", 14.0, 15.0, p, recuo=0.5)
    _fatias(m, "coroa", 15.0, 15.5, p, recuo=1.0)
    # a lasca que o martelo deixou de pé, e a aba amassada do lado
    x, z, w = ((-2.5, -0.5, 1.5), (0.5, 0.5, 1.5), (-0.5, -2.5, 2.0))[variant]
    m.box("root", "lasca", (x, 15.5, z), (x + w, 16.0, z + 2.0), p)
    ax, az = ((3.0, -1.0), (-4.5, -2.0), (1.0, 3.0))[variant]
    m.box("root", "aba", (ax, 12.5, az), (ax + 1.5, 14.0, az + 1.5), p, inflate=1.0 / 64)


def _volta(m, n, y, sobe):
    """Uma volta: quatro lados retos e quatro quinas a 45 graus, cada pedaço um pouco acima do anterior."""
    giro = ((0, -1, "x"), (1, -1, "d"), (1, 0, "z"), (1, 1, "d"), (0, 1, "x"), (-1, 1, "d"), (-1, 0, "z"), (-1, -1, "d"))
    for j, (sx, sz, eixo) in enumerate(giro):
        a = y + sobe * (j if j <= 4 else 8 - j)
        e = (j % 3 + n % 2) / 64.0
        nome = f"corda{n}_{j}"
        if eixo == "x":
            m.box("root", nome, (-2.25, a, sz * 4.0 - 0.5), (2.25, a + 1.0, sz * 4.0 + 0.5), M.corda("x"), inflate=e)
        elif eixo == "z":
            m.box("root", nome, (sx * 4.0 - 0.5, a, -2.25), (sx * 4.0 + 0.5, a + 1.0, 2.25), M.corda("z"), inflate=e)
        else:
            cx, cz = sx * 2.75, sz * 2.75
            m.box("root", nome, (cx - 1.5, a, cz - 0.5), (cx + 1.5, a + 1.0, cz + 0.5), M.corda("x"),
                  pivot=(cx, a, cz), rot=(0, 45.0 * sx * sz, 0), inflate=e)


def model(m, part, variant):
    topo, base = part in ("single", "top"), part in ("single", "base")
    p = tronco(variant, lodo=(11.0 if part == "base" else 3.0) if base else 0.0)
    _fatias(m, "t", 0.0, 13.0 if topo else 16.0, p)
    if topo:
        _topo(m, variant, p)
        for n, (y, sobe) in enumerate(VOLTAS[variant]):
            _volta(m, n, y, sobe)
        # o nó e a ponta solta
        x = (-1.0, 1.0, 0.0)[variant]
        y = VOLTAS[variant][0][0]
        m.box("root", "no", (x - 1.0, y - 0.25, -5.0), (x + 1.0, y + 1.25, -4.0), M.corda("x"))
        comp = (6.0, 4.5, 7.0)[variant]
        m.box("root", "ponta", (x - 0.5, y - comp, -4.75), (x + 0.5, y, -3.75), M.corda("y"),
              pivot=(x, y, -4.5), rot=(0, 0, (22.5, -22.5, 22.5)[variant]))
    if base:
        # limo grosso agarrado em dois ou três pontos: quebra o contorno
        limo = M.madeira("y", M.LODO, tom=1.6, seed=53, molhado=0, mundo=True)
        for i, (x, z, w, d, y0, h) in enumerate(((3.5, -1.5, 1.0, 3.0, 1.0, 3.5), (-2.5, 3.5, 3.0, 1.0, 0.0, 3.0),
                                                 (-4.5, -1.5, 1.0, 2.0, 2.5, 2.0))):
            if i == 2 and variant == 1:
                continue
            m.box("root", f"limo{i}", (x, y0 + variant * 0.5, z), (x + w, y0 + h + variant * 0.5, z + d), limo, inflate=1.0 / 32)
