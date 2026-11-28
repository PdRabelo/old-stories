"""Espada curta de ferro (lote da ferraria, O3 de docs/OFICIOS_FERRARIA.md). Investimento: de ofício. A arma que o
ferreiro faz do minério ao cabo: mais curta e mais larga que a Espada da Guilda, lâmina em folha, guarda reta curta
de ferro escuro, cabo de couro e pomo redondo. Ícone 32x32 e modelo 3D na mão, com as mesmas rampas.
A versão de ferro velado (veiled_short_sword.py) reaproveita esta forma."""
from forge.color import shade
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items import _smithy as S

META = dict(name="Espada curta de ferro", name_en="Iron Short Sword", kind="held3d", out="item/short_sword.png",
            focus=(12, 20), silhouette="folha", compare=["iron_sword", "guild_sword"],
            desc="Feita à mão numa forja de vila. Curta, larga e com a marca de quem a forjou.")

BASE = (13.2, 18.8)                      # onde a lâmina encontra a guarda
GUARD_C = (11.8, 20.2)
GRIP = ((10.6, 21.4), (6.8, 25.2))
POMMEL = (5.2, 26.8)


def _shape(c, kind="folha"):
    if kind == "folha":
        blade = S.leaf_blade(c, BASE, 19.0, 2.6, 5.0, belly=0.2)
    elif kind == "reta":
        blade = S.leaf_blade(c, BASE, 18.0, 2.5, 3.5, belly=0.0)
    else:                                # larga
        blade = S.leaf_blade(c, BASE, 16.5, 3.1, 4.5, belly=0.12)
    g = 4.4 * 0.707
    guard = c.capsule((GUARD_C[0] - g, GUARD_C[1] - g), (GUARD_C[0] + g, GUARD_C[1] + g), 1.3)
    grip = c.capsule(*GRIP, 1.25)
    pommel = c.ellipse(POMMEL, 1.9)
    return blade, guard, grip, pommel


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("folha", "reta", "larga")}


def fuller(c, length=10.0, r=0.35):
    """Sulco central: da guarda até metade da lâmina."""
    a = (BASE[0] + 1.2 * 0.707, BASE[1] - 1.2 * 0.707)
    b = (BASE[0] + length * 0.707, BASE[1] - length * 0.707)
    return c.capsule(a, b, r)


def paint(s, blade_ramp, pulse=None, band=0.42):
    c = s.c
    blade, guard, grip, pommel = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("couro", **S.COURO)
    bp = s.part("blade", blade, blade_ramp, material="metal", band=band, band_width=0.4, axis=(0.707, -0.707), z=1)
    if pulse is None:
        bp.mark(fuller(c), -1)
    s.part("grip", grip, "couro", material="leather", period=2.2, slant=0.0, axis=(0.707, -0.707), z=0)
    s.part("guard", guard, S.GUARDA, material="metal", band=0.5, axis=(0.707, 0.707), z=2, sep="dark")
    s.part("pommel", pommel, S.GUARDA, material="metal", z=3, profile="round", depth=1.4,
           shine=((236, 236, 240), 1, (4, 25)))
    return s


def build():
    s = Sprite("short_sword", size=32, color="free", focus=META["focus"])
    return paint(s, S.FERRO)


# ---------------------------------------------------------------- modelo 3D na mão
BLADE_SPAN = (0.0, 10.5)


def _fuller(c, f, lab):
    if c["face"] not in ("north", "south"):
        return lab
    m = (abs(c["X"]) < 0.3) & (c["Y"] < 6.0)
    lab = lab.copy()
    lab[m] = shade(lab[m], -0.16)
    return lab


def blade_boxes(m, blade, edge):
    """Lâmina curta e larga: corpo de 2,5 px, fios de 0,5, ponta em dois degraus."""
    m.box("root", "blade", (-1.25, 0, -0.5), (1.25, 8.5, 0.5), blade)
    m.box("root", "edge_l", (-1.75, 0.5, -0.25), (-1.25, 8, 0.25), edge)
    m.box("root", "edge_r", (1.25, 0.5, -0.25), (1.75, 8, 0.25), edge)
    m.box("root", "tip0", (-1, 8.5, -0.25), (1, 9.5, 0.25), edge)
    m.box("root", "tip1", (-0.5, 9.5, -0.25), (0.5, 10.5, 0.25), edge)


def hilt_boxes(m):
    guard = surface("metal", S.GUARDA, axis=(1, 0, 0), band=0.5)
    m.box("root", "guard", (-3, -1, -1), (3, 0, 1), guard)
    m.box("root", "grip", (-0.75, -4.5, -0.75), (0.75, -1, 0.75),
          surface("leather", "couro", span=(-4.5, -1), period=2.2, slant=0.0))
    pom = surface("metal", S.GUARDA, span=(-6.5, -4.5))
    m.box("root", "pommel", (-1.25, -6, -1.25), (1.25, -4.5, 1.25), pom)
    m.box("root", "pommel_cap", (-0.75, -6.5, -0.75), (0.75, -6, 0.75), pom)


def model3d():
    """Alinhada ao +Y: lâmina para cima, guarda em y=0. Inclinação na mão pelo display (hold="blade")."""
    m = Model("short_sword", texture=64, k=2, color="free")
    m.ramp("couro", **S.COURO)
    m.bone("root")
    blade_boxes(m, surface("metal", S.FERRO, span=BLADE_SPAN, band=0.42, band_width=0.4, post=_fuller),
                surface("metal", S.FERRO, span=BLADE_SPAN, band=0.7, band_width=0.5))
    hilt_boxes(m)
    return dict(model=m, hold="blade", grip=(0, -2.75, 0), display=None)
