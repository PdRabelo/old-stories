"""Lâmina Faminta (V3). Skill do Guerreiro: a lâmina em chama preta de miolo roxo, com dentes triangulares de aço no fio.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO_FRIO, BREU, ROXO, tudo

META = dict(name="Lâmina Faminta", name_en="Hungry Blade", kind="skill", frame="ferro", out="item/skill_hungry_blade.png",
            focus=(15, 17), silhouette="dentes",
            desc="Ícone de skill (Guerreiro): lâmina em chama preta de miolo roxo, dentes no fio.")


def fio(x):
    """A linha do fio: sobe da guarda para a ponta."""
    return 18.6 - 0.5 * (x - 7)


def _shape(c):
    lamina = c.poly([(6.6, fio(6.6) - 6.4), (19, fio(19) - 6.0), (27.6, 5.0), (27, fio(27)), (6.6, fio(6.6))])
    chama = [c.poly([(x, fio(x) - 4), (x + dx, y), (x + w, fio(x + w) - 4)]) for x, w, dx, y in ((6.6, 8.4, 7.4, 4.0), (13.4, 7.6, 9.4, 2.6))]
    fogo = chama[0] | chama[1] | lamina
    return dict(
        borda=fogo.grow() & c.rect(4, 4, 27, 27), fogo=fogo,
        dentes=[c.poly([(x, fio(x) - 1), (x + 5, fio(x + 5) - 1), (x + 5, fio(x + 5)), (x + 2.6, fio(x) + h), (x, fio(x))])
                for x, h in ((7.4, 6.2), (12.4, 6.2), (17.4, 5.6), (22.4, 4.4))],
        guarda=c.capsule((5.0, 8.6), (6.6, 22.0), 1.2),
        farrapos=[c.poly([(11.4, 26.6), (13.6, 24.0), (13.4, 26.8)]), c.poly([(18.6, 23.6), (21.2, 20.6), (20.8, 24.0)])])


def silhouettes():
    return {"dentes": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_hungry_blade", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["dentes"]
    p = _shape(c)
    s.part("borda", p["borda"], ROXO, profile="flat", z=0, cast=False, bias=0.2, outer=None)
    s.part("fogo", p["fogo"], BREU, profile="flat", z=1, cast=False, outer=None)
    miolo = c.empty()                                            # o miolo roxo sobe por dentro de cada língua
    for x, dx, y in ((11.0, 2.4, 9.0), (18.0, 3.0, 6.4)):
        miolo = miolo | c.taper((x, fio(x) - 3.0), (x + dx, y), 1.1, 0.3, cap1=True)
    s.part("miolo", (miolo | c.capsule((8.4, fio(8.4) - 2.6), (25, fio(25) - 2.6), 0.8)) & p["fogo"], ROXO[1:], profile="flat", z=2, cast=False, bias=-0.1, outer=None)
    for i, d in enumerate(p["dentes"]):                          # aço frio, colados ao fio: o ponto claro do ícone
        s.part(f"dente{i}", d, ACO_FRIO[2:], profile="flat", z=3, bias=0.12, cast=False)
        s.parts[-1].mark(d & ~d.shift(-1, 0), -1.4)
    for i, d in enumerate(p["farrapos"]):
        s.part(f"farrapo{i}", d, ROXO[1:], profile="flat", z=3, cast=False, outer=None)
    s.part("guarda", p["guarda"], ACO_FRIO, material="metal", z=5, sep="dark", bias=0.05)
    return s
