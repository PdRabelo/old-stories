"""A Casa do Calafate: uma barcaça velha virada de boca para baixo, calçada em pedra.

Ficha: quem conserta os barcos do Vau mora debaixo do último que não teve conserto. O casco é o telhado, com a quilha de cumeeira e os
remendos de cobre que não bastaram; a popa virou fachada, com a galeria de janelas do capitão; a proa mergulha no chão dos fundos. Na
frente, o pátio de serviço: a canoa da vez nos cavaletes e o breu no fogo.

Silhueta: de lado, um dorso comprido que desce até a terra; de frente, um arco largo e torto, mais baixo à esquerda.
Planta: cheia na popa, fina na proa. Nenhuma parede dos lados é reta por mais de sete blocos.

Coordenadas locais: a espinha corre de z=10 (popa, porta para o sul) a z=-11 (proa). y=0 é o piso.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.encaixe import terreno_de_teste
from mesa.obra.forma import Cobertura, Espinha, Planta, ate_o_chao, barril, beirada, firmar, quilha, testeira
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.modulos import cano, escada_reta
from mesa.obra.telhado import Telhado, cheio, na_familia

POPA, PROA = 11, -15
GALERIA = 5                                        # o pé do andar da galeria

VISTAS = {
    "rua": dict(olho=[11, 1.7, 29], alvo=[-1.5, 4.8, 6], fov=62),
    "lado": dict(olho=[25, 2.2, 6], alvo=[0, 4.6, -2], fov=62),
    "proa": dict(olho=[-19, 2.2, -20], alvo=[0, 4.2, 0], fov=60),
    "alto": dict(olho=[22, 20, 27], alvo=[0, 3.5, 0], fov=50),
    "dentro": dict(olho=[1.5, 2.7, 9.3], alvo=[-0.5, 3.0, -6], fov=84),
    "noite": dict(olho=[-9, 1.7, 27], alvo=[0, 4.8, 6], fov=62, noite=True),
}


def _meia(t):
    """A boca do casco: cheia na popa, a maior a um terço, fina na proa."""
    return 6.2 - 0.9 * ((0.33 - t) / 0.33) ** 2 if t < 0.33 else 5.9 * (1 - ((t - 0.33) / 0.67) ** 2.4) + 0.3


def _base(t, lado):
    """A borda do barco virada para baixo: calçada na pedra, mais baixa de um lado, e desce até a terra na proa."""
    return max(0.5, (1.0 if lado < 0 else 1.7) - 1.2 * max(0.0, (t - 0.40) / 0.60) ** 1.4)


def _crista(t, lado):
    return 11.2 + 1.0 * max(0.0, 0.14 - t) / 0.14 - 8.6 * max(0.0, (t - 0.36) / 0.64) ** 2.2


def construir() -> Obra:
    o = Obra("casa_do_calafate")
    o.frente = "sul"
    o.pisos = [1, GALERIA]
    trilha = lambda x, z: z > POPA and abs(x + 0.10 * (z - POPA) ** 1.25) < 2.2 + o.ruido("trilha", x, z, 3)
    terreno_de_teste(o, lambda x, z: -1 + (round(1.3 * o.ruido("morro", x, z, 9)) if z < -16 or abs(x) > 15 else 0), -22, 24, -26, 32)
    for (x, z), g in list(o.chao.items()):
        if trilha(x, z):
            o.por(x, g, z, S("dirt_path") if o.ruido("pisado", x, z, 2.2) < 0.62 else S("coarse_dirt"))
    o.comodo("oficina", -3, 1, -5, 3, 3, 10)
    o.comodo("galeria", -3, GALERIA, 5, 3, GALERIA + 2, 10)

    pedra = mistura(o, {S("cobblestone"): 5, S("andesite"): 3, S("mossy_cobblestone"): 2, S("stone"): 1}, "pedra")
    escura, tora = S("dark_oak_planks"), lambda eixo: S("dark_oak_log", axis=eixo)
    taboa = lambda x, y, z: S("spruce_planks") if o.ruido("taboa", x * 0.3, z + y * 5, 2.2) < 0.62 else S("oak_planks")

    casco = Espinha([(0, POPA), (0, PROA)], _meia, pontas=("reta", "redonda"))
    corpo = Planta({c for c in casco.colunas(0) if casco.local(*c).t < 0.74})

    # ================================================================ chão
    for x, z in sorted(corpo.colunas):
        for y in range(o.g(x, z), 1):
            o.por(x, y, z, pedra(x, y, z))
    corpo.piso(o, 0, lambda x, y, z: S("gravel") if z > 2 and o.ruido("serragem", x, z, 2.4) < 0.3 else taboa(z, y, x), so_dentro=True)

    # ================================================================ o casco
    def fiada(x, y, z):
        """As tábuas correm de ponta a ponta e se apertam para a proa: a fiada é a altura dividida pela altura do casco ali."""
        p = casco.local(x, z)
        k = y / max(_crista(p.t, 0), 1.0) * 11
        n = int(k)
        if 2 < n < 10 and o.ruido("cobre", p.a * 0.55 + 50 * p.lado, n, 1.5) > 0.80:             # a chapa que ele pregou por cima do furo
            return "weathered_cut_copper" if o.ruido("verde", x, z, 2) < 0.6 else "oxidized_cut_copper"
        if n in (4, 5) and o.ruido("tinta", p.a, 70 * p.lado, 2.6) > 0.30:                       # a faixa pintada, descascando
            return "warped"
        if n in (1, 6, 8):                                                                       # o verdugo, entre uma fiada e outra
            return "dark_oak"
        return "oak" if o.ruido("fiada", p.a, n * 9 + 40 * p.lado, 4.5) > 0.68 else "spruce"
    telha = lambda x, z, p, u: fiada(x, cob.altura_lisa(x, z), z)

    cob = Cobertura("casco", casco, _base, _crista, perfil=lambda u: barril(u, 2.25), aba=1.0, aba_fim=lambda u: 1.0 + 1.2 * u, telha=telha,
                    forro=S("spruce_planks"))
    cob.faixas = [beirada(cob, "dark_oak"), quilha("dark_oak", 0.6, 1), testeira("dark_oak", 1)]
    tel = Telhado()
    tel.juntar(cob)
    relevo = lambda x, z: any(f.onde(casco.local(x, z), cob.u(casco.local(x, z))) for f in cob.faixas)
    tel.assentar(o, troca=lambda x, y, z, s: s if relevo(x, z) else na_familia(s, fiada(x, y, z)), troca_enchimento=True)
    firmar(o, tel)
    quilha_y = tel.topo(0, POPA + 2)
    for z in (POPA + 3, POPA + 4):                                                  # a quilha passa da popa e segura o lume
        o.por(0, quilha_y, z, tora("z"))
    o.por(0, quilha_y - 1, POPA + 4, S("chain", axis="y", waterlogged=False))
    o.por(0, quilha_y - 2, POPA + 4, S("lantern", hanging=True, waterlogged=False))

    # ================================================================ as paredes
    popa = sorted(c for c in corpo.parede if c[1] == POPA)
    larga = max(x for x, _ in popa)
    costado = lambda x, y, z: pedra(x, y, z) if y == 1 else S(cheio(fiada(x, y, z)))            # calçado na pedra; daí para cima é barco
    corpo.ate_o_telhado(o, tel, 1, costado, colunas=corpo.parede - set(popa))
    ate_o_chao(o, tel, [c for c in tel.T if casco.local(*c).t > 0.72], lambda x, y, z: S(cheio(fiada(x, y, z))))

    def painel(x, y, z):                                                            # a popa: madeira pintada entre cavernas
        if y in (4, 8):
            return tora("x")
        if abs(x) in (2, larga):
            return tora("y")
        if y < 4:
            return pedra(x, y, z) if y == 1 else taboa(x, y, z)
        return S("warped_planks") if o.ruido("popa", x, y * 2, 2.1) > 0.34 else S("spruce_planks")
    corpo.ate_o_telhado(o, tel, 1, painel, colunas=popa)

    # a galeria do capitão: as janelas salientes sobre a entrada
    for x in (-4, -3, -1, 0, 1, 3, 4):
        for y in (5, 6):
            o.por(x, y, POPA, S("glass_pane"))
    for x in range(-larga, larga + 1):
        o.por(x, 4, POPA + 1, S("dark_oak_stairs", facing="north", half="top", shape="straight", waterlogged=False))
        if abs(x) in (2, larga):
            for y in (5, 6, 7):
                o.por(x, y, POPA + 1, S("dark_oak_fence", waterlogged=False), so_vazio=True)
        elif x in (-3, 1, 4):
            o.por(x, 5, POPA + 1, S("potted_fern" if x != 1 else "potted_red_tulip"))
    for x, y in ((-1, 9), (0, 9), (1, 9), (0, 10)):                                 # o óculo no alto
        o.por(x, y, POPA, S("glass_pane"))

    # a entrada larga: por ela passa um barco
    for x in (-1, 0, 1):
        for y in (1, 2, 3):
            o.ar(x, y, POPA)
        o.por(x, 0, POPA + 1, S("cobblestone_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
    for x, f in ((-1, "west"), (1, "east")):
        o.por(x, 3, POPA, S("dark_oak_stairs", facing=f, half="top", shape="straight", waterlogged=False))
    for x in (-2, 2):
        o.por(x, 3, POPA + 1, papel("lanterna_parede", face="wall", facing="south"))

    # escotilhas: o vidro na face de fora do casco, o vão aberto até dentro
    for a, lado, y in ((2, 1, 2), (6, 1, 2), (10, 1, 2), (14, 1, 2), (2, -1, 2), (6, -1, 2), (10, -1, 3), (14, -1, 2)):
        z = POPA - a
        xs = [lado * k for k in range(1, 9) if (lado * k, z) in tel.T and o.cheio(lado * k, y, z) and o.cheio(lado * k, y - 1, z)]
        fora = max(xs, key=abs)
        for x in xs:
            o.ar(x, y, z)
        o.por(fora, y, z, S("glass_pane"))
        for zz in (z - 1, z + 1):
            if o.cheio(fora, y, zz):
                o.por(fora, y, zz, tora("y"))

    # ================================================================ as cavernas do barco são os pórticos da casa
    for a in (4, 8, 12, 16):
        zc = POPA - a
        for lado in (-1, 1):
            xs = [x for x, z in corpo.dentro if z == zc and x * lado > 0]
            xm = max(xs, key=abs)
            for y in range(1, tel.fundo[(xm, zc)]):
                o.por(xm, y, zc, tora("y"))
            for x in xs + [0]:                                                      # o arco acompanha o casco
                if tel.fundo[(x, zc)] - 1 > 3:
                    o.por(x, tel.fundo[(x, zc)] - 1, zc, tora("x"))

    # ================================================================ a galeria (em cima) e a escada
    for x, z in sorted(corpo.dentro):
        if z >= 5:
            o.por(x, GALERIA - 1, z, tora("x") if z == 5 else taboa(x, 0, z))
    for x in range(-3, 4):
        if x != 3:
            o.por(x, GALERIA, 5, papel("parapeito", facing="north", part="single"), comodo="galeria")
    escada_reta(o, 3, 1, 1, "south", andar=GALERIA - 1, comodo="oficina", material="spruce")
    with o.em("oficina"):                                                           # o que cabe debaixo da escada
        o.por(3, 1, 2, papel("barril", face="floor", facing="west"))
        for y in (1, 2):
            o.por(3, y, 3, tora("y"))
        for y in (1, 2, 3):
            o.por(3, y, 4, taboa(3, y, 4) if y > 1 else S("barrel", facing="west", open=False))
    with o.em("galeria"):
        o.por(-3, GALERIA, 9, S("lectern", facing="south", has_book=True, powered=False))
        o.por(-3, GALERIA, 7, S("red_bed", facing="north", part="head", occupied=False))
        o.por(-3, GALERIA, 8, S("red_bed", facing="north", part="foot", occupied=False))
        o.por(3, GALERIA, 9, S("barrel", facing="up", open=False))
        o.por(3, GALERIA + 1, 9, S("lantern", hanging=False, waterlogged=False))

    # ================================================================ a oficina do calafate
    with o.em("oficina"):
        for z in range(-4, 2):                                                      # o barco novo, ainda nas cavernas
            o.por(-1, 1, z, S("stripped_oak_log", axis="z"))
            if z in (-4, -3, -2, 0):
                for x, f in ((-2, "west"), (0, "east")):
                    o.por(x, 1, z, S("spruce_stairs" if z % 2 else "oak_stairs", facing=f, half="bottom", shape="straight", waterlogged=False))
        ob = lambda z: corpo.junto(z, -1)
        for z in (8, 9):
            o.por(ob(z), 1, z, S("barrel", facing="up", open=False))
        o.por(ob(9), 2, 9, S("barrel", facing="east", open=False))
        o.por(ob(6), 1, 6, S("smithing_table"))
        o.por(corpo.junto(9, 1), 1, 9, S("cauldron"))
        o.por(ob(5), 2, 5, papel("ferramentas", facing="east"))
        o.por(2, 1, -4, papel("braseiro", facing="south"))
        for x in (-2, -1):
            o.por(x, 1, -5, papel("barril", face="floor", facing="south"))
        o.posto("calafate", 0, 1, 3, "south")
    for z in (-2, 3):
        o.por(0, tel.fundo[(0, z)] - 1, z, S("chain", axis="y", waterlogged=False))
        o.por(0, tel.fundo[(0, z)] - 2, z, S("lantern", hanging=True, waterlogged=False))
    o.por(-2, GALERIA - 2, 6, S("lantern", hanging=True, waterlogged=False), comodo="oficina")
    cano(o, 2, -5, 4, 12)

    # ================================================================ o pátio: a canoa da vez, o breu no fogo, os remos
    g = o.g(-7, 17)
    for x, look in zip(range(-11, -5), range(6)):
        if x in (-10, -7):
            o.por(x, g + 1, 17, S("spruce_fence", waterlogged=False))
            o.por(x, g + 1, 18, S("spruce_fence", waterlogged=False))
        o.por(x, g + 2, 17, papel("canoa", face="floor", facing="west", look=look))
    o.por(6, o.g(6, 16) + 1, 16, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
    o.por(7, o.g(7, 16) + 1, 16, S("cauldron"))
    o.por(5, o.g(5, 18) + 1, 18, S("stripped_oak_log", axis="y"))
    for k, x in enumerate((larga + 1, larga + 2)):                                   # a pilha de tábua nova
        for z in range(5, 10):
            o.por(x + 1, o.g(x + 1, z) + 1, z, S("stripped_spruce_log", axis="z"))
            if k == 0 or z in (6, 7, 8):
                o.por(x + 1, o.g(x + 1, z) + 2, z, S("spruce_slab", type="bottom", waterlogged=False))
    for x in (-1, 1):                                                               # o bico da proa enterrado
        for y in (0, 1):
            o.por(x, y, PROA - 1, escura)
    dg.musgo_na_base(o)
    dg.mato_no_pe(o, [(x + i, z + j) for x, z in corpo.parede for i, j in ((1, 0), (-1, 0), (0, -1)) if (x + i, z + j) not in corpo.colunas], chance=0.45)
    o.aceitar("solto:-9,1,17", "a canoa é uma peça de seis blocos e pousa nos dois cavaletes")
    o.aceitar("solto:-11,1,17", "a canoa é uma peça de seis blocos e pousa nos dois cavaletes")
    for x in (-10, -7, -6):
        o.aceitar(f"atravessa:{x},1,17", "o fundo da canoa assenta no cavalete")
    return o
