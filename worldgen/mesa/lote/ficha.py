"""A ficha do lugar (E4b, MESA_LOTE.md seção 3, passo 3): tudo o que o agente precisa para "enxergar" o lote sem
adivinhar. Determinística: sai do lugar guardado (out/terreno/lugar/<vitrine>, o chão final do último `mesa terreno` ou
`mesa construir`) e dos ladrilhos do olho de região.

  python -m mesa lote <id> ficha     -> out/lotes/<id>/ficha.md, ficha.json, cima.png, iso.png, ficha.html

O que entra (o lote e uma margem de MARGEM blocos em volta):
- a altura de cada coluna (ficha.json, `alturas`, linha a linha), a declividade, a queda geral do terreno;
- os patamares naturais (onde dá para assentar sem corte grande) e os barrancos;
- a água (nível, profundidade, margem, a que distância e para que lado);
- o chão por área e as árvores que já estão lá;
- por onde chegam as estradas e trilhas, o que há em volta (outras obras, lotes) e de onde se vê o lote;
- as partes do lote (o que o usuário rabiscou dentro: dicas, não ordens);
- imagens: o recorte de cima e o isométrico do olho de região, com curvas de nível e a grade de coordenadas.
"""

from __future__ import annotations

import html
import json
import math
from collections import Counter, deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..dados import partes_do_lote, ponto_da_marca, dentro_poligono

MARGEM = 24            # blocos em volta do lote
PASSO_CURVA = 5        # curva de nível grossa a cada tantos blocos (a fina é a cada 1)
VIZINHANCA = 128       # o que há em volta: até tantos blocos do centro do lote
RUMOS = ["leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste", "norte", "nordeste"]
COR = {"lote": (214, 92, 255), "agua": (40, 110, 230), "parte": (255, 90, 54), "grade": (255, 255, 255),
       "curva": (40, 30, 20), "patamar": (255, 216, 74), "barranco": (200, 60, 40), "estrada": (194, 143, 85)}
COR_CLASSE = {"plantacao": (226, 189, 63), "pasto": (155, 224, 90), "bosque": (46, 155, 69),
              "praca": (216, 208, 189), "cerca": (138, 96, 53), "muro": (168, 168, 168), "trilha": (239, 210, 154),
              "estrada": (194, 143, 85), "rio": (63, 149, 239)}


def rumo(dx: float, dz: float) -> str:
    """Para que lado (x leste, z sul)."""
    if abs(dx) < 1e-9 and abs(dz) < 1e-9:
        return "aqui"
    return RUMOS[int(round(math.degrees(math.atan2(dz, dx)) / 45.0)) % 8]


def _dist_poligono(px, pz, pts) -> float:
    """Distância de um ponto ao polígono (0 dentro)."""
    if dentro_poligono(px, pz, pts):
        return 0.0
    d = 1e18
    n = len(pts)
    for i in range(n):
        ax, az = pts[i - 1]
        bx, bz = pts[i]
        vx, vz = bx - ax, bz - az
        L = vx * vx + vz * vz
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / L))
        d = min(d, math.hypot(px - ax - t * vx, pz - az - t * vz))
    return d


def _amostras(pts, passo=1.0):
    p = np.asarray(pts, dtype=np.float64)
    if len(p) < 2:
        return [tuple(p[0])] if len(p) else []
    seg = np.hypot(*np.diff(p, axis=0).T)
    L = np.concatenate([[0.0], np.cumsum(seg)])
    a = np.arange(0.0, L[-1] + 1e-9, passo)
    return list(zip(np.interp(a, L, p[:, 0]), np.interp(a, L, p[:, 1])))


def _janela(a: np.ndarray, r: int, fn) -> np.ndarray:
    """max ou min numa janela (2r+1)² (borda repetida)."""
    p = np.pad(a, r, mode="edge")
    h, w = a.shape
    out = None
    for dz in range(2 * r + 1):
        for dx in range(2 * r + 1):
            s = p[dz:dz + h, dx:dx + w]
            out = s.copy() if out is None else fn(out, s)
    return out


def _componentes(ok: np.ndarray, vale=None, ordem=None) -> list[list[tuple[int, int]]]:
    """Grupos ligados de 4 das células `ok`. vale(semente, vizinho) -> bool restringe o crescimento."""
    h, w = ok.shape
    visto = np.zeros_like(ok)
    out = []
    celulas = ordem if ordem is not None else zip(*np.nonzero(ok))
    for z, x in celulas:
        if visto[z, x] or not ok[z, x]:
            continue
        semente = (z, x)
        fila = deque([semente])
        visto[z, x] = True
        comp = []
        while fila:
            cz, cx = fila.popleft()
            comp.append((cz, cx))
            for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                nz, nx = cz + dz, cx + dx
                if 0 <= nz < h and 0 <= nx < w and ok[nz, nx] and not visto[nz, nx] and \
                        (vale is None or vale(semente, (nz, nx))):
                    visto[nz, nx] = True
                    fila.append((nz, nx))
        out.append(comp)
    return out


# ------------------------------------------------------------------ os dados

class Recorte:
    """O lote e a margem em volta, em grades locais ao recorte ([z, x], (0, 0) = (x0, z0) da vitrine)."""

    def __init__(self, c, lote: dict, margem: int = MARGEM):
        from ..terreno.marcas import mascara_poligono
        tz, tx = c.y.shape
        p = np.asarray(lote["pontos"], dtype=np.float64)
        self.x0 = max(int(p[:, 0].min()) - margem, 0)
        self.z0 = max(int(p[:, 1].min()) - margem, 0)
        self.x1 = min(int(p[:, 0].max()) + margem + 1, tx)
        self.z1 = min(int(p[:, 1].max()) + margem + 1, tz)
        sl = (slice(self.z0, self.z1), slice(self.x0, self.x1))
        self.sl = sl
        self.Y = c.y[sl].astype(np.int64)
        self.W = c.agua[sl].astype(np.int64)
        self.mol = self.W > self.Y
        self.S = np.where(self.mol, self.W, self.Y)            # a superfície vista
        self.lote = mascara_poligono(self.Y.shape, (p - [self.x0, self.z0]).tolist())
        self.h, self.w = self.Y.shape

    def vit(self, z, x):
        return int(x + self.x0), int(z + self.z0)


def dados(v, lote: dict, c, arv, pecas, meta) -> dict:
    """A ficha em dicionário (o ficha.json)."""
    R = Recorte(c, lote)
    Y, mol, L = R.Y, R.mol, R.lote
    seco_lote = L & ~mol
    cz, cx = np.nonzero(L)
    centro = (float(cx.mean() + R.x0 + 0.5), float(cz.mean() + R.z0 + 0.5)) if len(cx) else \
        tuple(np.asarray(lote["pontos"], float).mean(0))
    o = v.config["origem_mundo"]
    out = {"lote": lote["id"], "programa": lote.get("texto") or "", "etapa": lote.get("etapa", "rabisco"),
           "lugar_guardado": {"quando": meta.get("quando"), "comando": meta.get("comando")},
           "contorno": lote["pontos"], "centro": [round(centro[0]), round(centro[1])],
           "centro_mundo": [round(centro[0]) + o["x"], round(centro[1]) + o["z"]],
           "recorte": {"x0": R.x0, "z0": R.z0, "x1": R.x1 - 1, "z1": R.z1 - 1, "margem": MARGEM},
           "area": int(L.sum()), "caixa": [int(cx.min() + R.x0), int(cz.min() + R.z0), int(cx.max() + R.x0),
                                           int(cz.max() + R.z0)] if len(cx) else None}

    # relevo
    ys = Y[seco_lote] if seco_lote.any() else Y[L]
    out["alturas_lote"] = {"min": int(ys.min()), "max": int(ys.max()), "mediana": int(np.median(ys)),
                           "p10": int(np.percentile(ys, 10)), "p90": int(np.percentile(ys, 90))}
    pd = np.pad(Y, 1, mode="edge")
    decl = np.max(np.abs(np.stack([pd[1:-1, 2:], pd[1:-1, :-2], pd[2:, 1:-1], pd[:-2, 1:-1]]) - Y), axis=0)
    decl = np.where(mol, 0, decl)
    classes = {"plano (0)": int((decl[L] == 0).sum()), "suave (1)": int((decl[L] == 1).sum()),
               "forte (2-3)": int(((decl[L] >= 2) & (decl[L] <= 3)).sum()),
               "barranco (4+)": int((decl[L] >= 4).sum())}
    out["declividade_lote"] = classes
    if seco_lote.sum() >= 3:
        zz, xx = np.nonzero(seco_lote)
        A = np.c_[xx, zz, np.ones(len(xx))]
        (a, b, _), *_ = np.linalg.lstsq(A, Y[seco_lote].astype(float), rcond=None)
        g = math.hypot(a, b)
        out["queda"] = {"blocos_a_cada_10": round(10 * g, 1), "para": rumo(-a, -b) if g > 0.02 else "plano",
                        "texto": (f"o chão cai {10 * g:.1f} blocos a cada 10 para o {rumo(-a, -b)}" if g > 0.02
                                  else "o chão é praticamente plano")}
    # patamares: células planas (5x5 com desnível <= 2) que crescem a partir das alturas mais comuns, sem passar
    # de 1 bloco da semente
    rng5 = _janela(Y, 2, np.maximum) - _janela(Y, 2, np.minimum)
    plano = (rng5 <= 2) & ~mol
    freq = Counter(Y[plano & L].tolist())
    ordem = sorted(zip(*np.nonzero(plano)), key=lambda q: (-freq.get(int(Y[q]), 0), q))
    pats = []
    for comp in _componentes(plano, lambda s, n: abs(int(Y[n]) - int(Y[s])) <= 1, ordem):
        dentro = sum(1 for q in comp if L[q])
        if len(comp) < 20 or dentro < 12:
            continue
        zs = np.array([q[0] for q in comp])
        xs = np.array([q[1] for q in comp])
        yv = Y[zs, xs]
        pats.append({"y": int(np.median(yv)), "y_de": int(yv.min()), "y_ate": int(yv.max()), "area": len(comp),
                     "dentro_do_lote": dentro, "centro": [int(xs.mean() + R.x0), int(zs.mean() + R.z0)],
                     "caixa": [int(xs.min() + R.x0), int(zs.min() + R.z0), int(xs.max() + R.x0),
                               int(zs.max() + R.z0)]})
    pats.sort(key=lambda p: -p["dentro_do_lote"])
    for i, p in enumerate(pats[:12]):
        p["nome"] = f"P{i + 1}"
    out["patamares"] = pats[:12]
    barr = []
    for comp in _componentes((decl >= 3) & ~mol):
        if len(comp) < 6:
            continue
        zs = np.array([q[0] for q in comp])
        xs = np.array([q[1] for q in comp])
        z0, z1 = max(zs.min() - 1, 0), min(zs.max() + 2, R.h)
        x0, x1 = max(xs.min() - 1, 0), min(xs.max() + 2, R.w)
        barr.append({"colunas": len(comp), "centro": [int(xs.mean() + R.x0), int(zs.mean() + R.z0)],
                     "desnivel": int(Y[z0:z1, x0:x1].max() - Y[z0:z1, x0:x1].min()),
                     "dentro_do_lote": int(sum(1 for q in comp if L[q]))})
    barr.sort(key=lambda b: -b["colunas"])
    out["barrancos"] = barr[:10]

    # água
    ag = {"colunas_no_recorte": int(mol.sum()), "colunas_no_lote": int((mol & L).sum())}
    if mol.any():
        niveis = Counter(R.W[mol].tolist())
        ag["niveis"] = [{"y": int(k), "colunas": n} for k, n in niveis.most_common(4)]
        ag["profundidade_max"] = int((R.W - R.Y)[mol].max())
    if L.any():
        dist_l = c.dist_agua[R.sl][L]
        i = int(np.argmin(dist_l))
        d = int(dist_l[i])
        lz, lx = cz[i], cx[i]
        ag["distancia_do_lote"] = d
        if mol.any():
            wz, wx = np.nonzero(mol)
            j = int(np.argmin((wz - lz) ** 2 + (wx - lx) ** 2))
            ag["mais_perto"] = {"ponto_do_lote": list(R.vit(lz, lx)), "agua": list(R.vit(wz[j], wx[j])),
                                "para": rumo(wx[j] - lx, wz[j] - lz), "nivel": int(R.W[wz[j], wx[j]])}
        if c.margem is not None and c.margens:
            k = int(c.margem[R.sl][L][i])
            if 0 < k < len(c.margens) and c.margens[k]:
                ag["margem"] = c.margens[k]
    out["agua"] = ag

    # chão
    tipos = Counter(c.tipos[int(t)] for t in c.tipo[R.sl][L].tolist()) if L.any() else Counter()
    out["chao_por_area"] = [{"tipo": k, "colunas": n} for k, n in tipos.most_common()]
    topos = Counter(c.paleta[int(t)].split(":")[-1] for t in c.topo[R.sl][L & ~mol].tolist())
    out["bloco_de_cima"] = [{"bloco": k, "colunas": n} for k, n in topos.most_common(6)]

    # árvores
    arvs = []
    for a in (arv.plantadas if arv is not None else []):
        if R.x0 <= a.x < R.x1 and R.z0 <= a.z < R.z1:
            t = arv.variantes[a.especie][a.variante]
            (_, ty0, _), (_, ty1, _) = t.bounds()
            arvs.append({"especie": a.especie, "x": a.x, "z": a.z, "y_chao": a.y, "altura": int(ty1 + 1),
                         "dentro": bool(L[a.z - R.z0, a.x - R.x0]), "grupo": a.grupo})
    out["arvores"] = arvs

    # estradas e trilhas que chegam
    from ..dados import lotes as _lotes
    pts_lote = lote["pontos"]
    partes = partes_do_lote(lote, v.marcas)
    ids_partes = {p["id"] for p in partes}
    estradas = []
    for m in v.marcas:
        if m.get("tipo") != "linha" or m.get("classe") not in ("estrada", "trilha") or m["id"] in ids_partes \
                or m.get("estado") not in ("aceita", "feita"):
            continue
        am = _amostras(m["pontos"], 1.0)
        ds = [_dist_poligono(x + 0.5, z + 0.5, pts_lote) for x, z in am]
        k = int(np.argmin(ds))
        if ds[k] > 64:
            continue
        e = {"id": m["id"], "classe": m["classe"], "estado": m.get("estado"), "distancia": round(ds[k], 1),
             "ponto_mais_perto": [int(am[k][0]), int(am[k][1])],
             "lado": rumo(am[k][0] - centro[0], am[k][1] - centro[1])}
        entra = [[int(am[i][0]), int(am[i][1])] for i in range(1, len(am)) if (ds[i] == 0) != (ds[i - 1] == 0)]
        if entra:
            e["cruza_o_lote_em"] = entra
        estradas.append(e)
    estradas.sort(key=lambda e: e["distancia"])
    out["estradas"] = estradas
    nomes_estrada = [n for n in c.tipos if "estrada" in n or "trilha" in n]
    if nomes_estrada:
        idx = [c.tipos.index(n) for n in nomes_estrada]
        out["chao_de_estrada_no_recorte"] = int(np.isin(c.tipo[R.sl], idx).sum())

    # em volta
    volta = []
    for m in v.marcas:
        if m is lote or m["id"] in ids_partes or m.get("estado") == "descartada":
            continue
        if m.get("tipo") == "linha":
            continue
        px, pz = ponto_da_marca(m)
        d = math.hypot(px - centro[0], pz - centro[1])
        if d > VIZINHANCA:
            continue
        oque = ("lote: " + (m.get("texto") or "")[:60]) if m.get("classe") == "lote" else \
            m["alvo"].split(":")[1] if m.get("tipo") == "posicao" else \
            f"{m.get('classe') or m['tipo']}" + (f": {m['texto'][:60]}" if m.get("texto") else "")
        volta.append({"id": m["id"], "o_que": oque, "autor": m.get("autor"), "estado": m.get("estado"),
                      "distancia": round(d), "para": rumo(px - centro[0], pz - centro[1])})
    volta.sort(key=lambda x: x["distancia"])
    out["em_volta"] = volta[:20]
    out["pecas_no_recorte"] = sorted({nome for nome, bl in pecas
                                      if any(R.x0 <= x < R.x1 and R.z0 <= z < R.z1 for (x, _, z) in list(bl)[:4000])})

    # de onde se vê
    out["vistas"] = _vistas(c, centro, v, estradas_marcas=[m for m in v.marcas if m.get("tipo") == "linha" and
                                                           m.get("classe") in ("estrada", "trilha") and
                                                           m.get("estado") in ("aceita", "feita")])

    # as partes (dicas do usuário e propostas sobre o lote)
    out["partes"] = [{"id": p["id"], "tipo": p["tipo"], "classe": p.get("classe"), "texto": p.get("texto"),
                      "autor": p.get("autor"), "estado": p.get("estado"),
                      "ponto": [int(q) for q in ponto_da_marca(p)],
                      **({"alvo": p["alvo"]} if p.get("alvo") else {}),
                      "pontos": p["pontos"]} for p in partes]
    # as alturas (y do chão; água: o nível com um ~) linha a linha, para o agente ler o que quiser
    out["alturas"] = {"x0": R.x0, "z0": R.z0, "linhas": [
        " ".join((f"~{R.W[z, x]}" if mol[z, x] else str(Y[z, x])) for x in range(R.w)) for z in range(R.h)]}
    # R3 do relevo: há patamar bom, ou o lote pede o /relevo? E o que já mexe (ou vai mexer) no chão dele
    from ..relevo.integracao import assentar, relevo_no_lote
    out["assentar"] = assentar(out)
    out["relevo_no_lote"] = relevo_no_lote(v, lote)
    return out


def _vistas(c, centro, v, estradas_marcas) -> list[dict]:
    """De onde se vê o lote: pontos das estradas até 160 blocos e os altos em volta, com linha de visada livre
    (olho a 1,6 acima do chão até 2 acima do chão no centro do lote)."""
    tz, tx = c.y.shape
    S = np.where(c.agua > c.y, c.agua, c.y)
    cx, cz = centro
    alvo_y = S[int(cz), int(cx)] + 2.0
    cand = []
    for m in estradas_marcas:
        for x, z in _amostras(m["pontos"], 8.0):
            d = math.hypot(x - cx, z - cz)
            if 24 <= d <= 160:
                cand.append((x, z, f"{m['classe']} {m['id']}"))
    # altos: o mais alto de cada quadra de 24 até 120 blocos
    x0, x1 = max(int(cx) - 120, 0), min(int(cx) + 121, tx)
    z0, z1 = max(int(cz) - 120, 0), min(int(cz) + 121, tz)
    altos = []
    for qz in range(z0, z1, 24):
        for qx in range(x0, x1, 24):
            bl = S[qz:min(qz + 24, z1), qx:min(qx + 24, x1)]
            k = np.unravel_index(int(np.argmax(bl)), bl.shape)
            x, z = qx + k[1], qz + k[0]
            if math.hypot(x - cx, z - cz) >= 32:
                altos.append((int(bl[k]), x, z))
    altos.sort(reverse=True)
    for _, x, z in altos[:6]:
        cand.append((x, z, "alto"))
    out = []
    for x, z, de in cand:
        olho = S[int(z), int(x)] + 1.6
        d = math.hypot(x - cx, z - cz)
        n = int(d)
        livre = True
        for k in range(1, max(n - 3, 1)):
            t = k / n
            px, pz = x + (cx - x) * t, z + (cz - z) * t
            if S[int(pz), int(px)] + 0.5 > olho + (alvo_y - olho) * t:
                livre = False
                break
        if livre:
            out.append({"de": de, "ponto": [int(x), int(z)], "distancia": round(d), "lado": rumo(x - cx, z - cz),
                        "altura_relativa": int(olho - 1.6 - (alvo_y - 2))})
    # um por lado e tipo, os mais perto
    vistos, fim = set(), []
    for o in sorted(out, key=lambda o: o["distancia"]):
        k = (o["lado"], o["de"] == "alto")
        if k in vistos:
            continue
        vistos.add(k)
        fim.append(o)
    return fim[:10]


# ------------------------------------------------------------------ texto

def texto(f: dict) -> str:
    """A ficha em markdown (para o agente e para a página)."""
    L = [f"# Ficha do lugar: lote {f['lote']}", ""]
    L.append(f"**Programa:** {f['programa'] or '(o usuário ainda não escreveu)'}  ")
    L.append(f"**Etapa:** {f['etapa']}  ")
    cx = f["caixa"]
    L.append(f"**Área:** {f['area']} colunas; caixa local x {cx[0]}..{cx[2]}, z {cx[1]}..{cx[3]} "
             f"({cx[2] - cx[0] + 1} x {cx[3] - cx[1] + 1}); centro local {f['centro']}, mundo {f['centro_mundo']}  ")
    L.append(f"**Lugar guardado:** {f['lugar_guardado']['quando']} ({f['lugar_guardado']['comando']})")
    L += ["", "## Relevo", ""]
    a = f["alturas_lote"]
    L.append(f"- chão do lote de y {a['min']} a {a['max']} (mediana {a['mediana']}; 80% entre {a['p10']} e {a['p90']})")
    if f.get("queda"):
        L.append(f"- {f['queda']['texto']}")
    L.append("- declividade (colunas): " + ", ".join(f"{k} {n}" for k, n in f["declividade_lote"].items()))
    if f["patamares"]:
        L.append("- patamares naturais (onde dá para assentar sem corte grande):")
        for p in f["patamares"]:
            c = p["caixa"]
            L.append(f"  - **{p['nome']}** y {p['y']} ({p['y_de']}..{p['y_ate']}): {p['area']} colunas, "
                     f"{p['dentro_do_lote']} dentro do lote; centro {p['centro']}, caixa x {c[0]}..{c[2]} "
                     f"z {c[1]}..{c[3]} ({c[2] - c[0] + 1} x {c[3] - c[1] + 1})")
    else:
        L.append("- nenhum patamar natural grande: a obra vai precisar de patamar, estacas ou degraus")
    for b in f["barrancos"]:
        L.append(f"- barranco: {b['colunas']} colunas em {b['centro']}, desnível {b['desnivel']}"
                 f"{' (dentro do lote)' if b['dentro_do_lote'] else ''}")
    if f.get("assentar"):
        from ..relevo.integracao import texto_relevo
        L += ["", "## Assentar e relevo proposto", ""] + texto_relevo(f["relevo_no_lote"], f["assentar"])
    L += ["", "## Água", ""]
    ag = f["agua"]
    if ag.get("niveis"):
        L.append(f"- {ag['colunas_no_recorte']} colunas de água no recorte, {ag['colunas_no_lote']} dentro do lote; "
                 f"níveis: " + ", ".join(f"y {n['y']} ({n['colunas']})" for n in ag["niveis"]) +
                 f"; profundidade máxima {ag['profundidade_max']}")
    if ag.get("mais_perto"):
        mp = ag["mais_perto"]
        L.append(f"- a água mais perto fica a {ag.get('distancia_do_lote')} blocos do lote, para o {mp['para']} "
                 f"(do ponto {mp['ponto_do_lote']} até {mp['agua']}, nível y {mp['nivel']})"
                 + (f"; margem: {ag['margem']}" if ag.get("margem") else ""))
    elif "distancia_do_lote" in ag:
        L.append(f"- sem água no recorte; a mais perto a {ag['distancia_do_lote']} blocos"
                 + (f" ({ag['margem']})" if ag.get("margem") else ""))
    L += ["", "## Chão e árvores", ""]
    L.append("- chão por área: " + (", ".join(f"{t['tipo']} {t['colunas']}" for t in f["chao_por_area"]) or "—"))
    L.append("- bloco de cima: " + (", ".join(f"{t['bloco']} {t['colunas']}" for t in f["bloco_de_cima"]) or "—"))
    if f["arvores"]:
        esp = Counter(a["especie"] for a in f["arvores"])
        dentro = [a for a in f["arvores"] if a["dentro"]]
        L.append(f"- {len(f['arvores'])} árvore(s) no recorte (" + ", ".join(f"{k} {n}" for k, n in esp.items())
                 + f"), {len(dentro)} dentro do lote:")
        for a in sorted(f["arvores"], key=lambda a: not a["dentro"])[:16]:
            L.append(f"  - {a['especie']} em ({a['x']}, {a['z']}), {a['altura']} de altura"
                     f"{', dentro' if a['dentro'] else ''}")
    else:
        L.append("- nenhuma árvore no recorte")
    L += ["", "## Em volta", ""]
    for e in f["estradas"]:
        L.append(f"- {e['classe']} {e['id']} ({e['estado']}): a {e['distancia']} blocos, do lado {e['lado']}, "
                 f"ponto mais perto {e['ponto_mais_perto']}"
                 + (f"; cruza o contorno em {e['cruza_o_lote_em']}" if e.get("cruza_o_lote_em") else ""))
    if not f["estradas"]:
        L.append("- nenhuma estrada ou trilha marcada até 64 blocos (a obra pode pedir uma)")
    for o in f["em_volta"]:
        L.append(f"- {o['id']} {o['o_que']} ({o['autor']}, {o['estado']}): {o['distancia']} blocos para o {o['para']}")
    if f["pecas_no_recorte"]:
        L.append("- já construído no recorte: " + ", ".join(f["pecas_no_recorte"]))
    L += ["", "## De onde se vê o lote", ""]
    for o in f["vistas"]:
        de = "do alto" if o["de"] == "alto" else f"da {o['de']}"
        L.append(f"- {de} em {o['ponto']}: {o['distancia']} blocos, lado {o['lado']}, "
                 f"{'+' if o['altura_relativa'] >= 0 else ''}{o['altura_relativa']} em relação ao lote")
    if not f["vistas"]:
        L.append("- de nenhum ponto testado (o lote fica escondido)")
    L += ["", "## Partes do lote (dicas, não ordens)", ""]
    for p in f["partes"]:
        L.append(f"- {p['id']} {p['tipo']}{' ' + p['classe'] if p.get('classe') else ''}"
                 f"{' -> ' + p['alvo'] if p.get('alvo') else ''} em {p['ponto']} ({p['autor']}, {p['estado']})"
                 + (f": \"{p['texto']}\"" if p.get("texto") else ""))
    if not f["partes"]:
        L.append("- nenhuma: só o programa")
    r = f["recorte"]
    L += ["", "## Alturas", "",
          f"No ficha.json, `alturas.linhas`: uma linha por z (de {r['z0']} a {r['z1']}), uma coluna por x (de "
          f"{r['x0']} a {r['x1']}); o número é o y do bloco de cima; `~y` é água com a superfície em y.", ""]
    return "\n".join(L)


# ------------------------------------------------------------------ imagens

def _fonte(tam):
    from ..olho.folha import _fonte as f
    return f(tam)


def _poligono(d: ImageDraw.ImageDraw, pts, larg_fora=7, larg_dentro=3, cor=COR["lote"]):
    d.line(pts + [pts[0]], fill=cor, width=larg_fora, joint="curve")
    d.line(pts + [pts[0]], fill=(30, 30, 30), width=larg_dentro, joint="curve")


def imagem_cima(f: dict, R: Recorte, regiao: Path | None, destino: Path) -> Path:
    """O recorte visto de cima, k px por bloco, com curvas de nível, água, grade, lote, partes e patamares."""
    k = int(max(4, min(10, 1100 // max(R.w, R.h))))
    base = None
    if regiao is not None and (regiao / "cima.jpg").exists():
        im = Image.open(regiao / "cima.jpg")
        if im.size == (R.x1 if False else im.size[0], im.size[1]):
            base = im.crop((R.x0, R.z0, R.x1, R.z1))
    if base is None:                                  # sem o olho: sombra do relevo
        from ..terreno.mapa import _sombra
        sh = _sombra(R.S.astype(np.float64))
        g = np.clip(90 + 140 * sh, 0, 255).astype(np.uint8)
        rgb = np.stack([g, g, g], -1)
        rgb[R.mol] = (70, 120, 200)
        base = Image.fromarray(rgb)
    base = base.resize((R.w * k, R.h * k), Image.NEAREST).convert("RGBA")
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    S = R.S
    # curvas: a borda entre colunas de alturas diferentes (fina a cada 1, grossa a cada PASSO_CURVA)
    for z in range(R.h):
        for x in range(R.w):
            for dx, dz in ((1, 0), (0, 1)):
                nx, nz = x + dx, z + dz
                if nx >= R.w or nz >= R.h:
                    continue
                if R.mol[z, x] != R.mol[nz, nx]:
                    cor, lw = COR["agua"] + (255,), 2
                elif S[z, x] != S[nz, nx] and not R.mol[z, x]:
                    grossa = S[z, x] // PASSO_CURVA != S[nz, nx] // PASSO_CURVA
                    cor, lw = (COR["curva"] + ((230,) if grossa else (90,))), (2 if grossa else 1)
                else:
                    continue
                if dx:
                    d.line([(nx * k, z * k), (nx * k, (z + 1) * k)], fill=cor, width=lw)
                else:
                    d.line([(x * k, nz * k), ((x + 1) * k, nz * k)], fill=cor, width=lw)
    # grade a cada 8 (a cada 16 mais forte)
    for gx in range((R.x0 + 7) // 8 * 8, R.x1, 8):
        a = 110 if gx % 16 == 0 else 45
        d.line([((gx - R.x0) * k, 0), ((gx - R.x0) * k, R.h * k)], fill=COR["grade"] + (a,), width=1)
    for gz in range((R.z0 + 7) // 8 * 8, R.z1, 8):
        a = 110 if gz % 16 == 0 else 45
        d.line([(0, (gz - R.z0) * k), (R.w * k, (gz - R.z0) * k)], fill=COR["grade"] + (a,), width=1)
    # altura nos cruzamentos da grade de 16
    fp = _fonte(11)
    for gx in range((R.x0 + 15) // 16 * 16, R.x1, 16):
        for gz in range((R.z0 + 15) // 16 * 16, R.z1, 16):
            x, z = gx - R.x0, gz - R.z0
            t = f"~{R.W[z, x]}" if R.mol[z, x] else str(R.Y[z, x])
            d.text((x * k + 3, z * k + 1), t, fill=(255, 255, 255, 230), font=fp, stroke_width=2,
                   stroke_fill=(0, 0, 0, 200))
    _desenha_marcas(d, f, lambda X, Z: ((X - R.x0) * k, (Z - R.z0) * k), k)
    out = Image.alpha_composite(base, ov).convert("RGB")
    # margens com as coordenadas locais
    ml, mt, mb = 44, 22, 26
    fim = Image.new("RGB", (out.width + ml + 8, out.height + mt + mb), (24, 26, 32))
    fim.paste(out, (ml, mt))
    d2 = ImageDraw.Draw(fim)
    for gx in range((R.x0 + 15) // 16 * 16, R.x1, 16):
        d2.text((ml + (gx - R.x0) * k - 10, 4), f"x{gx}", fill=(220, 220, 220), font=fp)
    for gz in range((R.z0 + 15) // 16 * 16, R.z1, 16):
        d2.text((2, mt + (gz - R.z0) * k - 6), f"z{gz}", fill=(220, 220, 220), font=fp)
    d2.text((ml, out.height + mt + 6), f"lote {f['lote']} de cima · norte para cima · {k} px por bloco · "
            f"curva fina a cada 1 bloco, grossa a cada {PASSO_CURVA} · números: y do chão (~ água)",
            fill=(200, 200, 200), font=fp)
    destino.parent.mkdir(parents=True, exist_ok=True)
    fim.save(destino)
    return destino


def _desenha_marcas(d, f, P, k=1.0, iso=False):
    """Lote, partes e patamares sobre o recorte. P(X, Z) -> px (X, Z contínuos, em blocos da vitrine)."""
    fp = _fonte(12)
    pts = [P(x + 0.5, z + 0.5) for x, z in f["contorno"]]
    if iso:                                       # no isométrico a aresta segue o relevo
        pts = []
        cont = f["contorno"]
        for i in range(len(cont)):
            for X, Z in _amostras([cont[i], cont[(i + 1) % len(cont)]], 1.0)[:-1] or [cont[i]]:
                pts.append(P(X + 0.5, Z + 0.5))
    _poligono(d, pts)
    for p in f["partes"]:
        cor = COR_CLASSE.get(p.get("classe") or "", COR["parte"])
        if p["tipo"] == "area":
            q = [P(x + 0.5, z + 0.5) for x, z in p["pontos"]]
            d.line(q + [q[0]], fill=cor + (255,), width=3)
        elif p["tipo"] == "linha":
            q = [P(x + 0.5, z + 0.5) for x, z in p["pontos"]]
            d.line(q, fill=cor + (255,), width=3)
        x, y = P(p["ponto"][0], p["ponto"][1])
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=COR["parte"] + (255,), outline=(0, 0, 0, 255))
        rot = p["id"] + (": " + p["texto"][:40] if p.get("texto") else f" {p.get('classe') or p['tipo']}")
        d.text((x + 8, y - 8), rot, fill=(255, 255, 255, 255), font=fp, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    for p in f["patamares"]:
        x, y = P(p["centro"][0] + 0.5, p["centro"][1] + 0.5)
        d.text((x - 12, y - 8), f"{p['nome']} y{p['y']}", fill=COR["patamar"] + (255,), font=fp, stroke_width=2,
               stroke_fill=(0, 0, 0, 255))
    for a in f["arvores"]:
        x, y = P(a["x"] + 0.5, a["z"] + 0.5)
        r = max(2, k * 0.4)
        d.ellipse([x - r, y - r, x + r, y + r], outline=(20, 60, 20, 255), width=2)


def imagem_iso(f: dict, R: Recorte, regiao: Path, destino: Path) -> Path | None:
    """O recorte do olho de região (isométrico, câmera a sudeste) com o lote, as partes, a grade e as curvas."""
    info_p = regiao / "info.json"
    if not info_p.exists():
        return None
    info = json.loads(info_p.read_text(encoding="utf-8"))
    P_ = info["proj"]
    A, B, C, du, dv = P_["A"], P_["B"], P_["C"], P_["du"], P_["dv"]
    Sv = R.S

    def sup(X, Z):
        x = int(min(max(math.floor(X) - R.x0, 0), R.w - 1))
        z = int(min(max(math.floor(Z) - R.z0, 0), R.h - 1))
        return Sv[z, x] + 1

    def proj(X, Z, Yv=None):
        if Yv is None:
            Yv = sup(X, Z)
        return A * (X - Z) + du, B * (X + Z) - C * Yv + dv

    us, vs = [], []
    for X, Z in ((R.x0, R.z0), (R.x1, R.z0), (R.x0, R.z1), (R.x1, R.z1)):
        u, v = proj(X, Z, 0)
        us.append(u)
        vs.append(v)
    u0, u1 = int(min(us)) - 8, int(max(us)) + 8
    v0 = int(min(vs) - C * (int(Sv.max()) + 1 + 14)) - 8
    v1 = int(max(vs) - C * (int(Sv.min()) + 1) + 24)
    u0, v0 = max(u0, 0), max(v0, 0)
    u1, v1 = min(u1, info["largura"]), min(v1, info["altura"])
    lado = info["lado"]
    img = Image.new("RGB", (u1 - u0, v1 - v0), (186, 208, 230))
    for ty in range(v0 // lado, (v1 - 1) // lado + 1):
        for tx in range(u0 // lado, (u1 - 1) // lado + 1):
            p = regiao / "0" / f"{tx}_{ty}.jpg"
            if p.exists():
                img.paste(Image.open(p), (tx * lado - u0, ty * lado - v0))
    img = img.convert("RGBA")
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def P(X, Z, Yv=None):
        u, v = proj(X, Z, Yv)
        return u - u0, v - v0

    # curvas grossas (a cada PASSO_CURVA) na quina de cima do degrau
    for z in range(R.h):
        for x in range(R.w):
            for dx, dz in ((1, 0), (0, 1)):
                nx, nz = x + dx, z + dz
                if nx >= R.w or nz >= R.h or R.mol[z, x] or R.mol[nz, nx]:
                    continue
                a, b = Sv[z, x], Sv[nz, nx]
                if a // PASSO_CURVA == b // PASSO_CURVA:
                    continue
                Yv = max(a, b) + 1
                X, Z = x + R.x0, z + R.z0
                seg = [(X + 1, Z), (X + 1, Z + 1)] if dx else [(X, Z + 1), (X + 1, Z + 1)]
                d.line([P(sx, sz, Yv) for sx, sz in seg], fill=COR["curva"] + (200,), width=2)
    # grade a cada 16, deitada no relevo
    fp = _fonte(12)
    for gx in range((R.x0 + 15) // 16 * 16, R.x1, 16):
        q = [P(gx, Z) for Z in np.arange(R.z0, R.z1, 1.0)]
        d.line(q, fill=(255, 255, 255, 120), width=1)
        d.text(q[-1], f"x{gx}", fill=(255, 255, 255, 255), font=fp, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    for gz in range((R.z0 + 15) // 16 * 16, R.z1, 16):
        q = [P(X, gz) for X in np.arange(R.x0, R.x1, 1.0)]
        d.line(q, fill=(255, 255, 255, 120), width=1)
        d.text(q[-1], f"z{gz}", fill=(255, 255, 255, 255), font=fp, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    _desenha_marcas(d, f, P, A, iso=True)
    out = Image.alpha_composite(img, ov).convert("RGB")
    if out.width > 1800:
        out = out.resize((1800, int(out.height * 1800 / out.width)), Image.LANCZOS)
    fim = Image.new("RGB", (out.width, out.height + 26), (24, 26, 32))
    fim.paste(out, (0, 0))
    ImageDraw.Draw(fim).text((8, out.height + 6), f"lote {f['lote']} no olho de região · câmera a sudeste (o norte ao "
                             f"fundo) · curva grossa a cada {PASSO_CURVA} blocos · grade a cada 16",
                             fill=(200, 200, 200), font=fp)
    fim.save(destino)
    return destino


# ------------------------------------------------------------------ a página

def pagina(f: dict, md: str, imagens: list[str], destino: Path) -> Path:
    corpo = []
    for linha in md.splitlines():
        t = html.escape(linha)
        t = __import__("re").sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        if linha.startswith("# "):
            corpo.append(f"<h1>{t[2:]}</h1>")
        elif linha.startswith("## "):
            corpo.append(f"<h2>{t[3:]}</h2>")
        elif linha.startswith("  - "):
            corpo.append(f"<li class='sub'>{t[4:]}</li>")
        elif linha.startswith("- "):
            corpo.append(f"<li>{t[2:]}</li>")
        elif linha.strip():
            corpo.append(f"<p>{t}</p>")
    figs = "".join(f"<figure><img src='{html.escape(i)}'></figure>" for i in imagens)
    destino.write_text(f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Ficha do lote {html.escape(f['lote'])}</title>
<style>
body {{ margin: 0; background: #181a20; color: #e8eaed; font: 14px/1.5 system-ui, sans-serif; }}
main {{ max-width: 1900px; margin: 0 auto; padding: 16px; }}
h1 {{ font-size: 22px; margin: 0 0 8px; }} h2 {{ font-size: 16px; margin: 18px 0 4px; color: #d6a8ff; }}
li {{ margin-left: 18px; }} li.sub {{ margin-left: 40px; color: #c8cbd0; }} p {{ margin: 2px 0; }}
figure {{ margin: 12px 0; }} img {{ max-width: 100%; border-radius: 6px; }}
</style></head><body><main>{''.join(corpo)}{figs}</main></body></html>""", encoding="utf-8")
    return destino


def fazer(v, lote: dict, lugar=None, regiao: Path | None = None, pasta: Path | None = None) -> dict:
    """A ficha completa em out/lotes/<id>/. lugar = (Chao, Arvores, peças, meta); sem ele, o guardado."""
    from . import OUT
    from ..terreno import guardado
    if lugar is None:
        lugar = guardado.carregar_ou_montar(v)
    c, arv, pecas, meta = lugar
    pasta = pasta or OUT / lote["id"]
    pasta.mkdir(parents=True, exist_ok=True)
    regiao = regiao if regiao is not None else Path(__file__).resolve().parents[2] / "out" / "terreno" / "regiao"
    f = dados(v, lote, c, arv, pecas, meta)
    R = Recorte(c, lote)
    md = texto(f)
    (pasta / "ficha.json").write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "ficha.md").write_text(md, encoding="utf-8")
    imgs = [imagem_cima(f, R, regiao, pasta / "cima.png").name]
    iso = imagem_iso(f, R, regiao, pasta / "iso.png") if regiao.exists() else None
    if iso is not None:
        imgs.insert(0, iso.name)
    pagina(f, md, imgs, pasta / "ficha.html")
    return {"pasta": pasta, "ficha": f, "imagens": [pasta / i for i in imgs]}
