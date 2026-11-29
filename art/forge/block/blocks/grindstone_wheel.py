"""Rebolo de pedal (`grindstone_wheel`, ficha art/forge/fichas/item_grindstone_wheel.md): "roda grande", uma pedra
de amolar de 13 px em pé num cavalete de carvalho em A, com calha de água por baixo e, de um lado, manivela, biela e
pedal.

Só face floor. Quem amola fica na frente (norte, -Z) e vê a pedra DE QUINA; o eixo atravessa de lado a lado (X). A
manivela fica em +X e o pedal sai para a frente. O corpo parado é `model()`; "wheel", "rod" e "pedal" são partes
móveis (META["motion"], tipo spin: ver forge/block/motion.py).

A pedra é um disco maciço de 16 lados feito de 8 barras giradas no eixo X; cada barra encolhe 1/64 px a mais que a
anterior, senão as faces chatas ficam no mesmo plano e tremem. A pintura sai da posição em volta do eixo, então as
barras não mostram emenda, e o veio escuro e a lasca (fora de simetria) deixam o giro visível.

INCOMPLETO DE PROPÓSITO: faísca, mini-jogo, moer drusa, som definitivo e uso são da O4/O5 (ficha).
Boca (para o código da O5): topo e frente da pedra livres; borda em raio 6,5 px em volta de (0, 9, 0).
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint

AXLE_Y = 9.0
R = 6.5
HINGE = (0.0, 1.25, 5.5)

META = dict(name="Rebolo de pedal", name_en="Pedal grindstone", kind="shape", faces=["floor"], k=2, texture=128,
            sound="wood", collision=True, outline="bounds", backdrop="floor", max_colors=48, quantize="lab",
            animate=dict(frames=4, frametime=20, interpolate=True),
            desc="Pedra de amolar a pedal, com calha de água.",
            motion=dict(type="spin", axle=[0.0, AXLE_Y, 0.0], crank=1.5, hinge=list(HINGE), reach=5.6, rod=6.5,
                        rest=55.0, kick=9.0, max_speed=24.0, drag=0.97, friction=0.08, stop=0.4,
                        # som provisório (vanilla) até o foley da oficina (docs/OFICIOS_FERRARIA.md, O5)
                        sound=dict(id="minecraft:block.grindstone.use", volume=0.35, pitch=1.2),
                        parts=[dict(name="wheel", follow="wheel"), dict(name="rod", follow="rod"),
                               dict(name="pedal", follow="pedal")]))

OAK = [(26, 17, 12), (42, 28, 19), (62, 42, 28), (86, 60, 40), (116, 84, 56)]          # o carvalho do fole
OAK_EDGE = [(40, 27, 18), (62, 43, 28), (88, 62, 41), (116, 85, 57), (150, 114, 78)]
IRON = [(20, 20, 28), (36, 36, 46), (58, 58, 70), (92, 92, 104), (146, 146, 158)]
STONE = np.array([(86, 78, 68), (114, 104, 90), (141, 130, 112), (166, 154, 134), (190, 178, 156),
                  (214, 204, 182)], float)
WATER = np.array([(14, 24, 34), (24, 40, 54), (38, 60, 76), (70, 98, 112), (150, 176, 182)], float)


def _hash(ix, iy, seed=0):
    h = (np.asarray(ix, np.int64) * 73856093) ^ (np.asarray(iy, np.int64) * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 1023) / 1023.0


def _stone(c):
    """Pedra de grão. Faces chatas: grão, um anel de veio, uma faixa escura atravessada, a borda gasta e clara e uma
    lasca. Borda (a face de trabalho): clara, com o sulco polido no meio."""
    n = c["n"]
    x, y, z = (np.asarray(np.broadcast_to(c[a], np.shape(c["X"])), float) for a in ("wx", "wy", "wz"))
    dy = y - AXLE_Y
    r = np.hypot(dy, z)
    ang = np.arctan2(z, dy)
    chip = np.abs(np.angle(np.exp(1j * (ang - 2.35))))
    grain = _hash(np.floor(y * 2), np.floor(z * 2) + 41 * np.floor(x * 2), 11)
    if abs(float(n[0])) > 0.7:
        level = np.full(r.shape, 2, int)
        level = np.where(grain > 0.82, 3, level)
        level = np.where(grain < 0.16, 1, level)
        level = np.where((np.abs(r - 3.6) < 0.3) & (grain < 0.8), 1, level)
        vein = np.abs(dy * 0.45 + z - 2.1 + 0.35 * np.sin(dy * 1.3))
        level = np.where((vein < 0.4) & (r > 2.2), np.where(grain > 0.5, 1, 0), level)
        level = np.where(r > 5.35, 3 + (grain > 0.7).astype(int), level)
        level = np.where(r > 5.9, 4, level)
        notch = (chip < 0.20 - (6.5 - r) * 0.14) & (r > 5.0)
        level = np.where((chip < 0.30 - (6.5 - r) * 0.14) & (r > 4.8) & ~notch, 5, level)
        level = np.where(notch, 0, level)
    else:
        level = np.full(r.shape, 3, int)
        level = np.where(np.abs(x) > 1.4, 2, level)
        level = np.where(np.abs(x) < 0.75, 4, level)
        level = np.where((np.abs(x + 0.25) < 0.26) & (grain > 0.25), 5, level)
        level = np.where(grain < 0.12, level - 1, level)
        level = np.where(chip < 0.14, 0 + (grain > 0.6).astype(int), level)
    return Paint(rgb=STONE[np.clip(level, 0, len(STONE) - 1)])


_stone._face = True


def _trodden(paint):
    """A sapata gasta: no tampo, a madeira clareia onde a sola bate (a ponta de fora, onde alcança o pé)."""
    def fn(c):
        base = paint(c)
        if float(c["n"][1]) < 0.7:
            return base
        x, z = (np.asarray(np.broadcast_to(c[a], np.shape(c["X"])), float) for a in ("wx", "wz"))
        worn = (np.hypot((x - 6.4) / 1.5, (z + 5.4) / 1.2) < 1.0) & (_hash(np.floor(x * 2), np.floor(z * 2), 29) > 0.2)
        rgb = np.asarray(base.rgb, float)
        return base._replace(rgb=np.where(worn[..., None], rgb * 0.2 + np.array((212, 178, 134)) * 0.8, rgb))
    fn._face = True
    return fn


def _water(phase):
    """Água da calha: funda, escura junto das paredes, com ondas que andam devagar para longe da pedra."""
    def fn(c):
        x, z = (np.asarray(np.broadcast_to(c[a], np.shape(c["X"])), float) for a in ("wx", "wz"))
        level = np.full(x.shape, 2, int)
        level = np.where((np.abs(x) > 2.2) | (z < -6.0) | (z > 3.9), 1, level)
        turn = 2 * np.pi * phase
        ripple = np.abs(np.hypot(x - 0.3 * np.cos(turn), (z + 4.0) * 1.2) - 1.0 - 0.8 * phase)
        level = np.where((ripple < 0.3) & (z < -4.2), 3, level)
        level = np.where((np.abs(x + 1.2 - 0.4 * np.sin(turn)) < 0.6) & (np.abs(z + 5.4) < 0.3), 4, level)
        level = np.where((np.abs(x) < 2.0) & (np.abs(z + 4.3 + 0.2 * np.sin(turn)) < 0.3), 3, level)
        return Paint(rgb=WATER[level])
    fn._face = True
    return fn


def _frame(m):
    """Cavalete: duas travessas no chão, um A de cada lado e o mancal do eixo no alto, com a cinta de ferro."""
    sill = P.wood(OAK, "z", wear=0.3)
    leg = P.wood(OAK_EDGE, "y", wear=0.25, contrast=0.2)
    cap = P.wood(OAK_EDGE, "z", wear=0.3)
    band = P.iron(IRON, axis="z", marks=0.3)
    for tag, x0 in (("w", -4.75), ("e", 3.0)):
        m.box("root", f"sill_{tag}", (x0, 0.0, -6.0), (x0 + 2.0, 1.0, 6.5), sill)
    P.legs(m, "root", "leg", kind="A", x0=-4.5, x1=4.5, z0=-1.0, z1=1.0, y0=0.5, y1=9.0, w=1.5, paint=leg)
    for tag, x0 in (("w", -4.75), ("e", 2.75)):
        m.box("root", f"bearing_{tag}", (x0, 7.5, -1.75), (x0 + 2.0, 10.0, 1.75), cap)
        m.box("root", f"strap_{tag}", (x0 + 0.25, 10.0, -1.25), (x0 + 1.75, 10.5, 1.25), band)
        xr = x0 + 1.0
        P.rivets(m, "root", f"peg_{tag}", [(xr, 10.5, -0.75), (xr, 10.5, 0.75)], face="up",
                 paint=P.iron(IRON[1:], "y", marks=0.0))


def _trough(m):
    """Calha entre as pernas, comprida para a frente: é ali que a água aparece para quem amola (embaixo da pedra ela
    fica escondida). Fundo, duas tábuas compridas, duas cabeceiras com cinta de ferro e a água."""
    side = P.wood(OAK_EDGE, "z", wear=0.3, contrast=0.18)
    end = P.wood(OAK_EDGE, "x", wear=0.35, contrast=0.18)
    iron = P.iron(IRON, axis="x", marks=0.3)
    m.box("root", "trough_floor", (-3.5, 1.0, -7.0), (3.5, 2.0, 5.0), P.wood(OAK, "z", wear=0.1))
    for tag, x0 in (("w", -3.75), ("e", 2.75)):
        m.box("root", f"trough_{tag}", (x0, 1.5, -6.75), (x0 + 1.0, 4.0, 4.75), side)
    for tag, z0 in (("n", -7.5), ("s", 4.5)):
        m.box("root", f"trough_{tag}", (-3.5, 2.0, z0), (3.5, 4.5, z0 + 1.0), end)
        zb = z0 - 0.25 if tag == "n" else z0 + 0.75
        m.box("root", f"trough_band_{tag}", (-3.75, 2.75, zb), (3.75, 3.25, zb + 0.5), iron)
    m.box("root", "water", (-2.75, 3.0, -6.5), (2.75, 3.5, 4.5), _water(m.phase))


def model(m, face, variant):
    """O corpo parado: cavalete, calha, água e o ferro da charneira do pedal."""
    _frame(m)
    _trough(m)
    iron = P.iron(IRON, axis="x", marks=0.2)
    hy, hz = HINGE[1], HINGE[2]
    m.box("root", "hinge_pin", (4.5, hy - 0.25, hz - 0.25), (6.5, hy + 0.25, hz + 0.25), iron)


def _wheel(m):
    """Pedra, cubo de ferro com cunha, eixo, braço da manivela e pino (desenhados com o pino no alto)."""
    n = 0
    for tag, (w, h) in (("up", (1.25, R)), ("flat", (R, 1.25))):
        for ang in (0.0, 22.5, -22.5, 45.0):
            m.box("root", f"stone_{tag}{n}", (-2.0, AXLE_Y - h, -w), (2.0, AXLE_Y + h, w), _stone,
                  pivot=(0.0, AXLE_Y, 0.0), rot=(ang, 0, 0), inflate=-n / 64.0)
            n += 1
    collar = P.iron(IRON, axis="y", marks=0.45)
    wedge = P.wood(OAK_EDGE, "y", wear=0.1)
    axle = P.iron(IRON, axis="x", marks=0.2)
    for tag, x0 in (("w", -2.5), ("e", 2.0)):
        m.box("root", f"collar_{tag}", (x0, AXLE_Y - 1.5, -1.5), (x0 + 0.5, AXLE_Y + 1.5, 1.5), collar)
    m.box("root", "axle", (-5.25, AXLE_Y - 0.75, -0.75), (5.25, AXLE_Y + 0.75, 0.75), axle)
    m.box("root", "wedge", (-5.75, AXLE_Y - 0.5, -0.25), (-5.25, AXLE_Y + 1.0, 0.25), wedge)
    bright = P.iron([(44, 44, 54), (68, 68, 80), (98, 98, 110), (134, 134, 146), (176, 176, 188)], axis="y", marks=0.3)
    m.box("root", "crank_arm", (5.25, AXLE_Y - 1.0, -0.75), (5.75, AXLE_Y + 2.0, 0.75), bright)
    m.box("root", "crank_pin", (5.75, AXLE_Y + 1.0, -0.5), (7.25, AXLE_Y + 2.0, 0.5), axle)


def _rod(m):
    """A biela, em pé: haste de ferro com um olhal em cada ponta."""
    y0 = AXLE_Y - 6.5
    iron = P.iron(IRON, axis="y", marks=0.35)
    m.box("root", "rod", (6.25, y0, -0.25), (6.75, AXLE_Y, 0.25), iron)
    for tag, y in (("low", y0), ("high", AXLE_Y)):
        m.box("root", f"eye_{tag}", (6.0, y - 0.75, -0.75), (7.0, y + 0.75, 0.75), iron)


def _pedal(m):
    """O pedal, deitado: a alavanca desde a charneira, a sapata de tábua na ponta e o pino da biela."""
    hy, hz = HINGE[1], HINGE[2]
    lever = P.wood(OAK, "z", wear=0.3)
    board = _trodden(P.wood(OAK_EDGE, "x", wear=0.55, contrast=0.2))
    iron = P.iron(IRON, axis="x", marks=0.2)
    m.box("root", "lever", (5.0, hy - 0.5, -3.5), (6.0, hy + 0.5, hz + 0.5), lever)
    m.box("root", "tread", (4.5, hy - 0.25, -6.5), (8.0, hy + 0.75, -3.5), board)
    for i, z in enumerate((-6.0, -4.5)):
        m.box("root", f"tread_rib{i}", (4.5, hy + 0.75, z), (8.0, hy + 1.25, z + 0.5), P.wood(OAK, "x", wear=0.1))
    m.box("root", "rod_pin", (6.0, hy - 0.25, -0.5), (7.5, hy + 0.25, 0.5), iron)


def part(m, name):
    {"wheel": _wheel, "rod": _rod, "pedal": _pedal}[name](m)
