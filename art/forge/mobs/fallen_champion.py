"""Campeão Caído (`fallen_champion`): boss do fechamento do Ato 1 (Campina).

Ficha: art/forge/fichas/fallen_champion.md (aprovada em 2026-12-04). Lore: docs/ATO_1.md §5.

ESTILO (pedido do usuário, 2026-12-04): o corpo é o do JOGADOR do Minecraft (cabeça 8x8x8, tronco 8x12x4, braços e
pernas 4x12x4, 32 px de altura), pintado em pixel de 1 px como uma skin, com o rosto PINTADO na cabeça. O detalhe a
mais que um NPC vem só de peças por cima, simples e em bloco: peitoral, ombreira esquerda, manopla, braçal, joelheiras,
botas, cinto, capa, espada e bainha. Braços e pernas em dois trechos (cotovelo e joelho) para animar, sem mudar a
silhueta do jogador. A primeira versão (rosto em meio pixel, 48 px) foi recusada: não parecia Minecraft.

A SOMBRA (fase 2 em diante): o herói da estátua da catedral, um humanoide grande do mesmo estilo em bloco, sem pernas
(some em farrapos a ~1 bloco do chão), elmo de torneio com crista, ombros de placa, mãos abertas e sem espada; a lâmina
de fumaça (`shade_blade`) só aparece no Eco da Sombra. Ossos `shade_*` no mesmo modelo, presos ao peito; no jogo são
desenhados translúcidos (camada nova, Java) e escondidos na fase 1.

Convenções: +Y para cima, o mob olha para −Z, +X é a direita. Chão em y=0.
"""
import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, smoothstep, cell_rand, worley3,
                        ramp_color, mix, shade, lab_of, to_rgb)

MOB_NAME = "Campeão Caído"


def mirror_x(frm, to):
    return (-to[0], frm[1], frm[2]), (-frm[0], to[1], to[2])


def both(B, bone_r, name, frm, to, mat, **kw):
    """Caixa no osso da direita (*_r) e a espelhada no da esquerda (*_l)."""
    B(bone_r, f"{bone_r}:{name}", frm, to, mat, **kw)
    f, t = mirror_x(frm, to)
    kw2 = dict(kw)
    if kw2.get("pivot"):
        p = kw2["pivot"]
        kw2["pivot"] = (-p[0], p[1], p[2])
    if "rot" in kw2:
        r = kw2["rot"]
        kw2["rot"] = (r[0], -r[1], -r[2])
    bl = bone_r[:-2] + "_l"
    B(bl, f"{bl}:{name}", f, t, mat, **kw2)


# =================================================================================== geometria: o homem
def geometry(m):
    B = m.box
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 12, 0))                 # quadril: o tronco gira e inclina daqui
    m.bone("chest", "body", (0, 18, 0))                # meio do tronco (curvar, respirar)
    m.bone("head", "chest", (0, 24, 0))
    B("body", "body:hips", (-4, 12, -2), (4, 18, 2), "body_low")
    B("chest", "chest:torso", (-4, 18, -2), (4, 24, 2), "body_up")
    B("head", "head:head", (-4, 24, -4), (4, 32, 4), "face")
    # cabelo: camada de fora (como o "chapéu" da skin), só em cima, atrás e dos lados; rabo curto preso na nuca
    B("head", "head:hair", (-4, 26, -4), (4, 32, 4), "hair", inflate=0.25)
    B("head", "head:tail", (-1, 25, 4.25), (1, 28, 5.25), "hair_solid")

    # braços em dois trechos
    for sg, s in ((1, "r"), (-1, "l")):
        m.bone(f"arm_{s}", "chest", (5 * sg, 22, 0), (0, 0, 4 * sg))
        m.bone(f"forearm_{s}", f"arm_{s}", (5 * sg, 16, 0), (10, 0, 0))
    both(B, "arm_r", "upper", (4, 16, -2), (8, 24, 2), "arm_up")
    both(B, "forearm_r", "lower", (4, 10, -2), (8, 16, 2), "arm_low")
    # pernas em dois trechos e a sola
    for sg, s in ((1, "r"), (-1, "l")):
        m.bone(f"thigh_{s}", "body", (2 * sg, 12, 0))
        m.bone(f"shin_{s}", f"thigh_{s}", (2 * sg, 6, 0))
        m.bone(f"foot_{s}", f"shin_{s}", (2 * sg, 1, 0))
    both(B, "thigh_r", "thigh", (0, 6, -2), (4, 12, 2), "leg_up")
    both(B, "shin_r", "shin", (0, 1, -2), (4, 6, 2), "boot")
    both(B, "foot_r", "foot", (0, 0, -2.5), (4, 1, 2), "sole")

    armor(m, B)
    sword(m, B)
    scabbard(m, B)
    cape(m, B)
    shadow(m, B)


def armor(m, B):
    # peitoral curto por cima do gibão: placa da frente e laterais, borda de cima
    B("chest", "chest:plate", (-4.5, 17.5, -2.5), (4.5, 23.0, 0.5), "plate")
    B("chest", "chest:plate_rim", (-4.5, 22.5, -3.0), (4.5, 23.5, -2.5), "plate")
    # cinto com fivela e uma bolsa no lado direito
    B("body", "body:belt", (-4.5, 15.5, -2.5), (4.5, 17.0, 2.5), "belt")
    B("body", "body:pouch", (4.0, 13.0, -1.0), (5.0, 15.5, 1.5), "leather")
    # ombreira só na esquerda (o lado da guarda): duas lâminas
    B("arm_l", "arm_l:pauldron", (-9.0, 20.5, -2.5), (-3.5, 24.5, 2.5), "plate", pivot=(-5, 22, 0), rot=(0, 0, 8))
    B("arm_l", "arm_l:lame", (-9.0, 18.5, -2.5), (-4.0, 20.5, 2.5), "plate", pivot=(-5, 22, 0), rot=(0, 0, 4))
    # manopla na esquerda, braçal de couro na direita
    B("forearm_l", "forearm_l:gauntlet", (-8.5, 10.0, -2.5), (-3.5, 14.0, 2.5), "plate")
    B("forearm_r", "forearm_r:bracer", (3.5, 11.0, -2.5), (8.5, 15.0, 2.5), "leather")
    # joelheiras e cano das botas
    both(B, "shin_r", "knee", (0.5, 5.0, -2.5), (3.5, 7.0, -2.0), "plate")
    both(B, "foot_r", "toe", (0, 0, -3.5), (4, 1.5, -2.0), "sole")


SWORD_X = 6.0


def sword(m, B):
    """Espada de mão e meia na mão direita, apontada para baixo e para a frente. Montada ao longo de −Y a partir
    do punho; a lâmina tem a largura em Z (o fio aponta para a frente), a guarda cruza em X."""
    x = SWORD_X
    m.bone("sword", "forearm_r", (x, 11.0, 0), (50, 0, 10))
    B("sword", "sword:pommel", (x - 0.75, 15.0, -0.75), (x + 0.75, 16.5, 0.75), "steel")
    B("sword", "sword:grip", (x - 0.5, 10.0, -0.5), (x + 0.5, 15.0, 0.5), "grip")
    B("sword", "sword:guard", (x - 3.0, 9.0, -0.5), (x + 3.0, 10.0, 0.5), "steel")
    B("sword", "sword:blade", (x - 0.5, -4.0, -1.0), (x + 0.5, 9.0, 1.0), "blade")
    B("sword", "sword:tip", (x - 0.5, -6.0, -0.5), (x + 0.5, -4.0, 0.5), "blade")
    # fita azul amarrada no punho, uma ponta pendendo
    B("sword", "sword:ribbon_knot", (x - 0.75, 10.0, -0.75), (x + 0.75, 11.0, 0.75), "ribbon")
    m.bone("ribbon", "sword", (x + 0.75, 10.5, 0))
    m.card("ribbon", "ribbon:tail", (x + 0.75, 6.5, -0.5), (x + 0.75, 10.5, 0.5), "ribbon_card")
    m.hang("ribbon")


def scabbard(m, B):
    m.bone("scabbard", "body", (-4.75, 15.0, 0), (-30, 0, -8))
    B("scabbard", "scabbard:locket", (-5.5, 12.5, -1.25), (-4.0, 15.5, 1.25), "steel")
    B("scabbard", "scabbard:body", (-5.25, 0.0, -1.0), (-4.25, 12.5, 1.0), "scabbard")
    B("scabbard", "scabbard:chape", (-5.25, -1.0, -0.5), (-4.25, 0.0, 0.5), "steel")


CAPE_Y = [24.0, 17.5, 11.0, 4.5]
CAPE_Z = 2.5


def cape(m, B):
    """Capa vinho da casa: presa no ombro esquerdo (manto e broche), larga, rasgada na barra (em tiras de 1 px)."""
    par = "chest"
    for i in range(3):
        y0, y1 = CAPE_Y[i], CAPE_Y[i + 1]
        b = m.bone(f"cape_{i + 1}", par, (0, y0, CAPE_Z), (-5 if i == 0 else -2, 0, 0))
        m.card(b, f"{b}:center", (-5, y1, CAPE_Z), (5, y0, CAPE_Z), "cape")
        for sg, s in ((1, "r"), (-1, "l")):
            f, t = (5, y1, CAPE_Z), (7, y0, CAPE_Z)
            if sg < 0:
                f, t = mirror_x(f, t)
            m.card(b, f"{b}:wing_{s}", f, t, "cape", pivot=(5 * sg, y0, CAPE_Z), rot=(0, 50 * sg, 0))
        par = b
    B("chest", "chest:mantle", (-8.5, 23.5, -2.5), (-1.0, 25.0, 3.0), "cape_solid")
    B("chest", "chest:mantle_r", (1.0, 23.5, 0.5), (5.5, 24.5, 3.0), "cape_solid")
    B("chest", "chest:brooch", (-3.0, 21.5, -3.5), (-1.5, 23.0, -3.0), "brass")


# =================================================================================== geometria: a sombra
# O herói da estátua da catedral, em bloco como ele mas com mais peças (meio pixel): armadura em camadas, elmo de
# torneio, a espada da estátua na mão direita (ponta para baixo), mão esquerda aberta. Some em farrapos a ~1 bloco do
# chão; ombros a ~3 blocos, crista a ~3,7.
SZ = 6.0              # centro da sombra em z (atrás dele)


def shadow(m, B0):
    def B(bone, name, frm, to, mat, **kw):
        # meio pixel: arredonda o tamanho a partir de 'frm'
        to = tuple(f + max(0.5, round((t - f) * 2) / 2) for f, t in zip(frm, to))
        return B0(bone, name, frm, to, mat, **kw)
    z = SZ
    m.bone("shade_root", "root", (0, 22, 3))       # na raiz: não tomba com o peito dele
    # curvada para a frente e torta: o herói esvaziado, com alguma coisa dentro puxando os fios
    m.bone("shade_body", "shade_root", (0, 30, z), (-8, 0, -3))
    sb = "shade_body"
    # peito: o peitoral da estátua, PARTIDO (rachaduras acesas na pintura); costas
    B(sb, f"{sb}:chest", (-7, 38, z - 3), (7, 46, z + 3), "shade_plate")
    B(sb, f"{sb}:breast", (-7.5, 39.5, z - 3.5), (7.5, 45.5, z - 3), "shade_engraved")
    B(sb, f"{sb}:keel", (-1, 40, z - 4), (1, 45, z - 3.5), "shade_plate")
    B(sb, f"{sb}:back", (-7, 38.5, z + 3), (7, 45.5, z + 3.5), "shade_plate")
    B(sb, f"{sb}:gorget_1", (-4.5, 45.5, z - 3.5), (4.5, 47, z + 3.5), "shade_plate")
    # onde ficava a cintura de placas: costelas e espinha à mostra, e o núcleo da entidade pulsando dentro
    B(sb, f"{sb}:spine", (-0.75, 28, z + 1), (0.75, 38.5, z + 2.5), "shade_bone")
    B(sb, f"{sb}:core", (-1.5, 32.5, z - 1.5), (1.5, 35.5, z + 1), "shade_core")
    B(sb, f"{sb}:sternum", (-0.5, 33, z - 3), (0.5, 38, z - 2.5), "shade_bone")
    for i, y in enumerate((37.0, 35.0, 33.0, 31.0)):
        w = 5.0 - 0.6 * i
        for sg, s_ in ((1, "r"), (-1, "l")):
            f, t = (0.5, y, z - 3), (w, y + 0.5, z - 2.5)
            if sg < 0:
                f, t = mirror_x(f, t)
            B(sb, f"{sb}:rib_{i + 1}_{s_}_f", f, t, "shade_bone", pivot=(0.5 * sg, y, z - 2.75), rot=(0, 0, -12 * sg))
            f, t = (w - 0.5, y - 0.5, z - 2.5), (w, y, z + 2)
            if sg < 0:
                f, t = mirror_x(f, t)
            B(sb, f"{sb}:rib_{i + 1}_{s_}_s", f, t, "shade_bone")
    B(sb, f"{sb}:waist", (-4, 25, z - 2), (4, 29, z + 2), "shade_cloth")
    # ombreiras em três lâminas, a esquerda caída (ombros desiguais)
    for sg, s_ in ((1, "r"), (-1, "l")):
        piv = (8 * sg, 46, z)
        drop = 0 if sg > 0 else -1.5
        for name, f, t, rz in (("pauldron", (6, 44 + drop, z - 3.5), (12.5, 48.5 + drop, z + 3.5), -12),
                               ("pauldron_rim", (6.5, 48.5 + drop, z - 2.5), (11, 49.5 + drop, z + 2.5), -12),
                               ("pauldron_l1", (6.5, 42 + drop, z - 3.25), (13, 44 + drop, z + 3.25), -8)):
            if sg < 0:
                f, t = mirror_x(f, t)
            B(sb, f"{sb}:{name}_{s_}", f, t, "shade_plate", pivot=piv, rot=(0, 0, rz * sg))
    # fiapos que sobem dos ombros
    for i, (x0, x1, y1, zz) in enumerate([(-12, -9, 57, z + 1), (9, 12, 56, z + 1)]):
        m.card(sb, f"{sb}:wisp_{i + 1}", (x0, 46, zz), (x1, y1, zz), "shade_wisp")

    # a capa da estátua, rasgada, em faixas articuladas que ondulam sem parar (laço no controlador de fase)
    cz = z + 3.75
    for name, x0, x1, ang in (("c", -9.0, 9.0, 0), ("l", -12.5, -9.0, -55), ("r", 9.0, 12.5, 55)):
        par, y = sb, 46.0
        segs = 5 if name == "c" else 4
        for i in range(segs):
            L = 6.5
            bn = m.bone(f"shade_cloak_{name}{i + 1}", par, ((x0 if name == "r" else x1) if name != "c" else 0, y, cz),
                        ((0, ang, 0) if i == 0 else (0, 0, 0)))
            m.card(bn, f"{bn}:card", (x0, y - L, cz), (x1, y, cz),
                   "shade_tatter" if i == segs - 1 else "shade_cloak")
            par, y = bn, y - L
    # farrapos da frente: três tiras articuladas
    for k, (x0, x1) in enumerate([(-6, -2), (-2, 2), (2, 6)]):
        par, y = sb, 28.0
        for i in range(3):
            L = 4.5
            bn = m.bone(f"shade_tatter_{k + 1}_{i + 1}", par, ((x0 + x1) / 2, y, z - 3.25))
            m.card(bn, f"{bn}:card", (x0, y - L, z - 3.25), (x1, y, z - 3.25),
                   "shade_tatter" if i == 2 else "shade_cloak")
            par, y = bn, y - L
    # tentáculos saindo das costas: a coisa que está dentro do herói
    for k, (x, y, dx) in enumerate([(3.0, 44.0, 0.7), (-3.0, 44.0, -0.7), (5.5, 40.0, 1.0), (-5.5, 40.0, -1.0)]):
        m.taper_chain(sb, f"shade_tendril_{k + 1}", (x, y, z + 3.5), (dx, 0.8, 0.9), 5, 1.5, 0.5,
                      bend=(12, 0, -8 if dx > 0 else 8), paint="shade_tendril", length=13 if k < 2 else 10)

    # elmo de torneio RACHADO: a fenda acesa do alto à viseira, com olhos a mais no fundo; a viseira de baixo
    # arrancada, mostrando a boca escura e a mandíbula de dentes longos; dois chifres rompendo dos lados
    sh = m.bone("shade_head", sb, (0, 47, z), (10, 8, 14))
    B(sh, f"{sh}:helm", (-3.5, 51, z - 3.5), (3.5, 56, z + 4), "shade_plate")
    B(sh, f"{sh}:helm_low", (-3.5, 47.5, z - 1), (3.5, 51, z + 4), "shade_plate")
    B(sh, f"{sh}:brow", (-3, 52, z - 4.5), (3, 54, z - 3.5), "shade_plate")
    B(sh, f"{sh}:visor", (-2.5, 51, z - 4.25), (2.5, 52, z - 3.75), "shade_visor")
    m.card(sh, f"{sh}:crack", (-1.5, 52, z - 4.55), (1.5, 56, z - 4.55), "shade_crack")
    B(sh, f"{sh}:bevor_stub", (-3.5, 48.5, z - 4.5), (-1.5, 51, z - 3), "shade_plate", pivot=(-2.5, 51, z - 3.5),
      rot=(0, 0, -18))
    B(sh, f"{sh}:mouth", (-2.5, 47.5, z - 3.5), (2.5, 51, z - 1), "shade_mouth")
    m.card(sh, f"{sh}:teeth_up", (-2.5, 48.5, z - 3.55), (2.5, 51, z - 3.55), "shade_teeth")
    jw = m.bone("shade_jaw", sh, (0, 50.5, z - 1))
    B(jw, f"{jw}:jaw", (-3, 45.5, z - 4), (3, 47.5, z + 0.5), "shade_bone")
    m.card(jw, f"{jw}:teeth_low", (-2.5, 47.5, z - 3.55), (2.5, 49.5, z - 3.55), "shade_teeth")
    for sg, s_ in ((1, "r"), (-1, "l")):
        f, t = (3.5, 49, z - 2.5), (4, 53, z + 1.5)
        if sg < 0:
            f, t = mirror_x(f, t)
        B(sh, f"{sh}:cheek_{s_}", f, t, "shade_plate")
        m.taper_chain(sh, f"shade_horn_{s_}", (3.2 * sg, 54.0, z), (sg, 0.5, 0.5), 4, 1.5, 0.5,
                      bend=(-22, 0, -14 * sg), paint="shade_bone", length=9)
    B(sh, f"{sh}:crest", (-0.5, 56, z - 1.5), (0.5, 58, z + 4), "shade_plate")
    # penacho rasgado em 4 segmentos (ossos): sai da crista para trás e ondula
    par, zz = sh, z + 3.5
    for i, (L, h) in enumerate([(2.5, 3.0), (2.5, 2.5), (2.5, 2.0), (2.5, 1.5)]):
        b = m.bone(f"shade_plume_{i + 1}", par, (0, 57.0, zz), (-18 if i == 0 else 8, 0, 0))
        m.card(b, f"{b}:card", (0, 57.0 - h / 2, zz), (0, 57.0 + h / 2, zz + L), "shade_plume")
        par, zz = b, zz + L

    # braços: braçal, cotoveleira com aba, avambraço, manopla; a direita fechada no punho da espada
    for sg, s in ((1, "r"), (-1, "l")):
        m.bone(f"shade_arm_{s}", sb, (10 * sg, 45, z), (0, 0, 6 * sg))
        m.bone(f"shade_forearm_{s}", f"shade_arm_{s}", (10 * sg, 35, z), (14 if sg > 0 else 8, 0, 0))
        m.bone(f"shade_hand_{s}", f"shade_forearm_{s}", (10 * sg, 25, z))
    both(B, "shade_arm_r", "arm", (8.5, 35, z - 1.75), (11.5, 45, z + 1.75), "shade_cloth")
    both(B, "shade_arm_r", "rerebrace", (8.25, 37, z - 2), (11.75, 42, z + 2), "shade_plate")
    both(B, "shade_forearm_r", "couter", (8, 33.5, z - 2.25), (12, 36.5, z + 1.5), "shade_plate")
    both(B, "shade_forearm_r", "couter_wing", (12, 33.5, z - 1), (12.5, 37, z + 1), "shade_plate")
    both(B, "shade_forearm_r", "forearm", (8.5, 25, z - 1.75), (11.5, 33.5, z + 1.75), "shade_cloth")
    both(B, "shade_forearm_r", "vambrace", (8.25, 27, z - 2), (11.75, 33, z + 2), "shade_plate")
    both(B, "shade_forearm_r", "cuff", (8, 25, z - 2.25), (12, 26.5, z + 2.25), "shade_plate")
    B("shade_hand_r", "shade_hand_r:fist", (8.5, 22.5, z - 1.75), (11.5, 25, z + 1.75), "shade_plate")
    B("shade_hand_l", "shade_hand_l:palm", (-11.5, 22.5, z - 1.5), (-8.5, 25, z + 1.5), "shade_plate")
    # garras: dedos longos e finos que se curvam (na direita, fechados em volta do punho da espada)
    for j in range(4):
        zz = z - 1.25 + 0.85 * j
        m.taper_chain("shade_hand_l", f"shade_claw_l{j + 1}", (-10.0 - 0.4 * (j % 2), 22.5, zz), (0, -1, -0.15), 3,
                      0.75, 0.25, bend=(16, 0, 0), paint="shade_bone", length=7.0 - abs(j - 1.5))
    for j in range(3):
        zz = z - 1.0 + 1.0 * j
        m.taper_chain("shade_hand_r", f"shade_claw_r{j + 1}", (8.6, 23.0, zz), (-0.3, -1, -0.6), 3, 0.75, 0.25,
                      bend=(35, 0, 0), paint="shade_bone", length=4.0)

    # a espada da estátua: montante pálido, ponta para baixo; é ela que corta no Eco da Sombra
    x = 10.0
    sw = m.bone("shade_sword", "shade_hand_r", (x, 23, z), (22, 0, 10))
    B(sw, f"{sw}:pommel", (x - 1, 26.5, z - 1), (x + 1, 28.5, z + 1), "shade_steel")
    B(sw, f"{sw}:grip", (x - 0.5, 20.5, z - 0.5), (x + 0.5, 26.5, z + 0.5), "shade_plate")
    B(sw, f"{sw}:guard", (x - 5, 19.5, z - 0.75), (x + 5, 20.5, z + 0.75), "shade_steel")
    B(sw, f"{sw}:guard_core", (x - 1, 18.5, z - 1.25), (x + 1, 21, z + 1.25), "shade_steel")
    for sg in (1, -1):
        B(sw, f"{sw}:quillon_{'r' if sg > 0 else 'l'}", (x + 4.5 * sg - 0.5, 18.5, z - 0.75),
          (x + 4.5 * sg + 0.5, 19.5, z + 0.75), "shade_steel")
    B(sw, f"{sw}:blade", (x - 0.5, 4, z - 1.5), (x + 0.5, 18.5, z + 1.5), "shade_sword")
    B(sw, f"{sw}:blade_low", (x - 0.5, -1, z - 1), (x + 0.5, 4, z + 1), "shade_sword")
    B(sw, f"{sw}:tip", (x - 0.5, -3, z - 0.5), (x + 0.5, -1, z + 0.5), "shade_sword")


# =================================================================================== pintura
# Tudo em pixel de 1 px (2x2 texels), como uma skin: as coordenadas do mundo vão para o centro do pixel antes de
# qualquer ruído. Só a espada e a fita usam o meio pixel.
def px(c):
    q = dict(c)
    for a in ("wx", "wy", "wz"):
        q[a] = np.floor(c[a] + 1e-4) + 0.5
    return q


def ramps(m):
    m.ramp("pele", "pergaminho", chroma=0.85, light=-0.10, warm=0.35)
    m.ramp("pele_sombra", "terra", chroma=0.55, light=0.10)
    m.ramp("cabelo", "terra", chroma=0.35, light=-0.17)
    m.ramp("gibao", "terra", chroma=0.30, light=-0.12)
    m.ramp("calca", "terra", chroma=0.25, light=-0.08)
    m.ramp("couro", "terra", chroma=0.60, light=-0.04)
    m.ramp("couro_escuro", "terra", chroma=0.45, light=-0.12)
    m.ramp("aco", "ferro", chroma=0.55, light=0.04)
    m.ramp("lamina", "ferro", chroma=0.40, light=0.10)
    m.ramp("vinho", "corpo", chroma=0.45, light=-0.14)
    m.ramp("vinho_gasto", "corpo", chroma=0.25, light=-0.08)
    m.ramp("latao", "chama", chroma=0.35, light=-0.05)
    m.ramp("fita", "veu", chroma=0.35, light=0.16)
    # a sombra: miolo quase preto-violeta (Abismo), borda fria e clara que acende (o contorno de um espectro)
    m.ramp("sombra", "macula", chroma=0.30, light=-0.10)
    m.ramp("sombra_funda", "macula", chroma=0.35, light=-0.20)
    m.ramp("sombra_borda", "macula", chroma=0.40, light=0.08)
    m.ramp("osso_morto", "ferro", chroma=0.35, light=0.02, warm=-0.2)


# Rosto 8x8, como numa skin: linha 0 = topo da cabeça; coluna 0 = esquerda da IMAGEM (o lado direito dele).
# A possessão entra pelo lado ESQUERDO dele (direita da imagem) e avança a cada fase (uma textura por fase).
# H cabelo, h mecha, s pele, d pele na sombra, b sobrancelha, w branco do olho, i íris, n sombra do nariz, m boca,
# u barba por fazer, v veia escura (Mácula), k esclera escura, e olho aceso (Ferida, brilha), t lágrima negra,
# x rachadura (abismo)
FACES = {
    1: ["HHHHHHHH",
        "HHHHHHhH",
        "HssssshH",
        "sbbssbbs",
        "swissiws",
        "sddnnddv",
        "dssmmsvd",
        "duuuuvud"],
    2: ["HHHHHHHH",
        "HHHHHvhH",
        "HssssvvH",
        "sbbssbbv",
        "swissekv",
        "sddnnvdv",
        "dssmmvvd",
        "duuuvvud"],
    3: ["HHHHHHHH",
        "HHHvHvhH",
        "HsvsxxvH",
        "sbbsxbbx",
        "skesxekx",
        "stdnxtxs",
        "dstmmxxd",
        "duvuxxvd"],
}
STATE = {"stage": 1}        # fase da textura sendo pintada (m.tex_variants troca)


def stage(n):
    def setup():
        STATE["stage"] = n
    return setup


def paint(m):
    rc = lambda c, name, v: ramp_color(c, name, v)

    def lit(col, c, extra=0.0):
        return shade(col, face_shade(c, 0.05, -0.14) + 0.9 * edge_ao(c, 0.06, 0.5) + extra)

    def out(col, c, extra=0.0, alpha=None, glow=None):
        return Paint(rgb=to_rgb(lit(col, c, extra)), alpha=alpha, glow=glow)

    def tone(c, base, amp=0.06, seed=1):
        q = px(c)
        return base + amp * (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=seed) - 0.5)

    FACE_COL = {"H": ("cabelo", 0.30), "h": ("cabelo", 0.42), "s": ("pele", 0.56), "d": ("pele", 0.44),
                "b": ("cabelo", 0.22), "n": ("pele_sombra", 0.42), "m": ("pele_sombra", 0.28),
                "u": ("pele_sombra", 0.52), "v": ("sombra_funda", 0.30), "x": ("sombra_funda", 0.10)}
    RGB = {"w": (184, 172, 158), "i": (58, 46, 40), "k": (40, 28, 40), "t": (22, 16, 26)}
    # a pele perde a cor a cada fase: um pouco cinza já na 1, cinza-cinza na 3
    ASH = {1: 0.25, 2: 0.45, 3: 0.65}

    def skin(c, v):
        col = rc(c, "pele", v)
        return mix(col, rc(c, "sombra", v - 0.02), ASH[STATE["stage"]])

    @m.face_material("face")
    def _(c):
        q = px(c)
        st = STATE["stage"]
        col = skin(c, tone(c, 0.54, 0.04, 2))
        if c["face"] == "north":
            col = np.zeros((c["h"], c["w"], 3))
            glow = np.zeros((c["h"], c["w"]), bool)
            img_col = np.clip((4 - q["wx"]).astype(int), 0, 7)      # +X (direita dele) = esquerda da imagem
            row = np.clip((32 - q["wy"]).astype(int), 0, 7)
            for jj, line in enumerate(FACES[st]):
                for ii, ch in enumerate(line):
                    mk = (row == jj) & (img_col == ii)
                    if ch in RGB:
                        col[mk] = lab_of(RGB[ch])
                    elif ch == "e":
                        col[mk] = lab_of("D")
                        glow |= mk
                    elif ch in ("s", "d"):
                        col[mk] = skin(c, FACE_COL[ch][1])[mk]
                    else:
                        ramp, v = FACE_COL[ch]
                        col[mk] = rc(c, ramp, v)[mk]
            return Paint(rgb=to_rgb(shade(col, face_shade(c, 0.05, -0.14))), glow=glow)
        # lados e nuca: cabelo em cima, orelha, barba por fazer embaixo; veias no lado esquerdo (fases 2 e 3)
        hair = q["wy"] > (29 if c["face"] in ("east", "west") else 26)
        col = np.where(hair[..., None], rc(c, "cabelo", tone(c, 0.30, 0.08, 3)), col)
        if c["face"] in ("east", "west"):
            ear = (q["wy"] > 27) & (q["wy"] < 29) & (np.abs(q["wz"] - 0.5) < 1)
            col = np.where(ear[..., None], skin(c, 0.46), col)
            stub = (q["wy"] < 26) & (q["wz"] < -1)
            col = np.where(stub[..., None], skin(c, 0.40), col)
            if st >= 2 and c["face"] == "west":
                vein = ((q["wy"] + 0.6 * q["wz"]) % 3 < 0.9) & (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, 50) > 0.35)
                vein &= ~hair | (st >= 3)
                col = np.where(vein[..., None], rc(c, "sombra_funda", 0.28), col)
        if c["face"] == "down":
            col = skin(c, 0.40)
        return out(col, c)

    @m.face_material("hair")
    def _(c):
        q = px(c)
        col = rc(c, "cabelo", tone(c, 0.32, 0.10, 4))
        a = np.ones((c["h"], c["w"]))
        if c["face"] == "north":
            a = (q["wy"] > 31).astype(float)                                       # franja só na linha de cima
            a = np.where((q["wy"] > 29) & (q["wx"] > 0) & (q["wx"] < 2), 1.0, a)  # uma mecha caída
        elif c["face"] in ("east", "west"):
            a = ((q["wy"] > 29) | (q["wz"] > 1.5)).astype(float)                  # orelha e têmpora de fora
        elif c["face"] == "down":
            a = np.zeros_like(a)
        return out(col, c, alpha=a)

    @m.face_material("hair_solid")
    def _(c):
        return out(rc(c, "cabelo", tone(c, 0.28, 0.08, 5)), c)

    def quilt(c, ramp, base):
        q = px(c)
        ax = q["wx"] if c["face"] in ("north", "south", "up", "down") else q["wz"]
        diag = (((ax + q["wy"]) % 3) == 0.0) | (((ax - q["wy"]) % 3) == 0.0)
        return rc(c, ramp, tone(c, base, 0.05, 6) - 0.07 * diag)

    @m.face_material("body_up")
    def _(c):
        return out(quilt(c, "gibao", 0.46), c)

    @m.face_material("body_low")
    def _(c):
        return out(quilt(c, "gibao", 0.44), c)

    @m.face_material("arm_up")
    def _(c):
        return out(quilt(c, "gibao", 0.46), c)

    @m.face_material("arm_low")
    def _(c):
        q = px(c)
        col = quilt(c, "gibao", 0.44)
        glove = q["wy"] < 12
        col = np.where(glove[..., None], rc(c, "couro_escuro", tone(c, 0.38, 0.05, 7)), col)
        return out(col, c)

    @m.face_material("leg_up")
    def _(c):
        return out(rc(c, "calca", tone(c, 0.42, 0.06, 8)), c)

    @m.face_material("boot")
    def _(c):
        q = px(c)
        return out(rc(c, "couro", tone(c, 0.36, 0.06, 9) - 0.06 * (q["wy"] < 2)), c)

    @m.face_material("boot_cuff")
    def _(c):
        return out(rc(c, "couro", tone(c, 0.46, 0.05, 10)), c)

    @m.face_material("sole")
    def _(c):
        q = px(c)
        v = np.where(q["wy"] < 0.75, 0.16, tone(c, 0.34, 0.06, 11))
        return out(rc(c, "couro", v), c)

    def steel(c, base):
        q = px(c)
        v = tone(c, base, 0.08, 12) + 0.12 * (c["edge"] < 2)              # a quina pega luz
        scr = cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=13) > 0.88
        return rc(c, "aco", v + 0.12 * scr)

    @m.face_material("plate")
    def _(c):
        return out(steel(c, 0.42), c)

    @m.face_material("steel")
    def _(c):
        return out(steel(c, 0.56), c)

    @m.face_material("brass")
    def _(c):
        return out(rc(c, "latao", tone(c, 0.60, 0.08, 14)), c)

    @m.face_material("belt")
    def _(c):
        q = px(c)
        col = rc(c, "couro_escuro", tone(c, 0.34, 0.05, 15))
        if c["face"] == "north":
            col = np.where((np.abs(q["wx"]) < 1)[..., None], rc(c, "aco", 0.62), col)
        return out(col, c)

    @m.face_material("leather")
    def _(c):
        return out(rc(c, "couro", tone(c, 0.44, 0.07, 16)), c)

    @m.face_material("blade")
    def _(c):
        mid = (np.abs(c["fz"] - 0.5) < 0.2) if c["face"] in ("east", "west") else np.zeros((c["h"], c["w"]), bool)
        return out(rc(c, "lamina", 0.66 - 0.16 * mid + grain(c, 17, 0.01)), c, extra=0.05)

    @m.face_material("grip")
    def _(c):
        q = px(c)
        return out(rc(c, "couro_escuro", 0.30 + 0.10 * (q["wy"] % 2 == 0.5)), c)

    @m.face_material("scabbard")
    def _(c):
        return out(rc(c, "couro_escuro", tone(c, 0.30, 0.05, 18)), c)

    @m.face_material("ribbon")
    def _(c):
        return out(rc(c, "fita", 0.52), c)

    @m.face_material("ribbon_card")
    def _(c):
        a = np.where(c["fy"] < 0.2, (np.abs(c["fz"] - 0.5) > 0.2).astype(float), 1.0)
        return out(rc(c, "fita", 0.50), c, alpha=a)

    def cape_col(c):
        q = px(c)
        fold = (q["wx"] % 3) == 0.5
        v = tone(c, 0.46, 0.06, 19) - 0.08 * fold
        col = rc(c, "vinho", v)
        return mix(col, rc(c, "vinho_gasto", v + 0.04), 0.6 * smoothstep(14, 5, q["wy"]))

    def emblem(c, col):
        """Brasão rasgado da casa nas costas: escudo ocre com uma torre vinho; falta o canto de baixo."""
        q = px(c)
        rows = ["XXXXX",
                "XoToX",
                "XTTTX",
                "XoTo.",
                ".Xo..",
                "..X.."]
        col = np.array(col)
        pal = {"X": rc(c, "latao", 0.40), "o": rc(c, "latao", 0.28), "T": rc(c, "vinho", 0.25)}
        for jj, row in enumerate(rows):
            for ii, ch in enumerate(row):
                if ch != ".":
                    mk = (np.abs(q["wx"] - (ii - 2)) < 0.5) & (np.abs(q["wy"] - (21.5 - jj)) < 0.5)
                    col[mk] = pal[ch][mk]
        return col

    @m.face_material("cape")
    def _(c):
        q = px(c)
        col = cape_col(c)
        a = np.ones((c["h"], c["w"]))
        if c["cube"].bone == "cape_3":
            # barra em tiras de 1 px de comprimentos desiguais (sem chuvisco)
            cut = 4.5 + np.floor(4 * cell_rand(q["wx"], 0 * q["wy"], q["wz"], 1.0, seed=20))
            a = (q["wy"] > cut).astype(float)
        if c["cube"].name == "cape_1:center":
            col = emblem(c, col)
        return out(col, c, alpha=a)

    @m.face_material("cape_solid")
    def _(c):
        return out(cape_col(c), c)

    # ---- a sombra (no jogo, translúcida; aqui só a cor)
    def shade_v(c, base):
        return tone(c, base, 0.08, 30)

    def spectral(c, base, rim_w=1.0, alpha=None):
        """Miolo escuro com veios de névoa, clareando de leve para o alto (a luz fria vem de cima). SEM contorno
        aceso: borda pintada em cada face vira aramado no jogo (o brilho acende cheio)."""
        q = px(c)
        col = rc(c, "sombra", shade_v(c, base) + 0.10 * smoothstep(30, 60, q["wy"]))
        vein = cell_rand(q["wx"] * 0.5, q["wy"] * 0.25, q["wz"] * 0.5, 1.0, seed=34) > 0.82
        col = mix(col, rc(c, "sombra_funda", 0.15), 0.6 * vein)
        return Paint(rgb=to_rgb(lit(col, c)), alpha=alpha)

    def cracks(c, col):
        """Rachaduras acesas, POUCAS e finas: bordas de células grandes sorteadas (não toda borda de cubo)."""
        f1, f2, cid = worley3(c["wx"], c["wy"] * 0.7, c["wz"], 0.16, seed=37)
        f1b, f2b, cidb = worley3(c["wx"] + 40, c["wy"] * 0.7, c["wz"], 0.16, seed=39)
        # só a borda entre células sorteadas, fina (meio pixel): poucas rachaduras compridas
        line = ((f2 - f1) < 0.03) & (cid > 0.68) & (cidb > 0.5)
        col = np.where(line[..., None], lab_of((150, 50, 110)), col)
        return col, line

    @m.face_material("shade_plate")
    def _(c):
        q = px(c)
        col = rc(c, "sombra", shade_v(c, 0.42) + 0.10 * smoothstep(30, 60, q["wy"]))
        col, line = cracks(c, col)
        return Paint(rgb=to_rgb(lit(col, c)), glow=line)

    @m.face_material("shade_bone")
    def _(c):
        # osso morto: cinza-violeta frio, mais escuro nas juntas
        q = px(c)
        v = tone(c, 0.40, 0.10, 52) + 0.08 * (c["edge"] > 1)
        return out(mix(rc(c, "osso_morto", v), rc(c, "sombra", 0.3), 0.25), c)

    @m.face_material("shade_tendril")
    def _(c):
        q = px(c)
        return out(rc(c, "sombra_funda", tone(c, 0.22, 0.08, 53) + 0.06 * c["fy"]), c)

    @m.face_material("shade_core")
    def _(c):
        # o núcleo da entidade entre as costelas: aceso no meio, escuro na borda
        e = np.clip(c["edge"] / 3.0, 0, 1)
        col = mix(lab_of((90, 30, 80)), lab_of("D"), e)
        return Paint(rgb=to_rgb(col), glow=e > 0.3)

    @m.face_material("shade_mouth")
    def _(c):
        q = px(c)
        col = rc(c, "sombra_funda", 0.04 + grain(c, 54, 0.01))
        if c["face"] == "north":
            deep = (np.abs(q["wx"]) < 1.5) & (q["wy"] < 50) & (q["wy"] > 48)
            col = np.where(deep[..., None], lab_of((110, 35, 90)), col)
            return Paint(rgb=to_rgb(col), glow=deep)
        return Paint(rgb=to_rgb(col))

    @m.face_material("shade_teeth")
    def _(c):
        # dentes longos e desiguais, de agulha: cada coluna de 1 texel é um dente com o próprio comprimento
        top = c["cube"].name.endswith("teeth_up")
        k = c["k"]
        col_id = np.floor(c["wx"] * k * 2) / (k * 2)
        L = 0.35 + 0.65 * cell_rand(col_id * 7.0, 0 * col_id, 0 * col_id, 1.0, seed=55 if top else 56)
        u = (1 - c["fy"]) if top else c["fy"]            # 0 na gengiva, 1 na ponta
        gap = cell_rand(col_id * 7.0, 0 * col_id, 0 * col_id, 1.0, seed=57) > 0.75
        a = ((u < L) & ~gap).astype(float)
        col = mix(rc(c, "osso_morto", 0.62), rc(c, "osso_morto", 0.30), np.clip(u / np.maximum(L, 0.1), 0, 1))
        return Paint(rgb=to_rgb(col), alpha=a)

    @m.face_material("shade_crack")
    def _(c):
        # a fenda do elmo: um zigue-zague aceso de cima até a viseira, com olhos pequenos no fundo
        q = px(c)
        w, h = c["w"], c["h"]
        path = 0.5 + 0.28 * np.sin(c["fy"] * 9.0) + 0.12 * np.sin(c["fy"] * 23.0 + 1.0)
        line = np.abs(c["fx"] - path) < 0.13
        eyes = np.zeros_like(line)
        for ex, ey in ((0.25, 0.30), (0.78, 0.55), (0.30, 0.80)):
            eyes |= (np.abs(c["fx"] - ex) < 0.09) & (np.abs(c["fy"] - ey) < 0.06)
        a = (line | eyes).astype(float)
        col = np.where(eyes[..., None], lab_of((255, 120, 200)), lab_of((170, 60, 130)))
        col = np.broadcast_to(col, (h, w, 3)).copy()
        return Paint(rgb=to_rgb(col), alpha=a, glow=a > 0.5)

    @m.face_material("shade_cloak")
    def _(c):
        # faixa da capa: escura, com rasgos e furos espalhados (sem tiras: elas ficam na barra)
        q = px(c)
        col = rc(c, "sombra", shade_v(c, 0.26))
        holes = cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=58) > 0.9
        return Paint(rgb=to_rgb(lit(col, c)), alpha=(~holes).astype(float))

    @m.face_material("shade_cloth")
    def _(c):
        q = px(c)
        # some para baixo: cada vez mais escuro e mais furado
        a = (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=36) > smoothstep(31, 25, q["wy"]) * 0.7).astype(float)
        return spectral(c, 0.30, 0.8, alpha=a)

    def strips(c, up, seed):
        """Tiras de 1 px de comprimentos desiguais (farrapo descendo ou fiapo subindo), furadas na ponta."""
        q = px(c)
        r = cell_rand(q["wx"], 0 * q["wy"], q["wz"], 1.0, seed=seed)
        y0, y1 = c["cube"].frm[1], c["cube"].to[1]
        L = (y1 - y0) * (0.35 + 0.65 * r)
        keep = (q["wy"] < y0 + L) if up else (q["wy"] > y1 - L)
        gap = cell_rand(q["wx"], 0 * q["wy"], q["wz"], 1.0, seed=seed + 1) > 0.8
        tip = (q["wy"] - y0 > L * 0.7) if up else (y1 - q["wy"] > L * 0.7)
        holes = tip & (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=seed + 2) > 0.5)
        return (keep & ~gap & ~holes).astype(float)

    def mist(c, base, up, seed):
        """Farrapo e fiapo: escuros, só as pontas clareiam (a névoa que se desfaz)."""
        q = px(c)
        a = strips(c, up, seed)
        y0, y1 = c["cube"].frm[1], c["cube"].to[1]
        u = (q["wy"] - y0) / max(y1 - y0, 1e-6)
        fade = u if up else 1 - u
        col = mix(rc(c, "sombra", shade_v(c, base)), rc(c, "sombra_borda", 0.45), 0.7 * smoothstep(0.5, 1.0, fade))
        return Paint(rgb=to_rgb(lit(col, c)), alpha=a)

    @m.face_material("shade_tatter")
    def _(c):
        return mist(c, 0.26, False, 31)

    @m.face_material("shade_wisp")
    def _(c):
        return mist(c, 0.34, True, 33)

    @m.face_material("shade_plume")
    def _(c):
        # fios do penacho: tiras ao longo do comprimento, as pontas desfiando
        q = px(c)
        a = (cell_rand(0 * q["wx"], q["wy"], 0 * q["wz"], 1.0, seed=60) > 0.2).astype(float)
        if c["cube"].bone == "shade_plume_4":
            a = a * (c["fz"] < 0.6 + 0.4 * cell_rand(0 * q["wx"], q["wy"], 0 * q["wz"], 1.0, seed=61))
        return spectral(c, 0.36, alpha=a)

    @m.face_material("shade_visor")
    def _(c):
        q = px(c)
        col = rc(c, "sombra_funda", 0.06)
        if c["face"] == "north":
            ember = np.abs(q["wx"]) < 2
            col = np.where(ember[..., None], lab_of("D"), col)
            return Paint(rgb=to_rgb(col), glow=ember)
        return Paint(rgb=to_rgb(col))

    @m.face_material("shade_engraved")
    def _(c):
        """Placa da estátua com gravura: moldura funda e um ramo em losango no meio (o herói perfeito); a gravura
        é a parte clara (acende), a placa é escura."""
        q = px(c)
        col = rc(c, "sombra", shade_v(c, 0.40))
        if c["face"] == "north":
            e = c["edge"]
            frame = (e >= 1) & (e < 2)
            ax = np.abs(q["wx"])
            cy = (c["cube"].frm[1] + c["cube"].to[1]) / 2
            diamond = np.abs(ax + np.abs(q["wy"] - cy) - 2.5) < 0.5
            line = frame | diamond
            col = mix(col, rc(c, "sombra_borda", 0.30), 0.45 * line)
            return Paint(rgb=to_rgb(lit(col, c)))
        return out(col, c)

    @m.face_material("shade_steel")
    def _(c):
        return spectral(c, 0.50)

    @m.face_material("shade_sword")
    def _(c):
        # lâmina pálida, sulco central fundo e o fio mais claro
        if c["face"] in ("east", "west"):
            mid = np.abs(c["fz"] - 0.5) < 0.17
            edge = np.abs(c["fz"] - 0.5) > 0.4
        else:
            mid = np.zeros((c["h"], c["w"]), bool)
            edge = np.ones((c["h"], c["w"]), bool)
        v = 0.40 - 0.22 * mid + grain(c, 51, 0.01)
        col = rc(c, "sombra", v)
        col = np.where(edge[..., None], rc(c, "sombra_borda", 0.70), col)
        return Paint(rgb=to_rgb(lit(col, c)), glow=edge)


def halos(m):
    # a brasa na fresta do elmo da sombra (pivô da cabeça em y 46, z = SZ; a fresta na frente, z = SZ - 4,25)
    m.halo("shade_head", offset=(0, 5.5, -4.5), radius=3.5, color=(214, 92, 160), alpha=0.55,
           pulse=0.25, period=2.6, toward_camera=2.0)
    m.halo("shade_body", offset=(0, 4.0, -SZ + SZ - 1.5), radius=4.0, color=(200, 70, 150), alpha=0.6,
           pulse=0.4, period=1.1, toward_camera=3.0)


# =================================================================================== build
def build(ident="fallen_champion"):
    m = Model(ident, texture=256, nature="corrompido:humanoide/abissal", k=2, color="free", body="biped",
              head="head")
    ramps(m)
    geometry(m)
    paint(m)
    halos(m)
    animate(m)
    m.mob_json = mob_json(ident)
    m.gait("walk")
    m.gait("run")
    # uma textura por fase: a principal é a 1; a 2 e a 3 trocam pelas fases (model.phases), não entram no sorteio
    m.tex_variants = [("p2", stage(2)), ("p3", stage(3))]
    m.tex_base_setup = stage(1)
    m.preview = {"center": (0, 20, 2), "scale": 4.0}
    return m


# =================================================================================== animação: ferramentas
# Convenções medidas (autoria): rot X + leva para a FRENTE o que pende (braço, perna, lâmina); no tronco, X + inclina
# o topo para TRÁS. rot Y + vira para a esquerda dele. rot Z + leva para FORA o que pende do lado direito.
# Valores de animação SOMAM ao repouso (braço_r 0,0,4; antebraço 10,0,0; espada 50,0,10).
import math
from forge.core import TAU, leg_ik, step_cycle, follow_through, FK

FOOT_BASE = {"r": (2.0, 1.0, 0.0), "l": (-2.0, 1.0, 0.0)}
MAN_BONES = ("root", "body", "chest", "head", "arm_r", "forearm_r", "sword", "arm_l", "forearm_l", "scabbard")


def hit_tick(t):
    """Segundo da animação -> tick do JSON (2 ticks de transição do controlador)."""
    return round(t * 20) + 2


def ticks(t):
    return round(t * 20)


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def pulse(t, t0, t1, t2, t3):
    """0 -> 1 entre t0 e t1, segura até t2, volta a 0 em t3."""
    if t <= t1:
        return smooth((t - t0) / max(t1 - t0, 1e-6))
    return 1.0 - smooth((t - t2) / max(t3 - t2, 1e-6))


def V(*a):
    return np.array(a, float)


def posekeys(a, frames, ease="inout"):
    """frames: {t: pose}; pose = {bone: {"rot": v, "pos": v}, "_feet": {"r": off, "l": off}}. Todo osso citado em
    algum quadro ganha chave em TODOS (zero onde não citado), para as poses não vazarem umas nas outras."""
    used = {}
    for P in frames.values():
        for b, ch in P.items():
            if b.startswith("_"):
                continue
            for c in ch:
                used.setdefault((b, c), None)
    for t, P in sorted(frames.items()):
        for (b, c) in used:
            v = P.get(b, {}).get(c)
            a.key(b, c, t, v if v is not None else (1, 1, 1) if c == "scale" else (0, 0, 0), ease)
    feet_frames = sorted((t, P["_feet"]) for t, P in frames.items() if "_feet" in P)
    return feet_frames


def interp_feet(feet_frames, side, t, loop_len=None):
    """Interpola o deslocamento do pé entre quadros (suave). -> (offset, pitch)."""
    if not feet_frames:
        return np.zeros(3), 0.0
    ts = [f[0] for f in feet_frames]
    get = lambda i: V(*feet_frames[i][1].get(side, (0, 0, 0)))
    if t <= ts[0]:
        return get(0), 0.0
    for i in range(len(ts) - 1):
        if t <= ts[i + 1]:
            u = smooth((t - ts[i]) / max(ts[i + 1] - ts[i], 1e-6))
            a, b = get(i), get(i + 1)
            off = a + (b - a) * u
            # pé que troca de lugar levanta no meio do caminho
            d = np.linalg.norm((b - a)[[0, 2]])
            if d > 1.0 and (a[1] == 0 and b[1] == 0):
                off[1] += min(2.0, 0.35 * d) * math.sin(math.pi * u)
            return off, 0.0
    return get(len(ts) - 1), 0.0


def plant(a, feet_frames=None, fn=None, reg=0.04):
    """Pés no chão pelo IK (coxa, canela, pé), seguindo os deslocamentos dos quadros (ou fn(t, lado))."""
    legs = []
    for s in ("r", "l"):
        def target(t, s=s):
            if fn is not None:
                return fn(t, s)
            return interp_feet(feet_frames, s, t)
        legs.append(dict(chain=[f"thigh_{s}", f"shin_{s}", f"foot_{s}"], target=target))
    leg_ik(a, legs, reg=reg)


def cape_follow(a, gain=1.0):
    """A capa e a fita atrasam o movimento do tronco (mola)."""
    tr = a.track("body", "rotation")
    tp = a.track("body", "position")
    drv = lambda t: V(-(tp.value(t)[2]) * 3.0 - tr.value(t)[0] * 0.6, 0, -tr.value(t)[2] * 0.5)
    follow_through(a, ["cape_1", "cape_2", "cape_3"], drv, stiffness=55, damping=8, gain=gain)


def shade_echo(a, delay=0.6, gain=1.15, bones=(("arm_r", "shade_arm_r"), ("forearm_r", "shade_forearm_r"),
                                                 ("sword", "shade_sword"), ("chest", "shade_body"))):
    """Eco da Sombra: a sombra repete o gesto do homem `delay` segundos depois, um pouco maior. Copia só o que o
    golpe MUDA em relação à guarda (a pose do quadro 0), então ela parte do repouso dela e volta a ele."""
    for src, dst in bones:
        tr = a.track(src, "rotation")
        g = gain if dst != "shade_body" else 0.8
        a.add(dst, "rot", lambda t, tr=tr, g=g: (tr.value(max(0.0, t - delay)) - tr.value(0.0)) * g)


# ---- poses (deltas sobre o repouso)
def P_guard(lean=0.0, crouch=1.2):
    """Guarda de duelista: lado esquerdo (ombreira) à frente, peso na perna de trás, espada baixa apontada para o
    rosto do alvo, braço livre aberto de contrapeso."""
    return {
        "body": {"rot": V(0, -25, 0), "pos": V(0, -crouch, 0)},
        "chest": {"rot": V(-6 - lean, -5, 0)},
        "head": {"rot": V(5 + lean, 28, 0)},
        "arm_r": {"rot": V(35, 0, 6)},
        "forearm_r": {"rot": V(45, 0, 0)},
        "sword": {"rot": V(-30, 0, -10)},
        "arm_l": {"rot": V(-12, 0, -22)},
        "forearm_l": {"rot": V(25, 0, 0)},
        "_feet": {"r": (1.0, 0, 3.0), "l": (-0.5, 0, -3.0)},
    }


def mixp(A, B, u):
    """Mistura duas poses (u=0 A, u=1 B)."""
    out = {}
    for b in set(A) | set(B):
        if b == "_feet":
            fa, fb = A.get(b, {}), B.get(b, {})
            out[b] = {s: tuple(V(*fa.get(s, (0, 0, 0))) * (1 - u) + V(*fb.get(s, (0, 0, 0))) * u) for s in ("r", "l")}
            continue
        ca, cb = A.get(b, {}), B.get(b, {})
        out[b] = {c: (V(*ca.get(c, (0, 0, 0))) * (1 - u) + V(*cb.get(c, (0, 0, 0))) * u) for c in set(ca) | set(cb)}
    return out


def edit(P, **changes):
    """Cópia da pose com trocas: edit(P, arm_r={"rot": ...})."""
    Q = {b: dict(ch) for b, ch in P.items()}
    for b, ch in changes.items():
        Q.setdefault(b, {}).update(ch)
    return Q


def breathe(a, L, amp=1.0, k=1):
    a.add("chest", "rot", lambda t: V(amp * 1.2 * math.sin(TAU * k * t / L), 0, 0))
    a.add("head", "rot", lambda t: V(-amp * 0.8 * math.sin(TAU * k * t / L - 0.4), 0, 0))


# =================================================================================== animação: tempos
# Instantes de impacto (segundos da animação): a ÚNICA fonte, usada nas poses e nos ticks do JSON.
ECHO = 0.6                                  # atraso da sombra no Eco (fase 2)
IDLE_LEN = 3.0
WALK = dict(L=0.9, stride=22.0, lift=3.0, stance=0.55)
RUN = dict(L=0.55, stride=40.0, lift=4.4, stance=0.30)
STRAFE_LEN = 1.0
BACKSTEP_LEN = 0.5
COMBO_LEN = 2.0
COMBO_HITS = (0.45, 0.85, 1.35)            # estocada; a varrida bate em 1,40
SWEEP_HIT = 1.40
DCUT = dict(L=2.3, line=0.30, lock=0.60, dash0=0.80, dash1=1.00, cut=1.50)
WFAN = dict(L=2.3, jump=0.50, cuts=(0.75, 1.05, 1.35), land=1.70)
GUARD_LEN = 1.0
RIPOSTE = dict(L=0.8, hit=0.25)
GBROKEN_LEN = 1.2
PLEAP = dict(L=1.9, jump=0.25, lock=0.20, apex=0.60, hit=1.00)    # o salto sai de onde ele está (chão ou alto do pilar)
HOP = dict(L=0.6, up=0.12, land=0.55)                              # pulo para o alto de um pilar (o servidor faz o arco)
PRICO = dict(L=1.4, wall=0.0, push=0.35, dash1=0.55, cut=1.05)
WAKE = dict(L=3.0, lift=0.6, salute=1.5, bow=2.1)
POSSESSION = dict(L=3.0, hang=0.5, rise=1.8, snap=2.4)
CROSS = dict(L=3.0, d1=(0.70, 0.90), d2=(1.30, 1.50), boom=2.20)
FISSURE = dict(L=1.8, hit=0.80, shade=1.30)
VOID = dict(L=3.5, lift=0.8, drop=1.6, up=2.6)
IAI = dict(L=5.0, sheath=0.4, cut=3.0)
KNEEL_LEN = 4.0
HURT_LEN = 0.5


# =================================================================================== animação: locomoção e guarda
def idle(m):
    L = IDLE_LEN
    a = m.anim("idle", L, loop=True)
    G = P_guard()
    ff = posekeys(a, {0.0: G, L: G})
    # a ponta da espada desenha um oito pequeno; o peso balança de leve
    a.add("sword", "rot", lambda t: V(3 * math.sin(TAU * 2 * t / L), 0, 4 * math.sin(TAU * t / L)))
    a.add("forearm_r", "rot", lambda t: V(2 * math.sin(TAU * 2 * t / L + 0.6), 0, 0))
    a.add("body", "pos", lambda t: V(0.2 * math.sin(TAU * t / L), -0.15 * math.sin(TAU * 2 * t / L), 0))
    breathe(a, L, 1.0, 2)
    plant(a, ff)
    cape_follow(a)


def walk(m):
    """Passo de duelista: a guarda continua, os pés andam."""
    L = WALK["L"]
    a = m.anim("walk", L, loop=True)
    G = P_guard(crouch=0.6)
    G = edit(G, body={"rot": V(0, -12, 0), "pos": V(0, -0.6, 0)}, head={"rot": V(4, 14, 0)})
    del G["_feet"]
    posekeys(a, {0.0: G, L: G})
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    a.add("body", "pos", lambda t: V(0, 0.35 * c2(t, 0.6), 0))
    a.add("body", "rot", lambda t: V(0, 4 * math.sin(TAU * t / L), 0))
    a.add("arm_l", "rot", lambda t: V(-10 * math.sin(TAU * t / L), 0, 0))
    step_cycle(a, [dict(chain=["thigh_r", "shin_r", "foot_r"], phase=0.0),
                   dict(chain=["thigh_l", "shin_l", "foot_l"], phase=0.5)],
               stride=WALK["stride"], lift=WALK["lift"], stance=WALK["stance"], toe_pitch=-10)
    cape_follow(a)


def run(m):
    """Corrida baixa, espada levada para trás, capa esticada."""
    L = RUN["L"]
    a = m.anim("run", L, loop=True)
    P = {"body": {"rot": V(0, 0, 0), "pos": V(0, -1.0, 0)}, "chest": {"rot": V(-14, 0, 0)},
         "head": {"rot": V(12, 0, 0)}, "arm_r": {"rot": V(-20, 0, 12)}, "forearm_r": {"rot": V(20, 0, 0)},
         "sword": {"rot": V(-75, 0, 0)}, "arm_l": {"rot": V(0, 0, -8)}, "forearm_l": {"rot": V(40, 0, 0)}}
    posekeys(a, {0.0: P, L: P})
    w = lambda t, p=0.0: math.sin(TAU * t / L + p)
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    a.add("body", "pos", lambda t: V(0, 0.8 * c2(t, 0.8), 0))
    a.add("chest", "rot", lambda t: V(1.5 * c2(t, 1.2), 6 * w(t), 0))
    a.add("arm_l", "rot", lambda t: V(-35 * w(t), 0, 0))
    a.add("arm_r", "rot", lambda t: V(12 * w(t), 0, 0))
    step_cycle(a, [dict(chain=["thigh_r", "shin_r", "foot_r"], phase=0.0),
                   dict(chain=["thigh_l", "shin_l", "foot_l"], phase=0.5)],
               stride=RUN["stride"], lift=RUN["lift"], stance=RUN["stance"], toe_pitch=-25)
    cape_follow(a, 1.6)
    a.add(["cape_1", "cape_2", "cape_3"], "rot", lambda t, i: V(-(18, 10, 8)[i] - 3 * c2(t, 1.0 + i), 0, 0))


def strafe(m, side):
    """Passo lateral cruzado sem perder a guarda (marcha de lado; o Java escolhe pela direção)."""
    sg = 1 if side == "r" else -1
    L = STRAFE_LEN
    a = m.anim(f"strafe_{side}", L, loop=True)
    G = P_guard()
    del G["_feet"]
    posekeys(a, {0.0: G, L: G})
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    a.add("body", "pos", lambda t: V(0, 0.3 * c2(t, 0.5), 0))
    # os pés vão de lado: cada pé desliza no apoio para o lado contrário do passo e cruza no ar
    S, lift, st = 8.0, 1.6, 0.55

    def fn(t, s):
        base = V(1.0, 0, 3.0) if s == "r" else V(-0.5, 0, -3.0)
        ph = 0.0 if s == "r" else 0.5
        u = ((t / L) + ph) % 1.0
        if u < st:
            x = S / 2 - S * (u / st)
            y = 0.0
        else:
            v = (u - st) / (1 - st)
            x = -S / 2 + S * smooth(v)
            y = lift * math.sin(math.pi * v)
        return base + V(sg * x, y, 0), 0.0
    plant(a, fn=fn)
    cape_follow(a)


def backstep(m):
    """Salto curto para trás (o servidor empurra no mesmo instante), braço livre de contrapeso."""
    L = BACKSTEP_LEN
    a = m.anim("backstep", L)
    G = P_guard()
    up = edit(G, body={"rot": V(-6, -25, 0), "pos": V(0, 0.8, 1.5)}, arm_l={"rot": V(-40, 0, -40)},
              _feet={"r": (1.0, 1.5, 3.5), "l": (-0.5, 2.2, -1.0)})
    land = edit(G, body={"rot": V(4, -25, 0), "pos": V(0, -2.2, 0.5)})
    ff = posekeys(a, {0.0: G, 0.12: up, 0.30: land, L: G})
    plant(a, ff)
    cape_follow(a, 1.5)


def hurt(m):
    L = HURT_LEN
    a = m.anim("hurt", L)
    G = P_guard()
    k = lambda t: pulse(t, 0.0, 0.07, 0.12, L)
    ff = posekeys(a, {0.0: G, L: G})
    a.add("body", "rot", lambda t: V(5 * k(t), 6 * k(t), -4 * k(t)))
    a.add("chest", "rot", lambda t: V(8 * k(t), 8 * k(t), 0))
    a.add("head", "rot", lambda t: V(10 * k(t), -12 * k(t), 8 * k(t)))
    a.add("arm_r", "rot", lambda t: V(-12 * k(t), 0, 6 * k(t)))
    a.add("body", "pos", lambda t: V(0, -0.4 * k(t), 0.8 * k(t)))
    plant(a, ff)
    cape_follow(a, 1.4)


# ---- poses de espada (deltas de braço, antebraço e espada; o tronco vai junto em cada golpe)
def arm(ax, az=0.0, fx=0.0, sx=0.0, sy=0.0, sz=0.0, ay=0.0):
    return {"arm_r": {"rot": V(ax, ay, az)}, "forearm_r": {"rot": V(fx, 0, 0)}, "sword": {"rot": V(sx, sy, sz)}}


def larm(ax, az=0.0, fx=0.0):
    return {"arm_l": {"rot": V(ax, 0, az)}, "forearm_l": {"rot": V(fx, 0, 0)}}


def pose(body=(0, 0, 0), bpos=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), right=None, left=None, feet=None):
    P = {"body": {"rot": V(*body), "pos": V(*bpos)}, "chest": {"rot": V(*chest)}, "head": {"rot": V(*head)}}
    P.update(right or arm(0))
    P.update(left or larm(0))
    if feet is not None:
        P["_feet"] = {"r": feet[0], "l": feet[1]}
    return P


FEET_GUARD = ((1.0, 0, 3.0), (-0.5, 0, -3.0))
FEET_LUNGE = ((1.0, 0, 4.0), (-0.5, 0, -7.0))
FEET_WIDE = ((2.0, 0, 3.0), (-2.0, 0, -4.0))


def guard():
    return P_guard()


# --- combos: diagonal descendente, revés horizontal e o final (estocada ou varrida)
def combo(m, name, final, echo=False):
    # com o Eco, a animação dura ECHO a mais: a sombra termina o terceiro gesto depois que o homem volta à guarda
    # (antes os golpes dela caíam depois do fim do golpe e nunca aconteciam; R0 da reforma)
    L = COMBO_LEN + (ECHO if echo else 0.0)
    h1, h2, h3 = COMBO_HITS if final == "thrust" else (COMBO_HITS[0], COMBO_HITS[1], SWEEP_HIT)
    a = m.anim(name, L)
    G = guard()
    # 1: arma no alto do ombro direito e corta em diagonal para baixo e para a esquerda
    up1 = pose((0, -35, 0), (0, -1.0, 0), (-2, -15, 0), (4, 45, 0), arm(150, 20, 30, -10), larm(-10, -30, 20), FEET_GUARD)
    hit1 = pose((0, 10, 0), (0, -1.8, -1.5), (-14, 20, 0), (10, -20, 0), arm(45, -30, 10, -40, 0, -20),
                larm(-30, -40, 30), ((1.0, 0, 3.0), (-0.5, 0, -5.0)))
    # 2: revés: a lâmina passa da esquerda para a direita na altura da cintura
    up2 = pose((0, 25, 0), (0, -1.5, -1.0), (-10, 25, 0), (8, -40, 0), arm(70, -55, 55, -60, 0, 0),
               larm(-20, -20, 30), ((1.0, 0, 3.0), (-0.5, 0, -5.0)))
    hit2 = pose((0, -40, 0), (0, -1.8, -1.5), (-10, -20, 0), (8, 55, 0), arm(80, 45, 5, -40, 0, 30),
                larm(-30, -50, 20), ((1.0, 0, 3.0), (-0.5, 0, -5.0)))
    if final == "thrust":
        # aviso: a ponta recua para a cintura, o corpo enrola
        tell = pose((0, -45, 0), (0, -2.0, 1.0), (-4, -10, 0), (6, 50, 0), arm(-15, 10, 90, -40), larm(10, -40, 40),
                    ((1.0, 0, 3.5), (-0.5, 0, -3.0)))
        hit3 = pose((0, -15, 0), (0, -2.6, -4.0), (-18, -10, 0), (16, 25, 0), arm(85, 5, 0, -55), larm(-35, -45, 10),
                    FEET_LUNGE)
    else:
        # aviso: a espada sobe acima do ombro; o final é uma varrida baixa de meia volta
        tell = pose((0, -60, 0), (0, -1.0, 0.5), (4, -20, 0), (0, 70, 0), arm(165, 35, 25, -5), larm(-20, -40, 30),
                    FEET_WIDE)
        hit3 = pose((0, 60, 0), (0, -4.0, -1.0), (-20, 25, 0), (18, -60, 0), arm(70, -25, 0, -45, 0, -30),
                    larm(-40, -60, 10), ((2.5, 0, 2.0), (-2.5, 0, -4.0)))
    after = edit(hit3, body={"rot": hit3["body"]["rot"] * 0.7, "pos": hit3["body"]["pos"] * 0.6})
    frames = {0.0: G, 0.22: up1, h1: hit1, h1 + 0.10: hit1, h2 - 0.13: up2, h2: hit2, h2 + 0.10: hit2,
              h3 - 0.22: tell, h3 - 0.08: tell, h3: hit3, h3 + 0.18: after, COMBO_LEN: G, L: G}
    ff = posekeys(a, frames)
    plant(a, ff)
    cape_follow(a, 1.3)
    if echo:
        shade_echo(a, ECHO)
    return a


def delayed_cut(m, name="delayed_cut", dash=None, echo=False):
    """Abaixa a espada atrás do quadril, se curva, arranca num risco (o servidor faz o passo), desliza parado do
    outro lado com a espada estendida; o corte acende atrás dele em DCUT['cut'] e ele se endireita."""
    D = DCUT
    L = D["L"]
    a = m.anim(name, L)
    G = guard()
    low = pose((0, -45, 0), (0, -3.0, 1.0), (-25, -10, 0), (22, 50, 0), arm(-40, 15, 15, -60), larm(-15, -25, 30),
               ((1.5, 0, 5.0), (-0.5, 0, -3.5)))
    dash_p = pose((0, -10, 0), (0, -3.5, -3.0), (-30, 15, 0), (26, 0, 0), arm(55, 75, 0, -50, 0, 10),
                  larm(-50, -30, 10), ((1.0, 2.0, 6.0), (-0.5, 0, -6.0)))
    slide = pose((0, -5, 0), (0, -3.2, -1.0), (-22, 20, 0), (20, -10, 0), arm(60, 80, 0, -45, 0, 10),
                 larm(-40, -35, 15), ((1.5, 0, 4.0), (-1.0, 0, -5.5)))
    flick = pose((0, -15, 0), (0, -2.0, 0), (-10, 5, 0), (10, 10, 0), arm(40, 50, 10, -70, 0, 0),
                 larm(-20, -30, 25), FEET_GUARD)
    t0, t1 = (dash or (D["dash0"], D["dash1"]))
    frames = {0.0: G, D["line"]: low, t0 - 0.05: low, t0 + 0.06: dash_p, t1: slide, D["cut"] - 0.05: slide,
              D["cut"] + 0.15: flick, L: G}
    ff = posekeys(a, frames)
    plant(a, ff)
    cape_follow(a, 2.0)
    if echo:
        shade_echo(a, ECHO)
    return a


def wind_fan(m, name="wind_fan", echo=False):
    """Agacha, salta (só a animação; o corpo sobe ~0,75 bloco), três cortes no ar que soltam as meias-luas
    (diagonal, revés, vertical), cai de joelho e levanta."""
    W = WFAN
    L = W["L"]
    c1, c2, c3 = W["cuts"]
    a = m.anim(name, L)
    G = guard()
    tuck = ((1.0, 7.5, 1.5), (-0.5, 8.5, -1.5))
    crouch = pose((0, -25, 0), (0, -3.5, 0), (-15, -5, 0), (14, 28, 0), arm(10, 10, 40, -40), larm(-10, -30, 30),
                  FEET_GUARD)
    air0 = pose((0, -30, 0), (0, 9.0, 0), (-5, -15, 0), (5, 40, 0), arm(150, 25, 30, -10), larm(-30, -50, 20), tuck)
    cut1 = pose((0, 15, 0), (0, 11.0, -1.0), (-15, 20, 0), (12, -20, 0), arm(55, -30, 10, -40, 0, -20),
                larm(-40, -50, 20), tuck)
    up2 = pose((0, 25, 0), (0, 11.5, -1.0), (-10, 25, 0), (8, -30, 0), arm(70, -55, 55, -60), larm(-30, -40, 20), tuck)
    cut2 = pose((0, -35, 0), (0, 11.5, -1.5), (-12, -20, 0), (10, 50, 0), arm(85, 45, 5, -40, 0, 30),
                larm(-40, -60, 20), tuck)
    up3 = pose((0, -20, 0), (0, 10.5, 0), (5, -5, 0), (-2, 22, 0), arm(170, 10, 20, 0), larm(-30, -50, 20), tuck)
    cut3 = pose((0, -15, 0), (0, 8.0, -1.0), (-25, 0, 0), (22, 15, 0), arm(70, 5, 10, -50), larm(-50, -40, 10), tuck)
    land = pose((0, -20, 0), (0, -6.0, 0), (-25, -5, 0), (22, 25, 0), arm(40, 15, 10, -70), larm(-40, -40, 20),
                ((1.0, 0, 5.0), (-0.5, 0, -3.0)))
    frames = {0.0: G, W["jump"] - 0.15: crouch, W["jump"]: crouch, W["jump"] + 0.15: air0, c1 - 0.06: air0,
              c1 + 0.04: cut1, c2 - 0.10: up2, c2 + 0.04: cut2, c3 - 0.12: up3, c3 + 0.04: cut3,
              W["land"]: land, W["land"] + 0.15: land, L: G}
    ff = posekeys(a, frames)

    def feet(t, s):
        off, p = interp_feet(ff, s, t)
        return off, p
    plant(a, fn=feet)
    cape_follow(a, 2.0)
    if echo:
        shade_echo(a, ECHO)
    return a


def guard_stance(m):
    """Guarda alta (apara): espada na horizontal diante do rosto, ponta para a frente. Laço."""
    L = GUARD_LEN
    a = m.anim("guard", L, loop=True)
    P = pose((0, -20, 0), (0, -1.6, 0), (-4, -5, 0), (4, 25, 0), arm(85, -10, 60, -105, 0, 0), larm(-10, -30, 30),
             ((1.5, 0, 3.0), (-1.0, 0, -3.0)))
    ff = posekeys(a, {0.0: P, L: P})
    a.add("sword", "rot", lambda t: V(0, 0, 1.5 * math.sin(TAU * t / L)))
    plant(a, ff)
    cape_follow(a)


def riposte(m):
    """Desvia para o lado e corta de volta (resposta da guarda): golpe em RIPOSTE['hit']."""
    L, h = RIPOSTE["L"], RIPOSTE["hit"]
    a = m.anim("riposte", L)
    P = pose((0, -20, 0), (0, -1.6, 0), (-4, -5, 0), (4, 25, 0), arm(85, -10, 60, -105, 0, 0), larm(-10, -30, 30),
             ((1.5, 0, 3.0), (-1.0, 0, -3.0)))
    side = pose((0, -35, -5), (1.5, -2.0, 0), (-4, -10, 0), (6, 40, 0), arm(140, 25, 30, -10), larm(-20, -40, 20),
                ((2.5, 0, 3.0), (0.5, 0, -3.0)))
    cut = pose((0, 15, 0), (1.0, -2.2, -1.5), (-16, 20, 0), (12, -20, 0), arm(45, -30, 10, -40, 0, -20),
               larm(-30, -40, 30), ((2.0, 0, 3.0), (0.0, 0, -5.0)))
    ff = posekeys(a, {0.0: P, h - 0.12: side, h: cut, h + 0.15: cut, L: guard()})
    plant(a, ff)
    cape_follow(a, 1.5)


def guard_broken(m):
    """A espada é jogada para cima, ele recua cambaleando com o braço aberto: a janela de 1,2 s."""
    L = GBROKEN_LEN
    a = m.anim("guard_broken", L)
    P = pose((0, -20, 0), (0, -1.6, 0), (-4, -5, 0), (4, 25, 0), arm(85, -10, 60, -105, 0, 0), larm(-10, -30, 30),
             ((1.5, 0, 3.0), (-1.0, 0, -3.0)))
    flung = pose((10, -10, 0), (0, -0.5, 2.0), (12, 0, 0), (-12, 10, 0), arm(170, 35, -5, 10), larm(-30, -70, 10),
                 ((1.5, 0, 5.0), (-1.0, 0, 0.0)))
    stagger = pose((6, -15, 4), (0, -1.5, 2.5), (8, -5, 0), (-6, 15, 0), arm(150, 45, 10, 0), larm(-20, -60, 20),
                   ((2.0, 0, 6.0), (-1.0, 0, 1.5)))
    ff = posekeys(a, {0.0: P, 0.12: flung, 0.55: stagger, 0.85: stagger, L: guard()})
    a.add("head", "rot", lambda t: V(0, 0, 6 * math.sin(TAU * t * 3) * pulse(t, 0.1, 0.3, 0.8, 1.0)))
    plant(a, ff)
    cape_follow(a, 1.8)


def pillar_leap(m, name="pillar_leap"):
    """Salto em arco e mergulho com a espada em ponta (o servidor faz o arco, do chão ou do alto de um pilar): agacha,
    salta em PLEAP['jump'], encolhe no alto, desce com a espada para baixo e crava em PLEAP['hit'] (o anel de chão)."""
    P_ = PLEAP
    L = P_["L"]
    a = m.anim(name, L)
    G = guard()
    crouch = pose((0, -10, 0), (0, -3.5, 0), (-20, -5, 0), (18, 10, 0), arm(120, 15, 40, -20), larm(-20, -40, 40),
                  FEET_GUARD)
    tuck = pose((25, 0, 0), (0, 0, 0), (-10, 0, 0), (-12, 0, 0), arm(170, 10, 30, 10), larm(150, -10, 30),
                ((0, 5.0, -1.0), (0, 5.0, -1.0)))
    dive = pose((-20, 0, 0), (0, 0, -1.0), (-25, 0, 0), (25, 0, 0), arm(60, -5, 10, -115), larm(55, 15, 10),
                ((0, 3.0, 3.0), (0, 4.0, 1.0)))
    stab = pose((0, 0, 0), (0, -6.0, -1.0), (-35, 0, 0), (30, 0, 0), arm(55, -8, 0, -120), larm(55, 15, 0),
                ((1.0, 0, 4.0), (-1.0, 0, -3.0)))
    pull = pose((0, -10, 0), (0, -3.0, 0), (-15, -5, 0), (12, 15, 0), arm(70, 0, 30, -60), larm(-10, -30, 30),
                FEET_GUARD)
    ff = posekeys(a, {0.0: G, P_["jump"] - 0.05: crouch, P_["jump"] + 0.1: tuck, P_["apex"]: tuck,
                      P_["hit"] - 0.15: dive, P_["hit"]: stab, P_["hit"] + 0.3: stab, 1.6: pull, L: G})
    plant(a, ff, reg=0.06)
    cape_follow(a, 2.0)
    a.add(["cape_1", "cape_2", "cape_3"], "rot", lambda t, i: V(-25 * pulse(t, P_["apex"], P_["hit"] - 0.1,
                                                                            P_["hit"], P_["hit"] + 0.2), 0, 0))
    return a


def pillar_hop(m):
    """Pulo para o alto de um pilar (ou de um pilar para outro): agacha, salta encolhido, pousa agachado no alto. O
    servidor faz o arco; termina agachado, na pose de onde sai o mergulho."""
    H = HOP
    L = H["L"]
    a = m.anim("pillar_hop", L)
    crouch = pose((0, -10, 0), (0, -3.5, 0), (-20, -5, 0), (18, 10, 0), arm(120, 15, 40, -20), larm(-20, -40, 40),
                  FEET_GUARD)
    tuck = pose((10, 0, 0), (0, 0, 0), (-10, 0, 0), (-6, 0, 0), arm(100, 20, 50, -30), larm(-40, -60, 30),
                ((0, 5.0, 0.0), (0, 6.0, -1.0)))
    ff = posekeys(a, {0.0: crouch, H["up"]: tuck, H["land"] - 0.08: tuck, H["land"]: crouch, L: crouch})
    plant(a, ff, reg=0.06)
    cape_follow(a, 2.0)


def pillar_ricochet(m, name="pillar_ricochet"):
    """De lado contra o pilar (o servidor encosta o corpo), agacha contra ele e dispara na horizontal: o corte
    atrasado acende em PRICO['cut']."""
    P_ = PRICO
    L = P_["L"]
    a = m.anim(name, L)
    G = guard()
    wall = pose((0, -30, 25), (0, 1.0, 1.0), (-15, -10, 0), (14, 35, -20), arm(-40, 15, 15, -60), larm(-10, -60, 20),
                ((1.0, 4.0, 4.0), (-0.5, 3.0, 1.0)))
    coil = pose((0, -35, 35), (0, 0.0, 2.0), (-25, -10, 0), (22, 40, -25), arm(-45, 20, 15, -60), larm(-10, -70, 20),
                ((1.0, 5.0, 5.0), (-0.5, 4.0, 2.0)))
    dash_p = pose((0, -10, 0), (0, -3.5, -3.0), (-30, 15, 0), (26, 0, 0), arm(55, 75, 0, -50, 0, 10),
                  larm(-50, -30, 10), ((1.0, 2.0, 6.0), (-0.5, 0, -6.0)))
    slide = pose((0, -5, 0), (0, -3.2, -1.0), (-22, 20, 0), (20, -10, 0), arm(60, 80, 0, -45, 0, 10),
                 larm(-40, -35, 15), ((1.5, 0, 4.0), (-1.0, 0, -5.5)))
    ff = posekeys(a, {0.0: wall, P_["push"] - 0.05: coil, P_["push"] + 0.06: dash_p, P_["dash1"]: slide,
                      P_["cut"]: slide, L: G})
    plant(a, ff, reg=0.06)
    cape_follow(a, 2.0)
    return a


# --- fase 2
def cross_cut(m):
    """Dois passos-relâmpago em X (o servidor gira e empurra entre eles); o X explode em CROSS['boom']."""
    C = CROSS
    L = C["L"]
    a = m.anim("cross_cut", L)
    G = guard()
    low = pose((0, -45, 0), (0, -3.0, 1.0), (-25, -10, 0), (22, 50, 0), arm(-40, 15, 15, -60), larm(-15, -25, 30),
               ((1.5, 0, 5.0), (-0.5, 0, -3.5)))
    dash_p = pose((0, -10, 0), (0, -3.5, -3.0), (-30, 15, 0), (26, 0, 0), arm(55, 75, 0, -50, 0, 10),
                  larm(-50, -30, 10), ((1.0, 2.0, 6.0), (-0.5, 0, -6.0)))
    slide = pose((0, -5, 0), (0, -3.2, -1.0), (-22, 20, 0), (20, -10, 0), arm(60, 80, 0, -45, 0, 10),
                 larm(-40, -35, 15), ((1.5, 0, 4.0), (-1.0, 0, -5.5)))
    # a segunda linha cruza a primeira: corta do outro lado (revés)
    low2 = pose((0, 30, 0), (0, -3.2, 1.0), (-25, 20, 0), (22, -30, 0), arm(70, -55, 55, -60), larm(-30, -40, 20),
                ((1.5, 0, 5.0), (-0.5, 0, -3.5)))
    slide2 = pose((0, -40, 0), (0, -3.4, -1.5), (-24, -20, 0), (22, 45, 0), arm(80, 50, 5, -40, 0, 30),
                  larm(-40, -50, 20), ((1.5, 0, 4.0), (-1.0, 0, -5.5)))
    flick = pose((0, -15, 0), (0, -2.0, 0), (-10, 5, 0), (10, 10, 0), arm(40, 50, 10, -70, 0, 0),
                 larm(-20, -30, 25), FEET_GUARD)
    (a0, a1), (b0, b1) = C["d1"], C["d2"]
    ff = posekeys(a, {0.0: G, 0.45: low, a0 - 0.04: low, a0 + 0.06: dash_p, a1: slide, b0 - 0.18: low2,
                      b0 - 0.02: low2, b1: slide2, C["boom"] - 0.05: slide2, C["boom"] + 0.15: flick, L: G})
    plant(a, ff)
    cape_follow(a, 2.0)
    shade_echo(a, ECHO)


def fissure(m):
    """Ergue a espada com as duas mãos e crava à frente (3 fendas em FISSURE['hit']); a sombra crava a dela
    0,5 s depois (mais 3 fendas)."""
    F = FISSURE
    L = F["L"]
    a = m.anim("fissure", L)
    G = guard()
    raise_ = pose((0, 0, 0), (0, -0.5, 0.5), (8, 0, 0), (-6, 0, 0), arm(170, -10, 10, 0), larm(170, 12, 10),
                  ((1.5, 0, 2.0), (-1.5, 0, -2.0)))
    stab = pose((0, 0, 0), (0, -5.0, -1.0), (-35, 0, 0), (30, 0, 0), arm(55, -10, 0, -110), larm(55, 12, 0),
                ((1.5, 0, 3.0), (-1.5, 0, -4.0)))
    ff = posekeys(a, {0.0: G, F["hit"] - 0.20: raise_, F["hit"] - 0.10: raise_, F["hit"]: stab,
                      F["shade"] + 0.15: stab, L: G})
    plant(a, ff)
    cape_follow(a, 1.6)
    shade_echo(a, F["shade"] - F["hit"])


def possession(m):
    """Troca 1→2: trava no meio do golpe, a cabeça cai de lado como se alguém a soltasse, os braços pendem; a sombra
    sobe (controlador de fase); ele endireita num tranco só em POSSESSION['snap']."""
    Pz = POSSESSION
    L = Pz["L"]
    a = m.anim("possession", L)
    G = guard()
    frozen = pose((0, -35, 0), (0, -1.0, 0), (-2, -15, 0), (4, 45, 0), arm(150, 20, 30, -10), larm(-10, -30, 20),
                  FEET_GUARD)
    limp = pose((0, -15, 0), (0, -2.5, 0.5), (-22, -5, 6), (-25, 10, 38), arm(5, 6, -10, -40), larm(5, -6, -10),
                ((1.0, 0, 2.5), (-0.5, 0, -2.0)))
    float_ = pose((0, -15, 0), (0, -1.0, 0.5), (-18, -5, 8), (-30, 15, 42), arm(8, 8, -10, -40), larm(8, -8, -10),
                  ((1.0, 0, 2.5), (-0.5, 0, -2.0)))
    snapped = edit(P_guard(lean=4), head={"rot": V(14, 22, -6)})
    ff = posekeys(a, {0.0: frozen, 0.25: frozen, Pz["hang"]: limp, Pz["rise"]: float_, Pz["snap"] - 0.02: float_,
                      Pz["snap"] + 0.08: snapped, L: G})
    # tremor fino enquanto pende
    a.add("head", "rot", lambda t: V(0, 0, 3 * math.sin(TAU * t * 9) * pulse(t, 0.5, 0.8, 2.2, 2.4)))
    plant(a, ff)
    cape_follow(a, 1.5)


def void_break(m):
    """Troca 2→3: a sombra puxa para cima (ponta dos pés), joga de joelhos e se solta (controlador de fase); ele
    levanta devagar, apoiado na espada."""
    Vd = VOID
    L = Vd["L"]
    a = m.anim("the_void", L)
    G = guard()
    lifted = pose((0, -10, 0), (0, 2.5, 0), (14, 0, 0), (-28, 0, 0), arm(165, 20, -5, -10), larm(165, -20, -5),
                  ((1.0, 2.5, 1.0), (-1.0, 2.5, -1.0)))
    knees = pose((0, -10, 0), (0, -8.0, 0), (-25, 0, 0), (-10, 0, 0), arm(40, -15, 10, -100), larm(30, 12, 20),
                 ((1.5, 0, 5.0), (-1.0, 0, -3.0)))
    rise = pose((0, -15, 0), (0, -4.0, 0), (-20, 0, 0), (10, 10, 0), arm(35, -12, 20, -100), larm(20, 10, 30),
                ((1.5, 0, 3.5), (-1.0, 0, -3.0)))
    ff = posekeys(a, {0.0: G, Vd["lift"]: lifted, Vd["drop"] - 0.05: lifted, Vd["drop"] + 0.12: knees,
                      Vd["up"]: knees, 3.2: rise, L: tired_guard()})
    a.add("body", "rot", lambda t: V(0, 0, 2.5 * math.sin(TAU * t * 7) * pulse(t, 0.8, 0.9, 1.5, 1.6)))
    plant(a, ff, reg=0.06)
    cape_follow(a, 1.8)


# --- fase 3 e fim
def tired_guard():
    return edit(P_guard(lean=6, crouch=1.6), arm_r={"rot": V(25, 0, 10)}, forearm_r={"rot": V(35, 0, 0)},
                sword={"rot": V(-25, 0, -10)}, chest={"rot": V(-12, -5, -4)}, head={"rot": V(8, 28, 4)})


def tired_idle(m):
    L = IDLE_LEN
    a = m.anim("tired_idle", L, loop=True)
    T = tired_guard()
    ff = posekeys(a, {0.0: T, L: T})
    breathe(a, L, 2.4, 2)
    a.add("arm_r", "rot", lambda t: V(-2 * math.sin(TAU * 2 * t / L), 0, 0))
    plant(a, ff)
    cape_follow(a)


def iai(m):
    """Embainha (a espada some na bainha), abaixa o corpo com a mão no punho e fica imóvel; no corte, um saque só
    e meia volta: fica de costas com a espada estendida (a janela) e volta à guarda."""
    I = IAI
    L = I["L"]
    a = m.anim("iai", L)
    T = tired_guard()
    sheathe = pose((0, -15, 0), (0, -1.5, 0), (-8, 10, 0), (8, 15, 0), arm(25, -45, 40, -70, 0, -20),
                   larm(20, 20, 40), FEET_GUARD)
    hold = pose((0, 40, 0), (0, -4.0, 0), (-18, 10, 0), (14, -48, 0), arm(30, -40, 50, -70),
                larm(20, 30, 50), ((2.0, 0, 3.0), (-1.5, 0, -5.0)))
    drawn = pose((0, -150, 0), (0, -4.5, -1.0), (-20, -20, 0), (16, 120, 0), arm(85, 70, 0, -45, 0, 0),
                 larm(-20, -60, 20), ((2.0, 0, 3.0), (-1.5, 0, -5.0)))
    ff = posekeys(a, {0.0: T, I["sheath"]: sheathe, I["sheath"] + 0.5: hold, I["cut"] - 0.02: hold,
                      I["cut"] + 0.10: drawn, 4.4: drawn, L: T})
    # a espada some dentro da bainha entre o embainhar e o saque
    a.keys("sword", "scale", {0.0: 1, I["sheath"] - 0.01: 1, I["sheath"]: 0, I["cut"] - 0.01: 0, I["cut"]: 1, L: 1},
           "step")
    a.add("chest", "rot", lambda t: V(0.8 * math.sin(TAU * t / 1.2) * pulse(t, 0.9, 1.1, 2.9, 3.0), 0, 0))
    plant(a, ff)
    cape_follow(a, 2.0)


def perch_pose():
    return pose((0, 0, 0), (0, -0.3, 0), (-6, 0, 0), (-22, 0, 0), arm(28, -28, 42, -118, 0, 20), larm(28, 28, 42),
                ((0.3, 0, 0), (-0.3, 0, 0)))


def perch(m):
    """À espera (dormente): de pé, espada cravada à frente, as duas mãos no pomo, cabeça baixa."""
    a = m.anim("perch", 4.0, loop=True)
    P = perch_pose()
    ff = posekeys(a, {0.0: P, 4.0: P})
    breathe(a, 4.0, 0.6, 1)
    plant(a, ff)


def wake(m):
    """Levanta a cabeça, arranca a espada do chão, ergue-a diante do rosto (saudação), reverência curta, guarda."""
    W = WAKE
    L = W["L"]
    a = m.anim("wake", L)
    P = perch_pose()
    look = edit(P, head={"rot": V(4, 0, 0)})
    pulled = pose((0, -10, 0), (0, -0.5, 0), (-2, -5, 0), (2, 10, 0), arm(40, 10, 40, -40), larm(0, -10, 10),
                  ((0.3, 0, 0), (-0.3, 0, 0)))
    salute = pose((0, 0, 0), (0, 0, 0), (2, 0, 0), (2, 0, 0), arm(55, -22, 85, -20, 0, 5), larm(0, -6, 5),
                  ((0.3, 0, 0), (-0.3, 0, 0)))
    bow = pose((0, 0, 0), (0, -0.5, 0.5), (-22, 0, 0), (-14, 0, 0), arm(30, -20, 70, -10, 0, 5), larm(-10, -6, 10),
               ((0.3, 0, 0), (-0.3, 0, 0)))
    ff = posekeys(a, {0.0: P, W["lift"]: look, 1.05: pulled, W["salute"]: salute, W["bow"] - 0.2: salute,
                      W["bow"]: bow, W["bow"] + 0.3: bow, L: guard()})
    plant(a, ff)
    cape_follow(a)


def kneel(m):
    """Fim: dois passos sem firmeza, a espada escorrega e crava, cai de joelhos com as mãos no pomo (a pose do
    perch, ajoelhado), cabeça baixa. Termina parado; o laço 'defeated' segura a pose."""
    L = KNEEL_LEN
    a = m.anim("kneel", L)
    T = tired_guard()
    step = edit(T, body={"rot": V(4, -10, 6), "pos": V(0, -1.5, 0)}, head={"rot": V(-10, 10, 10)},
                _feet={"r": (1.5, 0, 1.0), "l": (-1.0, 0, -2.0)})
    plant_s = pose((0, 0, 0), (0, -2.0, 0), (-15, 0, 0), (-15, 0, 0), arm(40, -20, 40, -120, 0, 15), larm(20, 10, 30),
                   ((1.0, 0, 1.0), (-1.0, 0, -1.0)))
    knelt = kneel_pose()
    ff = posekeys(a, {0.0: T, 0.5: step, 1.0: T, 1.4: plant_s, 2.2: knelt, L: knelt})
    plant(a, ff, reg=0.06)
    cape_follow(a, 1.4)


def kneel_pose():
    return pose((0, 0, 0), (0, -7.0, 0), (-10, 0, 0), (-25, 0, 0), arm(40, -26, 45, -125, 0, 20), larm(40, 26, 45),
                ((1.0, 0, 5.0), (-1.0, 0, -3.5)))


def defeated(m):
    a = m.anim("defeated", 4.0, loop=True)
    P = kneel_pose()
    ff = posekeys(a, {0.0: P, 4.0: P})
    breathe(a, 4.0, 1.0, 1)
    plant(a, ff, reg=0.06)


# --- controlador de fase (por cima do corpo): a sombra aparece, ondula e se solta
def shade_wave(a, L, amp=1.0):
    """Penacho em onda viajante; a sombra respira e flutua."""
    k = max(1, round(L / 1.4))
    for i in range(4):
        a.add(f"shade_plume_{i + 1}", "rot",
              lambda t, i=i: V(amp * (7 + 2 * i) * math.sin(TAU * k * t / L - 0.9 * i), amp * 6 * math.sin(TAU * k * t / L - 0.9 * i + 1.2), 0))
    a.add("shade_root", "pos", lambda t: V(0, 0.6 * math.sin(TAU * t / L), 0))
    # tranco de cabeça: uma vez por volta, rápido, como fio puxado
    twitch = lambda t: pulse((t / L) % 1.0, 0.62, 0.64, 0.68, 0.74)
    a.add("shade_head", "rot", lambda t: V(1.5 * math.sin(TAU * t / L + 1.0), 6 * twitch(t), 16 * twitch(t)))
    a.add("shade_jaw", "rot", lambda t: V(-12 - 10 * (0.5 + 0.5 * math.sin(TAU * k * t / L * 0.5 + 0.3)), 0, 0))
    # a capa ondula como pano dentro d'água: onda viajante que desce pelas faixas
    for name, segs in (("c", 5), ("l", 4), ("r", 4)):
        for i in range(segs):
            ph = 0.9 * i + (0.0 if name == "c" else 1.3 if name == "l" else 2.1)
            a.add(f"shade_cloak_{name}{i + 1}", "rot",
                  lambda t, ph=ph, i=i: V(amp * (4 + 2 * i) * math.sin(TAU * k * t / L - ph),
                                          0, amp * 2.5 * math.sin(TAU * k * t / L - ph + 1.7)))
    for j in range(3):
        for i in range(3):
            ph = 0.8 * i + 1.1 * j
            a.add(f"shade_tatter_{j + 1}_{i + 1}", "rot",
                  lambda t, ph=ph, i=i: V(-amp * (4 + 3 * i) * math.sin(TAU * k * t / L - ph), 0,
                                          amp * 3 * math.sin(TAU * k * t / L - ph + 0.8)))
    # tentáculos se contorcendo, cada um no seu tempo
    for j in range(4):
        for i in range(5):
            ph = 0.7 * i + 1.7 * j
            a.add(f"shade_tendril_{j + 1}_{i + 1}", "rot",
                  lambda t, ph=ph, i=i: V(amp * (6 + 2 * i) * math.sin(TAU * k * t / L - ph), 0,
                                          amp * (5 + 2 * i) * math.sin(TAU * k * t / L * 1.0 - ph + 1.3)))


def phase_anims(m):
    a = m.anim("phase1", 2.0, loop=True)
    a.keys("shade_root", "scale", {0.0: 0, 2.0: 0})
    Pz = POSSESSION
    a = m.anim("phase_break2", Pz["L"])
    a.keys("shade_root", "scale", {0.0: 0, 0.55: 0, Pz["rise"]: 0.9, Pz["snap"]: 1.0, Pz["L"]: 1.0}, "inout")
    a.keys("shade_root", "pos", {0.0: V(0, -24, 4), 0.55: V(0, -24, 4), Pz["rise"]: V(0, -3, 1), Pz["snap"]: V(0, 1, 0),
                                 Pz["L"]: V(0, 0, 0)}, "inout")
    a.keys("shade_head", "rot", {0.0: V(0, 0, 0), Pz["rise"]: V(-25, 0, 0), Pz["snap"]: V(10, 0, 0),
                                 Pz["L"]: V(0, 0, 0)}, "inout")
    shade_wave(a, Pz["L"], 1.2)
    a = m.anim("phase2", 2.8, loop=True)
    shade_wave(a, 2.8)
    Vd = VOID
    a = m.anim("phase_break3", Vd["L"])
    a.keys("shade_root", "pos", {0.0: V(0, 0, 0), Vd["lift"]: V(0, 6, 0), Vd["drop"]: V(0, 8, 2),
                                 Vd["up"]: V(0, 30, 6), Vd["L"]: V(0, 40, 6)}, "inout")
    a.keys("shade_root", "scale", {0.0: 1, Vd["up"]: 1, Vd["L"]: 0}, "inout")
    shade_wave(a, Vd["L"], 1.6)
    a = m.anim("phase3", 2.0, loop=True)
    a.keys("shade_root", "scale", {0.0: 0, 2.0: 0})


def animate(m):
    idle(m)
    walk(m)
    run(m)
    strafe(m, "l")
    strafe(m, "r")
    backstep(m)
    hurt(m)
    perch(m)
    wake(m)
    combo(m, "combo_thrust", "thrust")
    combo(m, "combo_sweep", "sweep")
    delayed_cut(m)
    wind_fan(m)
    guard_stance(m)
    riposte(m)
    guard_broken(m)
    pillar_leap(m)
    pillar_hop(m)
    pillar_ricochet(m)
    # fase 2: os mesmos golpes com o Eco da Sombra, e os novos
    combo(m, "combo_thrust_echo", "thrust", echo=True)
    combo(m, "combo_sweep_echo", "sweep", echo=True)
    wind_fan(m, "wind_fan_echo", echo=True)
    possession(m)
    cross_cut(m)
    fissure(m)
    # fase 3 e fim
    void_break(m)
    tired_idle(m)
    iai(m)
    kneel(m)
    defeated(m)
    phase_anims(m)


# =================================================================================== comportamento
# Campos do motor que já existem: attacks (hits, lunges, sound), phases, dormant, dangle, gaits.
# Campos NOVOS ficam em model.boss (Java do bloco 1: duel, moves[*].dash/dashes/line_hits/sounds/line_marker,
# phases em lista, translucent; blocos 2 e 3: projectiles, fissures, guard, pillar, scars, summon, shade_entity,
# memory_bite, iai, lines, music, defeat). Ver a ficha, seção "Java novo".
def snd(name, volume=1.0, pitch=1.0, jitter=0.05):
    return {"sound": name if ":" in name else f"minecraft:{name}", "volume": volume, "pitch": pitch,
            "pitch_jitter": jitter}


def dust(rgb, size=1.0):
    return {"type": "minecraft:dust", "color": [c / 255 for c in rgb], "scale": size}


SWING = lambda p=1.0: snd("entity.player.attack.sweep", 1.2, p, 0.08)
CLANG = lambda p=1.0: snd("entity.player.attack.strong", 1.0, p, 0.06)
SCRAPE = snd("block.grindstone.use", 1.4, 0.7, 0.05)
SHEATH = snd("item.armor.equip_chain", 1.6, 1.5, 0.03)
CUT_LINE = snd("item.trident.riptide_1", 1.4, 1.6, 0.05)
# sons sintetizados (art/forge/mobs/fallen_champion_sounds.py): o sussurro invertido, a caixinha, o coração
WHISPER = snd("oldstories:fx.champion_whisper", 1.6, 1.0, 0.05)
WHISPERS = snd("oldstories:fx.champion_whispers", 2.0, 1.0, 0.0)
HEART = snd("oldstories:fx.champion_heartbeat", 1.8, 1.0, 0.0)
NOTE = lambda i: snd(f"oldstories:fx.champion_iai_{i}", 2.2, 1.0, 0.0)
SPARK = [{"particle": {"type": "minecraft:crit"}, "count": 10, "offset": [0, 1.1, -0.9], "spread": [0.5, 0.4, 0.5],
          "speed": 0.3}]
SWEEP_FX = [{"particle": {"type": "minecraft:sweep_attack"}, "count": 1, "offset": [0, 1.1, -1.3]}]
SHADE_FX = [{"particle": dust((150, 110, 150), 1.6), "count": 18, "offset": [0, 2.2, -1.8], "spread": [1.4, 0.8, 1.4]}]


def hit(t, dmg, reach, arc, kb=0.2, sound=None, fx=None, **kw):
    h = {"tick": hit_tick(t), "damage": dmg, "reach": reach, "arc": arc, "knockback": kb}
    if sound:
        h["sound"] = sound
    if fx:
        h["particles"] = fx
    h.update(kw)
    return h


def combo_attack(name, final, echo, mul=1.0):
    h1, h2 = COMBO_HITS[0], COMBO_HITS[1]
    h3 = COMBO_HITS[2] if final == "thrust" else SWEEP_HIT
    hits = [hit(h1, 0.6 * mul, 1.6, 110, 0.15, SWING(1.15), SWEEP_FX, lock_ticks=4),
            hit(h2, 0.6 * mul, 1.6, 110, 0.15, SWING(1.0), SWEEP_FX)]
    if final == "thrust":
        hits.append(hit(h3, 1.1 * mul, 3.2, 40, 0.5, CLANG(0.9), SPARK))
    else:
        hits.append(hit(h3, 1.0 * mul, 2.4, 360, 0.6, SWING(0.8), SWEEP_FX, aoe=True))
    lunges = [{"tick": hit_tick(h1) - 2, "forward": 0.25}, {"tick": hit_tick(h2) - 2, "forward": 0.2},
              {"tick": hit_tick(h3) - 2, "forward": 0.55 if final == "thrust" else 0.15}]
    if echo:
        # a sombra repete os três golpes ECHO depois, com o alcance dela
        for t0, base in ((h1, 0.8), (h2, 0.8), (h3, 0.8)):
            hits.append(hit(t0 + ECHO, base * mul, 3.6, 140, 0.35, snd("entity.warden.attack_impact", 1.2, 1.3),
                            SHADE_FX, aoe=True))
    return {"anim": name, "weight": 3.0, "min_range": 0.0, "max_range": 2.6,
            "length_ticks": ticks(COMBO_LEN + (ECHO if echo else 0.0)),
            "cooldown_ticks": 16, "turn_speed": 22, "hits": hits, "lunges": lunges}


def dash_move(lock, t0, t1, cut, dist=9.0, width=0.8, dmg=1.6, extra_sounds=()):
    return {"dash": {"lock_tick": hit_tick(lock), "start_tick": hit_tick(t0), "end_tick": hit_tick(t1),
                     "distance": dist, "overshoot": 2.0},
            "line_marker": {"from_tick": hit_tick(DCUT["line"]), "to_tick": hit_tick(cut),
                            "particle": dust((235, 225, 210), 0.7), "spacing": 0.5, "every_ticks": 2},
            "line_hits": [{"tick": hit_tick(cut), "dash": 0, "width": width, "damage": dmg, "knockback": 0.3,
                           "sound": CUT_LINE,
                           "particles": [{"particle": {"type": "minecraft:sweep_attack"}, "count": 1}]}],
            "sounds": [{"tick": hit_tick(DCUT["line"]), **SCRAPE}, {"tick": hit_tick(t0) - 2, **SHEATH},
                       *extra_sounds]}


LINES = [
    # (evento, atraso em s, voz, chave, texto pt, texto en, grupo)
    ("wake", 0.4, "champion", "wake_1", "Chegaste tarde.", "You came late.", 0),
    ("wake", 1.9, "champion", "wake_2", "Chegamos todos tarde. Em guarda.", "We all came late. En garde.", 0),
    ("first_parry", 0.3, "champion", "parry", "A mão cai antes do golpe. Corrige.",
     "Your hand drops before the blow. Fix it.", 0),
    ("first_big_hit", 0.5, "champion", "big_hit", "Bom. Ela teria gostado de ver isto.",
     "Good. She would have liked to see this.", 0),
    ("phase2", 0.5, "champion", "p2_1", "Não... agora não. Ainda não terminei.", "No... not now. I'm not done yet.", 0),
    ("phase2", 1.8, "entity", "p2_2", "Terminaste há muito, campeão. Eu só seguro a dor longe de ti.",
     "You were done long ago, champion. I only keep the pain away from you.", 0),
    ("phase2", 3.2, "entity", "p2_3", "Ele não lembra por que luta. Eu lembro por ele.",
     "He doesn't remember why he fights. I remember for him.", 0),
    ("summon", 0.2, "entity", "summon_1", "Olha, campeão. Eles também voltaram.", "Look, champion. They came back too.", 0),
    ("summon", 2.2, "champion", "summon_2", "...perdoem-me.", "...forgive me.", 0),
    ("phase3", 0.6, "entity", "p3", "Tu também tens um vão, tocado. Que gosto terá?",
     "You have a hollow too, touched one. What will it taste like?", 0),
    ("iai_first", 1.0, "champion", "iai_q", "Essa canção... quem cantava essa canção?",
     "That song... who used to sing that song?", 0),
    ("iai_first", 2.6, "entity", "iai_a", "Ninguém. Nunca houve canção.", "No one. There never was a song.", 0),
    ("iai", 0.8, "champion", "iai_1", "Um corte. Só mais um.", "One cut. Just one more.", 1),
    ("iai", 0.8, "champion", "iai_2", "Mais um e paro.", "One more and I stop.", 1),
    ("defeat", 2.4, "champion", "defeat", "...ela tinha uma fita azul.", "...she had a blue ribbon.", 0),
    ("defeat", 3.6, "entity", "defeat_scream", "§k~~~~~~~~~~~~", "§k~~~~~~~~~~~~", 0),
]


def lines_json():
    out = []
    for ev, delay, voice, key, pt, en, group in LINES:
        e = {"event": ev, "delay_ticks": round(delay * 20), "ticks": 70, "voice": voice,
             "key": f"oldstories.boss.fallen_champion.{key}"}
        if group:
            e["group"] = group
            e["once"] = False
        if ev == "iai_first":
            # a pergunta só vem no primeiro Iai; nos seguintes, a fala que alterna
            pass
        if voice == "entity":
            e["sound"] = WHISPER
        out.append(e)
    return out


def lang_entries():
    pt, en = {}, {}
    for ev, delay, voice, key, tpt, ten, group in LINES:
        pt[f"oldstories.boss.fallen_champion.{key}"] = tpt
        en[f"oldstories.boss.fallen_champion.{key}"] = ten
    pt["effect.oldstories.forgetting"] = "Esquecimento"
    en["effect.oldstories.forgetting"] = "Forgetting"
    return {"pt_br": pt, "en_us": en}


def mob_json(ident):
    atk, moves = [], {}
    for echo in (False, True):
        sfx = "_echo" if echo else ""
        mul = 1.15 if echo else 1.0
        atk.append(combo_attack(f"combo_thrust{sfx}", "thrust", echo, mul))
        atk.append(combo_attack(f"combo_sweep{sfx}", "sweep", echo, mul))
        if echo:
            # a lâmina de fumaça da sombra deixa riscos suspensos que explodem 1 s depois
            for name, h3 in (("combo_thrust_echo", COMBO_HITS[2]), ("combo_sweep_echo", SWEEP_HIT)):
                moves[name] = {"scars": [
                    {"tick": hit_tick(COMBO_HITS[0] + ECHO), "count": 2, "radius": 3.0, "spread_deg": 60,
                     "height": 1.4, "delay_ticks": 20, "blast_radius": 1.5, "damage": 0.6},
                    {"tick": hit_tick(h3 + ECHO), "count": 3, "radius": 3.5, "spread_deg": 90,
                     "height": 1.2, "delay_ticks": 20, "blast_radius": 1.5, "damage": 0.6}],
                    "sounds": [{"tick": hit_tick(t + ECHO) - 10, **WHISPER} for t in (COMBO_HITS[0], COMBO_HITS[1], h3)]}
    # corte atrasado: o hit comum é só o esbarrão do passo; o dano de verdade é a linha (boss.moves)
    atk.append({"anim": "delayed_cut", "weight": 2.2, "min_range": 2.0, "max_range": 9.0,
                "length_ticks": ticks(DCUT["L"]), "cooldown_ticks": 24, "turn_speed": 30,
                "hits": [hit(DCUT["dash0"] + 0.05, 0.4, 0.6, 360, 0.4, once=True)]})
    moves["delayed_cut"] = dash_move(DCUT["lock"], DCUT["dash0"], DCUT["dash1"], DCUT["cut"])
    # leque de vento: os crescentes são do bloco 2 (boss.moves.projectiles); até lá, um corte curto no pouso
    for echo in (False, True):
        name = "wind_fan_echo" if echo else "wind_fan"
        atk.append({"anim": name, "weight": 1.6, "min_range": 3.0, "max_range": 12.0,
                    "length_ticks": ticks(WFAN["L"]), "cooldown_ticks": 30, "recharge_ticks": 120, "turn_speed": 24,
                    "sound": snd("entity.breeze.charge", 1.6, 0.9),
                    "hits": [hit(WFAN["land"], 0.6, 1.4, 360, 0.5, snd("entity.generic.small_fall", 1.4, 0.6),
                                 aoe=True)]})
        fans = [(WFAN["cuts"][0], 3, 40, 14.0), (WFAN["cuts"][1], 5, 70, 14.0), (WFAN["cuts"][2], 1, 0, 22.0)]
        proj = [{"tick": hit_tick(t), "count": n, "spread_deg": sp, "speed": v, "range": 14.0, "damage": 0.5,
                 "width": 1.2, "sound": snd("entity.breeze.shoot", 1.4, 1.3 if n == 1 else 1.0)}
                for t, n, sp, v in fans]
        if echo:
            # as da sombra: leque mais aberto, de fumaça violeta
            proj += [dict(p, tick=p["tick"] + ticks(ECHO), spread_deg=p["spread_deg"] * 1.4 + 10,
                          sound=snd("entity.warden.attack_impact", 1.0, 1.5),
                          particles=[{"particle": dust((150, 90, 150), 1.4), "count": 3, "spread": [0.4, 0.15, 0.4]},
                                     {"particle": {"type": "minecraft:sweep_attack"}, "count": 1}])
                     for p in list(proj)]
        moves[name] = {"projectiles": proj}
    # guarda e resposta: bloco 2 (o Java entra na guarda sozinho; "riposte" não é sorteado como golpe)
    # guarda e resposta: a guarda não é sorteada (o duelista entra nela sozinho); a resposta só sai depois de aparar
    atk.append({"anim": "riposte", "weight": 0.01, "min_range": 0.0, "max_range": 2.4,
                "length_ticks": ticks(RIPOSTE["L"]), "cooldown_ticks": 10, "turn_speed": 40,
                "hits": [hit(RIPOSTE["hit"], 1.2, 1.6, 90, 0.4, CLANG(1.1), SPARK)]})
    # pilares: com pilar por perto ele corre até lá (e sobe, e pula de pilar em pilar); sem pilar, sai do chão
    atk.append({"anim": "pillar_leap", "weight": 1.4, "min_range": 3.0, "max_range": 12.0,
                "length_ticks": ticks(PLEAP["L"]), "cooldown_ticks": 30, "recharge_ticks": 160, "turn_speed": 30,
                "hits": [hit(PLEAP["hit"], 1.4, 3.0, 360, 1.0, snd("entity.generic.explode", 1.2, 0.7), aoe=True,
                             lift=0.35)]})
    moves["pillar_leap"] = {
        "leap": {"lock_tick": hit_tick(PLEAP["lock"]), "start_tick": hit_tick(PLEAP["jump"]),
                 "land_tick": hit_tick(PLEAP["hit"]), "height": 3.0, "land_fx": "oldstories:gargoyle_slam"},
        "pillar": {"mode": "leap", "search_radius": 10.0, "min_height": 3, "max_hops": 2,
                   "hop_ticks": ticks(HOP["land"]), "hop_anim": "pillar_hop",
                   "hop_sound": snd("block.stone.step", 1.6, 0.75)},
        "sounds": [{"tick": hit_tick(PLEAP["jump"]), **snd("entity.player.attack.sweep", 1.0, 0.6)},
                   {"tick": hit_tick(PLEAP["hit"]), **snd("block.stone.break", 2.0, 0.6)}]}
    atk.append({"anim": "pillar_ricochet", "weight": 1.2, "min_range": 3.0, "max_range": 12.0,
                "length_ticks": ticks(PRICO["L"]), "cooldown_ticks": 24, "recharge_ticks": 140, "turn_speed": 30,
                "hits": [hit(PRICO["dash1"], 0.4, 0.6, 360, 0.4, once=True)]})
    moves["pillar_ricochet"] = {**dash_move(PRICO["push"] - 0.1, PRICO["push"], PRICO["dash1"], PRICO["cut"],
                                            dmg=1.4),
                                "pillar": {"mode": "ricochet", "search_radius": 10.0, "min_height": 3}}
    # fase 2
    atk.append({"anim": "cross_cut", "weight": 2.6, "min_range": 2.0, "max_range": 9.0,
                "length_ticks": ticks(CROSS["L"]), "cooldown_ticks": 26, "recharge_ticks": 100, "turn_speed": 30,
                "hits": [hit(CROSS["d1"][0] + 0.05, 0.4, 0.6, 360, 0.4, once=True)]})
    (a0, a1), (b0, b1) = CROSS["d1"], CROSS["d2"]
    moves["cross_cut"] = {
        "dashes": [{"lock_tick": hit_tick(0.55), "start_tick": hit_tick(a0), "end_tick": hit_tick(a1),
                    "distance": 9.0, "overshoot": 2.0},
                   # o segundo cruza o primeiro: mira de novo no alvo, de lado
                   {"lock_tick": hit_tick(b0 - 0.15), "start_tick": hit_tick(b0), "end_tick": hit_tick(b1),
                    "distance": 9.0, "overshoot": 2.0, "cross": True}],
        "line_marker": {"from_tick": hit_tick(0.45), "to_tick": hit_tick(CROSS["boom"]),
                        "particle": dust((200, 120, 190), 0.8), "spacing": 0.5, "every_ticks": 2},
        "line_hits": [{"tick": hit_tick(CROSS["boom"]), "dash": i, "width": 0.9, "damage": 1.0, "knockback": 0.4,
                       "sound": snd("entity.warden.sonic_boom", 0.8, 1.6),
                       "particles": [{"particle": dust((200, 90, 180), 1.4), "count": 2}]} for i in (0, 1)],
        "sounds": [{"tick": hit_tick(0.45), **SCRAPE}, {"tick": hit_tick(a0) - 2, **SHEATH},
                   {"tick": hit_tick(b0) - 2, **SHEATH}, {"tick": hit_tick(CROSS["boom"]) - 10, **WHISPER}]}
    atk.append({"anim": "fissure", "weight": 1.8, "min_range": 2.0, "max_range": 12.0,
                "length_ticks": ticks(FISSURE["L"]), "cooldown_ticks": 26, "recharge_ticks": 120, "turn_speed": 26,
                "sound": snd("block.deepslate.break", 1.6, 0.5),
                "hits": [hit(FISSURE["hit"], 0.8, 1.6, 120, 0.6, snd("block.deepslate.break", 2.0, 0.6), aoe=True)]})
    moves["fissure"] = {"fissures": [
        {"tick": hit_tick(FISSURE["hit"]), "count": 3, "spread_deg": 60, "offset_deg": 0, "range": 12.0,
         "speed": 10.0, "width": 0.9, "damage": 0.9, "knockback": 0.4,
         "sound": snd("block.deepslate.break", 2.0, 0.5)},
        {"tick": hit_tick(FISSURE["shade"]), "count": 3, "spread_deg": 60, "offset_deg": 15, "range": 12.0,
         "speed": 10.0, "width": 0.9, "damage": 0.9, "knockback": 0.4,
         "sound": snd("block.deepslate.break", 2.0, 0.4)}]}
    # fase 3: o Iai (bloco 3: raio seguro e silêncio; as notas já tocam)
    notes = [(0.6, 1), (1.1, 2), (1.6, 3), (2.1, 4), (2.55, 5), (IAI["cut"], 6)]       # 6 notas, cada vez mais espaçadas
    atk.append({"anim": "iai", "weight": 3.0, "min_range": 0.0, "max_range": 24.0,
                "length_ticks": ticks(IAI["L"]), "cooldown_ticks": 20, "recharge_ticks": 500, "turn_speed": 10,
                "hits": [hit(IAI["cut"], 2.2, 24.0, 360, 1.2, snd("entity.player.attack.sweep", 2.0, 0.5),
                             SWEEP_FX, aoe=True)]})
    moves["iai"] = {"iai": {"safe_radius": 2.0, "silence_from_tick": hit_tick(IAI["sheath"]),
                            "silence_to_tick": hit_tick(IAI["cut"]), "uninterruptible": True},
                    "sounds": [{"tick": hit_tick(IAI["sheath"]), **SHEATH},
                               *[{"tick": hit_tick(t), **NOTE(p)} for t, p in notes],
                               *[{"tick": hit_tick(t + 0.25), **HEART} for t, _ in notes[:-1]]]}

    phase2 = [f"{n}_echo" for n in ("combo_thrust", "combo_sweep")] + ["wind_fan_echo", "cross_cut", "fissure"]
    phase_common = lambda: {"push_radius": 4.0, "push_strength": 1.0}
    return {
        "name": MOB_NAME, "level": 15, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "health": 1500, "damage": 20, "defense": 14, "resistance": 8, "evasion": 0.05,
        "speed": 0.30, "follow_range": 40, "xp": 1500, "coins_min": 80, "coins_max": 140,
        "sounds": {"hurt": snd("entity.player.hurt", 1.0, 0.8, 0.08), "death": snd("entity.player.death", 1.0, 0.7)},
        "movement": {"stroll": 0.75, "chase": 1.2, "return_home": 1.0},
        "model": {
            "geo": f"oldstories:{ident}", "width": 0.8, "height": 2.0, "hurt_ticks": ticks(HURT_LEN),
            "attacks": atk,
            "dormant": {"wake_range": 10, "wake_height": 6, "wake_on_damage": True, "wake_anim": "wake",
                        "wake_ticks": ticks(WAKE["L"]), "rest_ticks": 400, "rest_anim": "wake",
                        "rest_anim_ticks": 20, "leash_range": 40, "regen_per_second": 0.05,
                        "wake_sound": snd("block.grindstone.use", 1.2, 0.6),
                        "wake_timed_sounds": [{"tick": hit_tick(1.0), **snd("item.armor.equip_iron", 1.5, 0.8)},
                                              {"tick": hit_tick(WAKE["salute"]), **CLANG(1.6)}]},
            "dangle": [{"bones": ["ribbon"], "dir": [0, -1, 0], "gain": 10.0, "max_deg": 70, "stiffness": 30,
                        "damping": 3.5}],
            "boss": {
                "translucent": {"bone_prefix": "shade_", "alpha": 0.55},
                "guard": {"anim": "guard", "riposte": "riposte", "broken_anim": "guard_broken",
                          "max_ticks": 40, "cooldown_ticks": 200, "chance": 0.35, "range": 4.0,
                          "broken_ticks": ticks(GBROKEN_LEN), "broken_damage_mul": 1.25, "riposte_delay": 5,
                          "enter_sound": snd("block.anvil.place", 0.6, 2.0),
                          "parry_sound": snd("block.anvil.land", 0.8, 1.8),
                          "break_sound": snd("item.shield.break", 1.2, 0.7),
                          "parry_particles": [{"particle": {"type": "minecraft:crit"}, "count": 14,
                                               "offset": [0, 1.4, -0.8], "spread": [0.3, 0.3, 0.3], "speed": 0.4},
                                              {"particle": {"type": "minecraft:electric_spark"}, "count": 6,
                                               "offset": [0, 1.4, -0.8], "spread": [0.2, 0.2, 0.2], "speed": 0.2}]},
                "duel": {"min_distance": 3.0, "max_distance": 5.0, "strafe_speed": 0.75,
                         "strafe_ticks_min": 25, "strafe_ticks_max": 60,
                         "strafe_left": "strafe_l", "strafe_right": "strafe_r",
                         "backstep_anim": "backstep", "backstep_ticks": ticks(BACKSTEP_LEN), "backstep_push": 0.75,
                         "backstep_after_hits": 2, "backstep_window_ticks": 40, "backstep_cooldown_ticks": 60},
                "phases": [
                    {"health_fraction": 0.60, "transition_anim": "possession",
                     "transition_ticks": ticks(POSSESSION["L"]),
                     "texture": f"oldstories:textures/entity/{ident}_p2.png",
                     "idle_anim": "idle", "locked_attacks": phase2,
                     "retired_attacks": ["combo_thrust", "combo_sweep", "wind_fan"], "cooldown_mul": 0.75,
                     "damage_mul": 1.15, "opener": "cross_cut",
                     "start_sounds": [WHISPERS, snd("ambient.soul_sand_valley.mood", 2.0, 0.8)],
                     "summon": {"mob": "oldstories:faceless_soldier", "count": 4, "radius": 6.0, "delay_ticks": 10},
                     "burst_tick": hit_tick(POSSESSION["snap"]),
                     "burst_sounds": [snd("entity.warden.roar", 2.0, 1.4), snd("entity.wither.spawn", 0.8, 1.6)],
                     "burst_particles": [{"particle": dust((170, 120, 170), 2.0), "count": 60, "offset": [0, 2.5, 0.4],
                                          "spread": [1.2, 1.4, 1.2], "speed": 0.1}],
                     **phase_common()},
                    {"health_fraction": 0.25, "transition_anim": "the_void", "transition_ticks": ticks(VOID["L"]),
                     "texture": f"oldstories:textures/entity/{ident}_p3.png",
                     "idle_anim": "tired_idle", "locked_attacks": ["iai"],
                     "retired_attacks": phase2[:2] + ["wind_fan_echo", "cross_cut", "fissure"],
                     "restore_attacks": ["combo_thrust", "combo_sweep"],
                     "cooldown_mul": 0.9, "damage_mul": 1.0, "opener": "iai",
                     "start_sounds": [HEART, WHISPERS],
                     "burst_tick": hit_tick(VOID["drop"]),
                     "burst_sounds": [snd("entity.warden.sonic_boom", 1.0, 0.6), snd("entity.player.hurt", 1.0, 0.6)],
                     "burst_particles": [{"particle": dust((90, 40, 90), 2.2), "count": 80, "offset": [0, 3.0, 0.4],
                                          "spread": [1.0, 2.0, 1.0], "speed": 0.15}],
                     "shade_entity": "oldstories:champion_shade", **phase_common()},
                ],
                "moves": moves,
                "defeat": {"anim": "kneel", "anim_ticks": ticks(KNEEL_LEN), "loop_anim": "defeated",
                           "fact": "fallen_champion_defeated", "credit_range": 40,
                           "sounds": [WHISPERS, snd("entity.warden.sonic_boom", 0.7, 0.5)],
                           "particles": [{"particle": dust((90, 40, 90), 2.2), "count": 80, "offset": [0, 3.0, 0.4],
                                          "spread": [1.0, 2.0, 1.0], "speed": 0.2}]},
                "music": {"tracks": [f"oldstories:fx.champion_music_{i}" for i in (1, 2, 3)], "range": 40,
                          "finale": "oldstories:fx.champion_finale"},
                "lines": lines_json(),
            },
        },
    }
