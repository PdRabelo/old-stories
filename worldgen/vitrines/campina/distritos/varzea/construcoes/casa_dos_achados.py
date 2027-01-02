"""A casa dos achados: três caixas empilhadas sem régua, cada uma posta quando a de baixo encheu.

Ficha: Vaelis guarda o que o rio traz até alguém vir buscar. A coleção não coube mais, e um armário virou parede: da rua se veem as gavetas. Depois nem a
parede chegou, e os objetos foram subindo por fora, pendurados em paus, até a cumeeira. O que o rio trouxe nos últimos anos foi para o barco parado no
lago, e dali para cá correm os fios. No quarto do alto, virado para a água, está pendurado o outro pé do sapato mais velho da árvore.

Silhueta: alta e estreita, torta, com uma ponta de telha pintada de verde-água no alto: a tinta é dos barcos que o rio desmanchou.
Planta: embaixo a sala em que se põe etiqueta; no meio o livro de registro; em cima, por uma escada de mão, a cama. Cada andar escorrega um bloco.

Coordenadas: x leste, z sul, y=0 o piso de baixo. A frente é o oeste, para a água; a rua chega pelo norte; a encosta sobe para o leste e o sul.
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra import mobilia as mb
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import escada_de_terreno, patamar, rejunte
from mesa.obra.forma import Cobertura, Espinha, Planta, firmar, quilha, sino, testeira
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.mobilia import Canto
from mesa.obra.modulos import cano, escada_reta
from mesa.obra.telhado import Telhado

P2, P3 = 4, 8                                       # os pisos do meio e do alto
A = (-4, 3, -4, 3)                                  # x0, x1, z0, z1 de cada caixa
B = (-5, 2, -3, 4)
C = (-3, 2, -4, 1)
FIO_Y, FIO_Z = 7, 0                                 # o fio que vai para o barco (a cena `fios_dos_achados` continua dele)

VISTAS = {
    "rua": dict(olho=[-3, 4.4, -12.5], alvo=[-1, 6.4, -1], fov=76),
    "trilha": dict(olho=[-14, 1.4, 6], alvo=[-1, 7.4, 0], fov=72),
    "encosta": dict(olho=[15, 13, 11], alvo=[-1, 7, 0], fov=64),
    "sul": dict(olho=[-10, 5.4, 14], alvo=[-1, 7, 0], fov=72),
    "alto": dict(olho=[-18, 18, -14], alvo=[-1, 6, 0], fov=54),
    "noite": dict(olho=[-14, 1.4, 6], alvo=[-1, 7.4, 0], fov=72, noite=True),
    "sala": dict(olho=[-2.4, 2.7, 2.4], alvo=[1, 1.6, -2.4], fov=92),
    "registro": dict(olho=[0.4, 6.7, 3.0], alvo=[-3, 5.8, -1.4], fov=92),
    "quarto": dict(olho=[1.4, 10.7, 0.4], alvo=[-1.6, 10, -2.4], fov=92),
}


def _caixa(c):
    return {(x, z) for x in range(c[0], c[1] + 1) for z in range(c[2], c[3] + 1)}


def _beira(c, x, z):
    return x in c[:2] or z in c[2:]


def _quina(c, x, z):
    return x in c[:2] and z in c[2:]


def construir() -> Obra:
    o = Obra("casa_dos_achados")
    L = no_lugar(o, piso=65)
    L.vestir(o, -22, 18, -20, 18)
    o.frente = "oeste"
    o.pisos = [1, P2 + 1, P3 + 1]
    o.comodo("sala", -3, 1, -3, 2, 3, 2)
    o.comodo("registro", -4, P2 + 1, -2, 1, P2 + 3, 3)

    pedra = mistura(o, {S("cobblestone"): 5, S("mossy_cobblestone"): 3, S("andesite"): 1}, "pedra")
    escura = lambda eixo: S("dark_oak_log", axis=eixo)
    clara = lambda eixo: S("stripped_spruce_log", axis=eixo)
    taboa = lambda x, y, z: S("spruce_planks" if o.ruido("tabua", x * 0.35, z + y, 1.6) < 0.66 else "oldstories:archipelago_plank")
    barco = lambda x, y, z: S("oldstories:archipelago_plank" if o.ruido("casco", x + z, y * 1.3, 1.5) < 0.62 else "warped_planks" if o.ruido("tinta", x + z, y, 2.0) > 0.5 else "spruce_planks")
    reboco, enx = papel("reboco"), papel("enxaimel")

    # ================================================================ os telhados: a saia da caixa do meio e a ponta da de cima
    saia = Cobertura("saia", Espinha([(B[0], 0.5), (B[1], 0.5)], 4.0), lambda t, l: 8.3, lambda t, l: 11.6, perfil="agua", aba=1.0, aba_fim=1.0, telha="oldstories:wet_shingle", forro=S("spruce_planks"))
    saia.faixas = [testeira("dark_oak", 1)]
    ponta = Cobertura("ponta", Espinha([(C[0], -1.7), (0, -1.5), (C[1], -1.1)], 3.0), lambda t, l: 11.7 + (0.5 if l > 0 else 0), lambda t, l: 18.4 - 1.0 * t, perfil=sino, aba=1.0, aba_fim=lambda u: 1.0 + 1.0 * u,
                      telha=lambda x, z, p, u: "warped" if o.ruido("remendo", x, z, 1.8) < 0.74 else "spruce", forro=S("warped_planks"))
    ponta.faixas = [quilha("dark_oak", 0.6, 1), testeira("dark_oak", 1)]
    tel = Telhado()
    tel.juntar(saia)
    tel.assentar(o)
    firmar(o, tel)
    oco = _caixa(C)
    for x, z in sorted(oco):                                                                 # a caixa de cima fura a saia
        for y in range(P3, 14):
            o.tirar(x, y, z)
    o.comodo("quarto", -2, P3 + 1, -3, 1, P3 + 2, 0)
    alto = Telhado()
    alto.juntar(ponta)
    alto.assentar(o)
    firmar(o, alto)

    # ================================================================ a caixa de baixo: pedra e reboco
    for x, z in sorted(_caixa(A)):
        for y in range(min(o.g(x, z) + 1, 0), 0):
            o.por(x, y, z, pedra(x, y, z))
        o.por(x, 0, z, pedra(x, 0, z) if _beira(A, x, z) else taboa(x, 0, z))
        for y in range(1, P2):
            o.por(x, y, z, (escura("y") if _quina(A, x, z) else pedra(x, y, z) if y == 1 or x == A[1] else reboco), comodo=None) if _beira(A, x, z) else o.ar(x, y, z)
        if (x, z) not in _caixa(B):                                                          # o que a caixa do meio deixou descoberto
            o.por(x, P2, z, escura("x") if z == A[2] and x in C[:2] else S("oldstories:wet_shingle_slab", type="bottom", waterlogged=False))
    # ================================================================ a do meio: tábua de casco, com a tinta que sobrou
    for x, z in sorted(_caixa(B)):
        o.por(x, P2, z, clara("z" if x in B[:2] else "x") if _beira(B, x, z) else taboa(x, P2, z))
        for y in range(P2 + 1, tel.fundo.get((x, z), P3 + 1) if (x, z) not in oco else P3):
            if _beira(B, x, z):
                if not o.cheio(x, y, z):
                    o.por(x, y, z, clara("y") if _quina(B, x, z) else barco(x, y, z), comodo=None)
            elif o.get(x, y, z) is None:
                o.ar(x, y, z)
    # ================================================================ a de cima: enxaimel
    for x, z in sorted(oco):
        o.por(x, P3, z, escura("z" if x in C[:2] else "x") if _beira(C, x, z) else taboa(x, P3, z))
        for y in range(P3 + 1, alto.fundo.get((x, z), P3 + 1)):
            if _beira(C, x, z):
                if not o.cheio(x, y, z):
                    o.por(x, y, z, escura("y") if _quina(C, x, z) else enx if y <= P3 + 2 else barco(x, y, z), comodo=None)
            elif o.get(x, y, z) is None:
                o.ar(x, y, z)
    for x, z in ((B[0], B[2]), (B[0], B[3]), (B[1], B[3])):                                  # os paus que seguram o que escorregou
        for y in range(o.g(x, z) + 1, P2):
            o.por(x, y, z, clara("y"))
    for x in (C[0], C[1]):
        for y in range(P2 + 1, P3):
            o.por(x, y, C[2], clara("y"))
    for x in (-1, 0):
        o.por(x, P3 - 1, C[2], S("dark_oak_stairs", facing="south", half="top", shape="straight", waterlogged=False))

    # ================================================================ o armário que virou parede: uma gaveta de cada móvel que o rio desmanchou
    N = A[2]
    gavetas = ("spruce", "dark_oak", "oak", "birch", "warped", "mangrove", "jungle")
    for x in range(A[0] + 1, A[1]):
        for y in range(1, P2):
            o.por(x, y, N, S("stripped_dark_oak_wood", axis="y"), comodo=None)
            k = gavetas[int(len(gavetas) * o.acaso("gaveta", x, y))]
            o.por(x, y, N - 1, S(f"{k}_trapdoor", facing="north", half="bottom", open=(x, y) != (1, 2), powered=False, waterlogged=False))
    for x in range(A[0], A[1] + 1):                                                          # a cimalha do armário faz de telhado para ele
        o.por(x, P2, N - 1, S("dark_oak_slab", type="bottom", waterlogged=False))
    for x in range(A[0] + 1, A[1]):                                                          # e o rodapé
        o.por(x, 0, N - 1, S("dark_oak_slab", type="top", waterlogged=False), so_vazio=True)

    # ================================================================ portas, janelas e a escada de dentro
    for y, h in ((1, "lower"), (2, "upper")):
        o.por(A[0], y, 0, S("spruce_door", facing="east", half=h, hinge="left", open=False, powered=False))
    o.por(A[0], 2, 2, papel("vitral"))
    o.por(-1, 2, A[3], papel("vidro"))
    for z in (0, 1):                                                                         # a janela do registro dá para o barco
        for y in (P2 + 2, P2 + 3):
            o.por(B[0], y, z, papel("vidro"))
    for z, f in ((-1, 6), (2, 7)):
        o.por(B[0] - 1, P2 + 2, z, papel("veneziana", face="wall", facing="west", look=0))
    o.por(-1, P2 + 2, B[3], papel("vidro"))
    for x in (-1, 0):
        o.por(x, P3 + 2, C[2], papel("vidro"))
    for y in (13, 14):
        o.por(C[0], y, -1, papel("vitral"))
    escada_reta(o, 1, 1, -2, "south", andar=P2, comodo="sala")
    for y in range(P2 + 1, P3 + 1):                                                          # a escada de mão para a cama
        o.por(-2, y, -2, S("ladder", facing="south", waterlogged=False), comodo="registro")

    # ================================================================ a sala: chega, lava, ganha etiqueta
    with o.em("sala"):
        for z in range(-3, 3):                                                               # o que sobrou do armário, por dentro: prateleira, cesto e barril
            o.por(2, 1, z, papel("barril", face="floor", facing="west"))
            o.por(2, 2, z, papel("prateleira_garrafas", facing="west", part="single"))
            if z % 2:
                o.por(2, 3, z, papel("achado", face="ceiling", facing="west", look=(z + 9) % 8))
        for z in (-1, 0, 1):                                                                 # debaixo da escada, mais gaveta
            for y in range(1, z + 3):
                o.por(1, y, z, S("stripped_dark_oak_wood", axis="y"))
        o.por(-3, 1, 2, S("water_cauldron", level=2))
        o.por(-2, 1, 2, S("cartography_table"))
        o.por(-1, 1, 2, papel("mesa", facing="north", part="single"))
        o.por(-1, 2, 2, S("candle", candles=3, lit=True, waterlogged=False))
        o.por(-1, 1, 1, papel("banqueta", facing="south"))
        o.por(-3, 1, -3, papel("rede_monte", facing="south", look=1))
        o.por(-2, 1, -3, papel("cesto", face="floor", look="roupa"))
        o.por(-3, 1, -2, papel("barril", face="floor", facing="east"))
        for x, z, l in ((-2, -2, 0), (-3, 2, 5), (0, -2, 7)):
            o.por(x, 3, z, papel("achado", face="ceiling", facing="south", look=l))
        o.por(-1, 3, 0, S("lantern", hanging=True, waterlogged=False))
        o.vida("a mesa das etiquetas", 0, 1, 0, "trabalhar", "Vaelis", "o que chega é lavado no tacho, ganha etiqueta na mesa e só então é pendurado; em cima da mesa está a chave que ninguém procurou", prova=(-3, 3, 2))

    # ================================================================ o registro: quem veio buscar o quê
    h = P2 + 1
    with o.em("registro"):
        for z in (-2, -1):                                                                   # a guarda do vão da escada
            o.por(0, h, z, S("spruce_fence", waterlogged=False))
        o.por(-4, h, 0, papel("mesa", facing="east", part="single"))
        o.por(-4, h, 1, S("lectern", facing="east", has_book=True, powered=False))
        o.por(-4, h, -1, papel("mesa", facing="east", part="single"))
        o.por(-4, h + 1, -1, S("candle", candles=2, lit=True, waterlogged=False))
        o.por(-4, h, 2, papel("mesa", facing="east", part="single"))
        o.por(-3, h, 0, papel("banqueta", facing="west"))
        for x in (-2, -1, 0):                                                                # sessenta anos de livros iguais
            for y in (h, h + 2) if x == -1 else (h, h + 1, h + 2):
                o.por(x, y, 3, S("bookshelf"))
        o.por(-3, h, 3, S("chest", facing="north", type="single", waterlogged=False))
        o.por(-4, h, 3, S("smoker", facing="east", lit=True))
        o.por(-2, h + 2, 1, S("lantern", hanging=True, waterlogged=False))
        o.por(0, h + 2, 1, papel("achado", face="ceiling", facing="west", look=2))
        o.por(-4, h, -2, papel("cesto", face="floor", look="ervas"))
        o.vida("o registro", -2, h, 1, "contas", "Vaelis", "o livro aberto na janela que dá para o barco: quem veio buscar o quê; as estantes são os livros dos anos anteriores", prova=(-4, h, 1))
    with o.em("registro"):
        cano(o, -4, 3, h + 1, 12)

    # ================================================================ o quarto: a cama, e o outro pé do sapato
    q = P3 + 1
    with o.em("quarto"):
        for x, parte in ((1, "head"), (0, "foot")):
            o.por(x, q, 0, S("cyan_bed", facing="east", part=parte, occupied=False))
        o.por(-1, q, -3, S("chest", facing="south", type="single", waterlogged=False))
        o.por(1, q, -3, papel("mesa", facing="south", part="single"))
        o.por(1, q + 1, -3, S("candle", candles=1, lit=True, waterlogged=False))
        o.vida("o quarto", 0, q, -2, "dormir", "Vaelis", "o sapato de criança pendurado na janela: o outro pé é o achado mais velho da árvore", prova=(0, q + 2, -3))
        o.por(0, q + 2, -3, papel("achado", face="ceiling", facing="south", look=1))
    for x in range(C[0] + 1, C[1]):                                                          # a verga que amarra a ponta, e onde o sapato se pendura
        o.por(x, q + 3, -3, escura("x"))
    o.por(-1, q + 3, -1, S("lantern", hanging=True, waterlogged=False))
    for y in range(q + 4, 17):
        o.por(-1, y, -1, S("chain", axis="y", waterlogged=False), so_vazio=True)

    # ================================================================ os objetos sobem pelas paredes, cada um no seu pau
    def pende(x, y, z, look, corda=0, vira="west", pau=None):
        if pau:
            o.por(x, y, z, S("dark_oak_fence", waterlogged=False))
            y -= 1
        for k in range(corda):
            o.por(x, y - k, z, papel("corda", part="single"))
        o.por(x, y - corda, z, papel("achado", face="ceiling", facing=vira, look=look))
    for z, l, c in ((-2, 4, 0), (-1, 0, 1), (1, 3, 0), (2, 7, 1), (3, 6, 0)):                # debaixo do andar que avança
        pende(B[0], P2 - 1, z, l, c)
    for z, y, l in ((-2, 7, 2), (3, 7, 5), (-1, 9, 0), (2, 9, 4)):                           # na fachada da água
        pende(B[0] - 1, y, z, l, pau=True)
    for x, y, l, c in ((-3, 7, 6, 0), (1, 7, 3, 1)):                                         # no lado da encosta
        pende(x, y, B[3] + 1, l, c, "south", pau=True)
    o.por(-2, P2 + 2, B[3] + 1, papel("veneziana", face="wall", facing="south", look=1))
    # a parede do sul, que quem vem do mercado vê de perto: a janela ganha folhas e floreira, e o que não cabe lá dentro espera aqui
    s = A[3] + 1
    for x, look in ((-2, 0), (0, 1)):
        o.por(x, 2, s, papel("veneziana", face="wall", facing="south", look=look))
    o.por(-1, 1, s, papel("floreira", facing="south", part="single"))
    for x, z, peca in ((1, s, papel("barril", face="floor", facing="south")), (-3, s, papel("roda", face="wall", facing="south", look=1))):
        o.por(x, o.g(x, z) + 1 if x > 0 else 1, z, peca)
    for x, y, l, c in ((-3, 11, 3, 0), (-2, 9, 0, 1), (1, 11, 6, 0), (2, 9, 2, 0)):          # no canto da rua
        pende(x, y, C[2] - 1, l, c, "north", pau=True)

    # ================================================================ o terreiro: entra-se pela porta que o rio trouxe, e que não é de casa nenhuma
    fora = {(x, z) for x in range(-11, B[0] + 1) for z in range(-3, 6)
            if ((x + 5.5) / 5.6) ** 2 + ((z - 1) / 4.3) ** 2 + 0.35 * (o.ruido("terreiro", x, z, 2.2) - 0.5) < 1 and (x, z) not in {(B[0], B[2]), (B[0], B[3])}}
    patamar(o, fora, 0, topo=lambda x, y, z: S("oldstories:archipelago_plank") if o.ruido("deque", x * 0.3, z, 1.4) < 0.45 else S("spruce_planks"), arrimo=pedra, enchimento=S("dirt"))
    PX = min(x for x, z in fora if z == 0)
    for y in (1, 2, 3):                                                                      # veio com um pedaço da parede dela
        o.por(PX, y, -1, enx)
        if y < 3:
            o.por(PX, y, 1, enx)
    o.por(PX, 3, 1, S("dark_oak_slab", type="bottom", waterlogged=False))
    o.por(PX, 3, 0, S("stripped_dark_oak_log", axis="z"))
    for y, hh in ((1, "lower"), (2, "upper")):
        o.por(PX, y, 0, S("warped_door", facing="east", half=hh, hinge="right", open=False, powered=False))
    o.por(PX, 4, 0, S("lantern", hanging=False, waterlogged=False))
    escada_de_terreno(o, PX, 0, "west", 0, material="spruce", soleira=True)
    # a mesa de secar ao sol, e a pilha do que ainda não tem etiqueta
    o.por(-8, 1, 3, papel("mesa", facing="north", part="single"))
    o.por(-7, 1, 3, papel("mesa", facing="north", part="single"))
    o.por(-7, 2, 3, S("decorated_pot", facing="north", cracked=False, waterlogged=False))
    o.por(-8, 1, 2, papel("banqueta", facing="south"))
    o.por(-7, 1, -2, papel("rede_monte", facing="west", look=0))
    o.por(-6, 1, -2, papel("cesto", face="floor", look="tombado"))
    o.por(-8, 1, -2, papel("barril", face="lying", facing="west"))
    o.por(-6, 1, 4, papel("cesto", face="floor", look="roupa"))
    o.posto("vaelis", -7, 1, 1, "west")
    o.nota("o terreiro (a céu aberto): a porta sem casa é a entrada; ao lado, a pilha do que ainda não tem etiqueta e a mesa de secar ao sol")
    o.nota("a gralha que rouba etiquetas é mob: pendência")
    o.so_de_ver(-5, P2, -6, 4, P2 + 1, -4, "a cimalha do armário: sobe-se nela pela encosta, e dali não se vai a lugar nenhum")
    o.so_de_ver(3, P2, -3, 4, P2 + 1, 5, "a aba de trás, no nível da encosta")
    o.so_de_ver(3, P3, -4, 3, 13, 1, "a aba da saia atrás da caixa de cima: beiral, ninguém anda ali")

    # a viga da empena, de onde saem os fios para o barco
    for x in (B[0] - 1, B[0] - 2):
        o.por(x, 9, 0, escura("x"))
    o.por(B[0] - 2, 9, 1, papel("roda", face="wall", facing="south", look=0))

    for x in range(A[0] - 1, A[1] + 1):                                                      # diante das gavetas o chão é pisado
        for z in (N - 2, N - 3):
            if o.ruido("pisado", x, z, 1.6) < 0.8:
                o.por(x, o.g(x, z), z, S("dirt_path") if o.ruido("pisado", x, z, 1.6) < 0.5 else S("coarse_dirt"))
    dg.musgo_na_base(o, ate_y=1, chance=0.25)
    dg.mato_no_pe(o, [(x, z) for x in range(A[0], A[1] + 2) for z in (A[3] + 1, A[3] + 2)], 0.3)
    arrematar(o, guarda="spruce_fence")
    rejunte(o)
    for y in range(o.g(4, 0) + 1, 5):                                                        # a fresta entre o beiral de trás e o barranco
        o.por(4, y, 0, S("dirt") if y < 4 else S("grass_block", snowy=False), so_vazio=True)
    return o
