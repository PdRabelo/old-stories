"""Monta um cartaz completo a partir das camadas, do mesmo jeito que o renderer do jogo vai montar (E2)."""
from PIL import Image, ImageDraw

from . import font, portraits
from .icons import icone, icone_de_item
from .ink import CREAM, INK, RED
from .kinds import KINDS
from .paper import LAYOUT, SCRIBBLES, SIZES, badge_plate, paper, scribble, seal


def wrap_name(name, width=LAYOUT["large"]["name_width"]):
    """nome em até 2 linhas de letreiro; None se não couber (a quest precisa de cartaz.nome)."""
    text = name.upper().strip()
    if not font.supports(text):
        return None
    words = text.split()
    if font.width(text) <= width and len(words) < 3:
        return [text] if len(words) == 1 or font.width(text) <= width - 14 else _split(words, width)
    return _split(words, width)


def _split(words, width):
    options = [[" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))]
    options = [o for o in options if max(map(font.width, o)) <= width]
    if not options:
        joined = " ".join(words)
        return [joined] if font.width(joined) <= width else None
    return min(options, key=lambda o: max(map(font.width, o)))


def picture(kind, size, mob=None, item=None, force_icon=False):
    """a imagem do cartaz: retrato do mob (se não for fraco), o item na tinta, ou o ícone do tipo."""
    if mob and not force_icon and not portraits.weak(mob):
        return portraits.portrait(mob, portraits.SIZE_LARGE if size == "large" else portraits.SIZE_SMALL)
    if item is not None and not force_icon:
        return icone_de_item(item)
    return icone(KINDS[kind]["icon"])


def badge(img, text, cx, cy):
    plate = badge_plate(len(text))
    img.alpha_composite(plate, (cx - plate.width // 2, cy - 7))
    font.draw(img, 0, cy - 4, text, CREAM, center=cx + 1)


def fitted(pic, size):
    """a imagem do tamanho exato da área do cartaz: centralizada; o que sobrar é cortado por igual dos lados."""
    _, _, w, h = LAYOUT[size]["image"]
    pic = pic.crop(pic.getbbox() or (0, 0, 1, 1))
    if pic.height > h:
        top = (pic.height - h) // 2
        pic = pic.crop((0, top, pic.width, top + h))
    if pic.width > w:
        left = (pic.width - w) // 2
        pic = pic.crop((left, 0, left + w, pic.height))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(pic, ((w - pic.width) // 2, (h - pic.height) // 2))
    return out


def poster(kind, size, image=None, name=None, count=None, reward=None, quest="", mob=None, item=None,
           force_icon=False):
    k, lay = KINDS[kind], LAYOUT[size]
    width, _ = SIZES[size]
    im = paper(kind, size)
    band = k["style"] == "tarja"
    color = CREAM if band else k["accent"]
    font.draw(im, 0, lay["title_y_band" if band else "title_y"], k["title"], color, center=width // 2)

    pic = image or picture(kind, size, mob=mob, item=item, force_icon=force_icon)
    x, y = lay["image"][:2]
    im.alpha_composite(fitted(pic, size), (x, y))

    has_badge = bool(count and count > 1)
    short = k["seal"] if size == "large" else (k["seal"] or has_badge)
    sx, sy = lay["scribble_short" if short else "scribble"][:2]
    seed = sum(map(ord, quest or kind))
    im.alpha_composite(scribble(size, seed % SCRIBBLES, short), (sx, sy))
    # no 1x1 o selo e o carimbo disputam o mesmo canto: o carimbo (informação) vence
    if k["seal"] and not (size == "small" and has_badge):
        im.alpha_composite(seal(), tuple(lay["seal"]))
    if has_badge:
        badge(im, f"×{count}", *lay["badge"])

    if size == "large":
        lines = wrap_name(name) if name else []
        if lines is None:
            raise ValueError(f"o nome '{name}' não cabe em 2 linhas: a quest precisa de cartaz.nome")
        for i, line in enumerate(lines):
            top = lay["name_y_single"] if len(lines) == 1 else lay["name_y"] + i * lay["name_step"]
            font.draw(im, 0, top, line, INK[0], center=width // 2)
        if reward:
            font.draw(im, 0, lay["reward_y"], reward.upper(), RED, center=width // 2)
    return im
