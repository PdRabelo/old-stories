"""Braseiro de forja (`forge_hearth`, ficha art/forge/fichas/item_forge_hearth.md): o núcleo da oficina. Cocho
baixo de tijolo refratário, aro de ferro cravado e o carvão em coroa em volta de uma CRATERA (o ninho onde a peça
ou o cadinho pousa), em todo bloco da fileira: desde a revisão O5b (OFICIOS_FERRARIA seção 19) cada bloco tem o
seu ninho (fileira de 3 = 3 cadinhos); antes era só o bloco da ponta (`single` e `left`).

Estados: `heat` (off, ember, hot, white) e `coal` (empty, low, full). Sem carvão só há off e ember. Em `hot` e
`white` sobem labaredas em planos recortados, que nunca cruzam o ninho.

Ninho (para o código desenhar a peça, O4): x -3.5..3.5, z -2.5..2.5 (px da autoria, frente = -Z), topo em
y = 8 com carvão e y = 7 sem.

Emenda: nas partes ligadas o cocho e a brasa vão até a borda do bloco sem parede. Tudo que se pinta pela
posição tem período 16 em x, então a brasa corre contínua. Nenhum carvão passa de x = ±8.
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint

SMOKE = "minecraft:smoke"


def _p(kind, chance, x, y, z, vy):
    """Uma partícula: zona x0..x1, y, z0..z1 em px do bloco (0..16)."""
    return {"type": kind, "chance": chance, "from": [x[0], y[0], z[0]], "to": [x[1], y[1], z[1]],
            "speed": [0.0, vy, 0.0]}


PARTICLES = {
    "off": [],
    "ember": [_p(SMOKE, 0.2, (3, 13), (11, 13), (4, 12), 0.008)],
    "hot": [_p(SMOKE, 0.6, (3, 13), (13, 15), (4, 12), 0.01),
            _p("minecraft:small_flame", 0.25, (4, 12), (11, 12), (5, 11), 0.004),
            _p("minecraft:lava", 0.12, (5, 11), (10, 10), (6, 10), 0.0)],
    "white": [_p(SMOKE, 0.7, (3, 13), (15, 17), (4, 12), 0.015),
              _p("minecraft:small_flame", 0.6, (4, 12), (12, 14), (5, 11), 0.01),
              _p("minecraft:lava", 0.45, (5, 11), (10, 10), (6, 10), 0.0)],
}
LIGHT = {"off": 0, "ember": 7, "hot": 12, "white": 15}


def _animation(heat):
    """Uma textura tem um ritmo só: a brasa pulsa devagar; com labaredas o ciclo é curto, sem interpolar (o
    recorte de duas línguas misturadas treme), e a brasa respira menos para não piscar. Apagado não anima."""
    if heat == "off":
        return None
    if heat == "ember":
        return dict(frames=4, frametime=20, interpolate=True)       # 4 s
    return dict(frames=8, frametime=3 if heat == "hot" else 2, interpolate=False)     # 1,2 s e 0,8 s


def _fix(s):
    """Sem carvão o fogo não passa de brasa."""
    if s["coal"] == "empty" and s["heat"] in ("hot", "white"):
        s["heat"] = "ember"
    return s


META = dict(name="Braseiro de forja", name_en="Forge hearth", kind="connected", k=2, variants=2, sound="stone",
            light=12, collision=True, outline="bounds", backdrop="floor", max_colors=48, quantize="lab",
            texture=128, desc="Leito de carvão da forja. Emenda em fileira.",
            states=dict(heat=["off", "ember", "hot", "white"], coal=["empty", "low", "full"]),
            state_default=dict(heat="hot", coal="full"), state_fix=_fix,
            state_meta=lambda s: dict(light=LIGHT[s["heat"]], particles=PARTICLES[s["heat"]],
                                      animate=_animation(s["heat"])),
            animate=_animation("hot"), particles=PARTICLES["hot"])
PULSE = 0.095          # quanto o calor sobe e desce no ciclo
PULSE_FAST = 0.035     # o mesmo com labaredas (ciclo curto)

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


def _breath(c, phase, x, y, z):
    """O pulso: cada mancha de ~3 px respira no seu tempo (período 16 em x, para emendar)."""
    off = _hash(np.floor(x / 3.2).astype(int) % 5,
                np.floor(z / 3.2).astype(int) + 3 * np.floor(y / 3.2).astype(int), 67)
    return c["model"].pulse * np.sin(2 * np.pi * (phase + off))


# quanto cada estado esquenta a pedra (o t de base dos arranjos vai de 0 a 1), o leito e o ninho
STONE_HEAT = {"off": lambda t: 0.0, "ember": lambda t: 0.50 * t if t > 0.30 else 0.0,
              "hot": lambda t: 0.76 * t, "white": lambda t: min(1.0, 0.55 + 0.45 * t) if t > 0 else 0.34}
BED_HEAT = {"off": None, "ember": -0.17, "hot": -0.07, "white": 0.17}
INNER_HEAT = {"off": 0.0, "ember": 0.40, "hot": 0.55, "white": 0.78}
NEST_HEAT = {"off": None, "ember": 0.34, "hot": 0.72, "white": 0.99}


def _ash(c, seed=0):
    """Cinza e crosta fria."""
    x, z, y = c["wx"] + 8.0, c["wz"], c["wy"]
    n1 = _hash(np.floor(x * 2) % 32, np.floor(z * 2) + 3 * np.floor(y * 2), 71 + seed)
    n2 = _hash(np.floor(x / 1.5), np.floor(z / 1.5), 73 + seed)
    rgb = COAL[np.clip((n2 * 3.0 + 0.6).astype(int), 0, 3)]
    return np.where((n1 > 0.62)[..., None], ASH * (0.72 + 0.4 * n2)[..., None], rgb)


def _bed_at(phase, heat, empty):
    """O leito: crosta escura rachada, com o fogo aparecendo nas frestas; mais quente na linha do meio."""
    def fn(c):
        x, z = c["wx"] + 8.0, c["wz"]
        if BED_HEAT[heat] is None:
            return Paint(rgb=_ash(c))
        ix, iz = np.floor(x * 2).astype(int) % 32, np.floor(z * 2).astype(int)
        core = np.clip(1.0 - (np.abs(z) / 5.2) ** 2, 0, 1)
        swell = 0.5 + 0.3 * np.sin(2 * np.pi * x / 16.0 + 0.6) + 0.2 * np.sin(4 * np.pi * x / 16.0 + z)
        crack = _hash((np.floor(x).astype(int)) % 16, np.floor(z).astype(int), 41)
        t = 0.14 + 0.56 * core * (0.55 + 0.6 * swell) + 0.42 * (crack - 0.5) + 0.14 * (_hash(ix, iz, 7) - 0.5)
        rgb = _heat(t + BED_HEAT[heat] + _breath(c, phase, x, 0.0 * x, z))
        if empty:                                # sem carvão: cinza, com restos acesos nas frestas mais quentes
            rgb = np.where(((crack > 0.80) & (core > 0.4))[..., None], rgb, _ash(c))
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _nest(phase, heat, empty):
    """O ninho: fundo plano, o ponto mais claro; a borda esfria um pouco."""
    def fn(c):
        if NEST_HEAT[heat] is None:
            return Paint(rgb=_ash(c, 5))
        x, z = c["wx"] + 8.0, c["wz"]
        r = np.maximum(np.abs(c["wx"]) / 3.5, np.abs(z) / 2.5)
        n = _hash(np.floor(x * 2) % 32, np.floor(z * 2), 83)
        crust = _hash(np.floor(x), np.floor(z), 89)
        t = NEST_HEAT[heat] + 0.20 * (0.55 - r) + 0.16 * (n - 0.5) - 0.14 * (crust > 0.78)
        if c["n"][1] < 0.9:                      # os lados do monte, mais frios
            t = t - 0.22
        rgb = _heat(t + _breath(c, phase, x, 0.0 * x, z))
        if empty:
            rgb = np.where((n > 0.72)[..., None], rgb, _ash(c, 5))
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _coal(temp, seed, phase=0.0, inner=0.0):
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
        toward = -(c["n"][0] * c["wx"] + c["n"][2] * c["wz"])      # > 0: a face olha para o miolo
        if inner > 0 and float(np.mean(toward)) > 1.0:
            glow_t = inner + 0.30 * np.clip((9.5 - P3[..., 1]) / 3.0, -0.6, 1) + 0.34 * (n2 - 0.5) + 0.14 * (n1 - 0.5)
            lit = glow_t > 0.20
            rgb = np.where(lit[..., None], _heat(glow_t + _breath(c, phase, P3[..., 0] + 8.0, P3[..., 1], P3[..., 2])), rgb)
        elif temp <= 0:
            dust = up & True
            if dust:
                rgb = np.where(((n1 > 0.82) & (edge < 1.5))[..., None], ASH, rgb)
        else:
            low = np.clip((10.5 - P3[..., 1]) / 4.0, 0, 1)
            t = temp * (0.66 + 0.50 * low) + 0.36 * (n2 - 0.5) + 0.18 * (n1 - 0.5) - (0.06 if up and temp < 0.8 else 0.0)
            lit = t > (0.30 if temp < 0.7 else 0.18)           # o contorno do que está aceso não anda
            t = t + _breath(c, phase, P3[..., 0] + 8.0, P3[..., 1], P3[..., 2])
            rgb = np.where(lit[..., None], _heat(t), rgb)
        return Paint(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


# ---- a cratera (só no bloco da ponta): (x0, x1, z0, z1, y1, t). Nada entra em |x| < 3.5 com |z| < 2.5.
# Frente (z < -2.5) baixa, para o ninho aparecer de frente e de cima; fundo alto. Dois arranjos.
CRATER = [
    [(-5.0, -3.0, -4.5, -2.5, 9.0, 0.35),
     (-3.0, -1.0, -4.5, -2.5, 8.5, 0.75),
     (-1.0, 1.5, -4.5, -2.5, 8.0, 0.55),
     (1.5, 3.0, -4.5, -2.5, 9.0, 0.0),
     (3.0, 5.0, -4.5, -2.5, 8.5, 0.45),
     (-5.0, -3.5, -2.5, -0.5, 10.0, 0.0),
     (-5.0, -3.5, -0.5, 1.0, 9.0, 0.85),
     (-5.0, -3.5, 1.0, 2.5, 10.0, 0.25),
     (3.5, 5.0, -2.5, -1.0, 9.5, 0.8),
     (3.5, 5.0, -1.0, 1.0, 10.0, 0.0),
     (3.5, 5.0, 1.0, 2.5, 9.5, 0.65),
     (-5.0, -3.0, 2.5, 4.5, 10.0, 0.0),
     (-3.0, -0.5, 2.5, 4.5, 10.0, 0.8),
     (-0.5, 1.5, 2.5, 4.5, 11.0, 0.25),
     (1.5, 3.5, 2.5, 4.5, 10.0, 0.7),
     (3.5, 5.0, 2.5, 4.5, 10.5, 0.0)],
    [(-5.0, -3.5, -4.5, -2.5, 8.5, 0.0),
     (-3.5, -1.5, -4.5, -2.5, 9.0, 0.4),
     (-1.5, 0.5, -4.5, -2.5, 8.0, 0.8),
     (0.5, 3.0, -4.5, -2.5, 8.5, 0.3),
     (3.0, 5.0, -4.5, -2.5, 9.0, 0.0),
     (-5.0, -3.5, -2.5, -1.0, 9.5, 0.7),
     (-5.0, -3.5, -1.0, 1.0, 10.0, 0.0),
     (-5.0, -3.5, 1.0, 2.5, 9.0, 0.75),
     (3.5, 5.0, -2.5, -0.5, 10.0, 0.3),
     (3.5, 5.0, -0.5, 1.0, 9.0, 0.85),
     (3.5, 5.0, 1.0, 2.5, 10.0, 0.0),
     (-5.0, -3.5, 2.5, 4.5, 10.0, 0.45),
     (-3.5, -1.5, 2.5, 4.5, 10.5, 0.0),
     (-1.5, 1.0, 2.5, 4.5, 10.0, 0.85),
     (1.0, 3.0, 2.5, 4.5, 11.0, 0.0),
     (3.0, 5.0, 2.5, 4.5, 10.0, 0.55)],
]
# pedras por cima da coroa, ao fundo: (x0, x1, z0, z1, y0, y1, t); nascem do topo das de baixo
CRATER_TOP = [
    [(-4.0, -2.0, 3.0, 4.0, 10.0, 11.0, 0.0),
     (1.0, 2.5, 3.0, 4.0, 10.0, 11.5, 0.3)],
    [(-2.5, -0.5, 3.0, 4.0, 10.0, 11.0, 0.3),
     (2.0, 3.5, 3.0, 4.0, 10.0, 11.5, 0.0)],
]
# calços nas quatro quinas do ninho: tiram o ar de retângulo (x0, x1, z0, z1, y1, t)
LIPS = [(-3.5, -2.5, -2.5, -1.5, 9.0, 0.45), (2.5, 3.5, -2.5, -1.0, 8.5, 0.00), (-3.5, -2.0, 1.5, 2.5, 8.5, 0.00),
        (2.0, 3.5, 1.5, 2.5, 9.5, 0.35)]
# restos sem carvão: cascalho baixo de cinza (x0, x1, z0, z1, altura)
ASHES = [
    [(-5.0, -4.0, -3.5, -2.5, 1.0), (-2.0, -1.0, 3.0, 4.0, 0.5), (2.5, 4.0, 3.5, 4.5, 1.0), (4.0, 5.0, -4.0, -3.0, 0.5),
     (0.0, 1.0, -4.5, -3.5, 0.5)],
    [(-4.5, -3.5, 3.0, 4.0, 0.5), (-1.0, 0.0, -4.0, -3.0, 1.0), (3.5, 5.0, 2.0, 3.0, 0.5), (1.0, 2.0, 3.5, 4.5, 1.0),
     (-5.0, -4.0, -1.0, 0.0, 0.5)],
]


# ---- o monte do meio e da direita: (x0, x1, z0, z1, y1, t)
CORE = [[
    (-4.5, -2.5, -4.5, -2.5, 7.5, 0.0),
    (-2.0, 0.0, -4.5, -3.0, 7.0, 0.56),
    (0.5, 3.0, -4.5, -2.0, 8.0, 0.4),
    (3.5, 5.5, -4.0, -2.0, 7.5, 0.0),
    (-5.0, -3.0, -2.0, 0.0, 9.0, 0.6),
    (-2.5, -0.5, -2.5, -0.5, 7.5, 0.96),
    (0.0, 2.0, -1.5, 0.5, 8.5, 0.9),
    (2.5, 4.0, -1.5, 0.0, 7.0, 1.0),
    (4.5, 5.5, -1.5, 1.0, 8.5, 0.62),
    (-3.0, -1.0, 0.0, 2.0, 8.0, 1.0),
    (-0.5, 1.5, 1.0, 2.5, 7.0, 0.84),
    (2.0, 4.5, 0.5, 2.5, 9.0, 0.66),
    (-5.5, -3.5, 1.0, 3.0, 8.5, 0.38),
    (-3.0, -0.5, 2.5, 4.5, 9.5, 0.0),
    (0.0, 2.0, 3.0, 4.5, 10.5, 0.36),
    (2.5, 5.0, 3.0, 4.5, 9.0, 0.0)], [
    (-4.5, -2.0, -4.5, -2.5, 7.0, 0.42),
    (-1.5, 0.5, -4.5, -2.0, 8.0, 0.0),
    (1.0, 3.0, -4.0, -2.5, 7.0, 0.64),
    (3.5, 5.5, -4.5, -2.5, 8.0, 0.0),
    (-5.0, -3.5, -2.0, 0.5, 7.5, 0.92),
    (-3.0, -1.0, -1.5, 0.5, 8.5, 0.68),
    (-0.5, 1.5, -2.0, 0.0, 7.0, 1.0),
    (2.0, 4.5, -2.0, 0.5, 8.0, 0.94),
    (-4.0, -2.0, 1.0, 3.0, 8.5, 0.4),
    (-1.5, 1.0, 0.5, 2.0, 7.5, 0.98),
    (1.5, 3.0, 1.0, 2.5, 7.0, 0.8),
    (3.5, 5.5, 1.0, 3.0, 9.5, 0.0),
    (-5.0, -3.0, 3.5, 4.5, 8.0, 0.0),
    (-2.5, 0.0, 3.0, 4.5, 10.0, 0.34),
    (0.5, 2.5, 3.0, 4.5, 9.0, 0.0),
    (3.0, 4.5, 3.5, 4.5, 8.0, 0.44)]]
# pedras por cima do monte, ao fundo: (x0, x1, z0, z1, y0, y1, t)
HEAP = [[(-2.0, 0.0, 3.0, 4.0, 9.5, 11.0, 0.0), (3.0, 4.5, 1.0, 2.0, 9.0, 10.5, 0.0)], [(-1.75, -0.25, 3.0, 4.0, 10.0, 11.5, 0.0)]]
# faixas das pontas (|x| > 5.5): só do lado que emenda
SIDE = [(5.5, 8.0, -4.0, -1.5, 7.0, 0.5), (6.0, 8.0, -1.0, 1.5, 8.5, 0.86), (6.0, 8.0, 2.0, 4.5, 8.0, 0.0)]
BASE_Y = 6.0                     # topo do leito com carvão; sem carvão o fundo é mais raso
EMPTY_Y = 5.0


def _low(y1):
    """Carvão "pouco": a pedra pela metade da altura."""
    return BASE_Y + np.floor(max(2.0, (y1 - BASE_Y) * 0.65) * 2) / 2


def _chunk(m, name, x0, x1, z0, z1, y0, y1, temp, seed, inner=0.0):
    tags = ("glow",) if temp >= 0.7 else (("light:10",) if temp > 0 or inner > 0 else ())
    m.box("root", name, (x0, y0, z0), (x1, y1, z1), _coal(temp, seed, m.phase, inner), tags=tags)


def _stones(m, rows, v, left, right, name, seed):
    """Uma lista de pedras no nível de carvão e no calor do estado ("pouco" é baixo e falhado)."""
    heat, coal = m.state["heat"], m.state["coal"]
    for i, (x0, x1, z0, z1, y1, t) in enumerate(rows):
        if coal == "low":
            if i % 3 == 2:
                continue
            y1 = _low(y1)
        if left:                             # numa ponta livre o aro entra até |x| = 5
            x0 = max(x0, -5.0)
        if right:
            x1 = min(x1, 5.0)
        _chunk(m, f"{name}{i}", x0, x1, z0, z1, BASE_Y, y1, STONE_HEAT[heat](t), seed + 13 * i + 41 * v,
               INNER_HEAT[heat] if name == "crown" else 0.0)


def _sides(m, left, right):
    """Faixas das pontas (|x| > 5.5), só do lado que emenda."""
    heat, coal = m.state["heat"], m.state["coal"]
    for sign, end, tag in ((-1, left, "w"), (1, right, "e")):
        if end:
            continue
        for i, (a, b, z0, z1, y1, t) in enumerate(SIDE):
            if coal == "low":
                if i == 1:
                    continue
                y1 = _low(y1)
            if sign < 0:                     # o outro lado: z trocado, para os dois não se espelharem na emenda
                a, b, z0, z1 = -b, -a, -z1 + 0.5, -z0 + 0.5
            _chunk(m, f"side{tag}{i}", a, b, z0, z1, BASE_Y, y1 - (0.5 if sign < 0 else 0.0),
                   STONE_HEAT[heat](t), 307 + 19 * i + sign)


def _coals(m, left, right, v, crater):
    heat, coal = m.state["heat"], m.state["coal"]
    if coal == "empty":
        for i, (x0, x1, z0, z1, h) in enumerate(ASHES[v]):
            lit = heat == "ember" and i % 2 == 1
            m.box("root", f"ash{i}", (x0, EMPTY_Y, z0), (x1, EMPTY_Y + h, z1),
                  _coal(0.34 if lit else 0.0, 401 + 7 * i, m.phase), tags=("light:7",) if lit else ())
        return
    rows = CRATER[v] if crater else CORE[v]
    _stones(m, rows, v, left, right, "crown" if crater else "coal", 101 if crater else 131)
    if coal == "full":
        for i, (x0, x1, z0, z1, y0, y1, t) in enumerate((CRATER_TOP if crater else HEAP)[v]):
            # encosta no topo da pedra de baixo: nunca solta no ar
            under = [r[4] for r in rows if r[0] < x1 and r[1] > x0 and r[2] < z1 and r[3] > z0]
            base = min(y0, max(under, default=BASE_Y))
            _chunk(m, f"heap{i}", x0, x1, z0, z1, base, y1, STONE_HEAT[heat](t), 211 + 17 * i + 7 * v)
    _sides(m, left, right)


# ---- labaredas: planos recortados (eixo da normal, posição, de, até, base, altura no vivo, altura no branco)
FLAMES_CRATER = [
    [("z", 3.25, -4.5, 0.0, 9.0, 4.0, 6.5), ("z", 3.75, -0.5, 4.5, 9.0, 3.5, 6.0),
     ("x", -4.25, -2.0, 2.5, 8.5, 3.0, 4.5), ("x", 4.25, -2.0, 2.5, 8.5, 2.5, 4.0)],
    [("z", 3.75, -4.5, 0.5, 9.0, 3.5, 6.0), ("z", 3.25, 0.0, 4.5, 9.0, 4.0, 6.5),
     ("x", -4.25, -2.0, 2.5, 8.5, 2.5, 4.0), ("x", 4.25, -2.0, 2.5, 8.5, 3.0, 4.5)],
]
FLAMES_HEAP = [
    [("z", 2.25, -5.0, 0.5, 7.0, 4.0, 6.0), ("z", -1.25, 0.0, 5.0, 7.0, 3.0, 4.5), ("z", 3.75, 0.5, 5.0, 8.0, 3.5, 5.5)],
    [("z", 2.25, -0.5, 5.0, 7.0, 4.0, 6.0), ("z", -1.25, -5.0, 0.0, 7.0, 3.0, 4.5), ("z", 3.75, -5.0, -0.5, 8.0, 3.5, 5.5)],
]


def _flame_paint(heat, axis, seed, phase):
    """Línguas recortadas: cada coluna de 0,5 px tem a sua altura, em picos; a cor esfria de baixo para cima."""
    def fn(c):
        f = c["fx"] if axis == "z" else c["fz"]
        n = max(1, int(round((c["cube"].size[0] if axis == "z" else c["cube"].size[2]) * c["k"])))
        col = np.floor(f * n).astype(int)
        u = (col + 0.5) / n
        peaks = np.abs(np.sin(np.pi * (u * 1.9 + 0.13 * seed + phase)))
        # a ponta de cada coluna sobe e desce no seu tempo (fecha o ciclo)
        jag = _hash(col, seed, 97) + 0.30 * np.sin(2 * np.pi * (phase * (1 + (col % 2)) + _hash(col, seed, 131)))
        env = np.clip(np.sin(np.pi * (0.08 + 0.84 * u)), 0, 1)
        h = np.clip((0.20 + 0.80 * peaks ** 1.4) * (0.5 + 0.5 * env) + 0.24 * (jag - 0.5), 0.12, 1.0)
        rel = c["fy"] / np.maximum(h, 1e-3)
        low, high = (0.98, 0.56) if heat == "white" else (0.92, 0.50)
        t = low + (high - low) * np.clip(rel, 0, 1) + 0.10 * (_hash(col, np.floor(c["fy"] * 12), seed + 3) - 0.5)
        return Paint(rgb=_heat(t), alpha=(rel <= 1.0).astype(float))
    fn._face = True
    return fn


def _flames(m, crater, v):
    heat = m.state["heat"]
    if heat not in ("hot", "white"):
        return
    low = m.state["coal"] == "low"
    for i, (axis, at, a, b, y0, h_hot, h_white) in enumerate((FLAMES_CRATER if crater else FLAMES_HEAP)[v]):
        h = h_white if heat == "white" else h_hot
        if low:
            y0, h = BASE_Y + 0.5, float(np.floor(h * 0.75 * 2) / 2)
        frm, to = ((a, y0, at), (b, y0 + h, at)) if axis == "z" else ((at, y0, a), (at, y0 + h, b))
        m.card("root", f"flame{i}", frm, to, _flame_paint(heat, axis, 5 + 11 * i + 31 * v, m.phase),
               tags=("glow", "noshade"))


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
    heat, empty = m.state["heat"], m.state["coal"] == "empty"
    m.box("root", "bed", (ix0, 2.0, -5.0), (ix1, EMPTY_Y if empty else BASE_Y, 5.0), _bed_at(m.phase, heat, empty),
          tags=() if heat == "off" else (f"light:{LIGHT[heat]}",))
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


def model(m, part, variant=0):
    left, right = part in ("single", "left"), part in ("single", "right")
    crater = True                                      # O5b: um ninho por bloco (antes só no núcleo, single/left)
    m.pulse = PULSE_FAST if m.state["heat"] in ("hot", "white") else PULSE
    _trough(m, left, right)
    if crater:
        heat, empty = m.state["heat"], m.state["coal"] == "empty"
        tags = () if heat == "off" else (("light:7",) if empty else ("glow",))
        m.box("root", "nest", (-3.5, EMPTY_Y if empty else BASE_Y, -2.5), (3.5, 7.0 if empty else 8.0, 2.5),
              _nest(m.phase, heat, empty), tags=tags)
    if crater and m.state["coal"] != "empty":
        heat = m.state["heat"]
        for i, (x0, x1, z0, z1, y1, t) in enumerate(LIPS):
            _chunk(m, f"lip{i}", x0, x1, z0, z1, 8.0, y1 + (0.5 if variant and i % 2 else 0.0), STONE_HEAT[heat](t),
                   501 + 7 * i, INNER_HEAT[heat])
    _coals(m, left, right, variant, crater)
    _flames(m, crater, variant)
