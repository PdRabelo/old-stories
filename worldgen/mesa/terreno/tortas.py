"""As árvores diferentes de um bosque: `gerador: torta`, com um `jeito` por espécie (docs/LUGAR_METODO.md, "O relevo de fantasia").

- vento       o tronco deita para um lado e a copa são três ou quatro nuvens chatas, em alturas diferentes
- palafita    o tronco começa a 4 ou 6 blocos do chão, em cima de raízes em arco: passa-se por baixo. De beira d'água
- candelabro  o pé grosso se abre em três a cinco braços, cada um com a sua nuvem pequena
- arco        o tronco que caiu e pegou de novo: encosta no chão lá adiante, e dele sobem dois ou três brotos

    salgueiro_palafita: {gerador: torta, jeito: palafita, casca: spruce, height: [14, 19], folhas: {minecraft:azalea_leaves: 3, minecraft:flowering_azalea_leaves: 1}}

São o sal do bosque, não o bosque: um quinto das árvores, ou um quarto. `mistura` mede se a mata ficou igual: dentro do que se vê de um ponto, quanto é da espécie mais
comum e quantas silhuetas há.
"""

from __future__ import annotations

import math
from collections import Counter

from osw.build.template import Template

JEITOS = ("vento", "palafita", "candelabro", "arco")
RAIZ = 3


def torta(sp: dict, rng) -> Template:
    from ..obra import natureza as nt
    from ..obra.kit import Obra, papel
    o = Obra(f"torta_{rng.int_between(0, 1 << 30)}")
    for x in range(-22, 23):
        for z in range(-22, 23):
            o.chao[x, z] = -1                                  # o y 0 é o primeiro bloco acima do chão
    folhas = list((sp.get("folhas") or {"minecraft:oak_leaves": 1}).items())
    folhas = [(n.split(":")[1], p) for n, p in folhas]
    casca, pende = sp.get("casca", "oak"), float(sp.get("pende", 0.25))
    h = sp.get("height", [10, 15])
    H = h if isinstance(h, (int, float)) else rng.int_between(int(h[0]), int(h[1]))
    G = float(sp.get("grosso", 1.0 + H * 0.045))
    a = rng.random() * 2 * math.pi
    u = lambda ang, d: (math.cos(ang) * d, math.sin(ang) * d)
    sorte = lambda lo, hi: lo + (hi - lo) * rng.random()
    nuvem = lambda c, r, n: nt.copa(o, c, (r, max(1.5, r * 0.5), r * sorte(0.8, 1.15)), folhas, f"c{n}", 0.6, pende)
    jeito = sp["jeito"]
    if jeito == "vento":
        d = H * sorte(0.45, 0.7)
        x, z = u(a, d)
        pontas = [(x, H, z, H * 0.27)]
        for k in range(rng.int_between(2, 3)):
            b, f = a + sorte(-0.9, 0.9), sorte(0.35, 0.95)
            xx, zz = u(b, d * f + 1.5)
            pontas.append((xx, H * (0.62 + 0.16 * k) + sorte(-0.6, 0.6), zz, H * sorte(0.15, 0.22)))
        nt.arvore_torta(o, (0, -0.4, 0), pontas, folhas, casca, G, "vento", pende, 5)
    elif jeito == "palafita":
        base = sorte(3.8, 5.8)
        n = rng.int_between(5, 7)
        for k in range(n):
            b, r = a + 2 * math.pi * (k + sorte(-0.25, 0.25)) / n, sorte(2.6, 4.4)
            (x1, z1), (x2, z2) = u(b, r * 0.62), u(b, r)
            nt.tronco(o, [(0, base + 0.8, 0), (x1, base * 0.85, z1), (x2, base * 0.35, z2), (x2 * 1.06, -2, z2 * 1.06)], [0.9, 0.7, 0.6, 0.6], casca, chave=f"r{k}")
        x, z = u(a + 1.0, sorte(1.0, 2.5))
        nt.tronco(o, [(0, base, 0), (x * 0.4, base + (H - base) * 0.5, z * 0.4), (x, H, z)], [G * 1.15, G * 0.8, 0.6], casca, chave="t")
        nuvem((x, H + 0.5, z), H * 0.3, 0)
        for k in range(3):
            b = a + 2.1 * k + sorte(-0.4, 0.4)
            xx, zz = u(b, H * sorte(0.22, 0.32))
            y = H * sorte(0.74, 0.92)
            nt.tronco(o, [(x * 0.5, base + (H - base) * 0.55, z * 0.5), (x + xx, y, z + zz)], [0.8, 0.5], casca, chave=f"g{k}")
            nuvem((x + xx, y + 0.5, z + zz), H * sorte(0.17, 0.23), k + 1)
    elif jeito == "candelabro":
        n = rng.int_between(3, 5)
        nt.tronco(o, [(0, -2, 0), (0, H * 0.3, 0)], [G * 1.5, G * 1.15], casca, chave="t")
        for k in range(n):
            b = a + 2 * math.pi * (k + sorte(-0.2, 0.2)) / n
            alto, (x1, z1), (x2, z2) = H * sorte(0.68, 1.0), u(b, H * 0.2), u(b + sorte(-0.3, 0.3), H * sorte(0.24, 0.36))
            nt.tronco(o, [(0, H * 0.26, 0), (x1, H * 0.42, z1), (x2, alto, z2)], [G, G * 0.7, 0.5], casca, chave=f"b{k}")
            nuvem((x2, alto + 0.5, z2), H * sorte(0.16, 0.25), k)
        for k in range(4):
            (x1, z1) = u(a + 0.7 + 1.57 * k, G * 2.4)
            nt.tronco(o, [(x1 * 0.3, 1.4, z1 * 0.3), (x1, -0.6, z1)], [0.8, 0.5], casca, chave=f"r{k}")
    else:                                                      # arco
        d = H * sorte(0.95, 1.3)
        alto = H * sorte(0.42, 0.55)
        (x1, z1), (x2, z2), (x3, z3) = u(a, d * 0.25), u(a, d * 0.62), u(a, d)
        nt.tronco(o, [(0, -2, 0), (x1, alto * 0.85, z1), (x2, alto, z2), (x3, -1.5, z3)], [G, G * 0.8, G * 0.7, G * 0.65], casca, chave="t")
        for k in range(rng.int_between(2, 3)):
            f = 0.22 + 0.27 * k + sorte(-0.05, 0.05)
            (x, z), b = u(a, d * f), a + (1.57 if k % 2 else -1.57)
            xx, zz = u(b, sorte(0.8, 2.2))
            topo = H * sorte(0.75, 1.0)
            nt.tronco(o, [(x, alto * 0.9, z), (x + xx, topo, z + zz)], [G * 0.6, 0.5], casca, chave=f"b{k}")
            nuvem((x + xx, topo + 0.5, z + zz), H * sorte(0.2, 0.28), k)
    if sp.get("raiz_solta"):                                   # o que pende da barriga da copa
        for (x, y, z), s in sorted(o.b.items()):
            if s.name.endswith("_leaves") and (x, y - 1, z) not in o.b and rng.chance(float(sp["raiz_solta"])):
                fio = rng.int_between(1, 4)
                for k in range(1, fio + 1):
                    if y - k < 3 or (x, y - k, z) in o.b:
                        break
                    o.por(x, y - k, z, papel("musgo_pendente" if (x + z) % 3 else "raiz", part="single", waterlogged=False))
    from . import plantas as forja
    t = Template()
    t.blocks = _presos({(x, y, z): s for (x, y, z), s in o.b.items() if y >= -RAIZ and s.name != "minecraft:air"})
    forja.ligar_colunas(t.blocks)
    return t


def _presos(b: dict) -> dict:
    """Sem a folha que a falha da copa deixou sozinha no ar: fica o que se liga, de face em face ou de quina, à madeira."""
    visto, fila = set(), [p for p, s in b.items() if s.name.endswith(("_wood", "_log"))]
    while fila:
        p = fila.pop()
        if p in visto:
            continue
        visto.add(p)
        folha = b[p].name.endswith("_leaves")
        for i in (-1, 0, 1):
            for h in (-1, 0, 1):
                for j in (-1, 0, 1):
                    q = (p[0] + i, p[1] + h, p[2] + j)
                    if q in b and q not in visto and (abs(i) + abs(h) + abs(j) == 1 or not folha and not b[q].name.endswith("_leaves")):
                        fila.append(q)
    return {p: s for p, s in b.items() if p in visto}


def mistura(plantadas, ponto, raio: int = 48, silhueta=lambda a: a.especie) -> tuple[int, float, int]:
    """(quantas árvores, a fração da silhueta mais comum, quantas silhuetas) num raio em volta do ponto. `silhueta(árvore)`: o que as faz iguais de longe; o carvalho e o
    carvalho jovem são de espécies diferentes e têm a mesma."""
    perto = [a for a in plantadas if math.hypot(a.x - ponto[0], a.z - ponto[1]) <= raio]
    if not perto:
        return 0, 0.0, 0
    esp = Counter(silhueta(a) for a in perto)
    return len(perto), esp.most_common(1)[0][1] / len(perto), len(esp)
