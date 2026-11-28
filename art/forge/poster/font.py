"""Fonte de letreiro dos cartazes: bitmap serifada, 9 px de altura, haste de 2 px. Só maiúsculas
(minúsculas viram maiúsculas). Acentos ficam 3 px acima e a cedilha 2 px abaixo.

    célula do atlas:  8 x 14   (linhas 0-2 acento, 3-11 letra, 12-13 cedilha)

atlas() e provider() geram o que a fonte bitmap do Minecraft lê (assets/oldstories/font/poster.json)."""
import unicodedata

from PIL import Image

HEIGHT, CELL_W, CELL_H, TOP = 9, 8, 14, 3
SPACE = 3

_GLYPHS = {
    "A": ".####. ##..## ##..## ##..## ###### ##..## ##..## ##..## ##..##",
    "B": "#####. .##.## .##.## .##.## .####. .##.## .##.## .##.## #####.",
    "C": ".##### ##..## ##.... ##.... ##.... ##.... ##.... ##..## .####.",
    "D": "#####. .##.## .##..# .##..# .##..# .##..# .##..# .##.## #####.",
    "E": "###### .##..# .##... .##.#. .####. .##.#. .##... .##..# ######",
    "F": "###### .##..# .##... .##.#. .####. .##.#. .##... .##... ####..",
    "G": ".##### ##..## ##.... ##.... ##.### ##..## ##..## ##..## .####.",
    "H": "##..## ##..## ##..## ##..## ###### ##..## ##..## ##..## ##..##",
    "I": "#### .##. .##. .##. .##. .##. .##. .##. ####",
    "J": "..#### ...##. ...##. ...##. ...##. ...##. ##.##. ##.##. .###..",
    "K": "##..## .##.## .####. .###.. .###.. .####. .##.## .##.## ###.##",
    "L": "####.. .##... .##... .##... .##... .##... .##..# .##..# ######",
    "M": "##...## ###.### ####### ##.#.## ##.#.## ##...## ##...## ##...## ##...##",
    "N": "##..## ##..## ###.## ###.## ###### ##.### ##.### ##..## ##..##",
    "O": ".####. ##..## ##..## ##..## ##..## ##..## ##..## ##..## .####.",
    "P": "#####. .##.## .##.## .##.## .####. .##... .##... .##... ####..",
    "Q": ".####. ##..## ##..## ##..## ##..## ##..## ##.### .####. ...###",
    "R": "#####. .##.## .##.## .##.## .####. .####. .##.## .##.## ###.##",
    "S": ".##### ##..## ##.... ###... .####. ...### ....## ##..## #####.",
    "T": "###### #.##.# ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. .####.",
    "U": "##..## ##..## ##..## ##..## ##..## ##..## ##..## ##..## .####.",
    "V": "##..## ##..## ##..## ##..## ##..## ##..## .####. .####. ..##..",
    "W": "##...## ##...## ##...## ##.#.## ##.#.## ##.#.## ####### ###.### ##...##",
    "X": "##..## ##..## .####. ..##.. ..##.. ..##.. .####. ##..## ##..##",
    "Y": "##..## ##..## ##..## .####. ..##.. ..##.. ..##.. ..##.. .####.",
    "Z": "###### #...## ...##. ...##. ..##.. .##... .##... ##...# ######",
    "0": ".####. ##..## ##..## ##.### ###### ###.## ##..## ##..## .####.",
    "1": "..##.. .###.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ######",
    "2": ".####. ##..## ....## ....## ...##. ..##.. .##... ##...# ######",
    "3": ".####. ##..## ....## ....## ..###. ....## ....## ##..## .####.",
    "4": "...##. ..###. .####. ##.##. ##.##. ###### ...##. ...##. ..####",
    "5": "###### ##.... ##.... #####. ....## ....## ....## ##..## .####.",
    "6": "..###. .##... ##.... #####. ##..## ##..## ##..## ##..## .####.",
    "7": "###### ##..## ....## ...##. ...##. ..##.. ..##.. ..##.. ..##..",
    "8": ".####. ##..## ##..## ##..## .####. ##..## ##..## ##..## .####.",
    "9": ".####. ##..## ##..## ##..## .##### ....## ....## ...##. .###..",
    ".": ".. .. .. .. .. .. .. ## ##",
    ",": ".. .. .. .. .. .. ## ## #.",
    ":": ".. .. ## ## .. .. ## ## ..",
    ";": ".. .. ## ## .. .. ## ## #.",
    "!": "## ## ## ## ## ## .. ## ##",
    "?": ".####. ##..## ....## ...##. ..##.. ..##.. ...... ..##.. ..##..",
    "'": "## ## #. .. .. .. .. .. ..",
    '"': "##.## ##.## #..#. ..... ..... ..... ..... ..... .....",
    "-": ".... .... .... .... #### .... .... .... ....",
    "+": "...... ...... ..##.. ..##.. ###### ..##.. ..##.. ...... ......",
    "/": "....## ....## ...##. ...##. ..##.. .##... .##... ##.... ##....",
    "(": "..# .## ##. ##. ##. ##. ##. .## ..#",
    ")": "#.. ##. .## .## .## .## .## ##. #..",
    "%": "##...# ##..## ...##. ...##. ..##.. .##... .##... ##..## #...##",
    "×": "...... ...... ##..## .####. ..##.. .####. ##..## ...... ......",
}
# acentos combinantes: 2 linhas, relativos à célula da letra (6 de largura)
_ACCENTS = {
    "́": ["...##.", "..##.."],   # agudo
    "̀": ["..##..", "...##."],   # grave
    "̂": ["..##..", ".#..#."],   # circunflexo
    "̃": [".##..#", "#..##."],   # til
    "̧": ["..##..", ".##..."],   # cedilha (embaixo)
}

# tudo o que o atlas leva: ASCII do cartaz e as maiúsculas acentuadas do português
CHARS = list(_GLYPHS) + list("ÁÀÂÃÉÊÍÓÔÕÚÇ")


def glyph(ch):
    """-> (pontos (x, y) com y = 0 no topo da letra, largura). KeyError para letra que a fonte não tem."""
    d = unicodedata.normalize("NFD", ch.upper())
    rows = _GLYPHS[d[0]].split()
    width = len(rows[0])
    pts = [(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"]
    for mark in d[1:]:
        base = HEIGHT if mark == "̧" else -3
        off = (width - 6) // 2
        pts += [(x + off, base + y) for y, row in enumerate(_ACCENTS[mark]) for x, c in enumerate(row) if c == "#"]
    return pts, width


def supports(text):
    try:
        for c in text:
            if c != " ":
                glyph(c)
    except KeyError:
        return False
    return True


def width(text, scale=1):
    if not text:
        return 0
    return (sum((SPACE if c == " " else glyph(c)[1]) + 1 for c in text) - 1) * scale


def draw(img, x, y, text, color, scale=1, center=None):
    """(x, y) = canto de cima da letra; center= centraliza no x dado."""
    if center is not None:
        x = center - width(text, scale) // 2
    for c in text:
        if c == " ":
            x += (SPACE + 1) * scale
            continue
        pts, w = glyph(c)
        for px, py in pts:
            for i in range(scale):
                for j in range(scale):
                    X, Y = x + px * scale + i, y + py * scale + j
                    if 0 <= X < img.width and 0 <= Y < img.height:
                        img.putpixel((X, Y), (*color, 255))
        x += (w + 1) * scale
    return x


def atlas(columns=16):
    """-> (PNG branco sobre transparente, linhas de caracteres do provider)."""
    rows = [CHARS[i:i + columns] for i in range(0, len(CHARS), columns)]
    img = Image.new("RGBA", (columns * CELL_W, len(rows) * CELL_H), (0, 0, 0, 0))
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            pts, _ = glyph(c)
            for x, y in pts:
                img.putpixel((i * CELL_W + x, j * CELL_H + TOP + y), (255, 255, 255, 255))
    return img, ["".join(row).ljust(columns, "\u0000") for row in rows]


def provider(texture="oldstories:font/poster.png"):
    """JSON da fonte do jogo; as minúsculas apontam para os mesmos desenhos quando o renderer converter o texto."""
    _, chars = atlas()
    return {"providers": [
        {"type": "space", "advances": {" ": SPACE + 1}},
        {"type": "bitmap", "file": texture, "height": CELL_H, "ascent": TOP + 7, "chars": chars},
        {"type": "reference", "id": "minecraft:default"},     # letra que o letreiro não tem não vira quadrado
    ]}
