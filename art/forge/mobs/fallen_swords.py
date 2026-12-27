"""As espadas do Campeão Caído e da Sombra, em variantes (pedido do usuário, 2026-12-10: "ele é um boss, um campeão; a
espada está sem graça, a da sombra também; mais fantasy").

Rodada 2: lâmina maior e guarda menor na A; cor por material; a da sombra em metal, penas finas, a Mácula em veios e
agulhas finas. Rodada 3 (2026-12-10): "a temática precisa ser mais sombria, nas duas; o nível de detalhe está ok;
estética escura com entalhes rúnicos brilhantes; as runas brilham em padrões diferentes para cada golpe (telegrafia)".
Daí: aço enegrecido com o fio gasto claro, ouro escurecido, couro preto; a da sombra numa liga negra puxada para o
violeta, guarda de ferro velho com fio de prata manchada e um sol negro de anel aceso. As RUNAS são peças próprias
(um osso cada, `<espada>_rune_<i>`, da guarda para a ponta) por cima do sulco, com o glifo aceso (glowmask) e o resto
transparente; por baixo, no sulco, o mesmo glifo entalhado escuro. Em repouso ficam acesas; as animações de golpe as
apagam e acendem num padrão por golpe (escala 0/1, `fallen_champion.rune_pattern`). Cor: no campeão, brasa dourada na
fase 1, violeta nas fases 2 e 3 (a Mácula tomando a espada); na sombra, violeta.

Campeão (osso `sword`, pivô na mão em (6, 11, 0); largura da lâmina em Z, espessura em X, ponta para −Y):
  A "Coroa do Torneio"  lâmina longa e larga com ombros, 6 runas no sulco, guarda pequena de asas, pedra vinho, pomo
                        de gema
  B "Flamberge"         lâmina ondulada, 4 runas, dentes de aparar, cruzeta em chifres, pomo de argola com gema
Sombra (osso `shade_sword`, pivô na mão em (10, 23, SZ); mesmos eixos):
  A "Montante da Catedral"  cruz no pomo, asas de anjo em penas finas, sol negro aceso, 6 runas, fio de prata
  B "Tomada pela Mácula"    o mesmo, com veios violeta acesos, a ponta partida e agulhas finas de cristal

O pivô (a mão) e o pomo (onde as mãos pousam no perch) não saem do lugar: as animações aprovadas continuam valendo.
Escolha em fallen_champion.SWORD e fallen_shade.SHADE_SWORD; prévia: python -m forge.mobs.fallen_swords
"""
import math

import numpy as np

from forge.core import (Paint, edge_ao, face_shade, grain, cell_rand, ramp_color, mix, shade, lab_of, to_rgb,
                        worley3)

# runas (3x3 texels): sorteadas por índice, fixas entre builds
GLYPHS = [["#.#", ".#.", "#.#"], ["###", ".#.", ".#."], ["#..", "###", "..#"], [".#.", "###", ".#."],
          ["##.", "#.#", "##."], ["#.#", "###", "#.#"], [".##", "#..", ".##"], ["###", "#.#", "#.."]]
RUNE_H = 1.5                     # altura de um glifo (3 texels em k=2)
# registro preenchido pela geometria e lido pela pintura: cubo da runa -> glifo; cubo do sulco -> [(y0, y1, glifo)]
RUNE_CUBES: dict = {}
FULLER_SLOTS: dict = {}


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
    """Lâmina em trechos que afinam meio pixel por vez: rows = [(y de baixo, meia largura), ...] de cima para baixo."""
    y0 = top
    for i, (y1, half) in enumerate(rows):
        B(bone, f"{bone}:{prefix}_{i}", (x - 0.5, y1, z - half), (x + 0.5, y0, z + half), mat)
        y0 = y1
    return y0


def fuller_runes(m, B, bone, x, z, y_lo, y_hi, top, step, n, mat_fuller, mat_glow, seed):
    """O sulco (de y_lo a y_hi, 1,5 px de largura, saltado meio pixel da lâmina) com n runas a partir de `top`, uma a
    cada `step` px. Cada runa é um osso (`<bone>_rune_<i>`, i = 0 junto da guarda) com uma peça 0,25 px por fora do
    sulco: o glifo aceso, o resto transparente. -> lista dos ossos das runas."""
    fname = f"{bone}:fuller"
    B(bone, fname, (x - 0.75, y_lo, z - 0.75), (x + 0.75, y_hi, z + 0.75), mat_fuller)
    slots, bones = [], []
    for i in range(n):
        y1 = top - step * i
        y0 = y1 - RUNE_H
        g = (i * 5 + seed) % len(GLYPHS)
        slots.append((y0, y1, g))
        rb = m.bone(f"{bone}_rune_{i}", bone, (x, (y0 + y1) / 2, z))
        cname = f"{rb}:glyph"
        B(rb, cname, (x - 1.0, y0, z - 0.75), (x + 1.0, y1, z + 0.75), mat_glow)
        RUNE_CUBES[cname] = g
        bones.append(rb)
    FULLER_SLOTS[fname] = slots
    m.rune_bones = getattr(m, "rune_bones", {})
    m.rune_bones[bone] = bones
    return bones


# =================================================================================== campeão
def champion_A(m, B, x):
    s = "sword"
    B(s, f"{s}:pommel_cup", (x - 0.75, 15.0, -1.0), (x + 0.75, 15.5, 1.0), "sw_gold")
    B(s, f"{s}:pommel_gem", (x - 0.5, 15.25, -1.0), (x + 0.5, 17.25, 1.0), "sw_gem",
      pivot=(x, 16.25, 0), rot=(45, 0, 0))
    B(s, f"{s}:pommel_spike", (x - 0.25, 17.0, -0.25), (x + 0.25, 18.0, 0.25), "sw_gold")
    B(s, f"{s}:grip", (x - 0.5, 10.5, -0.75), (x + 0.5, 15.0, 0.75), "sw_grip")
    B(s, f"{s}:ferrule_top", (x - 0.75, 14.5, -1.0), (x + 0.75, 15.0, 1.0), "sw_gold")
    B(s, f"{s}:ferrule_low", (x - 0.75, 10.25, -1.0), (x + 0.75, 10.75, 1.0), "sw_gold")
    B(s, f"{s}:guard", (x - 0.75, 8.75, -1.5), (x + 0.75, 10.25, 1.5), "sw_dark")
    B(s, f"{s}:guard_gem", (x - 1.0, 9.0, -0.5), (x + 1.0, 10.0, 0.5), "sw_gem")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(s, f"{s}:wing_{k}1", (x - 0.5, 9.25, p(1.5, 3.0)[0]), (x + 0.5, 10.0, p(1.5, 3.0)[1]), "sw_dark")
        B(s, f"{s}:wing_{k}2", (x - 0.25, 9.75, p(2.75, 3.75)[0]), (x + 0.25, 11.0, p(2.75, 3.75)[1]), "sw_dark")
        B(s, f"{s}:wing_{k}3", (x - 0.25, 10.75, p(3.5, 4.0)[0]), (x + 0.25, 12.0, p(3.5, 4.0)[1]), "sw_gold")
        B(s, f"{s}:barb_{k}", (x - 0.25, 8.0, p(1.75, 2.25)[0]), (x + 0.25, 9.0, p(1.75, 2.25)[1]), "sw_gold")
    blade_steps(B, s, x, 0.0, 9.0, [(7.5, 1.25), (6.25, 2.0), (5.25, 1.75), (-3.5, 1.5), (-5.5, 1.25),
                                    (-7.0, 1.0), (-8.25, 0.75), (-9.25, 0.5), (-10.25, 0.25)], "sw_blade")
    fuller_runes(m, B, s, x, 0.0, -5.0, 7.0, 6.75, 2.0, 6, "sw_fuller", "sw_rune_glow", 1)
    return 10.5          # y do nó da fita


def champion_B(m, B, x):
    s = "sword"
    B(s, f"{s}:ring_low", (x - 0.5, 15.0, -1.25), (x + 0.5, 15.5, 1.25), "sw_gold")
    B(s, f"{s}:ring_top", (x - 0.5, 17.5, -1.25), (x + 0.5, 18.0, 1.25), "sw_gold")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:ring_{k}", (x - 0.5, 15.5, _pair(1.0, 1.5, sg)[0]), (x + 0.5, 17.5, _pair(1.0, 1.5, sg)[1]),
          "sw_gold")
    B(s, f"{s}:ring_gem", (x - 0.75, 16.0, -0.5), (x + 0.75, 17.0, 0.5), "sw_gem")
    B(s, f"{s}:ring_post", (x - 0.25, 15.5, -0.25), (x + 0.25, 16.0, 0.25), "sw_gold")
    B(s, f"{s}:grip", (x - 0.5, 10.5, -0.75), (x + 0.5, 15.0, 0.75), "sw_grip")
    B(s, f"{s}:ferrule_low", (x - 0.75, 10.25, -1.0), (x + 0.75, 10.75, 1.0), "sw_gold")
    B(s, f"{s}:guard", (x - 0.75, 9.0, -1.5), (x + 0.75, 10.25, 1.5), "sw_dark")
    B(s, f"{s}:guard_gem", (x - 1.0, 9.25, -0.5), (x + 1.0, 10.0, 0.5), "sw_gem")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(s, f"{s}:horn_{k}1", (x - 0.5, 9.25, p(1.5, 3.0)[0]), (x + 0.5, 10.25, p(1.5, 3.0)[1]), "sw_dark")
        B(s, f"{s}:horn_{k}2", (x - 0.5, 8.5, p(2.75, 4.0)[0]), (x + 0.5, 9.75, p(2.75, 4.0)[1]), "sw_dark")
        B(s, f"{s}:horn_{k}3", (x - 0.25, 7.25, p(3.5, 4.25)[0]), (x + 0.25, 8.75, p(3.5, 4.25)[1]), "sw_dark")
        B(s, f"{s}:horn_{k}4", (x - 0.25, 6.25, p(3.25, 3.75)[0]), (x + 0.25, 7.25, p(3.25, 3.75)[1]), "sw_gold")
    B(s, f"{s}:ricasso", (x - 0.5, 6.5, -1.0), (x + 0.5, 9.25, 1.0), "sw_blade")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:lug_{k}", (x - 0.25, 6.0, _pair(1.0, 2.25, sg)[0]), (x + 0.25, 6.75, _pair(1.0, 2.25, sg)[1]),
          "sw_gold")
    # lâmina flamejante: gomos de 1 px cujo centro segue uma onda de meia amplitude 0,25 (o sulco cabe dentro)
    y, i = 6.5, 0
    while y > -7.5:
        u = max(0.0, (y + 7.5) / 14.0)
        half = max(0.5, round((0.75 + 0.75 * u) * 4) / 4)
        c = 0.25 * round(math.sin(i * math.pi / 3) * 1.15)
        B(s, f"{s}:wave_{i}", (x - 0.5, y - 1.0, c - half), (x + 0.5, y, c + half), "sw_blade")
        y -= 1.0
        i += 1
    B(s, f"{s}:tip", (x - 0.5, y - 1.0, -0.5), (x + 0.5, y, 0.5), "sw_blade")
    B(s, f"{s}:point", (x - 0.5, y - 2.0, -0.25), (x + 0.5, y - 1.0, 0.25), "sw_blade")
    fuller_runes(m, B, s, x, 0.0, -3.0, 7.0, 6.25, 2.25, 4, "sw_fuller", "sw_rune_glow", 3)
    return 11.0


CHAMPION = {"A": champion_A, "B": champion_B}


def champion_sword(m, B, x, variant):
    """A espada do campeão (geometria), com a fita. Chamada de fallen_champion.sword."""
    B = _snapped(B)
    m.bone("sword", "forearm_r", (x, 11.0, 0), (50, 0, 10))
    ry = CHAMPION[variant](m, B, x)
    # o nó tem osso próprio: no fim da luta a fita se desata do punho
    m.bone("ribbon_knot", "sword", (x, ry + 0.5, 0))
    B("ribbon_knot", "sword:ribbon_knot", (x - 1.0, ry, -1.0), (x + 1.0, ry + 1.0, 1.0), "ribbon")
    m.bone("ribbon", "sword", (x + 1.25, ry + 0.5, 0))
    m.card("ribbon", "ribbon:tail", (x + 1.25, ry - 3.5, -0.75), (x + 1.25, ry + 0.5, 0.75), "ribbon_card")
    m.hang("ribbon")


# =================================================================================== sombra
def shade_hilt(m, B, sw, x, z):
    """O cabo de catedral em ferro velho: cruz no pomo, punho longo enrolado em violeta escuro com dois anéis, o sol
    negro no centro da guarda, asas de anjo em penas finas e vazadas; dentes de aparar."""
    B(sw, f"{sw}:pommel", (x - 0.5, 28.0, z - 0.75), (x + 0.5, 29.0, z + 0.75), "sws_iron")
    B(sw, f"{sw}:cross_v", (x - 0.25, 29.0, z - 0.25), (x + 0.25, 31.0, z + 0.25), "sws_iron")
    B(sw, f"{sw}:cross_h", (x - 0.25, 29.75, z - 1.0), (x + 0.25, 30.25, z + 1.0), "sws_iron")
    B(sw, f"{sw}:grip", (x - 0.5, 21.5, z - 0.5), (x + 0.5, 28.0, z + 0.5), "shade_grip")
    for k, y0 in enumerate((24.5, 26.75)):
        B(sw, f"{sw}:band_{k}", (x - 0.75, y0, z - 0.75), (x + 0.75, y0 + 0.5, z + 0.75), "sws_iron")
    B(sw, f"{sw}:guard", (x - 0.5, 19.5, z - 1.25), (x + 0.5, 21.5, z + 1.25), "sws_iron")
    B(sw, f"{sw}:sun", (x - 0.75, 19.75, z - 0.75), (x + 0.75, 21.25, z + 0.75), "sws_sun")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(sw, f"{sw}:wing_{k}0", (x - 0.25, 20.0, z + p(1.25, 3.0)[0]), (x + 0.25, 20.75, z + p(1.25, 3.0)[1]),
          "sws_iron")
        for j, (a0, a1, y0) in enumerate(((2.5, 5.5, 20.75), (2.75, 5.0, 21.5), (2.5, 4.25, 22.25),
                                          (2.25, 3.5, 23.0))):
            B(sw, f"{sw}:feather_{k}{j}", (x - 0.25, y0, z + p(a0, a1)[0]), (x + 0.25, y0 + 0.5, z + p(a0, a1)[1]),
              "sws_feather")
    B(sw, f"{sw}:ricasso", (x - 0.5, 16.0, z - 1.0), (x + 0.5, 19.75, z + 1.0), "sws_blade")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(sw, f"{sw}:lug_{k}", (x - 0.25, 15.5, z + p(1.0, 2.25)[0]), (x + 0.25, 16.0, z + p(1.0, 2.25)[1]),
          "sws_iron")
        B(sw, f"{sw}:lug_{k}_tip", (x - 0.25, 16.0, z + p(1.75, 2.25)[0]), (x + 0.25, 16.75, z + p(1.75, 2.25)[1]),
          "sws_iron")


SHADE_BLADE = [(8.0, 1.75), (1.0, 1.5), (-1.5, 1.25), (-3.0, 1.0), (-4.0, 0.75), (-4.75, 0.5), (-5.5, 0.25)]


def shade_A(m, B, sw, x, z):
    shade_hilt(m, B, sw, x, z)
    blade_steps(B, sw, x, z, 16.0, SHADE_BLADE, "sws_blade")
    fuller_runes(m, B, sw, x, z, -2.5, 15.5, 15.0, 2.5, 6, "sws_fuller", "sws_rune_glow", 2)


def shade_B(m, B, sw, x, z, MAC):
    shade_hilt(m, B, sw, x, z)
    blade_steps(B, sw, x, z, 16.0, SHADE_BLADE[:3], "sws_blade_mac")
    B(sw, f"{sw}:break", (x - 0.5, -3.0, z - 0.25), (x + 0.5, -1.5, z + 1.25), "sws_blade_mac")
    B(sw, f"{sw}:break_tip", (x - 0.5, -3.75, z + 0.25), (x + 0.5, -3.0, z + 1.0), "sws_blade_mac")
    fuller_runes(m, B, sw, x, z, -1.0, 15.5, 15.0, 2.5, 6, "sws_fuller", "sws_rune_glow", 2)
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
def ramps(m):
    for name, base, kw in (("aco_claro", "ferro", dict(chroma=0.35, light=0.12)),
                           ("aco_negro", "ferro", dict(chroma=0.45, light=-0.16)),
                           ("ouro_escuro", "chama", dict(chroma=0.55, light=-0.10, hue=24)),
                           ("gema_vinho", "corpo", dict(chroma=0.95, light=-0.06)),
                           ("couro_negro", "terra", dict(chroma=0.25, light=-0.20)),
                           ("liga_negra", "macula", dict(chroma=0.22, light=-0.18)),
                           ("prata_manchada", "ferro", dict(chroma=0.25, light=0.02, warm=-0.25))):
        if name not in m.derived:
            m.ramp(name, base, **kw)


RUNE_EMBER = (255, 176, 72)          # campeão, fase 1: brasa dourada
RUNE_TAKEN = (232, 118, 206)         # fase 2: a Mácula entrando
RUNE_VOID = (204, 112, 255)          # fase 3 e a sombra: violeta


def paint(m, stage=lambda: 1):
    """Materiais das espadas. stage(): a fase da textura sendo pintada (1, 2, 3): a cor das runas do campeão e a
    Mácula escurecendo a lâmina dele a partir da guarda."""
    rc = lambda c, name, v: ramp_color(c, name, v)

    def lit(col, c, extra=0.0):
        return shade(col, face_shade(c, 0.06, -0.16) + 0.9 * edge_ao(c, 0.06, 0.5) + extra)

    def litb(col, c, extra=0.0):
        """Luz de lâmina: a face conta, a quina quase não (cada trecho não vira uma faixa)."""
        return shade(col, face_shade(c, 0.06, -0.12) + 0.25 * edge_ao(c, 0.06, 0.5) + extra)

    def tone(c, base, amp, seed):
        q = {a: np.floor(c[a] * 2 + 1e-4) / 2 for a in ("wx", "wy", "wz")}
        return base + amp * (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=seed) - 0.5)

    def local_y(c):
        return c["cube"].frm[1] + c["fy"] * c["cube"].size[1]

    def flat(c):
        return c["face"] in ("east", "west")

    def glyph_mask(c, slots):
        """Máscara dos glifos nos intervalos [(y0, y1, glifo)] do cubo (face chata, 3 texels de largura)."""
        ly = local_y(c)
        col_i = np.clip(np.floor(c["fz"] * 3).astype(int), 0, 2)
        out = np.zeros(np.shape(ly), bool)
        for y0, y1, g in slots:
            row = np.floor((y1 - ly) * 2 + 1e-4).astype(int)
            inside = (row >= 0) & (row <= 2)
            bits = np.array([[ch == "#" for ch in line] for line in GLYPHS[g]])
            out |= inside & bits[np.clip(row, 0, 2), col_i]
        return out

    def macula(c, col, from_y=8.75, length=19.0):
        reach = {1: 0.0, 2: 0.35, 3: 0.75}[stage()]
        if reach <= 0:
            return col
        ly = local_y(c)
        u = (from_y - ly) / length
        edge = reach + 0.08 * (cell_rand(0 * ly, np.floor(ly * 2), 0 * ly, 1.0, seed=74) - 0.5)
        return np.where((u < edge)[..., None], mix(col, rc(c, "sombra_funda", 0.16), 0.7), col)

    def dark_blade(c, ramp_mid, ramp_edge, v_mid, v_edge, seed):
        """Lâmina escura: o miolo enegrecido, o fio gasto claro (bisel nas faces chatas e as faces do fio), as tampas
        no tom do miolo."""
        if flat(c):
            bevel = np.abs(c["fz"] - 0.5) > 0.32
        else:
            bevel = np.full((c["h"], c["w"]), c["face"] in ("north", "south"))
        col = rc(c, ramp_mid, v_mid + grain(c, seed, 0.014) + 0.05 * (c["fy"] - 0.5))
        return np.where(bevel[..., None], rc(c, ramp_edge, v_edge), col)

    def rune_paint(c, rgb):
        """A peça da runa: o glifo aceso nas faces chatas, o resto transparente."""
        g = RUNE_CUBES.get(c["cube"].name, 0)
        if flat(c):
            mask = glyph_mask(c, [(c["cube"].frm[1], c["cube"].frm[1] + c["cube"].size[1], g)])
        else:
            mask = np.zeros((c["h"], c["w"]), bool)
        col = np.broadcast_to(lab_of(rgb), (c["h"], c["w"], 3)).copy()
        return Paint(rgb=to_rgb(col), alpha=mask.astype(float), glow=mask)

    # --- campeão
    @m.face_material("sw_dark")
    def _(c):
        # aço enegrecido; nas faces largas um friso de ouro escurecido
        col = rc(c, "aco_negro", tone(c, 0.26, 0.06, 202) + 0.14 * (c["edge"] < 1))
        if min(c["w"], c["h"]) >= 4:
            col = np.where((c["edge"] < 1)[..., None], rc(c, "ouro_escuro", 0.46), col)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sw_gold")
    def _(c):
        v = tone(c, 0.40, 0.08, 203) + 0.18 * (c["edge"] < 1) - 0.10 * (c["edge"] == 1)
        return Paint(rgb=to_rgb(lit(rc(c, "ouro_escuro", v), c)))

    @m.face_material("sw_gem")
    def _(c):
        col = rc(c, "gema_vinho", 0.22 + 0.30 * (1 - c["fy"]) * (1 - c["fx"]))
        spark = (c["fx"] < 0.34) & (c["fy"] > 0.66)
        col = np.where(spark[..., None], rc(c, "gema_vinho", 0.80), col)
        return Paint(rgb=to_rgb(shade(col, face_shade(c, 0.04, -0.10))))

    @m.face_material("sw_grip")
    def _(c):
        # couro negro com o fio de ouro escurecido em espiral
        ly = local_y(c)
        lat = c["fz"] if flat(c) else c["fx"]
        wire = ((ly * 2 + lat * 2) % 2) < 0.5
        col = np.where(wire[..., None], rc(c, "ouro_escuro", 0.46), rc(c, "couro_negro", tone(c, 0.30, 0.05, 204)))
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sw_blade")
    def _(c):
        col = dark_blade(c, "aco_negro", "aco_claro", 0.44, 0.76, 205)
        return Paint(rgb=to_rgb(litb(macula(c, col), c)))

    @m.face_material("sw_fuller")
    def _(c):
        # sulco mais fundo que a lâmina, com os glifos entalhados (aparecem quando a runa apaga)
        col = rc(c, "aco_negro", 0.36 + grain(c, 206, 0.01))
        if flat(c):
            col = np.where(glyph_mask(c, FULLER_SLOTS.get(c["cube"].name, []))[..., None],
                           rc(c, "aco_negro", 0.10), col)
        return Paint(rgb=to_rgb(litb(col, c)))

    @m.face_material("sw_rune_glow")
    def _(c):
        return rune_paint(c, {1: RUNE_EMBER, 2: RUNE_TAKEN, 3: RUNE_VOID}[stage()])

    # --- sombra
    @m.face_material("sws_iron")
    def _(c):
        # ferro velho, quase negro, o fio de prata manchada nas quinas
        col = rc(c, "liga_negra", tone(c, 0.30, 0.06, 211))
        col = np.where((c["edge"] < 1)[..., None], rc(c, "prata_manchada", 0.50), col)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sws_feather")
    def _(c):
        shaft = np.abs(c["fy"] - 0.5) < 0.3
        col = rc(c, "liga_negra", 0.26 + 0.10 * shaft)
        col = np.where(((c["edge"] < 1) & ~shaft)[..., None], rc(c, "prata_manchada", 0.44), col)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sws_sun")
    def _(c):
        # o sol negro: disco escuro com o anel e os raios acesos em violeta, o miolo rachado
        col = rc(c, "liga_negra", 0.18 + 0.08 * (c["edge"] < 1))
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat(c):
            du, dv = c["fz"] - 0.5, c["fy"] - 0.5
            r = np.hypot(du, dv)
            ring = (r > 0.18) & (r < 0.3)
            ray = (np.cos(8 * np.arctan2(dv, du)) > 0.6) & (r > 0.3) & (r < 0.5)
            lit_ = ring | ray
            col = np.where(lit_[..., None], lab_of(RUNE_VOID), col)
            glow = lit_
        return Paint(rgb=to_rgb(lit(col, c)), glow=glow)

    @m.face_material("sws_blade")
    def _(c):
        col = dark_blade(c, "liga_negra", "prata_manchada", 0.42, 0.68, 212)
        return Paint(rgb=to_rgb(litb(col, c)))

    def veins(c):
        f1, f2, cid = worley3(c["wx"] * 1.4, c["wy"] * 0.9, c["wz"] * 1.4, 0.30, seed=215)
        return ((f2 - f1) < 0.05) & (cid > 0.45)

    @m.face_material("sws_blade_mac")
    def _(c):
        col = dark_blade(c, "liga_negra", "prata_manchada", 0.26, 0.58, 216)
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat(c):
            v = veins(c)
            col = np.where(v[..., None], lab_of(RUNE_VOID), col)
            glow = v
        return Paint(rgb=to_rgb(litb(col, c)), glow=glow)

    @m.face_material("sws_fuller")
    def _(c):
        col = rc(c, "liga_negra", 0.34 + grain(c, 213, 0.01))
        if flat(c):
            col = np.where(glyph_mask(c, FULLER_SLOTS.get(c["cube"].name, []))[..., None],
                           rc(c, "liga_negra", 0.08), col)
        return Paint(rgb=to_rgb(litb(col, c)))

    @m.face_material("sws_rune_glow")
    def _(c):
        return rune_paint(c, RUNE_VOID)


# =================================================================================== prévia das variantes
NAMES = {"campeao": {"A": "Coroa do Torneio", "B": "Flamberge"},
         "sombra": {"A": "Montante da Catedral", "B": "Tomada pela Mácula"}}


def preview(out=None, off=()):
    """Monta só as espadas (sem o corpo nem as animações), uma por variante, e grava uma folha de comparação.
    off: índices de runa apagadas na prévia (para ver o entalhe por baixo)."""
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
            for b in raw:
                if b in (bone, "ribbon"):
                    r = raw[b].get("rotation", [0, 0, 0])
                    pose[b] = (np.array([-r[0], -r[1], -r[2]], float), np.zeros(3), np.ones(3))
            for i in off:
                rb = f"{bone}_rune_{i}"
                if rb in raw:
                    pose[rb] = (np.zeros(3), np.zeros(3), np.zeros(3))
            pts = np.concatenate([P for P, *_ in R.build_triangles(geo, pose)])
            c = (pts.max(0) + pts.min(0)) / 2
            h = np.ptp(pts[:, 1])
            row = []
            for yaw, pitch in ((90, 6), (55, 14), (0, 6)):
                im = R.render(geo, tex, pose, R.Camera(yaw, pitch, 0.86 * 560 / h, c, (260, 600)), ssaa=2,
                              ground=False, bg=(70, 68, 78))
                row.append(im)
            tile = Image.new("RGB", (260 * 3, 640), (70, 68, 78))
            for i, im in enumerate(row):
                tile.paste(im, (260 * i, 40))
            ImageDraw.Draw(tile).text((8, 10), f"{'Campeão' if who == 'campeao' else 'Sombra'} {v}: {NAMES[who][v]}",
                                      fill=(235, 235, 240))
            tiles.append(tile)
    sheet = Image.new("RGB", (780 * 2, 640 * 2), (70, 68, 78))
    for i, t in enumerate(tiles):
        sheet.paste(t, (780 * (i % 2), 640 * (i // 2)))
    out = Path(out) if out else base / "espadas.png"
    sheet.save(out)
    print(out)
    return out


if __name__ == "__main__":
    import sys
    preview(off=[int(a) for a in sys.argv[1:]])
