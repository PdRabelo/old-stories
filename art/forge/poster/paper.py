"""As camadas do papel. paper(kind, size) devolve a folha pronta SEM conteúdo: papel, borda, manchas ou dobras,
fixação, tarja ou filetes do título, moldura (1x2), régua da recompensa e selo. O que muda por quest (título do
lang, imagem, nome, rabisco, carimbo e recompensa) é posto por cima: ver compose.py e LAYOUT.

O rabisco é um conjunto de SCRIBBLES desenhos prontos por tamanho; o jogo sorteia um pelo id da quest."""
import random
import zlib

from PIL import Image, ImageDraw

from .ink import ART, INK, IRON, RED
from .kinds import KINDS

SIZES = {"small": (90, 93), "large": (90, 189)}
SCRIBBLES = 8

# posições em px de cartaz; o renderer do jogo (E2) lê o mesmo dado em layout.json
LAYOUT = {
    "small": {
        "title_y": 12, "title_y_band": 15,
        "image": [13, 28, 64, 51],               # x, y, largura, altura
        "scribble": [11, 81, 68, 5], "scribble_short": [11, 81, 50, 5],
        "badge": [72, 80],                       # centro do carimbo de quantidade
        "seal": [67, 67],
    },
    "large": {
        "title_y": 15, "title_y_band": 19,
        "frame": [10, 33, 70, 64],
        "image": [13, 36, 64, 58],
        "badge": [72, 92],
        "name_y": 104, "name_step": 14, "name_y_single": 111, "name_width": 76,
        "scribble": [11, 135, 68, 29], "scribble_short": [11, 135, 52, 29],
        "seal": [65, 138],
        "reward_rule_y": 165, "reward_y": 171,
    },
}

_NAIL = ["kk.", "kwk", ".kk"]
_SEAL = [".rrrr.", "rrRRrr", "rRrrRr", "rRrrRr", "rrRRrr", ".rrrr.", ".r..r.", ".r..r."]
# adaga cravada: pomo, cabo com tiras, guarda larga e o começo da lâmina (o resto está dentro do papel)
_DAGGER = ["..bb..", "..bb..", "kkggkk", "..sw.."]
_DAGGER_PAL = {"k": (48, 34, 24), "b": (112, 74, 42), "g": (150, 122, 70), "s": (116, 120, 128),
               "w": (200, 204, 210)}


def _mul(color, f):
    return tuple(max(0, min(255, int(v * f))) for v in color)


def stamp_art(img, art, x, y, palette, scale=ART):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(art):
        for i, c in enumerate(row):
            if c in palette:
                d.rectangle([x + i * scale, y + j * scale, x + i * scale + scale - 1, y + j * scale + scale - 1],
                            fill=(*palette[c], 255))


def _sheet(kind, wp, hp, seed):
    """a folha em arte (32 px por bloco), já ampliada para px de cartaz."""
    k = KINDS[kind]
    rnd = random.Random(seed)
    w, h = wp // ART, hp // ART
    base = k["paper"]
    im = Image.new("RGBA", (w, h), (*base, 255))
    for _ in range(w * h // 14):                      # aglomerados de tom
        x, y = rnd.randrange(w), rnd.randrange(h)
        f = rnd.choice((0.95, 0.95, 1.04))
        for dx, dy in [(0, 0), (1, 0), (0, 1)][:rnd.randint(2, 3)]:
            if x + dx < w and y + dy < h:
                im.putpixel((x + dx, y + dy), (*_mul(base, f), 255))
    for y in range(h):                                # borda queimada
        for x in range(w):
            d = min(x, y, w - 1 - x, h - 1 - y)
            if d < 2:
                im.putpixel((x, y), (*_mul(im.getpixel((x, y))[:3], 0.78 if d == 0 else 0.9), 255))
    for _ in range(k["stains"] * max(1, w * h // 900)):
        cx, cy, r = rnd.randrange(w), rnd.randrange(h // 2, h), rnd.randint(2, 3)
        for y in range(h):
            for x in range(w):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + rnd.randint(-2, 2):
                    im.putpixel((x, y), (*_mul(im.getpixel((x, y))[:3], 0.9), 255))

    def cut(x, y):
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), (0, 0, 0, 0))

    if k["edge"] == "folded":
        for y in (h // 3, 2 * h // 3):
            for x in range(w):
                im.putpixel((x, y), (*_mul(base, 0.94), 255))
                im.putpixel((x, y + 1), (*_mul(base, 1.03), 255))
    else:
        sides = ["bottom"] if k["edge"] == "torn" else ["bottom", "right", "left"]
        for side in sides:
            depth, limit = 1, 2 if side == "bottom" else 1
            for i in range(w if side == "bottom" else h):
                if rnd.random() < 0.35:
                    depth = max(0, min(limit, depth + rnd.choice((-1, 1))))
                for j in range(depth):
                    if side == "bottom":
                        cut(i, h - 1 - j)
                    elif side == "right":
                        cut(w - 1 - j, i)
                    else:
                        cut(j, i)
        for j in range(4):                            # canto arrancado
            for i in range(4 - j):
                cut(w - 1 - i, j)
    return im.resize((w * ART, h * ART), Image.NEAREST)


def paper(kind, size):
    k, lay = KINDS[kind], LAYOUT[size]
    wp, hp = SIZES[size]
    im = _sheet(kind, wp, hp, zlib.crc32(f"{kind}:{size}".encode()))
    d = ImageDraw.Draw(im)
    if k["style"] == "tarja":
        y = lay["title_y_band"]
        d.rectangle([3, y - 5, wp - 4, y + 11], fill=(*k["accent"], 255))
    else:
        y = lay["title_y"] + 12
        for yy in (y, y + 2)[:2 if k["style"] == "dupla" else 1]:
            d.line([8, yy, wp - 9, yy], fill=(*k["accent"], 255))
    if size == "large":
        x, y, w, h = lay["frame"]
        d.rectangle([x, y, x + w - 1, y + h - 1], outline=(*INK[0], 255))
        d.rectangle([x + 2, y + 2, x + w - 3, y + h - 3], outline=(*INK[0], 120))
        d.line([14, lay["reward_rule_y"], wp - 15, lay["reward_rule_y"]], fill=(*INK[0], 255))
    if k["fixing"] == "nails":
        for x in (5, wp - 15):
            stamp_art(im, _NAIL, x, 3, IRON)
    elif k["fixing"] == "dagger":
        stamp_art(im, _DAGGER, wp // 2 - 9, 0, _DAGGER_PAL)
    else:
        stamp_art(im, _NAIL, wp // 2 - 4, 3, IRON)
    return im


def blank(size):
    """cartaz sem quest: só o papel e um prego."""
    wp, hp = SIZES[size]
    im = _sheet("mensagem", wp, hp, zlib.crc32(f"blank:{size}".encode()))
    stamp_art(im, _NAIL, wp // 2 - 4, 3, IRON)
    return im


def badge_plate(chars):
    """fundo do carimbo de quantidade para um texto de `chars` caracteres (× + algarismos, todos de 6 px)."""
    w = chars * 7 - 1 + 7
    im = Image.new("RGBA", (w, 15), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w - 1, 14], radius=4, fill=(*RED, 255), outline=(*INK[0], 255))
    return im


def seal():
    im = Image.new("RGBA", (6 * ART, 8 * ART), (0, 0, 0, 0))
    stamp_art(im, _SEAL, 0, 0, {"r": (140, 30, 26), "R": (190, 66, 50)})
    return im


def scribble(size, index, short=False):
    """texto ilegível cursivo (só o traço, fundo transparente), na caixa LAYOUT[size]['scribble']."""
    _, _, w, h = LAYOUT[size]["scribble_short" if short else "scribble"]
    rnd = random.Random(zlib.crc32(f"{size}:{index}:{short}".encode()))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    color = (*INK[1], 255)
    lines = 1 if size == "small" else 5
    for line in range(lines):
        y = line * 6
        x = 4 if line == 0 and lines > 1 else 0
        end = w - (rnd.randint(12, w // 2) if line == lines - 1 and lines > 1 else rnd.randint(0, 6))
        while x < end - 3:
            word = min(rnd.randint(4, 15), end - x)
            py = y + 2
            if rnd.random() < 0.5:
                d.line([x, y, x, y + 2], fill=color)
            for i in range(word):
                ny = max(y, min(y + 3, py + rnd.choice((-2, -1, 0, 1, 2))))
                d.line([x + i, py, x + i, ny], fill=color)
                py = ny
                if rnd.random() < 0.07:
                    d.line([x + i, y + 2, x + i, y + 4], fill=color)
            x += word + rnd.randint(3, 4)
    return im
