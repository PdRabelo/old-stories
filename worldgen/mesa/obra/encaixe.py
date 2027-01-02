"""Encaixe no terreno: a construção assenta no chão do lugar em vez de num platô.

O terreno de teste (`terreno_de_teste`) é só para o olho: um pedaço de encosta em volta da obra, para julgar o
encaixe já no E2. Ele não vai no template. As peças de encaixe (fundação, patamar, escada, estacas) vão: elas
leem o chão por `o.g(x, z)` e, quando a obra for posta no mapa do E3, o mesmo arquivo lê o chão de verdade.
"""

from __future__ import annotations

from osw.build.shapes import is_full

from .kit import AR, DIRS, OPOSTO, Obra, S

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


def agua_de_teste(o: Obra, nivel: int, so=None):
    """Enche de água o terreno de teste até `nivel` (y local) nas colunas mais baixas que ele (ou nas de `so`), e diz ao assento
    onde a obra pede água. O leito pintado é só da bancada: no lugar, o leito é o de lá."""
    agua = {c for c, y in o.chao_teste.items() if y < nivel} if so is None else set(so)
    o.nivel_agua, o.agua = nivel, agua
    for (x, z), g in o.chao.items():
        if (x, z) in agua and g < nivel:
            if LUGAR is None:
                o.terreno[x, g, z] = S("gravel") if o.ruido("leito_de_teste", x, z, 3.0) > 0.5 else S("mud")
            for y in range(g + 1, nivel + 1):
                o.terreno[x, y, z] = S("water", level=0)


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
    celulas: [(x, z)]. topo: o bloco de cima (padrão: grama); os três materiais podem ser f(x, y, z)."""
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
              else (arrimo if (beirada and g < y and arrimo is not None) else topo(x, y, z) if callable(topo) else topo))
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
        if g >= y - 1 and o.g(cx + dx, cz + dz) >= y - 1:        # o chão já está a um passo aqui e na célula seguinte; se ela cai, a escada continua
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


APAGA = ("candle", "campfire")                       # com água dentro, a chama morre: quem põe na água decide


DENTRO_DAGUA = ("minecraft:water", "minecraft:kelp", "minecraft:kelp_plant", "minecraft:seagrass", "minecraft:tall_seagrass")
RELVA = ("minecraft:grass_block", "minecraft:podzol", "minecraft:mycelium")


def molhar(blocos: dict, agua) -> int:
    """Dá água às peças que não enchem o bloco e estão dentro d'água (`agua(p)`: ali, sem a obra, é água). Sem isto cada uma
    abre uma bolha de ar, e a grama fica verde no fundo do rio. Fica seca a que tem ar da obra ao lado ou embaixo (o casco de um barco): molhada, ela vazaria."""
    def tem_agua(q):
        s = blocos.get(q)
        return agua(q) if s is None else s.name in DENTRO_DAGUA or s.get("waterlogged") == "true"
    from .inspetor import _da_forja
    da_forja, muda = _da_forja("waterlog"), {}
    for p, s in blocos.items():
        seco = s.get("waterlogged") == "false" or s.get("waterlogged") is None and s.name in da_forja
        if not seco or not agua(p) or any(k in s.name for k in APAGA):
            continue
        x, y, z = p
        lados = [(x + dx, y, z + dz) for dx, dz in DIRS.values()]
        seca = any((q := blocos.get(v)) is not None and q.name == AR and agua(v) for v in [*lados, (x, y - 1, z)])
        if not seca and any(tem_agua(v) for v in [*lados, (x, y + 1, z)]):
            muda[p] = s.with_(waterlogged=True)
    for (x, y, z), s in blocos.items():                         # e a grama, que debaixo d'água não nasce: vira o barro do leito
        if s.name in RELVA and y < 400 and tem_agua((x, y + 1, z)):
            k = (x * 73856093 ^ y * 19349663 ^ z * 83492791) % 10
            muda[x, y, z] = S("dirt" if k < 5 else "mud" if k < 8 else "gravel")
    blocos.update(muda)
    return len(muda)


def rejunte(o: Obra, ate: int = 2) -> int:
    """Fecha com terra a vala que sobra entre uma parede e o barranco: a coluna aberta com parede de um lado e chão mais alto
    do outro, a até `ate` blocos de cada um. Sobe até o mais baixo dos dois, e só enquanto a parede for maciça (porta e
    janela seguem livres). Poça presa na vala também some. Depois fecha os `buracos` que sobraram no piso. Rode no fim da obra, quando ela encosta em
    encosta. Devolve quantas colunas subiu."""
    feito = {(x, z) for (x, y, z), s in o.b.items() if s.name != AR}
    beira = {(x + i, z + k) for x, z in feito for i in range(-ate, ate + 1) for k in range(-ate, ate + 1)} - feito
    cheio = lambda x, y, z: (s := o.b.get((x, y, z))) is not None and is_full(s)
    sobe, parede = {}, {}
    for x, z in sorted(beira):
        g = o.g(x, z)
        for dx, dz in DIRS.values():
            p = next((k for k in range(1, ate + 1) if (x + k * dx, z + k * dz) in feito), None)
            if p is None:
                continue
            w, topo = (x + p * dx, z + p * dz), g
            while cheio(w[0], topo + 1, w[1]):
                topo += 1
            s = o.b.get((w[0], topo + 1, w[1]))
            topo += topo > g and s is not None and s.name.endswith("_slab")       # a cabeça do muro
            altos = [o.g(x - k * dx, z - k * dz) for k in range(1, ate + 1) if (x - k * dx, z - k * dz) not in feito]
            alvo = min(topo, max(altos, default=g))
            if alvo > sobe.get((x, z), g):
                sobe[x, z], parede[x, z] = alvo, w
    for c in sorted(sobe):                                                   # com três lados abertos não se fecha vala nenhuma: sobra um cubo de terra encostado na parede. Um degrau a menos já basta
        y = sobe[c]
        if sum(not cheio(c[0] + i, y, c[1] + k) and y > o.g(c[0] + i, c[1] + k) and y > sobe.get((c[0] + i, c[1] + k), y - 1) for i, k in DIRS.values()) >= 3 and y > o.g(*c) + 1:
            sobe[c] = y - 1
    sobe = {c: y for c, y in sobe.items() if y > o.g(*c)}
    fechado = lambda x, y, z: cheio(x, y, z) or y <= o.g(x, z) or y <= sobe.get((x, z), y - 1)
    for (x, z), alvo in sobe.items():
        w = parede[x, z]
        for y in range(o.g(x, z) + 1, alvo + 1):
            s = S("grass_block", snowy=False) if y == alvo else S("dirt")
            if not all(fechado(x + i, y, z + k) for i, k in DIRS.values()):        # o lado que se vê continua a parede: terra nua em pé não se segura
                s = next((v for h in (y, y - 1, y + 1) if (v := o.b.get((w[0], h, w[1]))) is not None and is_full(v)), s) if y < alvo or alvo - o.g(x, z) > 1 else s
            o.por(x, y, z, s)
        o.chao[(x, z)] = alvo
    n = len(sobe) + buracos(o)
    vestir_quinas(o)
    return n


def vestir_quinas(o: Obra) -> int:
    """O degrau que a obra abriu ou aterrou nasce depois das `quebras` do chao.yaml, e o lado do bloco de grama é terra crua. Onde o lugar tem musgo na pele, a grama e a
    terra com o lado à mostra viram musgo, em volta da obra e uma coluna além. Devolve quantos blocos."""
    from .inspetor import passavel
    b = {**o.terreno, **o.b}
    curto = lambda p: (s := b.get(p)) is not None and s.name.split(":")[-1] or ""
    vazio = lambda p: (p[0], p[2]) in o.chao and o.g(p[0], p[2]) < p[1] and "water" not in curto(p) and (not curto(p) or passavel(curto(p)))
    pes = {(x, z) for x, _, z in o.b}
    musgo = {(x, z) for (x, _, z), s in o.terreno.items() if s.name.endswith(":moss_block")}
    n = 0
    for x, z in sorted(pes | {(x + i, z + j) for x, z in pes for i, j in DIRS.values()}):
        if not any((x + i, z + j) in musgo for i in range(-3, 4) for j in range(-3, 4)):
            continue
        g = o.g(x, z)
        for y in range(g, g - 4, -1):
            lado = [(x + i, y, z + j) for i, j in DIRS.values()]
            if curto((x, y, z)) not in ("grass_block", "dirt") or not any(vazio(q) for q in lado):
                break
            o.por(x, y, z, S("moss_block"))
            n += 1
    return n


PELE = ("grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "moss_block", "mud", "packed_mud", "gravel", "sand", "stone", "andesite", "tuff",
        "mossy_cobblestone", "cobblestone", "sandstone")


def _tem_porta(o: Obra, cols: dict) -> bool:
    """Uma coluna do buraco é vão de porta: piso da obra, parede da obra dos dois lados na altura do corpo e passagem livre para os outros dois."""
    cheio = lambda x, y, z: (s := o.b.get((x, y, z), o.terreno.get((x, y, z)))) is not None and is_full(s)
    for (x, z), y in cols.items():
        fundo = next((yy for yy in range(y, y - 6, -1) if cheio(x, yy, z)), None)
        if fundo is None or fundo > y - 2 or (x, fundo, z) not in o.b:
            continue
        corpo = (fundo + 1, fundo + 2)
        for i, j in ((1, 0), (0, 1)):
            if all((x + k * j, h, z + k * i) in o.b and cheio(x + k * j, h, z + k * i) for k in (1, -1) for h in corpo) \
                    and not any(cheio(x + k * i, h, z + k * j) for k in (1, -1) for h in corpo):
                return True
    return False


def buracos(o: Obra) -> int:
    """O vão em que o pé cai, entre a raiz e a pedra ou entre o barranco e a obra, pela mesma conta da lei do mundo (`mesa/leis.py`, vao): enche até o piso
    mais baixo da beira, com a pele do chão do lado. Por onde a água corre não se enche. Devolve quantas colunas."""
    from mesa.leis import Juiz, Lugar
    if not o.terreno:
        return 0
    n, curto = 0, lambda s: s.name.split(":")[-1]
    for _ in range(3):
        b = {**o.terreno, **o.b}
        achados = Juiz(Lugar.montar(o.terreno, [("obra", {p: s for p, s in o.b.items()})])).buracos()
        mudou = 0
        for _, g in achados:
            cols = {(x, z): y for x, y, z in g}
            if any((s := b.get((x, y - k, z))) is not None and "water" in s.name for (x, z), y in cols.items() for k in range(4)):
                continue
            if _tem_porta(o, cols):                                 # enchê-lo soterra a soleira
                continue
            vale = lambda q: (s := b.get(q)) is not None and curto(s) in PELE
            for (x, z), y in cols.items():
                beira = [(yy, curto(b[x + i, yy, z + j])) for i, j in DIRS.values() if (x + i, z + j) not in cols for yy in [next((h for h in (y, y - 1) if vale((x + i, h, z + j))), None)] if yy is not None]
                topo = min((yy for yy, _ in beira), default=y)
                aberto = lambda h: sum((s := o.b.get((x + i, h, z + j), o.terreno.get((x + i, h, z + j)))) is None or not is_full(s) and h > o.g(x + i, z + j) for i, j in DIRS.values())
                if aberto(topo) >= 3:                               # com três lados abertos o que se fecha vira um cubo de terra em pé: um degrau mais baixo já não é buraco
                    topo -= 1
                pele, miolo = beira[0][1] if beira else "coarse_dirt", S("dirt")
                if not beira:                                       # sem terra do lado, o que tapa é o material de quem cerca: terra em cima da palha era um cubo perdido
                    volta = [s for h in (topo, topo - 1) for i, j in DIRS.values() if (x + i, z + j) not in cols and (s := b.get((x + i, h, z + j))) is not None and is_full(s)]
                    if volta:
                        miolo = max(volta, key=lambda s: (volta.count(s), s.name))
                fundo = next((yy for yy in range(topo, topo - 6, -1) if (s := b.get((x, yy, z))) is not None and is_full(s)), None)
                rocha = [q for i, j in DIRS.values() for h in (topo, topo - 1) if (q := (x + i, h, z + j)) in o.rochedo and o.cheio(*q)]
                if rocha and not (beira and pele in ("grass_block", "moss_block") and topo - (fundo or -99) <= 2):        # fresta de pedra: cai-se nela e não se sai
                    if fundo is None or topo - fundo > 2:
                        fundo = max(fundo if fundo is not None else -99, topo - 3)
                    pele_ = o.b[rocha[0]]
                    for yy in range(fundo + 1, topo + 1):
                        o.por(x, yy, z, pele_)
                        o.rochedo.add((x, yy, z))
                    for yy in (topo + 1, topo + 2):
                        if not o.cheio(x, yy, z):
                            o.ar(x, yy, z)
                    o.chao[x, z] = max(topo, o.g(x, z))
                    mudou += 1
                    continue
                if fundo is None:                                   # por baixo é vão livre (beiral, ponte): não é buraco de chão
                    continue
                if not beira and topo - fundo > 2:                  # nenhuma terra do lado e fundura de telhado: a falha é da obra, e enchê-la daria um pilar de terra
                    continue
                for yy in range(fundo + 1, topo + 1):
                    o.por(x, yy, z, miolo if miolo.name != "minecraft:dirt" or yy < topo else S("grass_block", snowy=False) if pele == "grass_block" else S(pele))
                for yy in (topo + 1, topo + 2):                     # o que crescia no fundo não fica enterrado nem boiando
                    if not o.cheio(x, yy, z):
                        o.ar(x, yy, z)
                o.chao[x, z] = max(topo, o.g(x, z))
                mudou += topo > fundo
        if not mudou:
            break
        n += mudou
    return n


def _cheio(fam):
    return {"stone_brick": "stone_bricks", "cobblestone": "cobblestone", "mossy_cobblestone": "mossy_cobblestone",
            "spruce": "spruce_planks", "andesite": "andesite"}.get(fam, fam)
