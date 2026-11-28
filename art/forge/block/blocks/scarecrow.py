"""Espantalho (`scarecrow`, ficha art/forge/fichas/item_scarecrow.md), segunda versão: neutro, gasto, mais detalhado.

Cruz de madeira vestida com camisa velha rasgada, cabeça de saco de aniagem com olhos de pano preto e boca de
pontos retos, chapéu de palha surrado com a aba caída; palha seca sai das mangas, da barra e do rasgo do peito.
Sem sorriso, sem cor viva: o campo conta que o espantalho está ali há muitas colheitas.

`shape` de 2 blocos de altura (elementos de 0 a 32 px). Três desenhos sorteados por posição:
    v0  camisa cinza-azulada desbotada
    v1  camisa de vinho apagado, aba do chapéu torta, palha mais comprida
    v2  como v0, com um corvo pousado no ombro

Referencial (parts.py): px, origem no centro do chão, frente = norte (-Z). Regra do motor: nenhuma face coplanar
sobreposta, então caixas que se sobrepõem têm medidas diferentes nas faces de mesmo sentido.
"""
from forge.block import parts as P
from forge.elements import surface

META = dict(name="Espantalho", name_en="Scarecrow", kind="shape", faces=["floor"], k=2, sound="wood",
            collision=False, outline="bounds", variants=3, weights=[3, 2, 2], backdrop="floor",
            desc="Espantalho de cruz com camisa velha e chapéu de palha, para vigiar a plantação.")

SHIRT_BLUE = [(34, 40, 50), (56, 66, 80), (82, 94, 108), (110, 122, 134), (140, 150, 160)]
SHIRT_WINE = [(52, 28, 28), (80, 44, 40), (106, 62, 54), (130, 84, 72), (154, 108, 92)]
PATCH = [(70, 58, 44), (100, 84, 62), (130, 112, 84), (160, 140, 106), (188, 168, 130)]
SACK = [(80, 66, 48), (112, 96, 70), (142, 124, 92), (170, 150, 114), (196, 176, 138)]
STRAW = [(78, 62, 36), (112, 92, 52), (144, 120, 72), (172, 148, 94), (198, 174, 120)]
HAT = [(66, 56, 40), (94, 82, 58), (122, 108, 78), (150, 136, 100), (176, 162, 124)]
HATBAND = [(30, 22, 20), (48, 36, 30), (68, 52, 42), (90, 70, 56), (114, 92, 74)]
ROPE = [(62, 48, 32), (92, 72, 48), (124, 100, 68), (154, 128, 90), (182, 156, 114)]
STONE = [(66, 64, 60), (92, 90, 82), (120, 116, 106), (146, 142, 128), (172, 168, 152)]
CROW = [(12, 14, 20), (22, 26, 38), (38, 44, 62), (60, 70, 92), (96, 108, 132)]
CLOTH_BLACK = [(10, 8, 8), (20, 16, 16), (32, 26, 24), (46, 38, 34), (64, 54, 48)]
BEAK = [(40, 36, 32), (66, 60, 52), (92, 84, 72), (120, 110, 94), (150, 138, 118)]


def straw(axis, ramp=STRAW):
    return P.wood(ramp, axis, wear=0.0, contrast=0.38)


def pole(m):
    wood = P.wood(P.WOOD_DARK, "y", wear=0.55, contrast=0.32)
    m.box("root", "pole", (-1, 0, -1), (1, 27, 1), wood)
    bar = P.wood(P.WOOD_DARK, "x", wear=0.55, contrast=0.32)
    m.box("root", "bar", (-12.5, 18, -1.5), (12.5, 20, 1.5), bar)
    stone = P.wood(STONE, "x", wear=0.3, contrast=0.3)
    m.box("root", "stone_a", (-3.5, 0, -2.5), (-1.5, 1.5, 0), stone)
    m.box("root", "stone_b", (1, 0, 0.5), (3.5, 2, 3), stone)
    m.box("root", "stone_c", (1.5, 0, -3), (3, 1, -1.5), stone)
    # mato seco enrolado no pé do poste
    for i, (x, z, h) in enumerate([(-1.5, 1, 3.5), (-1, -2, 2.5), (1.5, -1.5, 4), (0.5, 2, 3)]):
        m.box("root", f"weed{i}", (x, 0, z), (x + 0.5, h, z + 0.5), straw("y", HAT))


def clothes(m, shirt, variant):
    g = 1.0 if variant == 1 else 0.0
    cloth = surface("cloth", shirt, folds=2.0)
    dark = [tuple(int(c * 0.78) for c in col) for col in shirt]
    cloth_d = surface("cloth", dark, folds=1.2)
    patch = surface("cloth", PATCH, folds=1.5)
    rope = P.wood(ROPE, "x", wear=0.0, contrast=0.3)
    thread = P.wood(CLOTH_BLACK, "y", wear=0.0)
    m.box("root", "torso", (-3.5, 9.5, -2.5), (3.5, 20.5, 2.5), cloth)
    m.box("root", "shoulders", (-3, 20.5, -2), (3, 22.5, 2), cloth)
    m.box("root", "sleeve_r", (3, 17.5, -2), (8.5, 21.5, 2), cloth)
    m.box("root", "sleeve_r2", (8.5, 17, -2), (11, 21, 2), cloth_d)         # o braço cai um pouco
    m.box("root", "sleeve_l", (-8.5, 17.5, -2), (-3, 21.5, 2), cloth)
    m.box("root", "sleeve_l2", (-11, 17, -2), (-8.5, 21, 2), cloth_d)
    # amarras de corda nos punhos e no cinto
    m.box("root", "lash_r", (11, 17.5, -2), (11.5, 20.5, 2), rope)
    m.box("root", "lash_l", (-11.5, 17.5, -2), (-11, 20.5, 2), rope)
    m.box("root", "belt", (-4, 11.5, -3), (4, 12.5, 3), rope)
    m.box("root", "belt_end", (2, 8.5, -3.5), (3, 11.5, -3), rope)
    m.box("root", "belt_knot", (1.5, 11.5, -3.5), (3.5, 12.5, -3), rope)
    # remendos com pontos nos cantos, e um rasgo do peito com palha saindo
    m.box("root", "patch_torso", (-2.5, 14, -3), (-0.5, 17, -2.5), patch)
    for i, (x, y) in enumerate([(-2.5, 14), (-1, 14), (-2.5, 16.5), (-1, 16.5)]):
        m.box("root", f"stitch{i}", (x, y, -3.5), (x + 0.5, y + 0.5, -3), thread)
    m.box("root", "tear", (1, 14.5, -3), (2.5, 16.5, -2.5), straw("y"))
    m.box("root", "patch_sleeve", (5, 18, -2.5), (7, 20.5, -2), patch)
    m.box("root", "patch_back", (-2, 13, 2.5), (1, 16.5, 3), patch)
    # barra esfiapada: tiras de pano, frente e costas, de comprimentos desencontrados
    front = [(-3.5, -2, 3), (-1.5, 0, 5), (0.5, 1.5, 2.5), (2, 3.5, 4)]
    back = [(-3.5, -1.5, 4), (-1, 0.5, 2.5), (1, 2, 5), (2.5, 3.5, 3)]
    for i, (x0, x1, L) in enumerate(front):
        m.box("root", f"strip_f{i}", (x0, 9.5 - L - g, -3), (x1, 10.5, -2.5), cloth_d)
    for i, (x0, x1, L) in enumerate(back):
        m.box("root", f"strip_b{i}", (x0, 9.5 - L - g, 2.5), (x1, 10.5, 3), cloth_d)
    m.box("root", "hem1", (-2.5, 5.5 - g, -1.5), (-0.5, 9.5, 1.5), straw("y"))
    m.box("root", "hem2", (0, 6 - g, -1.5), (2, 9.5, 1.5), straw("y"))
    # palha seca saindo dos punhos (feixes finos e desencontrados)
    m.box("root", "hand_r1", (11.5, 16.5, -1), (15 + g, 19.5, 0.5), straw("x"))
    m.box("root", "hand_r2", (11.5, 20.5, -0.5), (14 + g, 22, 1), straw("x"))
    m.box("root", "hand_r3", (12, 18.5, 0.5), (14.5 + g, 21, 2.5), straw("x"))
    m.box("root", "hand_r4", (12, 15, 0), (13, 17, 1), straw("y"))
    m.box("root", "hand_l1", (-15 - g, 17, -0.5), (-11.5, 19.5, 1), straw("x"))
    m.box("root", "hand_l2", (-13.5 - g, 20.5, -1), (-11.5, 22, 0.5), straw("x"))
    m.box("root", "hand_l3", (-14 - g, 18.5, 1.5), (-11.5, 20.5, 3), straw("x"))
    m.box("root", "hand_l4", (-13, 15.5, -1), (-12, 17.5, 0.5), straw("y"))
    # palha espiando pela gola
    m.box("root", "neck_r", (2.5, 22.5, -1), (4, 24, 0.5), straw("y"))
    m.box("root", "neck_l", (-4, 22.5, 0), (-2.5, 24.5, 1.5), straw("y"))


def head(m):
    sack = P.wood(SACK, "y", wear=0.12, contrast=0.24)
    sack_lo = P.wood([tuple(int(c * 0.88) for c in col) for col in SACK], "y", wear=0.2, contrast=0.24)
    rope = P.wood(ROPE, "x", wear=0.0, contrast=0.3)
    thread = P.wood(CLOTH_BLACK, "y", wear=0.0)
    cloth_eye = surface("cloth", CLOTH_BLACK, folds=1.0)
    m.box("root", "cinch", (-2, 22.5, -2), (2, 24, 2), rope)
    m.box("root", "chin", (-2.5, 24, -2.5), (2.5, 24.5, 2.5), sack_lo)
    m.box("root", "head", (-3, 24.5, -3), (3, 28.5, 3), sack)
    # rosto: olhos de pano preto desiguais, nariz de enchimento, boca de pontos retos
    m.box("root", "eye_l", (-2, 26.5, -3.5), (-0.5, 27.5, -3), cloth_eye)
    m.box("root", "eye_r", (0.5, 26, -3.5), (2, 27, -3), cloth_eye)
    m.box("root", "nose", (-0.5, 25.5, -3.5), (0.5, 26.5, -3), sack_lo)
    m.box("root", "mouth", (-2, 25, -3.5), (2, 25.5, -3), thread)
    for i, x in enumerate((-1.5, -0.5, 0.5, 1.5)):
        m.box("root", f"mouth_s{i}", (x, 24.5, -4), (x + 0.5, 26, -3.5), thread)
    m.box("root", "seam", (3, 24.5, -2), (3.5, 28.5, -1.5), thread)          # costura do saco na lateral
    m.box("root", "ear_tie", (-3.5, 26, -0.5), (-3, 27.5, 0.5), rope)         # fio que prende o saco


def hat(m, variant):
    brim = straw("x", HAT)
    crown = straw("y", HAT)
    band = P.wood(HATBAND, "x", wear=0.0, contrast=0.2)
    m.box("root", "brim_c", (-5, 28, -7), (5, 29, 7), brim)
    if variant == 1:        # aba torta: um lado desce mais, o outro sobe
        m.box("root", "brim_r", (5, 27, -5), (7, 28, 5), brim)
        m.box("root", "brim_l", (-7, 28.5, -3), (-5, 29.5, 5), brim)
    else:
        m.box("root", "brim_r", (5, 27.5, -5), (7, 28.5, 5), brim)
        m.box("root", "brim_l", (-7, 27.5, -3), (-5, 28.5, 5), brim)
    m.box("root", "brim_f", (-3, 27.5, -8), (2, 28.5, -7), brim)          # a frente da aba cai
    m.box("root", "crown_r", (0, 29, -3.5), (3.5, 32, 3.5), crown)
    m.box("root", "crown_l", (-3.5, 29, -3.5), (0, 31, 3.5), crown)       # a copa amassada de um lado
    m.box("root", "hatband", (-4, 29.5, -4), (4, 30.5, 4), band)
    for i, (a, b) in enumerate([((7, 28, -1), (8.5, 28.5, -0.5)), ((-8.5, 28.5 if variant == 1 else 27.5, 1), (-7, 29 if variant == 1 else 28, 1.5)),
                                ((1, 28, 7), (1.5, 28.5, 8.5)), ((-1, 28, -9), (-0.5, 28.5, -8))]):
        m.box("root", f"frayed{i}", a, b, straw("x", HAT))


def crow(m):
    body = P.wood(CROW, "z", wear=0.0, contrast=0.28)
    wing = P.wood(CROW, "z", wear=0.2, contrast=0.4)
    m.box("root", "crow_body", (5.5, 21.5, -2), (9, 24.5, 2), body)
    m.box("root", "crow_wing_o", (9, 21.5, -1.5), (9.5, 24, 1.5), wing)
    m.box("root", "crow_wing_i", (5, 22, -1), (5.5, 24, 1.5), wing)
    m.box("root", "crow_tail", (6.5, 22, 2), (8, 23, 5.5), wing)
    m.box("root", "crow_head", (6, 24.5, -3), (8.5, 27, -0.5), body)
    m.box("root", "crow_beak", (7, 25.5, -4.5), (8, 26, -3), P.wood(BEAK, "z", wear=0.0))
    m.box("root", "crow_eye", (8.5, 26, -2), (9, 26.5, -1.5), P.wood(PATCH, "y", wear=0.0))


def model(m, face, variant):
    pole(m)
    clothes(m, SHIRT_WINE if variant == 1 else SHIRT_BLUE, variant)
    head(m)
    hat(m, variant)
    if variant == 2:
        crow(m)
