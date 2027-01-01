"""A casa do barco: a canoa de quem subiu o rio espera coberta, com a proa para a água e a lanterna acesa.

Ficha: alguém subiu o rio e não voltou. A vila cobriu a canoa dele, e toda noite outra pessoa desce, acende a lanterna da proa,
risca mais um dia na borda e escreve o nome no livro. É também por onde se entra na água para nadar até a ilha.

Silhueta: um telhado íngreme de duas águas em cima de esteios de tora redonda, metade sobre o cais e metade sobre a água. A
cumeeira avança mais que o beiral, como uma proa em cima da proa. A empena da água é aberta: de quem chega pela escada, ela
enquadra o que houver do outro lado; de quem vem nadando, é o farol da margem.
Planta: a escada desce em dois lances desencontrados, entre muros de arrimo; o cais de pedra encosta no barranco; do lado sul a
casa cresce um nicho para o livro. As estacas descem até o leito, onde ele estiver.

Coordenadas locais: x leste (a água), z sul; y=0 é o piso do cais, a água em y=-1. O terreiro de cima fica em y=5, a oeste.
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.encaixe import agua_de_teste, rejunte, terreno_de_teste
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.telhado import Telhado

NIVEL = -1
X0, X1 = -3, 10                                    # a casa, em x
ZN, ZS = -4, 3                                     # as duas linhas de esteios
EIXO = -1                                          # a canoa; a doca é z -2..0
ESTEIOS = (X0, 1, 5, X1 - 1)

VISTAS = {
    "chegada": dict(olho=[-18.5, 7.6, 3.4], alvo=[4, 2.6, -0.5], fov=70),
    "cais": dict(olho=[-5.5, 2.6, 4.6], alvo=[3, 2.6, -1.0], fov=74),
    "de_dentro": dict(olho=[-2.3, 2.6, 1.6], alvo=[9.5, 0.9, -0.6], fov=70),
    "da_agua": dict(olho=[27, 0.6, -12], alvo=[1, 4.6, -0.5], fov=52),
    "alto": dict(olho=[22, 19, 22], alvo=[-1, 2.0, 0], fov=52),
    "noite": dict(olho=[25, 0.8, 10], alvo=[1, 4.2, -0.5], fov=52, noite=True),
}


def margem(o, z):
    """O x em que a terra acaba na bancada: a margem ondula."""
    return -9 + round(1.6 * (o.ruido("margem", 0, z, 6.0) - 0.5))


def terreno(o: Obra):
    def altura(x, z):
        m = margem(o, z)
        if x > m:
            return -3 - min(5, int((x - m) * 0.45 + o.ruido("leito", x, z, 4.0)))
        return min(5, m - x + 1)
    terreno_de_teste(o, altura, -24, 30, -16, 17)
    agua_de_teste(o, NIVEL)


def construir() -> Obra:
    o = Obra("lanterna_de_quem_subiu_d")
    terreno(o)
    pedra = mistura(o, {S("mossy_cobblestone"): 5, S("cobblestone"): 4, S("mossy_stone_bricks"): 3, S("stone_bricks"): 2, S("andesite"): 2}, "pedra")
    lavrada = lambda x, y, z: S("mossy_stone_bricks" if o.ruido("lavrada", x + y, z, 2.2) > 0.5 else "stone_bricks")

    def tabua(x, y, z):
        """Réguas ao longo de x: cada linha é uma peça de 3 a 5 blocos, e a madeira escurece perto da água."""
        r = o.ruido("regua", x + 5 * (z % 3), z * 9.0, 3.4)
        return S("dark_oak_planks" if r > 0.66 else "oak_planks" if r < 0.13 else "spruce_planks")

    def estaca(x, z, topo):
        """Debaixo d'água a estaca é tora inteira: a redonda não segura água dentro e abriria uma bolsa de ar."""
        for y in range(o.g(x, z) + 1, topo + 1):
            o.por(x, y, z, S("dark_oak_log", axis="y") if y <= NIVEL else papel("tora_redonda_pilar", part="single"))

    def viga(eixo, a0, a1, y, fixo):
        for a in range(a0, a1 + 1):
            o.por(*((a, y, fixo) if eixo == "x" else (fixo, y, a)), papel("tora_redonda_viga", axis=eixo, part="single"))

    def alicerce(x, z, topo):
        """Pedra do topo dado até o chão ou o leito daquela coluna; o barranco que sobra em cima sai."""
        for y in range(min(o.g(x, z) + 1, topo), topo + 1):
            o.por(x, y, z, pedra(x, y, z))

    def limpa(x, z, de, folga=3):
        for y in range(de, max(o.g(x, z), de) + folga + 1):
            o.ar(x, y, z)

    # ================================================================ a descida: dois lances desencontrados
    #   terreiro y=5 (x <= -15) -> lance de cima (x -14..-13, z 2..4) -> patamar y=3 (x -12..-10) -> lance de baixo -> cais y=0
    def lance(degraus, zs):
        for x, y in degraus:
            for z in zs:
                alicerce(x, z, y - 1)
                limpa(x, z, y)
                o.por(x, y, z, S(("mossy_cobblestone" if o.ruido("degrau", x, z, 1.6) > 0.52 else "cobblestone") + "_stairs",
                                 facing="west", half="bottom", shape="straight", waterlogged=False))
    lance(((-14, 5), (-13, 4)), (2, 3, 4))
    for x in (-12, -11, -10):
        for z in range(0, 5):
            alicerce(x, z, 3)
            limpa(x, z, 4)
    lance(((-9, 3), (-8, 2), (-7, 1)), (0, 1, 2))

    # ================================================================ o cais de pedra, encostado na margem
    cais = {(x, z) for x in range(-7, X0) for z in range(-6, 7)} - {(-7, 0), (-7, 1), (-7, 2), (-7, -6), (-4, 6), (-5, 6), (-4, -6)}
    for x, z in sorted(cais):
        alicerce(x, z, 0)
        limpa(x, z, 1)
        beira = any((x + dx, z + dz) not in cais for dx, dz in ((1, 0), (0, 1), (0, -1)))
        if beira:
            o.por(x, 0, z, lavrada(x, 0, z))

    # os muros de arrimo: seguram o barranco de cada lado da descida e atrás do cais, com a cabeça lavrada
    def muro(x, z, topo):
        topo = max(topo, min(o.g(x, z), topo + 1))
        for y in range(min(o.g(x, z) + 1, 0), topo + 1):
            o.por(x, y, z, pedra(x, y, z))
        limpa(x, z, topo + 1)
        o.por(x, topo + 1, z, S("mossy_stone_brick_slab" if o.ruido("cabeca", x, z, 2) > 0.45 else "stone_brick_slab", type="bottom", waterlogged=False))
    for x, topo in ((-14, 5), (-13, 5), (-12, 4), (-11, 4), (-10, 4)):
        muro(x, 5, topo)
    for x in (-14, -13):
        muro(x, 1, 5)
    muro(-13, 0, 5)
    for x, topo in ((-12, 4), (-11, 4), (-10, 4), (-9, 3), (-8, 2)):
        muro(x, -1, topo)
    for x, topo in ((-9, 3), (-8, 2)):
        muro(x, 3, topo)
    for z in (-5, -4, -3, -2, 4, 5):
        muro(-8, z, max(1, min(3, max(o.g(-8, z), o.g(-9, z)))))

    # ================================================================ a doca: passadiços, estacas e a água no meio
    piso = {(x, z) for x in range(X0, X1 + 1) for z in (ZN, ZN + 1, 1, 2, ZS)} | {(X0, z) for z in range(ZN, ZS + 1)}
    nicho = {(x, ZS + 1) for x in range(X0 + 1, 1)}
    for x, z in sorted(piso | nicho):
        borda = z in (ZN + 1, 1) and x > X0
        o.por(x, 0, z, S("stripped_dark_oak_log", axis="x") if borda else tabua(x, 0, z))
    for x in ESTEIOS:
        for z in (ZN, ZS):
            estaca(x, z, 4)
    for x in (-1, 3, 7, X1):                       # as estacas do meio, só debaixo do piso
        for z in (ZN + 1, 1):
            estaca(x, z, -1)
    # dois degraus na ponta sul, o último dentro d'água: por aqui se entra e se sai nadando
    for z in (1, 2):
        o.por(X1 + 1, 0, z, S("spruce_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
        o.por(X1 + 2, -1, z, S("spruce_stairs", facing="west", half="bottom", shape="straight", waterlogged=True))
        estaca(X1 + 1, z, -1)
    estaca(X1 + 2, 2, -2)

    # ================================================================ o telhado: proa em cima da proa
    for z in (ZN, ZS):
        viga("x", X0 - 1, X1 + 1, 5, z)
    for x in ESTEIOS:
        viga("z", ZN + 1, ZS - 1, 5, x)

    def troca(x, y, z, s):
        """Remendos em manchas que descem a água do telhado, e não em faixas: a mancha conta a altura junto."""
        n = s.name[10:]
        if not n.startswith("mangrove"):
            return s
        r = o.ruido("telha" + ("n" if z < EIXO + 1 else "s"), x, y * 1.3, 2.7) * 0.8 + o.acaso("telha", x, y, z) * 0.2
        fam = "dark_oak" if r > 0.6 else "spruce" if r < 0.23 else "mangrove"
        return S(n.replace("mangrove", fam), **dict(s.props))
    tel = Telhado()
    tel.volume("casa", X0 - 2, X1 + 2, ZN - 2, ZS + 2, 4, eixo="x", perfil=[2, 2, 3, 3], telha="mangrove", forro=S("spruce_planks"))
    tel.volume("proa", X0 - 3, X1 + 4, ZN, ZS, 6, eixo="x", perfil=[3, 3], telha="mangrove", forro=S("spruce_planks"), pontas=True)
    tel.volume("nicho", X0 - 1, 2, 0, ZS + 3, 4, eixo="z", perfil=[2, 2, 3], telha="mangrove", forro=S("spruce_planks"))
    tel.assentar(o, contorno="dark_oak", onde=("empena", "cumeeira"), troca=troca, troca_enchimento=True)
    for x in (X0 - 2, X1 + 2):                     # os cantos do beiral levantam
        for z, f in ((ZN - 2, "south"), (ZS + 2, "north")):
            o.por(x, tel.topo(x, z) + 1, z, S("dark_oak_stairs", facing=f, half="bottom", shape="straight", waterlogged=False))
    # a empena de terra é fechada em tábua, com um olho; a da água fica aberta
    for z in range(ZN + 1, ZS):
        for y in range(6, tel.fundo[(X0, z)]):
            o.por(X0, y, z, S("dark_oak_planks") if y == 6 else S("spruce_planks"))
    for z in (-1, 0):
        o.por(X0, 8, z, papel("vitral"))

    # o nicho do livro: parede de tábua atrás, o leitoril, e a estante baixa com as velas e as lanternas de reserva
    for x in range(X0 + 1, 1):
        for y in range(1, 4):
            o.por(x, y, ZS + 1, S("dark_oak_planks") if y == 1 else S("spruce_planks"))
        for y in range(4, tel.fundo[(x, ZS + 1)]):
            o.por(x, y, ZS + 1, S("dark_oak_planks") if y == 4 else S("spruce_planks"))
    o.por(-1, 2, ZS + 1, papel("vitral"))
    o.por(-1, 1, ZS, S("lectern", facing="north", has_book=True, powered=False))
    for x in (-2, 0):
        o.por(x, 1, ZS, papel("mesa", facing="north", part="single"))
    o.por(-2, 2, ZS, S("candle", candles=4, lit=True, waterlogged=False))
    o.por(0, 2, ZS, S("lantern", hanging=False, waterlogged=False))
    o.vida("a casa do barco", -2, 1, 1, "olhar", "a vila toda, uma pessoa por noite", "o livro aberto no último nome, e as velas de quem desceu ontem", prova=(-1, 1, ZS))

    # ================================================================ a canoa, na água dela, e a amarra da popa
    for x, look, vira in ((8, 0, "east"), (7, 1, "east"), (6, 3, "east"), (5, 4, "east"), (4, 2, "east"), (3, 5, "west")):
        o.por(x, 0, EIXO, papel("canoa", face="floor", facing=vira, look=look))
    for x in range(X0 + 1, 2):
        o.por(x, 0, EIXO, papel("corda_esticada", axis="x", part="single"))

    # ================================================================ o que se deixa aqui
    # o banco de quem espera, na beira do cais, e o verde que tomou o canto
    for z in (4, 5):
        o.por(-6, 1, z, papel("banco", facing="east", part="single"))
    o.por(-5, 1, -5, papel("broto", face="floor", facing="south", look=1))
    o.por(-6, 1, -4, papel("nepente_chao", face="floor", facing="east", look=0))
    for x, z in ((-7, -5), (-6, -5), (-7, -4), (-7, 5), (-7, 4), (-4, -5)):
        o.por(x, 1, z, S("moss_carpet"))
    # rede, remo e botas de quem já desceu, na viga do norte; os barris no passadiço
    for x, look in ((-1, 4), (3, 0), (7, 3)):
        o.por(x, 4, ZN, papel("achado", face="ceiling", facing="south", look=look))
    o.por(3, 1, ZS, papel("barril", face="floor", facing="north"))
    o.por(4, 1, ZS, papel("barril", face="lying", facing="north"))
    for x in (6, 7, 8):
        o.por(x, 1, ZS, papel("parapeito", facing="south", part="single"))

    # ================================================================ luz: o farol da empena, as lanternas dos esteios, a descida
    viga("z", ZN + 2, ZS - 2, 7, X1 + 1)
    for z, queda in ((-1, 2), (0, 1)):
        for k in range(queda):
            o.por(X1 + 1, 6 - k, z, S("chain", axis="y", waterlogged=False))
        o.por(X1 + 1, 6 - queda, z, S("lantern", hanging=True, waterlogged=False))
    for x in (1, 5):
        o.por(x, 3, ZN + 1, papel("lanterna_parede", face="wall", facing="south"))
        o.por(x, 3, ZS - 1, papel("lanterna_parede", face="wall", facing="north"))
    for x, z, y in ((-12, 5, 5), (-9, -1, 4), (-8, 4, 3)):
        s = o.get(x, y, z)
        if s is not None and s.name.endswith("_slab"):
            o.por(x, y, z, lavrada(x, y, z))
            o.por(x, y + 1, z, S("lantern", hanging=False, waterlogged=False))

    rejunte(o)                                     # a vala entre o muro de trás do cais e o barranco
    dg.musgo_na_base(o, ate_y=1, chance=0.3)
    return o
