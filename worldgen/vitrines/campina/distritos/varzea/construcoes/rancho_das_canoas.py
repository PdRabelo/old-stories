"""O rancho das canoas: uma secando de barriga para cima, outra furada, e uma que ainda é só costela.

Ficha: aqui se conserta o que a água estraga. A canoa furada está virada há dois anos e ninguém diz de que foi o furo. A nova é para Nym, que não sabe: Orren
trabalha nela quando Sereveth está no mercado.

Coordenadas: x leste, z sul, y=0 o nível do rio (62). A praia desce para oeste; a estrada da capital passa em z 9..13.
"""

from __future__ import annotations

from mesa.obra import natureza as nt
from mesa.obra.casco import Casco, madeira
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "estrada": dict(olho=[6, "+1.8", 12], alvo=[3, "+1", -2], fov=78),
    "praia": dict(olho=[-4, "+1.9", 3], alvo=[8, "+1.2", -2], fov=78),
    "norte": dict(olho=[11, "+2.2", -9], alvo=[1, "+0.6", 2], fov=76),
}


def construir() -> Obra:
    o = Obra("rancho_das_canoas")
    L = no_lugar(o, piso=62)
    L.vestir(o, -14, 24, -16, 18)
    nt.chao(o, nt.faixa([(2, 4), (4, 0), (9, -4)], 8.0, o), [("gravel", 5), ("coarse_dirt", 3), ("grass_block", 3)], "praia", 2.8)

    def canoa(x, z, dx, dz, looks):
        """A canoa virada, um desenho por bloco, a popa para o outro lado: um bordo no barranco e o outro no cavalete. No pé de cascalho e depois em toras inteiras lia como disco."""
        y = max(o.g(x + dx * k + dz * i, z + dz * k + dx * i) for k in range(len(looks)) for i in (-1, 0, 1))      # a boca passa do bloco dos dois lados
        frente, tras = ("north", "south") if dz else ("west", "east")
        for k, look in enumerate(looks):
            cx, cz = x + dx * k, z + dz * k
            if k in (1, len(looks) - 2):
                lados = ("east", "west") if dz else ("south", "north")
                for i in (-1, 0, 1):                                                         # cavalete de pau fino só onde o chão falta: a canoa encosta no barranco do outro lado
                    ax, az = cx + dz * i, cz + dx * i
                    for yy in range(o.g(ax, az) + 1, y + 1) if i or o.g(cx, cz) < y else ():
                        if i or yy == y:
                            o.por(ax, yy, az, S("spruce_fence", waterlogged=False, **({lados[0]: i < 1, lados[1]: i > -1} if yy == y else {})))
            o.por(cx, y + 1, cz, papel("canoa_emborcada", face="floor", facing=tras if look == "popa" else frente, look=look))
    canoa(1, 0, 0, 1, ("proa", "meio", "remendo", "meio", "popa"))
    canoa(3, 5, 1, 0, ("proa", "furo", "meio", "remendo", "popa"))
    for x in (5, 6):                                                                         # entre o cavalete e a beira da estrada cabia um pé e não saía
        if o.g(x, 7) == 2:
            o.por(x, 3, 7, S("moss_block"))
            o.chao[x, 7] = 3
    for x, y, z in sorted(p for p, s in o.b.items() if s.name.endswith("upturned_canoe")):
        o.aceitar(f"solto:{x},{y},{z}", "a boca da canoa é mais larga que o bloco e assenta na travessa do cavalete e no barranco")

    # a que ainda é só costela, em cima dos cepos
    y0 = o.g(10, -4) + 2.0
    casco = Casco(comprimento=10, boca=4.2, pontal=2.2, x0=6, y0=y0, z0=-4, tosa=1.5, lanca=1.4, popa=2.6, proa=2.0)
    pronta = madeira(o, "pronta", {"spruce_planks": 3, "oldstories:archipelago_plank": 1})
    fundo = lambda x: casco.y0 + casco.quilha((x - 6) / 9)
    costela = lambda x, y, z: (x - 6) % 3 == 1 or y <= fundo(x) + 0.5 and z == -4
    cinta = lambda x, y, z: y > casco.y0 + casco.borda((x - 6) / 9) - 0.75                 # a tábua da borda, que já amarra as costelas
    antes = set(o.b)
    casco.assentar(o, lambda x, y, z: S("stripped_spruce_wood", axis="y") if costela(x, y, z) else pronta(x, y, z),
                   quebra=lambda x, y, z: not costela(x, y, z) and not cinta(x, y, z) and y > fundo(x) + (1.0 if z > -4 else 0.4))
    obra_viva, cepo = [p for p in o.b if p not in antes and o.cheio(*p)], []
    for x in (8, 13):
        for z in (-5, -4, -3):
            casca = min((y for y in range(o.g(x, z) + 1, int(y0) + 5) if o.cheio(x, y, z)), default=None)
            for y in range(o.g(x, z) + 1, int(y0) if casca is None else casca):
                o.por(x, y, z, S("spruce_log", axis="z"))
                cepo.append((x, y, z))
    nt.ligar(o, obra_viva, lambda x, y, z: S("stripped_spruce_wood", axis="x"), firmes=cepo)

    # o breu no fogo, o barril, as tábuas esperando
    por = lambda x, z, s, h=1: o.por(x, o.g(x, z) + h, z, s, so_vazio=True)
    nt.chao(o, nt.roda(6, 1, 1.9, o), [("gravel", 3), ("coarse_dirt", 2)], "fogo")
    nt.panela(o, 6, 1, o.g(6, 1), S("cauldron"), eixo="x")
    for x, z in ((5, 2), (7, 2), (6, 0)):
        por(x, z, S("cobblestone_slab", type="bottom", waterlogged=False))
    for x in range(9, 13):
        por(x, 0, S("spruce_planks"))
        if x < 12:
            por(x, 1, S("spruce_slab", type="bottom", waterlogged=False))
            por(x, 0, S("spruce_slab", type="bottom", waterlogged=False), 2)
    por(8, 3, papel("barril", face="lying", facing="south"))
    # o conserto de hoje, do lado da estrada: a bancada com o remendo já cortado, a mó, os remos em pé e o que se varreu para baixo da canoa
    for x in (9, 10):
        por(x, 4, papel("mesa", facing="south", part="single"))
    por(9, 4, papel("cesto", face="floor", look="fundo"), 2)
    por(10, 4, S("oldstories:archipelago_plank_slab", type="bottom", waterlogged=False), 2)
    por(8, 4, papel("banqueta", facing="east"))
    por(11, 5, papel("amolar", facing="south"))
    por(4, 6, papel("rolo_corda", face="floor", facing="south", look="meada"))
    por(5, 4, papel("rede_monte", face="floor", facing="south", look=0))
    por(2, 7, papel("barril", face="floor", facing="south"))
    for x, n in ((11, 3), (12, 4), (13, 3)):                                                 # os remos e as varas, encostados na travessa
        for h in range(1, n + 1):
            por(x, 3, papel("vara", part="single", waterlogged=False), h)
    por(7, 3, papel("rolo_corda", face="floor", facing="south", look="rolo"))
    por(0, 3, papel("cesto", face="floor", look="fundo"))
    por(9, 2, papel("banqueta", facing="north"))
    por(*nt.seco(o, -1, 2), papel("galho", face="floor", facing="north", look=3))
    o.nota("o rancho (a céu aberto): as canoas são de quem pesca; a nova é para Nym, e é segredo")
    rejunte(o)
    return o
