"""Prévia de ícones de skill juntos: grandes, e na barra a GUI 2x e 3x (tamanho real).
python -m forge.pixel.bar_preview <saida.png> <nome> [<nome> ...]   (build antes; lê out/pixel/<nome>_composed.png)"""
import sys

from PIL import Image

from forge.pixel.__main__ import OUT

FUNDO, SLOT = (24, 22, 28, 255), (52, 48, 60, 255)


def main(out, names):
    ims = [Image.open(OUT / f"{n}_composed.png").convert("RGBA") for n in names]
    w = len(ims) * 272 + 16
    page = Image.new("RGBA", (w, 400), FUNDO)
    for i, im in enumerate(ims):
        big = im.resize((256, 256), Image.NEAREST)
        page.alpha_composite(big, (16 + i * 272, 16))
    x = 16
    for k in (2, 3, 4):                                       # o jogo desenha o ícone em 16 px de GUI
        for im in ims:
            page.paste(SLOT, (x, 300, x + 16 * k + 6, 306 + 16 * k))
            page.alpha_composite(im.resize((16 * k, 16 * k), Image.NEAREST), (x + 3, 303))
            x += 16 * k + 10
        x += 24
    page.save(OUT / out)
    print(OUT / out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
