"""Flor do nenúfar gigante (Vau): um lótus de seis blocos de ponta a ponta pousado na folha, maior que uma pessoa.

Silhueta: taça aberta de doze pétalas em três anéis, cada um mais em pé que o de fora. Ponto focal: o coração, um fruto de
lótus aceso em verde-água; o pé das pétalas pega a luz dele. É a irmã grande da `blooming_lily`: as mesmas cores.

São nove blocos, um acima da folha (y da folha + 1; o tampo dela fica em y = -14,5 daqui), a frente de cada um para fora:
  look 0  coração e as quatro pétalas de dentro                        em (0, 0)
  look 1  pétala de fora, deitada e comprida                           a 2 blocos, nos quatro lados
  look 2  pétala do meio e a sépala, giradas 45 graus (`look_yaw`)     a (1, 1), nas quatro diagonais
Um modelo não passa de 48 px de lado: por isso a flor é partida, com as emendas escondidas debaixo do anel de dentro.
"""
import math

import numpy as np

from forge.block.blocks import _vau as V
from forge.block.blocks._pitcher import ramp
from forge.block.blocks.blooming_lily import BACK, PEARL, SEPAL, STAMEN, mix, octagon, plate
from forge.core import Paint

META = dict(name="Flor do nenúfar gigante", name_en="Giant lotus", kind="shape", faces=["floor"], k=2,
            looks=["coração", "pétala de fora", "pétala do meio"], look_yaw={2: 45},
            look_box={0: (0, 0, 0, 16, 15, 16), 1: (2, 0, 0, 14, 2, 16), 2: (1, 0, 1, 15, 9, 15)},
            sound="grass", light=11, collision=True, quantize="lab", max_colors=48, texture=256,
            desc="Um lótus maior que uma pessoa, pousado numa folha gigante.")

TOP = -14.5                                       # o tampo da folha, visto do bloco de cima
LIFT = 1 / 24
FOOT = [mix(V.AQUA[2], PEARL[0], 0.3), mix(V.AQUA[3], PEARL[1], 0.4), mix(V.AQUA[3], PEARL[2], 0.75), PEARL[3], PEARL[4], PEARL[5]]


def shape(t):
    """Meia largura (0..1) ao longo da pétala: pé estreito, barriga depois do meio, ponta em bico."""
    return np.interp(t, (0, 0.15, 0.45, 0.68, 0.86, 0.96, 1.0), (0.5, 0.7, 0.96, 1.0, 0.68, 0.3, 0.06))


def petal(m, name, at, rho, y, path, width, colors, back=BACK, lit=0, tone=0.0, seed=0, step=0):
    """Pétala para o norte, dobrada nos trechos de path = [(subida, comprimento)]; os `lit` primeiros acendem."""
    total = sum(p[1] for p in path)
    s0 = 0.0
    for i, (elev, length) in enumerate(path):
        ts = np.linspace(s0 / total, (s0 + length) / total, 9)
        w = 2 * math.ceil(width * float(shape(ts).max()) / 2)

        a = math.radians(elev)
        seam = 0.5 if i else 0.0

        def paint(s, a, up, c, s0=s0, seam=seam):
            t = np.clip((np.floor(s - seam) + 0.5 + s0) / total, 0, 1)
            half = np.maximum(shape(t) * width / 2, 0.6)
            q = np.floor(np.abs(a)) + 0.5
            fold = q / half
            u = np.clip(t + 0.10 * fold ** 2 - 0.03, 0, 1)               # a cor sobe em arco, não em faixa reta
            rgb = ramp(colors if up >= 0 else back, u, 10) * (1 + tone)
            veia = np.abs(((np.sign(a) * fold * 3.5 + 0.12 * seed) % 1) - 0.5) > 0.40          # nervuras que abrem com a pétala
            rgb = np.where((veia & (t > 0.08) & (t < 0.9))[..., None], rgb * np.array((0.93, 0.90, 0.94)), rgb)
            rgb = np.where((q > half - 1.4)[..., None], rgb * 0.45 + np.array(PEARL[5] if colors is not SEPAL else SEPAL[4], float) * 0.55, rgb)
            rgb = np.where((q < 0.6)[..., None] & (up >= 0), rgb * 1.04, rgb)
            return Paint(rgb=np.clip(rgb, 0, 255), alpha=np.where(q <= half, 1.0, 0.0))
        plate(m, f"{name}{i}", at, step, rho - seam * math.cos(a), y - seam * math.sin(a),
              length + seam, w, elev, paint, thick=1.0 if i == 0 else 0.5,
              tags=("noshade",) + (("light:9",) if i < lit else ()))
        rho += math.cos(a) * length
        y += math.sin(a) * length
        s0 += length


def pod(m):
    """O fruto do lótus: um cone de oito lados que abre para cima, com as sementes acesas no tampo, e os estames em volta."""
    def side(c):
        t = np.clip((np.floor(np.asarray(c["wy"], float)) - TOP) / 13, 0, 1)
        return Paint(rgb=ramp([V.AQUA[1], V.AQUA[2], V.AQUA[3]], t, 6))
    side._face = True

    def cap(c):
        x, z = np.asarray(c["wx"], float), np.asarray(c["wz"], float)
        rgb = np.broadcast_to(np.array(mix(V.AQUA[2], V.AQUA[3], 0.5), float), x.shape + (3,)).copy()
        seeds = [(0, 0)] + [(3.2 * math.cos(k * math.tau / 6), 3.2 * math.sin(k * math.tau / 6)) for k in range(6)]
        for sx, sz in seeds:
            rgb[np.hypot(x - sx, z - sz) < 1.05] = V.AQUA[4]
        return Paint(rgb=rgb) if c["n"][1] > 0.5 else side(c)
    cap._face = True
    octagon(m, "pe", (0, 0), TOP, 3.0, 5.0, side, ("light:12", "noshade"))
    octagon(m, "meio", (0, 0), TOP + 5.2, 4.0, 4.0, side, ("light:13", "noshade"))
    octagon(m, "tampo", (0, 0), TOP + 9.4, 5.5, 3.0, cap, ("light:15", "noshade"))

    def comb(s, a, up, c):
        k = np.floor(a + 40).astype(int)
        tall = 7 + (k * 5 % 7) % 4
        ink = np.array([STAMEN[0], STAMEN[1]], float)[(s > tall - 2).astype(int)]
        return Paint(rgb=ink, alpha=np.where((k % 2 == 0) & (s < tall), 1.0, 0.0))
    for i, st in enumerate(range(0, 16, 4)):
        plate(m, f"estame{i}", (0, 0), st, 4.5, TOP + 1.5 + LIFT * i, 11, 9, 67.5, comb, tags=("light:11", "noshade"), thick=0.0)


def model(m, face, look):
    if look == 0:
        pod(m)
        for k in range(4):
            petal(m, f"d{k}", (0, 0), 6.0, TOP + 1.5 + LIFT * k, [(45, 10), (67.5, 13), (90, 6)], 18, FOOT, lit=2,
                  tone=0.02 - 0.03 * (k % 2), seed=k, step=4 * k)
    elif look == 1:
        petal(m, "f", (0, 32), 9.0, TOP + 0.3, [(0, 12), (22.5, 18), (45, 15)], 30, PEARL, tone=-0.05, seed=1)
    else:
        d = 16 * math.sqrt(2)
        petal(m, "m", (0, d), 8.0, TOP + 1.2, [(22.5, 12), (45, 15), (67.5, 11)], 25, FOOT, lit=1, seed=2)
        petal(m, "s", (0, d), 20.0, TOP + 0.12, [(0, 14), (22.5, 10)], 14, SEPAL, back=SEPAL, seed=3)
