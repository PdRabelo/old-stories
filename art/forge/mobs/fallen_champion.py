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

from forge.mobs import fallen_macula as MAC
from forge.mobs import fallen_shade as FS
from forge.mobs import fallen_swords as SW
from forge.sound.trilha import obra as TRILHA

from forge.core import (Model, Paint, edge_ao, face_shade, grain, smoothstep, cell_rand, worley3,
                        ramp_color, mix, shade, lab_of, to_rgb)

MOB_NAME = "Campeão Caído"
# Variante da Mácula (R1 da reforma, fallen_macula.py): "A" ferida à esquerda, "B" coração rachado, "C" espinha e
# coroa. O usuário escolhe pela folha de variantes; até lá, A.
CORRUPTION = "A"
# Espadas (fallen_swords.py): "A" Coroa do Torneio, "B" Flamberge. O usuário escolhe pela folha das espadas.
SWORD = "A"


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
    # cano meio px mais fino que a coxa de cada lado: com a mesma largura, as laterais dos dois ficavam sempre no
    # mesmo plano (o joelho só gira em x) e piscavam com o joelho dobrado
    both(B, "shin_r", "shin", (0.25, 1, -1.75), (3.75, 6, 1.75), "boot")
    both(B, "foot_r", "foot", (0.5, 0, -2.5), (4.5, 1, 2), "sole")   # meio px para fora: fresta entre os pés (z-fight no repouso)

    armor(m, B)
    sword(m, B)
    scabbard(m, B)
    cape(m, B)
    FS.shadow(m, B)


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
    both(B, "shin_r", "knee", (0.5, 5.0, -2.75), (3.5, 7.0, -1.75), "plate")
    both(B, "foot_r", "toe", (0.75, 0, -3.5), (4.25, 1.5, -2.5), "sole")   # encosta no pé, sem dividir plano (z-fight)


SWORD_X = 6.0


def sword(m, B):
    """A espada do campeão de torneio (variantes em fallen_swords.py; SWORD escolhe), com a fita da filha. O pivô (a
    mão) e o pomo (onde as duas mãos pousam no perch) ficam onde estavam: as animações não mudam."""
    SW.champion_sword(m, B, SWORD_X, SWORD)
    # a fita solta do fim (ver o bloco END): um gomo por osso, parados dentro do peito
    m.bone("fita", "root", (0, 0, 0))
    for i in range(FITA_N):
        m.bone(f"fita_{i}", "fita", (0, 20.0, 0.25 * (i - FITA_N // 2)))
        m.card(f"fita_{i}", f"fita_{i}:tira", (-FITA_W / 2, 20.0 - FITA_SEG / 2, 0.25 * (i - FITA_N // 2)),
               (FITA_W / 2, 20.0 + FITA_SEG / 2, 0.25 * (i - FITA_N // 2)), "ribbon_strip")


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
# Kit próprio (R1 da reforma): art/forge/mobs/fallen_shade.py (o campeão na fase 2 e a champion_shade na 3).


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
    m.ramp("fita", "veu", chroma=0.95, light=0.02, hue=42)         # azul de verdade: a última fala dele é sobre ela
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
        col = rc(c, "lamina", 0.66 - 0.16 * mid + grain(c, 17, 0.01))
        # a Mácula escurece a lâmina a partir da guarda (y 9 no layout da espada; a ponta em -6)
        reach = {1: 0.0, 2: 0.35, 3: 0.75}[STATE["stage"]]
        if reach > 0:
            # altura no layout da espada (antes da rotação do osso): da guarda (9) à ponta (-6)
            ly = c["cube"].frm[1] + c["fy"] * c["cube"].size[1]
            u = (9.0 - ly) / 15.0
            edge = reach + 0.08 * (cell_rand(0 * ly, np.floor(ly * 2), 0 * ly, 1.0, seed=74) - 0.5)
            dark = u < edge
            col = np.where(dark[..., None], mix(col, rc(c, "sombra_funda", 0.12), 0.85), col)
        return out(col, c, extra=0.05)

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

    @m.face_material("ribbon_strip")
    def _(c):
        # cetim: a beira escura, o fio claro no meio, e os gomos alternam um tom para a dobra aparecer; as pontas têm o
        # corte em V. Acende sozinha: é a única coisa azul da luta e o salão está quase apagado
        i = int(c["cube"].bone.rsplit("_", 1)[1])
        a = np.ones((c["h"], c["w"]))
        if i in (0, FITA_N - 1):
            ponta = c["fy"] < 0.4 if i else c["fy"] > 0.6
            a = np.where(ponta, (np.abs(c["fx"] - 0.5) > 0.2).astype(float), 1.0)
        u = np.abs(c["fx"] - 0.5)
        dobra = 0.0 if i % 2 else -0.07
        cor = np.where((u > 0.34)[..., None], np.array([62.0, 104.0, 178.0]),
                       np.where((u < 0.17)[..., None], np.array([150.0, 194.0, 246.0]), np.array([98.0, 150.0, 222.0])))
        return Paint(rgb=np.clip(cor * (1 + dobra), 0, 255).astype(np.uint8), alpha=a, glow=a > 0)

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
            # barra em tiras de 1 px de comprimentos desiguais (sem chuvisco); com a Mácula ela queima e sobe
            burn = {1: 0.0, 2: 2.0, 3: 4.5}[STATE["stage"]]
            cut = 4.5 + burn + np.floor(4 * cell_rand(q["wx"], 0 * q["wy"], q["wz"], 1.0, seed=20))
            a = (q["wy"] > cut).astype(float)
            if burn > 0:
                ember = (q["wy"] <= cut + 1.0) & (q["wy"] > cut)
                col = np.where(ember[..., None], rc(c, "veio", 0.40), col)
        if c["cube"].name == "cape_1:center":
            col = emblem(c, col)
        return out(col, c, alpha=a)

    @m.face_material("cape_solid")
    def _(c):
        return out(cape_col(c), c)



def halos(m):
    FS.halos(m)


# =================================================================================== build
def build(ident="fallen_champion"):
    m = Model(ident, texture=256, nature="corrompido:humanoide/abissal", k=2, color="free", body="biped",
              head="head")
    ramps(m)
    FS.ramps(m)
    MAC.ramps(m)
    SW.ramps(m)
    geometry(m)
    MAC.corruption(m, CORRUPTION)
    paint(m)
    FS.paint(m)
    SW.paint(m, lambda: STATE["stage"])
    MAC.paint_crystal(m)
    MAC.veins(m, CORRUPTION, lambda: STATE["stage"])
    halos(m)
    m.human_knees(["thigh_r", "shin_r", "foot_r"], ["thigh_l", "shin_l", "foot_l"])
    animate(m)
    m.mob_json = mob_json(ident)
    m.mob_json["model"]["root_motion"] = root_json(m)
    m.gait("walk")
    m.gait("run")
    m.gait("walk_back", dir="back")
    m.gait("strafe_l", dir="left")
    m.gait("strafe_r", dir="right")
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
from forge.core import TAU, leg_ik, step_cycle, step_path, follow_through, FK, GROUND_K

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


# O quadril puxa o golpe e a espada chega por último (ação sobreposta): nos golpes, cada osso chega à pose tantos
# segundos ANTES da espada. A espada (e o impacto do JSON) fica no tempo marcado.
LEAD = {"body": 0.06, "chest": 0.04, "head": 0.02, "arm_l": 0.03, "arm_r": 0.02, "forearm_r": 0.01}


def posekeys(a, frames, ease="inout", lead=None):
    """frames: {t: pose} ou {t: (pose, ease)}; pose = {bone: {"rot": v, "pos": v}, "_feet": {"r": p, "l": p},
    "_root": z ou (x, z)}. Todo osso citado em algum quadro ganha chave em TODOS (zero onde não citado), para as
    poses não vazarem umas nas outras. O ease de um quadro molda o trecho que TERMINA nele (antecipação lenta,
    golpe rápido, assentar com sobra). lead: {osso: s} adianta as chaves do meio (ação sobreposta, LEAD).
    "_root" (raiz, model px, cumulativo; z negativo = andou para a frente) vira a root motion da animação; aí os
    "_feet" são posições NO MUNDO (a partir de onde ele estava em t=0) e o `plant` subtrai a raiz: o pé que fica
    parado no mundo não patina."""
    norm = {}
    for t, v in frames.items():
        P, e = v if isinstance(v, tuple) else (v, ease)
        norm[t] = (P, e)
    used = {}
    for P, _ in norm.values():
        for b, ch in P.items():
            if b.startswith("_"):
                continue
            for c in ch:
                used.setdefault((b, c), None)
    ts = sorted(norm)
    L = a.length
    for (b, c) in used:
        d = (lead or {}).get(b, 0.0)
        prev = None
        for t in ts:
            P, e = norm[t]
            tt = t
            if d and 1e-6 < t < L - 1e-6:
                tt = max(t - d, (prev + 0.02) if prev is not None else 0.02)
            prev = tt
            v = P.get(b, {}).get(c)
            a.key(b, c, tt, v if v is not None else (1, 1, 1) if c == "scale" else (0, 0, 0), e)
    yaws = [(t, norm[t][0]["_yaw"]) for t in ts if "_yaw" in norm[t][0]]
    if yaws:
        a.foot_yaw = yaws
    roots = {t: (norm[t][0]["_root"], norm[t][1]) for t in ts if "_root" in norm[t][0]}
    if roots:
        a.set_root({t: (v if isinstance(v, tuple) else (0.0, v), e) for t, (v, e) in roots.items()})
    return sorted((t, norm[t][0]["_feet"]) for t in ts if "_feet" in norm[t][0])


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


FOOT_YAW = -25.0          # a guarda: os pés apontam para onde o quadril da guarda aponta (rot Y do corpo)


def plant(a, feet_frames=None, fn=None, reg=0.04, yaw=None):
    """Pés no chão pelo IK (coxa, canela, pé), seguindo os deslocamentos dos quadros (ou fn(t, lado)). Com root
    motion (a.root), os quadros são posições no mundo: o alvo local é mundo - raiz, e os pés ficam apontados para
    FOOT_YAW (a coxa gira em Y): quando o quadril torce no golpe, o pé plantado não roda no chão junto."""
    legs = []
    if yaw is None and a.root is not None:
        yaw = FOOT_YAW
    turns = getattr(a, "foot_yaw", None)        # "_yaw" nos quadros: o pé gira quando dá o passo

    def yaw_at(t, s):
        if not turns:
            return yaw
        ts = [x[0] for x in turns]
        get = lambda i: turns[i][1].get(s, yaw)
        if t <= ts[0]:
            return get(0)
        for i in range(len(ts) - 1):
            if t <= ts[i + 1]:
                return get(i) + (get(i + 1) - get(i)) * smooth((t - ts[i]) / max(ts[i + 1] - ts[i], 1e-6))
        return get(len(ts) - 1)

    for s in ("r", "l"):
        def target(t, s=s):
            if fn is not None:
                return fn(t, s)
            off, p = interp_feet(feet_frames, s, t)
            return (off - a.root_at(t), p) if yaw is None else (off - a.root_at(t), p, 1.0, yaw_at(t, s))
        leg = dict(chain=[f"thigh_{s}", f"shin_{s}", f"foot_{s}"], target=target)
        if yaw is not None:
            leg["dofs"] = [(f"thigh_{s}", "rot", 0), (f"thigh_{s}", "rot", 1), (f"thigh_{s}", "rot", 2),
                           (f"shin_{s}", "rot", 0), (f"foot_{s}", "rot", 0)]
        legs.append(leg)
    leg_ik(a, legs, reg=reg)


def over(A, B, k=0.15, bones=("body", "chest", "arm_r", "forearm_r", "sword", "head")):
    """Sobra do golpe: a pose B continuada além dela, k da distância A -> B (rotações), sem os pés e a raiz. A
    lâmina passa do ponto de contato e assenta depois (peso), em vez de parar seca no impacto."""
    Q = {b: dict(ch) for b, ch in B.items()}
    for b in bones:
        if b in A and b in B and "rot" in B[b]:
            Q[b]["rot"] = V(*B[b]["rot"]) + (V(*B[b]["rot"]) - V(*A[b].get("rot", (0, 0, 0)))) * k
    return Q


def at(P, root, feet=None):
    """Cópia da pose com raiz e pés no mundo: at(P, -4, ((1, 0, 3), (-0.5, 0, -10)))."""
    Q = {b: (dict(ch) if isinstance(ch, dict) else ch) for b, ch in P.items()}
    Q["_root"] = root
    if feet is not None:
        Q["_feet"] = {"r": feet[0], "l": feet[1]}
    return Q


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


SHADE_CLAWS_L = [f"shade_claw_l{j}_{i}" for j in range(1, 5) for i in range(1, 4)] + \
    [f"shade_thumb_l_{i}" for i in range(1, 4)]
# bote de cada tipo de golpe dela: (raiz no bote, raiz na preparação, pescoço no bote, pescoço na preparação, garra)
# rot X + = topo para trás (a raiz empina, a cabeça recua); Y + = gira para a esquerda dela
SHADE_BLOWS = {
    "cut": ((-16, 16, 6), (10, -18, -4), (-20, -12, 8), (16, 18, -6), 1.0),
    "sweep": ((-10, 30, -8), (6, -28, 6), (-14, -26, 6), (10, 26, -4), 1.0),
    "thrust": ((-22, 0, 0), (12, 10, 0), (-24, 0, 0), (14, -6, 0), 0.6),
    "slam": ((-20, 0, 0), (16, 0, 0), (-26, 0, 0), (24, 0, 0), 0.5),
    "slam2": ((-16, 0, 0), (14, 0, 0), (-26, 0, 0), (24, 0, 0), 0.0),      # as duas mãos na espada (sem a garra)
}


def shade_act(a, strikes, look=1.0):
    """A sombra com atuação própria no Eco, por cima do shade_echo (que repete o braço da espada dele): para cada
    golpe dela, em T (o dele + o atraso), ela se prepara enquanto ELE ainda bate (empina e torce para longe, a garra
    esquerda sobe aberta, o pescoço recua) e dá o bote em T com o corpo inteiro (a raiz cai para a frente e torce,
    o pescoço mergulha, a garra rasga em diagonal e fecha num estalo), com recuo trêmulo depois. Entre os golpes ela
    não para: o pescoço vira devagar procurando, com um tique torto (fio puxado). strikes: [(T, tipo de SHADE_BLOWS)].
    Ossos daqui são os livres no Eco: o controlador de fase (por cima) é dono da cabeça, mandíbula, posição da
    raiz e panos; o pescoço (shade_neck) existe para isso."""

    def wind(t, T):
        # 0 -> 1 de T-0.45 a T-0.12 (devagar), volta a 0 no bote (rápido)
        if t <= T - 0.45 or t >= T:
            return 0.0
        if t < T - 0.12:
            return smooth((t - (T - 0.45)) / 0.33)
        return 1.0 - smooth((t - (T - 0.12)) / 0.12)

    def blow(t, T):
        # o bote chega em T, segura um instante e recua com um tremor que morre
        if t <= T - 0.08 or t >= T + 0.55:
            return 0.0
        if t < T:
            return smooth((t - (T - 0.08)) / 0.08)
        if t < T + 0.10:
            return 1.0
        u = (t - T - 0.10) / 0.45
        return (1.0 - smooth(u)) + 0.18 * math.sin(TAU * 3 * u) * (1.0 - u)

    def sum3(t, i_blow, i_wind):
        out = V(0, 0, 0)
        for T, kind in strikes:
            k = SHADE_BLOWS[kind]
            out = out + V(*k[i_blow]) * blow(t, T) + V(*k[i_wind]) * wind(t, T)
        return out

    def busy(t):
        return max([max(wind(t, T), min(1.0, blow(t, T))) for T, _ in strikes] + [0.0])

    claw = lambda t, f: sum(SHADE_BLOWS[k][4] * f(t, T) for T, k in strikes)
    a.add("shade_root", "rot", lambda t: sum3(t, 0, 1))
    a.add("shade_body", "rot", lambda t: V(-8 * claw(t, blow) + 6 * claw(t, wind), 0, 0))
    a.add("shade_neck", "rot", lambda t: sum3(t, 2, 3) + (1.0 - busy(t)) * look * V(
        4 * math.sin(TAU * t / 2.6), 16 * math.sin(TAU * t / 2.3 + 0.5),
        7 * math.sin(TAU * t / 1.7 + 1.0) + 10 * pulse((t / 1.9) % 1.0, 0.55, 0.58, 0.64, 0.72)))
    # a garra esquerda: sobe aberta na preparação, rasga para baixo e para dentro no bote
    a.add("shade_arm_l", "rot", lambda t: V(100 * claw(t, wind) + 30 * claw(t, blow), 0,
                                            -45 * claw(t, wind) + 25 * claw(t, blow)))
    a.add("shade_forearm_l", "rot", lambda t: V(-30 * claw(t, wind) + 40 * claw(t, blow), 0, 0))
    a.add("shade_hand_l", "rot", lambda t: V(-30 * claw(t, wind) + 30 * claw(t, blow), 0, 0))
    a.add(SHADE_CLAWS_L, "rot", lambda t, i: V(-25 * claw(t, wind) + 35 * claw(t, blow), 0, 0))


# ---- runas das espadas: telegrafia por golpe (pedido do usuário, 2026-12-10)
# Em repouso ficam acesas (escala 1, o padrão do osso); na janela do golpe principal elas apagam e acendem num padrão
# próprio de cada golpe, que o jogador aprende a ler. Índice 0 = junto da guarda. As peças são ossos com escala 0/1
# (fallen_swords.fuller_runes); a cor (brasa, violeta) vem da textura da fase.
def _rune_on(kind, i, n, u, t, arg):
    if kind == "fill":                       # da guarda para a ponta (estocada: vai para a frente)
        return i < math.floor(u * (n + 1))
    if kind == "fill_rev":                   # da ponta para a guarda (o corte atrasado: volta)
        return (n - 1 - i) < math.floor(u * (n + 1))
    if kind == "alt":                        # alternadas, três trocas (a varrida: largura)
        return (i + math.floor(u * 6)) % 2 == 0
    if kind == "blink":                      # todas piscam três vezes
        return math.floor(u * 6) % 2 == 1
    if kind == "center":                     # do meio para fora (o X)
        return abs(i - (n - 1) / 2) <= u * n / 2
    if kind == "tip":                        # só a metade da ponta, pulsando (a fissura: a ponta no chão)
        return i >= n // 2 and math.floor(u * 4) % 2 == 0
    if kind == "guard":                      # só as duas junto da guarda (a resposta)
        return i < 2
    if kind == "strobe":                     # cintilando (saltos)
        return cell_rand(np.array([float(i)]), np.array([math.floor(t * 14)]), np.array([0.0]), 1.0,
                         seed=301)[0] > 0.5
    if kind == "off":                        # todas apagadas (a sombra atordoada)
        return False
    if kind == "count":                      # um par a cada corte (o leque: conte os cortes)
        return i < 2 * sum(t >= c for c in arg)
    raise ValueError(kind)


def rune_pattern(a, bones, windows, dt=0.05):
    """windows: [(tipo, t0, t1, arg)]; fora das janelas as runas ficam acesas. Chaves em degrau só onde muda."""
    if not bones:
        return
    n = len(bones)
    L = a.length
    times = sorted({0.0, L} | {round(t0 + k * dt, 3) for kind, t0, t1, arg in windows
                               for k in range(int((t1 - t0) / dt) + 2) if 0.0 <= t0 + k * dt <= L})

    def on(i, t):
        for kind, t0, t1, arg in windows:
            if t0 <= t < t1:
                return _rune_on(kind, i, n, (t - t0) / max(t1 - t0, 1e-6), t, arg)
        return True
    for i, b in enumerate(bones):
        keys, last = {}, None
        for t in times:
            s = 1.0 if on(i, t) else 0.0
            if s != last or t in (0.0, L):
                keys[t] = s
            last = s
        a.keys(b, "scale", keys, "step")


def runes(m, bone):
    return getattr(m, "rune_bones", {}).get(bone, [])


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
ECHO_ARC = 80                               # R4: o arco do impacto da sombra no Eco, em volta da mira travada dela
IDLE_LEN = 3.0
WALK = dict(L=0.9, stride=22.0, lift=3.3, stance=0.6)        # com 4,2 o joelho subia (marchando); 2,3 arrastava
RUN = dict(L=0.55, stride=40.0, lift=5.0, stance=0.32)
WALK_BACK = dict(L=1.0, stride=-18.0, lift=3.0, stance=0.6)
# passo lateral de esgrimista (os pés não cruzam): ~1,2 bloco/s na taxa 1; o "strafe_speed" do duelo sai daqui
STRAFE = dict(L=0.7, stride=13.0, lift=3.6, stance=0.6)
BACKSTEP_LEN = 0.5
BACKSTEP_ROOT = 20.0                        # px que o salto para trás anda (a animação leva o corpo, sem empurrão)
COMBO_LEN = 2.0
COMBO_HITS = (0.45, 0.85, 1.35)            # estocada; a varrida bate em 1,40
SWEEP_HIT = 1.40
DCUT = dict(L=2.3, line=0.30, lock=0.60, dash0=0.80, dash1=1.00, cut=1.50)
WFAN = dict(L=2.3, jump=0.50, cuts=(0.75, 1.05, 1.35), land=1.70)
GUARD_LEN = 1.0
RIPOSTE = dict(L=0.8, hit=0.25)
GBROKEN_LEN = 1.2
PLEAP = dict(L=1.9, jump=0.25, lock=0.0, apex=0.60, hit=1.00)    # o salto sai de onde ele está (chão ou alto do pilar)
HOP = dict(L=0.6, up=0.12, land=0.55)                              # pulo para o alto de um pilar (o servidor faz o arco)
PRICO = dict(L=1.4, wall=0.0, push=0.35, dash1=0.55, cut=1.05)
WAKE = dict(L=3.0, lift=0.6, salute=1.5, bow=2.1)
POSSESSION = dict(L=3.0, hang=0.5, tear=0.55, drip=0.95, pool=1.35, rise=1.8, snap=2.4)
CROSS = dict(L=3.0, d1=(0.70, 0.90), d2=(1.30, 1.50), boom=2.20)
FISSURE = dict(L=1.8, hit=0.80, shade=1.30)
VOID = dict(L=3.5, lift=0.8, drop=1.6, up=2.6, split=3.35)     # split: a sombra vira a entidade (mesmo ponto e pose)
SHADE_SPLIT_POS = (0.0, 8.0, 10.0)          # onde a sombra está (shade_root, model px) quando se solta
IAI = dict(L=5.0, sheath=0.4, cut=3.0)
RISING = dict(L=1.1, low=0.30, hit=0.50)    # corte ascendente (R3): pune quem pula
KNEEL_LEN = 5.4                             # = END["L"]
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
    """Corrida baixa de quem vai cortar: o corpo inteiro caído para a frente a partir do quadril (as pernas correm
    DEBAIXO dele, não à frente; com o quadril para trás virava desenho animado), espada arrastada atrás, o peso
    afunda em cada apoio, a cabeça erguida contra a inclinação, firme no alvo."""
    L = RUN["L"]
    a = m.anim("run", L, loop=True)
    P = {"body": {"rot": V(-17, 0, 0), "pos": V(0, -1.6, -1.8)}, "chest": {"rot": V(-9, 0, 0)},
         "head": {"rot": V(24, 0, 0)}, "arm_r": {"rot": V(-12, 0, 14)}, "forearm_r": {"rot": V(18, 0, 0)},
         "sword": {"rot": V(-100, 0, 0)}, "arm_l": {"rot": V(10, 0, -8)}, "forearm_l": {"rot": V(50, 0, 0)}}
    posekeys(a, {0.0: P, L: P})
    w = lambda t, p=0.0: math.sin(TAU * t / L + p)
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    a.add("body", "pos", lambda t: V(0, 1.0 * c2(t, 0.9), 0))
    a.add("body", "rot", lambda t: V(1.5 * c2(t, 1.4), 7 * w(t), 0))
    a.add("chest", "rot", lambda t: V(2.0 * c2(t, 1.6), -9 * w(t), 0))
    a.add("head", "rot", lambda t: V(-1.5 * c2(t, 1.8), 2 * w(t), 0))
    a.add("arm_l", "rot", lambda t: V(-40 * w(t), 0, 0))
    a.add("forearm_l", "rot", lambda t: V(-12 * w(t, 0.6), 0, 0))
    a.add("arm_r", "rot", lambda t: V(10 * w(t), 0, 0))
    step_cycle(a, [dict(chain=["thigh_r", "shin_r", "foot_r"], phase=0.0),
                   dict(chain=["thigh_l", "shin_l", "foot_l"], phase=0.5)],
               stride=RUN["stride"], lift=RUN["lift"], stance=RUN["stance"], toe_pitch=-12)
    cape_follow(a, 1.6)
    a.add(["cape_1", "cape_2", "cape_3"], "rot", lambda t, i: V(-(22, 12, 9)[i] - 3 * c2(t, 1.0 + i), 0, 0))


def walk_back(m):
    """Recuo em guarda: o corpo um pouco para trás, a espada apontada; os pés tateiam o chão para trás."""
    W = WALK_BACK
    L = W["L"]
    a = m.anim("walk_back", L, loop=True)
    G = P_guard(lean=-3, crouch=1.0)
    G = edit(G, body={"rot": V(-3, -18, 0), "pos": V(0, -1.0, 0.5)}, head={"rot": V(2, 18, 0)})
    del G["_feet"]
    posekeys(a, {0.0: G, L: G})
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    a.add("body", "pos", lambda t: V(0, 0.3 * c2(t, 0.5), 0))
    a.add("body", "rot", lambda t: V(0, 3 * math.sin(TAU * t / L), 0))
    a.add("arm_l", "rot", lambda t: V(8 * math.sin(TAU * t / L), 0, 0))
    a.add("sword", "rot", lambda t: V(2 * c2(t, 1.0), 0, 0))
    step_cycle(a, [dict(chain=["thigh_r", "shin_r", "foot_r"], phase=0.0),
                   dict(chain=["thigh_l", "shin_l", "foot_l"], phase=0.5)],
               stride=W["stride"], lift=W["lift"], stance=W["stance"], toe_pitch=8)
    cape_follow(a)


def strafe(m, side):
    """Passo lateral de esgrimista sem perder a guarda: o pé do lado para onde ele vai sai primeiro, o outro
    acompanha, e os pés não cruzam (um à frente do outro). É uma marcha (dir left/right): o jogo escolhe pela
    velocidade de verdade em relação ao corpo e acerta a taxa pelo chão."""
    sg = 1 if side == "r" else -1
    S = STRAFE
    L = S["L"]
    a = m.anim(f"strafe_{side}", L, loop=True)
    G = P_guard(crouch=1.5)
    del G["_feet"]
    posekeys(a, {0.0: G, L: G})
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    a.add("body", "pos", lambda t: V(0, 0.35 * c2(t, 0.4), 0))
    a.add("body", "rot", lambda t: V(0, 0, -sg * 3.0 + 1.0 * c2(t, 0.9)))       # pende para onde vai
    a.add("chest", "rot", lambda t: V(0, 0, sg * 1.5))
    a.add("arm_l", "rot", lambda t: V(0, 0, -sg * 4 * math.sin(TAU * t / L)))
    paths = {s: step_path(L, 0.0 if s == side else 0.5, S["stride"], S["lift"], S["stance"]) for s in ("r", "l")}

    def fn(t, s):
        base = V(1.0, 0, 3.0) if s == "r" else V(-0.5, 0, -3.0)
        off, _ = paths[s](t)
        # o caminho do passo é para a frente (z); de lado, o pé plantado escorrega para o lado contrário
        return base + V(-sg * off[2], off[1], 0), 0.0
    plant(a, fn=fn)
    cape_follow(a)


def backstep(m):
    """Salto curto para trás (a animação leva o corpo: root motion, sem empurrão): agacha, empurra com a perna da
    frente, voa encolhido com o braço livre de contrapeso, pousa amortecendo nos joelhos e volta à guarda."""
    L = BACKSTEP_LEN
    a = m.anim("backstep", L)
    G = guard()
    R = BACKSTEP_ROOT
    # o corpo inteiro: agacha enrolando o tronco sobre a perna da frente (a espada recolhe junto ao corpo), empurra e
    # voa ARQUEADO para trás com o queixo erguido, a espada aberta para fora e o braço livre jogado para trás (os
    # dois de contrapeso); pousa no pé de trás, o tronco desaba sobre os joelhos, e a sobra (um passo de tronco para
    # a frente) assenta na guarda
    crouch = edit(G, body={"rot": V(-14, -32, 4), "pos": V(0, -4.4, -1.2)}, chest={"rot": V(-18, -10, 0)},
                  head={"rot": V(14, 34, 0)}, arm_r={"rot": V(18, 0, 14)}, forearm_r={"rot": V(70, 0, 0)},
                  sword={"rot": V(-10, 0, -10)}, arm_l={"rot": V(20, 0, -10)}, forearm_l={"rot": V(50, 0, 0)})
    air = edit(G, body={"rot": V(16, -16, -6), "pos": V(0, 5.0, 1.0)}, chest={"rot": V(12, 4, 4)},
               head={"rot": V(-6, 20, 0)}, arm_r={"rot": V(70, 0, 48)}, forearm_r={"rot": V(18, 0, 0)},
               sword={"rot": V(-50, 0, -20)}, arm_l={"rot": V(-75, 0, -70)}, forearm_l={"rot": V(10, 0, 0)})
    land = edit(G, body={"rot": V(-18, -30, 5), "pos": V(0, -4.8, -0.8)}, chest={"rot": V(-20, -8, 0)},
                head={"rot": V(18, 30, 0)}, arm_r={"rot": V(50, 0, 22)}, forearm_r={"rot": V(55, 0, 0)},
                sword={"rot": V(-45, 0, -10)}, arm_l={"rot": V(-35, 0, -55)}, forearm_l={"rot": V(30, 0, 0)})
    settle = edit(G, body={"rot": V(-6, -27, 2), "pos": V(0, -2.4, -0.4)}, chest={"rot": V(-10, -6, 0)},
                  head={"rot": V(8, 30, 0)}, arm_l={"rot": V(-20, 0, -30)})
    f0 = ((1.0, 0, 3.0), (-0.5, 0, -3.0))
    fR = ((1.0, 0, 3.0 + R), (-0.5, 0, -3.0 + R))
    # no ar os pés sobem junto com o corpo e recolhem (joelhos dobrados), o de trás desce primeiro para o pouso
    ff = posekeys(a, {0.0: at(G, 0.0, f0),
                      0.09: (at(crouch, 0.0, f0), "windup"),
                      0.14: (at(air, 2.0, ((1.0, 2.5, 5.5), (-0.5, 1.5, -0.5))), "snap"),
                      0.22: (at(air, 10.0, ((1.0, 5.5, 15.0), (-0.5, 6.5, 9.0))), "linear"),
                      0.29: (at(air, 17.0, ((1.0, 2.0, 21.5), (-0.5, 3.5, 15.0))), "linear"),
                      0.32: (at(land, R, fR), "linear"),
                      0.39: (at(land, R, fR), "out"),
                      0.45: (at(settle, R, fR), "inout"),
                      L: (at(G, R, fR), "inout")})
    plant(a, ff)
    cape_follow(a, 1.8)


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
# Cada golpe é um passo: o pé da frente avança no corte e o de trás recolhe depois; a raiz (a entidade) anda junto
# (root motion), então os três golpes fecham a distância de verdade, ~1 bloco, com os pés parados no chão.
COMBO_FEET = {
    # t: (raiz, pé direito (trás), pé esquerdo (frente)) no mundo, model px
    "thrust": [(0.00, 0.0, (1, 0, 3), (-0.5, 0, -3)), (0.45, -3.5, (1, 0, 3), (-0.5, 0, -10)),
               (0.60, -5.5, (1, 0, -2), (-0.5, 0, -10)), (0.85, -8.5, (1, 0, -2), (-0.5, 0, -15)),
               (1.05, -11.0, (1, 0, -8), (-0.5, 0, -15)), (1.27, -10.5, (1, 0, -8), (-0.5, 0, -15)),
               (1.35, -15.0, (1, 0, -8), (-0.5, 0, -22)), (1.75, -16.0, (1, 0, -12.5), (-0.5, 0, -22)),
               (2.00, -15.5, (1, 0, -12.5), (-0.5, 0, -18.5))],
    "sweep": [(0.00, 0.0, (1, 0, 3), (-0.5, 0, -3)), (0.45, -3.5, (1, 0, 3), (-0.5, 0, -10)),
              (0.60, -5.5, (1, 0, -2), (-0.5, 0, -10)), (0.85, -8.5, (1, 0, -2), (-0.5, 0, -15)),
              (1.05, -11.0, (1, 0, -8), (-0.5, 0, -15)), (1.18, -11.5, (2.5, 0, -11), (-0.5, 0, -15)),
              (1.40, -13.0, (2.5, 0, -11), (-2.5, 0, -17)), (1.75, -13.25, (1, 0, -10.5), (-2.5, 0, -17)),
              (2.00, -13.5, (1, 0, -10.5), (-0.5, 0, -16.5))],
}


# giro dos pés (rot Y, como FOOT_YAW) a partir do quadro: na varrida de meia volta os pés giram com o passo, senão o
# quadril teria de torcer 85 graus sobre os pés parados
COMBO_YAW = {"sweep": [(0.00, {"r": -25.0, "l": -25.0}), (1.18, {"r": 10.0, "l": -25.0}),
                       (1.40, {"r": 10.0, "l": 20.0}), (1.75, {"r": -25.0, "l": 20.0}),
                       (2.00, {"r": -25.0, "l": -25.0})]}


def stepped(table, t):
    """Raiz e pés do quadro em t (o último quadro da tabela até t)."""
    row = [r for r in table if r[0] <= t + 1e-6][-1]
    return row[1], (row[2], row[3])


def smear(a, cuts=(), dashes=(), fall=None, sword="sword"):
    """O quadro borrado (2026-12-26, o que fez a mordida da sombra funcionar): no pico da velocidade o corpo perde a forma por um ou dois quadros e o
    olho lê movimento, não pose. Só escala, e volta ao normal antes de alguém conseguir olhar para ela.

    `cuts`: [(T, eixo)] a lâmina engorda no rumo em que corta (eixo do osso da espada: "x", "z"; "y" = estocada, só comprida);
    `dashes`: [(t0, t1)] o corpo inteiro se estica no rumo do passo e amassa ao frear; `fall`: (t0, T) cai esticado de t0 a T e amassa no chão."""
    def bump(t, a0, peak, b1):
        return 0.0 if t <= a0 or t >= b1 else (t - a0) / (peak - a0) if t < peak else (b1 - t) / (b1 - peak)
    for T, axis in cuts:
        grow = {"x": V(0.95, 0.16, -0.10), "z": V(-0.10, 0.16, 0.95), "y": V(-0.12, 0.34, -0.12)}[axis]
        a.add(sword, "scale", lambda t, T=T, g=grow: g * bump(t, T - 0.09, T - 0.02, T + 0.07))
    for t0, t1 in dashes:
        a.add("root", "scale", lambda t, t0=t0, t1=t1: V(-0.16, -0.08, 0.42) * pulse(t, t0 - 0.02, t0 + 0.04, t1 - 0.06, t1)
              + V(0.07, 0.05, -0.13) * bump(t, t1 - 0.01, t1 + 0.04, t1 + 0.20))
    if fall:
        t0, T = fall
        a.add("root", "scale", lambda t: V(-0.11, 0.27, -0.11) * pulse(t, t0, T - 0.10, T - 0.03, T)
              + V(0.13, -0.17, 0.13) * bump(t, T - 0.01, T + 0.04, T + 0.24))


def combo(m, name, final, echo=False):
    # com o Eco, a animação dura ECHO a mais: a sombra termina o terceiro gesto depois que o homem volta à guarda
    # (antes os golpes dela caíam depois do fim do golpe e nunca aconteciam; R0 da reforma)
    L = COMBO_LEN + (ECHO if echo else 0.0)
    h1, h2, h3 = COMBO_HITS if final == "thrust" else (COMBO_HITS[0], COMBO_HITS[1], SWEEP_HIT)
    a = m.anim(name, L)
    G = guard()
    # 1: arma no alto do ombro direito (o peso vai para trás) e corta em diagonal para baixo e para a esquerda
    up1 = pose((-3, -38, 0), (0, -1.2, 0.8), (2, -18, 0), (2, 45, 0), arm(155, 22, 32, -12), larm(-10, -30, 20))
    hit1 = pose((0, 10, 0), (0, -2.4, -0.5), (-14, 20, 0), (10, -20, 0), arm(45, -30, 10, -40, 0, -20),
                larm(-30, -40, 30))
    # 2: revés: a lâmina passa da esquerda para a direita na altura da cintura
    up2 = pose((0, 28, 0), (0, -1.8, 0.3), (-8, 28, 0), (8, -40, 0), arm(70, -58, 58, -62, 0, 0),
               larm(-20, -20, 30))
    hit2 = pose((0, -40, 0), (0, -2.4, -0.5), (-10, -20, 0), (8, 55, 0), arm(80, 45, 5, -40, 0, 30),
                larm(-30, -50, 20))
    if final == "thrust":
        # aviso: a ponta recua para a cintura, o corpo enrola e o peso vai todo para a perna de trás
        tell = pose((2, -48, 0), (0, -2.2, 1.2), (-2, -12, 0), (6, 52, 0), arm(-18, 10, 92, -40), larm(10, -40, 40))
        #  o quadril e o ombro entram no golpe: a ponta vai reta ao peito de quem está na frente (antes o corpo parava de lado e ela passava 31 graus à
        #  direita, no chão; medido em 2026-12-26). `deep`: a sobra da estocada afunda no mesmo rumo, em vez de girar além dele
        hit3 = pose((0, 18, 0), (0, -3.0, -1.0), (-16, 18, 0), (14, -34, 0), arm(92, -4, 8, -56, 0, 5, -21), larm(-55, -40, 25))
        deep = pose((0, 21, 0), (0, -3.3, -2.0), (-20, 20, 0), (18, -39, 0), arm(96, -4, 2, -56, 0, 5, -24), larm(-62, -44, 25))
    else:
        # aviso: a espada sobe acima do ombro; o final é uma varrida baixa de meia volta
        tell = pose((0, -62, 0), (0, -1.2, 0.5), (4, -22, 0), (0, 70, 0), arm(168, 35, 25, -5), larm(-20, -40, 30))
        #  o caminho de verdade da varrida: a espada cai atrás, à direita (`side`), cruza baixa pela frente no tick do acerto (`front`) e acaba à esquerda.
        #  Sem essas duas chaves ela ia do alto direto para a esquerda, por trás, e o golpe acertava com a lâmina acima do ombro (medido em 2026-12-26)
        side = pose((0, -64, 0), (0, -3.0, 0.5), (-10, -28, 0), (8, 62, 0), arm(65, 41, 4, -47, 1, 20, 11), larm(-30, -50, 25))
        front = pose((0, 0, 0), (0, -3.8, -0.8), (-16, 0, 0), (14, 0, 0), arm(84, 6, 4, -50, 0, -2, 3), larm(-35, -55, 15))
        hit3 = pose((0, 58, 0), (0, -4.0, -0.5), (-18, 26, 0), (18, -60, 0), arm(74, -28, 2, -47, 0, -25, 13),
                    larm(-40, -60, 10))
        deep = over(tell, hit3, 0.10)
    after = edit(hit3, body={"rot": hit3["body"]["rot"] * 0.7, "pos": hit3["body"]["pos"] * 0.6})
    T = COMBO_FEET[final]
    turn = COMBO_YAW.get(final, [])

    def F(P, t, e="inout"):
        Q = at(P, *stepped(T, t))
        if turn:
            Q["_yaw"] = [r for r in turn if r[0] <= t + 1e-6][-1][1]
        return Q, e
    frames = {0.0: F(G, 0.0), 0.22: F(up1, 0.22, "windup"),
              h1: F(hit1, h1, "easeInQuad"), h1 + 0.06: F(over(up1, hit1), h1 + 0.06, "snap"),
              0.60: F(hit1, 0.60), h2 - 0.13: F(up2, h2 - 0.13, "windup"),
              h2: F(hit2, h2, "easeInQuad"), h2 + 0.06: F(over(up2, hit2), h2 + 0.06, "snap"),
              1.05: F(hit2, 1.05),
              h3 - 0.22: F(tell, h3 - 0.22, "windup"), h3 - 0.08: F(tell, h3 - 0.08, "out"),
              h3: F(hit3, h3, "easeInCubic"), h3 + 0.06: F(deep, h3 + 0.06, "snap"),
              h3 + 0.18: F(after, h3 + 0.18), 1.75: F(mixp(after, G, 0.5), 1.75), COMBO_LEN: F(G, COMBO_LEN)}
    if final != "thrust":
        #  o tronco sai na frente do braço (LEAD), então a lâmina cruza a frente ~0,05 s antes da chave: por isso `front` fica no próprio h3
        for t in (h3 - 0.08, h3, h3 + 0.06, h3 + 0.18):
            del frames[t]
        frames.update({h3 - 0.19: F(tell, h3 - 0.19, "out"), h3 - 0.10: F(side, h3 - 0.10, "easeInQuad"), h3 - 0.01: F(front, h3, "linear"),
                       h3 + 0.05: F(hit3, h3, "linear"), h3 + 0.12: F(deep, h3 + 0.12, "snap"), h3 + 0.22: F(after, h3 + 0.22)})
        frames = dict(sorted(frames.items()))
    if echo:
        frames[L] = F(G, COMBO_LEN)
    ff = posekeys(a, frames, lead=LEAD)
    plant(a, ff)
    cape_follow(a, 1.3)
    smear(a, [(h1, "z"), (h2, "x"), (h3, "y" if final == "thrust" else "x")])
    if echo:
        shade_echo(a, ECHO)
        shade_act(a, [(h1 + ECHO, "cut"), (h2 + ECHO, "sweep"), (h3 + ECHO, "thrust" if final == "thrust" else "sweep")])
        smear(a, [(h1 + ECHO, "z"), (h2 + ECHO, "x"), (h3 + ECHO, "y" if final == "thrust" else "x")], sword="shade_sword")
    kind, w = ("fill", 0.45) if final == "thrust" else ("alt", 0.5)
    rune_pattern(a, runes(m, "sword"), [(kind, h3 - w, h3, None)])
    if echo:
        rune_pattern(a, runes(m, "shade_sword"), [(kind, h3 - w + ECHO, h3 + ECHO, None)])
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
    smear(a, dashes=[(t0, t1)])
    if echo:
        shade_echo(a, ECHO)
    rune_pattern(a, runes(m, "sword"), [("fill_rev", D["line"], t0, None), ("blink", D["cut"] - 0.15, D["cut"] + 0.1,
                                                                            None)])
    return a


def wind_fan(m, name="wind_fan", echo=False):
    """Agacha, salta (só a animação; o corpo sobe ~0,75 bloco), três cortes no ar que soltam as meias-luas
    (diagonal, revés, vertical), cai de joelho e levanta."""
    W = WFAN
    L = W["L"]
    c1, c2, c3 = W["cuts"]
    a = m.anim(name, L)
    G = guard()

    def tuck(by, kick=0.0):
        """Pernas encolhidas no ar com o corpo a `by` px do chão: o pé fica ~6 px abaixo do quadril (joelhos
        dobrados à frente); kick tesoura as pernas contra o giro do tronco (uma vai, a outra volta)."""
        return ((1.0, by + 4.5, 3.0 + kick), (-0.5, by + 3.5, 0.5 - kick))
    # corpo inteiro: o agachamento enrola o tronco e joga a espada para trás e para baixo (o impulso); a decolagem
    # estica tudo e leva os braços para cima; no ar o tronco torce de um lado para o outro a cada corte (o quadril
    # puxa, as pernas tesouram contra), arqueia para trás antes do vertical e dobra sobre ele; pousa de joelho
    # (o direito quase no chão) com a espada aberta para fora, não cravada
    # braço da espada no agachamento e no pouso resolvido por FK (mão no ponto, lâmina na direção): a lâmina fica
    # atrás e no alto (agachado) e aberta para fora na horizontal (de joelho), longe do chão
    crouch = pose((-18, -30, 0), (0, -4.5, -1.0), (-15, -8, 0), (22, 30, 0),
                  arm(-5.7, -14.9, 61.6, -21.7, -45.0, 25.5, -74.1), larm(30, -20, 30), FEET_GUARD)
    take = pose((8, -20, 0), (0, 4.0, 0), (6, 0, 0), (0, 25, 0), arm(160, 20, 20, -10), larm(120, -30, 20),
                ((1.0, 1.5, 4.0), (-0.5, 2.5, -1.0)))
    air0 = pose((10, -42, 0), (0, 10.0, 0), (0, -20, 0), (-2, 52, 0), arm(165, 30, 30, -10), larm(-40, -60, 20),
                tuck(10.0))
    cut1 = pose((-14, 25, 6), (0, 11.5, -1.0), (-18, 25, 0), (14, -28, 0), arm(55, -30, 10, -40, 0, -20),
                larm(-50, -60, 20), tuck(11.5, 2.0))
    up2 = pose((-4, 36, 0), (0, 11.5, -1.0), (-8, 30, 0), (8, -42, 0), arm(70, -55, 55, -60), larm(-30, -40, 20),
               tuck(11.5, -1.0))
    cut2 = pose((-10, -46, -6), (0, 11.5, -1.5), (-14, -30, 0), (12, 56, 0), arm(85, 45, 5, -40, 0, 30),
                larm(-50, -70, 20), tuck(11.5, -2.0))
    up3 = pose((14, -15, 0), (0, 10.5, 0), (10, -5, 0), (-8, 20, 0), arm(175, 10, 20, 0), larm(40, -40, 20),
               tuck(10.5))
    cut3 = pose((-30, -10, 0), (0, 8.5, -1.5), (-25, 0, 0), (28, 10, 0), arm(65, 5, 10, -50), larm(-55, -50, 10),
                ((1.0, 4.0, 4.5), (-0.5, 4.5, -2.5)))
    land = pose((-20, -25, 0), (0, -7.0, -0.5), (-22, -5, 0), (26, 28, 0),
                arm(26.7, -33.7, 92.5, -37.1, -10.6, 44.4, -34.1), larm(-20, -50, 20), ((1.0, 0, 8.0), (-0.5, 0, -3.5)))
    kneel_hold = edit(land, body={"rot": V(-16, -25, 0), "pos": V(0, -6.6, -0.5)}, chest={"rot": V(-18, -5, 0)})
    frames = {0.0: G, W["jump"] - 0.15: (crouch, "windup"), W["jump"]: crouch,
              W["jump"] + 0.06: (take, "snap"), W["jump"] + 0.17: (air0, "out"), c1 - 0.06: (air0, "inout"),
              c1 + 0.04: (cut1, "easeInQuad"), c2 - 0.10: (up2, "windup"), c2 + 0.04: (cut2, "easeInQuad"),
              c3 - 0.12: (up3, "windup"), c3 + 0.04: (cut3, "easeInCubic"),
              W["land"]: (land, "in"), W["land"] + 0.06: (over(cut3, land, 0.08), "snap"),
              W["land"] + 0.25: kneel_hold, 2.05: mixp(kneel_hold, G, 0.6), L: G}
    ff = posekeys(a, frames, lead=LEAD)

    def feet(t, s):
        off, p = interp_feet(ff, s, t)
        return off, p
    plant(a, fn=feet)
    cape_follow(a, 2.0)
    smear(a, [(c1 + 0.03, "z"), (c2 + 0.03, "x"), (c3 + 0.03, "z")], fall=(W["land"] - 0.16, W["land"]))
    if echo:
        shade_echo(a, ECHO)
        shade_act(a, [(c1 + ECHO, "cut"), (c2 + ECHO, "sweep"), (c3 + ECHO, "slam")])
        rune_pattern(a, runes(m, "shade_sword"), [("count", W["jump"] + ECHO, W["land"] + ECHO,
                                                    [c + ECHO for c in W["cuts"]])])
    rune_pattern(a, runes(m, "sword"), [("count", W["jump"], W["land"], list(W["cuts"]))])
    return a


def guard_high():
    """Guarda de espada (apara), com as DUAS mãos no punho (é espada de mão e meia): a mão direita à frente do peito,
    a esquerda logo abaixo, perto do pomo; a lâmina sobe em diagonal cruzando o corpo, ponta para o alvo, fio para
    fora. Ângulos resolvidos por FK (mão no ponto, lâmina e fio na direção; a esquerda alcança o punho): a guarda
    antiga, com a mão junto do rosto e a lâmina deitada, lia como punhal (parecer R2)."""
    P = pose((0, -20, 0), (0, -1.8, 0), (-6, -5, 0), (4, 25, 0), arm(32.0, -71.8, 28.2, -20.4, -91.1, -93.6, 12.7),
             None, ((1.5, 0, 3.0), (-1.0, 0, -3.0)))
    P["arm_l"] = {"rot": V(31.4, -43.8, 2.3)}
    P["forearm_l"] = {"rot": V(60.4, 0, 0)}
    return P


def guard_stance(m):
    """Guarda alta (apara), laço: as duas mãos no punho, a lâmina em diagonal diante do corpo. O peso troca de leve
    entre as pernas e a ponta respira com o peito (o tronco leva os dois braços juntos: as mãos não soltam o punho)."""
    L = GUARD_LEN
    a = m.anim("guard", L, loop=True)
    P = guard_high()
    ff = posekeys(a, {0.0: P, L: P})
    a.add("body", "pos", lambda t: V(0, -0.25 * math.sin(TAU * t / L), 0))
    a.add("chest", "rot", lambda t: V(1.2 * math.sin(TAU * t / L), 1.5 * math.sin(TAU * t / L + 0.8), 0))
    plant(a, ff)
    cape_follow(a)


def riposte(m):
    """Desvia para o lado direito e corta de volta com um passo à frente (resposta da guarda): golpe em
    RIPOSTE['hit']. O corpo vai junto (root motion de lado e para a frente)."""
    L, h = RIPOSTE["L"], RIPOSTE["hit"]
    a = m.anim("riposte", L)
    P = guard_high()                             # parte da guarda (o quadro 0 é o fim do laço "guard")
    del P["_feet"]
    side = pose((0, -35, 0), (0.5, -1.6, 0), (-4, -10, -4), (6, 40, 0), arm(140, 25, 30, -10), larm(-20, -40, 20))
    cut = pose((0, 15, 0), (0, -2.4, -0.5), (-16, 20, 0), (12, -20, 0), arm(45, -30, 10, -40, 0, -20),
               larm(-30, -40, 30))
    ff = posekeys(a, {0.0: at(P, (0.0, 0.0), ((1.5, 0, 3), (-1, 0, -3))),
                      h - 0.12: (at(side, (2.0, 0.0), ((4.5, 0, 3), (-1, 0, -3))), "snap"),
                      h: (at(cut, (2.5, -3.0), ((4.5, 0, 3), (1.5, 0, -8))), "easeInQuad"),
                      h + 0.06: (at(over(side, cut), (2.6, -3.4), ((4.5, 0, 3), (1.5, 0, -8))), "snap"),
                      h + 0.18: at(cut, (2.6, -3.5), ((4.5, 0, 3), (1.5, 0, -8))),
                      L: at(guard(), (2.75, -4.5), ((3.75, 0, -1.5), (2.25, 0, -7.5)))}, lead=LEAD)
    plant(a, ff)
    cape_follow(a, 1.5)
    smear(a, [(h, "z")])
    rune_pattern(a, runes(m, "sword"), [("guard", 0.0, h + 0.1, None)])


def rising_cut(m):
    """Corte ascendente (R3 da reforma, contra quem pula): afunda a guarda com a lâmina baixa atrás do quadril direito,
    dá o passo e corta de baixo para cima em diagonal, da direita dele para a esquerda, subindo na ponta dos pés; o
    impacto (RISING['hit']) alcança quem está no ar. A raiz anda um passo (root motion). Runas: piscam três vezes."""
    R_ = RISING
    L, lo, h = R_["L"], R_["low"], R_["hit"]
    a = m.anim("rising_cut", L)
    G = guard()
    low = pose((-12, -45, 0), (0, -4.0, 0.5), (-14, -10, 0), (12, 45, 0), arm(-28, 28, 30, 35), larm(25, -35, 30))
    rise = pose((8, 38, 0), (0, 0.0, -1.0), (10, 18, 0), (-18, -32, 0), arm(140, -30, 10, -12), larm(-45, -55, 20))
    # a sobra só no tronco e na cabeça (o braço passando do alto virava a lâmina de lado, para trás)
    after = over(low, rise, 0.10, bones=("body", "chest", "head"))
    ff = posekeys(a, {0.0: at(G, 0.0, ((1, 0, 3), (-0.5, 0, -3))),
                      lo: (at(low, -1.0, ((1, 0, 3), (-0.5, 0, -5))), "windup"),
                      h: (at(rise, -3.0, ((1, 0, 3), (-0.5, 0, -8.5))), "easeInCubic"),
                      h + 0.07: (at(after, -3.3, ((1, 0, 3), (-0.5, 0, -8.5))), "snap"),
                      0.80: at(mixp(rise, G, 0.4), -4.0, ((1, 0, -0.5), (-0.5, 0, -8.5))),
                      L: at(G, -4.0, ((1, 0, -1.0), (-0.5, 0, -7.0)))}, lead=LEAD)
    plant(a, ff, reg=0.06)
    cape_follow(a, 1.6)
    smear(a, [(h, "z")])
    rune_pattern(a, runes(m, "sword"), [("blink", lo - 0.1, h, None)])
    return a


def guard_broken(m):
    """A espada é jogada para cima, ele é empurrado para trás e recua cambaleando, um pé de cada vez, com o braço
    aberto: a janela de 1,2 s. O recuo é da animação (root motion)."""
    L = GBROKEN_LEN
    a = m.anim("guard_broken", L)
    P = guard_high()
    del P["_feet"]
    flung = pose((12, -10, 0), (0, -0.8, 1.0), (14, 0, 0), (-14, 10, 0), arm(172, 35, -5, 10), larm(-30, -70, 10))
    stagger = pose((6, -15, 4), (0, -1.8, 0.5), (8, -5, 0), (-6, 15, 0), arm(150, 45, 10, 0), larm(-20, -60, 20))
    ff = posekeys(a, {0.0: at(P, 0.0, ((1.5, 0, 3), (-1, 0, -3))),
                      0.12: (at(flung, 2.0, ((1.5, 0, 3), (-1, 0, -3))), "hit"),
                      0.30: at(stagger, 4.5, ((2, 0, 11), (-1, 0, -3))),
                      0.55: at(stagger, 7.0, ((2, 0, 11), (-1, 0, 9.5))),
                      0.85: at(stagger, 7.5, ((2, 0, 11), (-1, 0, 9.5))),
                      L: at(guard(), 8.0, ((1, 0, 11), (-0.5, 0, 5)))})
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
    smear(a, [(P_["hit"], "y")], fall=(P_["hit"] - 0.30, P_["hit"]))
    rune_pattern(a, runes(m, "sword"), [("strobe", P_["jump"], P_["hit"], None)])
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
    smear(a, dashes=[(P_["push"], P_["dash1"])])
    rune_pattern(a, runes(m, "sword"), [("strobe", 0.0, P_["cut"], None)])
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
    smear(a, dashes=[C["d1"], C["d2"]])
    shade_echo(a, ECHO)
    # ela corta junto da primeira linha e, no estouro do X, bate as garras e a espada no chão (o X acende)
    shade_act(a, [(a1 + ECHO, "cut"), (C["boom"], "slam")])
    rune_pattern(a, runes(m, "sword"), [("center", 0.45, C["boom"], None)])
    rune_pattern(a, runes(m, "shade_sword"), [("center", 0.45 + ECHO, C["boom"], None)])


def fissure(m):
    """Ergue a espada com as duas mãos (o corpo sobe na ponta do pé de trás), dá um passo e crava à frente (3 fendas
    em FISSURE['hit']); a sombra crava a dela 0,5 s depois (mais 3 fendas)."""
    F = FISSURE
    L = F["L"]
    a = m.anim("fissure", L)
    G = guard()
    raise_ = pose((-4, 0, 0), (0, 0.2, 0.8), (10, 0, 0), (-8, 0, 0), arm(172, -10, 10, 0), larm(172, 12, 10))
    stab = pose((0, 0, 0), (0, -5.0, 0.0), (-35, 0, 0), (30, 0, 0), arm(55, -10, 0, -110), larm(55, 12, 0))
    f0 = ((1, 0, 3), (-0.5, 0, -3))
    f1 = ((1, 0, 3), (-1.5, 0, -8))
    ff = posekeys(a, {0.0: at(G, 0.0, f0), F["hit"] - 0.22: (at(raise_, 0.5, f0), "windup"),
                      F["hit"] - 0.10: (at(raise_, 0.5, f0), "out"),
                      F["hit"]: (at(stab, -3.0, f1), "easeInCubic"),
                      F["hit"] + 0.05: (at(over(raise_, stab, 0.06), -3.2, f1), "snap"),
                      F["shade"] + 0.15: at(stab, -3.2, f1),
                      L: at(G, -4.0, ((1, 0, -1), (-0.5, 0, -7)))}, lead=LEAD)
    plant(a, ff)
    cape_follow(a, 1.6)
    smear(a, [(F["hit"], "y")])
    # a sombra crava a dela com as duas mãos, golpe próprio (o eco copiado do gesto dele deixava a lâmina dela
    # apontada para trás: a espada dela repousa pendendo, não em guarda): sobe as duas mãos acima do elmo enquanto
    # ele crava, e desce em bote com a ponta à frente e para baixo
    s = F["shade"]
    rest = {"shade_arm_r": {"rot": V(0, 0, 0)}, "shade_forearm_r": {"rot": V(0, 0, 0)},
            "shade_sword": {"rot": V(0, 0, 0)}, "shade_arm_l": {"rot": V(0, 0, 0)},
            "shade_forearm_l": {"rot": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)}}
    up = {"shade_arm_r": {"rot": V(165, 0, -12)}, "shade_forearm_r": {"rot": V(20, 0, 0)},
          "shade_sword": {"rot": V(30, 0, 0)}, "shade_arm_l": {"rot": V(165, 0, 14)},
          "shade_forearm_l": {"rot": V(25, 0, 0)}, "shade_body": {"rot": V(14, 0, 0)}}
    down = {"shade_arm_r": {"rot": V(72, 0, -8)}, "shade_forearm_r": {"rot": V(-10, 0, 0)},
            "shade_sword": {"rot": V(10, 0, 0)}, "shade_arm_l": {"rot": V(70, 0, 22)},
            "shade_forearm_l": {"rot": V(15, 0, 0)}, "shade_body": {"rot": V(-18, 0, 0)}}
    sink = edit(down, shade_arm_r={"rot": V(62, 0, -8)}, shade_arm_l={"rot": V(60, 0, 22)},
                shade_body={"rot": V(-22, 0, 0)})
    posekeys(a, {0.0: rest, F["hit"] - 0.05: rest, s - 0.14: (up, "windup"), s - 0.06: (up, "out"),
                 s: (down, "easeInCubic"), s + 0.06: (sink, "snap"), s + 0.25: (sink, "inout"), L: (rest, "inout")})
    shade_act(a, [(s, "slam2")])
    rune_pattern(a, runes(m, "sword"), [("tip", F["hit"] - 0.5, F["hit"], None)])
    rune_pattern(a, runes(m, "shade_sword"), [("tip", s - 0.5, s, None)])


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
    # trancos dela: as garras rompendo o chão atrás dele (as costas arqueiam) e o agarrão quando ela se iça nele
    a.add("chest", "rot", lambda t: V(9 * pulse(t, Pz["tear"] - 0.02, Pz["tear"] + 0.06, Pz["tear"] + 0.12,
                                                Pz["tear"] + 0.45)
                                      + 7 * pulse(t, Pz["pool"] - 0.06, Pz["pool"] + 0.04, Pz["rise"] - 0.3,
                                                  Pz["rise"]), 0, 0))
    a.add("body", "pos", lambda t: V(0, 0, 0.8 * pulse(t, Pz["pool"] - 0.06, Pz["pool"] + 0.04, Pz["rise"] - 0.3,
                                                         Pz["rise"])))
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
    # erguido, ele se debate (tremor que cresce até o rompimento, a cabeça sacode); de joelhos, o peito arfa
    a.add("body", "rot", lambda t: V(0, 0, 5 * math.sin(TAU * t * 7) * pulse(t, 0.8, 1.45, 1.55, 1.65)))
    a.add("head", "rot", lambda t: V(4 * math.sin(TAU * t * 9), 5 * math.sin(TAU * t * 6 + 1), 0)
          * pulse(t, 0.8, 1.4, 1.55, 1.7))
    a.add("arm_r", "rot", lambda t: V(0, 0, 8 * math.sin(TAU * t * 8 + 2)) * pulse(t, 0.8, 1.4, 1.55, 1.65))
    a.add("chest", "rot", lambda t: V(5 * math.sin(TAU * (t - 1.75) / 0.7), 0, 0) * pulse(t, 1.75, 1.95, 2.6, 3.1))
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


# ---- o fim (parecer 2026-12-25: a espada aparecia cravada e a fita era um desenho caindo)
# Ela é arrancada das costas dele (tranco), ele cambaleia com a ponta da espada de bengala, junta as duas mãos no punho,
# ergue e CRAVA com o corpo inteiro (um joelho cai junto). Tenta se levantar pela espada, não consegue, cai nos dois
# joelhos pendurado nela. A fita se desata do punho, cai planando diante do rosto dele, e a mão esquerda vai buscá-la e
# não alcança. A espada, da hora em que as mãos a pegam, tem caminho PRÓPRIO no mundo (as mãos vão até ela por IK): por
# isso ela não patina no chão quando o corpo cai.
END = dict(tear=0.14, cane=0.46, grab=1.18, high=1.46, plunge=1.60, knee=1.96, rise=2.36, fall=2.62, slip=2.80,
           untie=1.49, reach=4.45, L=5.4)
SWORD_TIP = (6.0, -10.25, 0.0)
SWORD_HAND = (6.0, 11.0, 0.0)
SWORD_HAND_L = (6.0, 15.0, 0.0)
END_GRIP = 1.75                              # as mãos sobem no punho: a guarda em cruz e o nó da fita ficam à vista
SINK = 3.5                                   # quanto a lâmina entra no chão
PLANTED = (1.5, -SINK, -10.5)                # a ponta, no mundo do modelo
# a fita solta: tiras de carta, uma por osso. 2026-12-27: com 1,5 px de largura e rente ao chão ninguém a via (a laje
# partida em estrela desenha por cima do que está a menos de 0,02 bloco do piso); dobrou de largura e pousa em ondas altas
FITA_N, FITA_SEG, FITA_W = 7, 2.0, 3.0
FITA_REST = (-4.5, 0.0, -15.5)               # onde ela pousa


def euler_near(R, prev=None):
    """Matriz de rotação -> ângulos da autoria (rot3: Z, depois Y, depois X), na volta mais próxima de `prev`."""
    y = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    x, z = math.atan2(R[2, 1], R[2, 2]), math.atan2(R[1, 0], R[0, 0])
    e = np.degrees([x, y, z])
    if prev is None:
        return e
    alt = np.array([e[0] + 180.0, 180.0 - e[1], e[2] + 180.0])
    best = None
    for c in (e, alt):
        c = c + 360.0 * np.round((prev - c) / 360.0)
        if best is None or np.abs(c - prev).sum() < np.abs(best - prev).sum():
            best = c
    return best


def _quat(R):
    w = math.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = math.sqrt(max(0.0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = math.sqrt(max(0.0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2
    z = math.sqrt(max(0.0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    return np.array([w, math.copysign(x, R[2, 1] - R[1, 2]), math.copysign(y, R[0, 2] - R[2, 0]),
                     math.copysign(z, R[1, 0] - R[0, 1])])


def slerp3(A, B, u):
    """Mistura duas rotações (matrizes 3x3) pelo caminho mais curto."""
    p, q = _quat(A), _quat(B)
    d = float(p @ q)
    if d < 0:
        q, d = -q, -d
    if d > 0.9995:
        r = p + (q - p) * u
    else:
        th = math.acos(min(1.0, d))
        r = (math.sin((1 - u) * th) * p + math.sin(u * th) * q) / math.sin(th)
    w, x, y, z = r / np.linalg.norm(r)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def path(frames, t):
    """Caminho por quadros {t: (vetor, ease)}: o ease molda o trecho que TERMINA no quadro."""
    ts = sorted(frames)
    if t <= ts[0]:
        return V(*frames[ts[0]][0])
    for p, q in zip(ts, ts[1:]):
        if t <= q:
            u = (t - p) / (q - p)
            e = frames[q][1]
            u = {"in": u ** 2.6, "out": 1 - (1 - u) ** 2.4, "lin": u}.get(e, smooth(u))
            return V(*frames[p][0]) + (V(*frames[q][0]) - V(*frames[p][0])) * u
    return V(*frames[ts[-1]][0])


def shiver(t, seed=0.0):
    """Tremor de braço cansado, -1 a 1 (sem repetir em período curto)."""
    return 0.6 * math.sin(TAU * 11.3 * t + seed) + 0.4 * math.sin(TAU * 17.9 * t + 2.1 * seed)


def end_sword(t):
    """A espada no mundo durante o fim: (ponta, rotação). Rotação zero = lâmina a prumo, a guarda em cruz de frente
    para quem o derrotou. rot X + = o pomo cai para o lado dele."""
    E = END
    tip = path({E["cane"]: ((8.5, 0.0, -13.0), None), 0.80: ((7.5, 0.0, -16.5), "out"),
                1.02: ((3.5, 3.0, -12.0), None), E["grab"]: ((0.8, 6.2, -9.6), None),
                E["high"]: ((0.6, 7.8, -9.2), "out"), E["plunge"]: (PLANTED, "in")}, t)
    rx = path({E["cane"]: ((44, 0, 6), None), 0.80: ((50, 0, 5), "out"), 1.02: ((26, 0, 2), None),
               E["grab"]: ((11, 0, 0), None), E["high"]: ((17, 0, 0), "out"), E["plunge"]: ((-2, 0, 0), "in"),
               E["knee"]: ((2, 0, 0), None), E["rise"]: ((-5, 0, 1.5), None), E["fall"]: ((10, 0, -2), "in"),
               2.76: ((13, 0, -3), "out"), 3.05: ((8, 0, -2), None), E["L"]: ((8, 0, -2), None)}, t)
    if E["grab"] - 0.05 < t < E["plunge"]:                       # segura no alto, tremendo
        k = smooth((t - E["grab"] + 0.05) / 0.15)
        rx = rx + V(0.9 * shiver(t), 0, 0.9 * shiver(t, 1.3)) * k
        tip = tip + V(0.12 * shiver(t, 2.0), 0.15 * shiver(t, 0.7), 0) * k
    if t >= E["plunge"]:                                         # a lâmina vibra cravada
        d = t - E["plunge"]
        rx = rx + V(5.0 * math.exp(-7 * d) * math.sin(TAU * 8.5 * d), 0, 2.4 * math.exp(-6 * d) * math.sin(TAU * 7 * d))
        k = pulse(t, 2.02, 2.2, E["rise"] + 0.06, E["fall"])
        rx = rx + V(0.8 * shiver(t), 0, 0.9 * shiver(t, 1.3)) * k
    return tip, rx


def end_sword_matrix(t):
    from forge.core import rot3
    tip, rx = end_sword(t)
    turn = rot3((0.0, 90.0, 0.0))                                # o fio da lâmina na largura do corpo
    yaw = rot3((0.0, 24.0 * (1 - smooth((t - 0.8) / 0.38)), 0.0))
    R = rot3(rx) @ yaw @ turn
    M = np.eye(4)
    M[:3, :3] = R
    if t >= END["plunge"]:                                       # inclina em volta do ponto em que entra no chão
        G = V(tip[0], 0.0, tip[2])
        M[:3, 3] = G - R @ (V(*SWORD_TIP) + V(0, SINK, 0))
    else:
        M[:3, 3] = tip - R @ V(*SWORD_TIP)
    return M


END_FEET = {                                 # lado: {t: ((deslocamento, ponta do pé), ease)}; -90 = o peito do pé no chão
    "r": {0.0: ((1.0, 0, 3.0, 0), None), 0.10: ((1.0, 0, 3.0, 0), None), 0.24: ((1.6, 0, 4.6, 0), "out"),
          0.62: ((1.6, 0, 4.6, 0), None), 0.74: ((1.5, 1.2, 3.2, -25), None), 0.88: ((1.4, 0, 1.6, 0), "in"),
          1.46: ((1.4, 0, 1.6, 0), None), 1.60: ((1.3, 0.8, 2.0, -72), "in"), 1.96: ((1.3, 0.9, 2.0, -78), None),
          2.36: ((1.3, 0.4, 2.0, -55), None), 2.62: ((1.2, 1.0, 1.2, -88), "in"), 9.0: ((1.2, 1.0, 1.2, -88), None)},
    "l": {0.0: ((-0.5, 0, -3.0, 0), None), 0.24: ((-0.5, 0, -3.0, 0), None), 0.35: ((-0.8, 2.0, -5.4, 14), None),
          0.46: ((-1.0, 0, -7.4, 0), "in"), 1.48: ((-1.0, 0, -7.4, 0), None), 1.54: ((-1.1, 0.9, -8.0, 10), None),
          1.60: ((-1.2, 0, -8.6, 0), "in"), 2.44: ((-1.2, 0, -8.6, 0), None), 2.54: ((-1.3, 0.8, -4.0, -40), None),
          2.64: ((-1.3, 1.0, 0.7, -88), "lin"), 9.0: ((-1.3, 1.0, 0.7, -88), None)},
}


def end_feet(t, side):
    v = path(END_FEET[side], t)
    return v[:3], float(v[3])


def end_frames():
    """Os quadros do corpo. O braço direito (e o esquerdo de `grab` em diante) seguem a espada por IK; os ângulos
    daqui só dizem para que lado o cotovelo dobra."""
    E = END
    B = lambda body, pos, chest, head, ar, al, fr=30, fl=30: {
        "body": {"rot": V(*body), "pos": V(*pos)}, "chest": {"rot": V(*chest)}, "head": {"rot": V(*head)},
        "arm_r": {"rot": V(*ar)}, "forearm_r": {"rot": V(fr, 0, 0)}, "sword": {"rot": V(-25, 0, -10)},
        "arm_l": {"rot": V(*al)}, "forearm_l": {"rot": V(fl, 0, 0)}}
    last = B((-5, 0, 0), (0, -7.0, 0.2), (-31, 13, -7), (-24, 14, 4), (75, 0, -10), (62, 0, 4), 25, 12)
    return last, {
        0.0: tired_guard(),
        E["tear"]: (B((13, -14, 0), (0, -0.9, 2.4), (20, -6, 5), (26, 8, 8), (2, 0, 30), (-34, 0, -46), 18, 34), "out"),
        0.27: (B((6, -14, -3), (0, -1.6, 1.0), (4, 2, 2), (10, 6, -6), (12, 0, 24), (-10, 0, -40), 20, 40), None),
        E["cane"]: (B((-15, -10, -5), (0.4, -3.2, -2.4), (-22, 8, 5), (-16, 4, -9), (30, 0, 12), (24, 0, -30), 24, 30),
                    "in"),
        0.60: (B((-13, -4, -3), (0.5, -3.6, -2.8), (-20, 6, 3), (-20, 2, -6), (34, 0, 12), (14, 0, -26), 24, 34), "out"),
        0.86: (B((-6, 4, 3), (0.2, -2.6, -2.6), (-13, -4, -3), (-10, -4, 5), (46, 0, 4), (34, 0, -8), 34, 42), None),
        E["grab"]: (B((3, 0, 0), (0, -1.4, -2.4), (6, 0, 0), (4, 0, 0), (78, 0, -12), (84, 0, 12), 48, 48), None),
        E["high"]: (B((7, 0, 0), (0, -0.7, -1.9), (12, 0, 0), (-4, 0, 2), (92, 0, -12), (98, 0, 12), 40, 40), "out"),
        E["plunge"]: (B((-13, 0, 0), (0, -4.6, -3.0), (-30, 0, 0), (-10, 0, 0), (66, 0, -12), (72, 0, 12), 40, 40), "in"),
        1.70: (B((-15, 0, 0), (0, -5.0, -3.2), (-35, 0, 0), (-24, 0, 0), (66, 0, -12), (72, 0, 12), 50, 50), "out"),
        E["knee"]: (B((-6, 0, 0), (0, -4.0, -2.8), (-19, 0, 2), (-22, 0, 3), (70, 0, -12), (76, 0, 12), 46, 46), None),
        2.12: (B((-7, 0, 0), (0, -4.0, -2.9), (-22, 0, 2), (-18, 0, 2), (70, 0, -12), (76, 0, 12), 50, 50), None),
        E["rise"]: (B((-11, 0, -2), (0.4, -2.5, -3.4), (-12, 0, -3), (6, 0, -4), (62, 0, -12), (68, 0, 12), 30, 30), None),
        2.43: (B((-11, 0, -2), (0.4, -2.4, -3.4), (-11, 0, -3), (8, 0, -4), (62, 0, -12), (68, 0, 12), 30, 30), None),
        E["fall"]: (B((-3, 0, 2), (0, -7.0, 0.0), (-20, 0, 3), (-16, 0, 6), (88, 0, -10), (94, 0, 10), 18, 18), "in"),
        2.74: (B((-3, 0, 2), (0, -7.4, 0.2), (-31, 0, 4), (-34, 0, 8), (92, 0, -10), (92, 0, 6), 20, 18), "out"),
        3.05: (B((-3, 0, 1), (0, -7.0, 0.2), (-22, 2, 3), (-30, 0, 6), (84, 0, -10), (20, 0, -4), 20, 14), None),
        3.45: (B((-3, 0, 1), (0, -7.0, 0.2), (-20, 3, 2), (-14, 8, 4), (82, 0, -10), (16, 0, -4), 20, 14), None),
        3.95: (B((-3, 0, 0), (0, -7.0, 0.2), (-23, 7, -2), (-18, 14, 3), (80, 0, -10), (24, 0, -2), 22, 16), None),
        E["reach"]: (B((-6, 0, 0), (0, -6.9, 0.0), (-36, 15, -9), (-6, 14, 2), (74, 0, -10), (74, 0, 6), 26, 6), None),
        4.62: (B((-6, 0, 0), (0, -6.9, 0.0), (-37, 15, -9), (-8, 14, 2), (74, 0, -10), (74, 0, 6), 26, 6), None),
        4.95: (B((-5, 0, 0), (0, -7.0, 0.2), (-32, 13, -7), (-22, 14, 4), (75, 0, -10), (62, 0, 4), 25, 12), "in"),
        E["L"]: last,
    }


def end_hands(a, sword_w, left, clock=lambda t: t):
    """A espada no caminho dela e as mãos no punho: guarda a matriz de cada quadro, resolve os braços até ela e só então
    põe a espada na mão (local = inversa do antebraço vezes a espada no mundo).
    sword_w(t): 0 = a espada segue o braço, 1 = segue end_sword. left(t, M) -> (ponto no mundo, peso). clock: em que
    instante do fim a espada está (o laço `defeated` fica parado no último)."""
    from forge.core import rot3
    fk = FK(a.m)
    chain = fk.chain("sword")
    W = {}

    def grab(anim, ts, data):
        for i, t in enumerate(ts):
            pose = {k: v[i][1] for k, v in data.items()}
            A, w = fk.mat(chain, pose), sword_w(t)
            if w > 0:
                S = end_sword_matrix(clock(t))
                M = np.eye(4)
                M[:3, :3] = slerp3(A[:3, :3], S[:3, :3], w)
                g = V(*SWORD_HAND) + V(0, END_GRIP * w, 0)
                h0, h1 = (A @ np.r_[SWORD_HAND, 1.0])[:3], (S @ np.r_[g, 1.0])[:3]
                M[:3, 3] = h0 + (h1 - h0) * w - M[:3, :3] @ g
                A = M
            W[t] = A
        return data

    def put(anim, ts, data):
        rest, piv = V(*a.m.bones["sword"].rot), V(*a.m.bones["sword"].pivot)
        rot = data.setdefault(("sword", "rotation"), [(t, np.zeros(3)) for t in ts])
        pos = data.setdefault(("sword", "position"), [(t, np.zeros(3)) for t in ts])
        prev = None
        for i, t in enumerate(ts):
            if sword_w(t) <= 0:
                prev = rot[i][1] + rest
                continue
            pose = {k: v[i][1] for k, v in data.items()}
            L = np.linalg.inv(fk.mat(chain[:-1], pose)) @ W[t]
            prev = euler_near(L[:3, :3], prev)
            rot[i] = (t, prev - rest)
            pos[i] = (t, (L @ np.r_[piv, 1.0])[:3] - piv)
        return data

    a.post.append(grab)
    at_hand = lambda t: ((W[t] @ np.r_[V(*SWORD_HAND) + V(0, END_GRIP * sword_w(t), 0), 1.0])[:3], None,
                         1.0 if sword_w(t) > 0 else 0.0)

    def at_left(t):
        p, w = left(t, W[t])
        return p, None, w
    arms = []
    for s, x, fn in (("r", 6.0, at_hand), ("l", -6.0, at_left)):
        arms.append(dict(chain=[f"arm_{s}", f"forearm_{s}"], target=fn, end=(x, 11.0, 0.0), base=(0.0, 0.0, 0.0),
                         dofs=[(f"arm_{s}", "rot", 0), (f"arm_{s}", "rot", 1), (f"arm_{s}", "rot", 2),
                               (f"forearm_{s}", "rot", 0)],
                         limits={(f"forearm_{s}", "rot", 0): (-6.0, 135.0)}))
    leg_ik(a, arms, reg=0.05)
    a.post.append(put)


def end_left(t, M):
    """A mão esquerda: no punho até ele cair, escorrega pela lâmina, pende, vai buscar a fita e não alcança."""
    E = END
    hilt = (M @ np.r_[SWORD_HAND_L, 1.0])[:3]
    if t < E["slip"] - 0.08:
        return hilt, smooth((t - 0.80) / (E["grab"] - 0.84))
    P = {E["slip"] - 0.08: (tuple(hilt), None), 2.92: ((-1.0, 11.5, -9.0), "in"), 3.08: ((-5.4, 4.0, -5.6), "in"),
         3.22: ((-6.2, 3.4, -4.0), "out"), 3.36: ((-6.0, 3.3, -4.8), None), 3.95: ((-6.0, 3.3, -4.8), None),
         E["reach"]: ((-5.2, 4.2, -11.4), None), 4.62: ((-5.2, 4.0, -11.5), None),
         4.82: ((-5.4, 2.2, -10.2), "in"), E["L"]: ((-5.4, 2.2, -10.2), None)}
    p = path(P, t)
    k = pulse(t, 4.0, E["reach"], 4.62, 4.80)
    return p + V(0.10 * shiver(t), 0.16 * shiver(t, 1.1), 0) * k, 1.0


def fall_of_ribbon():
    """A fita de verdade: uma tira de FITA_N gomos simulada (gravidade, ar que segura muito mais a face que o fio, o chão
    que a amassa), do punho até o chão. Simula no plano (avanço, altura) e gira o plano devagar no mundo. Devolve
    fn(t) -> lista de (centro, rotação, visível) por gomo."""
    n, seg = FITA_N + 1, FITA_SEG
    t0, free = END["untie"] - 0.24, 3                            # ela já pende 3 gomos do nó; o resto escorrega do punho
    dt, steps = 1 / 900.0, int((END["L"] - (END["untie"] - 0.24)) * 900) + 2
    x = np.zeros((n, 2))                                         # nó 0 = junto do punho
    knot = lambda t: (end_sword_matrix(t) @ np.r_[7.25, 11.0, 0.0, 1.0])[:3]
    K0 = knot(t0)
    x[:, 1] = K0[1]
    out = n - 1 - free                                           # nós ainda enrolados (0..out ficam no punho)
    x[out:, 1] = K0[1] - np.arange(n - out) * seg
    v = np.zeros_like(x)
    g, kn, kt = 120.0, 14.0, 10.0
    tape = []
    paid = 0.0
    fold = V(0.90, 0.70, 2.10, 1.10, 0.65, 0.80, 2.40, 1.50)     # pousada, ela fica com ondas de pano (altura por nó)
    rest = np.full(n - 1, seg)
    for s in range(steps):
        t = t0 + s * dt
        K = knot(t)
        loose = t >= END["untie"]
        if not loose:                                            # escorrega: solta mais fita, cada vez mais depressa
            u = (t - t0) / (END["untie"] - t0)
            paid = (n - 1 - free) * u * u
            rest[:out] = seg * np.clip(paid - np.arange(out)[::-1], 0.0, 1.0)      # o gomo cresce para fora do punho
        else:
            rest[:] = seg
        k = max(0, int(math.ceil(out - paid)) - 1) if not loose else -1
        tan = np.zeros_like(x)
        tan[1:-1], tan[0], tan[-1] = x[2:] - x[:-2], x[1] - x[0], x[-1] - x[-2]
        tan /= np.maximum(np.linalg.norm(tan, axis=1), 1e-6)[:, None]
        nor = np.stack([-tan[:, 1], tan[:, 0]], 1)
        # um sopro que vai e vem, diferente em cada ponto da tira: é o que a faz virar em S em vez de cair reta
        i = np.arange(n)
        air = np.stack([24.0 * np.sin(TAU * 0.80 * (t - t0) + 0.55 * i) - 1.5 * x[:, 0].mean(),
                        9.0 * np.sin(TAU * 0.80 * (t - t0) + 0.55 * i + 1.9)], 1)
        rel = v - air * np.clip(x[:, 1:2] / 5.0, 0, 1)
        acc = -kn * (rel * nor).sum(1)[:, None] * nor - kt * (rel * tan).sum(1)[:, None] * tan
        acc[:, 1] -= g
        v += acc * dt
        q = x + v * dt
        for _ in range(14):
            d = q[1:] - q[:-1]
            r = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
            for par in (0, 1):                                   # pares e ímpares, para a correção não brigar
                e = d[par::2] * ((r[par::2] - rest[par::2]) / r[par::2])[:, None] * 0.5
                q[:-1][par::2] += e
                q[1:][par::2] -= e
                d = q[1:] - q[:-1]
                r = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
            d2 = q[2:] - q[:-2]                                  # ela não dobra em quina
            r2 = np.maximum(np.linalg.norm(d2, axis=1), 1e-6)
            e = d2 * (np.minimum(0.0, r2 - 0.84 * (rest[1:] + rest[:-1])) / r2)[:, None] * 0.10
            q[:-2] += e
            q[2:] -= e
            if k >= 0:
                q[:k + 1] = (0.0, K[1])
            q[:, 1] = np.maximum(q[:, 1], fold)
        v = (q - x) / dt
        low = q[:, 1] <= fold + 0.01
        v[low, 0] *= 0.97                                        # o chão segura
        if not loose:
            v[:k + 1] = 0.0
        x = q
        if s % 15 == 0:
            tape.append((t, x.copy(), max(0.0, out - paid) if not loose else 0.0))
    # tocou o chão: ela se desmancha até ficar estendida, com as ondas de pano (a simulação sozinha a deixa em pé, enrolada)
    touch = next(t for t, X, _ in tape if t > END["untie"] and X[:, 1].min() < 1.0)
    X = min(tape, key=lambda r: abs(r[0] - touch - 0.2))[1]
    lie = np.stack([X[:, 0].mean() + math.copysign(0.90 * seg, X[-1, 0] - X[0, 0]) * (np.arange(n) - (n - 1) / 2), fold], 1)
    first = np.argsort(np.argsort(X[:, 1]))                      # quem já está embaixo assenta primeiro
    for k, (t, X, h) in enumerate(tape):
        w = np.array([smooth((t - touch - 0.035 * j) / 0.42) for j in first])[:, None]
        tape[k] = (t, X * (1 - w) + lie * w, h)
    # o plano da tira vira e deriva até onde ela pousa
    mid = lie[:, 0].mean()
    land = touch + 0.25

    def at_time(t):
        j = min(range(len(tape)), key=lambda i: abs(tape[i][0] - t))
        _, X, hidden = tape[j]
        K = knot(max(t, t0)) if t < END["untie"] else knot(END["untie"])
        u = smooth((t - END["untie"]) / (land - END["untie"]))
        base = V(K[0], 0, K[2]) + (V(*FITA_REST) - V(K[0], 0, K[2])) * u
        al = math.radians(-8 + 62 * smooth((t - END["untie"] + 0.1) / (land - END["untie"])))
        w = V(math.cos(al), 0, math.sin(al))                     # a largura da fita
        fwd = V(-math.sin(al), 0, math.cos(al))                  # o avanço do plano
        segs = []
        for i in range(FITA_N):
            p, q = X[i], X[i + 1]
            P = [base + fwd * (o[0] - mid * u) + V(0, o[1], 0) for o in (p, q)]
            d = P[1] - P[0]
            r = float(np.linalg.norm(d))
            ax = -d / r if r > 1e-3 else V(0, 1, 0)
            nm = np.cross(w, ax)
            # no ar a tira torce em volta do próprio comprimento: a face pisca enquanto cai
            tw = math.radians(20 + 46 * math.sin(TAU * 0.9 * (t - t0) + 0.38 * i)) * (
                smooth((t - END["untie"]) / 0.25) * smooth(((P[0][1] + P[1][1]) / 2 - 0.8) / 3.0))
            wt = w * math.cos(tw) + nm * math.sin(tw)
            segs.append(((P[0] + P[1]) / 2, np.stack([wt, ax, np.cross(wt, ax)], 1), 0.0 if i + 0.7 <= hidden else 1.0))
        return segs
    return at_time


_RIBBON = {}


def ribbon_bones(a, hold=None):
    """Os ossos da fita solta: escondidos até ela se desatar, depois cada gomo no lugar da simulação. hold: instante
    parado (o laço `defeated`)."""
    sim = _RIBBON.setdefault("sim", None) or fall_of_ribbon()
    _RIBBON["sim"] = sim
    t0, L = END["untie"] - 0.24, a.length
    if hold is None:
        a.keys("fita", "scale", {0.0: 0, t0 - 0.02: (0, "step"), t0: (1, "step"), L: (1, "step")})
        a.keys(["ribbon", "ribbon_knot"], "scale", {0.0: 1, t0 - 0.02: (1, "step"), t0: (0, "step"), L: (0, "step")})
        n = int(round((L - t0) * 30))
        ts = [t0 + (L - t0) * i / n for i in range(n + 1)]
    else:
        a.keys("fita", "scale", {0.0: 1, L: 1})
        a.keys(["ribbon", "ribbon_knot"], "scale", {0.0: 0, L: 0})
        ts = [0.0, L]
    prev = [None] * FITA_N
    for t in ts:
        for i, (c, R, on) in enumerate(sim(hold if hold is not None else t)):
            b = f"fita_{i}"
            e = euler_near(R, prev[i])
            prev[i] = e
            a.key(b, "rot", t, e, "linear")
            a.key(b, "pos", t, c - V(*a.m.bones[b].pivot), "linear")
            if hold is None:
                a.key(b, "scale", t, on, "step")


def no_loose_ribbon(m):
    """A fita solta só existe no fim: em toda outra animação principal ela tem escala 0 (e, parada, mora dentro do
    peito)."""
    for name, a in m.anims.items():
        if name not in ("kneel", "defeated") and not name.startswith("phase"):
            a.keys("fita", "scale", {0.0: 0, a.length: 0})


def kneel(m):
    """Fim: ver o bloco END. Termina parado; o laço 'defeated' segura a pose, com a fita no chão."""
    L = KNEEL_LEN
    a = m.anim("kneel", L, fps=40)
    _, frames = end_frames()
    posekeys(a, {t: ({k: v for k, v in (P[0] if isinstance(P, tuple) else P).items() if k != "_feet"},
                     (P[1] if isinstance(P, tuple) else None) or "inout") for t, P in frames.items()})
    k = lambda t: pulse(t, 1.1, 1.25, END["high"], END["plunge"]) + pulse(t, 2.05, 2.2, 2.44, END["fall"])
    a.add("chest", "rot", lambda t: V(0.9 * shiver(t, 0.4), 0, 0.7 * shiver(t, 1.9)) * k(t))
    a.add("head", "rot", lambda t: V(0.8 * shiver(t, 2.4), 0.6 * shiver(t, 0.9), 0) * k(t))
    plant(a, None, fn=end_feet, reg=0.05)
    cape_follow(a, 1.4)
    end_hands(a, lambda t: smooth((t - 0.27) / 0.19), end_left)
    ribbon_bones(a)


def defeated(m):
    """O laço do fim: a última pose do kneel, a respiração curta que resta, a fita parada."""
    a = m.anim("defeated", 4.0, loop=True)
    P, _ = end_frames()
    posekeys(a, {0.0: P, 4.0: P})
    breathe(a, 4.0, 0.9, 1)
    plant(a, None, fn=lambda t, s: end_feet(KNEEL_LEN, s), reg=0.05)
    end_hands(a, lambda t: 1.0, lambda t, M: end_left(KNEEL_LEN, M), clock=lambda t: KNEEL_LEN)
    ribbon_bones(a, hold=KNEEL_LEN)


# --- controlador de fase (por cima do corpo): a sombra aparece, ondula e se solta
shade_wave = FS.shade_wave          # a onda da sombra mora no kit dela


def enveloped(a, env, fn):
    """Chama fn() (que acrescenta camadas, como shade_wave) e multiplica as camadas NOVAS por env(t): a onda some
    num instante marcado (a sombra para na pose de repouso para virar a entidade sem pulo)."""
    before = {k: len(tr.layers) for k, tr in a.tracks.items()}
    fn()
    for k, tr in a.tracks.items():
        for i in range(before.get(k, 0), len(tr.layers)):
            f = tr.layers[i]
            tr.layers[i] = (lambda t, f=f: np.asarray(f(t), float) * env(t))


def phase_anims(m):
    a = m.anim("phase1", 2.0, loop=True)
    a.keys("shade_root", "scale", {0.0: 0, 2.0: 0})
    MAC.phase_keys(a, "phase1")

    # --- a entrada (1 -> 2): ela SOBE DO CHÃO atrás dele, sempre do mesmo tamanho (a escala achatada da poça lia
    # "tosca, mudando de tamanho", parecer R2). Começa toda enterrada (o chão a esconde, no jogo e na folha); as
    # garras e as pontas dos chifres rompem o chão primeiro (tear), ela crava as garras atrás dele e se iça
    # encurvada, a cabeça olhando para cima (drip, pool), agarra as costas dele e sobe de vez (rise), e endireita
    # no tranco dele com um grito mudo (snap)
    Pz = POSSESSION
    L = Pz["L"]
    tear, drip, pool = Pz["tear"], Pz["drip"], Pz["pool"]
    rise, snap = Pz["rise"], Pz["snap"]
    DEEP = -66.0                                 # toda embaixo do chão (o chifre mais alto fica abaixo de 0)
    a = m.anim("phase_break2", L)
    a.keys("shade_root", "scale", {0.0: V(1, 1, 1), L: V(1, 1, 1)})
    # z: ela fica ATRÁS dele; o encurvar leva o tronco para a frente, a raiz recua para compensar
    a.keys("shade_root", "pos", {0.0: V(0, DEEP, 14), tear - 0.08: V(0, DEEP, 14),
                                 tear + 0.14: (V(0, -50, 14), "snap"), drip: (V(0, -44, 12), "out"),
                                 pool: (V(0, -30, 8), "inout"), rise: (V(0, -7, 3), "out"),
                                 snap: (V(0, 1.5, 0), "hit"), snap + 0.18: (V(0, 0, 0), "settle"), L: V(0, 0, 0)})
    # a garra esquerda rompe o chão primeiro, crava e puxa; na subida as duas pousam nos ombros dele; no tranco abrem
    a.keys("shade_arm_l", "rot", {0.0: V(175, 0, -12), tear - 0.08: V(175, 0, -12),
                                  tear + 0.14: (V(168, 0, -28), "snap"), drip: (V(140, 0, -18), "inout"),
                                  pool: (V(105, 0, -12), "inout"), rise: (V(32, 0, -4), "out"),
                                  snap: (V(-10, 0, -45), "hit"), snap + 0.3: (V(4, 0, -6), "settle"), L: V(0, 0, 0)})
    # a direita segura a espada: vem arrastada atrás e embaixo (a lâmina não rompe o chão antes dela)
    a.keys("shade_arm_r", "rot", {0.0: V(-30, 0, 18), pool: (V(-20, 0, 22), "inout"), rise: (V(28, 0, 4), "out"),
                                  snap: (V(-10, 0, 40), "hit"), snap + 0.3: (V(4, 0, 6), "settle"), L: V(0, 0, 0)})
    for s_ in ("l", "r"):
        a.keys(f"shade_forearm_{s_}", "rot", {0.0: V(-20, 0, 0), tear + 0.14: (V(-10, 0, 0), "snap"),
                                              drip: (V(35, 0, 0), "inout"), pool: (V(60, 0, 0), "inout"),
                                              rise: (V(60, 0, 0), "out"), snap: (V(-25, 0, 0), "hit"),
                                              L: V(0, 0, 0)})
    a.keys("shade_body", "rot", {0.0: V(-28, 0, 0), drip: (V(-30, 0, 0), "inout"), pool: (V(-24, 6, 0), "inout"),
                                 rise: (V(-10, -4, 0), "out"), snap: (V(10, 0, 0), "hit"), snap + 0.3: (V(-2, 0, 0), "settle"),
                                 L: V(0, 0, 0)})
    a.keys("shade_neck", "rot", {0.0: V(30, 0, 0), pool: (V(28, -10, 6), "inout"), rise: (V(14, 8, -4), "out"),
                                 snap: (V(-14, 0, 0), "hit"), snap + 0.3: (V(4, 0, 0), "settle"), L: V(0, 0, 0)})
    a.keys("shade_head", "rot", {0.0: V(0, 0, 0), snap - 0.1: V(0, 0, 0), snap: (V(18, 0, 0), "hit"),
                                 L: (V(0, 0, 0), "inout")})
    a.keys("shade_jaw", "rot", {0.0: V(0, 0, 0), rise: V(4, 0, 0), snap: (V(34, 0, 0), "hit"),
                                snap + 0.45: (V(6, 0, 0), "inout"), L: V(0, 0, 0)})
    # garras abertas ao romper o chão, cravadas (fechadas) no içar
    for s_ in ("l", "r"):
        claws = [f"shade_claw_{s_}{j}_{i}" for j in range(1, 5) for i in range(1, 4)]
        a.add(claws, "rot", lambda t, i: V(-25 * pulse(t, tear - 0.1, tear + 0.1, drip - 0.1, drip + 0.05)
                                           + 30 * pulse(t, drip, pool - 0.1, rise - 0.2, rise), 0, 0))
    # ela se debate ao sair (tremor que cresce no içar e some no tranco)
    a.add("shade_root", "rot", lambda t: V(3 * math.sin(TAU * t * 7), 0, 4 * math.sin(TAU * t * 9 + 1))
          * pulse(t, tear, pool, rise, snap))
    shade_wave(a, L, 1.2)
    MAC.phase_keys(a, "break2", burst=snap, end=L)

    a = m.anim("phase2", 2.8, loop=True)
    shade_wave(a, 2.8)
    MAC.phase_keys(a, "phase2")

    # --- a separação (2 -> 3): ela o agarra por cima dos ombros e o ergue, puxa para trás e para cima com os braços
    # ainda estendidos para ele, rompe no tombo dele (drop: ele cai de joelhos) e paira atrás dele, voltando à pose
    # de repouso; em `split` está em SHADE_SPLIT_POS, parada (onda zerada), e some do modelo: a entidade
    # champion_shade nasce ali, na mesma pose (o Java lê shade_spawn_tick/offset).
    Vd = VOID
    L, split = Vd["L"], Vd["split"]
    E = V(*SHADE_SPLIT_POS)
    a = m.anim("phase_break3", L)
    lift, drop = Vd["lift"], Vd["drop"]
    a.keys("shade_root", "pos", {0.0: V(0, 0, 0), lift: (V(0, 5, -2), "windup"),
                                 drop - 0.1: (V(0, 8, 5), "in"), drop + 0.06: (E + V(0, 4, 5), "hit"),
                                 2.0: (E + V(0, -1, 0.5), "out"), 2.4: (E, "inout"), split: E})
    a.keys("shade_root", "scale", {0.0: V(1, 1, 1), split - 0.01: V(1, 1, 1), split: (V(0, 0, 0), "step"),
                                   L: V(0, 0, 0)})
    for s_, sg in (("r", 1), ("l", -1)):
        # agarra os ombros e ergue, crava mais no rompimento, é arrancada com os braços ainda estendidos para ele e
        # os abre no uivo; duas convulsões e o repouso
        a.keys(f"shade_arm_{s_}", "rot", {0.0: V(0, 0, 0), lift: (V(38, 0, sg * 6), "windup"),
                                          drop - 0.1: (V(52, 0, -sg * 4), "in"),
                                          drop + 0.06: (V(70, 0, sg * 20), "hit"),
                                          drop + 0.25: (V(-45, 0, sg * 85), "snap"),
                                          2.05: (V(20, 0, sg * 10), "inout"), 2.3: (V(-15, 0, sg * 40), "snap"),
                                          3.0: (V(0, 0, 0), "inout"), split: V(0, 0, 0)})
        a.keys(f"shade_forearm_{s_}", "rot", {0.0: V(0, 0, 0), lift: (V(55, 0, 0), "windup"),
                                              drop - 0.1: V(60, 0, 0), drop + 0.06: (V(5, 0, 0), "hit"),
                                              drop + 0.25: (V(-25, 0, 0), "snap"), 2.05: (V(40, 0, 0), "inout"),
                                              2.3: (V(-15, 0, 0), "snap"), 3.0: (V(0, 0, 0), "inout"),
                                              split: V(0, 0, 0)})
    a.keys("shade_body", "rot", {0.0: V(0, 0, 0), lift: (V(-30, 0, 0), "windup"),
                                 drop - 0.1: (V(-12, 0, 0), "in"), drop + 0.06: (V(34, 0, 0), "hit"),
                                 2.05: (V(-22, 8, 0), "inout"), 2.3: (V(16, -6, 0), "snap"),
                                 3.0: (V(0, 0, 0), "inout"), split: V(0, 0, 0)})
    a.keys("shade_neck", "rot", {0.0: V(0, 0, 0), lift: (V(-20, 0, 0), "windup"), drop - 0.1: (V(-28, 0, 0), "in"),
                                 drop + 0.1: (V(38, 0, 0), "hit"), 2.05: (V(-18, 16, 10), "inout"),
                                 2.3: (V(20, -10, -14), "snap"), 3.0: (V(0, 0, 0), "inout"), split: V(0, 0, 0)})
    a.keys("shade_head", "rot", {0.0: V(0, 0, 0), lift: V(-10, 0, 0), drop: (V(18, 0, 0), "hit"),
                                 3.0: (V(0, 0, 0), "inout"), split: V(0, 0, 0)})
    a.keys("shade_jaw", "rot", {0.0: V(0, 0, 0), lift: V(10, 0, 0), drop - 0.1: (V(25, 0, 0), "in"),
                                drop + 0.1: (V(45, 0, 0), "hit"), 2.2: (V(30, 0, 0), "inout"),
                                2.9: (V(0, 0, 0), "inout"), split: V(0, 0, 0)})
    # os dois se debatem: tremor dela que cresce até o rompimento e some no uivo (nada sobra no split)
    a.add("shade_root", "rot", lambda t: V(4 * math.sin(TAU * t * 8), 2 * math.sin(TAU * t * 5),
                                           6 * math.sin(TAU * t * 11 + 1)) * pulse(t, lift, drop - 0.05, drop, drop + 0.2))
    for s_ in ("l", "r"):
        claws = [f"shade_claw_{s_}{j}_{i}" for j in range(1, 5) for i in range(1, 4)]
        a.add(claws, "rot", lambda t, i: V(35 * pulse(t, lift - 0.2, lift, drop, drop + 0.1)
                                           - 30 * pulse(t, drop + 0.1, drop + 0.25, 2.0, 2.6), 0, 0))
    enveloped(a, lambda t: 1.0 - smooth((t - 2.6) / (split - 2.6)), lambda: shade_wave(a, L, 1.6))
    MAC.phase_keys(a, "break3", burst=Vd["drop"], end=L)
    a = m.anim("phase3", 2.0, loop=True)
    a.keys("shade_root", "scale", {0.0: 0, 2.0: 0})
    MAC.phase_keys(a, "phase3")


def animate(m):
    idle(m)
    walk(m)
    run(m)
    walk_back(m)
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
    rising_cut(m)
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
    no_loose_ribbon(m)


# =================================================================================== comportamento
# Campos do motor que já existem: attacks (hits, lunges, sound), phases, dormant, dangle, gaits.
# Campos NOVOS ficam em model.boss (Java do bloco 1: duel, moves[*].dash/dashes/line_hits/sounds/line_marker,
# phases em lista, translucent; blocos 2 e 3: projectiles, fissures, guard, pillar, scars, summon, shade_entity,
# memory_bite, iai, lines, music, defeat). Ver a ficha, seção "Java novo".
def snd(name, volume=1.0, pitch=1.0, jitter=0.05):
    return {"sound": name if ":" in name else f"minecraft:{name}", "volume": volume, "pitch": pitch,
            "pitch_jitter": jitter}


SWING = lambda p=1.0: snd("entity.player.attack.sweep", 1.2, p, 0.08)
CLANG = lambda p=1.0: snd("entity.player.attack.strong", 1.0, p, 0.06)
SCRAPE = snd("block.grindstone.use", 1.4, 0.7, 0.05)
SHEATH = snd("item.armor.equip_chain", 1.6, 1.5, 0.03)
CUT_LINE = snd("item.trident.riptide_1", 1.4, 1.6, 0.05)
# sons sintetizados (art/forge/mobs/fallen_champion_sounds.py): o sussurro invertido, a caixinha, o coração
WHISPER = snd("oldstories:fx.champion_whisper", 1.6, 1.0, 0.05)
WHISPER_LEAD = 14                                          # ele cresce por 0,7 s e cala: tem de calar em cima do golpe, não depois
WHISPERS = snd("oldstories:fx.champion_whispers", 2.0, 1.0, 0.0)
HEART = snd("oldstories:fx.champion_heartbeat", 1.8, 1.0, 0.0)
NOTE = lambda i: snd(f"oldstories:fx.champion_iai_{i}", 2.2, 1.0, 0.0)
# a voz, a armadura e os gestos dele (art/forge/sound/mobs/fallen_champion.py). Volume acima de 1 só aumenta o alcance
OWN = lambda kind, volume=1.0, jitter=0.03: snd(f"oldstories:fx.mob_fallen_champion_{kind}", volume, 1.0, jitter)


def hit(t, dmg, reach, arc, kb=0.2, sound=None, **kw):
    h = {"tick": hit_tick(t), "damage": dmg, "reach": reach, "arc": arc, "knockback": kb}
    if sound:
        h["sound"] = sound
    h.update(kw)
    return h


def swept(t, dmg, reach, arc, kb, sound, window, sweep, **kw):
    """Golpe varrido (R3): a janela começa um tick antes do impacto marcado, a lâmina cruza o meio do arco nele."""
    h = hit(t, dmg, reach, arc, kb, sound, window=window, sweep=sweep, **kw)
    h["tick"] -= 1
    return h


def combo_attack(name, final, echo, mul=1.0):
    h1, h2 = COMBO_HITS[0], COMBO_HITS[1]
    h3 = COMBO_HITS[2] if final == "thrust" else SWEEP_HIT
    # 1: diagonal do ombro direito para baixo e para a esquerda (varre da direita para a esquerda); 2: o revés, da
    # esquerda para a direita; a estocada vale numa janela curta (o passo ainda avança); a varrida de meia volta, 360°
    hits = [swept(h1, 0.6 * mul, 1.6, 110, 0.15, SWING(1.15), 3, 1, lock_ticks=4),
            swept(h2, 0.6 * mul, 1.6, 110, 0.15, SWING(1.0), 3, -1)]
    if final == "thrust":
        hits.append(hit(h3, 1.1 * mul, 3.2, 40, 0.5, CLANG(0.9), window=2))
    else:
        hits.append(swept(h3, 1.0 * mul, 2.4, 360, 0.6, SWING(0.8), 3, 0, aoe=True))
    # sem "lunges": o corpo anda pela animação (model.root_motion), os pés não patinam
    if echo:
        # a sombra repete os três golpes ECHO depois, com o alcance dela; R4: cada um mira sozinho (boss.moves.echo),
        # onde o jogador vai estar quando ele cair, então o arco é estreito (a mira é que acompanha a esquiva)
        for t0, base in ((h1, 0.8), (h2, 0.8), (h3, 0.8)):
            hits.append(hit(t0 + ECHO, base * mul, 3.6, ECHO_ARC, 0.35, snd("entity.warden.attack_impact", 1.2, 1.3), aoe=True, window=2))
    return {"anim": name, "weight": 3.0, "min_range": 0.0, "max_range": 2.5,
            "length_ticks": ticks(COMBO_LEN + (ECHO if echo else 0.0)),
            "cooldown_ticks": 16, "turn_speed": 22, "hits": hits}


def dash_move(lock, t0, t1, cut, dist=9.0, width=0.8, dmg=1.6, extra_sounds=()):
    return {"dash": {"lock_tick": hit_tick(lock), "start_tick": hit_tick(t0), "end_tick": hit_tick(t1),
                     "distance": dist, "overshoot": 2.0},
            "line_marker": {"from_tick": hit_tick(DCUT["line"]), "to_tick": hit_tick(cut), "spacing": 0.5, "every_ticks": 2},
            "line_hits": [{"tick": hit_tick(cut), "dash": 0, "width": width, "damage": dmg, "knockback": 0.3,
                           "sound": CUT_LINE}],
            "sounds": [{"tick": hit_tick(DCUT["line"]), **SCRAPE}, {"tick": hit_tick(t0) - 2, **SHEATH},
                       *extra_sounds]}


# As falas (R7): o Java põe uma por vez no ar; a próxima espera, a não ser que corte ("!"). Ritmo em ticks por palavra; a
# pontuação segura mais (BossSpeech.layout, a mesma conta de `line_ticks`).
LINES = [
    # (evento, atraso em s, voz, chave, texto pt, texto en, grupo, ritmo, corta)
    ("wake", 0.4, "champion", "wake_1", "Chegaste tarde.", "You came late.", 0, 4.0, False),
    ("wake", 2.1, "champion", "wake_2", "Chegamos todos tarde. Em guarda.", "We all came late. En garde.", 0, 3.5, False),
    ("first_parry", 0.3, "champion", "parry", "A mão cai antes do golpe. Corrige.",
     "Your hand drops before the blow. Fix it.", 0, 3.0, False),
    ("first_big_hit", 0.5, "champion", "big_hit", "Bom. Ela teria gostado de ver isto.",
     "Good. She would have liked to see this.", 0, 3.0, False),
    # a possessão: ele é cortado no meio da frase, e quem termina é ela
    ("phase2", 0.25, "champion", "p2_1", "Não... agora não. Ainda não terminei...", "No... not now. I'm not done yet...", 0, 2.6, False),
    ("phase2", 1.8, "entity", "p2_2", "Terminaste há muito, campeão. Eu só seguro a dor longe de ti.",
     "You were done long ago, champion. I only keep the pain away from you.", 0, 2.4, True),
    ("phase2", 16.0, "entity", "p2_3", "Ele não lembra por que luta. Eu lembro por ele.",
     "He doesn't remember why he fights. I remember for him.", 0, 2.8, False),
    ("summon", 1.6, "entity", "summon_1", "Olha, campeão. Eles também voltaram.", "Look, champion. They came back too.", 0, 2.8, True),
    ("summon", 4.6, "champion", "summon_2", "...perdoem-me.", "...forgive me.", 0, 7.0, False),
    ("phase3", 0.6, "entity", "p3", "Tu também tens um vão, tocado. Que gosto terá?",
     "You have a hollow too, touched one. What will it taste like?", 0, 3.0, True),
    ("iai_first", 1.0, "champion", "iai_q", "Essa canção... quem cantava essa canção?",
     "That song... who used to sing that song?", 0, 3.0, True),
    ("iai_first", 2.75, "entity", "iai_a", "Ninguém. Nunca houve canção.", "No one. There never was a song.", 0, 3.0, True),
    ("iai", 0.8, "champion", "iai_1", "Um corte. Só mais um.", "One cut. Just one more.", 1, 3.5, True),
    ("iai", 0.8, "champion", "iai_2", "Mais um e paro.", "One more and I stop.", 1, 3.5, True),
    # o fim: ela é arrancada gritando (o primeiro tranco dos fios); quando a fita pousa, ele se lembra
    ("defeat", 1.2, "entity", "defeat_scream", "§k~~~~~~~~~~~~", "§k~~~~~~~~~~~~", 0, 1.0, True),
    ("defeat", 4.30, "champion", "defeat", "...ela tinha uma fita azul.", "...she had a blue ribbon.", 0, 8.0, False),
]
PHASE_NAMES = (("O Campeão", "The Champion"), ("A Noite", "The Night"), ("O Vão", "The Hollow"))


def line_ticks(texts, pace):
    """Quanto a fala fica no ar: até a última palavra chegar na língua mais comprida, mais o tempo de reler."""
    longest = 0
    for text in texts:
        words = text.split(" ")
        spoken = sum(pace * (3 if w[-1] in ".?!" else 2 if w[-1] == "," else 1) for w in words[:-1])
        longest = max(longest, spoken + 24 + 2.4 * len(words))
    return round(longest) + (45 if pace >= 8 else 0)                     # a última fala da luta fica


def lines_json():
    out = []
    for ev, delay, voice, key, pt, en, group, pace, cut in LINES:
        scream = pt.startswith("§k")
        e = {"event": ev, "delay_ticks": round(delay * 20), "ticks": 36 if scream else line_ticks((pt, en), pace),
             "voice": voice, "key": f"oldstories.boss.fallen_champion.{key}", "word_ticks": pace}
        if cut:
            e["cut"] = True
        if group:
            e["group"] = group
            e["once"] = False
        if voice == "entity":
            e["bone"] = "shade_head"
        if not scream:                                      # o grito é da garganta dela (reforma dos sons)
            e["sound"] = snd("oldstories:fx.shade_say", 1.5, 1.0, 0.03) if voice == "entity" else snd("oldstories:fx.champion_say", 1.0, 1.0, 0.03)
        out.append(e)
    return out


def lang_entries():
    pt, en = {}, {}
    for _, _, _, key, tpt, ten, *_ in LINES:
        pt[f"oldstories.boss.fallen_champion.{key}"] = tpt
        en[f"oldstories.boss.fallen_champion.{key}"] = ten
    for who, npt, nen in (("champion", MOB_NAME, "Fallen Champion"), ("entity", "A Sombra", "The Shade")):   # no chat
        pt[f"oldstories.boss.fallen_champion.voice_{who}"], en[f"oldstories.boss.fallen_champion.voice_{who}"] = npt, nen
    for i, (npt, nen) in enumerate(PHASE_NAMES, 1):
        pt[f"oldstories.boss.fallen_champion.phase_{i}"], en[f"oldstories.boss.fallen_champion.phase_{i}"] = npt, nen
    pt["effect.oldstories.forgetting"] = "Esquecimento"
    en["effect.oldstories.forgetting"] = "Forgetting"
    return {"pt_br": pt, "en_us": en}


def strafe_speed():
    """Fração da velocidade do mob no rodeio para a marcha de lado tocar na taxa 1 (o passo acompanha o chão):
    a conta do chão do vanilla (forge.core.ground_speed) ao contrário."""
    v = STRAFE["stride"] / 16.0 / STRAFE["L"]                      # blocos por segundo na taxa 1
    s = math.sqrt(v / (20.0 * GROUND_K))
    return round(s / SPEED, 3)


def root_json(m):
    """model.root_motion: {animação: [[tick, frente, direita], ...]} em blocos, cumulativo desde o começo dela; o
    Java move o corpo por isto enquanto a animação toca (golpe ou ação) em vez de empurrar por física."""
    return {name: a.root_ticks(hit_tick) for name, a in m.anims.items() if a.root is not None}


SPEED = 0.30


def ai_json():
    """boss.ai (R3 da reforma, docs/CAMPEAO_REFORMA.md): a curva das três fases, o papel de cada golpe (que hábito do
    jogador pune), emendas depois de acertar, fintas e travas, e o contra-ataque de quem fica colado."""
    # fase 1 justa e legível; fase 2 rápida e imprevisível (finta, trava, ricochete); fase 3 desesperada (mais aberta)
    phases = [
        {"anticipation": 0.0, "windup_rate": 1.0, "recovery": 1.0, "patience_min": 20, "patience_max": 50,
         "chain": 0.25, "feint": 0.0, "hitch": 0.0, "punish": 0.6, "ricochet_hops": 0, "arc_mul": 1.0},
        {"anticipation": 0.5, "windup_rate": 1.2, "recovery": 0.75, "patience_min": 4, "patience_max": 20,
         "chain": 0.55, "feint": 0.35, "hitch": 0.3, "punish": 1.0, "ricochet_hops": 2, "arc_mul": 1.0},
        {"anticipation": 0.8, "windup_rate": 1.1, "recovery": 0.85, "patience_min": 10, "patience_max": 30,
         "chain": 0.4, "feint": 0.15, "hitch": 0.1, "punish": 1.0, "ricochet_hops": 1, "arc_mul": 1.25},
    ]
    T = lambda punish=(), lead=0.0, closer=False, height=False, reactive=False: {
        k: v for k, v in (("punish", list(punish)), ("lead", lead), ("closer", closer), ("height", height),
                          ("reactive", reactive)) if v}
    tactics = {
        "combo_sweep": T(("close", "strafe")),
        "combo_sweep_echo": T(("close", "strafe")),
        "delayed_cut": T(("strafe", "flee", "heal"), 0.9, closer=True),       # a linha travada à frente do passo
        "pillar_ricochet": T(("strafe",), 0.9, closer=True),
        "cross_cut": T(("strafe", "flee"), 0.8, closer=True),
        "wind_fan": T(("strafe", "flee"), 0.6),                                 # o leque cruza o caminho
        "wind_fan_echo": T(("strafe", "flee"), 0.6),
        "fissure": T(("flee",), 0.5),
        "pillar_leap": T(("flee", "heal"), 0.6, closer=True, height=True),
        "rising_cut": T(("jump",), 0.3, height=True, reactive=True),
    }
    chains = {
        "combo_thrust": ["delayed_cut", "wind_fan"],
        "combo_sweep": ["delayed_cut", "pillar_leap"],
        "delayed_cut": ["combo_thrust", "rising_cut"],
        "rising_cut": ["combo_thrust", "combo_sweep", "combo_thrust_echo"],
        "combo_thrust_echo": ["cross_cut", "fissure"],
        "combo_sweep_echo": ["cross_cut"],
        "cross_cut": ["combo_thrust_echo", "rising_cut"],
        "fissure": ["cross_cut"],
        "wind_fan_echo": ["cross_cut"],
    }
    # finta: o golpe é largado na armação (antes do primeiro perigo) e vira outro
    feint_at = {"combo_thrust": 0.30, "combo_sweep": 0.30, "combo_thrust_echo": 0.30, "combo_sweep_echo": 0.30,
                "delayed_cut": 0.45, "cross_cut": 0.45, "fissure": 0.55, "wind_fan": 0.35, "wind_fan_echo": 0.35}
    # trava: no aviso do terceiro golpe dos combos (a espada no alto) e com a espada erguida antes da fenda
    hitch_at = {"combo_thrust": (1.20, 6), "combo_sweep": (1.20, 6), "combo_thrust_echo": (1.20, 6),
                "combo_sweep_echo": (1.20, 6), "fissure": (0.65, 5), "rising_cut": (0.35, 4)}
    return {"read": {"window_ticks": 60, "threshold": 0.45},
            "phases": phases, "tactics": tactics, "chains": chains,
            "feints": {k: hit_tick(t) for k, t in feint_at.items()},
            "hitches": {k: {"tick": hit_tick(t), "ticks": n} for k, (t, n) in hitch_at.items()},
            "counters": ["cross_cut", "delayed_cut"]}


def mob_json(ident):
    """O JSON do mob com os efeitos V2 (R5: golpes em fx/skills/champion_strikes.py, perigos em champion_hazards.py, o
    Iai em champion_iai.py, as trocas de fase e o fim em champion_rites.py, a marca do Eco em shade_blows.py, a sombra do
    salto em champion_leap.py)."""
    from forge.fx.skills import champion_hazards as CH, champion_iai as CI, champion_leap as CL, champion_quake as CQ, champion_rites as CR, \
        champion_rift as RF, champion_steel as ST, champion_strikes as CS, champion_wind as CW, shade_blows as SB
    return CL.apply_champion(SB.apply_champion(CR.apply_champion(CI.apply_champion(CQ.apply_champion(CW.apply_champion(RF.apply_champion(CH.apply_champion(ST.apply_champion(CS.apply_champion(_mob_json(ident)))))))))))


def _mob_json(ident):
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
                    "sounds": [{"tick": hit_tick(t + ECHO) - WHISPER_LEAD, **WHISPER} for t in (COMBO_HITS[0], COMBO_HITS[1], h3)],
                    # R4: no impacto dele (1, 2, 3) ela trava a mira onde o jogador vai estar quando o dela (4, 5, 6)
                    # cair: quem esquiva e segue para o mesmo lado leva; quem para ou volta, escapa
                    "echo": {"hits": [4, 5, 6], "from": [1, 2, 3], "lead": 1.0}}
    # corte atrasado: o hit comum é só o esbarrão do passo; o dano de verdade é a linha (boss.moves)
    atk.append({"anim": "delayed_cut", "weight": 2.2, "min_range": 1.5, "max_range": 9.0,
                "length_ticks": ticks(DCUT["L"]), "cooldown_ticks": 24, "turn_speed": 30,
                "hits": [hit(DCUT["dash0"] + 0.05, 0.4, 0.6, 360, 0.4, once=True)]})
    moves["delayed_cut"] = dash_move(DCUT["lock"], DCUT["dash0"], DCUT["dash1"], DCUT["cut"])
    # leque de vento: os crescentes são do bloco 2 (boss.moves.projectiles); até lá, um corte curto no pouso
    for echo in (False, True):
        name = "wind_fan_echo" if echo else "wind_fan"
        atk.append({"anim": name, "weight": 1.6, "min_range": 3.0, "max_range": 12.0,
                    "length_ticks": ticks(WFAN["L"]), "cooldown_ticks": 30, "recharge_ticks": 120, "turn_speed": 24,
                    "sound": OWN("wind_warn", 1.5),
                    "hits": [hit(WFAN["land"], 0.6, 1.4, 360, 0.5, snd("entity.generic.small_fall", 1.4, 0.6),
                                 aoe=True)]})
        fans = [(WFAN["cuts"][0], 3, 40, 14.0), (WFAN["cuts"][1], 5, 70, 14.0), (WFAN["cuts"][2], 1, 0, 22.0)]
        proj = [{"tick": hit_tick(t), "count": n, "spread_deg": sp, "speed": v, "range": 14.0, "damage": 0.5,
                 "width": 1.2, "sound": snd("entity.breeze.shoot", 1.4, 1.3 if n == 1 else 1.0)}
                for t, n, sp, v in fans]
        if echo:
            # as da sombra: leque mais aberto, de fumaça violeta
            proj += [dict(p, tick=p["tick"] + ticks(ECHO), spread_deg=p["spread_deg"] * 1.4 + 10,
                          sound=snd("entity.warden.attack_impact", 1.0, 1.5))
                     for p in list(proj)]
        moves[name] = {"projectiles": proj}
    # guarda e resposta: bloco 2 (o Java entra na guarda sozinho; "riposte" não é sorteado como golpe)
    # guarda e resposta: a guarda não é sorteada (o duelista entra nela sozinho); a resposta só sai depois de aparar
    atk.append({"anim": "riposte", "weight": 0.01, "min_range": 0.0, "max_range": 2.4,
                "length_ticks": ticks(RIPOSTE["L"]), "cooldown_ticks": 10, "turn_speed": 40,
                "hits": [swept(RIPOSTE["hit"], 1.2, 1.6, 90, 0.4, CLANG(1.1), 2, 1)]})
    # corte ascendente (R3): só sai como punição de quem pula ou contra alvo mais alto (boss.ai.tactics: reactive)
    atk.append({"anim": "rising_cut", "weight": 1.0, "min_range": 0.0, "max_range": 2.6,
                "length_ticks": ticks(RISING["L"]), "cooldown_ticks": 14, "turn_speed": 28,
                "hits": [swept(RISING["hit"], 1.0, 1.8, 100, 0.2, SWING(1.3), 3, 1, lift=0.5, reach_up=2.6)]})
    # pilares: com pilar por perto ele corre até lá (e sobe, e pula de pilar em pilar); sem pilar, sai do chão
    atk.append({"anim": "pillar_leap", "weight": 1.4, "min_range": 3.0, "max_range": 12.0,
                "length_ticks": ticks(PLEAP["L"]), "cooldown_ticks": 30, "recharge_ticks": 160, "turn_speed": 30,
                "hits": [hit(PLEAP["hit"], 1.4, 1.172, 360, 1.0, snd("entity.generic.explode", 1.2, 0.7), aoe=True,
                             lift=0.35)]})
    moves["pillar_leap"] = {
        "leap": {"lock_tick": hit_tick(PLEAP["lock"]), "start_tick": hit_tick(PLEAP["jump"]),
                 "land_tick": hit_tick(PLEAP["hit"]), "height": 3.0, "land_fx": "oldstories:gargoyle_slam"},
        "pillar": {"mode": "leap", "search_radius": 10.0, "min_height": 3, "max_hops": 2,
                   "hop_ticks": ticks(HOP["land"]), "hop_anim": "pillar_hop",
                   "hop_sound": OWN("hop", 1.5, 0.06)},
        "sounds": [{"tick": hit_tick(PLEAP["jump"]), **OWN("leap", 1.5)}]}      # o pouso soa pelo `champion_land`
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
        "line_marker": {"from_tick": hit_tick(0.45), "to_tick": hit_tick(CROSS["boom"]), "spacing": 0.5, "every_ticks": 2},
        "line_hits": [{"tick": hit_tick(CROSS["boom"]), "dash": i, "width": 0.9, "damage": 1.0, "knockback": 0.4,
                       "sound": snd("entity.warden.sonic_boom", 0.8, 1.6)} for i in (0, 1)],
        "sounds": [{"tick": hit_tick(0.45), **SCRAPE}, {"tick": hit_tick(a0) - 2, **SHEATH},
                   {"tick": hit_tick(b0) - 2, **SHEATH}, {"tick": hit_tick(CROSS["boom"]) - WHISPER_LEAD, **WHISPER}]}
    atk.append({"anim": "fissure", "weight": 1.8, "min_range": 2.0, "max_range": 12.0,
                "length_ticks": ticks(FISSURE["L"]), "cooldown_ticks": 26, "recharge_ticks": 120, "turn_speed": 26,
                "sound": OWN("fissure_warn", 1.5),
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
                "hits": [hit(IAI["cut"], 2.2, 24.0, 360, 1.2, snd("entity.player.attack.sweep", 2.0, 0.5), aoe=True)]})
    moves["iai"] = {"iai": {"safe_radius": 2.0, "silence_from_tick": hit_tick(IAI["sheath"]),
                            "silence_to_tick": hit_tick(IAI["cut"]), "uninterruptible": True},
                    "sounds": [{"tick": hit_tick(IAI["sheath"]), **SHEATH},
                               *[{"tick": hit_tick(t), **NOTE(p)} for t, p in notes],
                               # o coração para antes do 5º intervalo: a segunda batida cairia no silêncio do corte
                               *[{"tick": hit_tick(t + 0.25), **HEART} for t, _ in notes[:-2]]]}

    phase2 = [f"{n}_echo" for n in ("combo_thrust", "combo_sweep")] + ["wind_fan_echo", "cross_cut", "fissure"]
    phase_common = lambda: {"push_radius": 4.0, "push_strength": 1.0}
    return {
        "name": MOB_NAME, "level": 20, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "boss", "health": 1500, "damage": 20, "defense": 14, "resistance": 8, "evasion": 0.05,
        "speed": SPEED, "follow_range": 40, "xp": 2300, "coins_min": 80, "coins_max": 140,
        "drops": [{"one_of": ["oldstories:steel_short_sword", "oldstories:scorched_staff"], "chance": 0.5, "min": 1, "max": 1, "least": "excellent"},
                  {"one_of": ["oldstories:iron_greatsword", "oldstories:iron_war_axe", "oldstories:iron_mace", "oldstories:iron_spear", "oldstories:iron_dagger", "oldstories:iron_katar"], "chance": 1.0, "min": 1, "max": 1, "least": "excellent"},
                  {"item": "oldstories:empire_fragment", "chance": 1.0, "min": 1, "max": 2}],
        "sounds": {"hurt": OWN("hurt", 1.0, 0.06), "death": OWN("death", 1.5)},
        "movement": {"stroll": 0.75, "chase": 1.2, "return_home": 1.0},
        "model": {
            "geo": f"oldstories:{ident}", "width": 0.8, "height": 2.0, "hurt_ticks": ticks(HURT_LEN),
            "attacks": atk,
            "dormant": {"wake_range": 10, "wake_height": 6, "wake_on_damage": True, "wake_anim": "wake",
                        "wake_ticks": ticks(WAKE["L"]), "rest_ticks": 400, "rest_anim": "wake",
                        "rest_anim_ticks": 20, "leash_range": 40, "regen_per_second": 0.05,
                        "wake_sound": OWN("wake"),
                        "wake_timed_sounds": [{"tick": hit_tick(1.0), **OWN("draw")},
                                              {"tick": hit_tick(WAKE["salute"]), **OWN("salute")}]},
            "dangle": [{"bones": ["ribbon"], "dir": [0, -1, 0], "gain": 10.0, "max_deg": 70, "stiffness": 30,
                        "damping": 3.5}],
            "boss": {
                "guard": {"anim": "guard", "riposte": "riposte", "broken_anim": "guard_broken",
                          "max_ticks": 40, "cooldown_ticks": 200, "chance": 0.35, "range": 4.0,
                          "broken_ticks": ticks(GBROKEN_LEN), "broken_damage_mul": 1.25, "riposte_delay": 5,
                          "enter_sound": OWN("guard"),                      # o aparo soa pelo `champion_parry`
                          "break_sound": OWN("guard_break", 1.5)},
                "duel": {"min_distance": 3.0, "max_distance": 5.0, "strafe_speed": strafe_speed(),
                         "step_height": 1.0, "hop_anim": "pillar_hop", "hop_ticks": ticks(HOP["L"]),
                         "strafe_ticks_min": 25, "strafe_ticks_max": 60,
                         "strafe_left": "strafe_l", "strafe_right": "strafe_r",
                         "backstep_anim": "backstep", "backstep_ticks": ticks(BACKSTEP_LEN), "backstep_push": 0.0,
                         "backstep_after_hits": 2, "backstep_window_ticks": 40, "backstep_cooldown_ticks": 60},
                "phases": [
                    {"health_fraction": 0.60, "transition_anim": "possession",
                     "transition_ticks": ticks(POSSESSION["L"]),
                     "texture": f"oldstories:textures/entity/{ident}_p2.png",
                     "idle_anim": "idle", "locked_attacks": phase2,
                     "retired_attacks": ["combo_thrust", "combo_sweep", "wind_fan"],
                     "damage_mul": 1.15, "opener": "cross_cut",
                     "start_sounds": [WHISPERS],                        # as viradas de fase soam pelos efeitos (`champion_rites`)
                     "summon": {"mob": "oldstories:faceless_soldier", "count": 4, "radius": 6.0, "delay_ticks": 10},
                     "burst_tick": hit_tick(POSSESSION["snap"]),
                     **phase_common()},
                    {"health_fraction": 0.25, "transition_anim": "the_void", "transition_ticks": ticks(VOID["L"]),
                     "texture": f"oldstories:textures/entity/{ident}_p3.png",
                     "idle_anim": "tired_idle", "locked_attacks": ["iai"],
                     "retired_attacks": phase2[:2] + ["wind_fan_echo", "cross_cut", "fissure"],
                     "restore_attacks": ["combo_thrust", "combo_sweep"],
                     "damage_mul": 1.0, "opener": "iai",
                     "start_sounds": [HEART, WHISPERS],
                     "burst_tick": hit_tick(VOID["drop"]),
                     "shade_entity": "oldstories:champion_shade",
                     # a sombra do modelo some em `split` e a entidade nasce ali, na mesma pose (phase_break3)
                     "shade_spawn": {"tick": hit_tick(VOID["split"]), "right": SHADE_SPLIT_POS[0] / 16,
                                     "up": SHADE_SPLIT_POS[1] / 16, "back": SHADE_SPLIT_POS[2] / 16},
                     **phase_common()},
                ],
                "moves": moves,
                "ai": ai_json(),
                "defeat": {"anim": "kneel", "anim_ticks": ticks(KNEEL_LEN), "loop_anim": "defeated",
                           "fact": "fallen_champion_defeated", "credit_range": 40,
                           # o corpo e o fôlego dele no fim são `champion_kneel_body` (receita champion_rites, no tempo do bloco END)
                           "sounds": [{**WHISPERS, "volume": 0.5},
                                      snd("oldstories:fx.champion_kneel_body", 1.6, 1.0, 0.0)]},
                "music": TRILHA.ficha(),                          # os tiques saem da partitura (forge/sound/trilha)
                "lines": lines_json(),
                "bar": {"titles": [f"oldstories.boss.fallen_champion.phase_{i}" for i in (1, 2, 3)], "range": 40},
            },
        },
    }
