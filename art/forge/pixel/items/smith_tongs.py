"""Tenaz (lote da ferraria). Investimento: de ofício. Dois braços de ferro escurecido pelo fogo que se cruzam num
rebite e fecham em bico; os cabos abrem um pouco embaixo. Única forma de segurar metal quente (OFICIOS_FERRARIA 7):
fica na mão a forja inteira, por isso tem 3D."""
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Tenaz", name_en="Smithing Tongs", kind="held3d", out="item/smith_tongs.png",
            focus=(18, 14), silhouette="bico", compare=["shears", "iron_pickaxe"],
            desc="Segura o metal quente entre o braseiro, a bigorna e o barril. Sem ela, a mão queima.")

RIVET = (17.6, 14.4)


def _shape(c, kind="bico"):
    if kind == "bico":
        arm_a = c.path([(2.4, 21.6), (9.6, 18.0), RIVET, (22.0, 8.6), (27.8, 3.6)], 1.0)
        arm_b = c.path([(10.4, 29.6), (14.0, 22.4), RIVET, (23.4, 11.2), (28.4, 5.2)], 1.0)
        jaw = c.ellipse((24.4, 8.6), (2.2, 2.2)) - c.ellipse((24.4, 8.6), (1.0, 1.0))
    elif kind == "boca":
        arm_a = c.path([(3.6, 25.0), (11.0, 19.6), RIVET, (21.0, 8.4), (27.4, 3.6)], 0.95)
        arm_b = c.path([(7.0, 28.4), (12.6, 21.2), RIVET, (24.0, 12.0), (28.6, 7.4)], 0.95)
        jaw = c.empty()
    else:   # reta: cabos paralelos
        arm_a = c.path([(4.6, 26.0), RIVET, (27.6, 4.0)], 0.95)
        arm_b = c.path([(6.0, 27.4), RIVET, (27.2, 5.0)], 0.95)
        jaw = c.empty()
    rivet = c.ellipse(RIVET, 1.7)
    return arm_a, arm_b, jaw, rivet


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("bico", "boca", "reta")}


def build():
    s = Sprite("smith_tongs", size=32, color="free", focus=META["focus"])
    c = s.c
    arm_a, arm_b, jaw, rivet = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.part("arm_b", arm_b, S.FERRO_FORJA[:5], material="metal_worn", axis=(0.707, -0.707), z=0)
    pa = s.part("arm_a", arm_a | jaw, S.FERRO_FORJA[:5], material="metal_worn", axis=(0.707, -0.707), z=1,
                sep="dark")
    pa.mark(c.capsule((22.4, 9.6), (27.4, 4.4), 1.4) & (arm_a | jaw), -1)   # o bico, mais preto de fogo
    s.part("rivet", rivet, S.GUARDA, material="metal", z=2, profile="round", depth=1.2,
           shine=((220, 224, 232), 1, (17, 13)))
    return s


# ---------------------------------------------------------------- modelo 3D na mão
def model3d():
    """Em pé (+Y): o bico em cima, rebite em y=5, os cabos retos e paralelos embaixo com uma fresta (o formato só
    gira em 22,5°, e dois braços abertos assim liam como compasso). Os braços ficam em z diferentes, um na frente do
    outro, como uma tenaz de verdade."""
    m = Model("smith_tongs", texture=64, k=2, color="free")
    m.bone("root")
    iron = surface("metal_worn", S.FERRO_FORJA[:5], span=(-7, 13))
    burnt = surface("metal_worn", S.FERRO_FORJA[:4], span=(5, 13))
    m.box("root", "jaw_l", (-1.0, 6, -0.5), (-0.5, 11.5, 0), burnt)
    m.box("root", "jaw_r", (0.5, 6, 0), (1.0, 11.5, 0.5), burnt)
    m.box("root", "bit_l", (-0.5, 11, -0.5), (0, 13, 0), burnt)
    m.box("root", "bit_r", (0, 11, 0), (0.5, 13, 0.5), burnt)
    m.box("root", "handle_l", (-1.5, -7, -0.5), (-0.5, 4, 0), iron)
    m.box("root", "handle_r", (0.5, -7, 0), (1.5, 4, 0.5), iron)
    m.box("root", "rivet", (-1.5, 4, -1.0), (1.5, 6, 1.0), surface("metal", S.GUARDA, band=0.5))
    return dict(model=m, hold="blade", grip=(0, -2, 0), display=None)
