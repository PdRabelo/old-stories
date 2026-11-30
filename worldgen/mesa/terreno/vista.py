"""A vista do jogador: perspectiva de verdade sobre o terreno de blocos (um raio por pixel marchando nas colunas),
com a água, a lâmina das quedas e a pele das paredes. A oblíqua da prévia achata a profundidade: não serve para
julgar se um circo de cachoeira, uma garganta ou uma boca de caverna parecem naturais.

    python -m mesa relevo quedas [rio ...] [--min 12]      # uma folha com a vista de cada queda
    python -m mesa relevo rochas [id ...]                  # uma folha com a vista de cada pedra no ar (R2)

Enxerga a pedra no ar (rochas.py) e o vão das câmaras (com o teto áspero).

Sem árvores nem obras, e a queda é a lâmina reta (no jogo a água escorre pela física do Minecraft).
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from . import previa
from .parede import deslocamento, escolher, nomes as nomes_parede

CEU = np.array((176, 196, 222), np.float64)
PASSO = 0.45


def _chave(x, y, z):
    return ((np.asarray(x, np.int64) + 8192) * 16384 + (np.asarray(z, np.int64) + 8192)) * 1024 + (np.asarray(y, np.int64) + 256)


def cor_de(n):
    return previa.cor_de(n)


class _Pedras:
    """Os blocos das rochas (rochas.Rocha) para o raio: chave ordenada -> cor."""

    def __init__(self, lista):
        lista = [r for r in lista if len(r)]
        self.vazio = not lista
        if self.vazio:
            return
        ks, cs = [], []
        for r in lista:
            pal = np.array([cor_de(n) for n in r.nomes], np.float64)
            ks.append(_chave(r.x, r.y, r.z))
            cs.append(pal[r.bloco])
        k = np.concatenate(ks)
        o = np.argsort(k)
        self.k, self.c = k[o], np.concatenate(cs)[o]
        xs = np.concatenate([r.x for r in lista])
        ys = np.concatenate([r.y for r in lista])
        zs = np.concatenate([r.z for r in lista])
        self.caixa = (xs.min(), ys.min(), zs.min(), xs.max(), ys.max(), zs.max())

    def achar(self, b):
        """Para blocos b [n, 3] (locais): (tem pedra, índice na tabela)."""
        tem = np.zeros(len(b), bool)
        idx = np.zeros(len(b), np.int64)
        if self.vazio:
            return tem, idx
        x0, y0, z0, x1, y1, z1 = self.caixa
        perto = (b[:, 0] >= x0) & (b[:, 0] <= x1) & (b[:, 1] >= y0) & (b[:, 1] <= y1) & (b[:, 2] >= z0) & (b[:, 2] <= z1)
        if perto.any():
            q = _chave(b[perto, 0], b[perto, 1], b[perto, 2])
            i = np.clip(np.searchsorted(self.k, q), 0, len(self.k) - 1)
            tem[perto] = self.k[i] == q
            idx[perto] = i
        return tem, idx


def render(h, cor, x0, z0, olho, alvo, parede=None, agua=None, largura=640, altura=480, abertura=70.0,
           longe=260.0, rochas=None, camaras=None, teto=None, sombra=None):
    """olho, alvo = (x, y, z) em coordenadas locais da vitrine; h, cor, agua = (nivel, cai) são o recorte que
    começa em (x0, z0). `rochas` = lista de rochas.Rocha; `camaras` (locais) e `teto` = o vão e o teto áspero."""
    from osw.core.cavemodel import chamber_air
    pedras = _Pedras(rochas or [])
    # sombra [z, x]: o último y de ar debaixo de rocha (vão coberto); o que o raio acerta até ali está na caverna
    vb = va = None
    if camaras:                                      # o vão coluna a coluna (o mesmo do caverna.py): ar de vb a va
        from .vaos import vao_colunas
        vb, va = vao_colunas(camaras, teto, x0, z0, h.shape[1], h.shape[0])
        if sombra is None:
            sombra = np.where((va >= 0) & (va < np.ceil(h - 0.5) - 1), va, -10 ** 6)
    nz, nx = h.shape
    chao = np.ceil(h - 0.5).astype(np.int64)              # primeiro ar
    topo = chao.copy()
    base_queda = np.full(h.shape, 10 ** 6)
    if agua is not None:
        nivel, cai = agua
        m = np.isfinite(nivel)
        t = np.maximum(nivel, cai)[m].astype(np.int64)
        topo[m] = np.maximum(topo[m], t + 1)
        base_queda[m] = nivel[m].astype(np.int64)
    olho = np.asarray(olho, float)
    f = np.asarray(alvo, float) - olho
    f /= np.linalg.norm(f)
    dr = np.cross(f, (0.0, 1.0, 0.0))
    dr /= np.linalg.norm(dr)
    up = np.cross(dr, f)
    tg = np.tan(np.radians(abertura) / 2)
    px = (np.arange(largura) + 0.5) / largura * 2 - 1
    py = 1 - (np.arange(altura) + 0.5) / altura * 2
    PX, PY = np.meshgrid(px * tg, py * tg * altura / largura)
    raios = f + PX[..., None] * dr + PY[..., None] * up
    raios = (raios / np.linalg.norm(raios, axis=-1, keepdims=True)).reshape(-1, 3)
    n = len(raios)
    img = np.tile(CEU, (n, 1))
    vivos = np.arange(n)
    ant = np.tile(np.floor(olho).astype(np.int64), (n, 1))
    ymax = int(topo.max()) + 1
    if not pedras.vazio:
        ymax = max(ymax, int(pedras.caixa[4]) + 1)
    t = 0.0
    luz_lado = {0: 0.62, 2: 0.80}
    paletas = None
    if parede is not None:
        pidx, specs = parede
        paletas = [np.array([previa.COR_BLOCO.get(q, (125, 125, 125)) for q in nomes_parede(sp)], np.float64)
                   for sp in specs]
    while t < longe and len(vivos):
        t += PASSO * (1.0 + t / 160.0)
        p = olho + raios[vivos] * t
        b = np.floor(p).astype(np.int64)
        ix, iz, y = b[:, 0] - x0, b[:, 2] - z0, b[:, 1]
        dentro = (ix >= 0) & (iz >= 0) & (ix < nx) & (iz < nz)
        bate = np.zeros(len(vivos), bool)
        bate[dentro] = y[dentro] < topo[iz[dentro], ix[dentro]]
        if va is not None and bate.any():                # o vão das câmaras é ar
            q = np.nonzero(bate)[0]
            yq = y[q]
            ar = (yq >= vb[iz[q], ix[q]]) & (yq <= va[iz[q], ix[q]])
            bate[q[ar]] = False
        pedra, ip = pedras.achar(np.stack([b[:, 0], b[:, 1], b[:, 2]], -1))
        pedra &= dentro
        bate |= pedra
        if bate.any():
            q = np.nonzero(bate)[0]
            i, k, yy = ix[q], iz[q], y[q]
            a = ant[vivos[q]]
            de_cima = a[:, 1] > yy
            eixo = np.where(a[:, 0] != b[q, 0], 0, 2)
            c = np.empty((len(q), 3))
            no_topo = yy >= topo[k, i] - 1
            c[:] = np.array((118, 114, 108))
            faixa = ((yy // 3) + (i // 9 + k // 7)) % len(previa.ROCHA)
            c[:] = previa.ROCHA[faixa] * 0.92
            if paletas is not None:
                for s, sp in enumerate(parede[1]):
                    sel = parede[0][k, i] == s + 1
                    if sel.any():
                        xw, zw = i[sel] + x0, k[sel] + z0
                        off = deslocamento(sp, xw, zw)
                        c[sel] = paletas[s][escolher(sp, xw, yy[sel], zw, off)]
            c = np.where((no_topo & (yy >= chao[k, i] - 1))[:, None], cor[k, i], c)
            molha = (yy >= chao[k, i]) & (yy < topo[k, i])
            fundo = np.clip((topo[k, i] - chao[k, i]) / 8.0, 0, 1)[:, None]
            ca = previa.AGUA_RASA + (previa.AGUA_FUNDA - previa.AGUA_RASA) * fundo
            lamina = (yy > base_queda[k, i])[:, None]
            ruido = ((i * 7 + k * 13 + yy // 2 * 3) % 5)[:, None]
            ca = np.where(lamina, previa.ESPUMA - 14 * ruido, ca)
            c = np.where(molha[:, None], ca, c)
            pq = pedra[q]
            if pq.any():
                c[pq] = pedras.c[ip[q][pq]]
            if sombra is not None:                         # o raio vinha do ar de um vão coberto: escuro
                ai, ak, ay = a[:, 0] - x0, a[:, 2] - z0, a[:, 1]
                ok_ = (ai >= 0) & (ai < nx) & (ak >= 0) & (ak < nz)
                esc = np.zeros(len(q), bool)
                esc[ok_] = (ay[ok_] <= sombra[ak[ok_], ai[ok_]]) & (ay[ok_] >= vb[ak[ok_], ai[ok_]])
                c = np.where(esc[:, None], c * 0.45, c)
            grao = 1.0 + 0.07 * ((((i * 73) ^ (yy * 151) ^ (k * 283)) % 7) / 3.0 - 1.0)
            luz = np.where(de_cima, 1.04, np.where(eixo == 0, luz_lado[0], luz_lado[2]))
            c = c * (luz * grao)[:, None]
            neblina = min(t / longe, 1.0) ** 1.6 * 0.55
            img[vivos[q]] = c * (1 - neblina) + CEU * neblina
        ant[vivos] = b
        fica = ~bate & ~((p[:, 1] > ymax) & (raios[vivos, 1] > 0))
        vivos = vivos[fica]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8).reshape(altura, largura, 3))


def camera_da_queda(h, ag, rio, iq, alt):
    """Um olho a jusante, de lado, num ponto de onde se vê a queda inteira (sobe se o chão tapar)."""
    n = len(rio.centro)
    boca = rio.centro[iq]
    d = rio.centro[min(iq + 14, n - 1)] - rio.centro[max(iq - 6, 0)]
    d = d / max(float(np.hypot(*d)), 1e-9)
    lat = np.array((-d[1], d[0]))
    L, B = float(rio.nivel[iq]), float(rio.nivel[min(iq + 1, n - 1)])
    dist = 36.0 + alt * 0.95
    alvo = (boca[0] + d[0] * 2, B + alt * 0.46 + 1, boca[1] + d[1] * 2)
    melhor = None
    for sobe in (0.5, 0.7, 0.95, 1.25, 1.6):
        for lado in (0.42, -0.42, 0.15, -0.8, 0.8):
            p = boca + d * dist + lat * lado * dist
            ix, iz = int(np.clip(p[0], 0, h.shape[1] - 1)), int(np.clip(p[1], 0, h.shape[0] - 1))
            y = max(B + 4 + alt * sobe, h[iz, ix] + 3)
            olho = np.array((p[0], y, p[1]))
            vistos = 0
            for alvo_y in (L, (L + B) / 2, B + 2):           # a boca, o meio e o pé
                fim = np.array((boca[0] + d[0] * 3, alvo_y, boca[1] + d[1] * 3))
                s = olho + (fim - olho) * np.linspace(0.02, 0.9, 80)[:, None]
                i = np.clip(s[:, 0].astype(int), 0, h.shape[1] - 1)
                k = np.clip(s[:, 2].astype(int), 0, h.shape[0] - 1)
                vistos += int(not (s[:, 1] < h[k, i] - 0.5).any())
            if melhor is None or vistos > melhor[0]:
                melhor = (vistos, olho)
            if vistos == 3:
                return tuple(olho), alvo
    return tuple(melhor[1]), alvo


def folha_das_quedas(v, destino, rios=None, minimo: int = 12, colunas: int = 3):
    """Uma vista por queda de `minimo` blocos ou mais (dos `rios` pedidos, ou todos). Devolve o caminho."""
    from .montar import fino_e_agua
    _, _, _, _, h, ag = fino_e_agua(previa.vitrine_com(v))     # com as propostas do /relevo
    celas = []
    for r in ag.rios:
        if rios and r.id not in rios:
            continue
        for iq, alt in r.quedas:
            if alt < minimo:
                continue
            olho, alvo = camera_da_queda(h, ag, r, iq, alt)
            raio = 200
            x0 = int(np.clip(r.centro[iq][0] - raio, 0, h.shape[1] - 1))
            z0 = int(np.clip(r.centro[iq][1] - raio, 0, h.shape[0] - 1))
            sl = (slice(z0, z0 + 2 * raio), slice(x0, x0 + 2 * raio))
            hh, nv = h[sl], ag.nivel[sl]
            molhado = np.isfinite(nv)
            cai = np.full(nv.shape, -np.inf)
            for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                viz = np.roll(np.where(molhado, nv, -np.inf), (dz, dx), (0, 1))
                cai = np.maximum(cai, np.where(molhado & (viz >= nv + 2), viz, -np.inf))
            X, Z = np.meshgrid(np.arange(hh.shape[1]) + x0 + .5, np.arange(hh.shape[0]) + z0 + .5)
            gz, gx = np.gradient(hh)
            incl = np.maximum(np.abs(gx), np.abs(gz))
            cor = previa.pele(v, hh, X, Z, incl)
            cor[ag.rocha[sl] & (incl >= 0.9)] = previa.PEDRA_RIO
            cor[ag.pedras[sl]] = previa.PEDRA_RIO
            par = previa.paredes(v, hh, X, Z, ag.rocha[sl])
            img = render(hh, cor, x0, z0, olho, alvo, parede=par, agua=(nv, cai))
            cela = Image.new("RGB", (img.width, img.height + 18), (20, 20, 20))
            wx, wz = (r.centro[iq] + np.array((v.config["origem_mundo"]["x"], v.config["origem_mundo"]["z"]))).astype(int)
            ImageDraw.Draw(cela).text((4, 3), f"{r.id}  queda de {alt}  (mundo {wx}, {wz})", fill=(255, 255, 255))
            cela.paste(img, (0, 18))
            celas.append(cela)
    if not celas:
        raise ValueError("nenhuma queda com esse mínimo")
    colunas = min(colunas, len(celas))
    w, a = celas[0].size
    linhas = (len(celas) + colunas - 1) // colunas
    folha = Image.new("RGB", (colunas * (w + 8), linhas * (a + 8)), (20, 20, 20))
    for i, c in enumerate(celas):
        folha.paste(c, ((i % colunas) * (w + 8), (i // colunas) * (a + 8)))
    destino.parent.mkdir(parents=True, exist_ok=True)
    folha.save(destino)
    return destino


def camera_da_rocha(h, r, it):
    """Um olho de pé no chão (ou um pouco acima) olhando a rocha de lado: no arco, de frente para o vão; no beiral,
    do lado do vazio. Recua e sobe até ver o meio e o alto."""
    import math
    cx, cz = float(r.x.mean()), float(r.z.mean())
    cy = float(np.percentile(r.y, 60))
    L = float(max(r.x.max() - r.x.min(), r.z.max() - r.z.min(), r.y.max() - r.y.min()))
    pts = np.asarray(it["pontos"], float).reshape(-1, 2)
    if it["pincel"] in ("arco", "beiral") and len(pts) >= 2:
        d = pts[-1] - pts[0]
        d /= max(float(np.hypot(*d)), 1e-9)
        normais = [np.array((-d[1], d[0])), np.array((d[1], -d[0]))]
        if it["pincel"] == "beiral":                  # do lado mais baixo (o vazio)
            def chao_a(n):
                return h[int(np.clip(cz + n[1] * 40, 0, h.shape[0] - 1)), int(np.clip(cx + n[0] * 40, 0, h.shape[1] - 1))]
            normais.sort(key=chao_a)
        dirs = normais + [(normais[0] + d) / math.sqrt(2), (normais[0] - d) / math.sqrt(2)]
        if it["pincel"] == "beiral":                  # de lado e do vazio, na altura do lábio: vê o perfil saindo
            dirs = [(normais[0] * 0.6 + d) / np.hypot(0.6, 1), (normais[0] * 0.6 - d) / np.hypot(0.6, 1)]
            alvos = [(cx, cy, cz), (cx, float(r.y.max()), cz)]
            for dist in (0.7 * L + 30, 1.0 * L + 40):
                for n in dirs:
                    p = np.array((cx, cz)) + n * dist
                    for sobe in (-12.0, 0.0, 14.0):
                        olho = np.array((p[0], cy + sobe, p[1]))
                        ix, iz = int(np.clip(p[0], 0, h.shape[1] - 1)), int(np.clip(p[1], 0, h.shape[0] - 1))
                        if olho[1] < h[iz, ix] + 2:
                            continue
                        livre = True
                        for a in alvos:
                            s_ = olho + (np.array(a) - olho) * np.linspace(0.02, 0.85, 80)[:, None]
                            i = np.clip(s_[:, 0].astype(int), 0, h.shape[1] - 1)
                            k = np.clip(s_[:, 2].astype(int), 0, h.shape[0] - 1)
                            livre &= not (s_[:, 1] < h[k, i] - 0.5).any()
                        if livre:
                            return tuple(olho), (cx, cy - 6, cz)
    else:
        dirs = [np.array((math.cos(a), math.sin(a))) for a in np.radians([90, 45, 135, 0, 180, 270])]
    alvos = [(cx, cy, cz), (cx, float(r.y.max()), cz)]
    melhor = None
    for dist in (1.1 * L + 20, 1.6 * L + 30, 2.2 * L + 40):
        for n in dirs:
            p = np.array((cx, cz)) + n * dist
            ix, iz = int(np.clip(p[0], 0, h.shape[1] - 1)), int(np.clip(p[1], 0, h.shape[0] - 1))
            for sobe in (2.0, 0.25 * L, 0.6 * L):
                olho = np.array((p[0], h[iz, ix] + sobe, p[1]))
                vistos = 0
                for a in alvos:
                    s_ = olho + (np.array(a) - olho) * np.linspace(0.02, 0.85, 80)[:, None]
                    i = np.clip(s_[:, 0].astype(int), 0, h.shape[1] - 1)
                    k = np.clip(s_[:, 2].astype(int), 0, h.shape[0] - 1)
                    vistos += int(not (s_[:, 1] < h[k, i] - 0.5).any())
                if melhor is None or vistos > melhor[0]:
                    melhor = (vistos, olho)
                if vistos == len(alvos):
                    return tuple(olho), (cx, cy, cz)
    return tuple(melhor[1]), (cx, cy, cz)


def folha_das_rochas(v, destino, ids=None, colunas: int = 2):
    """Uma vista do jogador por pedra no ar (as propostas do /relevo valem). Devolve o caminho."""
    from . import rochas as R
    from .montar import fino_e_agua
    from .vaos import camaras as cams_de, teto as teto_de
    vd = previa.vitrine_com(v)
    _, _, _, _, h, ag = fino_e_agua(vd)              # com as propostas: a pedra assenta no chão proposto
    its = [it for it in vd.terreno if R.eh_rocha(it) and (not ids or it["id"] in ids)]
    if not its:
        raise ValueError("nenhuma pedra no ar (arco, beiral, cogumelo)" + (f" com id {ids}" if ids else ""))
    todas = R.rochas([it for it in vd.terreno if R.eh_rocha(it)], R.Chao(h), getattr(v, "vegetacao", None))
    por_id = {r.id: r for r in todas}
    cams, teto = cams_de(vd), teto_de(vd)
    from .caverna import vida
    todas = todas + vida(vd, h, cams, teto)[0]
    ox, oz = v.config["origem_mundo"]["x"], v.config["origem_mundo"]["z"]
    celas = []
    for it in its:
        r = por_id[it["id"]]
        if not len(r):
            continue
        olho, alvo = camera_da_rocha(h, r, it)
        raio = int(min(max(np.hypot(olho[0] - alvo[0], olho[2] - alvo[2]) + 140, 200), 400))
        x0 = int(np.clip(alvo[0] - raio, 0, h.shape[1] - 1))
        z0 = int(np.clip(alvo[2] - raio, 0, h.shape[0] - 1))
        sl = (slice(z0, z0 + 2 * raio), slice(x0, x0 + 2 * raio))
        hh, nv = h[sl], ag.nivel[sl]
        molhado = np.isfinite(nv)
        cai = np.full(nv.shape, -np.inf)
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            viz = np.roll(np.where(molhado, nv, -np.inf), (dz, dx), (0, 1))
            cai = np.maximum(cai, np.where(molhado & (viz >= nv + 2), viz, -np.inf))
        X, Z = np.meshgrid(np.arange(hh.shape[1]) + x0 + .5, np.arange(hh.shape[0]) + z0 + .5)
        gz, gx = np.gradient(hh)
        incl = np.maximum(np.abs(gx), np.abs(gz))
        cor = previa.pele(v, hh, X, Z, incl)
        cor[ag.rocha[sl] & (incl >= 0.9)] = previa.PEDRA_RIO
        cor[ag.pedras[sl]] = previa.PEDRA_RIO
        par = previa.paredes(v, hh, X, Z, ag.rocha[sl])
        img = render(hh, cor, x0, z0, olho, alvo, parede=par, agua=(nv, cai), rochas=todas, camaras=cams, teto=teto,
                     longe=float(raio) * 1.5)
        cela = Image.new("RGB", (img.width, img.height + 18), (20, 20, 20))
        ImageDraw.Draw(cela).text((4, 3), f"{it['id']} ({it['pincel']}, {len(r)} blocos)  olho no mundo "
                                  f"{int(olho[0] + ox)} {int(olho[1])} {int(olho[2] + oz)}", fill=(255, 255, 255))
        cela.paste(img, (0, 18))
        celas.append(cela)
    colunas = min(colunas, len(celas))
    w, a = celas[0].size
    linhas = (len(celas) + colunas - 1) // colunas
    folha = Image.new("RGB", (colunas * (w + 8), linhas * (a + 8)), (20, 20, 20))
    for i, c in enumerate(celas):
        folha.paste(c, ((i % colunas) * (w + 8), (i // colunas) * (a + 8)))
    destino.parent.mkdir(parents=True, exist_ok=True)
    folha.save(destino)
    return destino


def _recorte_render(v, h, ag, x0, z0, x1, z1):
    """h, cor, parede e água de um recorte para o render (o mesmo preparo da folha das quedas)."""
    x0, z0 = max(int(x0), 0), max(int(z0), 0)
    x1, z1 = min(int(x1), h.shape[1]), min(int(z1), h.shape[0])
    sl = (slice(z0, z1), slice(x0, x1))
    hh, nv = h[sl], ag.nivel[sl]
    molhado = np.isfinite(nv)
    cai = np.full(nv.shape, -np.inf)
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        viz = np.roll(np.where(molhado, nv, -np.inf), (dz, dx), (0, 1))
        cai = np.maximum(cai, np.where(molhado & (viz >= nv + 2), viz, -np.inf))
    X, Z = np.meshgrid(np.arange(hh.shape[1]) + x0 + .5, np.arange(hh.shape[0]) + z0 + .5)
    gz, gx = np.gradient(hh)
    incl = np.maximum(np.abs(gx), np.abs(gz))
    cor = previa.pele(v, hh, X, Z, incl)
    cor[ag.rocha[sl] & (incl >= 0.9)] = previa.PEDRA_RIO
    cor[ag.pedras[sl]] = previa.PEDRA_RIO
    par = previa.paredes(v, hh, X, Z, ag.rocha[sl])
    return hh, cor, par, (nv, cai), x0, z0


def folha_do_lugar(v, caixa, destino, olhos=None, colunas: int = 2):
    """O portão de uma fase (MESA_RELEVO.md, retorno do R2): o lugar inteiro como o jogador chega. Quatro vistas de
    longe (sul, leste, norte, oeste, de pé no chão), e uma de dentro de cada salão/câmara grande da caixa.
    `olhos` = [(rótulo, (x, y, z), (ax, ay, az))] locais em vez das automáticas. Com pedra no ar e caverna viva."""
    import math
    from . import rochas as R
    from .caverna import vida
    from .montar import fino_e_agua
    from .vaos import camaras as cams_de, teto as teto_de, vao_colunas
    vd = previa.vitrine_com(v)
    # o chão COM as propostas do /relevo (o portão julga a proposta antes do aceitar; o relevo incremental refaz só
    # a janela delas)
    _, _, _, _, h, ag = fino_e_agua(vd)
    x0, z0, w, d = (int(q) for q in caixa)
    cx, cz = x0 + w / 2, z0 + d / 2
    cams, teto = cams_de(vd), teto_de(vd)
    pedras = R.rochas([it for it in vd.terreno if R.eh_rocha(it)], R.Chao(h), getattr(v, "vegetacao", None))
    pedras += vida(vd, h, cams, teto)[0]
    sub = h[max(z0, 0):z0 + d, max(x0, 0):x0 + w]
    alvo_y = float(np.percentile(sub, 35) + (sub.max() - np.percentile(sub, 35)) * 0.3)
    if olhos is None:
        olhos = []
        L = max(w, d)
        for nome, ang in (("do sul", 90), ("de leste", 0), ("do norte", 270), ("de oeste", 180)):
            dx, dz = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for f in (0.75, 1.0, 1.3):
                px, pz = cx + dx * L * f, cz + dz * L * f
                px, pz = float(np.clip(px, 8, h.shape[1] - 8)), float(np.clip(pz, 8, h.shape[0] - 8))  # dentro da vitrine
                ix, iz = int(np.clip(px, 0, h.shape[1] - 1)), int(np.clip(pz, 0, h.shape[0] - 1))
                olho = (px, float(h[iz, ix]) + 2.0, pz)
                s_ = np.array(olho) + (np.array((cx, alvo_y, cz)) - np.array(olho)) * np.linspace(0.03, 0.6, 60)[:, None]
                i = np.clip(s_[:, 0].astype(int), 0, h.shape[1] - 1)
                k = np.clip(s_[:, 2].astype(int), 0, h.shape[0] - 1)
                if not (s_[:, 1] < h[k, i] - 0.5).any():
                    break
            else:
                olho = (olho[0], olho[1] + L * 0.25, olho[2])          # o chão tapa: sobe (de um morro)
            olhos.append((nome, olho, (cx, alvo_y, cz)))
        # de dentro: no piso da câmara mais alta da caixa, olhando para a boca (a coluna aberta ao céu mais perto)
        dentro = [c for c in cams if x0 <= c.center[0] < x0 + w and z0 <= c.center[2] < z0 + d]
        if dentro:
            b, a = vao_colunas(cams, teto, x0, z0, w, d)
            hi = np.ceil(h[z0:z0 + d, x0:x0 + w] - 0.5)
            fechado = (a >= 0) & (a < hi - 1)
            aberto = (a >= 0) & ~fechado
            if fechado.any() and aberto.any():
                livre = np.where(fechado, a - b, -1)
                j, i = np.unravel_index(int(np.argmax(livre)), livre.shape)
                ja, ia = np.nonzero(aberto)
                q = int(np.argmin((ja - j) ** 2 + (ia - i) ** 2))
                olho = (x0 + i + 0.5, float(b[j, i]) + 9.0, z0 + j + 0.5)
                olhos.append(("de dentro, para a boca", olho, (x0 + ia[q], float(b[j, i]) + 8, z0 + ja[q])))
                vx, vz = x0 + ia[q] - olho[0], z0 + ja[q] - olho[2]
                olhos.append(("de dentro, para o fundo", olho, (olho[0] - vx, float(b[j, i]) + 10, olho[2] - vz)))
    ox, oz = v.config["origem_mundo"]["x"], v.config["origem_mundo"]["z"]
    celas = []
    for nome, olho, alvo in olhos:
        r = int(max(abs(olho[0] - alvo[0]), abs(olho[2] - alvo[2])) + max(w, d) * 0.6 + 60)
        hh, cor, par, agua, rx0, rz0 = _recorte_render(vd, h, ag, min(olho[0], alvo[0]) - r, min(olho[2], alvo[2]) - r,
                                                        max(olho[0], alvo[0]) + r, max(olho[2], alvo[2]) + r)
        img = render(hh, cor, rx0, rz0, olho, alvo, parede=par, agua=agua, rochas=pedras, camaras=cams, teto=teto,
                     longe=float(2.2 * r))
        cela = Image.new("RGB", (img.width, img.height + 18), (20, 20, 20))
        ImageDraw.Draw(cela).text((4, 3), f"{nome}   /tp @s {int(olho[0] + ox)} {int(olho[1])} {int(olho[2] + oz)}",
                                  fill=(255, 255, 255))
        cela.paste(img, (0, 18))
        celas.append(cela)
    colunas = min(colunas, len(celas))
    cw, ch = celas[0].size
    linhas = (len(celas) + colunas - 1) // colunas
    folha = Image.new("RGB", (colunas * (cw + 8), linhas * (ch + 8)), (20, 20, 20))
    for i, c in enumerate(celas):
        folha.paste(c, ((i % colunas) * (cw + 8), (i // colunas) * (ch + 8)))
    destino.parent.mkdir(parents=True, exist_ok=True)
    folha.save(destino)
    return destino
