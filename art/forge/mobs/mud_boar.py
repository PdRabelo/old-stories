"""Javali-de-barro (mud_boar). Bestial. Campina: margens e brejo. Ficha: forge/fichas/mud_boar.md.

Silhueta em cunha: cupim alto sobre os ombros, lombo que desce até uma anca estreita, cabeça comprida e baixa
que continua a linha do corpo. Placas de lama seca sobrepostas no cupim, crina de cerdas, presas de marfim.
Ponto focal: olhos âmbar sob a testa pesada, com as presas logo abaixo.

Espaço de autoria: +Y para cima, o mob olha para -Z, +X é a direita dele. As pernas são descritas pelas
posições das juntas no repouso (z, y); `leg()` calcula as rotações, então o casco já nasce assentado.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, noise3, worley3, smoothstep,
                        cell_rand, seam_distance, ragged, ramp_color, mix, shade, tint, lab_of, to_rgb, strands,
                        FK, rot3, TAU, step_cycle, step_path, leg_ik, follow_through)

SIDE = {"r": 1, "l": -1}

# estado lido pelos materiais (variantes de textura)
VARIANT = dict(mud="barro", wet="barro_umido", moss=0.0)


def build(ident="mud_boar", name="Javali-de-barro"):
    m = Model(ident, texture=256, nature="bestial", k=2, color="free", body="quadruped",
              waive={"focal_point": "animal sem brilho (ficha): o olhar vai para as presas de marfim, a peça mais clara, "
                                    "e para os olhos âmbar logo acima delas"})
    geometry(m)
    paint(m)
    m.tex_base_setup = lambda: VARIANT.update(mud="barro", wet="barro_umido", moss=0.0)
    m.tex_variants = [("red", lambda: VARIANT.update(mud="barro_vermelho", wet="barro_umido", moss=0.0)),
                      ("dark", lambda: VARIANT.update(mud="lodo", wet="lodo_umido", moss=1.0))]
    m.preview = {"view": (62, 12), "size": (340, 240), "scale": 6.6, "center": (0, 9, -3)}
    m.mob_json = mob_json(ident, name)
    animate(m)
    m.gait("walk")
    m.gait("run")
    return m


# ==================================================================== geometry

def geometry(m):
    m.bone("root", None, (0, 0, 0))
    m.bone("hips", "root", (0, 10.5, 4))
    body(m)
    head(m)
    mane(m)
    legs(m)
    plates(m)
    tail(m)


def bx(m, bone, part, a, b, mat, rot=(0, 0, 0), pivot=None):
    """Caixa em coordenadas absolutas; com rot, gira em torno do centro (ou de `pivot`)."""
    if any(rot) and pivot is None:
        pivot = tuple((a[i] + b[i]) / 2 for i in range(3))
    # tamanhos sempre no meio pixel (o canto inicial manda; o final se ajusta)
    b = tuple(a[i] + max(1, math.floor((b[i] - a[i]) * 2 + 0.5 + 1e-6)) / 2 for i in range(3))
    return m.box(bone, f"{bone}:{part}", a, b, mat, rot=rot, pivot=pivot)


def cd(m, bone, name, a, b, mat, **kw):
    """Carta com os dois eixos cheios no meio pixel."""
    b = tuple(a[i] if abs(b[i] - a[i]) < 1e-6 else a[i] + max(1, math.floor((b[i] - a[i]) * 2 + 0.5 + 1e-6)) / 2
              for i in range(3))
    return m.card(bone, name, a, b, mat, **kw)


def body(m):
    # anca estreita
    bx(m, "hips", "haunch", (-3.5, 7, 2.5), (3.5, 12.5, 7.5), "hide")
    bx(m, "hips", "croup", (-2.5, 8.5, 6.5), (2.5, 12, 9), "hide", rot=(-14, 0, 0))
    bx(m, "hips", "rump_top", (-2.5, 11, 3), (2.5, 13, 7.5), "hide", rot=(-8, 0, 0))
    # lombo e barriga: o meio, que desce do cupim para a anca
    bx(m, "hips", "loin", (-4, 6.5, -0.5), (4, 12.5, 3.5), "hide")
    bx(m, "hips", "back_slope", (-2.5, 11.5, -1.5), (2.5, 14, 4.5), "hide", rot=(13, 0, 0))
    bx(m, "hips", "belly", (-3, 6.5, -0.5), (3, 7.5, 4), "hide", rot=(-9, 0, 0))

    m.bone("chest", "hips", (0, 11, 0.5))
    bx(m, "chest", "ribs", (-5, 6.5, -6.5), (5, 13.5, -0.5), "hide")
    bx(m, "chest", "flank_low", (-4, 6, -5.5), (4, 7, -0.5), "hide")
    bx(m, "chest", "brisket", (-2.5, 5.5, -7), (2.5, 7, -2.5), "hide", rot=(-10, 0, 0))
    bx(m, "chest", "breast", (-3.5, 6.5, -8), (3.5, 12, -6), "hide", rot=(10, 0, 0))
    # cupim em três degraus, o topo à frente do meio das costas
    bx(m, "chest", "hump_1", (-4, 13, -7), (4, 15, -0.5), "hide", rot=(5, 0, 0))
    bx(m, "chest", "hump_2", (-3, 14.5, -6.5), (3, 16.5, -2), "hide", rot=(4, 0, 0))
    bx(m, "chest", "hump_3", (-2, 16, -6), (2, 17, -3.5), "hide")
    bx(m, "chest", "hump_slope", (-3, 12.5, -2.5), (3, 15, 1.5), "hide", rot=(22, 0, 0))
    # torrões de lama pendurados sob o peito e a barriga
    m.bone("clumps", "chest", (0, 6, -2))
    for i, (x, y, z, s, h) in enumerate([(-3, 5.5, -2.5, 1, 1), (2, 5, -4.5, 1, 1), (1.5, 6, -0.5, 1, 1),
                                         (-1.5, 4.5, -5.5, 1, 1), (-2.5, 5.5, 1.5, 1, 1), (3.5, 5.5, -1.5, 1, 1)]):
        bx(m, "clumps", f"clump_{i}", (x - s / 2, y, z), (x + s / 2, y + h, z + s), "clod", rot=(0, 25 * i, 8))
    for i, (z0, z1, y) in enumerate([(-5.5, 0.5, 6.25), (0, 4, 6.75)]):
        for s, sg in SIDE.items():
            cd(m, "clumps", f"clumps:drip_{s}{i}", (sg * (3.75 - i * 0.75), y - 2, z0), (sg * (3.75 - i * 0.75), y + 0.5, z1),
                   "mud_fringe")


def head(m):
    m.bone("neck", "chest", (0, 11.5, -6.5), (-2, 0, 0))
    bx(m, "neck", "core", (-4, 7.5, -10), (4, 13.5, -5.5), "hide")
    bx(m, "neck", "crest", (-2.5, 13, -9), (2.5, 15, -5.5), "hide", rot=(-6, 0, 0))
    bx(m, "neck", "throat", (-2.5, 7, -8.5), (2.5, 8, -6), "hide", rot=(-16, 0, 0))

    P = (0.0, 11.0, -9.5)                                    # pivô da cabeça; as peças são relativas a ele
    at = lambda v: tuple(P[i] + v[i] for i in range(3))
    m.bone("head", "neck", P, (-19, 0, 0))

    def h(part, a, b, mat="face", rot=(0, 0, 0), pivot=None, bone="head"):
        return bx(m, bone, part, at(a), at(b), mat, rot=rot, pivot=at(pivot) if pivot else None)

    h("skull", (-2.5, -3, -4), (2.5, 2, 1))
    for s, sg in SIDE.items():
        x0, x1 = (2.5, 3.5) if sg > 0 else (-3.5, -2.5)
        h(f"temple_{s}", (x0, -1.5, -4), (x1, 1.5, 0))
        x0, x1 = (3.25, 4.25) if sg > 0 else (-4.25, -3.25)
        h(f"zygoma_{s}", (x0, -1.5, -4.25), (x1, -0.5, -1), "bridge", rot=(8, sg * 8, 0), pivot=(sg * 3.75, -1, -2.5))
    h("poll", (-2, 1.5, -3), (2, 2.5, 0), rot=(8, 0, 0))
    # sobrancelha pesada, em duas abas inclinadas para dentro (cenho) com a testa afundada entre elas
    h("forehead", (-1.25, 1, -5), (1.25, 2.25, -3.5))
    for s, sg in SIDE.items():
        X = lambda a, b: (a, b) if sg > 0 else (-b, -a)
        x0, x1 = X(0.75, 4)
        h(f"brow_{s}", (x0, 1, -5.25), (x1, 2.5, -3), "brow", rot=(0, -sg * 10, sg * 13), pivot=(sg * 2.25, 1.75, -4))
        # órbita escura recuada e o olho: o ponto focal
        x0, x1 = X(1.75, 3.75)
        h(f"socket_{s}", (x0, -0.75, -4.25), (x1, 1.25, -3.75), "socket")
        x0, x1 = X(2.25, 3.75)
        h(f"eye_{s}", (x0, -0.5, -4.75), (x1, 0.5, -4.25), "eye")
        x0, x1 = X(1.75, 3.75)
        h(f"underlid_{s}", (x0, -1.5, -4.75), (x1, -0.75, -3.75), "face")
        # maçã que abre para fora, com tufo
        x0, x1 = X(2.75, 4.25)
        h(f"cheek_{s}", (x0, -3.25, -4), (x1, -0.75, -0.5), "face", rot=(0, sg * 14, 0))
        x0, x1 = X(3.75, 4.75)
        h(f"jowl_{s}", (x0, -3.5, -2), (x1, -1.5, 0.5), "hide", rot=(0, sg * 18, -sg * 10))
        cd(m, "head", f"head:whisker_{s}", at((sg * 4.5, -5, -3)), at((sg * 4.5, -1.5, 1.5)), "tuft",
               rot=(0, sg * 24, -sg * 14), pivot=at((sg * 4.5, -1.5, -1)))
        # lábio de onde sai a presa
        x0, x1 = X(1.5, 2.5)
        h(f"tusk_lip_{s}", (x0, -2.75, -9.5), (x1, -1.25, -7), "face")

    # focinho em cunha: três trechos que afinam e a ponte do nariz caindo da testa até o disco
    h("snout_1", (-2.25, -3, -6.5), (2.25, 0.5, -4))
    h("snout_2", (-1.75, -3, -9), (1.75, -0.25, -6.5))
    h("snout_3", (-1.5, -2.75, -11), (1.5, -0.5, -9))
    h("bridge", (-1, -0.25, -10.5), (1, 0.75, -4.25), "bridge", rot=(7, 0, 0), pivot=(0, 0.25, -4.25))
    for i, z in enumerate((-7.5, -8.75, -10)):               # pregas do couro sobre o focinho
        h(f"wrinkle_{i}", (-1.5 + 0.25 * i, -0.75 - 0.25 * i, z), (1.5 - 0.25 * i, -0.25 - 0.25 * i + 0.5, z + 0.5),
          "bridge")
    m.bone("snout_disc", "head", at((0, -1.6, -11)), (6, 0, 0))
    h("disc", (-2, -3, -12), (2, -0.25, -11), "disc", bone="snout_disc")
    h("disc_rim", (-1.5, -0.5, -12.25), (1.5, 0.25, -11), "disc", bone="snout_disc")
    h("disc_low", (-1.25, -3.5, -11.75), (1.25, -3, -11), "disc", bone="snout_disc")
    for s, sg in SIDE.items():
        x0, x1 = (0.5, 1.5) if sg > 0 else (-1.5, -0.5)
        h(f"nostril_{s}", (x0, -2.25, -12.25), (x1, -1.25, -11.75), "nostril", rot=(0, 0, sg * 20), bone="snout_disc")

    # mandíbula
    m.bone("jaw", "head", at((0, -2.75, -2)))
    h("jaw_back", (-2.5, -4.5, -4.5), (2.5, -2.75, -0.5), "face", bone="jaw")
    h("jaw_mid", (-1.5, -4.25, -7.5), (1.5, -3, -4.5), "face", bone="jaw")
    h("chin", (-1, -4, -9.5), (1, -3, -7.5), "face", bone="jaw")
    h("mouth", (-1.25, -3.25, -8.5), (1.25, -2.75, -3), "mouth", bone="jaw")
    h("beard", (-1.5, -5, -4), (1.5, -4.25, -1), "hide", bone="jaw")
    for s, sg in SIDE.items():
        # presa de baixo: sai do lado do lábio, abre para fora e sobe curvando até passar do focinho
        names = m.taper_chain("jaw", f"tusk_{s}", at((sg * 2.0, -3.25, -7.75)), (sg * 0.85, 0.2, -0.45),
                              [2.5, 2, 1.5, 1.5, 1], 1.5, 0.5, bend=(5, 0, sg * 24), paint="tusk")
        # presa de cima, curta e grossa, que afia a de baixo
        m.taper_chain("head", f"whetter_{s}", at((sg * 1.75, -2.25, -8.75)), (sg * 0.9, 0.15, -0.25),
                      [2, 1.5], 1, 0.5, bend=(0, 0, sg * 36), paint="tusk")
        # dente de baixo
        h(f"tooth_{s}", (0.5 if sg > 0 else -1, -3, -9.25), (1 if sg > 0 else -0.5, -2.25, -8.75), "tusk", bone="jaw")

    # orelhas: pontudas, peludas, abertas para os lados e um pouco para trás
    for s, sg in SIDE.items():
        e = f"ear_{s}"
        m.bone(e, "head", at((sg * 2.75, 2, -1)), (6, sg * 22, -sg * 32))
        h("base", (sg * 2.75 - 1.5, 1.75, -1.5), (sg * 2.75 + 1.5, 4.25, -0.75), "ear", bone=e)
        h("mid", (sg * 2.75 - 1, 4.25, -1.5), (sg * 2.75 + 1, 5.25, -0.75), "ear", bone=e)
        h("tip", (sg * 2.75 - 0.5, 5.25, -1.5), (sg * 2.75 + 0.5, 6, -0.75), "hide", bone=e)
        h("inner", (sg * 2.75 - 0.75, 2.25, -1.75), (sg * 2.75 + 0.75, 4.75, -1.5), "ear_in", bone=e)
        cd(m, e, f"{e}:fur", at((sg * 2.75 - 1, 5.25, -1.0)), at((sg * 2.75 + 1, 7.25, -1.0)), "tuft_up")


def mane(m):
    """Crina em três trechos (cabeça, pescoço, cupim), cada um um osso para eriçar. Cada trecho: uma carta
    no meio e duas abertas para os lados."""
    segs = [("mane_head", "head", (0, 12.5, -11.5), [(-12.5, -8.5, 13.0, 15.5, 0), (-10, -8.5, 13.25, 16.5, 0)]),
            ("mane_neck", "neck", (0, 14, -7.5), [(-11, -5.5, 14, 18, -4)]),
            ("mane_hump", "chest", (0, 16.5, -4), [(-6.5, -2, 16, 20, 0), (-3, 2, 14.5, 18.25, 20)]),
            ("mane_back", "hips", (0, 13.5, 1), [(0.5, 6, 12.5, 15.25, 10)])]
    for bone, parent, piv, cards in segs:
        m.bone(bone, parent, piv)
        for i, (z0, z1, y0, y1, pitch) in enumerate(cards):
            pv = (0, y0, (z0 + z1) / 2)
            cd(m, bone, f"{bone}:mid_{i}", (0, y0, z0), (0, y1, z1), "mane", rot=(pitch, 0, 0), pivot=pv)
            for s, sg in SIDE.items():
                cd(m, bone, f"{bone}:{s}_{i}", (sg * 0.75, y0 - 0.5, z0 + 0.5), (sg * 0.75, y1 - 1.5, z1 + 0.5), "mane",
                       rot=(pitch, 0, -sg * 28), pivot=(sg * 0.75, y0 - 0.5, (z0 + z1) / 2))


def body_solids(m):
    """[(inversa 4x4, mín, máx)] das caixas de carne no repouso, para assentar a casca por cima delas."""
    fk = FK(m)
    out = []
    for c in m.cubes:
        if c.paint not in ("hide", "limb") or 0 in c.size or c.bone.startswith(("ear", "tail", "tusk", "whetter")):
            continue
        M = fk.mat(fk.chain(c.bone), {})
        if any(c.rot):
            piv = np.array(c.pivot, float)
            T, Ti, Rm = np.eye(4), np.eye(4), np.eye(4)
            T[:3, 3], Ti[:3, 3], Rm[:3, :3] = piv, -piv, rot3(c.rot)
            M = M @ T @ Rm @ Ti
        out.append((np.linalg.inv(M), np.array(c.frm, float), np.array(c.to, float)))
    return out


def seat(solids, sg, A, deg, poly, zc, pitch, quantile=0.86):
    """Quanto a placa precisa sair, na direção da normal da faceta, para ficar por cima do corpo: para uma
    grade de pontos do polígono, mede a altura da carne sob o ponto e devolve o quantil dessas alturas."""
    us = [u for u, _ in poly]
    zs = [z for _, z in poly]
    pts = []
    for u in np.linspace(min(us) + 0.2, max(us) - 0.2, 6):
        for z in np.linspace(min(zs) + 0.2, max(zs) - 0.2, 6):
            inside = False
            for (pu, pz), (qu, qz) in zip(poly, poly[1:] + poly[:1]):
                if (pu - u) * (qu - u) < 0 and pz + (qz - pz) * (u - pu) / (qu - pu) > z:
                    inside = not inside
            if inside:
                pts.append((u, z))
    pivot = np.array((sg * A[0], A[1], zc))
    Rm = rot3((pitch, 0, -sg * deg))
    n = Rm @ np.array((0.0, 1.0, 0.0))
    heights = []
    for u, z in pts:
        base = pivot + Rm @ (np.array((sg * (A[0] + u), A[1], z)) - pivot)
        h = -1.0
        for t in np.arange(3.0, -1.0, -0.125):
            q = np.r_[base + t * n, 1.0]
            if any(np.all((Mi @ q)[:3] >= lo) and np.all((Mi @ q)[:3] <= hi) for Mi, lo, hi in solids):
                h = t
                break
        heights.append(h)
    return float(np.quantile(heights, quantile)), n


def crust(m, bone, name, sg, A, deg, poly, pitch=0.0, lift=0.0, tone=0.0, solids=None, layer=0.0):
    """Uma placa de barro: um polígono de contorno irregular deitado numa faceta do corpo.
    A = (x, y) da borda de dentro da faceta (lado direito); deg = quanto a faceta cai para fora (0 = deitada,
    90 = parede); poly = [(u, z)], u = distância a partir de A descendo a faceta, z = posição no corpo.
    O polígono vira tiras de meio pixel no mesmo plano (sem sobreposição), com 1 px de espessura.
    lift = a borda de baixo levantada, em graus (barro que está se soltando)."""
    us = [u for u, _ in poly]
    zc = sum(z for _, z in poly) / len(poly)
    u0, u1 = math.floor(min(us) * 2) / 2, math.ceil(max(us) * 2) / 2
    rows = []                                                  # [ua, ub, za, zb]
    for i in range(int(round((u1 - u0) * 2))):
        ua = u0 + i * 0.5
        um = ua + 0.25
        cuts = []
        for (pu, pz), (qu, qz) in zip(poly, poly[1:] + poly[:1]):
            if (pu - um) * (qu - um) < 0:
                cuts.append(pz + (qz - pz) * (um - pu) / (qu - pu))
        if len(cuts) < 2:
            continue
        za, zb = round(min(cuts) * 2) / 2, round(max(cuts) * 2) / 2
        if zb - za < 0.5:
            continue
        if rows and rows[-1][2] == za and rows[-1][3] == zb and rows[-1][1] == ua:
            rows[-1][1] = ua + 0.5
        else:
            rows.append([ua, ua + 0.5, za, zb])
    # assenta por cima da carne: a face de fora (meio pixel acima do plano) fica rente ou pouco acima dela
    push, n = seat(solids, sg, A, deg, poly, zc, pitch)
    push = min(max(push + 0.2, 0.15), 2.75) + layer
    off = n * push
    ax, ay = sg * A[0], A[1]
    info = dict(poly=poly, sg=sg, ax=ax + float(off[0]), tone=tone)
    rot = (pitch, 0, -sg * (deg + lift))
    for i, (ua, ub, za, zb) in enumerate(rows):
        xa, xb = sorted((ax + sg * ua, ax + sg * ub))
        ox, oy, oz = (round(float(v), 4) for v in off)
        c = m.box(bone, f"{bone}:{name}_{i}", (round(xa + ox, 4), ay - 0.5 + oy, za + oz),
                  (round(xb + ox, 4), ay + 0.5 + oy, zb + oz), "plate", rot=rot, pivot=(ax + ox, ay + oy, zc + oz))
        c.crust = info


def sag(z):
    """Quanto o dorso baixa ao longo do corpo (o topo do cupim fica entre z=-6 e -2)."""
    return float(np.interp(z, [-8.0, -6.0, -2.0, 0.0, 2.5], [-1.1, 0.0, 0.0, -1.0, -2.5]))


# faixas da casca: (borda de dentro (x, y), queda em graus, largura, quanto segue o dorso)
BANDS = {"top": ((0.4, 17.35), 11.0, 2.75, 1.0),
         "shoulder": ((2.95, 16.95), 52.0, 3.3, 0.8),
         "flank": ((4.95, 14.4), 83.0, 3.9, 0.35)}
# cortes entre as placas de cada faixa: (z na borda de dentro, z no meio, z na borda de fora). Placas vizinhas
# dividem o mesmo corte, por isso a casca lê como UMA lama que rachou.
CUTS = {"top": [(-6.7, -6.4, -6.6), (-3.4, -4.2, -3.6), (-0.4, 0.2, -0.8), (2.0, 2.3, 1.5)],
        "shoulder": [(-7.2, -7.4, -6.8), (-4.8, -4.2, -5.2), (-1.4, -2.2, -1.5), (1.7, 1.2, 0.8)],
        "flank": [(-7.1, -7.5, -6.6), (-3.2, -4.0, -3.0), (0.7, 0.3, -0.5)]}
# borda de baixo do flanco: recortada, a casca vai acabando em dentes
FLANK_HEM = [[1.0, 0.74, 0.95], [0.9, 0.68, 0.62]]


def plates(m):
    """A casca de lama seca sobre o cupim e os ombros: três faixas de placas poligonais que acompanham o corpo,
    separadas por frestas estreitas onde aparecem o couro e as cerdas."""
    m.bone("plates_top", "chest", (0, 15, -3.5))
    for s, sg in SIDE.items():
        m.bone(f"plates_{s}", "chest", (sg * 4.5, 12, -3))
    GAP = 0.15
    solids = body_solids(m)
    for s, sg in SIDE.items():
        rnd = np.random.default_rng(5 if sg > 0 else 11)
        for band, ((bx0, by0), deg, width, follow) in BANDS.items():
            cuts = CUTS[band]
            if sg < 0:                                          # o lado esquerdo racha um pouco diferente
                cuts = [tuple(z + float(rnd.uniform(-0.3, 0.3)) for z in c) for c in cuts]
            for i, (c0, c1) in enumerate(zip(cuts, cuts[1:])):
                hem = FLANK_HEM[i] if band == "flank" else (1.0, 1.0, 1.0)
                w0, w1, w2 = (width * h for h in hem)
                mid = 0.5 * width
                poly = [(0.0, c0[0] + GAP), (0.0, c1[0] - GAP),
                        (mid, c1[1] - GAP), (min(w2, width) - GAP * 0.5, c1[2] - GAP),
                        (w1 - GAP * 0.5, (c0[2] + c1[2]) / 2),
                        (w0 - GAP * 0.5, c0[2] + GAP), (min(mid, w0 * 0.8), c0[1] + GAP)]
                zc = (c0[1] + c1[1]) / 2
                pitch = math.degrees(math.atan((sag(zc - 1.2) - sag(zc + 1.2)) / 2.4)) * follow
                if band == "flank":
                    pitch = 0.0
                loose = 7.0 if (band, i) in (("shoulder", 0), ("flank", 1), ("top", 2)) else 0.0
                bone = "plates_top" if band == "top" else f"plates_{s}"
                tone = ((i * 3 + len(band) + (sg > 0)) % 5) / 4 - 0.5
                crust(m, bone, f"{band}{i}_{s}", sg, (bx0, by0 + sag(zc) * follow), deg, poly, pitch, loose, tone,
                      solids=solids, layer=0.12 * (i % 2))
        # lascas separadas da casca principal: pescoço, flanco de trás e anca
        crust(m, "neck", f"neck_{s}", sg, (2.9, 15.1), 55.0,
              [(0, -8.9), (0, -7.1), (1.4, -6.8), (2.6, -7.7), (2.0, -8.6), (0.9, -9.3)], tone=-0.3, solids=solids)
        crust(m, "hips", f"hip_{s}", sg, (3.7, 12.7), 74.0,
              [(0, 3.4), (0.2, 5.7), (1.3, 6.3), (2.6, 5.2), (2.1, 4.1), (2.9, 3.1), (1.1, 2.8)], tone=0.15 * sg,
              solids=solids)
        crust(m, "hips", f"rump_{s}", sg, (0.4, 13.4), 14.0,
              [(0, 4.2), (0, 6.3), (1.1, 6.8), (2.2, 5.6), (1.5, 4.0)], pitch=10, tone=-0.35, solids=solids)


def leg(m, prefix, parent, x, joints, segs):
    """joints: [(z, y)] no repouso, do alto da perna até o boleto; segs: [(nome, largura, fundo)] um por
    trecho. Cada osso nasce vertical no layout e a rotação sai das juntas. -> (nome do casco, pivô no layout)."""
    piv = np.array((x, joints[0][1], joints[0][0]), float)
    par, acc, names = parent, 0.0, []
    for i, (n, w, d) in enumerate(segs):
        (z0, y0), (z1, y1) = joints[i], joints[i + 1]
        ang = math.degrees(math.atan2(-(z1 - z0), -(y1 - y0)))
        length = math.hypot(z1 - z0, y1 - y0)
        b = f"{prefix}_{n}"
        m.bone(b, par, tuple(np.round(piv, 4)), (round(ang - acc, 3), 0, 0))
        L = round(length * 2) / 2
        px, py, pz = piv
        bx(m, b, "seg", (px - w / 2, py - L - 0.25, pz - d / 2), (px + w / 2, py - L - 0.25 + math.ceil((L + 0.5) * 2) / 2, pz + d / 2),
           "limb")
        acc, par = ang, b
        piv = piv - np.array((0, length, 0))
        names.append(b)
    # casco: boleto, dois dedos partidos com a unha escura e dois esporões atrás
    b = f"{prefix}_hoof"
    m.bone(b, par, tuple(np.round(piv, 4)), (round(-acc, 3), 0, 0))
    px, py, pz = piv
    bx(m, b, "pastern", (px - 1, py - 0.75, pz - 1), (px + 1, py + 0.25, pz + 0.75), "limb")
    for t, tg in (("a", 1), ("b", -1)):
        cx = px + tg * 0.65
        bx(m, b, f"toe_{t}", (cx - 0.5, py - 1.5, pz - 1.75), (cx + 0.5, py - 0.5, pz + 0.25), "hoof",
           rot=(0, -tg * 8, 0), pivot=(cx, py - 1, pz))
        bx(m, b, f"tip_{t}", (cx - 0.25, py - 1.5, pz - 2.25), (cx + 0.25, py - 1, pz - 1.75), "hoof",
           rot=(0, -tg * 8, 0), pivot=(cx, py - 1, pz))
        bx(m, b, f"dew_{t}", (px + tg * 0.75 - 0.25, py - 0.75, pz + 0.75), (px + tg * 0.75 + 0.25, py - 0.25, pz + 1.25),
           "hoof")
    return names


def legs(m):
    for s, sg in SIDE.items():
        x = sg * 4.25
        u, f, c = leg(m, f"front_{s}", "chest", x, [(-3.75, 11), (-2.75, 7.25), (-4.4, 4.0), (-4.0, 1.5)],
                      [("upper", 2.5, 3), ("fore", 2.5, 2.5), ("cannon", 1.5, 1.5)])
        px, py, pz = m.bones[u].pivot
        # escápula: a massa do ombro, que faz a frente larga
        bx(m, u, "shoulder", (sg * 4.25 - 1.5, py - 2.5, pz - 2.5), (sg * 4.25 + 1.25, py + 1.5, pz + 2), "hide",
           rot=(0, 0, sg * 6))
        bx(m, u, "deltoid", (sg * 4.5 - 1, py - 3.5, pz - 1.75), (sg * 4.5 + 1, py - 1.5, pz + 1.25), "hide")
        px, py, pz = m.bones[f].pivot
        bx(m, f, "elbow", (px - 1, py - 0.75, pz + 0.5), (px + 1, py + 1, pz + 2), "limb")
        bx(m, f, "muscle", (px - 1.5, py - 2, pz - 1.5), (px + 1.5, py + 0.25, pz + 1), "limb")
        px, py, pz = m.bones[c].pivot
        bx(m, c, "knee", (px - 1, py - 0.75, pz - 1.25), (px + 1, py + 0.75, pz + 0.75), "limb")
        cd(m, f, f"{f}:fur", (px, py + 0.5, pz + 0.75), (px, py + 4, pz + 2.5), "tuft")

        x = sg * 3.5
        t, sh, c = leg(m, f"back_{s}", "hips", x, [(5.5, 11), (3.75, 7.5), (7.75, 4.75), (6.5, 1.5)],
                       [("thigh", 2.5, 4), ("shin", 2, 2.5), ("cannon", 1.5, 1.5)])
        px, py, pz = m.bones[t].pivot
        bx(m, t, "ham", (sg * 3.25 - 1.5, py - 3, pz - 2), (sg * 3.25 + 1.5, py + 1, pz + 2.75), "hide", rot=(0, 0, sg * 4))
        bx(m, t, "stifle", (px - 1, py - 4.25, pz - 1.5), (px + 1, py - 2.5, pz + 1), "limb")
        px, py, pz = m.bones[sh].pivot
        bx(m, sh, "muscle", (px - 1.25, py - 2.5, pz - 1), (px + 1.25, py - 0.25, pz + 1.75), "limb")
        px, py, pz = m.bones[c].pivot
        bx(m, c, "hock", (px - 1, py - 0.75, pz - 0.75), (px + 1, py + 0.75, pz + 0.75), "limb")
        bx(m, c, "calcaneus", (px - 0.5, py - 0.25, pz + 0.5), (px + 0.5, py + 1.25, pz + 1.5), "limb")


def tail(m):
    names = m.taper_chain("hips", "tail", (0, 11.5, 8.75), (0, -0.45, 0.9), [2.5, 2.5, 2], 1.5, 0.5,
                          bend=(32, 0, 0), paint="hide")
    last = m.bones[names[-1]].pivot
    px, py, pz = last
    cd(m, names[-1], "tail:tuft_x", (px, py + 0.5, pz - 1), (px, py + 4.5, pz + 1), "tuft_up")
    cd(m, names[-1], "tail:tuft_z", (px - 1, py + 0.5, pz), (px + 1, py + 4.5, pz), "tuft_up")


# ==================================================================== texture (OKLab)

AMBER = lab_of((236, 150, 30))
AMBER_HI = lab_of((255, 210, 106))
PUPIL = lab_of((22, 12, 8))
CATCH = lab_of((255, 246, 222))
MOSS = lab_of((82, 96, 46))


def paint(m):
    m.ramp("cerda", "terra", chroma=0.48, light=-0.09)              # couro e cerdas, quase preto
    m.ramp("couro_claro", "terra", chroma=0.5, light=0.0)
    m.ramp("barro", "pergaminho", chroma=0.74, light=-0.15, warm=0.4)
    m.ramp("barro_umido", "terra", chroma=0.72, light=0.06, warm=0.25)
    m.ramp("barro_vermelho", "terra", chroma=0.95, light=0.07, hue=-8, warm=0.2)
    m.ramp("lodo", "terra", chroma=0.34, light=0.09, hue=20)
    m.ramp("lodo_umido", "terra", chroma=0.3, light=-0.1, hue=18)
    m.ramp("marfim", "pergaminho", chroma=0.6, light=0.01)
    m.ramp("focinho", "terra", chroma=0.62, light=0.04, hue=-18)
    m.ramp("casco", "ferro", chroma=0.4, light=-0.06, warm=0.5)
    fm = m.face_material

    def ao(c, s=0.20, w=0.75):
        return 1.6 * edge_ao(c, s / 1.6, w) + face_shade(c, 0.07, -0.20)

    def bristle(c, base=0.40, length=2.4, axis=2, ramp="cerda"):
        """Cerdas deitadas ao longo do corpo (eixo Z), cada fio com o seu tom."""
        face_axis = {"north": 2, "south": 2, "east": 0, "west": 0, "up": 1, "down": 1}[c["face"]]
        a = axis if face_axis != axis else 1
        s = strands(c, axis=a, freq=1.15, length=length, length_var=0.6, seed=11, hang=a == 1, coords="world")
        v = base + 0.20 * (s["tone"] - 0.5) + 0.14 * s["tip"] - 0.12 * s["gap"] + grain(c, 12, 0.012)
        col = ramp_color(c, ramp, v)
        pale = (s["id"] > 0.975) & (s["tip"] > 0.35)                 # pelos grisalhos soltos
        return mix(col, ramp_color(c, "marfim", 0.45), 0.55 * pale)

    def mud_cover(c, top=1.0, low=1.0):
        """-> (cor, cobertura 0..1) da lama grudada no couro: seca em cima do cupim, úmida nas pernas e na
        barriga; borda recortada, com respingos."""
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        n = fbm3(wx, wy, wz, 0.34, 3, seed=31)
        wet_line = 7.4 + 3.5 * (n - 0.5)
        wet = smoothstep(wet_line + 1.2, wet_line - 1.8, wy) * low
        dry = smoothstep(14.0, 17.5, wy + 5.0 * (fbm3(wx, wy, wz, 0.4, 2, seed=33) - 0.5)) * top
        splash = (cell_rand(wx, wy, wz, 0.75, 34) > 0.975) & (fbm3(wx, wy, wz, 0.25, 2, seed=35) > 0.55)
        wcol = ramp_color(c, VARIANT["wet"], 0.38 + 0.3 * (fbm3(wx, wy, wz, 0.7, 2, seed=36) - 0.5) + grain(c, 37, 0.03)
                          + 0.22 * (cell_rand(wx, wy, wz, 0.5, 38) > 0.94))
        dcol = mud_color(c, 0.46)
        col = mix(wcol, dcol, smoothstep(0.35, 0.65, dry))
        cover = np.clip(np.maximum(wet, dry), 0, 1)
        crust = (fbm3(wx, wy, wz, 0.27, 3, seed=40) > 0.57) & (wy > 8.5) & (wz > 2.0) if top else np.zeros(wy.shape, bool)
        col = np.where(crust[..., None], mud_color(c, 0.36), col)
        cover = np.where(crust, 1.0, cover)
        hard = (cover + 0.9 * (fbm3(wx, wy, wz, 0.55, 2, seed=39) - 0.5)) > 0.55
        return col, np.where(hard | splash | crust, 1.0, 0.0)

    def mud_color(c, base, cracks=True):
        """Barro seco: ilhas irregulares com tom próprio, rachaduras finas e escuras entre elas."""
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        f1, f2, cid = worley3(wx, wy, wz, 0.30, seed=41)
        n = fbm3(wx, wy, wz, 0.45, 3, seed=42)
        v = base + 0.14 * (n - 0.5) + 0.09 * (cid - 0.5) + grain(c, 43, 0.012)
        col = ramp_color(c, VARIANT["mud"], v)
        col = mix(col, ramp_color(c, VARIANT["mud"], v + 0.14), 0.7 * (cell_rand(wx, wy, wz, 0.5, 44) > 0.965))
        if cracks:
            d = seam_distance(c, f2 - f1)
            crack = (d < 0.42) & (noise3(wx, wy, wz, 0.5, 46) > 0.36)             # linhas que nascem e morrem
            col = np.where(crack[..., None], ramp_color(c, VARIANT["mud"], v - 0.22), col)
        if VARIANT["moss"]:
            g = fbm3(wx, wy, wz, 0.3, 3, seed=45)
            col = tint(col, MOSS, 0.75 * smoothstep(0.52, 0.66, g) * smoothstep(11, 15, wy))
        return col

    @fm("hide")
    def _(c):
        col = bristle(c)
        mcol, cov = mud_cover(c)
        col = mix(col, mcol, cov)
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.16))))

    @fm("limb")
    def _(c):
        col = bristle(c, 0.34, 1.8, axis=1)
        mcol, cov = mud_cover(c, top=0)
        col = mix(col, mcol, cov)
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.18))))

    @fm("face")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = bristle(c, 0.56, 1.4, ramp="couro_claro")
        # focinho mais pelado e escuro na ponta; lama seca até a metade, de tanto fuçar
        col = mix(col, ramp_color(c, "cerda", 0.34 + 0.2 * (fbm3(wx, wy, wz, 1.1, 2, seed=51) - 0.5)),
                  smoothstep(-14.5, -17.5, wz))
        low = smoothstep(8.2, 6.4, wy + 2.4 * (fbm3(wx, wy, wz, 0.8, 3, seed=52) - 0.5))
        col = mix(col, mud_color(c, 0.40, cracks=False), np.where(low > 0.5, 0.8, 0.0))
        lip = (c["cube"].name.split(":")[1].startswith("snout")) & (c["face"] in ("east", "west"))
        if lip:                                                       # a linha da boca
            col = np.where((c["fy"] < 0.2)[..., None], ramp_color(c, "cerda", 0.08), col)
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.20, 0.6))))

    @fm("bridge")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = ramp_color(c, "couro_claro", 0.40 + 0.28 * (fbm3(wx, wy, wz, (1.4, 1.4, 0.6), 3, seed=53) - 0.5)
                         + grain(c, 54, 0.03))
        dab = fbm3(wx, wy, wz, 0.55, 3, seed=58) > 0.55
        col = mix(col, mud_color(c, 0.40, cracks=False), np.where(dab & (c["face"] == "up"), 0.8, 0.0))
        col = shade(col, -0.18 * (np.sin(wz * 4.2 + 2 * noise3(wx, wy, wz, 0.8, 55)) > 0.72))
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.18, 0.5))))

    @fm("brow")
    def _(c):
        col = bristle(c, 0.30, 1.6)
        if c["face"] == "up":
            col = mix(col, mud_color(c, 0.40), np.where(fbm3(c["wx"], c["wy"], c["wz"], 0.7, 2, 56) > 0.52, 1.0, 0.0))
        under = smoothstep(0.55, 0.05, c["fy"]) if c["face"] != "up" else 0
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.14, 0.5) - 0.20 * under)))

    @fm("socket")
    def _(c):
        return Paint(rgb=to_rgb(shade(ramp_color(c, "cerda", 0.06 + grain(c, 57, 0.02)), ao(c, 0.1, 0.5))))

    @fm("eye")
    def _(c):
        H, W = c["h"], c["w"]
        col = np.broadcast_to(PUPIL, (H, W, 3)).copy()
        if c["face"] in ("north", "east", "west"):
            col = np.broadcast_to(AMBER, (H, W, 3)).copy()
            fy = c["fy"]
            col = np.where((fy > 0.5)[..., None], AMBER_HI, col)
            if c["face"] == "north":
                fx = np.where(c["wx"] > 0, c["fx"], 1 - c["fx"])      # 0 no lado de dentro
                col = np.where(((fx > 0.3) & (fx < 0.64))[..., None], PUPIL, col)      # fenda escura no meio
                catch = (fx > 0.64) & (fy > 0.5)
                col = np.where(catch[..., None], CATCH, col)
            else:
                front = c["fz"] < 0.5
                col = np.where((~front)[..., None], PUPIL, col)
        return Paint(rgb=to_rgb(col))

    @fm("plate")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        info = c["cube"].crust
        u, v = info["sg"] * (c["X"] - info["ax"]), c["Z"]             # coordenadas da placa inteira
        dist = np.full(u.shape, 99.0)                                 # distância à borda do polígono
        poly = info["poly"]
        for (pu, pz), (qu, qz) in zip(poly, poly[1:] + poly[:1]):
            du, dz = qu - pu, qz - pz
            t = np.clip(((u - pu) * du + (v - pz) * dz) / max(du * du + dz * dz, 1e-9), 0, 1)
            dist = np.minimum(dist, np.hypot(u - pu - t * du, v - pz - t * dz))
        inside = np.zeros(u.shape, bool)
        for (pu, pz), (qu, qz) in zip(poly, poly[1:] + poly[:1]):
            if abs(qu - pu) > 1e-9:
                inside ^= ((pu - u) * (qu - u) < 0) & (pz + (qz - pz) * (u - pu) / (qu - pu) > v)
        dist = np.where(inside, dist, -dist)
        if c["face"] != "up":                                         # a espessura: barro úmido, escuro
            col = ramp_color(c, VARIANT["wet"], 0.30 + 0.16 * (fbm3(wx, wy, wz, 1.0, 2, seed=47) - 0.5)
                             + grain(c, 47, 0.03))
            return Paint(rgb=to_rgb(shade(col, face_shade(c, 0.04, -0.2))))
        broad = fbm3(wx, wy, wz, 0.28, 2, seed=48) - 0.5             # manchas largas, que não viram ruído
        base = 0.58 + 0.10 * info["tone"] + 0.12 * broad + grain(c, 49, 0.008)
        low = max(pu for pu, _ in poly)
        base = base - 0.10 * smoothstep(0.35 * low, low, u)           # escurece descendo a faceta (mais úmido)
        col = ramp_color(c, VARIANT["mud"], base)
        lip = (dist >= 0.14) & (dist < 0.65) & (u < 0.5 * low) & (cell_rand(wx, wy, wz, 0.5, 52) > 0.35)
        col = np.where(lip[..., None], ramp_color(c, VARIANT["mud"], base + 0.10), col)     # quina gasta, falhada
        edge = dist < 0.14                                            # a fresta entre uma placa e a vizinha: um fio
        col = np.where(edge[..., None], ramp_color(c, VARIANT["mud"], base - 0.27 + grain(c, 53, 0.03)), col)
        # poucas rachaduras finas, que entram pela borda e morrem no meio da placa
        f1, f2, cid = worley3(wx, wy, wz, 0.42, seed=41)
        crack = ((seam_distance(c, f2 - f1) < 0.36) & (dist < 1.1 + 0.8 * noise3(wx, wy, wz, 0.7, 46))
                 & (noise3(wx, wy, wz, 0.45, 45) > 0.50))
        col = np.where(crack[..., None], ramp_color(c, VARIANT["mud"], base - 0.24), col)
        pit = cell_rand(wx, wy, wz, 0.5, 50) > 0.975                  # poros e pedrinhas
        col = np.where(pit[..., None], ramp_color(c, VARIANT["mud"], base - 0.15), col)
        if VARIANT["moss"]:
            g = fbm3(wx, wy, wz, 0.32, 3, seed=45)
            col = tint(col, MOSS, 0.85 * smoothstep(0.48, 0.62, g))
        return Paint(rgb=to_rgb(shade(col, face_shade(c, 0.07, -0.12))))

    @fm("clod")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = ramp_color(c, VARIANT["wet"], 0.46 + 0.4 * (fbm3(wx, wy, wz, 0.9, 2, seed=61) - 0.5) + grain(c, 62, 0.05))
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.2, 0.5))))

    @fm("mud_fringe")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = ramp_color(c, VARIANT["wet"], 0.40 + 0.3 * (fbm3(wx, wy, wz, 0.9, 2, seed=63) - 0.5) + grain(c, 64, 0.04))
        drip = cell_rand(wx * 0, wy * 0, wz, 0.5, 65)
        alpha = (c["fy"] > 0.25 + 0.75 * drip).astype(float)
        return Paint(rgb=to_rgb(col), alpha=alpha)

    def hair_card(c, up, base, tips, seed, tip_mud=0.0):
        """Carta de cerdas: fios separados, cada um com o seu comprimento; a raiz fica cheia."""
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        along = wz if c["w"] > 1 else wx
        if c["cube"].size[0] == 0:
            along = wz
        elif c["cube"].size[2] == 0:
            along = wx
        t = c["fy"] if up else 1 - c["fy"]                             # 0 na raiz, 1 na ponta
        lean = t * 0.9                                                 # os fios deitam para trás
        u = along - lean
        col_id = cell_rand(u, u * 0, u * 0, 0.5, seed)
        base_v = base
        reach = 0.55 + 0.45 * cell_rand(u, u * 0, u * 0, 0.5, seed + 1)
        keep = (t <= reach) & ((t < 0.62) | (col_id > 0.12))
        col = ramp_color(c, "cerda", base_v + 0.28 * (col_id - 0.5) + tips * t + grain(c, seed + 2, 0.03))
        col = mix(col, ramp_color(c, "marfim", 0.40), np.where((t > reach - 0.16) & (col_id > 0.7), 0.5, 0.0))
        if tip_mud:
            col = mix(col, mud_color(c, 0.40, cracks=False), np.where((col_id < 0.38) & (t < 0.4), tip_mud, 0.0))
        return Paint(rgb=to_rgb(col), alpha=keep.astype(float))

    @fm("mane")
    def _(c):
        return hair_card(c, True, 0.30, 0.40, 71, 0.6)

    @fm("tuft")
    def _(c):
        return hair_card(c, False, 0.38, 0.22, 74)

    @fm("tuft_up")
    def _(c):
        return hair_card(c, True, 0.34, 0.20, 77)

    @fm("ear")
    def _(c):
        return Paint(rgb=to_rgb(shade(bristle(c, 0.38, 1.2, axis=1), ao(c, 0.16, 0.5))))

    @fm("ear_in")
    def _(c):
        col = ramp_color(c, "focinho", 0.40 + 0.25 * c["fy"] + grain(c, 81, 0.04))
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.2, 0.5))))

    @fm("disc")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = ramp_color(c, "focinho", 0.46 + 0.22 * (fbm3(wx, wy, wz, 1.3, 2, seed=83) - 0.5) + grain(c, 84, 0.04))
        if c["face"] == "north":
            col = shade(col, 0.10 * (c["edge"] == 0))                  # borda do disco pega luz
        elif c["face"] != "up":
            col = mix(col, ramp_color(c, "cerda", 0.34), 0.45)
        else:
            col = mix(col, ramp_color(c, "cerda", 0.40), 0.3)
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.14, 0.5))))

    @fm("nostril")
    def _(c):
        return Paint(rgb=to_rgb(ramp_color(c, "cerda", 0.02 + grain(c, 85, 0.02))))

    @fm("mouth")
    def _(c):
        col = ramp_color(c, "focinho", 0.12 + grain(c, 86, 0.04))
        return Paint(rgb=to_rgb(col))

    @fm("tusk")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        # escurece e amarela perto da raiz (|x| pequeno e baixo), clareia até a ponta
        tipness = smoothstep(2.0, 5.2, np.abs(wx) + 0.45 * (wy - 4.0))
        v = 0.34 + 0.55 * tipness + 0.12 * (noise3(wx, wy, wz, (1.8, 0.5, 1.8), 87) - 0.5) + grain(c, 88, 0.02)
        col = ramp_color(c, "marfim", v)
        col = shade(col, -0.10 * (noise3(wx, wy, wz, (3.0, 0.8, 3.0), 89) > 0.7))
        return Paint(rgb=to_rgb(shade(col, 0.6 * ao(c, 0.14, 0.4))))

    @fm("hoof")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = ramp_color(c, "casco", 0.30 + 0.2 * c["fy"] + 0.14 * (noise3(wx, wy, wz, (2.5, 0.7, 2.5), 91) - 0.5))
        col = mix(col, ramp_color(c, VARIANT["wet"], 0.4), np.where((c["fy"] > 0.6) &
                  (cell_rand(wx, wy, wz, 0.5, 92) > 0.5), 0.7, 0.0))
        return Paint(rgb=to_rgb(shade(col, ao(c, 0.16, 0.4))))


# ==================================================================== tempos (a animação e o JSON usam os mesmos)

TICKS = lambda sec: int(round(sec * 20))
LAG = 2                                          # a transição do controlador atrasa a animação na tela
AT = lambda sec: TICKS(sec) + LAG

# investida: raspa duas vezes, bufa, dispara, freia
SCRAPES = (0.25, 0.55)                           # instante em que o casco arrasta a terra
SNORT = 0.80
CHARGE_GO, CHARGE_STOP, CHARGE_LEN = 1.00, 1.50, 2.40
CHARGE_HITS = (1.00, 1.10, 1.20, 1.30, 1.40)     # um acerto só: dentro da janela de invulnerabilidade
CHARGE_PUSH = 0.27                               # empurrão por tick (~6 blocos de corrida)
# presada
GORE_DOWN, GORE_HIT, GORE_LEN = 0.34, 0.45, 0.90
HURT_LEN = 0.50

WALK = dict(L=0.65, stride=14.0, lift=2.2, stance=0.62)
RUN = dict(L=0.42, stride=25.0, lift=3.2, stance=0.36)

LEGS = ("front_r", "front_l", "back_r", "back_l")
MANE = ("mane_head", "mane_neck", "mane_hump", "mane_back")


def leg_spec(m, leg):
    kind, s = leg.split("_")
    bones = ("upper", "fore", "cannon", "hoof") if kind == "front" else ("thigh", "shin", "cannon", "hoof")
    chain = [f"{leg}_{b}" for b in bones]
    px, py, pz = m.bones[chain[-1]].pivot
    return dict(chain=chain, end=(px, py - 1.5, pz - 0.75))


def plant(a, m, paths=None):
    """Cascos presos ao chão (ou seguindo `paths[perna](t) -> (deslocamento, inclinação)`)."""
    specs = []
    for leg in LEGS:
        sp = leg_spec(m, leg)
        sp["target"] = (paths or {}).get(leg) or (lambda t: (np.zeros(3), 0.0))
        specs.append(sp)
    leg_ik(a, specs)


def keyed(frames):
    """Trilha de (deslocamento, inclinação) por chaves {t: (x, y, z, pitch)}, com suavização."""
    ts = sorted(frames)
    vals = np.array([frames[t] for t in ts], float)

    def fn(t):
        if t <= ts[0]:
            v = vals[0]
        elif t >= ts[-1]:
            v = vals[-1]
        else:
            i = max(j for j in range(len(ts)) if ts[j] <= t)
            u = (t - ts[i]) / (ts[i + 1] - ts[i])
            u = u * u * (3 - 2 * u)
            v = vals[i] + (vals[i + 1] - vals[i]) * u
        return v[:3].copy(), float(v[3])
    return fn


def dangly(a, driver, gain=1.0):
    """Rabo, orelhas e torrões com atraso e mola."""
    follow_through(a, ["tail_1", "tail_2", "tail_3"], driver, stiffness=70, damping=7, gain=1.4 * gain,
                   lag=0.05, axis=(1, 1, 0))
    follow_through(a, ["ear_r"], driver, stiffness=140, damping=9, gain=0.9 * gain, axis=(1, 0, 1))
    follow_through(a, ["ear_l"], driver, stiffness=130, damping=9, gain=0.9 * gain, axis=(1, 0, 1))
    follow_through(a, ["clumps"], driver, stiffness=110, damping=6, gain=0.6 * gain, axis=(1, 0, 0))


def shake_mud(a, start, end, amp=1.0, freq=11.0):
    """A casca e os torrões chacoalham (aviso, freada, dor)."""
    env = lambda t: math.sin(math.pi * min(1.0, max(0.0, (t - start) / (end - start))))
    for i, b in enumerate(("plates_top", "plates_r", "plates_l")):
        a.add(b, "rot", lambda t, i=i: (0, 0, 2.6 * amp * env(t) * math.sin(TAU * freq * (t - start) + 2.1 * i)))
        a.add(b, "pos", lambda t, i=i: (0, 0.22 * amp * env(t) * abs(math.sin(TAU * freq * 0.5 * t + i)), 0))
    a.add("clumps", "rot", lambda t: (7 * amp * env(t) * math.sin(TAU * freq * 0.7 * (t - start)), 0, 0))


# ==================================================================== animações

def idle(m):
    L = 4.0
    a = m.anim("idle", L, loop=True)
    br = lambda t: math.sin(TAU * 2 * t / L)
    a.add("chest", "scale", lambda t: (0.022 * br(t), 0.016 * br(t), 0))
    a.add("hips", "pos", lambda t: (0, -0.25 - 0.2 * br(t), 0))
    # fuça o chão: abaixa, empurra o focinho para os lados, levanta devagar
    a.keys("neck", "rot", {0: (0, 0, 0), 0.9: ((0, 0, 0), "inout"), 1.5: ((-5, 0, 0), "inout"),
                           2.7: ((-5, 0, 0), "inout"), 3.3: ((2.5, 0, 0), "inout"), 4.0: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.9: ((0, 0, 0), "inout"), 1.5: ((-2, 6, 0), "inout"),
                           1.9: ((-2.5, -7, 0), "inout"), 2.3: ((-2, 7, 0), "inout"), 2.7: ((-1.5, -3, 0), "inout"),
                           3.3: ((3, 0, 0), "inout"), 4.0: ((0, 0, 0), "inout")})
    sniff = lambda t: math.sin(TAU * 7 * t) * (1.5 <= t <= 2.7) * math.sin(math.pi * min(1, max(0, (t - 1.5) / 1.2)))
    a.add("snout_disc", "rot", lambda t: (6 * sniff(t), 3 * sniff(t), 0))
    a.add("jaw", "rot", lambda t: (-3 * abs(math.sin(TAU * 2.5 * t)) * (1.6 <= t <= 2.6), 0, 0))
    flick = lambda t, at: math.sin(math.pi * (t - at) / 0.22) if at <= t <= at + 0.22 else 0.0
    a.add("ear_r", "rot", lambda t: (0, 0, -22 * flick(t, 0.55) - 16 * flick(t, 0.83)))
    a.add("ear_l", "rot", lambda t: (0, 0, 22 * flick(t, 3.05)))
    a.add("tail_1", "rot", lambda t: (0, 14 * math.sin(TAU * 3 * t / L) * (0.5 + 0.5 * br(t)), 0))
    a.add("tail_2", "rot", lambda t: (0, 18 * math.sin(TAU * 3 * t / L - 0.9), 0))
    a.add("tail_3", "rot", lambda t: (0, 22 * math.sin(TAU * 3 * t / L - 1.8), 0))
    plant(a, m)


def walk(m):
    """Passo pesado de quatro tempos: o peso cai em cada pata, o cupim rola de um lado para o outro."""
    L = WALK["L"]
    a = m.anim("walk", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    a.add("hips", "pos", lambda t: (0.35 * w(t), -1.2 + 0.35 * w(t, 2, 0.6), 0))
    a.add("hips", "rot", lambda t: (0.8 * w(t, 2, 1.4), 2.0 * w(t, 1, 0.8), 2.2 * w(t)))
    a.add("chest", "rot", lambda t: (1.2 * w(t, 2, -0.3), -3.0 * w(t, 1, 0.8), -3.4 * w(t, 1, 0.4)))
    a.add("neck", "rot", lambda t: (-1.5 + 2.2 * w(t, 2, 1.9), 2.0 * w(t, 1, 0.8), 0))
    a.add("head", "rot", lambda t: (1.2 * w(t, 2, 0.9), 1.5 * w(t, 1, 0.2), 1.5 * w(t, 1, 0.4)))
    a.add("tail_1", "rot", lambda t: (0, 10 * w(t), 0))
    for i, b in enumerate(MANE):
        a.add(b, "rot", lambda t, i=i: (1.5 * w(t, 2, -0.5 * i), 0, 0))
    dangly(a, lambda t: np.array((-3 * w(t, 2, 0.6), -4 * w(t), -3 * w(t))))
    legs = [dict(leg_spec(m, leg), phase=ph) for leg, ph in
            (("back_l", 0.0), ("front_l", 0.75), ("back_r", 0.5), ("front_r", 0.25))]
    step_cycle(a, legs, stride=WALK["stride"], lift=WALK["lift"], stance=WALK["stance"], toe_pitch=-14)


def run(m):
    """Trote curto e socado: diagonais juntas, o cupim sobe e desce, a cabeça baixa como aríete."""
    L = RUN["L"]
    a = m.anim("run", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    a.add("hips", "pos", lambda t: (0, -1.4 + 0.9 * w(t, 2, -1.2), 0))
    a.add("hips", "rot", lambda t: (2.5 * w(t, 2, 0.3), 3 * w(t), 1.5 * w(t)))
    a.add("chest", "rot", lambda t: (-3 + 3.5 * w(t, 2, -0.8), -4 * w(t), 0))
    a.add("neck", "rot", lambda t: (1.0 - 2.5 * w(t, 2, -0.6), 2 * w(t), 0))
    a.add("head", "rot", lambda t: (2.0 - 2.0 * w(t, 2, -0.2), 0, 0))
    a.add("jaw", "rot", lambda t: (-5 - 4 * w(t, 2, -1.6), 0, 0))
    a.add(["ear_r", "ear_l"], "rot", lambda t: (16, 0, 0))
    a.add("tail_1", "rot", lambda t: (-30, 8 * w(t), 0))               # rabo em pé, como javali correndo
    a.add("tail_2", "rot", lambda t: (-18, 0, 0))
    for i, b in enumerate(MANE):
        a.add(b, "rot", lambda t, i=i: (3 * w(t, 2, -0.7 * i - 1.0), 0, 0))
    dangly(a, lambda t: np.array((-6 * w(t, 2, -0.2), -4 * w(t), -2 * w(t))), 0.8)
    legs = [dict(leg_spec(m, leg), phase=ph) for leg, ph in
            (("back_l", 0.0), ("front_r", 0.04), ("back_r", 0.5), ("front_l", 0.54))]
    step_cycle(a, legs, stride=RUN["stride"], lift=RUN["lift"], stance=RUN["stance"], toe_pitch=-22)


def charge(m):
    GO, STOP, L = CHARGE_GO, CHARGE_STOP, CHARGE_LEN
    a = m.anim("charge", L)
    s1, s2 = SCRAPES
    # corpo: apoia nas outras três para raspar, junta o peso atrás, estica na corrida, senta na freada
    a.keys("hips", "pos", {0: (0, 0, 0), 0.16: ((-0.6, -0.4, 0.4), "inout"), s2 + 0.08: ((-0.6, -0.6, 0.6), "inout"),
                           SNORT: ((0, -1.3, 1.6), "inout"), GO - 0.06: ((0, -2.0, 2.4), "inout"),
                           GO + 0.07: ((0, -0.8, -1.6), "snap"), STOP: ((0, -1.0, -1.2), "linear"),
                           STOP + 0.18: ((0, -2.4, 1.4), "out"), 2.00: ((0, -1.4, 0.8), "inout"),
                           L: ((0, 0, 0), "inout")})
    a.keys("hips", "rot", {0: (0, 0, 0), SNORT: ((1.5, 0, 0), "inout"), GO - 0.06: ((4, 0, 0), "inout"),
                           GO + 0.07: ((-3, 0, 0), "snap"), STOP: ((-3, 0, 0), "linear"),
                           STOP + 0.18: ((8, 15, 3), "out"), 2.00: ((3, 7, 1), "inout"), L: ((0, 0, 0), "inout")})
    def paw(t):                                  # +1 com a pata no alto, -1 no fim do arrasto
        for at in SCRAPES:
            if at - 0.18 <= t <= at + 0.20:
                return math.sin(TAU * (t - (at - 0.18)) / 0.38)
        return 0.0
    a.add("chest", "rot", lambda t: (2.2 * paw(t), 2.5 * paw(t), 3.5 * paw(t)))
    a.add("neck", "rot", lambda t: (1.8 * paw(t), 0, 0))
    a.add("tail_1", "rot", lambda t: (0, 16 * paw(t), 0))
    gal = lambda t: math.sin(TAU * (t - GO) / 0.25) if GO <= t <= STOP else 0.0
    a.add("hips", "pos", lambda t: (0, 0.35 + 0.8 * gal(t) if CHARGE_GO < t < CHARGE_STOP else 0, 0))
    a.add("hips", "rot", lambda t: (3.5 * gal(t + 0.05), 0, 0))
    a.add("chest", "rot", lambda t: (-4.0 * gal(t), 0, 0))
    # cabeça: baixa já na primeira raspada, bufo com um tranco, aríete na corrida, sacode ao parar
    a.keys("neck", "rot", {0: (0, 0, 0), 0.18: ((-3, 0, 0), "inout"), SNORT - 0.08: ((-2, 0, 0), "inout"),
                           SNORT + 0.04: ((4, 0, 0), "snap"), GO - 0.06: ((-5, 0, 0), "inout"),
                           GO + 0.1: ((2, 0, 0), "inout"), STOP: ((3, 0, 0), "linear"),
                           STOP + 0.2: ((9, -10, 0), "out"), 2.30: ((0, 0, 0), "inout"), L: (0, 0, 0)})
    a.keys("head", "rot", {0: (0, 0, 0), 0.18: ((-2, 0, 0), "inout"), SNORT - 0.08: ((-1, 0, 0), "inout"),
                           SNORT + 0.04: ((9, 0, 0), "snap"), GO - 0.06: ((-3, 0, 0), "inout"),
                           GO + 0.1: ((7, 0, 0), "inout"), STOP: ((8, 0, 0), "linear"),
                           STOP + 0.2: ((8, -8, 0), "out"), 2.30: ((0, 0, 0), "inout"), L: (0, 0, 0)})
    wag = lambda t: math.sin(TAU * 6.5 * (t - 1.85)) * math.sin(math.pi * (t - 1.85) / 0.45) if 1.85 <= t <= 2.30 else 0.0
    a.add("head", "rot", lambda t: (0, 8 * wag(t), 17 * wag(t)))
    # olhando o alvo enquanto raspa
    a.add("head", "rot", lambda t: (0, 3.5 * math.sin(TAU * t / 0.62) * (t < SNORT), 0))
    a.keys("jaw", "rot", {0: (0, 0, 0), SNORT - 0.05: ((0, 0, 0), "inout"), SNORT + 0.05: ((-16, 0, 0), "snap"),
                          GO - 0.05: ((-3, 0, 0), "inout"), GO + 0.08: ((-20, 0, 0), "snap"),
                          STOP: ((-18, 0, 0), "linear"), 1.8: ((-4, 0, 0), "inout"), L: (0, 0, 0)})
    a.keys("snout_disc", "scale", {0: (1, 1, 1), SNORT - 0.06: ((1, 1, 1), "inout"),
                                   SNORT + 0.05: ((1.16, 1.14, 1), "snap"), GO: ((1, 1, 1), "inout"), L: (1, 1, 1)})
    for sg, b in ((1, "ear_r"), (-1, "ear_l")):
        a.keys(b, "rot", {0: (0, 0, 0), 0.16: ((26, 0, -sg * 8), "snap"), STOP: ((30, 0, -sg * 8), "linear"),
                          2.20: ((0, 0, 0), "inout"), L: (0, 0, 0)})
    # a crina eriça no aviso
    for i, b in enumerate(MANE):
        a.keys(b, "scale", {0: (1, 1, 1), 0.12 + 0.04 * i: ((1, 1, 1), "inout"),
                            0.45 + 0.05 * i: ((1.25, 1.55, 1.05), "overshoot"), STOP: ((1.2, 1.4, 1), "linear"),
                            2.30: ((1, 1, 1), "inout"), L: (1, 1, 1)})
    a.keys("tail_1", "rot", {0: (0, 0, 0), 0.3: ((-10, 0, 0), "inout"), SNORT: ((-42, 0, 0), "overshoot"),
                             STOP: ((-42, 0, 0), "linear"), 2.2: ((0, 0, 0), "inout"), L: (0, 0, 0)})
    a.keys("tail_2", "rot", {0: (0, 0, 0), SNORT: ((-22, 0, 0), "inout"), STOP: ((-22, 0, 0), "linear"),
                             2.25: ((0, 0, 0), "inout"), L: (0, 0, 0)})
    shake_mud(a, SNORT - 0.05, GO, 0.8)
    shake_mud(a, 1.88, 2.34, 1.5, 9.0)

    # patas: a direita da frente raspa; as quatro galopam; depois travam abertas e deslizam
    scrape = {0: (0, 0, 0, 0), 0.06: (0, 0, 0, 0)}
    for at in SCRAPES:
        scrape.update({at - 0.10: (0.8, 4.6, -3.2, 28), at: (0.6, 0.15, -3.0, 0),
                       at + 0.11: (0.6, 0.15, 3.6, -8), at + 0.17: (0.5, 2.8, 3.0, -45)})
    scrape.update({SNORT: (0, 0, -0.6, 0), GO: (0, 0, -0.6, 0)})
    brace = {"front_r": (0.4, 0.25, -2.6, 0), "front_l": (-0.4, 0.15, -2.2, 0),
             "back_r": (0.6, 0, -3.6, 0), "back_l": (-0.2, 0, -2.6, 0)}
    before = {"front_r": keyed(scrape),
              "front_l": keyed({0: (0, 0, 0, 0), GO: (0, 0, 0, 0)}),
              "back_r": keyed({0: (0, 0, 0, 0), GO: (0, 0, 0, 0)}),
              "back_l": keyed({0: (0, 0, 0, 0), GO: (0, 0, 0, 0)})}
    after = {leg: keyed({STOP: (0, 1.0, brace[leg][2] * 0.6, -10), STOP + 0.1: brace[leg],
                         1.95: brace[leg], 2.15: (brace[leg][0] * 0.5, 1.2, brace[leg][2] * 0.4, -12),
                         2.32: (0, 0, 0, 0), L: (0, 0, 0, 0)}) for leg in LEGS}
    phases = {"back_l": 0.0, "back_r": 0.12, "front_r": 0.5, "front_l": 0.62}      # galope: trás juntas, frente juntas
    run_ = {leg: step_path(0.25, phases[leg], 20.0, 3.8, 0.36, -24, 0.0) for leg in LEGS}

    def path(leg):
        def fn(t):
            if t < GO - 0.001:
                return before[leg](t)
            if t >= STOP:
                return after[leg](t)
            off, pitch = run_[leg](t - GO)
            env = min(1.0, (t - GO) / 0.08, (STOP - t) / 0.06 + 0.35)
            o0, p0 = before[leg](GO)
            return o0 + (off - o0) * env, p0 + (pitch - p0) * env
        return fn

    dangly(a, lambda t: np.array((-12 * gal(t - 0.05), -10 * wag(t), -8 * wag(t))), 0.7)
    plant(a, m, {leg: path(leg) for leg in LEGS})
    for t in (*SCRAPES, SNORT, GO, STOP):
        a.cuts.add(t)


def gore(m):
    H, L = GORE_HIT, GORE_LEN
    a = m.anim("gore", L)
    down = GORE_DOWN
    a.keys("hips", "pos", {0: (0, 0, 0), down: ((-0.6, -1.25, 1.8), "inout"), H: ((0.5, -0.3, -2.8), "snap"),
                           H + 0.12: ((0.6, 0.2, -3.0), "out"), L: ((0, 0, 0), "inout")})
    a.keys("hips", "rot", {0: (0, 0, 0), down: ((-2, -8, -3), "inout"), H: ((8, 7, 3), "snap"),
                           H + 0.12: ((10, 9, 3), "out"), L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0: (0, 0, 0), down: ((-2.5, -7, 3), "inout"), H: ((6, 9, -6), "snap"),
                            H + 0.12: ((6, 10, -7), "out"), L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0: (0, 0, 0), down: ((-1, -16, 0), "inout"), H: ((13, 14, 0), "snap"),
                           H + 0.12: ((15, 18, 0), "out"), 0.74: ((-2, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), down: ((0, -14, 15), "inout"), H: ((18, 16, -24), "snap"),
                           H + 0.12: ((20, 18, -28), "out"), 0.74: ((-2, 0, 4), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), down: ((-8, 0, 0), "inout"), H: ((-22, 0, 0), "snap"),
                          L: ((0, 0, 0), "inout")})
    for sg, b in ((1, "ear_r"), (-1, "ear_l")):
        a.keys(b, "rot", {0: (0, 0, 0), 0.14: ((28, 0, -sg * 8), "snap"), 0.66: ((22, 0, -sg * 6), "inout"),
                          L: (0, 0, 0)})
    for b in MANE:
        a.keys(b, "scale", {0: (1, 1, 1), down: ((1.15, 1.35, 1), "inout"), 0.7: ((1.1, 1.2, 1), "inout"),
                            L: (1, 1, 1)})
    shake_mud(a, H - 0.03, 0.82, 1.1, 9.0)
    dangly(a, lambda t: np.array((12.0 * (down < t < H + 0.1), 0, 0)), 0.8)
    lift = lambda off: keyed({0: (0, 0, 0, 0), down: (0, 0, 0, 0), H: off, H + 0.14: off,
                              0.74: (0, 0, 0, 0), L: (0, 0, 0, 0)})
    plant(a, m, {"front_r": lift((0.5, 1.8, -3.4, -18)), "front_l": lift((-0.2, 0.25, -1.6, 0)),
                 "back_r": keyed({0: (0, 0, 0, 0), L: (0, 0, 0, 0)}),
                 "back_l": keyed({0: (0, 0, 0, 0), L: (0, 0, 0, 0)})})
    for t in (down, H):
        a.cuts.add(t)


def hurt(m):
    L = HURT_LEN
    a = m.anim("hurt", L)
    k = lambda v: {0: (0, 0, 0), 0.08: (v, "hit"), 0.24: (tuple(x * 0.5 for x in v), "inout"), L: ((0, 0, 0), "inout")}
    a.keys("hips", "pos", k((0.8, -0.38, 1.2)))
    a.keys("hips", "rot", k((2, -6, -2.8)))
    a.keys("chest", "rot", k((-2, -4, -6)))
    a.keys("neck", "rot", k((9, 12, 0)))
    a.keys("head", "rot", k((12, 10, 14)))
    a.keys("jaw", "rot", k((-22, 0, 0)))
    a.keys("tail_1", "rot", k((-30, 24, 0)))
    for sg, b in ((1, "ear_r"), (-1, "ear_l")):
        a.keys(b, "rot", k((30, 0, -sg * 14)))
    shake_mud(a, 0.03, 0.46, 1.4, 12.0)
    dangly(a, lambda t: np.array((10.0 * (t < 0.12), 12.0 * (t < 0.12), 0)), 0.7)
    plant(a, m)


def animate(m):
    for fn in (idle, walk, run, charge, gore, hurt):
        fn(m)


# ==================================================================== comportamento

def mob_json(ident, name):
    # sons próprios (forja de som, receita `mud_boar`): o volume acima de 1 só aumenta o alcance
    own = lambda name, volume=1.0, jitter=0.04: {"sound": f"oldstories:fx.mob_mud_boar_{name}", "volume": volume,
                                                 "pitch": 1.0, "pitch_jitter": jitter}
    mud = {"type": "minecraft:block", "block_state": "minecraft:mud"}
    dirt = {"type": "minecraft:block", "block_state": "minecraft:coarse_dirt"}

    def burst(tick, particle, count, offset, spread, speed=0.0, anchor="mob"):
        return {"tick": tick, "particle": particle, "count": count, "anchor": anchor, "offset": offset,
                "spread": spread, "speed": speed}

    effects = []
    for at in SCRAPES:                       # terra voando para trás a cada raspada, no casco direito da frente
        effects.append(burst(AT(at + 0.03), dirt, 18, [0.3, 0.1, 0.5], [0.15, 0.05, 0.2], 0.12))
        effects.append(burst(AT(at + 0.10), mud, 10, [0.3, 0.15, 0.1], [0.2, 0.08, 0.2], 0.1))
    effects.append(burst(AT(SNORT), {"type": "minecraft:poof"}, 7, [0.0, 0.3, 1.25], [0.14, 0.04, 0.08], 0.03))
    for t in range(AT(CHARGE_GO), AT(CHARGE_STOP) + 1, 2):    # rastro de lama na corrida
        effects.append(burst(t, mud, 9, [0.0, 0.1, -0.5], [0.3, 0.05, 0.25], 0.08))
    for t in (AT(CHARGE_STOP) + 1, AT(CHARGE_STOP) + 4, AT(CHARGE_STOP) + 7):   # a derrapada
        effects.append(burst(t, dirt, 16, [0.0, 0.1, 0.4], [0.45, 0.05, 0.35], 0.1))

    charge_hit = {"damage": 1.43, "reach": 0.4, "arc": 80, "once": True, "knockback": 1.3, "lift": 0.28,
                  "sound": own("charge_hit", 1.0),
                  "particles": [{"particle": mud, "count": 24, "anchor": "target", "offset": [0, 0.6, 0],
                                 "spread": [0.3, 0.3, 0.3], "speed": 0.15}]}
    lunges = [{"tick": t, "forward": CHARGE_PUSH} for t in range(AT(CHARGE_GO), AT(CHARGE_STOP) + 1)]
    return {
        "name": name, "level": 2, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "medium", "health": 60, "damage": 7, "defense": 2, "speed": 0.27, "follow_range": 10, "xp": 24,
        "drops": [{"item": "minecraft:porkchop", "chance": 0.8, "min": 1, "max": 2},
                  {"item": "minecraft:leather", "chance": 0.4, "min": 1, "max": 1}],
        # sons próprios (bloco "sounds", ver mob/MobSounds.java): porco em tom grave no parado, hoglin na dor e na morte
        "sounds": {"ambient": own("ambient", 0.7, 0.06), "ambient_interval_ticks": 200,
                   "hurt": own("hurt", 0.9), "death": own("death", 0.9, 0.03)},
        "model": {
            "geo": f"oldstories:{ident}", "width": 1.0, "height": 1.1, "hurt_ticks": TICKS(HURT_LEN),
            "texture_variants": [f"oldstories:textures/entity/{ident}_{v}.png" for v in ("red", "dark")],
            "attacks": [
                {"anim": "charge", "weight": 5, "min_range": 3.0, "max_range": 7.0, "length_ticks": AT(CHARGE_LEN),
                 "cooldown_ticks": 16, "turn_speed": 9, "recharge_ticks": 120,
                 "sound": own("charge", 1.1, 0.02),
                 "effects": effects, "lunges": lunges,
                 "hits": [dict(charge_hit, tick=t) for t in range(AT(CHARGE_GO), AT(CHARGE_STOP) + 3)]},
                {"anim": "gore", "weight": 2, "min_range": 0.0, "max_range": 1.0, "length_ticks": AT(GORE_LEN),
                 "cooldown_ticks": 18, "turn_speed": 22,
                 "sound": own("gore_warn", 1.0, 0.03),
                 "effects": [burst(AT(GORE_DOWN - 0.1), {"type": "minecraft:poof"}, 4, [0.0, 0.3, 1.1],
                                   [0.12, 0.04, 0.06], 0.02)],
                 "hits": [{"tick": AT(GORE_HIT), "damage": 1.0, "reach": 0.4, "arc": 100, "knockback": 0.3,
                           "lift": 0.45, "sound": own("gore_hit", 0.9),
                           "particles": [{"particle": {"type": "minecraft:sweep_attack"}, "count": 1,
                                          "anchor": "mob", "offset": [0, 0.8, 1.2]}]}]},
            ],
        },
        "movement": {"stroll": 0.8, "chase": 1.15, "return_home": 1.2},
        "spacing": {"after": ["gore"], "chance": 1.0, "distance": 4.2, "min_ticks": 20, "max_ticks": 50, "speed": 1.25, "next": "charge", "needs_next": True},
    }
