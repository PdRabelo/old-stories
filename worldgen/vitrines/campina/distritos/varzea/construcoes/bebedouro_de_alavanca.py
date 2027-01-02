"""O bebedouro de alavanca: a vara comprida que tira água do rio para o bicho de quem viaja.

Ficha: burro não desce barranco molhado. Quem chega do norte amarra o dele aqui, baixa a ponta da vara no rio e enche o cocho. Cada tropeiro que passa põe uma
pedra no contrapeso; já tem pedra demais, e a vara sobe sozinha com um tranco. O sal é Orren quem repõe.

Coordenadas: x leste, z sul, y=0 o nível do rio (62). O rio fica a oeste (x < -2); a estrada do norte passa em x 6..11.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.forma import Cobertura, Espinha, firmar
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.telhado import Telhado

VISTAS = {
    "estrada": dict(olho=[6, "+1.8", 8], alvo=[-1, 4, -1], fov=78),
    "norte": dict(olho=[11.5, "+1.8", -11], alvo=[0, 3.6, -2], fov=76),
    "rio": dict(olho=[-9, 3.4, 5], alvo=[2, 3.6, -1], fov=76),
}


def construir() -> Obra:
    o = Obra("bebedouro_de_alavanca")
    L = no_lugar(o, piso=62)
    L.vestir(o, -16, 18, -18, 16)
    nt.chao(o, nt.faixa([(-1, 1), (1, -3), (4, -7), (6, -1)], 7.5, o), [("packed_mud", 4), ("coarse_dirt", 4), ("grass_block", 2)], "casco", 4.0)

    # a forquilha, o eixo e a vara deitada, em repouso: um pau roliço comprido, a corda e o balde na ponta do rio, as pedras na outra
    alto = max(o.g(0, z) for z in (-1, 1)) + 5
    for z in (-1, 1):
        for y in range(o.g(0, z), alto + (2 if z < 0 else 1)):
            o.por(0, y, z, papel("tora_redonda_pilar", part="single") if y > o.g(0, z) else S("dark_oak_log", axis="y"))
    o.por(0, alto - 1, 0, papel("tora_redonda_viga", axis="z", part="single"))
    for x in range(-8, 5):
        o.por(x, alto, 0, papel("tora_redonda_viga", axis="x", part="single"))
    for y in range(3, alto):                                                                 # a corda e o balde, pendurado logo acima da água
        o.por(-8, y, 0, papel("corda", part="single"), so_vazio=True)
    o.por(-8, 2, 0, S("cauldron"))
    o.por(4, alto - 1, 0, papel("corda", part="single"))                                     # o contrapeso: um barril velho, cheio das pedras de quem passou
    o.por(4, alto - 2, 0, papel("barril", face="floor", facing="north"))
    for x, z, s in ((3, 1, S("cobblestone_slab", type="bottom", waterlogged=False)), (5, 1, papel("seixo", face="floor", facing="north", look=1))):
        o.por(x, o.g(x, z) + 1, z, s, so_vazio=True)
    for z in (-1, 0, 1):                                                                     # a tábua de onde se puxa
        for x in (-3, -2, -1):
            if o.g(x, z) <= 0:
                o.por(x, 0, z, S("spruce_planks"))
                o.ar(x, 1, z)

    # o cocho de pedra, com a água parada
    c = max(o.g(x, z) for x in (2, 3, 4) for z in range(-8, -3)) + 1
    for x in (2, 3, 4):
        for z in range(-8, -3):
            for y in range(o.g(x, z) + 1, c):
                o.por(x, y, z, S("cobblestone"))
            if x == 3 and -8 < z < -4:
                o.por(x, c - 1, z, S("cobblestone"))
                o.por(x, c, z, S("water", level=0))
            else:
                o.por(x, c, z, S("mossy_cobblestone" if o.ruido("cocho", x, z, 1.5) > 0.5 else "cobblestone"))
    o.por(2, c + 1, -8, S("moss_carpet"))
    # a coberta do cocho: quem espera a chuva espera aqui, com o bicho. Quatro esteios, a palha torta, e o lado do rio mais baixo
    cob = Cobertura("coberta", Espinha([(3, -9.4), (3, -2.6)], 2.5), lambda t, l: c + (2.7 if l < 0 else 3.2), lambda t, l: c + 5.0 + 0.9 * abs(2 * t - 1),
                    aba=0.6, aba_fim=0.5, telha="oldstories:kingdom_thatch", forro=S("spruce_planks"))
    tel = Telhado()
    tel.juntar(cob)
    tel.assentar(o)
    firmar(o, tel)
    for x, z in ((1, -9), (5, -9), (1, -3), (5, -3)):
        for y in range(o.g(x, z) + 1, tel.fundo.get((x, z), c + 3)):
            o.por(x, y, z, papel("tora_redonda_pilar", part="single"))
    topo = tel.fundo[3, -6] - 1
    o.por(3, topo, -6, S("lantern", hanging=True, waterlogged=False))

    # o varão de amarrar, o feno e a pedra de sal
    for z in (-10, -7, -4):
        g = o.g(5, z)
        for y in range(g + 1, g + 3):
            o.por(5, y, z, S("spruce_fence", waterlogged=False))
    yv = max(o.g(5, z) for z in range(-10, -3)) + 2
    for z in range(-10, -3):
        o.por(5, yv, z, papel("tora_redonda_viga", axis="z", part="single"), so_vazio=z in (-10, -7, -4))
    por = lambda x, z, s, h=1: o.por(x, o.g(x, z) + h, z, s, so_vazio=True)
    por(3, -10, S("hay_block", axis="x"))
    por(2, -10, S("hay_block", axis="z"))
    por(3, -10, S("hay_block", axis="z"), 2)
    por(5, -2, S("dark_oak_log", axis="y"))
    por(5, -2, S("calcite"), 2)
    por(1, 3, papel("barril", face="lying", facing="south"))
    por(2, 2, papel("galho", face="floor", facing="north", look=1))
    # o monte de pedra: a que já não coube no barril. Cada tropeiro que passa deixa a sua
    for x, z, h, s in ((5, 2, 1, S("mossy_cobblestone_slab", type="bottom", waterlogged=False)), (6, 3, 1, papel("seixo", face="floor", facing="south", look=1)), (5, 3, 1, S("cobblestone")), (5, 3, 2, papel("seixo", face="floor", facing="west", look=2)),
                       (4, 3, 1, S("andesite_slab", type="bottom", waterlogged=False)), (6, 4, 1, papel("seixo", face="floor", facing="east", look=2)),
                       (4, 4, 1, papel("seixo", face="floor", facing="north", look=0)), (5, 4, 1, S("mossy_cobblestone_slab", type="bottom", waterlogged=False))):
        por(x, z, s, h)
    # o que o tropeiro largou para beber: a sela de banco, o cesto, a corda do burro
    por(1, 5, papel("banco", facing="south", part="single"))
    por(2, 5, papel("cesto", face="floor", look="fundo"))
    por(0, 4, papel("rolo_corda", face="floor", facing="south", look="dois"))
    for x in range(-7, 1):                                                                   # o junco da beira, aberto só onde a vara desce
        for z in (*range(3, 9), *range(-9, -2)):
            if o.g(x, z) in (0, 1) and any(o.g(x + i, z + j) < 0 for i, j in nt.LADOS) and o.acaso("junco", x, z) < 0.55:
                nt.planta(o, x, z, papel("moita") if o.acaso("qual", x, z) < 0.5 else S("fern"))
    o.aceitar("solto:4,3,0", "é o barril de pedras do contrapeso, pendurado na corda da outra ponta")
    o.aceitar("solto:-8,2,0", "é o balde, pendurado na corda da vara")
    o.nota("o bebedouro (a céu aberto): é de quem passa; o sal é Orren quem repõe")
    nt.meio_degrau(o, [(x, z) for x in range(5, 10) for z in range(-1, 3)])                  # a estrada do norte sobe ao passar pelo bebedouro
    rejunte(o)
    return o
