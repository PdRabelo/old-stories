"""Balcão do bar (`bar_counter`, ficha art/forge/fichas/item_bar_counter.md): nogueira encerada, tampo grosso
com a borda polida, frente de almofadas, barra de latão para o pé; emenda em fileira e dobra em L.

Cada lado é montado nas coordenadas (u, w): u corre ao longo do lado e w é a distância da borda do bloco para
dentro. `_box` leva (u, y, w) para o lado pedido, então a frente de uma fileira, as duas frentes do canto por
fora e o fundo do taverneiro saem das mesmas funções.

Peças do canto (modelo canônico, o "left" de facing north): corner_out tem frente a norte e a oeste (braços a
leste e sul); corner_in tem o freguês no vão a nordeste (braços a leste e norte) e o fundo a oeste e sul.
"""
from forge.block import parts as P

META = dict(name="Balcão do bar", name_en="Bar counter", kind="connected", corner=True, k=2, sound="wood",
            collision=True, outline="bounds", backdrop="floor", variants=3, max_colors=48,
            desc="Balcão de nogueira com barra de latão. Emenda em fileira e faz canto em L.")

# do escuro ao claro: o corpo, a moldura (um tom acima), o tampo, a borda polida (o ponto focal) e a sombra
BODY = [(30, 14, 10), (48, 23, 15), (66, 32, 20), (86, 44, 27), (108, 58, 35)]
FRAME = [(42, 20, 13), (66, 32, 20), (90, 46, 28), (115, 62, 37), (141, 82, 50)]
TOP = [(44, 21, 13), (68, 33, 20), (92, 48, 28), (118, 66, 39), (146, 88, 53)]
EDGE = [(98, 56, 32), (128, 77, 43), (158, 101, 59), (188, 128, 78), (216, 160, 104)]
DARK = [(14, 8, 7), (22, 12, 9), (31, 17, 12), (41, 23, 15), (52, 30, 19)]
BRASS = [(96, 68, 20), (152, 114, 30), (204, 164, 48), (238, 204, 84), (255, 236, 150)]
GLASS = [(14, 28, 18), (24, 46, 28), (38, 68, 40), (58, 94, 56), (96, 134, 84)]
# o fundo da almofada: um tom abaixo do corpo, para a moldura e a almofada saltarem
RECESS = [(22, 10, 7), (34, 16, 10), (47, 22, 14), (62, 30, 19), (78, 40, 25)]
PEWTER = [(48, 48, 52), (76, 76, 82), (106, 106, 112), (140, 140, 144), (180, 180, 180)]
CLOTH = [(92, 82, 66), (126, 114, 92), (158, 146, 120), (186, 174, 148), (208, 198, 174)]

# profundidades da frente (w, px a partir da borda do bloco)
W_RAIL, W_POST, W_PLINTH, W_FRAME, W_FIELD, W_BODY = 0.5, 1.5, 2.0, 2.5, 3.0, 3.5
W_BACK = 5.0          # fundo da prateleira do taverneiro
END = 7.0             # onde acaba o corpo numa ponta livre
STILE_END, STILE_JOIN = 1.5, 1.0     # montante junto à pilastra e na emenda (1 + 1 = 2 px entre blocos)


def _box(m, name, side, u0, u1, y0, y1, w0, w1, paint):
    """Caixa num lado do bloco: north/south correm em x, west/east em z; w cresce para dentro."""
    if side == "north":
        lo, hi = (u0, y0, -8 + w0), (u1, y1, -8 + w1)
    elif side == "south":
        lo, hi = (u0, y0, 8 - w1), (u1, y1, 8 - w0)
    elif side == "west":
        lo, hi = (-8 + w0, y0, u0), (-8 + w1, y1, u1)
    else:
        lo, hi = (8 - w1, y0, u0), (8 - w0, y1, u1)
    return m.box("root", name, lo, hi, paint)


def _along(side):
    return "x" if side in ("north", "south") else "z"


def _wood(ramp, axis, wear=0.2, contrast=0.28):
    return P.wood(ramp, axis, wear=wear, contrast=contrast)


def _front(m, tag, side, u0, u1, s0, s1):
    """A frente do freguês de u0 a u1: rodapé, almofada em moldura e friso sob o tampo. s0 e s1: largura do
    montante em cada ponta."""
    h = _along(side)
    rail, stile = _wood(FRAME, h), _wood(FRAME, "y")
    _box(m, f"{tag}_plinth", side, u0, u1, 0.0, 2.0, W_PLINTH, W_BODY, _wood(BODY, h, wear=0.45))
    _box(m, f"{tag}_stile_a", side, u0, u0 + s0, 2.0, 13.0, W_FRAME, W_BODY, stile)
    _box(m, f"{tag}_stile_b", side, u1 - s1, u1, 2.0, 13.0, W_FRAME, W_BODY, stile)
    a, b = u0 + s0, u1 - s1
    _box(m, f"{tag}_rail_lo", side, a, b, 2.0, 3.5, W_FRAME, W_BODY, rail)
    _box(m, f"{tag}_rail_hi", side, a, b, 11.5, 13.0, W_FRAME, W_BODY, rail)
    # filete da moldura: sombra em cima, luz embaixo (o que faz o rebaixo ler de longe)
    _box(m, f"{tag}_bead_hi", side, a, b, 11.0, 11.5, W_FIELD, W_BODY, _wood(DARK, h, wear=0.0))
    _box(m, f"{tag}_bead_lo", side, a, b, 3.5, 4.0, W_FIELD, W_BODY, _wood(FRAME, h, wear=0.0, contrast=0.15))
    # almofada saliente no meio do rebaixo
    if b - a > 4.0:
        _box(m, f"{tag}_field_edge", side, a + 1.5, b - 1.5, 9.5, 10.0, W_FIELD, W_BODY, _wood(EDGE, h, wear=0.0, contrast=0.12))
        _box(m, f"{tag}_field", side, a + 1.5, b - 1.5, 5.0, 9.5, W_FIELD, W_BODY,
             _wood(FRAME, "y", wear=0.1, contrast=0.2))
    # friso escuro sob o tampo
    _box(m, f"{tag}_mold", side, u0, u1, 13.0, 14.0, W_POST, W_BODY, _wood(BODY, h, wear=0.15))


def _pilaster(m, tag, side, u0, u1):
    """Pilastra de ponta: pé, fuste com um florão e capitel."""
    wd = _wood(FRAME, "y", wear=0.3)
    _box(m, f"{tag}_foot", side, u0, u1, 0.0, 2.5, W_POST, W_BODY, _wood(BODY, "y", wear=0.5))
    _box(m, f"{tag}_shaft", side, u0, u1, 2.5, 11.5, W_PLINTH, W_BODY, wd)
    um = (u0 + u1) / 2                               # florão: um quadrado em relevo, com luz em cima
    _box(m, f"{tag}_rose", side, um - 1.0, um + 1.0, 8.0, 9.5, W_POST, W_PLINTH, _wood(FRAME, "x", wear=0.0))
    _box(m, f"{tag}_rose_hi", side, um - 1.0, um + 1.0, 9.5, 10.0, W_POST, W_PLINTH, _wood(EDGE, "x", wear=0.0))
    _box(m, f"{tag}_cap", side, u0, u1, 11.5, 14.0, W_POST, W_BODY, wd)


def _rail(m, tag, side, u0, u1):
    _box(m, tag, side, u0, u1, 3.0, 4.0, W_RAIL, W_POST, P.iron(BRASS, _along(side), marks=0.1))


def _bracket(m, tag, side, u, w_to):
    """Suporte da barra de latão: sai do que estiver atrás (w_to) até a barra."""
    _box(m, tag, side, u - 0.5, u + 0.5, 3.0, 4.0, W_POST, w_to, P.iron(BRASS, "z", marks=0.2))


def _shelves(m, tag, side, u0, u1, s0, s1, stuff=0):
    """O lado do taverneiro: prateleira aberta, na sombra. stuff: o arranjo (0 caneca e pano, 1 garrafas, 2 pilha
    de pratos), sorteado por posição no jogo."""
    h = _along(side)
    wd, up = _wood(BODY, h), _wood(BODY, "y")
    _box(m, f"{tag}_upr_a", side, u0, u0 + s0, 0.0, 14.0, 0.0, W_BACK, up)
    _box(m, f"{tag}_upr_b", side, u1 - s1, u1, 0.0, 14.0, 0.0, W_BACK, up)
    a, b = u0 + s0, u1 - s1
    _box(m, f"{tag}_base", side, a, b, 0.0, 1.5, 0.5, W_BACK, wd)
    _box(m, f"{tag}_shelf", side, a, b, 7.0, 8.0, 0.5, W_BACK, _wood(FRAME, h, wear=0.35))
    _box(m, f"{tag}_top", side, a, b, 12.5, 14.0, 0.5, W_BACK, wd)
    if stuff is None or b - a < 9:
        return
    pw = P.iron(PEWTER, "y", marks=0.3)
    cloth = _wood(CLOTH, h, wear=0.1, contrast=0.2)
    if stuff == 0:                                   # uma caneca de estanho em cima, um pano dobrado embaixo
        _box(m, f"{tag}_mug", side, a + 2.0, a + 4.5, 8.0, 11.0, 1.5, 4.0, pw)
        _box(m, f"{tag}_handle", side, a + 4.5, a + 5.5, 9.0, 10.5, 2.5, 3.0, pw)
        _box(m, f"{tag}_cloth", side, b - 5.0, b - 1.5, 1.5, 3.0, 1.0, 4.5, cloth)
    elif stuff == 1:                                 # duas garrafas verdes de alturas diferentes
        glass = P.iron(GLASS, "y", marks=0.1)
        for i, (u, hh) in enumerate(((a + 2.0, 2.5), (a + 5.0, 1.5))):
            _box(m, f"{tag}_bot{i}", side, u, u + 2.0, 1.5, 1.5 + hh + 0.5, 1.5, 3.5, glass)
            _box(m, f"{tag}_neck{i}", side, u + 0.5, u + 1.5, 2.0 + hh, 3.5 + hh, 2.0, 3.0, glass)
    else:                                            # pilha de pratos de madeira em cima
        plate = _wood(CLOTH, h, wear=0.0, contrast=0.1)
        for i in range(3):
            in_ = 0.5 * (i % 2)
            _box(m, f"{tag}_plate{i}", side, b - 7.0 + in_, b - 2.0 - in_, 8.0 + i, 9.0 + i, 1.0 + in_, 4.5, plate)


def _carcass(m, tag, x0, x1, z0, z1):
    """O miolo (o que se vê no fundo da almofada e da prateleira, este mais escuro)."""
    back = _wood(DARK, "x", wear=0.0)
    side = _wood(RECESS, "y", wear=0.1, contrast=0.2)

    def paint(c):
        return back(c) if c["n"][2] > 0.9 else side(c)
    paint._face = True
    m.box("root", tag, (x0, 0.0, z0), (x1, 14.0, z1), paint)


def _top(m, tag, x0, x1, z0, z1, axis="x"):
    m.box("root", tag, (x0, 14.0, z0), (x1, 16.0, z1), _wood(TOP, axis, wear=0.12, contrast=0.16))


def _lip(m, tag, x0, x1, z0, z1, axis="x"):
    """Borda polida do tampo, do lado do freguês: a linha clara que corre a fileira inteira."""
    under = _wood(FRAME, axis, wear=0.0)
    shine = _wood(EDGE, axis, wear=0.35, contrast=0.2)

    def paint(c):
        return shine(c) if c["n"][1] > -0.5 else under(c)
    paint._face = True
    m.box("root", tag, (x0, 14.0, z0), (x1, 16.0, z1), paint)


def _end_side(m, side, tag):
    """A face de fora de uma ponta livre: moldura simples atrás da pilastra. O corpo acaba 1 px para dentro."""
    wd, up = _wood(FRAME, "z"), _wood(FRAME, "y")
    _box(m, f"{tag}_plinth", side, -4.5, 3.0, 0.0, 2.0, 0.0, 1.0, _wood(BODY, "z", wear=0.45))
    _box(m, f"{tag}_lo", side, -3.0, 1.5, 2.0, 3.5, 0.5, 1.0, wd)
    _box(m, f"{tag}_hi", side, -3.0, 1.5, 11.5, 13.0, 0.5, 1.0, wd)
    _box(m, f"{tag}_a", side, -4.5, -3.0, 2.0, 13.0, 0.5, 1.0, up)
    _box(m, f"{tag}_b", side, 1.5, 3.0, 2.0, 13.0, 0.5, 1.0, up)


def _row(m, left, right, v):
    x0 = -END if left else -8.0
    x1 = END if right else 8.0
    _carcass(m, "body", x0, x1, -8 + W_BODY, 8 - W_BACK)
    fa = -4.0 if left else -8.0                      # a pilastra ocupa de -END a -4
    fb = 4.0 if right else 8.0
    _front(m, "front", "north", fa, fb, STILE_END if left else STILE_JOIN, STILE_END if right else STILE_JOIN)
    if left:
        _pilaster(m, "pil_l", "north", -END, -4.0)
        _end_side(m, "west", "end_l")
    if right:
        _pilaster(m, "pil_r", "north", 4.0, END)
        _end_side(m, "east", "end_r")
    _shelves(m, "back", "south", x0, x1, STILE_END if left else 0.5, STILE_END if right else 0.5,
             stuff=v)
    _rail(m, "rail", "north", x0, x1)
    # um suporte por bloco, no montante da esquerda (nunca no meio da almofada)
    if left:
        _bracket(m, "br_l", "north", -5.5, W_PLINTH)
    else:
        _bracket(m, "br_l", "north", -7.5, W_FRAME)
    if right:
        _bracket(m, "br_r", "north", 5.5, W_PLINTH)
    _top(m, "top", -8.0, 8.0, -6.5, 8.0)
    _lip(m, "lip", -8.0, 8.0, -8.0, -6.5)


def _corner_out(m):
    q = -8 + W_BODY                                  # -4.5: o plano do miolo nas duas frentes
    _carcass(m, "body", q, 8.0, q, 8.0)
    post = _wood(FRAME, "y", wear=0.35)
    foot = _wood(BODY, "y", wear=0.5)
    # a quina: um pilar quadrado onde as duas frentes se encontram
    m.box("root", "quoin_foot", (-6.5, 0.0, -6.5), (-3.0, 2.5, q), foot)
    m.box("root", "quoin_foot_w", (-6.5, 0.0, q), (q, 2.5, -3.0), foot)
    m.box("root", "quoin", (-6.0, 2.5, -6.0), (-3.0, 11.5, q), post)
    m.box("root", "quoin_w", (-6.0, 2.5, q), (q, 11.5, -3.0), post)
    m.box("root", "quoin_cap", (-6.5, 11.5, -6.5), (-3.0, 14.0, q), post)
    m.box("root", "quoin_cap_w", (-6.5, 11.5, q), (q, 14.0, -3.0), post)
    for side in ("north", "west"):
        _front(m, f"front_{side}", side, -3.0, 8.0, STILE_END, STILE_JOIN)
        _bracket(m, f"br_{side}", side, -4.5, W_PLINTH)
    _rail(m, "rail_n", "north", -7.5, 8.0)
    m.box("root", "rail_w", (-7.5, 3.0, -6.5), (-6.5, 4.0, 8.0), P.iron(BRASS, "z", marks=0.25))
    _top(m, "top", -6.5, 8.0, -6.5, 8.0)
    _lip(m, "lip_n", -8.0, 8.0, -8.0, -6.5)
    _lip(m, "lip_w", -8.0, -6.5, -6.5, 8.0, "z")


def _corner_in(m, v):
    n = 8 - W_BODY                                   # 4.5: o plano do miolo no vão do freguês
    b = 8 - W_BACK                                   # 3: onde começam as prateleiras de trás
    _carcass(m, "body", -b, n, -8.0, b)
    _carcass(m, "body_e", n, 8.0, -n, b)
    # o encontro das duas frentes: um filete de canto em pé e o rodapé
    m.box("root", "nook", (n, 2.0, -5.5), (5.5, 13.0, -n), _wood(FRAME, "y", wear=0.3))
    m.box("root", "nook_foot", (n, 0.0, -6.0), (6.0, 2.0, -n), _wood(BODY, "y", wear=0.5))
    m.box("root", "nook_mold", (n, 13.0, -6.5), (6.5, 14.0, -n), _wood(BODY, "y", wear=0.15))
    # fundo do taverneiro nas duas faces de fora, com o canto cheio no meio
    _shelves(m, "back_s", "south", -b, 8.0, 0.5, 0.5, stuff=v)
    _shelves(m, "back_w", "west", -8.0, b, 0.5, 0.5, stuff=None)
    m.box("root", "back_corner", (-8.0, 0.0, b), (-b, 14.0, 8.0), _wood(BODY, "y"))
    # a barra de latão dá a quina por dentro
    brass = P.iron(BRASS, "x", marks=0.25)
    m.box("root", "rail_e", (6.5, 3.0, -7.5), (8.0, 4.0, -6.5), brass)
    m.box("root", "rail_n", (6.5, 3.0, -8.0), (7.5, 4.0, -7.5), brass)
    m.box("root", "rail_br", (n, 3.0, -6.5), (7.0, 4.0, -6.0), brass)
    # tampo: o miolo e a borda, que aqui é só o canto do vão
    _top(m, "top", -8.0, 6.5, -8.0, 8.0)
    _top(m, "top_e", 6.5, 8.0, -6.5, 8.0)
    _lip(m, "lip", 6.5, 8.0, -8.0, -6.5)


def model(m, part, variant=0):
    if part == "corner_out":                         # as duas faces são de freguês: nada varia
        _corner_out(m)
    elif part == "corner_in":
        _corner_in(m, variant)
    else:
        _row(m, part in ("single", "left"), part in ("single", "right"), variant)
