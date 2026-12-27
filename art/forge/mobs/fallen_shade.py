"""A sombra do Campeão Caído (R1 da reforma, docs/CAMPEAO_REFORMA.md): kit usado pelo campeão (presa às costas dele na
fase 2) e pela `champion_shade` (solta na fase 3).

O primeiro teste reprovou a sombra antiga: "quadrada", pouco macabra, z-fighting, e translúcida (quebrava nos
shaders). Esta é "o herói esvaziado":
- **opaca** (nada translúcido); o fantasmagórico vem da silhueta rasgada, do contraste e, depois, da fumaça V2 (R5);
- **contraste de valor:** os cascos da armadura da estátua são claros (pedra-metal pálida, gravada) e estão partidos
  sobre um vazio quase preto: costelas, espinha, o núcleo aceso e os cristais da Mácula que crescem dele;
- **meio pixel fino** (lições: Gárgula de Torre): braços longos de osso (antebraço de dois ossos com fresta), dedos de
  garra em cadeia, costelas de 0,5 px, chifres que afinam; nada de caixa grande;
- **curvada e torta:** cabeça projetada para a frente e caída de lado, ombro esquerdo partido;
- elmo da estátua **rachado ao meio**, com olhos no fundo da fenda e a mandíbula de agulhas aberta embaixo;
- capa e farrapos em **tiras rasgadas** (fendas verticais e pontas em lança), não em ruído de pixel.

Os nomes dos ossos que as animações usam continuam os mesmos (`shade_root`, `shade_body`, `shade_head`, `shade_jaw`,
`shade_arm_*`, `shade_forearm_*`, `shade_hand_*`, `shade_sword`, `shade_plume_*`, `shade_cloak_*`, `shade_tatter_*`,
`shade_tendril_*`); entram `shade_rag_*` (farrapos da cintura).
"""
import math
import zlib

import numpy as np

from forge.core import (Paint, ramp_color, mix, shade, lab_of, to_rgb, cell_rand, smoothstep, worley3, edge_ao,
                        face_shade, grain, TAU)
from forge.mobs import fallen_macula as MAC
from forge.mobs import fallen_swords as SW

SZ = 6.0              # centro da sombra em z (atrás do campeão, que olha para -Z)
# Espada (fallen_swords.py): "A" Montante da Catedral, "B" Estátua partida.
SHADE_SWORD = "B"
RAGS = 9              # farrapos soltos em volta da cintura


def V(*a):
    return np.array(a, float)


def _snap(x):
    return max(0.5, round(x * 2) / 2)


def mirror_x(frm, to):
    return (-to[0], frm[1], frm[2]), (-frm[0], to[1], to[2])


# =================================================================================== geometria
def shadow(m, B0, bites=False):
    """A sombra inteira, presa em `root` por `shade_root` (pivô (0, 22, 3)). `bites`: com a boca de verdade (`maw`), só a solta."""

    def B(bone, name, frm, to, mat, **kw):
        # meio pixel: arredonda o tamanho a partir de 'frm'
        to = tuple(f + (0.0 if t == f else _snap(t - f)) for f, t in zip(frm, to))
        return B0(bone, name, frm, to, mat, **kw)

    def side(sg, f, t):
        return (f, t) if sg > 0 else mirror_x(f, t)

    z = SZ
    m.bone("shade_root", "root", (0, 22, 3))
    # curvada para a frente e torta (o herói esvaziado, puxado por fios)
    sb = m.bone("shade_body", "shade_root", (0, 28, z), (-14, 0, -4))

    # --- espinha: vértebras com fresta entre elas (não um bastão), com o processo espinhoso atrás
    for i in range(8):
        y = 27.5 + 2.25 * i
        hw = 0.75 if i % 2 == 0 else 0.5
        B(sb, f"{sb}:vert_{i + 1}", (-hw, y, z + 0.75), (hw, y + 1.5, z + 2.25), "shade_bone")
        dx = 0.25 * (1 if i % 2 else -1)
        B(sb, f"{sb}:spinous_{i + 1}", (dx - 0.25, y + 0.25, z + 2.25), (dx + 0.25, y + 1.25, z + 3.25 + 0.5 * (i % 3)),
          "shade_bone", pivot=(dx, y + 0.75, z + 2.25), rot=((-20 - 6 * (i % 3)) if i >= 2 else 0, 0, 0))

    # --- costelas: em U (de trás para a frente), caindo para a frente; do lado esquerdo as de baixo estão partidas
    HW = [4.0, 4.5, 4.5, 4.0, 3.0]
    rr = np.random.default_rng(93)
    for i, w0 in enumerate(HW):
        y = 39.5 - 2.25 * i
        for sg, s_ in ((1, "r"), (-1, "l")):
            w = w0 + 0.5 * int(rr.integers(-1, 2))
            piv = (0, y + 0.5, z + 1.5)
            rot = (float(rr.uniform(9, 22)), 0, float(rr.uniform(-7, 7)))
            broken = (sg < 0 and i >= 3) or (sg > 0 and i == 2) or (sg < 0 and i == 1)
            f, t = side(sg, (1.0, y, z + 1.0), (w, y + 1.0, z + 1.5))
            B(sb, f"{sb}:rib_{i + 1}_{s_}_back", f, t, "shade_bone", pivot=piv, rot=rot)
            f, t = side(sg, (w - 0.5, y - 0.25, z - 2.5), (w, y + 0.75, z + 1.0))
            B(sb, f"{sb}:rib_{i + 1}_{s_}_side", f, t, "shade_bone", pivot=piv, rot=rot)
            if not broken:
                f, t = side(sg, (1.0, y, z - 3.0), (w - 0.5, y + 1.0, z - 2.5))
                B(sb, f"{sb}:rib_{i + 1}_{s_}_front", f, t, "shade_bone", pivot=piv, rot=rot)
    B(sb, f"{sb}:sternum", (-0.5, 31.0, z - 3.5), (0.5, 40.0, z - 3.0), "shade_bone", pivot=(0, 40, z - 3), rot=(8, 0, 0))

    # --- o núcleo da entidade entre as costelas, e os cristais da Mácula que crescem dele para fora
    B(sb, f"{sb}:core", (-1.0, 32.5, z - 1.5), (1.0, 35.0, z + 0.5), "shade_core")
    m.corrupt = getattr(m, "corrupt", [])
    keep = list(m.corrupt)
    MAC.cluster(m, sb, "shade_core", (0.5, 34.5, z - 1.5), (0.6, 0.5, -1.0), 3, 5.0, 1.5, 35, 0, 81)
    MAC.cluster(m, sb, "shade_shoulder", (-6.5, 44.0, z), (-0.6, 1.0, 0.2), 4, 8.0, 2.0, 30, 0, 82)
    m.corrupt = keep                  # os da sombra não somem com a fase: ela inteira aparece e some

    # --- cascos da couraça da estátua, partidos: peito direito, um caco pendurado à esquerda, as costas, a gola
    B(sb, f"{sb}:breast_r", (2.0, 39.5, z - 4.0), (6.0, 43.0, z - 3.5), "shade_plate", pivot=(2.0, 43, z - 3.5),
      rot=(8, -22, 12))
    B(sb, f"{sb}:breast_r_low", (1.0, 36.0, z - 4.0), (3.5, 38.5, z - 3.5), "shade_plate", pivot=(1.0, 38.5, z - 3.5),
      rot=(4, -12, -22))
    B(sb, f"{sb}:shard_l", (-4.5, 38.5, z - 4.0), (-1.5, 42.0, z - 3.5), "shade_plate", pivot=(-1.5, 42, z - 3.5),
      rot=(10, 12, -28))
    B(sb, f"{sb}:back_hi", (-5.0, 39.5, z + 2.5), (5.0, 45.0, z + 3.0), "shade_plate")
    B(sb, f"{sb}:back_l", (-5.0, 35.0, z + 2.5), (-2.0, 39.5, z + 3.0), "shade_plate", pivot=(-2, 39.5, z + 2.75),
      rot=(0, 0, -10))
    for k, (x0, x1, rz) in enumerate([(-4.0, -1.5, 18), (-1.5, 1.5, 0), (1.5, 4.0, -18)]):
        B(sb, f"{sb}:gorget_{k + 1}", (x0, 45.0, z - 3.0), (x1, 46.5, z + 2.5), "shade_plate",
          pivot=((x0 + x1) / 2, 45.0, z), rot=(0, 0, rz * 0.3))
    # cinta da cintura (onde o herói acaba): faixa rasgada de onde pendem os farrapos
    B(sb, f"{sb}:sash", (-4.0, 26.0, z - 2.5), (4.0, 27.5, z + 2.0), "shade_cloth_solid")

    # --- ombreira direita inteira (três lâminas finas que descem pelo braço); a esquerda partida (os cristais)
    for k, (dy, w, rz) in enumerate([(0.0, 6.0, -18), (-1.75, 5.5, -28), (-3.5, 4.5, -38)]):
        f, t = (6.5, 46.0 + dy, z - 3.25 + 0.25 * k), (6.5 + w, 47.0 + dy, z + 3.25 - 0.25 * k)
        B(sb, f"{sb}:pauldron_r{k + 1}", f, t, "shade_plate", pivot=(7.0, 46.5, z), rot=(0, 0, rz))
    B(sb, f"{sb}:pauldron_l_frag", (-10.0, 42.5, z - 2.5), (-7.0, 43.5, z + 1.5), "shade_plate",
      pivot=(-7.0, 43, z), rot=(14, 0, 52))

    # --- braços longos de osso: úmero; antebraço de dois ossos com fresta; mão de dedos compridos
    for sg, s in ((1, "r"), (-1, "l")):
        m.bone(f"shade_arm_{s}", sb, (8.5 * sg, 45.0, z), (0, 0, 8 * sg if sg > 0 else -14))
        m.bone(f"shade_forearm_{s}", f"shade_arm_{s}", (9.5 * sg, 34.0, z), (14 if sg > 0 else 24, 0, 0))
        m.bone(f"shade_hand_{s}", f"shade_forearm_{s}", (9.75 * sg, 23.5, z))
        a, fa, h = f"shade_arm_{s}", f"shade_forearm_{s}", f"shade_hand_{s}"
        f, t = side(sg, (8.75, 34.5, z - 0.75), (10.25, 45.0, z + 0.75))
        B(a, f"{a}:humerus", f, t, "shade_bone")
        f, t = side(sg, (8.5, 33.5, z - 1.0), (10.5, 35.5, z + 1.0))
        B(a, f"{a}:elbow", f, t, "shade_bone")
        f, t = side(sg, (8.75, 24.0, z - 0.5), (9.75, 33.5, z + 0.5))
        B(fa, f"{fa}:ulna", f, t, "shade_bone")
        f, t = side(sg, (10.25, 24.5, z - 0.5), (11.25, 33.5, z + 0.5))
        B(fa, f"{fa}:radius", f, t, "shade_bone", pivot=(10.75 * sg, 33.5, z), rot=(0, 0, -3 * sg))
        f, t = side(sg, (8.75, 22.0, z - 1.25), (11.25, 24.0, z + 1.25))
        B(h, f"{h}:palm", f, t, "shade_bone")
        # trapos que ainda pendem do braço (o pano do herói)
        f, t = side(sg, (10.5, 36.0, z + 0.5), (10.5, 44.0, z + 3.0))
        m.card(a, f"{a}:rag", f, t, "shade_rag")
    # braçal partido só na direita (o que sobrou da estátua) e cotoveleira
    B("shade_arm_r", "shade_arm_r:rerebrace", (10.5, 37.5, z - 1.0), (11.0, 42.5, z + 1.0), "shade_plate")
    B("shade_forearm_r", "shade_forearm_r:couter", (10.5, 32.5, z - 1.5), (12.0, 36.5, z + 1.5), "shade_plate",
      pivot=(10.5, 34.5, z), rot=(0, 0, -10))
    B("shade_forearm_r", "shade_forearm_r:vambrace", (11.25, 26.0, z - 1.0), (11.75, 31.5, z + 1.0), "shade_plate")
    # dedos: a esquerda aberta em garra; a direita fechada no punho da espada
    for j in range(4):
        zz = SZ - 1.9 + 1.25 * j
        m.taper_chain("shade_hand_l", f"shade_claw_l{j + 1}", (-10.0 - 0.5 * (j % 2), 22.0, zz),
                      (-0.25 * (j - 1.5), -1.0, 0.18 * (j - 1.5) - 0.2), 3, 1.0, 0.5, bend=(18 + 4 * j, 0, 0),
                      paint="shade_claw", length=8.0 - 0.8 * abs(j - 1.5))
    m.taper_chain("shade_hand_l", "shade_thumb_l", (-9.0, 23.0, SZ - 1.25), (0.6, -0.7, -0.5), 3, 1.0, 0.5,
                  bend=(14, 0, 8), paint="shade_claw", length=5.0)
    for j in range(4):
        zz = SZ - 1.9 + 1.25 * j
        m.taper_chain("shade_hand_r", f"shade_claw_r{j + 1}", (8.75 - 0.25 * (j % 2), 22.5, zz),
                      (-0.4 - 0.1 * j, -1.0, -0.5 + 0.12 * j), 3, 1.0, 0.5, bend=(38 + 5 * j, 0, 0),
                      paint="shade_claw", length=5.5 - 0.5 * (j % 2))

    # --- elmo da estátua, RACHADO AO MEIO: as duas metades da frente se abrem; no fundo, o vazio com olhos
    # pescoço sem cubos: no Eco a cabeça é do controlador de fase (o tique da onda); o golpe atua pelo pescoço
    nk = m.bone("shade_neck", sb, (0, 46.5, z - 1.0))
    sh = m.bone("shade_head", nk, (0, 46.5, z - 1.0), (20, 8, 12))
    B(sh, f"{sh}:dome_back", (-3.5, 49.0, z - 1.5), (3.5, 54.0, z + 3.0), "shade_plate")
    B(sh, f"{sh}:dome_top", (-3.0, 54.0, z - 2.5), (3.0, 55.5, z + 2.5), "shade_plate")
    B(sh, f"{sh}:crest", (-0.25, 55.5, z - 2.0), (0.25, 57.5, z + 3.5), "shade_plate")
    for sg, s_ in ((1, "r"), (-1, "l")):
        # cada metade do elmo é um osso com dobradiça na têmpora: na mordida a fenda se escancara de lado (`maw`)
        fb = m.bone(f"shade_face_{s_}", sh, (3.5 * sg, 51.5, z - 1.5))
        f, t = side(sg, (1.0, 49.0, z - 3.5), (3.5, 54.5, z - 1.5))
        B(fb, f"{fb}:face", f, t, "shade_plate", pivot=(1.0 * sg, 51.5, z - 1.5),
          rot=(0, -17 * sg, 6 * sg if sg > 0 else -10))
        f, t = side(sg, (3.5, 49.5, z - 2.5), (4.0, 53.0, z + 1.5))
        B(sh, f"{sh}:cheek_{s_}", f, t, "shade_plate")
        # dentes de cima: poucas agulhas longas e desiguais pendendo da borda
        for k, (x, L) in enumerate(((1.25, 2.5), (2.5, 1.5))):
            f, t = side(sg, (x, 49.0 - L, z - 3.25), (x + 0.5, 49.0, z - 2.75))
            B(fb, f"{fb}:fang_{k + 1}", f, t, "shade_teeth", pivot=(sg * (x + 0.25), 49.0, z - 3.0),
              rot=(0, 0, 8 * sg * (k + 1)))
        # chifres que rompem o elmo e se curvam para trás e para cima (não antenas para o lado)
        m.taper_chain(sh, f"shade_horn_{s_}", (3.3 * sg, 52.5, z + 0.5), (0.65 * sg, 1.0, 0.55), 4, 1.5, 0.5,
                      bend=(-16, 0, -12 * sg), paint="shade_horn", length=10)
    ey = m.bone("shade_eyes", sh, (0, 51.5, z - 1.5))               # na mordida os olhos se fecham dentro da goela
    B(ey, f"{ey}:void", (-1.5, 49.0, z - 3.0), (1.5, 54.0, z - 1.5), "shade_void")
    B(sh, f"{sh}:mouth", (-2.5, 47.0, z - 2.5), (2.5, 49.0, z - 0.5), "shade_void")
    MAC.cluster(m, sh, "shade_helm", (-2.0, 54.5, z - 1.0), (-0.5, 1.0, -0.3), 2, 4.0, 1.0, 30, 0, 83)
    m.corrupt = keep
    # mandíbula de osso, aberta, com agulhas para cima
    jw = m.bone("shade_jaw", sh, (0, 49.0, z - 0.5), (16, 0, -6))
    B(jw, f"{jw}:chin", (-2.5, 44.5, z - 3.5), (2.5, 45.5, z - 2.5), "shade_bone")
    for sg, s_ in ((1, "r"), (-1, "l")):
        f, t = side(sg, (2.5, 44.5, z - 3.5), (3.0, 46.0, z + 0.0))
        B(jw, f"{jw}:ramus_{s_}", f, t, "shade_bone")
        for k, (x, L) in enumerate(((0.75, 2.5), (1.75, 1.5), (2.5, 2.0))):
            f, t = side(sg, (x, 45.5, z - 3.25), (x + 0.5, 45.5 + L, z - 2.75))
            B(jw, f"{jw}:tooth_{s_}{k + 1}", f, t, "shade_teeth", pivot=(sg * (x + 0.25), 45.5, z - 3.0),
              rot=(0, 0, -7 * sg * (k - 1)))
    if bites:
        maw(m, B, side, sh, jw, nk, z)
    # penacho rasgado em 4 segmentos, cada um meio pixel ao lado do anterior (cartas no mesmo plano piscavam)
    par, zz = sh, z + 3.5
    for i, (L, hgt) in enumerate([(2.5, 3.0), (2.5, 2.5), (2.5, 2.0), (2.5, 1.5)]):
        x = 0.25 * (i % 2)
        b = m.bone(f"shade_plume_{i + 1}", par, (x, 57.0, zz), (-18 if i == 0 else 8, 0, 0))
        m.card(b, f"{b}:card", (x, 57.0 - hgt / 2, zz), (x, 57.0 + hgt / 2, zz + L), "shade_plume")
        par, zz = b, zz + L

    # --- a capa do herói, rasgada em faixas articuladas (fendas verticais longas, pontas em lança)
    cz = z + 4.5
    for name, x0, x1, ang in (("c", -8.0, 8.0, 0), ("l", -11.5, -8.0, -50), ("r", 8.0, 11.5, 50)):
        par, y = sb, 46.0
        segs = 5 if name == "c" else 4
        for i in range(segs):
            L = 6.5
            off = 0.25 * (i % 2)          # faixas vizinhas fora do mesmo plano
            bn = m.bone(f"shade_cloak_{name}{i + 1}", par,
                        ((x0 if name == "r" else x1) if name != "c" else 0, y, cz + off),
                        ((0, ang, 0) if i == 0 else (0, 0, 0)))
            m.card(bn, f"{bn}:card", (x0, y - L, cz + off), (x1, y, cz + off),
                   "shade_tatter" if i == segs - 1 else "shade_cloak")
            par, y = bn, y - L
    # farrapos da frente: três tiras articuladas, estreitas
    for k, (x0, x1) in enumerate([(-4.5, -1.5), (-1.0, 1.5), (2.0, 4.5)]):
        par, y = sb, 27.0
        for i in range(3):
            L = 5.0
            off = 0.25 * ((i + k) % 2)
            bn = m.bone(f"shade_tatter_{k + 1}_{i + 1}", par, ((x0 + x1) / 2, y, z - 3.0 - off))
            m.card(bn, f"{bn}:card", (x0, y - L, z - 3.0 - off), (x1, y, z - 3.0 - off),
                   "shade_tatter" if i == 2 else "shade_cloak")
            par, y = bn, y - L
    # farrapos soltos em volta da cintura: cada um um osso, aberto para fora, comprimento sorteado
    rng = np.random.default_rng(91)
    for i in range(RAGS):
        a = math.radians(45 + 270 * i / (RAGS - 1))       # dos lados e atrás: a frente é das três tiras
        rx, rz = math.sin(a) * 4.5, -math.cos(a) * 3.25
        L = float(np.round(rng.uniform(6.0, 12.0) * 2) / 2)
        w = 1.5 if i % 3 else 2.0
        yaw = math.degrees(a)
        bn = m.bone(f"shade_rag_{i + 1}", sb, (rx, 26.5, z + rz), (0, -yaw, 0))
        m.card(bn, f"{bn}:card", (rx - w / 2, 26.5 - L, z + rz), (rx + w / 2, 26.5, z + rz), "shade_rag")
    # tentáculos saindo das costas (a coisa que está dentro do herói): finos e longos
    for k, (x, y, dx) in enumerate([(2.5, 42.0, 0.7), (-2.5, 42.0, -0.7), (4.5, 37.0, 1.0), (-4.5, 37.0, -1.0)]):
        m.taper_chain(sb, f"shade_tendril_{k + 1}", (x, y, z + 3.0), (0.45 * dx, 0.8, 1.0), 5, 1.0, 0.5,
                      bend=(16, 0, -7 if dx > 0 else 7), paint="shade_tendril", length=12 if k < 2 else 10)

    # --- a espada da estátua (variantes em fallen_swords.py; SHADE_SWORD escolhe): é ela que corta no Eco
    SW.shade_sword(m, B, "shade_hand_r", 10.0, z, SHADE_SWORD, MAC)


MAW = ("shade_gullet", "shade_teeth_r", "shade_teeth_l", "shade_teeth_jaw", "shade_gorge")      # escala 0 no repouso
GORGE = 8.0                                  # altura (px) do pescoço esticado em escala 1


def maw(m, B, side, sh, jw, nk, z):
    """A boca de verdade (2026-12-25; a mordida era só o queixo mexendo): ela mora ATRÁS da fenda do elmo e em repouso não existe
    (escala 0, `hush_maw`). Goela acesa com uma coroa de agulhas, dentes na borda de dentro de cada metade do elmo, presas compridas na
    mandíbula, e o pescoço que só aparece quando a cabeça se afasta do corpo (`shade_gorge`: escala y = distância / GORGE)."""
    g = m.bone("shade_gullet", sh, (0, 50.0, z - 1.5))
    B(g, f"{g}:throat", (-2.5, 46.0, z - 2.75), (2.5, 54.0, z - 1.75), "shade_gullet")            # dois painéis: canto cortado, não azulejo
    B(g, f"{g}:throat_side", (-3.5, 47.5, z - 2.5), (3.5, 52.5, z - 1.75), "shade_gullet")
    for i in range(10):                       # a coroa: agulhas em volta da goela, para dentro e para a frente
        a = math.radians(36 * i + 11)
        L = (3.0, 2.0, 2.5, 1.5)[i % 4]
        cx, cy = round(math.cos(a) * 6) / 2, 50.0 + round(math.sin(a) * 7) / 2
        B(g, f"{g}:needle_{i + 1}", (cx - 0.25, cy - 0.25, z - 2.75 - L), (cx + 0.25, cy + 0.25, z - 2.75), "shade_teeth",
          pivot=(cx, cy, z - 2.75), rot=(30 * math.sin(a), 30 * math.cos(a), 0))
    for sg, s_ in ((1, "r"), (-1, "l")):
        tb = m.bone(f"shade_teeth_{s_}", f"shade_face_{s_}", (1.0 * sg, 51.5, z - 2.5))
        for k, (y, L) in enumerate(((49.5, 2.5), (50.75, 3.5), (52.0, 3.0), (53.25, 2.0))):
            f, t = side(sg, (1.0 - L, y, z - 3.0), (1.0, y + 0.5, z - 2.5))
            B(tb, f"{tb}:edge_{k + 1}", f, t, "shade_teeth", pivot=(1.0 * sg, y + 0.25, z - 2.75), rot=(0, 28 * sg, (k - 1.5) * 7 * sg))
    tj = m.bone("shade_teeth_jaw", jw, (0, 45.5, z - 3.0))
    for k, (x, L) in enumerate(((-2.0, 3.5), (-0.75, 4.5), (0.5, 3.5), (1.75, 4.5))):
        B(tj, f"{tj}:tusk_{k + 1}", (x - 0.25, 45.5, z - 3.75), (x + 0.25, 45.5 + L, z - 3.25), "shade_teeth",
          pivot=(x, 45.5, z - 3.5), rot=(-14, 0, -4 * (k - 1.5)))
    gb = m.bone("shade_gorge", nk, (0, 46.5, z - 1.0))
    for i in range(4):                        # vértebras espaçadas e três tendões: esticado, vira corda de osso
        y = 46.5 + GORGE / 4 * i
        hw = 1.0 if i % 2 == 0 else 0.75
        B(gb, f"{gb}:vert_{i + 1}", (-hw, y + 0.25, z - 1.5), (hw, y + 1.5, z + 0.5), "shade_bone")
        B(gb, f"{gb}:thorn_{i + 1}", (-0.25, y + 0.5, z + 0.5), (0.25, y + 1.0, z + 2.0 + 0.5 * (i % 2)), "shade_bone")
    for k, (x, dz) in enumerate(((-1.5, -1.5), (1.5, -1.5), (0.0, -2.0))):
        B(gb, f"{gb}:sinew_{k + 1}", (x - 0.25, 46.5, z + dz), (x + 0.25, 46.5 + GORGE, z + dz + 0.5), "shade_tendril")


def hush_maw(a):
    """Em toda animação que não abre a boca, a boca não existe (o repouso do modelo é a escala 1)."""
    for b in MAW:
        if (b, "scale") not in a.tracks:
            a.keys(b, "scale", {0.0: 0.0, a.length: 0.0})


# =================================================================================== pintura
def ramps(m):
    """As rampas da sombra (as que o campeão já registrou ficam como estão)."""
    for name, base, kw in (("sombra", "macula", dict(chroma=0.30, light=-0.10)),
                           ("sombra_funda", "macula", dict(chroma=0.35, light=-0.20)),
                           ("sombra_borda", "macula", dict(chroma=0.40, light=0.08)),
                           ("osso_morto", "ferro", dict(chroma=0.35, light=0.02, warm=-0.2)),
                           # a armadura da estátua: metal-pedra pálido e frio, o único claro da sombra
                           ("estatua", "ferro", dict(chroma=0.40, light=0.0, warm=-0.35))):
        if name not in m.derived:
            m.ramp(name, base, **kw)


def _px(c):
    return {a: np.floor(c[a] * 2 + 1e-4) / 2 + 0.25 for a in ("wx", "wy", "wz")}


def paint(m):
    rc = lambda c, name, v: ramp_color(c, name, v)

    def lit(col, c, extra=0.0):
        return shade(col, face_shade(c, 0.06, -0.16) + 0.9 * edge_ao(c, 0.08, 0.5) + extra)

    def tone(c, base, amp, seed):
        q = _px(c)
        return base + amp * (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=seed) - 0.5)

    def depth(c):
        """Mais escuro para baixo: a sombra some no chão (0 em cima, 1 embaixo)."""
        return smoothstep(40.0, 14.0, c["wy"])

    @m.face_material("shade_plate")
    def _(c):
        # casco da estátua: pálido, gravado (linhas finas), com rachaduras escuras e a borda partida mais escura
        col = rc(c, "estatua", tone(c, 0.46, 0.06, 101) - 0.22 * depth(c))
        col = mix(col, rc(c, "sombra", 0.35), 0.25)                       # a estátua manchada de sombra
        f1, f2, cid = worley3(c["wx"], c["wy"] * 0.8, c["wz"], 0.15, seed=102)
        crack = ((f2 - f1) < 0.035) & (cid > 0.7)
        molding = (c["edge"] == 1) & (min(c["w"], c["h"]) >= 6)           # moldura gravada nas faces grandes
        col = mix(col, rc(c, "estatua", 0.66), 0.35 * molding)
        col = np.where(crack[..., None], rc(c, "sombra", 0.14), col)
        rim = c["edge"] < 1
        col = np.where(rim[..., None], mix(col, rc(c, "sombra", 0.2), 0.4), col)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("shade_bone")
    def _(c):
        # osso morto: cinza-violeta frio, juntas escuras, mais escuro para baixo
        v = tone(c, 0.34, 0.10, 103) - 0.10 * (c["edge"] < 1) - 0.14 * depth(c)
        col = mix(rc(c, "osso_morto", v), rc(c, "sombra", 0.25), 0.40)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("shade_claw")
    def _(c):
        # garra: osso que escurece para a ponta (fuligem), a ponta quase preta
        tip = c["cube"].bone.endswith("_3")
        col = mix(rc(c, "osso_morto", tone(c, 0.40, 0.08, 104)), rc(c, "sombra_funda", 0.10),
                  0.25 + (0.5 * c["fy"] if tip else 0.0))
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("shade_horn")
    def _(c):
        col = mix(rc(c, "osso_morto", tone(c, 0.34, 0.08, 105)), rc(c, "sombra_funda", 0.12), 0.45)
        ring = (np.floor(c["wy"] * 2) % 3) == 0
        col = np.where(ring[..., None], shade(col, -0.12), col)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("shade_teeth")
    def _(c):
        # agulhas: marfim sujo, a raiz escura
        col = mix(rc(c, "osso_morto", 0.62), rc(c, "sombra_funda", 0.15), 0.25 * (c["fy"] if "fang" in c["cube"].name
                                                                                    else 1 - c["fy"]))
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("shade_tendril")
    def _(c):
        col = rc(c, "sombra_funda", tone(c, 0.20, 0.06, 106) + 0.10 * c["fy"])
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("shade_core")
    def _(c):
        # o núcleo da entidade: aceso no meio, escuro na borda
        e = np.clip(c["edge"] / 2.0, 0, 1)
        col = mix(lab_of((80, 26, 74)), MAC_GLOW, e)
        return Paint(rgb=to_rgb(col), glow=e > 0.4)

    @m.face_material("shade_void")
    def _(c):
        # o vazio dentro do elmo: quase preto, violeta no fundo; na frente da fenda, três olhos pequenos e tortos
        col = np.broadcast_to(rc(c, "sombra_funda", 0.04), (c["h"], c["w"], 3)).copy()
        glow = np.zeros((c["h"], c["w"]), bool)
        if c["face"] == "north" and c["cube"].name.endswith("void"):
            for ex, ey, r in ((0.35, 0.62, 0.11), (0.70, 0.48, 0.09), (0.40, 0.30, 0.07)):
                eye = ((c["fx"] - ex) ** 2 + ((c["fy"] - ey) * 0.5) ** 2) < r * r
                col[eye] = lab_of((255, 140, 220))
                glow |= eye
        return Paint(rgb=to_rgb(col), glow=glow)

    @m.face_material("shade_gullet")
    def _(c):
        # a goela: anéis de carne escura que afundam até uma brasa em fenda (um painel só, pintado como funil)
        x, y = c["wx"] / 3.5, (c["wy"] - 49.75) / 4.0
        d = np.sqrt((x * 1.05) ** 2 + (y * 0.95) ** 2)
        ring = np.floor(d * 5.2 + 0.35 * np.sin(np.arctan2(y, x) * 5))
        col = rc(c, "sombra_funda", np.clip(0.16 * d + 0.13 * (ring % 2) * smoothstep(0.2, 0.7, d), 0.0, 0.4))
        slit = (np.abs(x) * 1.9) ** 2 + (y * 0.95) ** 2
        ember = np.clip(1 - slit / 0.30, 0, 1)
        front = c["face"] == "north"
        if front:
            col = mix(col, MAC_GLOW, np.clip(ember * 1.6, 0, 1))
        return Paint(rgb=to_rgb(col), glow=(ember > 0.05) & front)

    def torn(c, seed, tip=True):
        """Pano rasgado em tiras de 1,5 px: cada tira acaba numa altura sorteada, com a ponta em V; entre algumas
        tiras uma fresta, e de vez em quando um rasgo que sobe da barra pelo meio da tira. Sorteio por tira (e por
        carta), nunca por pixel: o ruído de pixel lia como estática."""
        size = c["cube"].size
        lw = c["fx"] * size[0] if size[0] else c["fz"] * size[2]
        h0 = (zlib.crc32(c["cube"].name.encode()) % 997) * 0.37     # fixo entre execuções
        si = np.floor(lw / 1.5)
        sp = (lw - si * 1.5) / 1.5                                        # 0..1 dentro da tira
        r = cell_rand(si + h0, 0 * si, 0 * si, 1.0, seed=seed)
        r2 = cell_rand(si + h0, 0 * si, 0 * si, 1.0, seed=seed + 1)
        u = c["fy"]                       # 0 na barra, 1 em cima (coordenada local da carta)
        keep = np.ones_like(u, bool)
        if tip:
            cut = 0.08 + 0.55 * r + 0.18 * np.abs(sp - 0.5) * 2               # ponta em V
            keep &= u > cut
            rip = (r2 > 0.8) & (np.abs(sp - 0.5) < 0.2) & (u < cut + 0.25 + 0.3 * r)
            keep &= ~rip
        gap = (r2 < 0.22) & (sp < 0.34)
        keep &= ~gap
        return keep.astype(float), u

    def cloth(c, base, seed, tip):
        a, u = torn(c, seed, tip)
        col = rc(c, "sombra", tone(c, base, 0.06, seed + 2) - 0.10 * depth(c))
        # as pontas clareiam (o pano se desfaz em névoa fria), pintado, sem brilho
        col = mix(col, rc(c, "sombra_borda", 0.42), 0.55 * smoothstep(0.45, 0.0, u) * tip)
        return Paint(rgb=to_rgb(lit(col, c)), alpha=a)

    @m.face_material("shade_cloak")
    def _(c):
        return cloth(c, 0.26, 111, False)

    @m.face_material("shade_tatter")
    def _(c):
        return cloth(c, 0.24, 113, True)

    @m.face_material("shade_rag")
    def _(c):
        return cloth(c, 0.22, 115, True)

    @m.face_material("shade_cloth_solid")
    def _(c):
        return Paint(rgb=to_rgb(lit(rc(c, "sombra", tone(c, 0.24, 0.06, 117)), c)))

    @m.face_material("shade_plume")
    def _(c):
        q = _px(c)
        a = (cell_rand(0 * q["wx"], q["wy"], 0 * q["wz"], 1.0, seed=118) > 0.25).astype(float)
        if c["cube"].bone == "shade_plume_4":
            a = a * (c["fz"] < 0.6 + 0.4 * cell_rand(0 * q["wx"], q["wy"], 0 * q["wz"], 1.0, seed=119))
        col = rc(c, "sombra", tone(c, 0.30, 0.06, 120))
        return Paint(rgb=to_rgb(lit(col, c)), alpha=a)

    @m.face_material("shade_steel")
    def _(c):
        return Paint(rgb=to_rgb(lit(rc(c, "estatua", tone(c, 0.52, 0.06, 121)), c)))

    @m.face_material("shade_grip")
    def _(c):
        q = _px(c)
        return Paint(rgb=to_rgb(lit(rc(c, "sombra", 0.22 + 0.08 * (q["wy"] % 1.0 < 0.5)), c)))

    @m.face_material("shade_sword")
    def _(c):
        # lâmina pálida da estátua, sulco central fundo; o fio acende de leve
        if c["face"] in ("east", "west"):
            mid = np.abs(c["fz"] - 0.5) < 0.17
            edge = np.abs(c["fz"] - 0.5) > 0.4
        else:
            mid = np.zeros((c["h"], c["w"]), bool)
            edge = np.ones((c["h"], c["w"]), bool)
        col = rc(c, "estatua", 0.62 - 0.25 * mid + grain(c, 122, 0.01))
        col = np.where(edge[..., None], rc(c, "estatua", 0.86), col)
        return Paint(rgb=to_rgb(lit(col, c)), glow=edge & (c["face"] in ("east", "west")))


MAC_GLOW = lab_of((240, 120, 210))


def halos(m):
    # os olhos no fundo da fenda do elmo, e o núcleo entre as costelas
    m.halo("shade_head", offset=(0, 5.0, -3.0), radius=3.0, color=(214, 92, 160), alpha=0.55,
           pulse=0.25, period=2.6, toward_camera=2.5)
    m.halo("shade_body", offset=(0, 5.5, -1.5), radius=4.0, color=(200, 70, 150), alpha=0.6,
           pulse=0.4, period=1.1, toward_camera=3.5)


# =================================================================================== animação de apoio
def pulse(t, a, b, c, d):
    if t <= a or t >= d:
        return 0.0
    if t < b:
        return (t - a) / (b - a)
    if t <= c:
        return 1.0
    return (d - t) / (d - c)


def shade_wave(a, L, amp=1.0):
    """A sombra viva: penacho e capa em onda viajante, farrapos e tentáculos se contorcendo cada um no seu tempo,
    respiração, a mandíbula que abre e fecha e um tranco de cabeça por volta (fio puxado)."""
    k = max(1, round(L / 1.4))
    for i in range(4):
        a.add(f"shade_plume_{i + 1}", "rot",
              lambda t, i=i: V(amp * (7 + 2 * i) * math.sin(TAU * k * t / L - 0.9 * i),
                               amp * 6 * math.sin(TAU * k * t / L - 0.9 * i + 1.2), 0))
    a.add("shade_root", "pos", lambda t: V(0, 0.6 * math.sin(TAU * t / L), 0))
    twitch = lambda t: pulse((t / L) % 1.0, 0.62, 0.64, 0.68, 0.74)
    a.add("shade_head", "rot", lambda t: V(1.5 * math.sin(TAU * t / L + 1.0), 6 * twitch(t), 16 * twitch(t)))
    a.add("shade_jaw", "rot", lambda t: V(12 + 10 * (0.5 + 0.5 * math.sin(TAU * k * t / L * 0.5 + 0.3)), 0, 0))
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
    for j in range(RAGS):
        ph = 1.37 * j
        a.add(f"shade_rag_{j + 1}", "rot",
              lambda t, ph=ph: V(amp * 7 * math.sin(TAU * k * t / L - ph), 0,
                                 amp * 4 * math.sin(TAU * k * t / L - ph + 0.9)))
    for j in range(4):
        for i in range(5):
            ph = 0.7 * i + 1.7 * j
            a.add(f"shade_tendril_{j + 1}_{i + 1}", "rot",
                  lambda t, ph=ph, i=i: V(amp * (6 + 2 * i) * math.sin(TAU * k * t / L - ph), 0,
                                          amp * (5 + 2 * i) * math.sin(TAU * k * t / L * 1.0 - ph + 1.3)))
