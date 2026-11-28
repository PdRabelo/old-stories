"""Encaixe no terreno: a construção assenta no chão do lugar em vez de num platô.

O terreno de teste (`terreno_de_teste`) é só para o olho: um pedaço de encosta em volta da obra, para julgar o
encaixe já no E2. Ele não vai no template. As peças de encaixe (fundação, patamar, escada, estacas) vão: elas
leem o chão por `o.g(x, z)` e, quando a obra for posta no mapa do E3, o mesmo arquivo lê o chão de verdade.
"""

from __future__ import annotations

from .kit import DIRS, OPOSTO, Obra, S

# O lugar de verdade (E4, obra/lugar.py): quando a obra roda no mapa, o chão vem daqui em vez do terreno de teste.
# Um objeto com chao(x, z) -> y local ou None (fora do mapa: fica o de teste) e molhado(x, z) -> bool.
LUGAR = None


def terreno_de_teste(o: Obra, altura, x0, x1, z0, z1, fundo=None):
    """altura(x, z) -> y do bloco de cima. Grava o chão em o.chao e os blocos de vista em o.terreno. fundo: até
    onde desce a terra (padrão: 2 abaixo do ponto mais baixo, para o bloco de vista não ficar fundo demais).

    O chão do desenho fica em o.chao_teste. Com um LUGAR (a obra no mapa), o.chao passa a ser o chão do lugar
    (no y local da obra) e o.agua_real as colunas com água de verdade."""
    o.chao_teste = {(x, z): int(altura(x, z)) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
    if LUGAR is not None:
        teste = altura
        o.agua_real = set()

        def altura(x, z):                       # noqa: F811 - o chão do lugar no lugar do de teste
            y = LUGAR.chao(x, z)
            if LUGAR.molhado(x, z):
                o.agua_real.add((x, z))
            return teste(x, z) if y is None else y
    if fundo is None:
        fundo = min(int(altura(x, z)) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)) - 2
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            g = int(altura(x, z))
            o.chao[(x, z)] = g
            o.terreno[(x, g, z)] = S("grass_block", snowy=False)
            for y in range(g - 1, max(fundo, g - 4) - 1, -1):
                o.terreno[(x, y, z)] = S("dirt")
            for y in range(g - 4, fundo - 1, -1):
                o.terreno[(x, y, z)] = S("stone")


def _cortar(o: Obra, x, z, acima_de):
    """Tira o terreno da coluna acima de y (no template vira ar: o jogo escava ali)."""
    g = o.g(x, z)
    for y in range(acima_de + 1, g + 1):
        o.terreno.pop((x, y, z), None)
        if (x, y, z) not in o.b:
            o.ar(x, y, z)


def fundacao(o: Obra, x0, x1, z0, z1, y_piso, material, borda=None):
    """O pé da construção: de onde o chão está até o piso, em cada coluna. Onde o chão é mais alto que o piso, o
    terreno é cortado. borda: material da fiada de fora (sapata), se diferente."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            g = o.g(x, z)
            fora = x in (x0, x1) or z in (z0, z1)
            for y in range(g + 1, y_piso):
                if o.comodo_em(x, y, z) is not None:           # o enchimento do pé não entra em cômodo (adega)
                    continue
                m = borda if (fora and borda is not None) else material
                o.por(x, y, z, m(x, y, z) if callable(m) else m, so_vazio=True)
            if g >= y_piso:
                _cortar(o, x, z, y_piso)
            o.chao[(x, z)] = y_piso


def patamar(o: Obra, celulas, y, topo=None, arrimo=None, enchimento=None):
    """Nivela um terreiro no y dado (o bloco de cima fica em y). Onde o chão está mais baixo, sobe com enchimento
    e fecha a beirada com muro de arrimo; onde está mais alto, corta e o corte vira arrimo do lado de fora.
    celulas: [(x, z)]. topo: o bloco de cima (padrão: grama)."""
    topo = topo or S("grass_block", snowy=False)
    enchimento = enchimento or S("dirt")
    dentro = set(celulas)
    for x, z in celulas:
        g = o.g(x, z)
        beirada = any((x + dx, z + dz) not in dentro for dx, dz in DIRS.values())
        for yy in range(g + 1, y):
            m = arrimo if (beirada and arrimo is not None) else enchimento
            o.por(x, yy, z, m(x, yy, z) if callable(m) else m)
        if g > y:
            _cortar(o, x, z, y)
        o.por(x, y, z, arrimo(x, y, z) if (beirada and g < y and arrimo is not None and callable(arrimo))
              else (arrimo if (beirada and g < y and arrimo is not None) else topo))
        o.chao[(x, z)] = y
    if arrimo is None:
        return
    # o corte: vizinho de fora mais alto que o terreiro ganha a face de pedra
    for x, z in celulas:
        for dx, dz in DIRS.values():
            q = (x + dx, z + dz)
            if q in dentro:
                continue
            gq = o.g(*q)
            for yy in range(y + 1, gq + 1):
                o.por(q[0], yy, q[1], arrimo(q[0], yy, q[1]) if callable(arrimo) else arrimo)
                o.terreno.pop((q[0], yy, q[1]), None)


def escada_de_terreno(o: Obra, x, z, para: str, y_de: int, material="stone_brick", largura=1, max_passos=12,
                      soleira=False):
    """Degraus que descem do nível y_de (o y do bloco do piso de onde se sai) seguindo o chão, para o lado `para`.
    O primeiro degrau fica no próprio nível do piso (a soleira sobe 0,5 e depois 0,5, nunca 1 bloco), os outros
    descem um a um. `soleira`: o primeiro degrau é uma laje, não uma escada (diante de uma porta: a porta não abre
    direto sobre escada). Para quando chega ao chão. Devolve a última célula."""
    dx, dz = DIRS[para]
    ex, ez = (abs(dz), abs(dx))                       # ao longo da largura
    y = y_de
    cx, cz = x, z
    for n in range(max_passos):
        cx, cz = cx + dx, cz + dz
        g = o.g(cx, cz)
        if g >= y:
            break
        for i in range(largura):
            px, pz = cx + ex * i, cz + ez * i
            if soleira and n == 0:
                o.por(px, y, pz, S(f"{material}_slab", type="bottom", waterlogged=False))
            else:
                o.por(px, y, pz, S(f"{material}_stairs", facing=OPOSTO[para], half="bottom", shape="straight",
                                   waterlogged=False))
            for yy in range(o.g(px, pz) + 1, y):
                o.por(px, yy, pz, S(_cheio(material)))
            o.chao[(px, pz)] = y
        if g >= y - 1:
            break
        y -= 1
    return cx, cz


def estacas(o: Obra, pontos, y_topo, material=None, ate=None):
    """Esteios que descem do piso até o chão (ou o leito): palafita, varanda sobre o barranco."""
    material = material or S("stripped_spruce_log", axis="y")
    for x, z in pontos:
        fim = o.g(x, z) if ate is None else ate
        for y in range(fim + 1, y_topo + 1):
            o.por(x, y, z, material)


def _cheio(fam):
    return {"stone_brick": "stone_bricks", "cobblestone": "cobblestone", "mossy_cobblestone": "mossy_cobblestone",
            "spruce": "spruce_planks", "andesite": "andesite"}.get(fam, fam)
