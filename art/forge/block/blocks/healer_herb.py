"""Erva da curandeira (ponto de coleta do Vau): a erva da margem que vira pomada.

Estágios: 0 broto (rosetinha prateada), 1 crescida (caules com pares de folhas, sem flor), 2 madura (hastes que se
dobram com sininhos pendentes azul-violeta). Só a madura se colhe, com a mão.

O que a separa do capim e da erva do campo: massa de folhas LARGAS e prateadas embaixo e uma cor que nada mais no Vau
usa em cima. Cada caule é um caminho de trechos retos que se inclinam cada vez mais (sempre no mesmo eixo, limite do
formato); folhas e sininhos nascem em pontos desse caminho. O broto e a crescida usam a mesma roseta e os mesmos
caules da madura, menores: o tufo que cresce no lugar continua sendo o mesmo."""
import math

import numpy as np

from forge.core import Paint
from forge.elements import surface

META = dict(name="Erva da Curandeira", name_en="Healer's Herb", kind="node", sound="grass",
            light=0, stages=3, arrangements=3, collision=False, preview_host="dirt", texture=128,
            harvest=dict(channel_ticks=24, xp=2, grow=[2400, 2400],
                         sound="minecraft:block.sweet_berry_bush.pick_berries",
                         respawn=dict(radius=8, delay=(3000, 5000), faces=["floor"],
                                      hosts=["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
                                             "minecraft:podzol", "minecraft:mud", "minecraft:moss_block",
                                             "minecraft:muddy_mangrove_roots", "minecraft:clay"])),
            # provisório: ainda não há item de erva; trocar quando a forja de itens desenhar um
            loot=[dict(item="minecraft:wheat_seeds", count=(1, 2))],
            desc="Erva de folhas prateadas da margem do rio, com sininhos azulados. Colhe-se com a mão quando madura.")

# do escuro ao claro; a folha é verde-cinza (veludo) e o avesso é prata
TOP = np.array([(34, 68, 58), (54, 96, 78), (82, 126, 100), (122, 160, 130), (182, 204, 182)], float)
UNDER = np.array([(104, 126, 116), (138, 158, 146), (170, 188, 174), (198, 212, 198), (220, 230, 216)], float)
CAULE = [(48, 28, 48), (72, 42, 68), (98, 60, 90), (132, 90, 120)]
SINO = np.array([(70, 62, 128), (118, 118, 196), (154, 160, 226), (192, 200, 244), (228, 234, 254)], float)
STEP = 0.5                                                              # um texel, em px do bloco


def _half(s, w):
    """Meia largura da folha em s (0 no pé, 1 na ponta): oval larga que fecha em bico."""
    return w / 2 * np.interp(s, (0, 0.22, 0.3, 0.68, 0.86, 1.0), (0.5, 0.75, 1.0, 1.0, 0.7, 0.35))


def _leaf_paint(axis, org, sign, start, total, w, last, tone):
    """Folha recortada por alfa numa tabuinha: em cima verde-cinza com o debrum de pelo claro, embaixo prata."""
    al, ac = ("X", "Z") if axis == "x" else ("Z", "X")
    oa, oc = (org[0], org[2]) if axis == "x" else (org[2], org[0])

    def fn(c):
        d = start + sign * (np.asarray(c[al], float) - oa)              # px desde o pé da folha
        v = np.abs(np.asarray(c[ac], float) - oc)
        s = np.clip(d / total, 0, 1)
        half = _half(s, w)
        inside = v < half
        face = c["face"]
        if face in ("up", "down"):
            ramp, i = (TOP, np.full(s.shape, 1.0 + tone)) if face == "up" else (UNDER, np.full(s.shape, 2.0))
            i = i + 0.7 * (s > 0.5) - 0.8 * (s < 0.22)                  # pé na sombra, ponta clara: dois degraus largos
            i = np.where(v < STEP, i + (0.9 if face == "up" else -0.9), i)     # nervura do meio, só ela
            i = np.where((v + STEP >= half) & (s > 0.2), 3.5 + min(tone, 0) if face == "up" else 3.6, i)  # debrum de pelo
        else:
            ramp, i = TOP, np.full(s.shape, 2.4 + tone)                 # a espessura é verde: em prata, a folha vira pedra
            if (axis == "x") == (face in ("north", "south")):           # lado comprido
                inside = _half(s, w) >= w / 2 - 1e-6
            else:
                tip = last & (d.mean() > total - 0.3)
                inside = inside & bool(tip)
        i = np.clip(i, 0, 4)
        lo = np.floor(i).astype(int)
        f = (i - lo)[..., None]
        rgb = ramp[lo] * (1 - f) + ramp[np.minimum(lo + 1, 4)] * f
        return Paint(rgb=rgb, alpha=inside.astype(float))
    fn._face = True
    return fn


def _leaf(m, name, p, d, w, segs, tone=0.0, turn=0.0):
    """Folha a partir de p na direção d ("+x", "-z"...). segs: [(comprimento, inclinação em graus)], um trecho atrás do
    outro. turn: giro em Y (só folha de um trecho deitado)."""
    axis, sign = d[1], 1 if d[0] == "+" else -1
    total, start = sum(a for a, _ in segs), 0.0
    x, y, z = p
    for j, (length, lift) in enumerate(segs):
        L = length * sign
        lo, hi = min(0, L), max(0, L)
        paint = _leaf_paint(axis, (x, y, z), sign, start, total, w, j == len(segs) - 1, tone)
        if axis == "x":
            frm, to, rot = (x + lo, y, z - w / 2), (x + hi, y + 0.5, z + w / 2), (0, turn, sign * lift)
        else:
            frm, to, rot = (x - w / 2, y, z + lo), (x + w / 2, y + 0.5, z + hi), (-sign * lift, turn, 0)
        m.box("root", f"{name}_{j}", frm, to, paint, pivot=(x, y, z), rot=rot)
        a = math.radians(lift)
        y += length * math.sin(a)
        if axis == "x":
            x += L * math.cos(a)
        else:
            z += L * math.cos(a)
        start += length


class Stem:
    """Caule: trechos (comprimento, inclinação) que se dobram num eixo só. at(t) = ponto a t px do pé."""

    def __init__(self, x, z, axis, segs):
        self.o, self.axis, self.segs = np.array([x, 0.0, z]), axis, segs

    def _dir(self, a):
        a = math.radians(a)
        return np.array([-math.sin(a), math.cos(a), 0]) if self.axis == "z" else \
            np.array([0, math.cos(a), math.sin(a)])

    @property
    def length(self):
        return sum(s for s, _ in self.segs)

    def at(self, t):
        p = self.o.copy()
        for length, a in self.segs:
            q = min(t, length)
            p = p + self._dir(a) * q
            t -= q
            if t <= 0:
                break
        return p

    def draw(self, m, name, paint):
        t = 0.0
        for j, (length, a) in enumerate(self.segs):
            x, y, z = self.at(t)
            w = 0.5 if j == 0 or self.length < 7 else 0.25              # meia espessura: o pé é mais grosso
            rot = (0, 0, a) if self.axis == "z" else (a, 0, 0)
            m.box("root", f"{name}_{j}", (x - w, y, z - w), (x + w, y + length, z + w), paint, pivot=(x, y, z), rot=rot)
            t += length


def _bell_paint(top, h, skirt):
    """Sininho: clareia do alto para a boca; a saia tem quatro pétalas (cantos de baixo recortados) e o miolo escuro por
    baixo. top: y do alto, h: altura (medidos sem a inclinação)."""
    def fn(c):
        face = c["face"]
        if face == "down":
            return Paint(rgb=SINO[np.where(c["edge"] < 1, 3, 0)])
        t = (top - np.asarray(c["Y"], float)) / h
        i = np.full(t.shape, 3 if skirt else 2) if face == "up" else \
            np.where(t < 0.25, 1, np.where(t < 0.5, 2, np.where(t < 0.8, 3, 4)))
        alpha = np.ones(t.shape)
        if skirt and face != "up":                                      # fresta entre as pétalas
            alpha[(c["py"] == c["h"] - 1) & ((c["px"] == 0) | (c["px"] == c["w"] - 1))] = 0
        return Paint(rgb=SINO[i], alpha=alpha)
    fn._face = True
    return fn


def _bell(m, name, p, axis, side, calyx, big=True):
    """Sininho que sai do ponto p da haste para o lado `side` do eixo `axis`, com a boca um pouco para fora: cálice
    arroxeado que vai até a haste, corpo e saia."""
    i = "xz".index(axis) * 2
    x, y, z = p
    rot = (0, 0, 22.5 * side) if axis == "x" else (-22.5 * side, 0, 0)
    c = np.array([x, y, z])
    c[i] += side * 1.25                                                 # centro do sininho, fora da haste
    a, b, h1, h2 = (1.0, 1.25, 1.5, 1.0) if big else (0.5, 0.75, 1.0, 0.5)
    lo, hi = c - (0.25, 0.5, 0.25), c + (0.25, 0.0, 0.25)
    if side > 0:
        lo[i] -= 1.0                                                    # pedicelo fino: grosso, de cima só se via ele
    else:
        hi[i] += 1.0
    m.box("root", f"{name}_calyx", tuple(lo), tuple(hi), calyx, pivot=p, rot=rot)
    top, h = c[1] - 0.5, h1 + h2
    for part, w, y0, y1 in (("body", a, top - h1, top), ("skirt", b, top - h, top - h1)):
        m.box("root", f"{name}_{part}", (c[0] - w, y0, c[2] - w), (c[0] + w, y1, c[2] + w),
              _bell_paint(top, h, part == "skirt"), pivot=p, rot=rot)


# roseta por arranjo: (direção, largura, [(comprimento, inclinação)], tom, giro)
ROSETTE = (
    (("+x", 5.0, [(3.0, 22.5), (3.5, 0)], 0.3, 0), ("-x", 4.5, [(3.0, 45), (3.0, 0)], 0, 0),
     ("+z", 4.5, [(3.5, 22.5), (3.0, -22.5)], 0, 0), ("-z", 5.0, [(3.0, 22.5), (3.5, 0)], 0.3, 0),
     ("+x", 4.0, [(7.5, 0)], -0.9, 45), ("-x", 4.0, [(7.0, 0)], -0.9, 45), ("+z", 4.0, [(7.0, 0)], -0.9, 45)),
    (("+x", 4.5, [(3.0, 45), (3.0, 0)], 0, 0), ("-x", 5.0, [(3.0, 22.5), (3.5, 0)], 0.3, 0),
     ("+z", 5.0, [(3.0, 22.5), (3.5, 0)], 0.3, 0), ("-z", 4.5, [(3.5, 22.5), (3.0, -22.5)], 0, 0),
     ("-z", 4.0, [(7.5, 0)], -0.9, 45), ("+x", 4.0, [(7.0, 0)], -0.9, 45), ("-x", 4.0, [(7.0, 0)], -0.9, 45)),
    (("+x", 5.0, [(3.5, 22.5), (3.0, -22.5)], 0.3, 0), ("-x", 4.5, [(3.0, 22.5), (3.5, 0)], 0, 0),
     ("+z", 5.0, [(3.0, 45), (3.0, 0)], 0, 0), ("-z", 4.5, [(3.0, 22.5), (3.5, 0)], 0.3, 0),
     ("+z", 4.0, [(7.5, 0)], -0.9, 45), ("-z", 4.0, [(7.0, 0)], -0.9, 45), ("+x", 4.0, [(7.0, 0)], -0.9, 45)),
)
# caules da madura: (x, z, eixo, trechos, distâncias dos pares de folha, sininhos: (distância, lado)). O primeiro é a
# haste alta, o segundo a menor, o terceiro só tem folha: três tufos iguais de flor viravam um bolo.
STEMS = (
    ((0.5, 0.5, "z", [(9.0, 0), (3.5, 22.5), (3.0, 45)], (3.5, 6.5), ((9.6, 1), (11.6, -1), (13.6, 1), (15.4, -1))),
     (-1.0, -1.0, "x", [(7.0, -22.5), (3.0, -45)], (4.0,), ((6.4, -1), (8.4, 1), (10.0, -1))),
     (2.0, 1.5, "z", [(5.5, -22.5)], (3.0, 5.25), ())),
    ((-0.5, 0, "x", [(8.5, 0), (4.0, 22.5), (3.0, 45)], (3.5, 6.0), ((9.4, -1), (11.4, 1), (13.4, -1), (15.4, 1))),
     (1.0, -1.0, "z", [(7.5, -22.5), (2.5, -45)], (4.0,), ((6.4, 1), (8.4, -1), (10.0, 1))),
     (-1.5, -1.5, "x", [(5.0, -22.5)], (2.8, 4.75), ())),
    ((0, -0.5, "z", [(9.5, 0), (3.0, -22.5), (3.0, -45)], (4.0, 7.0), ((9.8, 1), (11.8, -1), (13.6, 1), (15.4, -1))),
     (-1.0, 1.0, "z", [(6.5, 22.5), (3.0, 45)], (3.5,), ((6.0, -1), (8.0, 1), (9.5, -1))),
     (1.0, 1.5, "x", [(5.5, 22.5)], (3.0, 5.25), ())),
)


def _half_px(v):
    return max(0.5, round(v * 2) / 2)


def arrangements(m, stage, index):
    size = (0.6, 0.85, 1.0)[stage]
    ros = ROSETTE[index]
    if stage == 0:
        ros = ros[:6]
    for i, (d, w, segs, tone, turn) in enumerate(ros):
        s2 = [(_half_px(a * size), b) for a, b in segs]
        if stage == 0 and len(segs) > 1:                                # o broto é uma taça, não um prato no chão
            s2 = [(s2[0][0], 45.0), (s2[1][0], 22.5)]
        elif stage == 0:
            s2 = [(3.0, 0.0)]
        _leaf(m, f"ros{i}", (0, 0.25 + 0.06 * i, 0), d, _half_px(w * (0.75 if stage == 0 else 1)), s2,
              tone + (1.0 if stage == 0 else 0), turn)
    if stage == 0:
        return
    paint = surface("plain", CAULE)
    for i, (x, z, axis, segs, pairs, bells) in enumerate(STEMS[index]):
        if stage == 1 and bells:                                                  # só o primeiro trecho, mais curto, sem haste
            segs = [(_half_px(segs[0][0] * 0.8), segs[0][1])]
            pairs = tuple(p * 0.62 for p in pairs) + (segs[0][0] - 0.25,)
        st = Stem(x, z, axis, segs)
        st.draw(m, f"stem{i}", paint)
        for j, t in enumerate(pairs):
            p = st.at(t)
            ax = "xz"[(i + j) % 2]
            top = (stage == 1 or not bells) and j == len(pairs) - 1
            for s in "+-":
                _leaf(m, f"pair{i}_{j}{s}", tuple(p), s + ax, 2.5 if top else 3.0,
                      [(3.0 if top else 5.0 - 0.5 * j, 45.0 if top else 22.5)], 0.7 if top else 0.4)
        if stage == 2:
            for j, (t, side) in enumerate(bells):
                p = st.at(t)                                            # um de cada lado da haste, com a boca para fora
                _bell(m, f"bell{i}_{j}", tuple(p), "z" if axis == "z" else "x", side, paint, big=j < len(bells) - 1)
