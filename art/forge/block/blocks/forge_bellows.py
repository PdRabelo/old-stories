"""Fole de ferreiro (ficha art/forge/fichas/item_forge_bellows.md): gota de carvalho num cavalete, sanfona de couro
e bico de ferro. Parado todo aberto; cada bombeada do jogador sopra e reenche.

Só face floor. Referencial: comprimento em Z, bico para o norte (-Z, no braseiro). A charneira é um eixo X junto do
bico (PIVOT). O corpo parado é `model()`; as partes móveis são desenhadas FECHADAS (planas, ângulo 0) em `part()` e
o jogo gira cada uma em volta da charneira por uma fração do ângulo do momento (META["motion"]).

Receita: de lado, cunha fechada no bico e aberta atrás; o couro (único tom quente claro) é o ponto focal, em
cristas claras e vincos escuros entre duas tábuas quase pretas com tachas.
"""
import numpy as np

from forge.block import parts as P
from forge.elements import surface

PIVOT = (0.0, 5.0, -4.0)                 # charneira (px de autoria), eixo X
FOLDS = 8                                # fatias de couro que abrem em leque (a ímpar é crista, a par é vinco)

META = dict(name="Fole de ferreiro", name_en="Forge bellows", kind="shape", faces=["floor"], k=2, texture=128,
            sound="wood", collision=True, outline="bounds", max_colors=48, quantize="lab",
            desc="Fole grande de oficina, em gota, com o bico no braseiro.",
            motion=dict(pivot=list(PIVOT), axis="x", min=6.0, max=28.0, rest=28.0,
                        blow_ticks=20, open_ticks=30,
                        # som provisório (vanilla) até o foley da oficina (docs/OFICIOS_FERRARIA.md, O5)
                        sound=dict(id="minecraft:entity.ender_dragon.flap", volume=0.3, pitch=1.6),
                        parts=[dict(name=f"fold{i}", frac=round(i / (FOLDS + 1), 4)) for i in range(1, FOLDS + 1)]
                        + [dict(name="top", frac=1.0)]))

OAK = [(26, 17, 12), (42, 28, 19), (62, 42, 28), (86, 60, 40), (116, 84, 56)]
OAK_EDGE = [(40, 27, 18), (62, 43, 28), (88, 62, 41), (116, 85, 57), (150, 114, 78)]
LEATHER = [(102, 40, 26), (140, 56, 34), (178, 78, 46), (208, 106, 62), (232, 140, 90)]
CREASE = [(52, 22, 16), (72, 30, 21), (94, 40, 27), (116, 52, 34), (140, 66, 44)]
RIM = [(78, 55, 36), (104, 74, 49), (132, 97, 65), (158, 120, 83), (182, 144, 102)]
IRON = [(20, 20, 28), (36, 36, 46), (58, 58, 70), (92, 92, 104), (146, 146, 158)]

# a gota vista de cima: (z0, z1, meia largura), do bico para trás
BOARD = [(-4.0, -2.5, 1.5), (-2.5, -1.0, 2.5), (-1.0, 0.5, 3.5), (0.5, 2.0, 4.5), (2.0, 5.5, 5.5),
         (5.5, 7.0, 4.5), (7.0, 8.0, 3.0)]
HIDE = [(-4.0, -2.0, 1.5), (-2.0, 0.0, 2.5), (0.0, 2.0, 3.5), (2.0, 5.5, 5.0), (5.5, 7.5, 3.5)]


def _drop(m, name, y0, y1, paint):
    for i, (z0, z1, w) in enumerate(BOARD):
        m.box("root", f"{name}{i}", (-w, y0, z0), (w, y1, z1), paint)


def _half_width(z):
    """Meia largura da gota na posição z (0 fora dela)."""
    out = np.zeros_like(z, dtype=float)
    for z0, z1, w in BOARD:
        out = np.where((z >= z0) & (z < z1), w, out)
    return out


def _worn_rim(paint, rim):
    """Na face de cima, pinta com `rim` os texels a até 0,5 px do contorno da gota: a madeira gasta na quina
    desenha a gota inteira por cima das caixas em degraus."""
    def fn(c):
        base = paint(c)
        if float(np.asarray(c["n"], float)[1]) < 0.9:
            return base
        x, z = np.asarray(c["wx"], float), np.asarray(c["wz"], float)
        edge = np.zeros(x.shape, bool)
        for dx, dz in ((0.5, 0.0), (-0.5, 0.0), (0.0, 0.5), (0.0, -0.5)):
            if dz < 0:                      # o lado do bico fica sob a cabeça de ferro: sem borda
                edge |= (np.abs(x) > _half_width(np.maximum(z + dz, BOARD[0][0])))
            else:
                edge |= np.abs(x + dx) > _half_width(z + dz)
        rgb = np.where(edge[..., None], np.asarray(rim(c).rgb, float), np.asarray(base.rgb, float))
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def _hide(m, name, i, ridge):
    """Uma fatia da sanfona, centrada na altura da charneira. Cada uma encolhe 1/64 px a mais que a anterior:
    giram no mesmo eixo X, então sem isso os lados ficariam no mesmo plano e tremeriam."""
    paint = surface("leather", LEATHER if ridge else CREASE, axis=(0, 0, 1), period=7.0, slant=0.3, depth=0.1)
    for j, (z0, z1, w) in enumerate(HIDE):
        if not ridge:
            w -= 0.5
        y0, y1 = (4.75, 5.25) if ridge else (4.5, 5.5)
        m.box("root", f"{name}_{j}", (-w, y0, z0), (w, y1, z1), paint, inflate=-i / 64.0)


def _studs(m, name, y):
    iron = surface("metal", IRON[1:], band=0.5)
    for s, face in ((-1, "west"), (1, "east")):
        pts = [(s * w, y, z) for w, z in ((3.5, -0.25), (5.5, 2.75), (5.5, 4.75), (4.5, 6.25))]
        P.rivets(m, "root", f"{name}_{face}", pts, face=face, paint=iron)


def cradle(m):
    """Cavalete: duas travessas sobre pés curtos (o vão escuro por baixo separa o fole da lareira)."""
    beam = P.wood(OAK, "x", wear=0.3)
    leg = P.wood(OAK, "y", wear=0.2)
    for i, z in enumerate((-3.0, 3.0)):
        m.box("root", f"beam{i}", (-6.0, 1.5, z), (6.0, 3.0, z + 2.0), beam)
        for s, side in ((-1, "w"), (1, "e")):
            xa, xb = sorted((s * 3.5, s * 5.5))
            m.box("root", f"leg{i}{side}", (xa, 0.0, z), (xb, 1.5, z + 2.0), leg)


def nozzle(m):
    wood = P.wood(OAK_EDGE, "z", wear=0.3)
    iron = P.iron(IRON, axis="z", marks=0.4)
    band = surface("metal", IRON[1:], band=0.45, axis=(0, 0, 1))
    m.box("root", "neck", (-2.5, 3.0, -5.5), (2.5, 6.5, -4.0), wood)
    m.box("root", "strap", (-3.0, 6.5, -5.5), (3.0, 7.0, -4.5), band)
    m.box("root", "collar", (-2.0, 3.0, -6.5), (2.0, 6.0, -5.5), band)
    m.box("root", "tube", (-1.5, 3.5, -8.0), (1.5, 5.5, -6.5), iron)
    m.box("root", "mouth", (-1.0, 4.0, -10.0), (1.0, 5.0, -8.0), band)


def model(m, face, variant):
    """O corpo parado: cavalete, tábua de baixo, a primeira fatia de couro, a cabeça e o bico."""
    cradle(m)
    _drop(m, "base", 3.0, 4.5, P.wood(OAK, "z", wear=0.25, contrast=0.2))
    _studs(m, "stud", 3.75)
    _hide(m, "fold0", 0, ridge=False)
    nozzle(m)


def part(m, name):
    """Uma parte móvel, fechada (ângulo 0)."""
    if name.startswith("fold"):
        i = int(name[4:])
        _hide(m, name, i, ridge=i % 2 == 1)
        return
    top = P.wood(OAK_EDGE, "z", wear=0.3, contrast=0.22)
    rim = surface("wood", RIM, axis=(0, 0, 1), contrast=0.08, wear=0.15)
    _drop(m, "lid", 5.5, 7.0, _worn_rim(top, rim))
    _studs(m, "lidstud", 6.25)
    grip = P.wood(OAK_EDGE, "z", wear=0.2, contrast=0.12)     # a alça: gasta, mas mais calma que o couro
    dark = P.wood(OAK, "z", wear=0.1, contrast=0.08)
    iron = surface("metal", IRON[:4], band=0.35, axis=(1, 0, 0), reflection=False)   # a cinta que trava a tampa
    m.box("root", "lid_strap", (-5.0, 7.0, 0.5), (5.0, 7.5, 1.5), iron)
    for s, side in ((-1, "w"), (1, "e")):
        xa, xb = sorted((s * 4.5, s * 5.0))
        m.box("root", f"lid_strap_{side}", (xa, 5.5, 0.5), (xb, 7.0, 1.5), iron)
    P.rivets(m, "root", "strap_rivet", [(x, 7.5, 1.0) for x in (-3.0, 3.0)], face="up",
             paint=surface("metal", IRON[1:], band=0.45))
    m.box("root", "handle_post_a", (-0.5, 7.0, 3.0), (0.5, 8.5, 4.0), dark)
    m.box("root", "handle_post_b", (-0.5, 7.0, 5.5), (0.5, 8.5, 6.5), dark)
    m.box("root", "handle", (-1.0, 8.5, 2.5), (1.0, 9.5, 8.0), grip)
