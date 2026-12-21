"""Wendigo A3, "A Fome que Anda". Bestial / Espiritual. Norte: tundra e fiordes.

Teste da forja (2026-11-25): Wendigo novo, autoral, com geometria em meio pixel pensada para as
animações. Não reaproveita geometria nem animações do A1/A2; do A2 só herda os nomes das animações
e o JSON de comportamento (ataques, habilidades, partículas), com os ticks recalculados para os
tempos de impacto destas animações.

Conceito
--------
Um caçador do clã que comeu o que não devia no inverno sem caça. Os espíritos não o mataram:
deixaram ele com fome. O corpo esticou para caber tudo que ele queria comer e nunca se encheu.

Anatomia (de cima para baixo, de frente para trás):
- Crânio de cervo descarnado, longo, focinho caído; órbitas fundas entre a crista da sobrancelha e
  o arco do zigoma, com um ponto de Lume no fundo de cada uma; mandíbula separada com dentes
  individuais; goela escura com frestas de Véu. Orelhas de couro rasgado penduradas para trás.
- Galhada grande: cada lado é uma cadeia de quatro peças do tronco que afinam (1,5 -> 1 -> 1 -> 0,5)
  e se curvam para cima e para fora, com quatro pontas (de testa, segunda, terceira e coroa), cada
  ponta em duas peças que afinam até meio pixel.
- Pescoço comprido em dois segmentos, quase horizontal, vértebras saltadas e barbela de pelo.
- Tronco muito curvado (o peito inclina 68 graus): lombar fina (cintura de fome), peito estreito
  com cinco costelas por lado como peças soltas (osso exposto, abrem no uivo), esterno, escápulas e
  processos espinhosos saltados nas costas, corcova de pelo escuro com crista eriçada.
- Braços compridos demais: ombro com deltoide ossudo, úmero, cotovelo saliente, antebraço com
  franja de pelo, mão estreita com quatro dedos de três falanges e garras pretas longas, polegar de
  duas falanges. Em repouso as garras ficam a um palmo do chão.
- Pernas digitígradas de cervo penduradas no quadril (não na pelve): coxa, canela, jarrete com
  tendão e calcâneo saltados, pé com dedos e garras; a pelve com cristas ilíacas aparentes.

Cores (GDD 9.1, bestial/espiritual): pele seca em Terra (escurece para as extremidades, necrose de
frio), osso, dentes e galhada em Pergaminho, pelo em Terra escura, sombra em Tinta, luz espiritual
em Véu/Lume só no fundo das órbitas e nas frestas da goela. Um pouco de sangue velho (Corpo) na boca
e nas garras.

Ossos: root -> hips (sem caixas, pivô do quadril) -> pelvis -> spine_low -> spine_mid -> chest ->
neck_1 -> neck_2 -> head -> jaw. Pernas em hips. Braços, costelas, escápulas e pelagens em chest.
"""
import math

import numpy as np

from forge.core import (Model, Paint, follow_through, TAU, edge_ao, face_shade, grain, fbm3, noise3,
                        worley3, smoothstep, cell_rand, seam_distance, ragged)

SIDE = {"r": 1, "l": -1}
SCALE = 1.0
FINGERS = ["index", "middle", "ring", "pinky"]
SPINE = (0, -4, -12, -32)        # pelvis, spine_low, spine_mid, chest (rest pitch; - = leans forward)
CHEST = sum(SPINE)                  # the chest's total pitch: arms and pelts counter it
NECK = (-38, -16)
HEAD_SCALE = 1.2                    # skull boxes (and the jaw, ears, antler roots) scaled up
HEAD_PITCH = -10                    # snout down
# antler beam (right side; mirrored): rot of each piece relative to the previous one.
# +X tilts the top back, -Z tilts it out (+X side)
ANTLER = [(34, 0, -50), (-30, 0, 30), (-14, 0, 10), (-10, 0, 2)]
# tines: (parent, name, height on parent, rot, base length, bend of the tip)
TINES = [("antler_r1", "brow", 1.0, (-100, 10, 40), 2.5, (30, 0, 0)),
         ("antler_r2", "bez", 1.5, (-60, 0, 15), 3.0, (25, 0, 0)),
         ("antler_r3", "trez", 1.5, (-20, 0, -55), 2.5, (0, 0, 25)),
         ("antler_r3", "inner", 3.0, (-55, 0, 50), 2.0, (20, 0, 0)),
         ("antler_r2", "back", 3.0, (40, 0, -20), 2.0, (-25, 0, 0))]


def tick(t):
    """Segundo da animação -> tick do JSON. Os 3 ticks são a transição do GeckoLib."""
    return round(t * 20) + 3


# ==================================================================== rig helper

class Rig:
    """Bones with pivots relative to the parent's pivot and boxes relative to their bone's pivot,
    all in the unrotated layout (where the GeckoLib file lives). Cube names are 'bone:part'.
    sc: bone -> scale of its boxes and of its children's offsets (snapped to the half-pixel grid)."""

    def __init__(self, m, sc=None):
        self.m = m
        self.piv = {}
        self.sc = sc or {}

    @staticmethod
    def _snap(v, f):
        return tuple(round(x * f * 2) / 2 for x in v) if f != 1 else tuple(v)

    def bone(self, name, parent, off, rot=(0, 0, 0)):
        p = self.piv[parent] if parent else (0, 0, 0)
        off = self._snap(off, self.sc.get(parent, 1))
        pv = tuple(round(a + b, 4) for a, b in zip(p, off))
        self.piv[name] = pv
        self.m.bone(name, parent, pv, rot)
        return name

    def box(self, bone, part, a, b, mat, rot=(0, 0, 0), pivot=None, tags=()):
        f = self.sc.get(bone, 1)
        a, b = self._snap(a, f), self._snap(b, f)
        if f != 1:   # keep at least half a pixel on every axis that had it
            b = tuple(bb if bb > aa or a0 == b0 else aa + 0.5 for aa, bb, a0, b0 in zip(a, b, a, b))
        p = self.piv[bone]
        frm = tuple(round(p[i] + a[i], 4) for i in range(3))
        to = tuple(round(p[i] + b[i], 4) for i in range(3))
        pv = tuple(round(p[i] + x, 4) for i, x in enumerate(self._snap(pivot, f))) if pivot else None
        return self.m.box(bone, f"{bone}:{part}", frm, to, mat, pivot=pv, rot=rot, tags=tags)

    def card(self, bone, part, a, b, mat, **kw):
        assert sum(1 for i in range(3) if a[i] == b[i]) == 1, part
        return self.box(bone, part, a, b, mat, **kw)


# ==================================================================== build

def build(ident="wendigo_a3", name="Wendigo (A3)"):
    m = Model(ident, texture=256, nature="bestial/espiritual", k=2, steps=48)
    m.glow_keys = {"w"}
    g = Rig(m, {"head": HEAD_SCALE, "jaw": HEAD_SCALE, "ear_r": HEAD_SCALE})

    g.bone("root", None, (0, 0, 0))
    g.bone("hips", "root", (0, 30, 3))

    # ---------------------------------------------------------------- pelvis + spine
    g.bone("pelvis", "hips", (0, 0, 0), (SPINE[0], 0, 0))
    g.box("pelvis", "core", (-2.5, -2, -2), (2.5, 2.5, 2.5), "skin")
    g.box("pelvis", "sacrum", (-1.5, 0, 2), (1.5, 3, 3.5), "bone_skin")
    for s, sg in SIDE.items():
        # iliac crest: a blade sticking out over the hip, angled forward
        x0, x1 = (2, 4) if sg > 0 else (-4, -2)
        g.box("pelvis", f"ilium_{s}", (x0, 0, -2), (x1, 3, 1), "bone_skin", rot=(0, sg * 20, 0),
              pivot=((x0 + x1) / 2, 1.5, -0.5))
    g.box("pelvis", "coccyx_1", (-1, -1.5, 3), (1, 0.5, 4.5), "bone_skin")
    g.box("pelvis", "coccyx_2", (-0.5, -3, 4), (0.5, -1, 5), "bone_skin")

    g.bone("spine_low", "pelvis", (0, 2.5, 0), (SPINE[1], 0, 0))
    g.box("spine_low", "waist", (-1.75, 0, -1), (1.75, 5.5, 2), "skin")
    g.bone("spine_mid", "spine_low", (0, 5.5, 0), (SPINE[2], 0, 0))
    g.box("spine_mid", "waist", (-2.5, 0, -2), (2.5, 5, 2.5), "skin")
    for b, n in (("spine_low", 2), ("spine_mid", 2)):
        for i in range(n):
            y = 0.5 + i * 2.5
            g.box(b, f"process_{i}", (-0.5, y, 2 if b == "spine_low" else 2.5), (0.5, y + 1.5, 3 if b == "spine_low" else 3.5), "bone_skin")

    # ---------------------------------------------------------------- chest (cum -68 deg)
    g.bone("chest", "spine_mid", (0, 5, 0), (SPINE[3], 0, 0))
    g.box("chest", "core", (-3.5, 0, -5), (3.5, 10.5, 2), "flesh")
    g.box("chest", "hump", (-4.5, 4.5, 1), (4.5, 11, 4), "fur_box")
    g.box("chest", "hump_top", (-3, 6, 3.5), (3, 11.5, 5), "fur_box")
    g.box("chest", "sternum", (-1, 1.5, -6), (1, 9.5, -5), "bone")
    g.box("chest", "manubrium", (-1.5, 9, -5.5), (1.5, 10.5, -4.5), "bone")
    for i in range(4):
        y = 0.5 + i * 2.5
        g.box("chest", f"process_{i}", (-0.5, y, 2), (0.5, y + 1.5, 3 + (0.5 if i in (1, 2) else 0)), "bone_skin")
    # ribs: five per side, each its own bone at the spine; three bars (dorsal, lateral, ventral)
    RIBS = [(1.0, 4.5, 3.5), (3.0, 4.5, 4.5), (5.0, 4.5, 5.0), (7.0, 4.0, 5.0), (9.0, 3.5, 4.5)]
    for i, (y, w, d) in enumerate(RIBS, 1):
        rb = g.bone(f"rib_r{i}", "chest", (1.5, y, 1), (0, 0, -8))
        g.box(rb, "dorsal", (0, 0, -0.5), (w - 1.5, 0.5, 0.5), "rib", rot=(0, 18, 0), pivot=(0, 0, 0))
        g.box(rb, "lateral", (w - 1.5, 0, -d), (w - 1, 0.5, -0.5), "rib")
        if i > 1:   # the lowest is a floating rib: no ventral bar
            g.box(rb, "ventral", (1, 0, -d - 0.5), (w - 1, 0.5, -d), "rib", rot=(0, -22, 0),
                  pivot=(w - 1, 0, -d))
    # shoulder blades: plates on the back that slide with the arms
    g.bone("scapula_r", "chest", (2.5, 9.5, 4.5), (0, 0, 0))
    g.box("scapula_r", "blade", (0, -4.5, -0.5), (2.5, 0.5, 0.5), "bone_skin", rot=(0, -10, 0), pivot=(0, 0, 0))
    g.box("scapula_r", "spine", (0.5, -1.5, 0.5), (2.5, -1, 1.5), "bone_skin")

    # ---------------------------------------------------------------- neck + head
    g.bone("neck_1", "chest", (0, 10.5, -1.5), (NECK[0], 0, 0))
    g.box("neck_1", "core", (-1.5, 0, -1.5), (1.5, 4, 1.5), "hide_neck")
    g.box("neck_1", "process", (-0.5, 1, 1.5), (0.5, 3.5, 2.5), "bone")
    g.bone("neck_2", "neck_1", (0, 4, 0), (NECK[1], 0, 0))
    g.box("neck_2", "core", (-1.25, 0, -1.25), (1.25, 3.5, 1.25), "hide_neck")
    g.box("neck_2", "process", (-0.5, 1, 1.25), (0.5, 3, 2.25), "bone")
    g.box("neck_2", "larynx", (-0.75, 0.5, -1.75), (0.75, 2.5, -1.25), "skin")

    g.bone("head", "neck_2", (0, 3.5, 0), (-CHEST - sum(NECK) + HEAD_PITCH, 0, 0))     # counter the spine
    # cranium and occiput
    g.box("head", "cranium", (-2.5, -1, -5), (2.5, 3.5, 0.5), "skull")
    g.box("head", "occiput", (-1.5, 2.5, -1), (1.5, 4, 1), "skull")
    g.box("head", "frontal", (-3, 2, -7), (3, 3.5, -3), "skull")
    g.box("head", "face", (-2, -1, -7.5), (2, 2.5, -5), "skull")
    g.box("head", "muzzle", (-1.5, -1, -12), (1.5, 1.5, -7.5), "skull")
    g.box("head", "nasal", (-1, 1.5, -11.5), (1, 2, -6.5), "skull")
    g.box("head", "premax", (-1, -1, -13.5), (1, 1, -12), "skull")
    for s, sg in SIDE.items():
        xo = lambda a, b: (a, b) if sg > 0 else (-b, -a)
        x0, x1 = xo(2.5, 3)
        g.box("head", f"zygoma_{s}", (x0, -0.5, -7), (x1, 0.5, -2.5), "skull")
        x0, x1 = xo(2, 2.5)
        g.box("head", f"orbit_{s}", (x0, 0.5, -6.5), (x1, 2, -4.5), "socket")
        # upper teeth: a row of single teeth under the muzzle, the front pair longer
        for j, z in enumerate((-11.5, -10.5, -9.5, -8.5, -7.5)):
            x0, x1 = xo(1, 1.5)
            g.box("head", f"tooth_{s}{j}", (x0, -2, z), (x1, -1, z + 0.5), "tooth")
        x0, x1 = xo(0.5, 1)
        g.box("head", f"fang_{s}", (x0, -2.5, -13), (x1, -1, -12.5), "tooth")
    g.box("head", "maw", (-1, -1.5, -6.5), (1, -1, -1.5), "maw")
    # ears: torn leather flaps hanging back
    g.bone("ear_r", "head", (2.5, 2.5, -1), (-20, -25, 40))
    g.card("ear_r", "flap", (0, -3.5, -1), (0, 0, 1), "ear")
    # jaw
    g.bone("jaw", "head", (0, -1, -2.5), (0, 0, 0))
    for s, sg in SIDE.items():
        xo = lambda a, b: (a, b) if sg > 0 else (-b, -a)
        x0, x1 = xo(0.75, 1.75)
        g.box("jaw", f"body_{s}", (x0, -1.5, -9.5), (x1, 0, 0.5), "skull")
        x0, x1 = xo(1.25, 1.75)
        g.box("jaw", f"angle_{s}", (x0, -2.5, -0.5), (x1, 0.5, 1.5), "skull")
        for j, z in enumerate((-8.5, -7.5, -6.5, -5.5, -4.5)):
            x0, x1 = xo(1, 1.5)
            g.box("jaw", f"tooth_{s}{j}", (x0, 0, z), (x1, 1, z + 0.5), "tooth")
    g.box("jaw", "chin", (-1.25, -1.5, -10.5), (1.25, -0.5, -9.5), "skull")
    g.box("jaw", "incisors", (-1, -0.5, -10.5), (1, 0.5, -10), "tooth")
    g.box("jaw", "tongue", (-0.75, -1, -8), (0.75, -0.5, -1), "tongue")

    # antlers: each side a chain of beam pieces along +Y in their own frame (rest rotations bend
    # it: out and back, then up, then forward), thinning 1.5 -> 1 -> 1 -> 0.5; every tine is a bone
    # with a base and a tip that bends further, so the rack reads as branches, not a comb
    g.bone("antler_r1", "head", (1.75, 3.5, -3.75), ANTLER[0])
    g.box("antler_r1", "burr", (-1, 0, -1), (1, 0.5, 1), "antler")
    g.box("antler_r1", "beam", (-0.75, 0, -0.75), (0.75, 4.5, 0.75), "antler")
    g.bone("antler_r2", "antler_r1", (0, 4.5, 0), ANTLER[1])
    g.box("antler_r2", "beam", (-0.5, -0.5, -0.5), (0.5, 5, 0.5), "antler")
    g.bone("antler_r3", "antler_r2", (0, 5, 0), ANTLER[2])
    g.box("antler_r3", "beam", (-0.5, -0.5, -0.5), (0.5, 4.5, 0.5), "antler")
    g.bone("antler_r4", "antler_r3", (0, 4.5, 0), ANTLER[3])
    g.box("antler_r4", "beam", (-0.5, -0.5, -0.5), (0.5, 2.5, 0.5), "antler")
    g.box("antler_r4", "tip", (-0.25, 2.5, -0.25), (0.25, 4.5, 0.25), "antler", rot=(-12, 0, 0), pivot=(0, 2.5, 0))
    g.box("antler_r4", "crown", (-0.25, 1, -0.25), (0.25, 3.5, 0.25), "antler", rot=(-10, 0, -45), pivot=(0, 1, 0))
    for parent, tn, y, rot, L, bend in TINES:
        b = g.bone(f"tine_r_{tn}", parent, (0, y, 0), rot)
        g.box(b, "base", (-0.5, -0.5, -0.5), (0.5, L, 0.5), "antler")
        g.box(b, "tip", (-0.25, L, -0.25), (0.25, L + 2, 0.25), "antler", rot=bend, pivot=(0, L, 0))

    # ---------------------------------------------------------------- arms (hang from the shoulder)
    sh = g.bone("arm_r", "chest", (5, 8.5, -0.5), (-CHEST - 4, 0, 8))
    g.box(sh, "deltoid", (-1.5, -3, -1.5), (1.5, 1, 1.5), "hide_arm")
    g.box(sh, "humerus", (-1, -14, -1), (1, -1, 1), "skin")
    g.box(sh, "bicep", (-0.5, -10, -1.5), (0.5, -3, -1), "sinew")
    fa = g.bone("forearm_r", sh, (0, -14, 0), (10, 0, 0))
    g.box(fa, "elbow", (-0.75, -1, 0.25), (0.75, 1, 1.75), "bone_skin")
    g.box(fa, "radius", (-0.75, -13.5, -0.75), (0.75, 0, 0.75), "skin")
    g.box(fa, "ulna", (0.25, -12, 0.5), (0.75, -1, 1), "sinew")
    g.box(fa, "wrist", (-1, -14, -1), (1, -12.5, 1), "skin")
    g.card(fa, "fringe", (0, -11, 0.75), (0, -1, 3.75), "fur_card")
    hd = g.bone("hand_r", fa, (0, -14, 0), (6, 0, 0))
    g.box(hd, "palm", (-1.75, -3.5, -0.5), (1.75, 0, 0.5), "skin_hand")
    g.box(hd, "knuckles", (-2, -4, -0.75), (2, -3, 0.75), "skin_hand")
    # fingers: three phalanges each, the middle longest; the claw is part of the last one
    FING = {"index": (-1.5, (3, 2.5, 1.5), -9), "middle": (-0.5, (3.5, 3, 1.5), -3),
            "ring": (0.5, (3.5, 2.5, 1.5), 4), "pinky": (1.5, (2.5, 2, 1.5), 10)}
    for f, (x, ls, fan) in FING.items():
        parent, off = hd, (x, -4, 0)
        for j, L in enumerate(ls, 1):
            b = g.bone(f"{f}_r{j}", parent, off, ((6, 0, fan) if j == 1 else (8 + 6 * j, 0, 0)))
            if j < 3:
                w = 1 if j == 1 else 0.5
                g.box(b, "phalanx", (-w / 2, -L, -w / 2), (w / 2, 0, w / 2), "skin_finger")
                if j == 1:
                    g.box(b, "knuckle", (-0.5, -0.5, -0.75), (0.5, 0.5, 0.25), "skin_finger")
            else:
                g.box(b, "phalanx", (-0.25, -L, -0.25), (0.25, 0, 0.25), "skin_finger")
                g.box(b, "claw", (-0.25, -L - 2.5, -0.25), (0.25, -L, 0.25), "claw")
                g.box(b, "claw_root", (-0.25, -L - 0.5, -0.75), (0.25, -L + 0.5, 0.25), "claw")
            parent, off = b, (0, -L, 0)
    th = g.bone("thumb_r1", hd, (-1.75, -1.5, -0.25), (30, 0, -14))
    g.box(th, "phalanx", (-0.5, -2.5, -0.5), (0.5, 0, 0.5), "skin_finger")
    th2 = g.bone("thumb_r2", th, (0, -2.5, 0), (20, 0, 0))
    g.box(th2, "phalanx", (-0.25, -1.5, -0.25), (0.25, 0, 0.25), "skin_finger")
    g.box(th2, "claw", (-0.25, -3.5, -0.25), (0.25, -1.5, 0.25), "claw")

    # ---------------------------------------------------------------- legs (hang from the hip)
    th = g.bone("thigh_r", "hips", (3.25, -1, 0.5), (28, 0, -2))
    g.box(th, "upper", (-1.75, -5.5, -1.5), (1.75, 1, 2), "hide_thigh")
    g.box(th, "hamstring", (-1.25, -9, 1), (1.25, -2, 2.5), "skin")
    g.box(th, "lower", (-1.25, -11, -1), (1.25, -5, 1.5), "skin")
    g.box(th, "sinew", (1, -9.5, -1), (1.5, -3, 0.5), "sinew")
    g.box(th, "kneecap", (-0.75, -11.5, -1.75), (0.75, -9.5, -1.25), "bone_skin")
    sn = g.bone("shin_r", th, (0, -11, 0), (-76, 0, 0))
    g.box(sn, "tibia", (-1, -12, -1), (1, 0, 1), "skin")
    g.box(sn, "calf", (-0.75, -6.5, 1), (0.75, -0.5, 2), "sinew")
    g.box(sn, "tendon", (-0.25, -12, 1), (0.25, -6, 1.5), "sinew")
    hk = g.bone("hock_r", sn, (0, -12, 0), (56, 0, 0))
    g.box(hk, "heel", (-0.75, -1, 0.5), (0.75, 1, 2), "bone_skin")
    g.box(hk, "cannon", (-0.75, -8, -0.75), (0.75, 0, 0.75), "skin_leg")
    g.box(hk, "dewclaw", (-0.25, -5, 0.75), (0.25, -3.5, 1.25), "claw")
    ft = g.bone("foot_r", hk, (0, -8, 0), (-8, 0, 0))
    g.box(ft, "pad", (-1.25, -1.5, -2.5), (1.25, 0, 1), "skin_leg")
    for j, (x, L) in enumerate(((-0.75, 1.5), (0, 2), (0.75, 1.5))):
        g.box(ft, f"toe_{j}", (x - 0.25, -1.5, -2.5 - L), (x + 0.25, -0.5, -2.5), "skin_leg")
        g.box(ft, f"claw_{j}", (x - 0.25, -1.5, -3.5 - L), (x + 0.25, -1, -2.5 - L), "claw")

    # ---------------------------------------------------------------- fur cards
    # pelts are counter-rotated against the chest so their cards hang straight down (world frame)
    pl = g.bone("pelt_r", "chest", (4.5, 10, 2), (-CHEST, 0, 0))
    g.card(pl, "side", (0.5, -8, -3), (0.5, 0.5, 3.5), "fur_card")
    g.card(pl, "front", (-3, -6, -3), (0.5, 0.5, -3), "fur_card")
    g.card(pl, "back", (-3, -7, 3.5), (0.5, 0.5, 3.5), "fur_card")
    g.card(pl, "inner", (-1.5, -5, -2.5), (-1.5, 0.5, 3), "fur_card")
    g.bone("pelt_back", "chest", (0, 6, 3), (-CHEST, 0, 0))
    g.card("pelt_back", "crest", (0, -1.5, -4), (0, 3.5, 5), "fur_crest")
    g.card("pelt_back", "low_r", (2.5, -7, -2), (2.5, 0, 4), "fur_card")
    g.card("pelt_back", "low_l", (-2.5, -7, -2), (-2.5, 0, 4), "fur_card")
    g.card("neck_1", "beard", (0, 0, -5), (0, 4, -1.5), "fur_card_neck")
    g.card("neck_2", "beard", (0, 0, -4.25), (0, 3.5, -1.25), "fur_card_neck")
    g.card("neck_1", "mane", (0, -1, 1.5), (0, 4, 5), "fur_crest_neck")
    g.card("neck_2", "mane", (0, 0, 1.25), (0, 3, 3.75), "fur_crest_neck")
    for x in (-1.75, 1.75):
        g.card("neck_1", f"collar_{'l' if x < 0 else 'r'}", (x, -0.5, -4.5), (x, 4, 2), "fur_card_neck")
    g.card("pelvis", "skirt_r", (2.75, -5, -2), (2.75, 1.5, 3), "fur_card")
    g.card("pelvis", "skirt_l", (-2.75, -5, -2), (-2.75, 1.5, 3), "fur_card")
    g.card("pelvis", "tail", (0, -6, 3.5), (0, 0.5, 6.5), "fur_card")

    # ---------------------------------------------------------------- mirror the right side
    right = [b for b in m.bones if _is_right(b)]
    mapping = {b: _left(b) for b in right}
    m.mirror(mapping, rename=lambda n: _left(n.split(":")[0]) + ":" + n.split(":", 1)[1])

    # ---------------------------------------------------------------- feet on the ground
    drop = m.rest_min_y(["foot_r", "foot_l"])
    for b in m.bones.values():
        if b.parent is None:
            continue
        b.pivot = (b.pivot[0], round(b.pivot[1] - drop, 4), b.pivot[2])
    for c in m.cubes:
        c.frm = (c.frm[0], round(c.frm[1] - drop, 4), c.frm[2])
        c.to = (c.to[0], round(c.to[1] - drop, 4), c.to[2])
        if c.pivot:
            c.pivot = (c.pivot[0], round(c.pivot[1] - drop, 4), c.pivot[2])
    m.notes.append(f"feet planted: model dropped {drop:.2f} px")

    paint(m)
    animate(m)
    m.preview = {"view": (50, 10), "size": (340, 380), "scale": 3.5, "center": (0, 38, -6)}
    m.mob_json = mob_json(m, name)
    return m


def _is_right(b):
    parts = b.split("_")
    return any(p == "r" or (p.startswith("r") and p[1:].isdigit()) for p in parts[1:])


def _left(b):
    parts = b.split("_")
    out = [parts[0]]
    for p in parts[1:]:
        if p == "r":
            out.append("l")
        elif p.startswith("r") and p[1:].isdigit():
            out.append("l" + p[1:])
        else:
            out.append(p)
    return "_".join(out)


# ==================================================================== texture

def _lift(c):
    """Darker towards the ground: frostbite and dirt on hands, shins and feet."""
    return -0.16 * (1 - smoothstep(2, 16, c["wy"]))


def skin_v(c, base=0.42):
    """Dried skin stretched over bone: mottled, streaked along the limb (local Y), wrinkled near the
    ends of each segment (the joints), with dark frost-bitten cells, darker towards the ground."""
    X, Y, Z = c["X"], c["Y"], c["Z"]
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    mott = fbm3(wx, wy, wz, 0.32, 3, seed=1)
    stretch = noise3(X, Y, Z, (2.2, 0.18, 2.2), seed=2)
    fine = noise3(X, Y, Z, (3.5, 0.6, 3.5), seed=4)
    size = max(c["cube"].size[1], 1e-6)
    end = np.minimum(c["fy"], 1 - c["fy"]) * size                         # px to the nearest end
    wrinkle = np.sin(Y * 5.5 + 2 * noise3(X, Y, Z, 0.8, seed=5)) * (1 - smoothstep(0.0, 1.6, end))
    f1, f2, cid = worley3(wx, wy, wz, 0.5, seed=6)
    frost = (cid < 0.18) * (1 - smoothstep(4, 18, wy))
    return (base + 0.15 * (mott - 0.5) + 0.13 * (stretch - 0.5) + 0.05 * (fine - 0.5) - 0.05 * wrinkle
            - 0.10 * frost + face_shade(c, 0.05, -0.13) + edge_ao(c, 0.10, 0.75) + grain(c, 3, 0.02) + _lift(c))


def fur_v(c, base=0.2, along=1):
    """Fur on a box: strands along local axis `along` (0=X, 1=Y, 2=Z)."""
    f = [2.6, 2.6, 2.6]
    f[along] = 0.28
    n = noise3(c["X"], c["Y"], c["Z"], tuple(f), seed=11)
    n2 = noise3(c["X"], c["Y"], c["Z"], tuple(x * 0.5 for x in f), seed=12)
    return (base + 0.16 * (n - 0.5) + 0.10 * (n2 - 0.5) + face_shade(c, 0.05, -0.10)
            + edge_ao(c, 0.06, 0.5) + grain(c, 13, 0.02))


def bone_paint(c, base=0.56, stain=1.0):
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    f1, f2, cid = worley3(wx, wy, wz, 0.45, seed=21)
    n = fbm3(wx, wy, wz, 0.5, 3, seed=22)
    v = (base + 0.12 * (n - 0.5) + 0.05 * (cid - 0.5) + face_shade(c, 0.06, -0.16)
         + edge_ao(c, 0.2, 0.75) + grain(c, 23, 0.025))
    out = [Paint(v, chain="pergaminho")]
    d = seam_distance(c, f2 - f1)
    crack = (d < 0.6) & (noise3(wx, wy, wz, 0.35, seed=24) > 0.58)
    out.append(Paint(v - 0.22, chain="pergaminho", mask=crack))
    if stain > 0:
        dirt = fbm3(wx, wy, wz, 0.45, 3, seed=25) + 0.15 * (stain - 1) > 0.68
        out.append(Paint(0.30 + 0.12 * n + grain(c, 26, 0.03), mask=dirt & ~crack))
    return out


def card_alpha(c, hang=True, length=(0.4, 1.0), seed=31):
    """Strands: every texel column (across the card) gets its own length; hang=True grows down from
    the top edge, False grows up from the bottom edge."""
    n = noise3(c["X"], c["Y"], c["Z"], (2.2, 0.0, 2.2), seed=seed)
    j = cell_rand(c["X"], c["Y"] * 0, c["Z"], 0.5, seed + 1)
    ln = length[0] + (length[1] - length[0]) * (0.65 * n + 0.35 * j)
    d = (1 - c["fy"]) if hang else c["fy"]
    return (d < ln).astype(float)


def paint(m: Model):
    fm = m.face_material

    @fm("skin")
    def _(c):
        return Paint(skin_v(c))

    @fm("skin_leg")
    def _(c):
        return Paint(skin_v(c, 0.33))

    @fm("skin_hand")
    def _(c):
        v = skin_v(c, 0.34)
        out = [Paint(v)]
        blood = (noise3(c["X"], c["Y"], c["Z"], (2.0, 0.3, 2.0), seed=41) > 0.72) & (c["fy"] < 0.35)
        out.append(Paint(0.18 + 0.1 * c["fy"] + grain(c, 42, 0.03), chain="corpo", mask=blood))
        return out

    @fm("skin_finger")
    def _(c):
        v = skin_v(c, 0.30) - 0.04
        out = [Paint(v)]
        blood = noise3(c["X"], c["Y"], c["Z"], (2.0, 0.4, 2.0), seed=43) > 0.66
        out.append(Paint(0.16 + grain(c, 44, 0.03), chain="corpo", mask=blood))
        return out

    @fm("flesh")
    def _(c):
        # the chest behind the ribs: tight skin sunk into the cage, dark
        return Paint(skin_v(c, 0.22) - 0.04)

    @fm("sinew")
    def _(c):
        n = noise3(c["X"], c["Y"], c["Z"], (3.0, 0.25, 3.0), seed=51)
        return Paint(0.42 + 0.14 * (n - 0.5) + face_shade(c) + edge_ao(c, 0.08, 0.5) + _lift(c) + grain(c, 52, 0.02))

    def hide(coord, thr, along=1, base_skin=0.42):
        def fn(c):
            fur = ragged(c, c[coord], thr, seed=61, roughness=0.22, freq=1.6)
            return [Paint(skin_v(c, base_skin)), Paint(fur_v(c, 0.13, along), mask=fur)]
        return fn

    @fm("fur_box")
    def _(c):
        return Paint(fur_v(c, 0.13, 1))
    fm("hide_neck")(hide("fz", 0.55, along=1))
    fm("hide_arm")(hide("fy", 0.35, along=1))
    fm("hide_thigh")(hide("fy", 0.8, along=1))

    @fm("bone")
    def _(c):
        return bone_paint(c, 0.52)

    @fm("bone_skin")
    def _(c):
        # bone pushing through taut skin: shiny worn skin over it, the bone itself only where the
        # skin has split (a few ragged spots)
        n = fbm3(c["wx"], c["wy"], c["wz"], 0.9, 2, seed=28)
        out = [Paint(skin_v(c, 0.50) + 0.05 * (float(c["n"][1]) > 0.3))]
        split = (n > 0.62) & (c["edge"] >= 1)
        out += [Paint(p.v, p.chain, None, split if p.mask is None else (p.mask & split))
                for p in bone_paint(c, 0.40, 0.0)]
        return out

    @fm("rib")
    def _(c):
        return bone_paint(c, 0.58, stain=0.6)

    @fm("skull")
    def _(c):
        out = bone_paint(c, 0.62, stain=0.7)
        # soot in the hollows: darker around the orbits and down the muzzle sides
        wy = c["wy"]
        # dried blood around the mouth: streaks on the lower muzzle and the jaw
        if c["cube"].bone == "jaw" or "muzzle" in c["cube"].name or "premax" in c["cube"].name:
            streak = noise3(c["X"], c["Y"] * 0.3, c["Z"], (2.4, 0.5, 1.2), seed=71)
            low = c["fy"] < (0.55 if c["cube"].bone != "jaw" else 1.1)
            thin = cell_rand(c["X"], c["Y"] * 0, c["Z"], 0.5, 73) > 0.45
            out.append(Paint(0.10 + 0.10 * streak + grain(c, 72, 0.03), chain="corpo",
                             mask=low & (streak > 0.68) & thin))
        return out

    @fm("socket")
    def _(c):
        # deep orbit: black, one Lume point at the back with a halo of deep Véu
        out = [Paint(0.0, chain="veu")]
        if c["face"] in ("east", "west") and c["w"] >= 3 and c["h"] >= 2:
            cx, cy = c["w"] // 2, c["h"] // 2
            d = np.maximum(abs(c["px"] - cx), abs(c["py"] - cy))
            out.append(Paint(0.16, chain="veu", mask=(c["px"] == cx) & (c["py"] == cy + 1)))
            out.append(Paint(1.0, chain="veu", mask=d == 0))
        return out

    @fm("maw")
    def _(c):
        # gullet: dark, with thin cold slits
        slit = (noise3(c["X"], c["Y"], c["Z"], (0.4, 0.4, 2.2), seed=81) > 0.72) & (c["py"] % 2 == 0)
        return [Paint(0.04, chain="veu"), Paint(0.55, chain="veu", mask=slit)]

    @fm("tongue")
    def _(c):
        return Paint(0.25 + 0.15 * c["fz"] + grain(c, 91, 0.03), chain="corpo")

    @fm("tooth")
    def _(c):
        # yellowed, darker at the gum
        root = c["fy"] if c["cube"].bone != "jaw" else 1 - c["fy"]
        v = 0.42 + 0.30 * (1 - root) + face_shade(c, 0.04, -0.1) + grain(c, 92, 0.03)
        return [Paint(v, chain="pergaminho"), Paint(0.12, chain="corpo", mask=root > 0.8)]

    @fm("ear")
    def _(c):
        # torn leather: ragged notches cut into the edges, darker towards the tip
        d = 1 - c["fy"]
        edge = np.minimum(c["fz"], 1 - c["fz"])
        a = ragged(c, edge * 2.2 - d * 0.6, 0.05, seed=95, roughness=0.3, freq=1.8)
        return Paint(0.30 - 0.12 * d + 0.12 * noise3(c["X"], c["Y"], c["Z"], (0.3, 1.5, 0.3), seed=96)
                     + grain(c, 97, 0.02), alpha=a.astype(float))

    ANT_T = {"antler_r1": (0.0, 0.3), "antler_r2": (0.3, 0.55), "antler_r3": (0.55, 0.8), "antler_r4": (0.8, 1.0)}

    @fm("antler")
    def _(c):
        b = c["cube"].bone.replace("_l", "_r")
        if b.startswith("tine"):
            par = {"brow": 0.15, "bez": 0.45, "trez": 0.7, "inner": 0.75, "back": 0.5}[b.split("_")[-1]]
            t0, t1 = par, 1.0
        else:
            t0, t1 = ANT_T.get(b, (0.5, 1.0))
        cube = c["cube"]
        L = max(cube.size[1], 1e-6)
        t = t0 + (t1 - t0) * c["fy"]
        groove = noise3(c["X"], c["Y"], c["Z"], (3.0, 0.22, 3.0), seed=101)
        v = (0.22 + 0.55 * t + 0.10 * (groove - 0.5) + face_shade(c, 0.05, -0.12)
             + edge_ao(c, 0.14, 0.5) + grain(c, 102, 0.025))
        if cube.name.endswith("burr"):
            v = 0.22 + 0.2 * cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 103) + edge_ao(c, 0.1, 0.5)
        return Paint(v, chain="pergaminho")

    @fm("claw")
    def _(c):
        tip = c["fy"] if c["cube"].bone.startswith(("foot", "hock")) else 1 - c["fy"]
        v = 0.02 + 0.16 * (1 - tip) + 0.06 * (float(c["n"][1]) > 0.5) + grain(c, 111, 0.02)
        return Paint(v)

    @fm("fur_card")
    def _(c):
        a = card_alpha(c, True, (0.35, 1.0), seed=121)
        n = noise3(c["X"], c["Y"], c["Z"], (2.2, 0.25, 2.2), seed=122)
        v = 0.06 + 0.08 * (1 - c["fy"]) + 0.16 * n + grain(c, 123, 0.02)
        return Paint(v, alpha=a)

    @fm("fur_card_neck")
    def _(c):
        # beard under the neck: the card's local Z is world down (the neck is horizontal)
        d = (c["Z"] - c["cube"].to[2]) / (c["cube"].frm[2] - c["cube"].to[2])    # 0 at the neck, 1 at the tips
        n = noise3(c["X"], c["Y"], c["Z"], (0.0, 2.2, 0.0), seed=131)
        j = cell_rand(c["X"] * 0, c["Y"], c["Z"] * 0, 0.5, 132)
        a = (d < 0.35 + 0.65 * (0.65 * n + 0.35 * j)).astype(float)
        v = 0.10 + 0.14 * d + 0.16 * n + grain(c, 133, 0.02)
        return Paint(v, alpha=a)

    @fm("fur_crest")
    def _(c):
        a = card_alpha(c, False, (0.25, 1.0), seed=141)
        n = noise3(c["X"], c["Y"], c["Z"], (2.2, 0.25, 2.2), seed=142)
        return Paint(0.08 + 0.18 * n + 0.10 * c["fy"] + grain(c, 143, 0.02), alpha=a)

    @fm("fur_crest_neck")
    def _(c):
        d = (c["Z"] - c["cube"].frm[2]) / (c["cube"].to[2] - c["cube"].frm[2])     # 0 at the neck, 1 up
        n = noise3(c["X"], c["Y"], c["Z"], (0.0, 2.2, 0.0), seed=151)
        j = cell_rand(c["X"] * 0, c["Y"], c["Z"] * 0, 0.5, 152)
        a = (d < 0.25 + 0.75 * (0.65 * n + 0.35 * j)).astype(float)
        return Paint(0.08 + 0.16 * n + 0.08 * d + grain(c, 153, 0.02), alpha=a)


# ==================================================================== animation
# Signs (authoring space; animation values add to the rest rotation):
#   spine / neck X-: bends forward/down      head X+: snout up        jaw X-: opens
#   arm X+: hand forward/up                   arm Z+ (hanging): hand out (+X); raised: Z- is out
#   forearm X+: elbow flexes                  finger X+: curls          thigh X+: knee forward
#   rib Y- (right side): the ventral end swings out (opens)
# Keys are written for the RIGHT side; K(..., s="l") mirrors them (rot: y, z negated; pos: x negated).
# Twists go in spine_low (nearly vertical), never in the pitched chest (guide §6).

LEG = ["thigh", "shin", "hock", "foot"]


def _Rm(r):
    x, y, z = np.radians(r)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _T(p):
    M = np.eye(4)
    M[:3, 3] = p
    return M


class FK:
    """Forward kinematics in authoring space, same rules as GeckoLib (checked against render.py)."""

    def __init__(self, m):
        self.m = m

    def chain(self, bone):
        out = []
        while bone:
            out.append(bone)
            bone = self.m.bones[bone].parent
        return out[::-1]

    def mat(self, chain, pose):
        M = np.eye(4)
        for n in chain:
            b = self.m.bones[n]
            R4 = np.eye(4)
            R4[:3, :3] = _Rm(np.add(b.rot, pose.get((n, "rotation"), 0.0)))
            piv = np.array(b.pivot, float)
            M = M @ _T(pose.get((n, "position"), np.zeros(3))) @ _T(piv) @ R4 @ _T(-piv)
        return M

    def point(self, bone, pose, p=None):
        M = self.mat(self.chain(bone), pose)
        return (M @ np.r_[self.m.bones[bone].pivot if p is None else p, 1])[:3]


def plant(a, feet, reg=0.04):
    """Foot IK as a post-process (after keys and layers): for every baked frame, thigh (X, Z), shin,
    hock and foot (X) are solved so the foot pivot sits at its rest position + offset and the foot
    keeps a pitch, staying close to the keyed angles (Gauss-Newton, finite differences).
    feet: {side: fn(t) -> (offset xyz, pitch deg[, weight 0..1]) or None (free: the keys rule)}."""
    m = a.m
    fk = FK(m)
    rest = {s: fk.point(f"foot_{s}", {}) for s in feet}

    def post(anim, ts, data):
        for s, fn in feet.items():
            names = [f"{b}_{s}" for b in LEG]
            keys = [(n, "rotation") for n in names]
            for k in keys:
                data.setdefault(k, [(t, np.zeros(3)) for t in ts])
            chain = fk.chain(names[-1])
            foot_piv = np.r_[m.bones[names[-1]].pivot, 1]
            for i, t in enumerate(ts):
                tgt = fn(t)
                if tgt is None:
                    continue
                off, pitch = tgt[0], tgt[1]
                wgt = tgt[2] if len(tgt) > 2 else 1.0
                if wgt <= 0:
                    continue
                goal = rest[s] + np.asarray(off, float)
                pose = {k: v[i][1] for k, v in data.items()}
                q0 = np.array([pose[keys[0]][0], pose[keys[0]][2], pose[keys[1]][0], pose[keys[2]][0], pose[keys[3]][0]])

                def apply(q):
                    p = dict(pose)
                    p[keys[0]] = np.array([q[0], pose[keys[0]][1], q[1]])
                    for j, kk in enumerate(keys[1:], 2):
                        p[kk] = np.array([q[j], pose[kk][1], pose[kk][2]])
                    return p

                sp = math.sin(math.radians(pitch))

                def res(q):
                    M = fk.mat(chain, apply(q))
                    pos = (M @ foot_piv)[:3]
                    fwd = M[:3, :3] @ np.array([0.0, 0.0, -1.0])
                    return np.r_[pos - goal, 3.0 * (fwd[1] - sp), reg * (q - q0) / 10]

                q = q0.copy()
                for _ in range(14):
                    r = res(q)
                    J = np.empty((len(r), 5))
                    for j in range(5):
                        dq = np.zeros(5)
                        dq[j] = 0.2
                        J[:, j] = (res(q + dq) - r) / 0.2
                    st = np.linalg.solve(J.T @ J + 1e-3 * np.eye(5), -J.T @ r)
                    q = q + st
                    if np.abs(st).max() < 0.005:
                        break
                q = q0 + (q - q0) * wgt
                p = apply(q)
                for kk in keys:
                    data[kk][i] = (t, p[kk])
        return data
    a.post.append(post)


def still(t):
    return (0.0, 0.0, 0.0), 0.0


def path(steps):
    """A foot that steps: [(t0, t1, (dx, dz), lift)] relative moves, in order. -> fn for plant."""
    def fn(t):
        off = np.zeros(3)
        for t0, t1, (dx, dz), h in steps:
            if t <= t0:
                break
            u = min(1.0, (t - t0) / (t1 - t0))
            if u < 1.0:
                e = u * u * (3 - 2 * u)
                return off + np.array([dx * e, h * math.sin(math.pi * u), dz * e]), -9 * h * math.sin(math.pi * u)
            off = off + np.array([dx, 0.0, dz])
        return off, 0.0
    return fn


def K(a, bone, ch, frames, s=None):
    """Keys in right-side terms. bone may contain 'S' as the side placeholder ('arm_S')."""
    sg = SIDE[s] if s else 1
    out = {}
    for t, v in frames.items():
        e = None
        if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], str):
            v, e = v
        if isinstance(v, (int, float)):
            v = (v, 0, 0)
        if sg < 0:
            v = (v[0], -v[1], -v[2]) if ch == "rot" else (-v[0], v[1], v[2])
        out[round(t, 4)] = (tuple(v), e) if e else tuple(v)
    name = bone.replace("_S", f"_{s}") if s else bone
    a.keys(name, ch, out)


def finger_bones(s):
    return [f"{f}_{s}{j}" for f in FINGERS for j in (1, 2, 3)] + [f"thumb_{s}1", f"thumb_{s}2"]


def curl(a, s, frames, stagger=0.0):
    """frames {t: (curl, spread) | ((curl, spread), ease)}: curl in degrees per joint (proximal 0.6x,
    middle 1x, distal 1.25x), spread fans the fingers apart (+1 = wide). stagger: delay per finger
    (index first) for ripples. Keys never go past the end of the animation."""
    L = a.length
    fan = {"index": -1.0, "middle": -0.3, "ring": 0.4, "pinky": 1.0}
    for fi, f in enumerate(FINGERS):
        for j, w in zip((1, 2, 3), (0.6, 1.0, 1.25)):
            fr = {}
            for t, v in frames.items():
                e = None
                if isinstance(v[1], str):
                    v, e = v
                c, sp = v
                tt = min(L, t + fi * stagger) if 0 < t < L else t
                vec = (c * w, 0, (14 * sp * fan[f]) if j == 1 else 0)
                fr[tt] = (vec, e) if e else vec
            K(a, f"{f}_S{j}", "rot", fr, s)
    fr = {}
    for t, v in frames.items():
        e = None
        if isinstance(v[1], str):
            v, e = v
        vec = (v[0] * 0.7, 0, -10 * v[1])
        fr[t] = (vec, e) if e else vec
    K(a, "thumb_S1", "rot", fr, s)
    K(a, "thumb_S2", "rot", {t: (vv[0] * 0.8 if not isinstance(vv[1], str) else vv[0][0] * 0.8, 0, 0)
                              for t, vv in frames.items()}, s)


def ribs(s):
    return [f"rib_{s}{i}" for i in range(1, 6)]


def rib_keys(a, frames, stagger=0.0):
    """frames {t: open | (open, ease)}: open in degrees (+ = the cage flares)."""
    for s in SIDE:
        for i, rb in enumerate(ribs(s)):
            fr = {}
            for t, v in frames.items():
                e = None
                if isinstance(v, tuple):
                    v, e = v
                tt = min(a.length, t + i * stagger) if 0 < t < a.length else t
                vec = (0, -v * (0.7 + 0.1 * i), -0.35 * v)
                fr[tt] = (vec, e) if e else vec
            K(a, rb, "rot", fr, s)


def breathe(a, period, amp=1.0):
    w = lambda t: math.sin(TAU * t / period)
    a.add("chest", "rot", lambda t: (0.8 * amp * w(t), 0, 0))
    a.add("spine_mid", "rot", lambda t: (-0.4 * amp * w(t), 0, 0))
    for s, sg in SIDE.items():
        a.add(ribs(s), "rot", lambda t, i, sg=sg: (0, -sg * amp * (2.5 + 0.4 * i) * w(t - 0.05 * i), 0))
        a.add(f"scapula_{s}", "rot", lambda t, sg=sg: (0.8 * amp * w(t), 0, 0))


def secondary(a, gain=1.0):
    """Pelts, ears and antler tips spring after the trunk and the head."""
    tr = lambda b: a.track(b, "rotation")
    trunk = lambda t: -(tr("spine_low").value(t) + tr("chest").value(t) + tr("spine_mid").value(t))
    head = lambda t: -(tr("head").value(t) + tr("neck_1").value(t) + tr("neck_2").value(t))
    follow_through(a, ["pelt_r", "pelt_l", "pelt_back"], trunk, stiffness=40, damping=5, gain=0.5 * gain,
                   lag=0.05, axis=(1, 0, 1))
    follow_through(a, ["ear_r", "ear_l"], head, stiffness=55, damping=5, gain=0.45 * gain, lag=0.03, axis=(1, 1, 0))
    follow_through(a, ["antler_r4", "antler_l4"], head, stiffness=160, damping=12, gain=0.06 * gain, lag=0.0,
                   axis=(1, 0, 1))


def animate(m: Model):
    idle(m)
    walk(m)
    for name, s in (("claw_right", "r"), ("claw_left", "l")):
        L, hit = T[name]
        claw(m, name, s, L, hit)
    double_rake(m)
    bite(m)
    gore(m)
    pounce(m)
    rake_ground(m)
    howl(m)
    hurt(m)


def idle(m):
    """Six seconds, irregular: slow breathing and weight shift, with wrong-looking tics in linear keys
    (head snap, jaw chatter, a twitching arm, fingers rippling one after the other)."""
    L = 6.0
    a = m.anim("idle", L, loop=True)
    breathe(a, 3.0)
    w = lambda t, p=L: math.sin(TAU * t / p)
    # weight drifts from one leg to the other (feet planted), the trunk sways over it
    a.add("hips", "pos", lambda t: (0.45 * w(t), -0.25 + 0.2 * w(t, 3.0), 0.2 * w(t + 1.0)))
    a.add("spine_low", "rot", lambda t: (0, 2.5 * w(t - 0.4), -1.2 * w(t)))
    a.add("arm_r", "rot", lambda t: (2.5 * w(t, 3.0), 0, 1.5 * w(t)))
    a.add("arm_l", "rot", lambda t: (2.5 * w(t + 0.7, 3.0), 0, 1.5 * w(t)))
    a.add(["forearm_r", "forearm_l"], "rot", lambda t: (2 * w(t - 0.4, 3.0), 0, 0))
    # the head: slow search, then tics
    K(a, "neck_1", "rot", {0: (0, 0, 0), 1.0: ((3, 9, 0), "inout"), 2.6: ((-2, -6, 0), "inout"),
                           4.2: ((1, 12, 0), "inout"), 5.4: ((0, 2, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "head", "rot", {0: (0, 0, 0), 1.25: (4, 6, 0),
                         1.31: ((6, 10, 28), "linear"),                  # snap: the skull cocks sideways
                         1.75: ((6, 10, 24), "linear"), 1.83: ((2, 4, -6), "linear"),
                         2.1: ((0, 0, 0), "inout"),
                         3.9: ((0, -4, 0), "inout"), 3.95: ((-6, -18, 6), "linear"),     # jerk at a sound
                         4.6: ((-3, -12, 4), "inout"), 5.2: ((0, 0, 0), "inout"), L: (0, 0, 0)})
    K(a, "neck_2", "rot", {0: (0, 0, 0), 1.31: (0, 0, 0), 1.36: ((-4, 0, 6), "linear"), 1.9: ((0, 0, 0), "inout"),
                           L: (0, 0, 0)})
    # jaw: hangs a little open, chatters twice
    K(a, "jaw", "rot", {0: (-4, 0, 0), 2.9: ((-6, 0, 0), "inout"), 3.0: ((-14, 0, 0), "linear"),
                        3.06: ((-1, 0, 0), "linear"), 3.14: ((-12, 0, 0), "linear"), 3.2: ((-1, 0, 0), "linear"),
                        3.3: ((-16, 0, 0), "linear"), 3.38: ((-2, 0, 0), "linear"), 4.0: ((-5, 0, 0), "inout"),
                        5.0: ((-8, 0, 2), "inout"), L: ((-4, 0, 0), "inout")})
    # the right arm twitches up and drops; fingers ripple on one hand, then the other
    K(a, "forearm_r", "rot", {0: (0, 0, 0), 4.75: (0, 0, 0), 4.8: ((14, 0, 0), "linear"), 4.86: ((6, 0, 0), "linear"),
                              5.3: ((0, 0, 0), "inout"), L: (0, 0, 0)})
    K(a, "hand_r", "rot", {0: (0, 0, 0), 4.78: (0, 0, 0), 4.83: ((-14, 0, 6), "linear"), 5.4: ((0, 0, 0), "inout"),
                           L: (0, 0, 0)})
    curl(a, "r", {0: (0, 0), 2.2: (0, 0), 2.35: ((-18, 0.6), "linear"), 2.5: ((25, 0), "linear"),
                  2.7: ((-6, 0.3), "inout"), 3.0: ((0, 0), "inout"), L: (0, 0)}, stagger=0.07)
    curl(a, "l", {0: (0, 0), 5.0: (0, 0), 5.12: ((22, 0), "linear"), 5.25: ((-14, 0.5), "linear"),
                  5.5: ((0, 0), "inout"), L: (0, 0)}, stagger=0.06)
    K(a, "ear_r", "rot", {0: (0, 0, 0), 0.7: (0, 0, 0), 0.74: ((0, 0, -25), "linear"), 0.95: ((0, 0, 0), "out"),
                          L: (0, 0, 0)})
    K(a, "ear_l", "rot", {0: (0, 0, 0), 3.96: (0, 0, 0), 4.0: ((-10, 0, 25), "linear"), 4.3: ((0, 0, 0), "out"),
                          L: (0, 0, 0)})
    secondary(a)
    plant(a, {"r": still, "l": still})


def walk(m):
    """Stalking digitigrade walk: long stance (62%), feet planted by IK while they slide back, high
    knee in the swing with the toes pointed down; the hips bob and roll over the stance leg, the
    trunk counter-twists, arms swing late and loose, the head stays level on the prey."""
    L = 1.6
    a = m.anim("walk", L, loop=True)
    S, H, ST = 7.0, 2.6, 0.62
    breathe(a, 1.6, 0.6)

    def foot(ph):
        def fn(t):
            u = ((t / L) + ph) % 1.0
            if u < ST:                                   # stance: slide back under the body
                z = -S / 2 + S * (u / ST)
                return (0.0, 0.0, z), 0.0
            v = (u - ST) / (1 - ST)                      # swing: lift, toes down, reach forward
            e = v * v * (3 - 2 * v)
            return (0.0, H * math.sin(math.pi * v) ** 0.8, S / 2 - S * e), -28 * math.sin(math.pi * v)
        return fn

    w = lambda t, k=1, p=0.0: math.sin(TAU * (k * t / L) + p)
    # right foot contact at t=0, left at L/2. Hips lowest just after each contact.
    a.add("hips", "pos", lambda t: (0.5 * w(t, 1, math.pi / 2), -0.5 + 0.45 * math.cos(TAU * 2 * t / L - 0.9), 0))
    a.add("spine_low", "rot", lambda t: (0, -5 * w(t, 1, math.pi / 2), 2.5 * w(t, 1, math.pi / 2)))
    a.add("chest", "rot", lambda t: (-1.5 * math.cos(TAU * 2 * t / L - 1.3), 0, 0))
    # head counters the bob and the twist: the eyes stay on the target
    a.add("neck_1", "rot", lambda t: (1.5 * math.cos(TAU * 2 * t / L - 1.0), 4 * w(t, 1, math.pi / 2), 0))
    a.add("head", "rot", lambda t: (1.2 * math.cos(TAU * 2 * t / L - 0.6), 1.5 * w(t, 1, math.pi / 2 - 0.4), 0))
    # arms swing opposite the legs, the forearm and the fingers trail
    for s, ph in (("r", math.pi), ("l", 0.0)):
        a.add(f"arm_{s}", "rot", lambda t, ph=ph: (12 * w(t, 1, ph + math.pi / 2), 0, 0))
        a.add(f"forearm_{s}", "rot", lambda t, ph=ph: (8 + 8 * w(t, 1, ph + math.pi / 2 - 0.9), 0, 0))
        a.add(f"hand_{s}", "rot", lambda t, ph=ph: (6 * w(t, 1, ph + math.pi / 2 - 1.5), 0, 0))
        a.add([f"{f}_{s}{j}" for f in FINGERS for j in (1, 2, 3)], "rot",
              lambda t, ph=ph: (5 + 6 * w(t, 1, ph + math.pi / 2 - 2.0), 0, 0))
    a.add("jaw", "rot", lambda t: (-3 - 1.5 * math.cos(TAU * 2 * t / L), 0, 0))
    secondary(a, 1.2)
    plant(a, {"r": foot(0.0), "l": foot(0.5)})


def gaze(a, gain=0.75, lag=0.08, yaw=0.8):
    """The head keeps its eyes on the target: it counters the trunk's pitch and twist, arriving a little
    late (lag), so the skull trails the body instead of being welded to it."""
    trunk = [a.track(b, "rotation") for b in ("pelvis", "spine_low", "spine_mid", "chest")]   # created now, not mid-bake

    def fn(t):
        tt = max(0.0, t - lag)
        px = sum(tr.value(tt)[0] for tr in trunk)
        return (-gain * px, -yaw * trunk[1].value(tt)[1], 0)
    a.add("head", "rot", fn)


def envelope(t0, t1, t2, t3):
    """0 before t0, up to 1 by t1, 1 until t2, down to 0 by t3."""
    return lambda t: smoothstep(t0, t1, t) * (1 - smoothstep(t2, t3, t))


def claw(m, name, s, L, hit):
    """One overhead rake. The weight rocks onto the far leg while the hip coils back with the striking
    shoulder; the hip fires first, the trunk whips after it, the arm last, and the near foot plants a
    short step on the impact. The free arm swings the other way as counterweight; the head lags."""
    a = m.anim(name, L)
    o = "l" if s == "r" else "r"
    sg = SIDE[s]
    A = hit - 0.28                      # top of the wind-up
    breathe(a, 2.2, 0.5)
    K(a, "hips", "pos", {0: (0, 0, 0), A: ((-0.9, -1.0, 0.8), "windup"), hit: ((0.5, -1.7, -1.2), "hit"),
                         hit + 0.3: ((0.3, -1.1, -0.7), "out"), L: ((0, 0, 0), "inout")}, s)
    K(a, "pelvis", "rot", {0: (0, 0, 0), A - 0.04: ((0, -8, 2), "windup"), hit - 0.07: ((0, 10, -2), "snap"),
                           hit + 0.3: ((0, 5, 0), "out"), L: ((0, 0, 0), "inout")}, s)
    K(a, "spine_low", "rot", {0: (0, 0, 0), A: ((4, -16, 4), "windup"), hit: ((-6, 20, -5), "hit"),
                              hit + 0.32: ((-3, 12, -2), "out"), L: ((0, 0, 0), "inout")}, s)
    K(a, "chest", "rot", {0: (0, 0, 0), A: ((7, 0, 0), "windup"), hit + 0.02: ((-12, 0, 0), "hit"),
                          hit + 0.35: ((-5, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "neck_1", "rot", {0: (0, 0, 0), A: ((6, 0, 0), "windup"), hit + 0.04: ((-10, 0, 0), "hit"),
                           L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), A: ((-14, 0, 0), "windup"), hit: ((-30, 0, 2), "hit"),
                        hit + 0.12: ((-6, 0, 0), "linear"), hit + 0.2: ((-12, 0, 0), "linear"), L: ((0, 0, 0), "inout")})
    # striking arm: raised out to the side, elbow cocked, then down and across in front
    # (poses solved with FK: wind-up hand above and outside the shoulder; impact out to the side and
    # below the skull; follow-through across under the snout, in front of the chest)
    K(a, "arm_S", "rot", {0: (0, 0, 0), A: ((0, -115, -15), "windup"), hit: ((36, -20, 27), "hit"),
                          hit + 0.18: ((16, 5, -22), "out"), hit + 0.5: ((10, 0, -6), "inout"),
                          L: ((0, 0, 0), "inout")}, s)
    K(a, "forearm_S", "rot", {0: (0, 0, 0), A: ((75, 0, 0), "windup"), hit - 0.06: ((10, 0, 0), "snap"),
                              hit + 0.2: ((35, 0, 0), "out"), L: ((0, 0, 0), "inout")}, s)
    K(a, "hand_S", "rot", {0: (0, 0, 0), A: ((-30, 0, 0), "windup"), hit: ((18, 0, 0), "hit"),
                           L: ((0, 0, 0), "inout")}, s)
    curl(a, s, {0: (0, 0), A: ((-22, 1.0), "windup"), hit: ((-8, 0.6), "hit"), hit + 0.2: ((55, 0), "out"),
                hit + 0.55: ((20, 0), "inout"), L: ((0, 0), "inout")}, stagger=0.035)
    # free arm: counterweight, forward on the wind-up, flung back on the strike
    K(a, "arm_S", "rot", {0: (0, 0, 0), A: ((18, 0, 4), "windup"), hit + 0.04: ((-39, -12, 1), "hit"),
                          hit + 0.4: ((-12, -4, 0), "out"), L: ((0, 0, 0), "inout")}, o)
    K(a, "forearm_S", "rot", {0: (0, 0, 0), A: ((25, 0, 0), "windup"), hit + 0.1: ((40, 0, 0), "out"),
                              L: ((0, 0, 0), "inout")}, o)
    curl(a, o, {0: (0, 0), hit: ((30, 0), "out"), L: ((0, 0), "inout")}, stagger=0.03)
    gaze(a, 0.7, 0.1)
    secondary(a)
    plant(a, {s: path([(A - 0.06, hit, (0.6 * sg, -3.0), 1.6), (hit + 0.35, L - 0.08, (-0.6 * sg, 3.0), 1.0)]),
              o: still})


def double_rake(m):
    """Right rake, the trunk winds straight back the other way, left rake; each strike advances a foot.
    The second hit is the heavier one (more twist, more crouch)."""
    L, h1, h2 = T["double_rake"]
    a = m.anim("double_rake", L)
    A1, A2 = h1 - 0.25, h2 - 0.25
    breathe(a, 2.0, 0.5)
    K(a, "hips", "pos", {0: (0, 0, 0), A1: ((-0.8, -1.0, 0.6), "windup"), h1: ((0.6, -1.5, -1.0), "hit"),
                         A2: ((0.9, -1.4, -0.4), "windup"), h2: ((-0.7, -2.2, -1.6), "hit"),
                         h2 + 0.35: ((-0.4, -1.4, -1.0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "pelvis", "rot", {0: (0, 0, 0), A1 - 0.04: ((0, -8, 0), "windup"), h1 - 0.07: ((0, 9, 0), "snap"),
                           A2 - 0.04: ((0, 8, 0), "windup"), h2 - 0.07: ((0, -7, 0), "snap"),
                           h2 + 0.4: ((0, -3, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "spine_low", "rot", {0: (0, 0, 0), A1: ((4, -16, 4), "windup"), h1: ((-5, 18, -4), "hit"),
                              A2: ((5, 16, -5), "windup"), h2: ((-8, -16, 6), "hit"),
                              h2 + 0.35: ((-4, -9, 3), "out"), L: ((0, 0, 0), "inout")})
    K(a, "chest", "rot", {0: (0, 0, 0), A1: ((6, 0, 0), "windup"), h1: ((-10, 0, 0), "hit"),
                          A2: ((8, 0, 0), "windup"), h2: ((-15, 0, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), A1: ((-12, 0, 0), "windup"), h1: ((-26, 0, 0), "hit"),
                        A2: ((-10, 0, 0), "inout"), h2: ((-34, 0, -3), "hit"), h2 + 0.15: ((-4, 0, 0), "linear"),
                        L: ((0, 0, 0), "inout")})
    # right arm strikes first, then becomes the counterweight; the left arm's counter swing is its wind-up
    K(a, "arm_r", "rot", {0: (0, 0, 0), A1: ((0, -115, -15), "windup"), h1: ((36, -20, 27), "hit"),
                          h1 + 0.15: ((16, 5, -22), "out"), A2: ((14, 0, -6), "inout"), h2 + 0.04: ((-39, -12, 1), "hit"),
                          h2 + 0.4: ((-12, -4, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "forearm_r", "rot", {0: (0, 0, 0), A1: ((75, 0, 0), "windup"), h1 - 0.06: ((10, 0, 0), "snap"),
                              h1 + 0.2: ((35, 0, 0), "out"), h2 + 0.1: ((40, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "hand_r", "rot", {0: (0, 0, 0), A1: ((-30, 0, 0), "windup"), h1: ((18, 0, 0), "hit"),
                           h1 + 0.4: ((0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "arm_S", "rot", {0: (0, 0, 0), A1: ((18, 0, 4), "windup"), h1 + 0.04: ((-39, -12, 1), "hit"),
                          A2: ((0, -115, -15), "windup"), h2: ((36, -20, 27), "hit"), h2 + 0.15: ((16, 5, -22), "out"),
                          h2 + 0.5: ((10, 0, -6), "inout"), L: ((0, 0, 0), "inout")}, "l")
    K(a, "forearm_l", "rot", {0: (0, 0, 0), h1 + 0.1: ((40, 0, 0), "out"), A2: ((80, 0, 0), "windup"),
                              h2 - 0.06: ((8, 0, 0), "snap"), h2 + 0.2: ((35, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "hand_l", "rot", {0: (0, 0, 0), A2: ((-30, 0, 0), "windup"), h2: ((20, 0, 0), "hit"),
                           L: ((0, 0, 0), "inout")})
    curl(a, "r", {0: (0, 0), A1: ((-22, 1.0), "windup"), h1: ((-8, 0.6), "hit"), h1 + 0.2: ((55, 0), "out"),
                  h2: ((25, 0), "inout"), L: ((0, 0), "inout")}, stagger=0.035)
    curl(a, "l", {0: (0, 0), h1: ((25, 0), "out"), A2: ((-24, 1.0), "windup"), h2: ((-8, 0.6), "hit"),
                  h2 + 0.2: ((60, 0), "out"), L: ((0, 0), "inout")}, stagger=0.035)
    gaze(a, 0.7, 0.1)
    secondary(a, 1.2)
    plant(a, {"r": path([(A1 - 0.05, h1, (0.5, -3.0), 1.6), (h2 + 0.25, h2 + 0.55, (-0.5, 3.0), 1.0)]),
              "l": path([(A2 - 0.05, h2, (-0.5, -3.0), 1.6), (h2 + 0.55, L - 0.08, (0.5, 3.0), 1.0)])})


def bite(m):
    """The neck coils back and up, the jaw unhinges past what a jaw should do (it drops and slides on its
    hinge), the head darts in while the hands close around the prey, the jaw slams shut and the skull
    worries the bite side to side before letting go."""
    L, lunge, hit = T["bite"]
    a = m.anim("bite", L)
    A = lunge - 0.1
    breathe(a, 1.6, 0.6)
    K(a, "hips", "pos", {0: (0, 0, 0), A: ((0, -1.6, 1.4), "windup"), hit - 0.03: ((0, -1.0, -2.0), "hit"),
                         hit + 0.3: ((0, -0.9, -1.2), "out"), L: ((0, 0, 0), "inout")})
    K(a, "spine_mid", "rot", {0: (0, 0, 0), A: ((5, 0, 0), "windup"), hit: ((-7, 0, 0), "hit"),
                              L: ((0, 0, 0), "inout")})
    K(a, "chest", "rot", {0: (0, 0, 0), A: ((8, 0, 0), "windup"), hit: ((-10, 0, 0), "hit"),
                          hit + 0.3: ((-4, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "neck_1", "rot", {0: (0, 0, 0), A: ((20, 0, 0), "windup"), hit - 0.04: ((-18, 0, 0), "snap"),
                           hit + 0.2: ((-12, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "neck_2", "rot", {0: (0, 0, 0), A: ((12, 0, 0), "windup"), hit - 0.02: ((-8, 0, 0), "snap"),
                           L: ((0, 0, 0), "inout")})
    K(a, "head", "rot", {0: (0, 0, 0), A: ((-6, 0, 0), "windup"), hit - 0.06: ((14, 0, 0), "snap"),
                         hit: ((4, 0, 0), "linear"),
                         hit + 0.06: ((4, 12, 6), "linear"), hit + 0.14: ((2, -12, -6), "linear"),
                         hit + 0.22: ((2, 8, 4), "linear"), hit + 0.3: ((0, -4, -2), "linear"),
                         hit + 0.45: ((0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), A: ((-24, 0, 0), "windup"), hit - 0.07: ((-58, 0, 4), "out"),
                        hit: ((-2, 0, 0), "linear"), hit + 0.12: ((-10, 0, 0), "inout"),
                        hit + 0.18: ((-2, 0, 0), "linear"), hit + 0.3: ((-12, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "pos", {0: (0, 0, 0), A: ((0, -0.3, 0), "windup"), hit - 0.07: ((0, -1.2, 0.5), "out"),
                        hit: ((0, 0, 0), "linear"), L: (0, 0, 0)})
    for s in SIDE:
        K(a, "arm_S", "rot", {0: (0, 0, 0), A: ((-10, -14, 16), "windup"), hit: ((33, -13, 17), "hit"),
                              hit + 0.4: ((28, -10, 14), "inout"), L: ((0, 0, 0), "inout")}, s)
        K(a, "forearm_S", "rot", {0: (0, 0, 0), A: ((30, 0, 0), "windup"), hit: ((38, 0, 0), "hit"),
                                  L: ((0, 0, 0), "inout")}, s)
        curl(a, s, {0: (0, 0), A: ((-22, 1.0), "windup"), hit + 0.02: ((55, 0), "hit"),
                    hit + 0.4: ((45, 0), "inout"), L: ((0, 0), "inout")}, stagger=0.03)
    rib_keys(a, {0: 0, A: (10, "windup"), hit: (-6, "hit"), L: (0, "inout")})
    secondary(a, 1.2)
    plant(a, {"r": path([(A, hit, (0.3, -3.0), 1.4), (hit + 0.4, L - 0.06, (-0.3, 3.0), 1.0)]), "l": still})


def gore(m):
    """The stag's charge on the spot: the skull drops until the antlers point at the prey, the right foot
    paws the ground twice, the head shakes, then the whole spine uncoils upward and the rack tosses."""
    L, scrape, hit = T["gore"]
    a = m.anim("gore", L)
    D = 0.42
    breathe(a, 1.8, 0.5)
    K(a, "hips", "pos", {0: (0, 0, 0), D: ((0, -3.0, 1.6), "windup"), scrape: ((0, -3.2, 1.2), "inout"),
                         hit: ((0, 0.6, -1.6), "hit"), hit + 0.3: ((0, -0.2, -0.8), "out"), L: ((0, 0, 0), "inout")})
    K(a, "spine_mid", "rot", {0: (0, 0, 0), D: ((-8, 0, 0), "windup"), scrape: ((-9, 0, 0), "inout"),
                              hit: ((10, 0, 0), "hit"), hit + 0.35: ((2, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "chest", "rot", {0: (0, 0, 0), D: ((-10, 0, 0), "windup"), scrape: ((-12, 0, 0), "inout"),
                          hit: ((14, 0, 0), "hit"), hit + 0.35: ((3, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "neck_1", "rot", {0: (0, 0, 0), D: ((-14, 0, 0), "windup"), scrape: ((-16, 0, 0), "inout"),
                           hit: ((26, 0, 0), "hit"), hit + 0.2: ((30, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "neck_2", "rot", {0: (0, 0, 0), D: ((-6, 0, 0), "windup"), hit: ((10, 0, 0), "hit"),
                           L: ((0, 0, 0), "inout")})
    K(a, "head", "rot", {0: (0, 0, 0), D: ((-24, 0, 0), "windup"),
                         D + 0.08: ((-24, 9, 4), "linear"), D + 0.16: ((-25, -9, -4), "linear"),
                         D + 0.24: ((-26, 6, 2), "linear"), scrape: ((-28, 0, 0), "inout"),
                         hit: ((30, 0, 0), "hit"), hit + 0.18: ((38, 0, 0), "out"),
                         hit + 0.5: ((8, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), D: ((-6, 0, 0), "windup"), hit: ((-28, 0, 0), "hit"),
                        hit + 0.4: ((-6, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    for s in SIDE:
        K(a, "arm_S", "rot", {0: (0, 0, 0), D: ((-23, -12, 36), "windup"), scrape: ((-20, -12, 38), "inout"),
                              hit: ((-62, -20, 50), "hit"), hit + 0.4: ((-20, -8, 18), "out"), L: ((0, 0, 0), "inout")}, s)
        K(a, "forearm_S", "rot", {0: (0, 0, 0), D: ((28, 0, 0), "windup"), hit: ((12, 0, 0), "hit"),
                                  hit + 0.3: ((30, 0, 0), "out"), L: ((0, 0, 0), "inout")}, s)
        curl(a, s, {0: (0, 0), D: ((10, 0.4), "windup"), hit: ((-24, 1.0), "hit"), hit + 0.4: ((20, 0), "out"),
                    L: ((0, 0), "inout")}, stagger=0.03)
    rib_keys(a, {0: 0, D: (-4, "windup"), hit: (14, "hit"), hit + 0.5: (3, "inout"), L: (0, "inout")})
    secondary(a, 1.4)
    paw = path([(D, D + 0.08, (0.0, -1.6), 1.6), (D + 0.08, D + 0.14, (0.0, 1.6), 0.4),
                (D + 0.14, D + 0.22, (0.0, -1.6), 1.6), (D + 0.22, scrape + 0.02, (0.0, 1.6), 0.4)])
    plant(a, {"r": paw, "l": still})


def pounce(m):
    """Crouch with the arms swept back, spring (the legs extend and leave the ground), reach with both arms
    wide and the jaw open, tuck the legs in the air, land claws first and absorb into a deep crouch."""
    L, lunge, land = T["pounce"]
    a = m.anim("pounce", L)
    C = lunge - 0.06
    breathe(a, 1.4, 0.6)
    K(a, "hips", "pos", {0: (0, 0, 0), C: ((0, -5.0, 2.0), "windup"), lunge + 0.08: ((0, 1.5, -1.5), "snap"),
                         land: ((0, -4.0, -0.5), "hit"), land + 0.4: ((0, -3.0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "root", "pos", {0: (0, 0, 0), lunge: (0, 0, 0), (lunge + land) / 2 - 0.05: ((0, 3.0, 0), "out"),
                         land - 0.1: ((0, 0, 0), "in"), L: (0, 0, 0)})
    K(a, "spine_low", "rot", {0: (0, 0, 0), C: ((-6, 0, 0), "windup"), lunge + 0.1: ((6, 0, 0), "snap"),
                              land: ((-8, 0, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "spine_mid", "rot", {0: (0, 0, 0), C: ((-6, 0, 0), "windup"), lunge + 0.1: ((4, 0, 0), "snap"),
                              land: ((-6, 0, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "chest", "rot", {0: (0, 0, 0), C: ((-8, 0, 0), "windup"), lunge + 0.1: ((6, 0, 0), "snap"),
                          land + 0.04: ((-14, 0, 0), "hit"), land + 0.5: ((-8, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "neck_1", "rot", {0: (0, 0, 0), C: ((-8, 0, 0), "windup"), lunge + 0.1: ((4, 0, 0), "snap"),
                           land + 0.06: ((-8, 0, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), C: ((-10, 0, 0), "windup"), lunge + 0.12: ((-48, 0, 0), "out"),
                        land: ((-30, 0, 0), "inout"), land + 0.06: ((-2, 0, 0), "linear"),
                        land + 0.5: ((-10, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    for s in SIDE:
        K(a, "arm_S", "rot", {0: (0, 0, 0), C: ((-39, -12, 1), "windup"), lunge + 0.14: ((69, -59, 24), "snap"),
                              land - 0.12: ((60, -45, 40), "inout"), land: ((33, -20, 70), "hit"),
                              land + 0.4: ((26, -16, 56), "out"), L: ((0, 0, 0), "inout")}, s)
        K(a, "forearm_S", "rot", {0: (0, 0, 0), C: ((30, 0, 0), "windup"), lunge + 0.14: ((8, 0, 0), "snap"),
                                  land: ((2, 0, 0), "hit"), land + 0.4: ((14, 0, 0), "out"), L: ((0, 0, 0), "inout")}, s)
        K(a, "hand_S", "rot", {0: (0, 0, 0), lunge + 0.14: ((-20, 0, 0), "snap"), land: ((24, 0, 0), "hit"),
                               L: ((0, 0, 0), "inout")}, s)
        curl(a, s, {0: (0, 0), C: ((20, 0), "windup"), lunge + 0.14: ((-26, 1.0), "snap"),
                    land: ((-10, 0.8), "inout"), land + 0.08: ((48, 0.2), "hit"), L: ((0, 0), "inout")},
             stagger=0.025)
        # legs: push off (extend), tuck in the air, reach for the ground; plant blends out around this
        K(a, "thigh_S", "rot", {0: (0, 0, 0), lunge: (0, 0, 0), lunge + 0.08: ((-18, 0, 0), "snap"),
                                lunge + 0.3: ((34, 0, 0), "out"), land - 0.14: ((26, 0, 0), "inout"),
                                land: (0, 0, 0)}, s)
        K(a, "shin_S", "rot", {0: (0, 0, 0), lunge: (0, 0, 0), lunge + 0.08: ((16, 0, 0), "snap"),
                               lunge + 0.3: ((-14, 0, 0), "out"), land: (0, 0, 0)}, s)
        K(a, "hock_S", "rot", {0: (0, 0, 0), lunge: (0, 0, 0), lunge + 0.08: ((-14, 0, 0), "snap"),
                               lunge + 0.3: ((20, 0, 0), "out"), land: (0, 0, 0)}, s)
        K(a, "foot_S", "rot", {0: (0, 0, 0), lunge: (0, 0, 0), lunge + 0.08: ((30, 0, 0), "snap"),
                               lunge + 0.3: ((24, 0, 0), "out"), land - 0.14: ((12, 0, 0), "inout"),
                               land: (0, 0, 0)}, s)
    rib_keys(a, {0: 0, C: (-6, "windup"), lunge + 0.14: (14, "snap"), land: (-4, "hit"), L: (0, "inout")})
    gaze(a, 0.7, 0.06)
    secondary(a, 1.4)

    def air(t):
        # off the ground after the push; for the landing the IK takes the foot again while it is still
        # high and lowers it to its mark (blending joint angles straight to the planted pose would swing
        # the toes through the ground)
        if t < lunge + 0.15:
            return (0.0, 0.0, 0.0), 0.0, 1 - smoothstep(lunge - 0.02, lunge + 0.06, t)
        d = smoothstep(land - 0.24, land, t)
        return (0.0, 4.0 * (1 - d), -1.5 * (1 - d)), 0.0, smoothstep(land - 0.38, land - 0.24, t)
    plant(a, {"r": air, "l": air})


def rake_ground(m):
    """Rears up with both arms over the head (the hunger rises), holds, trembling, then collapses forward
    and drives every claw into the ground, dragging them back through it before it straightens."""
    L, hit = T["rake_ground"]
    a = m.anim("rake_ground", L)
    U, H = 0.75, hit - 0.12              # reared, end of the hold
    breathe(a, 2.0, 0.5)
    shake = envelope(U, U + 0.1, H - 0.05, H)
    a.add(["arm_r", "arm_l"], "rot", lambda t: (2.0 * shake(t) * math.sin(TAU * 13 * t), 0, 0))
    a.add("head", "rot", lambda t: (0, 2.0 * shake(t) * math.sin(TAU * 11 * t + 1), 0))
    K(a, "hips", "pos", {0: (0, 0, 0), U: ((0, 1.2, 1.2), "windup"), H: ((0, 1.4, 1.4), "inout"),
                         hit: ((0, -3.0, -1.2), "hit"), hit + 0.55: ((0, -2.6, -0.4), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "spine_low", "rot", {0: (0, 0, 0), U: ((10, 0, 0), "windup"), H: ((11, 0, 0), "inout"),
                              hit: ((-6, 0, 0), "hit"), hit + 0.55: ((-4, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "spine_mid", "rot", {0: (0, 0, 0), U: ((14, 0, 0), "windup"), H: ((15, 0, 0), "inout"),
                              hit: ((-10, 0, 0), "hit"), hit + 0.55: ((-8, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "chest", "rot", {0: (0, 0, 0), U: ((18, 0, 0), "windup"), H: ((20, 0, 0), "inout"),
                          hit + 0.03: ((-14, 0, 0), "hit"), hit + 0.55: ((-10, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "neck_1", "rot", {0: (0, 0, 0), U: ((10, 0, 0), "windup"), hit + 0.06: ((-6, 0, 0), "hit"),
                           L: ((0, 0, 0), "inout")})
    K(a, "head", "rot", {0: (0, 0, 0), U: ((6, 0, 0), "windup"), H: ((8, 0, 0), "inout"),
                         hit + 0.1: ((26, 0, 0), "hit"), hit + 0.6: ((30, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), U: ((-30, 0, 0), "windup"), H: ((-38, 0, 0), "inout"),
                        hit: ((-6, 0, 0), "hit"), hit + 0.6: ((-22, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    for s in SIDE:
        K(a, "arm_S", "rot", {0: (0, 0, 0), U: ((65, -105, 21), "windup"), H: ((70, -108, 21), "inout"),
                              hit: ((35, -20, 69), "hit"), hit + 0.55: ((12, -13, -16), "inout"), L: ((0, 0, 0), "inout")}, s)
        K(a, "forearm_S", "rot", {0: (0, 0, 0), U: ((40, 0, 0), "windup"), H: ((46, 0, 0), "inout"),
                                  hit: ((0, 0, 0), "hit"), hit + 0.55: ((30, 0, 0), "inout"), L: ((0, 0, 0), "inout")}, s)
        K(a, "hand_S", "rot", {0: (0, 0, 0), U: ((-24, 0, 0), "windup"), hit: ((30, 0, 0), "hit"),
                               hit + 0.55: ((10, 0, 0), "inout"), L: ((0, 0, 0), "inout")}, s)
        curl(a, s, {0: (0, 0), U: ((-24, 1.0), "windup"), hit: ((-12, 0.8), "hit"), hit + 0.55: ((62, 0.1), "inout"),
                    L: ((0, 0), "inout")}, stagger=0.04)
    rib_keys(a, {0: 0, U: (12, "windup"), hit: (-6, "hit"), L: (0, "inout")})
    secondary(a, 1.3)
    plant(a, {"l": path([(H - 0.1, hit, (0.0, -3.0), 1.6), (hit + 0.75, L - 0.1, (0.0, 3.0), 1.0)]), "r": still})


def howl(m):
    """Gathers itself (bowed head, ribs pulled in, fists curled), breathes in, and releases: the spine
    straightens, the skull goes to the sky, the jaw drops off its hinge, the ribs flare open like fingers
    and the arms spread wide; it holds the howl, shaking, then sags back down."""
    L, rel = T["howl"]
    a = m.anim("howl", L)
    G, I = 0.6, rel - 0.12               # gathered, top of the in-breath
    E = rel + 1.05                       # end of the held howl
    shake = envelope(rel + 0.1, rel + 0.25, E - 0.2, E + 0.1)
    a.add("head", "rot", lambda t: (1.5 * shake(t) * math.sin(TAU * 9 * t), 2.5 * shake(t) * math.sin(TAU * 11 * t), 0))
    a.add("jaw", "rot", lambda t: (3.0 * shake(t) * math.sin(TAU * 14 * t), 0, 0))
    a.add("chest", "rot", lambda t: (0.8 * shake(t) * math.sin(TAU * 7 * t), 0, 0))
    a.add(["arm_r", "arm_l"], "rot", lambda t: (0, 0, 1.5 * shake(t) * math.sin(TAU * 12 * t)))
    K(a, "hips", "pos", {0: (0, 0, 0), G: ((0, -2.0, 1.0), "windup"), I: ((0, -1.2, 0.8), "inout"),
                         rel: ((0, 1.0, 0), "hit"), E: ((0, 0.8, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "spine_low", "rot", {0: (0, 0, 0), G: ((-4, 0, 0), "windup"), rel: ((8, 0, 0), "hit"), E: ((7, 0, 0), "inout"),
                              L: ((0, 0, 0), "inout")})
    K(a, "spine_mid", "rot", {0: (0, 0, 0), G: ((-8, 0, 0), "windup"), I: ((-4, 0, 0), "inout"),
                              rel: ((14, 0, 0), "hit"), E: ((12, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "chest", "rot", {0: (0, 0, 0), G: ((-10, 0, 0), "windup"), I: ((-3, 0, 0), "inout"),
                          rel: ((20, 0, 0), "hit"), E: ((18, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "neck_1", "rot", {0: (0, 0, 0), G: ((-14, 0, 0), "windup"), rel + 0.05: ((24, 0, 0), "hit"),
                           E: ((22, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "neck_2", "rot", {0: (0, 0, 0), G: ((-6, 0, 0), "windup"), rel + 0.08: ((12, 0, 0), "hit"),
                           E: ((10, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "head", "rot", {0: (0, 0, 0), G: ((-12, 0, 0), "windup"), I: ((-6, 0, 0), "inout"),
                         rel + 0.1: ((34, 0, 0), "hit"), E: ((30, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), G: ((0, 0, 0), "windup"), I: ((-8, 0, 0), "inout"),
                        rel + 0.06: ((-56, 0, 3), "hit"), E: ((-50, 0, -2), "inout"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "pos", {0: (0, 0, 0), I: (0, 0, 0), rel + 0.06: ((0, -1.0, 0.4), "hit"), E: ((0, -0.8, 0.3), "inout"),
                        L: ((0, 0, 0), "inout")})
    for s in SIDE:
        K(a, "arm_S", "rot", {0: (0, 0, 0), G: ((12, 0, -6), "windup"), rel: ((-74, -22, 46), "hit"),
                              E: ((-68, -20, 42), "inout"), L: ((0, 0, 0), "inout")}, s)
        K(a, "forearm_S", "rot", {0: (0, 0, 0), G: ((42, 0, 0), "windup"), rel: ((14, 0, 0), "hit"),
                                  E: ((18, 0, 0), "inout"), L: ((0, 0, 0), "inout")}, s)
        K(a, "hand_S", "rot", {0: (0, 0, 0), G: ((14, 0, 0), "windup"), rel: ((-16, 0, 0), "hit"),
                               L: ((0, 0, 0), "inout")}, s)
        K(a, "scapula_S", "rot", {0: (0, 0, 0), G: ((0, 0, 6), "windup"), rel: ((0, 0, -10), "hit"),
                                  L: ((0, 0, 0), "inout")}, s)
        curl(a, s, {0: (0, 0), G: ((34, 0), "windup"), rel: ((-28, 1.0), "hit"), E: ((-20, 0.8), "inout"),
                    L: ((0, 0), "inout")}, stagger=0.05)
    rib_keys(a, {0: 0, G: (-8, "windup"), I: (10, "inout"), rel + 0.04: (30, "hit"), E: (26, "inout"),
                 L: (0, "inout")}, stagger=0.03)
    secondary(a, 1.3)
    plant(a, {"r": still, "l": still})


def hurt(m):
    """Flinch: the chest recoils up and twists away, the skull jerks, the jaw drops, the arms fly out."""
    L = T["hurt"]
    a = m.anim("hurt", L)
    h = 0.08
    K(a, "root", "pos", {0: (0, 0, 0), h: ((0, 0, 1.6), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "hips", "pos", {0: (0, 0, 0), h: ((0, -0.8, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "spine_mid", "rot", {0: (0, 0, 0), h: ((6, 0, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "chest", "rot", {0: (0, 0, 0), h: ((14, 7, 5), "hit"), 0.28: ((4, -3, -2), "out"), L: ((0, 0, 0), "inout")})
    K(a, "spine_low", "rot", {0: (0, 0, 0), h + 0.02: ((0, 10, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "neck_1", "rot", {0: (0, 0, 0), h: ((10, -6, 0), "hit"), L: ((0, 0, 0), "inout")})
    K(a, "head", "rot", {0: (0, 0, 0), h: ((16, -14, 12), "linear"), 0.14: ((10, -8, 8), "linear"),
                         0.3: ((-4, 4, 0), "out"), L: ((0, 0, 0), "inout")})
    K(a, "jaw", "rot", {0: (0, 0, 0), h: ((-38, 0, 4), "hit"), 0.3: ((-10, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    for s, z in (("r", 30), ("l", 40)):
        K(a, "arm_S", "rot", {0: (0, 0, 0), h: ((-20, -10, z), "hit"), 0.3: ((-6, -3, z * 0.3), "out"),
                              L: ((0, 0, 0), "inout")}, s)
        K(a, "forearm_S", "rot", {0: (0, 0, 0), h + 0.04: ((34, 0, 0), "hit"), L: ((0, 0, 0), "inout")}, s)
        curl(a, s, {0: (0, 0), h: ((-26, 1.0), "hit"), 0.3: ((20, 0.2), "out"), L: ((0, 0), "inout")}, stagger=0.02)
    rib_keys(a, {0: 0, h: (12, "hit"), L: (0, "inout")})
    secondary(a, 1.5)
    plant(a, {"r": still, "l": still})


# ==================================================================== JSON do mob

T = dict(claw_right=(1.35, 0.45), claw_left=(1.25, 0.40), double_rake=(2.0, 0.5, 1.1), bite=(1.25, 0.32, 0.45),
         gore=(1.85, 0.7, 0.85), pounce=(2.3, 0.42, 1.15), rake_ground=(2.8, 1.45), howl=(3.0, 1.35), hurt=0.65)

FROST = {"type": "minecraft:snowflake"}
SOUL = {"type": "minecraft:soul"}
SCULK = {"type": "minecraft:sculk_soul"}
ASH = {"type": "minecraft:white_ash"}
SWEEP = {"type": "minecraft:sweep_attack"}
CRIT = {"type": "minecraft:crit"}
GUST = {"type": "minecraft:gust"}
PLUME = {"type": "minecraft:dust_plume"}
LUME = {"type": "minecraft:dust", "color": [0.61, 0.89, 0.84], "scale": 1.1}
LUME_BIG = {"type": "minecraft:dust", "color": [0.31, 0.69, 0.70], "scale": 1.6}


def mob_json(m, name):
    DR, BI, GO, PO, RG, HO = (T[k] for k in ("double_rake", "bite", "gore", "pounce", "rake_ground", "howl"))
    # garras: o impacto sai na frente e no lado do braço que golpeia
    def claw_attack(anim, side, length, hit, weight):
        sg = 1 if side == "r" else -1
        return {
            "anim": anim, "weight": weight, "max_range": 1.5,
            "length_ticks": tick(length), "cooldown_ticks": 14, "turn_speed": 18,
            "sound": {"sound": "minecraft:entity.wolf.growl", "volume": 1.1, "pitch": 0.5,
                      "pitch_jitter": 0.08},
            "effects": [
                {"tick": tick(hit - 0.26), "particle": ASH, "count": 6,
                 "offset": [sg * 1.4, 2.4, 0.4], "spread": [0.25, 0.3, 0.25], "speed": 0.02},
                {"tick": tick(hit - 0.1), "particle": FROST, "count": 8,
                 "offset": [sg * 1.5, 2.2, 0.6], "spread": [0.3, 0.35, 0.3], "speed": 0.03},
            ],
            "hits": [{
                "tick": tick(hit), "damage": 1.0, "reach": 1.3, "arc": 160,
                "knockback": 0.4, "aoe": True,
                "sound": {"sound": "minecraft:entity.ravager.attack", "volume": 1.0, "pitch": 0.75,
                          "pitch_jitter": 0.1},
                "particles": [
                    {"particle": SWEEP, "count": 3, "offset": [sg * 0.5, 1.5, 1.5], "spread": [0.7, 0.4, 0.4]},
                    {"particle": FROST, "count": 14, "offset": [0, 1.4, 1.6], "spread": [0.8, 0.5, 0.5],
                     "speed": 0.08},
                    {"particle": LUME, "count": 6, "offset": [0, 1.5, 1.4], "spread": [0.6, 0.4, 0.4],
                     "speed": 0.04},
                ],
            }],
        }

    attacks = [
        claw_attack("claw_right", "r", *T["claw_right"], 3),
        claw_attack("claw_left", "l", *T["claw_left"], 3),
        {   # as duas garras em X: mais lento, dois impactos, recarga maior
            "anim": "double_rake", "weight": 2, "max_range": 1.6,
            "length_ticks": tick(DR[0]), "cooldown_ticks": 26, "turn_speed": 14,
            "sound": {"sound": "minecraft:entity.hoglin.angry", "volume": 1.1, "pitch": 0.6,
                      "pitch_jitter": 0.1},
            "effects": [{"tick": tick(DR[1] - 0.2), "particle": ASH, "count": 10, "offset": [0, 2.5, 0.3],
                         "spread": [0.9, 0.4, 0.4], "speed": 0.02},
                        {"tick": tick(DR[2] - 0.25), "particle": FROST, "count": 8, "offset": [0, 2.3, 0.5],
                         "spread": [0.9, 0.4, 0.4], "speed": 0.03}],
            "hits": [
                {"tick": tick(DR[1]), "damage": 0.8, "reach": 1.4, "arc": 200, "knockback": 0.25, "aoe": True,
                 "sound": {"sound": "minecraft:entity.ravager.attack", "volume": 0.9, "pitch": 0.85,
                           "pitch_jitter": 0.1},
                 "particles": [{"particle": SWEEP, "count": 2, "offset": [-0.6, 1.5, 1.4],
                                "spread": [0.8, 0.4, 0.4]},
                               {"particle": FROST, "count": 10, "offset": [0, 1.4, 1.5],
                                "spread": [0.9, 0.5, 0.5], "speed": 0.07}]},
                {"tick": tick(DR[2]), "damage": 1.1, "reach": 1.4, "arc": 200, "knockback": 0.6, "aoe": True,
                 "sound": {"sound": "minecraft:entity.ravager.attack", "volume": 1.1, "pitch": 0.65,
                           "pitch_jitter": 0.1},
                 "particles": [{"particle": SWEEP, "count": 2, "offset": [0.6, 1.5, 1.4],
                                "spread": [0.8, 0.4, 0.4]},
                               {"particle": CRIT, "count": 12, "offset": [0, 1.4, 1.6],
                                "spread": [0.7, 0.5, 0.5], "speed": 0.15},
                               {"particle": LUME, "count": 8, "offset": [0, 1.5, 1.5],
                                "spread": [0.7, 0.5, 0.5], "speed": 0.05}]},
            ],
        },
        {   # mordida: curta, rápida, com avanço e dano alto
            "anim": "bite", "weight": 2.5, "max_range": 1.7,
            "length_ticks": tick(BI[0]), "cooldown_ticks": 10, "turn_speed": 26,
            "lunges": [{"tick": tick(BI[1]), "forward": 0.34}],
            "effects": [{"tick": tick(BI[1] - 0.12), "particle": FROST, "count": 10, "anchor": "eye",
                         "offset": [0, -0.2, 0.9], "spread": [0.2, 0.2, 0.2], "speed": 0.04},
                        {"tick": tick(BI[1] + 0.06), "particle": SOUL, "count": 4, "anchor": "eye",
                         "offset": [0, -0.1, 1.1], "spread": [0.2, 0.2, 0.2], "speed": 0.01}],
            "hits": [{"tick": tick(BI[2]), "damage": 1.35, "reach": 1.0, "arc": 100, "knockback": 0.2,
                      "sound": {"sound": "minecraft:entity.ravager.attack", "volume": 1.2, "pitch": 0.55,
                                "pitch_jitter": 0.08},
                      "particles": [{"particle": CRIT, "count": 10, "anchor": "eye",
                                     "offset": [0, -0.2, 1.1], "spread": [0.3, 0.3, 0.3], "speed": 0.2},
                                    {"particle": LUME, "count": 6, "anchor": "eye",
                                     "offset": [0, -0.2, 1.0], "spread": [0.3, 0.3, 0.3], "speed": 0.05}]}],
        },
        {   # cabeçada de galhada: joga o alvo para o alto
            "anim": "gore", "weight": 1.5, "max_range": 1.4,
            "length_ticks": tick(GO[0]), "cooldown_ticks": 30, "turn_speed": 12,
            "sound": {"sound": "minecraft:entity.goat.ram_impact", "volume": 0.8, "pitch": 0.5,
                      "pitch_jitter": 0.1},
            "effects": [{"tick": tick(GO[1]), "particle": PLUME, "count": 8, "anchor": "ground",
                         "offset": [0, 0.1, 1.6], "spread": [0.5, 0.05, 0.5], "speed": 0.02},
                        {"tick": tick(GO[2] - 0.07), "particle": ASH, "count": 10, "anchor": "ground",
                         "offset": [0, 0.2, 1.8], "spread": [0.6, 0.1, 0.6], "speed": 0.03}],
            "hits": [{"tick": tick(GO[2]), "damage": 1.5, "reach": 1.2, "arc": 120, "knockback": 0.9,
                      "lift": 0.62, "aoe": True,
                      "sound": {"sound": "minecraft:block.bone_block.break", "volume": 1.2, "pitch": 0.6,
                                "pitch_jitter": 0.1},
                      "particles": [{"particle": CRIT, "count": 16, "offset": [0, 1.8, 1.4],
                                     "spread": [0.6, 0.6, 0.5], "speed": 0.25},
                                    {"particle": FROST, "count": 18, "offset": [0, 1.6, 1.3],
                                     "spread": [0.7, 0.8, 0.6], "speed": 0.1},
                                    {"particle": GUST, "count": 1, "offset": [0, 1.2, 1.6]}]}],
        },
        {   # salto da fome: fecha distância e cai em cima
            "anim": "pounce", "weight": 2.5, "min_range": 2.4, "max_range": 7.0,
            "length_ticks": tick(PO[0]), "cooldown_ticks": 44, "turn_speed": 18,
            "sound": {"sound": "minecraft:entity.hoglin.angry", "volume": 1.2, "pitch": 0.45,
                      "pitch_jitter": 0.06},
            "lunges": [{"tick": tick(PO[1]), "forward": 1.35, "up": 0.44, "aim": True}],
            "effects": [{"tick": tick(PO[1] - 0.12), "particle": FROST, "count": 12, "anchor": "ground",
                         "offset": [0, 0.1, 0], "spread": [0.6, 0.1, 0.6], "speed": 0.02},
                        {"tick": tick(PO[1] + 0.02), "particle": PLUME, "count": 10, "anchor": "ground",
                         "offset": [0, 0.1, 0], "spread": [0.7, 0.1, 0.7], "speed": 0.08},
                        {"tick": tick(PO[1] + 0.38), "particle": SCULK, "count": 6, "offset": [0, 1.4, 0],
                         "spread": [0.4, 0.4, 0.4], "speed": 0.02}],
            "hits": [{"tick": tick(PO[2]), "damage": 1.3, "reach": 1.8, "arc": 230, "lock_ticks": tick(PO[2]) - tick(PO[1]), "knockback": 0.7,
                      "lift": 0.18, "aoe": True,
                      "sound": {"sound": "minecraft:entity.generic.big_fall", "volume": 1.3, "pitch": 0.6},
                      "particles": [{"particle": PLUME, "count": 26, "anchor": "ground", "shape": "disc",
                                     "radius": 2.0, "offset": [0, 0.1, 0], "spread": [0.1, 0.2, 0.1],
                                     "speed": 0.1},
                                    {"particle": FROST, "count": 24, "anchor": "ground", "shape": "ring",
                                     "radius": 2.2, "offset": [0, 0.2, 0], "spread": [0.1, 0.3, 0.1],
                                     "speed": 0.12},
                                    {"particle": CRIT, "count": 12, "offset": [0, 0.8, 0.8],
                                     "spread": [0.8, 0.4, 0.8], "speed": 0.2}]}],
        },
    ]

    abilities = [
        {   # Debulhada: círculo telegrafado em tom de geada, garras no chão
            "type": "ground_slam", "anim": "rake_ground", "windup_ticks": tick(RG[1]), "anim_ticks": tick(RG[0]),
            "cooldown_seconds": 15, "radius": 4.5, "damage": 22, "knockback": 1.1, "trigger_range": 4.2,
            "edge_color": [0.61, 0.89, 0.84], "fill_color": [0.16, 0.44, 0.49],
            "sound": {"sound": "minecraft:entity.warden.angry", "volume": 1.1, "pitch": 0.7},
            "hit_sound": {"sound": "minecraft:block.glass.break", "volume": 1.4, "pitch": 0.5,
                          "pitch_jitter": 0.1},
            "hit_particles": [
                {"particle": FROST, "count": 40, "anchor": "ground", "shape": "disc", "radius": 4.2,
                 "offset": [0, 0.15, 0], "spread": [0.1, 0.4, 0.1], "speed": 0.15},
                {"particle": LUME_BIG, "count": 28, "anchor": "ground", "shape": "ring", "radius": 4.4,
                 "offset": [0, 0.2, 0], "spread": [0.05, 0.3, 0.05], "speed": 0.08},
                {"particle": PLUME, "count": 24, "anchor": "ground", "shape": "disc", "radius": 3.0,
                 "offset": [0, 0.1, 0], "spread": [0.1, 0.3, 0.1], "speed": 0.12},
                {"particle": SOUL, "count": 10, "anchor": "ground", "shape": "column", "radius": 1.6,
                 "offset": [0, 0.2, 1.4], "spread": [0.1, 2.4, 0.1], "speed": 0.02},
            ],
        },
        {   # Uivo da Fome: área com lentidão, fome e fraqueza
            "type": "frost_howl", "anim": "howl", "windup_ticks": tick(HO[1]), "anim_ticks": tick(HO[0]),
            "cooldown_seconds": 20, "radius": 7.5, "damage": 12, "knockback": 1.0, "trigger_range": 7.0,
            "effects": [
                {"id": "minecraft:slowness", "duration": 140, "amplifier": 1},
                {"id": "minecraft:hunger", "duration": 320, "amplifier": 1},
                {"id": "minecraft:weakness", "duration": 140, "amplifier": 0},
            ],
            "sound": {"sound": "minecraft:entity.wolf.howl", "volume": 1.4, "pitch": 0.45},
            "hit_sound": {"sound": "minecraft:entity.warden.roar", "volume": 1.2, "pitch": 0.8},
            "particles": [
                {"tick": 8, "particle": ASH, "count": 14, "anchor": "ground", "shape": "ring", "radius": 1.2,
                 "offset": [0, 0.2, 0], "spread": [0.1, 0.6, 0.1], "speed": 0.03},
                {"tick": 16, "particle": FROST, "count": 18, "anchor": "ground", "shape": "column",
                 "radius": 1.4, "offset": [0, 0.2, 0], "spread": [0.1, 3.0, 0.1], "speed": 0.04},
                {"tick": 24, "particle": SCULK, "count": 10, "anchor": "eye", "offset": [0, 0.2, 0.6],
                 "spread": [0.3, 0.4, 0.3], "speed": 0.02},
                {"tick": 29, "particle": LUME, "count": 16, "anchor": "eye", "offset": [0, 0.3, 0.8],
                 "spread": [0.3, 0.3, 0.3], "speed": 0.06},
            ],
            "hit_particles": [
                {"particle": GUST, "count": 2, "anchor": "mob", "offset": [0, 1.6, 0.8]},
                {"particle": FROST, "count": 60, "anchor": "ground", "shape": "ring", "radius": 7.2,
                 "offset": [0, 0.3, 0], "spread": [0.2, 0.6, 0.2], "speed": 0.2},
                {"particle": LUME_BIG, "count": 36, "anchor": "ground", "shape": "disc", "radius": 6.0,
                 "offset": [0, 0.4, 0], "spread": [0.1, 0.8, 0.1], "speed": 0.1},
                {"particle": SOUL, "count": 20, "anchor": "mob", "shape": "column", "radius": 2.4,
                 "offset": [0, 0.4, 0], "spread": [0.1, 3.2, 0.1], "speed": 0.03},
            ],
        },
    ]

    return {
        "name": name, "level": 9, "behavior": "melee", "scale": SCALE,
        "texture": f"oldstories:textures/entity/{m.id}.png",
        "size": "large", "health": 260, "damage": 19, "defense": 10, "speed": 0.29, "follow_range": 24, "xp": 160,
        "coins_min": 6, "coins_max": 14,
        "abilities": abilities,
        "model": {
            "geo": f"oldstories:{m.id}", "width": 1.3, "height": 3.0,
            "walk_anim_speed": round(1.5 / SCALE, 2), "hurt_ticks": tick(T["hurt"]),
            "attacks": attacks,
            "ambient": [
                # hálito congelando na frente da boca
                {"particle": FROST, "count": 2, "anchor": "eye", "offset": [0, -0.25, 0.8],
                 "spread": [0.12, 0.08, 0.12], "speed": 0.01, "every_ticks": 7},
                # frio escorrendo do corpo
                {"particle": LUME, "count": 1, "anchor": "mob", "offset": [0, 1.7, 0],
                 "spread": [0.5, 0.7, 0.5], "speed": 0.01, "every_ticks": 13},
                {"particle": ASH, "count": 2, "anchor": "mob", "offset": [0, 2.2, 0],
                 "spread": [0.7, 0.5, 0.7], "speed": 0.0, "every_ticks": 19},
            ],
        },
    }
