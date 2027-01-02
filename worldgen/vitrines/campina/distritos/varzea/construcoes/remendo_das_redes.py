"""O remendo das redes: o estrado de Kaelor no meio da folha grande.

Ficha: a folha entre o barco dos achados e a rua é a única que não balança, e é nela que Kaelor conserta rede. Há dois montes: o que ele remenda, e o que ele
jura que o Bocudo rasgou. Mostra de longe a quem duvida; de perto não deixa, porque o corte é reto (ver `espera_do_bocudo`).

Coordenadas: x leste, z sul, y=0 o nível da folha (62). Quem passa de folha em folha cruza em z 5..8.
"""

from __future__ import annotations

import math

from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "passo": dict(olho=[-6, 2.7, 6], alvo=[1, 1.6, -1], fov=74),
    "rua": dict(olho=[9, 2.7, 7], alvo=[-1, 1.6, -1], fov=74),
}


def construir() -> Obra:
    o = Obra("remendo_das_redes")
    L = no_lugar(o, piso=62)
    L.vestir(o, -14, 14, -12, 14)
    estrado = {(x, z) for x in range(-5, 6) for z in range(-4, 4) if math.hypot(x / 1.35, z) <= 2.5 + 0.9 * (o.ruido("borda", x, z, 1.7) - 0.5)}
    for x, z in sorted(estrado):
        o.por(x, 0, z, S("spruce_planks") if o.ruido("tabua", x, z * 0.4, 1.5) < 0.6 else S("oldstories:archipelago_plank"))
        for y in (1, 2, 3):
            o.ar(x, y, z)
        o.chao[x, z] = 0
    # o toldo: a vela que sobrou, esticada em quatro varas, alta do lado de quem chega e baixa do lado do rio: meio bloco por fileira, e nunca mais grossa que meio bloco.
    # Chato, e depois de tampa estufada, o pano branco lia como laje de concreto (duas rodadas de crítica cega)
    for x, z, alto in ((-3, -2, 3), (3, -2, 3), (-3, 2, 2), (3, 2, 2)):
        o.por(x, 0, z, S("spruce_planks"))
        o.chao[x, z] = 0
        for y in range(1, alto + 1):
            o.por(x, y, z, papel("vara", part="single", waterlogged=False))
    lona = {(x, z) for x in range(-3, 4) for z in range(-2, 3)} - {(0, 2), (1, 2)}
    for x, z in sorted(lona):
        y, meia = {-2: (4, "bottom"), -1: (3, "top"), 0: (3, "top"), 1: (3, "bottom"), 2: (3, "bottom") if abs(x) == 3 else (2, "top")}[z]
        if x in (-1, 0, 1) and z == 0:                                                       # o meio pesa e faz barriga
            meia = "bottom"
        remendo = (x, z) in ((1, -1), (-1, 1))                                               # a listra é o que diz que é pano; branco, leu laje até com remendo
        o.por(x, y, z, S("mangrove_slab" if remendo else "warped_slab" if x % 2 else "oldstories:sail_cloth_slab", type=meia, waterlogged=False))
    for x in (-3, -2, 0, 1, 3):                                                              # só a beira baixa tem franja, com falhas
        o.por(x, 3, -2, papel("pano", face="ceiling", facing="north", look=0), so_vazio=True)
    # o trabalho: o monte que ele remenda, a banqueta, a agulha e o fio; do outro lado, o que o Bocudo rasgou
    for x, z, s in ((0, 0, papel("rede_monte", face="floor", facing="south", look=1)), (-1, 0, papel("banqueta", facing="east")), (0, -2, papel("rolo_corda", face="floor", facing="south", look="meada")),
                    (-3, -1, papel("barril", face="floor", facing="south")), (1, -2, papel("cesto", face="floor", look="peixe")),
                    (2, 0, papel("rede_monte", face="floor", facing="east", look=2)), (1, 1, papel("banqueta", facing="north")), (-1, -2, papel("cesto", face="floor", look="fundo"))):
        o.por(x, 1, z, s)
    o.por(-1, 2, 1, S("lantern", hanging=True, waterlogged=False))
    for k in ("-3,3,-1", "-2,2,2", "2,2,2"):
        o.aceitar(f"solto:{k}", "a lona é uma peça só: cada fileira desce meio bloco e encosta na vizinha pela aresta, e as quatro varas seguram as quinas")
    o.nota("o remendo das redes (a céu aberto): Kaelor de tarde, Nym quando deixam; a rede do Bocudo ninguém toca")
    return o
