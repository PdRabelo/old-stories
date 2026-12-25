"""A barra do Campeão Caído: a espada dele, deitada no alto da tela (R7 de docs/CAMPEAO_REFORMA.md).

    python -m forge.gui.boss_bar [--install]

A lâmina **é** a vida: o pedaço aceso encolhe da ponta para o cabo. Uma folha 256x128 com três fases, cada uma em duas tiras
de 240x15: a espada vazia (cabo + lâmina oca) e a lâmina cheia (só ela; o cliente corta pela vida); as duas últimas tiras são o molde
branco da lâmina (inteira e partida) para o rastro do dano. Fase 1, aço limpo;
fase 2, os veios da Mácula sobem pela lâmina; fase 3, a lâmina está partida e só a sombra segura os cacos no lugar.
A geometria (`X0`, `LEN`, `ROW`) é a mesma de `client/hud/BossBarHud.java`."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[2]
OUT = ART / "forge" / "out" / "gui" / "boss_bar"
DST = ART.parent / "src/main/resources/assets/oldstories/textures/gui/boss_bar.png"

W, H, ROW = 256, 128, 16           # cada tira ocupa 16 linhas; a espada tem 15
X0, LEN, MID = 34, 194, 7          # onde a lâmina começa, quanto ela mede, a linha do meio
TIP = 22
MARKS = (0.60, 0.25)              # onde a luta muda (health_fraction das fases): um dente no gume

INK = (18, 14, 20)
STEEL = [(44, 47, 56), (74, 79, 90), (112, 119, 131), (158, 166, 176), (205, 211, 216), (240, 243, 243)]
HOLLOW = [(20, 18, 24), (30, 27, 35), (41, 37, 47)]
BRASS = [(58, 34, 18), (104, 64, 28), (156, 104, 44), (206, 156, 76), (240, 208, 132)]
HIDE = [(30, 17, 16), (54, 28, 25), (84, 43, 36), (112, 62, 50)]
VEIN = [(58, 22, 74), (116, 48, 146), (184, 108, 255), (243, 228, 255)]
NIGHT = [(9, 5, 14), (22, 12, 32), (40, 20, 58)]


def half(x):
    """Meia altura da lâmina na coluna x (0..LEN): larga na guarda, quase reta, e a ponta."""
    if x < 11:
        return 3.6                                                              # o ricasso, junto da guarda
    k = (LEN - x) / TIP
    return 3.0 * min(1.0, max(0.0, k)) ** 0.62


def put(img, x, y, c, a=255):
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
        img[y, x] = (*c, a)


def cracks():
    """Onde a lâmina da fase 3 está partida: coluna, inclinação do corte e quanto o caco sai do lugar."""
    return [(13, 1, 1), (24, -1, 0), (37, 1, -1), (58, -1, 1), (88, 1, -1), (121, 1, 1), (150, -1, 0), (169, 1, -1)]


def shard(x):
    """Deslocamento vertical do caco que contém a coluna x na fase 3."""
    dy = 0
    for c, _, d in cracks():
        if x >= c:
            dy = d
    return dy


def in_crack(x, y):
    return any(abs(x - (c + s * (y - MID) * 0.6)) < 0.8 for c, s, _ in cracks())


def blade(phase, full):
    rng = np.random.default_rng(11 * phase + full)
    img = np.zeros((ROW, W, 4), np.uint8)
    wob = rng.normal(0, 1, LEN)
    vein = MID + 1.7 * np.sin(np.arange(LEN) * 0.19) + 0.9 * np.sin(np.arange(LEN) * 0.47 + 1)
    for x in range(LEN):
        h = half(x)
        dy = shard(x) if phase == 3 else 0
        for y in range(ROW - 1):
            v = y - MID
            if abs(v) > h + 0.5:
                continue
            if any(x == round(LEN * m) and v < -h + 1.1 for m in MARKS):
                continue                                                        # o dente
            if phase == 3 and in_crack(x, y):
                if full and abs(v) < h - 0.5:
                    put(img, X0 + x, y + dy, VEIN[2] if (x + y) % 3 else VEIN[3], 210)
                continue
            edge = abs(v) > h - 0.55
            if not full:
                c = INK if edge else HOLLOW[1] if v < 0 else HOLLOW[0]
                if not edge and abs(v) < 0.6 and x < LEN - TIP:
                    c = HOLLOW[2] if phase < 3 else HOLLOW[0]
                if phase >= 2 and not edge and abs(y - vein[x]) < 0.7 and wob[x] > -0.4:
                    c = VEIN[0]
                put(img, X0 + x, y + dy, c, 235)
                continue
            if phase == 3:
                c = VEIN[3] if edge and v < 0 else VEIN[2] if edge else NIGHT[2] if v < -0.5 else NIGHT[1] if v < 1.2 else NIGHT[0]
                if not edge and abs(y - vein[x]) < 0.75:
                    c = VEIN[2] if wob[x] > 0.3 else VEIN[1]
            else:
                c = STEEL[5] if edge and v < 0 else STEEL[1] if edge else STEEL[4] if v < -1.2 else STEEL[3] if v < 0 else STEEL[2]
                if abs(v) < 0.6 and x < LEN - TIP - 6:                        # o sulco no meio
                    c = STEEL[1] if (x % 23) else STEEL[2]
                elif not edge and wob[x] > 1.5:
                    c = STEEL[min(5, STEEL.index(c) + 1)]
                if phase == 2:
                    far = 1 - x / LEN                                         # a mancha sobe do cabo para a ponta
                    twin = MID - 1.5 * np.sin(x * 0.16 + 0.6)
                    if abs(y - vein[x]) < 0.75 and wob[x] > -1.4:
                        c = VEIN[2] if wob[x] > -0.5 else VEIN[1]
                    elif not edge and far > 0.42 and abs(y - twin) < 0.7 and wob[x] > -0.9:
                        c = VEIN[1]
                    elif not edge and far > 0.72 and v > 0.5:
                        c = VEIN[0]                                           # junto do cabo o aço já escureceu
            put(img, X0 + x, y + dy, c)
    return img


def hilt(img, phase):
    """O cabo: pomo, punho enrolado em couro e a guarda. Na fase 3 o latão perde o brilho."""
    brass = BRASS if phase < 3 else [tuple(int(v * 0.62) for v in c) for c in BRASS]
    for y in range(ROW - 1):                                                    # pomo
        for x in range(0, 9):
            d = np.hypot(x - 4.2, y - MID)
            if d <= 4.2:
                put(img, x, y, INK if d > 3.4 else brass[4 if x + y < 9 and d > 1.5 else 3 if x + y < 11 else 2 if x + y < 14 else 1])
    put(img, 4, MID, VEIN[2] if phase >= 2 else (148, 176, 214))
    put(img, 3, MID, VEIN[3] if phase >= 2 else (214, 230, 244))
    for x in range(8, 29):                                                      # punho
        for y in range(MID - 3, MID + 4):
            v = y - MID
            if abs(v) == 3:
                c = INK
            else:
                band = (x + v) % 5
                c = HIDE[0] if band == 0 else HIDE[3] if v == -2 and band < 4 else HIDE[2] if v < 1 else HIDE[1]
            put(img, x, y, c)
    for y in range(ROW - 1):                                                    # guarda, com as pontas viradas para a lâmina
        v = y - MID
        bend = 0 if abs(v) < 5 else 1 if abs(v) < 6 else 2
        for x in range(29, 34):
            c = INK if x in (29, 33) or abs(v) == 7 else brass[4] if x == 30 and v < 3 else brass[3] if v < -1 else brass[2] if v < 3 else brass[1]
            put(img, x + bend, y, c)
    if phase >= 2:                                                              # a Mácula escorre da guarda
        for x, y in ((31, 4), (31, 5), (32, 6), (30, 9), (31, 10), (32, 12)):
            put(img, x, y, VEIN[1])
    return img


def sheet():
    out = np.zeros((H, W, 4), np.uint8)
    for p in (1, 2, 3):
        out[(2 * p - 2) * ROW:(2 * p - 1) * ROW] = hilt(blade(p, 0), p)
        out[(2 * p - 1) * ROW:2 * p * ROW] = blade(p, 1)
    for i, p in enumerate((1, 3)):                                              # o molde branco, para o rastro do dano (o cliente tinge)
        full = out[(2 * p - 1) * ROW:2 * p * ROW]
        out[(6 + i) * ROW:(7 + i) * ROW] = np.where(full[..., 3:] > 0, np.uint8(255), np.uint8(0))
    return Image.fromarray(out, "RGBA")


def preview(img, path, k=4):
    """Como fica na tela: fundo de pedra escura, vida em vários pontos, o rastro claro do dano e os nomes."""
    rows = [(1, 1.0, 1.0, "O Campeão"), (1, 0.74, 0.81, "O Campeão"), (2, 0.58, 0.60, "A Noite"), (2, 0.31, 0.36, "A Noite"),
            (3, 0.24, 0.25, "O Vão"), (3, 0.09, 0.12, "O Vão")]
    cv = Image.new("RGBA", (260, 46 * len(rows)), (46, 44, 42, 255))
    n = np.random.default_rng(1).integers(-6, 6, (cv.height, cv.width, 1))
    cv = Image.fromarray(np.clip(np.asarray(cv).astype(int) + n, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(cv)
    try:
        f = ImageFont.truetype("arial.ttf", 9)
    except OSError:
        f = ImageFont.load_default()
    for i, (p, hp, trail, name) in enumerate(rows):
        y = 46 * i + 15
        cv.alpha_composite(img.crop((0, (2 * p - 2) * ROW, 240, (2 * p - 1) * ROW)), (10, y))
        full = img.crop((0, (2 * p - 1) * ROW, 240, 2 * p * ROW))
        a, b = X0 + round(LEN * hp), X0 + round(LEN * trail)
        if b > a:
            m = 7 if p == 3 else 6
            tr = np.asarray(img.crop((a, m * ROW, b, (m + 1) * ROW))).copy()
            tr[..., :3] = (232, 90, 70) if p == 1 else (255, 210, 255)
            cv.alpha_composite(Image.fromarray(tr, "RGBA"), (10 + a, y))
        cv.alpha_composite(full.crop((0, 0, a, ROW)), (10, y))
        d.text((130, y - 6), "O Campeão Caído", font=f, fill=(232, 224, 208, 255), anchor="mm")
        d.text((130, y + 22), name, font=f, fill=((185, 175, 156), (201, 139, 224), (240, 230, 255))[p - 1], anchor="mm")
    cv.resize((cv.width * k, cv.height * k), Image.NEAREST).save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    img = sheet()
    img.save(OUT / "boss_bar.png")
    preview(img, OUT / "previa.png")
    if "--install" in sys.argv:
        DST.parent.mkdir(parents=True, exist_ok=True)
        img.save(DST)
        print("instalado", DST)
    print(OUT)


if __name__ == "__main__":
    main()
