"""Ervas penduradas (Vau, ficha art/forge/fichas/item_hanging_herbs.md): os maços que a curandeira seca de ponta-cabeça.

Um maço é um nó de cordão, hastes curtas em cima dele e os raminhos abrindo para baixo; a flor fica na ponta, embaixo. Cada raminho é uma chapa recortada
(`sprig`), então um maço cheio custa poucos elementos.
Três desenhos (`look`): 0 a erva da curandeira, prata com os sininhos que desbotaram; 1 o maço grande de folha larga, com umbela clara; 2 três maços
pequenos no mesmo cordão, de alturas e cores diferentes.
"""
import math

import numpy as np

from forge.block.blocks import _vau as V
from forge.block.blocks._madeira import pick, wood
from forge.core import Paint

META = dict(name="Ervas Penduradas", name_en="Hanging Herbs", kind="shape", faces=["ceiling"], k=2, sound="grass", texture=128,
            looks=["erva da curandeira", "folha larga", "três maços"], collision=False, outline="bounds", quantize="lab", max_colors=48, hang="cord",
            sway=dict(amplitude=3.5, period=75, pivot=16.0),
            desc="Maços de erva secando de ponta-cabeça. Cada nó é de um dia de colheita.")

SILVER = [(58, 78, 70), (86, 110, 96), (120, 144, 124), (158, 178, 154), (198, 208, 184)]        # a folha da healer_herb, já seca
OLIVE = [(50, 56, 32), (78, 84, 44), (110, 114, 60), (146, 146, 84), (184, 178, 118)]
RUSSET = [(70, 36, 28), (108, 56, 38), (146, 82, 50), (182, 116, 72), (210, 152, 100)]
STALK = [(74, 60, 42), (108, 90, 60), (142, 122, 82), (172, 152, 108)]
BELL = [(72, 66, 112), (106, 102, 158), (142, 140, 190), (178, 178, 212), (212, 210, 228)]
PALE = [(150, 132, 92), (190, 174, 128), (220, 208, 166), (238, 230, 200)]
HIP = [(92, 24, 26), (140, 38, 32), (184, 62, 44), (216, 104, 72)]


def sprig(ramp, pares, gordo=1.0, seed=0, tone=2.0):
    """Um raminho de ponta-cabeça: a haste no meio e pares de folhas que apontam para baixo. Cada folha é chapada num tom, com o pé escuro e a ponta
    clara, e um vão até a seguinte; sombra por texel vira chuvisco."""
    def fn(c):
        w, h = c["w"], c["h"]
        px, py = np.asarray(c["px"], float), np.asarray(c["py"], float)
        x, meia = px + 0.5 - w / 2, w / 2
        passo = (h - 2) / pares
        lado = np.where(x < 0, 0, 1)
        q = py - lado * passo * 0.5                                  # as folhas de um lado nascem entre as do outro
        k = np.floor(q / passo)
        s = q / passo - k                                            # 0 no pé da folha, 1 na ponta
        d = np.abs(x)
        corre = meia * np.clip(1.15 - np.abs(k / pares - 0.45), 0.5, 1.0)    # mais largo no meio do ramo
        alvo = s * corre * 1.25                                      # a folha desce e se afasta da haste
        dentro = (np.abs(d - alvo) <= 1.15 * gordo) & (s < 0.86) & (k >= 0) & (d <= meia)
        haste = (d < 0.9) & (py < h - 2)
        t = tone + ((k * 7 + lado * 3 + seed) % 3 - 1) * 0.5 + np.where(s > 0.55, 0.8, 0.0) - np.where(s < 0.2, 0.9, 0.0)
        rgb = pick(ramp, t)
        rgb = np.where((haste & ~dentro)[..., None], pick(STALK, np.full(t.shape, 1.5)), rgb)
        return Paint(rgb=rgb, alpha=(dentro | haste).astype(float))
    fn._face = True
    return fn


def arm(m, name, x, z, top, length, w, axis, graus, paint):
    """A chapa do raminho, pendurada no nó, inclinada no eixo dado e com a face nesse eixo: é ela que abre o leque na silhueta (de face para fora, de frente
    só se via o fio dela, com a flor solta na ponta). -> kw para prender a flor na ponta."""
    rot = {"x": (graus, 0, 0), "z": (0, 0, graus), "y": (0, graus, 0)}[axis]
    kw = dict(pivot=(x, top, z), rot=rot)
    lo, hi = ((x, top - length, z - w / 2), (x, top, z + w / 2)) if axis == "x" else ((x - w / 2, top - length, z), (x + w / 2, top, z))
    m.card("root", name, lo, hi, paint, **kw)
    return kw


def knot(m, name, x, z, y, r=1.5, h=2.0, sobra=2.5, seed=0):
    """O nó e as pontas das hastes, cortadas desiguais, que sobram em cima dele."""
    m.box("root", f"{name}_no", (x - r, y - h, z - r), (x + r, y, z + r), V.cord_paint("x", pitch=2.0))
    m.box("root", f"{name}_no2", (x - r - 0.25, y - h + 0.5, z - r - 0.25), (x + r + 0.25, y - 0.5, z + r + 0.25), V.cord_paint("z", pitch=2.0),
          pivot=(x, y, z), rot=(0, 45, 0))
    for k, (dx, dz, dy) in enumerate(((-0.75, -0.5, 0.0), (0.5, 0.75, -0.5), (0.75, -0.75, -1.0), (-0.5, 0.75, 0.5))):
        rot = ((0, 0, 22.5), (0, 0, -22.5), (22.5, 0, 0), (-22.5, 0, 0))[(k + seed) % 4]
        m.box("root", f"{name}_haste{k}", (x + dx - 0.25, y - 0.5, z + dz - 0.25), (x + dx + 0.25, y + max(sobra - 0.5 + dy, 0.5), z + dz + 0.25),
              wood(STALK, 2.0, axis=1, seed=k), pivot=(x + dx, y, z + dz), rot=rot)


def bell(ramp, seed=0):
    """O sininho seco: boca clara embaixo, cálice escuro em cima."""
    def fn(c):
        py = np.asarray(c["py"], float)
        if abs(c["n"][1]) > 0.5:
            return Paint(rgb=pick(ramp, np.full((c["h"], c["w"]), 0.8 if c["n"][1] < 0 else 1.0)))
        return Paint(rgb=pick(ramp, 1.0 + 2.4 * (py + 0.5) / c["h"] + 0.4 * (seed % 2)))
    fn._face = True
    return fn


def head(m, name, kw, x, z, y, kind, seed=0, cheia=True, de_lado=False):
    """A flor na ponta do raminho, com a mesma inclinação dele. de_lado: a chapa do raminho corre em Z, então as flores também."""
    vira = (lambda a, b: (b, a)) if de_lado else (lambda a, b: (a, b))
    if kind == "sino":
        for k, (da, db, dy, s) in enumerate(((-0.8, 0.05, 1.5, 0.75), (0.85, 0.3, 0.45, 0.75), (0.0, -0.2, -1.0, 1.0))):
            dx, dz = vira(da, db)
            m.box("root", f"{name}_{k}", (x + dx - s, y + dy - 1.5, z + dz - s), (x + dx + s, y + dy, z + dz + s), bell(BELL, seed + k), **kw)
    elif kind == "umbela":
        for k, (da, db, dy, s) in enumerate(((0.0, 0.0, -0.25, 1.5), (-1.4, 0.45, 0.2, 0.75), (1.3, -0.55, 0.55, 0.75))[:3 if cheia else 2]):
            dx, dz = vira(da, db)
            m.box("root", f"{name}_{k}", (x + dx - s, y + dy - 0.5, z + dz - s), (x + dx + s, y + dy + 0.5, z + dz + s), bell(PALE, seed + k), **kw)
    elif kind == "baga":
        for k, (da, db, dy) in enumerate(((-0.75, 0.3, 0.0), (0.55, -0.3, 1.05), (0.25, 0.2, -0.95))[:3 if cheia else 2]):
            dx, dz = vira(da, db)
            m.box("root", f"{name}_{k}", (x + dx - 0.5, y + dy - 0.5, z + dz - 0.5), (x + dx + 0.5, y + dy + 0.5, z + dz + 0.5), bell(HIP, seed + k), **kw)


def bunch(m, tag, x, z, y, length, w, ramp, kind, pares, gordo=1.0, r=1.5, n=8, seed=0, tone=2.0, abre=22.5):
    """Um maço: nó em y, `n` raminhos em leque e dois no meio."""
    knot(m, tag, x, z, y, r, seed=seed)
    top = y - 1.0
    dirs = (("z", 1), ("x", 1), ("z", -1), ("x", -1))
    for k in range(n):
        axis, s = dirs[(k + seed) % 4]
        fora = k < 4
        L = round((length - (0.0 if fora else 1.5) - 1.5 * ((k * 5 + seed) % 3 == 0)) * 2) / 2
        dx, dz = ((0.5 * s, 0.0) if axis == "z" else (0.0, -0.5 * s)) if fora else ((0.0, 0.75 * s) if axis == "z" else (0.75 * s, 0.0))
        g = s * (abre if fora else abre / 2 if abre >= 45 else 0.0)
        if not fora:
            axis, g = "y", 45.0 * s if k % 2 else 22.5 * s
        kw = arm(m, f"{tag}_ramo{k}", x + dx, z + dz, top, L, w, axis, g, sprig(ramp, pares, gordo, seed + k, tone + 0.4 * (k % 2)))
        if kind and (fora or k == n - 1):
            head(m, f"{tag}_flor{k}", kw, x + dx, z + dz, top - L + 0.5, kind, seed + k, cheia=n > 5, de_lado=axis == "x")


def model(m, face, look):
    if look == 0:
        V.cord(m, "cordao", 0.0, 0.0, 12.0, 16.0)
        bunch(m, "maco", 0.0, 0.0, 13.0, 12.0, 6.0, SILVER, "sino", 4, gordo=1.2, n=6, seed=1, tone=2.2)
    elif look == 1:
        V.cord(m, "cordao", 0.0, 0.0, 12.5, 16.0)
        bunch(m, "maco", 0.0, 0.0, 13.0, 13.5, 7.0, OLIVE, "umbela", 4, gordo=1.5, r=2.0, n=7, seed=2, tone=2.0)
    else:
        V.cord(m, "cordao", 0.0, 0.0, 14.5, 16.0)
        for tag, x, z, y, L, w, ramp, kind, seed in (("a", -4.0, 0.5, 12.0, 8.5, 4.5, RUSSET, None, 0), ("b", 3.5, -1.0, 13.0, 9.5, 5.0, SILVER, "baga", 2),
                                                     ("c", 0.5, 2.5, 9.0, 9.0, 4.5, OLIVE, "umbela", 1)):
            V.cord(m, f"fio_{tag}", x, z, y - 0.5, 15.0)
            bunch(m, tag, x, z, y, L, w, ramp, kind, 3, r=1.0, n=5, seed=seed)
        m.box("root", "vara", (-5.5, 14.25, -0.4), (5.5, 15.25, 0.6), wood(STALK, 1.2, axis=0))
        m.box("root", "vara_z", (-0.4, 13.5, -1.5), (0.6, 14.5, 3.5), wood(STALK, 1.0, axis=2))
