"""Marco do Rio: pedras roladas empilhadas para mostrar o caminho, com uma vela de resina num nicho.

A luz: âmbar presa dentro da pedra. Só a chama e as faces que olham para ela acendem.

Desenhos (`look`): 0 cinco pedras com o nicho no meio, 1 sete, alta e torta, 2 duas em pé e uma laje em cima,
3 desmoronado pela metade, com a vela no chão.
"""
import numpy as np

from forge.block.blocks import _luzes as L
from forge.block.blocks import _vau as V
from forge.core import Paint

META = dict(name="Marco do Rio", name_en="River Cairn", kind="shape", faces=["floor"], k=2, texture=256,
            looks=["cinco", "alto", "portal", "caido"], sound="stone", light=10, collision=True,
            collision_box=[3, 0, 3, 13, 8, 13], quantize="lab", max_colors=48,
            animate=dict(frames=6, frametime=5, interpolate=True),
            desc="Pedras empilhadas por quem mora no rio, com uma vela para quem chega sem lembrar o caminho.")

RESINA = np.array([(110, 62, 26), (156, 96, 36), (196, 138, 56), (226, 178, 92)], float)


def _vela(m, x, y, z, h=1.5):
    def fn(c):
        wy = np.asarray(c["wy"], float)
        if c["n"][1] > 0.7:
            return Paint(rgb=np.broadcast_to(RESINA[3], wy.shape + (3,)))
        escorre = (np.floor((np.asarray(c["wx"]) + np.asarray(c["wz"])) * 2) % 3 == 0) & (wy > y + h - 1.0)
        return Paint(rgb=RESINA[np.where(escorre, 3, np.where(wy > y + h / 2, 2, 1))])
    fn._face = True
    m.box("root", "vela", (x - 0.75, y, z - 0.75), (x + 0.75, y + h, z + 0.75), fn, tags=("light:12",))
    L.chama(m, "fogo", x, y + h, z, w=2.5, h=3.0)


def _forro(m, nome, frm, to, ramp, fonte, forca=1.0, alcance=4.5):
    m.box("root", nome, frm, to, L.aquecida(ramp, fonte, forca, alcance), tags=("light:11",))


def _nicho(m, y0, y1, x0, x1, ramp, fz=-1.5, frente=-3.0, fundo=1.5):
    """Forro aceso do vão: chão, teto, os dois lados e o fundo."""
    f = ((x0 + x1) / 2, y0 + 2.5, fz)
    _forro(m, "chao_n", (x0, y0, frente), (x1, y0 + 0.5, fundo), ramp, f, 1.0)
    _forro(m, "teto_n", (x0 + 0.5, y1 - 0.5, frente + 0.5), (x1 - 0.5, y1, fundo), ramp, f, 0.9)
    _forro(m, "lado_o", (x0, y0 + 0.5, frente + 0.5), (x0 + 0.5, y1 - 0.5, fundo), ramp, f, 0.85)
    _forro(m, "lado_l", (x1 - 0.5, y0 + 0.5, frente + 0.5), (x1, y1 - 0.5, fundo), ramp, f, 0.85)
    _forro(m, "fundo_n", (x0 + 0.5, y0 + 0.5, fundo - 0.5), (x1 - 0.5, y1 - 0.5, fundo), ramp, f, 0.95)
    _vela(m, f[0], y0 + 0.5, fz)


def cinco(m):
    L.seixo(m, "p1", 0.0, 0.0, 0.0, 12.0, 3.5, 11.0, L.CINZA, musgo=0.42, seed=1)
    L.seixo(m, "p2", -4.0, 3.5, -0.5, 3.5, 4.5, 7.5, L.PARDA, seed=2)
    L.seixo(m, "p3", 4.0, 3.5, 0.0, 4.0, 4.5, 7.0, L.VERDE, seed=3)
    m.box("root", "costas", (-2.5, 3.5, 1.5), (2.5, 8.0, 3.5), L.pedra_paint(L.PARDA, 3.5, 8.0, seed=4))
    _nicho(m, 3.5, 8.0, -2.5, 2.0, L.PARDA)
    L.seixo(m, "p4", 0.5, 8.0, 0.0, 11.5, 3.0, 9.0, L.CINZA, rot=(0, -22.5, 0), musgo=0.3, seed=6)
    L.seixo(m, "p5", -0.5, 11.0, 0.5, 6.5, 2.5, 5.5, L.PARDA, rot=(0, 22.5, 0), seed=7)


def alto(m):
    L.seixo(m, "p1", 0.5, 0.0, 0.0, 10.0, 3.0, 9.5, L.PARDA, musgo=0.4, seed=1)
    L.seixo(m, "p2", -1.5, 3.0, 0.0, 9.0, 2.5, 8.0, L.CINZA, rot=(0, 22.5, 0), seed=2)
    L.seixo(m, "p3", -3.5, 5.5, 0.0, 3.0, 4.0, 6.0, L.VERDE, seed=3)
    L.seixo(m, "p4", 3.0, 5.5, -0.5, 3.0, 4.0, 5.5, L.CINZA, seed=4)
    m.box("root", "costas", (-2.0, 5.5, 1.0), (1.5, 9.5, 3.0), L.pedra_paint(L.CINZA, 5.5, 9.5, seed=5))
    _nicho(m, 5.5, 9.5, -2.0, 1.5, L.CINZA, fz=-1.25, frente=-2.5, fundo=1.0)
    L.seixo(m, "p5", 1.0, 9.5, 0.0, 9.5, 2.5, 8.0, L.PARDA, rot=(0, -22.5, 0), seed=6)
    L.seixo(m, "p6", 2.5, 12.0, 0.5, 6.5, 2.5, 6.0, L.VERDE, musgo=0.25, seed=7)
    L.seixo(m, "p7", 3.5, 14.5, 0.0, 4.0, 3.0, 4.0, L.CINZA, rot=(0, 0, -22.5), seed=8)


def portal(m):
    L.seixo(m, "e", -4.5, 0.0, 0.5, 4.0, 10.0, 6.5, L.VERDE, musgo=0.35, seed=1)
    L.seixo(m, "d", 4.5, 0.0, -0.5, 4.0, 10.0, 5.5, L.CINZA, seed=3)
    L.seixo(m, "laje", 0.5, 10.0, 0.0, 15.0, 3.0, 8.5, L.PARDA, rot=(0, -22.5, 0), musgo=0.35, seed=4)
    L.seixo(m, "sobre", -2.0, 13.0, 0.5, 5.0, 2.0, 4.5, L.CINZA, rot=(0, 22.5, 0), seed=5)
    f = (0.0, 4.0, -0.5)
    L.seixo(m, "base", 0.0, 0.0, -0.5, 5.0, 2.0, 6.0, L.CINZA, seed=7,
            paint=L.aquecida(L.CINZA, f, 0.75, 6.0))
    _forro(m, "face_e", (-2.5, 1.0, -1.5), (-2.0, 9.0, 2.5), L.VERDE, f, 1.0, 5.5)
    _forro(m, "face_d", (2.0, 1.0, -2.5), (2.5, 9.0, 1.5), L.CINZA, f, 1.0, 5.5)
    _forro(m, "sob", (-2.5, 9.5, -2.0), (2.5, 10.0, 2.0), L.PARDA, f, 0.9, 6.5)
    _vela(m, 0.0, 2.0, -0.5, h=2.0)


def caido(m):
    L.seixo(m, "p1", -1.5, 0.0, 1.5, 10.0, 3.5, 9.0, L.CINZA, musgo=0.4, seed=1)
    L.seixo(m, "p2", -2.0, 3.5, 2.0, 8.0, 3.0, 7.0, L.PARDA, rot=(0, 22.5, 0), seed=2)
    L.seixo(m, "p3", -3.0, 6.5, 2.5, 6.0, 2.5, 5.0, L.VERDE, rot=(0, 0, 22.5), musgo=0.3, seed=3)
    # o que caiu: uma encostada na pilha, uma deitada mais longe
    L.seixo(m, "q1", 4.5, 0.5, 2.0, 6.0, 2.5, 6.0, L.PARDA, rot=(0, 0, 45), seed=4)
    L.seixo(m, "q2", 5.0, 0.0, -4.0, 4.5, 2.0, 4.0, L.VERDE, rot=(0, -22.5, 0), seed=5)
    f = (-0.5, 2.5, -5.0)
    _forro(m, "pocra", (-2.5, 0.0, -6.5), (1.5, 0.5, -3.5), L.PARDA, f, 0.8, 5.0)
    _forro(m, "face_p1", (-4.0, 0.5, -3.5), (2.0, 3.0, -3.0), L.CINZA, f, 0.85, 6.0)
    _vela(m, -0.5, 0.5, -5.0, h=2.0)


def model(m, face, variant):
    (cinco, alto, portal, caido)[variant](m)
