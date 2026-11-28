"""Secador de ervas (o gazebo do lote u0012): pavilhão aberto de oito lados onde a herbalista seca as ervas.

Silhueta: pavilhão de planta octogonal (cantos cortados, não caixa), piso de deck elevado sobre soco de pedra na borda
do degrau, seis pilares, telhado de pirâmide com ponta levantada. Varais de tora sob o teto com feixes de ervas
pendurados, bancada de debulha e cestos. Aberto para o rio a oeste.
Coordenadas: x leste, z sul, y=0 piso (deck). 7x7.
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.granja import folhagem_no_telhado, telha_viva
from mesa.obra.encaixe import escada_de_terreno, fundacao
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.modulos import pilar, viga
from mesa.obra.telhado import Telhado

# octógono em 7x7: cantos (0,0),(6,0),(0,6),(6,6) fora; (0,1),(1,0)... fazem o corte
def dentro(x, z):
    return 0 <= x <= 6 and 0 <= z <= 6 and not (min(x, 6 - x) + min(z, 6 - z) < 2)


def construir() -> Obra:
    o = Obra("secador_de_ervas")
    L = no_lugar(o)
    L.assentar(0, 6, 0, 6, como="mediana")
    L.vestir(o, -10, 18, -10, 18)
    o.frente = "oeste"
    pedra = mistura(o, {S("cobblestone"): 5, S("mossy_cobblestone"): 2, S("andesite"): 2}, "pedra")
    tabua = mistura(o, {S("spruce_planks"): 4, S("oak_planks"): 2}, "tabua")
    cels = [(x, z) for x in range(7) for z in range(7) if dentro(x, z)]
    for x, z in cels:
        fundacao(o, x, x, z, z, 0, pedra)
        o.por(x, 0, z, tabua(x, 0, z))
    # pilares nos vértices do octógono
    pil = [(2, 0), (4, 0), (6, 2), (6, 4), (4, 6), (2, 6), (0, 4), (0, 2)]
    for x, z in pil:
        pilar(o, x, z, 1, 3)
    for (x0, z0), (x1, z1) in zip(pil, pil[1:] + pil[:1]):                 # viga de topo (anel)
        n = max(abs(x1 - x0), abs(z1 - z0))
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i // max(n, 1)
            z = z0 + (z1 - z0) * i // max(n, 1)
            o.por(x, 4, z, S("stripped_dark_oak_log", axis="x" if z1 == z0 else "z"))
    # parapeito baixo nos lados, abertura a oeste (para o rio) e a leste (acesso)
    for x, z in cels:
        borda = dentro(x, z) and any(not dentro(x + dx, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if borda and (x, z) not in pil and (x, z) not in ((0, 3), (6, 3)):
            o.por(x, 1, z, S("spruce_fence", waterlogged=False, north=False, south=False, east=False, west=False))
    # varais: duas toras cruzando sob o teto, com as ervas penduradas
    for x in range(1, 6):
        for z in (2, 4):
            if dentro(x, z):
                o.por(x, 4, z, S("stripped_dark_oak_log", axis="x"))
                o.por(x, 3, z, S("hanging_roots", waterlogged=False))
    o.por(3, 3, 2, S("lantern", hanging=True, waterlogged=False))
    o.por(3, 3, 4, S("lantern", hanging=True, waterlogged=False))
    for x in (2, 4):
        o.por(x, 3, 3, S("hanging_roots", waterlogged=False))
        o.por(x, 4, 3, S("stripped_dark_oak_log", axis="x"))
    # bancada de debulha e cestos
    o.por(3, 1, 3, papel("mesa", facing="east", part="single"))
    o.por(1, 1, 3, papel("barril", face="floor", facing="east"))
    o.por(5, 1, 1, S("composter", level=3))
    o.por(1, 1, 5, S("hay_block", axis="y"))
    o.por(5, 1, 5, papel("barril", face="floor", facing="west"))
    # telhado: pirâmide com ponta
    tel = Telhado()
    tel.volume("teto", -1, 7, -1, 7, 5, forma="piramide", perfil=[1, 2, 1, 3], telha="spruce", forro=S("spruce_planks"),
               pontas=True)
    tel.assentar(o, contorno="stone_brick", onde=("espigao", "cumeeira"),
                 troca=telha_viva(o, "spruce", [("dark_oak", 0.0, 0.3), ("oak", 0.7, 1.01)], remendo=0.1))
    folhagem_no_telhado(o, tel, chance=0.14, musgo=0.2)
    escada_de_terreno(o, 6, 3, "east", 0, soleira=True)
    escada_de_terreno(o, 0, 3, "west", 0, soleira=True)
    dg.musgo_na_base(o, ate_y=1, chance=0.35)
    o.aceitar("caminho:2,5,2", "topo dos varais sob o telhado: vão do telhado, ninguém sobe")
    return o
