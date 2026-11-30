"""A caverna viva (gaveta refeita, 2026-11-29): o que o vão das câmaras ganha por dentro. Vale para todo vão de toda
vitrine (salão ou câmara), sem pedir nada no item; a receita fica em vegetacao/chao.yaml, seção `caverna:`.

O usuário viu a gaveta no jogo: chão totalmente reto, sem bioma, sem vida, e "colunas que não chegam ao chão". As
causas: a câmara tem piso plano por definição; o chão por área só pinta o topo da coluna (que fica acima do teto);
e o vão corta a parte de baixo de pontas de rocha do mapa de alturas, que ficam penduradas no ar. Aqui:

- **pedra pendurada vira coluna**: cada pedaço de rocha acima do vão que não encosta em nada (vaos.pendurados) é
  emendado ao piso (preenchido do piso até ele). O mesmo teste roda no `checar` da prévia;
- **piso com relevo**: montes e prateleiras de rocha (fbm em degraus de 2), blocos caídos, poças nas baixadas;
- **colunas e espeleotemas**: algumas colunas inteiras onde o teto é baixo, estalactites (pointed_dripstone) no teto;
- **chão e plantas**: musgo, raiz, cascalho, lama e tufo por manchas; perto da boca (luz do dia) musgo, azaleia e
  folhagem; no fundo, líquen brilhante e trepadeiras com bagas (cave_vines, luz 14) penduradas do teto.

Vai ao jogo como peças (um template por ladrilho de 64 x 64, sem ar, `reserve: false`), no mesmo formato das
rochas (rochas.Rocha): a prévia e a vista do jogador desenham igual.

    caverna:
      piso:    {minecraft:stone: 3, minecraft:tuff: 2, minecraft:andesite: 1}     # o miolo dos montes
      chao:    {minecraft:moss_block: 3, minecraft:rooted_dirt: 1, minecraft:gravel: 2, minecraft:mud: 1}
      montes: 5          # altura máxima dos montes do piso
      pocas: 0.06        # fração do piso em poças (nas baixadas)
      colunas: 6         # quantas colunas inteiras por 10 000 colunas de vão (onde o teto é baixo)
      estalactites: 0.012
      trepadeiras: 0.010 # fração do teto com cave_vines (as bagas iluminam)
      liquen: 0.05       # fração do piso no fundo com líquen brilhante
      boca: 24           # até quantos blocos da luz do dia vale a "boca" (verde)
"""

from __future__ import annotations

import numpy as np

from .campo import fbm
from .chao import branco
from .rochas import Rocha

PADRAO = {
    "piso": {"minecraft:stone": 3, "minecraft:tuff": 2, "minecraft:andesite": 2, "minecraft:cobblestone": 1},
    "chao": {"minecraft:moss_block": 3, "minecraft:rooted_dirt": 1, "minecraft:gravel": 2, "minecraft:mud": 1,
             "minecraft:tuff": 1},
    "montes": 5, "pocas": 0.06, "colunas": 6, "estalactites": 0.012, "trepadeiras": 0.010, "liquen": 0.05,
    "boca": 24,
}
VINHA = "minecraft:cave_vines_plant[berries=true]"
VINHA_PONTA = "minecraft:cave_vines[age=25,berries=true]"
ESTALACTITE = "minecraft:pointed_dripstone[thickness=tip,vertical_direction=down,waterlogged=false]"
ESTALACTITE_BASE = "minecraft:pointed_dripstone[thickness=frustum,vertical_direction=down,waterlogged=false]"
LIQUEN = ("minecraft:glow_lichen[down=true,east=false,north=false,south=false,up=false,waterlogged=false,"
          "west=false]")
AGUA = "minecraft:water[level=0]"
PLANTAS_BOCA = {"minecraft:moss_carpet": 6, "minecraft:azalea": 1, "minecraft:flowering_azalea": 1,
                "minecraft:fern": 2}
PLANTAS_FUNDO = {"minecraft:moss_carpet": 3, "minecraft:brown_mushroom": 1}
LADO = 64


class _Blocos:
    def __init__(self):
        self.d: dict[tuple[int, int, int], str] = {}

    def set(self, x, y, z, nome, por_cima=True):
        k = (int(x), int(y), int(z))
        if por_cima or k not in self.d:
            self.d[k] = nome


def _sortear(pesos: dict, w):
    nomes = list(pesos)
    p = np.array([float(pesos[n]) for n in nomes])
    c = np.cumsum(p / p.sum())
    return [nomes[min(int(np.searchsorted(c, q, side="right")), len(nomes) - 1)] for q in np.atleast_1d(w)]


def _dilatar(m, r):
    out = m.copy()
    for _ in range(r):
        p = np.pad(out, 1)
        out = out | p[2:, 1:-1] | p[:-2, 1:-1] | p[1:-1, 2:] | p[1:-1, :-2]
    return out


def _dist_luz(aberto, vao, alcance):
    """Distância (em passos de 4 vizinhos, até `alcance`) de cada coluna de vão à coluna aberta ao céu mais perto."""
    d = np.full(vao.shape, alcance + 1, np.int64)
    d[aberto] = 0
    fr = aberto.copy()
    for k in range(1, alcance + 1):
        fr = _dilatar(fr, 1) & vao & (d > k)
        if not fr.any():
            break
        d[fr] = k
        fr = d <= k
    return d


def vida(v, h, cams=None, teto=None, caixa=None, receita=None):
    """As peças da caverna viva no recorte `caixa` = (x0, z0, w, d) locais (padrão: a caixa de todas as câmaras),
    com h = o chão fino [z, x] da vitrine inteira (local). Devolve (lista de Rocha, relatório)."""
    from .vaos import camaras as cams_de, pendurados, teto as teto_de, vao_colunas
    cams = cams_de(v) if cams is None else cams
    teto = teto_de(v) if teto is None else teto
    if not cams:
        return [], {"colunas_de_vao": 0}
    rc = dict(PADRAO)
    rc.update(((getattr(v, "vegetacao", None) or {}).get("chao") or {}).get("caverna") or {})
    rc.update(receita or {})
    if caixa is None:
        xs = [c.center[0] - c.radius[0] for c in cams] + [c.center[0] + c.radius[0] for c in cams]
        zs = [c.center[2] - c.radius[2] for c in cams] + [c.center[2] + c.radius[2] for c in cams]
        x0, z0 = int(min(xs)) - 2, int(min(zs)) - 2
        caixa = (x0, z0, int(max(xs)) + 3 - x0, int(max(zs)) + 3 - z0)
    x0, z0, w, d = caixa
    x0c, z0c = max(x0, 0), max(z0, 0)
    w, d = min(x0 + w, h.shape[1]) - x0c, min(z0 + d, h.shape[0]) - z0c
    x0, z0 = x0c, z0c
    hi = np.ceil(h[z0:z0 + d, x0:x0 + w] - 0.5).astype(np.int64)
    baixo, alto = vao_colunas(cams, teto, x0, z0, w, d)
    vao = (alto >= 0) & (alto < hi - 1) & (baixo < hi)      # vão com rocha em cima (o que fica a céu aberto não é caverna)
    aberto = (alto >= 0) & ~vao
    rel = {"colunas_de_vao": int(vao.sum())}
    if not vao.any():
        return [], rel
    X, Z = np.meshgrid(np.arange(x0, x0 + w), np.arange(z0, z0 + d))
    sem = sum(ord(ch) for ch in v.id) * 7919
    B = _Blocos()
    piso = baixo - 1                                         # o bloco do chão do vão

    # 1. pedra pendurada vira coluna até o piso
    rot, ped = pendurados(hi, baixo, alto)
    # a emenda é uma coluna de verdade (pé e capitel largos), não um poste do tamanho do pedaço: o pedaço solto
    # alargado em 3 blocos dentro do vão, com a beira roída pelo ruído
    emenda = _dilatar(rot > 0, 3) & (alto >= 0) & (alto < hi - 1)
    roido = fbm(X, Z, sem + 12, 5.0, 2)
    perto = _dilatar(rot > 0, 1)
    for j, i in zip(*np.nonzero(emenda)):
        if not perto[j, i] and roido[j, i] < -0.1:
            continue
        for y in range(int(baixo[j, i]), int(alto[j, i]) + 1):
            B.set(X[j, i], y, Z[j, i], "minecraft:stone" if (y + i + j) % 7 else "minecraft:tuff")
    rel["pendurados"] = len(ped)

    # 2. montes e prateleiras no piso (em degraus de 2), não na boca (o chão da frente emenda com o de fora)
    luz = _dist_luz(aberto, alto >= 0, int(rc["boca"]))
    livre = alto - baixo + 1                                 # altura livre do vão
    n1 = fbm(X, Z, sem + 1, 34.0, 2)
    n2 = fbm(X, Z, sem + 2, 11.0, 2)
    # montes largos e baixos (degraus de 1), uma prateleira aqui e ali: nada de cubos soltos
    monte = np.clip((n1 * 2.2 + n2 * 0.35 - 0.25) * float(rc["montes"]), 0, float(rc["montes"]))
    monte = np.floor(monte)
    monte = np.where((luz > 3) & vao & ~emenda, np.minimum(monte, livre - 4), 0).astype(np.int64)
    pisos = list(rc["piso"])
    wp = branco(X * 3 + 1, Z * 5 + 2, sem + 3)
    for j, i in zip(*np.nonzero(monte > 0)):
        nome = _sortear(rc["piso"], wp[j, i])[0]
        for y in range(int(baixo[j, i]), int(baixo[j, i] + monte[j, i])):
            B.set(X[j, i], y, Z[j, i], nome)
    topo_chao = piso + np.maximum(monte, 0)                  # o y do bloco de chão (o primeiro ar fica em +1)

    # 3. poças nas baixadas (fora dos montes, longe da boca): a água no nível do piso
    poca = vao & (monte == 0) & (n1 < np.quantile(n1[vao], float(rc["pocas"]))) & (luz > 6) & ~emenda
    # a poça só onde os 4 vizinhos também são piso no mesmo nível ou poça (senão a água escorre)
    pp = np.pad(poca, 1)
    nivel = np.pad(topo_chao, 1, constant_values=-999)
    ok_viz = np.ones_like(poca)
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        vz = nivel[1 + dj:1 + dj + d, 1 + di:1 + di + w]
        ok_viz &= (vz >= topo_chao) | pp[1 + dj:1 + dj + d, 1 + di:1 + di + w]
    poca &= ok_viz
    for j, i in zip(*np.nonzero(poca)):
        B.set(X[j, i], piso[j, i], Z[j, i], AGUA)
        B.set(X[j, i], piso[j, i] - 1, Z[j, i], "minecraft:clay", por_cima=False)
    rel["pocas"] = int(poca.sum())

    # 4. o chão: manchas por ruído; perto da boca, musgo
    wc = branco(X * 7 + 3, Z * 11 + 5, sem + 4)
    mancha = fbm(X, Z, sem + 5, 9.0, 2)
    chao_nomes = list(rc["chao"])
    for j, i in zip(*np.nonzero(vao & ~poca & ~emenda)):
        if luz[j, i] <= int(rc["boca"]) // 2 and mancha[j, i] > -0.2:
            nome = "minecraft:moss_block"
        else:
            nome = _sortear(rc["chao"], (wc[j, i] * 0.5 + (mancha[j, i] + 1) * 0.25) % 1.0)[0]
        B.set(X[j, i], topo_chao[j, i], Z[j, i], nome)
    # 5. plantas no chão; líquen no fundo
    wv = branco(X * 13 + 7, Z * 17 + 11, sem + 6)
    for j, i in zip(*np.nonzero(vao & ~poca & ~emenda & (livre - monte > 3))):
        y = topo_chao[j, i] + 1
        perto = luz[j, i] <= int(rc["boca"])
        if perto and wv[j, i] < 0.30:
            B.set(X[j, i], y, Z[j, i], _sortear(PLANTAS_BOCA, wv[j, i] / 0.30)[0])
        elif not perto and wv[j, i] < float(rc["liquen"]):
            B.set(X[j, i], y, Z[j, i], LIQUEN)
        elif not perto and wv[j, i] > 0.93:
            B.set(X[j, i], y, Z[j, i], _sortear(PLANTAS_FUNDO, (wv[j, i] - 0.93) / 0.07)[0])

    # 6. o teto: estalactites e trepadeiras com bagas (a luz do fundo)
    wt = branco(X * 19 + 5, Z * 23 + 1, sem + 7)
    ct = branco(X * 29 + 9, Z * 31 + 3, sem + 8)
    for j, i in zip(*np.nonzero(vao & ~emenda & (livre > 8))):
        y = int(alto[j, i])
        if wt[j, i] < float(rc["estalactites"]):
            n = 1 + int(ct[j, i] * 3)
            for k in range(n - 1):
                B.set(X[j, i], y - k, Z[j, i], ESTALACTITE_BASE)
            B.set(X[j, i], y - n + 1, Z[j, i], ESTALACTITE)
        elif wt[j, i] > 1 - float(rc["trepadeiras"]) and luz[j, i] > 4:
            n = 2 + int(ct[j, i] * min(10, (livre[j, i] - 4) * 0.4))
            for k in range(n - 1):
                B.set(X[j, i], y - k, Z[j, i], VINHA)
            B.set(X[j, i], y - n + 1, Z[j, i], VINHA_PONTA)

    # 7. colunas inteiras onde o teto é baixo (um punhado, espalhadas)
    n_col = int(round(float(rc["colunas"]) * vao.sum() / 10000.0))
    cand = np.nonzero(vao & (livre > 10) & (livre < 40) & (luz > 8) & ~emenda)
    rel["colunas"] = 0
    if n_col and len(cand[0]):
        ordem = np.argsort(branco(X[cand] * 37, Z[cand] * 41, sem + 9))
        feitas = []
        for q in ordem:
            j, i = cand[0][q], cand[1][q]
            if any(abs(j - a) + abs(i - b) < 40 for a, b in feitas):
                continue
            feitas.append((j, i))
            cx, cz = X[j, i] + 0.5, Z[j, i] + 0.5
            r0 = 2.5 + 2.5 * float(branco(np.array([j]), np.array([i]), sem + 10)[0])
            j0, j1, i0, i1 = max(j - 8, 0), min(j + 9, d), max(i - 8, 0), min(i + 9, w)
            for jj in range(j0, j1):
                for ii in range(i0, i1):
                    if alto[jj, ii] < 0:
                        continue
                    ys = np.arange(int(baixo[jj, ii]), int(alto[jj, ii]) + 1)
                    t = (ys - baixo[jj, ii]) / max(int(livre[jj, ii]), 1)
                    r = r0 * (1.0 + 0.9 * (np.abs(t - 0.5) * 2) ** 3)       # cintura no meio, pé e capitel largos
                    r = r + 0.8 * fbm(np.full(len(ys), float(X[jj, ii])), Z[jj, ii] + ys * 3.0, sem + 11, 4.0, 1)
                    dentro_ = (X[jj, ii] + 0.5 - cx) ** 2 + (Z[jj, ii] + 0.5 - cz) ** 2 < r * r
                    for y in ys[dentro_]:
                        B.set(X[jj, ii], y, Z[jj, ii], "minecraft:dripstone_block" if (y + ii) % 5 else "minecraft:tuff")
            if len(feitas) >= n_col:
                break
        rel["colunas"] = len(feitas)

    # em ladrilhos de 64 x 64: uma Rocha (peça) por ladrilho
    por: dict[tuple[int, int], list] = {}
    for (x, y, z), nome in B.d.items():
        por.setdefault((x // LADO, z // LADO), []).append((x, y, z, nome))
    out = []
    for (tx, tz), bl in sorted(por.items()):
        nomes = sorted({b[3] for b in bl})
        ix = {n: k for k, n in enumerate(nomes)}
        a = np.array([(b[0], b[1], b[2], ix[b[3]]) for b in bl], np.int64)
        out.append(Rocha(f"caverna_{tx}_{tz}", a[:, 0], a[:, 1], a[:, 2], nomes, a[:, 3]))
    rel["blocos"] = int(sum(len(r) for r in out))
    return out, rel
