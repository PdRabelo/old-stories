"""O Defumadouro: um forno redondo de tábua queimada, em cima de um pé de pedra, e a cabana da família encostada no calor dele.

Ficha: pegou fogo duas vezes. Na primeira refizeram o pé em pedra; na segunda o fogo parou na pedra, e Veyra não deixou trocar a tábua que sobrou, porque
"dá gosto". A fumaça sai por onde a tábua já não fecha. A cabana é de tora, baixa, e o telhado dela é a vela do barco que o pai deixou.

Silhueta: um cone preto e torto com um chapéu por cima, soltando fumaça, e a vela clara esticada do lado. À frente, os jiraus em cima da água.
Planta: o forno é redondo, com um pé na água; a cabana sai dele para leste; o tabuado dos jiraus abraça os dois lados que dão para o remanso.

Coordenadas: x leste, z sul, y=0 o piso, no nível da estrada que passa ao sul. A água fica em y=-1 para baixo.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra import mobilia as mb
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import patamar, rejunte
from mesa.obra.forma import Cobertura, Espinha, Fatias, Planta, firmar
from mesa.obra.kit import F, Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.mobilia import Canto
from mesa.obra.telhado import Telhado

PEDRA = 4                                           # até onde vai o pé de pedra
BOCA = 13                                           # onde o cone acaba e a fumaça sai
VELA = "oldstories:sail_cloth"

VISTAS = {
    "estrada": dict(olho=[-9, 2.0, 7.5], alvo=[1.4, 5.0, 0], fov=78),
    "rua": dict(olho=[-19, 2.2, 9], alvo=[0, 5.6, 0], fov=62),
    "agua": dict(olho=[-15, 1.0, -15], alvo=[1, 5.2, 0], fov=64),
    "leste": dict(olho=[13, 3.4, 9], alvo=[4, 3.8, 0], fov=78),
    "alto": dict(olho=[-17, 18, -16], alvo=[1, 3.4, 0], fov=54),
    "noite": dict(olho=[-9, 2.0, 7.5], alvo=[1.4, 5.0, 0], fov=78, noite=True),
    "forno": dict(olho=[0.6, 2.7, 2.6], alvo=[-0.6, 3.6, -2], fov=92),
    "cabana": dict(olho=[6, 2.7, 2.4], alvo=[8.4, 1.6, -2], fov=92),
}


def construir() -> Obra:
    o = Obra("defumadouro")
    L = no_lugar(o, piso=63)
    L.vestir(o, -20, 22, -20, 18)
    o.frente = "sul"
    o.pisos = [1]
    o.comodo("cabana", 5, 1, -2, 9, 3, 2)

    pedra = mistura(o, {S("cobblestone"): 5, S("stone_bricks"): 2, S("mossy_cobblestone"): 2, S("cracked_stone_bricks"): 1}, "pedra")
    fuligem = mistura(o, {S("cobbled_deepslate"): 4, S("cobblestone"): 2, S("cracked_stone_bricks"): 1}, "fuligem")
    tora = lambda eixo: S("spruce_log", axis=eixo)
    taboa = lambda x, y, z: S("spruce_planks" if o.ruido("tabua", x * 0.35, z, 1.6) < 0.7 else "oldstories:archipelago_plank")

    # ================================================================ o pé de pedra, com a água batendo nele
    pe = Espinha([(0, 0)], 4.3)
    roda = Planta(pe.colunas(0))
    for x, z in sorted(roda.colunas):
        for y in range(min(o.g(x, z) + 1, 0), 0):
            o.por(x, y, z, pedra(x, y, z))
        o.por(x, 0, z, pedra(x, 0, z) if (x, z) in roda.parede or math.hypot(x, z) < 1.6 else S("packed_mud") if o.ruido("cinza", x, z, 2) < 0.4 else taboa(x, 0, z))
    for x, z in sorted(roda.parede):
        for y in range(1, PEDRA + 1):
            topo = PEDRA + (1 if o.ruido("fogo", x, z, 2.2) > 0.6 else 0)                    # o fogo parou aqui, e não foi numa linha reta
            o.por(x, y, z, (fuligem if y >= PEDRA - 1 + (o.ruido("sobe", x, z, 2.0) < 0.5) else pedra)(x, y, z))

    # ================================================================ o cone de tábua queimada, que entorta para o lado do vento
    def centro(y):
        k = max(0.0, y - PEDRA)
        return 0.0 + 0.010 * k ** 2, -0.006 * k ** 2

    def raio(y):
        return 4.95 - 3.25 * max(0.0, (y - PEDRA) / (BOCA - PEDRA)) ** 0.82

    def queimada(x, y, z):
        """Mais perto do fogo, carvão; mais longe, a tábua escura."""
        return "blackstone" if o.ruido("carvao", x + z, y * 0.8, 2.2) > 0.46 + 0.05 * (y - PEDRA) else "dark_oak"
    cone = Fatias(centro, raio, PEDRA + 0.5, BOCA)
    cone.erguer(o, queimada, oco=1.25)
    for x, z in sorted(roda.colunas):                                                        # o oco do forno é ar de verdade: nada do lugar entra
        for y in range(1, BOCA):
            if o.get(x, y, z) is None:
                o.ar(x, y, z)
    for x, z in sorted(roda.parede):                                                         # a pedra sobe até encontrar a tábua
        o.por(x, PEDRA, z, fuligem(x, PEDRA, z))
        for y in range(PEDRA + 1, BOCA):
            if o.cheio(x, y, z) or math.hypot(x, z) > raio(y) + 0.5:
                break
            o.por(x, y, z, fuligem(x, y, z))
    for y, d in ((6, "west"), (8, "south"), (7, "north"), (10, "east"), (10, "west")):       # as frestas que já não fecham, com a brasa atrás de uma grade
        dx, dz = {"west": (-1, 0), "east": (1, 0), "south": (0, 1), "north": (0, -1)}[d]
        lado = (1 if d in ("west", "north") else -1)
        k = max(k for k in range(0, 7) if o.cheio(dx * k + (lado if dz else 0), y, dz * k + (lado if dx else 0)))
        q = dx * k + (lado if dz else 0), dz * k + (lado if dx else 0)
        o.por(q[0], y, q[1], S("campfire", lit=True, facing=d, signal_fire=False, waterlogged=False))
        o.ar(q[0], y + 1, q[1])
        o.por(q[0] + dx, y, q[1] + dz, S("jungle_trapdoor", facing=d, half="bottom", open=True, powered=False, waterlogged=False))

    # a boca: quatro esteios, a fumaça no meio, e o chapéu que não deixa chover no peixe
    cx, cz = (round(v) for v in centro(BOCA))
    for dx in (-1, 1):
        for dz in (-1, 1):
            for y in range(BOCA - 1, BOCA + 2):
                o.por(cx + dx, y, cz + dz, S("dark_oak_fence", waterlogged=False) if y >= BOCA else S("dark_oak_planks"))
    o.por(cx, BOCA - 1, cz, S("campfire", lit=True, facing="south", signal_fire=True, waterlogged=False))
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        o.por(cx + dx, BOCA - 1, cz + dz, S("dark_oak_planks"))
        o.por(cx + dx, BOCA, cz + dz, S("dark_oak_trapdoor", facing={(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[dx, dz], half="bottom", open=True, powered=False, waterlogged=False))
    chapeu = Fatias(lambda y: (cx + 0.10 * (y - BOCA - 2), cz - 0.08 * (y - BOCA - 2)), lambda y: 2.5 - 2.3 * ((y - BOCA - 2) / 3.0) ** 0.8, BOCA + 2, BOCA + 5)
    chapeu.erguer(o, "oldstories:wet_shingle")

    # ================================================================ a cabana de tora, debaixo da vela
    eixo = Espinha([(4, 0), (7, 0), (10, 0.3)], 3.3)
    planta = Planta({(x, z) for x in range(4, 11) for z in range(-3, 4)})
    cob = Cobertura("vela", eixo, lambda t, l: 3.9 - (0.4 * t if l > 0 else 0.0), lambda t, l: 7.3 - 1.0 * t, perfil="agua", aba=1.2, aba_fim=1.0,
                    telha=lambda x, z, p, u: VELA if not (x in (7, 8) and z in (-2, -3)) else "spruce", forro=S("spruce_planks"))
    tel = Telhado()
    tel.juntar(cob)
    tel.excluir({(x, z) for x, z in {(a, b) for a in range(0, 6) for b in range(-6, 7)} if math.hypot(x, z) <= 4.5})
    tel.assentar(o)
    firmar(o, tel)
    for x, z in sorted(planta.colunas):
        for y in range(min(o.g(x, z) + 1, 0), 0):
            if (x, z) in planta.parede or x % 3 == 1:
                o.por(x, y, z, pedra(x, y, z), so_vazio=True)
        if math.hypot(x, z) <= 4.3:
            continue
        o.por(x, 0, z, pedra(x, 0, z) if (x, z) in planta.parede else taboa(x, 0, z))
        if (x, z) in planta.parede:
            for y in range(1, tel.fundo.get((x, z), 1)):
                if not o.cheio(x, y, z):
                    quina = x == 10 and abs(z) == 3
                    o.por(x, y, z, tora("x" if abs(z) == 3 and (not quina or y % 2) else "z"), comodo=None)
        else:
            for y in range(1, tel.fundo.get((x, z), 1)):
                if o.get(x, y, z) is None:
                    o.ar(x, y, z)
    for z in (-3, 3):                                                                        # a ponta da tora que cruza a quina
        for y in (1, 3):
            o.por(11, y, z, tora("x"), so_vazio=True)
    for z in (-2, 2):                                                                        # e o peso que não deixa a vela voar
        o.por(11, 1, z, papel("barril", face="floor", facing="east"), so_vazio=True)

    # ================================================================ as portas: a do forno e a da casa, as duas para a estrada
    for y, h in ((1, "lower"), (2, "upper")):
        o.por(0, y, 4, S("dark_oak_door", facing="north", half=h, hinge="left", open=False, powered=False))
        o.por(7, y, 3, S("spruce_door", facing="north", half=h, hinge="right", open=False, powered=False), comodo=None)
    for x in (-1, 1):
        for y in (1, 2, 3):
            o.por(x, y, 4, S("stone_bricks") if y < 3 else S("chiseled_stone_bricks"))
    o.por(0, 3, 4, S("stone_bricks"))
    for x in (5, 9):
        o.por(x, 2, 3, papel("vidro"))
    for z in (-1, 1):
        o.por(10, 2, z, papel("vidro"))
    o.por(6, 2, -3, papel("vidro"))
    entrada = [(x, z) for x in range(-3, 9) for z in range(4, 7) if math.hypot(x, z) > 4.3 and o.g(x, z) < 0]
    patamar(o, entrada, 0, topo=S("gravel"), arrimo=pedra, enchimento=S("dirt"))

    # ================================================================ dentro do forno
    for x in (-1, 0, 1):                                                                     # o fogo fica no fundo, longe da porta
        o.por(x, 0, -2, S("cracked_stone_bricks"))
        o.por(x, 1, -2, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
        if not o.cheio(x, 1, -3):
            o.por(x, 1, -3, fuligem(x, 1, -3))
    for y, z in ((5, -2), (5, 1), (7, 0)):                                                   # as varas de pendurar peixe, de parede a parede
        xs = [x for x in range(-5, 6) if not o.cheio(x, y, z) and raio(y) > abs(x) and math.hypot(x, z) < raio(y)]
        for x in range(min(xs), max(xs) + 1):
            o.por(x, y, z, S("spruce_fence", waterlogged=False), so_vazio=False)
        for x in range(min(xs) + 1, max(xs), 2):
            o.por(x, y - 1, z, papel("peixe_vara", face="ceiling", facing="north" if x % 2 else "south", look=("aberto", "par", "fieira")[(x + y + z) % 3]))
    for x, z, s in ((-3, 0, papel("barril", face="floor", facing="east")), (-3, 1, papel("barril", face="floor", facing="east")), (-2, 2, papel("cesto", face="floor", look="peixe")),
                    (2, 2, S("cauldron")), (3, 1, papel("mesa", facing="west", part="single")), (3, 0, papel("mesa", facing="west", part="single")), (2, -2, S("spruce_log", axis="x")),
                    (-2, -2, papel("barril", face="floor", facing="south")), (3, -1, papel("cesto", face="floor", look="peixe"))):
        o.por(x, 1, z, s)
    o.por(2, 2, -2, S("spruce_log", axis="x"))
    o.por(3, 2, 1, papel("cesto", face="floor", look="peixe"))
    o.vida("o forno", 0, 1, 2, "cozinhar", "Veyra", "a tábua preta que ela não deixa trocar: dá gosto", prova=(0, 1, -2))

    # ================================================================ dentro da cabana
    with o.em("cabana"):
        c = Canto(o, 5, 1, 0, "east")
        c.bloco(0, 0, 0, "smoker", "frente", lit=True)
        o.por(5, 1, 2, papel("barril", face="floor", facing="east"))
        o.por(5, 1, 1, papel("cesto", face="floor", look="fundo"))
        mb.cama(Canto(o, 9, 1, -2, "west"), "blue", arca=False, tapete=None)
        mb.cama(Canto(o, 9, 1, 2, "west"), "light_gray", arca=False, tapete=None, luz=False)
        o.por(9, 1, 0, S("chest", facing="west", type="single", waterlogged=False))
        o.por(6, 1, -2, papel("mesa", facing="south", part="single"))
        o.por(6, 2, -2, S("candle", candles=2, lit=True, waterlogged=False))
        o.por(5, 1, -2, papel("banqueta", facing="east"))
        o.por(7, 1, -2, papel("banqueta", facing="west"))
        for x in (8, 9):
            o.por(x, 3, -2, papel("rede", facing="south", part="single"))
        o.vida("a cabana", 7, 1, 0, "dormir", "Kaelor e Veyra", "a rede pendurada na parede tem um corte reto, de faca", prova=(8, 3, -2))
    o.por(7, 4, 0, S("lantern", hanging=True, waterlogged=False)) if o.cheio(7, 5, 0) else mb.lustre(o, 7, 4, 0, braco=0)

    # ================================================================ os jiraus: o tabuado em cima da água, com as varas ao sol
    tabuado = {(x, z) for x in range(-10, -1) for z in range(-8, 3) if 4.3 < math.hypot(x, z) < 10.4 + 1.2 * o.ruido("beira", x, z, 2.5) and not (x < -7 and z > 0)} | {(x, z) for x in range(-5, -2) for z in range(3, 6)}
    for x, z in sorted(tabuado):
        if o.g(x, z) < 0 and not o.cheio(x, 0, z):
            o.por(x, 0, z, S("oldstories:archipelago_plank_slab" if o.ruido("tabua", x * 0.3, z, 1.5) < 0.55 else "spruce_slab", type="top", waterlogged=False))
            o.passeio.add((x, 1, z))
            if (x % 4 == 2 and z % 4 == 0):
                for y in range(o.g(x, z) + 1, 1):
                    o.por(x, y, z, tora("y"))
    for z, x0, x1 in ((-7, -7, -3), (-5, -9, -5), (-2, -9, -6)):
        for x in (x0, x1):
            for y in (1, 2, 3):
                o.por(x, y, z, S("spruce_fence", waterlogged=False))
        for x in range(x0, x1 + 1):
            o.por(x, 3, z, S("spruce_fence", waterlogged=False))
        for x in range(x0 + 1, x1):
            o.por(x, 2, z, papel("peixe_vara", face="ceiling", facing="north" if x % 2 else "south", look=("aberto", "aberto", "par", "fieira")[(x * 3 + z) % 4]))
        o.por(x0 if z != -5 else x1, 4, z, S("lantern", hanging=False, waterlogged=False))
    for x, z, look in ((-6, -7, "peixe"), (-8, -5, "fundo"), (-7, -2, "peixe"), (-4, 1, "peixe")):
        o.por(x, 1, z, papel("cesto", face="floor", look=look), so_vazio=True)
    o.por(-6, 1, 1, papel("mesa", facing="south", part="single"))                            # a tábua de limpar peixe
    o.por(-6, 2, 1, papel("cesto", face="floor", look="peixe"))
    o.por(-7, 1, 1, papel("barril", face="floor", facing="south"))
    o.por(-9, 1, -4, papel("rede_monte", face="floor", facing="east", look=1))
    for k, z in enumerate(range(-7, -1)):                                                    # a canoa da casa, amarrada
        o.por(-13, 0, z, papel("canoa", face="floor", facing="south" if k == 5 else "north", look=k))
    for y in range(o.g(-11, -1) + 1, 2):
        o.por(-11, y, -1, papel("estaca", part="single"), so_vazio=True)

    # ================================================================ a pilha de lenha, debaixo da vela
    for x in (8, 9, 10):
        o.por(x, 1, 4, tora("z") if x != 9 else S("stripped_spruce_log", axis="z"))
    for x in (9, 10):
        o.por(x, 2, 4, tora("z"))
    o.por(4, 1, 4, papel("barril", face="floor", facing="south"), so_vazio=True)
    o.por(4, 1, 5, papel("cesto", face="floor", look="peixe"), so_vazio=True)
    o.por(-1, 2, 5, papel("lanterna_parede", face="wall", facing="south"))
    o.por(6, 2, 4, papel("lanterna_parede", face="wall", facing="south"))
    o.posto("veyra", -2, 1, 5, "south")
    o.posto("kaelor", -6, 1, 0, "south")
    o.nota("cinco gatos embaixo dos jiraus: a Mesa não põe bicho; fica na lista de mobs da vila")

    dg.musgo_na_base(o, ate_y=0, chance=0.3)
    dg.mato_no_pe(o, [(x, 5) for x in range(9, 13)] + [(12, z) for z in range(-3, 5)], chance=0.4)
    arrematar(o, guarda="spruce_fence")
    rejunte(o)
    return o
