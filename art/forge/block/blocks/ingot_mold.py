"""Lingoteira (`ingot_mold`, ficha art/forge/fichas/item_ingot_mold.md): "berço de tijolo". Um molde grosso de ferro
fundido, com um munhão em cada ponta, atravessado sobre duas pilhas de tijolo refratário com um vão escuro no meio.
Uma cavidade só, em trapézio (duas paredes em degraus), com o bico de despejo no lado da frente.

Estados: `metal` (iron, steel, veiled) e `cast` (empty, molten, orange, red, cold). `empty` só existe no ferro.
`molten` é plano e enche a cavidade; do `orange` em diante o lingote encolhe (fresta em volta) e ganha um degrau.

Frio (O8-6), o lingote é o mesmo dos itens: o ferro de molde (cinza fosco, carepa de través, quina gasta) e a barra
de revenido (cinza-azulado, fio polido na frente, revenido numa ponta só nas rampas). Quente e fundido o aço é igual
ao ferro, só a pele do vermelho se fecha menos. O velado saiu da forja (O8) e a arte fica guardada para o tier do Véu.

Cavidade (para o código da O5): centro em (0, 0) (px da autoria, frente = -Z), x -3.5..3.5, z -2.5..2.5 no fundo (y = 6),
borda em y = 8. INCOMPLETO DE PROPÓSITO: despejo, esfriamento, fumaça, som e uso são da O4/O5.
"""
import numpy as np

from forge.block import parts as P
from forge.block.blocks.forge_hearth import BRICK, _brick, _hash, _heat
from forge.core import Paint

CASTS = ["empty", "molten", "orange", "red", "cold"]
LIGHT = {"empty": 0, "molten": 12, "orange": 9, "red": 5, "cold": 0}


def _animation(s):
    """Fundido: a superfície roda depressa. Lingote quente: um pulso lento. Velado frio: a luz corre pelos veios.
    Vazia e ferro frio não animam."""
    if s["cast"] == "molten":
        return dict(frames=4, frametime=8, interpolate=True)                 # 1,6 s
    if s["cast"] in ("orange", "red") or (s["cast"] == "cold" and s["metal"] == "veiled"):
        return dict(frames=4, frametime=20, interpolate=True)                # 4 s
    return None


def _fix(s):
    if s["cast"] == "empty":
        s["metal"] = "iron"
    return s


META = dict(name="Lingoteira", name_en="Ingot Mold", kind="shape", faces=["floor"], k=2, sound="metal",
            collision=True, outline="bounds", backdrop="floor", max_colors=48, quantize="lab",
            desc="Molde de ferro para o metal derretido.",
            states=dict(metal=["iron", "steel", "veiled"], cast=CASTS), state_default=dict(metal="iron", cast="orange"),
            state_fix=_fix, light=LIGHT["orange"],
            animate=_animation(dict(metal="iron", cast="orange")),
            state_meta=lambda s: dict(light=3 if (s["cast"] == "cold" and s["metal"] == "veiled") else LIGHT[s["cast"]],
                                      animate=_animation(s)))

# do escuro ao claro: ferro fundido, mais fosco e escuro que o aro do braseiro
CAST_IRON = [(20, 20, 25), (31, 32, 39), (45, 46, 55), (63, 64, 74), (88, 89, 100)]
LIP = [(34, 35, 42), (52, 53, 63), (74, 75, 87), (102, 103, 116), (136, 137, 150)]      # a borda, polida de uso
# O8-6: o lingote frio é o mesmo dos itens (pixel/items/iron_ingot.py e steel_ingot.py), para quem tira da lingoteira
# reconhecer o que tem na mão. Ferro de molde: cinza neutro fosco, carepa em mancha de través, quina gasta.
INGOT = np.array([(74, 74, 78), (100, 100, 100), (116, 116, 114), (156, 155, 152), (176, 175, 171)], float)
INGOT_WORN = np.array((192, 190, 184), float)
SCALE = np.array((66, 68, 78), float)
SCALE_HALF = np.array((110, 110, 116), float)
# Barra de revenido: cinza-azulado frio, fio polido na quina da frente e o revenido numa ponta, só nas rampas
INGOT_STEEL = np.array([(58, 70, 88), (80, 96, 114), (98, 116, 134), (126, 144, 162), (146, 164, 180)], float)
POLISH = np.array((232, 240, 246), float)
TEMPER = np.array([(214, 182, 106), (176, 120, 72), (124, 80, 122), (72, 104, 170)], float)   # palha -> azul (púrpura fora)
INGOT_VEILED = np.array([(24, 26, 36), (38, 42, 56), (56, 62, 78), (80, 88, 106), (128, 140, 160)], float)
CHALK = np.array([(52, 50, 52), (76, 73, 72), (106, 102, 98), (142, 137, 128)], float)
VEIL = np.array([(16, 92, 110), (30, 156, 172), (82, 214, 222), (196, 252, 250)], float)


def _pick(ramp, i):
    return ramp[np.clip(i, 0, len(ramp) - 1)]


def _vein(x, z):
    """Distância (px) até os dois veios do ferro velado."""
    main = np.abs(z - 0.7 * np.sin(x * 1.15 + 0.5))
    branch = np.where((x > 0.0) & (x < 1.6), np.abs(z + 0.3 - 0.8 * (x - 0.5)), 9.0)
    return np.minimum(main, branch)


def _molten(veiled, phase):
    def fn(c):
        x, z = c["wx"], c["wz"]
        turn = 2 * np.pi * phase
        swirl = np.sin(x * 1.3 + 1.6 * np.sin(z * 1.7 + turn)) * np.cos(z * 1.5 - turn)
        t = 0.92 + 0.07 * swirl - 0.10 * np.clip((np.maximum(np.abs(x) / 3.5, np.abs(z) / 2.5) - 0.6) * 2.5, 0, 1)
        rgb = _heat(t)
        if veiled:
            for at, side in ((-1.35, 1.0), (1.35, -1.0)):          # dois filetes contínuos, rodando um contra o outro
                d = np.abs(z - at - 0.75 * np.sin(x * 0.85 + side * turn))
                rgb = np.where((d < 0.5)[..., None], VEIL[2], rgb)
                rgb = np.where((d < 0.24)[..., None], VEIL[3], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _cold_iron(x, y, z, edge, up, grain):
    """Ferro de molde frio: topo um tom acima do degrau, grão do molde raro, a mancha alongada de carepa de través no
    topo (borda meia, miolo escuro), uma lasca de carepa na rampa da frente e a quina de perto gasta, não polida."""
    raised = up & (y > 7.75)
    level = np.where(raised, 4, np.where(up, 3, 1))
    level = np.where(raised & (grain > 0.88), 3, level)
    rgb = _pick(INGOT, level)
    rgb = np.where((raised & (z < -0.5) & (x > -1.6) & (x < 1.6))[..., None], INGOT_WORN, rgb)   # só a fileira da frente
    u, v = (x + 0.2) * 0.87 + (z - 0.1) * 0.5, -(x + 0.2) * 0.5 + (z - 0.1) * 0.87   # eixo da mancha, 30° de través
    d = np.hypot(u / 1.3, v / 0.5)
    rgb = np.where((raised & (d < 1.4))[..., None], SCALE_HALF, rgb)
    rgb = np.where((raised & (d < 1.0))[..., None], SCALE, rgb)
    chip = ~up & (z < -1.9) & (x > 1.0) & (x < 2.6)
    return np.where(chip[..., None], SCALE * 0.6 + rgb * 0.4, rgb)


def _cold_steel(x, y, z, edge, up):
    """Barra de revenido fria: fio polido na quina longa de perto do topo; do x = 1,2 em diante uma mancha de calor
    (palha, bronze, azul), contínua e de borda irregular, forte no fio e nas laterais e fraca no degrau de cima. Nunca
    faixas chapadas: em quatro listras de ponta a ponta o revenido lia como arco-íris (bandeira, no 1º olho)."""
    raised = up & (y > 7.75)
    level = np.where(raised, 4, np.where(up, 3, 1))
    rgb = _pick(INGOT_STEEL, level)
    front = (raised & (z < -0.5)) | (up & ~raised & (edge < 1) & (z < 0))      # a quina longa de perto, não a ponta
    rgb = np.where((front & raised & (x > -1.6) & (x < 1.2))[..., None], POLISH, rgb)
    jitter = _hash(np.floor(x * 2), np.floor(z * 2) + 3 * np.floor(y * 2), 23) - 0.5
    t = (x - 1.2) / 1.8 + 0.30 * jitter + 0.12 * np.sin(z * 2.1 + 0.6)
    col = np.where((t < 0.5)[..., None],
                   TEMPER[0] + (TEMPER[1] - TEMPER[0]) * np.clip(t / 0.5, 0, 1)[..., None],
                   TEMPER[1] + (TEMPER[3] - TEMPER[1]) * np.clip((t - 0.5) / 0.5, 0, 1)[..., None])
    k = np.where(front | ~up, 0.6, np.where(raised, 0.0, 0.38))
    k = np.where(t > 0, k, 0.0)[..., None]
    return rgb * (1 - k) + col * k


def _ingot(cast, metal, phase):
    veiled = metal == "veiled"

    def fn(c):
        x, y, z = np.broadcast_arrays(c["wx"], c["wy"], c["wz"])
        h, w = c["h"], c["w"]
        edge = np.broadcast_to(np.asarray(c["edge"], float), (h, w))
        up = c["n"][1] > 0.9
        grain = _hash(np.floor(x * 2), np.floor(z * 2) + 3 * np.floor(y * 2), 17)
        blot = _hash(np.floor(x / 1.5), np.floor(z), 19)
        if cast in ("orange", "red"):
            base = 0.68 if cast == "orange" else 0.36
            rim = 0.10 if cast == "red" else -0.12          # no vermelho a quina é o que guarda calor aparente
            worn = (edge < 1) & ((cast == "orange") | (grain > 0.42))      # quina falhada: não vira um aro
            t = base + (0.0 if up else -0.10) + rim * worn + 0.08 * (grain - 0.5)
            if cast == "red":                                     # a pele escura se fechando (no aço, menos)
                t = t - 0.15 * ((blot > (0.84 if metal == "steel" else 0.68)) & (edge >= 1))
            rgb = _heat(t + 0.055 * np.sin(2 * np.pi * (phase + blot)))
        elif metal == "iron":
            rgb = _cold_iron(x, y, z, edge, up, grain)
        elif metal == "steel":
            rgb = _cold_steel(x, y, z, edge, up)
        else:
            level = np.full((h, w), 2 if up else 1, int)
            level = np.where(blot > 0.74, level - 1, level)       # carepa
            level = np.where(up & (edge < 1) & (z < 0), 3, level)
            level = np.where(up & (np.abs(x + z * 1.2 + 1.0) < 0.55) & (blot <= 0.74), level + 1, level)
            rgb = _pick(INGOT_VEILED, level)
        if veiled and cast != "orange" and up:
            d = _vein(x, z)
            core, halo = (VEIL[1], VEIL[0]) if cast == "red" else (VEIL[3], VEIL[1])
            rgb = np.where((d < 0.42)[..., None], halo, rgb)
            wave = 0.5 + 0.5 * np.sin(2 * np.pi * phase - x * 0.9)          # a luz corre ao longo do veio
            if cast == "cold":
                core = VEIL[1] + (VEIL[3] - VEIL[1]) * wave[..., None]
                halo_on = VEIL[0] + (VEIL[1] - VEIL[0]) * wave[..., None]
                rgb = np.where(((d >= 0.2) & (d < 0.42))[..., None], halo_on, rgb)
            else:
                core = VEIL[1] + (VEIL[2] - VEIL[1]) * wave[..., None]
            rgb = np.where((d < 0.2)[..., None], core, rgb)
        elif veiled and cast == "orange" and up:
            rgb = np.where((_vein(x, z) < 0.3)[..., None], _heat(0.86), rgb)
        return Paint(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def _cavity_floor(cast):
    """O fundo da cavidade, que aparece vazio ou na fresta em volta do lingote."""
    def fn(c):
        x, z = c["wx"], c["wz"]
        n = _hash(np.floor(x * 2), np.floor(z * 2), 29)
        if cast == "empty":                                       # desmoldante de giz, mais gasto no meio
            r = np.maximum(np.abs(x) / 3.5, np.abs(z) / 2.5)
            level = np.clip((r * 1.7 + 1.2 + (n - 0.5) * 0.7).astype(int), 0, 3)
            rgb = _pick(CHALK, level)
        else:
            rgb = np.zeros(np.shape(n) + (3,)) + np.array((22, 17, 19), float)
            if cast in ("orange", "red"):
                rgb = np.zeros_like(rgb) + _heat(0.30 if cast == "orange" else 0.16)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _warmed(paint, cast):
    """O reflexo do metal quente nas faces do ferro que olham para dentro da cavidade."""
    force = {"molten": 0.62, "orange": 0.36}.get(cast)
    if force is None:
        return paint

    def fn(c):
        base = paint(c)
        rgb = np.array(np.asarray(base.rgb, float), copy=True)
        x, z = (np.broadcast_to(c[a], rgb.shape[:2]) for a in ("wx", "wz"))
        nx, nz = c["n"][0], c["n"][2]
        if abs(nx) + abs(nz) > 0.9 and float(np.mean(nx * x + nz * z)) < -0.5:
            r = np.maximum(np.abs(x) / 5.0, np.abs(z) / 3.0)
            amount = np.where(r < 1.0, force, 0.0)[..., None]
            rgb = rgb * (1 - amount) + np.array((236, 112, 28), float) * amount
        return base._replace(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def _used(paint, spout=False):
    """Ferro de uso: manchas de carepa azulada, fuligem em volta da boca e, no bico, o metal seco que escorreu."""
    def fn(c):
        base = paint(c)
        rgb = np.array(np.asarray(base.rgb, float), copy=True)
        x, y, z = (np.broadcast_to(c[a], rgb.shape[:2]) for a in ("wx", "wy", "wz"))
        i, j = np.floor(x * 2) + 3 * np.floor(y * 2), np.floor(z * 2) + 5 * np.floor(y * 2)
        scale = _hash(i // 3, j // 2, 31)
        fleck = _hash(i, j, 37)
        rgb = np.where(((scale > 0.76) & (fleck > 0.25))[..., None], rgb * 0.68 + np.array((2, 4, 12)), rgb)
        if c["n"][1] > 0.9:
            r = np.maximum(np.abs(x) / 5.0, np.abs(z) / 4.0)
            soot = (r < 1.0) & (_hash(i // 2, j // 2, 41) > 0.55)
            rgb = np.where(soot[..., None], rgb * 0.74, rgb)
        if spout:
            run = (np.abs(x + 0.35 * np.sin(z * 3.0)) < 0.5) & ((y > 6.4) | (fleck > 0.3))
            tone = np.where((fleck > 0.6)[..., None], np.array((128, 112, 100), float), np.array((92, 78, 70), float))
            rgb = np.where(run[..., None], tone, rgb)
        return base._replace(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def _supports(m):
    """Duas pilhas de duas fiadas, desencontradas; a da direita tem a quina da frente lascada."""
    brick = _brick(BRICK, 2.5, 0.0, length=4.0)
    sooty = _brick(BRICK, 2.5, 0.0, length=4.0, soot=0.55)
    m.box("root", "pile_l0", (-6.0, 0.0, -4.0), (-1.5, 2.5, 4.0), brick)
    m.box("root", "pile_l1", (-5.5, 2.5, -3.5), (-1.5, 5.0, 3.5), sooty)
    m.box("root", "pile_r0a", (1.5, 0.0, -3.0), (5.5, 2.5, 4.0), brick)
    m.box("root", "pile_r0b", (1.5, 0.0, -4.0), (4.0, 1.5, -3.0), brick)       # a lasca
    m.box("root", "pile_r1", (1.5, 2.5, -3.5), (6.0, 5.0, 3.5), sooty)


def _mold(m, cast):
    body = _used(P.iron(CAST_IRON, "x", marks=0.3))
    lip = _warmed(_used(P.iron(LIP, "x", marks=0.4)), cast)
    wall = _warmed(_used(P.iron(CAST_IRON, "x", marks=0.3)), cast)
    pour = _used(P.iron(LIP, "x", marks=0.2), spout=True)
    floor = _cavity_floor(cast)

    def bottom(c):
        return floor(c) if c["n"][1] > 0.9 else body(c)
    bottom._face = True
    # a barriga: um degrau recuado embaixo dá a silhueta de trapézio
    m.box("root", "belly", (-4.5, 5.0, -3.5), (4.5, 6.0, 3.5), bottom)
    # parede de baixo da cavidade (abertura x ±3,5, z ±2,5)
    m.box("root", "low_f", (-5.0, 6.0, -4.0), (5.0, 7.0, -2.5), wall)
    m.box("root", "low_b", (-5.0, 6.0, 2.5), (5.0, 7.0, 4.0), wall)
    m.box("root", "low_w", (-5.0, 6.0, -2.5), (-3.5, 7.0, 2.5), wall)
    m.box("root", "low_e", (3.5, 6.0, -2.5), (5.0, 7.0, 2.5), wall)
    # a borda grossa (abertura x ±4, z ±3), cortada na frente pelo bico
    m.box("root", "rim_b", (-5.5, 7.0, 3.0), (5.5, 8.0, 4.5), lip)
    m.box("root", "rim_w", (-5.5, 7.0, -3.0), (-4.0, 8.0, 3.0), lip)
    m.box("root", "rim_e", (4.0, 7.0, -3.0), (5.5, 8.0, 3.0), lip)
    m.box("root", "rim_fl", (-5.5, 7.0, -4.5), (-1.5, 8.0, -3.0), lip)
    m.box("root", "rim_fr", (1.5, 7.0, -4.5), (5.5, 8.0, -3.0), lip)
    # o bico: um beiço rebaixado que avança para fora, com duas ombreiras
    m.box("root", "spout", (-1.0, 6.5, -5.5), (1.0, 7.0, -4.0), pour)
    m.box("root", "spout_l", (-1.5, 6.5, -5.5), (-1.0, 7.5, -4.5), lip)
    m.box("root", "spout_r", (1.0, 6.5, -5.5), (1.5, 7.5, -4.5), lip)
    # os munhões: pino fino e cabeça, por onde a tenaz vira o molde
    knob = P.iron(LIP, "x", marks=0.25)
    for sign, tag in ((-1, "w"), (1, "e")):
        def span(a, b):
            return (a, b) if sign > 0 else (-b, -a)
        a, b = span(5.5, 7.0)
        m.box("root", f"pin_{tag}", (a, 6.0, -0.5), (b, 7.0, 0.5), body)
        a, b = span(7.0, 8.0)
        m.box("root", f"knob_{tag}", (a, 5.5, -1.0), (b, 7.5, 1.0), knob)


def _metal(m, metal, cast):
    if cast == "empty":
        return
    veiled = metal == "veiled"
    tags = {"molten": ("glow",), "orange": ("light:12",), "red": ("light:8",),
            "cold": ("light:7",) if veiled else ()}[cast]
    if cast == "molten":
        m.box("root", "pool_low", (-3.5, 6.0, -2.5), (3.5, 7.0, 2.5), _molten(veiled, m.phase), tags=tags)
        m.box("root", "pool", (-4.0, 7.0, -3.0), (4.0, 7.5, 3.0), _molten(veiled, m.phase), tags=tags)
        return
    paint = _ingot(cast, metal, m.phase)
    m.box("root", "ingot", (-3.0, 6.0, -2.0), (3.0, 7.5, 2.0), paint, tags=tags)
    m.box("root", "ingot_top", (-2.0, 7.5, -1.0), (2.0, 8.0, 1.0), paint, tags=tags)


def model(m, face, variant):
    metal, cast = m.state["metal"], m.state["cast"]
    _supports(m)
    _mold(m, cast)
    _metal(m, metal, cast)
