"""A sapateira: quem entra no Vau pela estrada da capital deixa aqui a bota de couro.

Ficha: a água estraga o couro, e no Vau se anda molhado. Quem chega pendura a bota na viga, lava o pé na tina e desce descalço. Na volta, leva. Algumas botas estão
aqui desde a cheia: os donos voltaram pelo rio. Theryn enche a tina toda manhã e passa sebo em todas, também nessas.

Coordenadas: x leste (para o morro), z sul; a estrada passa a oeste, e o telheiro abre para ela.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "chega": dict(olho=[1, "+1.7", -9], alvo=[2, "+1.6", 0], fov=76),
    "frente": dict(olho=[-5, "+1.7", 1], alvo=[2, "+1.4", 0], fov=78),
    "sai": dict(olho=[-5, "+1.7", 8], alvo=[1, "+2", 0], fov=74),
}


def construir() -> Obra:
    o = Obra("sapateira")
    L = no_lugar(o, piso=62)
    L.vestir(o, -12, 14, -14, 14)
    T = o.g(0, 0)
    vao = [(x, z) for x in range(0, 5) for z in range(-4, 5)]
    nt.abrir(o, vao, lambda x, z: T, S("grass_block", snowy=False), face=lambda x, y, z: S("mossy_cobblestone" if o.ruido("arrimo", x + y, z, 2.0) > 0.45 else "cobblestone"))
    nt.aterro(o, [(x, z) for x in range(0, 4) for z in range(-3, 4)], T, lambda x, y, z: S("packed_mud"), ate=3)
    nt.chao(o, [(x, z) for x in range(-1, 4) for z in range(-3, 4) if o.g(x, z) == T], [("packed_mud", 4), ("gravel", 2), ("coarse_dirt", 2)], "pisado", 3.0)
    # o estrado, só onde se senta
    for z in range(-2, 3):
        for x in (2, 3):
            o.por(x, T, z, S("spruce_planks") if o.ruido("tabua", x, z * 0.5, 1.4) < 0.6 else S("oldstories:archipelago_plank"))
    # os esteios: dois altos na frente, tortos de altura, e a parede de pedra atrás
    for z in (-3, 3):
        for y in range(T + 1, T + 4):
            o.por(0, y, z, papel("tora_redonda_pilar", part="single"))
        for y in range(T + 1, T + 3):
            o.por(4, y, z, S("stripped_spruce_log", axis="y"))
    for z in range(-2, 3):
        for y in (T + 1, T + 2):
            if not o.cheio(4, y, z) and o.g(4, z) < y:
                o.por(4, y, z, S("cobblestone" if o.ruido("fundo", y, z, 1.6) < 0.5 else "mossy_cobblestone"))
    for z in range(-4, 5):                                                                   # a viga das botas e a de trás
        o.por(0, T + 4, z, papel("tora_redonda_viga", axis="z", part="single"))
        o.por(4, T + 3, z, S("spruce_log", axis="z")) if o.g(4, z) < T + 3 else None
    for z in range(-3, 4):
        o.por(1, T + 4, z, S("spruce_slab", type="bottom", waterlogged=False))
    telha = lambda x, z: S("oldstories:moss_roof_slab" if o.ruido("telha", x, z, 1.8) < 0.62 else "dark_oak_slab", type="bottom", waterlogged=False)
    for z in range(-4, 5):                                                                   # o telhado: cai para o morro, meio bloco por passo, com uma falha
        for x, y, meia in ((-1, 5, "bottom"), (0, 5, "bottom"), (1, 4, "top"), (2, 4, "top"), (3, 4, "bottom"), (4, 4, "bottom")):
            if (x, z) in ((-1, 4), (-1, -4)):
                continue
            s = telha(x, z)
            o.por(x, T + y, z, S(s.name, type=meia, waterlogged=False))
    # as botas: duas a duas, com a falha de quem já foi
    for z, k, vira in ((-2, 0, "west"), (-1, 0, "south"), (1, 1, "west"), (2, 0, "north")):
        o.por(0, T + 3, z, papel("achado", face="ceiling", facing=vira, look=k))
    # sentar, lavar, enxugar
    for z, p in ((-1, "left"), (0, "middle"), (1, "right")):
        o.por(3, T + 1, z, papel("banco", facing="west", part="single"))
    o.por(3, T + 1, 2, papel("cesto", face="floor", look="fundo"))
    o.por(3, T + 1, -2, papel("barril", face="floor", facing="west"))
    o.por(1, T + 1, -2, S("water_cauldron", level=3))
    o.por(1, T + 1, 2, papel("banqueta", facing="west"))
    for z, k in ((-1, 2), (1, 0)):
        o.por(3, T + 3, z, papel("varal", face="ceiling", facing="west", look=k), so_vazio=True)
    o.por(0, T + 3, 0, S("lantern", hanging=True, waterlogged=False))
    for x in range(-3, 0):                                                                   # o capim de beira d'água fechava a estrada bem na frente
        for z in range(-6, 8):
            if (x, z) not in o.passeio and o.acaso("sobra", x, z) < 0.8:
                o.ar(x, o.g(x, z) + 1, z)
    for k, z in enumerate((-4, 4, 5)):                                                       # as varas de passar o vau, para quem não conhece o fundo
        x = 0 if k else -1
        if not o.cheio(x, o.g(x, z) + 1, z):
            o.por(x, o.g(x, z) + 1, z, papel("vara", part="single", waterlogged=False))
    for x, z, p in ((-2, -4, "fern"), (2, -6, "short_grass"), (1, 6, "fern"), (-1, 6, "azure_bluet"), (3, 6, "short_grass"), (4, -6, "fern")):
        nt.planta(o, x, z, S(p))
    o.chegada(1, T + 1, 0)
    o.nota("a sapateira (a céu aberto): Theryn enche a tina de manhã; quem chega da capital para aqui antes de descer")
    rejunte(o)
    return o
