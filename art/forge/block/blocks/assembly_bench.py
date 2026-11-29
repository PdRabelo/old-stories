"""Bancada de montagem (`assembly_bench`, ficha art/forge/fichas/item_assembly_bench.md): "prancha de armeiro",
2 blocos de largura. Tampo de duas pranchas grossas sobre dois cavaletes pesados, morsa de perna na quina da frente
à esquerda de quem olha (+X), manta de couro no meio (livre: na O5 lâmina, guarda e cabo aparecem ali) e, na ponta
direita, o toco com os punções da marca e a marreta.

Autoria: x de -8 a 24, z de -8 a 8, frente -Z. O bloco posto é o da DIREITA de quem olha (como o `ale_tun`): a
segunda casa é ar para o jogo.

Manta (para o código da O5): x de 0,5 a 15,5, z de -2 a 5,5, superfície em y = 13,5.
O5: lâmina, guarda e cabo pousam na manta (`META["bench"]`, AssemblyBenchBlock no Java).
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint

META = dict(name="Bancada de montagem", name_en="Assembly bench", kind="shape", faces=["floor"], k=2,
            sound="wood", collision=True, outline="bounds", collision_box=[0, 0, 1, 32, 14, 16],
            backdrop="floor", max_colors=48, quantize="lab", texture=128,
            desc="Bancada de armeiro com morsa de perna. Ocupa 2 blocos de largura.",
            # O5: os pousos na manta (px do bloco posto, frente norte = autoria + 8 em x e z), na ordem do código:
            # lâmina, guarda, cabo. Deitados (pitch -90) e girados para a diagonal do ícone correr ao longo da manta.
            bench=dict(slots=[
                dict(x=18.5, y=13.5, z=9.75, pitch=-90.0, yaw=-45.0, scale=0.62),
                dict(x=12.0, y=13.5, z=9.75, pitch=-90.0, yaw=45.0, scale=0.42),
                dict(x=9.5, y=13.5, z=9.75, pitch=-90.0, yaw=-45.0, scale=0.42),
            ]))

# do escuro ao claro: o carvalho da oficina (o do barril de têmpera); o tampo um tom acima, gasto de uso
TOP_WOOD = [(52, 36, 26), (76, 54, 38), (100, 73, 51), (126, 95, 67), (153, 120, 87)]
FRAME = [(32, 22, 18), (49, 35, 27), (68, 49, 36), (89, 66, 47), (111, 85, 61)]
DEEP = [(20, 14, 11), (30, 21, 16), (42, 30, 22), (54, 39, 28), (66, 49, 35)]
END = [(66, 46, 31), (92, 66, 44), (118, 88, 59), (144, 111, 76), (170, 136, 98)]
PEG = END                                             # cavilhas e cabo da marreta: a madeira de topo
IRON = [(26, 27, 32), (42, 43, 50), (60, 61, 70), (84, 85, 96), (116, 117, 128)]
STEEL = [(62, 64, 74), (96, 99, 110), (132, 136, 147), (172, 176, 186), (214, 217, 224)]
HIDE = np.array([(62, 31, 18), (94, 48, 27), (126, 68, 37), (152, 89, 48), (186, 119, 70)], float)
STITCH = np.array((204, 170, 122), float)
SCROLL = [(52, 26, 15), (80, 41, 23), (108, 58, 31), (136, 77, 42), (166, 101, 59)]
ROLL = [SCROLL[0], SCROLL[0], SCROLL[1], SCROLL[2], SCROLL[3]]    # o couro do rolo, um passo abaixo
CLOTH = [(78, 72, 60), (104, 97, 80), (130, 122, 101), (154, 146, 124), (176, 169, 147)]

MAT = (0.5, 15.5, -2.0, 5.5)        # x0, x1, z0, z1
TOP = 13.0                          # superfície do tampo
FRAMES = (-6.0, 19.5)               # x do começo de cada cavalete (3 px de largura)


def _hash(ix, iy, seed=0):
    h = (np.asarray(ix, np.int64) * 73856093) ^ (np.asarray(iy, np.int64) * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 1023) / 1023.0


def _coords(c, rgb):
    return (np.broadcast_to(c[a], rgb.shape[:2]) for a in ("wx", "wy", "wz"))


def _worn_top(paint):
    """O tampo de trabalho: quinas gastas e claras, riscos curtos de lima e algumas queimaduras, mais onde se
    trabalha (a frente)."""
    def fn(c):
        base = paint(c)
        if c["n"][1] < 0.9:
            return base
        rgb = np.array(np.asarray(base.rgb, float), copy=True)
        x, _, z = _coords(c, rgb)
        i, j = np.floor(x * 2).astype(int), np.floor(z * 2).astype(int)
        diag = i + j
        scratch = (_hash(diag // 1, (i - j) // 5, 11) > 0.945) & (z < 4.0)
        rgb = np.where(scratch[..., None], rgb * 0.5 + np.array(TOP_WOOD[4], float) * 0.55, rgb)
        for sx, sz, r in ((-1.0, 5.0, 1.1), (21.0, 3.5, 1.4), (17.0, -0.5, 0.8)):
            d = np.hypot(x - sx, z - sz) + 0.5 * _hash(i, j, 17)
            rgb = np.where((d < r)[..., None], rgb * 0.82, rgb)
        for hx in (1.5, 5.0, 8.5, 12.0):                            # furos de grampo ao longo da frente
            hole = (np.abs(x - hx) < 0.55) & (np.abs(z + 3.25) < 0.55)
            rgb = np.where(hole[..., None], np.array(DEEP[0], float), rgb)
        lip = (z < -4.0) & (_hash(i // 2, 1, 23) > 0.35)
        rgb = np.where(lip[..., None], rgb * 0.5 + np.array(TOP_WOOD[3], float) * 0.55, rgb)
        return base._replace(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def _mat(c):
    """Couro da manta: liso e fundo, com o polido comprido onde a lâmina deita, os vincos de onde ela vivia
    enrolada, uma mancha de óleo, bainha escura e costura miúda."""
    x, z = np.broadcast_arrays(c["wx"], c["wz"])
    x0, x1, z0, z1 = MAT
    i, j = np.floor(x * 2).astype(int), np.floor(z * 2).astype(int)
    level = np.full(x.shape, 2, int)
    axis = z - (1.5 - 0.12 * (x - 8.0))
    sheen = ((x - 8.0) / 5.6) ** 2 + (axis / 1.7) ** 2
    level = np.where(sheen + 0.18 * _hash(i // 4, j // 2, 41) < 1.0, 3, level)
    level = np.where((sheen < 0.18) & (_hash(i // 3, j, 43) > 0.45), 4, level)
    for at, lean in ((12.0, 0.18), (13.5, 0.10)):                      # vincos do rolo
        side = x - at - lean * (z - 1.5)
        level = np.where(np.abs(side) < 0.26, 1, level)
        level = np.where((side <= -0.26) & (side > -0.75), 3, level)
    oil = np.hypot((x - 2.6) / 1.5, (z - 3.9) / 1.1)
    level = np.where(oil + 0.3 * _hash(i // 2, j // 2, 47) < 1.0, 1, level)
    edge = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))
    level = np.where(edge < 0.5, 0, level)
    top = abs(c["n"][1]) > 0.9
    if not top:
        level = np.ones_like(level)
    rgb = HIDE[np.clip(level, 0, 4)]
    seam = (edge > 0.5) & (edge < 1.0) & (np.mod(i + j, 3) == 0) & top
    rgb = np.where(seam[..., None], STITCH * 0.8, rgb)
    cut = (np.abs((z - 0.2) - 0.4 * (x - 4.5)) < 0.26) & (x > 4.5) & (x < 7.5)
    return Paint(rgb=np.where((top & cut)[..., None], HIDE[4], rgb))


_mat._face = True


def _top(m):
    face = _worn_top(P.wood(TOP_WOOD, "x", contrast=0.2, wear=0.15))
    sides = P.caps(face, P.wood(END, "z", contrast=0.25, wear=0.2), "x")
    P.deck(m, "root", "top", -7.5, 23.5, -4.5, 7.5, 10.5, thick=2.5, plank=6.0, paint=sides,
           back=P.wood(DEEP, "x", wear=0.0))
    strap = P.iron(IRON, axis="z", marks=0.35)
    nail = P.iron(STEEL, axis="y", marks=0.0)
    for tag, x in (("a", -6.5), ("b", 22.0)):                       # cintas de ferro perto das pontas
        m.box("root", f"strap_{tag}", (x, 10.25, -4.75), (x + 1.0, 13.25, 7.75), strap)
        for i, z in enumerate((-3.0, 1.0, 5.0)):
            m.box("root", f"strap_{tag}_n{i}", (x, 13.25, z), (x + 1.0, 13.75, z + 1.0), nail)


def _frames(m):
    """Dois cavaletes: sapata ao longo de Z, dois pés grossos, travessa sob o tampo; ligados pela longarina de
    trás e pela prateleira."""
    leg = P.wood(FRAME, "y", contrast=0.22, wear=0.25)
    beam = P.wood(FRAME, "z", contrast=0.22, wear=0.25)
    long = P.wood(FRAME, "x", contrast=0.2, wear=0.2)
    peg = P.wood(PEG, "z", wear=0.0)
    for tag, x in zip("ab", FRAMES):
        m.box("root", f"sole_{tag}", (x - 0.5, 0.0, -4.0), (x + 3.5, 1.5, 7.0), beam)
        for side, z in (("f", -3.0), ("r", 3.0)):
            m.box("root", f"leg_{tag}{side}", (x, 1.5, z), (x + 3.0, 10.5, z + 3.0), leg)
        m.box("root", f"head_{tag}", (x + 0.25, 9.0, 0.0), (x + 2.75, 10.5, 3.0), beam)
        m.box("root", f"tie_{tag}", (x + 0.5, 3.0, 0.0), (x + 2.5, 4.5, 3.0), beam)
        for i, y in enumerate((3.25, 9.25)):                          # cavilhas nos pés da frente
            m.box("root", f"peg_{tag}{i}", (x + 1.0, y, -3.5), (x + 2.0, y + 1.0, -3.0), peg)
    x0, x1 = FRAMES[0] + 3.0, FRAMES[1]
    m.box("root", "rail_back", (x0, 8.5, 3.75), (x1, 10.5, 5.25), long)
    P.deck(m, "root", "shelf", x0 - 0.25, x1 + 0.25, -2.0, 5.5, 3.5, thick=1.5, plank=3.75,
           paint=long, back=P.wood(DEEP, "x", wear=0.0))


def _joinery(m):
    """Mãos-francesas dos cavaletes para o tampo (tiram o retângulo do vão) e as cavilhas na borda da frente."""
    brace = P.wood(FRAME, "y", contrast=0.05, wear=0.0)
    x0, x1 = FRAMES[0] + 3.0, FRAMES[1]
    for tag, x, turn in (("a", x0 + 1.5, -45.0), ("b", x1 - 1.5, 45.0)):
        m.box("root", f"knee_{tag}", (x - 0.75, 5.75, -2.25), (x + 0.75, 11.75, -0.75), brace,
              pivot=(x, 8.75, -1.5), rot=(0, 0, turn))
    peg = P.wood(PEG, "z", wear=0.0)
    for i, x in enumerate((-1.75, 12.5)):
        m.box("root", f"edge_peg{i}", (x, 11.25, -5.0), (x + 1.0, 12.25, -4.5), peg)


def _shelf_things(m):
    """Pouco e quieto: dois rolos de couro amarrados e um pano dobrado."""
    hide = P.wood(ROLL, "x", contrast=0.12, wear=0.15)
    band = P.wood(DEEP, "y", wear=0.0)
    for tag, x0, x1, z, y in (("a", -1.0, 6.5, -0.5, 5.0), ("b", 0.0, 5.5, 2.5, 5.0)):
        m.box("root", f"roll_{tag}", (x0, y, z), (x1, y + 2.0, z + 2.0), hide)
        for i, x in enumerate((x0 + 1.5, x1 - 2.0)):
            m.box("root", f"roll_{tag}{i}", (x, y - 0.25, z - 0.25), (x + 0.5, y + 2.25, z + 2.25), band)
    cloth = P.wood(CLOTH, "z", contrast=0.1, wear=0.1)
    m.box("root", "cloth_a", (10.0, 5.0, -1.0), (15.5, 6.0, 3.5), cloth)
    m.box("root", "cloth_b", (10.5, 6.0, -0.5), (15.0, 7.0, 3.0), cloth)


def _spiral(center_x, center_y):
    """Ponta do rolo de couro: a espiral das voltas (claro no fio do couro, escuro no vão)."""
    def fn(c):
        x, y = np.broadcast_arrays(c["wx"], c["wy"])
        r = np.hypot(x - center_x, y - center_y)
        a = np.arctan2(y - center_y, x - center_x) / (2 * np.pi)
        turn = np.mod(r / 1.1 - a, 1.0)
        level = np.where(turn < 0.55, 3, 0)
        level = np.where(r < 0.35, 0, level)
        return Paint(rgb=np.array(SCROLL, float)[level])
    fn._face = True
    return fn


def _mantle(m):
    """A manta aberta e, na ponta, o que sobra dela enrolado: um rolo redondo e mais gordo que a manta, com a
    espiral à vista na frente e atrás, amarrado com cordão cru."""
    x0, x1, z0, z1 = MAT
    m.box("root", "mat", (x0, TOP, z0), (x1, TOP + 0.5, z1), _mat)
    cx = x1 + 0.75
    hide = P.wood(SCROLL, "z", contrast=0.08, wear=0.2)
    body = P.caps(hide, _spiral(cx, TOP + 1.75), "z")
    # seção redonda em três caixas que não se cruzam: o miolo alto e as duas abas
    m.box("root", "scroll_core", (cx - 1.0, TOP + 0.25, z0 - 0.5), (cx + 1.0, TOP + 3.25, z1 + 0.5), body)
    for tag, a, b in (("a", cx - 1.5, cx - 1.0), ("b", cx + 1.0, cx + 1.5)):
        m.box("root", f"scroll_{tag}", (a, TOP + 0.75, z0 - 0.25), (b, TOP + 2.75, z1 + 0.25), body)
    cord = P.wood(CLOTH, "x", contrast=0.1, wear=0.0)
    for i, z in enumerate((-0.5, 3.5)):
        m.box("root", f"tie_cord{i}", (cx - 1.75, TOP + 0.5, z), (cx + 1.75, TOP + 3.5, z + 0.5), cord)


def _vise(m):
    """Morsa de perna: o mordente fixo com a haste até o chão, o móvel na frente com a haste curta presa por um
    pino embaixo, o fuso no meio e a alavanca atravessada."""
    iron = P.iron(IRON, axis="y", marks=0.45)
    bar = P.iron(IRON, axis="x", marks=0.2)
    steel = P.iron(STEEL, axis="x", marks=0.2)

    def jaw(c):                                              # a face batida em cima é o metal claro
        return steel(c) if c["n"][1] > 0.9 else iron(c)
    jaw._face = True

    # fixo (atrás): mordente largo com os ombros caídos
    m.box("root", "jaw_fix", (16.5, 14.0, -5.0), (22.5, 16.5, -3.5), jaw)
    m.box("root", "jaw_fix_u", (17.25, 13.0, -5.25), (21.75, 14.0, -3.25), iron)
    m.box("root", "neck_fix", (18.0, 10.0, -5.5), (21.0, 13.5, -4.0), iron)
    m.box("root", "leg_fix", (18.75, 1.5, -5.0), (20.25, 10.0, -4.0), iron)
    m.box("root", "foot", (17.75, 0.0, -6.0), (21.25, 1.5, -4.0), bar)
    # móvel (frente)
    m.box("root", "jaw_mov", (16.5, 14.0, -7.25), (22.5, 16.5, -5.75), jaw)
    m.box("root", "jaw_mov_u", (17.25, 13.0, -7.0), (21.75, 14.0, -5.5), iron)
    m.box("root", "neck_mov", (18.5, 9.5, -6.75), (20.5, 13.0, -5.75), iron)
    m.box("root", "leg_mov", (18.75, 5.0, -6.5), (20.25, 9.5, -5.5), iron)
    m.box("root", "pivot", (18.25, 4.0, -6.75), (20.75, 5.5, -4.75), bar)
    # fuso e alavanca
    m.box("root", "boss", (18.25, 10.25, -7.5), (20.75, 12.75, -6.5), bar)
    pivot, rot = (19.5, 11.5, -7.75), (0, 0, 22.5)
    m.box("root", "handle", (15.75, 11.25, -8.0), (23.25, 11.75, -7.5),
          P.iron(STEEL[:4] + [STEEL[3]], axis="x", marks=0.1), pivot=pivot, rot=rot)
    for tag, x in (("a", 15.25), ("b", 22.75)):
        m.box("root", f"knob_{tag}", (x, 10.75, -7.75), (x + 1.0, 12.25, -6.75), bar, pivot=pivot, rot=rot)


def _maker(m):
    """O canto da marca: um toco com quatro punções de aço fincados e a marreta deitada na frente."""
    P.log(m, "root", "stump", TOP, 15.5, axis="y", center=(-2.75, 3.75), r=2.5, bark=FRAME, rings=END,
          end_a=False, end_b=True, bevel=0.0)
    hoop = P.iron(IRON, axis="x", marks=0.2)
    m.box("root", "stump_band_n", (-4.5, 14.0, 1.0), (-1.0, 15.0, 1.5), hoop)
    m.box("root", "stump_band_s", (-4.5, 14.0, 6.0), (-1.0, 15.0, 6.5), hoop)
    shaft = P.iron(IRON[1:] + [STEEL[2]], axis="y", marks=0.1)
    head = P.iron(STEEL, axis="y", marks=0.0)
    cap = P.iron(IRON[1:] + [STEEL[2]], axis="x", marks=0.0)

    def struck(c):
        return head(c) if c["n"][1] > 0.9 else cap(c)
    struck._face = True
    for i, (x, z, h) in enumerate(((-4.25, 3.0, 2.0), (-3.0, 4.25, 3.0), (-1.75, 3.0, 1.5), (-1.75, 4.75, 2.5))):
        m.box("root", f"punch{i}", (x, 15.5, z), (x + 0.5, 15.5 + h, z + 0.5), shaft)
        m.box("root", f"punch{i}_h", (x - 0.25, 15.5 + h, z - 0.25), (x + 0.75, 16.5 + h, z + 0.75), struck)
    iron = P.iron(IRON, axis="z", marks=0.4)
    pivot, rot = (-4.0, TOP, -1.75), (0, 22.5, 0)
    m.box("root", "mallet_head", (-5.0, TOP, -3.0), (-3.0, 15.0, -0.5), iron, pivot=pivot, rot=rot)
    for tag, z0, z1 in (("a", -3.5, -3.0), ("b", -0.5, 0.0)):
        m.box("root", f"mallet_face_{tag}", (-4.75, TOP + 0.25, z0), (-3.25, 14.75, z1), head, pivot=pivot, rot=rot)
    m.box("root", "mallet_handle", (-3.0, 13.5, -2.25), (0.0, 14.5, -1.25), P.wood(PEG, "x", wear=0.2),
          pivot=pivot, rot=rot)
    m.box("root", "mallet_grip", (-1.75, 13.25, -2.5), (0.25, 14.75, -1.0), P.wood(ROLL, "y", wear=0.1),
          pivot=pivot, rot=rot)


def model(m, face, variant):
    _top(m)
    _frames(m)
    _joinery(m)
    _shelf_things(m)
    _mantle(m)
    _vise(m)
    _maker(m)
