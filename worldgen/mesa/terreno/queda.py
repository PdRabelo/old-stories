"""A queda de um rio do relevo (docs/LUGAR_METODO.md, "Água"): a boca larga vira braços, cada braço desce em lances, e entre eles fica a rocha.

`agua.niveis` só sabe que o rio cai `alt` blocos de uma amostra para a outra. Cavado ao pé da letra, isso é uma cortina: a largura inteira do rio despencando na mesma
linha, sem patamar nem pedra ("cachoeira flat, sem níveis diferentes, sem blocos diferentes ou vegetação", 2027-01-02: 40 de largura por 10 de altura). Aqui:

- **braços** (`lances`): a largura se parte em fios de 2 a 6 blocos, um deles o principal e fora do meio, com costela de rocha entre eles. A água fica com metade a dois terços da boca;
- **lances**: cada braço começa num ponto diferente (recuado ou adiantado) e cai em alturas desiguais, com prateleira de 2 a 4 blocos entre uma e outra; nunca dois iguais lado a lado;
- **pedra caída** no pé, dentro do poço;
- **o que a água faz em volta** (`pecas`): véu, espuma, bruma, musgo e planta na rocha molhada, com a mesma mão das cascatas de obra (`mesa/obra/cascata.py`, `vestir`).

Só mexe em coluna molhada do próprio rio, entre a boca e o poço. A rocha em volta é de `agua.moldar_queda`.
"""

from __future__ import annotations

import math

import numpy as np

from .campo import Grade, fbm

MINIMO = 3           # degrau a partir do qual a queda se parte
TENTATIVAS = 8       # quantos desenhos a boca experimenta até todo braço sair; nas duas últimas ela nem se parte


def _bracos(rng, a: float, b: float, alt: int, inteira: bool = False) -> list:
    """A boca de a até b em faixas [(de, até, é água)]. Larguras desiguais; um braço é o principal, e nunca no meio."""
    total = b - a
    if total < 6.0 or inteira:
        return [(a - 2, b + 2, True)]
    maior = float(np.clip(1.6 + alt * 0.28, 2.6, 5.0))
    quantos = max(2, int(round(total / (maior * 0.85 + 2.9))))
    agua = rng.uniform(2.0, maior, quantos)
    dono = int(rng.choice([k for k in range(quantos) if quantos < 3 or abs(k - (quantos - 1) / 2) >= 0.5]))
    agua[dono] = min(maior * 1.45, 7.0)
    pedra = rng.uniform(1.6, 4.2, quantos + 1)
    pedra[0] *= rng.choice([0.0, 0.5])                        # a beira da boca às vezes já é braço
    pedra[-1] *= rng.choice([0.0, 0.5])
    agua *= total * rng.uniform(0.52, 0.66) / agua.sum()
    pedra *= (total - agua.sum()) / pedra.sum()
    out, x = [], a
    for k in range(quantos):
        out.append((x, x + pedra[k], False))
        x += pedra[k]
        out.append((x, x + agua[k], True))
        x += agua[k]
    out.append((x, b, False))
    out = [(p, q, w) for p, q, w in out if q - p > 0.4]
    out[0] = (a - 3, out[0][1], out[0][2])
    out[-1] = (out[-1][0], b + 3, out[-1][2])
    return out


def _degraus(rng, alt: int, antes: int) -> list:
    """As alturas dos lances de um braço, desiguais, somando alt; nunca a mesma quantidade do vizinho, se der."""
    teto = int(np.clip(round(alt / 2.6), 1, 6))
    op = [n for n in range(1, teto + 1) if n != antes] or [1]
    if alt >= 9 and len(op) > 1:
        op = [n for n in op if n > 1]                         # queda alta nunca é um salto só
    n = int(rng.choice(op))
    peso = rng.uniform(0.35, 1.0, n)
    peso[int(rng.integers(n))] *= 1.9                          # um salto grande, os outros miúdos
    c = np.round(np.cumsum(peso) / peso.sum() * alt).astype(int)
    c[-1] = alt
    return sorted(set(int(k) for k in c if k > 0))


def _sai(hs, nv, meu, L: int, bracos: list) -> tuple:
    """(serve com folga, serve, colunas abertas) de um desenho da boca: serve quando todo braço tem por onde cair e três colunas caem; a folga é para a pedra solta do pé. Aberta é a coluna da água de cima encostada em coluna mais baixa: a conta que faz o jogo
    mandar a água correr (`regras_agua.bocas`). Braço sem nenhuma é água represada na beira do penhasco."""
    ar = (np.ceil(hs - 0.5) - 1 < L) & (nv < L)
    viz = np.zeros_like(ar)
    viz[1:] |= ar[:-1]
    viz[:-1] |= ar[1:]
    viz[:, 1:] |= ar[:, :-1]
    viz[:, :-1] |= ar[:, 1:]
    aberta = meu & (nv == L) & viz
    n = int(aberta.sum())
    todos = all((aberta & m).any() for m in bracos if m.any())
    return todos and n >= 4, todos and n >= 3, n


def lances(h, g: Grade, rio, iq: int, alt: int, cam, eu: int) -> bool:
    """Parte a queda `iq` do rio em braços e lances, direto no chão e na água por coluna. Devolve se mexeu."""
    if alt < MINIMO or rio.natural <= 0 or rio.cenario <= 0:
        return False
    from .agua import LEITOS, _gota
    n = len(rio.centro)
    boca = rio.centro[iq]
    d = rio.centro[min(iq + 5, n - 1)] - rio.centro[max(iq - 5, 0)]
    d = d / max(float(np.hypot(*d)), 1e-9)
    L, baixo = int(rio.nivel[iq]), int(rio.nivel[min(iq + 1, n - 1)])
    meia = float(max(rio.meia_e[iq], rio.meia_d[iq]))
    fundo = float(np.clip(2.5 + alt * 0.28, 3.0, 13.0))       # até onde as prateleiras avançam
    r = float(np.hypot(meia * 1.6 + 6, fundo + 12))
    sl = g.janela(boca[0] - r, boca[1] - r, boca[0] + r, boca[1] + r)
    if sl is None:
        return False
    X, Z = Grade(g.xs[sl[1]], g.zs[sl[0]]).malha()
    nv, dn, am = cam.nivel[sl].copy(), cam.dono[sl].copy(), cam.amostra[sl].copy()
    lt, pd, rc, hs = cam.leito[sl].copy(), cam.pedras[sl].copy(), cam.rocha[sl].copy(), h[sl].copy()
    k = am.astype(np.float64) - iq - 0.5                       # + para jusante; 0 é a linha da boca
    meu = (dn == eu) & (np.abs(k) <= fundo + 10) & ((nv == L) | (nv == baixo))
    v = -(X - boca[0]) * d[1] + (Z - boca[1]) * d[0]
    na_boca = meu & (np.abs(k) < 2.5)
    if na_boca.sum() < 3:
        return False
    a, b = float(v[na_boca].min()) - 0.5, float(v[na_boca].max()) + 0.5
    noutra = bool(rio.dentro[min(iq + 1, n - 1)])             # cai direto noutra água: os lances ficam todos para trás da boca
    antes_de_tudo = (hs, nv, dn, am, lt, pd, rc)
    melhor = None
    for vez in range(TENTATIVAS):
        rng = np.random.default_rng((rio.semente + 104729 * (iq + 1) + 7919 * vez) & 0x7FFFFFFF)
        sem = (rio.semente + 15485863 * (iq + 1) + 6007 * vez) & 0x7FFFFFFF
        hs, nv, dn, am, lt, pd, rc = (c.copy() for c in antes_de_tudo)
        vt = v + 1.1 * fbm(X, Z, sem, 5, 2)
        u = k + 1.5 * fbm(X, Z, sem + 1, 4, 2)
        pedra = LEITOS.index("minecraft:stone")
        mexeu, antes = np.zeros(nv.shape, bool), 0
        faixas = _bracos(rng, a, b, alt, vez >= TENTATIVAS - 2)
        solo = len(faixas) == 1
        for q, (p0, p1, agua) in enumerate(faixas):
            m = meu & (vt >= p0) & (vt < p1)
            if not m.any():
                continue
            if agua:
                ds = _degraus(rng, alt, antes)
                antes = len(ds)
                passo = rng.uniform(1.6, 3.4, len(ds)) * (1.0 + min(alt, 40) * 0.012)
                comeca = float(rng.uniform(-0.45, 0.3) * min(alt * 0.7, 7.0)) if not solo else -0.25 * float(passo[:-1].sum())
                if passo[:-1].sum() > fundo:
                    passo *= fundo / passo[:-1].sum()
                if noutra:
                    comeca = -float(passo[:-1].sum()) - 1.0
                beira = comeca + np.concatenate([[0.0], np.cumsum(passo[:-1])])
                nivel = np.full(nv.shape, L)
                for bj, dj in zip(beira, ds):
                    nivel = np.where(u > bj + 0.5 * fbm(X, Z, sem + 7 * q + int(dj), 3, 1), L - dj, nivel)
                no_poco = nivel == baixo
                meio = m & ~no_poco & ((k > 0) | (nivel < L))      # prateleira, ou a água de cima que avança
                hs[meio] = nivel[meio]
                desce = m & no_poco & (k <= 0)                     # a boca recuou: o poço entra
                hs[desce] = np.minimum(hs[desce], baixo - 1.0)
                nv[meio | desce] = nivel[meio | desce]
                lt[meio | desce] = pedra
                mexeu |= meio | desce
            else:                                                  # a costela: sobe acima da boca e desce quebrada até o poço
                alto = float(rng.uniform(1.0, 2.2) + min(alt, 30) * rng.uniform(0.02, 0.08))
                sai = float(rng.uniform(0.35, 1.0) * min(fundo, 9.0)) if not noutra else 0.0
                entra = float(rng.uniform(1.0, 3.5)) + (fundo * 0.6 if noutra else 0.0)
                lance = np.sort(rng.uniform(0.0, 1.0, int(rng.integers(1, 4)))) * (sai + 1.0)
                queda = np.zeros(nv.shape)
                for lj in lance:
                    queda = queda + np.where(u > lj + 1.2 * fbm(X, Z, sem + 90 + q, 3, 1), 1.0, 0.0)
                topo = L + alto + 1.3 * fbm(X, Z, sem + 50 + q, 3, 1) - (alt + alto - 1.5) * queda / (len(lance) + 0.6)
                meio = (p0 + p1) / 2 if 0 < q < len(faixas) - 1 else (p0 if q == 0 else p1)
                fina = np.abs(vt - meio) / max((p1 - p0) / 2, 0.8) * 0.9 - 0.25     # afina para montante, para a água a contornar
                rocha = m & (u < sai) & (u > -entra * (1.0 - np.clip(fina, 0, 1)))
                hs[rocha] = np.maximum(topo[rocha], np.where(k[rocha] > 0, baixo + 1.0, L + 1.0))
                nv[rocha], dn[rocha], am[rocha] = -np.inf, -1, -1
                pd[rocha] = True
                rc[rocha] = True
                mexeu |= rocha
        nota = _sai(hs, nv, meu, L, [meu & (vt >= p0) & (vt < p1) for p0, p1, agua in faixas if agua])
        if melhor is None or nota > melhor[0]:
            melhor = (nota, (hs, nv, dn, am, lt, pd, rc), rng, mexeu)
        if nota[0]:
            break
    _, (hs, nv, dn, am, lt, pd, rc), rng, mexeu = melhor
    h[sl], cam.nivel[sl], cam.dono[sl], cam.amostra[sl] = hs, nv, dn, am
    cam.leito[sl], cam.pedras[sl], cam.rocha[sl] = lt, pd, rc
    if not noutra and meia >= 2.5:                             # o que já caiu da face
        nrm = np.array((-d[1], d[0]))
        for _ in range(int(rng.integers(1, 3 + int(meia // 5)))):
            raio = float(rng.uniform(0.8, min(1.2 + meia * 0.12, 2.6)))
            c = boca + nrm * rng.uniform(a, b) * 0.9 + d * rng.uniform(fundo * 0.5 + 1, fundo + 5)
            _gota(h, g, cam, eu, c[0], c[1], raio * rng.uniform(1.0, 1.6), raio, float(rng.uniform(0, 3.1)), baixo + rng.uniform(0.8, 2.4), baixo, int(rng.integers(1 << 30)), True)
    return bool(mexeu.any())


# ------------------------------------------------------------------ o que a água faz em volta

def _quedas(c, x0, z0, x1, z1) -> dict:
    """{(x, z): (y de baixo, y de cima)} das colunas em que a água de cima cai, na janela."""
    sl = (slice(z0, z1), slice(x0, x1))
    ag = np.where(c.molhado[sl], c.agua[sl], -9999).astype(np.int64)
    cai = np.full(ag.shape, -9999)
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        cai = np.maximum(cai, np.roll(ag, (dz, dx), (0, 1)))
    cai[0], cai[-1], cai[:, 0], cai[:, -1] = -9999, -9999, -9999, -9999
    return {(i + x0, j + z0): (int(ag[j, i]) + 1, int(cai[j, i])) for j, i in np.argwhere((ag > -9999) & (cai >= ag + 2)).tolist()}


def _pendurar(o, c, molhado, cai: dict, raio: int) -> None:
    """A trepadeira e a moita na rocha em volta da queda: saem da quina do alto e escorrem pela face, em manchas largas com pedra nua entre elas. O respingo é que as
    segura: perto da água são muitas e compridas, a `raio` blocos somem."""
    from ..obra.kit import S
    tz, tx = c.y.shape
    fios = np.array(sorted(cai))
    x0, z0 = np.maximum(fios.min(0) - raio, 1).tolist()
    x1, z1 = np.minimum(fios.max(0) + raio, (tx - 1, tz - 1)).tolist()
    Zs, Xs = np.mgrid[z0:z1, x0:x1]
    longe = np.full(Zs.shape, 1e9)
    for fx, fz in fios.tolist():
        longe = np.minimum(longe, (Xs - fx) ** 2 + (Zs - fz) ** 2)
    longe = np.sqrt(longe)
    for z in range(z0, z1):
        for x in range(x0, x1):
            perto = 1.0 - float(longe[z - z0, x - x0]) / raio
            if perto <= 0 or molhado[z, x] or (x, z) in cai:
                continue
            y = int(c.y[z, x])
            n = o.ruido("pende", x + 0.5 * y, z - 0.5 * y, 4.5)
            if n > 0.3 + 0.4 * perto:
                continue
            beira = False
            for i, j, f in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
                a, b = x + i, z + j
                pe = max(int(c.y[b, a]), int(c.agua[b, a]) if molhado[b, a] else -9999)
                if y - pe < 3 or (a, b) in cai:
                    continue
                beira = True
                if o.acaso("vinha", x, z, f) < 0.72:
                    for k in range(2 + int((y - pe - 1) * (0.25 + 0.75 * o.acaso("fio", x, z, f)) * (0.35 + 0.65 * perto))):
                        p = (a, y - k, b)
                        if p[1] <= pe or p in o.b:
                            break
                        o.b[p] = S("vine", **{d: d == f for d in ("north", "south", "east", "west")}, up=False)
            if beira and (x, y + 1, z) not in o.b and o.acaso("moita", x, z) < 0.4:
                folha = S("azalea_leaves" if n < 0.3 else "oak_leaves", distance=1, persistent=True, waterlogged=False)
                o.b[x, y + 1, z] = folha


def pecas(c, agua, prontas) -> list:
    """[(nome, blocos)]: uma peça por queda de rio, com véu, espuma, bruma e o verde da rocha molhada. Não toca no que as obras já ocuparam."""
    from ..obra import cascata
    from ..obra.kit import Obra, S
    tz, tx = c.y.shape
    out, feitas, molhado = [], set(), c.molhado
    for rio in agua.rios:
        for iq, alt in rio.quedas:
            if alt < MINIMO or rio.natural <= 0:
                continue
            x, z = rio.centro[iq]
            r = int(max(rio.meia_e[iq], rio.meia_d[iq]) * 1.5 + 18)
            x0, z0, x1, z1 = max(int(x) - r, 1), max(int(z) - r, 1), min(int(x) + r, tx - 1), min(int(z) + r, tz - 1)
            if x1 - x0 < 4 or z1 - z0 < 4:
                continue
            cai = {p: v for p, v in _quedas(c, x0, z0, x1, z1).items() if p not in feitas}
            if not cai:
                continue
            feitas |= set(cai)
            o = Obra(f"queda_{rio.id}_{iq}")
            perto = {(a + i, b + j) for a, b in cai for i in range(-5, 6) for j in range(-5, 6) if 0 <= a + i < tx and 0 <= b + j < tz}
            for a, b in perto:
                o.chao[a, b] = int(c.y[b, a])
            dado = {}
            for a, b in perto:
                if molhado[b, a]:
                    dado[a, int(c.agua[b, a]), b] = S("water", level=0)
            for (a, b), (y0, y1) in cai.items():
                for y in range(y0, y1 + 1):
                    dado[a, y, b] = S("water", level=8)
            for a, y, b in list(dado):                         # a rocha que encosta na água, e a que fica logo acima
                for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    for yy in (y, y + 1):
                        q = (a + i, yy, b + j)
                        if q not in dado and (q[0], q[2]) in perto and yy <= o.chao[q[0], q[2]]:
                            dado[q] = S("stone")
                            o.rochedo.add(q)
            o.b.update(dado)
            cascata.vestir(o, verde=0.5)
            _pendurar(o, c, molhado, cai, 18)
            novo = {p: s for p, s in o.b.items() if dado.get(p) != s and s.name not in ("minecraft:water", "minecraft:air")}
            for bl in prontas:                                 # a obra manda
                if len(bl) < len(novo):
                    for p in bl:
                        novo.pop(p, None)
                else:
                    novo = {p: s for p, s in novo.items() if p not in bl}
            if novo:
                out.append((o.nome if hasattr(o, "nome") else f"queda_{rio.id}_{iq}", novo))
    return out


def medir(c, agua, minimo: int = MINIMO) -> list:
    """Cada queda do relevo em números: [{rio, em, altura, largura, reta, niveis}]. reta: a maior fila de colunas vizinhas, na mesma linha, com a mesma boca e o mesmo pé
    (a cortina); niveis: quantas alturas de água há entre a boca e o poço."""
    out = []
    tz, tx = c.y.shape
    for rio in agua.rios:
        for iq, alt in rio.quedas:
            if alt < minimo:
                continue
            x, z = rio.centro[iq]
            r = int(max(rio.meia_e[iq], rio.meia_d[iq]) * 1.5 + 14)
            x0, z0, x1, z1 = max(int(x) - r, 1), max(int(z) - r, 1), min(int(x) + r, tx - 1), min(int(z) + r, tz - 1)
            if x1 - x0 < 4 or z1 - z0 < 4:
                continue
            cai = _quedas(c, x0, z0, x1, z1)
            reta = 0
            for eixo in (0, 1):
                linhas = {}
                for p, (y0, y1) in cai.items():
                    if y1 - y0 + 1 >= minimo:
                        linhas.setdefault((p[1 - eixo], y0, y1), set()).add(p[eixo])
                for s in linhas.values():
                    k = 0
                    for w in sorted(s):
                        k = k + 1 if w - 1 in s else 1
                        reta = max(reta, k)
            out.append(dict(rio=rio.id, em=(int(x), int(z)), altura=alt, largura=round(float(rio.meia_e[iq] + rio.meia_d[iq])), reta=reta,
                            niveis=len({y1 for _, y1 in cai.values()}), colunas=len(cai)))
    return out
