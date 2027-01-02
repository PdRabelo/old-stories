"""O cais do ar: o arco por onde a estrada da capital entra no Vau.

Ficha: quando o Antigo Império construiu este cais, o rio passava na altura dele. O rio baixou, a estrada veio por baixo, e o cais ficou no alto da pedra, com os postes
de amarra, a corrente e a escada que descia para a água e hoje termina no ar. As conchas grudadas na rocha estão todas na mesma altura. Sobe-se pelo morro: de cima do
cais se vê a vila inteira, e é aonde Nym vem quando não quer ser achado.

Coordenadas: x leste (o morro), z sul (a vila), y=0 o nível do rio (62). A estrada passa em (-12, 18), (2, -4), (12, -30), no y 4.
"""

from __future__ import annotations

from mesa.obra import cascata, formacao, natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import DIRS, Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "vila": dict(olho=[-26, "+1.7", 27], alvo=[3, 15, -2], fov=72),
    "norte": dict(olho=[14, "+1.7", -34], alvo=[2, 15, 0], fov=72),
    "debaixo": dict(olho=[1, "+1.7", 12], alvo=[11, 16, 0], fov=84),
    "cais": dict(olho=[17, 18.7, 9], alvo=[6, 17, -3], fov=84),
    "alto": dict(olho=[-34, 42, 40], alvo=[4, 12, -2], fov=56),
}
CAIS = 17


def construir() -> Obra:
    o = Obra("cais_do_ar")
    L = no_lugar(o, piso=62)
    L.vestir(o, -36, 38, -34, 34)

    m = formacao.Massa(o, (-30, 36), (-9, 40), (-26, 26))
    # o pé do morro, comido por baixo, e a torre em que o cais se encosta
    m.mesa([(16, -12), (30, -14), (35, 2), (31, 15), (20, 13), (14, 4)], 2, 15, 0.12, barriga=-0.8)
    m.monte((23, 1), [(2, 10.5), (9, 8.4), (16, 6.6), (21, 7.2), (27, 5.6), (31, 2.6)], torto=(-3, 1), achata=1.15)
    # o pilar que ficou dentro do rio, e dois tocos de outros que o rio já levou
    m.monte((-15, -9), [(-9, 9.0), (0, 6.4), (7, 4.6), (14, 4.8), (20, 5.4), (24, 4.4), (27, 1.8)], torto=(3, 2), achata=0.9)
    m.monte((-23, 5), [(-9, 6.5), (0, 4.0), (6, 3.0), (10, 2.8), (12, 1.3)], torto=(-2, 1))
    m.monte((-8, -21), [(-9, 5.0), (0, 3.0), (3, 1.7)], torto=(1, -1), achata=1.2)
    # o arco: nasce alto no morro e cai no pilar; e a costela quebrada do lado de fora, o que sobrou de outro
    m.arco((-12, 19, -7), (20, 24, 2), 6.5, 2.9, 1.5, pe=1.9, curva=0.55)
    m.tubo([(20, 22, -4), (12, 27, -11), (6, 28, -14), (2, 26, -16)], [3.4, 2.4, 1.7, 0.9])
    m.fura([(30, 8, -20), (22, 7, -14), (19, 6, -6)], [2.6, 2.4, 1.2], alto=1.2)                # a toca ao pé, do lado da estrada
    m.camadas(2.2, (2, 4), 0.05).aspero(1.6, 10.0)

    pele = formacao.pele_de(o, "pedra_da_cheia")

    def topo(x, y, z):
        n = o.ruido("topo", x, z, 5.0)
        if y < 2 or n < 0.24:
            return None
        return S("moss_block") if n > 0.62 or o.acaso("t", x, z) < 0.12 else S("grass_block", snowy=False)
    m.assentar(pele, topo, agua=0)
    m.chao_de_cima()

    # quem sobe: do morro, pela nuca da torre, até a laje do cais
    sobe = formacao.subida(o, [(33, o.g(33, 14), 14), (28, 14, 13), (22, 16, 12), (17, CAIS, 9)], 2.4, pele=pele, chave="s")

    nt.meio_degrau(o, sobe)

    # o cais: a laje que avança da pedra, com a beira partida; a mísula embaixo; a coluna que ainda segura e a que caiu
    TIJOLO, LAJE = S("oldstories:imperial_brick"), lambda t: S("oldstories:imperial_brick_slab", type=t, waterlogged=False)
    laje = {(x, z) for x in range(7, 19) for z in range(-4, 10) if x > 8 or -2 <= z <= 6}
    partida = {(x, z) for x, z in laje if (x - 7) * 0.9 + (9 - z) * 0.55 < 3.4 + 2.2 * o.ruido("parte", x, z, 1.9)}                     # a quina de sudoeste foi embora
    laje -= partida
    viz = lambda c: sum((c[0] + i, c[1] + j) in laje for i, j in DIRS.values())
    for _ in range(2):                                                                       # sem dente solto nem furo de um bloco na beira partida
        laje = {c for c in laje if viz(c) >= 2} | {c for c in partida if viz(c) >= 3}
    for x, z in sorted(laje):
        for y in range(CAIS + 1, CAIS + 6):                                                  # o nicho em que ele se encaixa
            if o.cheio(x, y, z) and (y < CAIS + 5 or o.acaso("teto", x, z) < 0.5):
                o.ar(x, y, z)
        o.por(x, CAIS, z, S("moss_block") if o.ruido("musgo", x, z, 2.2) > 0.72 else TIJOLO)
        beira = [(i, j) for i, j in DIRS.values() if (x + i, z + j) not in laje]
        if not o.cheio(x, CAIS - 1, z) and (not beira or o.acaso("misula", x, z) < 0.5):
            o.por(x, CAIS - 1, z, TIJOLO if not beira else LAJE("top"))
        o.chao[x, z] = CAIS
    for x, z, ate in ((9, -2, 8), (9, 5, 3)):                                                # uma coluna desceu até a água de então; a outra partiu logo embaixo
        if (x, z) in laje:
            for k in range(1, ate + 1):
                o.por(x, CAIS - k, z, S("oldstories:imperial_pillar"))
    # a escada que descia para a água: encostada na face, e termina no ar
    for k in range(5):
        for x in (10, 11):
            z, y = -5 - k, CAIS - 1 - k
            if k == 4 and x == 10:
                continue
            for h in range(1, 4):
                if o.cheio(x, y + h, z):
                    o.ar(x, y + h, z)
            o.por(x, y, z, S("oldstories:imperial_brick_stairs", facing="south", half="bottom", shape="straight", waterlogged=False))
            if k < 4:
                o.por(x, y - 1, z, TIJOLO)
            if k < 3 and x == 11:
                o.por(x, y - 2, z, TIJOLO)
    # os postes de amarra, a corrente que ficou pendurada e o que Nym deixou
    for x, z in ((8, 0), (8, 4), (9, -3)):
        if (x, z) in laje and not o.cheio(x, CAIS + 1, z):
            o.por(x, CAIS + 1, z, papel("poste_amarra", part="single") if o.acaso("poste", x, z) < 0.01 else S("oldstories:imperial_brick_wall", up=True, north="none", south="none", east="none", west="none", waterlogged=False))
    ponta = min((c for c in laje if c[1] == 2), default=None)
    if ponta:
        for k in range(1, 8):
            o.por(ponta[0], CAIS - k, 2, S("chain", axis="y", waterlogged=False))
    for x, z, s in ((16, 7, papel("enxerga", face="floor", facing="west", look="desfeita")), (16, 4, papel("cesto", face="floor", look="ervas")), (14, 7, papel("candeia", face="floor", facing="west", look=1))):
        if (x, z) in laje and not o.cheio(x, CAIS + 1, z):
            o.por(x, CAIS + 1, z, s)

    # as conchas na altura em que a água ficava, e a luz de caracol debaixo do arco
    for x in range(-22, 36):
        for z in range(-20, 20):
            for y in (CAIS - 1, CAIS - 2, CAIS - 3):
                if (x, y - 1, z) in o.rochedo and o.cheio(x, y - 1, z) and (x, y, z) not in o.b and not any(o.cheio(x + i, y, z + j) for i, j in DIRS.values()) and (x, z) not in sobe and o.acaso("concha", x, y, z) < 0.3:
                    o.por(x, y, z, papel("mexilhao", face="floor", facing=list(DIRS)[int(o.acaso("cf", x, z) * 4)], look=int(o.acaso("cl", x, z) * 5), waterlogged=False))
    postos = 0
    for n in range(300):
        if postos >= 6:
            break
        x, z, y = 6 + int(o.acaso("cx", n) * 14), -12 + int(o.acaso("cz", n) * 20), 7 + int(o.acaso("cy", n) * 9)
        if o.cheio(x, y, z) or (x, y, z) in o.b or (x, z) in sobe:
            continue
        for f, (i, j) in (("south", (0, -1)), ("north", (0, 1)), ("east", (-1, 0)), ("west", (1, 0))):
            if (x + i, y, z + j) in o.rochedo and o.cheio(x + i, y, z + j):
                o.por(x, y, z, papel("caracol", face="wall", facing=f, look=int(o.acaso("cl", n) * 4)))
                postos += 1
                break

    VERDE = [("azalea_leaves", 3), ("oak_leaves", 4), ("flowering_azalea_leaves", 1.5)]
    def pe(x, z):
        return (x, o.g(x, z) + 0.6, z)
    ax, az = -3, -4                                                                           # nasce no alto do arco, e não na estrada que passa por baixo
    ay = m.alto.get((ax, az), 25)
    nt.arvore_torta(o, (ax, ay + 0.6, az), [(ax - 6, ay + 9, az + 5, 4.4), (ax - 1, ay + 11, az + 2, 3.4), (ax - 8, ay + 6, az + 1, 3.0)], VERDE, grosso=1.5, chave="arco", pende=0.45)
    nt.arvore_torta(o, pe(-22, 5), [(-27, 20, 8, 3.6), (-22, 21, 4, 2.8)], VERDE, grosso=1.1, chave="toco", pende=0.3)

    formacao.quebrar_face(o, pele)
    cascata.vestir(o, 0.4)
    formacao.enverdecer(o, m, 0.5)
    o.so_de_ver(-36, 1, -34, 38, 42, 34, "prateleira no meio da face de pedra: vê-se de longe, e ninguém anda ali", onde=lambda x, z: (x, z) not in sobe and (x, z) not in laje)
    o.aceitar("caminho:7,18,-2", "sobe-se aos saltos pela pedra, do morro à laje: é mirante, não é casa")
    o.aceitar("alvo:16,18,7", "a enxerga de Nym: chega-se a ela pela mesma pedra")
    o.aceitar("escuro:16,18,0", "o fundo do nicho, debaixo da pedra")
    rejunte(o)
    formacao.sem_terra_nua(o, pele)
    return o
