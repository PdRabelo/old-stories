"""Peça em obra (lote da ferraria). Investimento: de ofício. O metal sendo trabalhado na bigorna, em 4 estágios
(OFICIOS_FERRARIA 7): barra → barra alongada → lâmina bruta → lâmina. Mesma diagonal da espada curta, sem guarda nem
cabo: a espiga crua à mostra embaixo, carepa preta do fogo, marcas de martelo. O ícone é o ferro FRIO; o calor
(vermelho → branco) o jogo pinta por cima quando a peça está no braseiro ou na bigorna (O5).

Os estágios saem como variantes do mesmo item (META["variants"], propriedade oldstories:stage, registrada no Java na
O5); a lâmina do último estágio tem a mesma forma da lâmina da short_sword."""
import numpy as np

from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

STAGES = ["bar", "drawn", "rough", "blade"]
# O5 ("Fio de cabelo e racha", ficha art/forge/fichas/item_ferraria_estados.md): a propriedade oldstories:stage vale
# estágio + 4 × trincas (0 sem, 1 fios finos a partir da tensão 60, 2 racha aberta a partir de 80)
VARIANTS = STAGES + [f"{st}_crack" for st in STAGES] + [f"{st}_split" for st in STAGES]
HALF = {"bar": 2.8, "drawn": 1.3, "rough": 1.9, "blade": 2.2}          # meia largura do corpo, para a trinca
FENDA = (12, 12, 18)                                                  # o escuro de dentro da racha
META = dict(name="Peça em obra", name_en="Workpiece", kind="item", out="item/workpiece.png",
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


def _hairline(c, length, half, f, tilt):
    """Um fio fino em zigue-zague curto atravessando o corpo na fração f do comprimento, sem tocar a borda."""
    pts = []
    for k, side in enumerate((-0.75, -0.25, 0.25, 0.75)):
        q = BASE + (f + tilt * side) * length * S.D + (0.6 if k % 2 else -0.6) * S.D + side * half * S.P
        pts.append(S.pt(q))
    return c.path(pts, 0.42)


def _split(c, length, half, f):
    """A racha aberta: serrilhada, de borda a quase borda, mais larga no meio."""
    pts = []
    for k, side in enumerate((-1.05, -0.6, -0.15, 0.3, 0.75)):
        q = BASE + f * length * S.D + (0.8 if k % 2 else -0.8) * S.D + side * half * S.P
        pts.append(S.pt(q))
    return c.path(pts, 0.75)


def build(variant=0):
    stage = STAGES[variant % 4]
    cracks = variant // 4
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
    half = HALF[stage]
    if cracks == 1:                      # fios de cabelo, com um lume de metal vivo de um lado (lê no ferro escuro)
        lines = _hairline(c, length, half, 0.42, 0.025)
        if stage != "drawn":
            lines = lines | _hairline(c, length, half * 0.8, 0.68, -0.02)
        lines = lines & body
        p.mark(lines.shift(0, -1) & body - lines, 3)
        p.mark(lines, FENDA)
    elif cracks == 2:                    # racha aberta com a borda de metal vivo, e um fio
        split = _split(c, length, half, 0.5) & body
        p.mark(split.shift(0, -1) & body - split, 4)
        p.mark(split, FENDA)
        p.mark(_hairline(c, length, half * 0.8, 0.25, 0.02) & body, FENDA)
    return s
