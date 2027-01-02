"""A casa da curandeira: um bojo redondo de palha com musgo, exatamente entre duas raízes do salgueiro maior, e um quarto novo que não coube nele.

Ficha: Maerwen e o neto Ivarn cabiam aqui: uma sala redonda entre as raízes e um nicho cavado debaixo do tronco, com duas camas. Este ano o rio trouxe
gente demais. Ela abriu a parede do sul, passou por baixo da raiz e levantou um quarto de tábua de caixote, com palha ainda amarela, para mais três camas.
Maerwen diz que não escreve receita nenhuma. O caderno do neto está debaixo da cama dele.

Silhueta: o bojo de musgo torto para o lado do tronco, a raiz passando por cima do flanco sul, e a empena nova e pontuda do outro lado dela.
Planta: a sala no meio; a oeste, um degrau acima e já dentro da terra, o nicho; a sul, por baixo da raiz, o quarto. Três formas, três idades.

Coordenadas: x leste, z sul, y=0 o piso da sala. A porta dá para leste, para a estrada do Porto. O chão cai de oeste para leste.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra import mobilia as mb
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import escada_de_terreno, patamar, rejunte
from mesa.obra.forma import Cobertura, Espinha, Fatias, Planta, firmar, quilha, testeira
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.mobilia import Canto
from mesa.obra.modulos import cano
from mesa.obra.telhado import Telhado

CX, CZ, R = 2.5, -3.0, 4.5                          # o bojo
TETO = 4                                            # onde a palha começa
NX0, NX1, NZ0, NZ1 = -6, -3, -5, -1                 # o nicho, por dentro
Q = (1, 8, 3, 8)                                    # o quarto novo, com as paredes
VISTAS = {
    "estrada": dict(olho=[14, 0.4, -9], alvo=[2, 3.4, -1], fov=72),
    "trilha": dict(olho=[17, 0.2, 9], alvo=[3, 3.4, 1], fov=70),
    "norte": dict(olho=[6, 2.6, -15], alvo=[1, 3.4, -3], fov=72),
    "alto": dict(olho=[19, 15, -13], alvo=[2, 2, 0], fov=54),
    "sul": dict(olho=[12, 3.4, 17], alvo=[3, 3, 2], fov=70),
    "noite": dict(olho=[17, 0.2, 9], alvo=[3, 3.4, 1], fov=70, noite=True),
    "sala": dict(olho=[5.4, 2.7, -1.2], alvo=[-0.5, 1.5, -4], fov=94),
    "nicho": dict(olho=[-2.4, 3.6, -2.4], alvo=[-6, 2.6, -3.6], fov=94),
    "camas": dict(olho=[2.4, 2.7, 4.4], alvo=[7, 1.5, 7], fov=94),
}

# a madeira das raízes que passam por aqui (x, z): (y mais baixo, y mais alto). A casa nunca ocupa estas células: quem veio primeiro foi a árvore
RAIZES = {(-1, -10): (0, 6), (0, -10): (0, 5), (1, -10): (-1, 3), (0, -8): (0, 4), (0, -7): (0, 5), (-1, -6): (1, 7), (-3, -5): (9, 9), (-2, -5): (8, 9), (-1, -5): (7, 7),
          (-4, -4): (9, 11), (-3, -4): (8, 10), (-2, -4): (7, 10), (-1, -4): (8, 9), (-4, -3): (9, 12), (-3, -3): (9, 11), (-2, -3): (8, 10), (-4, -2): (10, 11), (-3, -2): (10, 10),
          (-1, 0): (10, 10), (0, 1): (9, 10), (1, 1): (8, 8), (5, 1): (-3, 1), (6, 1): (-3, 1), (0, 2): (8, 10), (1, 2): (7, 9), (2, 2): (7, 8), (3, 2): (6, 6),
          (4, 2): (-2, 4), (5, 2): (-3, 3), (6, 2): (-3, 2), (0, 3): (9, 9), (1, 3): (8, 8)}


def construir() -> Obra:
    o = Obra("casa_da_curandeira")
    L = no_lugar(o, piso=68)
    L.vestir(o, -14, 24, -20, 22)
    o.frente = "leste"
    o.pisos = [1, 2]
    sala = Planta(Espinha([(CX, CZ)], R).colunas(0))
    quarto = Planta({(x, z) for x in range(Q[0], Q[1] + 1) for z in range(Q[2], Q[3] + 1)})

    pedra = mistura(o, {S("mossy_cobblestone"): 5, S("cobblestone"): 3, S("andesite"): 1}, "pedra")
    barro = mistura(o, {S("packed_mud"): 5, S("mud_bricks"): 3}, "barro")
    terra = mistura(o, {S("rooted_dirt"): 4, S("packed_mud"): 2, S("coarse_dirt"): 2}, "terra")
    taboa = lambda x, y, z: S("spruce_planks" if o.ruido("tabua", x, z * 0.35, 1.6) < 0.6 else "dark_oak_planks")
    caixote = lambda x, y, z: S("oldstories:archipelago_plank" if o.ruido("caixote", x + z, y * 1.4, 1.3) < 0.66 else "birch_planks" if o.acaso("claro", x, y, z) < 0.35 else "spruce_planks")
    raiz = lambda eixo="y": S("oak_wood", axis=eixo)
    novo = lambda eixo: S("stripped_spruce_log", axis=eixo)

    # ================================================================ a sala redonda: pedra no pé, barro na parede, raiz de esteio
    for x, z in sorted(sala.colunas):
        na_parede = (x, z) in sala.parede
        for y in range(min(o.g(x, z) + 1, 0), 0):
            o.por(x, y, z, pedra(x, y, z))
        o.por(x, 0, z, pedra(x, 0, z) if na_parede else taboa(x, 0, z))
        if na_parede:
            ang = math.degrees(math.atan2(z - CZ, x - CX)) % 360
            esteio = min(abs((ang - a + 180) % 360 - 180) for a in (38, 100, 160, 222, 280, 322)) < 7
            for y in range(1, TETO + 1):
                o.por(x, y, z, raiz() if esteio else pedra(x, y, z) if y == 1 else barro(x, y, z))

    # ================================================================ o bojo: palha velha com musgo, torta para o lado do tronco
    def centro(y):
        k = max(0.0, y - TETO)
        return CX - 0.13 * k, CZ + 0.05 * k

    def raio(y):
        return (R + 1.0) * (1 - (min(max(y - TETO, 0.0) / 5.7, 1.0)) ** 1.5) ** 0.67

    def palha(x, y, z):
        """O musgo toma a palha pelo lado da sombra; para o lado do sol ela ainda aparece, em mancha."""
        return "oldstories:moss_roof" if o.ruido("musgo", x + 0.3 * y, z, 3.6) < 0.60 - 0.035 * (x - CX) + 0.02 * (CZ - z) else "oldstories:kingdom_thatch"
    bojo = Fatias(centro, raio, TETO - 0.5, TETO + 5.6)
    bojo.erguer(o, palha, oco=1.3)
    for x, z in sorted(sala.colunas):                                                        # nem o mato do barranco entra no oco
        for y in range(1, TETO + 6):
            if o.get(x, y, z) is None and math.hypot(x - centro(y)[0], z - centro(y)[1]) < raio(y + 0.5):
                o.ar(x, y, z)

    # ================================================================ o quarto novo: tábua de caixote, palha amarela
    for x, z in sorted(quarto.colunas):
        na_parede = (x, z) in quarto.parede
        for y in range(min(o.g(x, z) + 1, 0), 0):
            if na_parede:
                o.por(x, y, z, S("cobblestone"))
        o.por(x, 0, z, S("cobblestone") if na_parede else S("oldstories:archipelago_plank") if (x + 1) % 3 else S("spruce_planks"))
    eixo = Espinha([(Q[0], 5.5), (Q[1], 5.5)], 3.0)
    cob = Cobertura("novo", eixo, lambda t, l: 4.0, lambda t, l: 7.6 + 0.9 * t, perfil="agua", aba=0.8, aba_fim=1.0, telha="oldstories:kingdom_thatch", forro=S("spruce_planks"))
    cob.faixas = [testeira("spruce", 1)]
    tel = Telhado()
    tel.juntar(cob)
    tel.assentar(o)
    firmar(o, tel)
    for x, z in sorted(quarto.colunas):
        for y in range(1, tel.fundo.get((x, z), 4)):
            if (x, z) in quarto.parede:
                if not o.cheio(x, y, z):
                    o.por(x, y, z, novo("y") if x in Q[:2] and z in Q[2:] else S("cobblestone") if x == Q[0] and y < 4 else caixote(x, y, z))
            elif o.get(x, y, z) is None:
                o.ar(x, y, z)

    # ================================================================ por baixo da raiz: a parede que ela abriu
    for x in (2, 3):
        o.por(x, 0, 2, S("spruce_planks"))
        for z in (1, 2, 3):
            for y in (1, 2):
                o.ar(x, y, z)
            o.por(x, 3, z, raiz("x") if z < 3 else novo("x"))
    for y in range(0, 5):
        o.por(1, y, 2, terra(1, y, 2) if y < 4 else raiz("z"))
        o.por(4, y, 2, raiz())                                                               # a própria raiz faz a parede da passagem
    for x in (2, 3):
        o.por(x, 4, 2, S("oldstories:moss_roof"))

    # ================================================================ o nicho debaixo do tronco
    VAO = (-4, -3)                                                                           # por onde se entra nele
    for x in range(NX0 - 1, NX1 + 2):
        for z in range(NZ0 - 1, NZ1 + 2):
            dentro = NX0 <= x <= NX1 and NZ0 <= z <= NZ1 or x == NX1 + 1 and z in VAO
            o.por(x, 1, z, taboa(x, 1, z) if dentro else terra(x, 1, z))
            for y in (2, 3, 4):
                if dentro and (x <= NX1 or y < 4):
                    o.ar(x, y, z)
                else:
                    o.por(x, y, z, raiz("z" if y == 4 and dentro else "y") if dentro or o.ruido("raiz", x + z, 0, 1.3) > 0.55 else terra(x, y, z))
            if x <= NX1 or o.g(x, z) >= 5:
                o.por(x, 5, z, raiz("x") if (x + z) % 3 == 0 else terra(x, 5, z))
    for z in VAO:                                                                            # o degrau, e o vão na parede redonda
        o.por(-1, 1, z, S("spruce_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
        for y in (2, 3):
            o.ar(-1, y, z)
        o.por(-1, 4, z, raiz("z"))

    # ================================================================ porta, janelas, chaminé
    PZ = -3
    for y in range(1, TETO + 1):
        o.tirar(7, y, PZ)
    for y, h in ((1, "lower"), (2, "upper")):
        o.por(6, y, PZ, S("spruce_door", facing="west", half=h, hinge="left", open=False, powered=False))
    o.por(6, 3, PZ, raiz("z"))
    o.por(6, 2, -2, papel("vitral"))
    o.por(3, 2, -7, papel("vitral"))
    for z in (5, 6):
        o.por(Q[1], 2, z, papel("vidro"))
    o.por(Q[1] + 1, 2, 4, papel("veneziana", face="wall", facing="east", look=0))
    o.por(Q[1] + 1, 2, 7, papel("veneziana", face="wall", facing="east", look=1))
    for y in (6, 7):
        o.por(Q[1], y, 5, papel("vidro"))
    for x in (4, 6):
        o.por(x, 2, Q[3], papel("vidro"))

    # ================================================================ a sala: o fogo, o tacho, os vidros, e receita nenhuma à vista
    o.comodo("sala", 1, 1, -5, 4, 3, -1)
    with o.em("sala"):
        o.por(2, 1, -6, S("furnace", facing="south", lit=True))
        o.por(3, 1, -6, S("water_cauldron", level=3))
        o.por(1, 1, -5, papel("cesto", face="floor", look="ervas"))
        o.por(1, 3, -5, papel("prateleira_garrafas", facing="south", part="single"))
        o.por(4, 1, -5, papel("mesa", facing="south", part="single"))
        o.por(4, 2, -5, S("brewing_stand", has_bottle_0=True, has_bottle_1=True, has_bottle_2=False))
        o.por(4, 3, -5, papel("prateleira_garrafas", facing="south", part="single"))
        o.por(5, 1, -4, papel("mesa", facing="west", part="single"))
        o.por(5, 2, -4, S("decorated_pot", facing="west", cracked=False, waterlogged=False))
        o.por(5, 1, -2, papel("banqueta", facing="west"))
        o.por(4, 1, -1, papel("barril", face="floor", facing="north"))
        o.por(1, 1, -1, papel("barril", face="lying", facing="north"))
        o.por(0, 1, -2, papel("cesto", face="floor", look="peixe"))
        o.por(0, 3, -2, papel("prateleira_garrafas", facing="east", part="single"))
        o.vida("a sala dos remédios", 2, 1, -3, "trabalhar", "Maerwen", "vidros cheios e nenhuma receita escrita: ela diz que mora tudo na testa; o óleo de peixe que Kaelor manda de graça está no cesto", prova=(0, 1, -2))
    for y in range(2, 11):
        o.por(2, y, -6, pedra(2, y, -6) if y < 4 else S("mossy_cobblestone_wall" if o.acaso("cano", y) < 0.5 else "cobblestone_wall"))
    o.por(2, 11, -6, S("campfire", lit=True, facing="south", signal_fire=True, waterlogged=False))
    for d, (dx, dz) in {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}.items():
        o.por(2 + dx, 11, -6 + dz, S("spruce_trapdoor", facing=d, half="bottom", open=True, powered=False, waterlogged=False))
    o.por(2, 6, -3, S("lantern", hanging=True, waterlogged=False))
    for y in range(7, 12):
        if o.cheio(2, y, -3):
            break
        o.por(2, y, -3, S("chain", axis="y", waterlogged=False))
    for z, xs in ((-4, range(0, 6)), (-1, range(1, 5))):                                     # as varas de secar, em cima da cabeça de quem entra
        for x in xs:
            if not o.cheio(x, 4, z):
                o.por(x, 4, z, papel("tora_redonda_viga", axis="x", part="single"))
    for x, z, l in ((1, -4, "curandeira"), (3, -4, "tres"), (4, -4, "folha"), (2, -1, "folha"), (3, -1, "curandeira")):
        o.por(x, 3, z, papel("ervas_teto", face="ceiling", facing="south", look=l), comodo="sala")

    # ================================================================ o nicho: a cama dela, e a do neto em cima dos livros
    o.comodo("nicho", NX0, 2, NZ0, NX1, 4, NZ1)
    with o.em("nicho"):
        for x, parte in ((-6, "head"), (-5, "foot")):
            o.por(x, 2, NZ0, S("green_bed", facing="west", part=parte, occupied=False))
            o.por(x, 2, NZ1, S("bookshelf"))
            o.por(x, 3, NZ1, S("brown_bed", facing="west", part=parte, occupied=False))
        o.por(-4, 2, NZ0, S("chest", facing="south", type="single", waterlogged=False))
        o.por(-6, 2, -3, papel("mesa", facing="east", part="single"))
        o.por(-6, 3, -3, S("candle", candles=2, lit=True, waterlogged=False))
        o.por(-4, 2, NZ1, papel("cesto", face="floor", look="roupa"))
        o.por(-3, 4, -1, papel("raiz", part="single", waterlogged=False))
        o.por(-5, 4, -4, papel("raiz", part="single", waterlogged=False))
        o.por(-4, 4, -2, S("lantern", hanging=True, waterlogged=False))
        o.vida("o nicho das duas camas", -4, 2, -3, "dormir", "Maerwen e Ivarn", "a cama do neto fica em cima dos livros, e o caderno das receitas está atrás deles", prova=(-5, 2, NZ1))

    # ================================================================ as três camas do rio
    o.comodo("tres_camas", 2, 1, 4, 7, 3, 7)
    with o.em("tres_camas"):
        for x, look in ((7, "estendida"), (5, "desfeita"), (3, "estendida")):
            for z in (6, 7):
                o.por(x, 1, z, S("spruce_slab", type="top", waterlogged=False))
            o.por(x, 2, 6, papel("enxerga", face="floor", facing="north", look=look))
        o.por(6, 1, 7, papel("barril", face="floor", facing="north"))
        o.por(4, 1, 7, papel("mesa", facing="north", part="single"))
        o.por(4, 2, 7, S("candle", candles=2, lit=True, waterlogged=False))
        o.por(2, 1, 7, papel("cesto", face="floor", look="roupa"))
        o.por(7, 1, 4, S("chest", facing="west", type="single", waterlogged=False))
        o.por(4, 3, 4, S("lantern", hanging=True, waterlogged=False))
        o.por(2, 3, 6, papel("prateleira_garrafas", facing="east", part="single"))
        o.vida("as três camas do rio", 4, 1, 5, "dormir", "quem o rio traz", "três estrados de tábua de caixote; o do meio está desfeito: alguém acabou de se levantar dele", prova=(5, 2, 6))

    # ================================================================ fora: a rede da porta, o tacho, o banco, os três lençóis
    patamar(o, {(x, z) for x in (7, 8) for z in (-4, -3, -2)}, 0, topo=pedra, arrimo=pedra)
    for z in (-3, -2):
        escada_de_terreno(o, 8, z, "east", 0, material="cobblestone")
    o.por(7, 2, -4, papel("rede", facing="east", part="single"), so_vazio=True)
    o.por(7, 2, -2, papel("lanterna_parede", face="wall", facing="east"), so_vazio=True)
    # o terreiro: chão batido num nível só, com o tacho no meio, a mesa de pisar erva e o canteiro na beirada
    batido = mistura(o, {S("packed_mud"): 5, S("coarse_dirt"): 4, S("gravel"): 1}, "terreiro")
    terreiro = {(x, z) for x in range(9, 15) for z in range(0, 8) if math.hypot((x - 9) / 5.2, (z - 3.4) / 4.3) + 0.25 * (o.ruido("terreiro", x, z, 2.0) - 0.5) <= 1}
    T = sorted(o.g(*c) for c in terreiro)[len(terreiro) // 2]                                # o nível da rua em frente
    patamar(o, terreiro, T, topo=batido, arrimo=pedra)
    for x, z in terreiro:
        for y in (T + 1, T + 2):
            if not o.cheio(x, y, z):
                o.ar(x, y, z)
    bx, bz = 11, 3
    o.por(bx, T + 1, bz, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
    o.por(bx, T + 2, bz, S("water_cauldron", level=2))
    for x, z, s in ((bx - 1, bz, S("cobblestone_slab", type="bottom", waterlogged=False)), (bx, bz + 1, S("cobblestone_slab", type="bottom", waterlogged=False)),
                    (9, 1, papel("mesa", facing="east", part="single")), (10, 1, papel("banqueta", facing="west")), (9, 2, papel("barril", face="floor", facing="east")),
                    (12, 6, S("hay_block", axis="x")), (11, 6, papel("cesto", face="floor", look="roupa"))):
        o.por(x, T + 1, z, s)
    o.por(9, T + 2, 1, papel("cesto", face="floor", look="ervas"))
    borda = [(x, z) for x, z in sorted(terreiro) if x >= 12 and any((x + i, z + j) not in terreiro for i, j in ((1, 0), (0, 1), (0, -1)))]
    for x, z in borda[1::2]:                                                                 # o que ela planta, na beirada que dá para o rio
        o.por(x, T, z, S("moss_block"))
        o.por(x, T + 1, z, papel("erva_curandeira", face="floor", facing="east", stage=3), so_vazio=True)
    for z in (5, 6):
        o.por(Q[1] + 1, o.g(Q[1] + 1, z) + 1, z, papel("banco", facing="east", part="single"))
    V, VZ = 3, 11
    for x in (3, 9):
        for y in range(o.g(x, VZ) + 1, V + 2):
            o.por(x, y, VZ, S("spruce_fence", waterlogged=False))
    for x, look in ((4, 0), (5, 1), (6, 2), (7, 3), (8, 4)):
        o.por(x, V, VZ, papel("varal", face="ceiling", facing="south", look=look))
    o.aceitar("caminho:6,0,0", "é o barranco ao pé da parede, entre a escada da porta e o terreiro: ninguém passa por ali")
    o.posto("maerwen", 3, 1, -3, "east")
    o.posto("ivarn", 4, 1, 4, "south")
    o.nota("o pátio (a céu aberto): o tacho no fogo de fora, o banco de quem espera, três lençóis no varal")

    for (x, z), (a, b) in RAIZES.items():                                                    # a árvore veio primeiro
        for y in range(a, b + 1):
            if (x, z) != (4, 2):
                o.tirar(x, y, z)
    dg.musgo_na_base(o, ate_y=1, chance=0.3)
    arrematar(o, guarda="spruce_fence")
    rejunte(o)
    for (x, z), (a, b) in RAIZES.items():
        for y in range(a, b + 1):
            if (x, z) != (4, 2):
                o.tirar(x, y, z)
    for x, y, z in ((2, 7, 1), (4, 6, 2), (-2, 7, -1), (7, 4, 1), (0, 6, 2), (1, 4, -9)):   # o vão de um bloco entre a palha e a raiz: o musgo o fechou
        o.por(x, y, z, S("moss_block"), so_vazio=True)
    for x in (-2, -1, 0):                                                                    # entre o barranco do norte e a beira da palha: quem descesse a encosta caía ali
        for z in (-9, -8):
            for y in range(o.g(x, z) + 1, 5):
                o.por(x, y, z, S("moss_block") if y == 4 else S("dirt"), so_vazio=True)
    return o
