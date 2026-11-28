"""Banqueta de balcão (`bar_stool`, ficha art/forge/fichas/item_bar_stool.md): tamborete alto de três pernas,
assento de carvalho redondo (fatia de tora, anéis em cima, centro polido pelo uso) e aro de ferro para o pé.
Senta com a mão vazia (`seat`) sem emendar com a vizinha (é `shape`, não `connected`).

Referencial (parts.py): px, origem no centro do chão, frente = norte (-Z). O assento fica a 12 px, abaixo do
tampo do balcão (16). O modelo só gira cada elemento em UM eixo: a perna da frente abre para -Z (giro em X) e
as duas de trás abrem para os lados (giro em Z); com o topo num círculo de 3 px, os pés ficam quase num círculo.
"""
import math

from forge.block import parts as P
from forge.block.pieces import caps

META = dict(name="Banqueta de balcão", name_en="Bar stool", kind="shape", faces=["floor"], k=2, sound="wood",
            collision=True, outline="bounds", seat=True, seat_height=0.75, backdrop="floor",
            desc="Tamborete alto de três pernas para o balcão. Dá para sentar.")

SEAT_Y0, SEAT_Y1 = 10.0, 12.0
SEAT_R = 5.5
TILT = 22.5
LEG_W = 1.5
RING_Y = 4.0
# anéis do assento: mel mais claro no centro (polido pelo uso), escuro só na borda
SEAT_RINGS = [(92, 60, 36), (132, 94, 58), (170, 128, 82), (204, 164, 110), (232, 200, 144)]


def _leg(m, name, x, z, kind):
    """Perna que desce do ponto (x, z) sob o assento, inclinada para fora. kind: 'n' (abre para -Z), 'e'/'w' (para +X/-X)."""
    paint = P.wood(P.WOOD_DARK, "y", wear=0.45, contrast=0.3)
    h = SEAT_Y0 + 0.3
    L = P.q(m, h / math.cos(math.radians(TILT)))
    y1 = SEAT_Y0 + 0.3
    w = P.q(m, LEG_W)
    if kind == "n":
        return m.box("root", name, (x - w / 2, y1 - L, z - w / 2), (x + w / 2, y1, z + w / 2), paint,
                     pivot=(x, y1, z), rot=(TILT, 0, 0))
    ang = TILT if kind == "e" else -TILT
    return m.box("root", name, (x - w / 2, y1 - L, z - w / 2), (x + w / 2, y1, z + w / 2), paint,
                 pivot=(x, y1, z), rot=(0, 0, ang))


def standing(m):
    rim = P.wood(P.WOOD_LIGHT, "x", wear=0.0)
    side = caps(P.wood(P.WOOD_LIGHT, "y", contrast=0.2, wear=0.35), rim, "y")
    P.log(m, "root", "seat", SEAT_Y0, SEAT_Y1, "y", center=(0.0, 0.0), r=SEAT_R,
          profile=[(2.0, 5.5), (3.5, 4.5), (4.7, 3.5), (5.5, 2.0)], paint=side, rings=SEAT_RINGS)
    r = 3.0
    _leg(m, "leg_n", 0.0, -r, "n")
    _leg(m, "leg_e", r * math.cos(math.radians(30)), r * 0.5, "e")
    _leg(m, "leg_w", -r * math.cos(math.radians(30)), r * 0.5, "w")
    P.ring(m, "root", "foot", axis="y", a0=RING_Y, a1=RING_Y + 1.0, r=5.0, thick=1.0, center=(0.0, 0.0),
           paint=P.iron(P.IRON, axis="y", marks=0.3))


def model(m, face, variant):
    standing(m)
