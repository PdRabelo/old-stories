"""A página e o resumo do cérebro (F4; docs/LAB_COMBATE.md 6.8, 6.10, 7.1 a 7.4, a parte do jogador).

`gerar(lote)` lê as lutas (jogador.py), confere os testes do cérebro e o contrato no que depende do
jogador, e escreve out/lab/cerebro/<lote>/index.html, resumo.txt e jogos.json.

Veredito com selo (6.8): cada item do contrato é medido com os parâmetros do cérebro nos dois extremos e no meio da
faixa ("favoravel", "meio", "desfavoravel"). Se passa (ou reprova) nos três, o veredito é **robusto**; se muda, é
**depende do jogador**, com o intervalo. O laço (F5) só age sozinho em veredito robusto.
"""
from __future__ import annotations

import json
import statistics
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from . import contrato as K
from . import jogador as J
from . import metricas as M
from . import mobs_teste as T
from . import relatorio_arena as RA

LAB = Path(__file__).resolve().parents[1] / "out" / "lab"
PONTOS = ("favoravel", "meio", "desfavoravel")
_e, _num = RA._e, RA._num


def _media(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


# --- itens do contrato que dependem do jogador ----------------------------------------------------------------------

def _itens_ponto(c: K.Contrato, js: list[J.Jogo], ponto: str) -> list[dict]:
    """Os itens do contrato com o cérebro num ponto da faixa (todos os estilos juntos)."""
    nv = lambda n: [j for j in js if j.nivel == n and j.ponto == ponto and not j.invalida]
    nov, med, bom = nv("novato"), nv("medio"), nv("bom")
    out = []
    # habilidade importa: dano levado do novato ÷ do bom (o bom zerar passa: D5)
    if nov and bom and c.n("habilidade_razao_min"):
        dn, db = _media([j.dano_levado for j in nov]), _media([j.dano_levado for j in bom])
        razao = float("inf") if db == 0 else dn / db
        out.append({"item": "habilidade importa (dano do novato ÷ do bom)", "valor": razao,
                    "limite": f"≥ {c.n('habilidade_razao_min'):g}", "passa": razao >= c.n("habilidade_razao_min"),
                    "classe": "parcial"})
    if nov and c.n("novato_vida_perdida_max") is not None:
        v = _media([j.vida_perdida for j in nov])
        out.append({"item": "teto do novato: vida perdida média", "valor": v,
                    "limite": f"≤ {c.n('novato_vida_perdida_max') * 100:.0f}%",
                    "passa": v <= c.n("novato_vida_perdida_max"), "classe": "parcial", "pct": True})
    if nov and c.n("novato_derrota_max") is not None:
        v = sum(j.derrota for j in nov) / len(nov)
        out.append({"item": "teto do novato: derrotas", "valor": v,
                    "limite": f"≤ {c.n('novato_derrota_max') * 100:.0f}%", "passa": v <= c.n("novato_derrota_max"),
                    "classe": "parcial", "pct": True})
    if med and c.n("duracao_s"):
        lo, hi = c.n("duracao_s")
        tempos = [j.ttk_s if j.vitoria else j.ticks / 20.0 for j in med if not j.derrota]
        v = _media(tempos)
        out.append({"item": "duração (bot médio)", "valor": v, "limite": f"{lo:g}–{hi:g} s",
                    "passa": v is not None and lo <= v <= hi and all(j.vitoria or j.derrota for j in med),
                    "classe": "só com o mago", "seg": True})
    if med and c.n("ar_morto_max") is not None:
        v = _media([j.estados.get("ar_morto", 0.0) for j in med if j.estados])
        if v is not None:
            out.append({"item": "ar morto: % da luta (bot médio)", "valor": v,
                        "limite": f"≤ {c.n('ar_morto_max') * 100:.0f}%", "passa": v <= c.n("ar_morto_max"),
                        "classe": "sim", "pct": True})
        v2 = _media([j.ar_morto_max_s for j in med if j.estados])
        if v2 is not None:
            out.append({"item": "ar morto: maior trecho (bot médio)", "valor": v2,
                        "limite": f"≤ {c.n('ar_morto_trecho_max_s'):g} s",
                        "passa": v2 <= c.n("ar_morto_trecho_max_s"), "classe": "sim", "seg": True})
    return out


def inescapaveis(js: list[J.Jogo], minimo: int = 3, taxa: float = 0.5) -> dict:
    """Golpes que acertam o oráculo em pelo menos `taxa` das vezes em que ameaçam (com `minimo` vezes ou mais)."""
    soma = defaultdict(lambda: [0, 0])
    for j in js:
        if j.nivel != "oraculo" or j.invalida:
            continue
        for g, (n, a) in j.golpes_oraculo.items():
            soma[g][0] += n
            soma[g][1] += a
    return {g: {"ameacas": n, "acertos": a, "taxa": a / n} for g, (n, a) in soma.items()
            if n >= minimo and a / n >= taxa}


def veredito(mob: str, js: list[J.Jogo]) -> dict:
    c = K.carregar(mob)
    por_ponto = {p: _itens_ponto(c, js, p) for p in PONTOS}
    nomes = []
    for p in PONTOS:
        for i in por_ponto[p]:
            if i["item"] not in nomes:
                nomes.append(i["item"])
    itens = []
    for nome in nomes:
        vals = {p: next((i for i in por_ponto[p] if i["item"] == nome), None) for p in PONTOS}
        presentes = [v for v in vals.values() if v is not None]
        passa = {v["passa"] for v in presentes}
        base = presentes[0]
        itens.append({"item": nome, "limite": base["limite"], "classe": base["classe"],
                      "valores": {p: (v["valor"] if v else None) for p, v in vals.items()},
                      "pct": base.get("pct"), "seg": base.get("seg"),
                      "passa": all(passa) if passa else None,
                      "selo": "robusto" if len(passa) == 1 and len(presentes) == len(PONTOS)
                      else "depende do jogador" if len(passa) > 1 else "um ponto só"})
    ines = inescapaveis(js)
    if any(j.nivel == "oraculo" for j in js):
        lim = c.n("inescapaveis_max") or 0
        itens.append({"item": "inescapáveis (acertam o oráculo)", "limite": f"≤ {lim}", "classe": "sim",
                      "valores": {"meio": len(ines)}, "passa": len(ines) <= lim, "selo": "robusto",
                      "nota": ", ".join(f"{g} {v['acertos']}/{v['ameacas']}" for g, v in ines.items())})
    # placar por nível (todos os estilos e pontos)
    niveis = {}
    for n in J.ORDEM:
        xs = [j for j in js if j.nivel == n and not j.invalida]
        if xs:
            niveis[n] = {"lutas": len(xs), "placar": _media([j.placar for j in xs]),
                         "vitoria": sum(j.vitoria for j in xs) / len(xs),
                         "derrota": sum(j.derrota for j in xs) / len(xs),
                         "dano": _media([j.dano_levado for j in xs]),
                         "ttk": _media([j.ttk_s for j in xs if j.vitoria]),
                         "estados": {s: _media([j.estados.get(s) for j in xs if j.estados]) for s in J.ESTADOS},
                         "esquiva": _taxa_esquiva(xs)}
    return {"mob": mob, "patamar": c.patamar, "itens": itens, "niveis": niveis, "inescapaveis": ines}


def _taxa_esquiva(xs: list[J.Jogo]):
    tent = [e for j in xs for e in j.esquivas]
    return None if not tent else sum(1 for e in tent if e[2]) / len(tent)


# --- os testes do cérebro e as respostas conhecidas -----------------------------------------------------------------

def portao(js: list[J.Jogo], auto: list[J.Jogo]) -> list[dict]:
    reais = [j for j in js if not T.eh_teste(j.mob)]
    out = []
    ordem = J.ordem_dos_niveis(reais)
    out.append({"teste": "ordem dos níveis (oráculo ≥ bom ≥ médio ≥ novato ≥ inerte)", "ok": not ordem,
                "texto": "vale em todos os mobs" if not ordem else f"{len(ordem)} inversões",
                "detalhe": ordem[:20]})
    plaus = J.plausibilidade(js + auto)
    out.append({"teste": "plausibilidade (giro, ações por minuto, reação)", "ok": not plaus,
                "texto": "todos dentro da faixa humana" if not plaus else f"{len(plaus)} fora", "detalhe": plaus[:20]})
    ac = J.autoconsistencia(auto, T.GOLPE_T)
    out.append({"teste": f"autoconsistência da esquiva (novato × golpe de {T.GOLPE_T} ticks)", "ok": ac["ok"],
                "texto": (f"medida {ac['medida']:.0%} (IC95 {ac['ic95'][0]:.0%}–{ac['ic95'][1]:.0%}), prevista "
                          f"{ac['prevista']:.0%}, {ac['tentativas']} esquivas; cada esquiva contra a conta da janela: "
                          f"{ac['janela_confere']}") if "medida" in ac else ac["texto"], "detalhe": ac})
    parado = [j for j in js if j.mob == "lab_parado" and j.nivel == "inerte" and not j.invalida]
    am = [j.estados.get("ar_morto") for j in parado if j.estados]
    ok = bool(am) and min(am) >= 0.999
    out.append({"teste": "resposta conhecida: mob que nunca ataca × bot inerte = 100% ar morto", "ok": ok,
                "texto": f"ar morto {min(am):.1%} a {max(am):.1%} em {len(am)} lutas" if am else "sem lutas",
                "detalhe": {}})
    ines = inescapaveis([j for j in js if j.mob == "lab_inescapavel"])
    falsos = {m: inescapaveis([j for j in reais if j.mob == m]) for m in sorted({j.mob for j in reais})}
    falsos = {m: v for m, v in falsos.items() if v}
    out.append({"teste": "resposta conhecida: combo inescapável plantado é achado", "ok": "bite" in ines,
                "texto": ("achado: " + ", ".join(f"{g} acerta o oráculo {v['acertos']}/{v['ameacas']}"
                                                  for g, v in ines.items())) if ines else "não achado",
                "detalhe": {"nos_mobs_reais": falsos}})
    return out


# --- página ---------------------------------------------------------------------------------------------------------

def _fmt(v, it) -> str:
    if v is None:
        return "—"
    if v == float("inf"):
        return "∞ (o bom zerou)"
    if it.get("pct"):
        return f"{v * 100:.0f}%"
    if it.get("seg"):
        return f"{_num(v)} s"
    return _num(v, 2) if isinstance(v, float) else str(v)


def _curva(d: dict) -> str:
    """Pressão (vermelho) e oportunidade (azul) de uma luta, em SVG."""
    vida = d["cabecalho"].get("bot_vida_max", 20.0)
    P = J.pressao(d, vida)
    O = [b[8] for b in d["bot"]] if d["bot"] and len(d["bot"][0]) > 8 else []
    n = max(1, len(P))
    w, h = 640, 120
    mx = max([0.05] + P + O)

    def linha(xs, cor):
        pts = " ".join(f"{i * w / n:.1f},{h - x / mx * (h - 4):.1f}" for i, x in enumerate(xs))
        return f"<polyline fill=none stroke='{cor}' stroke-width=1.2 points='{pts}'/>"

    lim = h - J.LIM_PRESSAO / mx * (h - 4)
    return (f"<svg width={w} height={h} style='background:#fafafa;border:1px solid #ddd'>"
            f"<line x1=0 x2={w} y1={lim:.1f} y2={lim:.1f} stroke='#e99' stroke-dasharray=3/>"
            f"{linha(P, '#c33')}{linha(O, '#36c')}</svg>")


def gerar(nome: str) -> tuple[Path, str]:
    todos = J.analisar_lote(nome, LAB / "lutas")
    ja = [j for j in todos if j.mob == "lab_golpe"]        # a autoconsistência da esquiva
    js = [j for j in todos if j.mob != "lab_golpe"]
    mobs = sorted({j.mob for j in js if j.mob != "?"}, key=lambda m: (T.eh_teste(m), m))
    vereditos = {m: veredito(m, [j for j in js if j.mob == m]) for m in mobs}
    testes = portao(js, ja)
    pasta = LAB / "cerebro" / nome
    pasta.mkdir(parents=True, exist_ok=True)
    curvas = {}
    for m in mobs:
        amostra = next((j for j in js if j.mob == m and j.nivel == "medio" and j.ponto == "meio"
                        and not j.invalida), None)
        if amostra:
            curvas[m] = (amostra.id, _curva(M.ler(LAB / "lutas" / nome / f"{amostra.id}.json.gz")))
    (pasta / "index.html").write_text(_html(nome, js, mobs, vereditos, testes, curvas), encoding="utf-8")
    (pasta / "jogos.json").write_text(json.dumps([dict(asdict(j), acoes=dict(j.acoes), skills=dict(j.skills)) for j in js + ja],
                                                 ensure_ascii=False, default=str), encoding="utf-8")
    texto = resumo(nome, js, mobs, vereditos, testes)
    (pasta / "resumo.txt").write_text(texto, encoding="utf-8")
    return pasta / "index.html", texto


def _html(nome, js, mobs, vereditos, testes, curvas) -> str:
    validas = [j for j in js if not j.invalida]
    o = [f"<!doctype html><meta charset=utf-8><title>Cérebro · {_e(nome)}</title><style>{RA.CSS}</style>",
         f"<h1>Laboratório de combate · cérebro (F4) · lote <code>{_e(nome)}</code></h1>",
         f"<div class=mut>{datetime.now():%d/%m/%Y %H:%M} · {len(js)} lutas, {len(validas)} válidas · "
         "corpo conforme desde 2026-12-18 (F2) · cérebro com faixas da literatura (niveis.json), sem gravações do "
         "usuário · personagem de referência: proposta da 5.4 (nível do mob, ⅔ INT, ⅓ VIT, cajado do nível) · "
         f"limiares do ritmo: pressão ≥ {J.LIM_PRESSAO:.0%} da vida em 20 ticks, oportunidade > 0</div>"]
    o.append("<h2>Testes do cérebro (portão da F4)</h2><table><tr><th>teste</th><th></th><th>resultado</th></tr>")
    for t in testes:
        o.append(f"<tr><td>{_e(t['teste'])}</td><td class={'ok' if t['ok'] else 'bad'}>"
                 f"{'passa' if t['ok'] else 'falha'}</td><td class=mut>{_e(t['texto'])}</td></tr>")
    o.append("</table>")
    o.append("<h2>Veredito por mob (o que depende do jogador)</h2><table><tr><th>mob</th><th>patamar</th>"
             "<th>reprovados</th><th>depende do jogador</th><th>placar: inerte · novato · médio · bom · oráculo</th>"
             "</tr>")
    for m in mobs:
        v = vereditos[m]
        rep = [i for i in v["itens"] if i["passa"] is False]
        dep = [i for i in v["itens"] if i["selo"] == "depende do jogador"]
        pl = " · ".join(_num(v["niveis"].get(n, {}).get("placar"), 2) for n in J.ORDEM)
        o.append(f"<tr><td><a href='#m-{_e(m)}'>{_e(m)}</a></td><td>{_e(v['patamar'])}</td>"
                 f"<td class={'bad' if rep else 'ok'}>{len(rep)}/{len(v['itens'])}</td><td>{len(dep)}</td>"
                 f"<td>{pl}</td></tr>")
    o.append("</table>")
    for m in mobs:
        v = vereditos[m]
        o.append(f"<div class=card id='m-{_e(m)}'><h3>{_e(m)} <span class=tag>{_e(v['patamar'])}</span></h3>")
        o.append("<table><tr><th>item do contrato</th><th>favorável</th><th>meio</th><th>desfavorável</th>"
                 "<th>limite</th><th></th><th>selo</th><th>só com o mago?</th></tr>")
        for i in v["itens"]:
            vals = "".join(f"<td>{_e(_fmt(i['valores'].get(p), i))}</td>" for p in PONTOS)
            ok = "ok" if i["passa"] else "bad"
            o.append(f"<tr><td>{_e(i['item'])}{(' <span class=mut>' + _e(i['nota']) + '</span>') if i.get('nota') else ''}"
                     f"</td>{vals}<td>{_e(i['limite'])}</td><td class={ok}>{'passa' if i['passa'] else 'reprova'}"
                     f"</td><td>{_e(i['selo'])}</td><td class=mut>{_e(i['classe'])}</td></tr>")
        o.append("</table><table><tr><th>nível</th><th>lutas</th><th>placar</th><th>vitória</th><th>derrota</th>"
                 "<th>dano levado</th><th>tempo p/ matar</th><th>esquivas que salvaram</th><th>perigo</th>"
                 "<th>janela</th><th>troca</th><th>ar morto</th></tr>")
        for n in J.ORDEM:
            x = v["niveis"].get(n)
            if not x:
                continue
            est = "".join(f"<td>{_num((x['estados'].get(s) or 0) * 100, 0)}%</td>" for s in J.ESTADOS)
            esq = "—" if x["esquiva"] is None else f"{x['esquiva']:.0%}"
            o.append(f"<tr><td>{n}</td><td>{x['lutas']}</td><td>{_num(x['placar'], 2)}</td>"
                     f"<td>{x['vitoria']:.0%}</td><td>{x['derrota']:.0%}</td><td>{_num(x['dano'] * 100, 0)}%</td>"
                     f"<td>{_num(x['ttk'])} s</td><td>{esq}</td>{est}</tr>")
        o.append("</table>")
        if m in curvas:
            lid, svg = curvas[m]
            o.append(f"<div class=mut>pressão (vermelho) × oportunidade (azul) numa luta do médio: <code>{_e(lid)}"
                     f"</code> · no jogo: <code>/lab rever {_e(nome)} {_e(lid)}</code></div>{svg}")
        o.append("</div>")
    return "\n".join(o)


def resumo(nome: str, js: list[J.Jogo], mobs: list[str], vereditos: dict, testes: list[dict]) -> str:
    validas = [j for j in js if not j.invalida]
    out = [f"cérebro (F4) · lote {nome} · {len(js)} lutas, {len(validas)} válidas",
           "TESTES DO CÉREBRO:"]
    for t in testes:
        out.append(f"  [{'ok' if t['ok'] else 'FALHA'}] {t['teste']}: {t['texto']}")
    out.append("REPROVADOS (robusto primeiro; 'só com o mago' fica fora do laço):")
    linhas = []
    for m in mobs:
        if T.eh_teste(m):
            continue
        for i in vereditos[m]["itens"]:
            if i["passa"] is False:
                vals = " / ".join(_fmt(i["valores"].get(p), i) for p in PONTOS)
                linhas.append((0 if i["selo"] == "robusto" else 1, f"  {m} ({vereditos[m]['patamar']}): "
                               f"{i['item']} = {vals} (limite {i['limite']}; {i['selo']}; {i['classe']})"))
    for _, l in sorted(linhas)[:60]:
        out.append(l)
    dep = [(m, i["item"]) for m in mobs for i in vereditos[m]["itens"] if i["selo"] == "depende do jogador"]
    if dep:
        out.append(f"DEPENDE DO JOGADOR: {len(dep)} itens (" + "; ".join(f"{m}: {it}" for m, it in dep[:10]) + ")")
    return "\n".join(out[:80])
