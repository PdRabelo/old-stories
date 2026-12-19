"""As métricas do mob na arena (docs/LAB_COMBATE.md 7.2, a parte que não depende do cérebro) e os defeitos.

Lê cada luta gravada pelo servidor (out/lab/lutas/<lote>/<id>.json.gz) e tira:
- desfecho, duração, dano levado e causado;
- agência: aggro, primeira ameaça, ameaças por minuto, ameaça mínima (tempo para matar o bot inerte);
- o maior trecho sem ameaça depois do aggro (a parte do "ar morto" que é do mob; a oportunidade do jogador é F4);
- golpes: quantas vezes saiu cada um, desfecho de cada impacto, empurrão médio, kit usado, repetição, entropia;
- navegação (bugs): travado, oscilação, alvo perdido, queda, volta para casa sob ataque, impasse;
- justiça: golpe que erra o bot parado no alcance, impacto comido pela invulnerabilidade do motor, dano de golpe
  rápido (preparo abaixo do mínimo do patamar).

Cada defeito sai com a luta, a semente e o tick, e o comando para rever no jogo.
"""
from __future__ import annotations

import gzip
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import contrato as K
from . import quadros as Q

TRAVADO_JANELA = 40          # ticks (7.2: querendo andar e andando menos de 0,05 em 40 ticks)
TRAVADO_DESLOC = 0.05
OSCILA_JANELA = 30
OSCILA_PASSO = 5
OSCILA_PERNA = 0.25
OSCILA_INVERSOES = 3
ALVO_PERDIDO_S = 3.0
IMPASSE_S = 10.0
VOLTA_SOB_ATAQUE_S = 5.0
EMPURRADO_TICKS = 15         # ticks depois de levar golpe em que o movimento do mob não é da IA

ERRO_PARADO = {"alcance", "arco", "visao", "altura", "linha"}


@dataclass
class Defeito:
    tipo: str
    mob: str
    luta: str
    semente: int
    tick: int
    texto: str
    arena: str = ""
    bot: str = ""

    def json(self) -> dict:
        return self.__dict__


@dataclass
class Resultado:
    id: str
    mob: str
    arena: str
    bot: str
    semente: int
    motivo: str
    invalida: str | None
    ticks: int
    dano_levado: float = 0.0
    dano_causado: float = 0.0
    vida_perdida: float = 0.0
    aggro: int | None = None
    primeira_ameaca: int | None = None
    ameacas: int = 0
    ameacas_min: float = 0.0
    maior_sem_ameaca_s: float = 0.0
    golpes: Counter = field(default_factory=Counter)
    impactos: dict = field(default_factory=dict)
    empurroes: dict = field(default_factory=dict)
    sequencia_max: int = 0
    entropia_pares: float = 0.0
    kit: list = field(default_factory=list)
    kit_usado: float = 0.0
    defeitos: list = field(default_factory=list)
    comido_invulneravel: int = 0
    dano_rapido_max: float = 0.0


def ler(arq: Path) -> dict:
    with gzip.open(arq, "rt", encoding="utf-8") as f:
        return json.load(f)


def _entropia(cont: Counter) -> float:
    n = sum(cont.values())
    if n == 0:
        return 0.0
    return -sum(c / n * math.log2(c / n) for c in cont.values() if c)


def _fichas(_cache: dict = {}) -> dict:
    return _cache


def ficha(mob: str) -> Q.Ficha:
    c = _fichas()
    if mob not in c:
        c[mob] = Q.ficha(mob)
    return c[mob]


def analisar(d: dict) -> Resultado:
    h = d["cabecalho"]
    mob = h["mob"].split(":")[-1]
    fim = d["fim"]
    r = Resultado(id=h["id"], mob=mob, arena=h["arena"], bot=h["bot"], semente=h["semente"], motivo=fim["motivo"],
                  invalida=fim.get("invalida"), ticks=fim["ticks"])
    bot = d["bot"]
    mobs = d["mobs"]
    estados = d["estados"]
    ev = d["eventos"]
    vida_max = h.get("bot_vida_max", 20.0)

    def defeito(tipo: str, tick: int, texto: str):
        r.defeitos.append(Defeito(tipo, mob, r.id, r.semente, tick, texto, r.arena, r.bot))

    # dano
    for e in ev:
        if e["tipo"] == "dano_bot":
            r.dano_levado += e["valor"]
        elif e["tipo"] == "dano_mob" and e.get("do_bot"):
            r.dano_causado += e["valor"]
    if bot:
        r.vida_perdida = max(0.0, (vida_max - min(b[4] for b in bot)) / vida_max)
    if r.invalida:
        defeito("luta_invalida", r.ticks, r.invalida)
        return r

    principal = next((i for i, m in enumerate(mobs) if m["principal"]), None)
    if principal is None:
        return r
    pm = mobs[principal]
    linhas = pm["linhas"]
    k0 = pm["k0"]

    def mob_em(k: int):
        i = k - k0
        return linhas[i] if 0 <= i < len(linhas) else None

    # aggro: o primeiro tick com o bot de alvo
    for i, ln in enumerate(linhas):
        if ln[5] & 1:
            r.aggro = k0 + i
            break

    # ameaças: impactos da forja no bot que acertariam a projeção, mais o dano de mob que não veio de um impacto da
    # forja (golpe do motor, flecha, raio, perigo): esse não tem geometria para projetar e conta como ameaça
    # A unidade é o golpe (a armação inteira), não cada impacto: uma investida testa o mesmo impacto a cada tick até
    # encostar ("once"), e isso é uma ameaça só.
    impacto_t = {e["t"] for e in ev if e["tipo"] == "impacto" and e.get("no_bot")}
    golpes_ev = _golpes(ev, principal)
    ameacas = sorted([g["t_ameaca"] for g in golpes_ev if g["t_ameaca"] is not None]
                     + [e["t"] for e in ev if e["tipo"] == "dano_bot" and "de_mob" in e
                        and not ({e["t"], e["t"] - 1} & impacto_t)])
    r.ameacas = len(ameacas)
    if r.aggro is not None:
        dur = max(1, r.ticks - r.aggro)
        r.ameacas_min = r.ameacas / (dur / 1200.0)
        if ameacas:
            r.primeira_ameaca = ameacas[0] - r.aggro
        marcos = [r.aggro] + ameacas + [r.ticks]
        r.maior_sem_ameaca_s = max(b - a for a, b in zip(marcos, marcos[1:])) / 20.0

    # golpes e impactos (só do principal)
    seq = [e["golpe"] for e in ev if e["tipo"] == "golpe" and e.get("mob") == principal]
    r.golpes = Counter(seq)
    corrida = 1
    for a, b in zip(seq, seq[1:]):
        corrida = corrida + 1 if a == b else 1
        r.sequencia_max = max(r.sequencia_max, corrida)
    if seq:
        r.sequencia_max = max(r.sequencia_max, 1)
    r.entropia_pares = _entropia(Counter(zip(seq, seq[1:])))
    imp = defaultdict(Counter)
    emp = defaultdict(list)
    for e in ev:
        if e["tipo"] != "impacto" or not e.get("no_bot"):
            continue
        imp[e["golpe"]][e["desfecho"]] += 1
        if "empurrao" in e:
            v = e["empurrao"]
            emp[e["golpe"]].append(math.hypot(v[0], v[2]))
    r.impactos = {k: dict(v) for k, v in imp.items()}
    r.empurroes = {k: sum(v) / len(v) for k, v in emp.items()}

    # kit: golpes da fase 1 (todas as fases se ele trocou de fase), sem as respostas da guarda
    f = ficha(mob)
    trocou = any("troca de fase" in estados[ln[6]] for ln in linhas if ln[6] < len(estados))
    r.kit = sorted({g.nome for g in f.golpes if g.origem == "ataque" and not g.so_reacao
                    and (trocou or 1 in g.fases)})
    if r.kit:
        r.kit_usado = len(set(seq) & set(r.kit)) / len(r.kit)

    # justiça
    contrato = K.carregar(mob)
    preparo_min = contrato.n("preparo_minimo_ticks") or 8
    preparo = {}
    for g in f.golpes:
        if g.impactos:
            preparo[g.nome] = g.impactos[0].tick
    danos_por_tick = defaultdict(float)
    for e in ev:
        if e["tipo"] == "dano_bot":
            danos_por_tick[e["t"]] += e["valor"]
    # o golpe que sai contra o bot parado e nenhum impacto dele acerta (um defeito por golpe, com a menor falta)
    if r.bot == "inerte":
        for g in golpes_ev:
            imps = g["impactos"]
            if not imps or any(i["desfecho"] == "acertou" for i in imps):
                continue
            erros = [i for i in imps if i["desfecho"] in ERRO_PARADO]
            if not erros or any(i["desfecho"] == "bloqueado" for i in imps):
                continue
            melhor = min(erros, key=lambda i: i.get("falta", 0.0))
            falta = f", faltou {melhor['falta']:.2f}" if "falta" in melhor else ""
            n = f" em {len(imps)} tentativas" if len(imps) > 1 else ""
            if _parado(bot, g["t"]) and _parado(bot, imps[-1]["t"]):
                defeito("erra_parado", imps[-1]["t"], f"{g['golpe']} saiu contra o bot parado e errou "
                        f"({melhor['desfecho']}{falta}{n})")
            else:
                # o bot ainda voava do golpe anterior quando este saiu ou chegou: a emenda não fecha
                defeito("emenda_voando", imps[-1]["t"], f"{g['golpe']} saiu com o bot voando do golpe anterior e "
                        f"errou ({melhor['desfecho']}{falta})")
    for e in ev:
        if e["tipo"] != "impacto" or not e.get("no_bot"):
            continue
        anim = e["golpe"].split("#")[0].split("/")[0].split(":")[-1]
        if r.bot == "inerte" and e["desfecho"] == "bloqueado" and not e.get("esquivando"):
            r.comido_invulneravel += 1
        if e["desfecho"] == "acertou" and anim in preparo and preparo[anim] < preparo_min:
            frac = danos_por_tick.get(e["t"], 0.0) / vida_max
            r.dano_rapido_max = max(r.dano_rapido_max, frac)

    # navegação do principal
    _navegacao(r, linhas, k0, bot, ev, principal, defeito, float(f.dados.get("follow_range", 16.0)))
    return r


def _navegacao(r: Resultado, linhas: list, k0: int, bot: list, ev: list, principal: int, defeito,
               alcance: float = 16.0) -> None:
    n = len(linhas)
    # ticks logo depois de o mob levar golpe: o empurrão (e o pulo do empurrão) mexe nele sem a IA querer
    empurrado = set()
    for e in ev:
        if e["tipo"] == "dano_mob" and e.get("mob") == principal:
            empurrado.update(range(e["t"] - k0, e["t"] - k0 + EMPURRADO_TICKS))
    # travado: querendo andar (caminho ou vontade de andar), sem golpe, longe do bot, e quase parado por 40 ticks
    i = 0
    while i + TRAVADO_JANELA < n:
        janela = linhas[i:i + TRAVADO_JANELA + 1]
        quer = all((ln[5] & 6) and not (ln[5] & 8) and not (ln[5] & 64) for ln in janela)             and not any(i + j in empurrado for j in range(len(janela)))
        if quer:
            a, b = janela[0], janela[-1]
            desl = math.dist(a[:3], b[:3])
            kb = k0 + i
            pb = bot[kb] if kb < len(bot) else None
            longe = pb is None or math.dist(pb[:3], a[:3]) > 2.5
            if desl < TRAVADO_DESLOC and longe:
                defeito("travado", kb, f"querendo andar e parado ({desl:.3f} bloco em {TRAVADO_JANELA} ticks), "
                        f"a {math.dist(pb[:3], a[:3]) if pb else 0:.1f} do bot")
                i += TRAVADO_JANELA * 3
                continue
        i += 10
    # oscilação: 3+ inversões de direção em 30 ticks, em pernadas de 5 ticks de pelo menos 0,25 bloco cada, sem
    # golpe e sem empurrão (o tremido de poucos centésimos, na água ou encostado, não conta)
    P = OSCILA_PASSO
    pernas = []
    for j in range(P, n, P):
        a_, b_ = linhas[j - P], linhas[j]
        livre = not any((linhas[q][5] & 8) or q in empurrado for q in range(j - P, j + 1))
        v = (b_[0] - a_[0], b_[2] - a_[2])
        pernas.append((j, v if livre and math.hypot(*v) >= OSCILA_PERNA else None))
    inversoes = [j for (j, a), (_, b) in zip(pernas, pernas[1:])
                 if a is not None and b is not None and a[0] * b[0] + a[1] * b[1] < 0]
    j = 0
    while j < len(inversoes):
        k = j
        while k + 1 < len(inversoes) and inversoes[k + 1] - inversoes[j] <= OSCILA_JANELA:
            k += 1
        if k - j + 1 >= OSCILA_INVERSOES:
            defeito("oscila", k0 + inversoes[j], f"{k - j + 1} inversões de direção em "
                    f"{inversoes[k] - inversoes[j] + P} ticks (pernadas de {OSCILA_PERNA:g}+ bloco)")
            j = k + 1
        else:
            j += 1
    # alvo perdido depois do aggro, com o bot vivo. Desistir de propósito (a guia do poleiro, o temperamento) não é
    # defeito: vira "desistiu" na contagem; só o sumiço sem desistência conta.
    desistiu = sorted(e["t"] for e in ev if e["tipo"] == "nota" and e.get("mob") == principal
                      and e["texto"] in ("desistiu", "voltou ao começo"))
    sem = 0
    aggro = False

    def perdeu(inicio: int, dur: int, ate_o_fim: bool):
        if any(inicio - 2 <= t <= inicio + dur for t in desistiu):
            return
        # longe demais é o motor largando o alvo de propósito (follow_range): só conta com o bot ao alcance
        dists = []
        for k in range(inicio, inicio + dur, 5):
            i = k - k0
            if 0 <= i < len(linhas) and k < len(bot):
                dists.append(math.dist(linhas[i][:3], bot[k][:3]))
        if not dists or sorted(dists)[len(dists) // 2] > alcance:
            return
        defeito("alvo_perdido", inicio, (f"perdeu o bot de alvo e não achou mais ({dur / 20:.1f} s até o fim)"
                                         if ate_o_fim else f"ficou {dur / 20:.1f} s sem o bot de alvo"))

    for j, ln in enumerate(linhas):
        if ln[5] & 1:
            aggro = True
            if sem >= ALVO_PERDIDO_S * 20:
                perdeu(k0 + j - sem, sem, False)
            sem = 0
        elif aggro and not (ln[5] & 64):
            sem += 1
    if aggro and sem >= ALVO_PERDIDO_S * 20:
        perdeu(k0 + len(linhas) - sem, sem, True)
    # quedas e volta para casa
    ultimo_dano_do_bot = -10 ** 9
    for e in ev:
        if e["tipo"] == "dano_mob" and e.get("do_bot") and e.get("mob") == principal:
            ultimo_dano_do_bot = e["t"]
        if e["tipo"] == "dano_mob" and e.get("mob") == principal and e.get("fonte") == "fall":
            defeito("queda_mob", e["t"], f"o mob caiu e levou {e['valor']:.1f} de dano")
        if e["tipo"] == "dano_bot" and e.get("fonte") == "fall":
            defeito("queda_bot", e["t"], f"o bot caiu e levou {e['valor']:.1f} de dano (empurrado?)")
        if e["tipo"] == "nota" and e.get("mob") == principal and e["texto"] in ("desistiu", "voltou ao começo"):
            if e["t"] - ultimo_dano_do_bot <= VOLTA_SOB_ATAQUE_S * 20:
                defeito("volta_sob_ataque", e["t"], f"{e['texto']} {(e['t'] - ultimo_dano_do_bot) / 20:.1f} s "
                        "depois de levar dano do bot (reset explorável)")
    # impasse: o bot acerta o mob e o mob não ameaça por mais de 10 s
    ameacas = sorted([g["t_ameaca"] for g in _golpes(ev, principal) if g["t_ameaca"] is not None]
                     + [e["t"] for e in ev if e["tipo"] == "dano_bot" and "de_mob" in e])
    acertos = sorted(e["t"] for e in ev if e["tipo"] == "dano_mob" and e.get("do_bot"))
    if acertos:
        marcos = sorted(set(ameacas))
        inicio = acertos[0]
        for t in acertos:
            proxima = next((a for a in marcos if a >= inicio), None)
            if (proxima is None and t - inicio >= IMPASSE_S * 20) or (proxima is not None and proxima - inicio
                                                                     >= IMPASSE_S * 20 and t < proxima):
                fim = proxima if proxima is not None else t
                defeito("impasse", inicio, f"o bot acertou o mob por {(fim - inicio) / 20:.1f} s sem ameaça de "
                        "volta")
                break
            if proxima is not None and t >= proxima:
                inicio = t


def _golpes(ev: list, mob: int) -> list[dict]:
    """Os golpes do mob, cada um com os impactos dele no bot (o impacto vai para o golpe aberto de mesmo nome)."""
    out: list[dict] = []
    aberto: dict[str, dict] = {}
    for e in ev:
        if e.get("mob") != mob:
            continue
        if e["tipo"] == "golpe":
            g = {"golpe": e["golpe"], "t": e["t"], "impactos": [], "t_ameaca": None}
            aberto[e["golpe"]] = g
            out.append(g)
        elif e["tipo"] == "impacto" and e.get("no_bot"):
            nome = e["golpe"].split("#")[0].split("/")[0]
            g = aberto.get(nome)
            if g is None:
                g = {"golpe": nome, "t": e["t"], "impactos": [], "t_ameaca": None}
                aberto[nome] = g
                out.append(g)
            g["impactos"].append(e)
            if e.get("ameaca") and g["t_ameaca"] is None:
                g["t_ameaca"] = e["t"]
    return out


def _parado(bot: list, k: int, janela: int = 3) -> bool:
    """O corpo do bot está parado em k (andou menos de 0,02 bloco por tick nos últimos ticks)?"""
    if k <= 0 or k >= len(bot):
        return True
    a = bot[max(0, k - janela)]
    b = bot[k]
    return math.hypot(b[0] - a[0], b[2] - a[2]) < 0.02 * janela and abs(b[1] - a[1]) < 0.05


def analisar_lote(nome: str, pasta: Path) -> list[Resultado]:
    arqs = sorted((pasta / nome).glob("*.json.gz"))
    out = []
    for a in arqs:
        try:
            out.append(analisar(ler(a)))
        except Exception as e:      # uma luta quebrada não derruba o relatório; vira defeito do laboratório
            out.append(Resultado(id=a.name.replace(".json.gz", ""), mob="?", arena="?", bot="?", semente=0,
                                 motivo="erro", invalida=f"erro ao ler: {e!r}", ticks=0))
    return out
