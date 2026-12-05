"""Peça em obra (lote da ferraria). Investimento: de ofício. O metal sendo trabalhado na bigorna, em 4 estágios
(OFICIOS_FERRARIA 7): barra → barra alongada → lâmina bruta → lâmina. Mesma diagonal da espada curta, sem guarda nem
cabo: a espiga crua à mostra embaixo, carepa preta do fogo, marcas de martelo. O ícone é o ferro FRIO; o calor
(vermelho → branco) o jogo pinta por cima quando a peça está no braseiro ou na bigorna (O5).

Os estágios saem como variantes do mesmo item (META["variants"], propriedade oldstories:stage, registrada no Java na
O5); a lâmina do último estágio tem a mesma forma da lâmina da short_sword.

O5b-5 (revisão da ferraria, OFICIOS_FERRARIA seção 19): vira held3d. O 3D é o que aparece deitado no ninho do
braseiro, na bigorna e na bancada (o ícone fica no inventário e na moldura). Família `blade` (a única com receita
hoje); `head` e `plate` ganham arte quando tiverem receita.

O8-1 (revisão de 2026-12-05, OFICIOS_FERRARIA seção 23): a tensão saiu do jogo, e com ela as variantes de trinca e
de racha. Ficam só os 4 estágios."""
import numpy as np

from forge.color import shade
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

STAGES = ["bar", "drawn", "rough", "blade"]
VARIANTS = STAGES                                                     # a propriedade oldstories:stage = estágio
META = dict(name="Peça em obra", name_en="Workpiece", kind="held3d", out="item/workpiece.png",
            focus=(17, 15), silhouette="bar", compare=["iron_ingot", "iron_sword"],
            desc="Metal no meio do trabalho. Quente, só na tenaz.",
            variants=dict(property="oldstories:stage", names=VARIANTS))

TANG = ((6.0, 26.0), (12.4, 19.6))
BASE = np.array([12.4, 19.6])
SCALE_SPOTS = [(0.30, 0.6), (0.55, -0.7), (0.75, 0.3), (0.42, -0.2)]   # (fração do comprimento, lado)


def _body(c, stage):
    if stage == "bar":                   # barra grossa e curta, pontas retas
        a, b = BASE, BASE + 8.0 * S.D
        return c.poly([S.pt(a + 3.2 * S.P), S.pt(b + 3.2 * S.P), S.pt(b - 3.2 * S.P), S.pt(a - 3.2 * S.P)]), 8.0
    if stage == "drawn":                 # alongada, mais fina, ponta arredondada de martelo
        return c.taper(S.pt(BASE), S.pt(BASE + 15.5 * S.D), 1.5, 1.3, cap1=True), 15.5
    if stage == "rough":                 # lâmina bruta: já afina na ponta, borda torta
        blade = S.leaf_blade(c, S.pt(BASE), 18.0, 2.2, 6.5, belly=0.0)
        return blade, 18.0
    return S.leaf_blade(c, S.pt(BASE), 19.0, 2.6, 5.0, belly=0.2), 19.0


def _shape(c, stage):
    body, length = _body(c, stage)
    tang = c.capsule(*TANG, 0.9)
    return body, tang, length


def silhouettes():
    c = Canvas(32)
    return {k: _shape(c, k)[0] | _shape(c, k)[1] for k in STAGES}


def _fuller(c):
    """O sulco da lâmina pronta: um fio ao longo do meio (a short_sword foi refeita e não exporta mais o dela)."""
    return c.path([S.pt(BASE + 2.5 * S.D), S.pt(BASE + 13.5 * S.D)], 0.45)


def build(variant=0):
    stage = STAGES[variant]
    s = Sprite("workpiece", size=32, color="free", focus=META["focus"])
    c = s.c
    body, tang, length = _shape(c, stage)
    s.silhouette = silhouettes()[stage]
    raw = stage != "blade"
    ramp = S.FERRO_FORJA[:5] if raw else S.FERRO
    s.part("tang", tang - body, S.FERRO_FORJA[:4], material="metal_worn", axis=(0.707, -0.707), z=0)
    p = s.part("body", body, ramp, material="metal_worn" if raw else "metal", band=0.35,
               axis=(0.707, -0.707), z=1)
    if raw:                              # carepa do fogo: manchas pretas-azuladas
        scale = Mask(np.zeros((32, 32), bool))
        for f, side in SCALE_SPOTS:
            q = BASE + f * length * S.D + side * S.P
            scale = scale | c.ellipse(S.pt(q), 1.1)
        p.mark(scale & body, S.CAREPA)
    else:
        p.mark(_fuller(c) & body, -1)
    return s


# ---------------------------------------------------------------- modelo 3D (O5b-5)
# Em pé (+Y), a espiga embaixo (y -4..0) e o corpo de y=0 até LENGTH; as faces largas são norte/sul (±Z), que ficam
# para cima quando o jogo deita a peça. Mesmas rampas do ícone.
LENGTH = {"bar": 7.0, "drawn": 11.0, "rough": 12.5, "blade": 13.5}


def _post3d(stage, length):
    """Carepa (peça crua) ou o sulco (lâmina), nas faces largas."""
    def fn(c, f, lab):
        if c["face"] not in ("north", "south"):
            return lab
        X, Y = c["X"], c["Y"]
        lab = lab.copy()
        if stage != "blade":
            for frac, side in SCALE_SPOTS:
                m = (X - side) ** 2 + (Y - frac * length) ** 2 < 0.9
                lab[m] = shade(lab[m], -0.28)
        else:
            m = (np.abs(X) < 0.3) & (Y > 1.0) & (Y < length * 0.68)
            lab[m] = shade(lab[m], -0.16)
        return lab
    return fn


def model3d(variant=0):
    stage = STAGES[variant]
    length = LENGTH[stage]
    raw = stage != "blade"
    m = Model("workpiece", texture=64, k=2, color="free")
    m.bone("root")
    body = surface("metal_worn" if raw else "metal", S.FERRO_FORJA[:5] if raw else S.FERRO, span=(0, length),
                   band=0.35, post=_post3d(stage, length))
    m.box("root", "tang", (-0.5, -4, -0.5), (0.5, 0, 0.5), surface("metal_worn", S.FERRO_FORJA[:4], span=(-4, 0)))
    if stage == "bar":                   # barra grossa e curta
        m.box("root", "body", (-1.5, 0, -1), (1.5, 7, 1), body)
    elif stage == "drawn":               # alongada e fina, ponta arredondada
        m.box("root", "body", (-1, 0, -0.5), (1, 10, 0.5), body)
        m.box("root", "tip", (-0.5, 10, -0.5), (0.5, 11, 0.5), body)
    elif stage == "rough":               # lâmina bruta, afinando
        m.box("root", "body", (-1.5, 0, -0.5), (1.5, 8, 0.5), body)
        m.box("root", "tip0", (-1, 8, -0.5), (1, 10.5, 0.5), body)
        m.box("root", "tip1", (-0.5, 10.5, -0.5), (0.5, 12.5, 0.5), body)
    else:                                # a lâmina da espada curta, sem guarda nem cabo
        edge = surface("metal", S.FERRO, span=(0, length), band=0.7, band_width=0.5,
                       post=_post3d(stage, length))
        m.box("root", "body", (-1, 0, -0.5), (1, 10, 0.5), body)
        m.box("root", "edge_l", (-1.5, 0, -0.25), (-1, 10, 0.25), edge)
        m.box("root", "edge_r", (1, 0, -0.25), (1.5, 10, 0.25), edge)
        m.box("root", "tip0", (-1, 10, -0.25), (1, 12, 0.25), edge)
        m.box("root", "tip1", (-0.5, 12, -0.25), (0.5, 13.5, 0.25), edge)
    # a pega no meio da peça inteira: o jogo centra o modelo nesse ponto ao pousá-lo
    return dict(model=m, hold="held", grip=(0, (length - 4) / 2, 0), display=None)
