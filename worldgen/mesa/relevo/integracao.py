"""A R3 do relevo (MESA_RELEVO.md, seção 8): o /lote e a mesa conversando com o /relevo.

- `assentar(f)`: o veredito da ficha do lote: há patamar bom para assentar, ou o lote pede o fluxo do relevo;
- `relevo_no_lote(v, lote, caixa)`: os pincéis (valendo e propostos) e as marcas de terreno que mexem no chão do lote;
- `rascunho_patamar(v, lote_id)`: o out/relevo/<lote>/proposta.yaml com 2 variações de patamar (um patamar para a
  casa, ou dois em degrau seguindo a queda), feito da ficha do lote; o /relevo segue dali (croquis, propor, aceitar);
- `lotes_rascunho(v, rid)`: os lotes que nasceram dos ganchos de um relevo (marca `classe: lote`, `relevo: <id>`);
- `relevos(v)`: o resumo de cada relevo_<id>.yaml para a página (lista, contornos, aceitar e descartar).

    python -m mesa relevo patamar <lote>     rascunho de patamar do lote (precisa da ficha do lote)
"""

from __future__ import annotations

import json
from collections import Counter

import numpy as np
import yaml

from ..dados import CLASSES_TERRENO, lotes, partes_do_lote
from . import OUT, arquivo_da_vitrine, pasta

LADO_MINIMO = 9          # uma casa pequena (11 x 8) pede um patamar de pelo menos ~9 de lado
AREA_MINIMA = 80


def assentar(f: dict) -> dict:
    """{bom, patamar, precisa, texto}: o maior patamar dentro do lote basta para a obra principal?"""
    area = int(f.get("area") or 0)
    precisa = max(AREA_MINIMA, min(int(0.25 * area), 400))
    bons = []
    for p in f.get("patamares") or []:
        c = p["caixa"]
        lado = min(c[2] - c[0] + 1, c[3] - c[1] + 1)
        if p["dentro_do_lote"] >= precisa and lado >= LADO_MINIMO:
            bons.append(p)
    if bons:
        p = bons[0]
        return {"bom": True, "patamar": p["nome"], "precisa": precisa,
                "texto": f"patamar bom: {p['nome']} (y {p['y']}, {p['dentro_do_lote']} colunas dentro do lote; "
                         f"pede {precisa}+ e {LADO_MINIMO}+ de lado). Assente a obra principal nele."}
    maior = max((p["dentro_do_lote"] for p in f.get("patamares") or []), default=0)
    return {"bom": False, "patamar": None, "precisa": precisa,
            "texto": f"**sem patamar bom** (o maior tem {maior} colunas dentro do lote; pede {precisa}+ com "
                     f"{LADO_MINIMO}+ de lado). Não torça a obra: chame o fluxo do relevo antes da implantação "
                     f"(`python -m mesa relevo patamar {f['lote']}`, depois o `/relevo {f['lote']}`)."}


def _caixa_lote(lote: dict) -> tuple:
    p = np.asarray(lote["pontos"], float)
    return float(p[:, 0].min()), float(p[:, 1].min()), float(p[:, 0].max()), float(p[:, 1].max())


def relevo_no_lote(v, lote: dict) -> dict:
    """Os pincéis que alcançam o lote (valendo e propostos, sem a base e sem os da vitrine inteira) e as marcas de
    terreno dentro dele. {pinceis: [...], marcas: [...], origem: texto ou None}."""
    from .ficha import _caixa_item, _cruza
    cx = _caixa_lote(lote)
    pinceis = []
    for it in v.terreno + v.terreno_propostas:
        cb = _caixa_item(it)
        if cb is None or not _cruza(cb, cx):
            continue
        pinceis.append({"id": it["id"], "pincel": it.get("pincel"), "estado": it.get("estado", "aceita"),
                        "arquivo": it.get("_arquivo"), "relevo": it.get("relevo")})
    marcas = [{"id": p["id"], "classe": p["classe"], "autor": p.get("autor"), "estado": p.get("estado")}
              for p in partes_do_lote(lote, v.marcas) if p.get("tipo") == "area" and p.get("classe") in CLASSES_TERRENO]
    origem = None
    if lote.get("relevo"):
        origem = f"gancho do relevo {lote['relevo']}" + (f": {lote['por_que']}" if lote.get("por_que") else "")
    return {"pinceis": pinceis, "marcas": marcas, "origem": origem}


def texto_relevo(r: dict, ass: dict) -> list[str]:
    """As linhas da seção 'Relevo proposto' da ficha do lote."""
    L = [f"- assentar: {ass['texto']}"]
    if r["origem"]:
        L.append(f"- este lote nasceu como {r['origem']} (leia out/relevo/<id>/proposta.yaml, o porquê do gancho)")
    prop = [p for p in r["pinceis"] if p["estado"] == "proposta"]
    vale = [p for p in r["pinceis"] if p["estado"] != "proposta"]
    if prop:
        L.append("- relevo proposto (ainda não vale no construir nem no lugar guardado; a prévia vê): "
                 + ", ".join(f"{p['id']} ({p['pincel']}, relevo {p['relevo']})" for p in prop))
    if vale:
        L.append("- pincéis que já moldam o lote: " + ", ".join(f"{p['id']} ({p['pincel']})" for p in vale[:12])
                 + (f" e mais {len(vale) - 12}" if len(vale) > 12 else ""))
    for m in r["marcas"]:
        L.append(f"- marca de terreno {m['id']} ({m['classe']}, {m['autor']}, {m['estado']})")
    return L


# ---------------------------------------------------------------- o rascunho de patamar (o /lote chama o /relevo)

def _escala(pts, k: float) -> list[list[int]]:
    p = np.asarray(pts, float)
    c = p.mean(0)
    return [[int(round(x)), int(round(z))] for x, z in c + (p - c) * k]


def _corta(pts, n, c, lado: int) -> list:
    """Sutherland-Hodgman: a parte do polígono com lado * (p - c) . n >= 0."""
    out = []
    P = [np.asarray(q, float) for q in pts]
    for i, a in enumerate(P):
        b = P[(i + 1) % len(P)]
        da, db = lado * float(np.dot(a - c, n)), lado * float(np.dot(b - c, n))
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            out.append(a + (b - a) * (da / (da - db)))
    return [[int(round(q[0])), int(round(q[1]))] for q in out]


def _grade(f: dict):
    """As alturas da ficha do lote como matriz (NaN na água) e a origem (x0, z0)."""
    al = f["alturas"]
    linhas = [[float("nan") if s.startswith("~") else float(s) for s in ln.split()] for ln in al["linhas"]]
    return np.asarray(linhas, float), al["x0"], al["z0"]


def _dentro(pts, X, Z):
    from matplotlib.path import Path as MPath
    return MPath(np.asarray(pts, float)).contains_points(np.c_[X.ravel(), Z.ravel()]).reshape(X.shape)


def _mediana(f, pts) -> int | None:
    Y, x0, z0 = _grade(f)
    zz, xx = np.mgrid[0:Y.shape[0], 0:Y.shape[1]]
    m = _dentro(pts, xx + x0 + 0.5, zz + z0 + 0.5) & np.isfinite(Y)
    return int(np.median(Y[m])) if m.any() else None


RUMO = {"norte": (0, -1), "sul": (0, 1), "leste": (1, 0), "oeste": (-1, 0), "nordeste": (1, -1),
        "noroeste": (-1, -1), "sudeste": (1, 1), "sudoeste": (-1, 1)}


def _lado_baixo(para) -> str:
    """O lado da câmera dos croquis: de onde o chão cai (vê o degrau de frente)."""
    para = para or ""
    for lado in ("sul", "norte", "leste", "oeste"):
        if lado in para or (lado == "norte" and para.startswith("nor")) or (lado == "sul" and para.startswith("sud")):
            return lado
    return "sul"


def rascunho_patamar(v, lote_id: str, rid: str | None = None) -> dict:
    """Escreve out/relevo/<rid>/proposta.yaml (rid = o lote) com duas variações de patamar a partir da ficha do lote
    (out/lotes/<id>/ficha.json). Não sobrescreve um rascunho que já exista. Devolve {arquivo, variacoes, aviso}."""
    from ..lote import OUT as OUT_LOTES
    rid = rid or lote_id
    lote = next((m for m in lotes(v.marcas) if m["id"] == lote_id), None)
    if lote is None:
        raise ValueError(f"não há lote '{lote_id}'")
    fj = OUT_LOTES / lote_id / "ficha.json"
    if not fj.exists():
        raise ValueError(f"sem a ficha do lote: rode `python -m mesa lote {lote_id} ficha` antes")
    f = json.loads(fj.read_text(encoding="utf-8"))
    destino = OUT / rid / "proposta.yaml"
    if destino.exists():
        raise ValueError(f"{destino} já existe: edite-o (ou apague para refazer o rascunho)")
    ass = assentar(f)
    casa = _escala(lote["pontos"], 0.6)
    y1 = _mediana(f, casa) or f["alturas_lote"]["mediana"]
    variacoes = {"a": {
        "titulo": "um patamar para a casa",
        "frase": f"um nível só no miolo do lote (y {y1}), com talude largo que some no chão em volta",
        "silhueta": "plano no meio, as bordas do lote continuam com o chão de hoje",
        "foco": "a obra principal assentada sem estacas nem corte",
        "itens": [{"id": f"patamar_{rid}", "pincel": "nivelar", "pontos": casa, "altura": y1, "borda": "talude",
                   "largura": 8, "por_que": "o miolo do lote num nível só, para a obra principal assentar sem corte"}]}}
    q = f.get("queda") or {}
    if q.get("para") in RUMO and q.get("blocos_a_cada_10", 0) >= 0.5:
        n = np.asarray(RUMO[q["para"]], float)
        base = _escala(lote["pontos"], 0.8)
        c = np.asarray(base, float).mean(0)
        alto, baixo = _corta(base, n, c, -1), _corta(base, n, c, 1)
        ya, yb = _mediana(f, alto), _mediana(f, baixo)
        if len(alto) >= 3 and len(baixo) >= 3 and ya is not None and yb is not None and ya - yb >= 2:
            variacoes["b"] = {
                "titulo": "dois patamares em degrau",
                "frase": f"o chão cai para o {q['para']}: um patamar alto (y {ya}) e um baixo (y {yb}), degrau no meio",
                "silhueta": f"dois níveis que acompanham a queda; o degrau de {ya - yb} vira muro de pedra ou escada",
                "foco": "a casa no alto, o quintal ou a plantação embaixo",
                "itens": [{"id": f"patamar_{rid}_alto", "pincel": "nivelar", "pontos": alto, "altura": ya,
                           "borda": "talude", "largura": 4, "por_que": "o lado alto da queda"},
                          {"id": f"patamar_{rid}_baixo", "pincel": "nivelar", "pontos": baixo, "altura": yb,
                           "borda": "talude", "largura": 6, "por_que": "o lado baixo da queda"}]}
    cx = f["recorte"]
    spec = {"pedido": f"patamar para o lote {lote_id}: {lote.get('texto') or '(sem programa)'}",
            "alvo": lote_id, "caixa": [cx["x0"], cx["z0"], cx["x1"] - cx["x0"] + 1, cx["z1"] - cx["z0"] + 1],
            "de": _lado_baixo(q.get("para")),
            "destaque": False, "variacoes": variacoes, "ganchos": []}
    pasta(rid)
    cab = (f"# Rascunho de patamar do lote {lote_id} (`mesa relevo patamar`, MESA_RELEVO.md R3).\n"
           f"# {ass['texto']}\n"
           "# Ajuste à mão (contornos, alturas, mais uma variação), depois: mesa relevo croquis / propor / aceitar.\n")
    destino.write_text(cab + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, default_flow_style=None,
                                            width=120), encoding="utf-8")
    return {"arquivo": destino, "variacoes": list(variacoes), "aviso": None if not ass["bom"] else
            f"a ficha acha patamar bom ({ass['patamar']}): o patamar é opcional"}


# ---------------------------------------------------------------- os ganchos que viram lote, e o resumo para a mesa

def lotes_rascunho(v, rid: str) -> list[dict]:
    return [m for m in lotes(v.marcas) if m.get("relevo") == rid]


def relevos(v) -> list[dict]:
    """Um resumo por relevo (terreno/relevo_<id>.yaml ou rascunho em out/relevo/<id>/proposta.yaml) para a página."""
    from . import alvo_de
    out = []
    ids = [a.stem[len("relevo_"):] for a in sorted((v.pasta / "terreno").glob("relevo_*.yaml"))]
    ids += [p.parent.name for p in sorted(OUT.glob("*/proposta.yaml")) if p.parent.name not in ids
            and not p.parent.name.startswith("teste_")]
    for rid in ids:
        arq = arquivo_da_vitrine(v, rid)
        its = [it for it in v.terreno + v.terreno_propostas if it.get("_arquivo") == arq.name]
        spec = {}
        p = OUT / rid / "proposta.yaml"
        if p.exists():
            try:
                spec = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError:
                spec = {}
        try:
            a = alvo_de(v, rid, [str(spec["alvo"])] if spec.get("alvo") else None)
        except (ValueError, KeyError):
            a = {}
        caixa = spec.get("caixa") or a.get("caixa")
        ch = spec.get("escolhida")
        var = (spec.get("variacoes") or {}).get(ch) or {}
        est = Counter(it.get("estado", "aceita") for it in its)
        out.append({
            "id": rid, "arquivo": arq.name if arq.exists() else None,
            "estado": "rascunho" if not its else "proposta" if est.get("proposta") else "aceita",
            "contagem": dict(est), "pedido": spec.get("pedido") or a.get("pedido"),
            "marca": a.get("marca"), "caixa": [int(q) for q in caixa] if caixa else None,
            "variacao": {"chave": ch, "titulo": var.get("titulo"), "frase": var.get("frase")} if ch else None,
            "variacoes": [{"chave": k, "titulo": x.get("titulo")} for k, x in (spec.get("variacoes") or {}).items()],
            "itens": [{"id": it["id"], "pincel": it.get("pincel"), "estado": it.get("estado", "aceita"),
                       "por_que": it.get("por_que"), "pontos": it.get("pontos"),
                       "centro": it.get("centro"), "raio": it.get("raio")} for it in its],
            "lotes": [{"id": m["id"], "texto": m.get("texto"), "etapa": m.get("etapa", "rabisco"),
                       "estado": m.get("estado")} for m in lotes_rascunho(v, rid)],
            "croquis": f"relevo/{rid}/croquis.png" if (OUT / rid / "croquis.png").exists() else None})
    return out


__all__ = ["assentar", "lotes_rascunho", "rascunho_patamar", "relevo_no_lote", "relevos", "texto_relevo"]
