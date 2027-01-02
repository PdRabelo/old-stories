"""O berço das folhas: o esporão da margem norte, de onde descem os nenúfares gigantes em que o Vau anda.

Ficha: é a outra metade da pedra que a cheia furou (o arco do meio do rio, `olho_da_cheia`, saiu daqui). A água nasce dentro do furo, enche três tanques e derrama de um
no outro até a baía. Na água parada do tanque de cima as folhas brotam; quando a cheia sobe, as que já têm tamanho passam pela beira e descem. A praça da vila inteira
saiu daqui. A do último tanque está amarrada a uma estaca: alguém escolheu aquela.

Coordenadas: x leste, z sul, y=0 o nível do rio (62). A baía fica ao sul; o rio passa a oeste, por baixo do arco.
"""

from __future__ import annotations

import math

from mesa.obra import cascata, formacao, natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "baia": dict(olho=[-26, 9, 60], alvo=[-2, 21, 0], fov=74),
    "rio": dict(olho=[-45, 3.5, 37], alvo=[-14, 20, 0], fov=80),
    "pe": dict(olho=[30, "+2", 42], alvo=[2, 18, 4], fov=76),
    "tanque": dict(olho=[19, 25, 17], alvo=[-2, 33, -2], fov=80),
    "alto": dict(olho=[44, 62, 60], alvo=[-8, 16, 2], fov=56),
}
NIVEIS = (33, 20, 9)


def construir() -> Obra:
    o = Obra("berco_das_folhas")
    L = no_lugar(o, piso=62)
    L.vestir(o, -66, 54, -44, 60)

    m = formacao.Massa(o, (-62, 50), (-8, 60), (-42, 40))
    # os corpos: a torre, que pende para o rio; o ombro atrás dela; três patamares que avançam para a baía, cada um para um lado
    m.monte((-10, -12), [(-6, 17), (8, 14.5), (20, 11.5), (30, 9.5), (40, 8.5), (47, 6.5), (52, 3.0)], torto=(-5, 5), achata=0.86)
    m.monte((9, -19), [(-6, 15), (12, 12.5), (26, 9.5), (37, 7), (41, 4)], torto=(3, 2), achata=0.8)
    m.mesa([(-9, -12), (4, -16), (13, -8), (12, 3), (4, 8.5), (-5, 7), (-11, 0)], -6, 34, 0.05, barriga=-1.6)
    m.mesa([(-4, -8), (14, -14), (25, -4), (26, 10), (17, 19), (5, 18), (-3, 10)], -6, 21, 0.07, barriga=-1.8)
    m.mesa([(-19, 0), (2, 4), (17, 14), (17, 25), (6, 31), (-7, 29), (-18, 20), (-23, 9)], -6, 10, 0.1, barriga=-0.8)
    # o arco por cima do rio e o pilar em que ele pousa
    m.monte((-48, 4), [(-8, 8.5), (0, 7.2), (10, 6.0), (18, 5.6), (26, 5.0), (31, 2.6)], torto=(3, -1), achata=1.15)
    m.arco((-46, 19, 3), (-15, 30, -6), 9.5, 3.7, 1.15, pe=1.9, curva=0.55)
    # as agulhas na boca do afluente, a mais alta torta; e as pedras que já caíram
    m.monte((36, 24), [(-8, 7), (2, 5.2), (12, 4.0), (20, 3.8), (26, 2.2)], torto=(-4, -2), achata=0.85)
    m.monte((27, 32), [(-8, 5), (2, 3.8), (9, 2.4), (11, 1.4)], torto=(1, 1))
    m.monte((-30, 20), [(-8, 5.5), (1, 4.0), (5, 2.6)], torto=(1, -1), achata=0.8)
    # o furo de lado a lado da torre: por ele se vê o céu, e é dele que a água sai
    m.fura([(-34, 42, -30), (-16, 38, -14), (-4, 37, -2), (6, 36, 10)], [6.0, 5.2, 4.8, 6.0], alto=1.25)
    m.fura([(-32, 2, 16), (-16, 4, 11), (-10, 4, 2)], [5.0, 4.0, 2.0], alto=1.3)                # a gruta ao pé, na altura da água, que o rio comeu
    m.camadas(2.6, (2, 5), 0.06).aspero(1.9, 12.0)

    pele = formacao.pele_de(o, "pedra_da_cheia")

    def topo(x, y, z):
        n = o.ruido("topo", x, z, 5.0)
        if y < 2 or n < 0.24:
            return None
        return S("moss_block") if n > 0.62 or o.acaso("t", x, z) < 0.12 else S("grass_block", snowy=False)
    m.assentar(pele, topo, agua=0)
    m.chao_de_cima()

    # os tanques: cada um derrama no de baixo por bocas estreitas
    fundo = lambda x, y, z: S("mud" if o.ruido("lodo", x, z, 3.0) > 0.5 else "gravel" if o.ruido("lodo", x, z, 3.0) > 0.3 else "mossy_cobblestone")
    def firme(cs, y):
        """Onde há pedra por baixo, e fora do pé da torre."""
        return {c for c in cs if not any(o.cheio(c[0], y + k, c[1]) for k in (4, 6)) and all(any(o.cheio(c[0] + i, y - k, c[1] + j) for k in (2, 5)) for i in (-1, 0, 1) for j in (-1, 0, 1))}
    bs = []
    for y, *onde in zip(NIVEIS, (2, 13, -3), (-2, 7, 17), (10.0, 11.5, 18.0), (9.0, 11.5, 12.5)):           # um depois do outro: a beira do de cima já é pedra para o de baixo
        bs.append(cascata.bacia(o, firme(cascata.mancha(o, *onde, f"t{y}", 0.5), y), y, pele, fundo, 3, 9))
    for b, quantos, largura in zip(bs, (2, 3, 3), ((3, 4), (2, 3), (2, 3))):
        cascata.verter(o, [b], quantos, largura, minimo=5)
    baia = getattr(o, "agua_real", set())
    molha = set().union(*(b.cels for b in bs), *(q for b in bs for q in b.bocas))
    pode = lambda x, y, z: (x, z) in molha or (x, z) in baia
    cascata.correr_e_fechar(o, pele, permitido=pode)
    molha |= cascata.prateleiras(o, pele)
    cascata.correr_e_fechar(o, pele, permitido=pode)

    # quem sobe: do campo ao tanque de baixo, pela quina do patamar ao do meio, e por trás do ombro ao de cima
    sobe = formacao.subida(o, [(-27, o.g(-27, 2), 2), (-20, 10, 3), (-15, 10, 6), (-9, 13, 9), (-4, 17, 12), (1, 21, 16)], 2.4, pele=pele, chave="s1")
    sobe |= formacao.subida(o, [(25, 21, 3), (23, 22, -5), (19, 26, -11), (14, 31, -11), (11, 34, -8)], 2.4, pele=pele, chave="s2")

    # as árvores de beira: a que floresce em cima da queda, e duas menores que o vento entortou
    FLOR = [("cherry_leaves", 6), ("flowering_azalea_leaves", 1.2), ("azalea_leaves", 1.0)]
    VERDE = [("azalea_leaves", 3), ("oak_leaves", 3), ("flowering_azalea_leaves", 1)]
    def no_chao(x, z):
        return (x, o.g(x, z) + 0.6, z)
    nt.arvore_torta(o, no_chao(12, -10), [(9, 47, -2, 5.6), (15, 45, -6, 4.2), (4, 44, 2, 3.6), (12, 43, 3, 3.2)], FLOR, grosso=1.9, chave="flor", pende=0.4)
    nt.arvore_torta(o, no_chao(25, 9), [(30, 31, 12, 4.4), (26, 29, 15, 3.2), (23, 30, 6, 3.0)], VERDE, grosso=1.4, chave="meio", pende=0.3)
    nt.arvore_torta(o, no_chao(-20, 12), [(-25, 20, 15, 4.2), (-20, 19, 18, 3.0)], VERDE, grosso=1.3, chave="baixa", pende=0.3)

    # as folhas: brotam em cima, crescem no meio, e a do último tanque já não cabe nele
    for cx, cz, r, c, y in ((-1, 2, 2, 20, 0), (4, -5, 2, 200, 0), (6, 2, 3, 300, 0), (18, 3, 4, 140, 1), (9, 13, 3, 30, 1), (18, 13, 3, 250, 1), (-9, 20, 6, 320, 2), (5, 24, 4, 200, 2), (-15, 13, 3, 90, 2)):
        nt.folha_na_agua(o, cx, cz, r, c, NIVEIS[y])

    # a do último tanque está presa: a estaca na beira, a corda por cima da água, o rolo que sobrou e o cesto de quem sobe para cortar muda
    y = NIVEIS[2]
    for dx, dz, eixo in ((-1, 0, "x"), (0, 1, "z"), (0, -1, "z")):
        x, z, vao = -9, 20, []
        while (x, z) in bs[2].cels and len(vao) < 14:
            if not o.cheio(x, y + 1, z):
                vao.append((x, z))
            x, z = x + dx, z + dz
        if 1 <= len(vao) <= 7 and o.cheio(x, y, z) and not o.cheio(x, y + 1, z) and not o.cheio(x, y + 2, z):
            o.por(x, y + 1, z, papel("estaca", part="single"))
            o.por(x, y + 2, z, papel("estaca", part="single"))
            for c in vao:
                o.por(c[0], y + 2, c[1], papel("corda_esticada", axis=eixo, part="single"))
            for a, b, s in ((1, 1, papel("rolo_corda", face="floor", facing="south", look="rolo")), (-1, 1, papel("cesto", face="floor", look="ervas")), (-1, -1, papel("candeia", face="floor", facing="east", look=1))):
                c = (x + (a if dz else -1), z + (b if dx else dz))
                if c not in bs[2].cels and o.cheio(c[0], y, c[1]) and not o.cheio(c[0], y + 1, c[1]) and (c[0], y + 1, c[1]) not in o.b:
                    o.por(c[0], y + 1, c[1], s)
            break
    for n in range(160):                                                                     # na gruta do pé, a luz que se vê do rio de noite
        x, yy, z = -33 + int(o.acaso("cx", n) * 26), 2 + int(o.acaso("cy", n) * 5), 2 + int(o.acaso("cz", n) * 17)
        if o.cheio(x, yy, z) or (x, yy, z) in o.b or not any(o.cheio(x, yy + k, z) for k in range(2, 8)) or sum(s.name == "oldstories:glow_snail" for s in o.b.values()) >= 6:
            continue
        for f, (i, j) in (("south", (0, -1)), ("north", (0, 1)), ("east", (-1, 0)), ("west", (1, 0))):
            if (x + i, yy, z + j) in o.rochedo and o.cheio(x + i, yy, z + j):
                o.por(x, yy, z, papel("caracol", face="wall", facing=f, look=int(o.acaso("cl", n) * 4)))
                break

    formacao.quebrar_face(o, pele)
    cascata.vestir(o, 0.4)
    print("berço: quedas acesas em", cascata.acender(o, 4))                                  # é o destino da primeira imagem: quem acorda de noite tem de achar para onde olhar
    formacao.enverdecer(o, m, 0.5)
    o.so_de_ver(-66, 1, -44, 54, 62, 60, "prateleira no meio da face de pedra: vê-se de longe, e ninguém anda ali", onde=lambda x, z: (x, z) not in sobe)
    rejunte(o)
    formacao.sem_terra_nua(o, pele)
    return o
