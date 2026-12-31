"""Corisco (docs/REFINO.md 2; ficha art/forge/fichas/item_corisco.md): a "pedra de corisco" da crendice, que o povo diz que desce com o
raio e guarda em casa contra tempestade. Uma gota de pedra escura e lisa, pesada, com o caminho do raio preso por dentro, e a lasca que
se soltou dela. Investimento: simples. Ponto focal: a forquilha do risco. Nada do verde-água do Véu: o risco é cor de palha."""
from forge.pixel.core import Canvas, Sprite

META = dict(name="Corisco", name_en="Thunderstone", kind="item", out="item/corisco.png", focus=(15, 15), silhouette="gota",
            compare=["flint", "raw_iron"],
            desc="Dizem que desce com o raio. Os ferreiros jogam no fogo para o ferro pegar força.")

STONE = [(24, 24, 32), (40, 40, 50), (60, 61, 72), (88, 90, 100), (128, 130, 138), (176, 178, 180)]
STREAK, STREAK_EDGE, HEART = (244, 226, 160), (170, 138, 84), (255, 248, 220)
DROP = [(20.6, 2.6), (24.4, 6.4), (25.4, 12.0), (23.6, 19.0), (18.8, 24.8), (12.4, 27.4), (6.8, 25.2), (4.6, 19.6), (6.6, 13.4), (12.0, 7.4)]
CHIP = [(22.6, 24.0), (26.6, 21.4), (28.8, 24.6), (26.4, 28.6), (22.4, 28.2)]
BOLT = [(19.4, 6.2), (15.8, 11.4), (18.2, 13.8), (13.4, 18.8), (14.6, 21.0), (10.8, 24.0)]
FORK = [(15.4, 16.6), (20.0, 18.4)]
FORK_B = [(16.4, 11.8), (11.4, 13.4)]


def silhouettes():
    c = Canvas(32)
    return {"gota": c.poly(DROP) | c.poly(CHIP), "so_gota": c.poly(DROP)}


def build():
    s = Sprite("corisco", size=32, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    drop, chip = c.poly(DROP), c.poly(CHIP)
    p = s.part("stone", drop, STONE, material="stone", profile="round", depth=2.4, z=1)
    # polida pelo rio e pela mão: um brilho comprido no ombro, e a barriga mais escura
    p.mark(c.path([(12.6, 9.6), (8.8, 14.0)], 0.9) & drop, 2)
    p.mark(c.path([(22.4, 17.0), (17.0, 23.8)], 1.3) & drop, -1)
    s.part("chip", chip, STONE, material="crystal", core=0.2, z=2, sep="dark",
           facets=[(c.halfplane((25.4, 21.6), (24.4, 28.6)), (-0.7, -0.4, 1.0)), (~c.halfplane((25.4, 21.6), (24.4, 28.6)), (0.7, 0.5, 0.9))])
    for path, r in ((BOLT, 1.0), (FORK, 0.7), (FORK_B, 0.7)):
        s.touch(c.path(path, r) & drop - drop.edge(), STREAK_EDGE)
    s.touch(c.path(BOLT, 0.45) & drop - drop.edge(), STREAK)
    s.touch(c.path([(15.4, 16.6), (18.0, 17.6)], 0.4) & drop, STREAK)
    s.touch(c.at((17, 13), (16, 14), (15, 16), (14, 17)) & drop, HEART)
    s.touch(c.path([(25.6, 23.6), (25.2, 26.0)], 0.4) & chip, STREAK)
    return s
