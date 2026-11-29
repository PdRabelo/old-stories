"""A vista do jogador: perspectiva de verdade sobre o terreno de blocos (um raio por pixel marchando nas colunas),
com a água, a lâmina das quedas e a pele das paredes. A oblíqua da prévia achata a profundidade: não serve para
julgar se um circo de cachoeira, uma garganta ou uma boca de caverna parecem naturais.

    python -m mesa relevo quedas [rio ...] [--min 12]      # uma folha com a vista de cada queda

Sem árvores nem obras, e a queda é a lâmina reta (no jogo a água escorre pela física do Minecraft).
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from . import previa
from .parede import deslocamento, escolher, nomes as nomes_parede

CEU = np.array((176, 196, 222), np.float64)
PASSO = 0.45


def render(h, cor, x0, z0, olho, alvo, parede=None, agua=None, largura=640, altura=480, abertura=70.0,
           longe=260.0):
    """olho, alvo = (x, y, z) em coordenadas locais da vitrine; h, cor, agua = (nivel, cai) são o recorte que
    começa em (x0, z0)."""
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
    _, _, _, _, h, ag = fino_e_agua(v)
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
