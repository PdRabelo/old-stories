"""A implantação do lote (E4b, MESA_LOTE.md seção 3, passo 5): a proposta da IA na página.

O agente escreve a implantação num yaml (out/lotes/<id>/implantacao.yaml é o lugar de costume) e roda
`python -m mesa lote <id> implantar <arquivo>`. Cada item vira uma marca tracejada da IA (`autor: ia`,
`estado: proposta`, `sobre: <lote>`) com o porquê no `texto`. Uma implantação nova troca as propostas antigas do
lote que o usuário ainda não aceitou nem descartou. O lote passa à etapa `implantacao`.

    construcoes:          # uma posição por obra; a construção precisa do construcoes/<id>.yaml (da entrevista)
      - {id: casa_do_fazendeiro, x: 700, z: 1150, rot: 0, caixa: [0, 0, 11, 8],
         por_que: "no patamar P1, de frente para a estrada; o quintal desce para o leste"}
    caminhos:             # linhas trilha/estrada
      - {classe: trilha, pontos: [[700, 1160], [690, 1170]], por_que: "liga a porta à estrada u0007"}
    cercas:               # linhas cerca/muro
      - {classe: cerca, pontos: [[...], ...], por_que: "..."}
    areas:                # plantacao, pasto, praca, bosque, campo_florido, nivelar...
      - {classe: plantacao, pontos: [[...], ...], por_que: "a mancha irregular do rabisco, no patamar P2"}
    alfinetes:
      - {x: 705, z: 1150, texto: "o poço fica aqui: a água do lençol está rasa"}

`caixa` ([x0, z0, x1, z1] relativa à origem, rotação 0) desenha a planta na página enquanto a obra ainda não tem
o `.py`. O usuário aceita, arrasta, gira ou descarta na página. Depois, `mesa lote <id> posicoes` copia as
posições aceitas para os construcoes/<id>.yaml (a obra de lote lê o lugar dali).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from ..dados import carregar, erros_marcas
from . import achar


def propostas(v, lote_id: str, spec: dict) -> list[dict]:
    """As marcas da implantação (sem id)."""
    base = {"autor": "ia", "estado": "proposta", "sobre": lote_id}
    out = []
    for c in spec.get("construcoes") or []:
        if f"construcao:{c['id']}" not in {e.ref for e in v.construcoes.values()}:
            raise ValueError(f"construção '{c['id']}' sem construcoes/{c['id']}.yaml (a entrevista cria a ficha "
                             f"antes da implantação)")
        m = {"tipo": "posicao", "alvo": f"construcao:{c['id']}", **base, "pontos": [[int(c["x"]), int(c["z"])]],
             "rotacao": int(c.get("rot", 0))}
        if c.get("caixa"):
            m["caixa"] = [int(q) for q in c["caixa"]]
        if c.get("por_que"):
            m["texto"] = str(c["por_que"])
        out.append(m)
    for chave, tipo in (("caminhos", "linha"), ("cercas", "linha"), ("areas", "area")):
        for it in spec.get(chave) or []:
            m = {"tipo": tipo, "classe": it["classe"], **base, "pontos": [[int(p[0]), int(p[1])] for p in it["pontos"]]}
            for k in ("altura", "quanto", "largura", "borda"):
                if it.get(k) is not None:
                    m[k] = it[k]
            if it.get("por_que"):
                m["texto"] = str(it["por_que"])
            out.append(m)
    for a in spec.get("alfinetes") or []:
        out.append({"tipo": "alfinete", **base, "pontos": [[int(a["x"]), int(a["z"])]], "texto": str(a["texto"])})
    return out


def implantar(pasta_vitrine: Path, lote_id: str, arquivo: Path) -> str:
    """Grava a implantação como propostas da IA no marcas.json e põe o lote na etapa `implantacao`."""
    from ..pagina import gravar_marcas
    v = carregar(pasta_vitrine)
    achar(v, lote_id)
    spec = yaml.safe_load(Path(arquivo).read_text(encoding="utf-8")) or {}
    novas = propostas(v, lote_id, spec)
    arq = pasta_vitrine / "marcas.json"
    marcas = json.loads(arq.read_text(encoding="utf-8")).get("marcas", [])
    tiradas = [m["id"] for m in marcas if m.get("autor") == "ia" and m.get("estado") == "proposta"
               and m.get("sobre") == lote_id]
    marcas = [m for m in marcas if m["id"] not in tiradas]
    usados = {m["id"] for m in marcas}
    k = 1
    for n in novas:
        while f"ia{k:04d}" in usados:
            k += 1
        usados.add(f"ia{k:04d}")
        marcas.append({"id": f"ia{k:04d}", **n})
    for m in marcas:
        if m.get("id") == lote_id and m.get("etapa", "rabisco") in ("rabisco", "entrevista"):
            m["etapa"] = "implantacao"
    erros = erros_marcas(v, marcas)
    if erros:
        raise ValueError("a implantação não passou na checagem das marcas:\n  " + "\n  ".join(erros[:10]))
    gravar_marcas(arq, marcas)
    return (f"implantação do lote {lote_id}: {len(novas)} proposta(s) na mesa"
            + (f" (trocou {len(tiradas)} antiga(s))" if tiradas else ""))


def _gravar_posicao(arq: Path, x: int, z: int, rot: int) -> str:
    """Troca posicao e rotacao no yaml da construção mantendo os comentários (e o y, se houver)."""
    texto = arq.read_text(encoding="utf-8")
    d = yaml.safe_load(texto) or {}
    y = (d.get("posicao") or {}).get("y")
    pos = f"posicao: {{x: {x}, z: {z}{f', y: {y}' if y is not None else ''}}}"
    if re.search(r"^posicao:.*$", texto, re.M):
        texto = re.sub(r"^posicao:.*$", pos, texto, count=1, flags=re.M)
    else:
        texto = texto.rstrip("\n") + "\n" + pos + "\n"
    if re.search(r"^rotacao:.*$", texto, re.M):
        texto = re.sub(r"^rotacao:[ \t]*[^#\s]*", f"rotacao: {rot}", texto, count=1, flags=re.M)
    else:
        texto = texto.rstrip("\n") + f"\nrotacao: {rot}\n"
    arq.write_text(texto, encoding="utf-8")
    antes = d.get("posicao")
    return f"{arq.stem}: {antes} rot {d.get('rotacao', 0)} -> {{x: {x}, z: {z}}} rot {rot}"


def posicoes(pasta_vitrine: Path, lote_id: str) -> list[str]:
    """As posições aceitas (ou arrastadas pelo usuário) das obras do lote vão para os construcoes/<id>.yaml."""
    v = carregar(pasta_vitrine)
    achar(v, lote_id)
    ultimas = {}
    for m in v.marcas:
        if m.get("tipo") == "posicao" and m.get("sobre") == lote_id and m.get("estado") in ("aceita", "feita"):
            ultimas[m["alvo"].split(":", 1)[1]] = m
    out = []
    for cid, m in ultimas.items():
        arq = pasta_vitrine / "construcoes" / f"{cid}.yaml"
        if not arq.exists():
            out.append(f"{cid}: sem yaml, ignorada")
            continue
        x, z = m["pontos"][0]
        out.append(_gravar_posicao(arq, int(x), int(z), int(m.get("rotacao", 0))))
    if not out:
        out.append("nenhuma posição aceita sobre o lote (aceite a implantação na página)")
    return out
