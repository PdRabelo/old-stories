"""O diagnóstico do balanço (docs/BALANCO_COMBATE.md 4 e 5): das medidas de um lote às acusações.

Uma acusação diz o que está errado, com o número e o limite; não diz como consertar. Severidade: 3 quebra a luta,
2 deixa chata ou injusta, 1 é aviso.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .. import contrato as K
from . import builds as B
from . import medidas as MD
from .medidas import Medida, media, mediana

METAS_ARQ = Path(__file__).resolve().parent / "metas.json"
HABS = ("novato", "medio", "bom")


def metas() -> dict:
    return json.loads(METAS_ARQ.read_text(encoding="utf-8"))


def papel(mob: str, m: dict | None = None) -> str:
    m = m or metas()
    p = m["papel_do_mob"].get(mob) or K.carregar(mob).patamar
    return p if p in m["papeis"] else "comum"


@dataclass
class Acusacao:
    tipo: str
    severidade: int
    texto: str
    fase: str = ""


@dataclass
class FichaMob:
    mob: str
    nivel: int
    papel: str
    vida: float
    duracao: dict = field(default_factory=dict)         # hab -> mediana dos segundos (vitórias)
    por_persona: dict = field(default_factory=dict)     # persona -> {seg, vitoria, vida_perdida, dps}
    vitoria: dict = field(default_factory=dict)         # hab -> fração
    vida_perdida: dict = field(default_factory=dict)    # hab -> mediana
    parado_s: float | None = None
    trecho: dict = field(default_factory=dict)          # medidas médias do jogador médio (luta toda)
    fases: dict = field(default_factory=dict)           # fase -> medidas médias
    golpes: dict = field(default_factory=dict)
    acusacoes: list = field(default_factory=list)

    @property
    def nota(self) -> int:
        """Soma das severidades: a ordem do trabalho, não uma nota de diversão."""
        return sum(a.severidade for a in self.acusacoes)


CAMPOS = ("ataque", "defesa", "desloca", "parado", "preso", "mob_golpe", "mob_persegue", "mob_vao", "mob_parado",
          "ar_morto_max", "alternancias_min", "ameacas_min", "acertos_min", "golpe_top", "golpes_efetivos",
          "novidade_s", "cauda", "segundos")


def _medio(ts: list) -> dict:
    ts = [t for t in ts if t]
    if not ts:
        return {}
    d = {c: round(media([getattr(t, c) for t in ts]), 3) for c in CAMPOS}
    # a mediana: o mago espera a recarga da skill de encher em qualquer mob (25 a 30%), e isso é do kit, não do mob
    d["ar_morto"] = round(mediana([t.estados.get("ar_morto", 0) for t in ts]), 3)
    d["so_andando"] = round(media([t.so_andando for t in ts], 0.0), 3)
    d["lidas"] = sum(sum(t.respostas.values()) for t in ts)
    g = Counter()
    for t in ts:
        g.update(t.golpes)
    d["golpes"] = dict(g.most_common())
    d["golpes_por_luta"] = round(sum(g.values()) / len(ts), 1)
    return d


def afoita(pid: str) -> bool:
    """A persona que ignora a defesa de propósito. Nos papéis que pedem leitura do golpe ela mede o preço da
    imprudência, não a habilidade: fica fora da vitória e da duração do contrato, e aparece à parte."""
    p = B.personas().get(pid)
    return p is not None and p.cerebro.get("ousadia", 0) >= 0.5


PEDE_LEITURA = ("elite", "mini-boss", "boss")


def ficha(mob: str, ms: list[Medida], m: dict | None = None) -> FichaMob:
    m = m or metas()
    pp = papel(mob, m)
    boas = [x for x in ms if not x.invalida and not x.restr]
    jog = [x for x in boas if x.persona != "inerte"]
    f = FichaMob(mob, jog[0].nivel if jog else 0, pp, jog[0].vida_mob if jog else 0)
    regua = [x for x in jog if pp not in PEDE_LEITURA or not afoita(x.persona)]
    for h in HABS:
        hs = [x for x in regua if x.hab == h]
        if not hs:
            continue
        f.vitoria[h] = round(media([x.vitoria for x in hs]), 3)
        f.duracao[h] = round(mediana([x.segundos for x in hs if x.vitoria], float("nan")), 1)
        f.vida_perdida[h] = round(mediana([1 - x.vida_min for x in hs]), 3)
    por = defaultdict(list)
    for x in jog:
        if x.hab == "medio":
            por[x.persona].append(x)
    for p, xs in por.items():
        f.por_persona[p] = {
            "seg": round(mediana([x.segundos for x in xs if x.vitoria], float("nan")), 1),
            "vitoria": round(media([x.vitoria for x in xs]), 2),
            "vida_perdida": round(mediana([1 - x.vida_min for x in xs]), 2),
            "dps": round(mediana([x.dps for x in xs]), 1),
            "fonte": Counter(x.fonte_top for x in xs).most_common(1)[0][0],
            "fatia": round(media([x.fatia_top for x in xs]), 2),
            "fontes": round(media([x.fontes_efetivas for x in xs]), 1)}
    inertes = [x for x in boas if x.persona == "inerte"]
    if inertes:
        f.parado_s = round(mediana([x.segundos if x.motivo == "derrota" else 999 for x in inertes]), 1)
    medios = [x for x in regua if x.hab == "medio"]
    f.trecho = _medio([x.todo for x in medios])
    f.golpes = f.trecho.get("golpes", {})
    fases = defaultdict(list)
    for x in medios:
        for t in x.fases:
            fases[t.nome].append(t)
    f.fases = {k: _medio(v) for k, v in sorted(fases.items())}
    f.acusacoes = acusar(f, m, len(medios))
    return f


def acusar(f: FichaMob, m: dict, n: int) -> list[Acusacao]:
    out: list[Acusacao] = []
    alvo, lim = {**m["papeis"][f.papel], **m["encontro"].get(f.mob, {}).get("contrato", {})}, m["limites"]
    a = lambda t, s, x, fase="": out.append(Acusacao(t, s, x, fase))
    d = f.duracao.get("medio")
    lo, hi = alvo["duracao_s"]
    if d == d and d is not None:
        if d < lo:
            a("curta", 3 if d < lo * 0.5 else 2 if d < lo * 0.8 else 1, f"dura {d:.0f} s; o papel ({f.papel}) pede {lo} a {hi}")
        elif d > hi:
            a("longa", 3 if d > hi * 2 else 2 if d > hi * 1.25 else 1, f"dura {d:.0f} s; o papel ({f.papel}) pede {lo} a {hi}")
    if alvo["parado_s"] and f.parado_s is not None:
        pl, ph = alvo["parado_s"]
        if f.parado_s > ph * 1.1:
            a("inofensivo", 3 if f.parado_s > ph * 2 else 2 if f.parado_s > ph * 1.4 else 1,
              f"quem não reage aguenta {'mais de 120' if f.parado_s >= 999 else round(f.parado_s)} s; pede {pl} a {ph}")
        elif f.parado_s < pl * 0.9:
            a("letal", 2, f"mata quem não reage em {f.parado_s:.0f} s; pede {pl} a {ph}")
    for h in HABS:
        if h not in f.vitoria:
            continue
        vl, vh = alvo["vitoria"][h]
        v = f.vitoria[h]
        if v < vl - 0.10:
            a("dificil", 3 if v < vl - 0.3 else 2, f"o {h} vence {v:.0%}; pede de {vl:.0%} a {vh:.0%}")
        elif v > vh + 0.10:
            a("facil", 3 if v > vh + 0.3 else 2, f"o {h} vence {v:.0%}; pede de {vl:.0%} a {vh:.0%}")
    # as medidas de tédio: por fase quando há fases, senão a luta toda
    for nome, t in (f.fases or {"": f.trecho}).items():
        if not t:
            continue
        am = lim["ar_morto"][f.papel]
        if t["ar_morto"] > am:
            a("ar_morto", 3 if t["ar_morto"] > 2 * am else 2, f"{t['ar_morto']:.0%} do tempo sem ameaça e sem "
              f"oportunidade; o limite é {am:.0%}", nome)
        mn = lim["ameacas_min"][f.papel]
        if t["ameacas_min"] < mn * 0.85:
            a("passivo", 3 if t["ameacas_min"] < mn * 0.5 else 2,
              f"{t['ameacas_min']:.0f} ameaças por minuto; o piso é {mn}", nome)
        if t["mob_vao"] > lim["perseguicao_vao"]:
            a("nao_alcanca", 2, f"passa {t['mob_vao']:.0%} do tempo correndo atrás sem encurtar", nome)
        if f.papel != "bando" and t["mob_parado"] > lim["mob_parado"]:
            a("mob_parado", 2, f"passa {t['mob_parado']:.0%} do tempo sem golpear nem andar", nome)
        if f.papel != "bando" and t["golpes_por_luta"] >= 3 and t["golpe_top"] > lim["golpe_dominante"] \
                and t["segundos"] > 8:
            top = max(t["golpes"], key=t["golpes"].get)
            a("repete", 3 if t["golpe_top"] > 0.8 and f.papel != "comum" else 2 if f.papel != "comum" else 1,
              f"{t['golpe_top']:.0%} dos golpes numa luta são o mesmo (o mais comum: {top}); limite "
              f"{lim['golpe_dominante']:.0%}", nome)
        if f.papel != "bando" and t["novidade_s"] > lim["novidade_s"] and t["segundos"] > 15:
            a("esgotado", 2, f"um golpe diferente a cada {t['novidade_s']:.0f} s; limite {lim['novidade_s']}", nome)
        if t["so_andando"] > lim["so_andando"] and t["lidas"] >= 4 * n:
            a("so_andar", 2, f"{t['so_andando']:.0%} dos golpes lidos se resolvem só andando", nome)
    # os extremos entre personas
    segs = {p: x["seg"] for p, x in f.por_persona.items() if x["seg"] == x["seg"]}
    if len(segs) >= 2:
        p1, p2 = min(segs, key=segs.get), max(segs, key=segs.get)
        r = segs[p2] / max(0.5, segs[p1])
        if r > lim["persona_mob"] and segs[p2] - segs[p1] > 4:
            a("desigual", 2 if r > 1.6 * lim["persona_mob"] else 1,
              f"{p2} leva {r:.1f}× o tempo de {p1} ({segs[p2]:.0f} s contra {segs[p1]:.0f} s)")
    out.sort(key=lambda x: -x.severidade)
    return out


def fichas(ms: list[Medida]) -> list[FichaMob]:
    por = defaultdict(list)
    for x in ms:
        por[x.mob].append(x)
    m = metas()
    out = [ficha(k, v, m) for k, v in por.items()]
    out.sort(key=lambda f: (f.nivel, f.mob))
    return out


# --- as classes contra a régua -----------------------------------------------------------------------------------------

def personas(ms: list[Medida], fs: list[FichaMob]) -> dict[str, dict]:
    """Cada persona contra a mediana do nível: o tempo em relação às outras no mesmo mob (média geométrica), a vida
    perdida, e quanto uma fonte só responde pelo dano."""
    import math
    out = {}
    ref = {f.mob: mediana([x["seg"] for x in f.por_persona.values() if x["seg"] == x["seg"]]) for f in fs}
    for pid, p in B.personas().items():
        xs = [x for x in ms if x.persona == pid and not x.restr and not x.invalida and x.hab == "medio"]
        if not xs:
            continue
        raz = [math.log(f.por_persona[pid]["seg"] / ref[f.mob]) for f in fs
               if pid in f.por_persona and f.por_persona[pid]["seg"] == f.por_persona[pid]["seg"] and ref[f.mob] > 0]
        out[pid] = {"rotulo": p.rotulo, "tempo": round(math.exp(media(raz)), 2) if raz else None, "lutas": len(xs),
                    "vitoria": round(media([x.vitoria for x in xs]), 3),
                    "vida_perdida": round(media([1 - x.vida_min for x in xs]), 3),
                    "ataque": round(media([x.todo.ataque for x in xs]), 2),
                    "defesa": round(media([x.todo.defesa for x in xs]), 2),
                    "desloca": round(media([x.todo.desloca for x in xs]), 2),
                    "parado": round(media([x.todo.parado for x in xs]), 2),
                    "ar_morto": round(media([x.todo.estados.get("ar_morto", 0) for x in xs]), 2),
                    "fatia_top": round(media([x.fatia_top for x in xs]), 2),
                    "fontes": round(media([x.fontes_efetivas for x in xs]), 1),
                    "sem_mana": round(media([x.sem_mana for x in xs]), 2),
                    "sem_stamina": round(media([x.sem_stamina for x in xs]), 2),
                    "sequencia": max(x.sequencia for x in xs),
                    "basico": round(media([x.basico for x in xs]), 3),
                    "skill_s": round(mediana([x.skill_s for x in xs]), 2),
                    "so_clique_s": round(mediana([x.so_clique_s for x in xs]), 1),
                    "arremates_min": round(media([x.arremates_min for x in xs]), 1),
                    "trocas": round(media([x.trocas for x in xs]), 2),
                    "premio": round(media([x.premio for x in xs]), 3),
                    "fatias": _fatias(xs)}
    return out


def _fatias(xs: list[Medida]) -> dict[str, float]:
    c = defaultdict(float)
    for x in xs:
        for k, v in x.fontes.items():
            c["golpe" if k in MD.BASICO else k] += v / len(xs)
    return {k: round(v, 3) for k, v in sorted(c.items(), key=lambda kv: -kv[1])}


# --- jogo restrito ----------------------------------------------------------------------------------------------------

def resultado(x: Medida) -> float:
    """O resultado de uma luta num número só, para comparar restrições: vencer rápido vale mais; perder vale a fração
    da vida que tirou do mob, abaixo de qualquer vitória. 1 / segundos vira "lutas por minuto"."""
    if x.vitoria:
        return 60.0 / max(1.0, x.segundos)
    feito = 1.0 - x.mob_restou
    return 60.0 / max(1.0, x.segundos) * feito * 0.5 if x.motivo == "derrota" else 60.0 / x.segundos * feito


def restrito(ms: list[Medida]) -> list[dict]:
    """Por persona e mob: o resultado de cada restrição sobre o do jogo inteiro."""
    g = defaultdict(list)
    for x in ms:
        if not x.invalida and x.persona != "inerte":
            g[(x.persona, x.mob, x.restr)].append(x)
    out = []
    for (p, mob, r), xs in g.items():
        cheio = g.get((p, mob, ""))
        if not r or not cheio:
            continue
        base = media([resultado(x) for x in cheio])
        out.append({"persona": p, "mob": mob, "restr": r, "razao": round(media([resultado(x) for x in xs]) / base, 3),
                    "vitoria": round(media([x.vitoria for x in xs]), 2),
                    "vitoria_cheio": round(media([x.vitoria for x in cheio]), 2),
                    "seg": round(mediana([x.segundos for x in xs]), 1),
                    "seg_cheio": round(mediana([x.segundos for x in cheio]), 1),
                    "vida": round(media([1 - x.vida_min for x in xs]), 2),
                    "vida_cheio": round(media([1 - x.vida_min for x in cheio]), 2)})
    return out


def resumo_restrito(rs: list[dict]) -> dict[str, dict[str, dict]]:
    """persona → restrição → média da razão pelos mobs (e em quantos passou do limite)."""
    lim = metas()["limites"]["so_uma"]
    g = defaultdict(lambda: defaultdict(list))
    for r in rs:
        g[r["persona"]][r["restr"]].append(r)
    return {p: {k: {"razao": round(media([x["razao"] for x in v]), 2),
                    "pior": round(max(x["razao"] for x in v), 2),
                    "passa": sum(x["razao"] >= lim for x in v), "de": len(v),
                    "vitoria": round(media([x["vitoria"] - x["vitoria_cheio"] for x in v]), 2),
                    "vida": round(media([x["vida"] - x["vida_cheio"] for x in v]), 2)} for k, v in d.items()}
            for p, d in g.items()}


def variedade(pid: str, x: dict | None = None, rr: dict | None = None) -> list[Acusacao]:
    """As acusações de uma classe (metas.json, "variedade"): a luta tem de ser de skills que se emendam. `x` é a linha de
    `personas`, `rr` a de `resumo_restrito`; cada lote traz uma das duas."""
    m = metas()
    v, p, out = m["variedade"], B.personas()[pid], []
    if p.classe not in v["basico"]:                # o Aprendiz só tem o golpe básico: não há o que variar
        return out
    if x and not afoita(pid):
        if x["basico"] > v["basico"][p.classe]:
            out.append(Acusacao("basico", 2, f"{x['basico']:.0%} do dano é golpe básico; o limite é {v['basico'][p.classe]:.0%}"))
        if x["skill_s"] == x["skill_s"] and x["skill_s"] > v["skill_s"][p.classe]:
            out.append(Acusacao("skill_rara", 2, f"uma skill a cada {x['skill_s']:.1f} s; o limite é {v['skill_s'][p.classe]}"))
        if x["so_clique_s"] > v["so_clique_s"]:
            out.append(Acusacao("so_clique", 2, f"até {x['so_clique_s']:.0f} s seguidos só clicando; o limite é {v['so_clique_s']}"))
        pl, ph = v["premio"]
        if x["premio"] < pl:
            out.append(Acusacao("combo_nao_paga", 2, f"só {x['premio']:.0%} do dano vem de emendar; o piso é {pl:.0%}"))
        elif x["premio"] > ph:
            out.append(Acusacao("combo_obriga", 2, f"{x['premio']:.0%} do dano só existe na ordem certa; o teto é {ph:.0%}"))
    for k, r in (rr or {}).items():
        if k.startswith("so-") and r["razao"] > m["limites"]["so_uma"]:
            out.append(Acusacao("spam", 3, f"jogar só com {k[3:]} dá {r['razao']:.0%} do kit inteiro; o limite é {m['limites']['so_uma']:.0%}"))
        if k == "sem_combo" and not afoita(pid) and r["razao"] > v["sem_combo"]:
            out.append(Acusacao("planejar_custa", 2, f"quem aperta o que está pronto faz {r['razao']:.0%} de quem planeja a ordem; o limite é {v['sem_combo']:.0%}"))
    return out


def texto(ms: list[Medida]) -> str:
    fs = fichas(ms)
    out = []
    inval = [x for x in ms if x.invalida]
    rec = sorted({r for x in ms for r in x.recusas})
    out.append(f"{len(ms)} lutas, {len(inval)} inválidas" + (f"; build recusada: {rec[:4]}" if rec else ""))
    out.append("\nMobs (jogador médio; duração em s; vitória novato/médio/bom; parado = quanto aguenta quem não reage)")
    for f in sorted(fs, key=lambda f: -f.nota):
        v = "/".join(f"{f.vitoria.get(h, float('nan')):.0%}" for h in HABS)
        t = f.trecho
        out.append(f"\n{f.mob} (nível {f.nivel}, {f.papel}, vida {f.vida:.0f})  nota de problema {f.nota}")
        out.append(f"   dura {f.duracao.get('medio')} s  vence {v}  perde {f.vida_perdida.get('medio', 0):.0%} da vida  "
                   f"parado {f.parado_s}  ameaças/min {t.get('ameacas_min')}  ar morto {t.get('ar_morto')}")
        out.append("   " + "  ".join(f"{p} {x['seg']}s" + ("" if x["vitoria"] == 1 else f"({x['vitoria']:.0%})")
                                     for p, x in f.por_persona.items()))
        for a in f.acusacoes:
            out.append(f"   [{a.severidade}] {a.fase + ': ' if a.fase else ''}{a.tipo}: {a.texto}")
    out.append("\nPersonas (tempo = razão contra a mediana dos outros no mesmo mob)")
    for p, x in personas(ms, fs).items():
        out.append(f"  {p:17s} tempo {x['tempo']}  vitória {x['vitoria']:.0%}  vida perdida {x['vida_perdida']:.0%}  "
                   f"ataca {x['ataque']:.0%} defende {x['defesa']:.0%} anda {x['desloca']:.0%} parado {x['parado']:.0%}  "
                   f"ar morto {x['ar_morto']:.0%}  maior fatia {x['fatia_top']:.0%} ({x['fontes']} fontes)  sem mana "
                   f"{x['sem_mana']:.0%} sem stamina {x['sem_stamina']:.0%}  seq {x['sequencia']}")
        out.append("       " + ", ".join(f"{k} {v:.0%}" for k, v in list(x["fatias"].items())[:9]))
        out.append(f"       básico {x['basico']:.0%} do dano  uma skill a cada {x['skill_s']} s  maior trecho só clicando "
                   f"{x['so_clique_s']} s  combos/min {x['arremates_min']}  dano que é do combo {x['premio']:.0%}  skills trocadas {x['trocas']:.0%}")
        out += [f"       [{a.severidade}] {a.tipo}: {a.texto}" for a in variedade(p, x)]
    rr = resumo_restrito(restrito(ms))
    if rr:
        out.append("\nJogo restrito (resultado sobre o do kit inteiro; so- = só essa fonte; entre parênteses, a "
                   "mudança na vitória e na vida perdida, em pontos)")
        for p, d in rr.items():
            out.append(f"  {p}: " + "  ".join(f"{k} {v['razao']}" + ("!" if v["passa"] and k.startswith("so-") else "")
                                             + f"({v['vitoria'] * 100:+.0f}/{v['vida'] * 100:+.0f})"
                                             for k, v in sorted(d.items(), key=lambda kv: -kv[1]["razao"])))
            out += [f"     [{a.severidade}] {a.tipo}: {a.texto}" for a in variedade(p, None, d)]
    return "\n".join(out)
