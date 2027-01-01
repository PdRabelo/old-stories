"""A Casa do Calafate: uma barcaça velha virada de boca para baixo, pousada em esteios.

Ficha: quem conserta os barcos do Vau mora debaixo do último que não teve conserto. A proa ficou enterrada no barranco e a popa foi
levantada em esteios, como se faz com barco no estaleiro: debaixo da borda sobra um corredor de sombra, onde ele guarda tábua e breu. A
parede fica lá atrás, e a popa virou fachada, com a galeria de janelas do capitão.

Silhueta: de lado, um dorso comprido que sai da terra e sobe; embaixo dele, a fila de esteios com a sombra atrás.
Planta: cheia na popa, fina na proa. Três camadas: a escora de fora, o esteio sob a borda, a parede recuada.

Coordenadas locais: a espinha corre de z=11 (popa, porta para o sul) a z=-15 (proa). y=0 é o piso.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import terreno_de_teste
from mesa.obra.forma import Cobertura, Espinha, Faixa, Planta, ate_o_chao, barril, beirada, firmar, quilha, testeira
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.modulos import cano, escada_reta
from mesa.obra.telhado import Telhado, cheio, na_familia

POPA, PROA = 11, -15
GALERIA = 5                                        # o pé do andar da galeria
ESTEIOS = (1.0, 5.0, 9.0, 13.0)                    # onde cai cada par, em blocos a partir da popa

# Duas paletas, para o usuário escolher. O casco é escuro da borda até a linha d'água, e o que muda é dali para cima. A primeira versão tinha
# o costado de abeto com a beira de carvalho escuro: sobravam retalhos de abeto entre as linhas, e de perto parecia remendo.
PALETAS = {
    "breu": dict(fundo="dark_oak", costado="dark_oak", risco="spruce", linha="dark_oak", tora="dark_oak_log", popa="oldstories:town_plaster"),       # o fundo alcatroado
    "cobre": dict(fundo="waxed_oxidized_cut_copper", costado="dark_oak", risco="dark_oak", linha="dark_oak", tora="dark_oak_log", popa="oldstories:sail_cloth"),   # o fundo forrado de chapa
}
PALETA = "cobre"
# A popa era de tábua de abeto, e a frente da casa ficou escura debaixo do casco escuro (o usuário só viu a silhueta). Entre a armação agora
# vai pano claro: a vela velha esticada, ou reboco.

VISTAS = {
    "rua": dict(olho=[11, 1.7, 29], alvo=[-1.5, 4.8, 6], fov=62),
    "lado": dict(olho=[24, 2.0, 8], alvo=[0, 4.4, -1], fov=62),
    "corredor": dict(olho=[11, 1.6, 15], alvo=[4.5, 2.6, -2], fov=66),
    "proa": dict(olho=[-19, 2.2, -20], alvo=[0, 4.2, 0], fov=60),
    "alto": dict(olho=[22, 20, 27], alvo=[0, 3.5, 0], fov=50),
    "dentro": dict(olho=[-0.57, 2.62, 11.84], alvo=[0.5, 2.2, 5.5], fov=90),
    "noite": dict(olho=[-9, 1.7, 27], alvo=[0, 4.8, 6], fov=62, noite=True),
}


def _meia(t):
    """A boca do casco: cheia na popa, a maior a um terço, fina na proa."""
    return 7.0 - 1.5 * ((0.36 - t) / 0.36) ** 2 if t < 0.36 else 6.7 * (1 - ((t - 0.36) / 0.64) ** 2.3) + 0.3


def _base(t, lado):
    """A borda do barco: levanta na popa, corre quase reta nos esteios e mergulha até a terra na proa. Um lado é mais baixo que o outro."""
    k = min(1.0, max(0.0, (t - 0.42) / 0.40))
    return (3.6 if lado < 0 else 4.0) + 1.3 * max(0.0, (0.26 - t) / 0.26) ** 1.6 - 3.3 * k * k * (3 - 2 * k)


def _crista(t, lado):
    return 12.2 + 1.2 * max(0.0, 0.16 - t) / 0.16 - 9.2 * max(0.0, (t - 0.34) / 0.66) ** 2.0


def construir() -> Obra:
    o = Obra("casa_do_calafate")
    o.frente = "sul"
    o.pisos = [1, GALERIA]
    cor = PALETAS[PALETA]
    trilha = lambda x, z: z > POPA and abs(x + 0.10 * (z - POPA) ** 1.25) < 2.2 + o.ruido("trilha", x, z, 3)
    terreno_de_teste(o, lambda x, z: -1 + (round(1.3 * o.ruido("morro", x, z, 9)) if z < -16 or abs(x) > 15 else 0), -22, 24, -26, 32)
    for (x, z), g in list(o.chao.items()):
        if trilha(x, z):
            o.por(x, g, z, S("dirt_path") if o.ruido("pisado", x, z, 2.2) < 0.62 else S("coarse_dirt"))
    o.comodo("oficina", -3, 1, -5, 3, 3, 9)
    o.comodo("galeria", -3, GALERIA, 4, 3, GALERIA + 2, 9)
    o.comodo("paiol", -2, 0, -12, 2, 1, -9)

    pedra = mistura(o, {S("stone_bricks"): 5, S("stone"): 2, S("cracked_stone_bricks"): 1}, "pedra")
    tora = lambda eixo: S(cor["tora"], axis=eixo)
    taboa = lambda x, y, z: S("spruce_planks")

    casco = Espinha([(0, POPA), (0, PROA)], _meia, pontas=("reta", "redonda"))
    miolo = Espinha([(0, POPA - 1), (0, PROA)], lambda t: min(4.6, _meia(t) - 1.7), pontas=("reta", "redonda"))
    corpo = Planta({c for c in miolo.colunas(0) if casco.local(*c).t < 0.74})
    deque = {c for c in casco.colunas(0.3) if casco.local(*c).t < 0.60}                    # o calçamento do corredor

    # ================================================================ chão
    for x, z in sorted(corpo.colunas | deque):
        for y in range(o.g(x, z), 1):
            o.por(x, y, z, pedra(x, y, z))
    corpo.piso(o, 0, lambda x, y, z: taboa(x, y, z), so_dentro=True)

    # ================================================================ o casco
    def altura_no_casco(x, y, z):
        """(0 na borda e 1 na quilha, a altura do casco ali): a linha d'água acompanha o barco."""
        p = casco.local(x, z)
        b = _base(p.t, p.lado)
        alto = max(_crista(p.t, 0) - b, 1.0)
        return (y + 0.6 - b) / alto, alto

    def fiada(x, y, z):
        k, alto = altura_no_casco(x, y, z)
        return cor["costado"] if k < 0.40 else cor["risco"] if k < 0.40 + max(0.10, 1.05 / alto) else cor["fundo"]
    telha = lambda x, z, p, u: fiada(x, math.ceil(cob.altura_lisa(x, z)) - 1, z)

    cob = Cobertura("casco", casco, _base, _crista, perfil=lambda u: barril(u, 1.62), aba=1.0, aba_fim=lambda u: 1.0 + 1.2 * u, telha=telha,
                    forro=S("spruce_planks"))
    bolina = Faixa(lambda p, u: 0.50 < u < 0.60 and p.t < 0.80, None, 1)                   # as bolinas: o relevo que corre de ponta a ponta
    cob.faixas = [bolina, beirada(cob, cor["linha"]), quilha(cor["linha"], 0.6, 2), testeira(cor["linha"], 1)]
    tel = Telhado()
    tel.juntar(cob)
    relevo = lambda x, z: any(f.familia and f.onde(casco.local(x, z), cob.u(casco.local(x, z))) for f in cob.faixas)
    tel.assentar(o, troca=lambda x, y, z, s: s if relevo(x, z) else na_familia(s, fiada(x, y, z)), troca_enchimento=True)
    firmar(o, tel)
    quilha_y = tel.topo(0, POPA + 2)
    for z in (POPA + 3, POPA + 4):                                                  # a quilha passa da popa e segura o lume
        o.por(0, quilha_y, z, tora("z"))
    o.por(0, quilha_y - 1, POPA + 4, S("chain", axis="y", waterlogged=False))
    o.por(0, quilha_y - 2, POPA + 4, S("lantern", hanging=True, waterlogged=False))

    # ================================================================ a parede recuada, e os esteios na frente dela
    popa = sorted(c for c in corpo.parede if c[1] == POPA - 1)
    larga = max(x for x, _ in popa)

    def lisa(x, y, z):
        """A parede recuada é armação e tábua: um esteio a cada quatro, a travessa na altura da galeria, e a tábua só no meio."""
        ponta = z <= -8
        if y == 1:
            return pedra(x, y, z)
        if y in (4, 8):
            return tora("x" if ponta else "z")
        return tora("y") if (x == 0 if ponta else z % 4 == 3) else S("spruce_planks")
    corpo.ate_o_telhado(o, tel, 1, lisa, colunas=corpo.parede - set(popa))
    ate_o_chao(o, tel, [c for c in tel.T if casco.local(*c).t > 0.66], lambda x, y, z: S(cheio(fiada(x, y, z))))

    t_de = lambda a: a / casco.comprimento
    for a in ESTEIOS:
        for lado in (-1, 1):
            x, z = (round(v) for v in casco.em(t_de(a), lado, _meia(t_de(a)) - 0.1))
            if (x, z) not in tel.fundo:
                continue
            dentro, fora = ("east", "west") if lado < 0 else ("west", "east")
            for y in range(1, tel.fundo[x, z]):                                     # o esteio, com sapata de pedra e mão-francesa
                o.por(x, y, z, pedra(x, y, z) if y == 1 else tora("y"))
            topo = tel.fundo[x, z] - 1
            o.por(x - lado, topo, z, S(f"{cor['linha']}_stairs", facing=fora, half="top", shape="straight", waterlogged=False), so_vazio=True)
            for zz, f in ((z - 1, "south"), (z + 1, "north")):
                if (x, zz) in tel.fundo and tel.fundo[x, zz] - 1 >= topo - 1:
                    o.por(x, tel.fundo[x, zz] - 1, zz, S(f"{cor['linha']}_stairs", facing=f, half="top", shape="straight", waterlogged=False), so_vazio=True)
            if a > 1:                                                               # a escora de fora, fincada no chão
                for k, y in ((1, 2), (1, 1), (2, 1), (2, 0), (3, 0)):
                    xx, g = x + k * lado, o.g(x + k * lado, z)
                    degrau = (k, y) in ((1, 2), (2, 1), (3, 0))
                    o.por(xx, g + 1 + y, z, S(f"{cor['linha']}_stairs", facing=dentro, half="bottom", shape="straight", waterlogged=False) if degrau
                          else S(cheio(cor["linha"])), so_vazio=True)

    # a popa: a armação na frente, o pano de tábua um bloco atrás
    armacao = [c for c in casco.colunas(0) if c[1] == POPA]
    vaos = (-5, -2, 2, 5)
    for x, z in armacao:
        for y in range(1, tel.fundo.get((x, z), 1)):
            if y in (4, 8):
                o.por(x, y, z, tora("x"))
            elif x in vaos:
                o.por(x, y, z, pedra(x, y, z) if y == 1 and abs(x) > 2 else tora("y"))
    corpo.ate_o_telhado(o, tel, 1, lambda x, y, z: pedra(x, y, z) if y == 1 else tora("x") if y == 4 else S(cheio(cor["popa"])), colunas=popa)
    for (x, z), f in sorted(tel.fundo.items()):                                     # do lado do corpo até a borda do casco, a popa fecha
        if z == POPA - 1 and abs(x) > larga and casco.local(x, z).beira <= 0:
            for y in range(4, f):
                o.por(x, y, z, S(cheio(cor["popa"])))

    for (x, y, z), s in list(o.b.items()):                                          # a chapa do fundo não aparece na cara da popa
        if z in (POPA - 1, POPA) and s.name == S(cheio(cor["fundo"])).name and o.get(x, y + 1, z) is not None:
            o.por(x, y, z, S(cheio(cor["linha"])))

    # a galeria do capitão: as janelas saltam para a frente da armação
    for x in (-4, -3, -1, 0, 1, 3, 4):
        for y in (5, 6):
            if x in (-1, 0, 1):                                                     # a do meio avança até a armação e vira assento por dentro
                o.ar(x, y, POPA - 1)
                o.por(x, y, POPA, papel("vitral"))
            else:
                o.por(x, y, POPA - 1, S("glass_pane"))
    for x in (-1, 0, 1):
        o.por(x, 7, POPA, S(f"{cor['linha']}_stairs", facing="north", half="top", shape="straight", waterlogged=False))
    for x in range(-5, 6):
        o.por(x, 4, POPA + 1, S(f"{cor['linha']}_stairs", facing="north", half="top", shape="straight", waterlogged=False))
        if x in vaos:
            o.por(x, 3, POPA + 1, S(f"{cor['linha']}_stairs", facing="north", half="top", shape="straight", waterlogged=False), so_vazio=True)
    for x in (-4, -3, 3, 4):                                                        # a floreira no peitoril das quatro janelas de lado
        o.por(x, 5, POPA, S("oldstories:window_flower_box", facing="south", part="left" if x in (-3, 4) else "right"))
    for x, y in ((-1, 9), (0, 9), (1, 9), (0, 10)):                                 # o óculo no alto
        o.por(x, y, POPA - 1, S("glass_pane"))
    o.por(0, 9, POPA, S("lantern", hanging=False, waterlogged=False))
    for x in (-1, 1):
        o.por(x, 9, POPA, S("potted_fern"))

    # a entrada larga: por ela passa um barco
    for x in (-1, 0, 1):
        for y in (1, 2, 3):
            o.ar(x, y, POPA - 1)
            o.ar(x, y, POPA)
        o.por(x, 0, POPA, pedra(x, 0, POPA))
        o.por(x, 0, POPA + 1, S("stone_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
    for x, f in ((-1, "west"), (1, "east")):
        o.por(x, 3, POPA, S(f"{cor['linha']}_stairs", facing=f, half="top", shape="straight", waterlogged=False))
    for x in (-2, 2):
        o.por(x, 2, POPA + 1, papel("lanterna_parede", face="wall", facing="south"))
    for x, look in ((-4, 1), (4, 3)):                                               # o cesto de cada lado da entrada, e a roda que ninguém veio buscar
        o.por(x, o.g(x, POPA + 1) + 1, POPA + 1, S("oldstories:wicker_basket", face="floor", facing="south", look=look), so_vazio=True)

    # as janelas do corredor: uma por vão, com a bancada ou a pilha de tábua embaixo
    for i, a in enumerate((3.0, 7.0, 11.0)):
        for lado in (-1, 1):
            x, z = corpo.mais_perto(*casco.em(t_de(a), lado, 4.6))
            fora = "west" if lado < 0 else "east"
            if z in (1, 2, 3) and lado > 0:                                          # a escada sobe por aqui
                continue
            o.por(x, 2, z, S("glass_pane"))
            o.por(x + lado, 1, z, [papel("cesto", look="fundo"), papel("barril", face="floor", facing=fora), S("composter", level=0)][(i + (lado > 0)) % 3], so_vazio=True)
            for zz in (z - 1, z + 1):
                if (x, zz) in corpo.parede:
                    o.por(x, 2, zz, tora("y"))

    for lado in (-1, 1):                                                            # o degrau de pedra, entre duas escoras
        for z in (3, 4, 5):
            x = max((x for x, zz in deque if zz == z and x * lado > 0), key=abs) + lado
            o.por(x, 0, z, S("stone_brick_stairs", facing="east" if lado < 0 else "west", half="bottom", shape="straight", waterlogged=False))

    # ================================================================ os pórticos por dentro
    for a in (4, 8, 12, 16):
        zc = POPA - a
        for lado in (-1, 1):
            xs = [x for x, z in corpo.dentro if z == zc and x * lado > 0]
            xm = max(xs, key=abs)
            for y in range(1, 4 if zc == 7 else tel.fundo[(xm, zc)]):                # na galeria, a cama encosta na parede
                o.por(xm, y, zc, tora("y"), comodo="oficina")
            for x in xs + [0]:                                                      # o arco acompanha o casco
                if tel.fundo[(x, zc)] - 1 > 3:
                    o.por(x, tel.fundo[(x, zc)] - 1, zc, tora("x"))

    # ================================================================ a galeria (em cima) e a escada
    for x, z in sorted(corpo.dentro):
        if z >= 4:
            o.por(x, GALERIA - 1, z, tora("x") if z == 4 else taboa(x, 0, z))
    for x in range(-3, 4):
        if x != 3:
            o.por(x, GALERIA, 4, papel("parapeito", facing="north", part="single"), comodo="galeria")
    escada_reta(o, 3, 1, 0, "south", andar=GALERIA - 1, comodo="oficina", material="spruce")
    with o.em("oficina"):                                                           # o que cabe debaixo da escada
        o.por(3, 1, 1, papel("barril", face="floor", facing="west"))
        for y in (1, 2):
            o.por(3, y, 2, tora("y"))
        for y in (1, 2, 3):
            o.por(3, y, 3, taboa(3, y, 3) if y > 1 else papel("barril", face="lying", facing="west"))
    with o.em("galeria"):
        o.por(-3, GALERIA, 8, S("lectern", facing="south", has_book=True, powered=False))
        o.por(-3, GALERIA, 6, S("red_bed", facing="north", part="head", occupied=False))
        o.por(-3, GALERIA, 7, S("red_bed", facing="north", part="foot", occupied=False))
        o.por(3, GALERIA, 8, papel("mesa", facing="west", part="single"))
        o.por(3, GALERIA, 7, S("cartography_table"))
        o.por(3, GALERIA, 6, S("chest", facing="west", type="single", waterlogged=False))
        for x in (-1, 0, 1):                                                        # o assento da janela do meio
            o.por(x, GALERIA, 10, papel("banco", facing="north", part="single"))
        for x in (0, 1):
            o.por(x, GALERIA, 7, papel("mesa", facing="south", part="single"))
        o.por(0, GALERIA + 1, 7, S("candle", candles=2, lit=True, waterlogged=False))
        o.por(-1, GALERIA, 7, papel("banqueta", facing="east"))
        for z in (6, 8):
            for x in (-1, 0, 1):
                o.por(x, GALERIA, z, S("blue_carpet"))
        o.vida("a galeria do capitão", 0, GALERIA, 5, "dormir", "o calafate", "o assento da janela gasto no meio: ele ainda conta os barcos que passam", prova=(0, GALERIA, 10))
        o.por(3, GALERIA + 1, 8, S("lantern", hanging=False, waterlogged=False))

    # ================================================================ a oficina do calafate
    with o.em("oficina"):
        for z in range(-4, 2):                                                      # o barco novo, ainda nas cavernas
            o.por(-1, 1, z, S("stripped_oak_log", axis="z"))
            if z in (-4, -3, -2, 0):
                for x, f in ((-2, "west"), (0, "east")):
                    o.por(x, 1, z, S("spruce_stairs", facing=f, half="bottom", shape="straight", waterlogged=False))
            if z < -1:
                o.por(-3, 1, z, S("stripped_spruce_log", axis="z"))                 # a madeira que espera a vez
        ob = lambda z: corpo.junto(z, -1)
        o.por(ob(6), 1, 6, papel("barril", face="floor", facing="east"))
        o.por(ob(8), 1, 8, S("hay_block", axis="y"))                                # a estopa, que entra na costura do casco
        o.por(ob(8), 2, 8, papel("cesto", look="fundo"))
        for z, look in zip(range(3, 9), range(6)):                                  # a canoa que alguém trouxe hoje, nos cavaletes
            o.por(1, 2, z, papel("canoa", face="floor", facing="north", look=look))
        for z in (4, 7):
            o.por(1, 1, z, S("spruce_fence", waterlogged=False))
        o.por(1, 1, 5, papel("cesto", look="tombado"))
        for z in (4, 5, 6):                                                         # a tábua que seca entre a canoa e a parede
            o.por(3, 1, z, S("stripped_spruce_log", axis="z"))
        o.por(3, 1, -2, papel("amolar", facing="west"))
        o.por(1, 2, -7, papel("ferramentas", facing="south"))
        o.por(2, 1, -7, papel("cesto", look="fundo"))
        o.por(-2, 1, -7, S("stripped_spruce_log", axis="x"))
        o.por(-2, 1, 9, papel("rede_monte", look=0))
        o.vida("a oficina", -1, 1, 6, "trabalhar", "o calafate", "a canoa que alguém largou hoje no meio do caminho, na frente do barco que ele faz há anos", prova=(1, 2, 5), area=lambda x, z: z >= 2 and abs(x) <= 4)
        o.vida("o barco novo", 1, 1, -2, "trabalhar", "o calafate", "a caverna que falta: o barco que ele faz para si anda quando sobra madeira", prova=(-1, 1, -1),
               area=lambda x, z: -8 < z < 2 and abs(x) <= 4)
        o.por(ob(5), 1, 5, S("smithing_table"))
        o.por(corpo.junto(8, 1), 1, 8, S("cauldron"))
        o.por(ob(6), 2, 6, papel("ferramentas", facing="east"))
        o.por(2, 1, -4, papel("braseiro", facing="south"))
        for x in (-2, -1):
            o.por(x, 1, -5, papel("barril", face="floor", facing="south"))
        o.posto("calafate", 0, 1, 3, "south")
    for z in (-2, 2):
        alto = tel.fundo[(0, z)] - 1
        for y in range(alto, max(5, alto - 3), -1):
            o.por(0, y, z, S("chain", axis="y", waterlogged=False))
        o.por(0, max(5, alto - 3), z, S("lantern", hanging=True, waterlogged=False))
    o.por(-2, GALERIA - 2, 6, S("lantern", hanging=True, waterlogged=False), comodo="oficina")
    cano(o, 2, -5, 4, 13)

    # ================================================================ o pátio: a canoa da vez, o breu no fogo, os remos
    g = o.g(-7, 17)
    for x, look in zip(range(-11, -5), range(6)):
        if x in (-10, -7):
            o.por(x, g + 1, 17, S("spruce_fence", waterlogged=False))
            o.por(x, g + 1, 18, S("spruce_fence", waterlogged=False))
        o.por(x, g + 2, 17, papel("canoa", face="floor", facing="west", look=look))
    o.por(8, o.g(8, 17) + 1, 17, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
    o.por(9, o.g(9, 17) + 1, 17, S("cauldron"))
    o.por(7, o.g(7, 19) + 1, 19, S("stripped_oak_log", axis="y"))
    o.por(6, o.g(6, 15) + 1, 15, S("oldstories:net_heap", face="floor", facing="east", look=1), so_vazio=True)
    o.por(-6, o.g(-6, 20) + 1, 20, S("oldstories:driftwood", face="floor", facing="north", look=2), so_vazio=True)
    o.por(-12, o.g(-12, 15) + 1, 15, S("oldstories:cart_wheel", face="lying", facing="east", look=1), so_vazio=True)
    # o paiol da proa: o bico do barco, calçado, onde a madeira seca deitada
    for x in range(-5, 6):
        for z in range(-14, -5):
            g = o.g(x, z)
            if (x, z) not in corpo.colunas | deque and not o.cheio(x, g + 1, z) and tel.fundo.get((x, z), 99) > g + 1:
                o.por(x, g, z, pedra(x, g, z))
    with o.em("paiol"):
        for x, y, z, s in ((-3, 0, -10, S("spruce_log", axis="z")), (-2, 0, -10, S("spruce_log", axis="z")), (-2, 0, -11, S("stripped_spruce_log", axis="z")), (-2, 1, -10, S("stripped_spruce_log", axis="z")),
                           (3, 0, -10, papel("barril", face="lying", facing="west")), (2, 0, -10, papel("barril", face="floor", facing="west")), (2, 0, -11, papel("cesto", look="tombado")),
                           (0, 0, -13, S("decorated_pot", facing="south", cracked=True, waterlogged=False)),
                           (1, 0, -12, papel("barril", face="floor", facing="north")), (-1, 0, -12, S("hay_block", axis="x")), (-1, 1, -12, papel("cesto", look="fundo")), (0, 0, -12, papel("cesto", look="fundo")), (-1, 0, -11, papel("cesto", look="ervas"))):
            o.por(x, y, z, s, so_vazio=True)
        o.vida("o paiol da proa", 0, 0, -9, "guardar", "o calafate", "o pote no bico da proa, onde os que navegaram neste barco deixavam uma moeda", prova=(0, 0, -13),
               area=lambda x, z: z < -7 and abs(x) <= 5)
    for x in (-1, 1):                                                               # o bico da proa enterrado
        for y in (0, 1):
            o.por(x, y, PROA - 1, S(cheio(cor["linha"])))
    dg.mato_no_pe(o, [(x + i, z + j) for x, z in deque for i, j in ((1, 0), (-1, 0), (0, -1)) if (x + i, z + j) not in deque], chance=0.4)
    arrematar(o, guarda="dark_oak_fence")
    return o
