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
        """A canoa virada, um desenho por bloco; a popa olha para o outro lado."""
        y = max(o.g(x + dx * k + dz * i, z + dz * k + dx * i) for k in range(len(looks)) for i in (-1, 0, 1))      # a boca passa do bloco dos dois lados
        frente, tras = ("north", "south") if dz else ("west", "east")
        for k, look in enumerate(looks):
            cx, cz = x + dx * k, z + dz * k
            for yy in range(o.g(cx, cz) + 1, y + 1):
                o.por(cx, yy, cz, S("gravel"))
            o.por(cx, y + 1, cz, papel("canoa_emborcada", face="floor", facing=tras if look == "popa" else frente, look=look))
    canoa(1, 0, 0, 1, ("proa", "meio", "remendo", "meio", "popa"))
    canoa(3, 5, 1, 0, ("proa", "furo", "meio", "remendo", "popa"))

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
    por(6, 1, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
    por(6, 1, S("cauldron"), 2)
    for x, z in ((5, 1), (7, 2), (6, 0)):
        por(x, z, S("cobblestone_slab", type="bottom", waterlogged=False))
    for x in range(9, 13):
        por(x, 0, S("spruce_planks"))
        if x < 12:
            por(x, 1, S("spruce_slab", type="bottom", waterlogged=False))
            por(x, 0, S("spruce_slab", type="bottom", waterlogged=False), 2)
    por(8, 3, papel("barril", face="lying", facing="south"))
    por(9, 4, papel("rolo_corda", face="floor", facing="south", look="rolo"))
    por(0, 3, papel("cesto", face="floor", look="fundo"))
    por(9, 2, papel("banqueta", facing="north"))
    por(*nt.seco(o, -1, 2), papel("galho", face="floor", facing="north", look=3))
    o.nota("o rancho (a céu aberto): as canoas são de quem pesca; a nova é para Nym, e é segredo")
    rejunte(o)
    return o
