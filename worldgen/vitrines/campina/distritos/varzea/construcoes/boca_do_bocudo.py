"""A boca do Bocudo: a margem norte comida pelo rio, em arcos de tamanhos diferentes.

Ficha: cinco pilares de pedra que sobraram do barranco, e entre eles os vãos que a água abriu. O maior entra no escuro e tem um poço: é onde o peixe velho dorme. No
fundo está o que ele arrancou de quem tentou, e da boca do arco pendem três linhas partidas. Kaelor jura que o Bocudo rasgou a rede dele; não há um pedaço de rede ali.

Coordenadas: x leste, z sul (o rio), y=0 o nível da água (62). A terra de trás fica 7 ou 8 acima.
"""

from __future__ import annotations

from mesa.obra import cascata, formacao, natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "rio": dict(olho=[14, 9, 52], alvo=[-4, 11, 0], fov=78),
    "acorda": dict(olho=[42, 4, 48], alvo=[2, 10, 0], fov=70),
    "boca": dict(olho=[-6, 2.6, 27], alvo=[-12, 7, -2], fov=80),
    "alto": dict(olho=[-40, 44, 52], alvo=[0, 6, -2], fov=58),
}


def construir() -> Obra:
    o = Obra("boca_do_bocudo")
    L = no_lugar(o, piso=62)
    L.vestir(o, -50, 46, -28, 30)

    m = formacao.Massa(o, (-46, 42), (-9, 36), (-20, 20))
    # o barranco, recuado e comido por baixo: nenhuma altura igual à do lado
    m.mesa([(-45, -16), (-30, -17), (-23, -16), (-23, -4), (-32, -2), (-44, -6)], -7, 9, 0.04, barriga=-1.5)
    m.mesa([(-25, -18), (-6, -18), (-2, -13), (-3, -2), (-14, -1), (-25, -4)], -7, 13, 0.03, barriga=-2.0)
    m.mesa([(-4, -15), (14, -16), (17, 0), (9, 4), (2, 2), (-4, -4)], -7, 9, 0.04, barriga=-1.2)
    m.mesa([(12, -18), (34, -18), (39, -8), (31, 0), (18, 1), (12, -4)], -7, 15, 0.05, barriga=-2.2)
    # os pilares, dentro d'água: dois altos, um partido, dois baixos; cada um pende para um lado
    m.monte((-38, 1), [(-8, 7.0), (0, 4.6), (7, 3.2), (13, 3.0), (16, 1.8)], torto=(2, 2), achata=1.1)
    m.monte((-22, 7), [(-8, 7.5), (0, 5.2), (9, 3.9), (17, 4.4), (24, 4.2), (28, 2.2)], torto=(3, 2), achata=0.9)
    m.monte((-1, 8), [(-8, 6.5), (0, 4.4), (8, 3.2), (15, 3.4), (18, 1.6)], torto=(-2, 1), achata=1.1)
    m.monte((15, 5), [(-8, 5.5), (0, 3.6), (7, 2.7), (11, 2.0)], torto=(1, 1))
    m.monte((29, 5), [(-8, 7.0), (0, 4.8), (9, 3.5), (16, 3.8), (21, 3.2), (24, 1.6)], torto=(-4, 2), achata=0.85)        # a leste dele começa o berço das folhas
    m.arco((-38, 7, 2), (-21, 13, 8), 4.5, 2.1, 1.3, pe=1.5, curva=0.5)
    m.arco((-20, 13, 8), (-2, 11, 9), 6.5, 2.6, 1.3, pe=1.6, curva=0.55)
    m.arco((15, 6, 6), (27, 13, 7), 6.0, 2.3, 1.2, pe=1.6, curva=0.6)
    # os que voltam para o barranco: por eles se vai a pé até os pilares
    m.arco((-20, 16, 8), (-17, 12, -9), 3.5, 2.5, 1.2, pe=1.5, curva=0.5)
    m.arco((27, 16, 6), (28, 14, -8), 3.0, 2.4, 1.2, pe=1.5, curva=0.5)
    # o arco que já caiu: o coto no pilar e as pedras na água
    m.tubo([(-1, 12, 8), (4, 14.5, 8), (7, 14, 7)], [2.8, 2.0, 1.1])
    m.monte((7, 12), [(-8, 4.5), (0, 3.0), (3, 1.8)], torto=(1, 0), achata=0.8)
    m.monte((11, 15), [(-8, 3.5), (0, 2.0), (1, 1.4)])
    # as tocas no barranco: a do meio é funda, as outras duas são só sombra
    m.fura([(-30, 1, 2), (-30, 2, -7)], [3.8, 2.2], alto=1.15)
    m.fura([(-11, 2, 3), (-12, 2, -5), (-10, 1, -11)], [5.8, 4.8, 2.6], alto=1.2)
    m.fura([(23, 2, 4), (24, 3, -5), (25, 3, -10)], [4.8, 3.8, 2.2], alto=1.35)
    m.fura([(-10, -4, 14), (-11, -4, 0), (-11, -4, -9)], [4.6, 5.0, 3.8], alto=0.8)            # o poço do Bocudo
    m.camadas(2.3, (2, 4), 0.05).aspero(1.7, 10.0)

    pele = formacao.pele_de(o, "pedra_da_cheia")

    def topo(x, y, z):
        n = o.ruido("topo", x, z, 5.0)
        if y < 2 or n < 0.24:
            return None
        return S("moss_block") if n > 0.62 or o.acaso("t", x, z) < 0.12 else S("grass_block", snowy=False)
    m.assentar(pele, topo, agua=0)
    m.chao_de_cima()

    # a água que passa por cima: um tanque no alto do vão da direita, e dois fios que caem na frente da sombra
    Y = 14
    firme = {c for c in cascata.mancha(o, 22, -10, 7.5, 5.0, "tanque", 0.5)
             if not o.cheio(c[0], Y + 3, c[1]) and all(any(o.cheio(c[0] + i, Y - k, c[1] + j) for k in (1, 3)) for i in (-1, 0, 1) for j in (-1, 0, 1))}
    fundo = lambda x, y, z: S("gravel" if o.ruido("lodo", x, z, 3.0) > 0.4 else "mossy_cobblestone")
    baia = getattr(o, "agua_real", set())
    if len(firme) > 12:
        b = cascata.bacia(o, firme, Y, pele, fundo, 2, 8)
        cascata.verter(o, [b], 2, (2, 3), minimo=5)
        molha = set(b.cels).union(*(set(q) for q in b.bocas))
        pode = lambda x, y, z: (x, z) in molha or (x, z) in baia
        cascata.correr_e_fechar(o, pele, permitido=pode)
        molha |= cascata.prateleiras(o, pele)
        cascata.correr_e_fechar(o, pele, permitido=pode)

    # o que ele arrancou de quem tentou, e a luz de caracol que só se vê da água
    def no_fundo(x, z, s):
        y = o.g(x, z) + 1
        while o.cheio(x, y, z) and y < -1:
            y += 1
        if y <= -2 and not o.cheio(x, y, z):
            o.por(x, y, z, s)
    for x, z, s in ((-12, -6, papel("afundado", face="floor", facing="south", look=0, waterlogged=True)), (-9, -3, papel("afundado", face="floor", facing="east", look=6, waterlogged=True)),
                    (-13, 1, papel("afundado", face="floor", facing="north", look=1, waterlogged=True)), (-8, 4, papel("afundado", face="floor", facing="west", look=6, waterlogged=True)),
                    (-11, -9, papel("mexilhao", face="floor", facing="south", look=3, waterlogged=True)), (-14, -4, papel("mexilhao", face="floor", facing="east", look=1, waterlogged=True))):
        no_fundo(x, z, s)
    # a toca acende por baixo: a alga do poço, que ele não come. De longe é o único verde-água dentro da pedra; de perto se vê o que está encalhado na porta
    for x in range(-18, -4):
        for z in range(-12, 7):
            g = o.g(x, z)
            while o.cheio(x, g + 1, z) and g < -2:
                g += 1
            vao = next((y for y in range(g + 1, 1) if (x, y, z) in o.b and o.b[x, y, z].name != "minecraft:water"), 1) - g - 1
            if g <= -2 and vao >= 1 and o.acaso("toca", x, z) < 0.34:
                alto = 1 + int(o.acaso("haste", x, z) * min(vao, 4))
                for k in range(alto):
                    o.por(x, g + 1 + k, z, papel("alga", part="single" if alto == 1 else "base" if k == 0 else "top" if k == alto - 1 else "middle", waterlogged=True))
    postos = []                                                                              # e os caracóis da parede do fundo, de cara para o rio: de longe são os únicos pontos acesos no escuro
    for x, y in sorted(((x, y) for x in range(-17, -4) for y in range(2, 7)), key=lambda q: o.acaso("fundo", *q)):
        z = next((z for z in range(3, -13, -1) if o.cheio(x, y, z)), None)
        if len(postos) < 7 and z is not None and (x, y, z) in o.rochedo and (x, y, z + 1) not in o.b and all(abs(x - a) + abs(y - c) > 2 for a, c in postos):
            o.por(x, y, z + 1, papel("caracol", face="wall", facing="south", look=(1, 2, 0)[len(postos) % 3]))
            postos.append((x, y))
    bote = [(-13, 9 + k, look) for k, look in enumerate((6, 2, 4, 1, 5))]                     # o bote que entrou e voltou sem proa, encalhado na porta
    if all(not o.cheio(x, 1, z) and not o.cheio(x, 0, z) and (x, 1, z) not in o.b for x, z, _ in bote):
        for x, z, look in bote:
            o.por(x, 1, z, papel("canoa", face="floor", facing="south" if look == 5 else "north", look=look))
    else:
        print("boca: o bote não coube", [(x, z, o.cheio(x, 1, z), o.cheio(x, 0, z)) for x, z, _ in bote])
    def teto(x, z, de=2, ate=16):
        for y in range(de, ate):
            if o.cheio(x, y, z):
                return y if y - de >= 3 else None
        return None
    for x, z, n in ((-14, 8, 7), (-11, 9, 4), (-8, 8, 9)):                                    # as linhas partidas, cada uma de um tamanho
        y = teto(x, z)
        if y:
            for k in range(1, min(n, y - 2) + 1):
                o.por(x, y - k, z, papel("corda", part="single"))
    for x0, x1, z0, z1, quantos in ((-17, -5, -12, 0, 7), (-33, -26, -10, -2, 3), (18, 28, -11, 0, 4)):
        postos = 0
        for n in range(200):
            if postos >= quantos:
                break
            x, z = x0 + int(o.acaso("cx", n, x0) * (x1 - x0 + 1)), z0 + int(o.acaso("cz", n, x0) * (z1 - z0 + 1))
            y = 2 + int(o.acaso("cy", n, x0) * 5)
            if o.cheio(x, y, z) or (x, y, z) in o.b or teto(x, z) is None:
                continue
            for f, (i, j) in (("south", (0, -1)), ("north", (0, 1)), ("east", (-1, 0)), ("west", (1, 0))):
                if o.cheio(x + i, y, z + j) and (x + i, y, z + j) in o.rochedo:
                    o.por(x, y, z, papel("caracol", face="wall", facing=f, look=int(o.acaso("cl", n) * 4)))
                    postos += 1
                    break

    FLOR = [("flowering_azalea_leaves", 4), ("azalea_leaves", 3), ("oak_leaves", 1)]
    VERDE = [("azalea_leaves", 3), ("oak_leaves", 4)]
    def pe(x, z):
        return (x, o.g(x, z) + 0.6, z)
    g = o.g(-19, 9)
    nt.arvore_torta(o, pe(-19, 9), [(-13, g + 8, 15, 4.6), (-20, g + 10, 13, 3.4), (-23, g + 8, 6, 3.0)], FLOR, grosso=1.5, chave="flor", pende=0.45)
    g = o.g(-38, -6)
    nt.arvore_torta(o, pe(-38, -6), [(-42, g + 8, -2, 4.0), (-36, g + 9, 0, 3.2)], VERDE, grosso=1.3, chave="baixa", pende=0.3)
    g = o.g(4, -8)
    nt.arvore_torta(o, pe(4, -8), [(6, g + 8, -2, 3.8), (1, g + 9, -5, 3.0)], VERDE, grosso=1.2, chave="meio", pende=0.3)

    formacao.quebrar_face(o, pele)
    cascata.vestir(o, 0.4)
    formacao.enverdecer(o, m, 0.55, flor=0.3)
    o.so_de_ver(-50, 1, -28, 46, 40, 30, "prateleira no meio da face de pedra: vê-se de longe, e ninguém anda ali")
    for x, z, r, c in ((-4, 15, 2, 30), (20, 12, 3, 210)):
        nt.folha_na_agua(o, x, z, r, c, 0)
    o.por(33, 17, 6, pele(33, 17, 6))                                                        # a fresta entre esta pedra e a do berço, em que se caía
    rejunte(o)
    formacao.sem_terra_nua(o, pele)
    return o
