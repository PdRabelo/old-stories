"""A página do balanço (docs/BALANCO_COMBATE.md 6): antes e depois, mob por mob e classe por classe, em HTML local.

`gerar(lote, medidas, contra, restritos)` escreve out/lab/balanco/<lote>.html. "Antes" é medido com a régua de hoje: o
lote antigo passa pelas mesmas medidas e pelo mesmo contrato, só as lutas são as antigas.
"""
from __future__ import annotations

import html
import json
import math
from pathlib import Path

from . import builds as B
from . import diagnostico as D
from . import medidas as MD
from . import numeros as N

PASTA = Path(__file__).resolve().parents[2] / "out" / "lab" / "balanco"
PAPEIS = {"bando": "bando", "comum": "comum", "elite": "elite", "mini-boss": "mini-chefe", "boss": "chefe"}
ESTADOS = (("ataque", "ataca"), ("defesa", "defende"), ("desloca", "anda"), ("parado", "parado"), ("preso", "preso"))
SEM = (("sem_combo", "Kit inteiro apertando o que está pronto, sem planejar a ordem"), ("sem_esquiva", "Kit inteiro sem esquivar"),
       ("sem_bloqueio", "Kit inteiro sem bloquear"))
SKILL = {"golpe": "Golpe básico", "queimadura": "Queimando", "corrosao": "Corrosão"}

CSS = """
.viz{color-scheme:light;--page:#f9f9f9;--s:#fff;--t:#191919;--t2:#666;--grid:#e7e7e7;--band:#ececec;
--c1:#257de0;--c2:#f47230;--c3:#00b894;--c4:#f2a600;--c5:#ee7fac;--antes:#8f8f8f;--crit:#dc3c3d;--ok:#0aac23}
@media (prefers-color-scheme:dark){.viz{color-scheme:dark;--page:#0b0b0b;--s:#191919;--t:#efefef;--t2:#9c9c9c;
--grid:#303030;--band:#2a2a2a;--c1:#338ced;--c2:#e76624;--c3:#00a888;--c4:#d28e05;--c5:#e24d8b;--antes:#8a8a8a}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--t);font:15px/1.5 system-ui,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:32px 20px 80px}h1{font-size:26px;line-height:1.2;margin:0 0 6px}
h2{font-size:18px;margin:40px 0 4px}.sub{color:var(--t2);margin:0 0 14px;max-width:76ch}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:22px 0}
.tile{background:var(--s);border:1px solid var(--grid);border-radius:8px;padding:14px 16px}
.tile .l{color:var(--t2);font-size:13px}.tile .v{font-size:28px;font-weight:600;line-height:1.25}
.tile .d{color:var(--t2);font-size:13px}
.card{background:var(--s);border:1px solid var(--grid);border-radius:8px;padding:16px;overflow-x:auto}
.leg{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--t2);font-size:13px;margin:0 0 10px}
.leg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.leg i.q{border-radius:2px}svg{display:block;font:13px system-ui,"Segoe UI",sans-serif}
svg text{fill:var(--t)}svg .m{fill:var(--t2);font-size:12px}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th{color:var(--t2);font-weight:500;text-align:left;font-size:13px}td,th{padding:7px 10px 7px 0;border-bottom:1px solid var(--grid);vertical-align:top}
.fixa{table-layout:fixed}.fixa td{vertical-align:middle}.fixa td:nth-child(2){padding-right:0}
.pe{margin:8px 0 0;color:var(--t2);font-size:13px}
.n{text-align:right;white-space:nowrap}.mut{color:var(--t2)}
.grade{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:14px}
.grade h3{font-size:14px;margin:0 0 8px;font-weight:600}
#tip{position:fixed;pointer-events:none;background:var(--t);color:var(--page);padding:6px 9px;border-radius:6px;font-size:13px;
max-width:300px;display:none;z-index:9;white-space:pre-line}
[data-tip]{cursor:default}[data-tip]:focus-visible{outline:2px solid var(--c1);outline-offset:2px}
"""

JS = """
const tip=document.getElementById('tip');
function mostra(e,x,y){tip.textContent=e.dataset.tip;tip.style.display='block';
const r=tip.getBoundingClientRect();tip.style.left=Math.min(x+12,innerWidth-r.width-8)+'px';
tip.style.top=(y+r.height+20>innerHeight?y-r.height-12:y+14)+'px'}
document.addEventListener('pointermove',ev=>{const e=ev.target.closest('[data-tip]');
if(e)mostra(e,ev.clientX,ev.clientY);else tip.style.display='none'});
document.addEventListener('focusin',ev=>{const e=ev.target.closest('[data-tip]');
if(e){const r=e.getBoundingClientRect();mostra(e,r.left,r.bottom)}});
document.addEventListener('focusout',()=>tip.style.display='none');
"""


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def _nome_mob(mob: str) -> str:
    d = json.loads((N.DADOS / "mob" / f"{mob}.json").read_text(encoding="utf-8"))
    return d.get("name", mob)


def _nome_skill(s: str) -> str:
    if s in SKILL:
        return SKILL[s]
    arq = N.DADOS / "skill" / f"{s}.json"
    return json.loads(arq.read_text(encoding="utf-8")).get("name", s) if arq.exists() else s


def _s(v) -> str:
    return "—" if v is None or v != v else f"{v:.0f} s" if v >= 10 else f"{v:.1f} s".replace(".", ",")


def _pc(v) -> str:
    return "—" if v is None or v != v else f"{v:.0%}"


def _x(v: float) -> str:
    return f"{v:.2f}".replace(".", ",")


def _trilhos(linhas: list[dict], x, ticks: list[tuple[float, str]], ref: tuple[float, str] | None = None) -> str:
    """Uma linha por item: a faixa pedida (cinza), o antes (cinza cheio) e o depois (azul), numa escala só."""
    alto, topo, larg = 30, 26, 1000
    h = topo + alto * len(linhas) + 8
    o = [f'<svg style="width:100%;min-width:760px;height:auto" viewBox="0 0 {larg} {h}" role="img">']
    for v, rot in ticks:
        o.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{topo - 4}" y2="{h - 6}" stroke="var(--grid)"/>'
                 f'<text class="m" x="{x(v):.1f}" y="14" text-anchor="{"end" if x(v) > larg - 20 else "middle"}">{_e(rot)}</text>')
    for i, r in enumerate(linhas):
        y = topo + alto * i + alto / 2
        o.append(f'<g data-tip="{_e(r["tip"])}" tabindex="0"><rect x="0" y="{y - alto / 2}" width="{larg}" height="{alto}" fill="transparent"/>'
                 f'<text x="0" y="{y + 4.5}">{_e(r["nome"])} <tspan class="m">{_e(r.get("nota", ""))}</tspan></text>')
        if r.get("faixa"):
            a, b = (x(v) for v in r["faixa"])
            o.append(f'<rect x="{a:.1f}" y="{y - 8}" width="{max(2, b - a):.1f}" height="16" rx="3" fill="var(--band)"/>')
        a, b = r.get("antes"), r.get("depois")
        a, b = (v if v is not None and v == v else None for v in (a, b))
        if a is not None and b is not None and abs(x(a) - x(b)) > 12:
            o.append(f'<line x1="{x(a):.1f}" x2="{x(b):.1f}" y1="{y}" y2="{y}" stroke="var(--antes)" stroke-width="1.5"/>')
        if a is not None:
            o.append(f'<circle cx="{x(a):.1f}" cy="{y}" r="5" fill="var(--antes)" stroke="var(--s)" stroke-width="2"/>')
        if b is not None:
            o.append(f'<circle cx="{x(b):.1f}" cy="{y}" r="6.5" fill="var(--c1)" stroke="var(--s)" stroke-width="2"/>')
        o.append("</g>")
    if ref:
        o.append(f'<line x1="{x(ref[0]):.1f}" x2="{x(ref[0]):.1f}" y1="{topo - 4}" y2="{h - 6}" stroke="var(--t2)" '
                 f'stroke-width="1.5" stroke-dasharray="6 4"/>')
    o.append("</svg>")
    return "".join(o)


def _legenda(itens) -> str:
    return '<div class="leg">' + "".join(
        f'<span><i class="{"q" if q else ""}" style="background:var({c})"></i>{_e(t)}</span>' for c, t, q in itens) + "</div>"


def _duracao(fs, antes, m) -> str:
    lo, hi = math.log(2), math.log(450)
    x = lambda v: 250 + (math.log(min(450, max(2, v))) - lo) / (hi - lo) * 740
    ls = []
    for f in fs:
        faixa = m["papeis"][f.papel]["duracao_s"]
        a, d = antes.get(f.mob), f.duracao.get("medio")
        da = a.duracao.get("medio") if a else None
        ls.append({"nome": _nome_mob(f.mob), "nota": PAPEIS[f.papel], "faixa": faixa, "antes": da, "depois": d,
                   "tip": f"{_nome_mob(f.mob)} (nível {f.nivel})\nantes {_s(da)}, agora {_s(d)}\npedido: {faixa[0]} a {faixa[1]} s"})
    return _trilhos(ls, x, [(2, "2 s"), (5, "5 s"), (10, "10 s"), (20, "20 s"), (60, "1 min"), (180, "3 min"), (360, "6 min")])


def _classes(ps, pantes, m) -> str:
    x = lambda v: 250 + (min(2.0, max(0.5, v)) - 0.5) / 1.5 * 740
    lim = m["limites"]["persona_media"]
    ls = [{"nome": p["rotulo"].split(" (")[0], "nota": "", "faixa": lim, "antes": (pantes.get(k) or {}).get("tempo"),
           "depois": p["tempo"],
           "tip": f"{p['rotulo']}\ntempo: {_x(p['tempo'])}× a mediana das outras builds"
                  + (f"\nantes: {_x(pantes[k]['tempo'])}×" if k in pantes and pantes[k]["tempo"] else "")
                  + f"\nvence {_pc(p['vitoria'])}, perde {_pc(p['vida_perdida'])} da vida"}
          for k, p in ps.items() if p["tempo"]]
    return _trilhos(ls, x, [(0.5, "0,5×"), (0.75, "0,75×"), (1.0, "1×"), (1.33, "1,33×"), (2.0, "2×")], (1.0, "mediana"))


def _basico(ps, pantes, m) -> str:
    """Quanto do dano é golpe básico, por build: a faixa é o que a classe aceita."""
    x = lambda v: 250 + min(1.0, max(0.0, v)) * 740
    lim = m["variedade"]["basico"]
    ls = [{"nome": p["rotulo"].split(" (")[0], "faixa": (0, lim[B.personas()[k].classe]),
           "antes": (pantes.get(k) or {}).get("basico"), "depois": p["basico"],
           "tip": f"{p['rotulo']}\n{_pc(p['basico'])} do dano é golpe básico"
                  + (f"\nantes: {_pc(pantes[k]['basico'])}" if k in pantes else "")} for k, p in ps.items() if B.personas()[k].classe in lim]
    return _trilhos(ls, x, [(0, "0%"), (0.25, "25%"), (0.5, "50%"), (0.75, "75%"), (1.0, "100%")])


def _ritmo(ps, pantes) -> str:
    """O ritmo de skill de cada build; em cinza, o de antes."""
    num = lambda v, un="": "—" if v is None or v != v else f"{v:.1f}".replace(".", ",") + un
    cols = (("uma skill a cada", "skill_s", lambda v: num(v, " s")), ("maior trecho só clicando", "so_clique_s", lambda v: num(v, " s")),
            ("combos por minuto", "arremates_min", num), ("dano que é do combo", "premio", _pc), ("skills trocadas", "trocas", _pc))
    o = []
    for k, p in ps.items():
        if B.personas()[k].classe not in D.metas()["variedade"]["basico"]:
            continue                                                # o Aprendiz não tem skill
        a = pantes.get(k)
        if a and a["premio"] > 0 and not a["arremates_min"]:
            a = {**a, "arremates_min": None}                    # lote de antes de a telemetria contar as reações
        o.append(f'<tr><td>{_e(p["rotulo"].split(" (")[0])}</td>' + "".join(
            f'<td class="n">{f(p[c])}' + (f'<br><span class="mut">{f(a[c])}</span>' if a else "") + "</td>" for _, c, f in cols) + "</tr>")
    return "<table><tr><th>build</th>" + "".join(f'<th class="n">{t}</th>' for t, _, _ in cols) + f'</tr>{"".join(o)}</table>'


def _pilha(ps) -> str:
    o = []
    for p in ps.values():
        tot = sum(p[k] for k, _ in ESTADOS[:4]) or 1
        partes = [(rot, p[k] / max(1, tot), f"--c{i + 1}") for i, (k, rot) in enumerate(ESTADOS[:4])]
        segs = "".join(f'<div data-tip="{_e(p["rotulo"])}\n{rot} {_pc(v)} do tempo" tabindex="0" style="flex:{v:.4f} 0 0;'
                       f'background:var({c});height:18px"></div>' for rot, v, c in partes if v > 0.004)
        o.append(f'<tr><td style="width:250px">{_e(p["rotulo"].split(" (")[0])}</td><td><div style="display:flex;gap:2px;'
                 f'border-radius:4px;overflow:hidden">{segs}</div></td>'
                 + "".join(f'<td class="n mut">{_pc(v)}</td>' for _, v, _ in partes) + "</tr>")
    cab = "".join(f'<th class="n">{rot}</th>' for _, rot in ESTADOS[:4])
    return f'<table><tr><th>build</th><th>tempo da luta</th>{cab}</tr>{"".join(o)}</table>'


def _so_uma(rr: dict, lim: float) -> str:
    o = []
    for pid, d in rr.items():
        so = sorted(((k[3:], v) for k, v in d.items() if k.startswith("so-")), key=lambda kv: -kv[1]["razao"])
        if not so:
            continue
        linhas = []
        for s, v in so:
            w = min(1.2, v["razao"]) / 1.2 * 100
            linhas.append(f'<tr data-tip="Só {_e(_nome_skill(s))}: {_pc(v["razao"])} do resultado do kit inteiro\nem {v["de"]} mobs, '
                          f'o melhor caso foi {_pc(v["pior"])}" tabindex="0"><td style="width:44%">{_e(_nome_skill(s))}</td><td>'
                          f'<div style="position:relative;height:14px"><div style="width:{w:.1f}%;height:14px;background:var(--c1);'
                          f'border-radius:0 4px 4px 0"></div><div style="position:absolute;left:{lim / 1.2 * 100:.1f}%;top:-5px;bottom:-5px;'
                          f'border-left:1.5px dashed var(--t2)"></div></div></td><td class="n" style="width:15%">{_pc(v["razao"])}</td></tr>')
        pe = "".join(f'<p class="pe">{rot}: {_pc(d[k]["razao"])}</p>' for k, rot in SEM if k in d)
        o.append(f'<div class="card"><h3>{_e(B.personas()[pid].rotulo.split(" (")[0])}</h3><table class="fixa">{"".join(linhas)}</table>{pe}</div>')
    return f'<div class="grade">{"".join(o)}</div>'


def _tabela(fs, antes) -> str:
    o = []
    for f in fs:
        a = antes.get(f.mob)
        t = f.trecho or {}
        rest = "<br>".join(_e((x.fase + ": " if x.fase else "") + x.texto) for x in f.acusacoes if x.severidade >= 2)
        o.append(f'<tr><td>{_e(_nome_mob(f.mob))}<br><span class="mut">nível {f.nivel}, {PAPEIS[f.papel]}</span></td>'
                 f'<td class="n">{f.vida:.0f}{f"<br><span class=mut>{a.vida:.0f}</span>" if a else ""}</td>'
                 f'<td class="n">{_s(f.duracao.get("medio"))}{f"<br><span class=mut>{_s(a.duracao.get("medio"))}</span>" if a else ""}</td>'
                 f'<td class="n">{" / ".join(_pc(f.vitoria.get(h)) for h in D.HABS)}'
                 + (f'<br><span class="mut">{" / ".join(_pc(a.vitoria.get(h)) for h in D.HABS)}</span>' if a else "") + "</td>"
                 f'<td class="n">{t.get("ameacas_min", 0):.0f}{f"<br><span class=mut>{(a.trecho or {}).get("ameacas_min", 0):.0f}</span>" if a else ""}</td>'
                 f'<td>{rest or "<span class=mut>nada</span>"}</td></tr>')
    return ('<table><tr><th>mob</th><th class="n">vida</th><th class="n">duração</th><th class="n">vitória: novato / médio / bom</th>'
            '<th class="n">ameaças por min</th><th>o que ainda acusa</th></tr>' + "".join(o) + "</table>")


def _graves(fs) -> int:
    return sum(1 for f in fs for a in f.acusacoes if a.severidade >= 2)


def gerar(nome: str, ms: list, contra: str | None = None, restritos: list[str] | None = None, nota: str | None = None) -> Path:
    m = D.metas()
    fs = D.fichas(ms)
    # mob que saiu do jogo não entra no "antes"
    velhas = [x for x in MD.lote(contra) if (N.DADOS / "mob" / f"{x.mob}.json").exists()] if contra else []
    fa = D.fichas(velhas) if velhas else []
    antes = {f.mob: f for f in fa}
    ps = D.personas(ms, fs)
    pantes = D.personas(velhas, fa) if velhas else {}
    dentro = lambda f: all(a.tipo not in ("curta", "longa", "facil", "dificil") for a in f.acusacoes)
    tecnicas = [p["tempo"] for k, p in ps.items() if p["tempo"] and not D.afoita(k)]
    tec_a = [p["tempo"] for k, p in pantes.items() if p["tempo"] and not D.afoita(k)]
    tiles = [("Lutas simuladas", f"{len(ms)}", f"{sum(1 for x in ms if x.invalida)} inválidas"),
             ("Mobs com duração e vitória no alvo", f"{sum(map(dentro, fs))} de {len(fs)}",
              f"antes: {sum(map(dentro, fa))} de {len(fa)}" if fa else ""),
             ("Problemas acusados", f"{_graves(fs)}", f"antes: {_graves(fa)}" if fa else ""),
             ("Da build mais rápida à mais lenta", f"{_x(max(tecnicas) / min(tecnicas))}×",
              f"antes: {_x(max(tec_a) / min(tec_a))}×" if tec_a else "")]
    p = [f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
         f'<title>Balanço de combate: {_e(nome)}</title><style>{CSS}</style><body class="viz"><main>',
         "<h1>Balanço de combate</h1>",
         f'<p class="sub">Lote {_e(nome)}' + (f", comparado com {_e(contra)} medido pela mesma régua" if contra else "")
         + ". Jogadores simulados com builds da árvore, em três níveis de habilidade.</p>",
         f'<p class="sub">{_e(nota)}</p>' if nota else "",
         '<div class="tiles">' + "".join(f'<div class="tile"><div class="l">{_e(a)}</div><div class="v">{_e(b)}</div><div class="d">{_e(c)}</div></div>'
                                         for a, b, c in tiles) + "</div>",
         "<h2>Quanto dura cada luta</h2>",
         '<p class="sub">Mediana das vitórias do jogador médio. A faixa cinza é o que o papel do mob pede. A escala dobra a cada passo.</p>',
         '<div class="card">', _legenda(([("--antes", "antes", False)] if fa else []) + [("--c1", "agora", False), ("--band", "pedido", True)]),
         _duracao(fs, antes, m), "</div>",
         "<h2>As builds entre si</h2>",
         '<p class="sub">Tempo para matar os mesmos mobs, contra a mediana das outras builds do nível. Abaixo de 1× mata mais rápido. '
         'As "porra-louca" ignoram a defesa de propósito: matam rápido ou morrem.</p>',
         '<div class="card">', _legenda(([("--antes", "antes", False)] if pantes else []) + [("--c1", "agora", False), ("--band", "aceito", True)]),
         _classes(ps, pantes, m), "</div>",
         "<h2>Clique ou skill</h2>",
         '<p class="sub">Quanto do dano sai do golpe básico (sequência e pesado). A faixa cinza é o que a classe aceita.</p>',
         '<div class="card">', _legenda(([("--antes", "antes", False)] if pantes else []) + [("--c1", "agora", False), ("--band", "aceito", True)]),
         _basico(ps, pantes, m), "</div>",
         '<p class="sub" style="margin-top:14px">O ritmo das skills. "Dano que é do combo" é o que só existe por emendar uma skill na outra: '
         + f'o a mais do arremate e as reações do mago. Pedido: de {_pc(m["variedade"]["premio"][0])} a {_pc(m["variedade"]["premio"][1])}.'
         + (" Em cinza, antes." if pantes else "") + "</p>",
         '<div class="card">', _ritmo(ps, pantes), "</div>",
         "<h2>O que o jogador faz durante a luta</h2>",
         '<p class="sub">Fração do tempo de luta, jogador médio, todos os mobs do nível.</p>',
         '<div class="card">', _legenda([(f"--c{i + 1}", rot, True) for i, (_, rot) in enumerate(ESTADOS[:4])]), _pilha(ps), "</div>"]
    if restritos:
        rs = [x for lote in restritos for x in D.restrito(MD.lote(lote))]
        p += ["<h2>Dá para ganhar apertando uma tecla só?</h2>",
              f'<p class="sub">O resultado de lutar com uma única skill, contra o do kit inteiro. Acima da linha tracejada '
              f'({_pc(m["limites"]["so_uma"])}) a skill basta sozinha, e o resto do kit não faz diferença.</p>',
              _so_uma(D.resumo_restrito(rs), m["limites"]["so_uma"])]
    p += ["<h2>Mob por mob</h2>",
          '<p class="sub">' + ("Em cinza, o valor de antes. " if fa else "")
          + "A vitória dos mini-chefes, elites e do chefe não conta as builds porra-louca.</p>",
          f'<div class="card">{_tabela(fs, antes)}</div>',
          f'</main><div id="tip"></div><script>{JS}</script></body></html>']
    PASTA.mkdir(parents=True, exist_ok=True)
    arq = PASTA / f"{nome}.html"
    arq.write_text("\n".join(p), encoding="utf-8", newline="\n")
    return arq
