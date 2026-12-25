"""Piscar (V3). Skill arcana do Mago: o corpo claro sai para a direita e o que ficou para trás é a silhueta dele em runas, já se
desfazendo em losangos. Dois corpos iguais, um cheio e um vazado: é a leitura da skill. Conteúdo; a moldura "arcano" é outra camada."""
from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import FUNDO, RUNA, VIOLETA, losango, mago_correndo

META = dict(name="Piscar", name_en="Arcane Blink", kind="skill", frame="arcano", out="item/skill_arcane_blink.png",
            focus=(20, 10), silhouette="dois", desc="Ícone de skill (Mago, arcano): silhueta de runas atrás, o corpo saindo à frente.")

def _shape(c):
    corpo, vao = mago_correndo(c, 14, 6)
    eco, _ = mago_correndo(c, 5, 6)
    cacos = [losango(c, p, r) for p, r in (((6, 8), 1), ((5, 12), 0), ((9, 5), 0), ((5, 26), 0), ((8, 23), 0))]
    return corpo, vao, eco, cacos


def silhouettes():
    corpo, _, eco, cacos = _shape(Canvas(32))
    m = corpo | eco
    for k in cacos:
        m = m | k
    return {"dois": m}


def build():
    s = Sprite("skill_arcane_blink", size=32, color="free", focus=META["focus"], max_colors=22)
    c = s.c
    s.silhouette = silhouettes()["dois"]
    corpo, vao, eco, cacos = _shape(c)
    e = s.part("eco", eco, FUNDO, profile="flat", z=0, cast=False, outer=None)
    e.mark(eco.edge(), RUNA[1])
    e.mark(eco.edge() & Mask((c.X * 2 + c.Y * 3).astype(int) % 5 == 0), RUNA[3])       # o traço é de runas, não um contorno liso
    e.mark(eco.edge() & Mask((c.X < 9) & ((c.X + c.Y).astype(int) % 3 == 0)), FUNDO[1])      # as costas já se desfazem
    for i, k in enumerate(cacos):
        s.part(f"caco{i}", k, RUNA, profile="flat", z=1, cast=False, bias=0.1, outer=None)
    p = s.part("corpo", corpo, VIOLETA, profile="round", depth=1.3, z=3, bias=0.2, sep="ink")
    p.mark(corpo & ~corpo.shift(-1, 0) & Mask(c.Y < 20), 1)                    # luz na frente: é para lá que ele vai
    p.mark(vao, FUNDO[0])
    return s
