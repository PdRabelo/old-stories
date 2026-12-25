"""Robustez (V3). Passiva de vida do Guerreiro: o gibão de placas de aço quase preto, forro roxo-escuro nas frestas.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO_FRIO, ROXO, tudo

META = dict(name="Robustez", name_en="Sturdiness", kind="skill", frame="ferro", out="item/skill_sturdiness.png",
            focus=(15, 16), silhouette="gibao",
            desc="Ícone de skill (Guerreiro, passiva de vida): gibão de placas quase preto, forro roxo-escuro.")


def _shape(c):
    meio = [(15.5, 10.4), (12.6, 5.0), (8.4, 4.6), (7.4, 8.6), (5.4, 12.6), (7.6, 18.6), (5.4, 27.2), (15.5, 27.2)]
    return dict(gibao=c.poly(meio + [(31 - x, y) for x, y in meio[::-1]]))


def silhouettes():
    return {"gibao": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_sturdiness", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["gibao"]
    p = _shape(c)
    s.part("gibao", p["gibao"], ACO_FRIO[:4], profile="flat", z=0, bias=-0.2)
    g = s.parts[-1]
    g.mark(c.rect(4, 4, 11, 27), 0.5)                            # o lado da luz
    for y in (13, 18, 23):
        s.part(f"vao{y}", c.rect(5, y, 26, y) & p["gibao"], ROXO[:3], profile="flat", z=1, cast=False, bias=-0.15, outer=None)   # o forro entre as placas
        g.mark(c.rect(5, y + 1, 26, y + 1), 0.9)
    s.part("abertura", c.rect(15, 9, 16, 27) & p["gibao"], ROXO[:3], profile="flat", z=2, cast=False, bias=-0.15, outer=None)
    cava = p["gibao"] & (~p["gibao"]).grow() & (c.rect(4, 6, 9, 18) | c.rect(22, 6, 27, 18))
    s.part("cava", cava, ROXO[:3], profile="flat", z=2, cast=False, bias=0.1)
    borda = [(15.5, 10.4), (12.6, 4.4), (10.4, 4.4), (15.5, 14.0)]
    s.part("gola", (c.poly(borda) | c.poly([(31 - x, y) for x, y in borda])) & p["gibao"], ROXO[:3], profile="flat", z=3, cast=False, bias=0.1)
    rebites = [(x, y) for y, xs in ((10, (10,)), (15, (9, 12)), (20, (9, 12)), (25, (8, 12))) for x in xs]
    rebites += [(31 - x, y) for x, y in rebites]
    s.touch(c.at(*rebites), (138, 148, 172))
    s.touch(c.at(*[(x, y + 1) for x, y in rebites]), ACO_FRIO[0])
    return s
