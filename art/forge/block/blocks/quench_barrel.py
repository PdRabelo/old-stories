"""Barril de têmpera (`quench_barrel`, ficha art/forge/fichas/item_quench_barrel.md): "barrica de lâmina", alta,
estreita e quase reta, funda para uma lâmina entrar em pé. Colar de ferro saliente na boca, dois aros finos e, de um
lado só, o descanso de tenaz (dois dentes de ferro virados para cima).

Estados: `medium` (empty, water, oil, brine). A boca fica LIVRE: na O5 a peça do jogador entra por ali.
INCOMPLETO DE PROPÓSITO: vapor, fogo, som e uso são da O4/O5 (ficha, "Voltar nesta peça").

Boca (para o código da O5): centro em (-1, 0) (px da autoria), raio interno 3,5 px, superfície do líquido em y = 13, borda em y = 15.
O descanso de tenaz fica em +X, em y = 12 a 14.
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint

META = dict(name="Barril de têmpera", name_en="Quench barrel", kind="shape", faces=["floor"], k=2, sound="wood",
            collision=True, outline="bounds", backdrop="floor", max_colors=48, quantize="lab",
            desc="Barrica alta para temperar lâminas.",
            states=dict(medium=["empty", "water", "oil", "brine"]), state_default=dict(medium="water"))

# do escuro ao claro: carvalho encharcado, mais escuro e frio que o do `barrel`
STAVE = [(40, 28, 22), (62, 44, 33), (86, 63, 46), (110, 83, 60), (136, 106, 78)]
STAVE_B = [(34, 24, 20), (52, 37, 29), (73, 53, 40), (95, 71, 52), (119, 92, 68)]
RIM = [(24, 17, 13), (38, 27, 19), (52, 37, 26), (68, 50, 35), (86, 65, 46)]
IRON = [(26, 27, 32), (42, 43, 50), (60, 61, 70), (84, 85, 96), (116, 117, 128)]

CX = -1.0           # o eixo fica 1 px para -X: sobra espaço para o descanso de tenaz sem sair do bloco
# (de, até, raio): quase reta, abrindo para a base em dois degraus (não é a barriga do `barrel`)
BODY = ((0.0, 4.0, 5.5), (4.0, 9.0, 5.0), (9.0, 13.5, 4.5))
TOP = 13.5          # topo das aduelas; o colar vai daqui até 15
SURFACE = 13.0      # superfície do líquido
FLOOR = 2.0         # fundo, visto com o barril vazio
MOUTH = 3.5

WATER = np.array([(14, 24, 34), (24, 40, 54), (38, 60, 76), (70, 98, 112), (150, 176, 182)], float)
OIL = np.array([(10, 6, 4), (24, 14, 7), (42, 24, 9), (86, 50, 14), (176, 122, 48)], float)
BRINE = np.array([(52, 66, 56), (76, 92, 78), (102, 118, 100), (138, 152, 130), (214, 220, 204)], float)
SALT = np.array([(138, 136, 126), (182, 180, 168), (218, 216, 204), (240, 238, 228)], float)


def _hash(ix, iy, seed=0):
    h = (np.asarray(ix, np.int64) * 73856093) ^ (np.asarray(iy, np.int64) * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 1023) / 1023.0


def _pick(ramp, i):
    return ramp[np.clip(i, 0, len(ramp) - 1)]


def _liquid(medium, phase):
    """Superfície: tom fundo, mais escuro na borda (sombra do colar, ao norte e a oeste) e um reflexo em meia-lua
    que anda devagar em volta; a salmoura é turva e tem grãos de sal."""
    ramp = {"water": WATER, "oil": OIL, "brine": BRINE}[medium]

    def fn(c):
        x, z = c["wx"] - CX, c["wz"]
        r = np.hypot(x, z)
        turn = 2 * np.pi * phase
        ox, oz = 0.35 * np.cos(turn), 0.35 * np.sin(turn)
        level = np.full(np.shape(x), 2, int)
        level = np.where((r > 2.9) | (x + z < -3.4), 1, level)
        if medium == "oil":                      # espesso: uma lâmina de brilho quente e quase nada mais
            level = np.where(level == 2, 1, level)
            band = np.abs((x - ox) * 0.55 + (z - oz) - 0.9)
            level = np.where((band < 0.55) & (r < 3.0), 2, level)
            level = np.where((band < 0.3) & (np.abs(x - ox - 0.6) < 1.1), 3, level)
            level = np.where(np.hypot(x - ox - 1.0, z - oz - 0.5) < 0.36, 4, level)
        else:
            d = np.hypot(x - ox + 0.5, z - oz + 0.5)
            wave = np.abs(d - 2.3)
            level = np.where((wave < 0.35) & (x + z > 0.2), 3, level)
            level = np.where((wave < 0.3) & (x + z > 2.0) & (x - z < 1.6), 4, level)
            level = np.where((np.abs(d - 1.0) < 0.25) & (x + z < -1.2), 3, level)
        rgb = _pick(ramp, level)
        if medium == "brine":
            ix, iz = np.floor((x - ox) * 2).astype(int), np.floor((z - oz) * 2).astype(int)
            cloud = _hash(ix // 3, iz // 2, 5)
            rgb = np.where((cloud > 0.86)[..., None], _pick(ramp, level + 1), rgb)
            rgb = np.where((_hash(ix, iz, 9) > 0.955)[..., None], SALT[2], rgb)
            rgb = np.where(((r > 3.0) & (_hash(np.floor(x * 2), np.floor(z * 2), 13) > 0.45))[..., None], SALT[1], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _bottom(c):
    """Fundo do barril vazio: tábuas molhadas e escuras com um anel de resíduo."""
    x, z = c["wx"] - CX, c["wz"]
    r = np.hypot(x, z)
    plank = np.floor((x + 8.0) / 1.5).astype(int)
    level = 1 + (_hash(plank, 0, 3) > 0.5).astype(int)
    level = np.where(np.mod(x + 8.0, 1.5) < 0.5, 0, level)
    rgb = _pick(np.asarray(RIM, float), level)
    ring = (np.abs(r - 2.4) < 0.4) & (_hash(np.floor(x * 2), np.floor(z * 2), 7) > 0.3)
    return Paint(rgb=np.where(ring[..., None], np.array((98, 90, 76), float), rgb))


_bottom._face = True


def _staves(paint, medium):
    """Aduela com o que o líquido faz nela: por dentro, escura e mais escura no fundo; por fora, molhada na base e a
    marca do meio descendo da boca."""
    def fn(c):
        base = paint(c)
        rgb = np.array(np.asarray(base.rgb, float), copy=True)
        x, y, z = (np.broadcast_to(c[a], rgb.shape[:2]) for a in ("wx", "wy", "wz"))
        x = x - CX
        n = c["n"]
        if abs(n[1]) > 0.9:
            return base
        if float(np.mean(-(n[0] * x + n[2] * z))) > 0.5:                    # face de dentro
            depth = np.clip(0.32 + 0.30 * (y - FLOOR) / (TOP - FLOOR), 0.3, 0.64)
            return base._replace(rgb=rgb * depth[..., None])
        col = np.floor((np.arctan2(z, x) + np.pi) * 5.0 * 2).astype(int)     # colunas de ~1 texel em volta
        rgb = np.where((y < 2.0 + 1.5 * _hash(col, 0, 21))[..., None], rgb * 0.74, rgb)
        if medium == "water":
            reach = TOP - 1.0 - 3.5 * _hash(col // 3, 1, 31) - 2.0 * (_hash(col, 2, 33) > 0.8)
            rgb = np.where((y > reach)[..., None], rgb * np.array((0.66, 0.70, 0.78)), rgb)
        elif medium == "oil":                   # poucos escorridos contínuos e lustrosos: três grossos e fios
            lip = y > TOP - 0.5 - 1.0 * _hash(col // 2, 5, 49)
            on = lip.copy()
            shine = np.zeros(lip.shape, bool)
            turn = np.arctan2(z, x)
            for at, wide, end in ((-1.95, 0.20, 4.0), (-0.85, 0.11, 8.0), (2.55, 0.17, 6.0), (0.9, 0.12, 5.0)):
                away = np.angle(np.exp(1j * (turn - at)))
                run = (np.abs(away) < wide) & (y > end)
                drop = (np.abs(away) < wide + 0.07) & (y > end) & (y < end + 1.0)       # a gota na ponta
                on = on | run | drop
                shine = shine | ((away > 0) & (away < 0.09) & (y > end + 0.5) & (y < end + 3.0))
            rgb = np.where(on[..., None], rgb * 0.24 + np.array((18, 10, 3)), rgb)
            rgb = np.where(shine[..., None], np.array((120, 80, 34), float), rgb)
        elif medium == "brine":
            drip = _hash(col // 2, 3, 43)
            long = _hash(col // 2, 4, 47)
            on = (drip > 0.74) & (y > TOP - 1.5 - 6.0 * long)
            lip = y > TOP - 0.5 - 1.0 * _hash(col, 5, 49)
            tone = (_hash(col, np.floor(y * 2), 53) * 2.2).astype(int)
            tail = y < TOP - 1.0 - 4.0 * long
            rgb = np.where((on | lip)[..., None], _pick(SALT, tone + 1 - tail.astype(int)), rgb)
        return base._replace(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def _crusted(paint):
    """Sal agarrado no colar: borda de cima salpicada e manchas escorrendo pela face."""
    def fn(c):
        base = paint(c)
        rgb = np.array(np.asarray(base.rgb, float), copy=True)
        x, y, z = (np.broadcast_to(c[a], rgb.shape[:2]) for a in ("wx", "wy", "wz"))
        i, j = np.floor(x * 2).astype(int), np.floor(z * 2).astype(int)
        patch = _hash(i // 3, j // 3, 61)
        grain = _hash(i + np.floor(y * 2).astype(int) * 7, j, 63)
        on = (patch > 0.62) & (grain > 0.3) & ((y > 13.9 + 0.8 * (1 - patch)) | (abs(c["n"][1]) > 0.9))
        return base._replace(rgb=np.where(on[..., None], _pick(SALT, (grain * 4).astype(int)), rgb))
    fn._face = True
    return fn


def _body(m, medium):
    rim = P.wood(RIM, "x", wear=0.0)

    def side(ramp):
        outer = _staves(P.wood(ramp, "y", contrast=0.22, wear=0.2), medium)

        def fn(c):
            return rim(c) if abs(c["n"][1]) > 0.9 else outer(c)
        fn._face = True
        return fn

    paint = (side(STAVE), side(STAVE_B))
    for i, (y0, y1, r) in enumerate(BODY):
        P.ring(m, "root", f"stave_{i}", "y", y0, y1, r, 1.0, (CX, 0.0), paint)

    hoop = P.iron(IRON, axis="x", marks=0.3)
    for i, y in enumerate((1.0, 7.0)):
        r = next(r for y0, y1, r in BODY if y0 <= y < y1)
        P.hoop(m, "root", f"hoop{i}", center=(CX, 0.0), y=y, r=r, h=1.0, paint=hoop)


def _collar(m, medium):
    """O colar: um anel grosso de ferro sentado sobre as aduelas, com rebites nas três faces sem o descanso."""
    iron = P.iron(IRON, axis="x", marks=0.5)
    if medium == "brine":
        iron = _crusted(iron)
    P.ring(m, "root", "collar", "y", TOP, 15.0, r=5.5, thick=1.5, center=(CX, 0.0), paint=iron)
    rivet = P.iron([(60, 61, 70), (88, 89, 100), (122, 123, 134), (158, 159, 170), (192, 193, 204)], "y", marks=0.0)
    for i, (x0, z0, x1, z1) in enumerate(((-1.5, -6.0, -0.5, -5.5), (-1.5, 5.5, -0.5, 6.0), (-7.0, -0.5, -6.5, 0.5))):
        m.box("root", f"rivet{i}", (x0, 13.75, z0), (x1, 14.75, z1), rivet)


def _rest(m):
    """Descanso de tenaz: uma chapa no colar e dois dentes compridos que saem para +X e sobem bem acima da borda,
    formando um berço em U visto de frente e de cima."""
    iron = P.iron(IRON, axis="x", marks=0.25)
    tips = P.iron([(44, 45, 52), (70, 71, 80), (100, 101, 112), (136, 137, 148), (172, 173, 184)], axis="y",
                  marks=0.0)
    m.box("root", "rest_plate", (4.5, 11.0, -2.5), (5.0, 14.0, 2.5), iron)
    for tag, z in (("a", -2.5), ("b", 1.5)):
        m.box("root", f"arm_{tag}", (5.0, 11.5, z), (8.0, 12.5, z + 1.0), iron)
        m.box("root", f"tip_{tag}", (7.0, 12.5, z), (8.0, 16.0, z + 1.0), tips)


def model(m, face, variant):
    medium = m.state["medium"]
    _body(m, medium)
    _collar(m, medium)
    _rest(m)
    if medium == "empty":
        P.disc(m, "root", "bottom", _bottom, a=FLOOR, r=4.5, thick=1.0, center=(CX, 0.0))
    else:
        P.disc(m, "root", "liquid", _liquid(medium, m.phase), a=SURFACE, r=MOUTH, thick=0.5, center=(CX, 0.0))
    if medium == "brine":                       # torrões de sal em relevo na borda
        salt = _crusted(P.iron([tuple(int(v) for v in c) for c in SALT] + [(250, 248, 240)], "x", marks=0.0))
        for i, (x0, z0, x1, z1, h) in enumerate(((-3.0, -5.0, -1.5, -4.0, 0.5), (-5.5, 1.5, -4.5, 2.5, 0.5))):
            m.box("root", f"salt{i}", (x0, 15.0, z0), (x1, 15.0 + h, z1), salt)
