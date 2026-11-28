"""Cogumelo da podridão: cresce no pântano pútrido, na fronteira corrompida."""
from forge.pixel.core import Sprite

META = dict(name="Cogumelo da podridão", name_en="Rot fungus", kind="plant", sound="grass",
            desc="Cogumelo do pântano pútrido: chapéu de Mácula, lamelas de Bile, cheiro de doença.")


def build():
    s = Sprite("rot_fungus")
    c = s.c
    # Cogumelo grande: pé torto e chapéu largo, que é o que se lê de longe.
    stem = c.path([(6.5, 15.2), (6.8, 11.5), (7.5, 8.5)], 1.1)
    s.part("stem", stem, "AEx", profile="bevel", depth=1.2, sep="dark")
    cap = c.ellipse((7.5, 7.0), (5.6, 3.4)) - c.rect(0, 9, 15, 15)
    skirt = c.rect(2, 8, 13, 8) & c.ellipse((7.5, 7.0), (5.9, 4.2))
    s.part("cap", cap | skirt, "ABC", profile="round", depth=1.9)
    s.part("gills", c.rect(3, 9, 12, 9) & c.ellipse((7.5, 7.0), (5.2, 4.4)), "AE",
           profile="flat", cast=False)
    # Manchas de Ferida no chapéu: a única cor acesa da paleta.
    s.touch(c.at((5, 5), (9, 4), (11, 7)), "D")
    # Cogumelo pequeno ao lado, para o tufo não ser simétrico.
    s.part("stem2", c.path([(12.5, 15.2), (12.5, 12.5)], 0.8), "Ex", profile="bevel", depth=1.0)
    s.part("cap2", c.ellipse((12.5, 11.8), (2.6, 1.8)) - c.rect(0, 13, 15, 15), "ABC",
           profile="round", depth=1.6)
    # Pé no chão: sombra em Tinta.
    s.part("root", c.rect(5, 15, 8, 15) | c.rect(11, 15, 13, 15), "0", profile="flat", outer=None)
    return {"plant": s}
