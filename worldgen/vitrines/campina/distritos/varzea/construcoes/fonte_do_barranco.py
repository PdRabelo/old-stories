"""A fonte do barranco: a água que nasce limpa, desce em poços e passa por baixo da trilha.

Ficha: a água do rio traz gente e traz doença; a da fonte, não. Ivarn sobe aqui com o cesto e lava as faixas da curandeira no poço do meio, e deixa as limpas
secando na pedra quente. Mais acima, na fenda, não se lava nada: é dali que se bebe.

Coordenadas: x leste (para o remanso), z sul, y=0 o nível do remanso (62). A trilha cruza em x 0..3.
"""

from __future__ import annotations

from mesa.obra import agua, natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "trilha": dict(olho=[-2.5, "+1.8", -12], alvo=[-5, "+2.4", 0], fov=76),
    "volta": dict(olho=[3.5, "+1.8", 10], alvo=[-6, "+2.4", -2], fov=78),
    "baixo": dict(olho=[9, "+5", -4], alvo=[-7, "+1", 0], fov=74),
}


def construir() -> Obra:
    o = Obra("fonte_do_barranco")
    L = no_lugar(o, piso=62)
    L.vestir(o, -24, 20, -16, 16)

    def rocha(x, y, z):
        n = o.ruido("veio", x + 0.5 * y, z + 1.3 * y, 2.6)
        return S("moss_block" if n > 0.74 else "mossy_cobblestone" if n > 0.54 else "stone" if n > 0.24 else "andesite")
    trilha = o.g(1, -5)                                                                      # a altura em que se cruza
    # o paredão: duas pedras de tamanhos diferentes que quase se encostam, e a maior ainda avança por cima da fenda
    topo = trilha + 9
    nt.pedra(o, (-8.6, trilha + 3.2, -4.6), (3.4, 6.4, 3.8), rocha, "p1", 0.55)
    nt.pedra(o, (-8.0, trilha + 2.4, 4.2), (3.4, 5.4, 4.4), rocha, "p2", 0.55)
    nt.pedra(o, (-12, trilha + 4.4, -0.6), (3.6, 5.2, 4.2), rocha, "p3", 0.5)
    nt.pedra(o, (-3.6, trilha + 0.2, -5.6), (1.6, 1.5, 1.4), rocha, "p4")
    nt.pedra(o, (-2.4, trilha + 0.1, 4.8), (1.3, 1.3, 1.7), rocha, "p5")
    nt.abrir(o, nt.faixa([(-3, -8), (-2, 1), (0.5, 12)], 8.5, o, "anfiteatro"), lambda x, z: trilha + max(0, -3 - x) // 2 + max(0, abs(z - 1.5) - 8) // 1,
             lambda x, y, z: S("moss_block") if o.ruido("anf", x, z, 2.0) > 0.2 else S("grass_block", snowy=False), rocha)     # o barranco aberto em concha: da trilha se vê a queda inteira
    nt.chao(o, nt.faixa([(-4, -6), (-2, 0), (-3, 6)], 5.5, o), [("moss_block", 3), ("grass_block", 4), ("gravel", 2)], "beira", 2.2)

    # a água: a boca na fenda, o patamar onde ela bate, o poço que passa por baixo da trilha, e o resto do caminho até o remanso
    FENDA, NASCE = -1, max(y for y in range(trilha + 3, topo + 4) if o.cheio(-10, y, -1)) - 1
    for x in range(-10, -4):                                                                 # a fenda, aberta de cima a baixo na pedra
        for y in range(trilha + 3, topo + 6):
            for z in (FENDA, FENDA + 1):
                if o.cheio(x, y, z) and (z == FENDA or y > trilha + 5 or o.acaso("fenda", x, y) < 0.5):
                    o.ar(x, y, z)
    redondo = lambda cx, cz, rx, rz: [(x, z) for x in range(int(cx - rx) - 1, int(cx + rx) + 2) for z in range(int(cz - rz) - 1, int(cz + rz) + 2)
                                      if ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1 + 0.7 * (o.ruido("poco", x, z, 1.6) - 0.5)]
    patamar = [(-7, -1), (-7, 0), (-6, -1), (-6, 0)]
    grande = [c for c in redondo(-1.2, 0.2, 3.9, 2.9) if c not in patamar]
    niveis = [(NASCE, [(-10, FENDA), (-10, FENDA + 1)]), (trilha + 3, patamar), (trilha - 1, grande), (trilha - 3, [c for c in redondo(5.2, 0.8, 1.9, 1.7) if c not in grande]),
              (1, [(x, z) for x in range(9, 13) for z in (1, 2) if o.g(x, z) >= 1])]
    ag = nt.pocos(o, niveis, rocha, leito=lambda x, y, z: S("gravel" if o.acaso("leito", x, z) < 0.6 else "stone"), abre=2)
    for x in (-9, -8):                                                                       # a água corre pela fenda até a beira e cai
        for z in (FENDA, FENDA + 1):
            for y in range(NASCE, NASCE + 3):
                o.ar(x, y, z)
            o.por(x, NASCE - 1, z, rocha(x, NASCE - 1, z))
    for y in range(trilha + 4, NASCE + 3):
        for x in (-7, -6, -5, -4):
            for z in (FENDA, FENDA + 1):
                o.ar(x, y, z)
    agua.assentar(o)

    # as tábuas da trilha por cima do poço, cada uma de um tamanho
    for x, a, b in ((0, -4, 4), (1, -3, 4), (2, -4, 3)):
        for z in range(a, b + 1):
            if any((x, z + k) in ag for k in (-1, 0, 1)):
                o.por(x, trilha, z, S("oldstories:archipelago_plank") if x == 1 else S("spruce_planks"))
                for y in (1, 2, 3):
                    o.ar(x, trilha + y, z)

    # samambaia e broto na umidade, nas beiradas que não são passagem
    for (x, z), y in sorted(ag.items()):
        for i, j in nt.LADOS:
            q = (x + i, z + j)
            if q in ag or -1 <= q[0] <= 3 or o.acaso("verde", *q) > 0.6:
                continue
            alto = max((yy for yy in range(y - 2, y + 4) if o.cheio(q[0], yy, q[1]) and o.get(q[0], yy, q[1]).name != "minecraft:water"), default=None)
            if alto is None or o.cheio(q[0], alto + 1, q[1]):
                continue
            k = o.acaso("qual", *q)
            o.por(q[0], alto, q[1], S("moss_block"))
            o.por(q[0], alto + 1, q[1], S("fern") if k < 0.45 else papel("broto", face="floor", facing="east", look=int(k * 10) % 2) if k < 0.6 else S("moss_carpet") if k < 0.8 else
                  papel("moita", face="floor", facing="south"))
    for z, y in ((-3, trilha + 5), (2, trilha + 4), (-5, trilha + 6)):                       # raiz e cogumelo na face molhada
        x = next((x for x in range(-3, -12, -1) if o.cheio(x, y, z)), None)
        if x is not None and not o.cheio(x + 1, y, z):
            o.por(x + 1, y, z, papel("cogumelo_tronco", face="wall", facing="east", look=abs(z) % 4))

    # as faixas secando na pedra ao sol, e o que ele trouxe
    vz = 6                                                                                    # um pau roliço em duas forquilhas: pano no chão lia como neve
    yv = max(o.g(x, vz) for x in range(-5, 0)) + 3
    for x in (-5, -1):
        for y in range(o.g(x, vz) + 1, yv):
            o.por(x, y, vz, papel("vara", part="single", waterlogged=False))
    for x in range(-5, 0):
        o.por(x, yv, vz, papel("tora_redonda_viga", axis="x", part="single"))
        if x in (-4, -3, -2):
            o.por(x, yv - 1, vz, papel("pano", face="ceiling", facing="south", look=(0, 2, 1)[x + 4]), so_vazio=True)
    for x, z, s in ((-1, 5, papel("cesto", face="floor", look="roupa")), (-1, -5, papel("barril", face="floor", facing="south"))):
        o.por(x, o.g(x, z) + 1, z, s)
    o.nota("a fonte (a céu aberto): bebe-se na fenda, lava-se no poço do meio")
    rejunte(o)
    return o
