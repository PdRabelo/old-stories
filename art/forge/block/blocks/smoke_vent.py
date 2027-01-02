"""Respiro de fumaça (`smoke_vent`, ficha art/forge/fichas/item_smoke_vent.md): a abertura no telhado ou na parede do
defumadouro por onde a fumaça escapa, com uma brasa contida lá no fundo.

Quatro desenhos (`look`), cada um na parede (`wall`, abertura para a `facing`) e em cima da cumeeira (`floor`):
    0 ripas queimadas, tortas, com um vão     1 boca de barro em meia-lua
    2 tábua levantada por um calço            3 grade de varas amarradas com casca de salgueiro
Na parede nada passa de 5 px para fora.

As partículas valem para o look nas DUAS faces (o jogo só filtra por `look`), então o ponto de saída foi escolhido
para cair à frente da boca na parede e logo acima da peça na cumeeira.
"""
import numpy as np

from forge.core import Paint

from ._fumaca import CHAR, CLAY, HOLE, dark, mat, ring
from ._madeira import pick
from ._vau import AMBER, cord_paint

CAMPFIRE, PUFF = "minecraft:campfire_cosy_smoke", "minecraft:smoke"


def _smoke(look, y, z, chance, vy=0.035, kind=CAMPFIRE, x=2.0):
    """y, z na autoria (z negativo = para fora); vira px do bloco."""
    return {"type": kind, "chance": chance, "looks": [look], "far": kind == CAMPFIRE,
            "from": [8 - x, y, z + 8 - 1.0], "to": [8 + x, y + 1.5, z + 8 + 1.0],
            "speed": [0.0, vy, -0.012], "spread": [0.003, 0.004, 0.002]}


META = dict(name="Respiro de Fumaça", name_en="Smoke Vent", kind="shape", faces=["wall", "floor"], k=2, sound="wood",
            looks=["ripas", "meia-lua de barro", "tabua calcada", "grade de varas"],
            light=4, collision=True, outline="bounds", quantize="lab", texture=128, max_colors=40,
            desc="Por aqui sai a fumaça do peixe, dia e noite.",
            animate=dict(frames=6, frametime=12, interpolate=True),
            particles=[_smoke(0, 8.5, 2.0, 0.07), _smoke(1, 8.5, 2.0, 0.065), _smoke(2, 5.5, 1.5, 0.06),
                       _smoke(3, 7.0, 2.5, 0.08),
                       _smoke(0, 7.0, 2.5, 0.008, 0.01, PUFF), _smoke(1, 7.0, 2.5, 0.008, 0.01, PUFF),
                       _smoke(2, 5.0, 1.5, 0.008, 0.01, PUFF), _smoke(3, 7.0, 2.5, 0.008, 0.01, PUFF)])

PLANK = [(44, 33, 31), (72, 52, 40), (106, 78, 54), (138, 108, 74), (168, 138, 98)]     # tábua lavada, ainda quente
SOOT_SOFT = np.array((58, 48, 47), float)
SOOT_CORE = np.array((36, 29, 33), float)


def _ember(seed):
    """A brasa: três tons de âmbar escuro entre o carvão, respirando devagar."""
    def fn(c):
        x = np.broadcast_to(np.asarray(c["wx"], float), (c["h"], c["w"]))
        z = np.broadcast_to(np.asarray(c["wz"] + c["wy"], float), (c["h"], c["w"]))
        cell = (np.floor(x * 1.0).astype(int) * 7 + np.floor(z * 2.0).astype(int) * 13 + seed) % 11
        heat = np.sin(2 * np.pi * (c["model"].phase + cell / 11.0))
        rgb = np.broadcast_to(HOLE, (c["h"], c["w"], 3)).copy()
        a0, a1 = np.array(AMBER[0], float), np.array(AMBER[1], float)
        rgb[np.isin(cell, (1, 4, 6, 9))] = a0 * 0.75
        rgb = np.where((np.isin(cell, (1, 6)) & (heat > -0.2))[..., None], a0, rgb)
        rgb = np.where(((cell == 4) & (heat > 0.5))[..., None], a1, rgb)
        return Paint(rgb=rgb, glow=False)
    fn._face = True
    return fn


def ember(m, name, x0, x1, y0, y1, z0, z1):
    m.box("root", name, (x0, y0, z0), (x1, y1, z1), _ember(3), tags=("light:9",))


def hole(m, inside, soot=None, x=8.0, y0=1.0, y1=19.0):
    """O buraco na parede: uma chapa de contorno irregular (não um quadro), preta, e a fuligem subindo dela.
    inside(X, Y) e soot(X, Y) -> máscaras."""
    def fn(c):
        X = np.broadcast_to(np.asarray(c["wx"], float), (c["h"], c["w"]))
        Y = np.broadcast_to(np.asarray(c["wy"], float), (c["h"], c["w"]))
        a = inside(X, Y)
        b = soot(X, Y) & ~a if soot else np.zeros(a.shape, bool)
        core = soot(X, Y - 1.5) & soot(X * 1.45, Y) if soot else b
        rgb = np.where(b[..., None], np.where(core[..., None], SOOT_CORE, SOOT_SOFT), HOLE)
        return Paint(rgb=rgb, alpha=(a | b).astype(float))
    fn._face = True
    m.card("root", "hole", (-x, y0, 7.75), (x, y1, 7.75), fn)


def plume(base, height, half, lean=0.6):
    """Fuligem que lambe a parede acima da boca: um leque cheio, mais alto num lado, com o alto em degraus largos."""
    tops = (0.28, 0.46, 0.72, 0.66, 0.92, 1.0, 0.80, 0.56, 0.62, 0.34)

    def fn(X, Y):
        cx = X - lean * np.clip(Y - base, 0, None) * 0.22
        u = (cx + half) / (2 * half)
        i = np.clip((u * len(tops)).astype(int), 0, len(tops) - 1)
        top = base - 1.5 + height * np.array(tops)[i]
        return (u >= 0) & (u < 1) & (Y >= base - 3.0) & (Y <= top)
    return fn


def ragged(x0, x1, y0, y1):
    """Retângulo de quinas comidas e lados desiguais."""
    def fn(X, Y):
        wob = np.where(np.floor(Y / 2.5) % 2 == 0, 0.0, 0.5)
        a = (X > x0 + wob) & (X < x1 - (0.5 - wob)) & (Y > y0) & (Y < y1)
        corner = ((X < x0 + 1.5) | (X > x1 - 1.5)) & ((Y < y0 + 1.0) | (Y > y1 - 1.0))
        return a & ~corner
    return fn


def burnt(tone, seed, top=None, length=4.0):
    return mat(CHAR, tone, seed=seed, top=top, length=length, patch=0.7, lip=0.9, force=0.85)


def flue(m, w=5.5, z0=-4.5, z1=5.5, h=1.5):
    """A base do respiro de cumeeira: uma gola baixa e tisnada, preta por dentro, com a brasa."""
    p = burnt(1.4, 91)
    m.box("root", "curb_n", (-w, 0.0, z0), (w, h, z0 + 1.0), p)
    m.box("root", "curb_s", (-w, 0.0, z1 - 1.0), (w, h, z1), p)
    m.box("root", "curb_w", (-w, 0.0, z0 + 1.0), (-w + 1.0, h, z1 - 1.0), p)
    m.box("root", "curb_e", (w - 1.0, 0.0, z0 + 1.0), (w, h, z1 - 1.0), p)
    m.box("root", "pit", (-w + 1.0, 0.0, z0 + 1.0), (w - 1.0, 0.5, z1 - 1.0), dark)
    ember(m, "coals", -2.5, 2.0, 0.5, 1.0, -2.0, 2.0)


# ---- 0: ripas queimadas

def _slat(m, name, x0, x1, top, h, tone, seed):
    m.box("root", name, (x0, top - h, 6.0), (x1, top, 7.0), burnt(tone, seed),
          pivot=(0.0, top, 6.5), rot=(45.0, 0, 0))


def slats_wall(m):
    hole(m, ragged(-7.0, 6.5, 2.0, 14.0), plume(13.5, 5.5, 5.5))
    m.box("root", "jamb_w", (-6.5, 2.5, 6.0), (-5.5, 14.0, 8.0), burnt(2.0, 1))
    m.box("root", "jamb_e", (5.0, 4.0, 6.5), (6.0, 14.5, 8.0), burnt(2.4, 2))
    m.box("root", "head_w", (-7.5, 14.0, 5.5), (1.0, 15.0, 8.0), burnt(2.7, 3))
    m.box("root", "head_e", (1.0, 14.5, 6.0), (6.5, 15.5, 8.0), burnt(2.2, 4))
    m.box("root", "sill", (-7.0, 1.5, 5.0), (3.5, 2.5, 8.0), burnt(2.9, 5))
    _slat(m, "s0", -7.5, 5.5, 14.0, 3.0, 2.8, 11)
    _slat(m, "s1a", -6.5, 0.0, 11.5, 2.5, 2.2, 12)
    _slat(m, "s1b", 0.0, 7.0, 11.0, 2.5, 2.5, 13)
    # o vão grande, e a ripa que escorregou de um lado
    _slat(m, "s2", -6.0, 4.0, 4.5, 2.0, 3.1, 14)
    m.box("root", "fallen", (-2.0, 6.0, 5.0), (5.0, 7.0, 6.0), burnt(3.0, 15), pivot=(5.0, 6.5, 5.5), rot=(0, 0, 22.5))
    ember(m, "coals", -3.0, 2.5, 2.5, 4.0, 7.0, 8.0)


def slats_floor(m):
    flue(m)
    for i, (x, z, h) in enumerate(((-5.5, 4.0, 8.0), (4.5, 4.0, 7.5), (-5.5, -4.5, 4.0), (4.5, -4.5, 4.5))):
        m.box("root", f"post{i}", (x, 1.5, z), (x + 1.0, h, z + 1.5), burnt(1.8, 20 + i))
    for i, (x0, x1, z, y, tone) in enumerate(((-7.0, 6.5, 3.5, 8.0, 2.8), (-6.0, 7.0, -0.5, 6.5, 2.2),
                                              (-7.5, 6.0, -4.5, 4.0, 3.0))):
        m.box("root", f"s{i}", (x0, y, z - 1.5), (x1, y + 1.0, z + 1.5), burnt(tone, 30 + i),
              pivot=(0.0, y + 0.5, z), rot=(-22.5, 0, 0))
    # as testeiras que seguram as ripas dos dois lados
    for i, x in enumerate((-5.5, 4.5)):
        m.box("root", f"rail{i}", (x, 4.0, -3.0), (x + 1.0, 5.0, 4.0), burnt(1.6, 35 + i))
        m.box("root", f"rail_hi{i}", (x, 5.0, 0.0), (x + 1.0, 6.5, 4.0), burnt(1.6, 37 + i))


# ---- 1: meia-lua de barro

def _clay(tone, seed, top=14.0, inside=None):
    return mat(CLAY, tone, seed=seed, top=top, length=5.0, force=0.9, inside=inside)


def moon_wall(m):
    def mouth(X, Y):
        return (X ** 2 + ((Y - 4.0) * 1.05) ** 2 < 5.8 ** 2) & (Y > 4.0)
    hole(m, mouth, plume(9.0, 10.0, 5.5, lean=0.4), y0=4.0, y1=19.0)
    m.box("root", "sill", (-7.0, 2.5, 4.0), (6.0, 4.5, 8.0), _clay(2.9, 41, top=None))
    m.box("root", "sill_end", (6.0, 2.5, 5.0), (7.5, 4.0, 8.0), _clay(2.2, 42, top=None))
    m.box("root", "side_w", (-6.5, 4.5, 4.5), (-4.5, 7.5, 8.0), _clay(2.4, 43))
    m.box("root", "side_e", (4.5, 4.5, 4.5), (6.5, 7.0, 8.0), _clay(2.0, 44))
    m.box("root", "sh_w", (-6.0, 7.5, 5.0), (-3.5, 9.5, 8.0), _clay(2.8, 45))
    m.box("root", "sh_e", (3.5, 7.0, 5.0), (6.0, 9.5, 8.0), _clay(2.5, 46))
    m.box("root", "top_w", (-4.5, 9.5, 4.5), (0.0, 11.0, 8.0), _clay(2.2, 47))
    m.box("root", "top_e", (0.0, 9.5, 5.0), (4.5, 11.0, 8.0), _clay(2.7, 48))
    m.box("root", "key", (-2.0, 11.0, 5.0), (1.5, 12.0, 8.0), _clay(1.9, 49))
    ember(m, "coals", -3.0, 2.0, 4.5, 5.5, 6.5, 8.0)


def _backed(outside):
    """Fundo da boca: preto por dentro, barro por fora."""
    def fn(c):
        return outside(c) if c["face"] == "south" else dark(c)
    fn._face = True
    return fn


def moon_floor(m):
    p = lambda t, s: _clay(t, s, top=10.5)
    for sgn, nm in ((-1, "w"), (1, "e")):
        xs = lambda a, b: (a, b) if sgn > 0 else (-b, -a)
        a, b = xs(4.5, 6.5)
        m.box("root", f"side_{nm}", (a, 0.0, -4.0), (b, 3.5, 5.0), p(2.4 if sgn < 0 else 2.0, 51 + sgn))
        a, b = xs(3.5, 6.0)
        m.box("root", f"sh_{nm}", (a, 3.5, -3.5), (b, 5.5, 5.0), p(2.8 if sgn < 0 else 2.5, 53 + sgn))
    m.box("root", "top", (-4.5, 5.5, -4.0), (4.5, 7.0, 5.0), p(2.3, 55))
    # a boca na frente: fundo preto com a brasa; o suspiro no alto
    m.box("root", "back", (-4.5, 0.0, 2.0), (4.5, 3.5, 5.0), _backed(p(2.1, 58)))
    m.box("root", "back_hi", (-3.5, 3.5, 2.0), (3.5, 5.5, 4.5), _backed(p(2.5, 59)))
    m.box("root", "lip", (-5.5, 0.0, -5.0), (5.0, 1.0, -4.0), p(2.9, 56))
    ember(m, "coals", -3.0, 2.0, 0.0, 1.0, -1.0, 2.0)
    for nm, x0, x1, z0, z1, h in (("n", -2.5, 2.5, -1.0, 0.0, 8.0), ("s", -2.5, 2.5, 3.0, 4.0, 9.0),
                                  ("w", -3.5, -2.5, -1.0, 4.0, 8.5), ("e", 2.5, 3.5, -1.0, 4.0, 8.0)):
        m.box("root", f"rim_{nm}", (x0, 7.0, z0), (x1, h, z1), p(2.0, 57))
    m.box("root", "vent_hole", (-2.5, 7.0, 0.0), (2.5, 7.5, 3.0), dark)


# ---- 2: tábua levantada

def _board(tone, seed, low, reach=4.5):
    """Tábua lavada, chamuscada de `low` para cima."""
    def fn(c):
        base = mat(PLANK, tone, seed=seed, patch=0.6, lip=0.7)(c)
        rgb = np.array(base.rgb, float)
        x = np.broadcast_to(np.asarray(c["wx"], float), (c["h"], c["w"]))
        y = np.broadcast_to(np.asarray(c["wy"], float), (c["h"], c["w"]))
        edge = reach * (0.45 + 0.55 * ((np.floor(x / 1.5).astype(int) * 5 + seed) % 7) / 6.0)
        d = (y - low) / edge
        rgb = np.where((d < 0.45)[..., None], HOLE + 6, np.where((d < 1.0)[..., None], rgb * 0.4 + np.array(CHAR[1]) * 0.6, rgb))
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def board_wall(m):
    hole(m, ragged(-7.0, 6.5, 2.0, 14.0), plume(13.0, 7.0, 5.0, lean=-0.5))
    m.box("root", "cleat", (-7.5, 13.5, 5.5), (6.0, 15.0, 8.0), mat(PLANK, 2.4, seed=61))
    piv = (0.0, 14.0, 7.25)
    for i, (x0, x1, y0, tone) in enumerate(((-4.5, -2.0, 6.0, 3.0), (-1.5, 1.0, 5.0, 2.1), (1.5, 3.5, 7.0, 2.7))):
        m.box("root", f"plank{i}", (x0, y0, 6.75), (x1, 14.0, 7.75), _board(tone, 63 + i, y0 - 2.0, 5.5),
              pivot=piv, rot=(22.5, 0, 0))
    m.box("root", "batten", (-5.0, 9.0, 6.25), (4.0, 10.5, 6.75), burnt(2.9, 69), pivot=piv, rot=(22.5, 0, 0))
    m.box("root", "sill", (-6.5, 1.0, 5.5), (7.0, 2.5, 8.0), burnt(2.2, 66))
    m.box("root", "wedge", (0.5, 2.5, 3.5), (2.5, 3.5, 7.0), mat(CHAR, 3.6, seed=67))
    m.box("root", "prop", (1.0, 3.5, 3.5), (2.0, 7.5, 4.5), mat(CHAR, 3.8, seed=68))
    ember(m, "coals", -4.5, 0.5, 2.5, 3.5, 7.0, 8.0)


def board_floor(m):
    flue(m, w=6.0, z0=-5.0, z1=6.0, h=2.0)
    m.box("root", "hinge", (-7.0, 2.0, 5.0), (6.5, 3.5, 6.5), mat(PLANK, 2.4, seed=71))
    for i, (x0, x1, z0, tone) in enumerate(((-6.0, -2.0, -5.5, 2.9), (-2.0, 1.5, -6.5, 2.2), (1.5, 5.5, -4.5, 2.6))):
        m.box("root", f"plank{i}", (x0, 3.0, z0), (x1, 4.0, 6.0), _board_flat(tone, 73 + i, z0),
              pivot=(0.0, 3.5, 5.5), rot=(22.5, 0, 0))
    m.box("root", "wedge", (1.0, 2.0, -5.0), (3.5, 5.0, -3.5), mat(CHAR, 3.4, seed=77))
    m.box("root", "wedge_top", (1.5, 5.0, -4.5), (3.0, 7.0, -3.0), mat(CHAR, 3.8, seed=78))


def _board_flat(tone, seed, tip):
    def fn(c):
        rgb = np.array(mat(PLANK, tone, seed=seed, patch=0.6, lip=0.4)(c).rgb, float)
        z = np.broadcast_to(np.asarray(c["wz"], float), (c["h"], c["w"]))
        d = (z - tip) / 3.5
        rgb = np.where((d < 0.5)[..., None], HOLE + 6, np.where((d < 1.1)[..., None], rgb * 0.4 + np.array(CHAR[1]) * 0.6, rgb))
        if c["face"] == "down":
            rgb = rgb * 0.7
        return Paint(rgb=rgb)
    fn._face = True
    return fn


# ---- 3: grade de varas

def _stick(axis, seed):
    base = cord_paint(axis, ramp=[(34, 26, 26), (74, 58, 46), (96, 78, 58), (122, 102, 76), (146, 126, 94)], pitch=11.0,
                      across=0.3)
    return base


TIE = [(36, 26, 24), (62, 46, 32), (92, 70, 46), (118, 94, 62), (142, 118, 80)]


def _knot(m, name, x, y, z, dz=0.5, dy=2.0, w=1.0):
    m.box("root", name, (x - w, y - dy / 2, z), (x + w, y + dy / 2, z + dz), cord_paint("x", ramp=TIE, pitch=2.0))


def grid_wall(m):
    def mouth(X, Y):
        dx, dy = (X + 0.3) / 6.2, (Y - 8.0) / 6.0
        return np.abs(dx) ** 3 + np.abs(dy) ** 3 < 1.0
    hole(m, mouth, plume(12.0, 7.0, 4.5))
    xs = ((-4.5, 1.0, 15.5), (-0.5, 2.0, 16.5), (3.5, 0.5, 14.0))
    for i, (x, y0, y1) in enumerate(xs):
        m.box("root", f"v{i}", (x, y0, 5.5), (x + 1.0, y1, 6.5), _stick("y", i))
    hs = ((-7.5, 6.5, 5.0), (-6.5, 8.0, 11.5))
    for i, (x0, x1, y) in enumerate(hs):
        m.box("root", f"h{i}", (x0, y - 0.5, 4.5), (x1, y + 0.5, 5.5), _stick("x", 5 + i))
        for j, x in enumerate((x0 + 0.5, x1 - 1.5)):
            m.box("root", f"peg{i}_{j}", (x, y - 0.5, 5.5), (x + 1.0, y + 0.5, 8.0), _stick("z", 9 + j))
        for j, dy, w in (((0, 2.5, 1.0), (2, 1.5, 1.0)) if i == 0 else ((1, 2.0, 1.0),)):
            _knot(m, f"knot{i}_{j}", xs[j][0] + 0.5, y, 4.0, dy=dy, w=w)
    m.box("root", "tail", (-0.5, 3.5, 4.5), (0.0, 4.5, 5.0), cord_paint("y"))
    m.box("root", "tail_hang", (-0.5, 2.0, 4.5), (0.0, 3.5, 5.0), cord_paint("y"))
    m.box("root", "diag", (-6.0, 7.5, 6.5), (6.0, 8.5, 7.0), _stick("x", 12), pivot=(0.0, 8.0, 6.75), rot=(0, 0, 22.5))
    ember(m, "coals", -3.0, 2.5, 3.0, 4.5, 7.0, 8.0)


def grid_floor(m):
    flue(m, w=5.5, z0=-5.0, z1=5.5, h=1.5)
    for i, (x, z, h) in enumerate(((-5.5, -5.0, 4.5), (4.5, -5.0, 5.0), (-5.5, 4.5, 5.0), (4.5, 4.5, 4.5))):
        m.box("root", f"post{i}", (x, 1.5, z), (x + 1.0, h, z + 1.0), _stick("y", i))
        if h < 5.0:
            m.box("root", f"post_cap{i}", (x, h, z), (x + 1.0, 5.0, z + 1.0), cord_paint("y"))
    # varas em z por baixo, em x por cima, pontas desencontradas
    for i, (x, z0, z1) in enumerate(((-5.5, -7.0, 7.0), (-2.0, -6.0, 7.5), (1.5, -7.5, 6.0), (4.5, -6.5, 7.0))):
        m.box("root", f"a{i}", (x, 5.0, z0), (x + 1.0, 6.0, z1), _stick("z", 20 + i))
    for i, (z, x0, x1) in enumerate(((-4.0, -7.5, 6.5), (0.0, -6.5, 7.5), (3.5, -7.0, 6.0))):
        m.box("root", f"b{i}", (x0, 6.0, z), (x1, 7.0, z + 1.0), _stick("x", 30 + i))
        for j, x in enumerate((-5.5, 1.5) if i != 1 else (-2.0, 4.5)):
            m.box("root", f"knot{i}_{j}", (x - 0.5, 7.0, z - 0.5), (x + 1.5, 7.5, z + 1.5), cord_paint("x", ramp=TIE, pitch=2.0))


DESIGNS = ((slats_wall, slats_floor), (moon_wall, moon_floor), (board_wall, board_floor), (grid_wall, grid_floor))


def model(m, face, variant):
    DESIGNS[variant][0 if face == "wall" else 1](m)
