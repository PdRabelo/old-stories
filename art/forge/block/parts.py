"""Biblioteca de partes das peças de bloco (docs/FORJA_ITENS_V3.md 5.7.2b): funções que acrescentam cubos
prontos ao Model, cada uma com material e detalhe padrão bons. Uma peça nova = escolher partes, posicionar,
trocar material quando fizer sentido. Medidas em px do bloco, no referencial de autoria de pieces.py (origem
no centro do chão, frente para o norte -Z). Todas devolvem a lista de cubos (algumas, um dict com pontos
úteis, como a ponta do suporte onde a corrente pendura).

Regra de grade: tamanhos múltiplos de 1/k (k=1: 1 px; k=2: 0,5 px). As partes arredondam sozinhas.

Paletas da casa (RGB, escuro -> claro), prontas para surface():
    WOOD_DARK  carvalho escuro (toras, vigas, molduras)   WOOD_LIGHT  tábua clara desbotada (tampo, placa)
    BARK       casca escura                                RINGS       anéis da ponta cortada
    IRON       ferro batido (suporte, gaiola, aro)         BRASS       latão (detalhe, rebite nobre)
    GLOW_WARM  luz de vela/lanterna (com brilho)           GLASS_COOL  vidro frio
    PAINT_DARK tinta quase preta de placa                  PAINT_RED   tinta vermelha gasta
    PLASTER    reboco claro                                STONE_IMP   pedra imperial (cinza-azulada)

Partes (cada uma com o desenho em ASCII no docstring):
    board, plank_panel, deck, post, turned, log, ring, staves (+ stave_segments, radius_at), hoop, lid,
    rings_paint (+ rings_field), banded, bracket, chain, hanging_sign, cage, pane, roof_cap, legs, molding, fluted, rivets, nails
"""
from __future__ import annotations

import math

import numpy as np

from forge.elements import surface

from .pieces import caps, decal

WOOD_DARK = [(30, 20, 14), (48, 32, 22), (70, 48, 32), (96, 68, 46), (124, 92, 64)]
WOOD_LIGHT = [(78, 58, 42), (112, 86, 62), (148, 118, 88), (182, 152, 116), (210, 186, 150)]
BARK = [(24, 18, 14), (40, 30, 24), (58, 44, 34), (78, 60, 46), (98, 78, 60)]
RINGS = [(88, 58, 34), (122, 86, 52), (154, 116, 74), (184, 148, 100), (210, 180, 132)]
IRON = [(22, 22, 28), (40, 40, 48), (62, 62, 72), (94, 94, 104), (138, 138, 148)]
BRASS = [(64, 40, 18), (108, 74, 30), (156, 116, 48), (202, 164, 80), (236, 210, 140)]
GLOW_WARM = [(150, 70, 20), (214, 120, 40), (246, 172, 70), (255, 214, 128), (255, 242, 200)]
GLASS_COOL = [(40, 62, 74), (66, 96, 110), (104, 140, 152), (150, 186, 194), (206, 228, 232)]
PAINT_DARK = [(16, 14, 16), (28, 24, 26), (44, 38, 40), (62, 54, 56), (84, 74, 74)]
PAINT_RED = [(70, 20, 18), (106, 32, 26), (140, 48, 36), (170, 72, 52), (196, 104, 80)]
PLASTER = [(150, 142, 128), (180, 172, 156), (206, 198, 182), (226, 220, 206), (242, 238, 228)]
STONE_IMP = [(46, 50, 60), (70, 76, 88), (98, 104, 116), (128, 134, 144), (160, 166, 174)]

RING_INSET = 1.0 / 32     # px: recuo das pontas das tábuas diagonais do ring (contra z-fighting; ~0,002 bloco)
BRACE_ROT = -45          # conferido: Rx(-45) leva o topo para -Z (fora da parede), pé na parede
_AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}


def g(m):
    """O menor passo da grade do modelo (1 px em k=1, 0,5 px em k=2)."""
    return 1.0 / m.k


def q(m, x, minimum=True):
    """Arredonda para a grade do modelo (e nunca abaixo de um passo, se minimum)."""
    s = g(m)
    v = round(x / s) * s
    return max(s, v) if minimum else v


def wood(ramp=WOOD_LIGHT, axis="x", **kw):
    """Madeira com veio ao longo do eixo."""
    kw.setdefault("wear", 0.15)
    return surface("wood", ramp, axis=_AXES[axis], **kw)


def iron(ramp=IRON, axis="y", **kw):
    """Ferro batido (metal_forged)."""
    return surface("metal_forged", ramp, axis=_AXES[axis], **kw)


def _box_along(m, bone, name, axis, a0, a1, c1, c2, paint, **kw):
    """Caixa ao longo de `axis` de a0 a a1, com (c1, c2) = intervalos nos outros dois eixos, na ordem x, y, z
    sem o eixo principal."""
    other = [a for a in "xyz" if a != axis]
    lo, hi = {axis: a0}, {axis: a1}
    lo[other[0]], hi[other[0]] = c1
    lo[other[1]], hi[other[1]] = c2
    return m.box(bone, name, (lo["x"], lo["y"], lo["z"]), (hi["x"], hi["y"], hi["z"]), paint, **kw)


# ============================================================================ madeira

def board(m, bone, name, x0, y0, x1, y1, z=0.0, thick=1.0, paint=None, front=None, chamfer=True):
    """Tábua chapada no plano XY com a frente para o norte (placa, painel, tampa).

         vista de frente              corte (k=2, chamfer)
        +------------------+          z -->
        |+----------------+|           .##     # = fundo (x0..x1, espessura thick - 0,5)
        ||    `front`     ||           ###     . = frente rebaixada nas bordas (chanfro de 0,5)
        |+----------------+|           .##
        +------------------+

    paint: madeira do corpo (padrão: tábua clara, veio em X); front: pintura só da face da frente (ex.:
    decal(paint, emblema)). Em k=1 o chanfro vira só pintura (tábua inteira de 1 px).
    Ex.: board(m, "root", "plate", -5, 6, 5, 13, z=2, thick=1, front=decal(p, emblema))"""
    p = paint or wood(WOOD_LIGHT, "x")
    f = front or p
    s = g(m)
    if chamfer and m.k >= 2 and thick > s and x1 - x0 > 2 * s and y1 - y0 > 2 * s:
        return [m.box(bone, f"{name}_back", (x0, y0, z + s), (x1, y1, z + thick), p),
                m.box(bone, f"{name}_face", (x0 + s, y0 + s, z), (x1 - s, y1 - s, z + s), f)]
    return [m.box(bone, name, (x0, y0, z), (x1, y1, z + thick), f)]


def plank_panel(m, bone, name, x0, y0, x1, y1, z=0.0, thick=1.0, plank=3.0, axis="x", paint=None,
                back=None):
    """Painel de tábuas (porta, tampo, encosto): tábuas de `plank` px ao longo de `axis` ("x" deitadas, "y" em
    pé), com a junta funda de um passo da grade entre elas (o fundo escuro aparece na junta).

        +----------------+   tábua
        +----------------+   junta (fundo recuado 1 passo)
        +----------------+   tábua

    paint: tábuas; back: o fundo da junta (padrão: madeira escura)."""
    p = paint or wood(WOOD_LIGHT, axis)
    bk = back or wood(WOOD_DARK, axis, wear=0.0)
    s = g(m)
    cubes = [m.box(bone, f"{name}_back", (x0, y0, z + thick - s), (x1, y1, z + thick), bk)]
    span = (y1 - y0) if axis == "x" else (x1 - x0)
    n = max(1, int(round(span / plank)))
    cuts = [round((i * span / n) / s) * s for i in range(n + 1)]
    for i in range(n):
        a, b = cuts[i], cuts[i + 1] - (s if i < n - 1 else 0)
        if b - a < s:
            continue
        if axis == "x":
            cubes.append(m.box(bone, f"{name}_{i}", (x0, y0 + a, z), (x1, y0 + b, z + thick - s), p))
        else:
            cubes.append(m.box(bone, f"{name}_{i}", (x0 + a, y0, z), (x0 + b, y1, z + thick - s), p))
    return cubes


def deck(m, bone, name, x0, x1, z0, z1, y, thick=2.0, plank=4.0, paint=None, back=None):
    """Tampo ou assoalho horizontal (mesa, banco, prateleira): tábuas ao longo de X, de `plank` px de largura
    em Z, com junta funda de um passo entre elas (o fundo escuro aparece na junta).

        vista de cima
        +--------------+   tábua
        +--------------+   junta
        +--------------+   tábua
    O tampo vai de y a y + thick."""
    p = paint or wood(WOOD_LIGHT, "x")
    bk = back or wood(WOOD_DARK, "x", wear=0.0)
    s = g(m)
    cubes = [m.box(bone, f"{name}_back", (x0, y, z0), (x1, y + s, z1), bk)]
    span = z1 - z0
    n = max(1, int(round(span / plank)))
    cuts = [round((i * span / n) / s) * s for i in range(n + 1)]
    for i in range(n):
        a, b = cuts[i], cuts[i + 1] - (s if i < n - 1 else 0)
        cubes.append(m.box(bone, f"{name}_{i}", (x0, y + s, z0 + a), (x1, y + thick, z0 + b), p))
    return cubes


def post(m, bone, name, x, z, y0, y1, w=2.0, paint=None, d=None):
    """Poste quadrado em pé, centrado em (x, z): perna de mesa, montante, haste.

        ##
        ##   largura w (profundidade d = w)
        ##
    """
    p = paint or wood(WOOD_DARK, "y")
    w, d = q(m, w), q(m, d or w)
    return [m.box(bone, name, (x - w / 2, y0, z - d / 2), (x + w / 2, y1, z + d / 2), p)]


TURNED_PROFILE = ((0.00, 1.00), (0.10, 0.62), (0.30, 0.86), (0.52, 0.62), (0.84, 0.78), (0.92, 1.00))


def turned(m, bone, name, x, z, y0, y1, w=2.0, profile=TURNED_PROFILE, paint=None):
    """Peça torneada (balaústre, perna de cadeira): anéis empilhados de larguras diferentes.

         ###   topo  (largura w)
          #    pescoço
         ##    bojo
          #    pescoço
         ###   base
    profile: ((fração da altura onde começa o anel, fração da largura), ...), de baixo para cima."""
    p = paint or wood(WOOD_DARK, "y")
    cubes = []
    h = y1 - y0
    for i, (f, s) in enumerate(profile):
        f2 = profile[i + 1][0] if i + 1 < len(profile) else 1.0
        a, b = q(m, y0 + f * h, False), q(m, y0 + f2 * h, False)
        if b - a < g(m):
            continue
        ww = max(2 * g(m), round(w * s / (2 * g(m))) * 2 * g(m))
        cubes.append(m.box(bone, f"{name}_{i}", (x - ww / 2, a, z - ww / 2), (x + ww / 2, b, z + ww / 2), p))
    return cubes


def log(m, bone, name, a0, a1, axis="x", center=(8.0, 0.0), r=6.0, bark=BARK, rings=RINGS, end_a=True,
        end_b=True, bevel=1.0, paint=None, profile=None):
    """Tora: seção octogonal (centro + 4 lados, sem sobreposição) com casca nos lados e ANÉIS (end_grain) na
    ponta cortada. Pontas visíveis (end_a em a0, end_b em a1) ficam arredondadas: os 4 lados param `bevel`
    antes da ponta, e o miolo vai até ela.

        corte                    lado (end_a à esquerda)
          ####                     .#########
        ########                   ##########     . = chanfro da ponta (bevel)
        ########                   ##########
          ####                     .#########

    center: (c1, c2) do eixo da tora nos outros dois eixos (ordem x, y, z sem o eixo). rings=None: casca em
    todas as faces (o pé alargado da coluna, um galho). Ex. viga em X a meia altura:
    log(m, "root", "log", -8, 8, "x", center=(8, 0), r=5).

    profile (opcional): seção redonda em degraus em vez do octógono, lista de (borda, meia_largura) do centro
    para fora; borda é a meia-altura da faixa no 2º eixo, meia_largura no 1º. Ex. r=8 (16 px, sem vão ao
    empilhar): profile=[(3, 8), (5, 7), (7, 5), (8, 3)]. Toda faixa tem largura > 0, então nada se vê através."""
    s = g(m)
    r = q(m, r)
    c = q(m, r * 0.3)
    c1, c2 = center
    ax = _AXES[axis]
    ai = "xyz".index(axis)
    other = [i for i in range(3) if i != ai]

    def extra(ctx):
        P = np.stack([ctx["wx"], ctx["wy"], ctx["wz"]], -1)
        d1, d2 = P[..., other[0]] - c1, P[..., other[1]] - c2
        k = ctx.get("k", 1) or 1
        return {"r": np.hypot(d1, d2) * k, "R": r * k, "ang": np.arctan2(d2, d1)}
    side = paint or surface("bark", bark, axis=ax)
    if rings is None:                                    # sem anéis: casca em tudo (pé, raiz, galho)
        p = side
    else:
        cap = surface("end_grain", rings, axis=ax, extra=extra, relief=0.1, period=2.0 * m.k)
        p = caps(side, cap, axis)
    b0 = q(m, bevel, False) if end_a else 0.0
    b1 = q(m, bevel, False) if end_b else 0.0
    if profile:
        # seção em degraus: faixas empilhadas no 2º eixo, todas até a ponta (o anel fica contínuo; o perfil já é redondo)
        cubes, lo = [], 0.0
        for i, (edge, half) in enumerate(profile):
            e, hw = q(m, edge), q(m, half)
            ends = (a0, a1)
            spans = [(-e, e)] if i == 0 else [(lo, e), (-e, -lo)]
            for j, (s0, s1) in enumerate(spans):
                cubes.append(_box_along(m, bone, f"{name}_p{i}{j}", axis, ends[0], ends[1],
                                        (c1 - hw, c1 + hw), (c2 + s0, c2 + s1), p))
            lo = e
        return cubes
    cubes = [_box_along(m, bone, f"{name}_core", axis, a0, a1, (c1 - r + c, c1 + r - c), (c2 - r + c, c2 + r - c), p)]
    for i, (s1, s2) in enumerate((((c1 - r + c, c1 + r - c), (c2 + r - c, c2 + r)),
                                  ((c1 - r + c, c1 + r - c), (c2 - r, c2 - r + c)),
                                  ((c1 + r - c, c1 + r), (c2 - r + c, c2 + r - c)),
                                  ((c1 - r, c1 - r + c), (c2 - r + c, c2 + r - c)))):
        cubes.append(_box_along(m, bone, f"{name}_s{i}", axis, a0 + b0, a1 - b1, s1, s2, p))
    return cubes


def ring(m, bone, name, axis="y", a0=0.0, a1=14.0, r=6.0, thick=1.0, center=(0.0, 0.0), paint=None):
    r"""Octógono de 8 tábuas em volta de um eixo (X, Y ou Z): 4 retas e 4 giradas 45° NO MESMO eixo (uma rotação
    só, dentro do formato). Raio externo r, espessura thick, de a0 a a1 ao longo do eixo. É a base de staves e
    hoop; serve também para torre, poço, tina, coluna redonda.

        corte (eixo saindo da tela)
          /####\
         #      #     r = do eixo à face de fora da tábua reta
         #      #
          \####/
    center: (c1, c2) do eixo nos outros dois eixos (ordem x, y, z sem o eixo). paint: uma pintura, ou
    (retas, diagonais) para alternar o tom em volta. Por dentro é oco: tampe com lid().

    As tábuas retas e as diagonais se cruzam perto dos vértices; com as pontas no mesmo plano, as faces de
    ponta (o topo do aro, a borda das aduelas) piscavam no jogo (z-fighting que o QA de coplanares não vê, pois
    as rotações diferem). As diagonais encolhem RING_INSET px de cada lado (inflate negativo, a grade da
    textura não muda): invisível, e a reta sempre ganha na profundidade."""
    p_str, p_diag = paint if isinstance(paint, tuple) else ((paint,) * 2 if paint else (wood(WOOD_LIGHT, axis),) * 2)
    rr, t = q(m, r), q(m, thick)
    half = q(m, rr * math.tan(math.radians(22.5)) + g(m) * 0.5)
    c1, c2 = center
    ai = "xyz".index(axis)
    rot = [0, 0, 0]
    cubes = []
    for i, (lo, hi) in enumerate((((-half, -rr), (half, -rr + t)), ((-half, rr - t), (half, rr)),
                                  ((-rr, -half), (-rr + t, half)), ((rr - t, -half), (rr, half)))):
        cubes.append(_box_along(m, bone, f"{name}_{i}", axis, a0, a1, (c1 + lo[0], c1 + hi[0]), (c2 + lo[1], c2 + hi[1]), p_str))
    piv = [0.0, 0.0, 0.0]
    other = [i for i in range(3) if i != ai]
    piv[ai], piv[other[0]], piv[other[1]] = a0, c1, c2
    for i in range(4):
        lo, hi = ((-half, -rr), (half, -rr + t)) if i % 2 == 0 else ((-half, rr - t), (half, rr))
        rot = [0, 0, 0]
        rot[ai] = 45 if i < 2 else -45
        cubes.append(_box_along(m, bone, f"{name}_d{i}", axis, a0, a1, (c1 + lo[0], c1 + hi[0]), (c2 + lo[1], c2 + hi[1]),
                                p_diag, pivot=tuple(piv), rot=tuple(rot), inflate=-RING_INSET))
    return cubes


def staves(m, bone, name, center=(0.0, 0.0), y0=0.0, y1=14.0, r=6.0, thick=1.0, bulge=1.0, paint=None,
           axis="y", segments=3):
    """Aduelas em volta de um eixo (barril, balde, tina; axis "y" em pé, "z" ou "x" deitado): rings de tábuas em
    `segments` alturas (3 ou 5), as das pontas `bulge` px mais para dentro (a barriga). y0/y1 = de onde a onde ao
    longo do eixo. Oco (sem miolo: o miolo quadrado furava as aduelas diagonais); tampe com lid().

        de lado (3)    (5)
         ######        ######
        ########      #######
        ########     ########
         ######       #######
                       ######
    paint: uma pintura ou (retas, diagonais). -> lista de cubos; o raio de cada altura sai em radius_at()."""
    p = paint or (wood(WOOD_LIGHT, axis, contrast=0.2), wood(WOOD_LIGHT, axis, contrast=0.2, level=0.55))
    cubes = []
    for i, (a, b, rr) in enumerate(stave_segments(m, y0, y1, r, bulge, segments)):
        cubes += ring(m, bone, f"{name}_{i}", axis, a, b, rr, thick, center, p)
    return cubes


def stave_segments(m, a0, a1, r, bulge, segments=3):
    """[(de, até, raio)] das alturas das aduelas (a barriga no meio)."""
    h = a1 - a0
    if segments == 5:
        cuts = [a0, q(m, a0 + h * 0.12, False), q(m, a0 + h * 0.3, False), q(m, a0 + h * 0.7, False),
                q(m, a0 + h * 0.88, False), a1]
        radii = [r - bulge, r - bulge / 2, r, r - bulge / 2, r - bulge]
    else:
        cuts = [a0, q(m, a0 + h * 0.25, False), q(m, a0 + h * 0.75, False), a1]
        radii = [r - bulge, r, r - bulge]
    return [(cuts[i], cuts[i + 1], q(m, radii[i])) for i in range(len(radii))]


def radius_at(m, a, a0, a1, r, bulge, segments=3):
    """O raio externo da aduela na posição `a` ao longo do eixo (para pôr o aro encostado nela)."""
    for s0, s1, rr in stave_segments(m, a0, a1, r, bulge, segments):
        if s0 <= a < s1:
            return rr
    return q(m, r - bulge)


def hoop(m, bone, name, center=(0.0, 0.0), y=2.0, r=6.0, h=1.0, paint=None, axis="y"):
    """Aro de metal em volta das aduelas: um ring de um passo de espessura por fora do raio r (use o raio da
    aduela naquela altura: radius_at()). y = onde começa ao longo do eixo; h = largura do aro.

         _####_
        |      |   largura h, um passo para fora da aduela
    Custa 8 elementos; para aro sem geometria (orçamento de elementos), pinte a aduela com banded()."""
    pa = paint or iron(axis="x" if axis != "x" else "y")
    return ring(m, bone, name, axis, y, y + q(m, h), q(m, r) + g(m), g(m), center, pa)


def rings_field(axis, center, r):
    """field.extra do end_grain para uma face de ponta centrada no eixo (tampa, tora): r, R e ângulo."""
    ai = "xyz".index(axis)
    other = [i for i in range(3) if i != ai]

    def extra(ctx):
        P = np.stack([ctx["wx"], ctx["wy"], ctx["wz"]], -1)
        d1, d2 = P[..., other[0]] - center[0], P[..., other[1]] - center[1]
        k = ctx.get("k", 1) or 1
        return {"r": np.hypot(d1, d2) * k, "R": r * k, "ang": np.arctan2(d2, d1)}
    return extra


def rings_paint(m, ramp=RINGS, axis="y", center=(0.0, 0.0), r=6.0, bark=1.0, side=None):
    """Pintura de ponta com anéis (end_grain) centrados no eixo, e `side` nas outras faces. O período dos anéis
    se ajusta ao raio: tampa pequena (raio de 4 texels) ganha anéis de 1,3 texel, senão vira cruz."""
    R = r * m.k
    period = max(1.3, min(2.0 * m.k, R / 2.5))
    cap = surface("end_grain", ramp, axis=_AXES[axis], extra=rings_field(axis, center, r), relief=0.1,
                  period=period, bark=bark)
    return caps(side or wood(ramp, "x", wear=0.0), cap, axis)


def lid(m, bone, name, axis="y", a=13.0, r=5.0, thick=1.0, center=(0.0, 0.0), ramp=RINGS, toward=1, deco=None):
    """Tampa/fundo de um ring ou staves: cruz de 3 caixas que tapa a boca do octógono de raio interno r (a face
    de dentro da aduela), com anéis na face da ponta. a = posição da face visível ao longo do eixo; toward = +1
    se ela olha para o +eixo (tampa de cima), -1 para o -eixo. Rebaixe 1 px da ponta das aduelas (a ponta
    escura das aduelas vira um aro em volta da tampa clara, e não há faces coplanares com elas).

        vista de frente
          ####
        ########      os braços entram um pouco nas aduelas diagonais (fica escondido)
        ########
          ####
    deco: função(pintura) -> pintura, para pôr marca na tampa (ex.: lambda p: decal(p, sprite, face="north",
    at=(0, 16, 0))); o `at` é obrigatório, porque a tampa são 3 caixas."""
    w = q(m, r * 0.75)
    rr = q(m, r)
    t = q(m, thick)
    a0, a1 = (a - t, a) if toward > 0 else (a, a + t)
    p = rings_paint(m, ramp, axis, center, rr + g(m) * 0.5, bark=0.6)
    if deco:
        p = deco(p)
    c1, c2 = center
    return [_box_along(m, bone, f"{name}_0", axis, a0, a1, (c1 - rr, c1 + rr), (c2 - w, c2 + w), p),
            _box_along(m, bone, f"{name}_1", axis, a0, a1, (c1 - w, c1 + w), (c2 - rr, c2 - w), p),
            _box_along(m, bone, f"{name}_2", axis, a0, a1, (c1 - w, c1 + w), (c2 + w, c2 + rr), p)]


def disc(m, bone, name, paint, axis="y", a=12.0, r=4.0, thick=0.5, center=(0.0, 0.0), toward=1):
    """Disco com pintura própria dentro de um ring ou de staves: a mesma cruz de 3 caixas do lid(), sem anéis
    (superfície de líquido, fundo liso, vidro de um visor). r = raio interno do octógono; a = posição da face
    visível ao longo do eixo; toward como no lid().

        vista de frente
          ####
        ########
        ########
          ####
    A pintura tem que sair da posição no mundo (wx, wz...), senão as 3 caixas mostram a emenda."""
    w, rr, t = q(m, r * 0.75), q(m, r), q(m, thick)
    a0, a1 = (a - t, a) if toward > 0 else (a, a + t)
    c1, c2 = center
    return [_box_along(m, bone, f"{name}_0", axis, a0, a1, (c1 - rr, c1 + rr), (c2 - w, c2 + w), paint),
            _box_along(m, bone, f"{name}_1", axis, a0, a1, (c1 - w, c1 + w), (c2 - rr, c2 - w), paint),
            _box_along(m, bone, f"{name}_2", axis, a0, a1, (c1 - w, c1 + w), (c2 + w, c2 + rr), paint)]


def banded(paint, bands, band_paint, axis="y"):
    """Faixas pintadas ao longo do eixo, sem geometria (aro de barril barato, cinta de couro, friso): `bands` =
    [(de, até)] em px de autoria ao longo do eixo; dentro delas a face usa `band_paint`. Embrulha qualquer
    pintura de face. As faces de ponta (normal no eixo) não mudam."""
    ai = "xyz".index(axis)

    def fn(c):
        base = paint(c)
        n = np.asarray(c["n"], float)
        if abs(n[ai]) > 0.9:
            return base
        pos = (c["wx"], c["wy"], c["wz"])[ai]
        m = np.zeros(np.shape(pos), bool)
        for lo, hi in bands:
            m |= (pos >= lo) & (pos < hi)
        if not m.any():
            return base
        band = band_paint(c)
        rgb = np.asarray(base.rgb, float).copy()
        rgb[m] = np.broadcast_to(np.asarray(band.rgb, float), rgb.shape)[m]
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


# ============================================================================ ferro

def bracket(m, bone, name, x=0.0, y=12.0, reach=7.0, wall_z=8.0, thick=1.0, paint=None, brace=True,
            scroll=True, plate=True):
    """Suporte de ferro em L que sai da parede (z = wall_z, parede atrás) até z = wall_z - reach, na altura
    y: barra, mão-francesa a 45° embaixo, chapa de fixação na parede e voluta (curva) na ponta.

        parede |
           ##  |=========@      = barra (y)   @ = voluta na ponta
           ##  |     ///        / = mão-francesa a 45°
               |  ///
    -> dict(cubes, tip=(x, y, z) embaixo da ponta, onde a corrente pendura)."""
    p = paint or iron(axis="z")
    s = g(m)
    t = q(m, thick)
    zt = wall_z - q(m, reach)
    cubes = [m.box(bone, f"{name}_bar", (x - t / 2, y, zt), (x + t / 2, y + t, wall_z - (s if plate else 0)), p)]
    if plate:
        pw, ph = q(m, 3), q(m, 4)
        cubes.append(m.box(bone, f"{name}_plate", (x - pw / 2, y - ph + t + s, wall_z - s),
                           (x + pw / 2, y + t + s, wall_z), iron(axis="y")))
    if brace:
        L = q(m, reach * 0.55 * math.sqrt(2))
        d = L / math.sqrt(2)                         # a mão-francesa sai da parede d px abaixo da barra
        cubes.append(m.box(bone, f"{name}_brace", (x - t / 2, y - d, wall_z - t), (x + t / 2, y - d + L, wall_z), p,
                           pivot=(x, y - d, wall_z), rot=(BRACE_ROT, 0, 0)))
    tip = (x, y, zt + t / 2)
    if scroll:
        c = q(m, 1.5)
        cubes.append(m.box(bone, f"{name}_curl0", (x - t / 2, y + t, zt), (x + t / 2, y + t + c, zt + t), p))
        cubes.append(m.box(bone, f"{name}_curl1", (x - t / 2, y + t + c - t, zt + t), (x + t / 2, y + t + c, zt + t + c), p))
        tip = (x, y, zt + q(m, 1.5))
    return dict(cubes=cubes, tip=tip)


def chain(m, bone, name, top=(0.0, 12.0, 0.0), length=4.0, link=None, paint=None):
    """Corrente pendurada a partir de `top` (x, y, z), para baixo: elos alternando de frente e de lado.

         |    elo de frente (largo em X)
         -    elo de lado (largo em Z)
         |
    link: altura do elo (padrão 1,5 em k=2, 2 em k=1). -> dict(cubes, bottom=(x, y, z))."""
    p = paint or iron(axis="y", marks=0.2)
    s = g(m)
    L = q(m, link or (1.5 if m.k >= 2 else 2.0))
    wide = q(m, L * 0.67)
    x, y, z = top
    cubes, i = [], 0
    while y - L >= top[1] - length - 1e-6:
        if i % 2 == 0:
            frm, to = (x - wide / 2, y - L, z - s / 2), (x + wide / 2, y, z + s / 2)
        else:
            frm, to = (x - s / 2, y - L, z - wide / 2), (x + s / 2, y, z + wide / 2)
        cubes.append(m.box(bone, f"{name}_{i}", frm, to, p))
        y -= L
        i += 1
    return dict(cubes=cubes, bottom=(x, y, z))


SIGN_FIELD = [(44, 12, 12), (70, 20, 18), (96, 28, 24), (122, 42, 34), (148, 60, 46)]   # sangue de boi


def hanging_sign(m, bone, name, emblem, width=24.0, height=20.0, reach=32.0, arm_y=15.0, wall_z=8.0,
                 field=SIGN_FIELD, frame=WOOD_DARK, crest=True):
    r"""Placa de loja PERPENDICULAR à parede (quem passa na rua a vê dos dois lados), pendurada por duas
    correntes num braço de ferro que sai até ~2 blocos da parede. A tábua fica no plano YZ (x = 0), com o
    emblema pintado nas duas faces (oeste e leste); passa do bloco (é uma placa grande: o modelo vai até z = -24
    e desce para o bloco de baixo). Use k=2.

        parede
          ##\_________________________@     braço (arm_y), mão-francesa embaixo, tirante em cima, voluta
          ##/     |               |          correntes
                +-^^^^^^^^^^^^^^^^-+         moldura escura, crista em cima
                |    [emblema]     |         campo pintado (field) com o emblema
                +--------v---------+         gota embaixo

    emblem: RGBA (W x H texels) do tamanho do campo em k=2: (width - 2) * 2 x (height - 2) * 2 (44 x 36 no
    padrão); desenhe o filete e o emblema nele (decal centra). -> dict(cubes, board=(z0, z1, y0, y1)).

    Tamanho máximo: o formato de modelo do jogo aceita elementos de -16 a 32 px, então nada passa de 2 blocos
    da parede (reach <= 32) e a tábua de 24 px (1,5 bloco) começa 1 px depois da parede. Placa de 2 blocos de
    largura só como duas peças (não feito)."""
    iron_p = iron(axis="z")
    cubes = []
    z1 = wall_z - (reach - width)                                            # a ponta da placa sob a ponta do braço
    z0 = z1 - width
    y1 = arm_y - 2.0                                                         # topo da moldura (correntes de 2 px)
    y0 = y1 - height
    zt = wall_z - reach
    # ferragem: chapa na parede, braço, mão-francesa, tirante, voluta e gota na ponta
    cubes.append(m.box(bone, f"{name}_plate", (-1.5, arm_y - 5.0, wall_z - 0.5), (1.5, arm_y + 4.0, wall_z), iron(axis="y")))
    cubes.append(m.box(bone, f"{name}_arm", (-0.5, arm_y, zt), (0.5, arm_y + 1.0, wall_z - 0.5), iron_p))
    d = 6.0
    L = q(m, d * math.sqrt(2))
    cubes.append(m.box(bone, f"{name}_brace", (-0.5, arm_y - d, wall_z - 1.0), (0.5, arm_y - d + L, wall_z - 0.5),
                       iron_p, pivot=(0.0, arm_y - d, wall_z - 0.5), rot=(BRACE_ROT, 0, 0)))
    top = arm_y + 1.0 + 5.0
    cubes.append(m.box(bone, f"{name}_stay", (-0.5, top - 7.0, wall_z - 1.0), (0.5, top, wall_z - 0.5), iron_p,
                       pivot=(0.0, top, wall_z - 0.5), rot=(-BRACE_ROT, 0, 0)))
    cubes.append(m.box(bone, f"{name}_curl0", (-0.5, arm_y + 1.0, zt), (0.5, arm_y + 2.5, zt + 1.0), iron_p))
    cubes.append(m.box(bone, f"{name}_curl1", (-0.5, arm_y + 2.0, zt + 1.0), (0.5, arm_y + 2.5, zt + 2.5), iron_p))
    cubes.append(m.box(bone, f"{name}_knob", (-0.5, arm_y - 1.0, zt), (0.5, arm_y, zt + 1.0), iron_p))
    # correntes (2 elos de 1 px) a 3 px das pontas da placa
    for i, z in enumerate((z1 - 3.0, z0 + 3.0)):
        cubes += chain(m, bone, f"{name}_chain{i}", top=(0.0, arm_y, z), length=2.0, link=1.0)["cubes"]
    # placa: moldura escura de 1 px (0,5 px para fora do campo dos dois lados), campo pintado com o emblema
    fh, fv = wood(frame, "z", wear=0.2), wood(frame, "y", wear=0.2)
    cubes.append(m.box(bone, f"{name}_top", (-1.0, y1 - 1.0, z0), (1.0, y1, z1), fh))
    cubes.append(m.box(bone, f"{name}_bottom", (-1.0, y0, z0), (1.0, y0 + 1.0, z1), fh))
    cubes.append(m.box(bone, f"{name}_near", (-1.0, y0 + 1.0, z1 - 1.0), (1.0, y1 - 1.0, z1), fv))
    cubes.append(m.box(bone, f"{name}_far", (-1.0, y0 + 1.0, z0), (1.0, y1 - 1.0, z0 + 1.0), fv))
    paint = surface("painted", field, axis=(0, 0, 1), under=frame, chip=0.12)
    face = decal(decal(paint, emblem, face="west", wear=0.12, peel=0.1, seed=3), emblem, face="east", wear=0.12,
                 peel=0.1, seed=5)
    cubes.append(m.box(bone, f"{name}_field", (-0.5, y0 + 1.0, z0 + 1.0), (0.5, y1 - 1.0, z1 - 1.0), face))
    zc = (z0 + z1) / 2
    if crest:
        cubes.append(m.box(bone, f"{name}_crest0", (-1.0, y1, zc - 3.0), (1.0, y1 + 1.0, zc + 3.0), fh))
        cubes.append(m.box(bone, f"{name}_crest1", (-0.5, y1 + 1.0, zc - 1.5), (0.5, y1 + 1.5, zc + 1.5), fh))
        cubes.append(m.box(bone, f"{name}_drop0", (-1.0, y0 - 1.0, zc - 1.5), (1.0, y0, zc + 1.5), fh))
        cubes.append(m.box(bone, f"{name}_drop1", (-0.5, y0 - 1.5, zc - 0.5), (0.5, y0 - 1.0, zc + 0.5), fh))
    return dict(cubes=cubes, board=(z0, z1, y0, y1))


def cage(m, bone, name, center=(0.0, 0.0), y0=0.0, h=8.0, w=6.0, glass=None, frame=None, glow=True, light=None,
         bars=True):
    """Corpo de lanterna: base e tampa de ferro, 4 montantes nos cantos, vidro aceso dentro e uma barra no
    meio de cada lado (a gaiola).

        +======+   tampa (frame)
        #  ||  #   montante | vidro aceso | barra
        #  ||  #
        +======+   base
    glow: True acende o vidro inteiro (neoforge_data 15); light=n usa luz parcial n. -> dict(cubes, top)."""
    pf = frame or iron(axis="y")
    pg = glass or surface("glass", GLOW_WARM, glow=bool(glow) and light is None, interior=0.7, rim=1.0)
    s = g(m)
    cx, cz = center
    w = q(m, w)
    h = q(m, h)
    e = q(m, 1.0)
    hw = w / 2
    cubes = [m.box(bone, f"{name}_base", (cx - hw, y0, cz - hw), (cx + hw, y0 + e, cz + hw), pf),
             m.box(bone, f"{name}_lid", (cx - hw, y0 + h - e, cz - hw), (cx + hw, y0 + h, cz + hw), pf)]
    for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x0 = cx - hw if sx < 0 else cx + hw - e
        z0 = cz - hw if sz < 0 else cz + hw - e
        cubes.append(m.box(bone, f"{name}_post{i}", (x0, y0 + e, z0), (x0 + e, y0 + h - e, z0 + e), pf))
    tags = ("glow",) if glow and light is None else ((f"light:{light}",) if light else ())
    gi = hw - e                                  # vidro entre os montantes (recuado 1 px da moldura)
    cubes.append(m.box(bone, f"{name}_glass", (cx - gi, y0 + e, cz - gi), (cx + gi, y0 + h - e, cz + gi), pg,
                       tags=tags))
    if bars:
        b = s
        for i, (dx, dz) in enumerate(((0, -1), (0, 1), (-1, 0), (1, 0))):
            if dz:
                zz = (cz - hw, cz - gi) if dz < 0 else (cz + gi, cz + hw)
                cubes.append(m.box(bone, f"{name}_bar{i}", (cx - b / 2, y0 + e, zz[0]), (cx + b / 2, y0 + h - e, zz[1]), pf))
            else:
                xx = (cx - hw, cx - gi) if dx < 0 else (cx + gi, cx + hw)
                cubes.append(m.box(bone, f"{name}_bar{i}", (xx[0], y0 + e, cz - b / 2), (xx[1], y0 + h - e, cz + b / 2), pf))
    return dict(cubes=cubes, top=(cx, y0 + h, cz))


def roof_cap(m, bone, name, center=(0.0, 0.0), y=8.0, w=6.0, steps=3, overhang=1.0, finial=True, paint=None):
    """Telhadinho em degraus (pirâmide de ferro da lanterna, topo de poste) com remate e argola.

           o      remate (argola para a corrente)
          ##
         ####
        ######    o primeiro degrau sobra `overhang` px para fora
    -> dict(cubes, top=(x, y, z) do alto do remate)."""
    p = paint or iron(axis="y")
    s = g(m)
    cx, cz = center
    cubes = []
    yy = y
    hstep = q(m, 1.0)
    base = q(m, w + 2 * overhang)
    for i in range(steps):
        ww = max(2 * s, base - i * 2 * q(m, base / (2 * (steps + 1))))
        cubes.append(m.box(bone, f"{name}_{i}", (cx - ww / 2, yy, cz - ww / 2), (cx + ww / 2, yy + hstep, cz + ww / 2), p))
        yy += hstep
    if finial:
        f = q(m, 1.0)
        cubes.append(m.box(bone, f"{name}_knob", (cx - f / 2, yy, cz - f / 2), (cx + f / 2, yy + f, cz + f / 2), p))
        yy += f
    return dict(cubes=cubes, top=(cx, yy, cz))


# ============================================================================ vidro, móvel, moldura

def pane(m, bone, name, x0, y0, x1, y1, z=0.0, thick=1.0, frame=1.0, leading=None, glass=None, frame_paint=None,
         lead_paint=None):
    """Janela pequena dentro de uma peça: caixilho em volta, vidro no meio e chumbo (`leading` = "grid" ou
    None). O vidro de modelo de elementos é OPACO (o jogo recorta alfa < 0,5): para vidro translúcido de
    verdade, entre blocos, use o tipo ctm.

        +--------+
        |   |    |   caixilho (frame) e chumbo em grade
        |---+----|
        +--------+"""
    pf = frame_paint or wood(WOOD_DARK, "x")
    pg = glass or surface("glass", GLASS_COOL)
    pl = lead_paint or iron(IRON, "y", marks=0.1)
    f = q(m, frame)
    s = g(m)
    cubes = [m.box(bone, f"{name}_top", (x0, y1 - f, z), (x1, y1, z + thick), pf),
             m.box(bone, f"{name}_bot", (x0, y0, z), (x1, y0 + f, z + thick), pf),
             m.box(bone, f"{name}_l", (x0, y0 + f, z), (x0 + f, y1 - f, z + thick), pf),
             m.box(bone, f"{name}_r", (x1 - f, y0 + f, z), (x1, y1 - f, z + thick), pf),
             m.box(bone, f"{name}_glass", (x0 + f, y0 + f, z + s), (x1 - f, y1 - f, z + thick - s if thick > 2 * s else z + thick), pg)]
    if leading == "grid":
        mx, my = q(m, (x0 + x1) / 2, False), q(m, (y0 + y1) / 2, False)
        cubes.append(m.box(bone, f"{name}_lv", (mx - s / 2, y0 + f, z + s / 2), (mx + s / 2, y1 - f, z + s), pl))
        cubes.append(m.box(bone, f"{name}_lh0", (x0 + f, my - s / 2, z + s / 2), (mx - s / 2, my + s / 2, z + s), pl))
        cubes.append(m.box(bone, f"{name}_lh1", (mx + s / 2, my - s / 2, z + s / 2), (x1 - f, my + s / 2, z + s), pl))
    return cubes


def legs(m, bone, name, kind="straight", x0=-7.0, x1=7.0, z0=-5.0, z1=5.0, y0=0.0, y1=10.0, w=2.0, ends=("a", "b"),
         paint=None):
    """Pernas de mesa, banco e cavalete. kind: "straight" (4 retas nos cantos), "A" (em A: duas pernas
    abertas a 22,5° em cada ponta, com travessa) ou "X" (em X: duas pernas cruzadas a 45°). ends: em que pontas
    ("a" = x0, "b" = x1) há pernas (a mesa emendada só tem perna nas pontas).

        straight      A          X
        #    #       /\\         \\/
        #    #      /--\\        /\\
    """
    p = paint or wood(WOOD_DARK, "y")
    w = q(m, w)
    cubes = []
    h = y1 - y0
    for e in ends:
        x = x0 if e == "a" else x1 - w
        if kind == "straight":
            for zz in (z0, z1 - w):
                cubes.append(m.box(bone, f"{name}_{e}{int(zz)}", (x, y0, zz), (x + w, y1, zz + w), p))
        elif kind == "A":
            L = q(m, h / math.cos(math.radians(22.5)))
            zc = (z0 + z1) / 2
            for sgn, ang in ((-1, 22.5), (1, -22.5)):
                zz = zc + sgn * w / 2
                cubes.append(m.box(bone, f"{name}_{e}{'n' if sgn < 0 else 's'}", (x, y1 - L, zz - w / 2), (x + w, y1, zz + w / 2), p,
                                   pivot=(x, y1, zz), rot=(ang, 0, 0)))
            bar = q(m, h * 0.35, False)
            half = q(m, h * 0.65 * math.tan(math.radians(22.5)) + w / 2)
            cubes.append(m.box(bone, f"{name}_{e}bar", (x, y0 + bar, zc - half), (x + w, y0 + bar + g(m) * 2, zc + half), p))
        elif kind == "X":
            L = q(m, h * math.sqrt(2) * 0.98)
            zc, yc = (z0 + z1) / 2, y0 + h / 2
            for ang in (45, -45):
                cubes.append(m.box(bone, f"{name}_{e}{ang}", (x, yc - L / 2, zc - w / 2), (x + w, yc + L / 2, zc + w / 2), p,
                                   pivot=(x, yc, zc), rot=(ang, 0, 0)))
        else:
            raise SystemExit(f"legs {name}: kind {kind!r} (straight, A, X)")
    return cubes


def fluted(paint, period=3, depth=0.82, axis="y"):
    """Caneluras: escurece uma coluna de texels a cada `period` ao longo do eixo (fuste canelado sem
    geometria). Embrulha qualquer pintura de face (skin, surface)."""
    ai = "xyz".index(axis)

    def fn(c):
        base = paint(c)
        n = np.asarray(c["n"], float)
        if abs(n[ai]) > 0.9:
            return base
        across = c["wz"] if abs(n[0]) > 0.9 else c["wx"]
        k = c.get("k", 1) or 1
        col = np.floor((across + 8.0) * k + 1e-6).astype(int)
        groove = (col % int(period)) == int(period) // 2
        rgb = np.asarray(base.rgb, float).copy()
        rgb[groove] *= depth
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def molding(m, bone, name, half=6.0, y=0.0, h=2.0, out=1.0, center=(0.0, 0.0), paint=None):
    """Moldura em anel que sai `out` px para fora de um fuste quadrado de meia largura `half` (base e capitel
    de coluna, cornija). Quatro caixas, sem sobreposição.

        +----------+   <- out para fora
        |  fuste   |
        +----------+"""
    p = paint or surface("stone", STONE_IMP, clusters=0.12)
    cx, cz = center
    o, hh = q(m, out), q(m, h)
    a = half
    return [m.box(bone, f"{name}_n", (cx - a - o, y, cz - a - o), (cx + a + o, y + hh, cz - a), p),
            m.box(bone, f"{name}_s", (cx - a - o, y, cz + a), (cx + a + o, y + hh, cz + a + o), p),
            m.box(bone, f"{name}_w", (cx - a - o, y, cz - a), (cx - a, y + hh, cz + a), p),
            m.box(bone, f"{name}_e", (cx + a, y, cz - a), (cx + a + o, y + hh, cz + a), p)]


def rivets(m, bone, name, points, face="north", size=None, paint=None):
    """Cabeças de rebite saindo de uma face: points = [(x, y, z)] NA superfície; a cabeça sobe `size` para
    fora (padrão: um passo da grade) na direção da face."""
    p = paint or surface("metal", IRON, band=0.4)
    sz = q(m, size or g(m))
    d = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 1, 0),
         "down": (0, -1, 0)}[face]
    cubes = []
    for i, (x, y, z) in enumerate(points):
        lo = [x - sz / 2, y - sz / 2, z - sz / 2]
        hi = [x + sz / 2, y + sz / 2, z + sz / 2]
        ai = int(np.argmax(np.abs(d)))
        base = (x, y, z)[ai]
        if d[ai] < 0:
            lo[ai], hi[ai] = base - sz, base
        else:
            lo[ai], hi[ai] = base, base + sz
        cubes.append(m.box(bone, f"{name}_{i}", tuple(lo), tuple(hi), p))
    return cubes


def nails(m, bone, name, points, face="north", paint=None):
    """Pregos: rebites menores e escuros (cabeça de um passo, ferro quase preto)."""
    return rivets(m, bone, name, points, face, None, paint or surface("plain", IRON[:3]))


# ============================================================================ redondo e recorte

def round_solid(m, bone, name, a0, a1, r, paint, axis="y", center=(0.0, 0.0), sides=8):
    """Disco ou cilindro maciço de 8 ou 16 lados: barras que passam pelo eixo, giradas em volta dele (vaso, prato,
    volante, escudo). Cada barra encolhe 1/64 px a mais que a anterior, senão as faces chatas tremem.

        corte     8 lados = 4 barras     16 lados = 8 barras
         /##\\
        ######    r em passos de meio passo da grade
         \\##/
    A pintura tem que sair da posição (wx, wy, wz), senão as barras mostram a emenda."""
    s = g(m)
    half = q(m, 2 * r * math.tan(math.pi / sides)) / 2
    r = round(r * 2 / s) * s / 2
    ai = "xyz".index(axis)
    other = [i for i in range(3) if i != ai]
    piv = [0.0, 0.0, 0.0]
    piv[ai], piv[other[0]], piv[other[1]] = a0, center[0], center[1]
    cubes = []
    for i, ang in enumerate((0, 45) if sides == 8 else (0, 22.5, 45, -22.5)):
        for j, (h1, h2) in enumerate(((r, half), (half, r))):
            rot = [0, 0, 0]
            rot[ai] = ang
            cubes.append(_box_along(m, bone, f"{name}_{i}{j}", axis, a0, a1, (center[0] - h1, center[0] + h1),
                                    (center[1] - h2, center[1] + h2), paint, pivot=tuple(piv), rot=tuple(rot),
                                    inflate=-(2 * i + j) / 64.0))
    return cubes


def round_ring(m, bone, name, a0, a1, r, hole, paint, axis="y", center=(0.0, 0.0)):
    """Anel maciço de 16 lados com furo redondo passante (mó, roda de pedra, aro): 16 blocos radiais de `hole` a `r`.

          /####\\
         ###  ###    o furo também é redondo; o meio de cada bloco é uma linha reta de texels
          \\####/"""
    half = q(m, 2 * r * math.tan(math.pi / 16)) / 2
    ai = "xyz".index(axis)
    other = [i for i in range(3) if i != ai]
    piv = [0.0, 0.0, 0.0]
    piv[ai], piv[other[0]], piv[other[1]] = a0, center[0], center[1]
    cubes = []
    for i, ang in enumerate((0, 22.5, 45, -22.5)):
        for j, (b1, b2) in enumerate((((hole, r), (-half, half)), ((-r, -hole), (-half, half)),
                                      ((-half, half), (hole, r)), ((-half, half), (-r, -hole)))):
            n = 4 * i + j
            rot = [0, 0, 0]
            rot[ai] = ang
            cubes.append(_box_along(m, bone, f"{name}_{n}", axis, a0, a1, (center[0] + b1[0], center[0] + b1[1]),
                                    (center[1] + b2[0], center[1] + b2[1]), paint, pivot=tuple(piv), rot=tuple(rot), inflate=-(2 * i + j // 2) / 64.0))
    return cubes


def cutout(paint, keep):
    """Recorta a pintura: some (alfa 0) onde keep(x, y, z) é falso. Serve à chapa fina de contorno curvo (lâmina,
    barra de toalha, arcada vazada). A borda recortada não ganha parede: use em chapa de até 1 px ou com um miolo."""
    def fn(c):
        base = paint(c)
        x, y, z = (np.asarray(np.broadcast_to(c[a], np.shape(c["X"])), float) for a in ("wx", "wy", "wz"))
        return base._replace(alpha=np.where(keep(x, y, z), 1.0, 0.0))
    fn._face = True
    return fn
