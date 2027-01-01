"""Floreira de janela (`window_flower_box`, ficha art/forge/fichas/item_window_flower_box.md): a caixa de tábua presa
sob a janela, com o que o povo do vau planta ali. `connected` apoiado na parede: emenda com a vizinha e só ganha
mão-francesa onde a fileira acaba. Três plantios sorteados por posição: florida, só folhagem e samambaia, ervas.

Ponto focal: o ramo que pende por cima da tábua da frente.

Referencial: x -8..8 (left = ponta -X, à DIREITA de quem olha de frente), parede em z = 8, frente em -Z. A caixa fica
em y 1..6 (peitoril, no bloco da janela); a mão-francesa e os ramos descem para o bloco de baixo.
"""
import numpy as np

from forge.core import Paint, noise3

from ._madeira import TIMBER, flat, iron, leaf, local, pick, wood
from ._vau import LEAF, LEAF_YOUNG, STEM

META = dict(name="Floreira de Janela", name_en="Window Box", kind="connected", support="wall", k=2, sound="wood",
            variants=3, weights=[3, 2, 2], collision=False, outline="bounds", quantize="lab", texture=256,
            max_colors=56, backdrop="wall",
            desc="Caixa de peitoril que ninguém poda muito. O que transborda fica.")

SOIL = [(32, 24, 24), (46, 34, 30), (64, 48, 38), (82, 64, 48)]
WHITE = [(150, 156, 150), (188, 192, 180), (216, 216, 202), (232, 229, 214)]        # branco de flor, nunca puro
PINK = [(140, 88, 112), (178, 118, 142), (208, 154, 170), (228, 192, 196)]          # rosado desbotado
BLUE = [(72, 74, 122), (102, 108, 160), (138, 146, 192), (180, 186, 216)]           # azul-lavanda
HEART = (188, 158, 88)
SAGE = [(58, 78, 66), (84, 108, 90), (116, 138, 112), (150, 170, 138), (182, 196, 164)]

SOIL_Y = 5.5                     # tampo da terra
FRONT = 2.5                      # face da tábua da frente


# ------------------------------------------------------------------ pinturas

def soil(c):
    X, Y, Z = local(c)
    t = 1.2 + (noise3(X, Y, Z, 0.9, 7) - 0.5) * 2.4
    return Paint(rgb=pick(SOIL, t))


soil._face = True


def unseen(c):
    """Apoio que só segura a flor no lugar: na frente dela, viraria uma cruz escura."""
    return Paint(rgb=np.zeros((c["h"], c["w"], 3)), alpha=np.zeros((c["h"], c["w"])))


unseen._face = True


def bloom(ramp, tone=2.0):
    """Flor miúda numa chapa: quatro pétalas (a de cima mais clara) e o miolo."""
    def fn(c):
        w, h = c["w"], c["h"]
        px, py = np.asarray(c["px"]), np.asarray(c["py"])
        edge_x, edge_y = (px == 0) | (px == w - 1), (py == 0) | (py == h - 1)
        inside = ~(edge_x & edge_y)
        t = tone + np.where(py == 0, 1.0, 0.0) - np.where(py == h - 1, 0.8, 0.0)
        rgb = pick(ramp, t)
        heart = ~edge_x & ~edge_y
        if w > 3:
            heart = heart & (px == w // 2 - 1) & (py == h // 2 - 1)
        rgb = np.where(heart[..., None], np.array(HEART, float), rgb)
        return Paint(rgb=rgb, alpha=inside.astype(float))
    fn._face = True
    return fn


def frond(ramp, tone=2.0, flip=False):
    """Folha de samambaia: o eixo no meio e os dentes alternados, afinando na ponta."""
    def fn(c):
        w, h = c["w"], c["h"]
        px, py = np.asarray(c["px"]), np.asarray(c["py"])
        along, across, n, m = (px, py, w, h) if w >= h else (py, px, h, w)
        u = (along + 0.5) / n
        if flip:
            u = 1.0 - u
        v = (across + 0.5) / m * 2 - 1
        spine = np.abs(v) < 0.34
        reach = np.clip(1.25 - u, 0.3, 1.0)
        tooth = (np.abs(v) <= reach + 0.1) & (((along + (v > 0)) % 2) == 0)
        t = tone + np.where(v < 0, 0.8, 0.0) + np.where(u > 0.6, 0.6, 0.0) - np.where(spine, 0.6, 0.0)
        return Paint(rgb=pick(ramp, t), alpha=(spine | tooth).astype(float))
    fn._face = True
    return fn


# ------------------------------------------------------------------ plantas

class Plant:
    """Junta as peças de um plantio e numera os nomes; cada chapa ganha um plano só dela."""

    def __init__(self, m):
        self.m, self.n = m, 0

    def name(self, tag):
        self.n += 1
        return f"{tag}{self.n}"

    def box(self, a, b, paint, **kw):
        self.m.box("root", self.name("s"), a, b, paint, **kw)

    def stem(self, x, z, y0, y1, paint=None, rot=0.0):
        y0 = SOIL_Y - 0.5
        y1 = y0 + max(1, round((y1 - y0) * 2)) / 2
        kw = dict(pivot=(x, y0, z), rot=(0, 0, rot)) if rot else {}
        self.box((x - 0.25, y0, z - 0.25), (x + 0.25, y1, z + 0.25), paint or flat(STEM[1]), **kw)

    def spray(self, cx, y, sz, ramp, flowers, wide=3.0, down=0.0, tone=1.8):
        """Cacho de flor: um apoio invisível e as flores (dx, dy, tamanho) nele."""
        self.box((cx - wide / 2, y - 0.5, sz - 0.5), (cx + wide / 2, y, sz), unseen)
        if down:
            self.box((cx - 0.25, y - 0.5 - down, sz - 0.25), (cx + 0.25, y - 0.5, sz + 0.25), unseen)
        for i, (dx, dy, size) in enumerate(flowers):
            self.face(cx + dx, y + dy, sz - 0.08 - 0.035 * i, size, size, bloom(ramp, tone + 0.4 * (i % 2)))

    def face(self, x, y, z, w, h, paint, rot=0.0, axis=2):
        """Chapa virada para a rua, girada em volta do próprio centro."""
        kw = {}
        if rot:
            r = [0.0, 0.0, 0.0]
            r[axis] = rot
            kw = dict(pivot=(x, y, z), rot=tuple(r))
        self.m.card("root", self.name("c"), (x - w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), paint, **kw)

    def flat_card(self, x, y, z, w, d, paint, rot=0.0):
        """Chapa deitada (folha vista de cima), caindo para a frente com rot > 0 em X."""
        kw = dict(pivot=(x, y, z), rot=(rot, 0, 0)) if rot else {}
        self.m.card("root", self.name("h"), (x - w / 2, y, z - d / 2), (x + w / 2, y, z + d / 2), paint, **kw)

    def trail(self, x, steps, z=FRONT - 0.25, paint=None):
        """Ramo que sai da terra, passa por cima da tábua e desce; steps = [(quanto desce, quanto anda em x)].
        Devolve os nós (x, y)."""
        p = paint or flat(STEM[1])
        y = 6.5
        self.box((x - 0.25, SOIL_Y, 3.5), (x + 0.25, y, 4.0), p)
        self.box((x - 0.25, y - 0.5, z - 0.25), (x + 0.25, y, 3.5), p)
        y -= 0.5
        nodes = [(x, y)]
        for down, side in steps:
            self.box((x - 0.25, y - down, z - 0.25), (x + 0.25, y, z + 0.25), p)
            y -= down
            if side:
                a, b = sorted((x, x + side))
                self.box((a, y - 0.25, z - 0.5), (b, y + 0.25, z), p)
                x += side
            nodes.append((x, y))
        return nodes


def mound(p, leaves, ramp):
    """Moita que transborda: (x, y, z, largura, altura, giro, tom)."""
    for i, (x, y, z, w, h, rot, tone) in enumerate(leaves):
        if y - h / 2 > SOIL_Y + 0.25:
            p.stem(x, z + 0.1, SOIL_Y - 0.25, y)
        p.face(x, y, z, w, h, leaf(ramp, tone, flip=i % 2 == 1), rot=rot)


def flowering(p):
    mound(p, ((-6.0, 7.0, 3.6, 4.0, 2.5, 22.5, 1.6), (-3.0, 7.5, 5.2, 4.0, 2.5, -45.0, 1.2),
              (0.0, 7.0, 3.2, 4.5, 2.5, -22.5, 2.0), (3.0, 8.0, 5.4, 4.0, 2.5, 45.0, 1.2),
              (5.8, 7.0, 3.8, 4.0, 2.5, -22.5, 1.8), (-5.0, 8.5, 6.0, 3.5, 2.0, -22.5, 1.0),
              (1.5, 9.0, 6.2, 3.5, 2.0, 22.5, 0.8), (6.2, 8.5, 5.8, 3.0, 2.0, 45.0, 1.0),
              (-1.5, 6.25, 2.49, 3.5, 2.0, 45.0, 2.4), (6.8, 5.5, 2.2, 3.0, 2.0, -45.0, 2.0)), LEAF)
    for x, z, rot in ((-5.75, 4.5, 22.5), (-2.0, 3.8, 45.0), (4.75, 4.2, 22.5)):
        p.flat_card(x, SOIL_Y + 1.0, z, 3.5, 3.0, leaf(LEAF_YOUNG, 1.2), rot=rot)
        p.stem(x, z, SOIL_Y - 0.25, SOIL_Y + 1.0)
    # três touceiras de flor, de alturas diferentes
    for x, z, top in ((-4.0, 3.45, 9.5), (3.6, 3.85, 10.5), (0.4, 3.15, 8.0)):
        p.stem(x, z, SOIL_Y - 0.25, top)                     # logo atrás do cacho, para não riscar as flores
    p.spray(-4.0, 9.5, 3.2, WHITE, ((0.0, 0.75, 2.0), (-1.5, 0.25, 2.0), (1.4, 0.0, 2.0), (0.4, -1.0, 1.5),
                                     (-2.4, -0.75, 1.5), (1.0, 0.75, 1.5)), wide=4.0, tone=2.0)
    p.spray(3.6, 10.5, 3.6, PINK, ((0.0, 0.75, 2.0), (-1.25, -0.25, 2.0), (1.25, -0.75, 2.0), (0.25, -1.25, 1.5),
                                   (1.5, 0.5, 1.5)), wide=3.5, tone=2.0)
    p.spray(0.4, 8.0, 2.9, WHITE, ((0.0, 0.5, 1.5), (1.0, -0.25, 2.0), (-1.1, -0.5, 1.5), (2.0, 0.0, 1.5)),
            wide=3.5, tone=1.8)
    p.flat_card(-4.0, 10.25, 3.0, 2.0, 2.0, bloom(WHITE, 2.4))
    # o que pende: um ramo comprido de azul-lavanda e um curto rosado
    nodes = p.trail(3.0, ((2.0, 0.5), (2.5, -0.0), (2.0, 1.0), (2.0, 0.0), (1.5, -0.5)))
    for i, (x, y) in enumerate(nodes[1:-1]):
        side = 1 if i % 2 else -1
        p.face(x + side * 1.2, y + 0.4, 2.3 - 0.05 * i, 2.5, 1.5, leaf(LEAF, 2.4, flip=side < 0), rot=side * 22.5)
    ex, ey = nodes[-1]
    p.spray(ex, ey, 2.3, BLUE, ((0.0, -0.5, 2.5), (-1.5, 0.25, 2.0), (1.5, 0.25, 2.0), (-0.5, -2.0, 2.0),
                                 (0.9, -1.4, 1.5), (1.25, 2.75, 1.5), (-0.25, 1.5, 2.0)), down=2.0, tone=2.2)
    # flores miúdas rente à borda
    for i, (x, y, size, ramp) in enumerate(((-5.9, 6.5, 1.5, WHITE), (-2.6, 6.25, 2.0, WHITE), (-1.0, 7.0, 1.5, PINK),
                                            (1.6, 6.25, 1.5, BLUE), (5.2, 6.75, 2.0, WHITE), (5.9, 6.0, 1.5, PINK))):
        top = 5.5 + max(1, round((y - 5.5) * 2)) / 2
        p.box((x - 0.25, 5.5, 2.0), (x + 0.25, top, 2.5), unseen)
        p.face(x, y, 2.44 - 0.035 * i, size, size, bloom(ramp, 1.8 + 0.4 * (i % 2)))
    nodes = p.trail(-5.0, ((2.0, -0.5), (1.5, -0.5)))
    p.face(nodes[1][0] + 1.0, nodes[1][1], 2.1, 2.5, 1.5, leaf(LEAF, 2.6), rot=-22.5)
    p.spray(nodes[-1][0], nodes[-1][1], 2.3, PINK, ((0.0, -0.5, 2.0), (-1.0, 0.5, 1.5), (0.9, 0.0, 1.5)),
            wide=2.0, tone=1.6)


def arch(p, x, y, z, side, ramp, tone, long=5.0):
    """Fronde em arco para um lado: sobe, deita e a ponta cai. side = +1 para +X."""
    p.stem(x, z, SOIL_Y - 0.25, y)
    a = (x + side * 1.4, y + 1.4)
    p.face(a[0], a[1], z, long - 0.5, 2.0, frond(ramp, tone, flip=side < 0), rot=side * 45.0)
    p.face(a[0] + side * 2.6, a[1] + 1.3, z - 0.015, long - 1.0, 2.0, frond(ramp, tone + 0.4, flip=side < 0))
    p.face(a[0] + side * 4.4, a[1] + 0.3, z, 3.0, 1.5, frond(ramp, tone + 0.8, flip=side < 0),
           rot=-side * 45.0)


def ferns(p):
    mound(p, ((-6.0, 6.5, 3.0, 4.0, 2.5, -22.5, 1.8), (-1.0, 6.75, 3.4, 4.5, 2.5, 22.5, 1.4),
              (4.5, 6.5, 3.2, 4.0, 2.5, -45.0, 2.0), (2.0, 7.5, 5.6, 4.0, 3.0, 22.5, 0.8),
              (-5.0, 7.75, 5.8, 3.5, 2.5, 45.0, 0.8), (6.0, 7.5, 5.4, 3.5, 2.5, 22.5, 1.0)), LEAF)
    arch(p, -0.5, 7.5, 5.0, 1, LEAF_YOUNG, 1.4)
    arch(p, -1.5, 8.0, 4.6, -1, LEAF_YOUNG, 1.0)
    arch(p, 2.5, 6.5, 3.9, 1, LEAF_YOUNG, 1.8, long=4.0)
    arch(p, -3.5, 6.5, 4.2, -1, LEAF, 2.2, long=4.0)
    # um broto novo, ainda enrolado
    p.stem(0.5, 4.3, SOIL_Y - 0.25, 12.0, flat(STEM[2]))
    p.box((0.75, 11.5, 4.05), (2.25, 12.0, 4.55), flat(STEM[2]))
    p.box((1.75, 10.5, 4.05), (2.25, 11.5, 4.55), flat(STEM[3]))
    p.box((1.25, 10.5, 4.05), (1.75, 11.0, 4.55), flat(STEM[3]))
    # hera que desce pela frente
    for x, steps, n in ((-4.0, ((1.5, -0.5), (2.5, 0.5), (2.0, -1.0), (2.0, 0.0)), 0),
                        (4.0, ((2.0, 0.5), (2.0, 0.5)), 1), (1.0, ((1.5, 0.0),), 2)):
        nodes = p.trail(x, steps)
        for i, (nx, ny) in enumerate(nodes[1:]):
            side = 1 if (i + n) % 2 else -1
            p.face(nx + side * 1.1, ny + 0.2, 2.45 - 0.05 * i - 0.07 * n, 2.5, 2.0,
                   leaf(LEAF, 1.8 + 0.3 * i, flip=side < 0, round_=i % 2 == 0), rot=side * 22.5)
        p.face(nodes[-1][0], nodes[-1][1] - 0.75, 2.4, 1.5, 2.0, leaf(LEAF_YOUNG, 1.8), rot=0.0)


def herbs(p):
    # cebolinha: canudos finos em pé, uns com a flor em pompom
    for i, (x, z, h, rot, tip) in enumerate(((-6.4, 4.6, 5.5, 0.0, True), (-5.4, 5.6, 6.5, 0.0, False),
                                             (-4.6, 4.2, 4.0, -22.5, False), (-5.8, 3.8, 4.5, 22.5, False),
                                             (-3.8, 5.2, 5.0, 0.0, True), (-6.9, 5.8, 4.0, 22.5, False))):
        p.stem(x, z, SOIL_Y - 0.25, SOIL_Y + h, flat(LEAF_YOUNG[1 + i % 2]), rot=rot)
        if tip:
            p.box((x - 0.5, SOIL_Y + h - 0.25, z - 0.5), (x + 0.5, SOIL_Y + h + 0.75, z + 0.5), flat(BLUE[2]))
            p.face(x, SOIL_Y + h + 0.25, z + 0.05, 2.0, 2.0, bloom(PINK, 1.4 + 0.6 * (i % 3)))
    # sálvia: folha larga e cinzenta, baixa e cheia
    mound(p, ((-1.6, 7.0, 3.4, 3.0, 2.0, 45.0, 2.0), (0.6, 7.75, 3.9, 3.0, 2.0, -22.5, 2.6),
              (1.8, 6.75, 2.8, 3.0, 2.0, -45.0, 1.8), (-0.4, 9.0, 4.8, 2.5, 2.0, 22.5, 2.2),
              (-1.4, 8.25, 5.6, 2.5, 2.0, -45.0, 1.2), (1.6, 8.75, 5.4, 2.5, 2.0, 45.0, 1.4),
              (0.2, 10.0, 5.0, 2.0, 2.5, 0.0, 2.8)), SAGE)
    # alecrim: pauzinhos lenhosos com agulha aos pares
    wooded = flat(TIMBER[2])
    for x, z, h in ((4.2, 4.4, 6.5), (5.8, 5.2, 5.0), (6.8, 3.8, 3.5), (3.4, 5.8, 4.5)):
        p.stem(x, z, SOIL_Y - 0.25, SOIL_Y + h, wooded)
        y, i = SOIL_Y + 1.25, 0
        while y <= SOIL_Y + h + 0.1:
            for s in (-1, 1):
                p.face(x + s * 0.5, y + 0.25, z - 0.03 * i, 1.5, 1.0, leaf(SAGE, 0.4 + 0.4 * (i % 2)),
                       rot=s * 45.0)
            y, i = y + 0.75, i + 1
        p.face(x, SOIL_Y + h + 0.5, z, 0.5, 1.5, flat(SAGE[2]))
    # salsa crespa na quina e um fio de tomilho com florzinha
    for i, (x, y, rot) in enumerate(((-4.2, 6.5, 0.0), (-2.8, 6.25, 22.5), (-5.6, 6.0, -22.5))):
        p.face(x, y, 2.7 + 0.08 * i, 2.5, 2.0, frond(LEAF_YOUNG, 1.8, flip=i == 1), rot=rot)
        if y - 1.0 > SOIL_Y:
            p.stem(x, 2.8, SOIL_Y - 0.25, y)
    nodes = p.trail(3.0, ((1.5, 0.5), (1.5, 0.5), (1.0, -0.5)), paint=flat(TIMBER[2]))
    for i, (x, y) in enumerate(nodes[1:]):
        p.face(x - 0.6, y + 0.3, 2.45 - 0.05 * i, 1.5, 1.0, leaf(SAGE, 2.0), rot=-22.5)
        p.face(x + 0.7, y - 0.1, 2.4 - 0.05 * i, 1.5, 1.0, leaf(SAGE, 1.4, flip=True), rot=22.5)
    p.face(nodes[-1][0], nodes[-1][1] - 0.5, 2.2, 1.5, 1.5, bloom(WHITE, 1.6))


PLANTINGS = (flowering, ferns, herbs)


# ------------------------------------------------------------------ caixa

def bracket(m, tag, x):
    """Mão-francesa de madeira: a perna na parede, o braço sob a caixa e a escora a 45 graus."""
    p = wood(tone=2.2, axis=2, seed=21)
    m.box("root", f"{tag}_arm", (x, 0.0, 3.5), (x + 1.0, 1.0, 8.0), p)
    m.box("root", f"{tag}_leg", (x, -3.5, 7.0), (x + 1.0, 0.0, 8.0), wood(tone=2.2, axis=1, seed=22))
    m.box("root", f"{tag}_strut", (x, -1.75, 3.75), (x + 1.0, -0.75, 7.75), p,
          pivot=(x + 0.5, -1.25, 5.75), rot=(45.0, 0, 0))


def crate(m, part, variant):
    left = part in ("single", "left")
    right = part in ("single", "right")
    x0 = -7.5 if left else -8.0
    x1 = 7.5 if right else 8.0
    i0 = x0 + 1.0 if left else x0
    i1 = x1 - 1.0 if right else x1
    m.box("root", "back", (i0, 1.0, 7.0), (i1, 6.0, 8.0), wood(tone=1.8, seed=1))
    m.box("root", "bottom", (i0, 1.0, 3.5), (i1, 2.0, 7.0), wood(tone=1.4, seed=2))
    # frente: duas tábuas com fresta; os degraus de meio pixel ficam no meio, as pontas batem com a vizinha
    cut = (-2.0, 1.5, -0.5)[variant]
    m.box("root", "plank_lo_a", (i0, 1.0, FRONT + 0.5), (cut, 3.0, 3.5), wood(tone=2.2, seed=3))
    m.box("root", "plank_lo_b", (cut, 1.0, FRONT + 0.5), (i1, 3.0, 3.5), wood(tone=2.2, seed=3))
    m.box("root", "plank_hi_a", (i0, 3.5, FRONT), (cut + 3.0, 6.0, 3.5), wood(tone=2.9, seed=4 + variant))
    m.box("root", "plank_hi_b", (cut + 3.0, 4.0, FRONT), (i1, 6.0, 3.5), wood(tone=2.9, seed=4 + variant))
    m.box("root", "soil", (i0, 4.0, 3.5), (i1, SOIL_Y, 7.0), soil)
    for tag, on, ex, bx, nx in (("a", left, x0, x0 + 1.5, x0 + 1.5), ("b", right, x1 - 1.0, x1 - 2.5, x1 - 2.0)):
        if not on:
            continue
        m.box("root", f"end_{tag}", (ex, 1.0, FRONT - 0.5), (ex + 1.0, 7.0, 8.0), wood(tone=2.4, axis=1, seed=9))
        bracket(m, f"br_{tag}", bx)
        for j, y in enumerate((1.75, 4.5)):
            m.box("root", f"nail_{tag}{j}", (nx, y, FRONT - 0.5 - 0.5 * (1 - j)), (nx + 0.5, y + 0.5, FRONT + 0.5),
                  iron(2.4, seed=j, rust=0.25))


def model(m, part, variant):
    crate(m, part, variant)
    PLANTINGS[variant](Plant(m))
