"""A rede da corrente: onde o jogador acorda. A primeira coisa que o servidor mostra.

Ficha: o rio desce da Fenda e traz gente sem memória. A curandeira fechou a parte rasa com um curral de estacas, desses de peixe, e esticou uma rede no fundo dele: o
que a corrente empurra para dentro não sai mais. O que vinha no bolso ela pendura na corda da frente, para que a pessoa veja ao abrir os olhos. Há um nó vazio.

Quem acorda está deitado na rede e olha para o norte, atravessando o rio. Em ordem: a corda com os pertences, com o nó vazio bem na frente; por baixo e por cima dela,
a quarenta blocos, o berço das folhas, com o arco no meio e as quedas à direita; na água, as folhas que ele soltou. O sol da manhã vem da direita. A saída é o tablado,
atrás, e dele a trilha da margem.

Coordenadas: x leste (rio abaixo), z sul (a margem), y=0 o nível do rio (62).
"""

from __future__ import annotations

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "acorda": dict(olho=[0.5, 2.9, 0.8], alvo=[3.3, 7.5, -19], fov=76),
    "chega": dict(olho=[-8, "+1.7", 12], alvo=[0, 2, -2], fov=72),
    "rio": dict(olho=[10, 5, -17], alvo=[0, 2, 1], fov=70),
    "alto": dict(olho=[-14, 16, 14], alvo=[0, 1, -2], fov=64),
}


def construir() -> Obra:
    o = Obra("rede_da_corrente")
    L = no_lugar(o, piso=62)
    L.vestir(o, -34, 24, -32, 16)
    funda = lambda x, z: (x, z) in o.agua_real

    def estaca(x, z, alto, pau="estaca"):
        g = o.g(x, z)
        for y in range(g + 1, alto + 1):
            o.por(x, y, z, papel(pau, part="single", waterlogged=y <= 0 and funda(x, z)))

    # o curral: dois braços de estaca abertos rio acima (oeste), que se fecham na rede, com galhada trançada na linha da água. O de fora entra no rio, o de dentro encosta na margem
    def braco(pontos, chave):
        cel = nt.linha_de_celulas(pontos)
        for n, (x, z) in enumerate(cel):
            if not funda(x, z):
                continue
            if n % 3 == 0:
                estaca(x, z, 1 + int(2.6 * o.acaso(chave, n)))
            else:
                g = o.g(x, z)
                for y in range(g + 1, 1):
                    o.por(x, y, z, S("mangrove_roots", waterlogged=True))
                if o.acaso(chave, "alto", n) < 0.45:
                    o.por(x, 1, z, S("mangrove_roots", waterlogged=False))
    braco([(-3, -4), (-8, -6), (-14, -10), (-19, -11)], "fora")
    braco([(-4, 3), (-8, 4), (-13, 4)], "dentro")

    # a rede em que se acorda: cinco por quatro, presa em quatro varas, com o meio afundado
    X0, X1, Z0, Z1 = -2, 2, -2, 1
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            lados = [f for f, c in (("north", z == Z0), ("east", x == X1), ("south", z == Z1), ("west", x == X0)) if c]
            if len(lados) == 2:
                look, f = 0, {("north", "west"): "north", ("north", "east"): "east", ("east", "south"): "south", ("south", "west"): "west"}[tuple(lados)]
            elif lados:
                look, f = 4 if (x, z) == (X0, -1) else 1, lados[0]
            else:
                look, f = {(0, 0): 5, (-1, -1): 3}.get((x, z), 2), "north"
            o.por(x, 1, z, papel("rede_estendida", face="floor", facing=f, look=look))
    for x, z, alto in ((X0 - 1, Z0 - 1, 3), (X1 + 1, Z0 - 1, 2), (X1 + 1, Z1 + 1, 3), (X0 - 1, Z1 + 1, 2)):
        estaca(x, z, alto, "vara")

    # a corda dos pertences: atravessada na frente de quem acorda, alta o bastante para as quedas aparecerem por baixo, com as coisas dos lados e o meio livre, e larga o bastante para os paus não taparem a pedra do outro lado
    CZ, CX0, CX1, CY = -11, -9, 12, 8
    no = lambda x: S("spruce_fence", waterlogged=False, east=x != CX1, west=x != CX0)
    for x in (CX0, CX1):                                                                     # o poste acaba na amarra: a corda dá a volta no pau
        estaca(x, CZ, CY - 1)
        o.por(x, CY, CZ, no(x))
    for x in range(CX0 + 1, CX1):
        o.por(x, CY, CZ, papel("corda_esticada", axis="x", part="single"))
    for x, fio, s in ((-5, 3, papel("achado", face="ceiling", facing="south", look=3)), (-3, 1, papel("achado", face="ceiling", facing="south", look=0)),
                      (-1, 4, papel("achado", face="ceiling", facing="east", look=1)),
                      (3, 2, None),                                                          # o nó vazio, na frente dos olhos
                      (7, 3, papel("achado", face="ceiling", facing="south", look=2)), (9, 1, papel("achado", face="ceiling", facing="west", look=5))):
        o.por(x, CY, CZ, no(x))
        for k in range(1, fio + 1):
            o.por(x, CY - k, CZ, papel("corda", part="single"))
        if s is not None:
            o.por(x, CY - 1 - fio, CZ, s)
    for x, look in ((CX0 + 2, 1), (CX1 - 1, 0)):                                             # as duas luzes dela, nas pontas: quem acorda de noite vê a corda primeiro
        o.por(x, CY, CZ, no(x))
        o.por(x, CY - 1, CZ, papel("lanterna_junco", face="ceiling", facing="south", look=look))

    # o rio entre a rede e o berço: a alga que acende, em manchas, e as folhas que ele soltou, cada uma com a sua flor
    for x in range(-14, 21):
        for z in range(-31, -3):
            if funda(x, z) and o.g(x, z) <= -3 and o.ruido("acesa", x, z, 3.4) > 0.66 and o.acaso("acesa", x, z) < 0.5 and (x, 0, z) not in o.b:
                alto = 1 + int(o.acaso("haste", x, z) * min(3, -1 - o.g(x, z)))
                for k in range(alto):
                    o.por(x, o.g(x, z) + 1 + k, z, papel("alga", part="single" if alto == 1 else "base" if k == 0 else "top" if k == alto - 1 else "middle", waterlogged=True))
    for x, z, r, c, flor in ((9, -18, 5, 300, True), (-10, -21, 4, 40, True), (3, -28, 3, 170, False), (-5, -15, 2, 110, False)):
        nt.folha_na_agua(o, x, z, r, c, 0, flor)
    for x, z in nt.faixa([(-9, -17), (-2, -21), (6, -20), (14, -13)], 3.2, o, "flores"):
        if funda(x, z) and (x, 1, z) not in o.b and (x, 0, z) not in o.b and o.acaso("solta", x, z) < 0.07:
            o.por(x, 1, z, papel("nenufar_flor", face="floor", facing="north", look=int(o.acaso("flor", x, z) * 3)))

    # o tablado: onde ela ajoelha para puxar a pessoa, e a passarela até a terra
    tab = [(x, z) for x in range(-3, 4) for z in range(3, 7) if (x, z) not in ((-3, 3), (3, 6), (-3, 6), (3, 3))]
    passa = [(x, z) for x, z in nt.faixa([(-1, 6), (-2, 8), (-4, 10)], 2.2, o, "passarela") if z > 6 and o.g(x, z) < 1]
    for x, z in tab + passa:
        o.por(x, 1, z, S("spruce_planks") if o.ruido("tabua", x * 0.5, z, 1.6) < 0.62 else S("oldstories:archipelago_plank"))
        for y in (2, 3, 4):
            if not o.cheio(x, y, z) or y <= o.g(x, z) + 3:
                o.ar(x, y, z)
        o.chao[x, z] = max(1, o.g(x, z))
    for x, z in ((-2, 3), (2, 3), (3, 5), (-2, 6), (2, 6)):
        for y in range(0, L.chao(x, z), -1):
            o.por(x, y, z, papel("estaca", part="single", waterlogged=funda(x, z)))
    # o que ela deixa pronto: a manta, a roupa seca, as ervas, a luz que fica acesa a noite toda
    for x, z, s in ((2, 4, papel("enxerga", face="floor", facing="south", look=1)),
                    (-2, 5, papel("cesto", face="floor", look="roupa")), (-1, 5, papel("cesto", face="floor", look="ervas")), (2, 6, papel("rolo_corda", face="floor", facing="west", look="dois")),
                    (-2, 4, papel("candeia", face="floor", facing="east", look=0))):
        o.por(x, 2, z, s)

    # da passarela para a trilha da curandeira, pela margem
    trilha = nt.faixa([(-4, 10), (-9, 8), (-15, 5), (-20, 6), (-25, 9)], 2.6, o, "sobe")
    nt.chao(o, [c for c in trilha if c not in o.agua_real and not o.cheio(c[0], o.g(*c) + 1, c[1])], [("packed_mud", 4), ("coarse_dirt", 3), ("moss_block", 2)], "sobe", 3.0)
    nt.meio_degrau(o, trilha)
    for x, z, s in ((-7, 11, papel("marco", face="floor", facing="north", look=0)), (-17, 8, papel("marco", face="floor", facing="north", look=1))):
        if not funda(x, z):
            nt.planta(o, x, z, s) or o.por(x, o.g(x, z) + 1, z, s)

    # o salgueiro novo da margem, debruçado atrás de quem acorda: o quadro da frente fica livre
    px, pz = nt.seco(o, -12, 9)
    nt.arvore_torta(o, (px, o.g(px, pz) + 0.6, pz), [(px + 5, o.g(px, pz) + 10, pz - 4, 4.4), (px - 3, o.g(px, pz) + 9, pz - 3, 3.4), (px + 2, o.g(px, pz) + 8, pz + 2, 3.0)],
                    [("oak_leaves", 5), ("azalea_leaves", 2), ("flowering_azalea_leaves", 0.8)], grosso=1.3, chave="salgueiro c", pende=0.1)
    nt.cortina(o, 0.34, chave="fios", acima=4)

    # junco no curral e flor na água parada
    for x, z in nt.faixa([(-16, 1), (-8, 1), (-5, -2)], 4.0, o, "junco"):
        if funda(x, z) and not o.cheio(x, 1, z) and (x, 0, z) not in o.b and (x, 1, z) not in o.b:
            k = o.acaso("junco", x, z)
            if k < 0.2:
                for y in range(o.g(x, z) + 1, 3):
                    o.por(x, y, z, papel("junco", part="single", waterlogged=y <= 0))
            elif k < 0.3:
                o.por(x, 1, z, papel("nenufar_flor", face="floor", facing="north", look=int(o.acaso("flor", x, z) * 3)))
    for x, z in ((X0, Z0), (X1, Z0), (X0, Z1), (X1, Z1)):
        o.aceitar(f"atravessa:{x},1,{z}", "a quina da rede dá a volta na vara: é ali que ela se prende")
    o.posto("curandeira", 0, 2, 4, "north")
    o.nota("a rede da corrente (a céu aberto): acorda-se aqui; Maerwen passa de manhã")
    rejunte(o)
    return o
