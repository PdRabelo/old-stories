"""A Olaria do Gargalo: uma casa redonda de palha com o chapéu torto, abraçada a um forno em forma de garrafa.

Ficha: a oleira queima a louça do Vau. O forno é mais velho que a casa e mais alto que tudo em volta; a casa cresceu encostada nele por
causa do calor. A palha levanta a sobrancelha em cima da porta para quem entra com a tábua de potes no ombro não bater a cabeça. O que
saiu torto do forno fica no muro, à venda por menos.

Silhueta: um chapéu de bico dobrado e, ao lado, uma garrafa de tijolo fumegando.
Planta: um feijão (a casa) e um círculo (o forno), sem nenhuma quina.

Coordenadas locais: a porta olha para o sul, em x=-3. O forno fica a leste. y=0 é o piso.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra import mobilia as mb
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import terreno_de_teste
from mesa.obra.forma import Cobertura, Espinha, Fatias, Planta, beirada, firmar
from mesa.obra.kit import Obra, S, papel
from mesa.obra.modulos import janela, porta
from mesa.obra.telhado import Telhado, cheio

FORNO = (11.0, -2.0)
PORTA, JANELA = (-3, 6), (-7, 1)             # a porta no meio do trecho reto do sul; a janela da roda, no do oeste
BOCA = (11, 2)                                # por onde entra a louça crua

# Duas paletas, para o usuário escolher. Cada superfície tem uma cor; a linha é de outra claridade; o relevo faz o resto.
# O campo claro já foi mosaico de bambu: a cor média servia, e no jogo virava mostarda com trama de cesto.
PALETAS = {
    "palha": dict(campo="oldstories:kingdom_thatch", linha="spruce", esteio="stripped_spruce_log", cinta="deepslate_tile"),                    # a palha deste ano
    "velha": dict(campo="oak", linha="dark_oak", esteio="stripped_dark_oak_log", cinta="deepslate_tile"),                  # a palha que já tomou chuva
}
PALETA = "palha"

VISTAS = {
    "telha": dict(olho=[-11, 4.2, 13], alvo=[-1, 6.2, 0], fov=66),
    "rua": dict(olho=[-8, 1.7, 23], alvo=[3.5, 5.6, 0], fov=64),
    "forno": dict(olho=[22, 2.0, 15], alvo=[6, 5.4, -1], fov=66),
    "fundos": dict(olho=[-13, 2.4, -19], alvo=[3, 5.2, -1], fov=64),
    "alto": dict(olho=[20, 21, 22], alvo=[3, 4, -1], fov=50),
    "dentro": dict(olho=[-3, 2.7, 4.6], alvo=[2.6, 2.3, -4], fov=86),
    "noite": dict(olho=[6, 1.7, 21], alvo=[4, 5.4, 0], fov=66, noite=True),
}


def construir() -> Obra:
    o = Obra("olaria_do_gargalo")
    o.frente = "sul"
    o.pisos = [1]
    terreno_de_teste(o, lambda x, z: -1 + (round(1.4 * o.ruido("morro", x, z, 8)) if z < -12 or x < -13 else 0), -20, 26, -24, 28)

    def pisado(x, z):
        """O caminho da rua até a porta, e o ramal da carriola até a boca do forno."""
        meio = PORTA[0] + 2.2 * math.sin((z - 6) * 0.16)
        rua = z > 6 and abs(x - meio) < 1.5 + 0.9 * o.ruido("trilha", x, z, 3)
        k = (x + 1) / 12
        ramal = 0 <= k <= 1.06 and abs(z - (12.5 - 9.0 * k ** 1.7)) < 1.2 + 0.8 * o.ruido("trilha", x, z, 3)
        return rua or ramal
    for (x, z), g in list(o.chao.items()):
        if pisado(x, z):
            o.por(x, g, z, S("dirt_path") if o.ruido("pisado", x, z, 2.2) < 0.6 else S("packed_mud"))

    cor = PALETAS[PALETA]
    pedra = lambda x, y, z: S("mud_bricks")                                        # o barro da casa é o mesmo da louça
    cal = lambda x, y, z: papel("reboco")
    tora = lambda eixo: S(cor["esteio"], axis=eixo)

    # ================================================================ a casa: um feijão com a barriga para a rua
    linha = Espinha([(-3.2, 1.4), (0, 0.4), (3.0, -2.4)], lambda t: (4.6, 5.0), pontas=("redonda", "redonda"))
    casa = Planta(linha.colunas(0))
    o.comodo("casa", -3, 1, -2, 4, 3, 1)
    for x, z in sorted(casa.colunas):
        for y in range(o.g(x, z), 1):
            o.por(x, y, z, pedra(x, y, z))
    casa.piso(o, 0, lambda x, y, z: S("packed_mud") if o.ruido("barro", x, z, 2.5) < 0.5 else S("mud_bricks"), so_dentro=True)

    # a palha: saia larga, sobe forte, e a sobrancelha levantada sobre a porta e sobre a janela da roda
    def sobrancelha(x, z, p, u):
        h = 0.0
        for (px, pz), alto, largo in ((PORTA, 1.7, 2.7), (JANELA, 1.0, 2.2)):
            h += alto * math.exp(-((x - px) ** 2 + (z - pz) ** 2) / (2 * largo ** 2))
        return h * (1 - u) ** 0.5

    def camada(x, z, p, u):
        """A palha vem em fiadas de três blocos, cada uma por cima da de baixo: a beira grossa faz a sombra que desenha o telhado."""
        k = (p.meia + 1.8 - p.d) / 3 + 0.25 * o.ruido("fiada", x, z, 3.5)
        return sobrancelha(x, z, p, u) + (0.75 * (1 - k % 1) if u < 0.72 else 0.0)
    palha = lambda x, z, p, u: cor["campo"]
    saia = Cobertura("palha", linha, 3.2, 9.6, perfil=lambda u: 0.55 * u + 0.45 * u ** 2.2, aba=1.8, telha=palha, forro=S("stripped_oak_wood", axis="y"),
                     soma=camada)
    saia.faixas = [beirada(saia, cor["linha"], 0, 0.9)]
    tel = Telhado()
    tel.juntar(saia)

    # ================================================================ o forno: uma garrafa de tijolo, mais velha que a casa
    def raio(y):
        if y < 3.0:
            return 3.7 + 0.7 * math.sin(math.pi / 2 * max(y + 1, 0) / 4)                      # o bojo
        if y < 10.5:
            k = (y - 3.0) / 7.5
            return 2.1 + 2.3 * (1 - k * k * (3 - 2 * k))                                      # o ombro
        return 2.1 + 0.7 * max(0.0, (y - 13.0) / 1.0)                                         # o pescoço e o lábio
    garrafa = Fatias(FORNO, raio, -1.0, 14.0)

    def tijolo(x, y, z):
        if y in (3, 9, 13):                                                                   # as cintas que seguram a pança
            return cor["cinta"]
        return "brick"
    tel.excluir(garrafa.colunas(ate=7))                                            # a palha encosta no forno, não entra nele
    tel.assentar(o)
    firmar(o, tel)
    esteios = {casa.mais_perto(*linha.em(t, l, 4.8)) for t in (0.0, 0.5, 1.0) for l in (-1, 1)}

    def muro(x, y, z):
        if y == 1:
            return pedra(x, y, z)
        return tora("y") if (x, z) in esteios else cal(x, y, z)
    casa.ate_o_telhado(o, tel, 1, muro, colunas=casa.parede - garrafa.colunas(ate=7))
    garrafa.erguer(o, tijolo, oco=lambda y: 9 if y < 11 else 1.1)

    # o bico do chapéu: nasce da cumeeira, dobra para oeste e termina com o lume pendurado na ponta
    def centro(y):
        k = max(0.0, y - 8.5)
        return -0.6 - 0.085 * k ** 2, 0.2 + 0.10 * k
    bico = Fatias(centro, lambda y: max(0.8, 3.3 * (1 - (y - 7.5) / 8.6)), 7.5, 14.5)
    cels = bico.erguer(o, lambda x, y, z: cor["linha"] if y in (11, 14) else cor["campo"], sobre=tel)
    px, py, pz = min(c for c in cels if c[1] == max(y for _, y, _ in cels))
    o.por(px, py, pz, S(cheio(cor["linha"])))                                          # a ponta que cai
    o.por(px - 1, py, pz, S(f"{cor['linha']}_slab", type="bottom", waterlogged=False))
    o.por(px - 1, py - 1, pz, S("chain", axis="y", waterlogged=False))
    o.por(px - 1, py - 2, pz, S("lantern", hanging=True, waterlogged=False))

    # ================================================================ a porta e as janelas, onde a parede corre reta
    x, z = PORTA
    porta(o, x, 1, z, "south", madeira="spruce", dobradica="left")
    o.por(x, 0, z, pedra(x, 0, z))
    for k in (-1, 1):
        for y in (1, 2, 3):
            o.por(x + k, y, z, tora("y"))
    for k in (-1, 0, 1):
        o.por(x + k, 3, z, tora("x"))
    for k in (-1, 0, 1):
        o.por(x + k, 0, z + 1, S("mud_bricks"))
        o.por(x + k, 0, z + 2, S("mud_brick_slab", type="bottom", waterlogged=False))
    o.por(x - 1, 2, z + 1, papel("lanterna_parede", face="wall", facing="south"))
    janela(o, JANELA[0], 2, JANELA[1], "west", altura=1, flores="potted_dandelion")
    janela(o, JANELA[0], 2, JANELA[1] + 1, "west", altura=1, persianas=False)
    janela(o, 1, 2, 5, "south", altura=1, flores="flower_pot")
    janela(o, -3, 2, -3, "north", altura=1, persianas=False)

    # ================================================================ o forno por dentro: a boca para a rua, a portinhola para a casa
    fx, fz = BOCA
    for zz in range(0, fz + 2):                                                     # boca larga, garganta de um só, câmara larga: cabe o braço com a tábua
        for xx in (fx,) if zz == 1 else (fx - 1, fx, fx + 1):
            for y in (0, 1):
                o.ar(xx, y, zz)
            if zz != 1:
                o.por(xx, -1, zz, S("mud_bricks"))
    for xx, f in ((fx - 1, "west"), (fx + 1, "east")):                              # o arco da boca, de tijolo escuro: fecha na cinta do bojo
        o.por(xx, 2, fz, S(f"{cor['cinta']}_stairs", facing=f, half="top", shape="straight", waterlogged=False))
    o.ar(fx, 2, fz)
    for xx in (fx - 2, fx + 2):
        for y in (0, 1, 2):
            if o.cheio(xx, y, fz):
                o.por(xx, y, fz, S(cheio(cor["cinta"])))
    for xx in range(5, 9):                                                          # o recanto entre a casa e o forno, calçado do mesmo barro
        for zz in range(0, 5):
            if (xx, zz) not in casa.colunas and not o.cheio(xx, o.g(xx, zz) + 1, zz):
                o.por(xx, o.g(xx, zz), zz, S("packed_mud"))
    for xx in (10, 11, 12):                                                         # a câmara: brasa na frente, a fornada em pilha atrás
        for zz in (-3, -2, -1):
            o.por(xx, -1, zz, S("mud_bricks"))
            o.por(xx, 0, zz, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False) if zz == -1 else S("bricks"))
            if zz == -1:
                o.ar(xx, 1, zz)
            else:
                o.por(xx, 1, zz, S("decorated_pot", facing="south", cracked=False, waterlogged=False) if zz == -2 else S("bricks"))
    o.por(7, 1, -2, S("furnace", facing="west", lit=True))
    for xx, zz in ((11, -2), (10, -2), (12, -2), (11, -1), (11, -3)):               # o fumo nasce fundo no gargalo
        o.por(xx, 11, zz, S("bricks"))
    o.por(11, 12, -2, S("campfire", lit=True, facing="south", signal_fire=True, waterlogged=False))

    # ================================================================ dentro: a roda na luz do oeste, a cama no calor do forno
    with o.em("casa"):
        pote = lambda f="south", rachado=False: S("decorated_pot", facing=f, cracked=rachado, waterlogged=False)
        mesa = lambda f="south": papel("mesa", facing=f, part="single")
        o.falta("roda de oleiro", -5, 1, 1, "a roda da oleira, na luz da janela do oeste")
        o.por(-4, 1, 1, papel("banqueta", facing="west"))
        for x0, y, z0, s in ((-6, 1, 3, S("clay")), (-6, 2, 3, S("flower_pot")), (-5, 1, 4, S("cauldron")), (-4, 1, 4, S("water_cauldron", level=2)),    # o barro, a barbotina, a água
                             (-6, 1, 0, mesa("east")), (-6, 2, 0, S("flower_pot")), (-5, 1, -1, mesa("east")), (-5, 2, -1, pote("east")),           # o que saiu da roda hoje seca aqui
                             (-3, 1, -2, papel("barril", face="lying", facing="south")), (-2, 1, -2, papel("barril", face="floor", facing="south")),
                             (-1, 1, -2, papel("cesto", look="fundo")),
                             (0, 1, -3, mesa()), (0, 2, -3, pote()), (1, 1, -3, mesa()), (1, 2, -3, S("potted_fern")),                              # a louça crua, à espera do forno
                             (-1, 1, 0, mesa()), (-1, 2, 0, pote("west")), (0, 1, 0, mesa()), (0, 2, 0, S("candle", candles=3, lit=True, waterlogged=False)),
                             (1, 1, 0, S("hay_block", axis="x")), (1, 1, 1, papel("cesto", look="tombado")),                                        # embala-se em palha
                             (1, 1, 3, mesa()), (1, 2, 3, S("potted_dandelion")), (0, 1, 3, papel("banqueta", facing="east"))):
            o.por(x0, y, z0, s)
        o.por(2, 1, -5, S("red_bed", facing="west", part="head", occupied=False))
        o.por(3, 1, -5, S("red_bed", facing="west", part="foot", occupied=False))
        o.por(4, 1, -5, papel("barril", face="floor", facing="south"))
        o.por(5, 1, -4, S("chest", facing="south", type="single", waterlogged=False))
        o.por(6, 1, -4, mesa("west"))
        o.por(6, 2, -4, pote("west", True))
        o.por(6, 1, -3, papel("banco", facing="west", part="single"))                # o banco no calor do tijolo
        o.por(6, 1, -1, papel("cesto", look="roupa"))
        for x0, z0 in ((3, -3), (4, -3), (3, -2), (4, -2)):
            o.por(x0, 1, z0, S("orange_carpet" if (x0 + z0) % 2 else "brown_carpet"))
        o.vida("a oficina da oleira", -2, 1, 2, "trabalhar", "a oleira do Vau", "a fornada de amanhã já na mesa, e o cesto de palha tombado de quem embalava",
               prova=(1, 1, 1), area=lambda x, z: x <= 1)
        o.vida("a cama no calor do forno", 3, 1, 0, "dormir", "a oleira do Vau", "o primeiro pote que ela fez, torto, que nunca foi para o muro", prova=(6, 2, -4),
               area=lambda x, z: x > 1)
        o.posto("oleira", -4, 1, 2, "west")
    for x0, z0 in ((-3, 1), (2, -1)):                                               # o lume desce da palha
        alto = tel.fundo[x0, z0] - 1
        while alto > 4:
            o.por(x0, alto, z0, S("chain", axis="y", waterlogged=False))
            alto -= 1
        o.por(x0, alto, z0, S("lantern", hanging=True, waterlogged=False))

    # ================================================================ o muro torto: a louça que saiu errada, à venda por menos
    louca = ["decorated_pot", "flower_pot", None, "potted_red_tulip", "decorated_pot", None, "flower_pot", "potted_cornflower", "decorated_pot", None,
             "potted_azure_bluet", "flower_pot", "decorated_pot"]
    muro_x = [(x, round(13.6 - 0.045 * (x - 7) ** 2 + 0.9 * math.sin(x * 0.9))) for x in range(3, 16)]
    for i, (x, z) in enumerate(muro_x):
        prox = muro_x[i + 1][1] if i + 1 < len(muro_x) else z
        for zz in range(min(z, prox), max(z, prox) + 1):                            # o muro não abre na curva
            g = o.g(x, zz)
            o.por(x, g + 1, zz, pedra(x, g, zz) if o.ruido("muro", x, zz, 2.5) < 0.55 else S("mud_bricks"))
        n = louca[i % len(louca)]
        g = o.g(x, z)
        if n == "decorated_pot":
            o.por(x, g + 2, z, S(n, facing=("south", "east", "west")[i % 3], cracked=False, waterlogged=False))
        elif n:
            o.por(x, g + 2, z, S(n))
        elif i % 2:
            o.por(x, g + 2, z, S("mud_brick_slab", type="bottom", waterlogged=False))
    for x, z, n in ((8, 5, 2), (8, 6, 1), (7, 6, 1)):                                # o barro cru, encostado no forno
        for k in range(n):
            o.por(x, o.g(x, z) + 1 + k, z, S("mud") if k or x == 7 else S("packed_mud"))
    for z in (-4, -3, -2):                                                          # a lenha do forno, a leste
        for x, alto in ((16, 2), (17, 1)):
            for k in range(alto):
                o.por(x, o.g(x, z) + 1 + k, z, S("spruce_log", axis="z"))
    dg.musgo_na_base(o)
    dg.fuligem(o, 11, 2, 2, 5, raio=2.0, chance=0.4)
    arrematar(o)
    dg.mato_no_pe(o, [(x + i, z + j) for x, z in casa.parede for i, j in ((1, 0), (-1, 0), (0, -1)) if (x + i, z + j) not in casa.colunas], chance=0.45)
    return o
