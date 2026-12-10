"""As espadas do Campeão Caído e da Sombra, em variantes (pedido do usuário, 2026-12-10: "ele é um boss, um campeão; a
espada está sem graça, a da sombra também; mais fantasy").

Rodada 2 (parecer da prévia, 2026-12-10): a guarda da A grande demais para a lâmina (lâmina maior, guarda menor); a
flamberge e a espada da sombra monocromáticas; a da sombra parecia de pedra e "blocão", e tomada pela Mácula mais
blocuda ainda. Daí: cor por material (lâmina polida clara com fio em bisel, sulco escuro com inlay de ouro, guarda de
ouro ou de aço negro com friso de ouro, punho de couro vinho com fio de ouro, gema), a espada da sombra em prata e
ouro velho (o montante da estátua, não a pedra), afinando em passos de meio pixel, penas finas e vazadas, e a Mácula
como veios acesos, ponta partida e agulhas finas de cristal (sem o bloco de cristal).

Campeão (osso `sword`, pivô na mão em (6, 11, 0); largura da lâmina em Z, espessura em X, ponta para −Y):
  A "Coroa do Torneio"  heroica: lâmina longa e larga com ombros, sulco com runas de ouro (a Mácula as acende em violeta
                        nas fases 2 e 3), guarda pequena de asas douradas, pedra vinho da casa, pomo de gema
  B "Flamberge"         sombria: lâmina ondulada nos dois fios, dentes de aparar dourados, cruzeta em chifres de aço
                        negro com friso de ouro, pomo de argola dourado com gema
Sombra (osso `shade_sword`, pivô na mão em (10, 23, SZ); mesmos eixos):
  A "Montante da Catedral"  o montante de prata da estátua: cruz de ouro no pomo, asas de anjo em penas finas, sol de
                            ouro rachado (aceso), sulco com a inscrição em ouro, fio claro
  B "Tomada pela Mácula"    o mesmo, com veios violeta acesos descendo do sol, a ponta partida e agulhas de cristal
                            saindo das rachaduras

O pivô (a mão) e o pomo (onde as mãos pousam no perch) não saem do lugar: as animações aprovadas continuam valendo.
Escolha em fallen_champion.SWORD e fallen_shade.SHADE_SWORD; prévia: python -m forge.mobs.fallen_swords
"""
import math

import numpy as np

from forge.core import (Paint, edge_ao, face_shade, grain, cell_rand, ramp_color, mix, shade, lab_of, to_rgb,
                        worley3)


def _pair(z0, z1, sg):
    return tuple(sorted((sg * z0, sg * z1)))


def _snapped(B0):
    """Caixa com o tamanho arredondado para meio pixel (k=2), a partir de 'frm' (o eixo de tamanho 0 de uma carta
    fica 0)."""
    def B(bone, name, frm, to, mat, **kw):
        to = tuple(f + (0.0 if t == f else max(0.5, round((t - f) * 2) / 2)) for f, t in zip(frm, to))
        return B0(bone, name, frm, to, mat, **kw)
    return B


def blade_steps(B, bone, x, z, top, rows, mat, prefix="blade"):
    """Lâmina em trechos que afinam meio pixel por vez: rows = [(y de baixo, meia largura), ...] de cima para baixo;
    cada trecho vai do y de baixo do anterior (ou de `top`) até o seu."""
    y0 = top
    for i, (y1, half) in enumerate(rows):
        B(bone, f"{bone}:{prefix}_{i}", (x - 0.5, y1, z - half), (x + 0.5, y0, z + half), mat)
        y0 = y1
    return y0


# =================================================================================== campeão
def champion_A(m, B, x):
    s = "sword"
    # pomo: engaste de ouro, gema vinho em diamante (girada 45° em X: losango de lado), espigão
    B(s, f"{s}:pommel_cup", (x - 0.75, 15.0, -1.0), (x + 0.75, 15.5, 1.0), "sw_gold")
    B(s, f"{s}:pommel_gem", (x - 0.5, 15.25, -1.0), (x + 0.5, 17.25, 1.0), "sw_gem",
      pivot=(x, 16.25, 0), rot=(45, 0, 0))
    B(s, f"{s}:pommel_spike", (x - 0.25, 17.0, -0.25), (x + 0.25, 18.0, 0.25), "sw_gold")
    # punho de couro vinho com fio de ouro, dois anéis
    B(s, f"{s}:grip", (x - 0.5, 10.5, -0.75), (x + 0.5, 15.0, 0.75), "sw_grip")
    B(s, f"{s}:ferrule_top", (x - 0.75, 14.5, -1.0), (x + 0.75, 15.0, 1.0), "sw_gold")
    B(s, f"{s}:ferrule_low", (x - 0.75, 10.25, -1.0), (x + 0.75, 10.75, 1.0), "sw_gold")
    # guarda pequena: bloco com a pedra, asas curtas que sobem em dois degraus finos e um espinho para a lâmina
    B(s, f"{s}:guard", (x - 0.75, 8.75, -1.5), (x + 0.75, 10.25, 1.5), "sw_gold")
    B(s, f"{s}:guard_gem", (x - 1.0, 9.0, -0.5), (x + 1.0, 10.0, 0.5), "sw_gem")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(s, f"{s}:wing_{k}1", (x - 0.5, 9.25, p(1.5, 3.0)[0]), (x + 0.5, 10.0, p(1.5, 3.0)[1]), "sw_gold")
        B(s, f"{s}:wing_{k}2", (x - 0.25, 9.75, p(2.75, 3.75)[0]), (x + 0.25, 11.0, p(2.75, 3.75)[1]), "sw_gold")
        B(s, f"{s}:wing_{k}3", (x - 0.25, 10.75, p(3.5, 4.0)[0]), (x + 0.25, 12.0, p(3.5, 4.0)[1]), "sw_gold")
        B(s, f"{s}:barb_{k}", (x - 0.25, 8.0, p(1.75, 2.25)[0]), (x + 0.25, 9.0, p(1.75, 2.25)[1]), "sw_gold")
    # lâmina longa: pescoço, ombros, corpo largo, e a ponta afinando meio pixel por vez
    blade_steps(B, s, x, 0.0, 9.0, [(7.5, 1.25), (6.25, 2.0), (5.25, 1.75), (-3.5, 1.5), (-5.5, 1.25),
                                    (-7.0, 1.0), (-8.25, 0.75), (-9.25, 0.5), (-10.25, 0.25)], "sw_blade")
    # o sulco com as runas, saltado da lâmina nas duas faces
    B(s, f"{s}:fuller", (x - 0.75, -5.0, -0.75), (x + 0.75, 7.0, 0.75), "sw_fuller_runes")
    return 10.5          # y do nó da fita


def champion_B(m, B, x):
    s = "sword"
    # pomo de argola dourada no plano da lâmina, gema vinho no meio
    B(s, f"{s}:ring_low", (x - 0.5, 15.0, -1.25), (x + 0.5, 15.5, 1.25), "sw_gold")
    B(s, f"{s}:ring_top", (x - 0.5, 17.5, -1.25), (x + 0.5, 18.0, 1.25), "sw_gold")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:ring_{k}", (x - 0.5, 15.5, _pair(1.0, 1.5, sg)[0]), (x + 0.5, 17.5, _pair(1.0, 1.5, sg)[1]),
          "sw_gold")
    B(s, f"{s}:ring_gem", (x - 0.75, 16.0, -0.5), (x + 0.75, 17.0, 0.5), "sw_gem")
    B(s, f"{s}:ring_post", (x - 0.25, 15.5, -0.25), (x + 0.25, 16.0, 0.25), "sw_gold")
    # punho de couro vinho com fio de ouro
    B(s, f"{s}:grip", (x - 0.5, 10.5, -0.75), (x + 0.5, 15.0, 0.75), "sw_grip")
    B(s, f"{s}:ferrule_low", (x - 0.75, 10.25, -1.0), (x + 0.75, 10.75, 1.0), "sw_gold")
    # cruzeta de chifres de aço negro (friso de ouro), curvando para a lâmina
    B(s, f"{s}:guard", (x - 0.75, 9.0, -1.5), (x + 0.75, 10.25, 1.5), "sw_dark")
    B(s, f"{s}:guard_gem", (x - 1.0, 9.25, -0.5), (x + 1.0, 10.0, 0.5), "sw_gem")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(s, f"{s}:horn_{k}1", (x - 0.5, 9.25, p(1.5, 3.0)[0]), (x + 0.5, 10.25, p(1.5, 3.0)[1]), "sw_dark")
        B(s, f"{s}:horn_{k}2", (x - 0.5, 8.5, p(2.75, 4.0)[0]), (x + 0.5, 9.75, p(2.75, 4.0)[1]), "sw_dark")
        B(s, f"{s}:horn_{k}3", (x - 0.25, 7.25, p(3.5, 4.25)[0]), (x + 0.25, 8.75, p(3.5, 4.25)[1]), "sw_dark")
        B(s, f"{s}:horn_{k}4", (x - 0.25, 6.25, p(3.25, 3.75)[0]), (x + 0.25, 7.25, p(3.25, 3.75)[1]), "sw_gold")
    # ricasso polido com dentes de aparar dourados
    B(s, f"{s}:ricasso", (x - 0.5, 6.5, -0.75), (x + 0.5, 9.25, 0.75), "sw_blade")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:lug_{k}", (x - 0.25, 6.0, _pair(0.75, 2.0, sg)[0]), (x + 0.25, 6.75, _pair(0.75, 2.0, sg)[1]),
          "sw_gold")
    # lâmina flamejante: gomos de 1 px cujo centro segue uma onda (período de 6 px), os dois fios juntos, afinando
    y, i = 6.5, 0
    while y > -7.5:
        u = max(0.0, (y + 7.5) / 14.0)                    # 1 na base, 0 na ponta
        half = max(0.5, round((0.75 + 0.75 * u) * 4) / 4)
        c = round(0.5 * math.sin(i * math.pi / 3) * 4) / 4
        B(s, f"{s}:wave_{i}", (x - 0.5, y - 1.0, c - half), (x + 0.5, y, c + half), "sw_blade")
        y -= 1.0
        i += 1
    B(s, f"{s}:tip", (x - 0.5, y - 1.0, -0.5), (x + 0.5, y, 0.5), "sw_blade")
    B(s, f"{s}:point", (x - 0.5, y - 2.0, -0.25), (x + 0.5, y - 1.0, 0.25), "sw_blade")
    # sulco reto escuro com o filete de ouro (contra a onda dos fios)
    B(s, f"{s}:fuller", (x - 0.75, -3.0, -0.25), (x + 0.75, 6.5, 0.25), "sw_fuller_line")
    return 11.0


CHAMPION = {"A": champion_A, "B": champion_B}


def champion_sword(m, B, x, variant):
    """A espada do campeão (geometria), com a fita. Chamada de fallen_champion.sword."""
    B = _snapped(B)
    m.bone("sword", "forearm_r", (x, 11.0, 0), (50, 0, 10))
    ry = CHAMPION[variant](m, B, x)
    # a fita azul da filha, amarrada no punho junto da cruzeta, uma ponta pendendo
    B("sword", "sword:ribbon_knot", (x - 1.0, ry, -1.0), (x + 1.0, ry + 1.0, 1.0), "ribbon")
    m.bone("ribbon", "sword", (x + 1.25, ry + 0.5, 0))
    m.card("ribbon", "ribbon:tail", (x + 1.25, ry - 3.5, -0.5), (x + 1.25, ry + 0.5, 0.5), "ribbon_card")
    m.hang("ribbon")


# =================================================================================== sombra
def shade_hilt(m, B, sw, x, z):
    """O cabo de catedral, em ouro velho: cruz no pomo, punho longo enrolado em violeta escuro com dois anéis, sol no
    centro da guarda e asas de anjo em penas finas e vazadas; dentes de aparar."""
    B(sw, f"{sw}:pommel", (x - 0.5, 28.0, z - 0.75), (x + 0.5, 29.0, z + 0.75), "sws_gold")
    B(sw, f"{sw}:cross_v", (x - 0.25, 29.0, z - 0.25), (x + 0.25, 31.0, z + 0.25), "sws_gold")
    B(sw, f"{sw}:cross_h", (x - 0.25, 29.75, z - 1.0), (x + 0.25, 30.25, z + 1.0), "sws_gold")
    B(sw, f"{sw}:grip", (x - 0.5, 21.5, z - 0.5), (x + 0.5, 28.0, z + 0.5), "shade_grip")
    for k, y0 in enumerate((24.5, 26.75)):
        B(sw, f"{sw}:band_{k}", (x - 0.75, y0, z - 0.75), (x + 0.75, y0 + 0.5, z + 0.75), "sws_gold")
    B(sw, f"{sw}:guard", (x - 0.5, 19.5, z - 1.25), (x + 0.5, 21.5, z + 1.25), "sws_gold")
    B(sw, f"{sw}:sun", (x - 0.75, 19.75, z - 0.75), (x + 0.75, 21.25, z + 0.75), "sws_sun")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(sw, f"{sw}:wing_{k}0", (x - 0.25, 20.0, z + p(1.25, 3.0)[0]), (x + 0.25, 20.75, z + p(1.25, 3.0)[1]),
          "sws_gold")
        # penas: lâminas finas de meio pixel com fresta entre elas, cada uma mais alta e mais curta
        for j, (a0, a1, y0) in enumerate(((2.5, 5.5, 20.75), (2.75, 5.0, 21.5), (2.5, 4.25, 22.25),
                                          (2.25, 3.5, 23.0))):
            B(sw, f"{sw}:feather_{k}{j}", (x - 0.25, y0, z + p(a0, a1)[0]), (x + 0.25, y0 + 0.5, z + p(a0, a1)[1]),
              "sws_feather")
    B(sw, f"{sw}:ricasso", (x - 0.5, 16.0, z - 0.75), (x + 0.5, 19.75, z + 0.75), "sws_silver")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(sw, f"{sw}:lug_{k}", (x - 0.25, 15.5, z + p(0.75, 2.0)[0]), (x + 0.25, 16.0, z + p(0.75, 2.0)[1]),
          "sws_gold")
        B(sw, f"{sw}:lug_{k}_tip", (x - 0.25, 16.0, z + p(1.5, 2.0)[0]), (x + 0.25, 16.75, z + p(1.5, 2.0)[1]),
          "sws_gold")


SHADE_BLADE = [(8.0, 1.75), (1.0, 1.5), (-1.5, 1.25), (-3.0, 1.0), (-4.0, 0.75), (-4.75, 0.5), (-5.5, 0.25)]


def shade_A(m, B, sw, x, z):
    shade_hilt(m, B, sw, x, z)
    blade_steps(B, sw, x, z, 16.0, SHADE_BLADE, "sws_silver")
    B(sw, f"{sw}:fuller", (x - 0.75, -2.5, z - 0.75), (x + 0.75, 15.5, z + 0.75), "sws_fuller")


def shade_B(m, B, sw, x, z, MAC):
    shade_hilt(m, B, sw, x, z)
    # a lâmina tomada: veios violeta acesos (material), e a ponta partida num degrau torto
    blade_steps(B, sw, x, z, 16.0, SHADE_BLADE[:3], "sws_silver_mac")
    B(sw, f"{sw}:break", (x - 0.5, -3.0, z - 0.25), (x + 0.5, -1.5, z + 1.25), "sws_silver_mac")
    B(sw, f"{sw}:break_tip", (x - 0.5, -3.75, z + 0.25), (x + 0.5, -3.0, z + 1.0), "sws_silver_mac")
    B(sw, f"{sw}:fuller", (x - 0.75, -1.0, z - 0.75), (x + 0.75, 15.5, z + 0.75), "sws_fuller_mac")
    # agulhas finas de cristal saindo das rachaduras (não somem com a fase: a sombra inteira aparece e some)
    m.corrupt = getattr(m, "corrupt", [])
    keep = list(m.corrupt)
    MAC.crystal(m, sw, "shade_blade_1", (x, 6.0, z + 1.5), (0, -0.35, 1.0), 4.5, 1.0, 0)
    MAC.crystal(m, sw, "shade_blade_2", (x, 1.5, z - 1.25), (0, -0.5, -1.0), 3.5, 1.0, 0)
    MAC.crystal(m, sw, "shade_blade_3", (x, -2.5, z - 0.25), (0, -1.0, -0.2), 4.0, 1.0, 0)
    MAC.crystal(m, sw, "shade_blade_4", (x, 11.0, z - 1.5), (0, 0.3, -1.0), 2.5, 1.0, 0)
    m.corrupt = keep


def shade_sword(m, B, hand, x, z, variant, MAC):
    B = _snapped(B)
    sw = m.bone("shade_sword", hand, (x, 23, z), (22, 0, 10))
    if variant == "A":
        shade_A(m, B, sw, x, z)
    else:
        shade_B(m, B, sw, x, z, MAC)
    return sw


# =================================================================================== pintura
# runas (3x3 texels): o alfabeto da casa / da estátua; sorteadas por posição, fixas entre builds
GLYPHS = [["#.#", ".#.", "#.#"], ["###", ".#.", ".#."], ["#..", "###", "..#"], [".#.", "###", ".#."],
          ["##.", "#.#", "##."], ["#.#", "###", "#.#"], [".##", "#..", ".##"], ["###", "#.#", "#.."]]


def ramps(m):
    for name, base, kw in (("aco_claro", "ferro", dict(chroma=0.35, light=0.12)),
                           ("aco_negro", "ferro", dict(chroma=0.45, light=-0.16)),
                           ("ouro_velho", "chama", dict(chroma=0.70, light=0.08, hue=28)),
                           ("ouro_palido", "chama", dict(chroma=0.50, light=0.14, hue=32)),
                           ("gema_vinho", "corpo", dict(chroma=0.95, light=-0.06)),
                           ("couro_vinho", "corpo", dict(chroma=0.40, light=-0.16)),
                           ("prata", "ferro", dict(chroma=0.20, light=0.20, warm=-0.2)),
                           ("prata_viva", "ferro", dict(chroma=0.15, light=0.26, warm=-0.3))):
        if name not in m.derived:
            m.ramp(name, base, **kw)


def paint(m, stage=lambda: 1):
    """Materiais das espadas. stage(): a fase da textura sendo pintada (1, 2, 3); a Mácula toma a lâmina do campeão
    a partir da guarda e acende as runas."""
    rc = lambda c, name, v: ramp_color(c, name, v)

    def lit(col, c, extra=0.0):
        return shade(col, face_shade(c, 0.06, -0.16) + 0.9 * edge_ao(c, 0.06, 0.5) + extra)

    def tone(c, base, amp, seed):
        q = {a: np.floor(c[a] * 2 + 1e-4) / 2 for a in ("wx", "wy", "wz")}
        return base + amp * (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=seed) - 0.5)

    def local_y(c):
        return c["cube"].frm[1] + c["fy"] * c["cube"].size[1]

    def litb(col, c, extra=0.0):
        """Luz de lâmina: a face conta, a quina quase não (cada trecho da lâmina não vira uma faixa)."""
        return shade(col, face_shade(c, 0.06, -0.12) + 0.25 * edge_ao(c, 0.06, 0.5) + extra)

    def flat(c):
        return c["face"] in ("east", "west")

    def macula(c, col, from_y=8.75, length=19.0):
        """A Mácula escurece a lâmina do campeão a partir da guarda (fases 2 e 3), em borda irregular."""
        reach = {1: 0.0, 2: 0.35, 3: 0.75}[stage()]
        if reach <= 0:
            return col
        ly = local_y(c)
        u = (from_y - ly) / length
        edge = reach + 0.08 * (cell_rand(0 * ly, np.floor(ly * 2), 0 * ly, 1.0, seed=74) - 0.5)
        return np.where((u < edge)[..., None], mix(col, rc(c, "sombra_funda", 0.12), 0.85), col)

    def polished(c, ramp_mid, ramp_edge, v_mid, v_edge, seed):
        """Lâmina polida: o fio em bisel claro nas faces chatas, o miolo um tom abaixo, e um reflexo em diagonal."""
        f = flat(c)
        # o fio claro: o bisel nas faces chatas e as faces do fio (norte/sul); as tampas (cima/baixo) no tom do miolo
        if f:
            bevel = np.abs(c["fz"] - 0.5) > 0.28
        else:
            bevel = np.full((c["h"], c["w"]), c["face"] in ("north", "south"))
        col = rc(c, ramp_mid, v_mid + grain(c, seed, 0.012) + 0.06 * (c["fy"] - 0.5))
        return np.where(bevel[..., None], rc(c, ramp_edge, v_edge), col)

    def glyphs(c, seed):
        """Runas em glifos de 3x3 texels, um a cada 3 px (três linhas vazias entre eles), na face chata do sulco
        (3 texels de largura). -> máscara."""
        ly = local_y(c)
        row_all = np.floor((ly - c["cube"].frm[1]) * 2 + 1e-4).astype(int)     # texel, de baixo para cima
        cell = row_all // 6
        row = 2 - (row_all % 6)                                                  # 0 em cima do glifo; < 0 = vão
        col_i = np.clip(np.floor(c["fz"] * 3).astype(int), 0, 2)
        pick = (cell_rand(cell.astype(float), 0.0 * cell, 0.0 * cell, 1.0, seed=seed) * len(GLYPHS)).astype(int)
        pick = np.clip(pick, 0, len(GLYPHS) - 1)
        out = np.zeros(np.shape(ly), bool)
        for gi, g in enumerate(GLYPHS):
            bits = np.array([[ch == "#" for ch in line] for line in g])
            sel = (pick == gi) & (row >= 0)
            out |= sel & bits[np.clip(row, 0, 2), col_i]
        return out

    # --- metais e couro
    @m.face_material("sw_steel")
    def _(c):
        v = tone(c, 0.58, 0.06, 201) + 0.14 * (c["edge"] < 1)
        return Paint(rgb=to_rgb(lit(rc(c, "aco_claro", v), c)))

    @m.face_material("sw_dark")
    def _(c):
        # aço enegrecido com friso de ouro nas quinas
        col = rc(c, "aco_negro", tone(c, 0.30, 0.06, 202))
        if min(c["w"], c["h"]) >= 4:
            col = np.where((c["edge"] < 1)[..., None], rc(c, "ouro_velho", 0.50), col)
        else:
            col = rc(c, "aco_negro", tone(c, 0.30, 0.06, 202) + 0.16 * (c["edge"] < 1))
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sw_gold")
    def _(c):
        # ouro velho: quinas claras, um friso escuro logo para dentro, o miolo com variação
        v = tone(c, 0.52, 0.08, 203) + 0.18 * (c["edge"] < 1) - 0.12 * (c["edge"] == 1)
        return Paint(rgb=to_rgb(lit(rc(c, "ouro_velho", v), c)))

    @m.face_material("sw_gem")
    def _(c):
        # vinho da casa: fundo escuro, um brilho de luz num canto (pintado; na fase 1 nada nele brilha)
        col = rc(c, "gema_vinho", 0.30 + 0.30 * (1 - c["fy"]) * (1 - c["fx"]))
        spark = (c["fx"] < 0.34) & (c["fy"] > 0.66)
        col = np.where(spark[..., None], rc(c, "gema_vinho", 0.90), col)
        return Paint(rgb=to_rgb(shade(col, face_shade(c, 0.04, -0.10))))

    @m.face_material("sw_grip")
    def _(c):
        # couro vinho escuro com o fio de ouro em espiral
        ly = local_y(c)
        lat = c["fz"] if flat(c) else c["fx"]
        wire = ((ly * 2 + lat * 2) % 2) < 0.5
        col = np.where(wire[..., None], rc(c, "ouro_velho", 0.62), rc(c, "couro_vinho", tone(c, 0.34, 0.05, 204)))
        return Paint(rgb=to_rgb(lit(col, c)))

    # --- lâminas do campeão
    @m.face_material("sw_blade")
    def _(c):
        col = polished(c, "aco_claro", "prata_viva", 0.66, 0.92, 205)
        return Paint(rgb=to_rgb(litb(macula(c, col), c, 0.04)))

    @m.face_material("sw_fuller_runes")
    def _(c):
        # sulco de aço escuro com runas de ouro embutidas; a Mácula as acende em violeta (fases 2 e 3)
        col = rc(c, "aco_claro", 0.50 + grain(c, 206, 0.01))
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat(c):
            rune = glyphs(c, 207)
            st = stage()
            rune_col = rc(c, "ouro_velho", 0.66) if st == 1 else rc(c, "cristal", 0.70 if st == 2 else 0.85)
            col = np.where(rune[..., None], rune_col, col)
            glow = rune & (st >= 2)
        return Paint(rgb=to_rgb(litb(col, c)), glow=glow)

    @m.face_material("sw_fuller_line")
    def _(c):
        # sulco escuro com um filete de ouro no meio (violeta aceso nas fases 2 e 3)
        col = rc(c, "aco_claro", 0.48 + grain(c, 209, 0.01))
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat(c):
            line = np.abs(c["fz"] - 0.5) < 0.26
            st = stage()
            col = np.where(line[..., None], rc(c, "ouro_velho", 0.62) if st == 1 else rc(c, "cristal", 0.75), col)
            glow = line & (st >= 2)
        return Paint(rgb=to_rgb(litb(col, c)), glow=glow)

    # --- a espada da sombra (prata e ouro velho)
    @m.face_material("sws_gold")
    def _(c):
        v = tone(c, 0.52, 0.06, 211) + 0.18 * (c["edge"] < 1) - 0.10 * (c["edge"] == 1)
        return Paint(rgb=to_rgb(lit(rc(c, "ouro_palido", v), c)))

    @m.face_material("sws_feather")
    def _(c):
        # pena de ouro: a haste clara no meio, a ponta mais escura
        shaft = np.abs(c["fy"] - 0.5) < 0.3
        v = 0.50 + 0.16 * shaft + 0.12 * (c["edge"] < 1)
        return Paint(rgb=to_rgb(lit(rc(c, "ouro_palido", v), c)))

    @m.face_material("sws_sun")
    def _(c):
        # o sol da Igreja em ouro, com raios; o centro rachado pela Mácula (um risco aceso)
        col = rc(c, "ouro_palido", 0.50 + 0.14 * (c["edge"] < 1))
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat(c):
            du, dv = c["fz"] - 0.5, c["fy"] - 0.5
            r = np.hypot(du, dv)
            ray = (np.cos(8 * np.arctan2(dv, du)) > 0.55) & (r > 0.22) & (r < 0.5)
            disk = r < 0.22
            col = np.where((disk | ray)[..., None], rc(c, "ouro_palido", 0.82), col)
            crack = disk & (np.abs(du + 0.3 * dv) < 0.08)
            col = np.where(crack[..., None], lab_of((240, 120, 210)), col)
            glow = crack
        return Paint(rgb=to_rgb(lit(col, c)), glow=glow)

    @m.face_material("sws_silver")
    def _(c):
        # prata viva da estátua: fio claro que acende de leve (como antes), miolo prata, reflexo em diagonal
        col = polished(c, "prata_viva", "prata_viva", 0.72, 0.95, 212)
        edge = (np.abs(c["fz"] - 0.5) > 0.36) & flat(c)
        return Paint(rgb=to_rgb(litb(col, c, 0.04)), glow=edge)

    def veins(c):
        """Veios da Mácula na prata: rede fina (worley) mais densa perto do sol e da quebra."""
        f1, f2, cid = worley3(c["wx"] * 1.4, c["wy"] * 0.9, c["wz"] * 1.4, 0.30, seed=215)
        return ((f2 - f1) < 0.05) & (cid > 0.45)

    @m.face_material("sws_silver_mac")
    def _(c):
        col = polished(c, "prata", "prata_viva", 0.56, 0.86, 216)
        col = mix(col, rc(c, "sombra", 0.30), 0.30)                # a prata embaçada pela sombra
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat(c):
            v = veins(c)
            col = np.where(v[..., None], lab_of((236, 118, 208)), col)
            glow = v
        return Paint(rgb=to_rgb(litb(col, c)), glow=glow)

    @m.face_material("sws_fuller")
    def _(c):
        # sulco de prata escura com a inscrição da estátua em ouro
        col = rc(c, "prata_viva", 0.56 + grain(c, 213, 0.01))
        if flat(c):
            col = np.where(glyphs(c, 214)[..., None], rc(c, "ouro_palido", 0.70), col)
        return Paint(rgb=to_rgb(litb(col, c)))

    @m.face_material("sws_fuller_mac")
    def _(c):
        # a inscrição tomada: as letras acesas em violeta
        col = mix(rc(c, "prata", 0.50 + grain(c, 217, 0.01)), rc(c, "sombra", 0.3), 0.3)
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat(c):
            g = glyphs(c, 214)
            col = np.where(g[..., None], lab_of((240, 130, 215)), col)
            glow = g
        return Paint(rgb=to_rgb(litb(col, c)), glow=glow)


# =================================================================================== prévia das variantes
NAMES = {"campeao": {"A": "Coroa do Torneio", "B": "Flamberge"},
         "sombra": {"A": "Montante da Catedral", "B": "Tomada pela Mácula"}}


def preview(out=None):
    """Monta só as espadas (sem o corpo nem as animações), uma por variante, e grava uma folha de comparação."""
    import json
    from pathlib import Path
    from PIL import Image, ImageDraw
    from forge.core import Model
    from forge import render as R
    from forge.mobs import fallen_champion as fc, fallen_shade as FS, fallen_macula as MAC
    base = Path(__file__).resolve().parents[1] / "out" / "espadas"
    tiles = []
    for who in ("campeao", "sombra"):
        for v in "AB":
            m = Model(f"espada_{who}_{v}", texture=128, nature="corrompido:humanoide/abissal", k=2, color="free")
            fc.ramps(m)
            FS.ramps(m)
            MAC.ramps(m)
            ramps(m)
            m.corrupt = []
            m.bone("root", None, (0, 0, 0))
            if who == "campeao":
                m.bone("forearm_r", "root", (0, 0, 0))
                champion_sword(m, m.box, fc.SWORD_X, v)
                bone = "sword"
            else:
                m.bone("shade_hand_r", "root", (0, 0, 0))
                shade_sword(m, m.box, "shade_hand_r", 10.0, FS.SZ, v, MAC)
                bone = "shade_sword"
            fc.paint(m)
            FS.paint(m)
            MAC.paint_crystal(m)
            paint(m)
            files = m.build(base / f"{who}_{v}")
            geo, tex = R.Geo(files["geo"]), Image.open(files["tex"])
            raw = {b["name"]: b for b in json.loads(Path(files["geo"]).read_text())["minecraft:geometry"][0]["bones"]}
            pose = {}
            for b in raw:                    # tudo reto: zera a rotação de repouso da espada (e de quem pende)
                if b in (bone, "ribbon"):
                    r = raw[b].get("rotation", [0, 0, 0])
                    pose[b] = (np.array([-r[0], -r[1], -r[2]], float), np.zeros(3), np.ones(3))
            pts = np.concatenate([P for P, *_ in R.build_triangles(geo, pose)])
            c = (pts.max(0) + pts.min(0)) / 2
            h = np.ptp(pts[:, 1])
            row = []
            for yaw, pitch in ((90, 6), (55, 14), (0, 6)):
                im = R.render(geo, tex, pose, R.Camera(yaw, pitch, 0.86 * 560 / h, c, (260, 600)), ssaa=2,
                              ground=False)
                row.append(im)
            tile = Image.new("RGB", (260 * 3, 640), (236, 233, 240))
            for i, im in enumerate(row):
                tile.paste(im, (260 * i, 40))
            ImageDraw.Draw(tile).text((8, 10), f"{'Campeão' if who == 'campeao' else 'Sombra'} {v}: {NAMES[who][v]}",
                                      fill=(30, 30, 40))
            tiles.append(tile)
    sheet = Image.new("RGB", (780 * 2, 640 * 2), (255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, (780 * (i % 2), 640 * (i // 2)))
    out = Path(out) if out else base / "espadas.png"
    sheet.save(out)
    print(out)
    return out


if __name__ == "__main__":
    preview()
