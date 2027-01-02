"""Pinceladas de relevo (terreno/formas.yaml), aplicadas em ordem sobre uma grade.

Cada pincel é uma função (h, g, item, ctx) -> h, em coordenadas locais da vitrine. A mesma lista roda na grade
fina (1 bloco, a vitrine) e na grossa (16 blocos, o raster do mundo inteiro): por isso nenhum pincel depende da
resolução, só da posição. h = altura do primeiro ar (chão = h - 1), como no pacote do osw.
Formato de cada pincel: docs/MESA_TERRENO.md, seção 2.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from osw.core.noise import ridged
from osw.core.seeds import seed as _seed

from .campo import Grade, blur, dist_linha, dist_poligono, fbm, suave

PINCEIS = ("base", "colina", "vale", "planalto", "serra", "mar", "suavizar", "rugosidade", "agulhas", "desfiladeiro",
           "vulcao", "nivelar", "deslocar", "estrada", "camara", "salao", "arco", "beiral", "cogumelo",
           "cipo", "erosao")


@dataclass
class Contexto:
    vitrine: str
    nivel_do_mar: int
    tamanho: tuple[int, int] | None = None      # (x, z) da vitrine: só o pincel `erosao` precisa

    def semente(self, item: dict, *extra) -> int:
        return _seed("mesa", self.vitrine, item["id"], item.get("semente", 0), *extra)


class ErroPincel(ValueError):
    pass


def _pontos(item, minimo=1):
    p = item.get("pontos") or []
    if len(p) < minimo:
        raise ErroPincel(f"{item['id']}: '{item['pincel']}' pede pelo menos {minimo} ponto(s)")
    return np.asarray(p, dtype=np.float64)


def _mascara(h, g: Grade, item, ctx, borda_padrao=24.0):
    """Peso 0..1 de uma área: centro + `raio` (sino) ou contorno de 3+ pontos (borda suave de `borda` blocos).
    Devolve (sl, peso) na janela da área."""
    p = _pontos(item)
    if len(p) == 1:
        r = float(item.get("raio", 64))
        sl = g.janela(p[0, 0] - r, p[0, 1] - r, p[0, 0] + r, p[0, 1] + r)
        if sl is None:
            return None, None
        X, Z = g.malha(sl)
        t = np.hypot(X - p[0, 0], Z - p[0, 1]) / r
        return sl, np.clip(1 - t * t, 0, 1) ** 2
    b = float(item.get("borda", borda_padrao))
    sl = g.janela(p[:, 0].min() - b, p[:, 1].min() - b, p[:, 0].max() + b, p[:, 1].max() + b)
    if sl is None:
        return None, None
    sub = Grade(g.xs[sl[1]], g.zs[sl[0]])
    e = dist_poligono(sub, p, b)
    return sl, suave((e + b) / (2 * b))


def base(h, g, item, ctx):
    X, Z = g.malha()
    s = ctx.semente(item)
    alt = float(item.get("altura", 72))
    ond = float(item.get("ondulacao", 5))
    comp = float(item.get("comprimento", 500))
    v = alt + ond * fbm(X, Z, s, comp, 4) + float(item.get("miudo", 1.2)) * fbm(X, Z, s + 1, 56, 3)
    return np.broadcast_to(v, h.shape).astype(np.float64).copy()


def colina(h, g, item, ctx):
    p = _pontos(item)
    alt = float(item["altura"])
    s = ctx.semente(item)
    if len(p) == 1:
        r = float(item.get("raio", 120))
        sl = g.janela(p[0, 0] - 1.4 * r, p[0, 1] - 1.4 * r, p[0, 0] + 1.4 * r, p[0, 1] + 1.4 * r)
        if sl is None:
            return h
        X, Z = g.malha(sl)
        dist = np.hypot(X - p[0, 0], Z - p[0, 1])
        # contorno irregular: o raio varia com o ruído
        t = dist / (r * (1.0 + 0.22 * fbm(X, Z, s, r * 0.9, 3)))
        sino = np.clip(1 - t * t, 0, 1) ** 2
    else:
        b = float(item.get("raio", 60))
        sl = g.janela(p[:, 0].min() - b, p[:, 1].min() - b, p[:, 0].max() + b, p[:, 1].max() + b)
        if sl is None:
            return h
        sub = Grade(g.xs[sl[1]], g.zs[sl[0]])
        X, Z = sub.malha()
        e = dist_poligono(sub, p, b * 1.5) + 0.25 * b * fbm(X, Z, s, b * 1.5, 3)
        sino = suave(e / b)
    topo = 1.0 + 0.15 * fbm(X, Z, s + 7, 90, 3)
    perfil = sino * topo
    n = int(item.get("degraus", 0))
    if n > 0:
        # morro em terraços: patamares quase planos e degraus íngremes, com a borda dos degraus ondulando
        q = perfil * n + 0.3 * fbm(X, Z, s + 8, 40, 2)
        k = np.floor(q)
        f = q - k
        perfil = np.clip((k + suave((f - 0.78) / 0.22)) / n, 0, None) * (perfil > 0.01)
    h[sl] = h[sl] + alt * perfil
    return h


def agulhas(h, g, item, ctx):
    """Pedras-agulha: pilares de rocha de paredes retas e pé com entulho. `pontos` são os centros, ou, com
    `quantidade`, o centro de um grupo sorteado num círculo de `espalhar` blocos."""
    from osw.core.seeds import Rng
    p = _pontos(item)
    s = ctx.semente(item)
    rng = Rng(s, "agulhas")
    r0 = float(item.get("raio", 8))
    alt = float(item.get("altura", 40))
    if "quantidade" in item:
        area = float(item.get("espalhar", 100))
        centros = []
        for _ in range(int(item["quantidade"])):
            a = (0 + (2 * np.pi - 0) * rng.random())
            d = area * np.sqrt((0 + (1 - 0) * rng.random()))
            centros.append((p[0, 0] + d * np.cos(a), p[0, 1] + d * np.sin(a)))
    else:
        centros = [tuple(x) for x in p]
    for k, (cx, cz) in enumerate(centros):
        r = r0 * (0.65 + (1.35 - 0.65) * rng.random())
        H = alt * (0.55 + (1.2 - 0.55) * rng.random())
        alc = r * 2.6 + 4
        sl = g.janela(cx - alc, cz - alc, cx + alc, cz + alc)
        if sl is None:
            continue
        X, Z = g.malha(sl)
        d = np.hypot(X - cx, Z - cz)
        re = r * (1.0 + 0.28 * fbm(X, Z, s + 11 + k, max(r * 0.8, 4), 2))
        hw = h[sl]
        pe = float(np.median(hw))
        corpo = suave((re - d) / 1.6)
        topo = pe + H * (1.0 - 0.2 * np.clip(d / re, 0, 1) ** 2) + 1.5 * fbm(X, Z, s + 40 + k, 6, 2)
        entulho = hw + H * 0.16 * (1 - suave((d - re) / (r * 1.4)))
        alvo = np.maximum(np.where(corpo > 0.5, topo, -1e9), entulho)
        h[sl] = np.maximum(hw, alvo)
    return h


def desfiladeiro(h, g, item, ctx):
    """Garganta de paredes íngremes ao longo da linha (com um patamar no meio da parede): `largura` em cima,
    `fundo` embaixo, `profundidade` em relação ao chão de cada lado."""
    from .campo import suavizar_linha
    p = _pontos(item, 2)
    lg = float(item.get("largura", 60))
    fu = float(item.get("fundo", 20))
    prof = float(item["profundidade"])
    s = ctx.semente(item)
    linha = suavizar_linha(p, 2.0)
    d, _ = dist_linha(g, linha, lg / 2 + 12)
    ok = np.isfinite(d)
    if not ok.any():
        return h
    jj, ii = np.nonzero(ok)
    X, Z = g.xs[ii], g.zs[jj]
    dw = d[ok] + 5.0 * fbm(X, Z, s, 34, 3)
    t = (dw - fu / 2) / max(lg / 2 - fu / 2, 1.0)
    corte = prof * (1 - (0.5 * suave(t / 0.3) + 0.5 * suave((t - 0.55) / 0.3)))
    novo = h[ok] - corte
    if "piso" in item:
        # chão mínimo absoluto: fora da crista a garganta vira só um vale raso, e nunca desce abaixo do mar
        novo = np.maximum(novo, np.minimum(h[ok], float(item["piso"]) + 1.0))
    h[ok] = novo
    return h


def vale(h, g, item, ctx):
    p = _pontos(item, 2)
    lg = float(item.get("largura", 80))
    prof = float(item.get("profundidade", 6))
    from .campo import suavizar_linha
    linha = suavizar_linha(p, 4.0)
    d, _ = dist_linha(g, linha, lg)
    ok = np.isfinite(d)
    t = np.where(ok, d / lg, 1.0)
    h -= prof * np.clip(1 - t * t, 0, 1) ** 2
    return h


def planalto(h, g, item, ctx):
    """Mesa alta com borda de penhasco (face quase vertical, um patamar no meio quando é alto, talude de
    entulho no pé) ou suave. O contorno é recortado por ruído."""
    p = _pontos(item, 3)
    topo_abs = item.get("topo")
    alt = float(item.get("altura", 30))
    penhasco = item.get("borda", "penhasco") == "penhasco"
    bw = float(item.get("largura_borda", 4 if penhasco else 40))
    s = ctx.semente(item)
    alcance = max(bw * 3, 60.0)
    sl = g.janela(p[:, 0].min() - alcance, p[:, 1].min() - alcance, p[:, 0].max() + alcance,
                  p[:, 1].max() + alcance)
    if sl is None:
        return h
    sub = Grade(g.xs[sl[1]], g.zs[sl[0]])
    X, Z = sub.malha()
    if topo_abs is not None:
        alt = float(topo_abs) - float(np.median(h[sl]))
    e = dist_poligono(sub, p, alcance)
    rec = float(item.get("recorte", 1.0))
    e = e + rec * (12.0 * fbm(X, Z, s, 90, 3) + 3.0 * fbm(X, Z, s + 1, 22, 2))
    if penhasco:
        if alt > 18 and item.get("patamar", True):
            # dois degraus: o de baixo um pouco para fora, o de cima para dentro (patamar de 6-14 blocos)
            meio = 0.45 + 0.1 * fbm(X, Z, s + 2, 120, 2)
            recuo = 10.0 + 5.0 * fbm(X, Z, s + 3, 60, 2)
            perfil = meio * suave(e / bw) + (1 - meio) * suave((e - recuo) / bw)
        else:
            perfil = suave(e / bw)
        talude = 0.14 * (1 - suave(-e / 14.0)) * (e < 0)
        perfil = perfil + talude
        topo = 1.0 + 0.05 * fbm(X, Z, s + 4, 70, 3) * suave((e - 16) / 20)
    else:
        perfil = suave(e / bw)
        topo = 1.0 + 0.06 * fbm(X, Z, s + 4, 90, 3)
    if topo_abs is None:
        h[sl] = h[sl] + alt * perfil * topo
    else:
        # topo absoluto: o planalto é um nível. Onde o chão em volta já é mais alto (a encosta da serra), ele
        # emenda sem degrau; o penhasco só aparece onde o chão em volta é mais baixo.
        alvo = float(topo_abs) + 2.0 * fbm(X, Z, s + 6, 80, 3)
        hw = h[sl]
        h[sl] = hw + np.maximum(alvo - hw, 0.0) * np.clip(perfil, 0, 1.15)
    return h


def serra(h, g, item, ctx):
    """Cordilheira ao longo da linha de crista: cristas e ravinas por ruído ridged, contrafortes em queda suave."""
    p = _pontos(item, 2)
    lg = float(item.get("largura", 300))
    alt = float(item["altura"])
    s = ctx.semente(item)
    from .campo import suavizar_linha
    linha = suavizar_linha(p, 8.0)
    # só a faixa da serra (fora dela o corpo é 0): na vitrine inteira isto era ~2/3 do tempo do relevo
    alc = lg * 1.3 + 2 * g.passo
    sl = g.janela(linha[:, 0].min() - alc, linha[:, 1].min() - alc, linha[:, 0].max() + alc, linha[:, 1].max() + alc)
    if sl is None:
        return h
    hg, g = h, Grade(g.xs[sl[1]], g.zs[sl[0]])
    d, _ = dist_linha(g, linha, lg * 1.3)
    ok = np.isfinite(d)
    if not ok.any():
        return hg
    X, Z = g.malha()
    # a largura também varia ao longo da serra
    lw = lg * (1.0 + 0.25 * fbm(X, Z, s + 5, lg * 2, 2))
    t = np.where(ok, d / lw, 1.0)
    corpo = suave(1.0 - t) ** 1.4
    crista = ridged(X, Z, s, 170, 4)
    picos = 0.55 + 0.45 * crista + 0.12 * fbm(X, Z, s + 1, 60, 3)
    if item.get("dentro"):
        # recorte: a serra só sobe dentro do contorno (borda de `borda_dentro` blocos): os picos nascem do alto de
        # um paredão sem levantar o que está na frente dele
        bd = float(item.get("borda_dentro", 8))
        e = dist_poligono(g, item["dentro"], bd + 4)
        corpo = corpo * suave((np.where(np.isfinite(e), e, -bd - 4) + 0.6 * bd) / bd)
    hg[sl] += alt * corpo * picos
    return hg


def _ruido_angular(ang, d, s, escala, comp, radial=0.18):
    """Ruído ridged em coordenadas polares (ângulo em blocos de arco a `escala`, raio esticado por `radial`): os
    traços correm no sentido do raio (sulcos que descem a encosta). Sem costura em ang = 0 / 2pi."""
    a = np.mod(ang, 2 * np.pi)
    w = a / (2 * np.pi)
    u1 = a * escala
    u2 = (a + 2 * np.pi) * escala
    v = d * radial
    return (1 - w) * ridged(u2, v, s, comp, 3) + w * ridged(u1, v, s, comp, 3)


def vulcao(h, g, item, ctx):
    """Vulcão: cone côncavo (íngreme em cima, saia larga embaixo) até a borda da cratera em `topo` (y absoluto),
    cratera de `cratera` blocos de raio e `profundidade` com fundo plano (a lagoa de lava), sulcos radiais
    descendo a encosta (`sulcos`, 0..1), degraus de rocha na saia (`degraus` blocos de altura cada, 0 = sem) e
    cones parasitas (`cones`: [[x, z, raio, altura]]). Soma por máximo suave: a saia emenda no chão em volta."""
    p = _pontos(item)
    cx, cz = float(p[0, 0]), float(p[0, 1])
    R = float(item.get("raio", 300))
    rc = float(item.get("cratera", 40))
    prof = float(item.get("profundidade", 35))
    topo = float(item["topo"])
    s = ctx.semente(item)
    alc = R * 1.3
    sl = g.janela(cx - alc, cz - alc, cx + alc, cz + alc)
    if sl is None:
        return h
    X, Z = g.malha(sl)
    hw = h[sl]
    dx, dz = X - cx, Z - cz
    d = np.hypot(dx, dz)
    ang = np.arctan2(dz, dx)
    pe = float(item.get("pe", np.median(hw)))
    H = topo - pe
    # contorno irregular e borda da cratera ondulando
    Rv = R * (1.0 + 0.28 * fbm(X, Z, s, R * 1.1, 2) + 0.08 * fbm(X, Z, s + 9, R * 0.3, 2))
    rcv = rc * (1.0 + 0.12 * fbm(X, Z, s + 1, rc * 1.5, 2))
    t = np.clip((d - rcv) / np.maximum(Rv - rcv, 1.0), 0, 1)
    cone = (1 - t) ** float(item.get("curva", 1.8))
    v = pe + H * cone + 3.0 * fbm(X, Z, s + 2, 40, 3) * (1 - t)
    # ombros: calombos largos na encosta (o cone deixa de ser de trânsito)
    v = v + H * 0.09 * fbm(X, Z, s + 7, R * 0.35, 3) * np.sin(np.pi * t)
    # degraus de rocha na saia (só no terço de baixo para o meio)
    dg = float(item.get("degraus", 0))
    if dg > 0:
        q = (v - pe) / dg + 0.45 * fbm(X, Z, s + 3, 50, 2)
        k = np.floor(q)
        f = q - k
        deg = pe + (k + suave((f - 0.62) / 0.38)) * dg
        zona = suave((t - 0.3) / 0.15) * (1 - suave((t - 0.92) / 0.08))
        zona = zona * suave((fbm(X, Z, s + 6, R * 0.45, 2) + 0.05) / 0.25)    # degraus em manchas, não anéis
        v = v + (deg - v) * zona
    # sulcos radiais: fundos no meio da encosta, rasos na borda e na saia
    sul = float(item.get("sulcos", 0.5))
    if sul > 0:
        r1 = _ruido_angular(ang, d, s + 4, R * 0.45, 26.0)
        r2 = _ruido_angular(ang, d, s + 5, R * 0.45, 9.0)
        amp = sul * H * 0.2 * (0.3 + 0.7 * np.sin(np.pi * np.clip(t * 1.05, 0, 1)) ** 0.6) * (t > 0)
        v = v - amp * (r1 ** 1.6) - 0.3 * amp * (r2 ** 1.6)
    # cratera: lábio na borda, tigela por dentro, fundo plano
    dentro = d < rcv
    lab = 4.0 * np.exp(-((d - rcv) / (0.22 * rc)) ** 2)
    v = v + lab
    tig = topo + lab - prof * np.clip(1 - (d / rcv) ** 2, 0, 1) ** 0.55
    fundo = topo - prof * float(item.get("fundo_plano", 0.82))
    v = np.where(dentro, np.maximum(tig, fundo), v)
    # cones parasitas
    for k, (px, pz, pr, pa) in enumerate(item.get("cones") or []):
        dd = np.hypot(X - px, Z - pz) / (pr * (1 + 0.15 * fbm(X, Z, s + 20 + k, pr, 2)))
        base_c = np.where(dd < 1.6, v, -1e9)
        cc = base_c + pa * np.clip(1 - dd, 0, 1) ** 1.5
        boca = dd < 0.18
        cc = np.where(boca, base_c + pa * 0.72, cc)
        v = np.maximum(v, cc)
    # máximo suave com o chão de antes (a saia some no terreno em volta); a cratera manda
    # (o arredondamento some na beira da saia, e fora dela o chão fica como estava)
    kk = 5.0 * (1 - t) + 1e-6
    sm = 0.5 * (v + hw + np.sqrt((v - hw) ** 2 + kk * kk))
    sm = hw + (sm - hw) * (1 - suave((t - 0.88) / 0.12))
    h[sl] = np.where(d < rcv * 1.05, v, sm)
    if g.passo <= 1.5:
        item["_cratera"] = (cx, cz, rc, fundo)
    return h


def mar(h, g, item, ctx):
    """Abaixo do nível do mar dentro do contorno; praia de `praia` blocos na beirada, do lado de terra."""
    p = _pontos(item, 3)
    prof = float(item.get("profundidade", 14))
    praia = float(item.get("praia", 14))
    s = ctx.semente(item)
    nivel = ctx.nivel_do_mar
    alcance = max(praia * 2.5, 120.0)
    sl = g.janela(p[:, 0].min() - alcance, p[:, 1].min() - alcance, p[:, 0].max() + alcance,
                  p[:, 1].max() + alcance)
    if sl is None:
        return h
    sub = Grade(g.xs[sl[1]], g.zs[sl[0]])
    X, Z = sub.malha()
    e = dist_poligono(sub, p, alcance)
    e = e + 22.0 * fbm(X, Z, s, 180, 3) + 5.0 * fbm(X, Z, s + 1, 36, 2)
    hw = h[sl]
    fundo = nivel - np.minimum(prof, 0.6 + 0.12 * np.maximum(e, 0)) + 0.8 * fbm(X, Z, s + 2, 40, 2)
    areia = nivel + 1.0 + np.maximum(-e, 0) * 0.1
    w = 1.0 - suave(-e / praia)                     # 1 na linha d'água, 0 a `praia` blocos para dentro
    terra = hw + (areia - hw) * w
    h[sl] = np.where(e > 0, np.minimum(hw, fundo), terra)
    return h


def suavizar(h, g, item, ctx):
    sl, peso = _mascara(h, g, item, ctx)
    if sl is None:
        return h
    r = max(int(round(float(item.get("media", 8)) / g.passo)), 1)
    m = r * 2
    j0, j1 = max(sl[0].start - m, 0), min(sl[0].stop + m, h.shape[0])
    i0, i1 = max(sl[1].start - m, 0), min(sl[1].stop + m, h.shape[1])
    b = blur(h[j0:j1, i0:i1], r)[sl[0].start - j0: sl[0].stop - j0, sl[1].start - i0: sl[1].stop - i0]
    f = float(item.get("forca", 1.0))
    h[sl] = h[sl] + (b - h[sl]) * peso * f
    return h


def rugosidade(h, g, item, ctx):
    sl, peso = _mascara(h, g, item, ctx)
    if sl is None:
        return h
    X, Z = g.malha(sl)
    amp = float(item.get("amplitude", 3))
    comp = float(item.get("comprimento", 24))
    h[sl] = h[sl] + amp * fbm(X, Z, ctx.semente(item), comp, 3) * peso
    return h


# ------------------------------------------------------------------ pincéis da mesa (E4): marcas de terreno

def _janela_poligono(g: Grade, p, folga):
    sl = g.janela(p[:, 0].min() - folga, p[:, 1].min() - folga, p[:, 0].max() + folga, p[:, 1].max() + folga)
    if sl is None:
        return None, None
    return sl, Grade(g.xs[sl[1]], g.zs[sl[0]])


def _peso_fora(e, borda):
    """1 dentro do polígono (e >= 0); cai até 0 a `borda` blocos fora."""
    return np.where(e >= 0, 1.0, 1.0 - suave(-e / max(borda, 1e-6)))


def nivelar(h, g, item, ctx):
    """A área vai a um nível só. `altura` = y do bloco de cima (sem ela, a média do chão de dentro, calculada uma
    vez e guardada no item). Borda: `talude` (rampa de `largura` blocos para fora) ou `arrimo` (degrau seco; o
    muro de pedra vem como peça, terreno/marcas.py)."""
    p = _pontos(item, 3)
    arrimo = item.get("borda", "talude") == "arrimo"
    b = 1.0 if arrimo else float(item.get("largura", 6))
    sl, sub = _janela_poligono(g, p, b + 2 * g.passo)
    if sl is None:
        return h
    e = dist_poligono(sub, p, b + 2 * g.passo)
    if "_alvo" not in item:
        if item.get("altura") is not None:
            item["_alvo"] = float(item["altura"]) + 1.0
        else:
            dentro_ = e >= 0
            item["_alvo"] = float(np.round(np.mean(h[sl][dentro_]))) if dentro_.any() else float(np.mean(h[sl]))
    w = _peso_fora(e, b) if not arrimo else (e >= 0).astype(np.float64)
    h[sl] = h[sl] + (item["_alvo"] - h[sl]) * w
    return h


def deslocar(h, g, item, ctx):
    """Elevar (quanto > 0) ou baixar (quanto < 0) a área inteira, com a borda em rampa de `largura` blocos."""
    p = _pontos(item, 3)
    b = float(item.get("largura", 8))
    sl, sub = _janela_poligono(g, p, b + 2 * g.passo)
    if sl is None:
        return h
    X, Z = sub.malha()
    e = dist_poligono(sub, p, b + 2 * g.passo) + 1.5 * fbm(X, Z, ctx.semente(item), 18, 2)
    h[sl] = h[sl] + float(item["quanto"]) * _peso_fora(e, b)
    return h


def perfil_estrada(h, g: Grade, pts, rampa: float, janela: int):
    """O perfil da estrada: o chão amostrado a cada bloco ao longo da linha, alisado (média de `janela` blocos)
    e com a rampa limitada (no máximo `rampa` blocos de subida por bloco andado; o que sobra vira corte e aterro).
    Devolve (arco de cada amostra, altura de cada amostra, arco acumulado de cada vértice)."""
    pts = np.asarray(pts, dtype=np.float64)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    L = np.concatenate([[0.0], np.cumsum(seg)])
    arcos = np.arange(0.0, L[-1] + 1e-9, 1.0)
    if arcos[-1] < L[-1]:
        arcos = np.append(arcos, L[-1])
    xs = np.interp(arcos, L, pts[:, 0])
    zs = np.interp(arcos, L, pts[:, 1])
    i = np.clip(np.searchsorted(g.xs, xs) - 1, 0, len(g.xs) - 1)
    j = np.clip(np.searchsorted(g.zs, zs) - 1, 0, len(g.zs) - 1)
    prof = cru = h[j, i].astype(np.float64)
    if janela > 1 and len(prof) > 2:
        k = np.ones(janela) / janela
        pad = np.pad(prof, janela // 2, mode="edge")
        prof = np.convolve(pad, k, mode="valid")[:len(arcos)]
        ponta = np.clip(1.0 - np.minimum(arcos, arcos[-1] - arcos) / 5.0, 0.0, 1.0)      # nas pontas vale o chão que está lá: é onde ela emenda noutra
        prof = prof + (cru - prof) * ponta
    for _ in range(2):                                   # rampa limitada, nos dois sentidos
        for n in range(1, len(prof)):
            prof[n] = np.clip(prof[n], prof[n - 1] - rampa, prof[n - 1] + rampa)
        for n in range(len(prof) - 2, -1, -1):
            prof[n] = np.clip(prof[n], prof[n + 1] - rampa, prof[n + 1] + rampa)
    return arcos, prof, L


def estrada(h, g, item, ctx):
    """O leito da estrada: corta e aterra a faixa (`largura`, mais `folga` de cada lado: a beirada que o chão pinta) no perfil alisado, com o ombro
    (`ombro` blocos) emendando no chão de fora. Só na grade fina (na grossa, de 16 blocos, a estrada não aparece)."""
    if g.passo > 1.5:
        return h
    pts = _pontos(item, 2)
    larg = float(item.get("largura", 5)) / 2.0 + float(item.get("folga", 0))
    ombro = float(item.get("ombro", 4))
    arcos, prof, L = perfil_estrada(h, g, pts, float(item.get("rampa", 0.34)), int(item.get("janela", 13)))
    alcance = larg + ombro + 1
    sl, sub = _janela_poligono(g, pts, alcance + 1)
    if sl is None:
        return h
    d, s = dist_linha(sub, pts, alcance)
    perto = np.isfinite(d)
    k = np.clip(np.floor(s[perto]).astype(int), 0, len(L) - 2)
    frac = s[perto] - k
    arco = L[k] + frac * (L[k + 1] - L[k])
    alvo = np.round(np.interp(arco, arcos, prof))
    w = 1.0 - suave((d[perto] - larg) / ombro)
    hw = h[sl]
    hw[perto] = hw[perto] + (alvo - hw[perto]) * w
    h[sl] = hw
    return h


FUNCOES = {"base": base, "colina": colina, "vale": vale, "planalto": planalto, "serra": serra, "mar": mar,
           "suavizar": suavizar, "rugosidade": rugosidade, "agulhas": agulhas, "desfiladeiro": desfiladeiro,
           "vulcao": vulcao, "camara": lambda h, g, item, ctx: h, "salao": lambda h, g, item, ctx: h, "nivelar": nivelar, "deslocar": deslocar, "estrada": estrada,
           # pedra no ar (rochas.py): não mexem no mapa de alturas; viram peça por cima do chão
           "arco": lambda h, g, item, ctx: h, "beiral": lambda h, g, item, ctx: h,
           "cogumelo": lambda h, g, item, ctx: h, "cipo": lambda h, g, item, ctx: h,
           "erosao": None}                                  # precisa dos itens de antes: ver relevo() e erosao.py


def ponto_do_rotulo(it) -> tuple[float, float] | None:
    """Onde o nome de um item de terreno vai no mapa e no olho de região (None = sem rótulo). Todo pincel passa por
    aqui: item com `pontos` (a média; na serra, o ponto do meio da crista) ou com `centro` (a câmara)."""
    if it.get("pincel") in ("base", "mar", "rugosidade", "erosao"):
        return None
    pts = it.get("pontos") or ([it["centro"]] if it.get("centro") is not None else None)
    if not pts:
        return None
    p = np.asarray(pts, dtype=float)
    c = p[len(p) // 2] if it["pincel"] == "serra" else p.mean(axis=0)
    return float(c[0]), float(c[1])


def checar(itens) -> list[str]:
    erros = []
    bases = 0
    for it in itens:
        pc = it.get("pincel")
        if pc not in FUNCOES:
            erros.append(f"{it.get('id')}: pincel '{pc}' desconhecido (use {', '.join(PINCEIS)})")
            continue
        bases += pc == "base"
        try:
            if pc == "vulcao" and "topo" not in it:
                raise ErroPincel(f"{it['id']}: 'vulcao' pede 'topo'")
            if pc in ("colina", "serra") and "altura" not in it or pc == "planalto" and not (
                    "altura" in it or "topo" in it):
                raise ErroPincel(f"{it['id']}: '{pc}' pede 'altura'")
            if pc == "camara":
                if "centro" not in it or "piso" not in it or len(it.get("raio") or []) != 3:
                    raise ErroPincel(f"{it['id']}: 'camara' pede 'centro', 'piso' e 'raio: [rx, ry, rz]'")
                continue
            if pc == "salao":
                if len(it.get("pontos") or []) < 3 or "piso" not in it:
                    raise ErroPincel(f"{it['id']}: 'salao' pede 'pontos' (a planta, 3+) e 'piso'")
                continue
            if pc in ("arco", "beiral", "cogumelo", "cipo"):
                from .rochas import checar as checar_rocha
                erros += checar_rocha(it)
                continue
            if pc == "erosao":
                from .erosao import checar as checar_erosao
                erros += checar_erosao(it)
                continue
            if pc != "base":
                _pontos(it, {"vale": 2, "serra": 2, "planalto": 3, "mar": 3, "desfiladeiro": 2, "nivelar": 3,
                                 "deslocar": 3, "estrada": 2}.get(pc, 1))
            if pc == "deslocar" and "quanto" not in it:
                raise ErroPincel(f"{it['id']}: 'deslocar' pede 'quanto'")
            if pc == "desfiladeiro" and "profundidade" not in it:
                raise ErroPincel(f"{it['id']}: 'desfiladeiro' pede 'profundidade'")
        except ErroPincel as e:
            erros.append(str(e))
    if bases != 1:
        erros.append(f"terreno: precisa de exatamente um pincel 'base' (há {bases})")
    elif itens and itens[0].get("pincel") != "base":
        erros.append("terreno: o pincel 'base' vem primeiro")
    return erros


FOLGA_RECORTE = 96   # blocos: o que agulhas (mediana do pé), suavizar (média) e estrada (perfil) olham em volta


def relevo_recorte(x0: int, z0: int, w: int, d: int, itens, ctx: Contexto, folga: int = FOLGA_RECORTE) -> np.ndarray:
    """O relevo de um recorte, igual ao da vitrine inteira: calcula com `folga` em volta e recorta (os pincéis que
    olham a vizinhança veem o mesmo chão). Estrada mais longa que a folga ainda pode diferir um pouco."""
    g = Grade.blocos(x0 - folga, z0 - folga, w + 2 * folga, d + 2 * folga)
    h = relevo(g, [dict(i) for i in itens], ctx)
    return h[folga:folga + d, folga:folga + w]


def relevo(g: Grade, itens, ctx: Contexto) -> np.ndarray:
    h = np.zeros(g.forma, dtype=np.float64)
    for k, it in enumerate(itens):
        if it["pincel"] == "erosao":
            from .erosao import aplicar
            h = aplicar(h, g, it, ctx, itens[:k])
        else:
            h = FUNCOES[it["pincel"]](h, g, it, ctx)
    return h
