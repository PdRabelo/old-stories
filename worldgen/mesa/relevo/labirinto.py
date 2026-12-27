"""Labirinto de fendas num platô (o ensaio do /relevo, 2026-11-30): gera pincéis que já existem, sem pincel novo.

A planta é uma árvore (labirinto perfeito: um só caminho entre dois pontos, becos sem saída) sobre uma grade torta de
células dentro do contorno. Cada aresta da árvore é uma fenda (`desfiladeiro` com `piso`: o fundo fica no chão da
campina e as fendas que se cruzam não afundam em dobro). A árvore vira poucas linhas longas (cada galho uma linha,
com o meio de cada aresta torto), umas largas (ravinas com vegetação e cogumelos de pedra) e outras estreitas. O
centro é uma clareira (`nivelar` com borda `arrimo`, contorno irregular). As travessias por cima são `arco` (pontes de
pedra) sobre fendas estreitas. Uma só boca para a campina.

    gerar(contorno, ...) -> {"itens": [...], "entrada": [x, z], "centro": [x, z], "travessias": [...]}
    conferir(v, itens, caixa, piso, entrada, centro) -> {"ligado": bool, "caminho": n, ...}  (o fundo é andável?)

    python -m mesa relevo labirinto <id> <marca> [--entrada x z] [--semente n] [--topo y] [--piso y]
        escreve out/relevo/<id>/proposta.yaml (uma variação, cipós achados no chão de verdade, a ruína do centro como
        lote-rascunho e os 3 becos mais fundos como alfinetes); depois: croquis / propor / lugar / aceitar
"""

from __future__ import annotations

import math
import random

import numpy as np
from matplotlib.path import Path as MPath


def limpar(pts, minimo=8.0) -> list[list[int]]:
    """Tira os pontos colados (o rabisco à mão deixa vértices repetidos)."""
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) >= minimo:
            out.append([int(p[0]), int(p[1])])
    if len(out) > 3 and math.dist(out[0], out[-1]) < minimo:
        out.pop()
    return out


def _dist_borda(pts, q) -> float:
    P = np.asarray(pts, float)
    A, B = P, np.roll(P, -1, axis=0)
    AB = B - A
    t = np.clip(((q - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-9), 0, 1)
    return float(np.min(np.hypot(*(A + AB * t[:, None] - q).T)))


def _circulo(c, r, rng, n=28, ruido=0.22) -> list[list[int]]:
    fases = [rng.uniform(0, 6.3) for _ in range(3)]
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rr = r * (1 + ruido * (0.6 * math.sin(2 * a + fases[0]) + 0.3 * math.sin(3 * a + fases[1])
                               + 0.25 * math.sin(5 * a + fases[2])))
        out.append([int(round(c[0] + rr * math.cos(a))), int(round(c[1] + rr * math.sin(a)))])
    return out


def irregular(pts, rng, passo=16.0, amp=26.0, baias=4) -> list[list[int]]:
    """O contorno do rabisco recortado (regra 0: irregularidade > padrão): cada lado vira uma linha que entra e sai
    (ondas largas e miúdas, sempre para dentro do rabisco) e `baias` reentrâncias fundas em lugares sorteados."""
    P = np.asarray(pts, float)
    c = P.mean(0)
    area2 = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    sentido = 1.0 if area2 > 0 else -1.0
    amostras, normais, s_ = [], [], []
    tot = 0.0
    for a, b in zip(P, np.roll(P, -1, axis=0)):
        d = b - a
        L = float(np.hypot(*d))
        n = max(1, int(L // passo))
        nrm = sentido * np.array([-d[1], d[0]]) / max(L, 1e-9)       # para dentro
        for k in range(n):
            amostras.append(a + d * k / n)
            normais.append(nrm)
            s_.append(tot + L * k / n)
        tot += L
    s_ = np.asarray(s_)
    f = [rng.uniform(0, 6.3) for _ in range(4)]
    w = 2 * np.pi / tot
    onda = (0.5 + 0.5 * (0.55 * np.sin(3 * w * s_ + f[0]) + 0.3 * np.sin(7 * w * s_ + f[1])
                         + 0.15 * np.sin(17 * w * s_ + f[2])))
    fundo = amp * onda
    for _ in range(baias):
        s0, lg, pf = rng.uniform(0, tot), rng.uniform(30, 60), rng.uniform(25, 45)
        dd = np.minimum(np.abs(s_ - s0), tot - np.abs(s_ - s0))
        fundo = fundo + pf * np.clip(1 - (dd / lg) ** 2, 0, 1)
    out = [a + n_ * f_ for a, n_, f_ in zip(amostras, normais, fundo)]
    return [[int(round(q[0])), int(round(q[1]))] for q in out]


def gerar(contorno, *, semente=7, celula=44.0, topo=114, piso=73, margem=26.0, raio_centro=30.0,
          entrada_perto=None, largas=0.3, niveis=None, travessias=5, cogumelos=True, prefixo="lab",
          mesas_altas=4, agulhas=7, cristas=5, quebradas=3) -> dict:
    """Os pincéis do labirinto. `niveis` = [(contorno, topo), ...] planaltos a mais por dentro (mesas mais altas).
    `entrada_perto` = [x, z] fora ou na borda: a boca sai na célula da borda mais perto dele."""
    rng = random.Random(semente)
    rabisco = limpar(contorno)
    poly = irregular(rabisco, rng)
    P = np.asarray(poly, float)
    caminho = MPath(P)
    c0 = P.mean(0)
    # células: grade torta dentro do contorno, longe da borda
    x0, z0 = P.min(0)
    x1, z1 = P.max(0)
    cel = {}
    nx, nz = int((x1 - x0) // celula) + 2, int((z1 - z0) // celula) + 2
    for i in range(nx):
        for j in range(nz):
            q = np.array([x0 + (i + 0.5) * celula + rng.uniform(-0.28, 0.28) * celula,
                          z0 + (j + 0.5) * celula + rng.uniform(-0.28, 0.28) * celula])
            if caminho.contains_point(q) and _dist_borda(poly, q) >= margem:
                cel[(i, j)] = q
    # o centro: a célula mais perto do meio vira a clareira (as vizinhas dentro do raio somem nela)
    ic = min(cel, key=lambda k: np.hypot(*(cel[k] - c0)))
    centro = cel[ic].copy()
    for k in [k for k in cel if k != ic and np.hypot(*(cel[k] - centro)) < raio_centro + 6]:
        del cel[k]
    viz = {k: [n for n in ((k[0] + 1, k[1]), (k[0] - 1, k[1]), (k[0], k[1] + 1), (k[0], k[1] - 1)) if n in cel]
           for k in cel}
    # as vizinhas da clareira que sumiram: ligue a clareira às células em volta (até 2 passos de grade)
    viz[ic] = [k for k in cel if k != ic and abs(k[0] - ic[0]) + abs(k[1] - ic[1]) <= 2
               and np.hypot(*(cel[k] - centro)) < raio_centro + celula * 1.1]
    for k in viz[ic]:
        if ic not in viz[k]:
            viz[k].append(ic)
    # árvore: busca em profundidade com sorteio, a partir do centro (caminhos longos e becos)
    pai = {ic: None}
    pilha = [ic]
    while pilha:
        k = pilha[-1]
        livres = [n for n in viz[k] if n not in pai]
        if not livres:
            pilha.pop()
            continue
        n = rng.choice(livres)
        pai[n] = k
        pilha.append(n)
    # a boca: a célula de borda mais perto do ponto pedido, ligada para fora
    borda = sorted(cel, key=lambda k: _dist_borda(poly, cel[k]))[:max(8, len(cel) // 6)]
    alvo = np.asarray(entrada_perto if entrada_perto is not None else P[0], float)
    ib = min(borda, key=lambda k: np.hypot(*(cel[k] - alvo)))
    qb = cel[ib]
    # o ponto da borda do contorno mais perto da célula, e 30 blocos além dele
    A, B = P, np.roll(P, -1, axis=0)
    AB = B - A
    t = np.clip(((qb - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-9), 0, 1)
    pe = A + AB * t[:, None]
    m = int(np.argmin(np.hypot(*(pe - qb).T)))
    sai = pe[m] + (pe[m] - qb) / max(np.hypot(*(pe[m] - qb)), 1e-9) * 30
    # galhos: cada filho continua a linha do pai pelo primeiro filho; os outros começam linha nova
    filhos = {k: [] for k in pai}
    for k, p in pai.items():
        if p is not None:
            filhos[p].append(k)
    linhas = []

    def anda(k, linha):
        fs = filhos[k]
        rng.shuffle(fs)
        for n, f in enumerate(fs):
            if n == 0:
                linha.append(f)
                anda(f, linha)
            else:
                nova = [k, f]
                linhas.append(nova)
                anda(f, nova)

    raiz = [ic]
    linhas.append(raiz)
    anda(ic, raiz)
    linhas = [ln for ln in linhas if len(ln) >= 2]
    linhas.append([ib, "fora"])

    def ponto(k):
        return sai if k == "fora" else (centro if k == ic else cel[k])

    def polilinha(ln):
        out = []
        for a, b in zip(ln, ln[1:]):
            pa, pb = ponto(a), ponto(b)
            d = pb - pa
            nrm = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
            meio = (pa + pb) / 2 + nrm * rng.uniform(-0.22, 0.22) * celula
            if not out:
                out.append(pa)
            out += [meio, pb]
        return [[int(round(q[0])), int(round(q[1]))] for q in out]

    itens = [{"id": f"{prefixo}_plato", "pincel": "planalto", "pontos": poly, "topo": topo, "borda": "penhasco",
              "patamar": False, "recorte": 1.2,
              "por_que": "o platô inteiro: a mesa que as fendas racham (face de um lance, contorno recortado)"}]
    for n, (pts_, tp) in enumerate(niveis or []):
        itens.append({"id": f"{prefixo}_mesa_{n + 1}", "pincel": "planalto", "pontos": limpar(pts_), "topo": tp,
                      "borda": "penhasco", "patamar": False, "recorte": 1.6,
                      "por_que": "uma mesa mais alta: o platô sobe em degraus"})
    r2 = random.Random(semente + 1000)        # sorteio à parte: o labirinto não muda com estas peças
    # o horizonte quebrado (lição da gaveta: paredão chapado é reprovado): manchas de mesa mais alta no topo, de
    # tamanhos e alturas diferentes, algumas encostando na borda (a face sobe em lances desiguais)
    feitas = 0
    tentativas = 0
    while feitas < mesas_altas and tentativas < 200:
        tentativas += 1
        q = np.array([r2.uniform(x0, x1), r2.uniform(z0, z1)])
        r = r2.uniform(26, 58)
        if not caminho.contains_point(q) or np.hypot(*(q - centro)) < raio_centro + r + 30:
            continue
        if _dist_borda(poly, q) < r * 0.4:
            continue
        feitas += 1
        itens.append({"id": f"{prefixo}_alto_{feitas}", "pincel": "planalto",
                      "pontos": _circulo(q, r, r2, n=22, ruido=0.35), "topo": topo + r2.randint(6, 15),
                      "borda": "penhasco", "patamar": False, "recorte": 1.5,
                      "por_que": "mancha mais alta no topo: o horizonte sobe e desce, a face não é um muro só"})
    # a crista da face (retorno do primeiro portão: vista do chão, a face de fora era um muro de topo reto): mesas
    # mais altas montadas SOBRE a borda (a face sobe em lances desiguais) e trechos desmoronados que baixam a crista
    Pp = np.asarray(poly, float)
    usados = []
    for n in range(cristas + quebradas):
        for _ in range(60):
            q0 = Pp[r2.randrange(len(Pp))]
            if all(math.dist(q0, u) > 70 for u in usados) and math.dist(q0, sai) > 60:
                break
        usados.append(q0)
        dentro = c0 - q0
        dentro = dentro / max(np.hypot(*dentro), 1e-9)
        if n < cristas:
            # a crista em pedaços (2.º retorno: topo plano lia como "caixa"): 3 a 5 mesinhas encavaladas, cada uma
            # numa altura, a mais alta nem sempre no meio
            r = r2.uniform(30, 60)
            q = q0 + dentro * r * r2.uniform(0.15, 0.5)
            for m_ in range(r2.randint(3, 5)):
                ang = r2.uniform(0, 2 * math.pi)
                qq = q + np.array([math.cos(ang), math.sin(ang)]) * r * r2.uniform(0.0, 0.6)
                rr = r * r2.uniform(0.3, 0.6)
                itens.append({"id": f"{prefixo}_crista_{n + 1}_{m_ + 1}", "pincel": "planalto",
                              "pontos": _circulo(qq, rr, r2, n=18, ruido=0.45), "topo": topo + r2.randint(5, 24),
                              "borda": "penhasco", "patamar": False, "recorte": 2.0,
                              "por_que": "a crista quebrada em pedaços de alturas diferentes: o topo não é uma "
                                         "caixa, a face sobe e desce"})
        else:
            r = r2.uniform(18, 30)
            q = q0 + dentro * r * 0.2
            itens.append({"id": f"{prefixo}_quebrada_{n - cristas + 1}", "pincel": "deslocar",
                          "pontos": _circulo(q, r, r2, n=16, ruido=0.35), "quanto": -r2.randint(9, 15),
                          "largura": 5, "por_que": "a borda desmoronou aqui: a crista baixa (ainda alta demais para subir a pé)"})
    # agulhas soltas na campina, na frente da face (nas baías e pontas), mais baixas que o platô
    feitas = 0
    tentativas = 0
    Pr = np.asarray(rabisco, float)
    while feitas < agulhas and tentativas < 400:
        tentativas += 1
        i = r2.randrange(len(Pr))
        a, b = Pr[i], Pr[(i + 1) % len(Pr)]
        q0 = a + (b - a) * r2.random()
        fora = q0 - c0
        q = q0 + fora / max(np.hypot(*fora), 1e-9) * r2.uniform(26, 48)
        if caminho.contains_point(q) or _dist_borda(poly, q) < 24 or min(q) < 12:
            continue
        if math.dist(q, sai) < 50:
            continue
        feitas += 1
        itens.append({"id": f"{prefixo}_agulha_{feitas}", "pincel": "agulhas", "pontos": [[int(q[0]), int(q[1])]],
                      "quantidade": r2.randint(1, 3), "espalhar": 14, "raio": r2.uniform(5, 8),
                      "altura": r2.randint(22, 36),
                      "por_que": "pedaço do platô que ficou para trás: quebra a linha da face vista de longe"})
    raio_plato = max(np.hypot(*(P - c0).T))
    fendas = []
    for n, ln in enumerate(sorted(linhas, key=len, reverse=True)):
        pts_ = polilinha(ln)
        meio = np.asarray(pts_, float).mean(0)
        larga = (len(ln) >= 3 and rng.random() < largas) if niveis is None else \
            (np.hypot(*(meio - centro)) > 0.55 * raio_plato and len(ln) >= 3)
        if ln[-1] == "fora":
            larga = False
        if larga:
            lg = rng.randint(20, 26)
            fu = lg - rng.randint(3, 6)
        else:
            fu = rng.randint(9, 12)
            lg = fu + rng.randint(1, 3)
        it = {"id": f"{prefixo}_fenda_{n + 1:02d}", "pincel": "desfiladeiro", "pontos": pts_, "largura": lg,
              "fundo": fu, "profundidade": 80, "piso": piso,
              "por_que": ("a boca: a única entrada por baixo" if ln[-1] == "fora" else
                          "ravina larga: luz, vegetação e cogumelos de pedra" if larga else "fenda estreita")}
        itens.append(it)
        fendas.append((it, larga, pts_))
    itens.append({"id": f"{prefixo}_clareira", "pincel": "nivelar", "pontos": _circulo(centro, raio_centro, rng),
                  "altura": piso, "borda": "arrimo", "por_que": "a clareira do centro, onde está a ruína"})
    # travessias por cima: pontes de pedra sobre fendas estreitas, longe da boca e da clareira
    cand = []
    for it, larga, pts_ in fendas:
        if larga or it["por_que"].startswith("a boca"):
            continue
        for a, b in zip(pts_[1::2], pts_[2::2]):
            pa, pb = np.asarray(a, float), np.asarray(b, float)
            q = (pa + pb) / 2
            if np.hypot(*(q - centro)) < raio_centro + 25:
                continue
            cand.append((it, q, pb - pa))
    rng.shuffle(cand)
    escolhidas = []
    for it, q, d in cand:
        if len(escolhidas) >= travessias:
            break
        if any(np.hypot(*(q - e[1])) < celula * 2.2 for e in escolhidas):
            continue
        escolhidas.append((it, q, d))
    pontes = []
    for n, (it, q, d) in enumerate(escolhidas):
        nrm = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
        r = it["largura"] / 2 + 7
        a, b = q + nrm * r, q - nrm * r
        pontes.append({"id": f"{prefixo}_ponte_{n + 1}", "pincel": "arco",
                       "pontos": [[int(a[0]), int(a[1])], [int(b[0]), int(b[1])]], "vao": 3, "grossura": 5,
                       "largura": 5, "pe": 1.6, "aspero": 1.0, "pele": "rocha_do_labirinto",
                       "por_que": "uma das poucas travessias por cima (ponte de pedra natural)"})
    itens += pontes
    rochas = []
    if cogumelos:
        for it, larga, pts_ in fendas:
            if not larga:
                continue
            q = pts_[len(pts_) // 2]
            rochas.append(q)
        if rochas:
            itens.append({"id": f"{prefixo}_cogumelos", "pincel": "cogumelo", "pontos": rochas, "altura": [12, 20],
                          "chapeu": [5, 7], "pele": "rocha_do_labirinto", "por_que": "as ravinas largas ganham cogumelos de pedra no fundo"})
    # os becos sem saída mais fundos (folhas da árvore mais longe do centro, contando arestas)
    prof = {}
    for k in pai:
        n, q = 0, k
        while pai[q] is not None:
            q = pai[q]
            n += 1
        prof[k] = n
    folhas = sorted((k for k in pai if not filhos[k] and k != ib), key=lambda k: -prof[k])
    becos = [{"ponto": [int(cel[k][0]), int(cel[k][1])], "arestas": prof[k]} for k in folhas]
    return {"itens": itens, "entrada": [int(sai[0]), int(sai[1])], "centro": [int(centro[0]), int(centro[1])],
            "becos": becos, "raio_centro": raio_centro,
            "celulas": len(cel), "fendas": len(fendas), "pontes": len(pontes)}


def conferir(v, itens, caixa, piso, entrada, centro, folga=2) -> dict:
    """O fundo do labirinto é andável da boca até a clareira? (relevo do recorte com os itens; fundo = chão até
    piso + 1 + folga; busca em largura com degrau de até 1 bloco)."""
    from collections import deque
    from ..terreno.marcas import plano
    from ..terreno.montar import Contexto, _itens
    from ..terreno.previa import vitrine_com
    from ..terreno.relevo import relevo_recorte
    x0, z0, w, d = caixa
    vd = vitrine_com(v, [dict(it, estado="proposta") for it in itens])
    terreno, _ = _itens(vd, plano(v))
    ctx = Contexto(vitrine=v.semente, nivel_do_mar=int(v.config["nivel_do_mar"]),
                   tamanho=(v.config["tamanho"]["x"], v.config["tamanho"]["z"]))
    h = np.floor(relevo_recorte(x0, z0, w, d, terreno, ctx)).astype(int)
    fundo = h <= piso + 1 + folga
    ini = (int(entrada[1]) - z0, int(entrada[0]) - x0)
    fim = (int(centro[1]) - z0, int(centro[0]) - x0)
    ini = (min(max(ini[0], 0), d - 1), min(max(ini[1], 0), w - 1))
    dist = {ini: 0}
    fila = deque([ini])
    while fila:
        z, x = fila.popleft()
        for dz, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (z + dz, x + dx)
            if 0 <= n[0] < d and 0 <= n[1] < w and n not in dist and fundo[n] and abs(h[n] - h[z, x]) <= 1:
                dist[n] = dist[(z, x)] + 1
                fila.append(n)
    return {"ligado": fim in dist, "caminho": dist.get(fim), "fundo_colunas": int(fundo.sum()),
            "alcancadas": len(dist), "h": h, "dist": dist}


def pontos_de_cipo(h, caixa, contorno, n_fora=8, n_dentro=8, semente=7, alto=20) -> list[list[int]]:
    """Os pontos das cortinas de cipó, escolhidos no chão de verdade (h do recorte com as propostas): colunas ao pé
    de uma face de `alto`+ blocos, metade fora do platô (a escalada de fora) e metade dentro das fendas (rota de
    fuga do labirinto), espalhadas (no mínimo 40 blocos entre si)."""
    x0, z0, w, d = caixa
    hp = np.pad(h, 1, mode="edge")
    viz = np.max(np.stack([hp[1:-1, 2:], hp[1:-1, :-2], hp[2:, 1:-1], hp[:-2, 1:-1]]), axis=0)
    pe = (viz - h) >= alto
    zz, xx = np.nonzero(pe)
    X, Z = xx + x0, zz + z0
    dentro = MPath(np.asarray(contorno, float)).contains_points(np.c_[X, Z])
    rng = random.Random(semente)
    out = []
    for quer, n in ((False, n_fora), (True, n_dentro)):
        idx = [i for i in range(len(X)) if dentro[i] == quer]
        rng.shuffle(idx)
        feitos = []
        for i in idx:
            q = (int(X[i]), int(Z[i]))
            if all(math.dist(q, f) >= 40 for f in out + feitos):
                feitos.append(q)
            if len(feitos) >= n:
                break
        out += feitos
    return [list(q) for q in out]


def rascunho(v, rid: str, marca: str, entrada=None, semente=7, topo=114, piso=73, margem=48) -> dict:
    """O proposta.yaml do labirinto (o ensaio de 2026-11-30, refeito como comando)."""
    import yaml
    from . import OUT
    from ..terreno.previa import caixa_de
    m = next((x for x in v.marcas if x.get("id") == marca), None)
    if m is None or m.get("tipo") != "area":
        raise ValueError(f"'{marca}' não é uma área da mesa")
    poly = limpar(m["pontos"])
    caixa = list(caixa_de(v, marca, margem))
    a = gerar(poly, semente=semente, entrada_perto=entrada, prefixo=rid[:6], topo=topo, piso=piso)
    c = conferir(v, a["itens"], caixa, piso, a["entrada"], a["centro"])
    if not c["ligado"]:
        raise ValueError(f"o fundo não liga a boca ao centro (semente {semente}): tente outra semente")
    a["itens"].append({"id": f"{rid[:6]}_cipos", "pincel": "cipo",
                       "pontos": pontos_de_cipo(c["h"], caixa, poly, semente=semente), "raio": 9,
                       "por_que": "cortinas de cipó: por fora, a escalada; por dentro, a rota de fuga do labirinto"})
    ganchos = [{"tipo": "area", "classe": "lote",
                "pontos": _circulo(a["centro"], a["raio_centro"] - 6, random.Random(semente + 5), n=14, ruido=0.15),
                "texto": "ruína esquecida no coração do labirinto",
                "por_que": "o centro do labirinto: a recompensa de quem chega por baixo"}]
    for b in a["becos"][:3]:
        ganchos.append({"tipo": "alfinete", "x": b["ponto"][0], "z": b["ponto"][1],
                        "texto": f"beco sem saída ({b['arestas']} curvas do centro): um segredo aqui"})
    spec = {"pedido": m.get("texto") or "labirinto de fendas num platô", "alvo": marca, "caixa": caixa, "de": "norte",
            "escolhida": "a", "variacoes": {"a": {"titulo": "o platô rachado", "frase": "labirinto de fendas num platô",
                                                  "silhueta": "paredão quebrado, agulhas na frente",
                                                  "foco": "a boca", "itens": a["itens"]}},
            "ganchos": ganchos}
    pasta = OUT / rid
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "proposta.yaml").write_text("# Labirinto gerado por `mesa relevo labirinto` (mesa/relevo/labirinto.py)\n"
                                         + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False,
                                                          default_flow_style=None, width=140), encoding="utf-8")
    return {"arquivo": pasta / "proposta.yaml", "caminho": c["caminho"], "itens": len(a["itens"]),
            "entrada": a["entrada"], "centro": a["centro"]}


__all__ = ["conferir", "gerar", "limpar", "pontos_de_cipo", "rascunho"]
