"""O jogador como o jogo desenha, para a forja de animação do corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md 15.2).

Tudo aqui copia o caminho do desenho no jogo (Minecraft 1.21.1 + Player Animation Library 1.1.7), para que a prévia
seja o jogo:

  mundo   = T(pos) · Ry(180 − corpo)                                  (LivingEntityRenderer.setupRotations)
            · [osso body da PAL: T(−bx, by + 12, bz)/16 · Rz(bz) · Ry(−by) · Rx(−bx) · T(0, −12, 0)/16]
            · S(−1, −1, 1) · S(0,9375) · T(0, −1,501, 0)
  parte   = T(x, y, z)/16 · Rz(zRot) · Ry(yRot) · Rx(xRot)              (ModelPart.translateAndRotate)
            com x = px + x0, y = −py + y0, z = pz + z0, rot = rad(valor do arquivo)   (RenderUtil.translatePartToBone)
  item    = braço · [right_item: T(ix, −iy, iz)/16] · Rx(−90°) · Ry(180°) · T(±1, 2, −10)/16
            · [right_item: Rz(−iry) · Ry(−irz) · Rx(−irx)] · exibição do item (T · Rx·Ry·Rz · S) · T(−0,5)

Espaço de autoria ("A", em pixels do modelo): +Y para cima, o jogador olha para −Z, +X é o lado DIREITO dele, os pés
em y = 0. É o mesmo espaço da prévia (render.Camera: yaw 0 olha a cara). Do espaço da peça do modelo (y para baixo,
direita em −x) para A: (x, y, z) → (−x, 24 − y, z).
"""
from __future__ import annotations

import math

import numpy as np

from ..render import rx, ry, rz, tr, sc

PX = 1.0 / 16.0
MODEL_SCALE = 0.9375

# ---------------------------------------------------------------------------------------------------- as peças

# nome: (pivô no espaço da peça, caixa (origem, tamanho), texOffs, espelho)
PARTS = {
    "head": ((0, 0, 0), ((-4, -8, -4), (8, 8, 8)), (0, 0), False),
    "torso": ((0, 0, 0), ((-4, 0, -2), (8, 12, 4)), (16, 16), False),
    "right_arm": ((-5, 2, 0), ((-3, -2, -2), (4, 12, 4)), (40, 16), False),
    "left_arm": ((5, 2, 0), ((-1, -2, -2), (4, 12, 4)), (32, 48), False),
    "right_leg": ((-1.9, 12, 0), ((-2, 0, -2), (4, 12, 4)), (0, 16), False),
    "left_leg": ((1.9, 12, 0), ((-2, 0, -2), (4, 12, 4)), (16, 48), False),
}
# a camada de fora (mangas, calças, jaqueta, chapéu), 0,25 (chapéu 0,5) maior
OVERLAYS = {
    "head": ((32, 0), 0.5), "torso": ((16, 32), 0.25), "right_arm": ((40, 32), 0.25),
    "left_arm": ((48, 48), 0.25), "right_leg": ((0, 32), 0.25), "left_leg": ((0, 48), 0.25),
}

# espaço da peça ↔ espaço de autoria
FLIP = np.diag([-1.0, -1.0, 1.0])


def part_to_a(p):
    p = np.asarray(p, float)
    return np.array([-p[0], 24.0 - p[1], p[2]])


def a_to_part(p):
    p = np.asarray(p, float)
    return np.array([-p[0], 24.0 - p[1], p[2]])


def rot_part_from_a(R):
    """Um giro em A → o mesmo giro no espaço da peça."""
    return FLIP @ R @ FLIP


def rot_a_from_part(R):
    return FLIP @ R @ FLIP


def euler_zyx(R, prev=None):
    """(x, y, z) em radianos com R = Rz(z)·Ry(y)·Rx(x); com prev, escolhe a solução e as voltas mais perto dele."""
    sy = -R[2, 0]
    sy = max(-1.0, min(1.0, sy))
    y = math.asin(sy)
    if abs(sy) < 0.999999:
        x = math.atan2(R[2, 1], R[2, 2])
        z = math.atan2(R[1, 0], R[0, 0])
    else:                                     # trava: z = 0
        x = math.atan2(-R[1, 2], R[1, 1])
        z = 0.0
    sols = [(x, y, z), (x + math.pi, math.pi - y, z + math.pi)]
    if prev is None:
        return np.array(sols[0])
    best = None
    for s in sols:
        s = np.array([prev[i] + _wrap(s[i] - prev[i]) for i in range(3)])
        d = float(np.sum((s - prev) ** 2))
        if best is None or d < best[0]:
            best = (d, s)
    return best[1]


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def mat3_zyx(e):
    return (rz(e[2]) @ ry(e[1]) @ rx(e[0]))[:3, :3]


def m4(R=None, t=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    if t is not None:
        m[:3, 3] = t
    return m

# ---------------------------------------------------------------------------------------------------- o item na mão

# item/handheld.json (terceira pessoa, mão direita): o sprite em diagonal
HANDHELD = {"rotation": (0.0, -90.0, 55.0), "translation": (0.0, 4.0, 0.5), "scale": (0.85, 0.85, 0.85)}
# a mão esquerda usa a entrada thirdperson_lefthand do modelo, e o ItemTransform ainda nega y e z dela
HANDHELD_LEFT = {"rotation": (0.0, 90.0, -55.0), "translation": (0.0, 4.0, 0.5), "scale": (0.85, 0.85, 0.85)}

# os cajados (_cajado.POSE; a translação é a que o install escreve): a haste sobe pelo +Y do modelo
STAFF = {"rotation": (0.0, -90.0, -60.0), "translation": (0.0, 1.3928, 6.1505), "scale": (0.85, 0.85, 0.85)}
STAFF_GRIP = np.array([0.5, 0.5, 0.5])
STAFF_TIP = np.array([0.5, 0.5 + 19 / 16, 0.5])

# a lâmina no sprite (0..1): do punho à ponta (igual ao MeleeHandFrames.GRIP / MeleeTrails.BLADE do Java)
GRIP_ITEM = np.array([4 / 16, 4 / 16, 0.5])
TIP_ITEM = np.array([15.5 / 16, 15.5 / 16, 0.5])


def item_display(display=HANDHELD, left=False):
    """ItemTransform.apply: T(±tx, ty, tz)/16 · Rx·Ry·Rz (y e z negados na esquerda) · S."""
    r = list(display["rotation"])
    t = list(display["translation"])
    s = display["scale"]
    if left:
        r[1], r[2] = -r[1], -r[2]
        t[0] = -t[0]
    R = rx(math.radians(r[0])) @ ry(math.radians(r[1])) @ rz(math.radians(r[2]))
    return tr(t[0] * PX, t[1] * PX, t[2] * PX) @ R @ sc(*s)


def hand_to_item(left=False, item_pos=(0, 0, 0), item_rot=(0, 0, 0), display=None):
    """Do espaço do braço (blocos, depois do translateAndRotate) ao espaço do modelo do item (0..1)."""
    side = -1 if left else 1
    display = display or (HANDHELD_LEFT if left else HANDHELD)
    ix, iy, iz = item_pos
    irx, iry, irz = (math.radians(a) for a in item_rot)
    m = tr(ix * PX, -iy * PX, iz * PX) @ rx(math.radians(-90)) @ ry(math.radians(180))
    m = m @ tr(side * PX, 0.125, -0.625)
    m = m @ rz(-iry) @ ry(-irz) @ rx(-irx)
    m = m @ item_display(display, left) @ tr(-0.5, -0.5, -0.5)
    return m


def blade_in_arm(left=False, display=None, grip=GRIP_ITEM, tip=TIP_ITEM):
    """Punho e ponta da lâmina no espaço do braço (pixels do modelo, peça em repouso, pivô na origem)."""
    m = hand_to_item(left, display=display)
    g = (m @ np.r_[grip, 1])[:3] / PX
    t = (m @ np.r_[tip, 1])[:3] / PX
    return g, t

# ---------------------------------------------------------------------------------------------------- o mundo

def body_matrix(body_pos=(0, 0, 0), body_rot=(0, 0, 0)):
    """O osso body da PAL (valores do arquivo: posição em pixels, giro em graus), no espaço da prévia (blocos)."""
    bx, by, bz = body_pos
    rx_, ry_, rz_ = (math.radians(a) for a in body_rot)
    return (tr(-bx * PX, by * PX + 0.75, bz * PX) @ rz(rz_) @ ry(-ry_) @ rx(-rx_) @ tr(0, -0.75, 0))


MODEL = sc(-1, -1, 1) @ sc(MODEL_SCALE, MODEL_SCALE, MODEL_SCALE) @ tr(0, -1.501, 0)


def part_matrix(name, pose):
    """A peça no espaço do modelo (blocos): pose[name] = (x, y, z) da peça (já com o repouso), (xRot, yRot, zRot)."""
    (x, y, z), e = pose[name]
    return tr(x * PX, y * PX, z * PX) @ rz(e[2]) @ ry(e[1]) @ rx(e[0])


def world_parts(pose, body=((0, 0, 0), (0, 0, 0))):
    """Matriz de cada peça no espaço da prévia (blocos; olha para −Z, direita em +X)."""
    B = body_matrix(*body) @ MODEL
    return {n: B @ part_matrix(n, pose) for n in PARTS}, B


def rest_pose():
    return {n: (tuple(PARTS[n][0]), np.zeros(3)) for n in PARTS}

# ---------------------------------------------------------------------------------------------------- caixas

def cube_faces(origin, size, uv, grow=0.0, mirror=False):
    """As faces de ModelPart.Cube: (cantos[4] no espaço da peça em pixels, uv[4] em pixels da textura, normal)."""
    x0, y0, z0 = (o - grow for o in origin)
    x1, y1, z1 = (o + s + grow for o, s in zip(origin, size))
    if mirror:
        x0, x1 = x1, x0
    v7, v0, v1, v2 = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
    v3, v4, v5, v6 = (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
    dx, dy, dz = size
    u, v = uv
    f4, f5, f6, f7 = u, u + dz, u + dz + dx, u + dz + dx + dx
    f8, f9 = u + dz + dx + dz, u + dz + dx + dz + dx
    f10, f11, f12 = v, v + dz, v + dz + dy
    polys = [
        ((v4, v3, v7, v0), (f5, f10, f6, f11), (0, -1, 0)),
        ((v1, v2, v6, v5), (f6, f11, f7, f10), (0, 1, 0)),
        ((v7, v3, v6, v2), (f4, f11, f5, f12), (-1, 0, 0)),
        ((v0, v7, v2, v1), (f5, f11, f6, f12), (0, 0, -1)),
        ((v4, v0, v1, v5), (f6, f11, f8, f12), (1, 0, 0)),
        ((v3, v4, v5, v6), (f8, f11, f9, f12), (0, 0, 1)),
    ]
    out = []
    for verts, (u1, v1_, u2, v2_), n in polys:
        uvs = [(u2, v1_), (u1, v1_), (u1, v2_), (u2, v2_)]
        verts = list(verts)
        if mirror:
            verts.reverse()
            uvs.reverse()
            n = (-n[0], n[1], n[2])
        out.append((np.array(verts, float), np.array(uvs, float), np.array(n, float)))
    return out
