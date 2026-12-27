"""A ficha de um chefe (docs/BALANCO_COMBATE.md 9): o que cada golpe dele faz na luta, fase a fase, quanto o parceiro
soma, de que o jogador morre, e se a luta está viva para cada classe.

As medidas gerais (duração, vitória, ar morto, repertório) são as de `medidas.py`; aqui entra o que só um chefe com
fases e parceiro tem. Um **uso** é um golpe que saiu, com todos os perigos que ele soltou (corpo, linha, onda, fenda,
cicatriz). O desfecho do uso, do ponto de vista do jogador, é o pior que aconteceu:

- `acertou`: doeu;  `bloqueado`: bateu no escudo;
- `evitado`: o jogador viu e saiu (andando, na esquiva), ou passou raspando;
- `vazio`: nunca chegou a ameaçar (o jogador já estava longe ou o golpe saiu torto);
- `cortado`: não chegou a bater (finta, empurrão, morte, troca de fase).

    python -m forge lab balanco chefe fallen_champion --lote NOME --arena salao_campeao [--partes a,b] [--ver]
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .. import jogador as J
from .. import metricas as M
from . import medidas as MD

PERTO = 6               # janela (ticks) para casar um dano com o impacto que o causou
VIVO_DEPOIS = 90        # um perigo solto (onda, fenda, cicatriz) ainda é do golpe que o soltou até isto
JUNTOS = 8              # dois perigos de mobs diferentes a menos disto: chegaram juntos
DESFECHOS = ("acertou", "bloqueado", "evitado", "vazio", "cortado")
EXTRA_KIND = re.compile(r"[#/~].*$")


def _nome(golpe: str) -> str:
    return EXTRA_KIND.sub("", golpe)


def _seco(golpe: str) -> str:
    """O nome do golpe sem o prefixo de quem bate ("sombra:dive_cut" -> "dive_cut")."""
    return golpe.rsplit(":", 1)[-1]


def _curto(tipo: str) -> str:
    return re.sub(r"_v_.*$", "", tipo.split(":")[-1])


def _usos(ev: list, mob: int) -> list[dict]:
    """Os golpes do mob com os impactos de cada um. O impacto vai para o último golpe de mesmo nome (uma onda pode cair
    depois que o golpe seguinte começou)."""
    out, ultimo = [], {}
    for e in ev:
        if e.get("mob") != mob:
            continue
        if e["tipo"] == "golpe":
            g = {"golpe": e["golpe"], "t": e["t"], "imp": [], "dano": 0.0, "dist": e.get("dist"), "leu": False}
            ultimo[e["golpe"]] = g
            out.append(g)
        elif e["tipo"] == "impacto":
            g = ultimo.get(_nome(e["golpe"]))
            if g is not None:
                g["imp"].append(e)
    # quem viu o aviso e saiu cedo está longe na hora do corte: sem isto o golpe lido contava como golpe no vazio
    for e in ev:
        if e["tipo"] == "resposta" and e["acao"] not in ("longe", "nada", "ignora"):
            g = next((u for u in reversed(out) if u["t"] <= e["inicio"] and _seco(u["golpe"]) == _seco(e["golpe"].split("~")[0])), None)
            if g is not None and e["inicio"] - g["t"] < VIVO_DEPOIS:
                g["leu"] = True
    return out


def _ameaca(i: dict) -> bool:
    return MD._ameaca(i)


def _desfecho(u: dict) -> str:
    if u["dano"] > 0 or any(i["desfecho"] == "acertou" for i in u["imp"]):
        return "acertou"
    if any(i["desfecho"] == "bloqueado" for i in u["imp"]):
        return "bloqueado"
    if any(_ameaca(i) for i in u["imp"]) or (u["imp"] and u["leu"]):
        return "evitado"
    return "vazio" if u["imp"] else "cortado"


def _defesas(ev: list) -> Counter:
    """Cada resposta do jogador a um impacto esperado, e se ele levou o golpe mesmo assim: (golpe, ação, levou) -> vezes.
    É o que separa "o golpe é forte" de "o golpe não tem saída"."""
    imps, out = defaultdict(list), Counter()
    for e in ev:
        if e["tipo"] == "impacto":
            imps[_nome(e["golpe"])].append(e)
    for r in ev:
        if r["tipo"] == "resposta" and r.get("previsto", -1) >= 0:
            x = [i for i in imps[_nome(r["golpe"])] if abs(i["t"] - r["previsto"]) <= 3]
            if x:
                out[(_seco(_nome(r["golpe"])), r["acao"], any(i["desfecho"] == "acertou" for i in x))] += 1
    return out


def _reparte_dano(ev: list, usos: dict[int, list[dict]]) -> list[dict]:
    """Cada dano que o bot levou, com o golpe que o causou: [{t, mob, golpe, valor}]."""
    out = []
    for e in ev:
        if e["tipo"] != "dano_bot":
            continue
        mob, t, dono = e.get("de_mob"), e["t"], None
        if mob is not None:
            us = usos.get(mob, [])
            for u in reversed(us):                              # o impacto que caiu agora
                if u["t"] <= t and any(i["desfecho"] == "acertou" and abs(i["t"] - t) <= 1 and "/" not in i["golpe"]
                                       or i["desfecho"] == "acertou" and "linha" in i["golpe"] and abs(i["t"] - t) <= 2
                                       for i in u["imp"]):
                    dono = u
                    break
            if dono is None:                                    # onda, fenda ou cicatriz: o registro só sai no fim dela
                for u in reversed(us):
                    if u["t"] <= t <= u["t"] + VIVO_DEPOIS and any(
                            k in i["golpe"] for i in u["imp"] for k in ("/onda", "/fenda", "/cicatriz")):
                        dono = u
                        break
            if dono is None:
                dono = next((u for u in reversed(us) if u["t"] <= t <= u["t"] + VIVO_DEPOIS), None)
            if dono is not None:
                dono["dano"] += e["valor"]
        out.append({"t": t, "mob": mob, "golpe": _seco(dono["golpe"]) if dono else (e.get("fonte") or "?"), "valor": e["valor"]})
    return out


def ficha(arq: Path) -> dict | None:
    d = M.ler(arq)
    h, fim, ev, bot = d["cabecalho"], d["fim"], d["eventos"], d["bot"]
    if fim.get("invalida") or not bot:
        return None
    persona, restr, hab = MD._nome(h["id"])
    vmax = h.get("bot_vida_max", 100.0)
    pi = next(i for i, x in enumerate(d["mobs"]) if x["principal"])
    pm = d["mobs"][pi]
    L, k0, n = pm["linhas"], pm["k0"], len(bot)
    fases = MD._fase_de(L, k0, d["estados"], n)
    tipos = {i: _curto(x["tipo"]) for i, x in enumerate(d["mobs"])}
    usos = {i: _usos(ev, i) for i in tipos}
    danos = _reparte_dano(ev, usos)
    ini = next((k0 + i for i, ln in enumerate(L) if ln[5] & 1), 0)
    fase = lambda t: fases[min(max(0, t), n - 1)] or fases[min(n - 1, next((x for x in range(t, n) if fases[x]), n - 1))]
    f = {"id": h["id"], "mob": h["mob"].split(":")[-1], "persona": persona, "restr": restr, "hab": hab,
         "nivel": h["nivel"], "classe": h.get("classe", "?").split(":")[-1], "vitoria": fim["motivo"] == "vitoria",
         "motivo": fim["motivo"], "s": (n - ini) / 20.0, "vmax": vmax,
         "fase_s": {k: v / 20.0 for k, v in Counter(x for x in fases[ini:] if x).items()},
         "vida_na_fase": {}, "usos": [], "danos": [], "respostas": [], "notas": Counter(), "juntos": 0,
         "bebeu": Counter(fase(e["t"]) for e in ev if e["tipo"] == "bebeu" and e.get("deu"))}
    for t in range(ini, n):
        if fases[t] and fases[t] not in f["vida_na_fase"]:
            f["vida_na_fase"][fases[t]] = round(bot[t][4] / vmax, 3)
    for i, us in usos.items():
        for u in us:
            perigos = sorted({x["t"] for x in u["imp"] if _ameaca(x)})
            f["usos"].append({"mob": tipos[i], "golpe": _seco(u["golpe"]), "t": u["t"], "fase": fase(u["t"]),
                              "d": _desfecho(u), "dano": round(u["dano"] / vmax, 4), "dist": u["dist"],
                              "n": sum(_ameaca(x) or x["desfecho"] == "acertou" for x in u["imp"]), "perigos": perigos,
                              "acertos": sum(x["desfecho"] == "acertou" for x in u["imp"])})
    f["usos"].sort(key=lambda u: u["t"])
    for x in danos:
        f["danos"].append({"t": x["t"], "fase": fase(x["t"]), "mob": tipos.get(x["mob"], "-"), "golpe": x["golpe"],
                           "v": round(x["valor"] / vmax, 4)})
    for e in ev:
        if e["tipo"] == "resposta":
            g = e["golpe"]
            f["respostas"].append((fase(e["t"]), g, e["acao"]))
        elif e["tipo"] == "nota":
            f["notas"][(tipos.get(e.get("mob"), "?"), e["texto"])] += 1
    f["defesas"] = [[g, a, d, n] for (g, a, d), n in _defesas(ev).items()]
    # os perigos do chefe e do parceiro que chegaram quase juntos
    pares = [(p, u["mob"]) for u in f["usos"] for p in u["perigos"]]
    pares.sort()
    f["juntos"] = sum(1 for (a, x), (b, y) in zip(pares, pares[1:]) if x != y and b - a < JUNTOS)
    if not f["vitoria"] and fim["motivo"] == "derrota":
        ult = f["danos"][-1] if f["danos"] else None
        morte = ult["t"] if ult else n
        f["morte"] = {"fase": fase(morte), "golpe": ult["golpe"] if ult else "?", "mob": ult["mob"] if ult else "?",
                      "vida_3s": round(bot[max(0, morte - 60)][4] / vmax, 3),
                      "golpes_3s": len({(x["mob"], x["golpe"]) for x in f["danos"] if morte - 60 <= x["t"] <= morte})}
    f["sombra"] = _parceiro(d, bot, L, k0, n, usos, tipos, ev)
    f["notas"] = [[a, b, c] for (a, b), c in f["notas"].items()]
    f["bebeu"] = dict(f["bebeu"])
    return f


def _parceiro(d, bot, L, k0, n, usos, tipos, ev) -> dict | None:
    """A sombra: onde ela fica, se chega, e o que faz do tempo dela."""
    i = next((i for i, x in enumerate(d["mobs"]) if _curto(x["tipo"]).endswith("shade")), None)
    if i is None:
        return None
    S, s0 = d["mobs"][i]["linhas"], d["mobs"][i]["k0"]
    est, dist, ang = Counter(), [], []
    preso = maior_preso = 0
    investidas, atual = [], None
    for j, ln in enumerate(S):
        t = s0 + j
        if t >= n or ln[5] & 64:
            break
        nome = d["estados"][ln[6]] if ln[6] < len(d["estados"]) else "-"
        nome = nome.split(" | ")[0].replace("sombra: ", "")
        if ln[5] & 8:
            chave = "golpe"
        elif "atordoada" in nome:
            chave = "atordoada"
        elif nome.startswith("investindo"):
            chave = "investindo"
        elif nome.startswith("cortando"):
            chave = "cortando a rota"
        elif nome.startswith("afastada"):
            chave = "afastada (Iai)"
        elif nome.startswith("recuando"):
            chave = "recuando"
        elif nome.startswith("esperando a vez"):
            chave = "esperando a vez"
        else:
            chave = "sanduíche"
        est[chave] += 1
        b = bot[t]
        dd = math.hypot(ln[0] - b[0], ln[2] - b[2])
        dist.append((chave, dd, abs(ln[1] - b[1])))
        # presa: quer andar, está longe e o corpo não sai do lugar
        andou = j and math.hypot(ln[0] - S[j - 1][0], ln[2] - S[j - 1][2]) > 0.02
        preso = preso + 1 if chave in ("investindo", "cortando a rota", "sanduíche") and dd > 7 and not andou else 0
        maior_preso = max(maior_preso, preso)
        c = L[min(max(0, t - k0), len(L) - 1)]
        a = math.atan2(c[2] - b[2], c[0] - b[0]) - math.atan2(ln[2] - b[2], ln[0] - b[0])
        if math.hypot(c[0] - b[0], c[2] - b[2]) < 10 and chave != "atordoada":
            ang.append(abs((math.degrees(a) + 180) % 360 - 180))
        g = nome[12:] if chave == "investindo" else None
        if g and (atual is None or atual["golpe"] != g):
            atual = {"golpe": g, "t": t, "d0": dd, "fim": None}
            investidas.append(atual)
        elif not g and atual is not None and chave != "esperando a vez":
            saiu = chave == "golpe" and _seco(nome_golpe(d, ln)) == atual["golpe"]
            if t - atual["t"] <= 1 and not saiu:        # sobra do texto do golpe que acabou, não é investida
                investidas.pop()
            else:
                atual.update(fim=t, saiu=saiu, dupla="(dupla" in nome, d1=dd)
            atual = None
    if not dist:
        return None
    N = len(dist)
    livre = [x[1] for x in dist if x[0] not in ("afastada (Iai)", "atordoada")] or [0.0]
    feitas = [x for x in investidas if x["fim"] is not None]
    return {"s": N / 20.0, "estados": {k: round(v / N, 3) for k, v in est.items()},
            "dist": sorted(livre)[len(livre) // 2], "dist90": sorted(livre)[int(len(livre) * .9)],
            "longe": round(sum(x > 9 for x in livre) / len(livre), 3), "presa_max": maior_preso / 20.0,
            "entre_dois": round(sum(a > 100 for a in ang) / max(1, len(ang)), 3),
            "investidas": len(feitas), "saiu": sum(x["saiu"] for x in feitas), "dupla": sum(x["dupla"] for x in feitas),
            "chegar_s": [round((x["fim"] - x["t"]) / 20, 2) for x in feitas if x["saiu"]]}


def nome_golpe(d, ln) -> str:
    return d["estados"][ln[6]] if ln[6] < len(d["estados"]) else "-"


# --- o lote ----------------------------------------------------------------------------------------------------------

def _uma(a: str) -> dict | None:
    try:
        return ficha(Path(a))
    except Exception as e:                      # noqa: BLE001 — uma luta quebrada não derruba a ficha
        return {"id": Path(a).name, "erro": repr(e)}


def lote(nome: str) -> list[dict]:
    from ..lote import LUTAS
    pasta = LUTAS / nome
    arqs = sorted(pasta.glob("*.json.gz"))
    cache = pasta / "chefe.json"
    if cache.exists() and arqs and cache.stat().st_mtime > max(max(a.stat().st_mtime for a in arqs),
                                                               Path(__file__).stat().st_mtime):
        fs = json.loads(cache.read_text(encoding="utf-8"))
        for f in fs:
            for k in ("fase_s", "vida_na_fase", "bebeu"):
                f[k] = {int(a): b for a, b in f[k].items()}
        return fs
    with ProcessPoolExecutor(max_workers=10) as ex:
        fs = [f for f in ex.map(_uma, [str(a) for a in arqs], chunksize=4) if f]
    ruins = [f for f in fs if "erro" in f]
    for f in ruins[:3]:
        print("  aviso: não li", f["id"], f["erro"])
    fs = [f for f in fs if "erro" not in f]
    cache.write_text(json.dumps(fs, ensure_ascii=False), encoding="utf-8")
    return fs


def pc(x) -> str:
    return "  -" if x is None or x != x else f"{100 * x:3.0f}%"


def golpes(fs: list[dict], fase: int | None = None, mob: str = "fallen_champion") -> dict[str, dict]:
    """A linha de cada golpe: quantos por minuto, fatia, desfecho, intervalo entre dois iguais e o que doeu."""
    tempo = sum(f["fase_s"].get(fase, 0) if fase else f["s"] for f in fs) / 60 or 1e-9
    entrou = [f for f in fs if fase is None or f["fase_s"].get(fase, 0) >= 10]
    por: dict[str, dict] = defaultdict(lambda: {"n": 0, "d": Counter(), "dano": 0.0, "vaos": [], "lutas": 0, "ameacas": 0,
                                                 "cortes": 0, "pegou": 0})
    total = 0
    for f in entrou:
        ant, viu = {}, set()
        for u in f["usos"]:
            if u["mob"] != mob or (fase and u["fase"] != fase):
                continue
            g = por[u["golpe"]]
            g["n"] += 1
            total += 1
            g["d"][u["d"]] += 1
            g["dano"] += u["dano"]
            g["ameacas"] += len(u["perigos"])
            g["cortes"] += u["n"]
            g["pegou"] += u["acertos"]
            if u["golpe"] in ant:
                g["vaos"].append((u["t"] - ant[u["golpe"]]) / 20)
            ant[u["golpe"]] = u["t"]
            viu.add(u["golpe"])
        for x in viu:
            por[x]["lutas"] += 1
    levado = sum(g["dano"] for g in por.values()) or 1e-9
    out = {}
    for k, g in sorted(por.items(), key=lambda x: -x[1]["n"]):
        bate = g["n"] - g["d"]["cortado"]
        out[k] = {"n": g["n"], "por_min": g["n"] / tempo, "fatia": g["n"] / max(1, total),
                  "lutas": g["lutas"] / max(1, len(entrou)),
                  **{x: g["d"][x] / max(1, bate if x != "cortado" else g["n"]) for x in DESFECHOS},
                  "vao": MD.mediana(g["vaos"], float("nan")), "dano": g["dano"] / levado,
                  "dano_uso": g["dano"] / max(1, g["n"]), "por_corte": g["pegou"] / max(1, g["cortes"]),
                  "cortes": g["cortes"]}
    return out


def repeticao(fs: list[dict], fase: int, mob: str = "fallen_champion") -> dict:
    """Quanto a sequência de golpes se repete: o mesmo de novo, o vaivém (A B A) e quantos diferentes em cada 5."""
    igual = vaivem = pares = trios = 0
    janelas, duplas = [], Counter()
    for f in fs:
        s = [u["golpe"] for u in f["usos"] if u["mob"] == mob and u["fase"] == fase]
        pares += max(0, len(s) - 1)
        igual += sum(a == b for a, b in zip(s, s[1:]))
        trios += max(0, len(s) - 2)
        vaivem += sum(a == c and a != b for a, b, c in zip(s, s[1:], s[2:]))
        duplas.update(zip(s, s[1:]))
        janelas += [len(set(s[i:i + 5])) for i in range(len(s) - 4)]
    return {"igual": igual / max(1, pares), "vaivem": vaivem / max(1, trios), "em5": MD.media(janelas),
            "duplas": [(a, b, c / max(1, pares)) for (a, b), c in duplas.most_common(3)]}


def respostas(fs: list[dict]) -> dict[str, Counter]:
    out: dict[str, Counter] = defaultdict(Counter)
    for f in fs:
        for _, g, a in f["respostas"]:
            out[g][a] += 1
    return out


def defesas(fs: list[dict]) -> dict[str, dict[str, tuple[float, int]]]:
    """Por golpe: a chance de levar com cada resposta, e quantas vezes ela foi tentada."""
    c: dict[str, Counter] = defaultdict(Counter)
    for f in fs:
        for g, a, levou, n in f["defesas"]:
            c[g][(a, levou)] += n
    return {g: {a: (x[(a, True)] / (x[(a, True)] + x[(a, False)]), x[(a, True)] + x[(a, False)]) for a in {k[0] for k in x}}
            for g, x in c.items()}


def sombra(fs: list[dict]) -> dict:
    """O quanto a sombra rende na fase 3."""
    ss = [f["sombra"] for f in fs if f.get("sombra") and f["sombra"]["s"] >= 10]
    if not ss:
        return {}
    tempo = sum(s["s"] for s in ss)
    est = Counter()
    for s in ss:
        for k, v in s["estados"].items():
            est[k] += v * s["s"] / tempo
    us = [u for f in fs for u in f["usos"] if u["mob"] == "champion_shade"]
    d3 = [x for f in fs for x in f["danos"] if x["fase"] == 3]
    notas = Counter()
    for f in fs:
        for _, texto, c in f["notas"]:                  # ela anota no diário do dono
            notas[texto] += c
    feita = sum(c for t, c in notas.items() if t.startswith("dupla:"))
    porque = Counter()
    for t, c in notas.items():
        if "dupla perdida" in t:
            porque[t.rsplit(", ", 1)[-1].rstrip(")")] += c
        elif "sem resposta" in t:
            porque["em recarga"] += c
    cheg = [x for s in ss for x in s["chegar_s"]]
    return {"lutas": len(ss), "s": tempo, "estados": dict(est), "golpes_min": len(us) / tempo * 60,
            "acerto": sum(u["d"] == "acertou" for u in us) / max(1, len(us)),
            "ameaca": sum(u["d"] in ("acertou", "bloqueado", "evitado") for u in us) / max(1, len(us)),
            "dano3": sum(x["v"] for x in d3 if x["mob"] == "champion_shade") / max(1e-9, sum(x["v"] for x in d3)),
            "dist": MD.mediana([s["dist"] for s in ss]), "dist90": MD.mediana([s["dist90"] for s in ss]),
            "longe": MD.media([s["longe"] for s in ss]), "presa": max(s["presa_max"] for s in ss),
            "entre_dois": MD.media([s["entre_dois"] for s in ss]),
            "investida_ok": sum(s["saiu"] for s in ss) / max(1, sum(s["investidas"] for s in ss)),
            "investida_dupla": sum(s["dupla"] for s in ss) / max(1, sum(s["investidas"] for s in ss)),
            "chegar_s": MD.mediana(cheg), "duplas": feita, "duplas_min": feita / tempo * 60, "perdidas": dict(porque),
            "juntos_min": sum(f["juntos"] for f in fs if f.get("sombra")) / max(1e-9, tempo) * 60}


# --- texto -----------------------------------------------------------------------------------------------------------

def _linha_golpe(k: str, g: dict) -> str:
    return (f"  {k:20s} {g['n']:5d}  {g['por_min']:4.1f}/min {pc(g['fatia'])} | acerta {pc(g['acertou'])} escudo {pc(g['bloqueado'])} "
            f"evita {pc(g['evitado'])} vazio {pc(g['vazio'])} | por corte {pc(g['por_corte'])} | cortado {pc(g['cortado'])} | igual a cada {g['vao']:4.0f} s | "
            f"dano {pc(g['dano'])} ({100 * g['dano_uso']:4.1f}/uso) | em {pc(g['lutas'])} das lutas")


def texto(fs: list[dict], ms: list, mob: str = "fallen_champion", titulo: str = "") -> str:
    o = [f"== {titulo or mob}: {len(fs)} lutas =="]
    for fase in (1, 2, 3):
        gs = golpes(fs, fase, mob)
        if not gs:
            continue
        r = repeticao(fs, fase, mob)
        o.append(f"\nfase {fase}: mesmo golpe seguido {pc(r['igual'])}, vaivém A-B-A {pc(r['vaivem'])}, "
                 f"{r['em5']:.1f} diferentes a cada 5; pares: "
                 + ", ".join(f"{a} > {b} {pc(c).strip()}" for a, b, c in r["duplas"]))
        o += [_linha_golpe(k, g) for k, g in gs.items()]
        for outro in ("faceless_soldier", "champion_shade"):
            o += ["  * " + _linha_golpe(k, g).strip() for k, g in golpes(fs, fase, outro).items()]
    s = sombra(fs)
    if s:
        o.append(f"\nsombra ({s['lutas']} lutas): {s['golpes_min']:.1f} golpes/min, ameaça {pc(s['ameaca'])}, acerta "
                 f"{pc(s['acerto'])}, {pc(s['dano3'])} do dano da fase 3; juntos com ele {s['juntos_min']:.1f}/min")
        o.append("  tempo: " + ", ".join(f"{k} {pc(v).strip()}" for k, v in sorted(s["estados"].items(), key=lambda x: -x[1])))
        o.append(f"  distância {s['dist']:.1f} (90%: {s['dist90']:.1f}), longe {pc(s['longe'])}, maior tempo presa "
                 f"{s['presa']:.1f} s, jogador entre os dois {pc(s['entre_dois'])}")
        o.append(f"  investidas: {pc(s['investida_ok'])} viram golpe, {pc(s['investida_dupla'])} viram dupla com ele (chega em {s['chegar_s']:.1f} s); duplas {s['duplas']} "
                 f"({s['duplas_min']:.1f}/min), perdidas: " + ", ".join(f"{k} {v}" for k, v in s["perdidas"].items()))
    nt = Counter()
    for f in fs:
        for _, t, c in f["notas"]:
            nt[t] += c
    if nt:
        n = len(fs)
        soma = lambda *p: sum(c for t, c in nt.items() if t.startswith(p)) / n
        o.append(f"\nIA, por luta: emendas {soma('emenda'):.1f}, apertos {soma('aperta'):.1f}, fintas {soma('finta: '):.1f}, travas {soma('trava em'):.1f}, "
                 f"pune hábito {soma('puniu'):.1f}, salta para trás {soma('salto para trás'):.1f}, desiste {soma('desistiu', 'sem espaço'):.1f}, "
                 f"rodeio preso {soma('rodeio preso'):.1f}; guarda {soma('entrou na guarda'):.1f}: quebrada {soma('guarda quebrada'):.1f}, aparou {soma('guarda aparou'):.1f}")
    mortes = Counter((f["morte"]["fase"], f["morte"]["mob"], f["morte"]["golpe"]) for f in fs if f.get("morte"))
    if mortes:
        o.append("\nmortes: " + ", ".join(f"{b.split('_')[-1]}/{c} (fase {a}) {n}" for (a, b, c), n in mortes.most_common(12)))
        secas = [f for f in fs if f.get("morte") and f["morte"]["vida_3s"] >= 0.5]
        o.append(f"  morreu tendo metade da vida 3 s antes: {len(secas)} de {sum(mortes.values())}; por fase: "
                 + ", ".join(f"{k}: {v}" for k, v in sorted(Counter(f["morte"]["fase"] for f in fs if f.get("morte")).items())))
    outros = Counter()
    for f in fs:
        for x in f["danos"]:
            if x["mob"] == "-":
                outros[x["golpe"]] += x["v"]
    if outros:
        o.append("  dano sem dono (vidas): " + ", ".join(f"{k} {v:.1f}" for k, v in outros.most_common(5)))
    return "\n".join(o)


def quadro(ms: list, por: str = "persona") -> str:
    """Uma linha por persona (ou classe, ou habilidade): vitória, tempo e o ritmo de cada fase."""
    g = defaultdict(list)
    for m in ms:
        if not m.invalida and m.persona != "inerte":
            g[getattr(m, por)].append(m)
    o = [f"{por:16s}   n  vit   s   vida fim  poções | por fase: ar morto / ameaças min / viradas min / parado / dano levado por min"]
    for k, xs in g.items():
        fases = []
        for f in (1, 2, 3):
            ts = [t for m in xs for t in m.fases if t.nome == f"fase {f}"]
            if ts:
                fases.append(f"F{f} {pc(MD.media([t.estados['ar_morto'] for t in ts]))} {MD.media([t.ameacas_min for t in ts]):4.0f} "
                             f"{MD.media([t.alternancias_min for t in ts]):3.0f} {pc(MD.media([t.parado for t in ts]))} "
                             f"{100 * MD.media([t.dano_levado / max(.05, t.segundos / 60) for t in ts]):4.0f}%")
        o.append(f"{k:16s} {len(xs):3d} {pc(MD.media([float(m.vitoria) for m in xs]))} {MD.mediana([m.segundos for m in xs]):4.0f} "
                 f"{pc(MD.mediana([m.vida_fim for m in xs if m.vitoria]))} {MD.media([m.pocoes for m in xs]):5.1f}  | " + " | ".join(fases))
    return "\n".join(o)


def main(nome: str) -> None:
    fs, ms = lote(nome), MD.lote(nome)
    base = [f for f in fs if "_v_" not in f["mob"]]
    chefe = base[0]["mob"] if base else fs[0]["mob"]
    moda = Counter(f["nivel"] for f in base).most_common(1)[0][0]
    vale = [f for f in base if f["nivel"] == moda and f["hab"] != "oraculo"]
    ids = {f["id"] for f in vale}
    mv = [m for m in ms if m.id in ids]
    print(texto(vale, mv, chefe, f"{chefe} no nível {moda}"))
    for por in ("hab", "persona"):
        print("\n" + quadro(mv, por))
    for rot, filtro in (("oráculo", lambda f: f["hab"] == "oraculo"),):
        xs = [f for f in base if filtro(f)]
        if xs:
            print(f"\n{rot}: o que ainda acerta quem reage perfeito (dos cortes que ameaçaram, quantos pegaram)")
            for classe in sorted({f["classe"] for f in xs}):
                ys = [f for f in xs if f["classe"] == classe]
                linhas = []
                for m in ("fallen_champion", "champion_shade", "faceless_soldier"):
                    linhas += [f"{k} {pc(g['por_corte']).strip()} de {g['cortes']}" for k, g in golpes(ys, None, m).items() if g["por_corte"] > 0.05]
                print(f"  {classe}: " + ", ".join(linhas))
    outros = sorted({f["nivel"] for f in base} - {moda})
    if outros:
        print("\npor nível do jogador (médio):")
        for nv in sorted(outros + [moda]):
            ys = {f["id"] for f in base if f["nivel"] == nv and f["hab"] == "medio"}
            zs = [m for m in ms if m.id in ys]
            cl = {f["id"]: f["classe"] for f in base}
            print(f"  nível {nv}: n {len(zs):3d}  vitória {pc(MD.media([float(m.vitoria) for m in zs]))}  "
                  f"{MD.mediana([m.segundos for m in zs]):.0f} s; " + ", ".join(
                      f"{c} {pc(MD.media([float(m.vitoria) for m in zs if cl[m.id] == c]))}" for c in ("mage", "warrior")))
    vs = sorted({f["mob"] for f in fs if "_v_" in f["mob"]})
    if vs:
        print("\nvariantes (mesmas personas, habilidades e sementes):")
        chaves = lambda f: (f["persona"], f["hab"], f["id"].rsplit(".", 1)[-1])
        for v in vs:
            deles = {chaves(f): f for f in fs if f["mob"] == v}
            for rot, ys in (("como é", [f for f in vale if chaves(f) in deles]), (v.split("_v_")[-1], list(deles.values()))):
                ids = {f["id"] for f in ys}
                zs = [m for m in ms if m.id in ids]
                print(f"  {rot:14s} n {len(zs):3d} vitória {pc(MD.media([float(m.vitoria) for m in zs]))} "
                      f"{MD.mediana([m.segundos for m in zs]):4.0f} s | " + " | ".join(
                          f"F{f} {MD.media([t.segundos for t in ts]):3.0f} s, ar morto {pc(MD.media([t.estados['ar_morto'] for t in ts]))}, "
                          f"ameaças {MD.media([t.ameacas_min for t in ts]):3.0f}/min, dano {100 * MD.media([t.dano_levado / max(.05, t.segundos / 60) for t in ts]):3.0f}%/min"
                          for f in (1, 2, 3) if (ts := [t for m in zs for t in m.fases if t.nome == f"fase {f}"])))
