"""A página e o resumo da arena (F3; docs/LAB_COMBATE.md 7.2 a 7.4, a parte do mob).

`gerar(lote)` lê as lutas do lote, tira as métricas (metricas.py), confere o contrato do patamar no que dá para
conferir sem cérebro e escreve:
- out/lab/arena/<lote>/index.html: o selo, o veredito por mob, a tabela por golpe, os defeitos com semente e o
  comando para rever no jogo, e o replay visto de cima de uma amostra de cada defeito;
- out/lab/arena/<lote>/resumo.txt: até ~80 linhas para o agente (reprovados por gravidade, com evidência e semente);
- out/lab/arena/<lote>/metricas.json: tudo por luta, para descer quando precisar.

Os vereditos da F3 são do mob com bots sem cérebro: o inerte mede a ameaça mínima e os erros contra alvo parado, os
outros exercitam a navegação. O que depende do jogador (habilidade importa, duração, ar morto inteiro) é da F4.
"""
from __future__ import annotations

import html
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from . import arenas as A
from . import contrato as K
from . import metricas as M

LAB = Path(__file__).resolve().parents[1] / "out" / "lab"
GRAVES = ("luta_invalida", "erra_parado", "emenda_voando", "travado", "volta_sob_ataque", "impasse", "alvo_perdido", "queda_mob",
          "oscila", "queda_bot")
NOMES = {
    "luta_invalida": "luta inválida (o laboratório falhou)",
    "erra_parado": "golpe que erra o bot parado",
    "emenda_voando": "golpe que sai com o bot voando e erra",
    "travado": "travado (quer andar e não anda)",
    "volta_sob_ataque": "volta para casa sob ataque",
    "impasse": "impasse (apanha sem ameaçar)",
    "alvo_perdido": "perdeu o alvo sem desistir",
    "queda_mob": "mob caiu e se machucou",
    "oscila": "oscila (vai e volta)",
    "queda_bot": "bot caiu (empurrado da beira?)",
}


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def _med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def _num(x, casas=1) -> str:
    return "—" if x is None else f"{x:.{casas}f}".replace(".", ",")


# --- veredito por mob ----------------------------------------------------------------------------------------------
def veredito(mob: str, rs: list[M.Resultado]) -> dict:
    c = K.carregar(mob)
    validas = [r for r in rs if not r.invalida]
    inerte_plano = [r for r in validas if r.bot == "inerte" and r.arena == "plano"]
    ttk = [r.ticks / 20 if r.motivo == "derrota" else None for r in inerte_plano]
    # kit e repetição: com o bot que fica no lugar (inerte e parado), onde o mob tem o kit todo ao alcance; contra
    # quem foge, só o golpe que fecha distância serve, e repetir ele é a resposta certa
    engajou = [r for r in validas if r.aggro is not None and r.bot in ("inerte", "parado")]
    itens = []

    def item(nome, valor, limite, passa, sementes=None, nota=""):
        itens.append({"item": nome, "valor": valor, "limite": limite, "passa": passa, "sementes": sementes,
                      "nota": nota})

    # bugs (0 em todo patamar)
    defeitos = Counter(d.tipo for r in rs for d in r.defeitos)
    bugs = sum(defeitos[t] for t in ("erra_parado", "travado", "volta_sob_ataque", "impasse", "alvo_perdido",
                                     "oscila", "queda_mob"))
    emendas = defeitos.get("emenda_voando", 0)
    if emendas:
        item("golpe que sai com o bot voando do anterior e erra", emendas, "registra", True,
             nota="emenda que não fecha (contrato: emendas ≥ 90%); a conta mede a taxa")
    item("bugs de navegação e golpe que erra parado", bugs, 0, bugs == 0,
         nota=", ".join(f"{NOMES[t].split(' (')[0]} {n}" for t, n in defeitos.most_common() if t in GRAVES
                        and t not in ("luta_invalida", "queda_bot")))
    # ameaça mínima
    lim = c.n("ameaca_minima_s")
    if inerte_plano:
        mortes = [t for t in ttk if t is not None]
        med = _med(mortes) if len(mortes) == len(ttk) else None
        todas = len(mortes) == len(ttk)
        passa = todas and med is not None and lim is not None and med <= lim
        sem = sum(1 for t in mortes if lim is not None and t <= lim)
        item("ameaça mínima (tempo para matar o inerte, plano)",
             f"{_num(med)} s" if todas else f"{len(mortes)}/{len(ttk)} mataram", f"≤ {lim} s", passa,
             f"{sem}/{len(ttk)} sementes dentro")
    # ameaças por minuto (inerte, plano, desde o aggro)
    faixa = c.n("ameacas_por_minuto")
    apm = [r.ameacas_min for r in inerte_plano if r.aggro is not None]
    if apm and faixa:
        med = _med(apm)
        dentro = sum(1 for x in apm if faixa[0] <= x <= faixa[1])
        item("ameaças por minuto (inerte, plano)", f"{_num(med)}", f"{faixa[0]}–{faixa[1]}",
             faixa[0] <= med <= faixa[1], f"{dentro}/{len(apm)} sementes dentro")
    # maior trecho sem ameaça (a parte do mob do ar morto), inerte plano
    lim_trecho = c.n("ar_morto_trecho_max_s")
    trechos = [r.maior_sem_ameaca_s for r in inerte_plano if r.aggro is not None]
    if trechos and lim_trecho:
        med = _med(trechos)
        item("maior trecho sem ameaça (inerte, plano)", f"{_num(med)} s", f"≤ {lim_trecho} s", med <= lim_trecho,
             f"{sum(1 for t in trechos if t <= lim_trecho)}/{len(trechos)} sementes dentro",
             "só a metade do mob do ar morto: a oportunidade do jogador entra na F4")
    # kit usado (lutas em que ele engajou)
    lim_kit = c.n("kit_usado_min")
    kits = [r.kit_usado for r in engajou if r.kit]
    if kits and lim_kit is not None:
        med = _med(kits)
        item("kit usado (inerte e parado, com aggro)", f"{med * 100:.0f}%", f"≥ {lim_kit * 100:.0f}%",
             med >= lim_kit)
    # repetição
    lim_rep = c.n("repeticao_max")
    reps = [r.sequencia_max for r in engajou]
    if reps and lim_rep:
        p90 = sorted(reps)[int(0.9 * (len(reps) - 1))]
        item("máximo do mesmo golpe seguido (p90, inerte e parado)", p90, f"≤ {lim_rep}", p90 <= lim_rep,
             nota=f"máximo visto {max(reps)}")
    # golpe rápido
    lim_rap = c.n("golpe_rapido_dano_max")
    rap = [r.dano_rapido_max for r in validas if r.dano_rapido_max > 0]
    if lim_rap is not None:
        mx = max(rap) if rap else 0.0
        item("dano de golpe abaixo do preparo mínimo (maior impacto)", f"{mx * 100:.0f}% da vida",
             f"≤ {lim_rap * 100:.0f}%", mx <= lim_rap)
    return {"mob": mob, "patamar": c.patamar, "itens": itens, "validas": len(validas), "lutas": len(rs),
            "defeitos": dict(defeitos)}


def tabela_golpes(rs: list[M.Resultado]) -> list[dict]:
    saiu = Counter()
    desf = defaultdict(Counter)
    emp = defaultdict(list)
    for r in rs:
        if r.invalida:
            continue
        saiu.update(r.golpes)
        for k, v in r.impactos.items():
            desf[k].update(v)
        for k, v in r.empurroes.items():
            emp[k].append(v)
    linhas = []
    for k in sorted(desf):
        tot = sum(desf[k].values())
        linhas.append({"impacto": k, "saiu": saiu.get(k.split("#")[0].split("/")[0], 0), "impactos": tot,
                       "acertou": desf[k].get("acertou", 0), "desfechos": dict(desf[k]),
                       "empurrao": _med(emp[k])})
    return linhas


def por_bot(rs: list[M.Resultado]) -> list[dict]:
    out = []
    for b in ("inerte", "parado", "fujao", "andarilho"):
        x = [r for r in rs if r.bot == b and not r.invalida]
        if not x:
            continue
        mot = Counter(r.motivo for r in x)
        out.append({"bot": b, "lutas": len(x), "derrota": mot.get("derrota", 0), "vitoria": mot.get("vitoria", 0),
                    "tempo": mot.get("tempo", 0), "aggro": sum(1 for r in x if r.aggro is not None),
                    "ameacas_min": _med([r.ameacas_min for r in x if r.aggro is not None]),
                    "duracao": _med([r.ticks / 20 for r in x]),
                    "vida_perdida": _med([r.vida_perdida for r in x])})
    return out


# --- replay visto de cima -----------------------------------------------------------------------------------------
def _mapa(arena: str) -> dict:
    """A arena vista de cima: altura do topo e tipo de cada coluna (x, z de -25 a 25)."""
    ar = next(a for a in A.todas() if a.id == arena)
    top: dict[tuple[int, int], tuple[int, str]] = {}
    for b in A.paredes() + ar.blocos:
        x1, y1, z1, x2, y2, z2, bloco = b
        for x in range(min(x1, x2), max(x1, x2) + 1):
            if abs(x) > 25:
                continue
            for z in range(min(z1, z2), max(z1, z2) + 1):
                if abs(z) > 25:
                    continue
                ytop = max(y1, y2)
                cur = top.get((x, z))
                if bloco == "minecraft:air":
                    if cur and cur[0] >= min(y1, y2):
                        top[(x, z)] = (min(y1, y2) - 1, "minecraft:dirt")
                    continue
                if cur is None or ytop >= cur[0]:
                    top[(x, z)] = (ytop, bloco)
    linhas = []
    for z in range(-25, 26):
        linha = []
        for x in range(-25, 26):
            y, b = top.get((x, z), (-9, "air"))
            tipo = ("p" if "brick" in b else "a" if "water" in b else "f" if "leaves" in b else
                    "t" if "log" in b else "g")
            linha.append([y, tipo])
        linhas.append(linha)
    return {"linhas": linhas}


def amostra(nome: str, d: M.Defeito | None, luta_id: str, janela: int = 400) -> dict | None:
    arq = LAB / "lutas" / nome / f"{luta_id}.json.gz"
    if not arq.exists():
        return None
    x = M.ler(arq)
    n = len(x["bot"])
    t = d.tick if d else 0
    a, b = max(0, t - janela // 2), min(n, t + janela // 2)
    if d is None:
        a, b = 0, min(n, janela)
    bot = [[round(r[0], 2), round(r[2], 2), round(r[3]), r[4], round(r[1], 2)] for r in x["bot"][a:b]]
    mobs = []
    for m in x["mobs"]:
        k0 = m["k0"]
        linhas = []
        for i, r in enumerate(m["linhas"]):
            k = k0 + i
            if a <= k < b:
                linhas.append([k - a, round(r[0], 2), round(r[2], 2), round(r[3]), r[4], int(r[5]), int(r[6])])
        if linhas:
            tipo = x["cabecalho"]["mob"] if m["principal"] else m["tipo"]
            mobs.append({"tipo": tipo.split(":")[-1], "principal": m["principal"], "largura": m["largura"],
                         "vida_max": m["vida_max"], "linhas": linhas})
    ev = []
    for e in x["eventos"]:
        if a <= e["t"] < b and e["tipo"] in ("golpe", "impacto", "dano_bot", "dano_mob", "nota", "skill", "morreu"):
            ev.append({k: v for k, v in e.items() if k in ("t", "tipo", "golpe", "desfecho", "ameaca", "valor",
                                                         "texto", "slot", "falta", "mob")} | {"t": e["t"] - a})
    return {"luta": luta_id, "arena": x["cabecalho"]["arena"], "inicio": a, "bot": bot, "mobs": mobs,
            "eventos": ev, "estados": x["estados"], "vida_max": x["cabecalho"].get("bot_vida_max", 20),
            "defeito": d.json() if d else None, "foco": (t - a) if d else 0}


# --- página -------------------------------------------------------------------------------------------------------
CSS = """
:root{--bg:#fff;--fg:#1d1d1f;--mut:#6b6b70;--line:#e3e3e8;--card:#f7f7f9;--ok:#1f7a3a;--bad:#b3261e;--warn:#8a5a00;
--blue:#2f6fb3;--orange:#d9822b}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececf0;--mut:#9a9aa2;--line:#2c2c31;--card:#1c1c20;
--ok:#5cc47e;--bad:#ff7b72;--warn:#e3b341;--blue:#6aa7e8;--orange:#f0a35e}}
body{font:14px/1.45 system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);margin:24px;max-width:1280px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}h3{font-size:15px;margin:16px 0 6px}
.mut{color:var(--mut)}table{border-collapse:collapse;margin:6px 0 12px;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid var(--line);padding:4px 10px 4px 0;text-align:left;vertical-align:top}
th{font-weight:600;color:var(--mut);font-size:12px}.ok{color:var(--ok)}.bad{color:var(--bad)}.warn{color:var(--warn)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:12px 0}
code{font:12px ui-monospace,Consolas,monospace;background:var(--card);padding:1px 4px;border-radius:4px}
.tag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:9px;border:1px solid var(--line);margin-right:4px}
#viewer{position:sticky;top:8px}canvas{background:var(--card);border:1px solid var(--line);border-radius:8px}
button{font:inherit;padding:2px 10px;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--fg)}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 560px;gap:24px}a{color:var(--blue)}
.evlog{font:12px ui-monospace,Consolas,monospace;height:180px;overflow:auto;border:1px solid var(--line);
border-radius:6px;padding:4px 8px}
"""

JS = r"""
const S = JSON.parse(document.getElementById('amostras').textContent);
const cv = document.getElementById('cv'), cx = cv.getContext('2d');
let cur = null, t = 0, playing = false, speed = 1, acc = 0, last = 0;
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function load(i){ cur = S[i]; t = cur.foco || 0; document.getElementById('sl').max = cur.bot.length-1;
  document.getElementById('titulo').textContent = cur.luta + (cur.defeito ? ' — ' + cur.defeito.texto : '');
  document.getElementById('cmd').textContent = '/lab rever ' + LOTE + ' ' + cur.luta;
  draw(); window.scrollTo({top:0,behavior:'smooth'}); }
function P(x,z){ const s = cv.width/52; return [(x+26)*s, (z+26)*s]; }
function draw(){ if(!cur) return; const s = cv.width/52; cx.clearRect(0,0,cv.width,cv.height);
  const m = MAPAS[cur.arena];
  for (let zi=0; zi<51; zi++) for (let xi=0; xi<51; xi++){ const [y,tp]=m.linhas[zi][xi];
    let c = tp=='p' ? '#7a7a80' : tp=='a' ? '#3d7fd6' : tp=='f' ? '#3f8f4a' : tp=='t' ? '#6b4a2b' : null;
    if(!c){ const v = Math.max(0, Math.min(1, (y+4)/10)); const g = Math.round(110+120*v); c = `rgb(${g-40},${g},${g-60})`; }
    cx.fillStyle = c; cx.fillRect((xi+0.5)*s, (zi+0.5)*s, s+0.5, s+0.5); }
  // rastro do bot
  cx.strokeStyle = css('--blue'); cx.globalAlpha = .35; cx.beginPath();
  for (let k=Math.max(0,t-100); k<=t; k++){ const b=cur.bot[k]; const [px,pz]=P(b[0],b[1]); k==Math.max(0,t-100)?cx.moveTo(px,pz):cx.lineTo(px,pz);} cx.stroke(); cx.globalAlpha=1;
  const b = cur.bot[t]; dot(b[0], b[1], b[2], css('--blue'), 0.3, 'bot ' + b[3].toFixed(0));
  let st = '';
  for (const mob of cur.mobs){ const r = mob.linhas.find(l => l[0]==t); if(!r) continue;
    const morto = r[5] & 64; dot(r[1], r[2], r[3], morto ? '#888' : css('--orange'), mob.largura/2,
      mob.tipo + ' ' + r[4].toFixed(0)); if (mob.principal) st = cur.estados[r[6]] + ((r[5]&1)?' · alvo: bot':' · sem alvo') + ((r[5]&2)?' · caminho':'') + ((r[5]&16)?' · voltando':''); }
  // impactos deste tick
  for (const e of cur.eventos) if (e.tipo=='impacto' && Math.abs(e.t - t) <= 3){ const [px,pz]=P(b[0],b[1]);
    cx.strokeStyle = e.desfecho=='acertou' ? css('--bad') : css('--mut'); cx.lineWidth = 2; cx.beginPath();
    cx.arc(px,pz, s*1.2, 0, 7); cx.stroke(); cx.lineWidth = 1; }
  document.getElementById('estado').textContent = `tick ${cur.inicio + t} (${((cur.inicio+t)/20).toFixed(1)} s) · ${st}`;
  document.getElementById('sl').value = t;
  const log = document.getElementById('log'); log.innerHTML = cur.eventos.filter(e => e.t <= t && e.t > t-200)
    .slice(-14).map(e => `<div>${((cur.inicio+e.t)/20).toFixed(1)}s ${e.tipo} ${e.golpe||''} ${e.desfecho||''}${e.ameaca?' ⚠':''} ${e.valor!=null?e.valor:''} ${e.texto||''}</div>`).join('');
  log.scrollTop = log.scrollHeight; }
function dot(x,z,yaw,c,r,label){ const s = cv.width/52; const [px,pz] = P(x,z);
  cx.fillStyle = c; cx.beginPath(); cx.arc(px,pz, Math.max(3, r*s), 0, 7); cx.fill();
  const a = (yaw+90)*Math.PI/180; cx.strokeStyle = c; cx.beginPath(); cx.moveTo(px,pz);
  cx.lineTo(px + Math.cos(a)*s*1.6, pz + Math.sin(a)*s*1.6); cx.stroke();
  cx.fillStyle = css('--fg'); cx.font = '11px system-ui'; cx.fillText(label, px+6, pz-6); }
function loop(ts){ if(playing){ acc += (ts-last)/50*speed; while(acc>=1 && cur){ acc-=1; t=Math.min(t+1, cur.bot.length-1);} draw(); }
  last = ts; requestAnimationFrame(loop); }
requestAnimationFrame(loop);
document.getElementById('sl').oninput = e => { t = +e.target.value; draw(); };
document.getElementById('pp').onclick = () => { playing = !playing; };
document.getElementById('vel').onchange = e => { speed = +e.target.value; };
document.querySelectorAll('[data-a]').forEach(el => el.onclick = ev => { ev.preventDefault(); load(+el.dataset.a); });
if (S.length) load(0);
"""


def gerar(nome: str) -> tuple[Path, str]:
    saida = LAB / "arena" / nome
    saida.mkdir(parents=True, exist_ok=True)
    rs = M.analisar_lote(nome, LAB / "lutas")
    por_mob = defaultdict(list)
    for r in rs:
        por_mob[r.mob].append(r)
    mobs = sorted(m for m in por_mob if m != "?")
    vereditos = {m: veredito(m, por_mob[m]) for m in mobs}
    # amostras: até 2 por (mob, tipo de defeito), mais uma luta do inerte no plano por mob
    amostras, idx = [], {}
    for m in mobs:
        vistos = Counter()
        for r in por_mob[m]:
            for d in r.defeitos:
                if vistos[d.tipo] < 2:
                    a = amostra(nome, d, r.id)
                    if a:
                        idx[(r.id, d.tipo, d.tick)] = len(amostras)
                        amostras.append(a)
                        vistos[d.tipo] += 1
        ref = next((r for r in por_mob[m] if r.bot == "parado" and r.arena == "plano" and not r.invalida), None)
        if ref:
            a = amostra(nome, None, ref.id, janela=600)
            if a:
                idx[(ref.id, "ref", 0)] = len(amostras)
                amostras.append(a)
    mapas = {a: _mapa(a) for a in {s["arena"] for s in amostras}}
    (saida / "metricas.json").write_text(json.dumps([{**{k: v for k, v in r.__dict__.items() if k != "defeitos"},
                                                       "golpes": dict(r.golpes),
                                                       "defeitos": [d.json() for d in r.defeitos]}
                                                      for r in rs], ensure_ascii=False), encoding="utf-8")
    texto = resumo(nome, rs, vereditos)
    (saida / "resumo.txt").write_text(texto, encoding="utf-8")
    p = saida / "index.html"
    p.write_text(_html(nome, rs, por_mob, mobs, vereditos, amostras, idx, mapas), encoding="utf-8")
    return p, texto


def _html(nome, rs, por_mob, mobs, vereditos, amostras, idx, mapas) -> str:
    validas = [r for r in rs if not r.invalida]
    inval = [r for r in rs if r.invalida]
    o = [f"<!doctype html><meta charset=utf-8><title>Arena · {_e(nome)}</title><style>{CSS}</style>",
         f"<h1>Laboratório de combate · arena (F3) · lote <code>{_e(nome)}</code></h1>",
         f"<div class=mut>{datetime.now():%d/%m/%Y %H:%M} · {len(rs)} lutas, {len(validas)} válidas, "
         f"{len(inval)} inválidas · bots sem cérebro (inerte, parado, fujão, andarilho) · "
         "corpo conforme desde 2026-12-18 (F2: 30/30 roteiros, erro zero contra o cliente real) · "
         "determinismo: replay idêntico e cópias em paralelo idênticas</div>",
         "<div class=grid><div>"]
    # veredito por mob
    o.append("<h2>Veredito por mob (o que dá para julgar sem cérebro)</h2>")
    o.append("<table><tr><th>mob</th><th>patamar</th><th>itens reprovados</th><th>defeitos</th></tr>")
    for m in mobs:
        v = vereditos[m]
        rep = [i for i in v["itens"] if not i["passa"]]
        df = sum(n for t, n in v["defeitos"].items() if t != "queda_bot")
        o.append(f"<tr><td><a href='#m-{_e(m)}'>{_e(m)}</a></td><td>{_e(v['patamar'])}</td>"
                 f"<td class={'bad' if rep else 'ok'}>{len(rep)}/{len(v['itens'])}</td>"
                 f"<td class={'bad' if df else 'ok'}>{df}</td></tr>")
    o.append("</table>")
    for m in mobs:
        v = vereditos[m]
        o.append(f"<div class=card id='m-{_e(m)}'><h3>{_e(m)} <span class=tag>{_e(v['patamar'])}</span> "
                 f"<span class=mut>{v['validas']}/{v['lutas']} lutas válidas</span></h3>")
        o.append("<table><tr><th>item do contrato</th><th>valor</th><th>limite</th><th></th><th>sementes</th>"
                 "<th>nota</th></tr>")
        for i in v["itens"]:
            o.append(f"<tr><td>{_e(i['item'])}</td><td>{_e(i['valor'])}</td><td>{_e(i['limite'])}</td>"
                     f"<td class={'ok' if i['passa'] else 'bad'}>{'passa' if i['passa'] else 'reprova'}</td>"
                     f"<td class=mut>{_e(i['sementes'] or '')}</td><td class=mut>{_e(i['nota'])}</td></tr>")
        o.append("</table><table><tr><th>bot</th><th>lutas</th><th>aggro</th><th>bot morreu</th><th>mob morreu</th>"
                 "<th>tempo esgotou</th><th>ameaças/min</th><th>duração (med.)</th><th>vida perdida (med.)</th></tr>")
        for b in por_bot(por_mob[m]):
            o.append(f"<tr><td>{b['bot']}</td><td>{b['lutas']}</td><td>{b['aggro']}</td><td>{b['derrota']}</td>"
                     f"<td>{b['vitoria']}</td><td>{b['tempo']}</td><td>{_num(b['ameacas_min'])}</td>"
                     f"<td>{_num(b['duracao'])} s</td><td>{_num((b['vida_perdida'] or 0) * 100, 0)}%</td></tr>")
        o.append("</table><table><tr><th>impacto</th><th>saiu</th><th>impactos no bot</th><th>acertou</th>"
                 "<th>por que errou</th><th>empurrão médio</th></tr>")
        for g in tabela_golpes(por_mob[m]):
            erros = ", ".join(f"{k} {n}" for k, n in sorted(g["desfechos"].items(), key=lambda kv: -kv[1])
                              if k != "acertou")
            o.append(f"<tr><td><code>{_e(g['impacto'])}</code></td><td>{g['saiu']}</td><td>{g['impactos']}</td>"
                     f"<td>{g['acertou']}</td><td class=mut>{_e(erros)}</td>"
                     f"<td>{_num(g['empurrao'], 2)}</td></tr>")
        o.append("</table>")
        # defeitos do mob
        lista = [(r, d) for r in por_mob[m] for d in r.defeitos]
        if lista:
            o.append("<table><tr><th>defeito</th><th>luta</th><th>tick</th><th>o que</th><th></th></tr>")
            por_tipo = Counter()
            for r, d in sorted(lista, key=lambda rd: GRAVES.index(rd[1].tipo) if rd[1].tipo in GRAVES else 99):
                por_tipo[d.tipo] += 1
                if por_tipo[d.tipo] > 6:
                    continue
                k = idx.get((r.id, d.tipo, d.tick))
                ver = f"<a href=# data-a={k}>ver de cima</a>" if k is not None else ""
                o.append(f"<tr><td>{_e(NOMES.get(d.tipo, d.tipo))}</td><td><code>{_e(r.id)}</code></td>"
                         f"<td>{d.tick}</td><td class=mut>{_e(d.texto)}</td><td>{ver}</td></tr>")
            resto = {t: n - 6 for t, n in por_tipo.items() if n > 6}
            if resto:
                o.append(f"<tr><td colspan=5 class=mut>e mais: " + ", ".join(f"{NOMES.get(t, t)} {n}"
                                                                             for t, n in resto.items())
                         + " (metricas.json tem todos)</td></tr>")
            o.append("</table>")
        k = next((i for (lid, tipo, _), i in idx.items() if tipo == "ref" and lid.startswith(m + ".")), None)
        if k is not None:
            o.append(f"<a href=# data-a={k}>ver uma luta do bot parado no plano</a>")
        o.append("</div>")
    if inval:
        o.append("<h2>Lutas inválidas</h2><table>")
        for r in inval[:40]:
            o.append(f"<tr><td><code>{_e(r.id)}</code></td><td class=mut>{_e(r.invalida)}</td></tr>")
        o.append("</table>")
    o.append("</div><div id=viewer><h2>Visto de cima</h2><div id=titulo class=mut></div>"
             "<canvas id=cv width=540 height=540></canvas><div><button id=pp>▶ / ❚❚</button> "
             "<select id=vel><option value=0.25>¼×</option><option value=0.5>½×</option>"
             "<option value=1 selected>1×</option><option value=2>2×</option><option value=4>4×</option></select> "
             "<input id=sl type=range min=0 value=0 style='width:300px'></div><div id=estado class=mut></div>"
             "<div class=evlog id=log></div><div class=mut>no jogo (servidor de laboratório): "
             "<code id=cmd></code></div></div></div>")
    o.append(f"<script type=application/json id=amostras>{json.dumps(amostras)}</script>")
    o.append(f"<script>const LOTE={json.dumps(nome)};const MAPAS={json.dumps(mapas)};{JS}</script>")
    return "\n".join(o)


def resumo(nome: str, rs: list[M.Resultado], vereditos: dict) -> str:
    validas = [r for r in rs if not r.invalida]
    linhas = [f"lab arena (F3), lote {nome}: {len(rs)} lutas, {len(validas)} válidas, "
              f"{len(rs) - len(validas)} inválidas"]
    tipos = Counter(d.tipo for r in rs for d in r.defeitos)
    linhas.append("defeitos: " + ", ".join(f"{t} {n}" for t, n in tipos.most_common()))
    ordem = sorted(vereditos.values(), key=lambda v: -sum(1 for i in v["itens"] if not i["passa"]))
    for v in ordem:
        rep = [i for i in v["itens"] if not i["passa"]]
        if not rep:
            linhas.append(f"{v['mob']} ({v['patamar']}): passa em tudo que a F3 mede")
            continue
        linhas.append(f"{v['mob']} ({v['patamar']}): {len(rep)} reprovado(s)")
        for i in rep:
            linhas.append(f"  {i['item']}: {i['valor']} (limite {i['limite']}) {i['sementes'] or ''} {i['nota']}"
                          .rstrip())
    exemplos = {}
    for r in rs:
        for d in r.defeitos:
            exemplos.setdefault((d.mob, d.tipo), (r.id, d))
    linhas.append("um exemplo de cada defeito (/lab rever " + nome + " <luta>):")
    for (mob, tipo), (lid, d) in sorted(exemplos.items()):
        if tipo == "queda_bot":
            continue
        linhas.append(f"  {mob} {tipo}: {lid} t{d.tick} {d.texto}")
    return "\n".join(linhas[:80])
