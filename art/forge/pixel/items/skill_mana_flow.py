"""Fluxo de Mana (V3). Passiva do Mago: uma gota clara e dois fios de runas correndo em roda dela, um atrás do outro, sem parar: é a
mana que volta. Gota leitosa e violeta (a do Molhado é azul e de vidro). Fio cruzando na frente da gota foi tentado: leu barco, depois
xícara. Conteúdo do ícone; a moldura "arcano" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import CLARO, RUNA, VIOLETA, fita, losango

META = dict(name="Fluxo de Mana", name_en="Mana Flow", kind="skill", frame="arcano", out="item/skill_mana_flow.png",
            focus=(14, 15), silhouette="gota", desc="Ícone de skill (Mago, passiva): gota clara com um fio de runas subindo em volta.")


O = (15.5, 15.6)


def _fio(c, g0, g1):
    """Fio que corre de g0 a g1 graus em volta da gota, engrossando da cauda para a cabeça."""
    t = np.radians(np.linspace(g0, g1, 9))
    return fita(c, [(O[0] + 10.2 * np.cos(a), O[1] + 10.2 * np.sin(a)) for a in t], np.linspace(0.35, 1.25, 9))


def _shape(c):
    gota = c.ellipse((15.5, 17.8), (5.3, 5.0)) | c.poly([(15.9, 6.8), (19.2, 12.6), (20.5, 16.0), (10.5, 16.0), (12.0, 12.6), (14.4, 9.8)])
    fios = [_fio(c, 40, 172), _fio(c, 220, 352)]
    contas = [losango(c, (round(O[0] + 10.2 * np.cos(a)), round(O[1] + 10.2 * np.sin(a))), 2) for a in np.radians([180, 360])]
    return gota, fios, contas


def silhouettes():
    gota, fios, contas = _shape(Canvas(32))
    m = gota
    for f in fios + contas:
        m = m | f
    return {"gota": m}


def build():
    s = Sprite("skill_mana_flow", size=32, color="free", focus=META["focus"], max_colors=22)
    c = s.c
    s.silhouette = silhouettes()["gota"]
    gota, fios, contas = _shape(c)
    ang = np.degrees(np.arctan2(c.Y - O[1], c.X - O[0]))
    for i, f in enumerate(fios):
        p = s.part(f"fio{i}", f, RUNA, profile="flat", z=0, cast=False, bias=-0.2)
        p.mark(f & Mask(ang % 24 < 7), VIOLETA[0])                      # cortes: o fio é feito de runas
    for i, k in enumerate(contas):
        s.part(f"cabeca{i}", k, RUNA, profile="round", z=3, cast=False, bias=0.35)
    s.part("gota", gota, VIOLETA[2:] + [CLARO], profile="round", depth=1.9, z=2, bias=0.02)
    s.touch(c.at((13, 15), (12, 16), (12, 17), (13, 16), (14, 11)), CLARO)
    return s
