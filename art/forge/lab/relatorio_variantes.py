"""A página de comparação das variantes de skill (balanço de classe; variantes.py).

Para cada variante (e as "sem empurrão"), com o bot novato e o médio contra o bestiário inteiro:
- tempo para matar (mediana) e quantos mobs ficam dentro da duração do contrato;
- dano levado, derrotas, ar morto e ameaças do mob por minuto (a agência que o empurrão tira);
- o uso de cada skill (que fração das conjurações) e quanto da luta o bot passa sem mana para o projétil.
E a tabela mob × variante do tempo para matar do médio, com a faixa do contrato.
"""
from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from . import contrato as K
from . import jogador as J
from . import metricas as M
from . import relatorio_arena as RA
from . import variantes as V

LAB = Path(__file__).resolve().parents[1] / "out" / "lab"
NOMES_SLOT = {0: "Projétil", 1: "Jato", 2: "Lança", 3: "Tremor", 4: "Explosão", 5: "Barreira"}
_e, _num = RA._e, RA._num


def _ler(lote: str, rotulo_extra: str = "") -> list[dict]:
    out = []
    for a in sorted((LAB / "lutas" / lote).glob("*.json.gz")):
        d = M.ler(a)
        j = J.analisar(d)
        if j.invalida:
            continue
        r = M.analisar(d)
        v = j.classe.removeprefix("lab_") + rotulo_extra
        out.append({"v": v, "j": j, "ameacas_min": r.ameacas_min})
    return out


def _med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def _media(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def gerar(a: str, b: str | None = None) -> tuple[Path, str]:
    linhas = _ler(a) + (_ler(b, " sem empurrão") if b else [])
    ordem = [v for v in V.VARIANTES] + [f"{v} sem empurrão" for v in V.SEM_EMPURRAO if b]
    mobs = sorted({x["j"].mob for x in linhas})
    resumo = {}
    for v in ordem:
        xs = [x for x in linhas if x["v"] == v]
        r = {}
        for nivel in ("novato", "medio"):
            js = [x for x in xs if x["j"].nivel == nivel]
            casts = sum((x["j"].skills for x in js), Counter())
            total = sum(casts.values()) or 1
            dentro = 0
            for m in mobs:
                c = K.carregar(m)
                lo, hi = c.n("duracao_s") or (0, 1e9)
                t = _media([x["j"].ttk_s if x["j"].vitoria else x["j"].ticks / 20 for x in js if x["j"].mob == m])
                dentro += 1 if t is not None and lo <= t <= hi else 0
            r[nivel] = {
                "lutas": len(js),
                "ttk": _med([x["j"].ttk_s for x in js if x["j"].vitoria]),
                "dentro": dentro,
                "vitoria": sum(x["j"].vitoria for x in js) / max(1, len(js)),
                "derrota": sum(x["j"].derrota for x in js) / max(1, len(js)),
                "dano": _media([x["j"].dano_levado for x in js]),
                "ar_morto": _media([x["j"].estados.get("ar_morto") for x in js if x["j"].estados]),
                "ameacas": _media([x["ameacas_min"] for x in js]),
                "uso": {s: casts.get(s, 0) / total for s in NOMES_SLOT},
                "sem_mana": _media([x["j"].sem_mana for x in js]),
            }
        resumo[v] = r
    # mob × variante (médio)
    tabela = {}
    for m in mobs:
        c = K.carregar(m)
        tabela[m] = {"patamar": c.patamar, "faixa": c.n("duracao_s"), "v": {}}
        for v in ordem:
            js = [x["j"] for x in linhas if x["v"] == v and x["j"].mob == m and x["j"].nivel == "medio"]
            tabela[m]["v"][v] = {"ttk": _media([j.ttk_s if j.vitoria else j.ticks / 20 for j in js]),
                                 "dano": _media([j.dano_levado for j in js]),
                                 "derrota": sum(j.derrota for j in js) / max(1, len(js))}
    pasta = LAB / "variantes" / a
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "index.html").write_text(_html(a, b, ordem, resumo, tabela, len(mobs)), encoding="utf-8")
    texto = _texto(ordem, resumo, len(mobs))
    (pasta / "resumo.txt").write_text(texto, encoding="utf-8")
    return pasta / "index.html", texto


def _pct(x) -> str:
    return "—" if x is None else f"{x * 100:.0f}%"


def _html(a, b, ordem, resumo, tabela, nmobs) -> str:
    o = [f"<!doctype html><meta charset=utf-8><title>Variantes · {_e(a)}</title><style>{RA.CSS}</style>",
         f"<h1>Laboratório de combate · variantes do Projétil Arcano · lote <code>{_e(a)}</code></h1>",
         f"<div class=mut>{datetime.now():%d/%m/%Y %H:%M} · Elementalista de referência (nível do mob, ⅔ INT, ⅓ VIT, "
         f"cajado do nível), {nmobs} mobs, bots novato e médio (kiter, colado, esquivador), 3 sementes · "
         "variantes só do laboratório: o jogo não muda · 'sem empurrão' tira o empurrão de todos os projéteis de "
         "skill (Projétil, Jato e Lança)</div>"]
    o.append("<table><tr><th>variante</th><th>mana / recarga</th><th>nível</th><th>tempo p/ matar (med.)</th>"
             f"<th>mobs na duração (de {nmobs})</th><th>dano levado</th><th>derrotas</th><th>ar morto</th>"
             "<th>ameaças do mob/min</th><th>sem mana</th>"
             + "".join(f"<th>{n}</th>" for n in NOMES_SLOT.values()) + "</tr>")
    for v in ordem:
        base = v.split(" ")[0]
        p = V.VARIANTES[base]
        for nivel in ("novato", "medio"):
            r = resumo[v][nivel]
            uso = "".join(f"<td>{_pct(r['uso'][s])}</td>" for s in NOMES_SLOT)
            o.append(f"<tr><td>{_e(v) if nivel == 'novato' else ''}</td>"
                     f"<td>{p['mana']} / {p['recarga']} t</td><td>{nivel}</td><td>{_num(r['ttk'])} s</td>"
                     f"<td>{r['dentro']}</td><td>{_pct(r['dano'])}</td><td>{_pct(r['derrota'])}</td>"
                     f"<td>{_pct(r['ar_morto'])}</td><td>{_num(r['ameacas'])}</td><td>{_pct(r['sem_mana'])}</td>"
                     f"{uso}</tr>")
    o.append("</table><h2>Tempo para matar do bot médio, por mob (s; vermelho = fora da duração do contrato)</h2>"
             "<table><tr><th>mob</th><th>patamar</th><th>contrato</th>"
             + "".join(f"<th>{_e(v)}</th>" for v in ordem) + "</tr>")
    for m, t in tabela.items():
        lo, hi = t["faixa"] or (0, 1e9)
        cel = ""
        for v in ordem:
            x = t["v"][v]["ttk"]
            ok = x is not None and lo <= x <= hi
            cel += f"<td class={'ok' if ok else 'bad'}>{_num(x)}</td>"
        o.append(f"<tr><td>{_e(m)}</td><td>{_e(t['patamar'])}</td><td>{lo:g}–{hi:g}</td>{cel}</tr>")
    o.append("</table>")
    return "\n".join(o)


def _texto(ordem, resumo, nmobs) -> str:
    out = [f"variantes do Projétil Arcano · {nmobs} mobs · (novato | médio)"]
    for v in ordem:
        n, m = resumo[v]["novato"], resumo[v]["medio"]
        out.append(f"  {v:22s} ttk {_num(n['ttk'])}|{_num(m['ttk'])} s · na duração {n['dentro']}|{m['dentro']} · "
                   f"dano {_pct(n['dano'])}|{_pct(m['dano'])} · derrota {_pct(n['derrota'])}|{_pct(m['derrota'])} · "
                   f"ar morto {_pct(n['ar_morto'])}|{_pct(m['ar_morto'])} · ameaças/min {_num(n['ameacas'])}|"
                   f"{_num(m['ameacas'])} · sem mana {_pct(n['sem_mana'])}|{_pct(m['sem_mana'])} · Projétil "
                   f"{_pct(n['uso'][0])}|{_pct(m['uso'][0])}")
    return "\n".join(out)
