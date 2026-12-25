"""Lâmina Faminta (V3). Ícone de efeito 36x36: a lâmina em chama preta de miolo roxo, com três dentes.
O mesmo desenho do ícone da skill, mais simples, para ler em 18x18 de GUI."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO_FRIO, BREU, ROXO

META = dict(name="Lâmina Faminta", name_en="Hungry Blade", kind="effect", out="mob_effect/hungry_blade.png",
            focus=(18, 21), silhouette="lamina", desc="Ícone do efeito Lâmina Faminta (36x36; o jogo desenha em 18x18 de GUI).")


def _shape(c):
    fogo = (c.rect(3, 13, 32, 20) | c.poly([(3, 14), (4.4, 9), (12, 5), (13.6, 14)]) | c.poly([(11, 14), (14, 7), (25, 2), (23.6, 14)]) | c.poly([(22, 14), (25, 9.6), (32.4, 6.4), (32.5, 14)]))
    dentes = [c.poly([(x, 19), (x + 9.6, 19), (x + 9.6, 21), (x + 4.8, 33), (x, 21)]) for x in (3, 13, 23)]
    return dict(fogo=fogo, borda=fogo.grow(), dentes=dentes, tudo=fogo.grow() | dentes[0] | dentes[1] | dentes[2])


def silhouettes():
    return {"lamina": _shape(Canvas(36))["tudo"]}


def build():
    s = Sprite("effect_hungry_blade", size=36, color="free", focus=META["focus"], max_colors=18)
    c = s.c
    s.silhouette = silhouettes()["lamina"]
    p = _shape(c)
    s.part("borda", p["borda"], ROXO, profile="flat", z=0, cast=False, bias=0.25)
    s.part("fogo", p["fogo"], BREU, profile="flat", z=1, cast=False)
    miolo = c.rect(6, 15, 30, 16) | c.taper((8, 14), (10, 9), 1.4, 0.5) | c.taper((18, 14), (21.6, 7), 1.8, 0.5) | c.taper((28, 14), (30, 10), 1.3, 0.5)
    s.part("miolo", miolo, ROXO[1:], profile="flat", z=2, cast=False)
    for i, d in enumerate(p["dentes"]):
        s.part(f"dente{i}", d, ACO_FRIO[2:], profile="flat", z=3, cast=False, bias=0.1)
        s.parts[-1].mark(d & ~d.shift(-2, 0), -1.4)
    return s
