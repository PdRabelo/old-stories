"""Cajado do Véu (V3, lote A). Investimento: mágico. Haste de madeira de raiz, enrolamento de couro na
empunhadura, e a cabeça: garras de raiz que seguram um Cristal do Véu aceso (massa própria; nunca
uma ponta afilada sozinha, senão vira lança). Ícone 32x32 (build) e modelo 3D na mão (model3d), com as
mesmas rampas e materiais."""
import numpy as np

from forge.core import Model
from forge.elements import crystal, surface
from forge.pixel.core import Sprite, Canvas

META = dict(name="Cajado do Véu", name_en="Veil Staff", kind="held3d", out="item/veil_staff.png",
            focus=(24, 8), silhouette="garra", compare=["iron_sword", "blaze_rod", "amethyst_shard"],
            desc="Madeira de raiz presa a um Cristal do Véu. Arma de quem estuda a magia arcana.")
# Versão com HALO na mão (luz de verdade, como o sky_bell): textura parada, brilho desenhado pelo modelo.
# A versão com o cristal que pulsa na textura é veil_staff_pulse.py (teste do usuário: ficar com uma, ou
# reservar o halo para itens especiais e usar o pulso nos outros).

AX = np.array([0.707, -0.707])          # eixo do cajado: de baixo-esquerda para cima-direita
PERP = np.array([0.707, 0.707])
C = np.array([23.6, 8.4])               # centro do cristal


def _p(v):
    return tuple(float(x) for x in v)


def _crystal(c, half_len=6.0, half_w=3.3):
    tip, base = C + half_len * AX, C - half_len * 0.8 * AX
    s1, s2 = C + half_w * PERP + 0.6 * AX, C - half_w * PERP + 0.6 * AX
    return c.poly([_p(tip), _p(s1), _p(base), _p(s2)]), tip, base, s1, s2


def _shape(c, head="garra"):
    shaft = c.taper((3.4, 28.6), (18.6, 13.4), 1.15, 1.55)
    gem, tip, base, s1, s2 = _crystal(c)
    if head == "garra":
        claw_l = c.path([(18.0, 13.4), (16.4, 10.0), (16.9, 6.6), (19.0, 4.2), (20.8, 3.6)], 0.75)
        claw_r = c.path([(18.6, 14.0), (22.0, 15.6), (25.4, 15.1), (28.0, 12.9), (28.6, 11.0)], 0.75)
        claws = claw_l | claw_r | c.capsule((18.4, 13.8), _p(base + 0.6 * AX), 1.25)
    elif head == "anel":
        Y, X = np.mgrid[0:32, 0:32]
        d = np.hypot(X - C[0], Y - C[1])
        from forge.pixel.core import Mask
        claws = Mask((d >= 5.0) & (d <= 6.4)) | c.capsule((18.6, 13.4), _p(C - 5.6 * AX), 1.2)
    else:   # forquilha: duas pontas de raiz em Y, cristal no meio
        claws = c.path([(18.6, 13.4), (16.8, 8.0), (18.4, 4.2)], 0.9) | c.path([(18.6, 13.4), (24.0, 15.2), (27.8, 13.6)], 0.9)
    return shaft, claws, gem


def silhouettes():
    c = Canvas(32)
    out = {}
    for key in ("garra", "anel", "forquilha"):
        sh, cl, gem = _shape(c, key)
        out[key] = sh | cl | gem
    return out


# rampas sem a Tinta no começo: a sombra mais escura é a Raiz, não o quase preto
RAIZ = dict(base=["a", "b", "c", "d", "e"], chroma=0.85, light=0.0, hue=-6)
COURO_VEU = dict(base=["0", "t", "u"], chroma=0.7, light=0.02)
# cristal: do Véu profundo ao Lume, estendido até um quase branco frio no núcleo
CRISTAL = [(22, 62, 78), (38, 112, 126), (70, 172, 176), (140, 228, 214), (226, 254, 248)]


HALO_COLOR = (110, 236, 222)            # Lume do Véu
# halo: duas camadas no centro do cristal; a soma (aditiva) acende mais no meio
HALOS = [dict(center=(0, 20.5, 0), radius=6.2), dict(center=(0, 20.5, 0), radius=3.4)]
HALO_PULSE = dict(frames=24, frametime=5, pulse=0.18, flare=0.35)   # ciclo de 6 s: 3 respiros e uma onda mais forte


def build(t=0.0, pulse=0.0):
    s = Sprite("veil_staff", size=32, color="free", focus=META["focus"])
    c = s.c
    shaft, claws, gem = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("raiz", **RAIZ)
    s.ramp("couro_veu", **COURO_VEU)
    cristal = CRISTAL
    s.part("shaft", shaft, "raiz", material="wood", knots=2, axis=_p(AX), z=0, profile="round", depth=1.3)
    wrap = c.taper((5.2, 26.8), (9.4, 22.6), 1.55, 1.55) & c.taper((3.4, 28.6), (18.6, 13.4), 1.75, 2.0)
    s.part("wrap", wrap, "couro_veu", material="leather", period=1.6, slant=0.0, axis=_p(AX), z=1)
    s.part("claws", claws, "raiz", material="wood", freq=1.4, axis=_p(AX), z=2, sep="dark")
    gp = s.part("crystal", gem, cristal, material="crystal", core=0.35, pulse=pulse, axis=_p(AX), z=3, glow=True,
                facets=_facets(c), shine=((240, 255, 250), 2, (24, 5)))
    del gp
    return s


def _facets(c):
    """Quatro facetas do losango: as duas de cima-esquerda viradas para a luz."""
    gem, tip, base, s1, s2 = _crystal(c)
    ridge_long = c.halfplane(_p(base), _p(tip))          # lado esquerdo do eixo longo (cima-esquerda)
    ridge_cross = c.halfplane(_p(s1), _p(s2))
    return [(ridge_long & ridge_cross, (-0.55, -0.75, 0.9)), (ridge_long - ridge_cross, (-0.75, -0.2, 0.9)),
            (ridge_cross - ridge_long, (0.2, 0.7, 0.9)), (~ridge_long - ridge_cross, (0.6, 0.6, 0.8))]


# ---------------------------------------------------------------- modelo 3D na mão (FORJA_ITENS_V3 4.2)
def _claw(m, paint, side, axis, big=True):
    """Uma garra de raiz: sai do colar inclinada para fora, sobe e a ponta volta para dentro, segurando
    o cristal. side = +1/-1; axis = "x" (garras grandes, de frente: a silhueta do ícone) ou "z" (garras
    pequenas na frente e atrás, só para o volume; o perfil fica diferente da frente). Cada peça gira num
    eixo só, em 22,5 ou 45 (limite do formato)."""
    def P(a, y, b):                       # a = coordenada no eixo da garra, b = a outra horizontal
        return (a, y, b) if axis == "x" else (b, y, a)

    def box(name, a0, y0, b0, a1, y1, b1, piv=None, ang=0.0):
        lo, hi = P(min(a0, a1), y0, b0), P(max(a0, a1), y1, b1)
        rot = (0, 0, -ang * side) if axis == "x" else (ang * side, 0, 0)
        return m.box("root", f"claw_{axis}{'p' if side > 0 else 'n'}_{name}", lo, hi, paint,
                     pivot=P(*piv) if piv else None, rot=rot if ang else (0, 0, 0))
    s = side
    if big:
        box("a", s * 0.5, 13.5, -0.5, s * 1.5, 18.5, 0.5, piv=(s * 1.0, 13.5, 0), ang=45)      # abre para fora
        box("b", s * 3.5, 16.5, -0.5, s * 4.5, 21.5, 0.5)                                    # sobe
        box("c", s * 3.5, 21.0, -0.5, s * 4.5, 24.5, 0.5, piv=(s * 4.0, 21.0, 0), ang=-45)   # volta para dentro
    else:
        box("a", s * 0.5, 13.5, -0.5, s * 1.5, 17.0, 0.5, piv=(s * 1.0, 13.5, 0), ang=22.5)
        box("b", s * 1.75, 16.5, -0.5, s * 2.75, 19.0, 0.5)


def model3d(t=0.0, pulse=0.0, halo=True):
    """Em pé no +Y: a ponteira embaixo, a mão no enrolamento, o colar e as quatro garras de raiz em volta
    do cristal (girado 45° no Y: losango de frente, como no ícone). Inclinação na mão: display "staff"."""
    m = Model("veil_staff", texture=64, k=2, color="free")
    m.ramp("raiz", **RAIZ)
    m.ramp("couro_veu", **COURO_VEU)
    m.bone("root")
    wood = surface("wood", "raiz", span=(-11, 14.5), knots=2)
    m.box("root", "butt", (-1, -11, -1), (1, -10, 1), wood)
    m.box("root", "shaft_low", (-0.75, -10, -0.75), (0.75, -6, 0.75), wood)
    m.box("root", "wrap", (-1, -6, -1), (1, -1, 1),
          surface("leather", "couro_veu", span=(-6, -1), period=1.6, slant=0.0))
    m.box("root", "shaft_mid", (-0.75, -1, -0.75), (0.75, 9, 0.75), wood)
    m.box("root", "shaft_top", (-1, 9, -1), (1, 13, 1), wood)
    m.box("root", "collar", (-1.5, 13, -1.5), (1.5, 14.5, 1.5), surface("wood", "raiz", axis=(1, 0, 0), freq=1.4))
    claw = surface("wood", "raiz", span=(13.5, 25), freq=1.4)
    for side in (1, -1):
        _claw(m, claw, side, "x", big=True)
        _claw(m, claw, side, "z", big=False)
    gem = surface("crystal", CRISTAL, span=(14.5, 25.5), core=0.35, glow=True, pulse=pulse)
    m.box("root", "gem_base", (-1, 14.5, -1), (1, 15.5, 1), gem, pivot=(0, 14.5, 0), rot=(0, 45, 0), tags=("glow",))
    crystal(m, "root", "gem", (0, 15.5, 0), 10.0, 3.0, gem, tip=0.35, steps=3, yaw45=True)
    # 1ª pessoa: teste no jogo (2026-11-25) mostrou o cajado tomando boa parte da visão com a pose base
    # (escala 0,6, cabeça inclinada para o centro). Menor e mais em pé, para a cabeça ficar no canto direito.
    spec = dict(model=m, hold="staff", grip=(0, -3.5, 0),
                display={"firstperson_righthand": dict(rotation=[0, -30, 12], scale=0.42)})
    if halo:
        spec["halo"] = dict(halos=HALOS, color=HALO_COLOR, **HALO_PULSE)
    return spec
