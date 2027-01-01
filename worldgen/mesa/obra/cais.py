"""Cais, píer e passarela de tábua (docs/MESA_PERTO.md): o que separa um tabuado de um retângulo de laje.

O passadiço da abadia era chato, nu e solto: laje de cima sobre estacas que paravam meio bloco antes. Aqui o tabuado sai inteiro: a estaca sobe até a
tábua e um pouco mais, a corda vai de uma a outra, o meio do vão arqueia meio bloco, as pontas das tábuas são tortas, e há luz em quem passa do quinto.
"""

from __future__ import annotations

import math

from .kit import DIRS, Obra, S, papel


def passarela(o: Obra, pontos, y: int, meia=1, madeira="spruce", outra="dark_oak", vao=5, arqueia=0.5, corda=True, luz=2, chao_de=None, corta=None):
    """Tábuas de 2*meia+1 de largura pelos `pontos`, com a superfície em y+1 nas pontas e `arqueia` a mais no meio de cada lance. Só põe tábua onde o chão é
    mais baixo; corta(x, yy, z) -> bool diz o que pode ser aparado no caminho (capim, rocha). luz: um lampião a cada tantas estacas. Devolve
    ({(x, z): altura da superfície}, [estacas])."""
    eixo, compr = [], 0.0
    for (x0, z0), (x1, z1) in zip(pontos, pontos[1:]):
        n = max(abs(x1 - x0), abs(z1 - z0))
        for k in range(n + (1 if (x1, z1) == tuple(pontos[-1]) else 0)):
            eixo.append((x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n, compr + math.hypot(x1 - x0, z1 - z0) * k / n, (x1 - x0) / n, (z1 - z0) / n))
        compr += math.hypot(x1 - x0, z1 - z0)
    chao_de = chao_de or o.g
    perfil = lambda s: y + 1 + (arqueia * (math.sin(math.pi * min(1, max(0, s / compr))) > 0.45) if compr >= 2 * vao else 0)
    alt: dict = {}
    for px, pz, s, dx, dz in eixo:
        for i in range(-meia, meia + 1):
            for j in range(-meia, meia + 1):
                c = (round(px) + i, round(pz) + j)
                alt[c] = max(alt.get(c, -999), round(2 * perfil(s)) / 2)
    for (x, z), h in sorted(alt.items()):
        yy = math.ceil(h) - 1
        for k in range(yy + 1, yy + 4):
            if (x, k, z) in o.b and (corta is None or corta(x, k, z)):
                o.tirar(x, k, z)
        if chao_de(x, z) >= yy or o.cheio(x, yy, z):
            continue
        o.passeio.add((x, yy + 1, z))
        fam = madeira if o.acaso("tabua", x, z) < 0.9 else outra
        o.por(x, yy, z, S(f"{fam}_slab", type="top" if h == yy + 1 else "bottom", waterlogged=False))
        if h < yy + 1 and any(alt.get((x + i, z + j), h) < h for i, j in DIRS.values()):    # o degrau do arqueio: a tábua de baixo entra meio bloco por baixo da de cima
            o.por(x, yy - 1, z, S(f"{fam}_slab", type="top", waterlogged=False), so_vazio=True)
    estacas, n = [], 0
    ultimo = -99.0
    for px, pz, s, dx, dz in eixo:                                                # um par de estacas a cada vão, do lado de fora da tábua
        if s - ultimo < vao and s < compr - 0.5:
            continue
        ultimo = s
        lx, lz = (0, 1) if abs(dx) >= abs(dz) else (1, 0)
        par = []
        for lado in (-1, 1):
            x, z = round(px) + lado * (meia + 1) * lx, round(pz) + lado * (meia + 1) * lz
            if (x, z) in alt or chao_de(x, z) >= y:
                continue
            topo = math.ceil(perfil(s)) + (1 if lado > 0 else 0)
            base = topo
            while base > chao_de(x, z) + 1 and not o.cheio(x, base - 1, z):
                base -= 1
            nivel = getattr(o, "nivel_agua", None)
            for yy in range(base, topo + 1):
                molha = nivel is not None and yy <= nivel and (x, z) in getattr(o, "agua", ())
                o.por(x, yy, z, papel("estaca", part="middle", waterlogged=molha))
            par.append((x, topo, z))
        if len(par) == 2:                                                         # a travessa por baixo da tábua, de estaca a estaca
            for k in range(-meia, meia + 1):
                c = (round(px) + k * lx, round(pz) + k * lz)
                yy = math.ceil(alt.get(c, y + 1)) - 1
                if c in alt and (c[0], yy, c[1]) in o.b and o.b[c[0], yy, c[1]].name.endswith("_slab"):
                    o.b[c[0], yy, c[1]] = S(f"{madeira}_slab", type="double", waterlogged=False)      # a tábua pousa na travessa
                    o.por(c[0], yy - 1, c[1], S(f"stripped_{madeira}_log", axis="x" if lx else "z"), so_vazio=True)
        estacas.append(par)
        n += 1
        if luz and n % luz == 0 and par:
            x, topo, z = par[-1]
            o.por(x, topo + 1, z, papel("lanterna_parede", face="floor", facing="south"), so_vazio=True)
    if corda:                                                                     # a corda de uma estaca à outra, só nos trechos retos
        for a, b in zip(estacas, estacas[1:]):
            for (x0, t0, z0), (x1, t1, z1) in zip(a, b):
                if len(a) != len(b) or (x0 != x1 and z0 != z1) or t0 != t1:
                    continue
                passo = ((x1 > x0) - (x1 < x0), (z1 > z0) - (z1 < z0))
                for k in range(1, abs(x1 - x0) + abs(z1 - z0)):
                    o.por(x0 + k * passo[0], t0, z0 + k * passo[1], papel("corda_esticada", axis="x" if passo[0] else "z", part="middle"), so_vazio=True)
    return alt, estacas


__all__ = ["passarela"]
