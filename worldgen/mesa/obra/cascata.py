"""Água que anda: bacia com vertedouro, riacho que desce em degraus, e o que a água faz na pedra (docs/LUGAR_METODO.md, "Água").

    b = bacia(o, celulas, y, pedra)                     um poço cheio até y, com a beira fechada em pedra e o fundo em cuia
    verter(o, [b1, b2, ...], quantos, largura)          abre bocas na beira onde embaixo há água: braços estreitos, cada um de uma largura
    riacho(o, pontos, nasce, foz, ...)                  leito que desce da nascente à foz em degraus curtos, com poço no pé de cada queda
    correr_e_fechar(o)                                  roda a água do jogo e tapa com pedra o que vazou; deixa tudo parado
    prateleiras(o, pedra)                               quebra a queda alta em lances, cada um saindo um pouco do de cima
    vestir(o)                                           véu na queda, espuma e bruma no pé, musgo e samambaia na pedra molhada

Por que existe. Até 2027-01-02 cada nível era um tanque de fontes: a água não tinha corrente, a queda era uma folha reta e a pedra em volta estava seca ("flat, sem
vida, sem brilho"). O que se mediu no mapa do Wynncraft e nas cachoeiras de verdade (docs/LUGAR_METODO.md, seção 11):

  - a queda é **estreita**: de 3 a 6 de largo para 20 a 60 de alto. Largura acima de um terço da altura já lê como cortina;
  - o rio largo cai em **braços**, separados por pedra, cada um de uma altura e de uma largura;
  - a queda alta **quebra em prateleira**, e cada lance sai um pouco para o lado do de cima;
  - no pé há um **poço** três vezes mais largo que a queda, mais fundo, e a água sai dele por uma boca só;
  - o riacho não tem trecho parado de mais de sete blocos: é a **corrente** do jogo (níveis 1 a 7) que inclina a água e a faz andar. Fonte só na cabeceira e no poço;
  - a pedra que segura a boca é mais alta que a água, e a que apanha respingo é verde.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import agua as ag
from .encaixe import _cortar
from .kit import Obra, S, papel

LADOS = ((1, 0), (-1, 0), (0, 1), (0, -1))
RUMO = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
MUSGO = ("mossy_cobblestone", "moss_block", "mossy_cobblestone", "mossy_stone_bricks")


@dataclass
class Bacia:
    cels: set
    y: int
    beira: set = field(default_factory=set)
    bocas: list = field(default_factory=list)          # [{(x, z), ...}]: cada braço por onde ela verte


def _livre(o: Obra, x, y, z) -> bool:
    s = o.b.get((x, y, z), o.terreno.get((x, y, z)))
    return (s is None or s.name == "minecraft:air") and y > _pe(o, x, z) or s is not None and s.name != "minecraft:air" and ag._tipo(s) == "leva" and s.name != "minecraft:water"


def _pe(o: Obra, x, z) -> int:
    """O chão que o lugar tem embaixo, antes da obra."""
    return getattr(o, "chao_teste", o.chao).get((x, z), -1)


def mancha(o: Obra, cx, cz, rx, rz, chave="mancha", solto=0.9) -> set:
    """Células de uma elipse de contorno torto: o poço redondo lê como tanque."""
    return {(x, z) for x in range(int(cx - rx * 1.5) - 1, int(cx + rx * 1.5) + 2) for z in range(int(cz - rz * 1.5) - 1, int(cz + rz * 1.5) + 2)
            if ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1 + solto * (o.ruido(chave, x, z, max(1.6, min(rx, rz) * 0.7)) - 0.5) * 2}


def bacia(o: Obra, cels, y: int, pedra, leito=None, fundura: int = 3, abre: int = 4, alto: float = 0.22) -> Bacia:
    """Enche `cels` até y. O fundo é uma cuia (fica mais raso na beira), a beira sobe até y com `pedra`, e aqui e ali um bloco a mais (`alto`)."""
    cels = set(map(tuple, cels))
    leito = leito or (lambda x, y, z: S("gravel" if o.ruido("leito", x, z, 2.0) < 0.45 else "stone" if o.ruido("leito", x, z, 2.0) < 0.75 else "mossy_cobblestone"))
    dentro, resta, d = {}, set(cels), 1
    while resta:
        casca = {(x, z) for x, z in resta if any((x + i, z + j) not in resta for i, j in LADOS)}
        dentro.update(dict.fromkeys(casca, d))
        resta, d = resta - casca, d + 1
    for (x, z), d in dentro.items():
        f = min(fundura, d + (o.acaso("fundo", x, z) < 0.3))
        for yy in range(y + 1, max(o.g(x, z), y) + abre + 1):
            if not o.cheio(x, yy, z) or yy <= o.g(x, z) or (x, yy, z) in o.rochedo:
                o.ar(x, yy, z)
        o.por(x, y - f, z, leito(x, y - f, z))
        for yy in range(y - f - 1, _pe(o, x, z), -1):                                        # calça até achar pedra
            if o.cheio(x, yy, z):
                break
            o.por(x, yy, z, pedra(x, yy, z))
            o.rochedo.add((x, yy, z))
        for yy in range(y - f + 1, y + 1):
            o.por(x, yy, z, S("water", level=0))
        o.chao[x, z] = y - f
    b = Bacia(cels, y)
    for x, z in cels:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                q = (x + i, z + j)
                if q in cels or q in b.beira:
                    continue
                if (q[0], y, q[1]) in o.b and o.b[q[0], y, q[1]].name == "minecraft:water":
                    continue                                                                 # encosta noutra bacia do mesmo nível
                b.beira.add(q)
                topo = y + (o.acaso("beira", *q) < alto)
                for yy in range(min(_pe(o, *q), y), topo + 1):
                    if yy > _pe(o, *q) and not o.cheio(q[0], yy, q[1]):
                        o.por(q[0], yy, q[1], pedra(q[0], yy, q[1]))
                        o.rochedo.add((q[0], yy, q[1]))
                o.chao[q] = max(o.g(*q), topo)
    return b


def _cai(o: Obra, x, y, z, ate=70) -> tuple[int, bool]:
    """Da célula (x, y, z), quanto a água desce e se ela acaba em água."""
    for k in range(1, ate):
        s = o.b.get((x, y - k, z), o.terreno.get((x, y - k, z)))
        if s is not None and s.name == "minecraft:water":
            return k, True
        if not _livre(o, x, y - k, z):
            return k, False
    return ate, False


def verter(o: Obra, bacias, quantos=(2, 3), largura=(1, 3), minimo: int = 2, seco: bool = False, fura: int = 4) -> list:
    """Abre as bocas: trechos da beira de cada bacia por onde a água, furando até `fura` blocos de pedra, cai pelo menos `minimo` e acaba em água (ou em qualquer chão,
    com `seco`). Os braços ficam longe uns dos outros e nunca têm a mesma largura. Devolve [(bacia, boca, queda)]; `boca` inclui o rego furado na beira."""
    feitos = []
    for n, b in enumerate(bacias):
        cand, rego = {}, {}
        for x, z in b.beira:
            for i, j in LADOS:
                if (x - i, z - j) not in b.cels:
                    continue
                canal, q = [(x, z)], (x + i, z + j)
                while len(canal) <= fura and q not in b.cels and not _livre(o, q[0], b.y, q[1]):
                    if o.cheio(q[0], b.y + 3, q[1]):                                         # parede alta: isso não é beira, é o pé da pedra de cima
                        break
                    canal.append(q)
                    q = (q[0] + i, q[1] + j)
                if q in b.cels or not _livre(o, q[0], b.y, q[1]):
                    continue
                k, molha = _cai(o, q[0], b.y, q[1])
                if k >= minimo and (molha or seco) and k - 1.5 * len(canal) > cand.get((x, z), -99):
                    cand[x, z], rego[x, z] = k - 1.5 * len(canal), canal
        alvo = quantos if isinstance(quantos, int) else quantos[0] + int(o.acaso("bocas", n) * (quantos[1] - quantos[0] + 1))
        larguras = [largura[0] + (k + int(o.acaso("larga", n) * 7)) % (largura[1] - largura[0] + 1) for k in range(alvo)]
        usados = set()
        for w in sorted(larguras, reverse=True):
            livres = [c for c in cand if all(math.dist(c, u) > 4 + 0.3 * len(b.cels) ** 0.5 for u in usados)]
            if not livres:
                break
            c = max(livres, key=lambda c: (cand[c] + 5 * o.acaso("boca", n, *c), c))         # a mais alta e de beira mais fina ganha, com sorte no meio
            boca = {c}
            while len(boca) < w:
                viz = [q for p in boca for i, j in LADOS if (q := (p[0] + i, p[1] + j)) in cand and q not in boca]
                if not viz:
                    break
                boca.add(min(viz, key=lambda q: (math.dist(q, c), q)))
            usados |= boca
            canais = sorted({q for p in boca for q in rego[p]}, key=lambda q: (math.dist(q, c), q))
            for k, (x, z) in enumerate(canais):
                for yy in range(b.y + 1, b.y + 4):
                    if o.cheio(x, yy, z):
                        o.ar(x, yy, z)
                if not o.cheio(x, b.y - 1, z):
                    o.por(x, b.y - 1, z, S("mossy_cobblestone"))
                    o.rochedo.add((x, b.y - 1, z))
                o.por(x, b.y, z, S("water", level=0)) if k == 0 or (x, z) not in boca or o.acaso("cheia", x, z) < 0.5 else o.ar(x, b.y, z)
                o.chao[x, z] = b.y - 1
            tudo = set(canais)
            b.bocas.append(tudo)
            feitos.append((b, tudo, cand[c]))
            for x, z in {(p[0] + i, p[1] + j) for p in tudo for i, j in LADOS} - tudo - b.cels:    # as pedras que seguram a boca passam da água
                if o.cheio(x, b.y, z) and o.b[x, b.y, z].name != "minecraft:water" and not o.cheio(x, b.y + 1, z) and o.acaso("ombro", x, z) < 0.6:
                    o.por(x, b.y + 1, z, o.b[x, b.y, z])
                    o.rochedo.add((x, b.y + 1, z))
    return feitos


def linha(pontos, passo: float = 0.5, torto: float = 0.0, o: Obra | None = None, chave: str = "rio") -> list:
    """Os pontos [(x, z), ...] numa curva lisa (Catmull-Rom), a cada `passo`, com o balanço da corrente."""
    P = [pontos[0], *pontos, pontos[-1]]
    fora, falta = [], 0.0
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        n = max(2, int(math.dist(b, c) / 0.1))
        for k in range(n):
            t = k / n
            q = tuple(0.5 * (2 * b[m] + (c[m] - a[m]) * t + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * t * t + (3 * b[m] - a[m] - 3 * c[m] + d[m]) * t ** 3) for m in (0, 1))
            if not fora or math.dist(fora[-1], q) >= passo:
                fora.append(q)
    if torto and o is not None:
        out = []
        for k, (x, z) in enumerate(fora):
            a, b = fora[max(0, k - 2)], fora[min(len(fora) - 1, k + 2)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            m = math.hypot(dx, dz) or 1.0
            v = torto * 2 * (o.ruido(chave + "torto", k * passo, 0, 6.0) - 0.5) * min(1.0, k / 6, (len(fora) - 1 - k) / 6)
            out.append((x - dz / m * v, z + dx / m * v))
        fora = out
    return fora


def perfil(o: Obra, n: int, passo: float, desce: int, quedas, chave="rio") -> list:
    """Quanto a água já desceu em cada amostra. `quedas`: [(fração do caminho, altura)]; o que sobra desce em degraus de um bloco, a cada 2 a 5, longe do poço das
    quedas grandes."""
    grandes = sorted((min(n - 2, max(2, int(t * n))), a) for t, a in quedas)
    resta = desce - sum(a for _, a in grandes)
    if resta < 0:
        raise ValueError(f"as quedas pedem {desce - resta} blocos e o caminho só desce {desce}")
    livre = [k for k in range(3, n - 2) if all(not -int(1.5 / passo) <= k - g <= int((2.5 + a * 0.35) / passo) for g, a in grandes)]
    passos = []
    if resta and livre:
        for m in range(resta):
            k = (m + 0.5 + 0.55 * (o.acaso(chave, "passo", m) - 0.5)) / resta
            passos.append(livre[min(len(livre) - 1, int(k * len(livre)))])
    out, y = [], 0
    for k in range(n):
        y += sum(a for g, a in grandes if g == k) + passos.count(k)
        out.append(y)
    return out


def riacho(o: Obra, pontos, nasce: int, foz: int, largura=(1.0, 2.0), quedas=(), pedra=None, leito=None, topo=None, torto: float = 1.0, poco: float = 1.0, chave: str = "rio",
           ombro: bool = True) -> dict:
    """O leito de `pontos[0]` (água em y=nasce) até `pontos[-1]` (água em y=foz). Cada trecho plano é curto e corre; o trecho comprido e o pé de queda viram poço.
    Os barrancos descem até a água em rampa de pedra e musgo. Não põe a corrente: chame `correr_e_fechar(o)` depois. Devolve {(x, z): y da água}."""
    passo = 0.5
    cs = linha(pontos, passo, torto, o, chave)
    n = len(cs)
    pf = perfil(o, n, passo, nasce - foz, quedas, chave)
    pedra = pedra or (lambda x, y, z: S("mossy_cobblestone" if o.ruido(chave + "veio", x + y, z, 2.2) > 0.5 else "stone"))
    leito = leito or (lambda x, y, z: S("gravel" if o.acaso("leito", x, z) < 0.5 else "stone" if o.acaso("leito", x, z) < 0.8 else "mossy_cobblestone"))
    topo = topo or (lambda x, y, z: S("moss_block" if o.ruido(chave + "topo", x, z, 2.4) < 0.6 else "grass_block"))
    saltos = [(k, pf[k] - pf[k - 1]) for k in range(1, n) if pf[k] - pf[k - 1] >= 3]
    meia = []
    for k in range(n):
        w = largura[0] + (largura[1] - largura[0]) * o.ruido(chave + "larga", k * passo, 7, 5.0)
        for g, a in saltos:
            if 0 <= k - g <= (3 + a * 0.5) / passo:                                          # o poço no pé: três vezes a boca, e fecha de novo na saída
                u = (k - g) * passo / (3 + a * 0.5)
                w = max(w, poco * (1.2 + a * 0.28) * math.sin(math.pi * min(1.0, 0.25 + 0.75 * u)) ** 0.6 + 0.5)
            elif -2 <= k - g < 0:
                w = min(w, largura[0] + 0.3)                                                 # e a boca é o ponto mais estreito
        meia.append(w)
    canal, amostra = {}, {}
    for k, (cx, cz) in enumerate(cs):
        r = meia[k]
        for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
            for z in range(math.floor(cz - r), math.ceil(cz + r) + 1):
                d = math.hypot(x - cx, z - cz)
                if d <= r and d < canal.get((x, z), (99, 0))[0]:
                    canal[x, z] = (d, k)
    for (x, z), (d, k) in canal.items():
        kk = min(n - 1, max(0, k + round(2.6 * (o.ruido(chave + "boca", x, z, 1.7) - 0.5))))       # a boca é torta
        amostra[x, z] = kk
    nivel = {c: nasce - pf[k] for c, k in amostra.items()}
    trechos, ini = [], 0
    for k in range(1, n + 1):
        if k == n or pf[k] != pf[ini]:
            trechos.append((ini, k))
            ini = k
    para = [False] * n
    for a, b in trechos:
        if a == 0 or b == n or (b - a) * passo > 6.5 or any(g == a for g, _ in saltos):
            para[a:b] = [True] * (b - a)
    fundo = {}
    for c, k in amostra.items():
        y = nivel[c]
        x, z = c
        raso = not para[k] or k < 4 / passo and not saltos
        perto = any((x + i, z + j) not in canal for i, j in LADOS)
        f = 1 if raso or perto else 2 + (o.acaso("fundo", x, z) < 0.35)
        teto = max([o.g(x, z), y] + [yy for yy in range(y, y + 18) if (x, yy, z) in o.rochedo])
        if o.g(x, z) > y - f:
            _cortar(o, x, z, y - f)
        for yy in range(y - f + 1, teto + 4):
            o.ar(x, yy, z)
        for yy in range(min(_pe(o, x, z), y - f), y - f + 1):
            if yy > _pe(o, x, z) - 2:
                o.por(x, yy, z, leito(x, yy, z) if yy == y - f else pedra(x, yy, z))
                o.rochedo.add((x, yy, z))
        if para[k]:
            for yy in range(y - f + 1, y + 1):
                o.por(x, yy, z, S("water", level=0))
        fundo[c] = y - f
        o.chao[x, z] = y - f
    o.por(*(lambda c: (c[0], nivel[c], c[1]))(min(amostra, key=lambda c: amostra[c])), S("water", level=0))
    _barrancos(o, nivel, pedra, topo, chave)
    if ombro:
        for g, a in saltos:
            _ombros(o, cs, g, a, nasce - pf[g - 1], meia[g - 1], nivel, pedra, chave)
    o.riachos = getattr(o, "riachos", []) + [nivel]
    return nivel


def _barrancos(o: Obra, nivel: dict, pedra, topo, chave, ate: int = 5):
    """Em volta do leito: o que está baixo sobe até segurar a água, e o que está alto desce em rampa."""
    perto, frente, d = {}, dict(nivel), 0
    while d < ate:
        d += 1
        nova = {}
        for (x, z), y in frente.items():
            for i, j in LADOS:
                q = (x + i, z + j)
                if q not in nivel and q not in perto:
                    nova[q] = max(nova.get(q, -99), y)
        perto.update({q: (d, y) for q, y in nova.items()})
        frente = nova
    for (x, z), (d, y) in sorted(perto.items()):
        g = o.g(x, z)
        if (x, z) in getattr(o, "agua_real", ()):
            continue
        baixo = min((v for i in (-1, 0, 1) for j in (-1, 0, 1) if (v := nivel.get((x + i, z + j))) is not None), default=y)
        if d == 1:
            segura = max(v for i, j in LADOS if (v := nivel.get((x + i, z + j))) is not None)
            alvo = segura + (o.acaso(chave, "pedra", x, z) < 0.3)
            for yy in range(g + 1, alvo + 1):
                if not o.cheio(x, yy, z):
                    o.por(x, yy, z, pedra(x, yy, z))
                    o.rochedo.add((x, yy, z))
            if g < alvo:
                o.chao[x, z] = alvo
                continue
        lim = (baixo if d == 1 else y) + round(1.35 * d + 2.2 * (o.ruido(chave + "talude", x, z, 3.0) - 0.35))
        if g > lim and not o.cheio(x, g, z):
            _cortar(o, x, z, lim)
            for yy in range(lim + 1, g + 4):
                if not o.cheio(x, yy, z):
                    o.ar(x, yy, z)
            o.chao[x, z] = lim
            o.por(x, lim, z, pedra(x, lim, z) if d <= 2 and o.ruido(chave + "nua", x, z, 2.0) > 0.45 else topo(x, lim, z))


def _ombros(o: Obra, cs, k, alt, y, meia, nivel, pedra, chave):
    """Duas pedras desiguais seguram a boca da queda, e uma terceira racha a água quando ela é larga."""
    from .natureza import pedra as matacao
    a, b = cs[max(0, k - 4)], cs[min(len(cs) - 1, k + 1)]
    dx, dz = b[0] - a[0], b[1] - a[1]
    m = math.hypot(dx, dz) or 1.0
    dx, dz = dx / m, dz / m
    cx, cz = cs[k - 1]
    for lado in (-1, 1):
        r = 0.8 + 0.09 * alt + 0.7 * o.acaso(chave, "ombro", k, lado)
        fora = meia + r * 0.95
        px, pz = cx - dz * lado * fora - dx * (0.4 + r), cz + dx * lado * fora - dz * (0.4 + r)         # atrás da boca: na frente, tapava a queda de quem olha
        antes = set(o.b)
        for p in sorted(matacao(o, (px, y - 0.6 + o.acaso(chave, "alto", k, lado), pz), (r, r * (0.9 + 0.5 * o.acaso(chave, "pe", k, lado)), r), pedra, f"{chave}{k}{lado}", 0.6)):
            if (p[0], p[2]) in nivel and p not in antes:
                o.ar(*p) if p[1] > nivel[p[0], p[2]] - 1 else None


def correr_e_fechar(o: Obra, pedra=None, permitido=None, voltas: int = 8) -> int:
    """Corre a água e tapa com pedra a que saiu do plano e pisou em chão firme: a que só cai fica. `permitido(x, y, z)`: por onde ela pode andar além dos leitos.
    Depois assenta. Devolve quantas pedras pôs."""
    pedra = pedra or (lambda x, y, z: S("mossy_cobblestone"))
    leitos = {}
    for r in getattr(o, "riachos", []):
        leitos.update(r)
    def dentro(x, y, z):
        return (x, z) in leitos and y >= leitos[x, z] - 3 or permitido is not None and permitido(x, y, z)
    n = 0
    for _ in range(voltas):
        molhado = ag.correr(o.b, o.terreno)
        fora = [p for poca in ag.no_piso(o.b, molhado, o.terreno) for p in poca if not dentro(*p)]
        # quem encosta no leito é o furo; o resto seca sozinho quando ele fecha
        furo = [p for p in fora if any(dentro(p[0] + i, p[1], p[2] + j) and (p[0] + i, p[1], p[2] + j) in molhado for i, j in LADOS)] or fora
        if not furo:
            break
        for p in furo:
            o.por(*p, pedra(*p))
            o.rochedo.add(p)
            o.chao[p[0], p[2]] = max(o.g(p[0], p[2]), p[1])
            n += 1
    ag.assentar(o)
    return n


def prateleiras(o: Obra, pedra, cada=(5, 8), minimo: int = 8, sobra: float = 0.3) -> set:
    """Quebra a queda alta. Em cada braço de `minimo` blocos ou mais põe, a cada `cada`, uma laje saindo da parede que apanha parte dos fios: a água bate nela, abre, e
    cai de novo um ou dois blocos à frente, torta em relação ao lance de cima. `sobra`: a parte dos fios que passa reto pelo lado. Chame com a água já corrida; depois
    chame `correr_e_fechar` outra vez. Devolve as colunas por onde a água pode passar a andar."""
    cai = {(x, z): (y1, y0) for x, z, y1, y0 in quedas_de(o.b) if y1 - y0 + 1 >= minimo}
    bracos, resta = [], set(cai)
    while resta:
        g, fila = set(), [resta.pop()]
        while fila:
            c = fila.pop()
            g.add(c)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    q = (c[0] + i, c[1] + j)
                    if q in resta:
                        resta.discard(q)
                        fila.append(q)
        bracos.append(g)
    anda = set()
    for n, g in enumerate(sorted(bracos, key=min)):
        alto, baixo = max(cai[c][0] for c in g), min(cai[c][1] for c in g)
        y, lado = alto, 1 if o.acaso("lado", n) < 0.5 else -1
        while True:
            y -= cada[0] + int(o.acaso("lance", n, y) * (cada[1] - cada[0] + 1))
            if y - baixo < 3:
                break
            atras = [(i, j) for c in g for i, j in LADOS if o.cheio(c[0] + i, y, c[1] + j) and (c[0] + i, c[1] + j) not in g]
            if not atras:
                continue
            i, j = max(set(atras), key=lambda d: (atras.count(d), d))
            i, j = -i, -j                                                                    # para fora da parede
            ao_lado = lambda c: (c[0] * -j + c[1] * i) * lado
            fios = sorted(g, key=ao_lado)
            pega = fios[:max(1, round(len(fios) * (1 - sobra)))]
            lado = -lado
            laje = {(c[0] + k * i, c[1] + k * j) for c in pega for k in ((-1, 0, 1) if o.acaso("sai", n, y, *c) < 0.6 else (-1, 0))}
            pontas = {(c[0] + a, c[1] + b) for c in laje for a, b in LADOS} - laje
            for x, z in sorted(laje):
                for k in range(0, 1 + int(2.4 * o.acaso("bojo", x, y, z))):
                    if (x, z) not in cai or k == 0:
                        o.por(x, y - k, z, pedra(x, y - k, z))
                        o.rochedo.add((x, y - k, z))
            for x, z in sorted(laje):                                                        # os lados são altos: sem isso a água abria em leque e virava cortina
                if (x, z) not in cai and any((x + a * j, z + a * i) not in laje for a in (1, -1)) and o.acaso("lado", x, y, z) < 0.85:
                    o.por(x, y + 1, z, pedra(x, y + 1, z))
                    o.rochedo.add((x, y + 1, z))
            fora = [c for c in laje if (c[0] + i, c[1] + j) not in laje]
            for x, z in sorted(fora)[1:]:                                                    # a beirada da laje segura a água, menos numa boca
                if len(fora) > 2 and o.acaso("beirada", x, y, z) < 0.45 and (x, z) not in cai:
                    o.por(x, y + 1, z, pedra(x, y + 1, z))
                    o.rochedo.add((x, y + 1, z))
            anda |= laje | pontas
    return anda


def quedas_de(blocos: dict) -> list:
    """As colunas de água que cai: [(x, z, y de cima, y de baixo)]."""
    cai = {p for p, s in blocos.items() if s.name == "minecraft:water" and int(s.get("level") or 0) >= 8}
    out = []
    for x, y, z in cai:
        if (x, y + 1, z) in cai:
            continue
        b = y
        while (x, b - 1, z) in cai:
            b -= 1
        out.append((x, z, y, b))
    return out


def medir_quedas(blocos: dict, minimo: int = 4) -> list:
    """Cada braço de queda com `minimo` blocos ou mais: [{em, largura, altura, lances, parede}]. Braço é o conjunto de colunas de água caindo que se tocam.
    largura: o maior lado em planta; lances: quantas vezes a água muda de coluna ao descer; parede: a maior largura reta (colunas da mesma linha, com a boca no mesmo y)."""
    cols = {}
    for x, z, y1, y0 in quedas_de(blocos):
        cols.setdefault((x, z), []).append((y1, y0))
    resta, out = {(x, z, k) for (x, z), v in cols.items() for k in range(len(v))}, []
    while resta:
        g, fila = [], [resta.pop()]
        while fila:
            x, z, k = fila.pop()
            g.append((x, z, *cols[x, z][k]))
            y1, y0 = cols[x, z][k]
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for q in range(len(cols.get((x + i, z + j), ()))):
                        c = (x + i, z + j, q)
                        if c in resta and cols[x + i, z + j][q][0] >= y0 - 2 and cols[x + i, z + j][q][1] <= y1 + 2:
                            resta.discard(c)
                            fila.append(c)
        alto, baixo = max(c[2] for c in g), min(c[3] for c in g)
        if alto - baixo + 1 < minimo:
            continue
        reta = 0
        for eixo in (0, 1):
            linhas = {}
            for c in g:
                if c[2] - c[3] + 1 >= minimo:
                    linhas.setdefault((c[1 - eixo], c[2]), set()).add(c[eixo])
            for v in linhas.values():
                n = 0
                for u in sorted(v):
                    n = n + 1 if u - 1 in v else 1
                    reta = max(reta, n)
        xs, zs = [c[0] for c in g], [c[1] for c in g]
        out.append(dict(em=(round(sum(xs) / len(g)), alto, round(sum(zs) / len(g))), largura=max(max(xs) - min(xs), max(zs) - min(zs)) + 1, altura=alto - baixo + 1,
                        lances=len({c[2] for c in g if c[2] - c[3] >= 1}), parede=reta, colunas=len(g)))
    return sorted(out, key=lambda q: -q["colunas"])


def vestir(o: Obra, verde: float = 0.55, espuma: float = 1.0, bruma: int = 3, musgo=("fern", "moss_carpet", "broto", "fern", "moita")) -> dict:
    """O que a água faz em volta: véu desfiado na frente da queda, espuma no poço, bruma no pé, e a pedra molhada que enverdece. Rode por último, com a água parada."""
    from .natureza import TERRA, cabe_tufo, sem_pedra_solta
    sem_pedra_solta(o)
    b = lambda p: o.b.get(p) or o.terreno.get(p)
    agua = lambda p: (s := b(p)) is not None and s.name == "minecraft:water"
    fonte = lambda p: agua(p) and b(p).get("level") == "0"
    livre = lambda p: o.b.get(p, o.terreno.get(p)) is None and p[1] > o.g(p[0], p[2]) or (s := b(p)) is not None and s.name == "minecraft:air"
    conta = {"veu": 0, "espuma": 0, "bruma": 0, "verde": 0}
    qs = [q for q in quedas_de(o.b) if q[2] - q[3] >= 1]
    pes = []
    for x, z, y1, y0 in sorted(qs):
        for i, j in LADOS:
            f = [y for y in range(y0, y1 + 1) if livre((x + i, y, z + j))]
            if len(f) < 2:
                continue
            fio = o.acaso("fio", x, z)                                                       # cada coluna é um fio: cheia, rala ou só a água do jogo
            for y in f:
                fim, cabeca = y == y0 and agua((x, y - 1, z)), y == y1 and agua((x, y, z)) and not agua((x, y + 1, z))
                if cabeca:
                    look = int(o.acaso("crista", x, y, z) * 2)
                elif fim:
                    look = 6 + int(o.acaso("franja", x, z) * 2)
                elif fio < 0.34:
                    look = (2, 3, 2, 4)[int(o.acaso("corpo", x, y, z) * 4)]
                elif fio < 0.72:
                    look = 5
                else:
                    continue
                o.por(x + i, y, z + j, papel("veu", face="wall", facing=RUMO[i, j], look=look), so_vazio=False)
                conta["veu"] += 1
        if agua((x, y0 - 1, z)) or fonte((x, y0 - 1, z)):
            pes.append((x, y0 - 1, z, y1 - y0 + 1))
    postas = set()
    for x, y, z, alt in pes:
        r = min(3, 1 + alt // 6)
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                d = math.hypot(i, j)
                p = (x + i, y + 1, z + j)
                if d > r + 0.3 or p in postas or not livre(p) or not fonte((p[0], y, p[2])) or o.acaso("espuma", *p) > espuma * (1.15 - 0.28 * d):
                    continue
                postas.add(p)
                if d <= 1.01 and o.acaso("bruma", *p) * bruma < 1.0:
                    o.por(*p, papel("bruma", face="floor", facing="north", look=min(1, alt // 7) if o.acaso("gota", *p) < 0.7 else 2))
                    conta["bruma"] += 1
                else:
                    look = (6 if o.acaso("monte", *p) < 0.35 else 5) if d <= 1.01 else 0 if d <= 2 else 4
                    o.por(*p, papel("espuma", face="floor", facing=("north", "east", "south", "west")[int(o.acaso("vira", *p) * 4)], look=look))
                    conta["espuma"] += 1
    # a pedra que toca a água, e a que fica logo acima dela
    molhada = set()
    for p, s in list(o.b.items()):
        if s.name != "minecraft:water":
            continue
        for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (1, 1, 0), (-1, 1, 0), (0, 1, 1), (0, 1, -1)):
            q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
            if q in o.rochedo and q not in molhada and o.cheio(*q):
                molhada.add(q)
    for q in sorted(molhada):
        k = o.ruido("umido", q[0] + q[1] * 0.7, q[2] + q[1] * 0.4, 2.1)
        if k > 1 - verde:
            o.b[q] = S(MUSGO[int(o.acaso("qual", *q) * 4) % 2 if livre((q[0], q[1] + 1, q[2])) else 0])
        c = (q[0], q[1] + 1, q[2])
        if livre(c) and o.acaso("planta", *q) < 0.34 * verde / 0.55:
            quem = musgo[int(o.acaso("especie", *q) * len(musgo))]
            if not cabe_tufo(o, quem, *c):
                quem = "fern"
            if quem != "moss_carpet" and o.b[q].name.split(":")[1] not in TERRA:
                o.b[q] = S("moss_block")
            o.por(*c, S(quem) if quem in ("fern", "moss_carpet", "short_grass") else papel(quem, face="floor", facing=("north", "east", "south", "west")[int(o.acaso("giro", *q) * 4)],
                                                                                          look=int(o.acaso("look", *q) * 2)))
            conta["verde"] += 1
    return conta


def acender(o: Obra, cada: int = 5, minimo: int = 8) -> int:
    """A queda alta que se vê de noite: uma luz verde na pedra de trás (a lanterna do mar acende branca com shader), a cada `cada` blocos mais ou menos, e só onde a água cobre a única face que não está na rocha.
    De dia é a água que parece clara; de noite é a linha por onde se acha o lugar. Para o marco, não para toda queda: luz em toda parte não aponta para nada.
    Rode depois de `vestir`. Devolve quantas pôs."""
    b = lambda p: o.b.get(p) or o.terreno.get(p)
    agua = lambda p: (s := b(p)) is not None and s.name == "minecraft:water"
    viz = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    feitas: list = []
    for x, z, y1, y0 in sorted(quedas_de(o.b)):
        if y1 - y0 + 1 < minimo:
            continue
        for y in range(y1 - 1, y0, -1):
            for i, j in LADOS:
                p = (x + i, y, z + j)
                if p not in o.rochedo or not o.cheio(*p) or any(math.dist(p, q) < cada + 1.5 * o.acaso("acende", *p) for q in feitas):
                    continue
                if all(agua(q) or o.cheio(*q) for d in viz for q in [(p[0] + d[0], p[1] + d[1], p[2] + d[2])]):
                    feitas.append(p)
    for p in feitas:
        o.por(*p, S("verdant_froglight", axis="y"))
    return len(feitas)
