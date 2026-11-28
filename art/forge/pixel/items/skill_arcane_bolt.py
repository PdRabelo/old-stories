"""Projétil Arcano (V3, lote D). Skill arcana de alvo único: um orbe de Véu com o núcleo de Lume aceso,
um anel inclinado que o envolve (arcano: anéis e losangos) e o rastro que vem de baixo à esquerda.
Conteúdo do ícone (layer do meio); a moldura "arcano" é outra camada (pixel/frames/arcano.py)."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Projétil Arcano", name_en="Arcane Bolt", kind="skill", frame="arcano",
            out="item/skill_arcane_bolt.png", focus=(18, 12), silhouette="anel",
            desc="Ícone de skill (arcana, alvo único): orbe de Véu com um fio de Lume no centro.")

VEU = [(20, 40, 70), (34, 86, 120), (58, 150, 170), (120, 214, 210), (214, 252, 244)]
RASTRO = [(30, 70, 110), (44, 120, 150), (80, 180, 190), (150, 230, 220)]
ANEL = [(80, 44, 130), (130, 80, 190), (182, 136, 236), (226, 204, 255)]
LUME = (240, 255, 250)

O = np.array([18.5, 12.5])          # centro do orbe
R = 5.6


def _ring(c, r=7.4, w=1.0):
    """Rune ring around the orb, flat (seen from the front): a circle with a gap where the trail comes
    in and a second gap opposite it, so it reads as a ring of runes, not a disc. Returns (back, front):
    the whole ring sits behind the orb; front is empty (kept for the silhouette options)."""
    d = np.hypot(c.X - O[0], c.Y - O[1])
    band = Mask(np.abs(d - r) <= w * 0.5 + 0.2)
    ang = np.degrees(np.arctan2(c.Y - O[1], c.X - O[0]))       # 135 = towards bottom-left (the trail)
    gaps = Mask((np.abs(ang - 135) < 22) | (np.abs(ang + 45) < 14))
    return band - gaps, c.empty()


def _shape(c, kind="anel"):
    orb = c.ellipse(tuple(O), R)
    trail = c.taper((5.5, 26.0), tuple(O), 0.6, 4.2)
    back, front = _ring(c) if kind == "anel" else (c.empty(), c.empty())
    return orb, trail, back, front


def silhouettes():
    c = Canvas(32)
    out = {}
    for k in ("anel", "liso"):
        orb, trail, back, front = _shape(c, k)
        out[k] = orb | trail | back | front
    return out


def _diamond(c, p, r):
    return Mask((np.abs(c.X - p[0]) + np.abs(c.Y - p[1])) <= r + 1e-6)


def build():
    s = Sprite("skill_arcane_bolt", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    orb, trail, back, front = _shape(c, META["silhouette"])
    # rastro: afina para trás; dois fios mais claros correndo por dentro dele
    t = s.part("trail", trail, RASTRO, material="cloth", folds=1.0, axis=(0.707, -0.707), z=0, cast=False)
    for off in (-1.2, 1.4):
        streak = c.capsule((6.5 + off, 25.0 + off), (14.0 + off * 0.6, 17.5 + off * 0.6), 0.5)
        t.mark(streak & trail, 1)
    s.part("ring_back", back, ANEL, profile="flat", z=1, cast=False, bias=0.05)
    s.part("orb", orb, VEU, profile="round", depth=2.2, z=2, sep="dark", shine=(LUME, 2, (16.5, 10.0)))
    # núcleo de Lume: brilha (a única luz do ícone)
    core = c.ellipse((18.0, 12.0), 2.1)
    s.part("core", core, [(170, 240, 228), (226, 255, 248), LUME], profile="round", depth=1.0, z=3,
           cast=False, outer=None, glow=True)
    s.part("ring_front", front, ANEL, profile="flat", z=4, cast=False, bias=0.15)
    # faíscas em losango ao longo do caminho
    for i, (p, r) in enumerate((((9.0, 15.0), 1.0), ((13.5, 25.0), 1.0), ((26.0, 22.5), 1.0))):
        s.part(f"spark{i}", _diamond(c, p, r), VEU, profile="flat", z=5, cast=False, bias=0.4)
    return s
