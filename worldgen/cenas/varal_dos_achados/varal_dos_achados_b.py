"""A jangada dos achados: a versão pequena, para um braço de água estreito.

Quatro toras amarradas, um mastro com a verga atravessada e um pano recolhido; os achados pendem da verga, dos dois lados de quem
atravessa. Coordenadas locais: x ao longo da jangada, z na travessia; o convés fica em y=-1, no nível da água.
"""

from __future__ import annotations

from mesa.obra.casco import madeira
from mesa.obra.encaixe import agua_de_teste, terreno_de_teste
from mesa.obra.kit import Obra, S, papel

VISTAS = {
    "chegada": dict(olho=[-1.5, 1.7, -9.5], alvo=[0.3, 2.2, 1], fov=72),
    "margem": dict(olho=[9, 2.4, -17], alvo=[0, 2.6, 0], fov=54),
    "noite": dict(olho=[-9, 1.8, 13], alvo=[0, 2.6, 0], fov=58, noite=True),
}


def construir() -> Obra:
    o = Obra("varal_dos_achados_b")
    terreno_de_teste(o, lambda x, z: -6 + round(2 * o.ruido("leito", x, z, 6.0)), -14, 14, -14, 14)
    agua_de_teste(o, -1)
    tabua = madeira(o, "conves", {"spruce_planks": 5, "oak_planks": 2, "dark_oak_planks": 1.5}, 3.0)
    for x in range(-5, 6):
        for z in range(-3, 4):
            ponta = abs(x) + 0.8 * abs(z) + 1.6 * o.ruido("ponta", x, z, 1.8)
            if ponta < 6.4:
                o.por(x, -1, z, S("stripped_spruce_log", axis="x") if z in (-3, 0, 3) else tabua(x, -1, z))
    # o mastro atravessa a jangada até o leito: é ele que a segura no lugar
    for y in range(o.g(0, 0) + 1, 8):
        o.por(0, y, 0, S("dark_oak_log", axis="y") if y < 0 else papel("tora_redonda_pilar", part="single"))
    for x in range(-4, 5):
        if x:
            o.por(x, 4, 0, papel("tora_redonda_viga", axis="x", part="single"))
    for x in range(-3, 4):                                    # o pano recolhido em cima da verga, com uma ponta caída
        if x:
            o.por(x, 5, 0, S("white_wool" if x % 3 else "smooth_sandstone"))
    o.por(4, 5, 0, S("white_wool"))
    o.por(1, 7, 0, S("red_wool"))
    o.por(1, 6, 0, S("red_wool"))
    o.por(2, 7, 0, S("red_wool"))
    o.por(0, 8, 0, S("lantern", hanging=False, waterlogged=False))
    for x, look, corda in ((-4, 4, 1), (-3, 0, 0), (-1, 6, 1), (2, 5, 1), (4, 3, 0)):
        for k in range(corda):
            o.por(x, 3 - k, 0, papel("corda", part="single"))
        o.por(x, 3 - corda, 0, papel("achado", face="ceiling", facing="south", look=look))
    for x in (-2, 1, 3):
        o.por(x, 3, 0, S("lantern", hanging=True, waterlogged=False))
    o.por(3, 0, 2, papel("barril", face="floor", facing="south"))
    o.por(-3, 0, 2, S("chest", facing="south", type="single", waterlogged=False))
    o.chegada(0, 0, -3)
    o.chegada(0, 0, 3)
    return o
