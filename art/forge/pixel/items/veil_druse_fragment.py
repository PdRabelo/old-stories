"""Fragmento de drusa do Véu (V3). Investimento: simples. O que sobra quando a extração da drusa falha
(docs/OFICIOS_FERRARIA.md 13.2): lascas grossas do mesmo cristal do Cajado do Véu, sem rocha, com a quebra plana e
clara no topo (é ela que diz "partido"; uma ponta inteira leria cristal inteiro ou espinho). Vai para o rebolo virar
pó."""
from forge.pixel.core import Sprite, Canvas

META = dict(name="Fragmento de drusa do Véu", name_en="Veil Druse Fragment", kind="item",
            out="item/veil_druse_fragment.png", focus=(13, 13), silhouette="par",
            compare=["amethyst_shard", "prismarine_shard"],
            desc="Lascas de uma drusa que se partiu na extração. Moídas, ainda viram pó de drusa.")

# o mesmo cristal do Cajado do Véu (veil_staff.CRISTAL), do Véu profundo ao Lume
CRISTAL = [(22, 62, 78), (38, 112, 126), (70, 172, 176), (140, 228, 214), (226, 254, 248)]

# cada lasca: contorno (sentido horário a partir da base esquerda) e a face da quebra (polígono do topo plano)
PAR = [
    dict(body=[(5.0, 24.6), (6.6, 10.4), (11.0, 5.4), (17.4, 7.8), (19.4, 23.0), (12.6, 27.4)],
         cut=[(6.6, 10.4), (11.0, 5.4), (17.4, 7.8), (12.4, 11.0)], ridge=((12.4, 11.0), (12.6, 27.4))),
    dict(body=[(17.0, 26.8), (19.4, 17.2), (24.4, 13.6), (28.4, 16.6), (27.6, 26.0), (22.8, 28.6)],
         cut=[(19.4, 17.2), (24.4, 13.6), (28.4, 16.6), (23.8, 19.0)], ridge=((23.8, 19.0), (22.8, 28.6))),
    dict(body=[(3.2, 29.0), (4.4, 26.2), (8.6, 25.8), (9.6, 28.8)], cut=None, ridge=((6.4, 26.0), (6.4, 29.0))),
]
UM = PAR[:1]


def _shards(c, kind):
    spec = PAR if kind == "par" else UM
    return [(c.poly(d["body"]), d) for d in spec]


def silhouettes():
    c = Canvas(32)
    out = {}
    for key in ("par", "um"):
        m = None
        for mask, _ in _shards(c, key):
            m = mask if m is None else m | mask
        out[key] = m
    return out


def build():
    s = Sprite("veil_druse_fragment", size=32, color="free", focus=META["focus"])
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    for i, (mask, d) in enumerate(_shards(c, META["silhouette"])):
        left = c.halfplane(*d["ridge"])              # a face à esquerda da aresta pega a luz
        p = s.part(f"shard{i}", mask, CRISTAL, material="crystal", core=0.3, z=i, sep="dark",
                   facets=[(left, (-0.75, -0.35, 1.0)), (~left, (0.7, 0.45, 1.0))])
        if d["cut"]:                                 # a quebra: face plana voltada para cima, a mais clara
            p.mark(c.poly(d["cut"]) & mask, 3)
    return s
