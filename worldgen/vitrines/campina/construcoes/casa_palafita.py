"""Casa do pescador sobre a água (E2, construção 4): a construção conversa com o rio.

Ficha: o pescador salga e seca o peixe do rio e vende a rede e o anzol a quem passa. A casa fica no remanso, onde o
rio alarga numa lagoa, sobre estacas: o peixe chega de barco direto ao convés. Assinatura: a torre-farol de
vidro com o braço do guincho da rede para fora, e a lanterna de sinal no alto, que se vê do rio à noite.

Silhueta (de cima): um convés irregular dentro da água, com o corpo da casa (duas águas de cobre oxidado) e uma
torre quadrada encostada na ponta leste (pirâmide de cobre, lanterna no cume). Um molhe fino sai do convés para
a margem sul; a oeste um barco amarrado; no canto sudoeste a secagem de peixe, dois esteios de tora redonda.

Material: paredes de tábua de mangue (avermelhada) e abeto em mistura, esteios e vigas de tora redonda sob o
convés (lugar aberto: a tora redonda deixa um pouco do bloco aparecer por dentro), cobre oxidado nos telhados.

Encaixe: o terreno de teste é um remanso com o leito de 1 a 3 blocos de fundo e margem de areia; as estacas
descem até o leito onde ele estiver.

Coordenadas locais: x leste, y para cima, z sul; y=0 é o piso do convés (a margem fica em y=-1, a água em y=-2);
a porta olha para o sul (rotação 0), para o molhe.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.modulos import janela, parede_caixa, piso, porta, tora, viga
from mesa.obra.telhado import Telhado

# convés (retângulo; as bordas são recortadas por ruído)
DX0, DX1, DZ0, DZ1 = 8, 24, 9, 18
# casa: x 11..19, z 10..15; sala y1..3
HX0, HX1, HZ0, HZ1 = 11, 19, 10, 15
# torre: x 20..23, z 10..13; andar de baixo y1..4, piso y5, sala de vidro y6..7
TX0, TX1, TZ0, TZ1 = 20, 23, 10, 13
COBRE = "oxidized_cut_copper"
NIVEL = -2                                                      # a superfície da água (o último bloco de água)


def zc(x):
    return 14 + 2.5 * math.sin(x / 8)


def terreno(o: Obra):
    """Um remanso: o rio (de oeste a leste) alarga numa lagoa; margem plana em y=-1, leito de 1 a 3 de fundo."""
    def dentro(x, z):
        rv = 4.6 + (o.ruido("rio", x, z, 6) - 0.5) * 1.4
        dr = rv - abs(z - zc(x))
        e = ((x - 16) / 10.5) ** 2 + ((z - 14) / 7.8) ** 2
        e_lim = 1 + (o.ruido("lagoa", x, z, 3.5) - 0.5) * 0.4
        dp = (e_lim - e) * 7
        return max(dr, dp)                                      # > 0: água; o valor é a distância da margem

    def agua_em(x, z):
        return dentro(x, z) > 0

    def altura(x, z):
        d = dentro(x, z)
        if d > 0:
            return -3 - min(2, int(d * 0.7))
        if (x, z) not in ((15, 22), (16, 22)) and any(agua_em(x + dx, z + dz)
                                                       for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            return -2                                           # a faixa de areia: a água bate nela no mesmo nível
        n = o.ruido("margem", x, z, 9)
        return -1 + (1 if (n > 0.8 and abs(x - 15.5) > 5 and z < 3) else 0)
    from mesa.obra.encaixe import terreno_de_teste
    terreno_de_teste(o, altura, -4, 34, -6, 32)
    agua = {(x, z) for (x, z), g in o.chao.items() if g < -2}
    if getattr(o, "agua_real", None):                           # no mapa (E4): a água é a do rio
        agua = set(o.agua_real)
    o.agua = agua
    o.nivel_agua = NIVEL
    for (x, z) in list(o.chao):
        g = o.chao[(x, z)]
        if (x, z) in agua:
            n = o.ruido("leito", x, z, 3)
            o.terreno[(x, g, z)] = S("sand") if n < 0.6 else S("gravel")
            for y in range(g + 1, NIVEL + 1):
                o.terreno[(x, y, z)] = S("water", level=0)
        else:
            perto = any((x + dx, z + dz) in agua for dx in range(-2, 3) for dz in range(-2, 3))
            if g == -2:
                o.terreno[(x, g, z)] = S("sand") if o.ruido("faixa", x, z, 2.0) < 0.85 else S("gravel")
            elif perto:
                n = o.ruido("areia", x, z, 2.2)
                o.terreno[(x, g, z)] = S("sand") if n < 0.62 else S("coarse_dirt") if n < 0.8 else S("gravel")


# ---------------------------------------------------------------- peças de tora redonda (lugar aberto)
def tr_pilar(o: Obra, x, z, y0, y1):
    for y in range(y0, y1 + 1):
        o.por(x, y, z, papel("tora_redonda_pilar", part="single"))


def tr_viga(o: Obra, eixo, a0, a1, y, fixo):
    for a in range(min(a0, a1), max(a0, a1) + 1):
        x, z = (a, fixo) if eixo == "x" else (fixo, a)
        o.por(x, y, z, papel("tora_redonda_viga", axis=eixo, part="single"))


def troca_telha(o: Obra):
    """O cobre do telhado envelhece em manchas: oxidado (verde), patinado, exposto (ferrugem), e remendos de
    tábua escura onde uma telha foi trocada. Tudo por ruído contínuo, não confete."""
    base = "oxidized_cut_copper"

    def troca(x, y, z, s):
        n = s.name[10:]
        if not n.startswith(base):
            return s
        suf = n[len(base):]
        r = o.ruido("cobre", x, z, 3.4) * 0.8 + o.ruido("cobre2", x, z, 1.6) * 0.2
        rem = o.ruido("remendo", x, z, 2.2)
        if rem > 0.86:
            fam = "dark_oak" if o.acaso("rem", x, z) < 0.6 else "spruce"
            nome = (fam + "_planks") if suf == "" else fam + suf
        elif r < 0.38:
            nome = "exposed_cut_copper" + suf
        elif r < 0.64:
            nome = "weathered_cut_copper" + suf
        else:
            return s
        return S(nome, **(dict(s.props) if suf else {}))
    return troca


def construir() -> Obra:
    o = Obra("casa_palafita")
    o.pisos = [1]
    o.frente = "sul"
    terreno(o)
    agua = o.agua
    o.comodo("sala", HX0 + 1, 1, HZ0 + 1, HX1 - 1, 3, HZ1 - 1)
    o.comodo("torre_a", TX0 + 1, 1, TZ0 + 1, TX1 - 1, 4, TZ1 - 1)
    o.comodo("torre_b", TX0 + 1, 6, TZ0 + 1, TX1 - 1, 7, TZ1 - 1)

    tabua = S("spruce_planks")
    parede = mistura(o, {S("mangrove_planks"): 5, S("spruce_planks"): 3, S("dark_oak_planks"): 1}, "parede")
    conves = mistura(o, {S("spruce_planks"): 4, S("oak_planks"): 3, S("dark_oak_planks"): 2, S("mangrove_planks"): 1},
                     "conves")

    # ================================================================ o convés, recortado, e as estacas
    def no_conves(x, z):
        if not (DX0 <= x <= DX1 and DZ0 <= z <= DZ1):
            return False
        borda = x in (DX0, DX1) or z in (DZ0, DZ1)
        if borda and abs(x - 15.5) > 3 and o.ruido("recorte", x, z, 2.0) > 0.78:
            return False
        return True
    conves_c = {(x, z) for x in range(DX0, DX1 + 1) for z in range(DZ0, DZ1 + 1) if no_conves(x, z)}
    molhe = {(x, z) for x in (15, 16) for z in range(DZ1 + 1, 22)}
    todos = conves_c | molhe
    for x, z in todos:
        o.por(x, 0, z, conves(x, 0, z))
    for x, z in todos:                                           # esteios de tora redonda, até o leito
        if (x % 3 == 0 and z % 3 == 0) or (x, z) in ((15, 21), (16, 21)):
            if (x, z) in agua:
                for y in range(o.g(x, z) + 1, NIVEL + 1):
                    o.por(x, y, z, papel("tora_redonda_pilar", part="single"))
    for z in (9, 12, 15, 18):                                    # travessas sob o convés
        xs = [x for x in range(DX0, DX1 + 1) if (x, z) in conves_c]
        if xs:
            tr_viga(o, "x", min(xs), max(xs), NIVEL + 1, z)
    for x in (9, 12, 15, 18, 21, 24):
        zs = [z for z in range(DZ0, DZ1 + 1) if (x, z) in conves_c]
        if zs:
            tr_viga(o, "z", min(zs), max(zs), NIVEL + 1, x)
    tr_viga(o, "x", 15, 16, NIVEL + 1, 21)                       # o molhe se apoia em dois pares de esteios
    tr_viga(o, "z", 19, 21, NIVEL + 1, 15)
    tr_viga(o, "z", 19, 21, NIVEL + 1, 16)
    for x in (15, 16):                                           # a escadinha da margem para o molhe
        o.por(x, 0, 22, S("spruce_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))

    # ================================================================ casa
    parede_caixa(o, HX0, HX1, HZ0, HZ1, 1, 3, parede, cantos=tora("y"))
    for x in (14, 16):                                           # esteios de tora no meio das paredes compridas
        for z in (HZ0, HZ1):
            if (x, z) != (15, HZ1):
                for y in range(1, 4):
                    o.por(x, y, z, tora("y"))
    o.esvaziar(HX0 + 1, 1, HZ0 + 1, HX1 - 1, 3, HZ1 - 1)
    piso(o, HX0 + 1, HX1 - 1, HZ0 + 1, HZ1 - 1, 4, tabua)           # o forro da sala: as lanternas pendem dele

    # ================================================================ torre-farol
    parede_caixa(o, TX0, TX1, TZ0, TZ1, 1, 4, parede, cantos=tora("y"))
    viga(o, "x", TX0, TX1, 5, TZ0)
    viga(o, "x", TX0, TX1, 5, TZ1)
    viga(o, "z", TZ0 + 1, TZ1 - 1, 5, TX0)
    viga(o, "z", TZ0 + 1, TZ1 - 1, 5, TX1)
    piso(o, TX0 + 1, TX1 - 1, TZ0 + 1, TZ1 - 1, 5, tabua)
    parede_caixa(o, TX0, TX1, TZ0, TZ1, 6, 7, S("glass_pane"), cantos=tora("y"))
    o.esvaziar(TX0 + 1, 1, TZ0 + 1, TX1 - 1, 4, TZ1 - 1)
    o.esvaziar(TX0 + 1, 6, TZ0 + 1, TX1 - 1, 7, TZ1 - 1)
    for y in (6, 7):                                             # atrás da escada de mão a parede é cheia
        o.por(TX1 - 1, y, TZ1, parede(TX1 - 1, y, TZ1))

    # ================================================================ telhados
    troca = troca_telha(o)
    tel = Telhado()
    tel.volume("casa", HX0 - 1, HX1 + 1, HZ0 - 1, HZ1 + 1, 3, eixo="x", perfil=[2, 2, 3], telha=COBRE,
               forro=tabua, pontas=True)
    tel.excluir({(x, z) for x in range(TX0, TX1 + 1) for z in range(TZ0 - 1, TZ1 + 2)})
    tel.assentar(o, contorno="deepslate_brick", onde=("empena",), troca=troca)
    for x in (HX0, HX1):
        tel.empena(o, "x", x, HZ0, HZ1, 4, parede)
    cone = Telhado()
    cone.volume("torre", TX0 - 1, TX1 + 1, TZ0 - 1, TZ1 + 1, 7, forma="piramide", perfil=[2, 3, 3], telha=COBRE,
                forro=tabua)
    cone.assentar(o, troca=troca)
    top = cone.topo((TX0 + TX1) // 2, (TZ0 + TZ1) // 2)
    if top is not None:                                          # a lanterna de sinal no cume
        cx = (TX0 + TX1) // 2
        cz = (TZ0 + TZ1) // 2
        o.por(cx, top, cz, S("oxidized_copper"))
        o.por(cx, top + 1, cz, S("lantern", hanging=False, waterlogged=False))

    # ================================================================ aberturas
    porta(o, 15, 1, HZ1, "south")
    porta(o, 21, 1, TZ1, "south")
    janela(o, 13, 2, HZ1, "south", peitoril=False)               # sem peitoril: é por ali que se passa para a secagem
    janela(o, 17, 2, HZ1, "south")
    for x in (13, 15, 17):
        janela(o, x, 2, HZ0, "north")
    janela(o, HX0, 2, 12, "west", persianas=False, peitoril=False)                # sem peitoril: o beiral oeste é passagem do convés
    janela(o, HX0, 2, 13, "west", persianas=False, peitoril=False)

    # ================================================================ sala por dentro
    with o.em("sala"):
        o.por(12, 1, 11, S("red_bed", facing="south", part="head", occupied=False))
        o.por(12, 1, 12, S("red_bed", facing="south", part="foot", occupied=False))
        o.por(12, 1, 14, S("chest", facing="east", type="single", waterlogged=False))
        for x in (15, 16):
            o.por(x, 1, 12, papel("mesa", facing="south", part="single"))
            o.por(x, 1, 13, papel("banco", facing="north", part="single"))
            o.por(x, 1, 11, papel("banco", facing="south", part="single"))
        o.por(18, 1, 11, S("smoker", facing="south", lit=True))
        o.por(18, 1, 12, S("water_cauldron", level=3))
        o.por(18, 1, 13, papel("barril", face="floor", facing="west"))
        o.por(18, 1, 14, papel("barril", face="floor", facing="west"))
        for x in (13, 14):
            o.por(x, 1, 11, papel("barril", face="lying", facing="south"))
        for x in (13, 14):
            o.por(x, 2, 11, papel("prateleira", facing="south", part="single"))
        o.por(14, 3, 12, S("lantern", hanging=True, waterlogged=False))
        o.por(17, 3, 13, S("lantern", hanging=True, waterlogged=False))
    with o.em("torre_a"):
        for y in range(1, 5):
            o.por(TX1 - 1, y, TZ1 - 1, S("ladder", facing="north", waterlogged=False))
        o.por(TX0 + 1, 1, TZ0 + 1, papel("barril", face="floor", facing="south"))
        o.por(TX0 + 1, 4, TZ0 + 1, S("lantern", hanging=True, waterlogged=False))
        o.por(TX0 + 2, 1, TZ0 + 1, S("chest", facing="south", type="single", waterlogged=False))
    o.por(TX1 - 1, 5, TZ1 - 1, S("ladder", facing="north", waterlogged=False))
    with o.em("torre_b"):
        o.por(TX1 - 1, 6, TZ1 - 1, S("ladder", facing="north", waterlogged=False))
        o.por(TX0 + 1, 7, TZ0 + 1, S("lantern", hanging=True, waterlogged=False))
        o.por(TX0 + 1, 6, TZ0 + 1, papel("mesa", facing="south", part="single"))

    # o guincho da rede: braço de tora redonda que sai do farol sobre a água, com corrente e rede
    tr_viga(o, "z", TZ0 - 4, TZ0 - 1, 5, 22)                      # sai da viga de tora do piso (y5), não do vidro
    o.por(22, 4, TZ0 - 4, S("chain", axis="y", waterlogged=False))
    o.por(22, 3, TZ0 - 4, S("chain", axis="y", waterlogged=False))
    o.por(22, 2, TZ0 - 4, S("cobweb"))

    # ================================================================ o convés: secagem, barris, amarração, guarda
    for x in (9, 13):                                            # a secagem: dois esteios e uma vara com peixe
        tr_pilar(o, x, 17, 1, 3)                                 # a vara fica alta: dá para passar por baixo
    tr_viga(o, "x", 9, 13, 4, 17)
    for x in (10, 11, 12):
        o.por(x, 3, 17, S("dried_kelp_block"))
    for x, z in ((22, 16), (23, 16)):
        o.por(x, 1, z, papel("barril", face="floor", facing="south"))
    o.por(22, 1, 17, S("water_cauldron", level=3))
    o.por(20, 1, 15, S("hay_block", axis="x"))
    o.por(9, 1, 11, papel("barril", face="lying", facing="east"))
    o.por(9, 1, 12, papel("barril", face="lying", facing="east"))
    # esteios de amarração de tora cheia, com lanterna em cima, nos cantos que existirem
    cantos = []
    for (cx, cz) in ((DX0, DZ0), (DX1, DZ0), (DX0, DZ1), (DX1, DZ1)):
        c = min(conves_c, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cz) ** 2)
        cantos.append(c)
        for y in (1, 2):
            o.por(c[0], y, c[1], tora("y"))
        o.por(c[0], 3, c[1], S("lantern", hanging=False, waterlogged=False))
    # guarda de cerca com vãos (o molhe, o barco, o cais, o acaso)
    for x, z in sorted(conves_c):
        borda = any((x + dx, z + dz) not in conves_c for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if not borda or (x, z) in cantos:
            continue
        if z == DZ1 and x in (14, 15, 16, 17):
            continue
        if z == 17 and 9 <= x <= 13:
            continue                                              # a secagem fica aberta por baixo
        if x == DX0 and z in (14, 15, 16):
            continue
        if (x, z) in ((TX0, TZ1), (TX1, TZ1)) or (TX0 <= x <= TX1 and z <= TZ1 and z >= TZ0):
            continue                                              # a torre faz a sua própria borda
        if HX0 <= x <= HX1 and HZ0 - 1 <= z <= HZ1 + 1 and not (z == HZ0 - 1 or z == HZ1 + 1):
            continue
        if o.ruido("guarda", x, z, 2.5) < 0.7 and o.get(x, 1, z) is None:
            o.por(x, 1, z, S("spruce_fence", waterlogged=False))
    # ================================================================ o barco, amarrado a oeste
    casco = [(x, z) for x in range(3, 8) for z in range(14, 17) if (x, z) not in ((3, 14), (3, 16))]
    if all((x, z) in agua for x, z in casco):
        for x, z in casco:
            o.por(x, NIVEL, z, S("spruce_planks"))
            if (x, z) not in ((4, 15), (5, 15), (6, 15)):
                o.por(x, -1, z, S("spruce_slab", type="bottom", waterlogged=False))
        o.por(5, -1, 15, S("spruce_slab", type="top", waterlogged=False))
        o.aceitar("solto:3,-2,15", "o barco boia na água, amarrado ao convés: não toca o leito")
    # ================================================================ plantas de beira e vitórias-régias
    for x, z in sorted(o.chao):
        g = o.chao[(x, z)]
        if (x, z) in agua:
            if g >= -4 and o.acaso("lirio", x, z) < 0.07 and o.get(x, -1, z) is None and \
                    not any(abs(x - px) <= 1 and abs(z - pz) <= 1 for px, pz in conves_c | molhe):
                o.por(x, -1, z, S("lily_pad"))
                o.aceitar(f"solto:{x},-1,{z}", "vitória-régia: boia na água, a água segura")
        elif g == -2 and (x, z) not in conves_c | molhe and o.get(x, -1, z) is None:
            # cana: areia com água do lado, no mesmo nível (é o que o jogo exige; na diagonal ela solta)
            ao_lado = any((x + dx, z + dz) in agua for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if ao_lado and o.acaso("cana", x, z) < 0.4 and o.terreno[(x, g, z)].name.endswith("sand"):
                for y in range(-1, -1 + int(2 + o.acaso("alt", x, z) * 2)):
                    o.por(x, y, z, S("sugar_cane", age=0))
    # o convés e o molhe são o chão de quem anda (o leito fica embaixo, na água): o inspetor lê o chão daqui
    for x, z in conves_c | molhe:
        o.chao[(x, z)] = -1
    # ================================================================ desgaste
    dg.rachaduras(o, 0.05)
    dg.hera(o, "north", HX0, HX1, 0, 3, HZ0, densidade=0.25, sobe=2)
    o.aceitar("cabeca:torre_b:22,6,12", "topo da escada de mão: o jogador sai de lado para o piso, pé-direito da sala é 2")
    o.aceitar("solto:5,-1,15", "banco do barco: o barco boia na água, amarrado ao convés")
    return o
