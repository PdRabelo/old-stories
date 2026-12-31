"""O barco partido: um casco deitado no leito, aberto no meio, com a carga espalhada pelo rasgo.

Ficha: veio na mesma cheia que largou o barco dos achados. Era o par dele. Quem mergulha entra pelo rasgo e sai pela popa.
Silhueta: de cima, pela água, uma espinha de peixe: as cavernas saindo da lama em curva. De perto, um túnel de costelas.
Todo bloco que não é inteiro leva água dentro. A obra lê o leito por `o.g`; não há piso nem nível fixo.

Coordenadas locais: x ao longo do barco (proa em +x). y=-1 é a água de cima.
"""

from __future__ import annotations

from mesa.obra.casco import Casco, madeira
from mesa.obra.encaixe import agua_de_teste, terreno_de_teste
from mesa.obra.kit import Obra, S

VISTAS = {
    "mergulho": dict(olho=[6, -3.2, 13], alvo=[-1, -8, 0], fov=74),
    "por_dentro": dict(olho=[-9.5, -6.4, 0.6], alvo=[6, -8.2, 0.6], fov=78),
    "de_cima": dict(olho=[0, 10, 7], alvo=[0, -8, 0], fov=60),
}


def construir() -> Obra:
    o = Obra("o_que_ficou_no_fundo_a")
    terreno_de_teste(o, lambda x, z: -11 + round(2.4 * o.ruido("leito", x, z, 8.0)), -20, 20, -14, 14)
    agua_de_teste(o, -1)
    alturas = sorted(o.g(x, z) for x in range(-10, 11) for z in range(-3, 4))
    leito = alturas[len(alturas) // 2]
    # o casco inteiro sai da mesma curva; o que muda é o que o tempo deixou de cada parte
    casco = Casco(comprimento=23, boca=9.0, pontal=5.4, x0=-11, y0=leito - 1.0, z0=-0.6, popa=5.0, proa=2.0, tosa=2.4, lanca=1.8, banda=20)
    tabua = madeira(o, "costado", {"dark_oak_planks": 5, "spruce_planks": 2, "stripped_dark_oak_wood": 2}, 3.4)
    vol = casco.volume()
    casca = casco.casca(vol)
    COSTELA = {-10, -7, -4, -1, 2, 5, 8}
    for x, y, z in sorted(casca):
        _, w, h = casco._local(x, y, z)
        baixo = w > 0                                         # o bordo de baixo, o que ficou protegido na lama
        podre = o.ruido("podre", x, y * 1.4 + z * 0.6, 2.6)
        if x in COSTELA:                                      # as cavernas aguentam; a ponta de cima quebra em alturas diferentes
            if h < 3.6 + 2.6 * o.ruido("ponta", x, 9 * baixo, 1.3):
                o.por(x, y, z, S("dark_oak_wood", axis="y"))
        elif abs(w) < 0.9 and h < 1.6 or x > 9:               # a quilha e a roda de proa
            o.por(x, y, z, S("stripped_dark_oak_wood", axis="x"))
        elif x < -4 and h < (5.0 if baixo else 3.4) - 2.2 * podre or -4 <= x < 1 and baixo and h < 3.4 - 2.4 * podre \
                or x >= 3 and baixo and h < 2.8 - 2.0 * podre:
            o.por(x, y, z, tabua(x, y, z))                    # tábua na popa e no bordo de baixo; no meio, o rasgo

    # a carga: o que pesava, caído do rasgo para o lado para onde o barco tombou, em leque
    def no_leito(x, z, *estados):
        y = o.g(x, z) + 1
        while (x, y, z) in o.b:
            y += 1
        for k, s in enumerate(estados):
            o.por(x, y + k, z, s)
    mol = dict(waterlogged=True)
    barril = lambda f: S("barrel", facing=f, open=False)
    for x, z, s in ((1, 6, barril("up")), (2, 7, barril("east")), (4, 7, barril("south")), (0, 1, S("chest", facing="south", type="single", **mol)),
                    (-1, 7, S("decorated_pot", facing="north", cracked=False, **mol)), (3, 9, S("decorated_pot", facing="east", cracked=False, **mol)),
                    (1, 8, S("raw_iron_block")), (1, 9, S("raw_iron_block"))):
        no_leito(x, z, s)
    # a luz que chama: pepinos pelo casco, e a lanterna da proa, que ninguém apagou
    for x, z, n in ((-8, 1, 3), (-5, -1, 2), (0, 3, 4), (3, 1, 3), (6, 1, 2), (0, 6, 2)):
        no_leito(x, z, S("sea_pickle", pickles=n, **mol))
    x, y, z = max((p for p, s in o.b.items() if p[0] > 9), key=lambda p: (p[1], p[0]))
    o.por(x, y + 1, z, S("lantern", hanging=False, **mol))
    return o
