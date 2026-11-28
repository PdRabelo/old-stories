"""Martelo de forja (lote da ferraria). Investimento: de ofício. Cabeça de bloco com a face batida reta de um lado e a
pena (cunha) do outro, olho com cunha de ferro, cabo de freixo. Não pode ler como martelo de guerra: cabeça curta
e cabo comprido. É a ferramenta da bigorna (mini-jogo de ritmo, O5), por isso tem 3D para a 1ª pessoa."""
import numpy as np

from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Martelo de forja", name_en="Forging Hammer", kind="held3d", out="item/smith_hammer.png",
            focus=(15, 16), silhouette="pena", compare=["iron_pickaxe", "mace"],
            desc="Face reta para bater, pena para alongar. A ferramenta da bigorna.")

HANDLE = ((4.6, 27.4), (20.4, 11.6))
C = np.array([21.2, 10.8])               # centro da cabeça
A = np.array([0.707, -0.707])            # ao longo do cabo
DD = np.array([0.707, 0.707])            # ao longo da cabeça (perpendicular ao cabo)


def _head(c, kind):
    face = C - 6.5 * DD                  # cima-esquerda: a face batida
    peen = C + 5.5 * DD                  # baixo-direita: a pena
    if kind == "dupla":
        peen = C + 7.0 * DD
        pts = [face + 2.4 * A, peen + 2.4 * A, peen - 2.4 * A, face - 2.4 * A]
    elif kind == "curta":
        face, peen = C - 5.0 * DD, C + 4.5 * DD
        pts = [face + 2.6 * A, C + 2.2 * A, peen + 0.8 * A, peen - 0.8 * A, C - 2.2 * A, face - 2.6 * A]
    else:
        pts = [face + 2.8 * A, C + 2.8 * A, C + 2.5 * DD + 2.6 * A, peen + 1.4 * A, peen - 1.4 * A,
               C + 2.5 * DD - 2.6 * A, C - 2.8 * A, face - 2.8 * A]
    return c.poly([S.pt(p) for p in pts]), c.poly([S.pt(p) for p in (face + 2.8 * A, face + 2.8 * A + 1.6 * DD,
                                                                    face - 2.8 * A + 1.6 * DD, face - 2.8 * A)])


def _shape(c, kind="pena"):
    head, face = _head(c, kind)
    handle = c.capsule(*HANDLE, 1.2)
    return head, face, handle


def silhouettes():
    c = Canvas(32)
    out = {}
    for key in ("pena", "dupla", "curta"):
        h, _, s = _shape(c, key)
        out[key] = h | s
    return out


def build():
    s = Sprite("smith_hammer", size=32, color="free", focus=META["focus"])
    c = s.c
    head, face, handle = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("freixo", **S.FREIXO)
    s.part("handle", handle - head, "freixo", material="wood", axis=(0.707, -0.707), z=0)
    hp = s.part("head", head, S.FERRO_FORJA, material="metal_worn", band=0.35, axis=(0.707, 0.707), z=1)
    hp.mark(face & head, 2)              # a face batida, polida pelo uso
    hp.mark(c.ellipse(S.pt(C), 0.9), -2)  # a cunha no olho
    return s


# ---------------------------------------------------------------- modelo 3D na mão
def model3d():
    """Cabo em pé (+Y), cabeça atravessada no topo ao longo do X: face batida em -X, pena em +X."""
    m = Model("smith_hammer", texture=64, k=2, color="free")
    m.ramp("freixo", **S.FREIXO)
    m.bone("root")
    m.box("root", "handle", (-0.75, -7, -0.75), (0.75, 9, 0.75), surface("wood", "freixo", span=(-7, 9)))
    head = surface("metal_worn", S.FERRO_FORJA, axis=(1, 0, 0), span=(-6, 6), band=0.35)
    face = surface("metal", S.FERRO[1:], axis=(1, 0, 0), band=0.6)
    m.box("root", "head", (-4, 8, -1.5), (2, 12, 1.5), head)
    m.box("root", "face", (-6, 7.5, -2), (-4, 12.5, 2), face)
    m.box("root", "peen0", (2, 8.5, -1), (4, 11.5, 1), head)
    m.box("root", "peen1", (4, 9, -0.5), (5.5, 11, 0.5), head)
    return dict(model=m, hold="blade", grip=(0, -3, 0), display=None)
