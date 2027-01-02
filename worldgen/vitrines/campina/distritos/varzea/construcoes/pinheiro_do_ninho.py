"""O pinheiro do ninho: morto há anos e ainda em pé, com a águia-pescadora na ponta quebrada.

Ficha: não é de ninguém, e ninguém sobe. O ninho cresce um palmo por ano, com galho e com o que a água traz: dá para ver uma bota pendurada. Quem chega da capital
vê o pinheiro antes de ver a vila.

Coordenadas: x leste, z sul, y=0 o nível do rio (62). A estrada da capital passa em x 3..10, ao sul.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "estrada": dict(olho=[13, "+1.7", -6], alvo=[0, 10, 0], fov=78),
    "chega": dict(olho=[-4, "+1.7", 14], alvo=[0, 10, 0], fov=78),
    "pe": dict(olho=[6, "+1.7", 5], alvo=[-2, 4, -2], fov=80),
}


def construir() -> Obra:
    o = Obra("pinheiro_do_ninho")
    L = no_lugar(o, piso=62)
    L.vestir(o, -20, 20, -18, 18)

    def rocha(x, y, z):
        n = o.ruido("camada", x * 0.35 + 2.1 * y + 0.5 * z, 0, 1.6)
        return S("andesite" if n > 0.62 else "stone" if n > 0.30 else "mossy_cobblestone" if o.acaso("limo", x, y, z) < 0.5 else "tuff")
    g = o.g(0, 0)
    # o lajedo em que ele se agarra: lajes deitadas que mergulham para a água
    for cx, cz, dy, rx, rz, h in ((-1.5, 0.5, 0.6, 5.0, 3.4, 1.3), (1.8, -2.6, 0.9, 3.4, 2.4, 1.5), (-5.0, -2.4, -0.4, 3.6, 2.6, 1.2), (3.6, 2.4, 0.2, 2.4, 1.8, 0.9)):
        for x in range(math.floor(cx - rx) - 1, math.ceil(cx + rx) + 2):
            for z in range(math.floor(cz - rz) - 1, math.ceil(cz + rz) + 2):
                q = math.hypot((x - cx) / rx, (z - cz) / rz) + 0.35 * (o.ruido("laje", x + cx, z, 1.7) - 0.5)
                if q <= 1:
                    topo = round(g + dy + h * (1 - q ** 3) + 0.28 * (x - cx))
                    for y in range(o.g(x, z), topo + 1):
                        o.por(x, y, z, rocha(x, y, z))
                        o.rochedo.add((x, y, z))
    # o pinheiro morto em pé: reto, mais fino para cima, com a casca caída do lado do vento e os tocos de galho em roda, mais curtos perto da ponta.
    # A primeira versão era torta e grossa, e de perto lia como escultura de tora (crítica cega de 2027-01-01).
    ALTO = g + 19
    eixo = lambda y: (0.0, 0.0)
    MEIO = g + 8                                                                             # daqui para cima é um pau roliço só: de cubo em cubo, a ponta nunca afinava
    tora = nt.tronco(o, [(0, g, 0), (0, g + 4, 0), (0, MEIO, 0)], [1.45, 1.05, 0.55], casca="dark_oak", chave="pinho")
    for y in range(MEIO + 1, ALTO + 1):
        o.por(0, y, 0, papel("tora_redonda_pilar", part="single"))
        tora[0, y, 0] = 1.0
    for p, q in (((0, -1), (2, g + 1, -2)), ((1, 0), (3, g + 1, 1)), ((-1, 1), (-3, g + 1, 2))):        # raiz por cima da pedra
        nt.tronco(o, [(0, g + 1.6, 0), (q[0], max(o.g(q[0], q[2]), q[1]) + 0.8, q[2])], [0.9, 0.6], casca="dark_oak", chave=f"r{p}")
    for (x, y, z) in tora:                                                                   # a tira sem casca, de cima a baixo, do lado do rio
        if y > g + 2 and x < eixo(y)[0] - 0.4 and o.ruido("casca", y, z, 3.0) > 0.25:
            o.por(x, y, z, S("stripped_spruce_wood", axis="y"))
    # os galhos: poucos, compridos e roliços, quase todos para o rio, que é o lado que o vento poupou; do outro sobrou o cotoco. Curtos e em roda, o pinheiro lia como totem;
    # de cubo na diagonal, como escada quebrada
    for y, i, j, n in ((g + 6, -1, 0, 5), (g + 9, 0, -1, 4), (g + 10, 1, 0, 2), (g + 12, -1, 0, 4), (g + 13, 0, 1, 3), (g + 15, 0, -1, 2), (g + 16, -1, 0, 3)):
        x, z = 0, 0
        while o.cheio(x, y, z):
            x, z = x + i, z + j
        for k in range(n):
            o.por(x + k * i, y, z + k * j, papel("tora_redonda_viga", axis="x" if i else "z", part="single"))
            if k and o.acaso("barba", x + k * i, z + k * j, y) < 0.7:                        # a barba-de-velho, que é o que cresce em árvore morta perto d'água
                for q in range(1, 2 + int(2.6 * o.acaso("fio", x + k * i, z + k * j))):
                    if o.cheio(x + k * i, y - q, z + k * j):
                        break
                    o.por(x + k * i, y - q, z + k * j, papel("musgo_pendente", part="single"))
    # o ninho: um prato de galho na ponta quebrada, mais largo que fundo, com o que o rio deu
    nx, nz = (round(v) for v in eixo(ALTO))
    ny = ALTO + 1
    for x in range(nx - 4, nx + 5):
        for z in range(nz - 4, nz + 5):
            d = math.hypot(x - nx, z - nz) + 0.9 * (o.ruido("ninho", x, z, 1.5) - 0.5)
            if d <= 2.1:
                o.por(x, ny, z, S("mangrove_roots", waterlogged=False) if d > 1.2 else S("hay_block", axis="y"))
            if 1.5 < d <= 3.0:
                o.por(x, ny + 1, z, S("mangrove_roots", waterlogged=False) if o.acaso("galho", x, z) < 0.72 else S("spruce_wood", axis="x"))
            elif 3.0 < d <= 3.6 and o.acaso("solto", x, z) < 0.35 and not o.cheio(x, ny + 1, z) and any(o.cheio(x + i, ny + 1, z + j) for i, j in nt.LADOS):
                o.por(x, ny + 1, z, S("mangrove_roots", waterlogged=False))
    nt.ligar(o, [(x, y, z) for x in range(nx - 5, nx + 6) for z in range(nz - 5, nz + 6) for y in (ny, ny + 1)], lambda x, y, z: S("mangrove_roots", waterlogged=False),
             firmes=[p for p in tora])
    bx, bz = max((x, z) for x, y, z in o.b if y == ny and abs(z - nz) <= 3 and o.cheio(x, y, z) and not o.cheio(x, ny - 1, z) and not o.cheio(x, ny - 2, z))
    o.por(bx, ny - 1, bz, papel("achado", face="ceiling", facing="east", look=0))      # a bota, pendurada pelo cadarço do lado da estrada
    o.por(nx + 1, ny + 1, nz, S("turtle_egg", eggs=2, hatch=0))
    # embaixo: galho caído, e o capim que o vento deita
    for x, z, k in ((4, -4, 1), (-7, -5, 3)):
        if (x, z) in o.agua_real and not o.cheio(x, 1, z) and not o.cheio(x, 0, z):
            x, z = nt.seco(o, x, z)
        y = max((y for y in range(o.g(x, z), o.g(x, z) + 4) if o.cheio(x, y, z)), default=o.g(x, z))
        o.por(x, y + 1, z, papel("galho", face="floor", facing="north" if k % 2 else "east", look=k), so_vazio=True)
    for x in range(-9, 2):                                                                  # dali em diante é a frente da sapateira, e o capim fechava a estrada
        for z in range(-7, 7):
            if (x, z) not in o.agua_real and (x, o.g(x, z), z) in o.rochedo or o.acaso("tufo", x, z) > 0.14 or (x, z) in o.agua_real or x < -7 and z > 2:      # dali em diante é a praia das canoas
                continue
            o.por(x, o.g(x, z) + 1, z, papel("moita", face="floor", facing="east"), so_vazio=True)
    o.aceitar("caminho:0,6,1", "o alto da raiz que abraça a pedra, debaixo do tronco: quem quiser sobe pulando, e não tem nada lá")
    o.nota("o pinheiro (a céu aberto): ninguém sobe; o ninho se vê da estrada, com a bota pendurada")
    rejunte(o)
    return o
