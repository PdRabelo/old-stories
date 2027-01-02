"""A casa do balseiro: o abrigo onde se esperava a balsa, com um quarto torto em cima e uma varanda boa demais pregada na frente.

Ficha: quando os dois se separaram, Orren serrou a varanda da cordoaria, que ele mesmo tinha feito, pôs na balsa e veio morar no abrigo. A varanda é
mais larga que a casa: das três vigas, duas entram na parede e a terceira sobra no ar, escorada num pau qualquer. Até a palha do telhadinho veio junto.
Num dos postes há um risco por ano, na altura em que se vê a ilha no céu. O deste ano não coube, e ele emendou o poste.

Silhueta: uma empena estreita e pontuda, de telha escura, sobre pernas dentro da água, com uma prateleira larga de palha clara atravessada no peito.
Planta: embaixo, o abrigo com os bancos de quem espera, aberto para o cais; em cima, um cômodo que não assentou direito sobre o de baixo.

Coordenadas: x leste, z sul, y=0 o tabuado do cais (a água fica em y=-2). O rio está a oeste e ao norte; a língua de terra, ao sul.
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra import mobilia as mb
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import escada_de_terreno, rejunte
from mesa.obra.forma import Cobertura, Espinha, firmar, quilha, sino, testeira
from mesa.obra.kit import F, Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.mobilia import Canto
from mesa.obra.modulos import cano, escada_reta, meia_agua
from mesa.obra.telhado import Telhado

QUARTO = 4                                          # o piso de cima
VIGAS = (-8, -5, -2)                                # o mesmo vão dos três tocos serrados da cordoaria
PALHA = "oldstories:kingdom_thatch"
AGUA = -2

VISTAS = {
    "rua": dict(olho=[3, 2.4, 14], alvo=[-1, 6, -4], fov=70),
    "ponte": dict(olho=[-7, 1.6, 8.5], alvo=[-2, 5.4, -4], fov=80),
    "rio": dict(olho=[-24, 0.6, -5], alvo=[-2, 4.6, -4], fov=60),
    "norte": dict(olho=[-10, 1.2, -24], alvo=[-2, 4.6, -4], fov=60),
    "alto": dict(olho=[-22, 17, -18], alvo=[-2, 3.4, -4], fov=52),
    "noite": dict(olho=[-20, 1.4, 6], alvo=[-2, 4.6, -4], fov=62, noite=True),
    "varanda": dict(olho=[-3.2, 6.7, -0.4], alvo=[-4.6, 5.6, -9], fov=86),
    "abrigo": dict(olho=[-3.5, 2.7, 1.5], alvo=[2.4, 1.6, -3.4], fov=84),
    "quarto": dict(olho=[-0.6, 6.7, -1.6], alvo=[1.4, 5.6, -6], fov=92),
}


def construir() -> Obra:
    o = Obra("casa_do_balseiro")
    L = no_lugar(o, piso=64)
    L.vestir(o, -22, 16, -20, 16)
    o.frente = "oeste"
    o.pisos = [1, QUARTO + 1]
    o.comodo("quarto", -1, QUARTO + 1, -6, 2, QUARTO + 3, -2)

    velha = lambda x, y, z: S("oldstories:archipelago_plank" if o.ruido("tabua", x + z, y * 1.0, 1.4) < 0.72 else "spruce_planks")
    chao = lambda x, y, z: S("oldstories:archipelago_plank" if o.ruido("tabua", x, z * 0.4, 1.5) < 0.6 else "spruce_planks")
    boa = S("dark_oak_planks")                                                               # a madeira da varanda, a de verdade
    viga = lambda eixo: S("stripped_spruce_log", axis=eixo)
    poste = S("dark_oak_log", axis="y")
    pau = lambda: papel("tora_redonda_pilar", part="single")

    def perna(x, z, topo, tronco=None):
        for y in range(o.g(x, z) + 1, topo + 1):
            o.por(x, y, z, tronco or poste, so_vazio=True)

    # ================================================================ o cais e o abrigo de esperar a balsa
    abrigo = {(x, z) for x in range(-1, 5) for z in range(-6, 1)}
    cais = {(x, z) for x in range(-6, -1) for z in range(-3, 2)} | {(x, z) for x in range(-1, 5) for z in range(1, 3)}
    for x, z in sorted(abrigo | cais):
        if (x, z) == (-6, 1):
            continue
        o.por(x, 0, z, chao(x, 0, z) if (x, z) in abrigo else S("spruce_slab" if o.acaso("cais", x, z) < 0.7 else "oldstories:archipelago_plank_slab", type="top", waterlogged=False))
        if (x, z) in cais:
            o.passeio.add((x, 1, z))
    for x, z in ((-1, -6), (4, -6), (-1, 0), (4, 0), (-6, -3), (-5, 1), (4, 2), (-1, 2)):
        perna(x, z, 0)
    for x in range(-1, 5):                                                                   # as costas do abrigo para o norte e o leste, de onde vem o vento
        for y in (1, 2, 3):
            o.por(x, y, -6, poste if x in (-1, 4) else velha(x, y, -6))
    for z in range(-5, 1):
        for y in (1, 2, 3):
            if z == 0 or z <= -1 and not (y == 2 and z == -3):
                o.por(4, y, z, poste if z == 0 else velha(4, y, z))
    o.por(4, 2, -3, papel("vidro"))
    for y in (1, 2, 3):
        o.por(-1, y, 0, poste)
    for x, z, f in ((0, -5, "south"), (1, -5, "south"), (1, -3, "west"), (1, -2, "west")):  # o banco de quem espera: um virado para o rio, outro de costas para o vento
        o.por(x, 1, z, papel("banco", facing=f, part="single"))
    escada_reta(o, 2, 1, -2, "north", andar=QUARTO, comodo=None)
    for y in (1, 2, 3):                                                                      # a tábua que fecha a escada do lado do banco
        for z in range(-5, -1 - y):
            if not o.cheio(2, y, z):
                o.por(2, y, z, velha(2, y, z))
    for z, s in ((-5, papel("barril", face="floor", facing="west")), (-3, papel("barril", face="lying", facing="south"))):
        o.por(3, 1, z, s)

    # ================================================================ o quarto, que não assentou direito sobre o abrigo
    cima = {(x, z) for x in range(-2, 4) for z in range(-7, 0)}
    vao = {(2, z) for z in range(-5, -1)}
    for x, z in sorted(cima - vao):
        o.por(x, QUARTO, z, viga("z") if x in (-2, 3) else viga("x") if z in (-7, -1) else chao(x, QUARTO, z))
    for x in range(-1, 5):                                                                   # o teto do abrigo onde o de cima não cobre
        for z in range(-6, 1):
            if (x, z) not in cima:
                o.por(x, QUARTO, z, S("oldstories:wet_shingle_slab", type="bottom", waterlogged=False))
    empena = Espinha([(-2, -4.2), (1, -4), (4, -3.7)], 3.3)
    cob = Cobertura("casa", empena, lambda t, l: 9.6 + (0.5 if l < 0 else -0.1), lambda t, l: 14.2 - 0.9 * t, perfil="agua", aba=1.0, aba_fim=1.0,
                    telha=lambda x, z, p, u: "oldstories:archipelago_plank" if (x, z) in ((0, -1), (1, -1), (1, -2), (2, -6)) else "oldstories:wet_shingle", forro=S("spruce_planks"))
    cob.faixas = [quilha("dark_oak", 0.6, 1), testeira("spruce", 1)]
    tel = Telhado()
    tel.juntar(cob)
    tel.assentar(o)
    firmar(o, tel)
    for x, z in sorted(cima):
        if x in (-2, 3) or z in (-7, -1):
            for y in range(QUARTO + 1, tel.fundo.get((x, z), QUARTO + 1)):
                if not o.cheio(x, y, z):
                    o.por(x, y, z, viga("y") if x in (-2, 3) and z in (-7, -1) else velha(x, y, z))
        else:
            for y in range(QUARTO + 1, tel.fundo.get((x, z), QUARTO + 1)):
                if o.get(x, y, z) is None:
                    o.ar(x, y, z)
    for y, h in ((QUARTO + 1, "lower"), (QUARTO + 2, "upper")):                              # a porta veio com a varanda
        o.por(-2, y, -3, S("dark_oak_door", facing="east", half=h, hinge="left", open=False, powered=False))
    o.por(-2, QUARTO + 2, -5, papel("vidro"))
    for y in (QUARTO + 7, QUARTO + 8):
        o.por(-2, y, -4, papel("vitral"))
    o.por(3, QUARTO + 2, -3, papel("vidro"))
    o.por(1, QUARTO + 2, -1, papel("vidro"))
    o.por(1, QUARTO + 2, -7, papel("vidro"))

    # ================================================================ a varanda: piso de tábua boa, três vigas, arcos, e o telhadinho de palha
    V0, V1, F0 = -9, -1, -6                                                                  # de norte a sul; a beira de fora
    for x in range(F0, -2):
        for z in range(V0, V1 + 1):
            o.por(x, QUARTO, z, viga("x") if z in VIGAS else boa)
    for z in VIGAS:
        o.por(F0 - 1, QUARTO, z, viga("x"))                                                  # a ponta serrada, com a marca da serra
    o.por(-2, QUARTO, -8, viga("x"), so_vazio=True)                                          # a viga que não achou parede
    alto = {}
    alturas = meia_agua(o, -3, F0 - 1, V0 - 1, V1 + 1, 2 * (QUARTO + 6), PALHA)
    for x, h in alturas.items():                                                             # por baixo da palha, a tábua que dá corpo a ela
        if h % 2:
            for z in range(V0 - 1, V1 + 2):
                o.por(x, (h - 1) // 2 - 1, z, S("dark_oak_slab", type="top", waterlogged=False), so_vazio=True)
    for x in range(F0, -2):
        alto[x] = (alturas[x] - 1) // 2 - 1 if alturas[x] % 2 else alturas[x] // 2 - 1
    for z in VIGAS:
        for y in range(QUARTO + 1, alto[F0]):
            o.por(F0, y, z, S("stripped_dark_oak_log", axis="y"))
        for dz, f in ((1, "north"), (-1, "south")):
            if V0 <= z + dz <= V1:
                o.por(F0, alto[F0] - 1, z + dz, S("dark_oak_stairs", facing=f, half="top", shape="straight", waterlogged=False))
    for z in range(V0, V1 + 1):                                                              # a verga que amarra os arcos, e a palha em cima dela
        o.por(F0, alto[F0] - 1, z, S("dark_oak_slab", type="top", waterlogged=False), so_vazio=True)
        if z not in VIGAS:
            o.por(F0, QUARTO + 1, z, papel("parapeito", facing="west", part="single"))
    for x in range(F0 + 1, -2):
        for z, f in ((V0, "north"), (V1, "south")):
            o.por(x, QUARTO + 1, z, papel("parapeito", facing=f, part="single"))
    for x, z in ((-3, V0), (-3, V1)):                                                        # a meia coluna que encostava na parede de lá
        for y in range(QUARTO + 1, alto[-3]):
            o.por(x, y, z, S("stripped_dark_oak_log", axis="y"))
    for z in (V0, V1):                                                                       # as quinas: um mourão fecha os dois lados, que o parapeito só fecha um
        o.por(F0, QUARTO + 1, z, S("stripped_dark_oak_log", axis="y"))
    for y in range(QUARTO + 1, alto[-3]):                                                    # o vão entre o esteio e a parede, em cima da viga que não achou parede
        o.por(-2, y, -8, S("stripped_dark_oak_log", axis="y"), so_vazio=True)
    perna(F0, -2, QUARTO - 1, pau())
    perna(F0, -8, QUARTO - 1, pau())
    perna(-2, -8, QUARTO - 1, pau())
    for z, f in ((-3, "south"), (-1, "north")):
        o.por(F0, QUARTO - 1, z, S("spruce_stairs", facing=f, half="top", shape="straight", waterlogged=False), so_vazio=True)

    # ================================================================ um risco por ano
    for k, y in enumerate((QUARTO + 1, QUARTO + 2, QUARTO + 3)):
        o.por(F0 + 1, y, -8, S("stone_button", face="wall", facing="east", powered=False))
    topo = alto[F0] + 2
    for y in range(alto[F0], topo + 2):                                                      # a emenda que atravessa a palha
        o.por(F0, y, -8, viga("y"))
    o.por(F0, topo + 1, -7, S("stone_button", face="wall", facing="south", powered=False))

    # ================================================================ do cais para a terra
    for x in (0, 1, 2, 3):                                                                   # de esteio a esteio: com dois degraus no meio, sobrava um vão de cada lado
        escada_de_terreno(o, x, 2, "south", 0, material="spruce")

    # ================================================================ a balsa: um tabuado chato, com a corda de guiar de um lado
    B0, B1, Z0, Z1 = -13, -9, -11, -1
    for x in range(B0, B1 + 1):
        for z in range(Z0, Z1 + 1):
            o.por(x, AGUA, z, viga("z") if x in (B0, B1) else chao(x, AGUA, z) if z % 4 else S("dark_oak_planks"))
        for z, f in ((Z0, "north"), (Z1, "south")):
            o.por(x, AGUA + 1, z, S("spruce_stairs", facing=f, half="bottom", shape="straight", waterlogged=False))
    for z in range(Z0 + 1, Z1):
        for x in (B0, B1):
            if x == B1 and z in (-3, -2):                                                    # por aqui se embarca
                continue
            o.por(x, AGUA + 1, z, S("dark_oak_fence", waterlogged=False) if z in (-10, -6, -4) or x == B0 and z == -2 else papel("corda_esticada", axis="z", part="single"))
    for z in (-10, -2):
        o.por(B0, AGUA + 2, z, S("dark_oak_fence", waterlogged=False))
    FIM = -14                                                                                # daqui para o norte a corda é da cena `cabo_da_balsa`
    for z in range(FIM, 3):
        o.por(B0, AGUA + 2, z, papel("corda_esticada", axis="z", part="single"), so_vazio=True)
    for y in range(o.g(B0, 3) + 1, AGUA + 4):
        o.por(B0, y, 3, papel("estaca", part="single"))
    for x, y, z, s in ((-12, 0, -9, papel("barril", face="floor", facing="east")), (-11, 0, -9, papel("cesto", face="floor", look="dois")), (-12, 0, -8, S("hay_block", axis="z"))):
        o.por(x, y + AGUA + 1, z, s)
    for y in range(AGUA + 1, AGUA + 6):                                                      # o gancho comprido, em pé no canto
        o.por(-10, y, -10, papel("vara", part="single"))
    o.por(-8, AGUA + 1, -3, S("spruce_stairs", facing="east", half="bottom", shape="straight", waterlogged=False))       # a prancha de embarque
    o.por(-8, AGUA + 1, -2, S("spruce_stairs", facing="east", half="bottom", shape="straight", waterlogged=False))
    for z in (-3, -2):
        o.por(-7, 0, z, S("spruce_slab", type="bottom", waterlogged=False))
        o.por(-8, AGUA, z, viga("x"))
        o.por(-7, AGUA + 1, z, S("spruce_planks"))

    # ================================================================ o sino, a carga, e quem espera
    o.por(-5, 3, 2, papel("lanterna_parede", face="wall", facing="south"))
    o.por(B1, AGUA + 2, -6, S("lantern", hanging=False, waterlogged=False))                  # a luz da balsa, no mourão
    for y in (1, 2, 3):
        o.por(-5, y, 1, poste)
    for x in (-4, -3):
        o.por(x, 3, 1, viga("x"))
    o.por(-3, 2, 1, S("bell", attachment="ceiling", facing="north", powered=False))
    o.por(-5, 1, -3, S("hay_block", axis="x"))
    o.por(-4, 1, -3, S("hay_block", axis="x"))
    o.por(-5, 2, -3, papel("cesto", face="floor", look="fundo"))
    o.posto("orren", -4, 1, -1, "west")
    o.por(0, 1, -2, papel("cesto", face="floor", look="roupa"))
    o.por(-1, 3, -5, S("lantern", hanging=True, waterlogged=False))
    o.por(2, 1, 0, papel("barril", face="floor", facing="north"))
    o.nota("o abrigo (aberto para o cais): a trouxa de alguém ficou ao lado do banco, e ele não a tirou do lugar")

    # ================================================================ o quarto: um colchão e nenhum plano
    h = QUARTO + 1
    with o.em("quarto"):
        c = Canto(o, 0, h, -2, "north")
        c.papel(0, 0, 1, "enxerga", "frente", face="floor", look="desfeita")
        o.por(1, h, -2, S("chest", facing="north", type="single", waterlogged=False))
        o.por(-1, h, -5, papel("mesa", facing="north", part="single"))
        o.por(-1, h + 1, -5, S("candle", candles=1, lit=True, waterlogged=False))
        o.por(-1, h, -6, S("smoker", facing="east", lit=True))
        o.por(0, h, -6, papel("cesto", face="floor", look="peixe"))
        for z in (-5, -4):
            o.por(2, h + 2, z, papel("rede", facing="west", part="single"))
        o.vida("o quarto", 0, h, -3, "dormir", "Orren", "a porta entalhada, boa demais para a parede em que está: veio com a varanda", prova=(-2, h, -3))
    with o.em("quarto"):
        cano(o, -1, -6, h + 1, 14)

    # ================================================================ a varanda em uso
    o.por(-4, h, -7, papel("mesa", facing="west", part="single"))
    o.por(-4, h + 1, -7, S("candle", candles=2, lit=False, waterlogged=False))
    o.por(-4, h, -8, papel("banqueta", facing="south"))
    o.por(-4, h, -6, papel("banqueta", facing="north"))
    for z in (-7, -6, -4, -3):                                                               # as floreiras que ela plantou, e ele ainda rega
        o.por(F0 - 1, QUARTO, z, papel("floreira", facing="west", part="single"))
    for z in (-7, -4):
        o.por(F0, alto[F0] - 2, z, S("lantern", hanging=True, waterlogged=False), so_vazio=True)
    o.nota("a varanda (a céu aberto): mesa para dois, as velas apagadas; os riscos do poste são um por ano, e o último está na emenda, acima da palha")

    dg.musgo_na_base(o, ate_y=-1, chance=0.3)
    arrematar(o, guarda="dark_oak_fence")
    rejunte(o)
    return o
