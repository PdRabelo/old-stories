"""Revide (V3). Passiva-chave do Guerreiro: escudo de aço enegrecido com três rebites em brasa, um por golpe bloqueado.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import BRASA, NEGRO, tudo

META = dict(name="Revide", name_en="Riposte", kind="skill", frame="ferro", out="item/skill_riposte.png",
            focus=(15, 14), silhouette="broquel",
            desc="Ícone de skill (Guerreiro, passiva-chave): três rebites em brasa num escudo escuro.")


def _shape(c):
    return dict(escudo=c.poly([(5.2, 6.4), (10, 6.6), (15.5, 4.6), (21, 6.6), (25.8, 6.4), (25.6, 14), (23.6, 19.6), (19.8, 24), (15.5, 27), (11.2, 24), (7.4, 19.6), (5.4, 14)]))


def silhouettes():
    return {"broquel": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_riposte", size=32, color="free", focus=META["focus"], max_colors=22)
    c = s.c
    s.silhouette = silhouettes()["broquel"]
    p = _shape(c)
    s.part("escudo", p["escudo"], NEGRO, material="metal", band=0.42, z=0, bias=0.12)
    dentro = c.poly([(7.4, 8.6), (10.6, 8.6), (15.5, 6.8), (20.4, 8.6), (23.6, 8.6), (23.4, 13.8), (21.6, 18.6), (18.4, 22.2), (15.5, 24.4), (12.6, 22.2), (9.4, 18.6), (7.6, 13.8)])
    s.part("chapa", dentro, NEGRO[:3], profile="round", depth=0.8, z=1, bias=-0.1, sep="dark", cast=False)
    for i, (x, y) in enumerate(((10, 11), (15, 15), (20, 19))):   # cada rebite: o clarão no aço, a cabeça em brasa, o miolo claro
        s.part(f"lume{i}", c.ellipse((x, y), (3.3, 3.3)), [(58, 24, 20), (92, 34, 20)], profile="flat", z=3, cast=False, outer=None)
        s.part(f"rebite{i}", c.ellipse((x, y), (2.1, 2.1)) - c.at((x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)), BRASA[:3], profile="flat", z=4, cast=False, bias=-0.05, outer=None)
        s.touch(c.rect(x - 1, y - 1, x, y), BRASA[3])
    return s
