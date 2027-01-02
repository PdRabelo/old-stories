"""O que não foi construído e entra na cena: tronco tombado, raiz arrancada, pedra, chão remexido, água que desce em poços (docs/LUGAR_METODO.md, "Densidade").

    tronco(o, pontos, raios, casca)         tronco ou galho por onde a linha passar, com a ponta cortada à vista se for serrada
    prato_de_raiz(o, centro, rumo, raio)    a raiz arrancada com a terra agarrada: o disco em pé que se vê de longe
    pedra(o, centro, raios, material)       matacão de contorno irregular, enterrado até o chão
    chao(o, celulas, pesos, nome)           troca a pele do chão em manchas e tira o mato de cima
    ligar(o, celulas, bloco, firmes)        emenda pela face o que só se toca pela quina (costela e quilha, ninho e galho)
    faixa(pontos, largura) / roda(x, z, r)  células de uma linha ou de um disco, para usar com `chao`
    planta(o, x, z, bloco)                  flor ou capim, só onde o chão é terra
    seco(o, x, z)                           a coluna enxuta e livre mais perto dali
    abrir(o, celulas, alvo, topo, face)     corta o barranco até a altura pedida, com a parede do corte em pedra
    pocos(o, niveis, pedra_)                água que desce em poços: cada um a uma altura, a borda fechada, e a água cai de um para o outro

Tudo assenta no chão de verdade (`o.g`), e nada aqui é simétrico: o tremor sai do ruído da obra.
"""

from __future__ import annotations

import math

from .encaixe import _cortar
from .kit import DIRS, Obra, S

LADOS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _eixo(d) -> str:
    return "xyz"[max(range(3), key=lambda k: abs(d[k]))]


def _degraus(a, b) -> list:
    """De `a` (fora da lista) até `b`, um eixo por vez, o mais comprido primeiro: cada célula encosta na anterior por uma face."""
    p, out = list(a), []
    while tuple(p) != tuple(b):
        k = max(range(3), key=lambda i: abs(b[i] - p[i]))
        p[k] += 1 if b[k] > p[k] else -1
        out.append(tuple(p))
    return out


def ligar(o: Obra, celulas, bloco, firmes=()) -> set:
    """Os pedaços de `celulas` que não encostam uns nos outros por uma face ganham a emenda mais curta, em `bloco(x, y, z)`: a costela na quilha, o ninho no
    galho. `firmes`: o que já está preso e em que se pode emendar. Devolve as células novas."""
    soltas, novas = {c for c in celulas if o.cheio(*c)}, set()
    presas = {c for c in firmes if o.cheio(*c)}

    def enche(sementes):
        fila = list(sementes)
        while fila:
            x, y, z = fila.pop()
            for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (x + i, y + j, z + k)
                if q in soltas:
                    soltas.discard(q)
                    presas.add(q)
                    fila.append(q)
    if not presas and soltas:
        presas.add(c := min(soltas, key=lambda c: (c[1], c)))
        soltas.discard(c)
    enche(presas)
    while soltas:
        a, b = min(((a, b) for a in soltas for b in presas), key=lambda ab: (sum(abs(ab[0][k] - ab[1][k]) for k in range(3)), ab))
        for q in _degraus(b, a)[:-1]:
            if not o.cheio(*q):
                o.por(*q, bloco(*q))
                novas.add(q)
            presas.add(q)
        soltas.discard(a)
        presas.add(a)
        enche([a])
    return novas


def ligadas(celulas, sementes) -> set:
    """As células que se alcançam de face em face a partir de `sementes`: a copa sorteada sem a folha solta no ar."""
    celulas, feito = set(celulas), set()
    fila = [p for p in sementes if p in celulas]
    while fila:
        p = fila.pop()
        if p in feito:
            continue
        feito.add(p)
        fila += [q for q in ((p[0] + i, p[1] + j, p[2] + k) for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))) if q in celulas]
    return feito


def tronco(o: Obra, pontos, raios, casca: str = "oak", serrado=(False, False), oco: float = 0.0, chave: str = "tronco", veio: str | None = None) -> dict:
    """Tronco pela linha `pontos` [(x, y, z), ...], com o raio de cada ponto em `raios`. serrado=(começo, fim): a ponta mostra os anéis.
    veio: a madeira dos sulcos, que correm ao longo dele; de uma casca só, o tronco grosso lê como pilha de caixas.
    Devolve {célula: posição de 0 a 1 ao longo da linha}."""
    dist = [0.0]
    for a, b in zip(pontos, pontos[1:]):
        dist.append(dist[-1] + math.dist(a, b))
    total, cel, ant = dist[-1], {}, None
    passos, sulco, giro = max(2, int(total * 3)), {}, 6.3 * o.acaso(chave, "giro")
    for k in range(passos + 1):
        s = total * k / passos
        i = max(j for j in range(len(pontos) - 1) if dist[j] <= s + 1e-9) if s < total else len(pontos) - 2
        t = (s - dist[i]) / ((dist[i + 1] - dist[i]) or 1)
        c = [pontos[i][n] + t * (pontos[i + 1][n] - pontos[i][n]) for n in range(3)]
        r = raios[i] + t * (raios[i + 1] - raios[i])
        d = [pontos[i + 1][n] - pontos[i][n] for n in range(3)]
        R = int(r + 1.5)
        meio = tuple(round(v) for v in c)
        for p in _degraus(ant, meio) if ant else [meio]:        # o miolo anda de face em face: galho fino na diagonal não fica preso só pela quina
            cel.setdefault(p, (r, s / total, _eixo(d)))
        ant = meio
        for x in range(round(c[0]) - R, round(c[0]) + R + 1):
            for y in range(round(c[1]) - R, round(c[1]) + R + 1):
                for z in range(round(c[2]) - R, round(c[2]) + R + 1):
                    q = math.dist((x, y, z), c)
                    if q <= r + 0.5 * (o.ruido(chave, x + 3.1 * y, z + 1.7 * y, 2.2) - 0.5) and ((x, y, z) not in cel or q < cel[x, y, z][0]):
                        cel[x, y, z] = (q, s / total, _eixo(d))
                        a, b = ((x - c[0], y - c[1], z - c[2])[n] for n in range(3) if "xyz"[n] != _eixo(d))
                        sulco[x, y, z] = math.sin(3 * math.atan2(a, b) + giro + 0.12 * s) > 0.35
    for (x, y, z), (q, u, eixo) in cel.items():
        ponta = serrado[0] and u < 0.6 / total or serrado[1] and u > 1 - 0.6 / total
        if oco and q < oco:
            continue
        o.por(x, y, z, S(f"stripped_{casca}_log", axis=eixo) if ponta else S(f"{veio if veio and sulco.get((x, y, z)) else casca}_wood", axis=eixo))
    return {p: u for p, (_, u, _) in cel.items()}


def prato_de_raiz(o: Obra, centro, rumo, raio: float, casca: str = "oak", chave: str = "raiz") -> set:
    """O disco de terra e raiz que o tronco leva quando tomba: no plano que corta `rumo` (dx, dz), com as raízes saindo em raios desiguais."""
    cx, cy, cz = centro
    n = math.hypot(*rumo)
    fx, fz = rumo[0] / n, rumo[1] / n                           # para onde o tronco vai; o prato fica de costas
    cel = set()
    R = int(raio + 3)
    for x in range(round(cx) - R, round(cx) + R + 1):
        for z in range(round(cz) - R, round(cz) + R + 1):
            for y in range(round(cy) - R, round(cy) + R + 1):
                dx, dy, dz = x - cx, y - cy, z - cz
                frente, lado = dx * fx + dz * fz, -dx * fz + dz * fx
                q, ang = math.hypot(lado, dy), math.atan2(dy, lado)
                fora = raio * (0.72 + 0.5 * o.ruido(chave, 5 * math.cos(ang) + 9, 5 * math.sin(ang) + 9, 1.3))
                fundo = 1.3 * (1 - (q / (raio * 1.25)) ** 2)
                if q <= fora and -fundo - 0.5 <= frente <= 0.5:
                    de_raiz = q > fora * 0.72 or o.ruido(chave + "veio", ang * 3, q, 0.8) > 0.62
                    o.por(x, y, z, S("mangrove_roots", waterlogged=False) if q > fora * 0.86 else S(f"{casca}_wood", axis="y") if de_raiz else
                          S("rooted_dirt" if o.acaso(chave, x, y, z) < 0.7 else "coarse_dirt"))
                    cel.add((x, y, z))
    return cel


def pedra(o: Obra, centro, raios, material, chave: str = "pedra", rugoso: float = 0.5, enterra: bool = True) -> set:
    """Um matacão: elipsoide de contorno tremido, com o pé enterrado. material(x, y, z) -> State."""
    (cx, cy, cz), (rx, ry, rz) = centro, raios
    cel = set()
    for x in range(math.floor(cx - rx - 1), math.ceil(cx + rx + 1) + 1):
        for z in range(math.floor(cz - rz - 1), math.ceil(cz + rz + 1) + 1):
            for y in range(math.floor(cy - ry - 1), math.ceil(cy + ry + 1) + 1):
                q = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2)
                if q <= 1 + rugoso * (o.ruido(chave, x + 2.3 * y, z - 1.9 * y, 2.4) - 0.5):
                    cel.add((x, y, z))
    if enterra:
        for x, z in {(x, z) for x, _, z in cel}:
            pe = min(y for a, y, b in cel if (a, b) == (x, z))
            if pe <= cy:                                        # a barriga que passa do chão fica no ar só onde a pedra avança de verdade
                cel |= {(x, y, z) for y in range(o.g(x, z), pe)}
    for x, y, z in sorted(cel):
        o.por(x, y, z, material(x, y, z))
        o.rochedo.add((x, y, z))
    return cel


def faixa(pontos, largura: float, o: Obra | None = None, chave: str = "faixa") -> list:
    """Células a até `largura`/2 da linha; com `o`, a beirada treme."""
    xs, zs = [p[0] for p in pontos], [p[1] for p in pontos]
    R, out = math.ceil(largura) + 1, []
    for x in range(math.floor(min(xs)) - R, math.ceil(max(xs)) + R + 1):
        for z in range(math.floor(min(zs)) - R, math.ceil(max(zs)) + R + 1):
            d = 99.0
            for (ax, az), (bx, bz) in zip(pontos, pontos[1:]):
                dx, dz = bx - ax, bz - az
                k = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / ((dx * dx + dz * dz) or 1)))
                d = min(d, math.hypot(x - ax - k * dx, z - az - k * dz))
            if d <= largura / 2 + (0.9 * (o.ruido(chave, x, z, 2.1) - 0.5) if o else 0):
                out.append((x, z))
    return out


def roda(cx, cz, r, o: Obra | None = None, chave: str = "roda") -> list:
    return faixa([(cx, cz), (cx + 0.01, cz)], 2 * r, o, chave)


def chao(o: Obra, celulas, pesos, nome: str = "chao", escala: float = 2.6, limpa: int = 2) -> None:
    """A pele do chão gasta do miolo para a beira: `pesos` [(bloco, peso), ...] na ordem do mais pisado para o menos, e cada bloco fica com a sua parte da área.
    O ruído entorta a beira sem soltar retalho no meio: sorteado célula a célula, o chão leu "colcha de retalhos" em seis rodadas de crítica cega.
    Não mexe no que a obra já pôs nem na água."""
    celulas = list(dict.fromkeys(celulas))
    total = sum(p for _, p in pesos)
    fundo, resta, d = {}, set(celulas), 0
    while resta:                                                                             # quantos passos da beira: 0 nela
        casca = {(x, z) for x, z in resta if any((x + i, z + j) not in resta for i, j in LADOS)}
        fundo.update(dict.fromkeys(casca, d))
        resta, d = resta - casca, d + 1
    nota = {(x, z): 0.55 * (1 - fundo[x, z] / max(1, d - 1)) + 0.45 * o.ruido(nome, x, z, max(escala, 3.4)) for x, z in celulas}
    posto = {c: (k + 0.5) / len(nota) for k, c in enumerate(sorted(nota, key=lambda c: (nota[c], c)))}
    for x, z in celulas:
        g = o.g(x, z)
        if o.cheio(x, g, z) or (x, z) in getattr(o, "agua_real", ()):
            continue
        k = posto[x, z] * total
        for bloco, p in pesos:
            k -= p
            if k <= 0:
                break
        if bloco is not None:
            o.por(x, g, z, S(bloco, snowy=False) if bloco == "grass_block" else S(bloco) if isinstance(bloco, str) else bloco)
            for y in range(1, limpa + 1):
                if not o.cheio(x, g + y, z):
                    o.ar(x, g + y, z)


def meio_degrau(o: Obra, celulas, laje: str = "mud_brick_slab") -> set:
    """Onde a cena repintou a trilha (`chao` limpa o que estava por cima, e a laje do terreno vai junto), devolve o meio degrau: a coluna que tem um vizinho
    um bloco mais alto, dentro de `celulas`, ganha uma laje. Chamar depois dos objetos."""
    celulas = set(celulas)
    onde = {(x, z) for x, z in celulas if not o.cheio(x, o.g(x, z) + 1, z) and any((x + i, z + j) in celulas and o.g(x + i, z + j) == o.g(x, z) + 1 for i, j in LADOS)}
    for x, z in sorted(onde):
        o.por(x, o.g(x, z) + 1, z, S(laje, type="bottom", waterlogged=False))
    return onde


TERRA = ("grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "moss_block", "mud", "farmland", "mycelium")


def panela(o: Obra, x, z, g: int, pote, eixo: str = "x", pau: str = "spruce_fence") -> None:
    """Panela de fogo de chão: dois paus fincados, a travessa, a corrente e a panela em cima da chama. `g` é o nível do chão debaixo do fogo.
    Sem a armação o caldeirão lê como um bloco cinza parado no ar (crítica cega, 2027-01-01)."""
    i, j = (1, 0) if eixo == "x" else (0, 1)
    lados = ("east", "west") if eixo == "x" else ("south", "north")
    o.por(x, g + 1, z, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
    o.por(x, g + 2, z, pote)
    o.por(x, g + 3, z, S("chain", axis="y", waterlogged=False))
    o.por(x, g + 4, z, S(pau, waterlogged=False, **{lados[0]: True, lados[1]: True}))
    for k, para in ((1, lados[1]), (-1, lados[0])):
        for y in range(o.g(x + i * k, z + j * k) + 1, g + 5):
            o.por(x + i * k, y, z + j * k, S(pau, waterlogged=False, **({para: True} if y == g + 4 else {})))


def planta(o: Obra, x, z, s) -> bool:
    """A flor no chão de (x, z), se ali há terra e nada em cima: o barranco muda de pele, e flor em pedra o jogo arranca."""
    g = o.g(x, z)
    c = o.b.get((x, g, z)) or o.terreno.get((x, g, z))
    if c is None or c.name.split(":")[1] not in TERRA or o.cheio(x, g + 1, z) or (x, z) in getattr(o, "agua_real", ()):
        return False
    o.por(x, g + 1, z, s)
    return True


def cabe_tufo(o: Obra, quem: str, x, y, z) -> bool:
    """O broto enrolado e a moita passam do bloco deles: o broto pede o de cima e os quatro lados livres, e a moita, nenhum broto encostado."""
    volta = [o.b.get((x + i, y, z + j)) for i, j in DIRS.values()]
    if quem == "broto":
        return not o.cheio(x, y + 1, z) and all((s is None or s.name == "minecraft:air") for s in volta) and not any(o.cheio(x + i, y, z + j) for i, j in DIRS.values())
    return quem != "moita" or not any(s is not None and s.name == "oldstories:giant_fiddlehead" for s in volta)


def sem_pedra_solta(o: Obra, ate: int = 40) -> int:
    """Tira a pedra que ficou no ar depois dos cortes da água e da trilha: grupo de `o.rochedo` com até `ate` blocos que não encosta em mais nada. Devolve quantas."""
    resta, n = {p for p in o.rochedo if p in o.b and o.cheio(*p)}, 0
    while resta:
        ini = resta.pop()
        grupo, fila, preso = [ini], [ini], False
        while fila:
            p = fila.pop()
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
                if q in resta:
                    resta.discard(q)
                    grupo.append(q)
                    fila.append(q)
                elif q not in o.rochedo and o.cheio(*q):
                    preso = True
            if len(grupo) > ate and len(grupo) % 64 == 0:
                preso = True                    # grande assim é o corpo da obra
        if not preso and len(grupo) <= ate:
            for p in grupo:
                o.tirar(*p)
                o.rochedo.discard(p)
            n += len(grupo)
    return n


def mato(o: Obra, celulas, quanto: float = 0.4, chave: str = "mato", pesos=(("short_grass", 4), ("fern", 4), ("broto", 1.2), ("moita", 1.6), ("large_fern", 1.2), ("azalea", 0.5))) -> int:
    """A encosta que se come de verde: plantas em moitas (ruído largo), nunca salpicadas por igual, só em terra com o céu livre logo acima. Devolve quantas."""
    from .kit import papel
    n, total = 0, sum(p for _, p in pesos)
    for x, z in celulas:
        g, m = o.g(x, z), o.ruido(chave, x, z, 3.1)
        if o.acaso(chave, x, z) > quanto * (2.1 * m):
            continue
        c = o.b.get((x, g, z)) or o.terreno.get((x, g, z))
        if c is None or c.name.split(":")[1] not in TERRA or o.cheio(x, g + 1, z) or (x, z) in getattr(o, "agua_real", ()):
            continue
        k = (0.65 * o.ruido(chave + "qual", x, z, 2.2) + 0.35 * o.acaso(chave, "qual", x, z)) * total
        for quem, p in pesos:
            k -= p
            if k <= 0:
                break
        vira = ("north", "east", "south", "west")[int(o.acaso(chave, "vira", x, z) * 4)]
        if not cabe_tufo(o, quem, x, g + 1, z):
            quem = "fern"
        if quem == "large_fern":
            if o.cheio(x, g + 2, z):
                continue
            o.por(x, g + 1, z, S("large_fern", half="lower"))
            o.por(x, g + 2, z, S("large_fern", half="upper"))
        else:
            o.por(x, g + 1, z, papel(quem, face="floor", facing=vira, look=int(o.acaso(chave, "look", x, z) * 2)) if quem in ("broto", "moita") else S(quem))
        n += 1
    return n


def copa(o: Obra, centro, raios, folhas, chave: str = "copa", solta: float = 0.5, pende: float = 0.0) -> set:
    """Uma nuvem de folha achatada, de contorno tremido e barriga reta. folhas: [(nome do bloco, peso), ...], misturadas em mancha e não folha a folha.
    `pende`: a chance de a beirada de baixo escorrer de 1 a 3 blocos."""
    (cx, cy, cz), (rx, ry, rz) = centro, raios
    total, cel = sum(p for _, p in folhas), set()
    for x in range(math.floor(cx - rx) - 1, math.ceil(cx + rx) + 2):
        for z in range(math.floor(cz - rz) - 1, math.ceil(cz + rz) + 2):
            for y in range(math.floor(cy - ry * 0.45), math.ceil(cy + ry) + 1):
                q = math.hypot((x - cx) / rx, (z - cz) / rz, (y - cy) / (ry if y >= cy else ry * 0.45))
                if q <= 1 + solta * (o.ruido(chave, x + 1.7 * y, z - 1.3 * y, 2.0) - 0.55) and not o.cheio(x, y, z):
                    cel.add((x, y, z))
    for x, y, z in sorted(cel):
        if (x, y - 1, z) not in cel and o.acaso(chave, "pende", x, z) < pende and math.hypot((x - cx) / rx, (z - cz) / rz) > 0.55:
            cel |= {p for k in range(1, 2 + int(3 * o.acaso(chave, "quanto", x, z))) if not o.cheio(*(p := (x, y - k, z)))}
    for x, y, z in sorted(cel):
        k = (0.7 * o.ruido(chave + "cor", x + y, z - y, 3.2) + 0.3 * o.acaso(chave, x, y, z)) * total
        for nome, p in folhas:
            k -= p
            if k <= 0:
                break
        o.por(x, y, z, S(nome, distance=1, persistent=True, waterlogged=False))
    return cel


def arvore_torta(o: Obra, pe, pontas, folhas, casca: str = "oak", grosso: float = 1.5, chave: str = "torta", pende: float = 0.25, raizes: int = 4) -> None:
    """A árvore de beira de pedra: um tronco que sai de `pe` (x, y, z) e se abre em `pontas` [(x, y, z, raio da nuvem), ...], cada uma com a sua nuvem de folha.
    A primeira ponta é a do tronco; as outras saem dele, na altura em que o galho já faz sentido. Raiz à mostra por cima da pedra."""
    px, py, pz = pe
    tx, ty, tz, tr = pontas[0]
    joelho = (px + (tx - px) * 0.25, py + (ty - py) * 0.5, pz + (tz - pz) * 0.15)
    meio = (px + (tx - px) * 0.6, py + (ty - py) * 0.8, pz + (tz - pz) * 0.55)
    tronco(o, [pe, joelho, meio, (tx, ty, tz)], [grosso, grosso * 0.8, grosso * 0.62, 0.55], casca, chave=chave)
    for k, (x, y, z, r) in enumerate(pontas[1:]):
        sai = joelho if k % 2 else meio
        tronco(o, [sai, ((sai[0] + x) / 2, (sai[1] + y) / 2 + 0.8, (sai[2] + z) / 2), (x, y, z)], [grosso * 0.55, 0.6, 0.5], casca, chave=f"{chave}g{k}")
    for k in range(raizes):
        a = 2 * math.pi * (k + 0.6 * o.acaso(chave, "r", k)) / raizes
        r = grosso * (1.7 + o.acaso(chave, "rr", k))
        x, z = px + math.cos(a) * r, pz + math.sin(a) * r
        g = o.g(round(x), round(z))
        if abs(g - py) < 5:
            tronco(o, [(px + math.cos(a) * grosso * 0.6, py + 1.2, pz + math.sin(a) * grosso * 0.6), (x, g + 0.4, z)], [0.8, 0.5], casca, chave=f"{chave}r{k}")
    for k, (x, y, z, r) in enumerate(pontas):
        copa(o, (x, y + 0.6, z), (r, max(1.6, r * 0.55), r * (0.85 + 0.3 * o.acaso(chave, "a", k))), folhas, f"{chave}c{k}", 0.6, pende)


def linha_de_celulas(pontos) -> list:
    """As células de uma linha quebrada, na ordem, sem pular de quina: cada uma encosta de lado na seguinte."""
    out = []
    for a, b in zip(pontos, pontos[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 4 or 1
        for k in range(n + 1):
            c = (round(a[0] + (b[0] - a[0]) * k / n), round(a[1] + (b[1] - a[1]) * k / n))
            if out and c == out[-1]:
                continue
            if out and c[0] != out[-1][0] and c[1] != out[-1][1]:
                out.append((c[0], out[-1][1]))
            out.append(c)
    return list(dict.fromkeys(out))


def cortina(o: Obra, quanto: float = 0.4, chave: str = "cortina", acima: int = 3, folhas=("_leaves",)) -> int:
    """Os fios do salgueiro: pendem da barriga da copa que a obra pôs e param a `acima` blocos do chão ou da água. Em manchas. Devolve quantos blocos."""
    n = 0
    for (x, y, z), s in sorted(o.b.items()):
        if not s.name.endswith(folhas) or o.cheio(x, y - 1, z) or (x, y - 1, z) in o.b or o.ruido(chave, x, z, 2.0) > quanto * 1.5 or o.acaso(chave, x, z) > 0.75:
            continue
        piso = max(o.g(x, z), 0 if (x, z) in getattr(o, "agua_real", ()) else -99)
        fim = max(piso + acima + int(3 * o.acaso(chave, "fim", x, z)), y - 3 - int(7 * o.ruido(chave + "c", x, z, 2.4)))
        for yy in range(y - 1, fim - 1, -1):
            if (x, yy, z) in o.b or o.cheio(x, yy, z):
                break
            o.por(x, yy, z, papel_("cortina_salgueiro"))
            n += 1
    return n


def papel_(nome):
    from .kit import papel
    return papel(nome, part="single")


def folha_na_agua(o: Obra, cx: int, cz: int, raio: float, corte: float, y: int, flor: bool = False) -> set:
    """Uma folha gigante (a mesma dos nenúfares do terreno) boiando em cima da água de nível y. Só onde há água embaixo e nada por cima. `flor`: com o lótus
    gigante aberto em cima (raio 4 para mais), que de longe é o que diz que aquilo é folha, e não bandeja."""
    from ..terreno import gigantes
    molha = lambda x, z: (s := o.b.get((x, y, z)) or o.terreno.get((x, y, z))) is not None and s.name == "minecraft:water"
    cel = {(cx + x, cz + z): s for (x, z), s in gigantes.forja.folha_gigante(raio, corte).items()
           if molha(cx + x, cz + z) and not o.cheio(cx + x, y + 1, cz + z) and (cx + x, y + 1, cz + z) not in o.b}
    for (x, z), s in cel.items():
        o.por(x, y + 1, z, s.with_(**{n: (x + dx, z + dz) in cel for n, dx, dz in gigantes.forja.VIZ}))
    if flor:
        from osw.build.template import Template
        t = Template()
        for (x, z), s in cel.items():
            t.set(x, 0, z, s)
        gigantes._flor(t, cx, cz)
        for (x, yy, z), s in t.blocks.items():
            if yy:
                o.por(x, y + 1 + yy, z, s)
    return set(cel)


def seco(o: Obra, x, z, raio: int = 5) -> tuple[int, int]:
    """A coluna mais perto de (x, z) com chão fora d'água e nada em cima: galho e cesto caem na margem, e peça sem água dentro abre bolsa de ar no rio."""
    livre = lambda q: q not in getattr(o, "agua_real", ()) and not o.cheio(q[0], o.g(*q) + 1, q[1])
    perto = sorted(((i * i + j * j, x + i, z + j) for i in range(-raio, raio + 1) for j in range(-raio, raio + 1)))
    return next(((a, b) for _, a, b in perto if livre((a, b))), (x, z))


def aterro(o: Obra, celulas, T: int, topo, volta=None, ate: int = 5) -> set:
    """Enche as colunas até T e desce em volta, sem pressa e nunca mais de um bloco por passo, até encontrar o chão: o terreiro de uma
    cena na encosta emenda no morro, e não acaba em muro de terra. `topo(x, y, z)` no que é plano, `volta(x, y, z)` no talude (capim, se não vier). Só sobe o
    chão. Devolve as colunas mexidas."""
    volta = volta or (lambda x, y, z: S("grass_block", snowy=False))
    agua, plano = getattr(o, "agua_real", ()), {tuple(c) for c in celulas}
    alvo, R = {c: T for c in plano}, int(ate / 0.62) + 1
    beira = [c for c in plano if any((c[0] + i, c[1] + j) not in plano for i, j in LADOS)]
    for x in range(min(x for x, _ in plano) - R, max(x for x, _ in plano) + R + 1):
        for z in range(min(z for _, z in plano) - R, max(z for _, z in plano) + R + 1):
            if (x, z) not in plano:
                longe = min(math.hypot(x - i, z - j) for i, j in beira)
                y = T - math.ceil(0.62 * longe + 0.7 * (o.ruido("talude", x, z, 5.0) - 0.5))      # a rampa é função da distância: vizinho nunca difere de mais de um
                if T - ate <= y:
                    alvo[x, z] = min(y, T)
    feitas = set()
    for (x, z), y in sorted(alvo.items()):
        g = o.g(x, z)
        if g >= y or (x, z) in agua:
            continue
        for yy in range(g, y):
            if not o.cheio(x, yy, z):
                o.por(x, yy, z, S("dirt"))
        if not o.cheio(x, y, z):
            o.por(x, y, z, (topo if (x, z) in plano else volta)(x, y, z))
        for yy in (y + 1, y + 2):
            if not o.cheio(x, yy, z):
                o.ar(x, yy, z)
        o.chao[x, z] = y
        feitas.add((x, z))
    return feitas


def abrir(o: Obra, celulas, alvo, topo, face=None) -> set:
    """Cava o barranco para a cena aparecer: cada coluna desce até alvo(x, z), e a parede do corte vira `face(x, y, z)` (pedra). Só corta, nunca aterra."""
    cels = {(x, z): int(alvo(x, z)) for x, z in celulas if o.g(x, z) > alvo(x, z) and not o.cheio(x, o.g(x, z), z)}
    for (x, z), y in cels.items():
        _cortar(o, x, z, y)
        for yy in range(o.g(x, z) + 1, o.g(x, z) + 4):
            if not o.cheio(x, yy, z):
                o.ar(x, yy, z)
        o.chao[x, z] = y
        o.por(x, y, z, topo(x, y, z) if callable(topo) else topo)
    if face is not None:
        for (x, z), y in cels.items():
            for i, j in LADOS:
                q = (x + i, z + j)
                for yy in range(y + 1, o.g(*q) + 1):
                    if not o.cheio(q[0], yy, q[1]) and yy < o.g(*q):
                        o.por(q[0], yy, q[1], face(q[0], yy, q[1]))
    return set(cels)


def pocos(o: Obra, niveis, pedra_, leito=None, abre: int = 3) -> dict:
    """niveis: [(y da água, células), ...] de cima para baixo. A borda de cada poço sobe até a água dele com `pedra_`, o chão que estiver acima se abre, e
    onde um poço encosta no de baixo a água cai sozinha (`agua.assentar`). Devolve {(x, z): y}."""
    agua = {}
    for y, cels in niveis:
        for c in cels:
            agua.setdefault(tuple(c), y)
    leito = leito or (lambda x, y, z: S("gravel"))
    for (x, z), y in agua.items():
        for yy in range(y + 1, max(o.g(x, z), y) + abre + 1):
            o.ar(x, yy, z)
        for yy in range(min(o.g(x, z), y - 1), y):
            o.por(x, yy, z, leito(x, yy, z))
        o.por(x, y, z, S("water", level=0))
    for (x, z), y in agua.items():
        for i, j in LADOS:
            q = (x + i, z + j)
            if q in agua:
                continue
            for yy in range(o.g(*q), y + 1):
                if not o.cheio(q[0], yy, q[1]):
                    o.por(q[0], yy, q[1], pedra_(q[0], yy, q[1]))
    return agua
