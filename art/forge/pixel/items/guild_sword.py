"""Espada da Guilda (V3, lote A). Investimento: simples. Ferro comum, empunhadura de couro enrolado,
guarda reta de ferro escuro, pomo redondo. Ícone 32x32 (build) e modelo 3D na mão (model3d), com as mesmas
rampas e os mesmos materiais: os dois são o mesmo objeto."""
from forge.color import shade
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Sprite, Canvas

META = dict(name="Espada da Guilda", name_en="Guild Sword", kind="held3d", out="item/guild_sword.png",
            focus=(11, 20), silhouette="reta", compare=["iron_sword", "stone_sword"],
            desc="Ferro comum, guarda reta, cabo de couro. A arma de quem está começando.")

# eixo da lâmina na diagonal; a mão fica embaixo à esquerda (como o item/handheld do vanilla)
TIP, BASE = (29.2, 2.2), (12.6, 18.8)
GUARD_C = (11.2, 20.2)
GRIP = ((10.0, 21.6), (5.6, 26.0))
POMMEL = (4.0, 27.6)


def _shape(c, blade_w=2.45, guard=5.6, tip_len=5.0):
    tipstart = (TIP[0] - tip_len * 0.707, TIP[1] + tip_len * 0.707)
    blade = c.taper(BASE, tipstart, blade_w, blade_w * 0.86) | c.taper(tipstart, TIP, blade_w * 0.86, 0.0)
    g = guard * 0.707                       # guarda perpendicular à lâmina: direção (1, 1)
    guard_m = c.capsule((GUARD_C[0] - g, GUARD_C[1] - g), (GUARD_C[0] + g, GUARD_C[1] + g), 1.35)
    grip = c.capsule(*GRIP, 1.2)
    pommel = c.ellipse(POMMEL, 1.75)
    return blade, guard_m, grip, pommel


def silhouettes():
    c = Canvas(32)
    out = {}
    for key, kw in {"reta": {}, "larga": dict(blade_w=2.3, guard=4.2), "fina": dict(blade_w=1.4, guard=6.0, tip_len=7)}.items():
        b, g, h, p = _shape(c, **kw)
        out[key] = b | g | h | p
    return out


# ferro da casa estendido até o quase branco do fio polido (rampa explícita: a da casa para em "Fio")
FERRO = [(36, 40, 54), (62, 68, 86), (100, 108, 126), (150, 158, 172), (205, 210, 218), (240, 242, 245)]
GUARDA = [(30, 32, 44), (52, 56, 72), (84, 90, 108), (128, 134, 150), (176, 181, 192)]
COURO = dict(base="terra", chroma=0.9, light=-0.02)


def build():
    s = Sprite("guild_sword", size=32, color="free", focus=META["focus"])
    c = s.c
    blade, guard, grip, pommel = _shape(c)
    s.silhouette = silhouettes()[META["silhouette"]]
    ferro, guarda = FERRO, GUARDA
    s.ramp("couro", **COURO)
    s.part("blade", blade, ferro, material="metal", band=0.42, band_width=0.4, axis=(0.707, -0.707), z=1)
    # sulco central do fio: linha escura da guarda até dois terços da lâmina
    s.parts[-1].mark(c.capsule((14.2, 17.2), (22.0, 9.4), 0.3), -1)
    s.part("grip", grip, "couro", material="leather", period=2.2, slant=0.0, axis=(0.707, -0.707), z=0)
    s.part("guard", guard, guarda, material="metal", band=0.5, axis=(0.707, 0.707), z=2, sep="dark")
    s.part("pommel", pommel, guarda, material="metal", z=3, profile="round", depth=1.4,
           shine=((236, 236, 240), 1, (3, 26)))
    return s


# ---------------------------------------------------------------- modelo 3D na mão (FORJA_ITENS_V3 4.2)
BLADE_SPAN = (0.0, 13.5)


def _fuller(c, f, lab):
    """Sulco central do fio nas faces largas, da guarda até dois terços da lâmina (como o ícone)."""
    if c["face"] not in ("north", "south"):
        return lab
    m = (abs(c["X"]) < 0.3) & (c["Y"] < 9.0)
    lab = lab.copy()
    lab[m] = shade(lab[m], -0.16)
    return lab


def model3d():
    """Alinhada ao +Y: lâmina para cima, a guarda em y=0, a mão no meio do cabo. A inclinação na mão vem
    do display (hold="blade")."""
    m = Model("guild_sword", texture=64, k=2, color="free")
    m.ramp("couro", **COURO)
    m.bone("root")
    blade = surface("metal", FERRO, span=BLADE_SPAN, band=0.42, band_width=0.4, post=_fuller)
    edge = surface("metal", FERRO, span=BLADE_SPAN, band=0.7, band_width=0.5)
    m.box("root", "blade", (-1, 0, -0.5), (1, 11, 0.5), blade)
    m.box("root", "edge_l", (-1.5, 0, -0.25), (-1, 11, 0.25), edge)
    m.box("root", "edge_r", (1, 0, -0.25), (1.5, 11, 0.25), edge)
    m.box("root", "tip0", (-1, 11, -0.25), (1, 12.5, 0.25), edge)
    m.box("root", "tip1", (-0.5, 12.5, -0.25), (0.5, 13.5, 0.25), edge)
    guard = surface("metal", GUARDA, axis=(1, 0, 0), band=0.5)
    m.box("root", "guard", (-3.5, -1, -1), (3.5, 0, 1), guard)
    m.box("root", "guard_l", (-4, -1.5, -1), (-3.5, 0.5, 1), guard)
    m.box("root", "guard_r", (3.5, -1.5, -1), (4, 0.5, 1), guard)
    m.box("root", "grip", (-0.75, -5, -0.75), (0.75, -1, 0.75),
          surface("leather", "couro", span=(-5, -1), period=2.2, slant=0.0))
    pom = surface("metal", GUARDA, span=(-7, -5))
    m.box("root", "pommel", (-1.25, -6.5, -1.25), (1.25, -5, 1.25), pom)
    m.box("root", "pommel_cap", (-0.75, -7, -0.75), (0.75, -6.5, 0.75), pom)
    return dict(model=m, hold="blade", grip=(0, -3, 0), display=None)
