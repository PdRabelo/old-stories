"""A Taverna do Casco: a balsa antiga que a cheia largou emborcada, com paredes por baixo.

Ficha: a mesma cheia que parou o barco dos achados no lago largou a balsa velha aqui em cima, de quilha para o céu. Miravel levantou paredes por baixo
do que sobrou inteiro. A proa não sobrou: perdeu a tábua e ficou só o cavername, e é embaixo dessas costelas, no meio da rua, que se bebe no verão. Na
parede da boca fica o quadro da Guilda. A altura do casco é até onde a água subiu.

Silhueta: de longe, um dorso chato e musgoso que acaba em costelas nuas do lado da rua, com uma chaminé de pedra furando o casco junto da quilha.
Planta: o barranco cai para o norte. Do lado do salgueiro o piso é o chão; do lado da estrada a casa tem uma adega de pedra, com porta para a carroça.

Coordenadas: x leste, z sul, y=0 o piso. A quilha corre de x=-15 (a rua) a x=14. O casco é torto: a borda do sul está dois blocos mais alta que a do norte.
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra import mobilia as mb
from mesa.obra.arremate import arrematar
from mesa.obra import natureza as nt
from mesa.obra.encaixe import patamar, rejunte
from mesa.obra.forma import Cobertura, Espinha, Faixa, Planta, firmar, mansarda, quilha
from mesa.obra.kit import F, Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.mobilia import Canto
from mesa.obra.modulos import chamine, escada_reta
from mesa.obra.telhado import Telhado, cheio

X0, X1 = -15, 14
BOCA, FUNDO = -4, 11                                # a parede da boca e a do fundo
SOTAO = 5
ADEGA = -4                                          # o piso da adega
COSTELAS = (-15, -11, -7)
RASGO = {(-13, -2), (-12, -2), (-12, -3), (-13, -3), (-13, -4), (-12, -4)}      # onde o vento já levou o pano
BR = dict(shape="straight", waterlogged=False)
CINTA, COSTADO, RISCO, MUSGO = "dark_oak", "spruce", "warped", "oldstories:moss_roof"
VELA = ("oldstories:sail_cloth", "mangrove")         # a mesma listra do guarda-sol que ela leva para o mercado
OSSO = "oldstories:archipelago_plank"                # a costela que o sol desbotou: clara, para se contar uma a uma contra o casco escuro

VISTAS = {
    "rua": dict(olho=[-23, 1.9, 9], alvo=[-7, 4.2, 0], fov=66),
    "estrada": dict(olho=[-13, -0.6, -17], alvo=[0, 3.2, -2], fov=66),
    "salgueiro": dict(olho=[4, 2.8, 16], alvo=[-3, 4.4, 0], fov=70),
    "costelas": dict(olho=[-15.5, 1.7, 3.5], alvo=[-4, 3.6, -0.5], fov=78),
    "alto": dict(olho=[-24, 22, 20], alvo=[-2, 3.5, 0], fov=52),
    "noite": dict(olho=[-24, 1.9, 5], alvo=[-7, 4.2, 0], fov=66, noite=True),
    "guilda": dict(olho=[-9.5, 2.7, 0.2], alvo=[-7, 2.0, -5], fov=82),
    "salao": dict(olho=[-2.4, 2.7, 3.4], alvo=[5, 2.2, -1.5], fov=86),
}


def _ponta(t):
    return abs(2 * t - 1)


def _meia(t):
    return 6.4 - 2.3 * _ponta(t) ** 5


def _base(t, lado):
    """A borda da balsa, virada: no barco ela sobe nas pontas, aqui ela desce. E o casco pende para o norte."""
    return (4.7 if lado > 0 else 2.7) - 1.1 * _ponta(t) ** 3


def _crista(t, lado):
    return 11.3 - 5.4 * max(0.0, (_ponta(t) - 0.58) / 0.42) ** 1.9


def construir() -> Obra:
    o = Obra("taverna_do_casco")
    L = no_lugar(o, piso=67)
    L.vestir(o, -30, 24, -18, 20)
    o.frente = "oeste"
    o.pisos = [1, SOTAO + 1]
    o.comodo("adega", -3, ADEGA + 1, -4, 4, -1, -1)
    o.comodo("salao", -3, 1, -4, 4, 4, 4)
    o.comodo("cozinha", 7, 1, -3, 10, 4, 3)
    o.comodo("sotao", 0, SOTAO + 1, -3, 4, SOTAO + 2, 2)
    o.comodo("quarto", 7, SOTAO + 1, -2, 10, SOTAO + 1, 2)

    pedra = mistura(o, {S("cobblestone"): 5, S("mossy_cobblestone"): 3, S("stone_bricks"): 2}, "pedra")
    tora = lambda eixo: S("dark_oak_log", axis=eixo)
    nua = lambda eixo: S("stripped_dark_oak_log", axis=eixo)
    taboa = lambda x, y, z: S("spruce_planks" if o.ruido("tabua", x * 0.3, z, 1.6) < 0.66 else "oak_planks")
    reboco, enx = papel("reboco"), papel("enxaimel")

    casco = Espinha([(X0, 0), (X1, 0)], _meia)
    miolo = Espinha([(X0, 0), (X1, 0)], lambda t: _meia(t) - 1.25)
    corpo = Planta({(x, z) for x, z in miolo.colunas(0) if BOCA <= x <= FUNDO})

    # ================================================================ o casco
    cob = Cobertura("casco", casco, _base, _crista, perfil=lambda u: mansarda(u, 0.42, 0.74), aba=1.0, aba_fim=0.6, forro=S("spruce_planks"))

    quebra = lambda z: BOCA - 1 - round(2.4 * o.ruido("quebra", z, 0, 1.7))                  # onde a tábua acaba, cada uma num ponto

    def fiada(x, z, p, u):
        """A tábua corre de ponta a ponta: borda de breu, costado, a faixa pintada, e o fundo, que o musgo tomou."""
        if x < quebra(z):
            return OSSO if x in COSTELAS or not z else VELA[(z + 20) // 2 % 2]
        if u < 0.10:
            return CINTA
        if u < 0.27:
            return COSTADO
        if u < 0.36:
            return RISCO if o.ruido("tinta", x, z, 2.8) > 0.34 else COSTADO
        return MUSGO if o.ruido("musgo", x, z * 1.6, 4.5) > 0.36 else COSTADO
    cob._telha = fiada
    patim = Faixa(lambda p, u: 2.4 <= p.d <= 3.4 and 0.10 < p.t < 0.93 and p.x >= quebra(p.z), CINTA, 1)     # os patins do fundo chato, que corriam na pedra do vau
    cob.faixas = [patim, Faixa(lambda p, u: p.beira > 0 and p.x >= quebra(p.z), CINTA, 0), quilha(CINTA, 0.6, 2)]
    tel = Telhado()
    tel.juntar(cob)

    # onde a tábua acabou fica o cavername: só as costelas, a quilha e a borda que amarra os pés delas
    def vela(x, z):
        """A vela velha, amarrada de costela a costela por cima das mesas. Só o osso nu lia como telhado de obra parada (duas críticas cegas)."""
        return COSTELAS[0] < x and -3 - round(1.6 * o.ruido("vela", x, 1, 2.2)) <= z <= 3 + round(1.8 * o.ruido("vela", x, 9, 2.2)) and (x, z) not in RASGO

    def resta(x, z):
        if z == 0:
            return True
        if x not in COSTELAS:
            if vela(x, z):
                return True
            return (x, z) in ((-10, 1), (-9, 1), (-8, 1), (-10, -2), (-9, -2), (-8, -2))           # a tábua que ficou presa de uma costela a outra
        return not (x == COSTELAS[1] and z < -2)                                               # a que partiu
    nu = {(x, z) for x in range(X0 - 2, BOCA + 1) for z in range(-9, 10) if x < quebra(z) and not resta(x, z)}
    tel.excluir(nu)
    aberto = lambda x, z: x < quebra(z)
    tel.assentar(o)
    firmar(o, tel)
    pes = []
    for x in COSTELAS:                                                                       # da costela fica só o arco, sem o forro por baixo
        zs = [z for a, z in tel.peca if a == x and aberto(x, z) and z]
        for z in zs:
            fora = z + (1 if z > 0 else -1)
            pe = min(tel.peca[x, z], tel.peca[x, fora]) if (x, fora) in tel.peca else tel.peca[x, z]
            for y in range(tel.fundo[x, z], pe):
                o.tirar(x, y, z)
            tel.fundo[x, z] = pe
        pes += [(x, z) for z in ({min(zs), max(zs)} if x != COSTELAS[1] else {max(zs)})]
    pano_ = lambda z: VELA[(z + 20) // 2 % 2]
    for x, z in sorted(tel.peca):                                                            # o pano é uma camada só; com o forro do casco por baixo era parede branca
        if aberto(x, z) and z and x not in COSTELAS and vela(x, z):
            pe = min(tel.peca[x, z], tel.peca.get((x, z + (1 if z > 0 else -1)), tel.peca[x, z]))
            for y in range(tel.fundo[x, z], pe):
                o.tirar(x, y, z)
            tel.fundo[x, z] = pe
            for y in range(pe, tel.peca[x, z] + 1):
                if (s := o.get(x, y, z)) is not None and s.name == "minecraft:spruce_planks":
                    o.por(x, y, z, S(pano_(z) + ("" if ":" in pano_(z) else "_planks")))
    ponta = min(x for x, z in tel.fundo if z == 0)
    for y in range(o.g(ponta, 0) + 1, tel.fundo[ponta, 0]):                                  # a roda de proa, fincada na rua
        o.por(ponta, y, 0, S("dark_oak_log", axis="y"))

    # ================================================================ o chão: o terraço da rua e o corpo
    terraco = {(x, z) for x in range(X0 - 2, BOCA) for z in range(-6, 8) if casco.local(x, z).beira <= 0.9 + 1.4 * o.ruido("beira", x, z, 3) and casco.local(x, z).fim <= 1.6}
    baixo = {c for c in terraco if o.g(*c) < 0}
    patamar(o, sorted(terraco), 0, topo=S("spruce_planks"), arrimo=pedra, enchimento=S("dirt"))
    for x, z in sorted(terraco):
        o.por(x, 0, z, taboa(x, 0, z) if o.ruido("gasto", x, z, 2.4) < 0.75 or (x, z) in baixo else S("packed_mud"))
    for x, z in pes:                                                                         # o pé da costela desce até o chão
        for y in range(o.g(x, z) + 1, tel.fundo[x, z]):
            o.por(x, y, z, S(OSSO))
    for x, z in sorted(corpo.colunas):
        adega = -4 <= x <= 5 and -5 <= z <= 0
        for y in range(min(o.g(x, z), ADEGA if adega else 99), 0):
            o.por(x, y, z, pedra(x, y, z), comodo=o.comodo_em(x, y, z) if not (-3 <= x <= 4 and -4 <= z <= -1 and y > ADEGA) else None) \
                if not (-3 <= x <= 4 and -4 <= z <= -1 and y > ADEGA) else o.ar(x, y, z)
        o.por(x, 0, z, taboa(x, 0, z))

    # ================================================================ as paredes
    def parede(x, y, z):
        if y == 1:
            return pedra(x, y, z)
        if y in (4, 5):
            return nua("z" if x in (BOCA, FUNDO) else "x") if y == 4 else reboco
        canto = (x in (BOCA, FUNDO) and abs(z) >= 4) or (abs(z) >= 4 and x % 4 == 2)
        return nua("y") if canto else enx if y > 5 else reboco
    corpo.ate_o_telhado(o, tel, 1, parede)
    for x, z in sorted(corpo.dentro):                                                        # a cortina do salgueiro não entra em casa
        for y in range(1, tel.fundo.get((x, z), 1)):
            if o.get(x, y, z) is None:
                o.ar(x, y, z)

    # a boca: a porta dupla, as duas janelas e o vitral do sótão
    for z, lado in ((0, "left"), (1, "right")):
        for y, h in ((1, "lower"), (2, "upper")):
            o.por(BOCA, y, z, S("dark_oak_door", facing="east", half=h, hinge=lado, open=False, powered=False))
    for z in (-1, 2):
        for y in (1, 2, 3):
            o.por(BOCA, y, z, nua("y"))
    for z in (0, 1):
        o.por(BOCA, 3, z, nua("z"))
    for z in (-3, 4):
        o.por(BOCA, 2, z, papel("vidro"))
        o.por(BOCA, 3, z, papel("vidro"))
    for y, zs in ((6, (-1, 0, 1)), (7, (-1, 0, 1)), (8, (0,))):
        for z in zs:
            o.por(BOCA, y, z, papel("vitral"))
    o.por(BOCA - 1, 4, 2, F("tavern_sign", face="wall", facing="west"))
    o.por(BOCA - 1, 3, -1, papel("lanterna_parede", face="wall", facing="west"))

    # sul: três janelas com veneziana e o banco debaixo da aba; norte: duas pequenas por cima da adega
    sul = {x: max(z for a, z in corpo.parede if a == x) for x in range(BOCA + 1, FUNDO)}
    norte = {x: min(z for a, z in corpo.parede if a == x) for x in range(BOCA + 1, FUNDO)}
    for x in (-2, 1, 4):
        for y in (2, 3):
            o.por(x, y, sul[x], papel("vidro"))
            o.por(x + 1, y, sul[x] + 1, papel("veneziana", face="wall", facing="south", look=3 if y == 3 else 2), so_vazio=True)
    for x in (8, 9):
        o.por(x, 2, sul[x], papel("vidro"))
    for x in (-1, 2, 8):
        o.por(x, 2, norte[x], papel("vidro"))

    # ================================================================ a chaminé, que fura o casco junto da quilha
    chamine(o, 5, 6, -1, 1, 1, 15, pedra, estreita=(5, 6, -1, 0, 12))
    for x, z in sorted(corpo.dentro):                                                        # a parede da cozinha, e a do quarto por cima dela
        if x == 6 and abs(z) > 1:
            for y in range(1, tel.fundo[x, z]):
                if z == -2 and y in (1, 2, SOTAO + 1, SOTAO + 2):
                    o.ar(x, y, z)
                else:
                    o.por(x, y, z, nua("z") if y in (4, SOTAO) else reboco)

    # ================================================================ o sótão: uma galeria que olha para o salão
    galeria = {(x, z) for x, z in corpo.dentro if x >= 0 and not (x <= 4 and z >= 3) and not (x in (5, 6) and abs(z) <= 1)}
    for x, z in sorted(galeria):
        if x != 6 or abs(z) <= 1:
            o.por(x, SOTAO, z, nua("z") if x == 0 else nua("x") if z == 2 and x <= 4 else taboa(x, SOTAO, z))
    escada_reta(o, 0, 1, 3, "east", andar=SOTAO, comodo="salao", material="spruce")
    for y in range(1, SOTAO):
        o.por(0, y, 2, nua("y"), comodo="salao")
    for x in range(1, 5):                                                                    # a escada é fechada por baixo
        for y in range(1, x + 1):
            if not o.cheio(x, y, 3):
                o.por(x, y, 3, S("spruce_planks"), comodo="salao")

    # ================================================================ o salão
    with o.em("salao"):
        mb.lareira(Canto(o, 4, 1, -1, "west"), "stone_brick", alto=4)
        for x in range(-2, 3):                                                               # o balcão, com o corredor da Miravel atrás
            o.por(x, 1, -2, papel("balcao", facing="south", part="single"))
        fundo = Canto(o, -3, 1, -4, "south")
        for u in (0, 1, 3, 4):
            fundo.papel(u, 0, 0, "barril_cerveja" if u != 3 else "barril", face="floor")
        for u in (0, 1, 3, 4, 6):
            fundo.papel(u, 2, 0, "prateleira_garrafas", part="single")
        fundo.papel(6, 0, 0, "cesto", face="floor", look="fundo")
        o.por(1, 2, -2, S("flower_pot"))
        o.por(-2, 2, -2, S("candle", candles=3, lit=True, waterlogged=False))
        for x in (-1, 1):
            o.por(x, 1, -1, papel("banqueta", facing="north"))
        mesa = mb.mesa_posta(Canto(o, -2, 1, 0, "south"), 3, n=1)
        o.por(3, 1, 1, papel("mesa", facing="west", part="single"))
        o.por(3, 2, 1, S("candle", candles=1, lit=True, waterlogged=False))
        o.por(2, 1, 1, papel("banqueta", facing="east"))
        o.por(-3, 1, 4, papel("barril", face="floor", facing="north"))
        o.por(-2, 1, 4, papel("cesto", face="floor", look="peixe"))
        for x in (1, 2, 3):                                                                  # debaixo da escada
            o.por(x, 1, 4, papel("barril" if x != 2 else "cesto", face="lying" if x == 3 else "floor", facing="north", look=5))
        for z in (3, 4):
            o.por(-3, 4, z, S("light_gray_wall_banner", facing="east")) if z == 3 else None
        o.por(4, 1, 3, papel("barril", face="floor", facing="west"), so_vazio=True)
        o.por(3, 4, 0, S("potted_fern"))
        for z in (-1, 1):
            o.por(3, 4, z, S("candle", candles=1, lit=True, waterlogged=False))
            o.por(4, 4, z, pedra(4, 4, z))
        o.vida("o salão", 0, 1, 1, "comer", "quem atravessa o rio", "o banco de dois lugares em que se senta um só: o balseiro janta fiado, sempre na mesma ponta", prova=(3, 2, 1),
               area=lambda x, z: -3 <= x <= 5 and z >= -1)
        o.vida("o balcão", -1, 1, -3, "vender", "Miravel", "a vela acesa na ponta do balcão de dia: ela fecha quando a vela acaba", prova=(-2, 2, -2), area=lambda x, z: -3 <= x <= 5 and z < -1)
        o.posto("miravel", 0, 1, -3, "south")
    mb.lustre(o, -2, 5, 1, braco=1)

    # ================================================================ a cozinha
    with o.em("cozinha"):
        c = Canto(o, 10, 1, -2, "west")
        c.bloco(0, 0, 0, "smoker", "frente", lit=True)
        c.papel(1, 0, 0, "mesa", part="single")
        c.papel(2, 0, 0, "mesa", part="single")
        c.papel(1, 1, 0, "cesto", face="floor", look="peixe")
        c.bloco(3, 0, 0, "cauldron")
        c.papel(4, 0, 0, "barril", face="floor")
        n = Canto(o, 7, 1, -3, "south")
        n.papel(0, 0, 0, "barril", face="lying")
        n.bloco(1, 0, 0, "hay_block", axis="x")
        n.papel(1, 1, 0, "cesto", face="floor", look="ervas")
        n.papel(2, 0, 0, "cesto", face="floor", look="fundo")
        o.por(7, 1, 0, S("furnace", facing="east", lit=True))
        s = Canto(o, 9, 1, 3, "north")
        s.papel(0, 0, 0, "barril", face="floor")
        s.papel(1, 0, 0, "cesto", face="floor", look="dois")
        for z in (-1, 1):
            o.por(8, 4, z, S("hanging_roots", waterlogged=False))
        o.por(8, 4, 0, S("lantern", hanging=True, waterlogged=False))
        o.vida("a cozinha", 8, 1, 1, "cozinhar", "Miravel", "um prato feito em cima da mesa, coberto: o da janta do balseiro, que ela não cobra", prova=(10, 2, -1))
    # ================================================================ a galeria de quem dorme, e o quarto dela
    with o.em("sotao"):
        mb.cama(Canto(o, 0, SOTAO + 1, -3, "south"), "brown", arca=True, tapete="light_gray")
        mb.cama(Canto(o, 3, SOTAO + 1, -3, "south"), "green", arca=False, tapete=None)
        o.por(3, SOTAO + 1, -1, papel("barril", face="floor", facing="south"))
        o.por(1, SOTAO + 1, 2, papel("banco", facing="south", part="single"))
        o.por(2, SOTAO + 1, 2, papel("banco", facing="south", part="single"))
        o.por(4, SOTAO + 1, 2, papel("cesto", face="floor", look="roupa"))
        o.vida("a galeria", 1, SOTAO + 1, 0, "dormir", "quem perdeu a balsa, e Theryn desde que a Guilda o esqueceu aqui", "o banco virado para o salão: daqui ele vê a porta antes de dormir", prova=(2, SOTAO + 1, 2))
    with o.em("quarto"):
        for z in range(-2, 3):                                                               # onde o casco baixa demais para andar, a cabeceira
            o.por(10, SOTAO + 1, z, S("spruce_planks"))
        mb.cama(Canto(o, 9, SOTAO + 1, 0, "west"), "red", arca=False, tapete=None, luz=False)
        o.por(9, SOTAO + 1, 2, S("chest", facing="north", type="single", waterlogged=False))
        o.por(9, SOTAO + 1, -1, papel("mesa", facing="west", part="single"))
        o.por(9, SOTAO + 2, -1, S("candle", candles=2, lit=True, waterlogged=False))
        o.por(7, SOTAO + 1, 2, papel("barril", face="floor", facing="east"))
        o.por(8, SOTAO + 1, 2, papel("cesto", face="floor", look="roupa"))
        o.vida("o quarto da Miravel", 8, SOTAO + 1, 1, "dormir", "Miravel", "duas velas na mesa, e só uma cama", prova=(9, SOTAO + 2, -1))
    for y, h in ((SOTAO + 1, "lower"), (SOTAO + 2, "upper")):
        o.por(6, y, -2, S("spruce_door", facing="east", half=h, hinge="left", open=False, powered=False))

    # ================================================================ a adega, com a porta da carroça
    with o.em("adega"):
        y = ADEGA + 1
        o.por(3, y, -3, F("ale_tun", face="floor", facing="west"))
        a = Canto(o, 1, y, -1, "north")
        for u, (nome, face, look) in enumerate((("barril_cerveja", "floor", 0), ("barril_cerveja", "floor", 0), ("barril", "lying", 0), ("barril", "floor", 0), ("cesto", "floor", 0))):
            a.papel(u, 0, 0, nome, face=face, look=look)
        o.por(0, y, -4, S("hay_block", axis="y"))
        o.por(0, y + 1, -4, papel("cesto", face="floor", look="dois"))
        o.por(-1, y, -4, papel("barril", face="floor", facing="south"))
        o.por(1, -1, -2, S("lantern", hanging=True, waterlogged=False))
        o.vida("a adega", 0, y, -3, "guardar", "Miravel", "a pilha que chegou na última balsa e ainda está na ordem em que saiu dela", prova=(0, y + 1, -4))
    frente = [(x, z) for x in range(-4, 0) for z in range(-9, -5) if o.g(x, z) >= ADEGA]
    patamar(o, frente, ADEGA, topo=S("cobblestone"), arrimo=pedra, enchimento=S("dirt"))
    for x, lado in ((-3, "right"), (-2, "left")):
        for y, h in ((ADEGA + 1, "lower"), (ADEGA + 2, "upper")):
            o.por(x, y, norte[-2] if x == -2 else norte[-3], S("spruce_door", facing="south", half=h, hinge=lado, open=False, powered=False), comodo=None)
    o.por(-4, ADEGA + 3, norte[-3] - 1, papel("lanterna_parede", face="wall", facing="north"))

    # ================================================================ a entrada: o calçamento largo que a rua gastou, com o degrau na linha da boca
    entrada = [c for c in nt.faixa([(-16, 1), (-20, 3), (-24, 5)], 6.4, o, "entrada") if not o.cheio(c[0], o.g(*c), c[1])]
    alto_ = {c for c in entrada if o.g(*c) == 0}
    for x, z in entrada:
        g = o.g(x, z)
        if g not in (0, -1):
            continue
        for y in (1, 2, 3):
            if not o.cheio(x, g + y, z):
                o.ar(x, g + y, z)
        k = o.ruido("calcada", x, z, 2.2)
        o.por(x, g, z, S("cobblestone") if k < 0.45 else S("mossy_cobblestone") if k < 0.55 else S("andesite") if k < 0.62 else S("packed_mud") if k < 0.82 else S("gravel"))
        if g == -1 and any((x + i, z + j) in alto_ for i, j in nt.LADOS):                    # um degrau só, de ponta a ponta
            o.por(x, 0, z, S("mossy_cobblestone_slab" if o.acaso("limo", x, z) < 0.35 else "cobblestone_slab", type="bottom", waterlogged=False))

    # ================================================================ o terraço debaixo das costelas: a rua bebe aqui
    with o.em("terraco"):
        vela_da_mesa = mb.mesa_posta(Canto(o, -13, 1, 1, "south"), 3, n=1)
        mb.mesa_posta(Canto(o, -9, 1, 3, "south"), 3, n=1, puxado=False, posta=("vela",))
        o.por(-13, 1, -3, papel("barril", face="floor", facing="south"))                     # o barril que é mesa, com as banquetas em volta
        o.por(-14, 1, -2, papel("banqueta", facing="north"))
        o.por(-12, 1, -3, papel("banqueta", facing="west"))
        mb.deposito(Canto(o, -11, 1, -5, "south"), 2, 1, 1)
        o.vida("o terraço", -12, 1, 0, "comer", "a rua, no verão", "a mesa de fora tem um banco tirado, que está na outra, onde cabem mais", prova=vela_da_mesa,
               area=lambda x, z: x < BOCA)
        # o posto da Guilda: o quadro na parede da boca, a mesa do Theryn do lado
        for y in (2, 3):
            for z in (-4, -3, -2):
                o.por(BOCA, y, z, S("stripped_spruce_wood", axis="y"))
        for y, z in ((3, -3), (2, -3), (3, -2), (2, -2)):
            o.por(BOCA - 1, y, z, F("quest_poster", facing="west"))
        o.por(BOCA - 1, 5, -3, F("adventurers_guild_sign", face="wall", facing="west"))
        for x in (-8, -7):
            o.por(x, 1, -4, papel("balcao", facing="south", part="single"))
        o.por(-8, 2, -4, S("candle", candles=1, lit=True, waterlogged=False))
        o.por(-6, 1, -5, S("chest", facing="south", type="single", waterlogged=False))
        o.por(-5, 1, -4, papel("barril", face="floor", facing="west"))
        o.falta("iron_safe", -5, 1, -5, "o cofre do posto da Guilda, ao lado da mesa do Theryn", face="floor", facing="south")
        o.falta("weapon_rack", -9, 1, -5, "as armas que a Guilda empresta, à vista de quem lê o quadro", facing="south", part="single", layout=0)
        o.nota("o posto da Guilda (idem): quatro cartazes na parede, e embaixo deles a lista de sumidos que Theryn não arrancou")
        o.por(-8, 1, -2, papel("banco", facing="north", part="single"))                      # quem espera a vez
        o.por(-7, 1, -2, papel("banco", facing="north", part="single"))
        o.posto("theryn", -7, 1, -5, "south")
    firme = lambda x, z: (s := o.get(x, tel.fundo[x, z], z)) is not None and not (s.name.endswith("_slab") and s.get("type") == "top")
    for x, z, fio, lume in ((-15, 2, 0, "nepente"), (-11, 1, 2, "lanterna"), (-9, -2, 1, "lanterna"), (-7, 3, 0, "nepente"), (-13, 0, 1, "nepente"), (-7, -4, 0, "lanterna")):
        z = min((c for c in range(-6, 7) if (x, c) in tel.fundo and firme(x, c)), key=lambda c: abs(c - z), default=None)
        if z is not None:                                                                    # o que acende a rua pende das costelas, em alturas que não se repetem
            topo = tel.fundo[x, z] - 1
            for y in range(topo, topo - fio, -1):
                o.por(x, y, z, papel("corda", part="single") if lume == "nepente" else S("chain", axis="y", waterlogged=False))
            o.por(x, topo - fio, z, papel("nepente", face="ceiling", look=x % 3) if lume == "nepente" else S("lantern", hanging=True, waterlogged=False))
    o.por(-16, 3, 0, papel("lanterna_parede", face="wall", facing="west"))                   # de noite, quem vem pela rua vê a boca acesa
    o.por(-11, 3, 7, papel("lanterna_parede", face="wall", facing="south"))
    # a âncora velha, que não segurou a balsa
    ferro = S("polished_deepslate_wall", waterlogged=False, up=True)
    for y in (1, 2, 3, 4):
        o.por(BOCA - 1, y, 5, ferro)
    for z in (4, 6):
        o.por(BOCA - 1, 1, z, ferro)
        o.por(BOCA - 1, 3, z, S("deepslate_tile_slab", type="top", waterlogged=False))

    for x in (-1, 0, 2, 3):                                                                  # o banco debaixo da aba, para o lado do salgueiro
        g = o.g(x, 6)
        o.por(x, g + 1, 6, papel("banco", facing="south", part="single"), so_vazio=True)
    o.por(5, o.g(5, 6) + 1, 6, papel("barril", face="floor", facing="south"), so_vazio=True)
    o.por(6, o.g(6, 6) + 1, 6, papel("cesto", face="floor", look="fundo"), so_vazio=True)
    # o lado da estrada: a parede da adega é comprida e era cega. Duas frestas com luz, a lenha debaixo da aba, a roda que esperam consertar
    for x in (1, 4):
        o.por(x, -2, min(z for a, z in corpo.parede if a == x), papel("vidro"))
    fora = lambda x: norte.get(x, norte[10]) - 1
    for x in range(1, 10):
        z, g = fora(x), o.g(x, fora(x))
        if g < ADEGA - 1 or o.cheio(x, g + 1, z):
            continue
        if x in (5, 6, 7):
            for y in range(1, 4 if x == 6 else 3):
                o.por(x, g + y, z, S("dark_oak_log" if (x + y) % 3 else "spruce_log", axis="z"))
            o.por(x, g + (4 if x == 6 else 3), z, S("spruce_slab", type="bottom", waterlogged=False))
        elif x == 3:
            o.por(x, g + 1, z, papel("roda", face="wall", facing="north"))
        elif x == 8:
            o.por(x, g + 1, z, papel("barril", face="floor", facing="north"))
        elif x == 9:
            o.por(x, g + 1, z, papel("cesto", face="floor", look="dois"))
    o.por(3, -1, fora(3), papel("lanterna_parede", face="wall", facing="north"), so_vazio=True)
    dg.musgo_na_base(o, ate_y=0, chance=0.3)
    dg.mato_no_pe(o, [(x, z) for x in range(-16, 14) for z in (-7, 7) if not o.cheio(x, o.g(x, z) + 1, z)], chance=0.35)
    o.aceitar("cabeca:adega:3,-2,-3", "é o dorso do tonel, onde ninguém anda")
    arrematar(o, guarda="dark_oak_fence")
    rejunte(o)
    o.por(-6, 9, -2, S("spruce_planks"), so_vazio=True)                                      # um pé cabia nesta tábua que faltava no dorso do casco
    o.por(-6, 10, -2, S("oldstories:moss_roof_slab", type="bottom", waterlogged=False), so_vazio=True)
    for y, z in ((8, 4), (7, 5)):                                                            # e entre a ponta da vela e a primeira tábua do sul, idem
        o.por(-6, y, z, S("spruce_planks"), so_vazio=True)
        o.por(-6, y + 1, z, S("spruce_slab", type="bottom", waterlogged=False), so_vazio=True)
    return o
