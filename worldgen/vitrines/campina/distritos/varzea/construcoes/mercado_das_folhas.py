"""O mercado das folhas: a praça é o nenúfar, e quem vende encosta o barco na beirada.

Ficha: a vila não tem largo em terra. De manhã cada casa traz a sua banca pela água e a amarra na folha grande: peixe, corda, remédio, achado que ninguém
procurou (Vaelis só abre a popa do barco dela, que já está parado ali). No noroeste encosta o barco do Porto, que traz o que aqui não dá: farinha, sal,
cerveja. Nada é igual, porque nada foi feito para ser mercado. Quem não tem barco vende no chão, e tudo que se pesa passa pela balança de Veyra: o prato das
pedras desce um dedo antes da hora, todo mundo sabe, e ninguém reclama porque ela arredonda para baixo.

Silhueta: cinco toldos de alturas e curvas diferentes em roda, o mastro do barco do Porto, e um fio de lanternas que atravessa a praça até o poste do entalhe.
Planta: a folha livre no meio, com a flor; as bancas por fora da beirada, com o balcão virado para dentro; um estrado de sentar no quadrante do sudoeste.

Coordenadas: x leste, z sul, y=0 a água (62): a tábua da jangada fica em y=0 e o que se vende em y=1. A folha tem raio 13.
"""

from __future__ import annotations

import math

from mesa.obra.casco import Casco, madeira
from mesa.obra.encaixe import rejunte
from mesa.obra.forma import Cobertura, Espinha, Fatias, beirada, firmar
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.telhado import Telhado

PANO = "oldstories:sail_cloth"
VISTAS = {
    "entrada": dict(olho=[9, 2.8, 13], alvo=[-2, 2.6, -8], fov=78),
    "praca": dict(olho=[-9, 2.8, 8], alvo=[6, 2.6, -9], fov=80),
    "alto": dict(olho=[24, 20, 26], alvo=[0, 0, -2], fov=58),
    "porto": dict(olho=[-3, 2.8, -2], alvo=[-14, 3.2, -11], fov=80),
    "leste": dict(olho=[8, 2.8, -4], alvo=[15, 2.6, -4], fov=88),
    "balanca": dict(olho=[1, 2.8, 1], alvo=[8, 3.2, -8], fov=80),
    "oeste": dict(olho=[-9, 2.8, 2], alvo=[-16, 2.4, -3], fov=84),
    "noite": dict(olho=[9, 2.8, 13], alvo=[-2, 2.6, -8], fov=78, noite=True),
}


def construir() -> Obra:
    o = Obra("mercado_das_folhas")
    L = no_lugar(o, piso=62)
    L.vestir(o, -24, 26, -24, 20)
    taboa = mistura(o, {S("spruce_planks"): 5, S("oldstories:archipelago_plank"): 3, S("dark_oak_planks"): 1}, "jangada")
    vara = lambda x, y0, y1, z: [o.por(x, y, z, S("spruce_fence", waterlogged=False)) for y in range(y0, y1 + 1)]

    def esteio(x, z):
        """A vara que sobe até encostar no pano: põe-se depois do toldo."""
        for y in range(1, 9):
            if o.cheio(x, y, z):
                if dict(o.get(x, y, z).props).get("type") == "top":                          # a laje de cima deixaria meia fresta
                    o.por(x, y, z, S(PANO))
                return
            o.por(x, y, z, S("spruce_fence", waterlogged=False))
    lume = lambda x, y, z: o.por(x, y, z, S("lantern", hanging=True, waterlogged=False))

    def jangada(cels, longe, eixo="x"):
        """Tábuas amarradas, com a tora que boia nas pontas."""
        for x, z in sorted(cels):
            o.por(x, 0, z, S("stripped_spruce_log", axis=eixo) if longe(x, z) else taboa(x, 0, z))
            o.ar(x, 1, z)

    def toldo(nome, linha, meia, base, crista, perfil, pano=PANO, aba=0.4, forro=PANO, barra=None):
        """Um pano em cima de uma linha: a mesma conta do telhado, sem forro. É o que dobra sem abrir fresta."""
        cob = Cobertura(nome, Espinha(linha, meia), base, crista, perfil=perfil, aba=aba, aba_fim=aba, telha=pano, forro=S(forro))
        if barra:                                                                            # a barra pintada, só na beirada: pano remendado em xadrez lê como nuvem
            cob.faixas = [beirada(cob, barra, 0, 1.1)]
        tel = Telhado()
        tel.juntar(cob)
        tel.assentar(o)
        firmar(o, tel)
        return tel

    # ================================================================ noroeste: o barco do Porto, atravessado, com o costado de balcão
    PX, PZ = -24, -12                                                                        # a popa dele a oeste, a proa a leste, quase na folha
    casco = Casco(comprimento=17, boca=6.4, pontal=2.6, x0=PX, y0=-2.0, z0=PZ, tosa=2.0, lanca=1.2, popa=5.0, proa=2.4)
    costado = madeira(o, "costado", {"dark_oak_planks": 5, "spruce_planks": 2}, 3.0)
    cinta = lambda x, y, z: S("mangrove_planks") if casco.borda((x - PX) / 16) - 2.0 - y < 0.6 else costado(x, y, z)
    portalo = range(-17, -11)
    partes = casco.assentar(o, cinta, caverna=S("dark_oak_wood", axis="y"), passo=4, piso=madeira(o, "conves", {"spruce_planks": 1}), y_piso=0,
                            quebra=lambda x, y, z: y > 0 and z > PZ and x in portalo, lastro=S("dark_oak_planks"))
    bordo = max(z for x, y, z in partes["piso"] if x == -15) + 1
    for x in portalo:
        o.por(x, 0, bordo, S("dark_oak_planks"))
        if x not in (-14, -13):
            o.por(x, 1, bordo, papel("balcao", facing="south", part="single"))
    o.por(-17, 2, bordo, papel("cesto", face="floor", look="fundo"))
    o.por(-12, 2, bordo, S("decorated_pot", facing="south", cracked=False, waterlogged=False))
    MASTRO = -11
    for y in range(1, 10):
        o.por(MASTRO, y, PZ, papel("tora_redonda_pilar", part="single"))
    for x in range(-22, MASTRO):
        o.por(x, 7, PZ, papel("tora_redonda_viga", axis="x", part="single"))
    o.por(MASTRO, 10, PZ, S("blue_banner", rotation=13))
    toldo("porto", [(-21.4, PZ), (-12, PZ)], lambda t: (3.4, 4.0), lambda t, l: 4.6 - 0.9 * math.sin(math.pi * t) * (l > 0), lambda t, l: 8.0 + 0.5 * t, "agua",
          lambda x, z, p, u: "mangrove" if (x + 30) // 2 % 2 else PANO)                      # a vela virou toldo, por cima da retranca; o listrado é de fora
    for x, z, s in ((-20, -13, S("hay_block", axis="x")), (-20, -12, papel("barril", face="floor", facing="south")), (-19, -13, papel("barril", face="lying", facing="west")),
                    (-21, -12, S("hay_block", axis="z")), (-16, -14, papel("barril_cerveja", facing="south")), (-15, -14, papel("barril", face="floor", facing="west")),
                    (-10, -12, papel("cesto", face="floor", look="dois")), (-18, -14, papel("barril", face="floor", facing="north"))):
        o.por(x, 1, z, s, so_vazio=True)
    o.por(-20, 2, -13, papel("cesto", face="floor", look="fundo"), so_vazio=True)
    for x in (-19, -13):
        lume(x, 6, PZ)
    prancha = {(x, z) for x in range(-18, -7) for z in range(bordo + 1, bordo + 4) if 13.0 < math.hypot(x, z) < 19 and z < -4}
    jangada(prancha, lambda x, z: x in (-18, -14, -10), "z")                                 # o tablado entre o costado e a folha

    # ================================================================ nordeste: o peixe do defumadouro, debaixo de uma vela caída
    peixe = {(x, z) for x in range(9, 15) for z in range(-15, -8) if math.hypot(x, z) > 12.8 and x - z < 27}
    jangada(peixe, lambda x, z: z in (-15, -12, -9), "x")
    for x, z in ((10, -9), (11, -10)):
        o.por(x, 1, z, papel("balcao", facing="south", part="single"))
    o.por(12, 1, -14, S("smoker", facing="south", lit=True))
    for x, z, l in ((11, -13, "peixe"), (13, -11, "peixe"), (13, -12, "fundo")):
        o.por(x, 1, z, papel("cesto", face="floor", look=l), so_vazio=True)
    o.por(10, 2, -9, papel("cesto", face="floor", look="peixe"))
    o.por(12, 1, -9, S("water_cauldron", level=3), so_vazio=True)
    for x in range(10, 14):                                                                  # a fieira do dia, à altura dos olhos de quem compra
        o.por(x, 4, -11, papel("tora_redonda_viga", axis="x", part="single"))
        o.por(x, 3, -11, papel("peixe_vara", face="ceiling", facing="south", look=("aberto", "par", "aberto", "fieira")[x - 10]))
    toldo("peixe", [(9.5, -14.5), (14, -9.5)], 2.6, lambda t, l: 4.8 if l < 0 else 5.3, lambda t, l: 7.3 - 0.8 * math.sin(math.pi * t), "agua",
          lambda x, z, p, u: "acacia" if (x + z + 40) // 2 % 2 else PANO)                       # cada banca tem a listra dela: pano todo branco lê como laje de concreto
    for x, y, z in [p for p, s in o.b.items() if p[1] == 3 and s.name == PANO and p[0] > 8 and p[2] < -8]:
        o.tirar(x, y, z)                                                                     # o pano que sobrou por dentro da barra
    for x, z in ((9, -11), (14, -11), (13, -9), (10, -14)):
        if (x, z) in peixe:
            esteio(x, z)

    # ================================================================ leste: a corda de Sereveth, num toldo de duas águas
    corda = {(x, z) for x in range(13, 18) for z in range(-4, 3) if math.hypot(x, z) > 13.3}
    jangada(corda, lambda x, z: x in (14, 17), "z")
    for z in (-3, -2, 0, 1):
        o.por(14, 1, z, papel("balcao", facing="west", part="single"))
    for z, l in ((-3, "dois"), (-2, "rolo"), (0, "meada"), (1, "dois")):
        o.por(14, 2, z, papel("rolo_corda", face="floor", facing="west", look=l))
    for z in (-4, 2):
        vara(15, 1, 5, z)
    for z in range(-4, 3):
        o.por(15, 6, z, papel("tora_redonda_viga", axis="z", part="single"))
    for z, n in ((-3, 3), (-2, 2), (-1, 3), (0, 1), (1, 3)):                                 # corda de toda grossura, pendurada na trave: é o que se vê de longe
        for k in range(n):
            o.por(15, 5 - k, z, papel("corda", part="single"))
    toldo("corda", [(15, -5), (15, 3)], 2.4, lambda t, l: 5.8, lambda t, l: 7.5 + 0.7 * abs(2 * t - 1), "agua", "oldstories:kingdom_thatch", 0.5, "oldstories:kingdom_thatch")
    o.por(16, 1, -2, papel("rede_monte", facing="west", look=1))
    o.por(16, 1, 2, papel("roda", face="lying", facing="north", look=0))
    o.por(16, 1, 0, papel("banqueta", facing="west"))

    # ================================================================ oeste: o bote da curandeira, com o toldo em arco
    bote = Casco(comprimento=11, boca=4.6, pontal=1.7, x0=-24, y0=-1.0, z0=-1, tosa=1.2, lanca=0.8, popa=6.0, proa=2.2)
    p2 = bote.assentar(o, madeira(o, "bote", {"spruce_planks": 3, "oldstories:archipelago_plank": 2}), caverna=S("spruce_wood", axis="y"), passo=4,
                       piso=madeira(o, "fundo", {"spruce_planks": 1}), y_piso=0, quebra=lambda x, y, z: y > 0 and x >= -15, lastro=S("dark_oak_planks"))
    for z in (-2, 0):
        o.por(-15, 1, z, papel("balcao", facing="east", part="single"))
    o.por(-15, 2, -2, S("potted_allium"))
    o.por(-15, 2, 0, papel("cesto", face="floor", look="ervas"))
    for x, z, s in ((-17, -2, papel("barril", face="floor", facing="east")), (-18, 0, papel("cesto", face="floor", look="ervas")), (-19, -1, papel("cesto", face="floor", look="roupa"))):
        o.por(x, 1, z, s, so_vazio=True)
    toldo("curandeira", [(-20.4, -1), (-14.6, -1)], 2.4, lambda t, l: 4.6, lambda t, l: 6.0, "agua",
          lambda x, z, p, u: "oldstories:moss_roof" if (x + 30) // 2 % 2 else PANO, forro="oldstories:moss_roof")
    for z, l in ((-2, "curandeira"), (-1, "folha"), (0, "tres")):                            # as ervas de Maerwen, na vara da frente
        o.por(-16, 4, z, papel("tora_redonda_viga", axis="z", part="single"), so_vazio=True)
        o.por(-16, 3, z, papel("ervas_teto", face="ceiling", facing="east", look=l))
    for x in (-20, -16):
        for z in (-3, 1):
            esteio(x, z)
    lume(-18, next(y for y in range(3, 8) if o.cheio(-18, y + 1, -1)), -1)

    # ================================================================ norte: o que ninguém procurou, na popa do barco dos achados
    achados = {(x, z) for x in range(-5, 5) for z in (-14, -13)} | {(-1, -12), (0, -12)}
    jangada(achados, lambda x, z: x in (-5, 4), "z")
    for x in (-4, -3, 2):
        o.por(x, 1, -13, papel("mesa", facing="south", part="single"))
    o.por(-3, 2, -13, S("decorated_pot", facing="south", cracked=False, waterlogged=False))
    o.por(-5, 1, -14, papel("cesto", face="floor", look="tombado"))
    o.por(4, 1, -14, papel("barril", face="lying", facing="south"))
    o.por(1, 1, -14, papel("rede_monte", facing="south", look=0))
    o.por(-2, 1, -14, papel("banqueta", facing="south"))
    for x in (-5, 3):                                                                        # a vara de mostrar, com os objetos à altura dos olhos
        for y in range(1, 5 if x < 0 else 9):
            o.por(x, y, -13, S("spruce_fence", waterlogged=False) if x < 0 else papel("tora_redonda_pilar", part="single"))
    for x in range(-4, 3):
        o.por(x, 4, -13, S("spruce_fence", waterlogged=False, east=True, west=True))
        if x in (-4, -2, 0, 1):
            o.por(x, 3, -13, papel("achado", face="ceiling", facing="south", look={-4: 2, -2: 7, 0: 3, 1: 5}[x]))
    o.por(3, 9, -13, S("lantern", hanging=False, waterlogged=False))

    # ================================================================ sudoeste: o estrado da taverna, com o guarda-sol de vela
    cx, cz = -7, 7
    roda = {(x, z) for x in range(cx - 3, cx + 4) for z in range(cz - 3, cz + 4) if math.hypot(x - cx, z - cz) < 3.4}
    for x, z in sorted(roda):
        o.por(x, 0, z, S("stripped_spruce_log", axis="x") if math.hypot(x - cx, z - cz) > 2.7 else taboa(x, 0, z))
        o.ar(x, 1, z)
    vara(cx, 1, 6, cz)
    gomo = lambda x, z: math.degrees(math.atan2(z - cz + 0.4, x - cx - 0.4)) % 360           # oito gomos; o mastro pendeu para a água, e o vento levou um pedaço
    copa = Fatias(lambda y: (cx + 0.45 * (y - 4.5), cz - 0.35 * (y - 4.5)), lambda y: 4.1 - 1.5 * (y - 4.5), 4.5, 7.2).erguer(
        o, lambda x, y, z: "mangrove" if gomo(x, z) % 90 < 45 else PANO, oco=1.15)
    for x, y, z in copa:
        if 268 < gomo(x, z) < 318 and y < 6 and math.hypot(x - cx, z - cz) > 2.1 + 0.9 * o.acaso("rasgo", x, z):
            o.tirar(x, y, z)
    for dx in (-2, -1):                                                                      # uma mesa comprida, um barril fazendo de mesa, e pronto
        o.por(cx + dx, 1, cz - 1, papel("mesa", facing="south", part="single"))
        o.por(cx + dx, 1, cz - 2, papel("banco", facing="south", part="single"), so_vazio=True)
    o.por(cx - 2, 2, cz - 1, S("candle", candles=3, lit=True, waterlogged=False))
    o.por(cx - 1, 2, cz - 1, papel("cesto", face="floor", look="fundo"))
    o.por(cx - 1, 1, cz, papel("banqueta", facing="north"))
    o.por(cx + 2, 1, cz + 1, papel("barril", face="floor", facing="north"))
    o.por(cx + 2, 1, cz, papel("banqueta", facing="south"))
    o.por(cx + 1, 1, cz + 2, papel("banqueta", facing="east"))
    o.por(cx - 1, 1, cz + 2, papel("barril_cerveja", facing="north"), so_vazio=True)
    o.por(cx - 2, 1, cz + 2, papel("barril", face="lying", facing="east"), so_vazio=True)
    o.por(cx + 1, 4, cz, S("lantern", hanging=True, waterlogged=False), so_vazio=True)

    # ================================================================ no meio da folha: a balança de Veyra, e quem vende no chão
    def estrado(x0, z0, r, nome):
        cels = {(x, z) for x in range(x0 - 5, x0 + 6) for z in range(z0 - 5, z0 + 6) if math.hypot(x - x0, z - z0) <= r + 0.9 * (o.ruido(nome, x, z, 1.8) - 0.5)}
        for x, z in sorted(cels):
            o.por(x, 0, z, taboa(x, 0, z))
            o.ar(x, 1, z)
        return cels
    BX, BZ = 6, -4
    estrado(BX, BZ, 2.7, "balanca")
    for y in range(1, 7):
        o.por(BX, y, BZ, papel("tora_redonda_pilar", part="single"))
    for x in range(BX - 3, BX + 4):
        o.por(x, 7, BZ, papel("tora_redonda_viga", axis="x", part="single"))
    o.por(BX, 8, BZ, S("lightning_rod", facing="up", powered=False, waterlogged=False))      # o fiel
    for x, prato in ((BX - 3, 2), (BX + 3, 3)):                                              # o lado do peixe pesa mais
        for y in range(prato + 1, 7):
            o.por(x, y, BZ, S("chain", axis="y", waterlogged=False))
        for z in (BZ - 1, BZ, BZ + 1):
            o.por(x, prato, z, S("spruce_slab", type="top", waterlogged=False))
    o.por(BX - 3, 3, BZ - 1, papel("cesto", face="floor", look="peixe"))
    o.por(BX - 3, 3, BZ + 1, papel("cesto", face="floor", look="peixe"))
    o.por(BX + 3, 4, BZ - 1, S("andesite"))
    o.por(BX + 3, 4, BZ + 1, S("cobblestone_slab", type="bottom", waterlogged=False))
    for x, z, s in ((BX - 1, BZ + 2, S("mossy_cobblestone")), (BX, BZ + 2, S("cobblestone_slab", type="bottom", waterlogged=False)), (BX + 1, BZ - 2, papel("barril", face="floor", facing="south")),
                    (BX + 2, BZ - 1, papel("cesto", face="floor", look="fundo"))):
        o.por(x, 1, z, s)

    HX, HZ = 7, 6                                                                            # a horta de quem não tem barco: abóbora, feixe, pote e uma muda
    horta = estrado(HX, HZ, 2.8, "horta")
    for dx, dz, s in ((-2, -1, S("pumpkin")), (-2, 0, S("pumpkin")), (-1, -2, S("melon")), (-1, -1, papel("cesto", face="floor", look="dois")), (1, -2, S("hay_block", axis="x")),
                      (2, -1, S("hay_block", axis="z")), (2, 0, S("decorated_pot", facing="west", cracked=False, waterlogged=False)), (2, 1, S("decorated_pot", facing="west", cracked=False, waterlogged=False)),
                      (-2, 1, papel("cesto", face="floor", look="ervas")), (0, -2, S("potted_fern")), (1, 2, papel("barril", face="lying", facing="west")), (0, 1, papel("banqueta", facing="north"))):
        if (HX + dx, HZ + dz) in horta:
            o.por(HX + dx, 1, HZ + dz, s)
    o.por(HX - 2, 2, HZ, S("pumpkin"))
    o.por(HX + 2, 2, HZ - 1, S("hay_block", axis="x"))

    CXX, CZZ = -5, -8                                                                        # a carga que desce do barco do Porto, empilhada de qualquer jeito
    estrado(CXX, CZZ, 2.5, "carga")
    for dx, dz, h in ((0, 0, 3), (1, 0, 2), (0, -1, 2), (-1, 0, 1), (1, 1, 1)):
        for y in range(1, h + 1):                                                            # de baixo, caixote cheio, que aguenta o de cima; o último é barril
            o.por(CXX + dx, y, CZZ + dz, papel("barril", face="floor", facing=("north", "east", "south")[(dx + dz + y) % 3]) if y == h else
                  S("hay_block", axis="xz"[(dx + dz) % 2]) if (dx + y) % 3 == 0 else S("oldstories:archipelago_plank"))
    for dx, dz, s in ((-1, 1, S("hay_block", axis="x")), (0, 1, papel("rolo_corda", face="floor", facing="south", look="rolo")), (2, 0, papel("cesto", face="floor", look="fundo")), (1, -2, papel("rede_monte", face="floor", facing="south", look=0))):
        o.por(CXX + dx, 1, CZZ + dz, s)

    for z in range(1, 6):                                                                    # a tábua por cima do corte da folha, desde a ponta: o bico aberto lia como um caixote preto
        for x in range(0, 2 + z // 2):
            o.por(x, 0, z, taboa(x, 0, z))
            o.ar(x, 1, z)
    o.por(3, 1, 5, papel("estaca", part="single"))                                           # quem chega de bote entra pelo corte e amarra aqui
    o.por(3, 1, 4, papel("rolo_corda", face="floor", facing="west", look="dois"))

    # ================================================================ o fio de lanternas, da vara de Vaelis ao poste do entalhe, por cima da praça
    FIO, FIM = 3, 8
    for y in range(o.g(FIO, FIM) + 1, 9):
        o.por(FIO, y, FIM, S("spruce_log", axis="y") if y < 1 else papel("tora_redonda_pilar", part="single"))
    o.por(FIO, 9, FIM, S("lantern", hanging=False, waterlogged=False))
    for z in range(-12, FIM):
        if z % 4 == 1:
            o.por(FIO, 8, z, S("spruce_fence", waterlogged=False, north=True, south=True))
            lume(FIO, 7, z)
        else:
            o.por(FIO, 8, z, papel("corda_esticada", axis="z", part="single"), so_vazio=True)
    for x, z in ((-10, -8), (8, -10), (12, -1), (-15, -1), (0, -11)):                        # da folha para dentro de cada banca
        o.chegada(x, 1, z)
    o.posto("veyra_balanca", BX - 1, 1, BZ + 1, "south")
    o.nota("o mercado (a céu aberto): cinco bancas que chegam de manhã pela água; a praça é a folha, com a balança no meio")
    o.por(-3, 1, -7, papel("barril", face="floor", facing="south"))                         # o vão entre a pilha e a corda prendia o pé
    # a franja: por baixo o toldo é laje lisa, e é por baixo que se olha. O pano cai da beirada, aos pedaços, sempre acima da cabeça
    lona = {p for p, s in o.b.items() if s.name.startswith(PANO) or "moss_roof" in s.name}
    for x, y, z in sorted(lona):
        s = o.b[x, y, z]
        fora = next((d for d, (i, j) in {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}.items()
                     if not any((x + i, y + k, z + j) in lona for k in (-1, 0, 1))), None)
        plano = s.get("half", "bottom") == "bottom" and s.get("type", "bottom") != "top"
        if fora and plano and y >= 4 and not o.cheio(x, y - 1, z) and not o.cheio(x, y - 2, z) and o.ruido("franja", x, z, 1.6) > 0.38:
            o.por(x, y - 1, z, papel("pano", face="ceiling", facing=fora, look=0))
    rejunte(o)
    for x, z in ((-11, -9), (-10, -9), (-10, -8)):                                            # a prancha: do barco do Porto se pisa direto na folha
        o.por(x, 0, z, S("spruce_planks"))
    return o
