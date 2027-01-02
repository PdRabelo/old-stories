"""Rolo de corda (Vau, ficha art/forge/fichas/item_rope_coil.md): a corda de casca de salgueiro como sai da cordoaria.

Três jeitos de estar enrolada (`look`): 0 o rolo de vender, três voltas de altura, com três amarrilhos e a ponta solta; 1 dois rolos, o pequeno torto em
cima do grande; 2 a meada, dobrada em alças compridas e cintada no meio, que é como se carrega no ombro.
A ponta com o cordão vermelho fica só na meada: é a que vai para a balsa.
"""
import math

import numpy as np

from forge.block.blocks import _rope as R
from forge.block.blocks.willow_rope_line_red import RED
from forge.core import Paint

META = dict(name="Rolo de Corda", name_en="Rope Coil", kind="shape", faces=["floor"], k=2, sound="wool", texture=128,
            looks=["rolo", "dois", "meada"], collision=False, outline="bounds", quantize="lab",
            desc="Corda de casca de salgueiro, enrolada e amarrada. Cheira a rio.")

TAR = [(44, 34, 30), (78, 58, 44)]
T22 = math.tan(math.radians(22.5))


def lay(axis, dim=0, seed=0, red=False):
    """A volta deitada. O que separa uma volta da outra é a fiada escura em cima e embaixo de cada uma; a torção é só um risco a um tom do resto:
    com o contraste da corda esticada, o rolo virava um cesto de palha."""
    def fn(c):
        X, Y, Z = (np.asarray(c[i], float) for i in "XYZ")
        a = X if axis == "x" else Z
        n, f = c["n"], c["cube"].frm
        cima = abs(n[1]) > 0.9
        b = (Z if axis == "x" else X) if cima else -Y
        g = a / 2.0 + b * 0.5 + seed * 0.37
        t = g % 1.0
        i = np.where(t < 0.3, 2, 3) + (1 if n[1] > 0.9 else 0)
        h = np.round((Y - f[1]) * 2 - 0.5)
        if not cima and c["h"] > 2:
            i = np.where(h == 0, 1, np.where(h == c["h"] - 1, i, i))
            i = np.where((h == 0) & (t < 0.3), 0, i)
        elif cima:
            d = np.minimum(np.asarray(c["px"]) if axis == "z" else np.asarray(c["py"]),
                           (c["w"] - 1 - np.asarray(c["px"])) if axis == "z" else (c["h"] - 1 - np.asarray(c["py"])))
            i = np.where(d == 0, i - 1, i)
        i = i - dim
        rgb = R.ROPE[np.clip(i, 0, 4)]
        if red:
            outro = np.floor(g).astype(int) % 3 == 0
            rgb = np.where(outro[..., None], np.array(RED, float)[np.clip(i, 0, 4)], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def escuro(c):
    """O amarrilho: cordão alcatroado, escuro, para se ver em cima da corda nova."""
    d = np.asarray(c["X"], float) + np.asarray(c["Y"], float) + np.asarray(c["Z"], float)
    return Paint(rgb=np.array(TAR, float)[np.where((d / 1.5) % 1.0 < 0.4, 0, 1)])


escuro._face = True


def loop(m, name, r, y0, h, w=2.0, x=0.0, z=0.0, seed=0):
    """Uma volta: octógono de oito trechos. Os da diagonal ficam 0,1 px mais altos, senão as faces de cima tremem onde se cruzam."""
    a = round(r * T22 * 2) / 2
    for k, spin in enumerate((0, 45)):
        d = 0.1 * k
        for s in (-1, 1):
            lo, hi = sorted((s * (r - w), s * r))
            kw = dict(pivot=(x, y0, z), rot=(0, spin, 0))
            m.box("root", f"{name}_n{k}{s}", (x - a, y0 + d, z + lo), (x + a, y0 + h + d, z + hi), lay("x", seed=seed + k), **kw)
            m.box("root", f"{name}_w{k}{s}", (x + lo, y0 + d, z - a), (x + hi, y0 + h + d, z + a), lay("z", seed=seed + k + 2), **kw)


def whip(m, name, r, w, y0, y1, side, x=0.0, z=0.0, spin=0):
    """O amarrilho: um cordão fino que abraça as voltas."""
    a, b = r - w - 0.5, r + 0.5
    lo, hi = ((a, -0.75), (b, 0.75)) if side == "e" else ((-b, -0.75), (-a, 0.75)) if side == "w" else \
        ((-0.75, a), (0.75, b)) if side == "s" else ((-0.75, -b), (0.75, -a))
    m.box("root", name, (x + lo[0], y0 + 0.05, z + lo[1]), (x + hi[0], y1 + 0.05, z + hi[1]), escuro, pivot=(x, y0, z), rot=(0, spin, 0))


def coil(m, tag, r, turns, y0=0.0, x=0.0, z=0.0, inner=True):
    """turns: quantas voltas de altura; cada uma foge um pouco do prumo da de baixo."""
    fora = (0.0, 0.5, 0.0, 0.5)
    for k in range(turns):
        loop(m, f"{tag}{k}", r + fora[k] - 0.25 * (k == turns - 1), y0 + 2 * k, 2.0, x=x + (0.0, 0.25, -0.25, 0.0)[k], z=z + (0.0, -0.25, 0.0, 0.25)[k], seed=k)
    if inner:
        loop(m, f"{tag}_miolo", r - 2.0, y0, 2 * turns - 1.0, w=1.5, x=x, z=z, seed=5)


def end(m, name, x, z, spin, length=5.0, y=0.0):
    """A ponta solta, deitada no chão, desfiada."""
    m.box("root", name, (x, y, z - 0.75), (x + length, y + 1.5, z + 0.75), lay("x", seed=3), pivot=(x, y, z), rot=(0, spin, 0))
    m.box("root", f"{name}_fio", (x + length, y, z - 1.0), (x + length + 1.5, y + 0.5, z + 1.0), lay("x", seed=1), pivot=(x, y, z), rot=(0, spin, 0))


def hank(m):
    """A meada: quatro pernas compridas lado a lado e por cima, com as alças nas duas pontas e a cinta no meio."""
    for k, (z0, y0, x0, x1) in enumerate(((-3.0, 0.0, -6.0, 6.0), (-1.0, 0.0, -6.5, 5.5), (1.0, 0.0, -6.0, 6.5), (-2.0, 2.0, -5.5, 5.5), (0.0, 2.0, -5.0, 6.0))):
        m.box("root", f"perna{k}", (x0, y0, z0), (x1, y0 + 2.0, z0 + 2.0), lay("x", seed=k, red=k in (1, 3)))
    for s in (-1, 1):                                                       # as alças, abertas: a corda não dobra em quina
        a, b = sorted((s * 6.0, s * 8.0))
        m.box("root", f"alca{s}", (a, 0.1, -2.5), (b, 2.1, 2.5), lay("z", seed=s + 2))
        a, b = sorted((s * 5.0, s * 7.0))
        m.box("root", f"alca_alta{s}", (a, 1.9, -1.5), (b, 3.9, 1.5), lay("z", seed=s + 4, red=s > 0))
    m.box("root", "cinta", (-2.0, 0.05, -3.5), (2.0, 4.55, 3.5), escuro)
    m.box("root", "no", (-1.0, 4.25, -1.25), (1.5, 5.25, 1.25), escuro, pivot=(0, 4.5, 0), rot=(0, 22.5, 0))
    m.box("root", "rabo", (1.0, 0.0, 3.0), (2.5, 1.5, 7.5), lay("z", seed=2, red=True), pivot=(1.5, 0, 3.5), rot=(0, 22.5, 0))


def model(m, face, look):
    if look == 0:
        coil(m, "volta", 6.5, 3)
        for side, spin in (("e", 0), ("s", 22.5), ("w", -22.5)):
            whip(m, f"amarra_{side}", 6.85, 3.5, 0.0, 6.5, side, spin=spin)
        end(m, "ponta", 3.0, 5.5, -22.5, 3.0)
    elif look == 1:
        coil(m, "grande", 6.5, 2)
        coil(m, "pequeno", 4.5, 2, y0=4.0, x=-1.0, z=0.5, inner=False)
        whip(m, "amarra_a", 6.75, 3.5, 0.0, 4.5, "e", spin=22.5)
        whip(m, "amarra_b", 6.75, 3.5, 0.0, 4.5, "s")
        whip(m, "amarra_c", 4.75, 2.5, 4.0, 8.5, "w", x=-1.0, z=0.5)
        whip(m, "amarra_d", 4.75, 2.5, 4.0, 8.5, "e", x=-1.0, z=0.5, spin=-22.5)
    else:
        hank(m)
