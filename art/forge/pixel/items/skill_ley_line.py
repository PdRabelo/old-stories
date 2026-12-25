"""Linha de Ley (V3). Um talho branco em diagonal parte uma runa grossa em duas metades desencontradas. Conteúdo; a moldura "arcano" é
outra camada."""
from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import CLARO, RUNA, VIOLETA, losango

META = dict(name="Linha de Ley", name_en="Ley Line", kind="skill", frame="arcano", out="item/skill_ley_line.png", focus=(16, 16),
            silhouette="partida", desc="Ícone de skill (Mago, arcano): um corte diagonal branco parte uma runa em duas metades.")


def _runa(c, dx, dy):
    P = lambda x, y: (x + dx, y + dy)                                                # noqa: E731
    w = 1.3
    return (c.capsule(P(16, 6), P(25, 16), w) | c.capsule(P(25, 16), P(16, 26), w) | c.capsule(P(16, 26), P(7, 16), w)
            | c.capsule(P(7, 16), P(16, 6), w)
            | c.capsule(P(16, 11.5), P(16, 20.5), 1.0))



def _shape(c):
    lado = c.X * 0.72 + c.Y - 16 * 1.72                                              # < 0: acima do corte (que sobe para a direita)
    cima = _runa(c, 1.8, -2.4) & Mask(lado < -3.4)
    baixo = _runa(c, -1.8, 2.4) & Mask(lado > 3.4)
    corte = c.poly([(2.5, 25.8), (15.0, 15.4), (29.5, 6.2), (17.0, 17.6)])
    cacos = [losango(c, p, r) for p, r in (((6, 12), 1), ((26, 21), 1), ((22, 25), 0), ((9, 7), 0))]
    return cima, baixo, corte, cacos


def silhouettes():
    a, b, k, cacos = _shape(Canvas(32))
    m = a | b | k
    for q in cacos:
        m = m | q
    return {"partida": m}


def build():
    s = Sprite("skill_ley_line", size=32, color="free", focus=META["focus"], max_colors=22)
    c = s.c
    s.silhouette = silhouettes()["partida"]
    cima, baixo, corte, cacos = _shape(c)
    p = s.part("cima", cima, RUNA, profile="flat", z=1, cast=False, bias=0.2)
    p.mark(cima & ~cima.shift(1, 1), 1)
    p = s.part("baixo", baixo, VIOLETA, profile="flat", z=1, cast=False, bias=0.0)
    p.mark(baixo & ~baixo.shift(1, 1), 1)
    for i, k in enumerate(cacos):
        s.part(f"caco{i}", k, RUNA, profile="flat", z=2, cast=False, bias=0.1, outer=None)
    s.part("corte", corte, [RUNA[3], CLARO, CLARO], profile="flat", z=3, cast=False, bias=0.5, glow=True)
    return s
