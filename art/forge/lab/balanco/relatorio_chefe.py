"""A página da ficha de um chefe (docs/BALANCO_COMBATE.md 9): quem vence, o ritmo de cada fase, o que ele usa e se dá para
desviar, quanto o parceiro soma. HTML local em out/lab/balanco/<lote>_chefe.html, com o mesmo desenho de `relatorio.py`.

    python -m forge lab balanco chefe fallen_champion --ver --lote NOME [--contra ANTES] [--abrir]
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from . import builds as B
from . import chefe as C
from . import diagnostico as D
from . import medidas as MD
from .relatorio import CSS, JS, PASTA, _e, _legenda, _nome_mob, _pc, _s, _trilhos

HABS = (("novato", "novato"), ("medio", "médio"), ("bom", "bom"))
CLASSE = {"mage": "Mago", "warrior": "Guerreiro"}
GOLPE = {"combo_thrust": "Combo com estocada", "combo_sweep": "Combo com varrida", "combo_thrust_echo": "Combo com estocada (eco)",
         "combo_sweep_echo": "Combo com varrida (eco)", "rising_cut": "Corte ascendente", "delayed_cut": "Corte atrasado",
         "wind_fan": "Leque de vento", "wind_fan_echo": "Leque de vento (eco)", "pillar_leap": "Salto do pilar",
         "pillar_ricochet": "Ricochete no pilar", "cross_cut": "Cruz", "fissure": "Fenda", "iai": "Iai", "riposte": "Contra-ataque da guarda",
         "chop": "Soldado: golpe reto", "reap": "Soldado: ceifa", "shade_cleave": "Sombra: talho", "memory_bite": "Sombra: mordida",
         "dive_cut": "Sombra: mergulho", "claw_pull": "Sombra: garra", "rag_sweep": "Sombra: varrida", "shade_scream": "Sombra: grito"}
FASES = (1, 2, 3)


def _v(fs) -> float | None:
    return MD.media([float(f["vitoria"]) for f in fs]) if fs else None


def _um(x: float, casas: int = 1) -> str:
    return "—" if x is None or x != x else f"{x:.{casas}f}".replace(".", ",")


def _ou(agora: str, antes: str | None) -> str:
    return agora + (f'<br><span class="mut">{antes}</span>' if antes is not None else "")


class Lote:
    """Um lote separado no que a página pergunta."""

    def __init__(self, nome: str):
        todos = C.lote(nome)
        self.nome, self.total = nome, len(todos)
        base = [f for f in todos if "_v_" not in f["mob"]]
        self.mob = base[0]["mob"]
        self.nivel = Counter(f["nivel"] for f in base).most_common(1)[0][0]
        self.base = [f for f in base if f["nivel"] == self.nivel and f["hab"] in dict(HABS)]
        ps = B.personas()
        self.tec = [f for f in self.base if not ps[f["persona"]].extra and not D.afoita(f["persona"])]
        self.niveis = [f for f in base if f["hab"] == "medio" and not ps[f["persona"]].extra and not D.afoita(f["persona"])]
        self.sem = {v: [f for f in todos if f["mob"].endswith("_v_" + v)] for v in {f["mob"].split("_v_")[1] for f in todos if "_v_" in f["mob"]}}
        ids = {f["id"] for f in self.tec}
        self.med = {m.id: m for m in MD.lote(nome) if m.id in ids}

    def ritmo(self, classe: str, fase: int) -> dict:
        fs = [f for f in self.tec if f["classe"] == classe]
        ts = [t for f in fs if f["id"] in self.med for t in self.med[f["id"]].fases if t.nome == f"fase {fase}"]
        minutos = sum(f["fase_s"].get(fase, 0) for f in fs) / 60 or 1e-9
        return {"morto": MD.media([t.estados["ar_morto"] for t in ts]), "ameacas": MD.media([t.ameacas_min for t in ts]),
                "viradas": MD.media([t.alternancias_min for t in ts]),
                "dano": sum(d["v"] for f in fs for d in f["danos"] if d["fase"] == fase) / minutos,
                "s": MD.mediana([f["fase_s"][fase] for f in fs if f["fase_s"].get(fase, 0) >= 10])}


def _vitorias(a: Lote, b: Lote | None) -> str:
    ls, ps = [], B.personas()
    faixa = tuple(D.metas()["papeis"]["boss"]["vitoria"]["medio"])
    x = lambda v: 300 + v * 690
    for pid in dict.fromkeys(sorted((f["persona"] for f in a.base), key=lambda p: (ps[p].extra, D.afoita(p), ps[p].classe, p))):
        fs = [f for f in a.base if f["persona"] == pid]
        por = {h: _v([f for f in fs if f["hab"] == h]) for h, _ in HABS}
        velho = _v([f for f in b.base if f["persona"] == pid and f["hab"] == "medio"]) if b else None
        ls.append({"nome": ps[pid].rotulo.split(" (")[0], "nota": CLASSE[ps[pid].classe] + (", porra-louca" if D.afoita(pid) else ""),
                   "faixa": faixa, "antes": velho, "depois": por["medio"],
                   "tip": f"{ps[pid].rotulo}\nnovato {_pc(por['novato'])}, médio {_pc(por['medio'])}, bom {_pc(por['bom'])}\n"
                          f"{len(fs)} lutas, mediana de {_s(MD.mediana([f['s'] for f in fs]))}"
                          + (f"\nantes, o médio: {_pc(velho)}" if velho is not None else "")})
    return _trilhos(ls, x, [(0, "0%"), (.25, "25%"), (.5, "50%"), (.75, "75%"), (1, "100%")])


def _classes(a: Lote, b: Lote | None) -> str:
    o = []
    for cl in CLASSE:
        for h, rot in HABS:
            f = lambda l: [x for x in l.tec if x["classe"] == cl and x["hab"] == h]
            xs, ys = f(a), f(b) if b else []
            c = lambda g: _ou(g(xs), g(ys) if ys else None)
            o.append(f"<tr><td>{CLASSE[cl]}</td><td>{rot}</td><td class=n>{len(xs)}</td>" + "".join(f"<td class=n>{c(g)}</td>" for g in (
                lambda z: _pc(_v(z)), lambda z: _s(MD.mediana([q["s"] for q in z])),
                lambda z: _pc(MD.mediana([q["vida_na_fase"].get(3, float("nan")) for q in z if 3 in q["vida_na_fase"]])))) + "</tr>")
    return ("<table><tr><th>classe</th><th>habilidade</th><th class=n>lutas</th><th class=n>vitória</th><th class=n>duração</th>"
            f'<th class=n>vida ao entrar na fase 3</th></tr>{"".join(o)}</table>')


def _ritmo(a: Lote, b: Lote | None) -> str:
    o = []
    for fase in FASES:
        for cl in CLASSE:
            r, q = a.ritmo(cl, fase), b.ritmo(cl, fase) if b else None
            c = lambda k, g: _ou(g(r[k]), g(q[k]) if q else None)
            o.append(f"<tr><td>{fase}</td><td>{CLASSE[cl]}</td><td class=n>{c('s', _s)}</td><td class=n>{c('morto', _pc)}</td>"
                     f"<td class=n>{c('ameacas', lambda v: _um(v, 0))}</td><td class=n>{c('viradas', lambda v: _um(v, 0))}</td>"
                     f"<td class=n>{c('dano', _pc)}</td></tr>")
    return ("<table><tr><th>fase</th><th>classe</th><th class=n>dura</th><th class=n>ar morto</th><th class=n>golpes que ameaçam, por min</th>"
            f'<th class=n>viradas perigo ↔ chance, por min</th><th class=n>vida perdida por min</th></tr>{"".join(o)}</table>')


def _golpes(a: Lote, b: Lote | None) -> str:
    o = []
    for fase in FASES:
        r = C.repeticao(a.tec, fase, a.mob)
        rb = C.repeticao(b.tec, fase, b.mob) if b else None
        gs = {k: g for k, g in C.golpes(a.tec, fase, a.mob).items() if g["por_min"] >= 0.05}
        gb = C.golpes(b.tec, fase, b.mob) if b else {}
        por = {cl: C.golpes([f for f in a.tec if f["classe"] == cl], fase, a.mob) for cl in CLASSE}
        topo = max(g["fatia"] for g in gs.values())
        ls = []
        for k, g in gs.items():
            ac = lambda cl: _pc(por[cl][k]["acertou"]) if k in por[cl] and por[cl][k]["n"] >= 5 else "—"
            ls.append(f'<tr data-tip="{_e(GOLPE.get(k, k))}\n{_um(g["por_min"])} por minuto, em {_pc(g["lutas"])} das lutas\n'
                      f'o mesmo golpe volta a cada {_s(g["vao"])}\ncusta {_um(100 * g["dano_uso"])}% da vida por uso" tabindex="0">'
                      f'<td style="width:25%">{_e(GOLPE.get(k, k))}</td><td style="width:27%"><div style="width:{g["fatia"] / topo * 100:.1f}%;height:14px;'
                      f'background:var(--c1);border-radius:0 4px 4px 0"></div></td><td class=n>{_pc(g["fatia"])}'
                      + (f' <span class=mut>({_pc(gb[k]["fatia"]) if k in gb else "0%"})</span>' if b else "")
                      + f"</td><td class=n>{ac('mage')}</td><td class=n>{ac('warrior')}</td><td class=n>{_pc(g['evitado'])}</td><td class=n>{_pc(g['vazio'])}</td></tr>")
        o.append(f'<h3 style="font-size:15px;margin:22px 0 2px">Fase {fase}</h3><p class="pe" style="margin:0 0 8px">Vaivém (golpe A, B, A de novo): '
                 f'{_pc(r["vaivem"])}{f", antes {_pc(rb["vaivem"])}" if rb else ""}. A cada cinco golpes, {_um(r["em5"])} são diferentes'
                 f'{f", antes {_um(rb["em5"])}" if rb else ""}.</p><table><tr><th>golpe</th><th></th><th class=n>dos golpes dele</th>'
                 f'<th class=n>acerta o Mago</th><th class=n>acerta o Guerreiro</th><th class=n>desviado</th><th class=n>no vazio</th></tr>{"".join(ls)}</table>')
    return "".join(o)


def _defesas(a: Lote) -> str:
    por = {cl: C.defesas([f for f in a.base if f["classe"] == cl]) for cl in CLASSE}
    cols = (("warrior", "esquiva", "Guerreiro na esquiva"), ("warrior", "sair", "Guerreiro andando"), ("mage", "sair", "Mago andando"))
    o = []
    for k in GOLPE:
        cel = []
        for cl, ac, _ in cols:
            v, n = por[cl].get(k, {}).get(ac, (0, 0))
            cel.append(f"<td class=n>{_pc(v)} <span class=mut>de {n}</span></td>" if n >= 15 else "<td class='n mut'>—</td>")
        if any("de " in c for c in cel):
            o.append(f"<tr><td>{_e(GOLPE[k])}</td>{''.join(cel)}</tr>")
    return "<table><tr><th>golpe</th>" + "".join(f"<th class=n>{r}</th>" for _, _, r in cols) + f'</tr>{"".join(o)}</table>'


def _sombra(a: Lote, b: Lote | None) -> str:
    s, q = C.sombra(a.tec), C.sombra(b.tec) if b else None
    linhas = (("golpes por minuto", "golpes_min", _um), ("golpes que ameaçam", "ameaca", _pc), ("golpes que acertam", "acerto", _pc),
              ("parte do dano da fase 3", "dano3", _pc), ("investidas que viram golpe dela", "investida_ok", _pc),
              ("investidas que viram golpe combinado com ele", "investida_dupla", _pc), ("golpes combinados por minuto", "duplas_min", _um),
              ("tempo para chegar no jogador", "chegar_s", lambda v: _um(v) + " s"), ("distância do jogador (blocos)", "dist", _um),
              ("jogador entre os dois", "entre_dois", _pc), ("maior tempo presa, no pior caso", "presa", lambda v: _um(v) + " s"))
    o = "".join(f"<tr><td>{r}</td><td class=n>{g(s[k])}</td>" + (f"<td class='n mut'>{g(q[k])}</td>" if q else "") + "</tr>" for r, k, g in linhas)
    at, bt = s["estados"].get("atordoada", 0), q["estados"].get("atordoada", 0) if q else 0
    o += f"<tr><td>tempo atordoada</td><td class=n>{_pc(at)}</td>" + (f"<td class='n mut'>{_pc(bt)}</td>" if q else "") + "</tr>"
    return "<table><tr><th>a sombra na fase 3</th><th class=n>agora</th>" + ("<th class=n>antes</th>" if q else "") + f"</tr>{o}</table>"


def _tirando(a: Lote) -> str:
    """A mesma luta sem uma peça dela: quanto a peça vale."""
    ps, o = B.personas(), []
    vale = lambda f: not D.afoita(f["persona"]) and f["hab"] in ("medio", "bom")
    com = [f for f in a.tec if vale(f)]
    ids = lambda fs: {(f["persona"], f["hab"]) for f in fs}
    for rot, fs, fase in [("como está", com, None)] + [(r, [f for f in a.sem.get(v, []) if vale(f)], n) for r, v, n in
                                                       (("sem a sombra", "sem_sombra", 3), ("sem os soldados", "sem_soldados", 2))]:
        if not fs:
            continue
        cel = ""
        for n in (2, 3):
            m = sum(f["fase_s"].get(n, 0) for f in fs) / 60 or 1e-9
            cel += f"<td class=n>{_pc(sum(d['v'] for f in fs for d in f['danos'] if d['fase'] == n) / m)}</td>"
        o.append(f"<tr><td>{rot}</td><td class=n>{len(fs)}</td><td class=n>{_pc(_v(fs))}</td>{cel}"
                 f"<td class=n>{_s(MD.mediana([f['s'] for f in fs]))}</td></tr>")
    return ("<table><tr><th>a luta</th><th class=n>lutas</th><th class=n>vitória (médio e bom)</th><th class=n>vida perdida por min, fase 2</th>"
            f'<th class=n>fase 3</th><th class=n>duração</th></tr>{"".join(o)}</table>')


def _niveis(a: Lote) -> str:
    o = []
    for nv in sorted({f["nivel"] for f in a.niveis}):
        fs = [f for f in a.niveis if f["nivel"] == nv]
        o.append(f"<tr><td>nível {nv}</td><td class=n>{len(fs)}</td><td class=n>{_pc(_v(fs))}</td>" + "".join(
            f"<td class=n>{_pc(_v([f for f in fs if f['classe'] == cl]))}</td>" for cl in CLASSE)
            + f"<td class=n>{_s(MD.mediana([f['s'] for f in fs]))}</td></tr>")
    return ("<table><tr><th>jogador médio</th><th class=n>lutas</th><th class=n>vitória</th><th class=n>Mago</th><th class=n>Guerreiro</th>"
            f'<th class=n>duração</th></tr>{"".join(o)}</table>')


def _bloco(titulo: str, sub: str, corpo: str) -> list[str]:
    return [f"<h2>{titulo}</h2>", f'<p class="sub">{sub}</p>', f'<div class="card">{corpo}</div>']


def gerar(nome: str, contra: str | None = None, achados: list[str] | None = None) -> Path:
    a, b = Lote(nome), Lote(contra) if contra else None
    med = lambda l, cl: _v([f for f in l.tec if f["classe"] == cl and f["hab"] == "medio"])
    dur = lambda l: MD.mediana([f["s"] for f in l.tec if f["hab"] == "medio"])
    morto = lambda l: MD.media([l.ritmo(cl, n)["morto"] for cl in CLASSE for n in FASES])
    antes = lambda s: f"antes: {s}" if b else ""
    vit = lambda l: " / ".join(f'{100 * _v([f for f in l.tec if f["hab"] == h]):.0f}' for h, _ in HABS) + "%"
    tiles = [("Vitória: novato / médio / bom", vit(a), antes(vit(b)) if b else ""),
             ("Jogador médio: Mago e Guerreiro", f"{_pc(med(a, 'mage'))} e {_pc(med(a, 'warrior'))}",
              antes(f"{_pc(med(b, 'mage'))} e {_pc(med(b, 'warrior'))}") if b else ""),
             ("Duração da luta", _s(dur(a)), antes(_s(dur(b))) if b else ""), ("Ar morto", _pc(morto(a)), antes(_pc(morto(b))) if b else "")]
    cinza = " Em cinza, antes." if b else ""
    p = [f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
         f"<title>{_e(_nome_mob(a.mob))}: balanço</title><style>{CSS}td.n,th.n{{padding-left:10px}}.ach li{{margin:0 0 8px;max-width:86ch}}</style>"
         f'<body class="viz"><main><h1>{_e(_nome_mob(a.mob))}, nível {a.nivel}</h1>',
         f'<p class="sub">{a.total} lutas simuladas no salão dele, com as builds da árvore, três níveis de habilidade e as duas classes'
         + (f"; “antes” são {b.total} lutas com os números antigos" if b else "") + ".</p>",
         '<div class="tiles">' + "".join(f'<div class="tile"><div class="l">{_e(x)}</div><div class="v">{_e(y)}</div><div class="d">{_e(z)}</div></div>'
                                         for x, y, z in tiles) + "</div>"]
    if achados:
        p.append('<h2>O que mudou e por quê</h2><div class="card"><ul class="ach" style="margin:0;padding-left:20px">'
                 + "".join(f"<li>{_e(x)}</li>" for x in achados) + "</ul></div>")
    p += _bloco("Quem vence", "Vitória do jogador médio, build por build. A faixa cinza é o que se pede de um chefe. As “porra-louca” ignoram os avisos de "
                "propósito, e as de baixo são builds tortas (tudo em força, tudo em vida) ou armas menos comuns.",
                _legenda(([("--antes", "antes", False)] if b else []) + [("--c1", "agora", False), ("--band", "pedido", True)]) + _vitorias(a, b))
    p += _bloco("As duas classes", "Só as builds jogadas com técnica." + cinza, _classes(a, b))
    p += _bloco("O ritmo de cada fase", "Ar morto é o tempo sem perigo e sem chance de bater; o limite pedido é 15%. Virada é a troca entre se defender e "
                "poder atacar: é o vaivém que dá graça à luta." + cinza, _ritmo(a, b))
    p += _bloco("O que ele usa, e se funciona", "Quanto cada golpe aparece" + (" (entre parênteses, antes)" if b else "") + ", em quantos usos pega o jogador, quantos o "
                "jogador viu e evitou, e quantos saíram sem ninguém por perto. Passe o mouse para ver mais.", _golpes(a, b))
    p += _bloco("Dá para desviar?", "A chance de levar o golpe quando o jogador responde a ele, com os erros de mão de cada nível. Perto de 100% seria golpe sem saída.",
                _defesas(a))
    p += _bloco("A sombra", "O que ela faz solta na fase 3.", _sombra(a, b))
    if a.sem:
        p += _bloco("Tirando uma peça", "A mesma luta sem a sombra ou sem os soldados, para medir quanto cada um vale.", _tirando(a))
    if len({f["nivel"] for f in a.niveis}) > 1:
        p += _bloco("Em outro nível", "O jogador médio que chega antes ou depois do nível dele.", _niveis(a))
    p.append(f'</main><div id="tip"></div><script>{JS}</script></body></html>')
    PASTA.mkdir(parents=True, exist_ok=True)
    arq = PASTA / f"{nome}_chefe.html"
    arq.write_text("\n".join(p), encoding="utf-8", newline="\n")
    return arq
