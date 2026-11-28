"""Braseiro de forja (`forge_hearth`, ficha art/forge/fichas/item_forge_hearth.md): o leito de carvão em brasa
sobre a alvenaria da ferraria. Cocho baixo de tijolo refratário, aro de ferro cravado, monte de carvão que passa
da borda e, só na ponta da fileira (`single` e `left`), uma barra de ferro com a ponta incandescente.

Emenda: nas partes ligadas o cocho e a brasa vão até a borda do bloco sem parede. Tudo que se pinta pela
posição tem período 16 em x, então a brasa corre contínua. Nenhum carvão passa de x = ±8.
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint

META = dict(name="Braseiro de forja", name_en="Forge hearth", kind="connected", k=2, variants=3, sound="stone",
            light=12, collision=True, outline="bounds", backdrop="floor", max_colors=48, quantize="lab",
            texture=128, desc="Leito de carvão em brasa. Emenda em fileira.",
            animate=dict(frames=4, frametime=15, interpolate=True),      # pulso de 3 s
            # o jogo chama animateTick de um bloco perto cerca de uma vez a cada 2 ou 3 s: chance é por chamada.
            # from/to em px do bloco (0..16), simétricos: a zona não gira com o bloco; speed em blocos por tick
            particles=[
                {"type": "minecraft:smoke", "chance": 0.6, "from": [3, 11, 4], "to": [13, 13, 12],
                 "speed": [0.0, 0.01, 0.0]},
                {"type": "minecraft:small_flame", "chance": 0.25, "from": [4, 10, 5], "to": [12, 11, 11],
                 "speed": [0.0, 0.004, 0.0]},
                {"type": "minecraft:lava", "chance": 0.12, "from": [5, 10, 6], "to": [11, 10, 10],
                 "speed": [0.0, 0.0, 0.0]},
            ])
PULSE = 0.095          # quanto o calor sobe e desce no ciclo

# do escuro ao claro
BRICK = [(34, 17, 14), (54, 26, 20), (76, 37, 27), (98, 50, 35), (120, 66, 46)]
PLINTH = [(24, 18, 17), (36, 27, 25), (50, 38, 34), (66, 51, 45), (82, 65, 56)]
MORTAR = (28, 19, 17)
# calor contínuo: carvão apagado -> vermelho -> laranja -> amarelo -> quase branco
HEAT_T = (0.00, 0.20, 0.34, 0.50, 0.66, 0.82, 1.00)
HEAT = np.array([(24, 19, 20), (58, 22, 16), (122, 30, 12), (196, 60, 12), (240, 118, 20), (255, 188, 56),
                 (255, 240, 178)], float)
COAL = np.array([(17, 15, 18), (27, 24, 28), (41, 36, 40), (60, 53, 55)], float)
ASH = np.array((112, 102, 96), float)

TIP = (2.5, 1.0)       # onde a ponta da barra mergulha (x, z)
W_END = 7.5            # face de fora da parede numa ponta livre
IN_END = 5.5           # face de dentro da parede de ponta


def _hash(ix, iy, seed=0):
    h = (np.asarray(ix, np.int64) * 73856093) ^ (np.asarray(iy, np.int64) * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 1023) / 1023.0


def _heat(t):
    t = np.clip(t, 0, 1)
    return np.stack([np.interp(t, HEAT_T, HEAT[:, i]) for i in range(3)], -1)


def _ramp(r, t):
    r = np.asarray(r, float)
    t = np.clip(t, 0, 1) * (len(r) - 1)
    i = np.minimum(t.astype(int), len(r) - 2)
    f = (t - i)[..., None]
    return r[i] * (1 - f) + r[i + 1] * f


def _horizontal(c):
    """Coordenada que corre ao longo da face (px)."""
    return c["wz"] if abs(c["n"][0]) > 0.9 else c["wx"]


def _brick(ramp, course, y0, length=8.0, soot=0.0):
    """Tijolo corrido pela posição: fiadas de `course` px a partir de y0, tijolo de `length` px, junta de 1 texel,
    fuligem crescendo para a boca."""
    def fn(c):
        u, y = _horizontal(c) + 8.0, c["wy"]
        if abs(c["n"][1]) > 0.9:
            u, y = c["wx"] + 8.0, c["wz"] + 8.0
        row = np.floor((y - y0) / course).astype(int)
        uu = u + (row % 2) * length / 2
        col = np.floor(uu / length).astype(int) % int(16 / length)
        tone = 0.34 + 0.42 * _hash(col, row, 5)
        fy = (y - y0) - row * course
        tone = tone + 0.16 * (fy > course - 0.75) - 0.10 * (fy < 0.75)
        tone = tone + 0.16 * (_hash(np.floor(u * 2) % 32, np.floor(c["wy"] * 2 + c["wz"] * 2), 11) - 0.5)
        rgb = _ramp(ramp, tone)
        joint = (np.mod(uu, length) < 0.5) | (fy < 0.5)
        rgb = np.where(joint[..., None], np.array(MORTAR, float), rgb)
        if soot:
            s = np.clip((c["wy"] - 3.0) / 4.0, 0, 1) * soot
            s = s * (0.6 + 0.8 * _hash(np.floor(u) % 16, 3, 23))
            rgb = rgb * (1 - np.clip(s, 0, 0.75))[..., None]
        return Paint(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def _breath(phase, x, y, z):
    """O pulso: cada mancha de ~3 px respira no seu tempo (período 16 em x, para emendar)."""
    off = _hash(np.floor(x / 3.2).astype(int) % 5,
                np.floor(z / 3.2).astype(int) + 3 * np.floor(y / 3.2).astype(int), 67)
    return PULSE * np.sin(2 * np.pi * (phase + off))


def _bed(c, phase):
    """O leito: crosta escura rachada, com o fogo aparecendo nas frestas; mais quente na linha do meio."""
    x, z = c["wx"] + 8.0, c["wz"]
    ix, iz = np.floor(x * 2).astype(int) % 32, np.floor(z * 2).astype(int)
    core = np.clip(1.0 - (np.abs(z) / 5.2) ** 2, 0, 1)
    swell = 0.5 + 0.3 * np.sin(2 * np.pi * x / 16.0 + 0.6) + 0.2 * np.sin(4 * np.pi * x / 16.0 + z)
    crack = _hash((np.floor(x).astype(int)) % 16, np.floor(z).astype(int), 41)
    t = 0.14 + 0.56 * core * (0.55 + 0.6 * swell) + 0.42 * (crack - 0.5) + 0.14 * (_hash(ix, iz, 7) - 0.5)
    return Paint(rgb=_heat(t + _breath(phase, x, 0.0 * x, z)))


def _bed_at(phase):
    def fn(c):
        return _bed(c, phase)
    fn._face = True
    return fn


def _coal(temp, seed, phase=0.0):
    """Pedra de carvão. temp 0 = apagada (cinza na quina), 1 = branca. Quente: o topo é mais escuro (crosta) e o
    calor sobe das frestas de baixo; muito quente: acesa inteira, com casca rachada."""
    def fn(c):
        h, w = c["h"], c["w"]
        P3 = np.stack([c["wx"], c["wy"], c["wz"]], -1)
        i, j, l = (np.floor(P3[..., a] * 2).astype(int) for a in range(3))
        n1 = _hash(i + 3 * l, j + 5 * l, seed)
        n2 = _hash((i + l) // 2, (j + l) // 2, seed + 9)
        edge = np.broadcast_to(np.asarray(c["edge"], float), (h, w))
        up = c["n"][1] > 0.9
        rgb = COAL[np.clip((n2 * 3.2 + (1.0 if up else 0.0) - (edge < 1) * 0.4).astype(int), 0, 3)]
        if temp <= 0:
            dust = up & True
            if dust:
                rgb = np.where(((n1 > 0.82) & (edge < 1.5))[..., None], ASH, rgb)
        else:
            low = np.clip((10.5 - P3[..., 1]) / 4.0, 0, 1)
            t = temp * (0.66 + 0.50 * low) + 0.36 * (n2 - 0.5) + 0.18 * (n1 - 0.5) - (0.06 if up and temp < 0.8 else 0.0)
            lit = t > (0.30 if temp < 0.7 else 0.18)           # o contorno do que está aceso não anda
            t = t + _breath(phase, P3[..., 0] + 8.0, P3[..., 1], P3[..., 2])
            rgb = np.where(lit[..., None], _heat(t), rgb)
        return Paint(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


# (x0, x1, z0, z1, y1, temperatura): pedras miúdas, baixas e acesas no meio (o foco), mais altas e apagadas atrás.
# O miolo vale para todas as partes; todas nascem em cima do leito (y 6). Três arranjos, sorteados por posição.
CORE = [
    [(-4.5, -2.5, -4.5, -2.5, 7.5, 0.00), (-2.0, 0.0, -4.5, -3.0, 7.0, 0.56), (0.5, 3.0, -4.5, -2.0, 8.0, 0.40),
     (3.5, 5.5, -4.0, -2.0, 7.5, 0.00),
     (-5.0, -3.0, -2.0, 0.0, 9.0, 0.60), (-2.5, -0.5, -2.5, -0.5, 7.5, 0.96), (0.0, 2.0, -1.5, 0.5, 8.5, 0.90),
     (2.5, 4.0, -1.5, 0.0, 7.0, 1.00), (4.5, 5.5, -1.5, 1.0, 8.5, 0.62),
     (-3.0, -1.0, 0.0, 2.0, 8.0, 1.00), (-0.5, 1.5, 1.0, 2.5, 7.0, 0.84), (2.0, 4.5, 0.5, 2.5, 9.0, 0.66),
     (-5.5, -3.5, 1.0, 3.0, 8.5, 0.38), (-3.0, -0.5, 2.5, 4.5, 9.5, 0.00), (0.0, 2.0, 3.0, 4.5, 10.5, 0.36),
     (2.5, 5.0, 3.0, 4.5, 9.0, 0.00)],
    [(-4.5, -2.0, -4.5, -2.5, 7.0, 0.42), (-1.5, 0.5, -4.5, -2.0, 8.0, 0.00), (1.0, 3.0, -4.0, -2.5, 7.0, 0.64),
     (3.5, 5.5, -4.5, -2.5, 8.0, 0.00),
     (-5.0, -3.5, -2.0, 0.5, 7.5, 0.92), (-3.0, -1.0, -1.5, 0.5, 8.5, 0.68), (-0.5, 1.5, -2.0, 0.0, 7.0, 1.00),
     (2.0, 4.5, -2.0, 0.5, 8.0, 0.94),
     (-4.0, -2.0, 1.0, 3.0, 8.5, 0.40), (-1.5, 1.0, 0.5, 2.0, 7.5, 0.98), (1.5, 3.0, 1.0, 2.5, 7.0, 0.80),
     (3.5, 5.5, 1.0, 3.0, 9.5, 0.00),
     (-5.0, -3.0, 3.5, 4.5, 8.0, 0.00), (-2.5, 0.0, 3.0, 4.5, 10.0, 0.34), (0.5, 2.5, 3.0, 4.5, 9.0, 0.00),
     (3.0, 4.5, 3.5, 4.5, 8.0, 0.44)],
    [(-5.0, -3.0, -4.5, -2.0, 8.0, 0.00), (-2.5, -0.5, -4.0, -2.5, 7.0, 0.70), (0.0, 2.0, -4.5, -2.5, 7.5, 0.00),
     (2.5, 5.0, -4.5, -2.5, 7.0, 0.48),
     (-4.5, -2.5, -1.5, 0.5, 7.0, 1.00), (-2.0, 0.5, -2.0, 0.0, 8.0, 0.88), (1.0, 2.5, -2.0, -0.5, 7.5, 0.96),
     (3.0, 5.5, -2.0, 0.0, 9.0, 0.56),
     (-5.5, -3.0, 1.0, 3.5, 9.5, 0.00), (-2.5, -0.5, 0.5, 2.5, 7.0, 0.92), (0.0, 2.5, 0.5, 2.0, 8.5, 0.72),
     (3.0, 5.0, 0.5, 2.5, 7.5, 1.00),
     (-2.0, 0.0, 3.0, 4.5, 9.0, 0.00), (0.5, 3.0, 2.5, 4.5, 11.0, 0.00), (3.5, 5.5, 3.0, 4.5, 8.5, 0.36)],
]
# pedras por cima do monte, ao fundo: (x0, x1, z0, z1, y0, y1, temp)
HEAP = [
    [(-2.0, 0.0, 3.0, 4.0, 9.5, 11.0, 0.00), (3.0, 4.5, 1.0, 2.0, 9.0, 10.5, 0.00)],
    [(-1.75, -0.25, 3.0, 4.0, 10.0, 11.5, 0.00)],
    [(1.0, 2.5, 3.0, 4.0, 11.0, 12.0, 0.00), (-4.75, -3.75, 1.5, 3.0, 9.5, 11.0, 0.30)],
]
# faixas das pontas (|x| > 5.5): só do lado que emenda
SIDE = [(5.5, 8.0, -4.0, -1.5, 7.0, 0.50), (6.0, 8.0, -1.0, 1.5, 8.5, 0.86), (6.0, 8.0, 2.0, 4.5, 8.0, 0.00)]


def _chunk(m, name, x0, x1, z0, z1, y0, y1, temp, seed):
    tags = ("glow",) if temp >= 0.7 else (("light:10",) if temp > 0 else ())
    m.box("root", name, (x0, y0, z0), (x1, y1, z1), _coal(temp, seed, m.phase), tags=tags)


def _coals(m, left, right, v):
    for i, (x0, x1, z0, z1, y1, t) in enumerate(CORE[v]):
        if left:                             # numa ponta livre o aro entra até |x| = 5
            x0 = max(x0, -5.0)
        if right:
            x1 = min(x1, 5.0)
        if t > 0:                            # o branco fica em volta da ponta da barra; o resto um tom abaixo
            near = left and ((x0 + x1) / 2 - TIP[0]) ** 2 + ((z0 + z1) / 2 - TIP[1]) ** 2 < 8.0
            t = 1.0 if near else t * 0.80
        _chunk(m, f"coal{i}", x0, x1, z0, z1, 6.0, y1, t, 101 + 13 * i + 41 * v)
    for i, (x0, x1, z0, z1, y0, y1, t) in enumerate(HEAP[v]):
        _chunk(m, f"heap{i}", x0, x1, z0, z1, y0, y1, t, 211 + 17 * i + 7 * v)
    # nas pontas livres, a parede ocupa de 5.5 para fora
    for sign, end, tag in ((-1, left, "w"), (1, right, "e")):
        if end:
            continue
        for i, (a, b, z0, z1, y1, t) in enumerate(SIDE):
            if sign < 0:                     # o outro lado: z trocado, para os dois não se espelharem na emenda
                a, b, z0, z1 = -b, -a, -z1 + 0.5, -z0 + 0.5
            _chunk(m, f"side{tag}{i}", a, b, z0, z1, 6.0, y1 - (0.5 if sign < 0 else 0.0), t * 0.80, 307 + 19 * i + sign)


def _trough(m, left, right):
    x0 = -W_END if left else -8.0
    x1 = W_END if right else 8.0
    ix0 = -IN_END if left else -8.0
    ix1 = IN_END if right else 8.0
    rx0, rx1 = -8.0, 8.0
    iron = P.iron(P.IRON, "x", marks=0.35)
    m.box("root", "plinth", (rx0, 0.0, -7.5), (rx1, 2.0, 7.5), _brick(PLINTH, 2.0, 0.0))
    wall = _brick(BRICK, 2.5, 2.0, soot=0.45)
    m.box("root", "wall_f", (x0, 2.0, -7.0), (x1, 7.0, -5.0), wall)
    m.box("root", "wall_b", (x0, 2.0, 5.0), (x1, 7.0, 7.0), wall)
    if left:
        m.box("root", "wall_w", (-W_END, 2.0, -5.0), (-IN_END, 7.0, 5.0), wall)
    if right:
        m.box("root", "wall_e", (IN_END, 2.0, -5.0), (W_END, 7.0, 5.0), wall)
    m.box("root", "bed", (ix0, 2.0, -5.0), (ix1, 6.0, 5.0), _bed_at(m.phase), tags=("light:12",))
    # o aro: ferro por cima das paredes, com 0,5 px para fora
    m.box("root", "rim_f", (rx0, 7.0, -7.5), (rx1, 8.5, -4.5), iron)
    m.box("root", "rim_b", (rx0, 7.0, 4.5), (rx1, 8.5, 7.5), iron)
    if left:
        m.box("root", "rim_w", (-8.0, 7.0, -4.5), (-5.0, 8.5, 4.5), P.iron(P.IRON, "z", marks=0.35))
    if right:
        m.box("root", "rim_e", (5.0, 7.0, -4.5), (8.0, 8.5, 4.5), P.iron(P.IRON, "z", marks=0.35))
    rivet = P.iron([(60, 60, 70), (92, 92, 104), (132, 132, 144), (170, 170, 182), (204, 204, 214)], "y", marks=0.0)
    for i, x in enumerate((-4.5, 3.5)):
        m.box("root", f"rivet{i}", (x, 7.25, -8.0), (x + 1.0, 8.25, -7.5), rivet)
    # cintas em pé nas pontas livres: abraçam a quina de tijolo
    for end, xa, tag in ((left, -8.0, "l"), (right, 6.5, "r")):
        if end:
            m.box("root", f"strap_{tag}", (xa, 2.0, -7.5), (xa + 1.5, 7.0, -7.0), P.iron(P.IRON, "y", marks=0.4))
            m.box("root", f"strap_{tag}_stud", (xa + 0.25, 4.0, -8.0), (xa + 1.25, 5.0, -7.5), rivet)


def _bar_paint(stops, phase=0.0):
    """A barra: ferro preto fora do fogo, esquentando até a ponta quase branca (por z)."""
    zs, ts = zip(*stops)

    def fn(c):
        z, x, y = c["wz"], c["wx"], c["wy"]
        t = np.interp(z, zs, ts)
        n = _hash(np.floor(x * 2), np.floor(z * 2) + np.floor(y * 2), 53)
        top = c["n"][1] > 0.9
        cold = np.asarray(P.IRON, float)[np.clip((n * 1.6 + (2.2 if top else 0.8)).astype(int), 0, 4)]
        hot = _heat(t + 0.5 * PULSE * np.sin(2 * np.pi * phase) + 0.08 * (n - 0.5) + (0.04 if top else -0.04))
        f = np.clip((t - 0.12) / 0.2, 0, 1)[..., None]
        return Paint(rgb=cold * (1 - f) + hot * f)
    fn._face = True
    return fn


def _bar(m):
    """Atravessada: o cabo sai por cima da borda da frente, a ponta mergulha no miolo."""
    x, piv = -0.5, (-0.5, 9.0, -6.0)
    paint = _bar_paint(((-4.5, 0.0), (-3.0, 0.36), (-1.0, 0.68), (1.0, 0.95), (2.5, 1.0)), m.phase)
    rot = (0.0, 22.5, 0.0)
    m.box("root", "bar_grip", (x - 1.0, 8.25, -7.75), (x + 1.0, 9.75, -6.75), P.iron(P.IRON, "z", marks=0.2),
          pivot=piv, rot=rot)
    m.box("root", "bar_cold", (x - 0.5, 8.5, -7.0), (x + 0.5, 9.5, -3.5), paint, pivot=piv, rot=rot)
    m.box("root", "bar_warm", (x - 0.5, 8.5, -3.5), (x + 0.5, 9.5, -1.0), paint, pivot=piv, rot=rot,
          tags=("light:10",))
    m.box("root", "bar_hot", (x - 0.75, 8.25, -1.0), (x + 0.75, 9.75, 2.5), paint, pivot=piv, rot=rot,
          tags=("glow",))


def model(m, part, variant=0):
    left, right = part in ("single", "left"), part in ("single", "right")
    _trough(m, left, right)
    _coals(m, left, right, variant)
    if left:
        _bar(m)
