"""Picareta de coleta (lote B). Investimento: simples. Cabo de madeira, cabeça de ferro de duas pontas
levemente curvadas para o cabo. Não quebra bloco (o mundo é indestrutível): habilita a coleta nos pontos
de minério e cristal (FORJA_ITENS_V3 6.7). Ícone 32x32 e modelo 3D na mão, com as mesmas rampas."""
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Sprite

META = dict(name="Picareta de coleta", name_en="Harvesting Pick", kind="held3d", out="item/harvest_pick.png",
            focus=(21, 11), silhouette="curva", compare=["iron_pickaxe", "stone_pickaxe"],
            harvest=dict(tool="pickaxe", tier=1), **{"class": "harvest_tool"},
            desc="Ferro comum e cabo de freixo. Tira minério e cristal da rocha sem derrubar nada.")

HANDLE = ((4.6, 27.4), (21.0, 11.0))
HEAD_C = (21.0, 11.0)


def _shape(c, curve=1.5, reach=10.0, thick=2.4):
    # cabeça perpendicular ao cabo; as pontas descem um pouco na direção do cabo (curva da picareta)
    d = (0.707, 0.707)
    back = (-0.707 * curve, 0.707 * curve)
    e1 = (HEAD_C[0] - d[0] * reach + back[0], HEAD_C[1] - d[1] * reach + back[1])
    e2 = (HEAD_C[0] + d[0] * reach + back[0], HEAD_C[1] + d[1] * reach + back[1])
    head = c.taper(HEAD_C, e1, thick, 0.5) | c.taper(HEAD_C, e2, thick, 0.5)
    collar = c.ellipse(HEAD_C, 2.0)
    handle = c.capsule(*HANDLE, 1.15)
    return head, collar, handle


def silhouettes():
    c = Canvas(32)
    out = {}
    for key, kw in {"curva": {}, "reta": dict(curve=0.0), "pesada": dict(thick=3.2, reach=8.5)}.items():
        h, k, s = _shape(c, **kw)
        out[key] = h | k | s
    return out


FERRO = [(36, 40, 54), (62, 68, 86), (100, 108, 126), (150, 158, 172), (205, 210, 218), (240, 242, 245)]
FREIXO = dict(base="terra", chroma=0.85, light=0.04)


def build():
    s = Sprite("harvest_pick", size=32, color="free", focus=META["focus"])
    c = s.c
    head, collar, handle = _shape(c)
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("freixo", **FREIXO)
    s.part("handle", handle, "freixo", material="wood", axis=(0.707, -0.707), z=0)
    s.part("head", head, FERRO, material="metal", band=0.45, band_width=0.4, axis=(0.707, 0.707), z=1)
    s.part("collar", collar, FERRO[:5], material="metal", z=2, profile="round", depth=1.2, sep="dark")
    return s


# ---------------------------------------------------------------- modelo 3D na mão
def model3d():
    """Alinhada ao +Y: cabo em pé, a cabeça atravessada no topo ao longo do X. A inclinação na mão vem do
    display (hold="blade", como a espada)."""
    m = Model("harvest_pick", texture=64, k=2, color="free")
    m.ramp("freixo", **FREIXO)
    m.bone("root")
    m.box("root", "handle", (-0.75, -6, -0.75), (0.75, 9, 0.75),
          surface("wood", "freixo", span=(-6, 9)))
    head = surface("metal", FERRO, axis=(1, 0, 0), span=(-7, 7), band=0.45, band_width=0.4)
    m.box("root", "socket", (-1.5, 8.5, -1.25), (1.5, 11.5, 1.25), surface("metal", FERRO[:5], band=0.5))
    m.box("root", "arm_l", (-5, 9, -0.75), (-1.5, 11, 0.75), head)
    m.box("root", "arm_r", (1.5, 9, -0.75), (5, 11, 0.75), head)
    # pontas: descem um degrau (a curva da cabeça) e afinam
    m.box("root", "tip_l", (-6.5, 8.5, -0.5), (-5, 10.5, 0.5), head)
    m.box("root", "tip_r", (5, 8.5, -0.5), (6.5, 10.5, 0.5), head)
    m.box("root", "point_l", (-7, 8, -0.25), (-6.5, 9.5, 0.25), head)
    m.box("root", "point_r", (6.5, 8, -0.25), (7, 9.5, 0.25), head)
    return dict(model=m, hold="blade", grip=(0, -3, 0), display=None)
