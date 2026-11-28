"""Peça em obra (lote da ferraria). Investimento: de ofício. O metal sendo trabalhado na bigorna, em 4 estágios
(OFICIOS_FERRARIA 7): barra → barra alongada → lâmina bruta → lâmina. Mesma diagonal da espada curta, sem guarda nem
cabo: a espiga crua à mostra embaixo, carepa preta do fogo, marcas de martelo. O ícone é o ferro FRIO; o calor
(vermelho → branco) o jogo pinta por cima quando a peça está no braseiro ou na bigorna (O5).

Os estágios saem como variantes do mesmo item (META["variants"], propriedade oldstories:stage, registrada no Java na
O5); a lâmina do último estágio tem a mesma forma da lâmina da short_sword."""
import numpy as np

from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S
from forge.pixel.items import short_sword as sword

STAGES = ["bar", "drawn", "rough", "blade"]
META = dict(name="Peça em obra", name_en="Workpiece", kind="item", out="item/workpiece.png",
            focus=(17, 15), silhouette="bar", compare=["iron_ingot", "iron_sword"],
            desc="Metal no meio do trabalho. Quente, só na tenaz.",
            variants=dict(property="oldstories:stage", names=STAGES))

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
        p.mark(sword.fuller(c), -1)
    return s
