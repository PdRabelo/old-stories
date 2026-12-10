"""As espadas do Campeão Caído e da Sombra, em variantes (pedido do usuário, 2026-12-10: "ele é um boss, um campeão; a
espada está sem graça, a da sombra também; mais fantasy").

Campeão (osso `sword`, pivô na mão em (6, 11, 0); largura da lâmina em Z, espessura em X, ponta para −Y):
  A "Coroa do Torneio"  heroica: lâmina larga com ombros logo abaixo da cruzeta, nervura central gravada com runas
                        (prata; a Mácula as acende em violeta nas fases 2 e 3), cruzeta de asas que sobem para o punho
                        com a pedra vinho da casa, pomo de gema em diamante com espigão
  B "Flamberge"         sombria: lâmina ondulada nos dois fios (chama), dentes de aparar na base, cruzeta em chifres
                        que curvam para a lâmina, pomo de argola
Sombra (osso `shade_sword`, pivô na mão em (10, 23, SZ); mesmos eixos):
  A "Montante da Catedral"  o montante da estátua inteiro: cabo de catedral (asas de anjo em penas, medalhão de sol, cruz
                            no pomo), dentes de aparar, lâmina larga de pedra pálida com inscrição e uma rachadura viva
  B "Estátua partida"       o mesmo cabo; a lâmina de pedra quebrou no meio e a Mácula completou o resto em cristal

O pivô (a mão) e o pomo (onde as mãos pousam no perch) não saem do lugar: as animações aprovadas continuam valendo.
Escolha em fallen_champion.SWORD e fallen_shade.SHADE_SWORD; prévia: python -m forge.mobs.fallen_swords
"""
import math

import numpy as np

from forge.core import (Paint, edge_ao, face_shade, grain, smoothstep, cell_rand, ramp_color, mix, shade, lab_of,
                        to_rgb)


def _pair(z0, z1, sg):
    return tuple(sorted((sg * z0, sg * z1)))


def _snapped(B0):
    """Caixa com o tamanho arredondado para meio pixel (k=2), a partir de 'frm' (o eixo de tamanho 0 de uma carta
    fica 0)."""
    def B(bone, name, frm, to, mat, **kw):
        to = tuple(f + (0.0 if t == f else max(0.5, round((t - f) * 2) / 2)) for f, t in zip(frm, to))
        return B0(bone, name, frm, to, mat, **kw)
    return B


# =================================================================================== campeão
def champion_A(m, B, x):
    s = "sword"
    # pomo: engaste de aço, gema vinho em diamante (girada 45° em X: losango visto de lado), espigão
    B(s, f"{s}:pommel_cup", (x - 0.75, 15.0, -1.0), (x + 0.75, 15.75, 1.0), "sw_gold")
    B(s, f"{s}:pommel_gem", (x - 0.5, 15.25, -1.0), (x + 0.5, 17.25, 1.0), "sw_gem",
      pivot=(x, 16.25, 0), rot=(45, 0, 0))
    B(s, f"{s}:pommel_spike", (x - 0.25, 17.0, -0.25), (x + 0.25, 18.5, 0.25), "sw_gold")
    # punho com fio de prata em espiral e dois anéis
    B(s, f"{s}:grip", (x - 0.5, 10.5, -0.75), (x + 0.5, 15.0, 0.75), "sw_grip")
    B(s, f"{s}:ferrule_top", (x - 0.75, 14.5, -1.0), (x + 0.75, 15.0, 1.0), "sw_gold")
    B(s, f"{s}:ferrule_low", (x - 0.75, 10.25, -1.0), (x + 0.75, 10.75, 1.0), "sw_gold")
    # cruzeta de asas: bloco central com a pedra, braços que abrem e sobem em três penas para o punho; um espinho
    # pequeno desce de cada braço para a lâmina
    B(s, f"{s}:guard", (x - 0.75, 8.5, -1.75), (x + 0.75, 10.25, 1.75), "sw_gold")
    B(s, f"{s}:guard_gem", (x - 1.0, 8.75, -0.75), (x + 1.0, 10.0, 0.75), "sw_gem")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:wing_{k}1", (x - 0.5, 9.0, _pair(1.75, 3.5, sg)[0]), (x + 0.5, 10.0, _pair(1.75, 3.5, sg)[1]),
          "sw_gold")
        B(s, f"{s}:wing_{k}2", (x - 0.5, 9.5, _pair(3.0, 4.75, sg)[0]), (x + 0.5, 11.0, _pair(3.0, 4.75, sg)[1]),
          "sw_gold")
        B(s, f"{s}:wing_{k}3", (x - 0.5, 10.5, _pair(4.25, 5.75, sg)[0]), (x + 0.5, 12.25, _pair(4.25, 5.75, sg)[1]),
          "sw_gold")
        B(s, f"{s}:wing_{k}4", (x - 0.25, 12.0, _pair(5.0, 6.0, sg)[0]), (x + 0.25, 13.5, _pair(5.0, 6.0, sg)[1]),
          "sw_gold")
        B(s, f"{s}:barb_{k}", (x - 0.25, 7.5, _pair(2.25, 2.75, sg)[0]), (x + 0.25, 9.0, _pair(2.25, 2.75, sg)[1]),
          "sw_gold")
    # lâmina: pescoço, ombros largos, corpo, e a ponta afinando em degraus
    B(s, f"{s}:neck", (x - 0.5, 7.5, -1.25), (x + 0.5, 8.75, 1.25), "sw_blade")
    B(s, f"{s}:shoulder", (x - 0.5, 6.0, -2.0), (x + 0.5, 7.5, 2.0), "sw_blade")
    B(s, f"{s}:shoulder2", (x - 0.5, 5.0, -1.75), (x + 0.5, 6.0, 1.75), "sw_blade")
    B(s, f"{s}:body", (x - 0.5, -2.5, -1.5), (x + 0.5, 5.0, 1.5), "sw_blade")
    B(s, f"{s}:taper", (x - 0.5, -5.0, -1.0), (x + 0.5, -2.5, 1.0), "sw_blade")
    B(s, f"{s}:tip", (x - 0.5, -6.5, -0.5), (x + 0.5, -5.0, 0.5), "sw_blade")
    B(s, f"{s}:point", (x - 0.5, -7.5, -0.25), (x + 0.5, -6.5, 0.25), "sw_blade")
    # nervura central com as runas, saltada da lâmina nas duas faces
    B(s, f"{s}:ridge", (x - 0.75, -3.5, -0.75), (x + 0.75, 7.0, 0.75), "sw_rune")
    return 10.5          # y do nó da fita


def champion_B(m, B, x):
    s = "sword"
    # pomo de argola: anel aberto no plano da lâmina, com uma gema pequena no meio
    B(s, f"{s}:ring_low", (x - 0.5, 15.0, -1.25), (x + 0.5, 15.5, 1.25), "sw_dark")
    B(s, f"{s}:ring_top", (x - 0.5, 17.5, -1.25), (x + 0.5, 18.0, 1.25), "sw_dark")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:ring_{k}", (x - 0.5, 15.5, _pair(1.0, 1.5, sg)[0]), (x + 0.5, 17.5, _pair(1.0, 1.5, sg)[1]),
          "sw_dark")
    B(s, f"{s}:ring_gem", (x - 0.75, 16.25, -0.25), (x + 0.75, 16.75, 0.25), "sw_gem")
    B(s, f"{s}:ring_post", (x - 0.25, 15.5, -0.25), (x + 0.25, 16.25, 0.25), "sw_dark")
    # punho
    B(s, f"{s}:grip", (x - 0.5, 10.5, -0.75), (x + 0.5, 15.0, 0.75), "sw_grip")
    B(s, f"{s}:ferrule_low", (x - 0.75, 10.25, -1.0), (x + 0.75, 10.75, 1.0), "sw_dark")
    # cruzeta de chifres: abre e curva para a lâmina, pontas afiadas
    B(s, f"{s}:guard", (x - 0.75, 9.0, -1.5), (x + 0.75, 10.25, 1.5), "sw_dark")
    B(s, f"{s}:guard_gem", (x - 1.0, 9.25, -0.5), (x + 1.0, 10.0, 0.5), "sw_gem")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:horn_{k}1", (x - 0.5, 9.25, _pair(1.5, 3.25, sg)[0]), (x + 0.5, 10.25, _pair(1.5, 3.25, sg)[1]),
          "sw_dark")
        B(s, f"{s}:horn_{k}2", (x - 0.5, 8.5, _pair(3.0, 4.5, sg)[0]), (x + 0.5, 9.75, _pair(3.0, 4.5, sg)[1]),
          "sw_dark")
        B(s, f"{s}:horn_{k}3", (x - 0.25, 7.0, _pair(4.0, 5.0, sg)[0]), (x + 0.25, 8.75, _pair(4.0, 5.0, sg)[1]),
          "sw_dark")
        B(s, f"{s}:horn_{k}4", (x - 0.25, 5.75, _pair(3.75, 4.25, sg)[0]), (x + 0.25, 7.0, _pair(3.75, 4.25, sg)[1]),
          "sw_dark")
    # ricasso com dentes de aparar
    B(s, f"{s}:ricasso", (x - 0.5, 6.5, -0.75), (x + 0.5, 9.25, 0.75), "sw_blade")
    for sg, k in ((1, "f"), (-1, "b")):
        B(s, f"{s}:lug_{k}", (x - 0.25, 6.0, _pair(0.75, 2.25, sg)[0]), (x + 0.25, 6.75, _pair(0.75, 2.25, sg)[1]),
          "sw_dark")
    # lâmina flamejante: gomos de 1 px cujo centro segue uma onda (período de 6 px), os dois fios juntos, afinando
    y, i = 6.5, 0
    while y > -5.0:
        u = max(0.0, (y + 5.0) / 11.5)                    # 1 na base, 0 na ponta
        half = max(0.5, round((0.75 + 0.75 * u) * 4) / 4)
        c = round(0.5 * math.sin(i * math.pi / 3) * 4) / 4
        B(s, f"{s}:wave_{i}", (x - 0.5, y - 1.0, c - half), (x + 0.5, y, c + half), "sw_blade")
        y -= 1.0
        i += 1
    B(s, f"{s}:tip", (x - 0.5, y - 1.0, -0.5), (x + 0.5, y, 0.5), "sw_blade")
    B(s, f"{s}:point", (x - 0.5, y - 2.0, -0.25), (x + 0.5, y - 1.0, 0.25), "sw_blade")
    B(s, f"{s}:ridge", (x - 0.75, 0.0, -0.75), (x + 0.75, 6.5, 0.75), "sw_rune")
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
    """O cabo de catedral (as duas variantes): cruz no pomo, punho longo de dois anéis, asas de anjo em penas e o
    medalhão do sol no centro da cruzeta, dentes de aparar no ricasso."""
    # pomo e a cruz da catedral no topo
    B(sw, f"{sw}:pommel", (x - 0.75, 28.0, z - 0.75), (x + 0.75, 29.5, z + 0.75), "sws_stone")
    B(sw, f"{sw}:cross_v", (x - 0.25, 29.5, z - 0.25), (x + 0.25, 32.0, z + 0.25), "sws_stone")
    B(sw, f"{sw}:cross_h", (x - 0.25, 30.5, z - 1.0), (x + 0.25, 31.0, z + 1.0), "sws_stone")
    # punho longo de montante, dois anéis
    B(sw, f"{sw}:grip", (x - 0.5, 21.5, z - 0.5), (x + 0.5, 28.0, z + 0.5), "shade_grip")
    for k, y0 in enumerate((24.5, 26.75)):
        B(sw, f"{sw}:band_{k}", (x - 0.75, y0, z - 0.75), (x + 0.75, y0 + 0.5, z + 0.75), "sws_stone")
    # cruzeta: bloco, medalhão do sol nas duas faces, asas de anjo abrindo e subindo em penas
    B(sw, f"{sw}:guard", (x - 0.75, 19.0, z - 1.75), (x + 0.75, 21.5, z + 1.75), "sws_stone")
    B(sw, f"{sw}:sun", (x - 1.0, 19.25, z - 1.0), (x + 1.0, 21.25, z + 1.0), "sws_sun")
    for sg, k in ((1, "f"), (-1, "b")):
        p = lambda a, b: _pair(a, b, sg)
        B(sw, f"{sw}:wing_{k}0", (x - 0.5, 19.75, z + p(1.75, 3.75)[0]), (x + 0.5, 21.0, z + p(1.75, 3.75)[1]),
          "sws_stone")
        # penas: lâminas finas em leque, cada uma mais alta e mais curta (a asa vista de lado)
        for j, (a0, a1, y0, y1) in enumerate(((3.25, 7.0, 20.0, 20.75), (3.25, 6.5, 20.75, 21.5),
                                              (3.0, 5.75, 21.5, 22.25), (2.75, 5.0, 22.25, 23.0),
                                              (2.5, 4.0, 23.0, 23.75))):
            B(sw, f"{sw}:feather_{k}{j}", (x - 0.25 - 0.25 * (j % 2), y0, z + p(a0, a1)[0]),
              (x + 0.25 + 0.25 * (j % 2), y1, z + p(a0, a1)[1]), "sws_feather")
    # ricasso e os dentes de aparar
    B(sw, f"{sw}:ricasso", (x - 0.5, 15.5, z - 1.0), (x + 0.5, 19.25, z + 1.0), "sws_blade")
    for sg, k in ((1, "f"), (-1, "b")):
        p = _pair(1.0, 2.5, sg)
        B(sw, f"{sw}:lug_{k}", (x - 0.25, 15.25, z + p[0]), (x + 0.25, 16.25, z + p[1]), "sws_stone")
        p = _pair(2.0, 2.5, sg)
        B(sw, f"{sw}:lug_{k}_tip", (x - 0.25, 16.25, z + p[0]), (x + 0.25, 17.0, z + p[1]), "sws_stone")


def shade_A(m, B, sw, x, z):
    shade_hilt(m, B, sw, x, z)
    B(sw, f"{sw}:blade_hi", (x - 0.5, 7.0, z - 2.0), (x + 0.5, 15.5, z + 2.0), "sws_blade")
    B(sw, f"{sw}:blade_mid", (x - 0.5, 0.0, z - 1.75), (x + 0.5, 7.0, z + 1.75), "sws_blade")
    B(sw, f"{sw}:blade_low", (x - 0.5, -3.0, z - 1.25), (x + 0.5, 0.0, z + 1.25), "sws_blade")
    B(sw, f"{sw}:tip", (x - 0.5, -4.5, z - 0.75), (x + 0.5, -3.0, z + 0.75), "sws_blade")
    B(sw, f"{sw}:point", (x - 0.5, -5.5, z - 0.25), (x + 0.5, -4.5, z + 0.25), "sws_blade")
    B(sw, f"{sw}:ridge", (x - 0.75, -2.0, z - 0.75), (x + 0.75, 14.5, z + 0.75), "sws_ridge")


def shade_B(m, B, sw, x, z, MAC):
    shade_hilt(m, B, sw, x, z)
    # a pedra quebrada: a parte de cima inteira, a quebra em degraus tortos
    B(sw, f"{sw}:blade_hi", (x - 0.5, 9.0, z - 2.0), (x + 0.5, 15.5, z + 2.0), "sws_blade")
    B(sw, f"{sw}:break_f", (x - 0.5, 7.0, z + 0.0), (x + 0.5, 9.0, z + 2.0), "sws_blade")
    B(sw, f"{sw}:break_f2", (x - 0.5, 6.0, z + 1.0), (x + 0.5, 7.0, z + 2.0), "sws_blade")
    B(sw, f"{sw}:break_b", (x - 0.5, 8.0, z - 2.0), (x + 0.5, 9.0, z - 0.5), "sws_blade")
    B(sw, f"{sw}:ridge", (x - 0.75, 9.5, z - 0.75), (x + 0.75, 14.5, z + 0.75), "sws_ridge")
    # o resto da lâmina é cristal da Mácula, nascendo da quebra (fora das fases: a sombra inteira aparece e some)
    m.corrupt = getattr(m, "corrupt", [])
    keep = list(m.corrupt)
    MAC.crystal(m, sw, "shade_blade_1", (x, 9.0, z), (0, -1, 0.04), 15.0, 3.5, 0)
    MAC.crystal(m, sw, "shade_blade_2", (x, 8.5, z + 1.25), (0, -1, 0.35), 6.0, 1.5, 0)
    MAC.crystal(m, sw, "shade_blade_3", (x, 8.0, z - 1.5), (0, -1, -0.45), 4.5, 1.0, 0)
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
                           ("gema_vinho", "corpo", dict(chroma=0.95, light=-0.06)),
                           ("prata", "ferro", dict(chroma=0.20, light=0.20, warm=-0.2)),
                           ("pedra_palida", "ferro", dict(chroma=0.22, light=0.20, warm=-0.25))):
        if name not in m.derived:
            m.ramp(name, base, **kw)


def paint(m, stage=lambda: 1):
    """Materiais das espadas. stage(): a fase da textura sendo pintada (1, 2, 3); a Mácula toma a lâmina do campeão
    a partir da cruzeta e acende as runas."""
    rc = lambda c, name, v: ramp_color(c, name, v)

    def lit(col, c, extra=0.0):
        return shade(col, face_shade(c, 0.06, -0.16) + 0.9 * edge_ao(c, 0.06, 0.5) + extra)

    def tone(c, base, amp, seed):
        q = {a: np.floor(c[a] * 2 + 1e-4) / 2 for a in ("wx", "wy", "wz")}
        return base + amp * (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=seed) - 0.5)

    def local_y(c):
        return c["cube"].frm[1] + c["fy"] * c["cube"].size[1]

    def macula(c, col, from_y=8.75, length=16.0):
        """A Mácula escurece a lâmina do campeão a partir da cruzeta (fases 2 e 3), em borda irregular."""
        reach = {1: 0.0, 2: 0.35, 3: 0.75}[stage()]
        if reach <= 0:
            return col
        ly = local_y(c)
        u = (from_y - ly) / length
        edge = reach + 0.08 * (cell_rand(0 * ly, np.floor(ly * 2), 0 * ly, 1.0, seed=74) - 0.5)
        return np.where((u < edge)[..., None], mix(col, rc(c, "sombra_funda", 0.12), 0.85), col)

    @m.face_material("sw_steel")
    def _(c):
        v = tone(c, 0.58, 0.06, 201) + 0.14 * (c["edge"] < 1)
        return Paint(rgb=to_rgb(lit(rc(c, "aco_claro", v), c)))

    @m.face_material("sw_dark")
    def _(c):
        # aço enegrecido, as quinas gastas claras
        v = tone(c, 0.30, 0.06, 202) + 0.22 * (c["edge"] < 1)
        return Paint(rgb=to_rgb(lit(rc(c, "aco_negro", v), c)))

    @m.face_material("sw_gold")
    def _(c):
        # ouro velho do torneio, escurecido nos cantos, com um friso
        v = tone(c, 0.52, 0.08, 203) + 0.16 * (c["edge"] < 1) - 0.10 * (c["edge"] == 1)
        return Paint(rgb=to_rgb(lit(rc(c, "ouro_velho", v), c)))

    @m.face_material("sw_gem")
    def _(c):
        # vinho da casa: fundo escuro, um brilho de luz num canto (pintado; na fase 1 nada nele brilha)
        col = rc(c, "gema_vinho", 0.30 + 0.25 * (1 - c["fy"]) * (1 - c["fx"]))
        spark = (c["fx"] < 0.34) & (c["fy"] > 0.66)
        col = np.where(spark[..., None], rc(c, "gema_vinho", 0.85), col)
        return Paint(rgb=to_rgb(shade(col, face_shade(c, 0.04, -0.10))))

    @m.face_material("sw_grip")
    def _(c):
        # couro escuro com o fio de prata em espiral
        ly = local_y(c)
        lat = c["fz"] if c["face"] in ("east", "west") else c["fx"]
        wire = ((ly * 2 + lat * 2) % 2) < 0.5
        col = np.where(wire[..., None], rc(c, "prata", 0.62), rc(c, "couro_escuro", tone(c, 0.30, 0.05, 204)))
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sw_blade")
    def _(c):
        # lâmina polida: o fio em bisel claro nas faces chatas, o miolo mais escuro; a Mácula sobe da cruzeta
        flat = c["face"] in ("east", "west")
        bevel = (np.abs(c["fz"] - 0.5) > 0.3) if flat else np.ones((c["h"], c["w"]), bool)
        col = rc(c, "lamina", 0.58 + grain(c, 205, 0.012))
        col = np.where(bevel[..., None], rc(c, "aco_claro", 0.86), col)
        col = macula(c, col)
        return Paint(rgb=to_rgb(lit(col, c, 0.04)))

    def glyphs(c, seed):
        """Runas em glifos de 3x3 texels, um a cada 2 px (uma linha vazia entre eles), na face chata da nervura
        (3 texels de largura). -> máscara."""
        ly = local_y(c)
        row_all = np.floor((ly - c["cube"].frm[1]) * 2 + 1e-4).astype(int)     # texel, de baixo para cima
        cell = row_all // 4
        row = 2 - (row_all % 4)                                                  # 0 em cima do glifo; -1 = vão
        col_i = np.clip(np.floor(c["fz"] * 3).astype(int), 0, 2)
        pick = (cell_rand(cell.astype(float), 0.0 * cell, 0.0 * cell, 1.0, seed=seed) * len(GLYPHS)).astype(int)
        pick = np.clip(pick, 0, len(GLYPHS) - 1)
        out = np.zeros(np.shape(ly), bool)
        for gi, g in enumerate(GLYPHS):
            bits = np.array([[ch == "#" for ch in line] for line in g])
            sel = (pick == gi) & (row >= 0)
            out |= sel & bits[np.clip(row, 0, 2), col_i]
        return out

    @m.face_material("sw_rune")
    def _(c):
        # nervura gravada: aço escuro com runas de prata embutidas; a Mácula as acende (fases 2 e 3)
        flat = c["face"] in ("east", "west")
        col = rc(c, "lamina", 0.40 + grain(c, 206, 0.01))
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat:
            rune = glyphs(c, 207)
            st = stage()
            rune_col = rc(c, "prata", 0.66) if st == 1 else rc(c, "cristal", 0.70 if st == 2 else 0.85)
            col = np.where(rune[..., None], rune_col, col)
            if st >= 2:
                glow = rune
        return Paint(rgb=to_rgb(lit(col, c)), glow=glow)

    # --- a sombra
    @m.face_material("sws_stone")
    def _(c):
        # pedra da estátua: pálida, cinzelada (quinas claras, friso), manchada de sombra embaixo
        v = tone(c, 0.68, 0.06, 211) + 0.12 * (c["edge"] < 1) - 0.10 * (c["edge"] == 1)
        col = mix(rc(c, "pedra_palida", v), rc(c, "sombra", 0.35), 0.10)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sws_feather")
    def _(c):
        # pena esculpida: a haste clara no meio, as barbas em riscos
        lat = c["fy"]
        shaft = np.abs(lat - 0.5) < 0.2
        barb = (np.floor(c["wz"] * 2 + c["wy"] * 2) % 2) == 0
        v = 0.64 + 0.14 * shaft - 0.08 * (barb & ~shaft) + 0.12 * (c["edge"] < 1)
        col = mix(rc(c, "pedra_palida", v), rc(c, "sombra", 0.35), 0.12)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("sws_sun")
    def _(c):
        # o sol da Igreja no medalhão: disco claro com raios; o centro rachado pela Mácula (um ponto aceso)
        flat = c["face"] in ("east", "west")
        col = rc(c, "pedra_palida", 0.62 + 0.12 * (c["edge"] < 1))
        glow = np.zeros((c["h"], c["w"]), bool)
        if flat:
            du, dv = c["fz"] - 0.5, c["fy"] - 0.5
            r = np.hypot(du, dv)
            ang = np.arctan2(dv, du)
            ray = (np.cos(8 * ang) > 0.55) & (r > 0.2) & (r < 0.48)
            disk = r < 0.2
            col = np.where((disk | ray)[..., None], rc(c, "pedra_palida", 0.86), col)
            crack = disk & (np.abs(du + 0.3 * dv) < 0.06)
            col = np.where(crack[..., None], lab_of((240, 120, 210)), col)
            glow = crack
        return Paint(rgb=to_rgb(lit(col, c)), glow=glow)

    @m.face_material("sws_blade")
    def _(c):
        # lâmina de pedra pálida: fio claro (acende de leve, como antes), a rachadura viva atravessando em diagonal
        flat = c["face"] in ("east", "west")
        edge = (np.abs(c["fz"] - 0.5) > 0.38) if flat else np.ones((c["h"], c["w"]), bool)
        col = rc(c, "pedra_palida", 0.66 + grain(c, 212, 0.012))
        col = np.where(edge[..., None], rc(c, "pedra_palida", 0.86), col)
        glow = edge & flat
        if flat:
            ly = local_y(c)
            lz = c["fz"] * c["cube"].size[2] + c["cube"].frm[2] - c["cube"].frm[2] - c["cube"].size[2] / 2
            zig = 0.5 * np.sin(ly * 2.1) + 0.3 * (ly - 8.0)
            crack = (np.abs(lz - zig) < 0.28) & (ly > 4.0) & (ly < 13.0)
            col = np.where(crack[..., None], lab_of((230, 110, 200)), col)
            glow = glow | crack
        return Paint(rgb=to_rgb(lit(col, c)), glow=glow)

    @m.face_material("sws_ridge")
    def _(c):
        # nervura com a inscrição da estátua: as mesmas runas, cinzeladas escuras na pedra clara (sem brilho)
        flat = c["face"] in ("east", "west")
        col = rc(c, "pedra_palida", 0.74 + grain(c, 213, 0.01))
        if flat:
            col = np.where(glyphs(c, 214)[..., None], rc(c, "pedra_palida", 0.48), col)
        return Paint(rgb=to_rgb(lit(col, c)))


# =================================================================================== prévia das variantes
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
    for who, variants in (("campeao", "AB"), ("sombra", "AB")):
        for v in variants:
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
            name = {"campeao": {"A": "Coroa do Torneio", "B": "Flamberge"},
                    "sombra": {"A": "Montante da Catedral", "B": "Estátua partida"}}[who][v]
            row = []
            for yaw, pitch in ((90, 0), (55, 12), (0, 0)):
                im = R.render(geo, tex, pose, R.Camera(yaw, pitch, 0.86 * 560 / h, c, (260, 600)), ssaa=2,
                              ground=False)
                row.append(im)
            tile = Image.new("RGB", (260 * 3, 640), (236, 233, 240))
            for i, im in enumerate(row):
                tile.paste(im, (260 * i, 40))
            ImageDraw.Draw(tile).text((8, 10), f"{'Campeão' if who == 'campeao' else 'Sombra'} {v}: {name}",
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
