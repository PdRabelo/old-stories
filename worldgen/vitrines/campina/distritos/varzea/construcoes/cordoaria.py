"""A Cordoaria: uma casa comprida que dobra com a rua, com a cumeeira frouxa como corda entre dois postes.

Ficha: corda precisa de comprimento. Por isso o térreo é um corredor só, aberto para a rua, onde Sereveth anda de costas torcendo fio; e nem assim coube: a
corda sai pela empena do sul e vai até a roda do quintal. A moradia fica em pé na ponta do norte. No alto dela há uma porta que dá para o ar: era a da
varanda. Ele a fez com as próprias mãos e, quando se separaram, serrou as três vigas e levou-a embora. Ela pregou a porta e não refez o reboco, que ficou
claro onde a varanda fazia sombra.

Silhueta: a linha do telhado cede no meio e sobe nas duas pontas; a do norte é uma cabeça alta com a chaminé, a do sul uma empena com a polia de içar fardo.
Planta: uma espinha em arco que acompanha a rua. Para a rua, um pórtico sem parede; para o lago, a parede com os teares, em cima de um pé de pedra.

Coordenadas: x leste, z sul, y=0 o piso. A rua passa a leste. O norte é z=-9, o sul z=8.
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra import mobilia as mb
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import escada_de_terreno, patamar, rejunte
from mesa.obra.forma import Cobertura, Espinha, Planta, firmar, quilha, sino, testeira
from mesa.obra.kit import F, Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.mobilia import Canto
from mesa.obra.modulos import chamine, escada_reta
from mesa.obra.telhado import Telhado

CABECA = 0.46                                       # até onde vai a moradia, na espinha
ANDAR = 4                                           # o piso de cima
TOCOS = (-8, -5, -2)                                # as três vigas serradas: a varanda da casa do balseiro tem o mesmo vão
FIO = 3                                             # em que x a corda grande está esticada

VISTAS = {
    "rua": dict(olho=[9, 1.9, 13], alvo=[2, 3.6, -2], fov=72),
    "norte": dict(olho=[14, 2.4, -17], alvo=[3, 4.4, -3], fov=66),
    "frente": dict(olho=[19, 2.6, -4], alvo=[4, 4.0, -2], fov=74),
    "lago": dict(olho=[-15, 0.4, -6], alvo=[2, 3.6, -1], fov=66),
    "alto": dict(olho=[20, 14, 14], alvo=[2, 2.6, -1], fov=50),
    "noite": dict(olho=[9, 1.9, 13], alvo=[2, 3.6, -2], fov=72, noite=True),
    "corredor": dict(olho=[2.2, 2.7, 7.4], alvo=[3.6, 1.9, -5], fov=84),
    "moradia": dict(olho=[6.6, 7.0, -3.2], alvo=[3.4, 6.0, -7], fov=92),
}


def construir() -> Obra:
    o = Obra("cordoaria")
    L = no_lugar(o, piso=66)
    L.vestir(o, -16, 24, -22, 20)
    o.frente = "leste"
    o.pisos = [1, ANDAR + 1]
    o.comodo("moradia", 2, ANDAR + 1, -8, 7, ANDAR + 2, -3)

    pedra = mistura(o, {S("cobblestone"): 5, S("mossy_cobblestone"): 3, S("andesite"): 1}, "pedra")
    tora = lambda eixo: S("dark_oak_log", axis=eixo)
    nua = lambda eixo: S("stripped_spruce_log", axis=eixo)
    taboa = lambda x, y, z: S("spruce_planks" if o.ruido("tabua", x, z * 0.3, 1.6) < 0.62 else "oldstories:archipelago_plank")
    reboco, enx = papel("reboco"), papel("enxaimel")

    pontos = [(4.4, -9), (4.4, -5), (3.4, 1), (1.7, 5), (1.3, 8)]
    embaixo = Espinha([(x - 0.5, z) for x, z in pontos], 3.6)
    emcima = Espinha(pontos, lambda t: 4.4 if t < CABECA else 3.5)
    chao = Planta(embaixo.colunas(0.1))
    alto = Planta({c for c in emcima.colunas(0.1) if emcima.local(*c).t <= CABECA})
    leste = lambda P, z: max(x for x, k in P.colunas if k == z)
    oeste = lambda P, z: min(x for x, k in P.colunas if k == z)

    # ================================================================ o telhado: a corda frouxa
    def frouxa(t, lado):
        """A cumeeira sai alta da moradia, cede no meio do corredor e sobe na empena da polia."""
        k = min(1.0, max(0.0, (t - 0.42) / 0.58))
        return 13.0 - 4.9 * min(1.0, k / 0.5) ** 0.85 + 2.9 * max(0.0, (k - 0.5) / 0.5) ** 1.6

    def borda(t, lado):
        s = min(1.0, max(0.0, (t - 0.55) / 0.10))
        return 8.6 - (3.5 if lado < 0 else 3.8) * s * s * (3 - 2 * s)
    cob = Cobertura("palha", emcima, borda, frouxa, perfil=sino, aba=1.0, aba_fim=1.0, telha="oldstories:kingdom_thatch", forro=S("spruce_planks"))
    cob.faixas = [quilha("oldstories:wet_shingle", 0.6, 1), testeira("dark_oak", 1)]
    tel = Telhado()
    tel.juntar(cob)
    tel.assentar(o)
    firmar(o, tel)

    # ================================================================ o pé de pedra e o piso, com o caminho que ela gastou andando de costas
    for x, z in sorted(chao.colunas):
        for y in range(min(o.g(x, z), 0), 0):
            o.por(x, y, z, pedra(x, y, z))
        p = embaixo.local(x, z)
        gasto = x == FIO + 1 and -7 <= z
        o.por(x, 0, z, S("dirt_path") if gasto and o.ruido("gasto", x, z, 2.5) > 0.3 else S("packed_mud") if gasto else taboa(x, 0, z))

    # ================================================================ o térreo: parede para o lago, pórtico para a rua
    norte, sul = min(z for x, z in chao.colunas), max(z for x, z in chao.colunas)
    esteios = [z for z in range(norte, sul + 1) if (z - norte) % 4 == 0 or z == sul]
    for x, z in sorted(chao.parede):
        rua, lago, empena = x == leste(chao, z) or embaixo.local(x, z).lado < 0, embaixo.local(x, z).lado > 0, z in (norte, sul)
        teto = ANDAR if (x, z) in alto.colunas else tel.fundo.get((x, z), ANDAR)
        for y in range(1, teto):
            if empena and z == sul and abs(x - FIO) <= 1 and y <= 3:
                continue                                                                     # por aqui sai a corda
            if rua and not empena:
                if z in esteios and x == leste(chao, z):
                    o.por(x, y, z, tora("y"))
                continue
            if z in esteios and (x == oeste(chao, z) or empena and x == leste(chao, z)):
                o.por(x, y, z, tora("y"))
            else:
                o.por(x, y, z, pedra(x, y, z) if y == 1 else reboco)
    for x, z in sorted(chao.colunas):                                                        # a rua está mais alta que o piso deste lado: o barranco não entra em casa
        for y in range(1, o.g(x, z) + 1):
            if not o.cheio(x, y, z):
                o.ar(x, y, z)
    for z in range(norte + 1, sul):                                                          # a verga do pórtico e os braços
        x = leste(chao, z)
        teto = ANDAR if (x, z) in alto.colunas else tel.fundo.get((x, z), ANDAR)
        if z not in esteios and not o.cheio(x, teto - 1, z):
            o.por(x, teto - 1, z, S("dark_oak_slab", type="top", waterlogged=False))
        for dz, f in ((1, "north"), (-1, "south")):
            if z - dz in esteios and leste(chao, z - dz) == x:
                o.por(x, teto - 1, z, S("dark_oak_stairs", facing=f, half="top", shape="straight", waterlogged=False))

    # ================================================================ a moradia, que passa um bloco para cada lado
    fim = max(z for x, z in alto.colunas)
    for x, z in sorted(alto.colunas):
        o.por(x, ANDAR, z, nua("z") if (x, z) in alto.parede and (x, z) not in chao.colunas else taboa(x, ANDAR, z))

    def parede(x, y, z):
        e, f = x == leste(alto, z), x == oeste(alto, z)
        if (e or f) and z in (-9, fim):
            return nua("y")
        if y == ANDAR + 3:
            return nua("x" if z in (-9, fim) else "z")
        if y > ANDAR + 3 or y == ANDAR + 1 and not e and (x + z) % 4:                       # a tábua cruzada embaixo da janela: parede de sopapo não fica lisa de canto a canto
            return enx
        if e and -8 <= z <= -2:
            return S("smooth_quartz")                           # onde a varanda fazia sombra o reboco ficou novo
        return reboco
    alto.ate_o_telhado(o, tel, ANDAR + 1, parede)
    for x, z in sorted(alto.dentro):
        for y in range(ANDAR + 1, tel.fundo.get((x, z), ANDAR + 1)):
            if o.get(x, y, z) is None:
                o.ar(x, y, z)
    for z in TOCOS:                                                                          # as três vigas serradas, rente
        x = leste(alto, z)
        o.por(x, ANDAR, z, nua("x"))
        o.por(x + 1, ANDAR, z, nua("x"))
    for z in (TOCOS[0], TOCOS[2]):                                                           # e o que ela pendurou nelas
        o.por(leste(alto, z) + 1, ANDAR - 1, z, papel("nepente", face="ceiling", facing="east", look=abs(z) % 3))
    for z in (-1, 3):
        o.por(leste(chao, z) + 1, 2, z, papel("lanterna_parede", face="wall", facing="east"))
    px = leste(alto, -5)                                                                     # a porta que dá para o ar, pregada
    for y, h in ((ANDAR + 1, "lower"), (ANDAR + 2, "upper")):
        o.por(px, y, -5, S("spruce_door", facing="west", half=h, hinge="left", open=False, powered=False))
    o.por(px + 1, ANDAR + 1, -5, S("dark_oak_trapdoor", facing="east", half="bottom", open=True, powered=False, waterlogged=False))
    for z in (-7, -3):
        x = leste(alto, z)
        o.por(x, ANDAR + 2, z, papel("vidro"))
    for z in (-6, -3):
        x = oeste(alto, z)
        o.por(x, ANDAR + 2, z, papel("vidro"))
        o.por(x - 1, ANDAR + 2, z + 1, papel("veneziana", face="wall", facing="west", look=1), so_vazio=True)
        o.por(x - 1, ANDAR + 1, z, papel("floreira", facing="west", part="single"), so_vazio=True)
    for x in (2, 3):
        o.por(x, ANDAR + 2, -9, papel("vidro"))
        o.por(x, ANDAR + 1, -10, papel("floreira", facing="north", part="single"), so_vazio=True)
    for z in (-7, 0, 4):                                                                     # o térreo olha para o lago
        o.por(oeste(chao, z), 2, z, papel("vidro"))
        o.por(oeste(chao, z) - 1, 2, z + 1, papel("veneziana", face="wall", facing="west", look=1 if z else 6), so_vazio=True)

    chamine(o, 5, 6, -9, -9, 1, 14, pedra, estreita=(5, 5, -9, -9, 10))
    topo = max(z for x, z in alto.colunas if x == 2)                                         # a parede do sul da moradia, na linha da escada
    escada_reta(o, 2, 1, topo + 6, "north", andar=ANDAR, comodo=None)
    for z in (topo + 1, topo + 2):                                                           # o patamar diante da porta
        o.por(2, ANDAR, z, S("spruce_planks"))
    for y in range(1, ANDAR):                                                                # e o tabique que fecha a escada por baixo
        for z in range(topo + 1, topo + 7 - y):
            if not o.cheio(2, y, z):
                o.por(2, y, z, S("spruce_planks"))
    for y, h in ((ANDAR + 1, "lower"), (ANDAR + 2, "upper")):
        o.por(2, y, topo, S("spruce_door", facing="north", half=h, hinge="left", open=False, powered=False))

    # ================================================================ a corda grande: nasce na roda do fundo, sai pela empena e acaba na roda do quintal
    FORA = 12
    o.por(4, 2, -8, papel("roda", face="wall", facing="south"))
    for z in range(-7, FORA):
        o.por(FIO, 2, z, papel("corda_balsa", axis="z", part="single"))                    # a da balsa, com o fio vermelho: é a que ela está torcendo agora
        if z in (-7, -2, 4, 9):                                                              # os cavaletes que não a deixam encostar no chão
            for y in range(1 if z <= sul else o.g(FIO, z) + 1, 3):
                o.por(FIO, y, z, S("dark_oak_fence", waterlogged=False))
    for y in range(o.g(FIO, FORA) + 1, 4):
        o.por(FIO, y, FORA, tora("y"))
    o.por(FIO, 4, FORA, S("dark_oak_slab", type="bottom", waterlogged=False))
    o.por(FIO + 1, 2, FORA, papel("roda", face="wall", facing="east"))

    # ================================================================ o térreo mobiliado
    oficio = Canto(o, 2, 1, -4, "east")
    for u, nome in enumerate(("loom", "crafting_table", "loom")):
        oficio.bloco(u, 0, 0, nome, **({} if nome == "crafting_table" else {"olha": "frente"}))
    oficio.papel(3, 0, 0, "cesto", face="floor", look="dois")
    oficio.papel(4, 0, 0, "barril", face="floor")
    o.por(2, 2, -5, S("candle", candles=2, lit=True, waterlogged=False))
    o.por(6, 1, -8, S("hay_block", axis="x"))
    o.por(6, 2, -8, S("hay_block", axis="z"))
    for z in (-4, -3):                                                                       # o balcão, entre dois esteios, virado para a rua
        o.por(leste(chao, z), 1, z, papel("balcao", facing="east", part="single"))
    o.por(leste(chao, -4), 2, -4, papel("cesto", face="floor", look="dois"))
    o.posto("sereveth", leste(chao, -3) - 1, 1, -3, "east")
    o.nota("a oficina (aberta para a rua, fora das contas de cômodo): o chão gasto numa linha só. Ela anda de costas, sempre no mesmo lugar, e a linha continua para fora")
    o.por(leste(chao, -3), 2, -3, papel("rolo_corda", face="floor", facing="east", look="dois"))
    for x, y, z, look in ((6, 3, -8, "rolo"), (3, 1, -7, "rolo"), (oeste(chao, 3) + 1, 1, 3, "dois"), (5, 1, 6, "meada")):
        o.por(x, y, z, papel("rolo_corda", face="floor", facing="south", look=look), so_vazio=True)
    fundo = Canto(o, oeste(chao, 5) + 1, 1, 6, "east")
    fundo.bloco(0, 0, 0, "hay_block", axis="z")
    fundo.papel(0, 1, 0, "cesto", face="floor", look="roupa")
    fundo.papel(1, 0, 0, "barril", face="floor")
    for z in (2, 4):
        o.por(oeste(chao, z) + 2, 1, z, papel("rede_monte", face="floor", facing="east", look=z % 3), so_vazio=True)
    # as meadas prontas pendem do teto, umas compridas, outras pela metade
    for k, (x, z) in enumerate(((2, -7), (6, -6), (5, -7), (1, 4), (0, 5), (4, 5), (1, 7), (4, 3), (0, 6))):
        y = ANDAR - 1 if (x, z) in alto.colunas else tel.fundo.get((x, z), ANDAR) - 1
        for d in range(1 + (k * 5) % 3 // (2 if y < 4 else 1)):
            if y - d >= 2 and not o.cheio(x, y - d, z):
                o.por(x, y - d, z, papel("corda", part="single"))

    # ================================================================ a moradia mobiliada
    with o.em("moradia"):
        h = ANDAR + 1
        mb.lareira(Canto(o, 4, h, -8, "south"), "stone_brick", alto=5)
        mb.cama(Canto(o, 2, h, -5, "east"), "red", arca=True, tapete=None)
        for x in (2, 3):
            o.por(x, ANDAR, -4, S("oldstories:archipelago_plank"))
        mb.cama(Canto(o, 7, h, -4, "west"), "yellow", arca=False, tapete=None)
        for x in (4, 5):
            o.por(x, h, -3, papel("mesa", facing="north", part="single"))
        o.por(4, h + 1, -3, S("candle", candles=2, lit=True, waterlogged=False))
        o.por(6, h, -3, papel("banqueta", facing="west"))
        o.por(2, h, -8, papel("barril", face="floor", facing="south"))
        o.por(3, h, -8, papel("cesto", face="floor", look="roupa"))
        o.por(7, h, -7, papel("cesto", face="floor", look="dois"))
        o.por(7, h, -8, S("hay_block", axis="y"))
        o.vida("a moradia", 5, h, -5, "dormir", "Sereveth e Nym", "no assoalho, ao lado da cama, a marca clara de onde ficava a outra metade", prova=(3, ANDAR, -4))
    mb.lustre(o, 4, h + 4, -6, braco=0)

    # ================================================================ o lado do lago e o do norte: a porta dos fundos, a lenha debaixo do puxado
    fx = oeste(chao, 2)
    for y, h in ((1, "lower"), (2, "upper")):
        o.por(fx, y, 2, S("spruce_door", facing="east", half=h, hinge="left", open=False, powered=False))
    escada_de_terreno(o, fx, 2, "west", 0, material="cobblestone", soleira=True)
    o.por(fx - 1, 2, 1, papel("rolo_corda", face="wall", facing="west", look=1), so_vazio=True)
    nz = norte - 1
    for x in (-1, 4):
        for y in range(o.g(x, nz - 1) + 1, 3):
            o.por(x, y, nz - 1, S("dark_oak_fence", waterlogged=False))
    for x in range(-1, 5):
        o.por(x, 3, nz - 1, S("oldstories:wet_shingle_slab", type="bottom", waterlogged=False))
        o.por(x, 3, nz, S("oldstories:wet_shingle_slab", type="top", waterlogged=False))
        if x in (-1, 4):
            continue
        for k in range(1, 2 + int(2.4 * o.ruido("lenha", x, 0, 1.6))):
            o.por(x, o.g(x, nz) + k, nz, S("spruce_log" if o.acaso("casca", x, k) < 0.6 else "stripped_spruce_log", axis="z"), so_vazio=True)
    o.por(5, o.g(5, nz - 1) + 1, nz - 1, S("stripped_oak_log", axis="y"))                    # o cepo de rachar
    o.por(-1, o.g(-1, nz) + 1, nz, papel("barril", face="floor", facing="north"), so_vazio=True)

    # ================================================================ a empena do sul: a viga com a polia, e o fardo que ficou no ar
    y = min(tel.fundo.get((x, sul + 1), 99) for x in (1, 2)) - 1
    y = max(5, min(y, 8))
    for z in (sul, sul + 1, sul + 2):
        o.por(1, y, z, nua("z"))
    o.por(1, y - 1, sul + 2, S("chain", axis="y", waterlogged=False))
    o.por(1, y - 2, sul + 2, S("hay_block", axis="x"))

    # ================================================================ o quintal: as tinas, o carretel que virou mesa
    for x, z, meio in ((-1, 10, "water"), (-2, 12, "water"), (-2, 11, "empty")):
        o.por(x, o.g(x, z) + 1, z, F("quench_barrel", facing="south", medium=meio))
    o.por(1, o.g(1, 11) + 1, 11, S("hay_block", axis="x"))
    g = o.g(6, 9)
    o.por(6, g + 1, 9, nua("y"))
    o.por(6, g + 2, 9, papel("roda", face="lying", facing="north"))
    for x, z, f in ((5, 10, "east"), (7, 8, "west")):
        if not o.cheio(x, o.g(x, z) + 1, z):
            o.por(x, o.g(x, z) + 1, z, papel("banqueta", facing=f))
    o.posto("nym", 1, o.g(1, 9) + 1, 9, "south")

    # ================================================================ as cordas de gancho a gancho, por cima da rua
    for z, y, longe in ((-7, 7, 16), (-3, 7, 15), (2, 6, 14)):
        x0 = max(x for x in range(0, 12) if o.cheio(x, y, z)) + 1
        for x in range(x0, longe):                                                           # numa delas, de folga, a roupa das duas
            o.por(x, y, z, papel("varal", face="ceiling", facing="south", look=(x * 3) % 5) if z == -7 and x > x0 else papel("corda_esticada", axis="x", part="single"), so_vazio=True)
        chao_ = o.g(longe, z)
        for yy in range(chao_ + 1, y + 1):
            o.por(longe, yy, z, nua("y") if yy == chao_ + 1 else S("oldstories:archipelago_plank_fence", waterlogged=False))
    dg.musgo_na_base(o, ate_y=0, chance=0.3)
    dg.mato_no_pe(o, [(oeste(chao, z) - 1, z) for z in range(-9, 9)], chance=0.4)
    chave = f"porta:{px},{ANDAR + 1},-5:east"
    o.aceitar(chave + ":persiana", "a tábua pregada na porta é a história dela: dava para a varanda que o balseiro levou")
    for k in ("perto", "chao"):
        o.aceitar(f"{chave}:{k}", "a porta dá para o ar de propósito, e está pregada: por ela não se passa")
    arrematar(o, guarda="dark_oak_fence")
    rejunte(o)
    for z in (6, 7):                                                                         # aqui a copa do salgueiro pequeno já encostava: o beiral para antes
        o.tirar(-3, 4, z)
    return o
