"""Bocudo do Vau (`ford_pike`): lúcio miúdo de boca em pá que anda em cardume no rio da Campina.

Ficha: art/forge/fichas/ford_pike.md. Uma flecha: cabeça comprida em bico de pato com o maxilar de baixo
saliente (presas à frente), corpo reto e roliço, dorsal e anal juntas lá atrás, cauda em forquilha. Olho
palha alto na cabeça e as guelras que abrem vermelhas no aviso do bote.

Fase 4: animações (idle, swim, dash, leap, bite, nip, hurt, flop), marchas sem pé no chão e o JSON com o nado
("swim": SwimMoveControl, SwimStrollGoal, SwimmerCombatGoal no Java). A inclinação do corpo no salto vem do
balanço no cliente (model.dangle no osso `swim_pitch`), não das animações.

Convenções: +Y para cima, o peixe olha para −Z, +X é o lado direito. Tudo em meio pixel (k=2). Autorado
com ~23 px do focinho à ponta da cauda e reduzido no jogo por `render_mul` (RENDER_MUL), como a Gárgula de
Beiral: a cabeça ganha resolução para o olho, os dentes e a guelra. O eixo do corpo fica em y = AXIS_Y (o
peixe não toca o chão; o chão das prévias é só referência).
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, worley3, cell_rand, smoothstep, ragged,
                        mix, shade, tint, lab_of, to_rgb)

MOB_NAME = "Bocudo do Vau"
RENDER_MUL = 0.58          # 23 px autorados -> ~13 px no jogo (0,8 bloco)
AXIS_Y = 5.0               # eixo do corpo
MOUTH_Y = 4.75             # linha da boca (fundo do bico / topo do maxilar)

# z de cada trecho (frente = −Z)
Z_TIP, Z_JAW_TIP = -10.0, -10.5
Z_BILL, Z_BROW, Z_CRAN, Z_BODY = -8.5, -6.5, -5.0, -3.5
Z_T1, Z_T2, Z_T3, Z_FIN = 1.0, 4.5, 7.5, 8.75


G = {}                                       # medidas que a pintura lê


def _head_shovel(m):
    """A: a boca de pá. A cabeça cresce para quase 40% do peixe e alarga para a frente até passar o corpo; de
    cima é uma pá com rabo. O maxilar de baixo é mais largo e mais comprido que o de cima, e as agulhas dele
    ficam sempre para fora, por fora do lábio. Os olhos saltam no alto do crânio, como os de jacaré."""
    G.update(eye=(1.75, 7.5, -5.5), nose_z=-10.75, nose_x=1.25, lip_z=-7.6, jaw_edge=(3.25, -10.0))
    cz = -5.5                                                      # fim do crânio / começo da testa
    m.box("head", "cranium", (-2.0, 4.5, cz), (2.0, 7.0, Z_BODY), "skin")
    m.box("head", "cranium_top", (-1.25, 7.0, -6.0), (1.25, 7.5, Z_BODY), "skin")
    m.box("head", "brow", (-2.0, MOUTH_Y, -7.5), (2.0, 6.75, cz), "skin")
    m.box("head", "brow_top", (-1.0, 6.75, -7.0), (1.0, 7.25, cz), "skin")
    m.box("head", "bill", (-2.5, MOUTH_Y, -10.5), (2.5, 5.75, -7.5), "skin")
    m.box("head", "bill_ridge", (-1.0, 5.75, -10.0), (1.0, 6.25, -7.5), "skin")
    m.box("head", "bill_tip", (-2.75, MOUTH_Y, -12.0), (2.75, 5.25, -10.5), "skin")
    m.box("head", "bill_nose", (-2.25, MOUTH_Y, -12.5), (2.25, 5.25, -12.0), "skin")
    for s, nm in ((1, "r"), (-1, "l")):
        # olho em torre baixa, com uma tampa de meio pixel por cima (cúpula em degrau, não lanterna)
        x0, x1 = sorted((s * 0.75, s * 1.75))
        m.box("head", f"eye_{nm}", (x0, 6.75, -6.25), (x1, 8.25, -4.75), "eye")
        x0, x1 = sorted((s * 1.0, s * 1.5))
        m.box("head", f"lid_{nm}", (x0, 8.25, -6.0), (x1, 8.75, -5.0), "skin")
        x0, x1 = sorted((s * 0.75, s * 1.25))
        for j, z in enumerate((-11.5, -10.5, -9.5, -8.5)):          # agulhas de cima, só de boca aberta
            m.box("head", f"utooth_{nm}{j}", (x0, 4.25, z), (x1, MOUTH_Y, z + 0.5), "tooth")
    for s, nm in ((1, "r"), (-1, "l")):
        b = m.bone(f"gill_{nm}", "head", (s * 2.0, 5.25, cz))
        x0, x1 = sorted((s * 1.75, s * 2.25))
        m.box(b, f"opercle_{nm}", (x0, 4.0, cz), (x1, 6.5, -3.0), "opercle")
    m.bone("jaw", "head", (0, MOUTH_Y - 0.25, -5.0))
    m.box("jaw", "jaw_rear", (-2.0, 3.75, -8.5), (2.0, MOUTH_Y, -5.0), "jaw")
    m.box("jaw", "jaw_front", (-3.25, 3.75, -12.5), (3.25, MOUTH_Y, -8.5), "jaw")
    m.box("jaw", "jaw_tip", (-2.75, 3.75, -13.0), (2.75, MOUTH_Y, -12.5), "jaw")
    m.box("jaw", "chin", (-1.5, 3.25, -12.0), (1.5, 3.75, -5.5), "jaw")
    # agulhas por fora do lábio: alturas alternadas e tortas, de pé na borda do maxilar
    for s, nm in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((s * 2.75, s * 3.25))
        for j, (z, h, lean) in enumerate(((-12.0, 1.5, 10), (-11.0, 1.0, -6), (-10.0, 1.5, 4), (-9.0, 1.0, 12))):
            m.box("jaw", f"needle_{nm}{j}", (x0, MOUTH_Y, z), (x1, MOUTH_Y + h, z + 0.5), "tooth",
                  pivot=(s * 3.0, MOUTH_Y, z + 0.25), rot=(0, 0, -s * lean))
        x0, x1 = sorted((s * 0.75, s * 1.25))
        for j, z in enumerate((-11.0, -10.0, -9.0, -8.0, -7.0)):    # fileira de dentro, de boca aberta
            m.box("jaw", f"ltooth_{nm}{j}", (x0, MOUTH_Y, z), (x1, 5.25, z + 0.5), "tooth")
        # presas da frente, na ponta do maxilar, à frente do nariz
        for j, (xa, h) in enumerate(((0.5, 1.5), (1.75, 1.0))):
            x0, x1 = sorted((s * xa, s * (xa + 0.5)))
            m.box("jaw", f"fang_{nm}{j}", (x0, MOUTH_Y, -13.0), (x1, MOUTH_Y + h, -12.5), "tooth",
                  pivot=(s * (xa + 0.25), MOUTH_Y, -12.75), rot=(-12, 0, -s * 6))


HOOKS = (  # (nome, lado, x da borda do lábio, z, segmentos de linha): o 1º é o anzol principal, o 2º o velho
    ("hook", 1, 3.25, -10.0, 6),
    ("hook2", -1, 2.0, -7.0, 2),
)


def _hook(m, name, side, xw, zc, line_n):
    """Anzol enferrujado cravado no lábio de baixo, em J por fora: a farpa para cima, a perna para baixo, o olho do
    anzol e a linha que sobra, solta para trás. As texturas sorteadas mostram 0, 1 ou 2 anzóis (o que não existe
    na pelagem fica com alpha 0, ver `hook_count`)."""
    def bx(n, xa, xb, y0, y1, z0, z1, paint="hook"):
        x0, x1 = sorted((side * xa, side * xb))
        m.box(name, f"{name}_{n}", (x0, y0, z0), (x1, y1, z1), paint)
    m.bone(name, "jaw", (side * xw, 3.75, zc))
    bx("pierce", xw - 0.5, xw + 1.0, 3.75, 4.25, zc, zc + 0.5)
    bx("barb", xw + 0.5, xw + 1.0, 4.25, 4.75, zc, zc + 0.5)
    bx("shank", xw + 0.5, xw + 1.0, 2.25, 3.75, zc, zc + 0.5)
    bx("eye", xw + 0.25, xw + 1.25, 1.25, 2.25, zc - 0.25, zc + 0.75)
    names = m.taper_chain(name, f"{name}_line", (side * (xw + 0.75), 1.5, zc + 0.75), (side * 0.1, -0.35, 1.0),
                          [1.5] * line_n, 0.5, 0.5, paint="line")
    for i, b in enumerate(names[1:], start=1):            # dobra em S suave, deriva com a água
        m.bones[b].rot = (round(4 + 6 * np.sin(i * 1.1), 2), round(side * 10 * np.sin(i * 0.9 + 1.0), 2), 0.0)


def geometry(m):
    G.clear()
    m.bone("root", None, (0, 0, 0))
    # só para o balanço do cliente (model.dangle): o focinho sobe quando o peixe sobe, desce quando ele cai.
    # Nenhuma animação toca neste osso.
    m.bone("swim_pitch", "root", (0, AXIS_Y, 0))
    m.bone("body", "swim_pitch", (0, AXIS_Y, 0))

    # ---- tronco: caixa principal + lateral mais baixa e mais larga (seção octogonal), barriga e dorso
    # arredondados por tiras de meio pixel.
    m.box("body", "trunk", (-1.5, 2.75, Z_BODY), (1.5, 7.25, Z_T1), "skin")
    m.box("body", "trunk_side", (-2.0, 3.5, -3.0), (2.0, 6.5, Z_T1), "skin")
    m.box("body", "trunk_back", (-1.0, 7.25, -3.0), (1.0, 7.75, Z_T1), "skin")
    m.box("body", "trunk_belly", (-1.0, 2.25, -3.0), (1.0, 2.75, 0.5), "skin")

    m.bone("head", "body", (0, AXIS_Y, Z_BODY))
    _head_shovel(m)
    for h in HOOKS:
        _hook(m, *h)

    # ---- cauda em três gomos que afinam, e a nadadeira em forquilha
    m.bone("tail1", "body", (0, AXIS_Y, Z_T1))
    m.box("tail1", "t1", (-1.25, 3.0, Z_T1), (1.25, 7.0, Z_T2), "skin")
    m.box("tail1", "t1_side", (-1.5, 3.75, Z_T1), (1.5, 6.25, Z_T2), "skin")
    m.box("tail1", "t1_back", (-0.75, 7.0, Z_T1), (0.75, 7.5, 3.5), "skin")
    m.box("tail1", "t1_belly", (-0.75, 2.5, Z_T1), (0.75, 3.0, 3.0), "skin")
    m.bone("tail2", "tail1", (0, AXIS_Y, Z_T2))
    m.box("tail2", "t2", (-0.75, 3.5, Z_T2), (0.75, 6.5, Z_T3), "skin")
    m.box("tail2", "t2_side", (-1.0, 4.0, Z_T2), (1.0, 6.0, 6.5), "skin")
    m.bone("tail3", "tail2", (0, AXIS_Y, Z_T3))
    m.box("tail3", "t3", (-0.5, 4.0, Z_T3), (0.5, 6.0, 9.0), "skin")
    m.bone("fin", "tail3", (0, AXIS_Y, Z_FIN))
    m.card("fin", "caudal", (0, 0.5, 8.5), (0, 9.5, 12.5), "fin")

    # ---- dorsal e anal lá atrás, quase na cauda (o "pena da flecha"); ossos próprios para dobrar
    m.bone("dorsal", "tail2", (0, 6.5, 4.0))
    m.card("dorsal", "dorsal_fin", (0, 6.0, 3.5), (0, 9.5, 7.5), "fin")
    m.bone("anal", "tail2", (0, 3.5, 4.0))
    m.card("anal", "anal_fin", (0, 1.0, 4.0), (0, 4.0, 7.5), "fin")

    # ---- peitorais (logo atrás da guelra, baixas) e pélvicas (meio da barriga): remos em cartas deitadas
    for s, nm in ((1, "r"), (-1, "l")):
        b = m.bone(f"pec_{nm}", "body", (s * 1.75, 3.5, -2.75), (0, s * -40, s * -12))
        x0, x1 = sorted((s * 1.75, s * 4.75))
        m.card(b, f"pec_fin_{nm}", (x0, 3.5, -2.75), (x1, 3.5, -0.75), "fin_soft")
        b = m.bone(f"pelv_{nm}", "body", (s * 1.0, 2.5, 0.5), (0, s * -35, s * -22))
        x0, x1 = sorted((s * 1.0, s * 3.0))
        m.card(b, f"pelv_fin_{nm}", (x0, 2.5, 0.5), (x1, 2.5, 2.0), "fin_soft")

    m.preview = {"center": (0, AXIS_Y, 1.0), "scale": 9.0, "view": (55, 14)}


# ======================================================================================== pintura
# Três pelagens (sorteadas no jogo): o material lê VARIANT na hora de pintar.
COLORS = {
    "base": dict(back=(46, 60, 38), flank=(104, 116, 64), belly=(224, 216, 178), spot=(222, 226, 160),
                 fin=(255, 160, 86), fin_dark=(84, 52, 34), cheek=(150, 136, 78), pattern="spots"),
    "bronze": dict(back=(66, 54, 34), flank=(134, 110, 64), belly=(226, 208, 166), spot=(230, 208, 140),
                   fin=(255, 146, 74), fin_dark=(90, 50, 30), cheek=(170, 136, 76), pattern="spots"),
    "barrado": dict(back=(30, 48, 34), flank=(70, 92, 56), belly=(212, 214, 182), spot=(140, 156, 96),
                    fin=(232, 162, 96), fin_dark=(60, 50, 36), cheek=(118, 126, 78), pattern="bars"),
}
VARIANT = {"name": "base", "hooks": 1}
# pelagem x anzóis (0, 1 ou 2): 9 texturas sorteadas ao nascer. A base é a oliva com 1 anzol.
VARIANTS = [(f"{coat}{n}" if coat != "base" or n != 1 else None, coat, n)
            for coat in ("base", "bronze", "barrado") for n in (0, 1, 2)]
VARIANTS = [v for v in VARIANTS if v[0]]


def use_variant(coat, hooks):
    def setup():
        VARIANT.update(name=coat, hooks=hooks)
    return setup


def C(key):
    return lab_of(COLORS[VARIANT["name"]][key])


MOUTH = (150, 70, 72)          # céu da boca e língua, rosa-sangue fosco
GILL = (176, 48, 52)           # guelra viva
TOOTH = (236, 228, 204)
IRIS = (218, 186, 92)          # palha-dourado
PUPIL = (16, 14, 18)


def _uv(c):
    """Os dois eixos (0..1) do plano de um card: (ao longo do corpo ou de dentro para fora, vertical/outro)."""
    s = c["cube"].size
    if s[0] == 0:
        return c["fz"], c["fy"]
    if s[1] == 0:
        return c["fx"], c["fz"]
    return c["fx"], c["fy"]


def _shape(c, strength=0.12):
    return 1.4 * edge_ao(c, strength / 1.4, 0.8) + face_shade(c, 0.05, -0.16)


def _counter(c):
    """Contrassombra: 0 na barriga, 1 no dorso, pela altura de mundo (vale para cabeça e corpo)."""
    return np.clip((c["wy"] - 2.6) / 4.8, 0, 1)


def _body_col(c):
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    t = _counter(c)
    col = mix(C("belly"), C("flank"), smoothstep(0.18, 0.48, t))
    col = mix(col, C("back"), smoothstep(0.55, 0.92, t))
    # escama: losangos discretos e ruído baixo
    sc = (np.sin((wz + wy) * 3.2) * np.sin((wz - wy) * 3.2)) > 0
    col = shade(col, 0.05 * sc + 0.10 * (fbm3(wx, wy, wz, 0.35, 3, seed=3) - 0.5) + grain(c, 5, 0.025))
    flank = smoothstep(0.22, 0.32, t) * (1 - smoothstep(0.82, 0.95, t)) * (wz > -4.0)
    if COLORS[VARIANT["name"]]["pattern"] == "spots":
        # manchas claras em feijão, alongadas ao longo do corpo, em fileiras tortas
        f1, f2, cid = worley3(wx * 0.55, wy * 1.05, wz * 0.30, 1.0, seed=17)
        spot = (f1 < 0.36) & (cid > 0.30)
        col = mix(col, C("spot"), 0.85 * spot * flank)
    else:
        # juvenil: faixas verticais claras e tortas
        bar = np.sin(wz * 1.15 + 0.9 * fbm3(wx, wy, wz, 0.5, 2, seed=9) * 3.0) > 0.55
        col = mix(col, C("spot"), 0.75 * bar * flank)
    # linha lateral: pontilhado claro ao longo do flanco
    ll = (np.abs(wy - 5.1 - 0.06 * wz) < 0.26) & (wz > -3.0) & (np.floor(wz * 2) % 2 == 0)
    col = mix(col, C("belly"), 0.35 * ll)
    if True:
        col = _scars(c, col)
        # limo: manchas verdes felpudas no alto do dorso e da cabeça
        up = float(c["n"][1])
        if up > 0.5 or c["cube"].name in ("trunk_back", "t1_back", "cranium_top"):
            n = fbm3(wx, wy, wz, 0.7, 3, seed=57)
            moss = (n > 0.62) & (t > 0.85) & (np.abs(wx) < 1.1)
            mc = mix(lab_of(ALGAE), lab_of((112, 136, 60)), cell_rand(wx, wy, wz, 0.5, 58) > 0.8)
            col = np.where(moss[..., None], mc, col)
    return col


# B: cicatrizes de cada indivíduo (lado, z0, y0, z1, y1), em px de mundo; a pelagem escolhe o conjunto
SCARS = {
    "base": [(1, -1.5, 6.6, 1.2, 4.2), (1, -0.6, 6.4, 2.0, 4.0), (-1, 2.0, 6.2, 3.6, 4.6)],
    "bronze": [(1, 0.5, 6.8, 3.5, 5.4), (-1, -2.6, 6.4, -0.8, 3.8), (-1, -1.6, 6.6, 0.2, 4.0)],
    "barrado": [(-1, -2.0, 4.4, 1.5, 6.2), (1, 2.6, 6.0, 3.2, 3.8)],
}
ALGAE = (62, 86, 40)
SCAR = (204, 178, 164)


def _scars(c, col):
    nx = float(c["n"][0])
    if abs(nx) < 0.5:
        return col
    wy, wz = c["wy"], c["wz"]
    scars = SCARS[VARIANT["name"]]
    for side, z0, y0, z1, y1 in scars[:1 if VARIANT["hooks"] == 0 else None]:   # sem anzol: quase limpo
        if np.sign(nx) != side:
            continue
        dz, dy = z1 - z0, y1 - y0
        t = np.clip(((wz - z0) * dz + (wy - y0) * dy) / (dz * dz + dy * dy), 0, 1)
        d = np.hypot(wz - (z0 + t * dz), wy - (y0 + t * dy))
        col = shade(col, -0.25 * ((d > 0.26) & (d < 0.55)))            # borda funda
        col = mix(col, lab_of(SCAR), 0.85 * (d <= 0.26))                # risco claro (escama que não voltou)
    return col


def paint(m):
    fm = m.face_material

    @fm("skin")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        up = float(c["n"][1])
        col = _body_col(c)
        head = wz < Z_BODY + 0.01
        if head.any():
            # cabeça: bochecha bronze, pintas escuras finas no alto, e o céu da boca rosa por baixo do bico
            cheek = smoothstep(0.25, 0.55, _counter(c)) * (1 - smoothstep(0.7, 0.9, _counter(c)))
            hc = mix(col, C("cheek"), 0.55 * cheek)
            hc = tint(hc, lab_of((236, 222, 160)), 0.25 * cheek * (np.sin(wz * 2.4 + wy) > 0.3))   # brilho de nácar
            dots = (fbm3(wx, wy, wz, 1.6, 2, seed=41) > 0.62) & (_counter(c) > 0.62)
            hc = shade(hc, -0.30 * dots)
            # risca escura do canto da boca até o olho (a "boca comprida")
            lip = (np.abs(wy - 5.05) < 0.26) & (wz < G["lip_z"]) & (np.abs(float(c["n"][0])) > 0.5)
            hc = shade(hc, -0.30 * lip)
            # narinas: dois pontos escuros no alto do bico
            nos = (np.abs(np.abs(wx) - G.get("nose_x", 0.6)) < 0.3) & (np.abs(wz - G["nose_z"]) < 0.3) & (up > 0.5)
            hc = mix(hc, lab_of((22, 20, 18)), 0.85 * nos)
            # olho rodeado por um aro escuro fino no crânio
            d = np.sqrt((np.abs(wx) - G["eye"][0]) ** 2 + (wy - G["eye"][1]) ** 2 + (wz - G["eye"][2]) ** 2)
            hc = shade(hc, -0.25 * ((d > 0.7) & (d < 1.25)))
            col = np.where(head[..., None], hc, col)
        col = shade(col, _shape(c))
        if c["cube"].name == "cranium" and abs(float(c["n"][0])) > 0.5:
            lam = np.sin(wy * 6.0) > 0.0                           # lamelas da guelra, à mostra quando abre
            gill = shade(lab_of(GILL), -0.14 * lam + grain(c, 21, 0.04))
            col = np.where((wy < 6.5)[..., None], gill, col)
        if up < -0.5 and c["cube"].bone == "head":
            col = shade(mix(lab_of(MOUTH), lab_of((90, 40, 44)), 0.3), -0.1 + grain(c, 7, 0.03))
        return Paint(rgb=to_rgb(col))

    @fm("jaw")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        up = float(c["n"][1])
        side = np.abs(float(c["n"][0])) > 0.5
        col = mix(C("belly"), C("flank"), (0.55 if side else 0.15) * smoothstep(3.4, 4.8, wy) + (0.25 if side else 0))
        # poros do maxilar: pontinhos escuros de um texel, em fila por baixo
        under = (np.floor(wz * 2) % 3 == 1) & (np.abs(np.abs(wx) - 0.5) < 0.26) & (up < -0.5)
        col = shade(col, -0.30 * under)
        col = shade(col, _shape(c) + grain(c, 13, 0.025))
        if up > 0.5:                                          # língua e assoalho da boca
            col = shade(lab_of(MOUTH), -0.05 + 0.1 * smoothstep(-10, -5, wz) + grain(c, 9, 0.03))
        return Paint(rgb=to_rgb(col))

    @fm("tooth")
    def _(c):
        col = mix(lab_of(TOOTH), lab_of((180, 170, 140)), 0.5 * (1 - c["fy"]))
        return Paint(rgb=to_rgb(shade(col, face_shade(c, 0.04, -0.10))))

    @fm("opercle")
    def _(c):
        wy, wz = c["wy"], c["wz"]
        col = _body_col(c)
        col = mix(col, C("cheek"), 0.40)
        nx = float(c["n"][0])
        inner = abs(nx) > 0.5 and np.sign(nx) != np.sign(c["cube"].frm[0] + c["cube"].to[0])
        if not inner:
            # borda de trás mais escura e um brilho de nácar no meio da tampa
            rim = smoothstep(-3.6, -3.05, wz)
            col = shade(col, -0.22 * rim)
            nac = np.exp(-(((wy - 5.0) / 0.9) ** 2 + ((wz - -4.2) / 0.7) ** 2))
            col = tint(col, lab_of((214, 210, 170)), 0.35 * nac)
        if inner:
            col = shade(lab_of(GILL), -0.05 + grain(c, 23, 0.04))   # forro e borda da tampa: o vermelho do aviso
        return Paint(rgb=to_rgb(shade(col, _shape(c))))

    @fm("eye")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        nx = abs(float(c["n"][0]))
        col = _body_col(c)
        col = shade(mix(col, C("cheek"), 0.4), _shape(c))
        if float(c["n"][1]) > 0.5:
            col = shade(mix(C("back"), C("flank"), 0.4), _shape(c))     # pálpebra de cima, da cor do crânio
        if nx > 0.5:
            # 3 x 3 texels: pupila no meio, íris palha em volta, um texel de brilho em cima à frente
            d = np.maximum(np.abs(wy - G["eye"][1]), np.abs(wz - G["eye"][2]))
            iris = d < 0.8
            ic = shade(lab_of(IRIS), -0.10 * (wy < G["eye"][1] - 0.3))
            col = np.where(iris[..., None], ic, col)
            pup = d < 0.3
            col = np.where(pup[..., None], np.broadcast_to(lab_of(PUPIL), col.shape), col)
            hl = (np.abs(wy - (G["eye"][1] + 0.5)) < 0.26) & (np.abs(wz - (G["eye"][2] - 0.5)) < 0.26)
            col = np.where(hl[..., None], np.broadcast_to(lab_of((250, 246, 226)), col.shape), col)
        return Paint(rgb=to_rgb(col))

    def fin_paint(c, alpha, u, v, soft=False):
        """Raios escuros finos, pintas escuras, borda clara; macias = mais claras e mais translúcidas de tom."""
        base = mix(C("fin"), C("belly"), 0.40) if soft else mix(C("fin"), C("back"), 0.25)
        col = mix(base, mix(C("fin"), C("belly"), 0.15 if soft else 0.0), 0.7 * u)   # esquenta para a ponta
        ray = np.sin(v * (22 if not soft else 16) * np.pi) > 0.6
        col = shade(col, -0.06 * ray)
        f1, f2, cid = worley3(c["wx"] * 1.1, c["wy"] * 1.1, c["wz"] * 1.1, 1.0, seed=33)
        blot = (f1 < 0.22) & (u > 0.2) & (cid > 0.35) & (not soft)
        col = mix(col, C("fin_dark"), 0.55 * blot)
        col = tint(col, lab_of((236, 214, 170)), 0.20 * smoothstep(0.85, 1.0, u))
        return Paint(rgb=to_rgb(shade(col, grain(c, 3, 0.03))), alpha=alpha)

    @fm("fin")
    def _(c):
        a, b = _uv(c)
        nm = c["cube"].name
        if nm == "caudal":
            u, dv = a, np.abs(b - 0.5) * 2                     # u: do pedúnculo (0) à ponta (1)
            width = 0.36 + 1.30 * u                            # abre em leque a partir do pedúnculo
            notch = 0.42 + 0.75 * dv ** 1.6                    # a forquilha: lobos cheios, vão no meio
            alpha = (dv < width) & (u < notch) & (dv < 0.97 - 0.5 * smoothstep(0.85, 1.0, u) * (dv > 0.7))
            if VARIANT["hooks"] >= 2:                            # dentada no lobo de cima (o mais velho)
                alpha = alpha & ~((b > 0.62) & (b < 0.78) & (u > 0.55))
            return fin_paint(c, alpha, u, dv)
        if nm == "dorsal_fin":
            u, v = a, b                                         # u da frente para trás, v da base para cima
            h = 0.30 + 0.70 * np.sin(np.pi * np.clip(u * 0.85 + 0.08, 0, 1)) ** 0.7
            h = h * (1 - 0.35 * smoothstep(0.75, 1.0, u))
            alpha = (v < h) & ragged(c, h - v + 0.01, 0.0, seed=11, roughness=0.06)
            if VARIANT["hooks"] >= 1:                            # rasgo em V no meio da dorsal
                alpha = alpha & ~((np.abs(u - 0.58) < 0.12 * (v - 0.3) / 0.7) & (v > 0.3))
            return fin_paint(c, alpha, v / np.maximum(h, 0.1), u)
        if nm == "anal_fin":
            u, v = a, 1 - b                                     # base em cima
            h = 0.30 + 0.70 * np.sin(np.pi * np.clip(u * 0.85 + 0.10, 0, 1)) ** 0.7
            h = h * (1 - 0.40 * smoothstep(0.70, 1.0, u))
            alpha = (v < h) & ragged(c, h - v + 0.01, 0.0, seed=12, roughness=0.06)
            return fin_paint(c, alpha, v / np.maximum(h, 0.1), u)
        return fin_paint(c, np.ones_like(a, bool), a, b)

    @fm("fin_soft")
    def _(c):
        wx, wz = c["wx"], c["wz"]
        nm = c["cube"].name
        if nm.startswith("pec"):
            x0, L, z0, W = 1.75, 3.0, -2.75, 2.0
        else:
            x0, L, z0, W = 1.0, 2.0, 0.5, 1.5
        u = np.clip((np.abs(wx) - x0) / L, 0, 1)               # da base (0) à ponta (1)
        w = np.clip((wz - z0) / W, 0, 1)                       # da borda da frente (0) à de trás (1)
        # remo: borda da frente reta, a de trás arredonda e encurta para a ponta
        alpha = w < (1.0 - 0.75 * u ** 1.6)
        alpha = alpha & (u < 0.98)
        return fin_paint(c, alpha, u, w * 0.5 + u * 0.5, soft=True)


    def hook_alive(c):
        """O anzol existe nesta pelagem? hook = 1º, hook2 = 2º."""
        n = 2 if c["cube"].bone.startswith("hook2") else 1
        return VARIANT["hooks"] >= n

    @fm("hook")
    def _(c):
        if not hook_alive(c):
            return Paint(rgb=(0, 0, 0), alpha=np.zeros(c["fy"].shape, bool))
        rust = fbm3(c["wx"], c["wy"], c["wz"], 2.0, 2, seed=71)
        col = mix(lab_of((92, 96, 104)), lab_of((150, 74, 36)), smoothstep(0.35, 0.6, rust))
        col = shade(col, face_shade(c, 0.10, -0.12) + grain(c, 73, 0.04))
        if c["cube"].name == "hook_eye":                          # o furo do olho do anzol
            side = abs(float(c["n"][0])) > 0.5
            hole = side & (np.abs(c["fy"] - 0.5) < 0.3) & (np.abs(c["fz"] - 0.5) < 0.3)
            return Paint(rgb=to_rgb(col), alpha=~hole)
        return Paint(rgb=to_rgb(col))

    @fm("line")
    def _(c):
        if not hook_alive(c):
            return Paint(rgb=(0, 0, 0), alpha=np.zeros(c["fy"].shape, bool))
        idx = int(c["cube"].name.split(":")[0].rsplit("_", 1)[1])
        col = mix(lab_of((196, 186, 158)), lab_of((120, 134, 84)), 0.15 * idx)   # linha velha, esverdeando
        return Paint(rgb=to_rgb(shade(col, grain(c, 75, 0.04))))



# ======================================================================================== animação
# Constantes únicas de tempo: a animação e o JSON leem as mesmas.

TICKS = lambda sec: int(round(sec * 20))
TAU = 2 * math.pi

IDLE_LEN, SWIM_LEN, DASH_LEN, FLOP_LEN = 2.0, 0.8, 0.4, 0.6
LEAP_LEN, HURT_LEN = 1.2, 0.4
BITE_LEN, BITE_LUNGE, BITE_HIT = 1.25, 0.45, 0.60       # bote: investida no tick 9, impacto no tick 12
NIP_LEN, NIP_HIT = 0.70, 0.35                           # beliscada: impacto no tick 7

# blocos por ciclo de cada marcha (sem pé no chão: informados à mão). Na taxa 1: swim 3 blocos/s (passeio),
# dash 4,5 blocos/s (perseguição), as velocidades da ficha.
SWIM_STRIDE, DASH_STRIDE = 2.4, 1.8

SPINE = ("body", "tail1", "tail2", "tail3", "fin")
FINS_SIDE = (("pec_r", 1), ("pec_l", -1), ("pelv_r", 1), ("pelv_l", -1))


def _wave(a, L, amps, lag, cycles=1, head=0.0, phase=0.0, fins=0.5):
    """Onda viajante de peixe: cada gomo da espinha dobra para o lado (rot Y) um pouco depois do anterior, com a
    amplitude crescendo para a cauda; a cabeça contrabalança. A dorsal e a anal seguem a onda com atraso."""
    w = lambda t: TAU * cycles * t / L + phase
    for i, (b, amp) in enumerate(zip(SPINE, amps)):
        a.add(b, "rot", lambda t, i=i, amp=amp: (0, amp * math.sin(w(t) - i * lag), 0))
    if head:
        a.add("head", "rot", lambda t: (0, -head * math.sin(w(t) + 0.4), 0))
    for b in ("dorsal", "anal"):
        a.add(b, "rot", lambda t: (0, fins * amps[2] * math.sin(w(t) - 2.8 * lag), 0))


def _fold(s, amount):
    """Peitoral/pélvica rente ao corpo: mais rot Y para trás (o repouso já é varrido 40° para trás)."""
    return (0, -s * amount, 0)


def animate(m):
    idle(m)
    swim(m, "swim", SWIM_LEN, amps=(2.5, 7, 11, 15, 19), lag=0.75, head=3.0, fold=18, paddle=6)
    swim(m, "dash", DASH_LEN, amps=(1.5, 9, 15, 21, 25), lag=0.85, head=1.0, fold=42, paddle=0)
    leap(m)
    bite(m)
    nip(m)
    hurt(m)
    flop(m)


def idle(m):
    """Parado na correnteza: cauda ondula devagar, peitorais remam alternadas, boca e guelras bombeiam água."""
    L = IDLE_LEN
    a = m.anim("idle", L, loop=True)
    w = lambda t: TAU * t / L
    c = lambda t: 0.5 * (1 - math.cos(w(t)))
    _wave(a, L, (1.0, 3, 5, 7, 9), lag=0.7, head=1.0)
    a.add("body", "pos", lambda t: (0, 0.3 * math.sin(w(t) + 0.5), 0))
    for b, s in FINS_SIDE:
        big = 1.0 if b.startswith("pec") else 0.5
        a.add(b, "rot", lambda t, s=s, big=big: (0, s * 16 * big * math.sin(2 * w(t) + (0 if s > 0 else math.pi)),
                                                 s * 6 * big * math.sin(2 * w(t) + 1.2)))
    a.add("jaw", "rot", lambda t: (-5 * c(t), 0, 0))                       # a boca abre um fio...
    a.add("gill_r", "rot", lambda t: (0, 9 * c(t - 0.35 * L), 0))          # ...e a água sai pelas guelras
    a.add("gill_l", "rot", lambda t: (0, -9 * c(t - 0.35 * L), 0))


def swim(m, name, L, amps, lag, head, fold, paddle):
    a = m.anim(name, L, loop=True)
    w = lambda t: TAU * t / L
    _wave(a, L, amps, lag, head=head)
    for b, s in FINS_SIDE:
        a.add(b, "rot", lambda t, s=s: tuple(np.add(_fold(s, fold), (0, s * paddle * math.sin(w(t)), 0))))
    a.add("gill_r", "rot", lambda t: (0, 4 + 3 * math.sin(w(t)), 0))
    a.add("gill_l", "rot", lambda t: (0, -4 - 3 * math.sin(w(t)), 0))


def leap(m):
    """Salto: a trajetória e a inclinação (focinho sobe, depois desce) são do Java e do balanço; aqui só o corpo.
    Sai arqueado em C batendo a cauda, estica e torce de lado no alto, entra de cabeça e se acomoda."""
    a = m.anim("leap", LEAP_LEN)
    a.keys("body", "rot", {0: (0, 0, 0), 0.12: ((0, 10, 0), "out"), 0.30: ((0, -6, 0), "inout"),
                           0.50: ((0, 0, 28), "inout"), 0.72: ((0, 0, 34), "inout"), 0.90: ((0, 0, 0), "in"),
                           LEAP_LEN: ((0, 0, 0), "out")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.12: ((4, -14, 0), "out"), 0.30: ((0, 10, 0), "inout"),
                           0.50: ((-2, 0, 0), "inout"), 0.90: ((-4, 0, 0), "in"), LEAP_LEN: ((0, 0, 0), "out")})
    # cauda: um C na saída, duas batidas fortes, reta no ar, um tremido na entrada
    for i, b in enumerate(("tail1", "tail2", "tail3", "fin")):
        k = 1 + 0.35 * i
        a.keys(b, "rot", {0: (0, 0, 0), 0.12: ((0, 16 * k, 0), "out"), 0.22: ((0, -22 * k, 0), "inout"),
                          0.34: ((0, 18 * k, 0), "inout"), 0.48: ((0, 0, 0), "inout"), 0.80: ((0, 0, 0), "inout"),
                          0.92: ((0, -10 * k, 0), "inout"), 1.04: ((0, 6 * k, 0), "inout"),
                          LEAP_LEN: ((0, 0, 0), "out")})
    for b, s in FINS_SIDE:                     # no ar as nadadeiras abrem em leque; na entrada colam
        a.keys(b, "rot", {0: (0, 0, 0), 0.40: ((0, s * 18, s * 10), "out"), 0.82: ((0, s * 18, s * 10), "inout"),
                          0.92: (_fold(s, 40), "in"), LEAP_LEN: ((0, 0, 0), "out")})
    a.keys(["dorsal", "anal"], "scale", {0: (1, 1, 1), 0.40: ((1, 1.12, 1.08), "out"), 0.85: ((1, 1.12, 1.08), "inout"),
                                         LEAP_LEN: ((1, 1, 1), "out")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.45: ((-12, 0, 0), "inout"), 0.80: ((-12, 0, 0), "inout"),
                          0.90: ((0, 0, 0), "snap")})


def bite(m):
    """O bote. 0-BITE_LUNGE: para, recua e dobra em S, guelras abertas vermelhas, boca entreaberta (o aviso).
    BITE_LUNGE: dispara reto (a investida do JSON), a boca escancara; BITE_HIT: fecha num estalo. Depois passa
    direto planando torto, nadadeiras abertas, e só volta a nadar no fim (a janela do jogador)."""
    a = m.anim("bite", BITE_LEN)
    L, H = BITE_LUNGE, BITE_HIT
    a.keys("body", "pos", {0: (0, 0, 0), 0.30: ((0, 0, 1.5), "out"), L: ((0, 0, 1.8), "inout"),
                           L + 0.05: ((0, 0, -1.2), "snap"), H: ((0, 0, -1.0), "inout"), BITE_LEN: ((0, 0, 0), "inout")})
    # o S: cabeça, tronco e cauda dobram alternados; na investida tudo estica de uma vez
    S = {"head": 12, "body": -6, "tail1": 14, "tail2": -18, "tail3": 12, "fin": 10}
    for b, ang in S.items():
        rx = 6 if b == "head" else 0          # a cabeça mira um pouco para cima, como quem mede o alvo
        a.keys(b, "rot", {0: (0, 0, 0), 0.30: ((rx, ang, 0), "out"), L: ((rx, ang * 1.1, 0), "inout"),
                          L + 0.06: ((0, -0.4 * ang if b in ("tail3", "fin") else 0, 0), "snap"),
                          H: ((0, 0, 0), "inout"), 0.80: ((0, 0, 0), "inout"), BITE_LEN: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0.80: ((0, 0, 0), "inout"), 0.95: ((0, 0, 16), "inout"), 1.10: ((0, 0, 12), "inout"),
                           BITE_LEN: ((0, 0, 0), "inout")})          # planando torto (soma ao S, já zerado)
    a.keys("gill_r", "rot", {0: (0, 0, 0), 0.22: ((0, 55, 0), "out"), L: ((0, 58, 0), "inout"),
                             H: ((0, 20, 0), "snap"), 0.85: ((0, 0, 0), "inout")})
    a.keys("gill_l", "rot", {0: (0, 0, 0), 0.22: ((0, -55, 0), "out"), L: ((0, -58, 0), "inout"),
                             H: ((0, -20, 0), "snap"), 0.85: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.25: ((-10, 0, 0), "out"), L: ((-12, 0, 0), "inout"),
                          L + 0.06: ((-40, 0, 0), "snap"), H - 0.02: ((-40, 0, 0), "inout"), H: ((2, 0, 0), "hit"),
                          H + 0.12: ((0, 0, 0), "settle"), BITE_LEN: ((0, 0, 0), "inout")})
    for b, s in FINS_SIDE:                     # armando: abertas (freio); investida: coladas; planando: abertas
        a.keys(b, "rot", {0: (0, 0, 0), 0.25: ((0, s * 22, s * 8), "out"), L: ((0, s * 22, s * 8), "inout"),
                          L + 0.05: (_fold(s, 45), "snap"), H + 0.08: (_fold(s, 45), "inout"),
                          0.85: ((0, s * 26, s * 12), "out"), BITE_LEN: ((0, 0, 0), "inout")})


def nip(m):
    """Beliscada, colado: a cabeça recua um palmo e sobe, a boca abre, e fecha num tranco no NIP_HIT."""
    a = m.anim("nip", NIP_LEN)
    H = NIP_HIT
    a.keys("body", "pos", {0: (0, 0, 0), 0.25: ((0, 0, 1.0), "out"), H: ((0, 0, -0.8), "hit"),
                           NIP_LEN: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.25: ((8, 0, 0), "out"), H: ((-6, 0, 0), "hit"), 0.5: ((0, 0, 0), "settle")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.25: ((-30, 0, 0), "out"), H - 0.03: ((-30, 0, 0), "inout"),
                          H: ((2, 0, 0), "hit"), 0.5: ((0, 0, 0), "settle")})
    a.keys("gill_r", "rot", {0: (0, 0, 0), 0.25: ((0, 20, 0), "out"), 0.5: ((0, 0, 0), "inout")})
    a.keys("gill_l", "rot", {0: (0, 0, 0), 0.25: ((0, -20, 0), "out"), 0.5: ((0, 0, 0), "inout")})
    for i, b in enumerate(("tail1", "tail2", "tail3")):
        a.keys(b, "rot", {0: (0, 0, 0), 0.25: ((0, 6 + 4 * i, 0), "out"), H: ((0, -(8 + 5 * i), 0), "hit"),
                          NIP_LEN: ((0, 0, 0), "inout")})


def hurt(m):
    """Apanhou: torce em C para um lado, nadadeiras abrem, a boca abre."""
    a = m.anim("hurt", HURT_LEN)
    for b, ang in (("head", 16), ("body", 6), ("tail1", 12), ("tail2", 16), ("tail3", 14), ("fin", 10)):
        a.keys(b, "rot", {0: (0, 0, 0), 0.06: ((0, ang, 0), "hit"), HURT_LEN: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), 0.06: ((0, 0.4, 0.8), "hit"), HURT_LEN: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.06: ((-18, 0, 0), "hit"), HURT_LEN: ((0, 0, 0), "inout")})
    for b, s in FINS_SIDE:
        a.keys(b, "rot", {0: (0, 0, 0), 0.06: ((0, s * 24, s * 14), "hit"), HURT_LEN: ((0, 0, 0), "inout")})
    a.keys("gill_r", "rot", {0: (0, 0, 0), 0.06: ((0, 30, 0), "hit"), HURT_LEN: ((0, 0, 0), "inout")})
    a.keys("gill_l", "rot", {0: (0, 0, 0), 0.06: ((0, -30, 0), "hit"), HURT_LEN: ((0, 0, 0), "inout")})


def flop(m):
    """No seco: deitado de lado (rola 88° com o lado direito para cima e desce até a pá da cabeça, a parte mais larga, encostar no chão), arqueia
    a cauda e a cabeça para CIMA e bate de volta no chão; a boca abre e fecha. Deitado, a dobra lateral (rot Y) vira
    para cima e para baixo: só os valores positivos da cauda (e negativos da cabeça) sobem, os outros entrariam no
    chão."""
    L = FLOP_LEN
    a = m.anim("flop", L, loop=True)
    w = lambda t: TAU * t / L
    up = lambda t, lag=0.0: 0.5 * (1 - math.cos(w(t) - lag))            # 0 deitado reto, 1 arqueado
    a.add("body", "rot", lambda t: (0, 0, 88))
    a.add("body", "pos", lambda t: (0, -(AXIS_Y - 3.5) + 0.8 * up(t, 0.3), 0))
    for i, (b, amp) in enumerate((("tail1", 14), ("tail2", 18), ("tail3", 16), ("fin", 14))):
        a.add(b, "rot", lambda t, i=i, amp=amp: (0, amp * up(t, 0.35 * i), 0))
    a.add("head", "rot", lambda t: (0, -14 * up(t, 0.2), 0))
    for b in ("dorsal", "anal"):
        a.add(b, "rot", lambda t: (0, 6 * up(t, 0.8), 0))
    a.add("jaw", "rot", lambda t: (-22 * 0.5 * (1 - math.cos(2 * w(t))), 0, 0))
    a.add("gill_r", "rot", lambda t: (0, 25 * 0.5 * (1 - math.cos(2 * w(t) + 1.0)), 0))
    a.add("gill_l", "rot", lambda t: (0, -25 * 0.5 * (1 - math.cos(2 * w(t) + 1.0)), 0))
    for b, s in FINS_SIDE:                 # as de cima abanam; as de baixo (esquerda) colam no corpo
        if s > 0:
            a.add(b, "rot", lambda t: (0, 20 * math.sin(2 * w(t)), 14))
        else:
            a.add(b, "rot", lambda t: _fold(-1, 40))


# ======================================================================================== comportamento

def _snd(sound, volume, pitch):
    return {"sound": sound, "volume": volume, "pitch": pitch}


def _dangle(m):
    """Balanço no cliente: a inclinação do corpo pela subida e descida (só o salto e o mergulho de verdade movem
    isso: no nado plano fica quieto) e as linhas dos anzóis arrastando na água."""
    out = [{"bones": ["swim_pitch"], "dir": [0, 0, 1], "gain": 3.2, "max_deg": 50, "stiffness": 28, "damping": 7}]
    for name, side, xw, zc, line_n in HOOKS:
        bones = [b for b in m.bones if b.startswith(f"{name}_line")]
        d = np.array((side * 0.1, -0.35, 1.0))
        d /= np.linalg.norm(d)
        out.append({"bones": bones, "dir": [round(float(v), 3) for v in d],
                    "at": [round(side * xw / 16 * RENDER_MUL, 3), round(-zc / 16 * RENDER_MUL, 3)],
                    "gain": 7.0, "max_deg": 55, "stiffness": 26, "damping": 3.5})
    return out


def mob_json(m, ident, name):
    snap = _snd("minecraft:entity.evoker_fangs.attack", 0.55, 1.9)            # estalo de mandíbula
    bubble = lambda tick, n, spread, speed=0.05, offset=(0, 0.25, 0): {
        "tick": tick, "particle": {"type": "minecraft:bubble"}, "count": n, "anchor": "mob",
        "offset": list(offset), "spread": spread, "speed": speed}
    splash = [{"particle": {"type": "minecraft:splash"}, "count": 14, "anchor": "mob", "offset": [0, 0.2, 0],
               "spread": [0.35, 0.1, 0.35], "speed": 0.1},
              {"particle": {"type": "minecraft:bubble"}, "count": 6, "anchor": "mob", "offset": [0, 0.1, 0],
               "spread": [0.3, 0.2, 0.3], "speed": 0.08}]
    return {
        "name": name, "level": 2, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "small", "health": 12, "damage": 3, "defense": 0, "speed": 0.25, "follow_range": 10, "xp": 8,
        "drops": [{"item": "minecraft:cod", "chance": 0.6, "min": 1, "max": 1}],
        "model": {
            "geo": f"oldstories:{ident}", "width": 0.6, "height": 0.4, "hurt_ticks": TICKS(HURT_LEN),
            "texture_variants": [f"oldstories:textures/entity/{ident}_{s}.png" for s, _, _ in VARIANTS],
            "attacks": [
                # o bote: recua (empurrão para trás no tick 2), arma com as guelras abertas e investe no tick 9
                # mirando onde o alvo vai estar (o "forward" é o teto); a direção trava ali.
                {"anim": "bite", "weight": 3, "min_range": 1.5, "max_range": 4.0, "length_ticks": TICKS(BITE_LEN),
                 "cooldown_ticks": 40, "turn_speed": 16,
                 "sound": _snd("minecraft:block.bubble_column.whirlpool_inside", 0.7, 1.7),
                 "effects": [bubble(2, 4, [0.15, 0.1, 0.15], 0.06), bubble(6, 5, [0.2, 0.15, 0.2], 0.08)],
                 "lunges": [{"tick": 2, "forward": -0.12},
                            {"tick": TICKS(BITE_LUNGE), "forward": 1.4}],
                 "hits": [{"tick": TICKS(BITE_HIT), "damage": 1.0, "reach": 0.0, "arc": 60, "knockback": 0.2,
                           "reach_up": 0.6, "sound": snap,
                           "particles": [bubble(0, 8, [0.25, 0.2, 0.25], 0.12, (0, 0.2, 0.4))]}]},
                {"anim": "nip", "weight": 1, "min_range": 0, "max_range": 0.8, "length_ticks": TICKS(NIP_LEN),
                 "cooldown_ticks": 20, "turn_speed": 22,
                 "hits": [{"tick": TICKS(NIP_HIT), "damage": 0.67, "reach": 0.0, "arc": 90, "reach_up": 0.6,
                           "sound": _snd("minecraft:entity.evoker_fangs.attack", 0.4, 2.0)}]},
            ],
            "ambient": [
                {"particle": {"type": "minecraft:bubble"}, "count": 1, "anchor": "mob", "offset": [0, 0.3, 0],
                 "spread": [0.15, 0.05, 0.15], "speed": 0.02, "every_ticks": 30},
            ],
            "dangle": _dangle(m),
        },
        "movement": {"stroll": 0.8, "chase": 1.2, "return_home": 1.0},
        "sounds": {"ambient": _snd("minecraft:entity.fish.swim", 0.25, 1.3), "ambient_interval_ticks": 220,
                   "hurt": _snd("minecraft:entity.cod.hurt", 0.9, 0.9),
                   "death": _snd("minecraft:entity.cod.death", 0.9, 0.9)},
        "swim": {
            "cruise_speed": 3.75, "accel": 24, "turn_rate": 18, "surface_gap": 0.1, "min_depth": 1.0,
            "school_radius": 4.0, "give_up_ticks": 80,
            "leap": {"per_minute": 2.0, "combat_chance": 0.2, "height": 1.2, "distance": 2.5, "max_depth": 1.5,
                     "anim": "leap", "anim_ticks": TICKS(LEAP_LEN),
                     "splash_sound": _snd("minecraft:entity.generic.splash", 0.45, 1.5),
                     "splash_particles": splash},
            "stranded": {"anim": "flop", "hop_ticks": 14, "hop_speed": 0.2, "hop_up": 0.38, "search": 4,
                         "air_ticks": 60},
            # o cardume roda a 2,5 blocos e só 2 dão o bote por vez (fichas, como as gárgulas)
            "combat": {"orbit_radius": 2.5, "orbit_height": 0.0, "orbit_speed": 0.8, "orbit_min_ticks": 20,
                       "orbit_max_ticks": 60, "engage_speed": 1.2, "engage_timeout_ticks": 50, "lead_ticks": 6,
                       "recover_ticks": 12, "recover_distance": 1.5, "recover_height": 0.0, "max_divers": 2},
        },
    }


# ======================================================================================== build

def build(ident="ford_pike", name=MOB_NAME):
    m = Model(ident, texture=128, nature="bestial", k=2, color="free", body="floating", head="head",
              waive={"focal_point": "peixe sem brilho (ficha): o foco é o olho palha e as presas claras na frente "
                                    "do bico escuro, conferidos no 04_head"})
    m.render_mul = RENDER_MUL
    geometry(m)
    paint(m)
    m.tex_variants = [(suffix, use_variant(coat, n)) for suffix, coat, n in VARIANTS]
    m.tex_base_setup = use_variant("base", 1)
    animate(m)
    m.mob_json = mob_json(m, ident, name)
    m.gait("swim", stride=SWIM_STRIDE)      # sem pé no chão: blocos por ciclo informados à mão
    m.gait("dash", stride=DASH_STRIDE)
    return m
