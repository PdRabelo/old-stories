"""Rios e lagos da vitrine (agua/*.yaml): cavam o leito na altura fina e produzem a água do jogo.

A água vai ao pacote como lagos do osw com depth 0 (só enchem, não cavam): um por patamar de nível de cada rio
e um por lago (com as ilhotas como buracos do polígono). Ver docs/MESA_TERRENO.md, seção 3.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from osw.core.items import Lake

from .campo import Grade, dist_linha, dist_poligono, fbm, normais, reamostrar, suave, suavizar_linha
from .relevo import Contexto

TIPOS = ("normal", "vau", "fundo", "corredeira")
MARGENS = {
    # barranco (altura, largura em blocos), declive da várzea, bloco do leito
    "pedra": (2.0, 1.5, 0.22, "minecraft:gravel"),
    "areia": (0.6, 4.0, 0.12, "minecraft:sand"),
    "lama": (0.3, 6.0, 0.08, "minecraft:mud"),
    "junco": (0.4, 5.0, 0.10, "minecraft:mud"),
}
VARZEA = 64.0      # blocos de cada lado em que o vale do rio desce até perto do nível


@dataclass
class Rio:
    id: str
    centro: np.ndarray          # [N, 2] a 1 bloco
    largura: np.ndarray         # [N]
    profundidade: np.ndarray    # [N]
    tipo: list                  # [N] str
    margem: list                # [N] str
    nivel: np.ndarray = None    # [N] int, bloco de água mais alto
    controle: np.ndarray = None  # índice da amostra mais próxima de cada ponto de controle
    quedas: list = field(default_factory=list)   # (índice, altura) onde o nível cai 3 ou mais


@dataclass
class Agua:
    rios: list[Rio]
    lagos: list[dict]
    itens: list[Lake]           # a água para o pacote
    nivel: np.ndarray           # [z, x] nível da água por coluna (-inf onde não há rio nem lago)


def _por_trecho(item, n_ctrl, controle, n):
    """Valores por amostra a partir dos trechos (cada um vale do ponto `de` em diante)."""
    trechos = sorted(item.get("trechos") or [{"de": 0}], key=lambda t: t.get("de", 0))
    larg = np.zeros(n)
    prof = np.zeros(n)
    tipo = [""] * n
    cur = {"largura": 10.0, "profundidade": 3.0, "tipo": "normal"}
    inicios = []
    for t in trechos:
        cur = {**cur, **{k: t[k] for k in ("largura", "profundidade", "tipo") if k in t}}
        de = int(t.get("de", 0))
        inicios.append((0 if de <= 0 else int(controle[min(de, n_ctrl - 1)]), dict(cur)))
    inicios.append((n, None))
    for (a, v), (b, _) in zip(inicios, inicios[1:]):
        larg[a:b] = v["largura"]
        prof[a:b] = v["profundidade"]
        tipo[a:b] = [v["tipo"]] * (b - a)
    # transição suave entre trechos (média móvel de 24 blocos)
    k = np.ones(25) / 25
    larg = np.convolve(np.pad(larg, 12, mode="edge"), k, "valid")
    prof = np.convolve(np.pad(prof, 12, mode="edge"), k, "valid")
    return larg, prof, tipo


def _margens(item, controle, n):
    m = item.get("margens") or {}
    pad = m.get("padrao", "pedra")
    out = [pad] * n
    for t in sorted(m.get("trechos") or [], key=lambda t: t.get("de", 0)):
        a = int(controle[min(int(t.get("de", 0)), len(controle) - 1)])
        b = int(controle[min(int(t["ate"]), len(controle) - 1)]) if "ate" in t else n
        out[a:b] = [t["tipo"]] * (b - a)
    return out


FATOR_TIPO = {"normal": 1.0, "vau": 0.8, "fundo": 1.0, "corredeira": 0.25}


def montar_rio(item, ctx: Contexto) -> Rio:
    """Linha do rio: os pontos de controle suavizados, mais o meandro grande (curvas do tamanho de ~10 larguras,
    amplitude `sinuosidade` x 2,5 larguras; pouco na corredeira) e o meandro miúdo (`meandro`, em blocos).
    Largura e profundidade variam ao longo do rio (`variacao`), e a curva fica mais funda."""
    ctrl = np.asarray(item["pontos"], dtype=np.float64)
    linha = reamostrar(suavizar_linha(ctrl, 1.0), 1.0)
    n0 = len(linha)
    controle0 = np.array([int(np.argmin(np.hypot(*(linha - c).T))) for c in ctrl])
    larg0, _, tipo0 = _por_trecho(item, len(ctrl), controle0, n0)
    s = np.arange(n0, dtype=np.float64)
    zero = np.zeros_like(s)
    sem = ctx.semente(item, "meandro")
    off = np.zeros(n0)
    sin = float(item.get("sinuosidade", 1.0))
    if sin > 0:
        fator = np.convolve(np.pad(np.array([FATOR_TIPO.get(t, 1.0) for t in tipo0]), 30, mode="edge"),
                            np.ones(61) / 61, "valid")
        lw = np.convolve(np.pad(larg0, 40, mode="edge"), np.ones(81) / 81, "valid")
        # fase acumulada: o comprimento de onda acompanha a largura do rio
        fase = np.cumsum(1.0 / np.maximum(10.0 * lw, 60.0))
        onda = fbm(fase * 100.0, zero, sem + 7, 100.0, 2)
        off += sin * 2.5 * lw * np.clip(onda * 1.6, -1.2, 1.2) * fator
    meandro = float(item.get("meandro", 6.0))
    if meandro > 0:
        off += meandro * fbm(s, zero, sem, 110, 3)
    if np.any(off):
        rampa = np.clip(np.minimum(s, s[-1] - s) / 60.0, 0, 1)    # nascente e foz ficam no lugar
        off *= rampa
        linha = linha + normais(linha) * off[:, None]
        linha = reamostrar(linha, 1.0)
    n = len(linha)
    controle = np.array([int(np.argmin(np.hypot(*(linha - c).T))) for c in ctrl])
    larg, prof, tipo = _por_trecho(item, len(ctrl), controle, n)
    var = float(item.get("variacao", 1.0))
    if var > 0:
        t = np.arange(n, dtype=np.float64)
        z = np.zeros(n)
        larg = larg * np.clip(1.0 + var * 0.35 * fbm(t, z, sem + 11, 70, 3), 0.55, 1.6)
        prof = prof * np.clip(1.0 + var * 0.35 * fbm(t, z, sem + 12, 50, 2), 0.5, 1.7)
    # curvatura (1/blocos, com sinal: + vira à esquerda); a curva cava mais
    tg = np.gradient(linha, axis=0)
    tg /= np.maximum(np.hypot(tg[:, 0], tg[:, 1]), 1e-9)[:, None]
    dt = np.gradient(tg, axis=0)
    kap = tg[:, 0] * dt[:, 1] - tg[:, 1] * dt[:, 0]
    kap = np.convolve(np.pad(kap, 12, mode="edge"), np.ones(25) / 25, "valid")
    curva = np.clip(kap * larg * 2.0, -1.0, 1.0)
    prof = prof * (1.0 + 0.45 * np.abs(curva))
    rio = Rio(id=item["id"], centro=linha, largura=larg, profundidade=prof, tipo=tipo,
              margem=_margens(item, controle, n), controle=controle)
    rio.curva = curva
    return rio


def _amostra(h, g: Grade, pts):
    """Altura na coluna de cada ponto (fora da grade: +inf)."""
    i = np.floor(pts[:, 0] - g.xs[0] + 0.5).astype(int)
    j = np.floor(pts[:, 1] - g.zs[0] + 0.5).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < h.shape[1]) & (j < h.shape[0])
    out = np.full(len(pts), np.inf)
    out[ok] = h[j[ok], i[ok]]
    return out


CORTE_MAX = 3        # quantos blocos o estirão pode cortar abaixo do chão antes de virar degrau
ESTIRAO_MAX = 260    # comprimento máximo de um estirão (blocos)
SUBIDA_MAX = 80      # quanto do rio antes de um lago pode subir até o nível do lago (blocos)


def niveis(rio: Rio, h, g: Grade, nivel_do_mar: int, agua_antes=None):
    """Nível da água ao longo do rio, em estirões: trechos longos de nível constante, separados por degraus de
    até CORTE_MAX blocos (corredeira) ou por quedas de verdade (onde o chão despenca).

    O nível bruto é o chão mais baixo em volta do eixo, menos 1, em mínimo corrido da nascente para a foz (a
    água nunca sobe). Um estirão segura o nível enquanto o bruto não cai mais que CORTE_MAX abaixo dele, e fica
    no menor bruto do trecho (o leito é cavado até lá). Dentro de água de antes (lago, rio anterior) o nível é o
    dela, e o estirão que sai dela começa nesse nível: o rio sai do lago sem degrau."""
    n = len(rio.centro)
    minimo = np.full(n, np.inf)
    nrm = normais(rio.centro)
    sup = h if agua_antes is None else np.maximum(h, agua_antes + 2.0)
    for f in np.linspace(-0.5, 0.5, 5):
        pts = rio.centro + nrm * (rio.largura * f)[:, None]
        minimo = np.minimum(minimo, _amostra(sup, g, pts))
    chao = minimo - 1.0
    bruto = np.floor(chao) - 1
    bruto[~np.isfinite(bruto)] = nivel_do_mar - 1
    bruto = np.maximum(np.minimum.accumulate(bruto), nivel_do_mar - 1).astype(int)
    # água de antes no eixo: o rio corre dentro dela (lago) e fica no nível dela
    dentro = np.zeros(n, dtype=bool)
    rio.avisos = []
    if agua_antes is not None:
        ac = _amostra(np.where(np.isfinite(agua_antes), agua_antes, -1e9), g, rio.centro)
        dentro = ac > -1e8
        # dentro do lago o rio fica no nível do lago (a beira não puxa para baixo)
        bruto = np.where(dentro, np.round(ac), bruto).astype(int)
        # chegando num lago mais alto: o trecho antes da entrada sobe até o nível do lago (o dique segura as
        # margens), senão o lago despeja no rio. Até SUBIDA_MAX amostras; além disso, aviso.
        for e in np.nonzero(dentro[1:] & ~dentro[:-1])[0] + 1:
            L = bruto[e]
            j = e - 1
            while j >= 0 and bruto[j] < L and e - j <= SUBIDA_MAX:
                bruto[j] = L
                j -= 1
            if j >= 0 and bruto[j] < L:
                rio.avisos.append(f"{rio.id}: chega ao lago (nível {L}) mais baixo por mais de {SUBIDA_MAX} blocos")
        bruto = np.minimum.accumulate(bruto)
    lv = bruto.copy()
    a = 0
    while a < n:
        if dentro[a]:
            lv[a] = bruto[a]
            a += 1
            continue
        # saindo de um lago: o primeiro estirão fica no nível do lago (o dique segura as margens)
        saida = a > 0 and dentro[a - 1]
        ref = lv[a - 1] if saida else bruto[a]
        b = a
        while b + 1 < n and not dentro[b + 1] and b + 1 - a < ESTIRAO_MAX and ref - bruto[b + 1] <= CORTE_MAX:
            b += 1
        lv[a:b + 1] = ref if saida else bruto[b]
        a = b + 1
    lv = np.maximum(np.minimum.accumulate(lv), nivel_do_mar - 1).astype(int)
    # saliência no meio de um despenhadeiro: um patamar de até 3 amostras entre duas quedas que somam 30+ blocos
    # não segura água (seria uma poça pendurada na parede): vira parte da queda (2026-11-28, os saltos da gaveta)
    mudou = True
    while mudou:
        mudou = False
        i = 1
        while i < n:
            if lv[i] < lv[i - 1]:
                j = i
                while j + 1 < n and lv[j + 1] == lv[i]:
                    j += 1
                if (j + 1 < n and j - i < 3 and lv[j + 1] < lv[i] and lv[i - 1] - lv[j + 1] >= 30
                        and not dentro[i:j + 1].any()):
                    lv[i:j + 1] = lv[j + 1]
                    mudou = True
                i = j + 1
            else:
                i += 1
    rio.nivel = lv
    rio.dentro = dentro
    rio.bruto = bruto
    d = -np.diff(lv)
    rio.quedas = [(int(i), int(d[i])) for i in np.nonzero(d >= 3)[0]]
    return lv


def cavar_rio(h, g: Grade, rio: Rio, ctx: Contexto, poco_em=(), agua_antes=None):
    hw = rio.largura / 2.0
    alcance = float(hw.max() + VARZEA + 2)
    d, s = dist_linha(g, rio.centro, alcance)
    ok = np.isfinite(d)
    if not ok.any():
        return h
    jj, ii = np.nonzero(ok)
    dd = d[ok]
    k = np.clip(np.rint(s[ok]).astype(int), 0, len(rio.centro) - 1)
    L = rio.nivel[k].astype(np.float64)
    w = hw[k]
    P = rio.profundidade[k].copy()
    tipos = np.array(rio.tipo)[k]
    marg = np.array(rio.margem)[k]
    bh = np.vectorize(lambda m: MARGENS[m][0])(marg)
    bw = np.vectorize(lambda m: MARGENS[m][1])(marg)
    decl = np.vectorize(lambda m: MARGENS[m][2])(marg)
    # poço no pé de cada queda
    for (iq, alt) in poco_em:
        perto = np.abs(k - iq) < max(int(w.max() * 1.5), 8)
        P = np.where(perto & (k > iq), P + min(3.0, alt / 6.0), P)
    hv = h[ok]
    X = g.xs[ii]
    Z = g.zs[jj]
    rug = 0.5 * fbm(X, Z, ctx.semente({"id": rio.id}, "leito"), 12, 2)
    # lado de cada coluna (+ esquerda da direção) e a curva no trecho: o fundo vai para o lado de fora da curva
    # (barranco fundo) e o lado de dentro fica raso (a prainha da curva)
    tg = np.gradient(rio.centro, axis=0)
    tg /= np.maximum(np.hypot(tg[:, 0], tg[:, 1]), 1e-9)[:, None]
    rel = np.c_[X - rio.centro[k, 0], Z - rio.centro[k, 1]]
    lado = np.sign(tg[k, 0] * rel[:, 1] - tg[k, 1] * rel[:, 0])
    curva = getattr(rio, "curva", np.zeros(len(rio.centro)))[k]
    qs = np.clip(lado * dd / np.maximum(w, 0.5), -1, 1)          # -1..1 através do canal
    c0 = -0.45 * curva                                           # o fundo anda para fora da curva
    u = np.where(qs >= c0, (qs - c0) / np.maximum(1 - c0, 0.2), (qs - c0) / np.maximum(1 + c0, 0.2))
    q = np.clip(np.abs(u), 0, 1)
    forma = np.where(tipos == "vau", 1 - q ** 4, np.where(tipos == "fundo", 1 - q ** 1.5, 1 - q * q))
    leito = L - P * forma + 1.0 + rug
    dentro_canal = dd < w
    db = np.maximum(dd - w, 0.0)
    # vale em calha: sobe devagar perto do rio e cada vez mais rápido, até encontrar o terreno sem vinco
    longe = np.maximum(db - bw, 0)
    margem_h = L + 1.0 + bh * suave(db / bw) + longe * decl + longe * longe / 110.0
    peso = 1.0 - suave((db - 0.7 * VARZEA) / (0.3 * VARZEA))
    corte = hv + (np.minimum(hv, margem_h) - hv) * peso
    # a margem nunca fica abaixo da água nos primeiros blocos (a água não vaza)
    # (no nível do mar o próprio mar segura a água: sem dique)
    sem_agua = True if agua_antes is None else ~(agua_antes[ok] >= L)
    corte = np.where((db < 3.0) & (L >= ctx.nivel_do_mar) & sem_agua, np.maximum(corte, L + 1.0), corte)
    novo = np.where(dentro_canal, np.minimum(hv, leito), corte)
    h[ok] = novo
    # a faixa da margem que segura esta água (rios de depois não podem baixá-la)
    faixa = (db < 3.0) & ~dentro_canal & (L >= ctx.nivel_do_mar)
    rio.margem_faixa = (jj[faixa], ii[faixa], L[faixa] + 1.0)
    return h


def poligonos_rio(rio: Rio, passo: int = 3):
    """Um polígono por patamar de nível: as bordas do canal (meio bloco para fora) entre a primeira e a última
    amostra do patamar, mais uma amostra do seguinte quando a queda é pequena (a água emenda)."""
    out = []
    lv = rio.nivel
    n = len(lv)
    nrm = normais(rio.centro)
    dentro = getattr(rio, "dentro", np.zeros(n, dtype=bool))
    a = 0
    k = 0
    while a < n:
        if dentro[a]:                  # o lago (ou o rio de antes) já tem a água aqui
            a += 1
            continue
        b = a
        while b + 1 < n and lv[b + 1] == lv[a] and not dentro[b + 1]:
            b += 1
        fim = b + 1 if (b + 1 < n and lv[a] - lv[b + 1] <= 2 and not dentro[b + 1]) else b
        idx = list(range(a, fim + 1, passo))
        if idx[-1] != fim:
            idx.append(fim)
        r = rio.largura[idx] / 2.0 + 0.75
        esq = rio.centro[idx] + nrm[idx] * r[:, None]
        dir_ = rio.centro[idx] - nrm[idx] * r[:, None]
        poli = np.vstack([esq, dir_[::-1]])
        marg = rio.margem[a]
        out.append((f"{rio.id}_{k:03d}", int(lv[a]), [(float(x), float(z)) for x, z in poli], MARGENS[marg][3]))
        k += 1
        a = b + 1
    return out


def _borda_lago(lago: dict, ctx: Contexto, X, Z):
    """Distância com sinal à beira de verdade do lago (o contorno recortado pelo ruído), positiva dentro."""
    from osw.core.geom import point_in_polygon, polygon_edge_dist
    p = [tuple(x) for x in lago["contorno"]]
    s = ctx.semente(lago)
    X = np.asarray(X, dtype=np.float64)
    Z = np.asarray(Z, dtype=np.float64)
    e = polygon_edge_dist(X, Z, p)
    e = np.where(point_in_polygon(X, Z, p), e, -e)
    return e + 14.0 * fbm(X, Z, s, 70, 3) + 4.0 * fbm(X, Z, s + 5, 20, 2)


def cavar_lago(h, g: Grade, lago: dict, ctx: Contexto):
    p = np.asarray(lago["contorno"], dtype=np.float64)
    N = int(lago["nivel"])
    D = float(lago.get("profundidade", 5))
    s = ctx.semente(lago)
    alcance = 48.0
    sl = g.janela(p[:, 0].min() - alcance, p[:, 1].min() - alcance, p[:, 0].max() + alcance, p[:, 1].max() + alcance)
    if sl is None:
        return h
    sub = Grade(g.xs[sl[1]], g.zs[sl[0]])
    X, Z = sub.malha()
    e = dist_poligono(sub, p, alcance) + 14.0 * fbm(X, Z, s, 70, 3) + 4.0 * fbm(X, Z, s + 5, 20, 2)
    hw = h[sl]
    # fundo: plataforma rasa (1-2 blocos) na beira, o declive, e o fundo com relevo (covas e lombas); a
    # largura da plataforma varia em volta do lago
    ee = np.maximum(e, 0)
    plat = 5.0 + 4.0 * fbm(X, Z, s + 6, 40, 2)
    prof = 1.2 + (D - 1.2) * suave((ee - plat) / 14.0)
    prof = prof + 1.8 * fbm(X, Z, s + 1, 26, 3) * suave(ee / 10.0)
    fundo = N - np.clip(prof, 0.8, D + 2.5) + 1.0
    # a beira: no nível + 1 nos primeiros blocos, depois sobe suave até a altura de fora
    beira = N + 1.0 + np.maximum(-e, 0) * 0.25
    peso = 1.0 - suave((-e - 6) / 24.0)
    fora = hw + (np.minimum(hw, beira) - hw) * peso
    fora = np.where(-e < 12, np.maximum(fora, N + 1.0), fora)
    novo = np.where(e > 0, np.minimum(hw, fundo), fora)
    for ilha in lago.get("ilhotas") or []:
        q = np.asarray(ilha, dtype=np.float64)
        ei = dist_poligono(sub, q, 40.0) + 6.0 * fbm(X, Z, s + 2, 22, 3)
        topo = N + 1.5 + np.clip(ei, 0, 12) * 0.35 + 0.6 * fbm(X, Z, s + 3, 12, 2)
        novo = np.where(ei > 0, np.maximum(novo, topo), novo)
        # a encosta submersa: a ilha desce em rampa até o fundo, com uma plataforma rasa em volta e pedras
        fora = np.maximum(-ei, 0)
        rampa = N - 0.2 - fora * (0.22 + 0.12 * (fbm(X, Z, s + 4, 18, 2) + 1)) + 0.8 * fbm(X, Z, s + 7, 9, 2)
        novo = np.where((ei <= 0) & (fora < 30), np.maximum(novo, rampa), novo)
    for pr in lago.get("prainhas") or []:
        t = np.hypot(X - pr[0], Z - pr[1]) / 16.0
        rampa = N + 1.0 + np.maximum(-e, 0) * 0.08
        novo = np.where((t < 1) & (e <= 0), novo + (np.minimum(novo, rampa) - novo) * (1 - t * t), novo)
    h[sl] = novo
    return h


def _anel(pts, ctx_fn, margem):
    """Anda pela normal de cada ponto do contorno reamostrado até a beira de verdade (onde ctx_fn cruza 0) e
    devolve o anel `margem` blocos para fora dela."""
    p = reamostrar(np.vstack([pts, pts[:1]]), 3.0)[:-1]
    c = p.mean(axis=0)
    v = p - c
    nrm = v / np.maximum(np.hypot(v[:, 0], v[:, 1]), 1e-9)[:, None]
    ts = np.arange(-30.0, 30.01, 0.5)
    PX = p[:, 0:1] + nrm[:, 0:1] * ts[None, :]
    PZ = p[:, 1:2] + nrm[:, 1:2] * ts[None, :]
    e = ctx_fn(PX, PZ)
    # último t ainda dentro (e > 0); se nenhum, o próprio ponto
    dentro_ = e > 0
    idx = np.where(dentro_.any(axis=1), dentro_.shape[1] - 1 - np.argmax(dentro_[:, ::-1], axis=1), 60)
    t = ts[idx] + margem
    return [(float(x), float(z)) for x, z in p + nrm * t[:, None]]


def poligono_lago(lago: dict, ctx: Contexto):
    """A beira de verdade do lago, 1,5 bloco para fora (a água só entra onde o fundo ficou abaixo do nível), com
    cada ilhota emendada como buraco (a ponte de ida e volta não muda a regra par-ímpar)."""
    anel = _anel(np.asarray(lago["contorno"], dtype=np.float64), lambda X, Z: _borda_lago(lago, ctx, X, Z), 1.5)
    out = list(anel)
    s = ctx.semente(lago)
    for ilha in lago.get("ilhotas") or []:
        q = np.asarray(ilha, dtype=np.float64)

        def ei(X, Z, q=q):
            from osw.core.geom import point_in_polygon, polygon_edge_dist
            qq = [tuple(x) for x in q]
            e = polygon_edge_dist(X, Z, qq)
            return np.where(point_in_polygon(X, Z, qq), e, -e) + 6.0 * fbm(X, Z, s + 2, 22, 3)
        buraco = _anel(q, ei, -1.0)
        out += [anel[0]] + buraco + [buraco[0], anel[0]]
    return out


def checar(agua: dict) -> list[str]:
    erros = []
    for r in agua.get("rios", []):
        if len(r.get("pontos") or []) < 2:
            erros.append(f"{r.get('id')}: rio pede 2+ pontos")
        for t in r.get("trechos") or []:
            if t.get("tipo", "normal") not in TIPOS:
                erros.append(f"{r.get('id')}: tipo de trecho '{t.get('tipo')}' (use {', '.join(TIPOS)})")
        m = r.get("margens") or {}
        for nome in [m.get("padrao", "pedra")] + [t.get("tipo") for t in m.get("trechos") or []]:
            if nome not in MARGENS:
                erros.append(f"{r.get('id')}: margem '{nome}' (use {', '.join(MARGENS)})")
    for lg in agua.get("lagos", []):
        if len(lg.get("contorno") or []) < 3 or "nivel" not in lg:
            erros.append(f"{lg.get('id')}: lago pede 'contorno' (3+ pontos) e 'nivel'")
    rios = {r.get("id") for r in agua.get("rios", [])}
    for c in agua.get("cachoeiras", []):
        if c.get("rio") not in rios:
            erros.append(f"{c.get('id')}: cachoeira aponta para rio '{c.get('rio')}' que não existe")
    return erros


def _pintar_nivel(nivel, g: Grade, lk: Lake):
    from .campo import dentro
    xs = [p[0] for p in lk.polygon]
    zs = [p[1] for p in lk.polygon]
    sl = g.janela(min(xs), min(zs), max(xs), max(zs))
    if sl is None:
        return
    sub = Grade(g.xs[sl[1]], g.zs[sl[0]])
    m = dentro(sub, lk.polygon)
    nivel[sl] = np.where(m, np.maximum(nivel[sl], lk.level), nivel[sl])


DIQUE_FOLGA = 1.2     # h = topo da água + isto: o bloco sólido de cima fica no nível da água (com folga do arredondamento)


def dique(h, nivel, nivel_do_mar: int, passadas: int = 3):
    """Nenhuma água do pacote encosta em chão seco mais baixo que ela: no jogo, a água de um polígono que tem ar
    ao lado no nível dela corre e se espalha pela margem (e arranca as plantas). Cada coluna seca vizinha de uma
    coluna com água sobe até segurar a água. Água ao lado de água mais baixa (degrau de corredeira) fica."""
    top = np.where(np.isfinite(nivel), nivel, -1e9)
    for _ in range(passadas):
        gy = np.ceil(h - 0.5) - 1                                # bloco sólido de cima (a regra do jogo)
        molhado = top > gy
        seco = ~molhado & (gy >= nivel_do_mar - 1)               # abaixo do mar o próprio mar enche
        piso = np.full(h.shape, -1e9)
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            t = np.roll(np.where(molhado, top, -1e9), (dz, dx), (0, 1))
            piso = np.maximum(piso, t)
        sobe = seco & (h < piso + DIQUE_FOLGA)
        if not sobe.any():
            break
        h = np.where(sobe, piso + DIQUE_FOLGA, h)
    return h


def aplicar(h, g: Grade, agua: dict, ctx: Contexto):
    """Cava lagos e rios em h (grade fina), nesta ordem, e devolve a água para o pacote e o mapa de nível
    (o mesmo critério do MapWaterFeature: o maior nível dos polígonos que contêm a coluna). Cada rio enxerga a
    água dos lagos e dos rios anteriores: a ordem do arquivo importa (o principal primeiro, depois os afluentes)."""
    rios = []
    itens = []
    nivel = np.full(h.shape, -np.inf)
    for lago in agua.get("lagos", []):
        h = cavar_lago(h, g, lago, ctx)
        lk = Lake(id=lago["id"], level=int(lago["nivel"]), depth=0, polygon=poligono_lago(lago, ctx),
                  bed=lago.get("leito", "minecraft:sand"))
        itens.append(lk)
        _pintar_nivel(nivel, g, lk)
    for item in agua.get("rios", []):
        rio = montar_rio(item, ctx)
        niveis(rio, h, g, ctx.nivel_do_mar, nivel)
        h = cavar_rio(h, g, rio, ctx, list(rio.quedas), nivel)
        rios.append(rio)
        for lid, lv, poli, bed in poligonos_rio(rio):
            lk = Lake(id=lid, level=lv, depth=0, polygon=poli, bed=bed)
            itens.append(lk)
            _pintar_nivel(nivel, g, lk)
    # as margens de cada rio voltam a segurar a água onde um rio de depois as baixou (fora de qualquer água)
    for rio in rios:
        jj, ii, piso = getattr(rio, "margem_faixa", ((), (), ()))
        if len(piso):
            seco = ~np.isfinite(nivel[jj, ii])
            h[jj[seco], ii[seco]] = np.maximum(h[jj[seco], ii[seco]], piso[seco])
    h = dique(h, nivel, ctx.nivel_do_mar)
    return Agua(rios=rios, lagos=list(agua.get("lagos", [])), itens=itens, nivel=nivel), h
