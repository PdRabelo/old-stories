"""As medidas de uma luta (docs/BALANCO_COMBATE.md 4), da telemetria do laboratório.

Tudo é por **trecho**: a luta inteira e cada fase do mob (a troca de fase separa). Uma medida que sai de uma fase curta
demais (menos de 3 s) fica fora do diagnóstico da fase.
"""
from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

from .. import calc as CA
from .. import jogador as J
from .. import metricas as M

# bits da coluna de estado do bot (FightRun.recordBot)
ESQUIVA, CONJURA, BLOQUEIO, GOLPE, PRESO_SKILL, ATORDOADO, BARREIRA, BEBENDO = 2, 4, 32, 64, 128, 256, 512, 1024
ANDAR = 1 | 2 | 4 | 8
DEPOIS_DA_SKILL = 6             # ticks depois de soltar uma skill instantânea que ainda são dela
DEPOIS_DO_GOLPE = 4
VAO_JANELA, VAO_GANHO, VAO_DIST = 40, 0.75, 4.0
# o dano que é consequência de uma skill conta nela? Não: conta como a reação ou o estado, que é outra fonte.
APELIDO = {"burn": "queimadura", "bleed": "sangramento", "wither": "corrosao"}
BASICO = {"golpe", "pesado", "sangramento"}
REACOES = {"wildfire", "crush"}         # as reações do mago que ferem: o dano delas é todo do combo


@dataclass
class Trecho:
    """As medidas de um pedaço da luta (a luta toda, ou uma fase do mob)."""
    nome: str
    segundos: float
    # o jogador: fatias do tempo, somam 1
    ataque: float = 0.0
    defesa: float = 0.0
    desloca: float = 0.0
    parado: float = 0.0
    preso: float = 0.0
    # o mob: fatias do tempo, somam 1
    mob_golpe: float = 0.0
    mob_persegue: float = 0.0
    mob_vao: float = 0.0            # parte da perseguição que não encurta nada
    mob_parado: float = 0.0
    # ritmo
    estados: dict = field(default_factory=dict)     # perigo, janela, troca, ar_morto
    ar_morto_max: float = 0.0
    alternancias_min: float = 0.0
    ameacas_min: float = 0.0
    acertos_min: float = 0.0
    respostas: dict = field(default_factory=dict)   # como o jogador respondeu às ameaças
    so_andando: float | None = None                 # ameaças que passaram só porque ele andou
    # repertório do mob
    golpes: dict = field(default_factory=dict)
    golpe_top: float = 0.0
    golpes_efetivos: float = 0.0    # 2^entropia
    novidade_s: float = 0.0         # segundos por golpe diferente
    cauda: float = 0.0              # fração do trecho depois do último golpe novo
    dano_levado: float = 0.0        # fração da vida
    dano_causado: float = 0.0


@dataclass
class Medida:
    id: str
    mob: str
    arena: str
    persona: str
    restr: str
    hab: str
    semente: int
    nivel: int
    motivo: str
    invalida: str | None = None
    vitoria: bool = False
    segundos: float = 0.0           # do começo da briga ao fim
    vida_min: float = 1.0
    vida_fim: float = 1.0
    dps: float = 0.0
    vida_mob: float = 0.0
    mob_restou: float = 0.0         # fração da vida que o mob ainda tinha no fim
    vida_max: float = 0.0
    fontes: dict = field(default_factory=dict)      # causa -> fração do dano
    fonte_top: str = ""
    fatia_top: float = 0.0
    fontes_efetivas: float = 0.0
    usos: dict = field(default_factory=dict)
    acoes_efetivas: float = 0.0     # 2^entropia das ações (skills e golpe básico agrupado)
    sequencia: int = 0              # maior repetição seguida da mesma skill
    basico: float = 0.0             # fração do dano que é golpe básico (sequência, pesado e o sangramento da arma)
    skill_s: float | None = None    # segundos entre uma skill e a outra
    so_clique_s: float = 0.0        # o maior trecho da luta batendo só com o golpe básico, sem soltar skill
    arremates_min: float = 0.0      # arremates em alvo aberto (e reações do mago) por minuto
    premio: float = 0.0             # fração do dano que só existe pelo combo: o a mais dos arremates e as reações
    trocas: float = 0.0             # das skills soltas, quantas foram diferentes da anterior
    mana_min: float = 1.0
    sem_mana: float = 0.0
    stamina_min: float = 1.0
    sem_stamina: float = 0.0
    pocoes: int = 0
    decidida: float | None = None   # preenchido pelo lote (tensão)
    suspense: float | None = None
    todo: Trecho | None = None
    fases: list = field(default_factory=list)
    curva: list = field(default_factory=list)       # (vida do bot, vida do mob) a cada segundo
    recusas: list = field(default_factory=list)


def _efetivos(c: Counter | dict) -> float:
    n = sum(c.values())
    if n <= 0:
        return 0.0
    return 2 ** -sum(v / n * math.log2(v / n) for v in c.values() if v > 0)


def _nome(id_: str) -> tuple[str, str, str]:
    """persona, restrição, habilidade a partir do id."""
    p = id_.split(".")
    tag = p[2]
    persona, _, restr = tag.partition("~")
    return persona, restr, p[3]


def _fase_de(linhas: list, k0: int, nomes: list[str], n: int) -> list[int]:
    """A fase do mob em cada tick (0 = trocando)."""
    out = [1] * n
    f, dentro, saiu = 1, False, -10 ** 6
    for t in range(n):
        i = t - k0
        nome = nomes[linhas[i][6]] if 0 <= i < len(linhas) and linhas[i][6] < len(nomes) else ""
        troca = "troca de fase" in nome
        if troca and not dentro and t - saiu > 60:      # a troca em dois atos (o golpe final e a volta) é uma só
            f += 1
        if dentro and not troca:
            saiu = t
        dentro = troca
        out[t] = 0 if troca else f
    return out


def analisar(arq: Path) -> Medida:
    d = M.ler(arq)
    h, fim, ev, bot = d["cabecalho"], d["fim"], d["eventos"], d["bot"]
    persona, restr, hab = _nome(h["id"])
    m = Medida(h["id"], h["mob"].split(":")[-1], h["arena"], persona, restr, hab, h["semente"], h["nivel"],
               fim["motivo"], fim.get("invalida"))
    m.recusas = [e["texto"] for e in ev if e["tipo"] == "build_recusada"]
    if m.invalida or not bot:
        return m
    vmax = m.vida_max = h.get("bot_vida_max", 100.0)
    mmax, smax = max(1.0, h.get("bot_mana_max", 1.0)), max(1.0, h.get("bot_stamina_max", 100.0))
    pi = next((i for i, x in enumerate(d["mobs"]) if x["principal"]), 0)
    pm = d["mobs"][pi]
    L, k0 = pm["linhas"], pm["k0"]
    n = len(bot)
    donos = [x for x in d["mobs"] if x["principal"]]             # num bando, a vida é a soma dos principais
    m.vida_mob = sum(x["vida_max"] for x in donos)
    m.vitoria = m.motivo == "vitoria"
    m.vida_min = 0.0 if m.motivo == "derrota" else min(b[4] for b in bot) / vmax
    m.vida_fim = 0.0 if m.motivo == "derrota" else bot[-1][4] / vmax
    m.mob_restou = 0.0 if m.vitoria else max(0.0, sum(x["linhas"][-1][4] for x in donos) / max(1.0, m.vida_mob))
    # começo da briga: o mob mirou no bot, ou levou o primeiro dano
    ini = min([k0 + i for i, ln in enumerate(L) if ln[5] & 1][:1]
              + [e["t"] for e in ev if e["tipo"] in ("dano_mob", "dano_bot")][:1] + [n - 1])
    m.segundos = max(1, n - ini) / 20.0

    # dano por fonte
    porc: Counter = Counter()
    for e in ev:
        if e["tipo"] == "dano_mob" and e.get("do_bot"):
            c = e.get("causa", "?")
            porc[APELIDO.get(c, c)] += e["valor"]
    total = sum(porc.values())
    m.dps = total / m.segundos
    if total > 0:
        m.fontes = {k: round(v / total, 3) for k, v in porc.most_common()}
        # o golpe básico é uma fonte só (sequência, pesado e o sangramento da arma)
        junto: Counter = Counter()
        for k, v in porc.items():
            junto["golpe" if k in BASICO else k] += v
        m.fonte_top, top = junto.most_common(1)[0]
        m.fatia_top = top / total
        m.fontes_efetivas = _efetivos(junto)
        m.basico = round(junto["golpe"] / total, 3)
    combos = {e["t"] for e in ev if e["tipo"] == "dano_mob" and e.get("arremate")} | {
        e["t"] for e in ev if e["tipo"] == "reacao"}
    if total > 0:
        extra = sum(e["valor"] * (1 - 1 / _arremate(e.get("causa", ""))) for e in ev
                    if e["tipo"] == "dano_mob" and e.get("arremate") and e.get("do_bot"))
        m.premio = round((extra + sum(porc[c] for c in REACOES)) / total, 3)
    m.arremates_min = round(len(combos) / max(0.05, m.segundos / 60), 2)

    # ações do jogador, em ordem: cada skill solta, e cada rajada do golpe básico como uma ação
    acoes = [(e["t"], e["skill"]) for e in ev if e["tipo"] == "usou"]
    antes = -100
    for t, b in enumerate(bot):
        if int(b[7]) & GOLPE:
            if t - antes > 12:
                acoes.append((t, "golpe"))
            antes = t
    acoes.sort()
    m.usos = dict(Counter(a for _, a in acoes).most_common())
    m.acoes_efetivas = _efetivos(Counter(a for _, a in acoes))
    corr = maior = 0
    ant = None
    for _, a in acoes:
        corr = corr + 1 if a == ant else 1
        ant = a
        if a != "golpe":
            maior = max(maior, corr)
    m.sequencia = maior
    skills = [(t, a) for t, a in acoes if a != "golpe"]
    if skills:
        m.skill_s = round(m.segundos / len(skills), 2)
    if len(skills) > 1:
        m.trocas = round(sum(a != b for (_, a), (_, b) in zip(skills, skills[1:])) / (len(skills) - 1), 3)
    m.so_clique_s = _so_clique(bot, ini, [t for t, _ in skills])

    # recursos
    kit = h.get("kit") or []
    m.pocoes = sum(1 for e in ev if e["tipo"] == "bebeu" and e.get("deu"))
    barata = min([k["mana"] for k in kit if k.get("mana", 0) > 0 and k.get("dano", 0) > 0], default=None)
    if barata is not None:
        m.mana_min = min(b[5] for b in bot) / mmax
        m.sem_mana = sum(1 for b in bot if b[5] < barata) / n
    m.stamina_min = min(b[6] for b in bot) / smax
    m.sem_stamina = sum(1 for b in bot if b[6] < 30) / n
    m.curva = [(round(bot[t][4] / vmax, 3), round(sum(_vida_mob(x["linhas"], x["k0"], t) for x in donos) / max(1.0, m.vida_mob), 3))
               for t in range(ini, n, 20)]

    # por tick: o que cada um faz
    usou = [e["t"] for e in ev if e["tipo"] == "usou"]
    da_skill = set()
    for t in usou:
        da_skill.update(range(t, t + DEPOIS_DA_SKILL))
    P = J.pressao(d, vmax)
    fases = _fase_de(L, k0, d["estados"], n)
    dist = [_dist(bot[t], L, k0, t) for t in range(n)]
    vao = _em_vao(L, k0, dist, n)
    ctx = (d, bot, L, k0, da_skill, P, dist, vao, ev, vmax, pi)
    ticks = [t for t in range(ini, n) if fases[t] > 0]
    m.todo = _trecho("luta", ticks, *ctx)
    if max(fases) > 1:
        for f in range(1, max(fases) + 1):
            ts = [t for t in range(ini, n) if fases[t] == f]
            if len(ts) >= 60:
                m.fases.append(_trecho(f"fase {f}", ts, *ctx))
    return m


@lru_cache(maxsize=None)
def _arremate(skill: str) -> float:
    """Por quanto a skill multiplica num alvo aberto ("combo": {"finisher"} em qualquer lugar do evento dela)."""
    arq = CA.DADOS / "skill" / f"{skill}.json"
    if not arq.exists():
        return 1.0

    def procura(no) -> float:
        if isinstance(no, dict):
            aqui = float((no.get("combo") or {}).get("finisher", 1)) if isinstance(no.get("combo"), dict) else 1.0
            return max([aqui, *map(procura, no.values())])
        return max(map(procura, no), default=1.0) if isinstance(no, list) else 1.0
    return procura(json.loads(arq.read_text(encoding="utf-8")))


def _so_clique(bot, ini, skills) -> float:
    """O maior trecho entre duas skills em que o jogador bateu com o golpe básico: do primeiro ao último clique dele."""
    maior, borda = 0, [ini, *skills, len(bot)]
    for a, b in zip(borda, borda[1:]):
        ts = [t for t in range(a, b) if int(bot[t][7]) & GOLPE]
        if ts:
            maior = max(maior, ts[-1] - ts[0])
    return maior / 20.0


def _vida_mob(L, k0, t):
    i = min(max(0, t - k0), len(L) - 1)
    return L[i][4]


def _dist(b, L, k0, t):
    i = min(max(0, t - k0), len(L) - 1)
    return math.hypot(L[i][0] - b[0], L[i][2] - b[2])


def _em_vao(L, k0, dist, n) -> list[bool]:
    """Perseguindo sem encurtar: em 2 s querendo andar e sem golpe, longe, a distância não caiu."""
    out = [False] * n
    corrida = 0
    for t in range(n):
        i = t - k0
        ln = L[i] if 0 <= i < len(L) else None
        anda = ln is not None and ln[5] & 1 and not ln[5] & 8 and ln[5] & 6
        corrida = corrida + 1 if anda and dist[t] > VAO_DIST else 0
        if corrida >= VAO_JANELA and dist[t] > dist[t - VAO_JANELA + 1] - VAO_GANHO:
            for x in range(t - VAO_JANELA + 1, t + 1):
                out[x] = True
    return out


def _trecho(nome, ticks, d, bot, L, k0, da_skill, P, dist, vao, ev, vmax, pi) -> Trecho:
    s = len(ticks) / 20.0
    tr = Trecho(nome, round(s, 2))
    if not ticks:
        return tr
    dentro = set(ticks)
    jog, mob, rit = Counter(), Counter(), []
    golpe_ate = -1
    for t in ticks:
        b = bot[t]
        fl = int(b[7])
        if fl & GOLPE:
            golpe_ate = t + DEPOIS_DO_GOLPE
        intent = (d["intencao"][t].split(":") + [""])[1] if t < len(d["intencao"]) else ""
        if fl & ATORDOADO:
            jog["preso"] += 1
        elif fl & (ESQUIVA | BLOQUEIO | BEBENDO) or intent in ("sai", "esquiva", "foge"):
            jog["defesa"] += 1
        elif fl & (CONJURA | GOLPE | PRESO_SKILL) or t in da_skill or t <= golpe_ate:
            jog["ataque"] += 1
        elif int(b[9]) & ANDAR:
            jog["desloca"] += 1
        else:
            jog["parado"] += 1
        i = t - k0
        ln = L[i] if 0 <= i < len(L) else None
        if ln is None or ln[5] & 64:
            mob["parado"] += 1
        elif ln[5] & 8:
            mob["golpe"] += 1
        elif _andou(L, i):
            mob["persegue"] += 1
        else:
            mob["parado"] += 1
        if vao[t]:
            mob["vao"] += 1
        p, o = P[t] >= J.LIM_PRESSAO, b[8] >= J.LIM_OPORTUNIDADE
        rit.append("troca" if p and o else "perigo" if p else "janela" if o else "ar_morto")
    N = len(ticks)
    tr.ataque, tr.defesa, tr.desloca, tr.parado, tr.preso = (round(jog[k] / N, 3) for k in (
        "ataque", "defesa", "desloca", "parado", "preso"))
    tr.mob_golpe, tr.mob_persegue, tr.mob_vao, tr.mob_parado = (round(mob[k] / N, 3) for k in (
        "golpe", "persegue", "vao", "parado"))
    c = Counter(rit)
    tr.estados = {k: round(c[k] / N, 3) for k in J.ESTADOS}
    corr = maior = 0
    for x in rit:
        corr = corr + 1 if x == "ar_morto" else 0
        maior = max(maior, corr)
    tr.ar_morto_max = maior / 20.0
    tr.alternancias_min = round(sum(1 for a, b in zip(rit, rit[1:]) if (a in ("perigo", "troca")) != (
        b in ("perigo", "troca"))) / max(0.05, s / 60), 1)

    # ameaças: golpes do mob (de qualquer mob do lado dele) que pegariam o bot, e o que ele fez
    evs = [e for e in ev if e.get("t", -1) in dentro]
    impacto_t = {e["t"] for e in evs if e["tipo"] == "impacto" and e.get("no_bot")}
    ameacas = acertos = 0
    for g in [g for i in range(len(d["mobs"])) for g in M._golpes(evs, i)]:
        imps = g["impactos"]
        if any(_ameaca(i) for i in imps):
            ameacas += 1
            acertos += any(i["desfecho"] == "acertou" for i in imps)
    # a flecha já contou como ameaça quando saiu; aqui ela só conta como acerto
    soltos = [e for e in evs if e["tipo"] == "dano_bot" and "de_mob" in e and not ({e["t"], e["t"] - 1} & impacto_t)]
    ameacas += sum(1 for e in soltos if e.get("fonte") != "arrow")
    acertos += len(soltos)
    tr.ameacas_min = round(ameacas / max(0.05, s / 60), 1)
    tr.acertos_min = round(acertos / max(0.05, s / 60), 1)
    resp = Counter(e["acao"] for e in evs if e["tipo"] == "resposta")
    tr.respostas = dict(resp)
    # "longe" e "nada" não pediam resposta; "muda_lado" é ler o raio que corre na frente, não só andar
    lidas = sum(v for k, v in resp.items() if k not in ("ignora", "longe", "nada"))
    if lidas >= 4:
        tr.so_andando = round(resp["sair"] / lidas, 3)

    seq = [(e["t"], e["golpe"]) for e in evs if e["tipo"] == "golpe"]
    cg = Counter(g for _, g in seq)
    tr.golpes = dict(cg.most_common())
    if cg:
        tr.golpe_top = round(cg.most_common(1)[0][1] / sum(cg.values()), 3)
        tr.golpes_efetivos = round(_efetivos(cg), 2)
        tr.novidade_s = round(s / len(cg), 1)
        vistos, ultimo = set(), ticks[0]
        for t, g in seq:
            if g not in vistos:
                vistos.add(g)
                ultimo = t
        tr.cauda = round(sum(1 for t in ticks if t > ultimo) / N, 3)
    else:
        tr.novidade_s = round(s, 1)
        tr.cauda = 1.0
    tr.dano_levado = round(sum(e["valor"] for e in evs if e["tipo"] == "dano_bot") / vmax, 3)
    tr.dano_causado = round(sum(e["valor"] for e in evs if e["tipo"] == "dano_mob" and e.get("do_bot")), 1)
    return tr


def _ameaca(i: dict) -> bool:
    """Este impacto pedia resposta? O contrafactual da luta (5.6) quando existe; a linha, a onda e a fenda do chefe não o
    trazem: contam se passaram a menos de PERTO_DA_LINHA do jogador."""
    if i["desfecho"] == "acertou" or i.get("ameaca"):
        return True
    return "ameaca" not in i and i["desfecho"] in ("linha", "bloqueado", "zona_segura", "altura") \
        and i.get("falta", 0.0) <= J.PERTO_DA_LINHA


def _andou(L, i) -> bool:
    if i < 1:
        return False
    return math.hypot(L[i][0] - L[i - 1][0], L[i][2] - L[i - 1][2]) > 0.03


# --- o lote ----------------------------------------------------------------------------------------------------------

def _uma(a: str) -> Medida | None:
    try:
        return analisar(Path(a))
    except Exception as e:                      # noqa: BLE001 — uma luta quebrada não derruba o lote
        nome = Path(a).name.replace(".json.gz", "")
        return Medida(nome, nome.split(".")[0], "?", "?", "", "?", 0, 0, "erro", f"erro ao ler: {e!r}")


def lote(nome: str, usar_cache: bool = True) -> list[Medida]:
    from ..lote import LUTAS
    pasta = LUTAS / nome
    arqs = sorted(pasta.glob("*.json.gz"))
    cache = pasta / "medidas.json"
    if usar_cache and cache.exists() and arqs and cache.stat().st_mtime > max(
            max(a.stat().st_mtime for a in arqs), Path(__file__).stat().st_mtime):
        ms = [_ler(x) for x in json.loads(cache.read_text(encoding="utf-8"))]
    else:
        with ProcessPoolExecutor() as ex:
            ms = [m for m in ex.map(_uma, [str(a) for a in arqs], chunksize=8) if m]
        cache.write_text(json.dumps([asdict(m) for m in ms], ensure_ascii=False), encoding="utf-8")
    tensao(ms)
    return ms


def _ler(x: dict) -> Medida:
    todo, fases = x.pop("todo"), x.pop("fases")
    m = Medida(**x)
    m.todo = Trecho(**todo) if todo else None
    m.fases = [Trecho(**f) for f in fases]
    return m


def tensao(ms: list[Medida]) -> None:
    """A chance de vitória ao longo da luta (docs/BALANCO_COMBATE.md 4): por mob, uma logística de vitória pela vida
    que sobra em cada lado, ajustada com todas as lutas do lote. `decidida` = fração da luta depois que a chance passou
    de 95% (ou caiu de 5%) e não voltou; `suspense` = média do |ΔP| por segundo. Mob que nunca (ou sempre) perde: a
    luta esteve decidida desde o começo, e isso é o que a medida diz."""
    import numpy as np
    por = defaultdict(list)
    for m in ms:
        if not m.invalida and m.persona != "inerte" and m.curva and m.motivo in ("vitoria", "derrota"):
            por[m.mob].append(m)
    for grupo in por.values():
        ganhou = [m.vitoria for m in grupo]
        if all(ganhou) or not any(ganhou):
            for m in grupo:
                m.decidida, m.suspense = 1.0, 0.0
            continue
        X, y, w = [], [], []
        for m in grupo:
            for a, b in m.curva:
                X.append((1, a, b, a * b))
                y.append(1.0 if m.vitoria else 0.0)
                w.append(1.0 / len(m.curva))        # cada luta pesa igual
        X, y, w = np.array(X), np.array(y), np.array(w)
        beta = np.zeros(4)
        for _ in range(40):                         # Newton com regularização leve
            p = 1 / (1 + np.exp(-np.clip(X @ beta, -30, 30)))
            g = X.T @ (w * (y - p)) - 0.05 * beta
            H = (X * (w * p * (1 - p))[:, None]).T @ X + 0.05 * np.eye(4)
            passo = np.linalg.solve(H, g)
            beta += passo
            if np.abs(passo).max() < 1e-6:
                break
        for m in grupo:
            Z = np.array([(1, a, b, a * b) for a, b in m.curva])
            p = 1 / (1 + np.exp(-np.clip(Z @ beta, -30, 30)))
            fora = [i for i, v in enumerate(p) if 0.05 <= v <= 0.95]
            m.decidida = round(1 - (fora[-1] + 1) / len(p), 3) if fora else 1.0
            m.suspense = round(float(np.abs(np.diff(p)).mean()), 4) if len(p) > 1 else 0.0


def mediana(xs, padrao=float("nan")):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else padrao


def media(xs, padrao=float("nan")):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else padrao
