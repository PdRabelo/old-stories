"""A ficha do relevo (MESA_RELEVO.md, R1, passo 1): o lugar que o /relevo vai remodelar, lido sem adivinhar.

Sai do lugar guardado (out/terreno/lugar/<vitrine>: o chão do último `mesa terreno`/`construir`, o mesmo do jogo) e dos
pincéis da vitrine. Mais grossa que a ficha do lote (o relevo é de centenas de blocos, não de dezenas):
- alturas da área (min, mediana, máx, percentis), a queda geral, as medidas da carta de estilo de hoje;
- uma grade de alturas medianas por célula (o "desenho" do chão em números), água marcada com ~;
- patamares grandes e paredões; a água (itens de rio/lago/cachoeira que passam ali, níveis);
- os pincéis que já moldam a área (o que se substitui ou se respeita);
- o que há dentro e em volta: lotes, obras, estradas, áreas, ganchos (o que não pode mexer), árvores;
- de onde se chega (as estradas mais perto, de que lado);
- imagens: mapa.png (o chão guardado, com água, curvas, grade com coordenadas e o contorno) e a prévia de hoje
  dos pincéis vista dos 4 lados (atual/).
"""

from __future__ import annotations

import json
import math
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw

from ..dados import ponto_da_marca
from ..lote.ficha import _componentes, _fonte, rumo
from . import alvo_de, pasta

GLOBAIS = ("base",)


def _caixa_item(it) -> tuple | None:
    """(x0, z0, x1, z1) que o pincel alcança, ou None se vale na vitrine toda."""
    if it.get("pincel") in GLOBAIS:
        return None
    if it.get("pontos"):
        p = np.asarray(it["pontos"], float)
        r = float(it.get("raio", 0) or 0) + float(it.get("largura", 0) or 0) / 2
        x0, z0 = p.min(0) - r
        x1, z1 = p.max(0) + r
        return float(x0), float(z0), float(x1), float(z1)
    if it.get("centro"):
        cx, cz = it["centro"][0], it["centro"][-1]
        rr = it.get("raio") or 0
        r = max(float(x) for x in rr) if isinstance(rr, list) else float(rr)
        return cx - r, cz - r, cx + r, cz + r
    return None


def _cruza(a, b) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


PARAMS = ("altura", "topo", "raio", "largura", "profundidade", "quanto", "piso", "borda", "patamar", "recorte")


def dados(v, rid: str, alvo: dict, lugar) -> dict:
    c, arv, _pecas, meta = lugar
    x0, z0, w, d = alvo["caixa"]
    tz, tx = c.y.shape
    cx0, cz0 = max(x0, 0), max(z0, 0)
    cx1, cz1 = min(x0 + w, tx), min(z0 + d, tz)
    if cx1 <= cx0 or cz1 <= cz0:
        raise ValueError(f"a caixa {alvo['caixa']} não cai na vitrine")
    Y = c.y[cz0:cz1, cx0:cx1].astype(np.int64)
    W = c.agua[cz0:cz1, cx0:cx1].astype(np.int64)
    mol = W > Y
    caixa = (x0, z0, x0 + w, z0 + d)
    centro = ((cx0 + cx1) / 2, (cz0 + cz1) / 2)
    if alvo.get("contorno"):
        p = np.asarray(alvo["contorno"], float)
        centro = tuple(p.mean(0))
    o = v.config["origem_mundo"]
    jc, ic = int(min(max(centro[1] - cz0, 0), Y.shape[0] - 1)), int(min(max(centro[0] - cx0, 0), Y.shape[1] - 1))
    out = {"relevo": rid, "alvo": alvo, "pedido": alvo.get("pedido") or "",
           "lugar_guardado": {"quando": meta.get("quando"), "comando": meta.get("comando")},
           "recorte": {"x0": cx0, "z0": cz0, "x1": cx1 - 1, "z1": cz1 - 1},
           "centro": [round(centro[0]), round(centro[1])],
           "tp": f"/tp @s {round(centro[0]) + o['x']} {int(Y[jc, ic]) + 3} {round(centro[1]) + o['z']}"}
    seco = Y[~mol] if (~mol).any() else Y.ravel()
    out["alturas"] = {"min": int(seco.min()), "p10": int(np.percentile(seco, 10)), "mediana": int(np.median(seco)),
                      "p90": int(np.percentile(seco, 90)), "max": int(seco.max())}
    zz, xx = np.nonzero(~mol)
    if len(xx) >= 3:
        A = np.c_[xx, zz, np.ones(len(xx))]
        (a, b, _), *_ = np.linalg.lstsq(A, Y[~mol].astype(float), rcond=None)
        g = math.hypot(a, b)
        out["queda"] = (f"o chão cai {100 * g:.0f} blocos a cada 100 para o {rumo(-a, -b)}" if g > 0.005
                        else "sem queda geral (plano ou equilibrado)")
    from ..terreno.carta import avisos, medidas
    m = medidas((Y + 1).astype(float))
    out["carta_hoje"] = {"medidas": m, "avisos": avisos(m)}

    # a grade de alturas medianas: até 16 x 16 células
    passo = max(8, int(math.ceil(max(cx1 - cx0, cz1 - cz0) / 16 / 8.0)) * 8)
    linhas = []
    for j in range(0, Y.shape[0], passo):
        cel = []
        for i in range(0, Y.shape[1], passo):
            y_, m_ = Y[j:j + passo, i:i + passo], mol[j:j + passo, i:i + passo]
            cel.append(f"~{int(np.median(W[j:j + passo, i:i + passo][m_]))}" if m_.mean() > 0.5
                       else str(int(np.median(y_))))
        linhas.append({"z": cz0 + j, "celulas": cel})
    out["grade"] = {"passo": passo, "x": list(range(cx0, cx1, passo)), "linhas": linhas}

    # patamares grandes (numa grade de 4 blocos) e paredões
    k = 4
    nz, nx = Y.shape[0] // k, Y.shape[1] // k
    Yk = Y[:nz * k, :nx * k].reshape(nz, k, nx, k).transpose(0, 2, 1, 3).reshape(nz, nx, -1)
    Mk = mol[:nz * k, :nx * k].reshape(nz, k, nx, k).transpose(0, 2, 1, 3).reshape(nz, nx, -1).mean(-1) > 0.3
    med = np.median(Yk, -1)
    rng = Yk.max(-1) - Yk.min(-1)
    plano = (rng <= 2) & ~Mk
    pats = []
    for comp in _componentes(plano, lambda s, n: abs(med[n] - med[s]) <= 2):
        if len(comp) < 24:
            continue
        zs = np.array([q[0] for q in comp]); xs = np.array([q[1] for q in comp])
        pats.append({"y": int(np.median(med[zs, xs])), "area": len(comp) * k * k,
                     "centro": [int(xs.mean() * k + cx0), int(zs.mean() * k + cz0)],
                     "caixa": [int(xs.min() * k + cx0), int(zs.min() * k + cz0),
                               int(xs.max() * k + k + cx0), int(zs.max() * k + k + cz0)]})
    pats.sort(key=lambda p: -p["area"])
    out["patamares"] = pats[:10]
    pd = np.pad(med, 1, mode="edge")
    dec = np.max(np.abs(np.stack([pd[1:-1, 2:], pd[1:-1, :-2], pd[2:, 1:-1], pd[:-2, 1:-1]]) - med), axis=0)
    par = []
    for comp in _componentes((dec >= 10) & ~Mk):
        if len(comp) < 4:
            continue
        zs = np.array([q[0] for q in comp]); xs = np.array([q[1] for q in comp])
        z_0, z_1 = max(zs.min() - 1, 0), min(zs.max() + 2, nz)
        x_0, x_1 = max(xs.min() - 1, 0), min(xs.max() + 2, nx)
        par.append({"comprimento": len(comp) * k, "desnivel": int(med[z_0:z_1, x_0:x_1].max() - med[z_0:z_1, x_0:x_1].min()),
                    "centro": [int(xs.mean() * k + cx0), int(zs.mean() * k + cz0)]})
    par.sort(key=lambda p: -p["desnivel"] * p["comprimento"])
    out["paredoes"] = par[:8]

    # água
    ag = {"colunas_molhadas": int(mol.sum()), "fracao": round(float(mol.mean()), 3)}
    if mol.any():
        ag["niveis"] = [{"y": int(n), "colunas": q} for n, q in Counter(W[mol].tolist()).most_common(4)]
    itens = []
    for tipo, lista in v.agua.items():
        for it in lista:
            if tipo == "cachoeiras":          # ponto = índice no rio: entra se o rio entra
                rio = next((r for r in v.agua.get("rios", []) if r.get("id") == it.get("rio")), {})
                pts = (rio.get("pontos") or [])[int(it.get("ponto", 0)):int(it.get("ponto", 0)) + 1]
            else:
                pts = it.get("pontos") or []
            if any(caixa[0] - 16 <= p[0] <= caixa[2] + 16 and caixa[1] - 16 <= p[1] <= caixa[3] + 16 for p in pts):
                itens.append({"tipo": tipo, "id": it.get("id"), **({"nivel": it["nivel"]} if "nivel" in it else {})})
    ag["itens"] = itens
    out["agua"] = ag

    # os pincéis que moldam a área
    pin = []
    for it in list(v.terreno) + list(v.terreno_propostas):
        cb = _caixa_item(it)
        if cb is not None and not _cruza(cb, caixa):
            continue
        pin.append({"id": it["id"], "pincel": it.get("pincel"), "arquivo": it.get("_arquivo"),
                    **({"estado": it["estado"]} if it.get("estado") else {}),
                    **({"global": True} if cb is None else {}),
                    **{p: it[p] for p in PARAMS if p in it and not isinstance(it[p], (list, dict))}})
    out["pinceis"] = pin

    # marcas dentro e em volta (até 64 blocos da caixa)
    perto = (caixa[0] - 64, caixa[1] - 64, caixa[2] + 64, caixa[3] + 64)
    marcas = []
    for mk in v.marcas:
        if mk.get("estado") == "descartada" or mk.get("id") == alvo.get("marca"):
            continue
        pts = mk.get("pontos") or []
        if not pts:
            continue
        p = np.asarray(pts, float)
        cb = (p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max())
        if not _cruza(cb, perto):
            continue
        dentro = _cruza(cb, caixa)
        px, pz = ponto_da_marca(mk)
        if mk.get("tipo") == "linha":           # a linha: o vértice mais perto do centro (por onde ela chega)
            px, pz = min(pts, key=lambda q: (q[0] - centro[0]) ** 2 + (q[1] - centro[1]) ** 2)
        oque = (mk["alvo"].split(":")[1] if mk.get("tipo") == "posicao" else
                f"{mk.get('classe') or mk['tipo']}")
        e = {"id": mk["id"], "o_que": oque, "tipo": mk.get("tipo"), "autor": mk.get("autor"),
             "estado": mk.get("estado"), "dentro": bool(dentro),
             "ponto": [round(px), round(pz)], "lado": rumo(px - centro[0], pz - centro[1])}
        if mk.get("texto"):
            e["texto"] = mk["texto"][:90]
        if mk.get("etapa"):
            e["etapa"] = mk["etapa"]
        e["nao_mexer"] = bool(mk.get("tipo") == "posicao" or mk.get("classe") in ("estrada", "trilha", "rio", "lote")
                              or mk.get("estado") == "feita")
        marcas.append(e)
    marcas.sort(key=lambda e: (not e["dentro"], e["id"]))
    out["marcas"] = marcas[:40]
    arvs = Counter(a.especie for a in (arv.plantadas if arv is not None else [])
                   if caixa[0] <= a.x < caixa[2] and caixa[1] <= a.z < caixa[3])
    out["arvores"] = dict(arvs.most_common())
    out["chegadas"] = [{"id": e["id"], "o_que": e["o_que"], "lado": e["lado"], "ponto": e["ponto"]}
                       for e in marcas if e["o_que"] in ("estrada", "trilha")]
    alto = np.unravel_index(int(np.argmax(np.where(mol, -10**6, Y))), Y.shape)
    out["ponto_mais_alto"] = {"x": int(alto[1] + cx0), "z": int(alto[0] + cz0), "y": int(Y[alto])}
    return out


def texto(f: dict) -> str:
    a = f["alturas"]
    L = [f"# Ficha do relevo `{f['relevo']}`", ""]
    if f["pedido"]:
        L += [f"**Pedido (texto da marca):** {f['pedido']}", ""]
    r = f["recorte"]
    L += [f"- recorte: x {r['x0']}..{r['x1']}, z {r['z0']}..{r['z1']} (locais); centro {f['centro']}; `{f['tp']}`",
          f"- lugar guardado: {f['lugar_guardado'].get('quando')} ({f['lugar_guardado'].get('comando')})",
          f"- chão: {a['min']}..{a['max']}, mediana {a['mediana']} (p10 {a['p10']}, p90 {a['p90']}); "
          f"{f.get('queda', '')}",
          f"- ponto mais alto: {f['ponto_mais_alto']}"]
    cm = f["carta_hoje"]["medidas"]
    L += [f"- carta de hoje: morno {cm['morno']:.0%}, protagonista {cm['protagonista']:.0f}, maior paredão "
          f"{cm['maior_face']:.0f}, desnível p90 {cm['desnivel_p90']:.0f}"]
    L += [f"  - {x}" for x in f["carta_hoje"]["avisos"]]
    g = f["grade"]
    L += ["", f"## Grade de alturas (mediana por célula de {g['passo']}; ~n = água no nível n)", "",
          "| z \\ x | " + " | ".join(str(x) for x in g["x"]) + " |",
          "|---|" + "---|" * len(g["x"])]
    L += [f"| {ln['z']} | " + " | ".join(ln["celulas"]) + " |" for ln in g["linhas"]]
    L += ["", "## Patamares (planos de 4 x 4 com desnível ≤ 2)", ""]
    L += [f"- y {p['y']}: {p['area']} blocos², centro {p['centro']}, caixa {p['caixa']}" for p in f["patamares"]] or ["- nenhum grande"]
    L += ["", "## Paredões (desnível de 10+ entre células de 4)", ""]
    L += [f"- {p['desnivel']} blocos de desnível, ~{p['comprimento']} de extensão, em {p['centro']}"
          for p in f["paredoes"]] or ["- nenhum"]
    ag = f["agua"]
    L += ["", "## Água", "", f"- {ag['colunas_molhadas']} colunas molhadas ({ag['fracao']:.1%})"]
    if ag.get("niveis"):
        L += ["- níveis: " + ", ".join(f"y {n['y']} ({n['colunas']})" for n in ag["niveis"])]
    L += [f"- {i['tipo']} `{i['id']}`" + (f" (nível {i['nivel']})" if "nivel" in i else "") for i in ag["itens"]]
    L += ["", "## Pincéis que já moldam a área", ""]
    for p in f["pinceis"]:
        extra = ", ".join(f"{k} {p[k]}" for k in PARAMS if k in p)
        L.append(f"- `{p['id']}` ({p['pincel']}, {p['arquivo']}{', GLOBAL' if p.get('global') else ''}"
                 f"{', ' + p['estado'] if p.get('estado') else ''}){': ' + extra if extra else ''}")
    L += ["", "## Marcas dentro e em volta (até 64 blocos)", ""]
    for e in f["marcas"]:
        L.append(f"- {'DENTRO ' if e['dentro'] else ''}{'**não mexer** ' if e['nao_mexer'] else ''}`{e['id']}` "
                 f"{e['o_que']} [{e['autor']}, {e['estado']}{', ' + e['etapa'] if e.get('etapa') else ''}] "
                 f"em {e['ponto']} ({e['lado']}){': ' + e['texto'] if e.get('texto') else ''}")
    if not f["marcas"]:
        L.append("- nenhuma")
    L += ["", "## Árvores", "", ", ".join(f"{k} {n}" for k, n in f["arvores"].items()) or "nenhuma"]
    L += ["", "## Chegadas", ""]
    L += [f"- {c['o_que']} `{c['id']}` pelo {c['lado']} (ponto {c['ponto']})" for c in f["chegadas"]] or \
         ["- nenhuma estrada ou trilha perto: o jogador chega pelo campo"]
    L += ["", "Imagens: `mapa.png` (o chão de hoje com água, curvas a cada 5 e 25, grade com coordenadas locais) e "
          "`atual/obliqua_<lado>.png` (só os pincéis, sem água nem árvores, dos 4 lados)."]
    return "\n".join(L) + "\n"


def mapa(f: dict, lugar, destino):
    """O chão guardado de cima: sombreado, água, curvas (5 e 25), grade com coordenadas, contorno e marcas."""
    c = lugar[0]
    r = f["recorte"]
    Y = c.y[r["z0"]:r["z1"] + 1, r["x0"]:r["x1"] + 1].astype(float)
    W = c.agua[r["z0"]:r["z1"] + 1, r["x0"]:r["x1"] + 1].astype(float)
    mol = W > Y
    nz, nx = Y.shape
    k = 2 if max(nz, nx) <= 400 else 1
    pd = np.pad(Y, 1, mode="edge")
    gx, gz = (pd[1:-1, 2:] - pd[1:-1, :-2]) / 2, (pd[2:, 1:-1] - pd[:-2, 1:-1]) / 2
    sh = np.clip(0.75 + 0.18 * (-gx - gz), 0.35, 1.25)
    t = np.clip((Y - Y.min()) / max(Y.max() - Y.min(), 1), 0, 1)[..., None]
    cor = np.array([96, 140, 64]) * (1 - t) + np.array([200, 190, 170]) * t
    img = cor * sh[..., None]
    for passo, fator in ((5, 0.8), (25, 0.5)):
        q = np.floor(Y / passo)
        lin = (q != np.roll(q, 1, 0)) | (q != np.roll(q, 1, 1))
        img[lin] *= fator
    img[mol] = np.array([50, 110, 220]) * np.clip(0.6 + (W - Y)[mol, None] * -0.04 + 0.4, 0.4, 1)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((nx * k, nz * k), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    fonte = _fonte(12)
    P = lambda x, z: ((x - r["x0"]) * k, (z - r["z0"]) * k)
    passo = 64 if max(nx, nz) > 300 else 32
    for x in range((r["x0"] // passo + 1) * passo, r["x1"], passo):
        dr.line([P(x, r["z0"]), P(x, r["z1"])], fill=(255, 255, 255), width=1)
        dr.text((P(x, r["z0"])[0] + 2, 2), str(x), fill=(255, 255, 255), font=fonte)
    for z in range((r["z0"] // passo + 1) * passo, r["z1"], passo):
        dr.line([P(r["x0"], z), P(r["x1"], z)], fill=(255, 255, 255), width=1)
        dr.text((2, P(r["x0"], z)[1] + 2), str(z), fill=(255, 255, 255), font=fonte)
    if f["alvo"].get("contorno"):
        pts = [P(*p) for p in f["alvo"]["contorno"]]
        dr.line(pts + [pts[0]], fill=(255, 120, 40), width=3)
    for e in f["marcas"]:
        x, z = P(*e["ponto"])
        dr.ellipse([x - 4, z - 4, x + 4, z + 4], outline=(255, 216, 74) if e["nao_mexer"] else (255, 255, 255), width=2)
        dr.text((x + 6, z - 6), e["id"], fill=(255, 255, 255), font=fonte)
    for p in f["patamares"][:6]:
        x, z = P(*p["centro"])
        dr.text((x, z), f"P y{p['y']}", fill=(255, 230, 90), font=fonte)
    im.save(destino)
    return destino


def fazer(v, rid: str, alvo_args=None, margem: int = 48, sem_previa: bool = False) -> dict:
    from ..terreno import guardado
    from ..terreno.previa import rodar
    alvo = alvo_de(v, rid, alvo_args, margem)
    lugar = guardado.carregar_ou_montar(v)
    f = dados(v, rid, alvo, lugar)
    p = pasta(rid)
    (p / "ficha.json").write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding="utf-8")
    (p / "ficha.md").write_text(texto(f), encoding="utf-8")
    imgs = [mapa(f, lugar, p / "mapa.png")]
    if not sem_previa:
        x0, z0, w, d = alvo["caixa"]
        rodar(v, x0, z0, w, d, de="sul", lados=["sul", "leste", "norte", "oeste"], pasta=p / "atual", propostas=[])
        imgs += sorted((p / "atual").glob("obliqua_*.png"))
    return {"pasta": p, "ficha": f, "imagens": imgs}
