"""Esquecimento. Ícone de efeito 36x36: uma cabeça de perfil, de olho apagado, que se desfia pela nuca; os fios sobem e levam o resto.
Por dentro não há nada: é o vão do Campeão."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._mago import fita

META = dict(name="Esquecimento", name_en="Forgetting", kind="effect", out="mob_effect/forgetting.png",
            focus=(18, 15), silhouette="cabeca", desc="Ícone do efeito Esquecimento (36x36; o jogo desenha em 18x18 de GUI).")

PELE = [(48, 38, 60), (78, 64, 92), (116, 100, 128), (158, 142, 164), (200, 186, 200)]
VAO = [(12, 5, 18), (22, 10, 34), (44, 20, 62)]
FIO = [(116, 48, 146), (184, 108, 255), (243, 228, 255)]
LASCAS = ((25.2, 8.6, 1.7), (29.6, 11.6, 1.2), (28.6, 5.2, 1.3), (32.4, 7.6, 0.9), (31.8, 2.8, 0.8), (24.0, 3.6, 1.0))


def _shape(c):
    perfil = c.poly([(9.0, 11.4), (12.0, 8.0), (17.6, 6.4), (23.6, 8.2), (27.2, 13.0), (27.0, 19.4), (24.4, 23.4), (24.0, 27.0), (27.4, 33.0),
                     (11.6, 33.0), (12.8, 29.0), (9.2, 28.8), (7.6, 27.2), (8.4, 25.0), (7.2, 23.6), (8.0, 21.8), (4.6, 20.4), (7.8, 15.8)])
    # o alto da nuca já foi: a quebra desce em três dentes, da testa à base do crânio
    fora = c.poly([(12.6, 0), (12.6, 9.6), (15.8, 11.6), (16.2, 15.4), (19.6, 14.8), (20.6, 19.2), (23.6, 18.4), (24.4, 22.0), (36, 22.0), (36, 0)])
    resto = perfil & ~fora
    oco = (perfil & fora) & c.poly([(12.6, 9.0), (18.4, 9.4), (23.4, 13.6), (25.4, 20.0), (24.0, 22.6), (12.0, 22.6)])
    fios = [fita(c, [(18.0, 13.2), (19.0, 8.0), (18.0, 2.6)], [0.7, 0.6, 0.3]),
            fita(c, [(22.6, 17.6), (27.0, 15.6), (33.4, 16.6)], [0.7, 0.6, 0.3])]
    lascas = [c.rect(round(x - r), round(y - r), round(x + r) - 1, round(y + r) - 1) for x, y, r in LASCAS]
    return dict(resto=resto, oco=oco, fios=fios, lascas=lascas, fora=fora)


def silhouettes():
    p = _shape(Canvas(36))
    out = p["resto"] | p["oco"]
    for f in (*p["fios"], *p["lascas"]):
        out = out | f
    return {"cabeca": out}


def build():
    s = Sprite("effect_forgetting", size=36, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()["cabeca"]
    p = _shape(c)
    s.part("oco", p["oco"], VAO, profile="flat", z=0, cast=False)
    s.part("resto", p["resto"], PELE, profile="round", depth=1.0, z=2, sep="ink", bias=0.0)
    s.part("beira", p["resto"] & p["fora"].grow(), FIO, profile="flat", z=3, cast=False, bias=0.3)
    s.part("olho", c.rect(9, 18, 12, 19) & p["resto"], VAO, profile="flat", z=4, cast=False)
    for i, f in enumerate(p["fios"]):
        s.part(f"fio{i}", f, FIO, profile="flat", z=5, cast=False, bias=0.1)
    for i, f in enumerate(p["lascas"]):
        s.part(f"lasca{i}", f, FIO if i % 2 else PELE[1:], profile="flat", z=5, cast=False, bias=0.25)
    return s
