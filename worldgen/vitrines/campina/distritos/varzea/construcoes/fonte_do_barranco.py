"""A fonte do barranco: a água que nasce limpa, desce em poços e passa por baixo da trilha.

Ficha: a água do rio traz gente e traz doença; a da fonte, não. Ivarn sobe aqui com o cesto e lava as faixas da curandeira no poço do meio, e deixa as limpas
secando na pedra quente. Mais acima, na fenda, não se lava nada: é dali que se bebe.

Coordenadas: x leste (para o remanso), z sul, y=0 o nível do remanso (62). A trilha cruza em x 0..3.
"""

from __future__ import annotations

from mesa.obra import cascata, formacao, natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "trilha": dict(olho=[3.5, "+1.8", -7], alvo=[-9, 8.5, 0], fov=76),
    "volta": dict(olho=[3.5, "+1.8", 8], alvo=[-9, 8.5, -1], fov=76),
    "baixo": dict(olho=[13, "+4", -5], alvo=[-7, 6, 1], fov=70),
    "alto": dict(olho=[10, 20, 14], alvo=[-8, 7, 0], fov=60),
}


def construir() -> Obra:
    o = Obra("fonte_do_barranco")
    L = no_lugar(o, piso=62)
    L.vestir(o, -28, 22, -18, 18)

    def rocha(x, y, z):
        n = o.ruido("veio", x + 0.5 * y, z + 1.3 * y, 2.6)
        return S("mossy_cobblestone" if n > 0.66 else "stone" if n > 0.28 else "andesite" if n > 0.12 else "tuff")
    trilha = o.g(1, -5)                                                                      # a altura em que se cruza
    # a pedra de onde ela nasce: três lajes de tamanhos diferentes encostadas, a do meio aberta de cima a baixo, e as que já rolaram barranco abaixo
    for c, r, n, solto in (((-15.0, 12.4, -9.4), (4.8, 6.0, 3.6), "p1", 0.55), ((-16.5, 12.5, 3.2), (4.4, 5.4, 3.6), "p2", 0.55), ((-20.0, 15.5, -1.8), (4.0, 5.6, 4.4), "p3", 0.5),
                           ((-11.4, 9.4, -7.4), (2.4, 3.0, 2.2), "p4", 0.5), ((-10.6, 9.0, 6.8), (2.0, 2.4, 2.6), "p5", 0.5), ((-3.4, trilha + 0.2, -6.2), (1.6, 1.5, 1.4), "p6", 0.5),
                           ((6.4, 2.4, -2.8), (1.7, 1.5, 1.4), "p7", 0.5), ((9.6, 1.0, 4.8), (1.3, 1.4, 1.8), "p8", 0.5)):
        nt.pedra(o, c, r, rocha, n, solto)

    janela = lambda x, z: -11 <= x <= -3 and -7 <= z <= -2                                   # por onde quem vem do norte vê a queda de cima: a beira fica baixa
    nt.abrir(o, nt.faixa([(-6, -7), (-6.5, 0), (-5, 8)], 8.5, o, "concha"), lambda x, z: trilha + min(1 + (x < -7) if janela(x, z) else 99, max(0, round((-4 - x) * 0.75 + max(0, abs(z - 1) - 5) * 0.8 + 3.4 * (o.ruido("onda", x, z, 3.2) - 0.45) * (x < -5)))),
             lambda x, y, z: S("moss_block") if o.ruido("anf", x, z, 2.4) > 0.3 else S("grass_block", snowy=False), rocha)     # a concha aberta: da trilha se vê a água de cima a baixo
    # a água: nasce na fenda, cai para o norte na prateleira onde se bebe, dobra para o sul, cai de novo no poço de lavar, passa debaixo das tábuas e desce miúda até o remanso
    alto, poco = 15, trilha                                                                  # o poço fica na altura da grama: um bloco abaixo, quem vem pela trilha não o via
    nascente = cascata.riacho(o, [(-19, -2.4), (-15.6, -2.8), (-12.6, -4.2), (-9.6, -3.4), (-7.4, 0.4), (-5, 0.6), (-2.2, 0.2)], alto, poco, (0.6, 1.0), quedas=((0.34, 5), (0.7, 3)), pedra=rocha,
                              torto=0.5, poco=1.5, chave="alto")
    descida = cascata.riacho(o, [(-1.6, 0.4), (2.4, 0.8), (5.4, 2.6), (7.6, 0.6), (10.2, 0.2), (12.0, 2.4), (15.0, 2.6)], poco - 1, 0, (0.9, 2.0), pedra=rocha, torto=0.9, chave="baixo")
    ag = {**nascente, **descida}
    for x in (-21, -20, -19, -18):                                                           # a fenda: escura, funda, mais alta que larga
        for z in (-3, -2):
            for y in range(alto, alto + (5 if x > -20 else 3)):
                if o.cheio(x, y, z) and (z == -2 or o.acaso("fenda", x, y) < 0.7):
                    o.ar(x, y, z)
    o.por(-20, alto, -2, S("water", level=0))
    cascata.correr_e_fechar(o, rocha)

    # a queda de baixo abre em dois braços, com uma pedra na boca: inteira, com cinco de largura por três de altura, lia como chapa de vidro
    bocas = [(x, z, y1) for x, z, y1, y0 in cascata.quedas_de(o.b) if y0 == poco + 1 and y1 - y0 >= 1]
    if len(bocas) >= 4:
        mx, mz = sum(b[0] for b in bocas) / len(bocas), sum(b[1] for b in bocas) / len(bocas)
        x, z, y1 = min(bocas, key=lambda b: (b[0] - mx) ** 2 + (b[1] - mz) ** 2)
        for dx, dz, sobe in ((0, 0, 1), (-1, 0, 2), (-1, 1, 1), (0, 1, 0)):
            for y in range(poco - 1, y1 + sobe + 1):
                o.por(x + dx, y, z + dz, rocha(x + dx, y, z + dz))
                o.rochedo.add((x + dx, y, z + dz))
            o.chao[x + dx, z + dz] = y1 + sobe
        cascata.correr_e_fechar(o, rocha)

    # as tábuas da trilha por cima do rego, cada uma de um tamanho
    for x, a, b in ((0, -3, 4), (1, -2, 4), (2, -3, 3), (3, -2, 4)):
        for z in range(a, b + 1):
            if any((x, z + k) in ag for k in (-1, 0, 1)):
                o.por(x, trilha, z, S("oldstories:archipelago_plank") if x == 1 else S("spruce_planks"))
                for y in (1, 2, 3):
                    o.ar(x, trilha + y, z)
                o.chao[x, z] = trilha
    cascata.vestir(o)
    nt.mato(o, [(x, z) for x in range(-20, -2) for z in range(-12, 15) if not janela(x, z)], 0.42, "concha")
    for z, y in ((2, 12), (1, 9), (-7, 14)):                                               # raiz e cogumelo na face molhada
        x = next((x for x in range(-6, -22, -1) if o.cheio(x, y, z)), None)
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
            o.por(x, yv - 1, vz, papel("pano", face="ceiling", facing="south", look=(0, 2, 1)[x + 4]))
    for x, z, s in ((-1, 5, papel("cesto", face="floor", look="roupa")), (-2, -8, papel("barril", face="floor", facing="south"))):
        o.por(x, o.g(x, z) + 1, z, s)
    o.nota("a fonte (a céu aberto): bebe-se na fenda, lava-se no poço do meio")
    rejunte(o)
    formacao.sem_terra_nua(o, rocha)
    o.aceitar("escorre:-15,14,-3", "é o degrau de um bloco logo abaixo da fenda, entre as duas pedras, antes da primeira queda")
    o.aceitar("escorre:5,3,2", "é o leito do riacho, raso de propósito, entre as duas beiras de pedra")
    return o
