"""Vara: salgueiro fino, descascado em parte, torto de meio pixel. Estaca de rede, apoio de varal, cerca de peixe.

Partes: as bordas y = 0 e y = 16 são iguais em toda parte e variante (centro, grossura e casca), então a vara emenda
sem degrau; o meio entorta e descasca cada um do seu jeito. Em cima, por variante: forquilha, corte de facão ou a ponta
lascada com uma volta de cordão. Embaixo: o pé molhado, mais escuro.
"""
import numpy as np

from forge.block.blocks import _margem as M
from forge.core import Paint

META = dict(name="Vara", name_en="Thin Pole", kind="pillar", variants=3, waterlog=True, k=2, texture=128,
            sound="wood", collision=True, quantize="lab", max_colors=40,
            desc="Vara de salgueiro, meio descascada. Serve para rede, varal e cerca de peixe.")

CASCA = np.array([(66, 54, 40), (89, 74, 52), (104, 88, 61), (118, 101, 70)], float)
LENHO = np.array([(112, 94, 67), (131, 111, 79), (147, 127, 91), (178, 158, 119)], float)
LIMO = np.array((66, 72, 50), float)                                    # o verde apagado do pé
# (face, coluna em texels, linha em texels): os poucos pontos de verde
PONTOS = (("s", -1, 3), ("w", 0, 6), ("n", 1, 2))

# por variante: trechos do meio (até y, desvio x, desvio z) e janelas descascadas (y0, y1, faces)
TORTO = [
    [(4.0, 0.0, 0.0), (11.0, 0.25, 0.0), (16.0, 0.0, 0.0)],
    [(5.0, 0.0, 0.0), (12.0, 0.0, -0.25), (16.0, 0.0, 0.0)],
    [(4.0, 0.0, 0.0), (9.5, -0.25, 0.0), (16.0, 0.0, 0.0)],
]
NU = [((3.0, 12.0, "nw"),), ((5.0, 14.0, "se"),), ((2.0, 9.0, "ne"),)]
NOS = [(1.5, 11.5, 0.0), (-1.5, 5.5, 0.0), (0.0, 7.0, 1.5)]


def pele(variant, part, lodo=0.0):
    """Casca escura com janelas de lenho claro, em colunas que começam e acabam em alturas diferentes."""
    def fn(c):
        wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
        face = c["face"]
        if face in ("up", "down"):
            return Paint(rgb=CASCA[np.full(wy.shape, 2)])     # o degrau da emenda não acende
        u = np.floor((wx if face in ("north", "south") else wz) * 2 + 1e-6)
        fid = "nsew".index(face[0])
        h = M.hash01(u, fid, 17)
        rgb = CASCA[np.where(h < 0.2, 1, np.where(h > 0.84, 3, 2))]
        rgb = np.where((M.hash01(u + 5 * fid, np.floor((wy % 16) / 2.5), 19) > 0.92)[..., None], CASCA[0], rgb)
        nu = np.zeros(wy.shape, bool)
        dente = 2.5 * (M.hash01(u, fid, 23 + variant) - 0.5)                  # a borda da casca puxada, irregular
        for y0, y1, faces in NU[variant]:
            if face[0] in faces:
                nu |= (wy > np.maximum(1.0, y0 + dente)) & (wy < np.minimum(15.0, y1 + dente))
        claro = LENHO[np.where(h < 0.25, 1, np.where(h > 0.85, 3, 2))]
        rgb = np.where(nu[..., None], claro, rgb)
        if lodo:                                                              # pé molhado: a mesma madeira, escura
            alto = lodo + 2.0 * (M.hash01(u, fid, 29) - 0.5)
            rgb = np.where((wy < alto)[..., None], rgb * np.array((0.66, 0.66, 0.66)), rgb)
            linha = np.floor(wy * 2 + 1e-6)
            for f, col, lin in PONTOS:
                if face[0] == f:
                    rgb = np.where(((u == col) & (linha == lin))[..., None], LIMO, rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def corte(c):
    """A ponta cortada a facão: lenho claro."""
    n = np.asarray(c["n"], float)
    wy = np.asarray(c["wy"], float)
    return Paint(rgb=LENHO[np.full(wy.shape, 3 if n[1] > 0.5 else 2)])


corte._face = True


def _vara(m, nome, dx, dz, y0, y1, p, w=2.5, **kw):
    """Um trecho: quadrado e, por dentro dele, outro girado 45 graus (a seção fica oitavada)."""
    m.box("root", nome, (dx - w / 2, y0, dz - w / 2), (dx + w / 2, y1, dz + w / 2), p, **kw)
    r = w - 0.5
    if not kw:
        m.box("root", nome + "o", (dx - r / 2, y0, dz - r / 2), (dx + r / 2, y1, dz + r / 2), p,
              pivot=(dx, y0, dz), rot=(0, 45, 0), inflate=-1.0 / 64)


def model(m, part, variant):
    topo, base = part in ("single", "top"), part in ("single", "base")
    p = pele(variant, part, lodo=5.0 if base else 0.0)
    fim = 16.0
    if topo:
        fim = (9.0, 13.0, 11.5)[variant]
    y0 = 0.0
    for i, (y1, dx, dz) in enumerate(TORTO[variant]):
        a, b = y0, min(y1, fim)
        if b > a:
            _vara(m, f"v{i}", dx if b < fim or not topo else 0.0, dz if b < fim or not topo else 0.0, a, b, p)
        y0 = y1
    nx, ny, nz = NOS[variant]
    if ny < fim - 1:                                                          # um coto de galho
        m.box("root", "no", (nx - 0.5, ny, nz - 0.5), (nx + 0.5, ny + 1.0, nz + 0.5), p)
        m.box("root", "nop", (nx - 0.25, ny + 1.0, nz - 0.25), (nx + 0.25, ny + 1.5, nz + 0.25), corte)
    if topo:
        (_forquilha, _facao, _lasca)[variant](m, fim, p)
    if base:                                                                  # lama socada em volta do pé
        lama = M.madeira("x", CASCA, tom=1.0, seed=31 + variant, molhado=0.75, mundo=True)
        m.box("root", "lama0", (-2.0, 0.0, -0.5), (0.0, 1.0, 2.0), lama, inflate=1.0 / 64)
        m.box("root", "lama1", (0.0, 0.0, -2.0), (2.0, 0.5, 0.5), lama, inflate=2.0 / 64)


def _forquilha(m, y, p):
    for nome, comp, ang, z in (("g0", 7.0, 22.5, 0.0), ("g1", 5.0, -22.5, 0.25)):
        m.box("root", nome, (-1.0, y - 0.5, z - 1.0), (1.0, y - 0.5 + comp, z + 1.0), p, pivot=(0.0, y, z),
              rot=(0, 0, ang), inflate=0.0 if ang > 0 else -2.0 / 64)
        m.box("root", nome + "p", (-0.5, y - 0.5 + comp, z - 0.5), (0.5, y + comp, z + 0.5), corte, pivot=(0.0, y, z),
              rot=(0, 0, ang))


def _facao(m, y, p):
    # dois degraus de um golpe enviesado
    m.box("root", "c0", (-1.25, y, -1.25), (0.25, y + 1.0, 1.25), p)
    m.box("root", "c1", (-1.25, y + 1.0, -1.0), (-0.25, y + 2.0, 1.0), p)
    m.box("root", "f0", (0.25, y, -1.0), (1.25, y + 0.5, 1.0), corte)
    m.box("root", "f1", (-0.25, y + 1.0, -0.75), (0.25, y + 1.5, 0.75), corte)
    m.box("root", "f2", (-1.0, y + 2.0, -0.75), (-0.5, y + 2.5, 0.75), corte)


def _lasca(m, y, p):
    # a vara afina e acaba lascada; uma volta de cordão fino logo abaixo, com a ponta solta
    m.box("root", "a0", (-1.0, y, -1.0), (1.0, y + 2.0, 1.0), p)
    m.box("root", "a1", (-0.75, y + 2.0, -0.5), (0.25, y + 4.0, 0.5), p)
    m.box("root", "a2", (-0.75, y + 4.0, -0.5), (-0.25, y + 4.5, 0.0), corte)
    m.box("root", "a3", (0.25, y + 2.0, -0.25), (0.75, y + 2.5, 0.25), corte)
    m.box("root", "volta", (-1.5, y - 1.5, -1.5), (1.5, y - 0.5, 1.5), M.corda("x"))
    m.box("root", "rabo", (1.5, y - 3.0, -0.25), (2.0, y - 1.0, 0.25), M.corda("y"))
