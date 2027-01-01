"""Comum às armaduras de pano, couro e ferro batido (docs/REFINO.md 6.3). Começa com "_": não é item, o build e o install pulam.

Regra do corpo, do parecer de 2026-12-31 ("um pouquinho gordo demais"): a roupa anda **rente**. A primeira camada é a caixa do corpo com
`inflate` SKIN (a roupa da skin sobra 0,25); a segunda é uma placa de meio pixel encostada no corpo, com inflate de 0,1. O que fica além de 1 px do
corpo é só o que conta a história da peça (uma aba, um rolo, um aro), de um lado só. Duas caixas que se encontram usam inflates diferentes.

    hide(ramp, base, seed, stitch, post)    couro chapado: quina gasta em cima, escura embaixo, costura nos lados pedidos
    cloth(ramp, base, seed, folds, post)    pano: dois tons e poucas dobras compridas que descem
    fleece(ramp, base, seed)                lã de carneiro: tufos em fiada desencontrada, sombra embaixo de cada um
    quilt(ramp, base, step)                 pano acolchoado, costurado em pé
    iron(base, ramp, post)                  ferro batido (o de _oficio)
    leg, sleeve, boot                       a perna, a manga, a bota
    icon, trousers, boots, stamp, finish    o ícone em letras; a calça e o par de botas prontos, para carimbar por cima

`post(c, rgb)` pinta por cima de cada face e devolve rgb; `c` traz face, h, w, X, Y, Z, px, py, cube."""
import numpy as np

from forge.core import Paint
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items._oficio import cols

SKIN = 0.3
#             0         1         2         3         4         5
SADDLE = cols("21110d", "3b2016", "5a3322", "774730", "935f3f", "b17f56")   # castanho de sela, engraxado
FLAP = cols("1a0e0c", "2d1813", "44261c", "5c3626", "774a33", "95664a")     # o mesmo couro, mais escuro de suor
TAN = cols("4a3320", "79572f", "a07a48", "bd9964", "d3b581")                # couro cru
LINEN = cols("5d5041", "85765f", "a89a7e", "c5b99b", "ddd3b8")              # a camisa crua
WOOL = cols("1d2833", "2e3e4c", "435868", "5c7484", "7d95a0")               # azul desbotado
CREAM = cols("8e8467", "b9ae8c", "d8cfae")
ROPE = V.ROPE
SIDE = {"north": 1, "south": 2, "east": 3, "west": 4}


def full(rgb):
    return Paint(rgb=rgb, alpha=np.ones(rgb.shape[:2]))


def face(fn):
    def paint(c):
        return full(fn(c))
    paint._face = True
    return paint


def grid(c):
    return np.mgrid[0:c["h"], 0:c["w"]]


def pick(ramp, v):
    return ramp[np.clip(v, 0, len(ramp) - 1).astype(int)]


def hide(ramp=SADDLE, base=3, seed=0, stitch=(), worn=0.05, post=None, thread=None):
    """Couro. stitch: os lados com costura ("up", "down", "left", "right" da face), um ponto sim e um não, a um texel da borda."""
    thread = thread if thread is not None else (TAN[2] if ramp is SADDLE else TAN[1])

    def fn(c):
        h, w = c["h"], c["w"]
        jj, ii = grid(c)
        turn = {"up": 1, "down": -1}.get(c["face"], 0)
        v = np.full((h, w), base + turn)
        side = SIDE.get(c["face"], 5)
        if min(h, w) > 4:                                           # riscos compridos e rasos: mancha redonda vira camuflagem
            mark = V._hash(np.floor((ii + seed) / 5), jj, seed + side)
            v = np.where(mark > 1 - worn, v + 1, np.where(mark < worn, v - 1, v))
        if h > 2:
            rub = V._hash(np.floor(ii / 3), 3, seed + side * 7) > 0.3
            v = np.where((jj == 0) & rub, base + turn + 1, v)
            v = np.where(jj == h - 1, base + turn - 1, v)
        rgb = pick(ramp, v)
        if c["face"] in ("up", "down"):
            return rgb
        for s in stitch:
            along, off = (ii, jj if s == "up" else h - 1 - jj) if s in ("up", "down") else (jj, ii if s == "left" else w - 1 - ii)
            rgb[(off == 1) & (along % 4 < 2)] = thread
        return post(c, rgb) if post else rgb
    return face(fn)


def cloth(ramp=LINEN, base=3, seed=0, folds=0.2, post=None):
    def fn(c):
        h, w = c["h"], c["w"]
        jj, ii = grid(c)
        side = SIDE.get(c["face"], 5)
        v = np.full((h, w), base + {"up": 1, "down": -2}.get(c["face"], 0))
        if folds and h > 4:
            f = V._hash(ii + np.floor(jj / 4), np.floor((jj + 3 * side) / 7), seed + side)
            v = np.where(f < folds, v - 1, v)
        v = np.where((jj == h - 1) & (h > 3), v - 1, v)
        rgb = pick(ramp, v)
        return post(c, rgb) if post and c["face"] not in ("up", "down") else rgb
    return face(fn)


def fleece(ramp, base=3, seed=0, post=None):
    """Cachos de 6x4 texels em fiadas desencontradas: a sombra é só a curva de baixo de cada um, e um em cada cinco some."""
    def fn(c):
        jj, ii = grid(c)
        side = SIDE.get(c["face"], 5)
        row, down = (jj + side) // 4, (jj + side) % 4
        col, at = (ii + 3 * (row % 2) + side) // 6, (ii + 3 * (row % 2) + side) % 6
        tone = V._hash(col, row, seed + side)
        v = np.full(ii.shape, base + {"up": 1, "down": -1}.get(c["face"], 0))
        v = np.where((down == 1 - (at == 3)) & (at > 1) & (at < 5), v + 1, v)
        curl = ((down == 3) & (at > 0) & (at < 5)) | ((down == 2) & ((at == 0) | (at == 5)))
        v = np.where(curl & (tone > 0.2), v - 1, v)
        v = np.where((down == 3) & ((at == 2) | (at == 3)) & (tone > 0.6), v - 1, v)
        rgb = pick(ramp, v)
        return post(c, rgb) if post else rgb
    return face(fn)


def quilt(ramp, base=3, step=4, seed=0, post=None):
    """Acolchoado em pé: cada gomo claro de um lado e escuro na costura, com um ponto puxado aqui e ali."""
    def fn(c):
        h, w = c["h"], c["w"]
        jj, ii = grid(c)
        v = np.full((h, w), base + {"up": 1, "down": -1}.get(c["face"], 0))
        if c["face"] not in ("up", "down"):
            at = np.floor((c["X"] if c["face"] in ("north", "south") else c["Z"]) * 2).astype(int) % step
            v = np.where(at == 0, v - 1, np.where(at == 1, v + 1, v))
            v = np.where((at == 0) & (V._hash(ii, jj // 3, seed) > 0.72), v - 1, v)
            v = np.where((jj == h - 1) & (h > 3), v - 1, v)
        rgb = pick(ramp, v)
        return post(c, rgb) if post and c["face"] not in ("up", "down") else rgb
    return face(fn)


def iron(base=3, ramp=None, post=None):
    def fn(c):
        rgb = O.iron_rgb(c, (c["h"], c["w"]), base, **({} if ramp is None else dict(ramp=ramp)))
        return post(c, rgb) if post else rgb
    return face(fn)


def rope(axis="x", seed=0):
    return V.rope(axis, seed=seed)


def ring(hole, ramp=None, base=4):
    """Fivela ou argola: ferro na beira da frente (norte) ou de fora (leste e oeste), o furo na cor do que está atrás."""
    ramp = O.IRON if ramp is None else ramp

    def fn(c):
        rgb = O.iron_rgb(c, (c["h"], c["w"]), base, ramp=ramp)
        if c["face"] == "north":
            rgb[c["edge"] >= 1] = hole
            rgb[(c["edge"] >= 1) & (c["py"] == c["h"] // 2)] = ramp[min(base, len(ramp) - 1)]
        return rgb
    return face(fn)


def square(ramp, seed=8, rim=None):
    """post de um remendo: pontos largos e desiguais em volta da face."""
    def post(c, rgb):
        if min(c["h"], c["w"]) > 3:
            jj, ii = grid(c)
            edge = np.minimum.reduce([ii, jj, c["w"] - 1 - ii, c["h"] - 1 - jj]) == 0
            rgb[edge & (V._hash(ii // 2, jj // 2, seed) > 0.45)] = ramp[1] if rim is None else rim
        return rgb
    return post


# as partes que toda peça repete ------------------------------------------------------------------------------------------

def sleeve(m, side, y, paint, grow=SKIN, name="sleeve"):
    """A manga de y a y no braço "r" ou "l"."""
    return m.put(side + "arm", f"{name}_{side}", (4, 8) if side == "r" else (-8, -4), y, (-2, 2), paint, inflate=grow)


def leg(m, side, y, paint, grow=SKIN, name="leg", part="leg"):
    """A perna de y a y. As duas se encontram no meio: a esquerda é 0,03 mais rente para as faces não tremerem."""
    return m.put(side + part, f"{name}_{side}", (0, 4) if side == "r" else (-4, 0), y, (-2, 2), paint,
                 inflate=grow - (0.03 if side == "l" else 0))


def boot(m, side, y, paint, grow=0.45, name="boot"):
    return leg(m, side, y, paint, grow, name, "boot")


def mirror(side, x):
    """A faixa de x do lado direito, espelhada para o esquerdo."""
    return x if side == "r" else (-x[1], -x[0])


def icon(name, meta, rows, inks, at=(3, 4), dark=None):
    """O ícone em letras: inks = {letra: (cor, parte)}; dark = {parte: cor do contorno}."""
    ic = O.Icon((0, 0))
    stamp(ic, rows, inks, at)
    return finish(name, meta, ic, dark)


def stamp(ic, rows, inks, at):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in ". ":
                ic.put(at[0] + i, at[1] + j, *inks[ch])


def finish(name, meta, ic, dark=None):
    edge = {"hide": SADDLE[0], "flap": FLAP[0], "cloth": SADDLE[0], "iron": O.IRON[0], "wool": WOOL[0], **(dark or {})}
    return O.draw_icon(Sprite(name, size=32, color="free", focus=meta["focus"], max_colors=32), ic.outline({k: (v, v) for k, v in edge.items()}))


def trousers(right, left, base=3, seed=0, short=0, parts=("cloth", "cloth")):
    """O ícone de uma calça vista de frente, só as duas pernas: right é a da esquerda de quem olha. short: linhas a menos na perna
    esquerda de quem veste. Volta o Icon, para carimbar (stamp) o que a peça tem por cima."""
    ic = O.Icon((0, 0))
    for j in range(25):
        spread = max(0, j - 8) // 6
        for side, ramp, part in ((0, right, parts[0]), (1, left, parts[1])):
            if side and j >= 25 - short:
                continue
            x0, x1 = (8 - spread, 15 if j < 9 else 13 - spread) if side == 0 else (16 if j < 9 else 18 + spread, 23 + spread)
            for x in range(x0, x1 + 1):
                v = base + (x <= x0 + 1) - (x >= x1 - 1) - (j > 22 - (short if side else 0))
                v -= bool(j > 2 and V._hash(x + j // 5, j // 6, seed + side) < 0.18)
                v -= bool(8 <= j <= 10 and abs(x - 15.5) < 3)
                ic.put(x, 4 + j, pick(ramp, v), part)
            if j < 2:
                for x in range(x0, x1 + 1):
                    ic.put(x, 4 + j, pick(ramp, base - 1 + (j == 0)), part)
    return ic


def boots(ramp, base=3, sole=None, shaft=12, seed=0, part="hide", solepart="flap", toe=0):
    """O ícone do par de lado, a ponta para a direita: o pé de trás mais escuro e mais alto. Devolve (Icon, (x, y) do cano da frente)."""
    ic = O.Icon((0, 0))
    sole = FLAP if sole is None else sole
    for n, (ox, oy, low) in enumerate(((13, 2, 1), (4, 9, 0))):
        top = 17 - shaft
        for j in range(top, 19):
            x0, x1 = 0, 6
            if j >= 12:
                x1 = min(13 + toe, 6 + (j - 11) * 3)
            if j == 17:
                x1 = 13 + toe
            for x in range(x0, x1 + 1):
                if j >= 17:
                    ic.put(ox + x, oy + j, pick(sole, (3 if j == 17 else 2) - low), solepart)
                    continue
                v = base - low + (x <= 1 and j < 15) - (x >= x1 - 1) + (j == 13 and 7 <= x < x1) - (j == 16)
                v -= bool(V._hash(x // 3, j, seed + n) < 0.12)
                ic.put(ox + x, oy + j, pick(ramp, v), part)
    return ic, (4, 9 + 17 - shaft)
