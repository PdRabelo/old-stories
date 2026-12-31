"""O barco dos achados: no meio da travessia, um barco parado cuja vela virou letreiro e cujo cordame virou varal.

Ficha: a cheia arrancou o barco do cais e ele parou aqui. Ninguém o tirou: amarraram nele o que o rio foi devolvendo. Quem
atravessa de folha em folha entra por um bordo e sai pelo outro, por baixo da retranca, e os objetos ficam à altura dos olhos. A
zeladora mora na popa e anota num livro quem veio buscar o quê.

Silhueta: de lado, das duas margens, um casco de borda curva com a vela grande e remendada em cima. É um barco antes de ser um varal.
Planta: a travessia corta o meio (x -2..1), de bordo a bordo. À proa, as cordas dos dois lados e a do estai; à popa, o castelo com a
porta para a travessia. Olhando da travessia para a proa, as cordas enquadram o que houver adiante.

Coordenadas locais: x ao longo do barco (proa em +x), z de bordo a bordo. O conves fica em y=-1, no nível da água.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.casco import Casco, madeira
from mesa.obra.encaixe import agua_de_teste, terreno_de_teste
from mesa.obra.kit import Obra, S, papel

NIVEL = -1
CONVES = -1
MASTRO = 3
PASSA = range(-2, 2)                               # a travessia, em x

VISTAS = {
    "margem": dict(olho=[-2, 2.0, -27], alvo=[-1, 4.6, 0], fov=60),
    "chegada": dict(olho=[-1.5, 1.7, -10.5], alvo=[0.5, 2.6, 2], fov=74),
    "proa": dict(olho=[-1.6, 1.7, 1.6], alvo=[9, 2.0, -0.3], fov=74),
    "popa": dict(olho=[2.2, 1.7, 1.6], alvo=[-8, 1.4, -0.6], fov=74),
    "alto": dict(olho=[19, 17, -22], alvo=[-1, 2.5, 0], fov=52),
    "noite": dict(olho=[6, 1.8, 24], alvo=[-1, 4.0, 0], fov=60, noite=True),
}


def terreno(o: Obra):
    terreno_de_teste(o, lambda x, z: -9 + round(2 * o.ruido("leito", x, z, 7.0)), -24, 24, -28, 28)
    agua_de_teste(o, NIVEL)


def construir() -> Obra:
    o = Obra("varal_dos_achados_a")
    terreno(o)
    pau = lambda x, y, z, eixo="y": o.por(x, y, z, papel("tora_redonda_pilar", part="single") if eixo == "y"
                                          else papel("tora_redonda_viga", axis=eixo, part="single"))
    no = lambda x, y, z, eixo: o.por(x, y, z, S("spruce_fence", waterlogged=False, east=eixo == "x", west=eixo == "x", north=eixo == "z", south=eixo == "z"))

    # ================================================================ o casco
    casco = Casco(comprimento=25, boca=9.6, pontal=4.0, x0=-12, y0=-4.0, tosa=2.4, lanca=1.6, popa=5.0, proa=2.2)
    costado = madeira(o, "costado", {"spruce_planks": 6, "stripped_spruce_wood": 2, "oak_planks": 1})
    escura = madeira(o, "cinta", {"dark_oak_planks": 1})
    conves = madeira(o, "conves", {"spruce_planks": 5, "oak_planks": 3, "dark_oak_planks": 1.5}, 4.0)

    def tabua(x, y, z):
        u = (x + 12) / 24
        alto = casco.borda(u) - 4.0 - y                       # quantos blocos abaixo da borda
        if alto < 0.5:
            return escura(x, y, z)
        if alto < 1.5 and o.ruido("tinta", x, z * 0.2 + y, 2.6) > 0.36:      # a faixa pintada, já descascando
            return S("warped_planks")
        return costado(x, y, z)

    def quebra(x, y, z):
        return y > CONVES and x in PASSA                      # os dois portalós, frente a frente
    partes = casco.assentar(o, tabua, caverna=S("dark_oak_wood", axis="y"), passo=3, piso=conves, y_piso=CONVES, quebra=quebra, lastro=S("dark_oak_planks"))
    # roda de proa: a madeira que sobe na ponta e se enrola, como a da canoa
    for y in range(-2, 5):
        o.por(12 + (y >= 2), y, 0, S("dark_oak_wood", axis="y"))
    o.por(12, 2, 0, S("dark_oak_planks"))
    o.por(12, 4, 0, S("dark_oak_stairs", facing="east", half="top", shape="straight", waterlogged=False))
    o.por(13, 5, 0, S("dark_oak_slab", type="bottom", waterlogged=False))
    o.por(12, 3, 0, S("lantern", hanging=True, waterlogged=False))
    # os portalós: a prancha até a folha, e a borda que volta a subir de cada lado deles
    for lado in (-1, 1):
        bordo = max(abs(z) for x, y, z in partes["piso"] if x == 0) + 1
        for x in (-1, 0):
            for z in range(bordo, bordo + 3):
                o.por(x, CONVES, lado * z, S("spruce_slab", type="top", waterlogged=True))
        for x in PASSA:
            o.por(x, CONVES, lado * bordo, S("dark_oak_planks"))
        for x in (-3, 2):
            pau(x, 1, lado * bordo)
            pau(x, 2, lado * bordo)
            o.por(x, 3, lado * bordo, S("lantern", hanging=False, waterlogged=False))
        o.chegada(0, 0, lado * (bordo + 2))

    # ================================================================ mastro, retranca, carangueja e a vela
    for y in range(-3, 15):
        pau(MASTRO, y, 0) if y > CONVES else o.por(MASTRO, y, 0, S("dark_oak_log", axis="y"))
    for x in range(-9, MASTRO):
        pau(x, 5, 0, "x")
    pico = lambda x: 11 + round((MASTRO - x) * 0.30)          # a verga de cima sobe para a popa
    for x in range(-8, MASTRO):
        pau(x, pico(x), 0, "x")
    vela = {}
    for x in range(-8, MASTRO):
        for y in range(6, pico(x)):
            u, v = (MASTRO - x) / 11, (y - 6) / 7
            if x < -5 and y < 6 + (-5 - x) * 1.7 + 1.5 * o.ruido("rasgo", x, y, 1.7):      # o canto que o vento levou
                continue
            bolsa = round(1.7 * math.sin(math.pi * min(max(u, 0.05), 0.95)) * math.sin(math.pi * min(max(v + 0.12, 0.05), 0.95)))
            vela[x, y] = bolsa
    for (x, y), b in vela.items():                            # o pano dobra sem se rasgar: cada bloco encosta no vizinho pela face
        pano = "smooth_sandstone" if ((x + 20) // 3) % 2 else "white_wool"               # os panos da vela, costurados em pé
        for z in range(min([b] + [vela[q] for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if vela.get(q, b) < b]), b + 1):
            o.por(x, y, z, S(pano))
    for (x0, y0), (l, a), cor in (((-2, 8), (3, 2), "red_wool"), ((-6, 11), (2, 2), "light_gray_wool"), ((1, 6), (2, 2), "brown_wool")):
        for x in range(x0, x0 + l):                           # os remendos
            for y in range(y0, y0 + a):
                for z in range(0, 3):
                    s = o.get(x, y, z)
                    if s is not None and s.name in ("minecraft:white_wool", "minecraft:smooth_sandstone"):
                        o.por(x, y, z, S(cor))
    # a bandeira e o lume do mastro
    o.por(MASTRO, 15, 0, S("lantern", hanging=False, waterlogged=False))
    for x, y, z in ((1, 14, 0), (1, 13, 0), (2, 13, 0), (2, 13, 1), (3, 13, 1), (3, 12, 1)):
        o.por(MASTRO + x, y, z, S("red_wool"))
    for x, y in ((-1, 9), (-4, 9)):                           # de noite a vela aparece das duas margens
        for z in (-2, 4):
            o.por(x, y, z, S("light", level=12, waterlogged=False))

    # ================================================================ os achados
    def pende(x, y, z, look, corda=0, vira="south"):
        """Um achado `corda` blocos abaixo de y."""
        for k in range(corda):
            o.por(x, y - 1 - k, z, papel("corda", part="single"))
        o.por(x, y - 1 - corda, z, papel("achado", face="ceiling", facing=vira, look=look))
    # na retranca, por cima de quem passa: um a um, em alturas que não se repetem
    for x, look, corda in ((-5, 3, 1), (-3, 5, 1), (-1, 2, 0), (1, 7, 0), (2, 1, 1)):
        pende(x, 5, 0, look, corda)
    for x in (-4, 0):
        o.por(x, 4, 0, S("lantern", hanging=True, waterlogged=False))
    # os dois varais de bordo, da travessia para a proa: poste, corda e achado à altura dos olhos
    for lado, zs, looks in ((-1, -2, (4, 6, 1)), (1, 2, (0, 2, 5))):
        z = zs
        for x in (4, 8):
            for y in range(CONVES + 1, 4):
                o.por(x, y, z, S("dark_oak_fence", waterlogged=False, north=False, south=False, east=y == 3 and x == 4, west=y == 3 and x == 8))
        o.por(8 if lado > 0 else 4, 4, z, S("lantern", hanging=False, waterlogged=False))
        for x in (5, 6, 7):
            no(x, 3, z, "x")
        for x, look in zip((5, 6, 7), looks):
            pende(x, 3, z, look, corda=0, vira="north" if lado > 0 else "south")
    # o estai: roupa na corda, do mastro até a proa
    for x, look in ((4, 0), (5, 2), (6, 1), (7, 3), (8, 4), (9, 0)):
        o.por(x, 5, 0, papel("varal", face="ceiling", facing="north", look=look))
    pau(10, 0, 0), pau(10, 1, 0), pau(10, 2, 0), pau(10, 3, 0), pau(10, 4, 0), pau(10, 5, 0)

    # ================================================================ o castelo de popa: a casa da zeladora
    X1 = -7                                                   # a parede da frente, com a porta
    dentro = {(x, z) for x, y, z in partes["piso"] if x <= X1}
    for x, z in sorted(dentro):
        beira = x == X1 or any((x + dx, z + dz) not in dentro for dx, dz in ((-1, 0), (0, 1), (0, -1)))
        if beira:
            for y in range(CONVES + 1, 3):
                if x == X1 and z in (0, 1) and y < 2:
                    continue                                  # a porta
                janela = y == 1 and (x == X1 and z in (-2, 3) or x < X1 and (x + z) % 3 == 0)
                o.por(x, y, z, papel("vitral") if janela else (S("dark_oak_planks") if y == 2 else costado(x, y, z)))
    alto = {}
    for x in range(-13, X1 + 2):                              # o teto arqueado, com beiral para os dois lados
        for z in range(-5, 6):
            if (x, z) in dentro or any((x + dx, z + dz) in dentro for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
                alto[x, z] = True
                fam = "dark_oak" if x in (X1 + 1, -13) or o.ruido("teto", x, z, 2.4) > 0.62 else "mangrove"
                if abs(z) <= 1:
                    o.por(x, 3, z, S(f"{fam}_planks"))
                    if z == 0:
                        o.por(x, 4, z, S("dark_oak_slab", type="bottom", waterlogged=False))
                elif (x, z) in dentro and abs(z) <= 4:
                    o.por(x, 3, z, S(f"{fam}_slab", type="bottom", waterlogged=False))
                else:
                    o.por(x, 2, z, S(f"{fam}_slab", type="top", waterlogged=False))
    # dentro: a luz, a estante do que ainda não tem etiqueta, o banco
    o.por(-9, 2, 0, S("lantern", hanging=True, waterlogged=False))
    fundo = min(x for x, z in dentro if z == 0)
    for z in (-1, 0, 1):
        o.por(fundo + 1, 0, z, papel("prateleira", facing="east", part="single"))
    o.por(-9, 0, 3, papel("banco", facing="north", part="single"))
    o.por(-8, 0, -2, papel("barril", face="floor", facing="south"))
    # fora, ao lado da porta: o livro de quem veio buscar, com vela, e o que acabou de chegar
    o.por(X1 + 1, 0, -1, S("lectern", facing="east", has_book=True, powered=False))
    o.por(X1 + 1, 0, -2, S("dark_oak_slab", type="top", waterlogged=False))
    o.por(X1 + 1, 1, -2, S("candle", candles=3, lit=True, waterlogged=False))
    o.por(X1 + 1, 0, 3, papel("barril", face="lying", facing="east"))
    o.por(X1 + 2, 0, 3, papel("barril", face="floor", facing="south"))
    o.posto("zeladora", X1 + 2, 0, -1, "east")

    # ================================================================ a amarra e o que o tempo pôs
    for y in range(o.g(11, -2) + 1, CONVES + 1):
        o.por(11, y, -3, S("chain", axis="y", waterlogged=y <= NIVEL)) if y > o.g(11, -3) else None
    for x, z in ((10, 1), (9, -1), (-6, -3), (-5, -3), (7, 1)):
        if (x, CONVES, z) in partes["piso"] and o.get(x, 0, z) is None:
            o.por(x, 0, z, S("moss_carpet"))
    dg.musgo_na_base(o, ate_y=-1, chance=0.12)
    return o
