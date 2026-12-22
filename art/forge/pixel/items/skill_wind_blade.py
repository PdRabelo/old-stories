"""Lâmina de Vento (V3). Skill de ar do Mago: a lua crescente voando para o alto à direita, fio claro na frente, com
correntes que saem dela para trás e uma que se enrola. Conteúdo do ícone; a moldura "vento" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Lâmina de Vento", name_en="Wind Blade", kind="skill", frame="vento", out="item/skill_wind_blade.png",
            focus=(22, 10), silhouette="lua",
            desc="Ícone de skill (Mago, ar): lua crescente de ar com correntes atrás.")

AR = [(44, 84, 78), (92, 146, 130), (154, 200, 180), (212, 236, 220), (250, 255, 250)]
CORRENTE = [(50, 92, 84), (92, 146, 128), (150, 198, 176), (214, 240, 226)]


def _disc(c, p, r):
    return Mask(np.hypot(c.X - p[0], c.Y - p[1]) <= r)


def _shape(c, kind="lua"):
    if kind == "lua":
        outer, inner = _disc(c, (14.4, 17.2), 11.6), _disc(c, (10.3, 21.3), 12.0)
    else:                       # "fina": mais aberta e mais delgada
        outer, inner = _disc(c, (12.0, 19.0), 14.5), _disc(c, (9.6, 21.4), 14.4)
    blade = (outer - inner) & c.rect(4, 4, 27, 27)
    trails = [c.taper((5.5, 18.5), (14.5, 10.5), 0.45, 1.0), c.taper((14.5, 25.5), (21.0, 16.5), 0.45, 1.0)]
    curl = c.path([(18.6, 13.4), (15.4, 17.6), (13.4, 21.6), (10.6, 24.4), (7.4, 23.6), (6.6, 20.8), (8.6, 18.8), (10.8, 19.6), (10.6, 21.4)], 0.55)
    return blade, trails, curl


def silhouettes():
    c = Canvas(32)
    out = {}
    for k in ("lua", "fina"):
        blade, trails, curl = _shape(c, k)
        out[k] = blade | trails[0] | trails[1] | curl
    return out


def build():
    s = Sprite("skill_wind_blade", size=32, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    blade, trails, curl = _shape(c, META["silhouette"])
    for i, t in enumerate(trails):
        s.part(f"trail{i}", t - blade, CORRENTE, profile="flat", z=0, cast=False, bias=0.0, outer=None)
    s.part("curl", curl - blade, CORRENTE, profile="flat", z=1, cast=False, bias=0.2, outer=None)
    b = s.part("blade", blade, AR, profile="flat", z=2, cast=False)
    # do fio (fora, quase branco) para dentro (musgo): a luz da lâmina vem do gume, não de cima
    d = 11.6 - np.hypot(c.X - 14.4, c.Y - 17.2)
    b.mark(blade & Mask(d < 1.5), 2)
    b.mark(blade & Mask(d > 3.4), -1)
    return s
