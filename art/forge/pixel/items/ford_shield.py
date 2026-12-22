"""Costado de bote (família shield; ficha art/forge/fichas/item_ford_shield.md). Um pedaço da proa de um bote quebrado:
a roda de proa de pé num dos lados, seis tábuas trincadas (cada uma monta sobre a de baixo) que saem dela e acabam no
bojo, o topo onde o casco partiu, e um rombo remendado com breu. No verso, uma caverna do bote e corda para o braço.

Coordenadas do item (hold="shield"): frente em +Z, a mão em (0, 0, -2). De frente, +X é a direita de quem olha."""
import numpy as np

from forge.core import Model
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Costado de bote", name_en="Hull Board", kind="held3d", out="item/ford_shield.png",
            focus=(17, 12), compare=["oak_boat", "short_sword"], **{"class": "shield"},
            variants=dict(property="minecraft:blocking", names=["rest", "raised"]),
            desc="Meia proa de um bote que não voltou inteiro. Ainda segura o que vem de frente.")

PITCH = V.cols("0f0c0d", "1b1516", "2b2120", "43322b")                      # breu: quase preto, com brilho gasto
# tábuas, de cima para baixo: (y0, y1, dobra x onde o casco vira para trás, ajuste da ponta, tom, semente)
STRAKES = [(7.0, 10.0, 3.0, -0.5, 3, 3), (3.5, 7.0, 4.0, 0.5, 4, 11), (0.0, 3.5, 3.5, 0.0, 3, 23),
           (-3.5, 0.0, 3.0, 0.5, 4, 31), (-7.0, -3.5, 2.0, 0.0, 3, 47), (-10.5, -7.0, 0.5, 0.0, 4, 53)]
# a roda de proa: (y0, y1, x da borda de fora); 2 px de largura, curva para dentro até a ponta
STEM = [(5.0, 11.5, -7.0), (1.0, 5.0, -6.5), (-1.5, 1.0, -6.0), (-3.5, -1.5, -5.5), (-5.0, -3.5, -5.0),
        (-6.5, -5.0, -4.5), (-7.5, -6.5, -4.0), (-8.5, -7.5, -3.5), (-9.5, -8.5, -3.0), (-10.5, -9.5, -2.5),
        (-11.5, -10.5, -2.0), (-12.5, -11.5, -1.5)]
PATCH = (2.0, 2.5, 2.75, 1.5)                                              # centro e meias medidas da tabuinha
TILT = 22.5


def edge(y):
    """O bojo: até onde vai a tábua na altura y (em meios pixels)."""
    return np.round(7.0 * max(0.0, 1 - ((y - 4.0) / 15.5) ** 2) ** 0.6 * 2) / 2


def stem_x(y):
    return next((x for y0, y1, x in STEM if y >= y0), STEM[-1][2])


def start(y0):
    """Onde a tábua que desce até y0 começa: por dentro da roda de proa, sem sobrar para fora dela."""
    return stem_x(y0) + 0.5


def _patch_uv(X, Y):
    a = np.radians(TILT)
    dx, dy = X - PATCH[0], Y - PATCH[1]
    return dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)


def pitch_at(X, Y, grow=1.0):
    """Quanto para dentro do breu está o ponto (> 0 = breu): uma borda torta em volta do remendo e três escorridos."""
    u, v = _patch_uv(X, Y)
    d = np.maximum(np.abs(u) - PATCH[2], np.abs(v) - PATCH[3])
    wob = V._hash(np.floor(X * 2 / 3), np.floor(Y * 2 / 3), 5)
    inside = grow + (wob - 0.45) * 1.1 - d
    for x, y1 in ((0.5, -2.5), (3.5, -4.5)):
        run = np.where((np.abs(X - x) <= 0.5) & (Y < PATCH[1]) & (Y > y1), 0.4, -1)
        inside = np.maximum(inside, run)
    return inside


def _plank(k):
    y0, y1, _, _, base, seed = STRAKES[k]

    def tone(X, Y):
        """Tábua calma: um tom, com poucos veios compridos."""
        row = np.floor(Y * 2).astype(int)
        seg = np.floor((X * 2 + np.floor(V._hash(row, 1, seed) * 11)) / 11)
        h = V._hash(row, seg, seed + 3)
        return np.where(h < 0.17, base - 1, np.where(h > 0.93, base + 1, base))

    def post(X, Y, Z, c, out):
        f = c["face"]
        if f in ("south", "north"):
            v = tone(X, Y) - (1 if f == "north" else 0)
            if f == "south":
                if k:
                    v = np.where(Y > y1 - 1.0, 1, v)                       # sombra da tábua de cima
                worn = V._hash(np.floor((X * 2 + seed) / 5), k, 9) > 0.35
                v = np.where((Y < y0) & worn, np.minimum(base + 1, 5), v)  # a beirada gasta, em trechos compridos
            out = V.WOOD[np.clip(v, 1, 5)]
            d = pitch_at(X, Y, 1.0 if f == "south" else 0.3)
            shine = V._hash(np.floor(X), np.floor(Y * 2), 15)
            v = np.where(d > 0.45, np.where(shine > 0.88, 2, 1), 3)
            out[d > 0] = PITCH[v][d > 0]
        return out
    return V.wood(base=base, seed=seed, axis="x", post=post)


def _patch(X, Y, Z, c, out):
    if c["face"] == "south":
        x, y = X - PATCH[0], Y - PATCH[1]
        out[np.abs(y + 0.25) < 0.26] = V.CUT[1]                            # um veio só, comprido
        for px, py in ((-2.25, 0.75), (2.25, -0.75), (2.25, 0.75)):        # três cavilhas; a quarta caiu
            out[(np.abs(x - px) < 0.3) & (np.abs(y - py) < 0.3)] = V.HEART[1]
    return out


# erguido, a roda de proa fica do lado da mira: um pouco mais para fora e para baixo que o escudo do jogo
RAISED = {"firstperson_lefthand": dict(translation=[9, 3, -11]), "firstperson_righthand": dict(translation=[-13, 3, -11])}


def model3d(variant=0):
    m = Model("ford_shield", texture=128, k=2, color="free")
    m.bone("root")
    for k, (y0, y1, fold, extra, base, seed) in enumerate(STRAKES):
        p, x0 = _plank(k), start(y0)
        if k == 0:                                                         # o topo partido, cada pedaço numa altura
            for n, (a, b, top) in enumerate(((x0, -3.0, 10.0), (-3.0, -0.5, 11.0), (-0.5, 1.5, 10.0), (1.5, fold, 9.0))):
                O.box(m, f"s0_{n}", (a, b), (y0, top), (0.5, 1.5), p)
        else:
            O.box(m, f"s{k}", (x0, fold), (y0, y1), (0.5, 1.5), p)
        # o bojo: a ponta da tábua recua meio pixel (o casco vira) e segue a curva em trechos
        cuts = np.linspace(y0, y1, 3 if k < 4 else 4)
        cuts = np.round(cuts * 2) / 2
        for n in range(len(cuts) - 1):
            a, b = float(cuts[n]), float(cuts[n + 1])
            x1 = float(edge((a + b) / 2)) + extra
            if k == 0 and n == 1:
                x1 -= 2.0                                                  # canto lascado
            if x1 > fold:
                O.box(m, f"s{k}b{n}", (fold, x1), (a, b), (0.0, 1.0), p)
        # a beirada de baixo monta sobre a próxima tábua
        # (a dobra dela é a mais de fora das duas tábuas: com a própria, as frentes coincidem e tremem)
        x1 = float(edge(y0 + 0.5)) + extra
        fold = max(fold, STRAKES[k + 1][2] if k + 1 < len(STRAKES) else fold)
        O.box(m, f"s{k}lip", (start(y0 - 0.5), min(fold, x1)), (y0 - 0.5, y0 + 1.0), (1.0, 2.0), p, inflate=0.01)
        if x1 > fold:
            O.box(m, f"s{k}lipb", (fold, x1), (y0 - 0.5, y0 + 1.0), (0.5, 1.5), p, inflate=0.02)
    # roda de proa: cerne grosso que se curva para dentro embaixo e passa da ponta
    heart = V.wood(V.HEART, base=3, seed=71)
    for n, (y0, y1, x) in enumerate(STEM):
        O.box(m, f"stem{n}", (x, x + 2.0), (y0, y1), (0.0, 2.5), heart, inflate=0.03)
    O.box(m, "stem_top", (-7.0, -6.0), (11.5, 12.5), (0.5, 2.0), heart)    # a lasca da quebra
    # remendo
    px, py, hw, hh = PATCH
    O.box(m, "patch", (px - hw, px + hw), (py - hh, py + hh), (1.5, 2.5),
          V.wood(V.WOOD, base=5, seed=83, axis="x", post=_patch), pivot=(px, py, 2.0), rot=(0, 0, TILT))
    # verso: a caverna e as cordas
    rib = V.wood(V.HEART, base=3, seed=91)
    for n, (y0, y1, x) in enumerate(((2.0, 9.0, 3.0), (-3.0, 2.0, 2.5), (-7.5, -3.0, 1.5))):
        O.box(m, f"rib{n}", (x, x + 1.5), (y0, y1), (-1.0, 0.5), rib, inflate=0.015)
    rope = V.rope()
    O.box(m, "grip", (-0.5, 0.5), (-3.0, 3.0), (-3.5, -2.5), rope)
    for s, y in (("t", 2.5), ("b", -3.5)):
        O.box(m, f"grip_{s}", (-0.5, 0.5), (y, y + 1.0), (-3.0, 0.5), V.rope("x"), inflate=0.02)
    # a alça do braço (o braço parado passa por x = 2..6 e z = -4..0; erguido, chega por cima, em x < 3,3)
    side = V.rope("x")
    O.box(m, "strap", (4.5, 5.5), (-2.0, 2.0), (-5.0, -4.0), rope)
    for s, y0, y1, k0, k1 in (("t", 2.0, 3.0, 2.5, 3.5), ("b", -3.0, -2.0, -3.5, -2.5)):
        O.box(m, f"strap_{s}", (4.5, 5.5), (y0, y1), (-4.5, -2.5), side, inflate=0.01)
        O.box(m, f"strap_{s}2", (4.5, 5.5), (k0, k1), (-2.5, 0.5), side)
    # o nó da alça de baixo e a ponta solta, que aparece pela frente abaixo do bojo
    O.box(m, "knot", (4.0, 6.0), (-4.5, -3.0), (-1.0, 0.0), side, inflate=0.03)
    O.box(m, "tail", (5.0, 6.0), (-7.0, -4.0), (-1.0, 0.0), rope, pivot=(5.5, -4.0, -0.5), rot=(0, 0, 22.5))
    # amarração da mão em volta da costela
    O.box(m, "lash", (2.0, 4.5), (-1.0, 1.0), (-1.5, 0.0), rope, inflate=0.04)
    hold = "shield_raised" if variant else "shield"
    return dict(model=m, hold=hold, grip=(0, 0, 0), display=RAISED if variant else None)


BLOT = ["....o####o..",
        ".o######wwo.",
        "o###wwwwpw#o",
        "#wwwwwwwcc##",
        "#wwwccc####o",
        "o#ccc#####o.",
        ".o######.#..",
        ".........#..",
        ".........o.."]


def build(variant=0):
    """O escudo de frente, 1 texel = 0,85 px do modelo, com as tábuas em 4 fileiras cheias (sombra, corpo, beirada)."""
    ic = O.Icon((0, 0))
    S = 0.85
    for yy in range(1, 31):
        for xx in range(2, 30):
            X, Y = (xx - 15.5) * S, (15.2 - yy) * S - 0.4
            for k, (y0, y1, fold, extra, base, seed) in enumerate(STRAKES):
                top = y1 if k else 10.0 if X < -3 else 11.0 if X < -0.5 else 10.0 if X < 1.5 else 9.0 if X < 4.5 else 8.2
                if y0 <= Y < top and start(y0) <= X < edge(y0 + 1.2) + extra:
                    v = base - (1 if X > fold + 0.5 else 0)
                    if k and Y + S >= y1:
                        v = 2
                    elif Y - S < y0:
                        v = min(base + 1, 4)
                    elif V._hash(xx // 5, yy, seed) < 0.2:
                        v = 3
                    ic.put(xx, yy, V.WOOD[int(np.clip(v, 1, 5))], "wood")
            sx = stem_x(Y)
            if -12.5 <= Y <= 11.8 and sx <= X < sx + 2.2:
                ic.put(xx, yy, V.HEART[4 if X < sx + 0.9 else 2], "heart")
    # o remendo, à mão: tábua clara torta numa mancha cheia de breu, com um escorrido só e uma cavilha só (dois de
    # qualquer um deles viram um rosto)
    for j, row in enumerate(BLOT):
        for i, ch in enumerate(row):
            if ch != ".":
                rgb, part = {"#": (PITCH[1], "char"), "o": (PITCH[3], "char"), "w": (V.WOOD[5], "cut"),
                             "c": (V.CUT[1], "cut"), "p": (V.HEART[1], "cut")}[ch]
                ic.put(12 + i, 9 + j, rgb, part)
    return V.draw("ford_shield", META, ic)
