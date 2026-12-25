"""As métricas do jogador (F4; docs/LAB_COMBATE.md 7.1 e 7.2, a parte que depende do cérebro) e os testes do cérebro.

Por luta:
- desfecho: vitória, derrota ou tempo; vida no fim; o "placar" (vitória + a vida que não levou de dano, de 0 a 2)
  que ordena os níveis;
- ritmo (7.1): pressão e oportunidade a cada tick, os quatro estados, as trocas por minuto e o maior ar morto;
- o cérebro: reações (do estímulo à ação), giro máximo da câmera, ações por minuto, esquivas e o desfecho de cada uma;
- inescapáveis: golpes que acertam o oráculo (quem sabe tudo, sem atraso e sem erro).

Os limiares dos estados (7.1) ficam aqui e no relatório:
- pressão alta: os impactos que ameaçam o bot nos próximos 20 ticks somam pelo menos LIM_PRESSAO da vida dele;
- oportunidade alta: o kit pode causar algum dano nos próximos 20 ticks (pelo menos LIM_OPORTUNIDADE da vida do mob).
"""
from __future__ import annotations

import math
import random
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import metricas as M

JANELA = 20
LIM_PRESSAO = 0.02
LIM_OPORTUNIDADE = 0.001
PERTO_DA_LINHA = 2.5            # blocos: o corte em linha que passa a menos disto obrigou a sair
PESO_DA_LINHA = 0.05            # vida: quanto pesa a linha que não diz o dano dela
ESTADOS = ("perigo", "janela", "troca", "ar_morto")
JANELA_ESQUIVA = 5              # ticks de mundo que a esquiva protege de fato (invulnerable_ticks 6 menos 1)
APM_MAX = 400.0                 # plausibilidade: ações por minuto acima disso não são de gente
TECLAS = (1, 2, 4, 8, 16, 32)   # frente, trás, esquerda, direita, pulo, correr (bits da coluna de teclas)


@dataclass
class Jogo:
    id: str
    mob: str
    arena: str
    bot: str
    nivel: str
    estilo: str
    ponto: str
    semente: int
    motivo: str
    invalida: str | None
    ticks: int
    params: dict = field(default_factory=dict)
    vitoria: bool = False
    derrota: bool = False
    vida_final: float = 1.0
    vida_perdida: float = 0.0
    dano_levado: float = 0.0        # fração da vida máxima
    ttk_s: float | None = None
    placar: float = 0.0
    estados: dict = field(default_factory=dict)
    duracao_estado: dict = field(default_factory=dict)
    trocas_min: float = 0.0
    ar_morto_max_s: float = 0.0
    reacoes: list = field(default_factory=list)          # (rt em ticks, n)
    acoes: Counter = field(default_factory=Counter)
    apm: float = 0.0
    giro_max: float = 0.0
    esquivas: list = field(default_factory=list)         # (tick, golpe, deu certo)
    golpes_oraculo: dict = field(default_factory=dict)   # golpe -> [instâncias com ameaça, instâncias que acertaram]
    classe: str = ""
    presos: int = 0                 # vezes que o bot ficou preso (querendo andar, parado 30 ticks)
    skills: Counter = field(default_factory=Counter)     # slot -> vezes que a skill saiu
    sem_mana: float = 0.0           # fração da luta com mana abaixo do custo do projétil de encher

    @property
    def grupo(self) -> tuple:
        return (self.mob, self.arena, self.estilo, self.ponto)


def _rotulo(h: dict) -> tuple[str, str, str]:
    c = h.get("cerebro")
    if not c:
        return h["bot"], "-", "-"
    return c.get("nivel", "?"), c.get("estilo", "?"), str(c.get("ponto", "meio"))


def analisar(d: dict) -> Jogo:
    h = d["cabecalho"]
    fim = d["fim"]
    nivel, estilo, ponto = _rotulo(h)
    j = Jogo(id=h["id"], mob=h["mob"].split(":")[-1], arena=h["arena"], bot=h["bot"], nivel=nivel, estilo=estilo,
             ponto=ponto, semente=h["semente"], motivo=fim["motivo"], invalida=fim.get("invalida"),
             ticks=fim["ticks"], params=h.get("cerebro") or {}, classe=h.get("classe", "").split(":")[-1])
    if j.invalida:
        return j
    bot = d["bot"]
    ev = d["eventos"]
    vida_max = h.get("bot_vida_max", 20.0)
    j.vitoria = j.motivo == "vitoria"
    j.derrota = j.motivo == "derrota"
    j.vida_final = 0.0 if j.derrota else (bot[-1][4] / vida_max if bot else 1.0)
    j.vida_perdida = max(0.0, (vida_max - min(b[4] for b in bot)) / vida_max) if bot else 0.0
    j.dano_levado = sum(e["valor"] for e in ev if e["tipo"] == "dano_bot") / vida_max
    # o placar que ordena os níveis: vitória vale 1, e o que sobra é o quanto da vida o bot não levou de dano (a vida
    # no fim engana: a regeneração fora de combate enche a barra de quem demorou mais)
    j.placar = (1.0 if j.vitoria else 0.0) + max(0.0, 1.0 - j.dano_levado)
    if j.vitoria:
        j.ttk_s = j.ticks / 20.0
    _ritmo(j, d, vida_max)
    _cerebro(j, d)
    return j


def _aggro(d: dict) -> int:
    for m in d["mobs"]:
        if m["principal"]:
            for i, ln in enumerate(m["linhas"]):
                if ln[5] & 1:
                    return m["k0"] + i
    return 0


def passou_perto(e: dict) -> bool:
    """A linha, o raio, o feixe e a onda não têm projeção (não é um golpe com alcance): obrigaram a sair se passaram a
    menos de PERTO_DA_LINHA do jogador."""
    return "ameaca" not in e and e["desfecho"] in ("linha", "zona_segura", "altura") \
        and e.get("falta", 0.0) <= PERTO_DA_LINHA


def pressao(d: dict, vida_max: float) -> list[float]:
    """Pressão(t): soma dos impactos que ameaçam o bot em (t, t + 20], em fração da vida dele. Ameaça = impacto da
    forja que acertaria a projeção (5.6) ou que acertou; mais o dano de mob que não veio de um impacto da forja."""
    n = len(d["bot"])
    marcas = [0.0] * (n + JANELA + 2)
    ev = d["eventos"]
    impacto_t = {e["t"] for e in ev if e["tipo"] == "impacto" and e.get("no_bot")}
    dano_em = defaultdict(float)
    for e in ev:
        if e["tipo"] == "dano_bot":
            dano_em[e["t"]] += e["valor"]
    for e in ev:
        peso = 0.0
        if e["tipo"] == "impacto" and e.get("no_bot") and (e.get("ameaca") or e["desfecho"] == "acertou"):
            peso = e.get("dano_nominal") or dano_em.get(e["t"], 0.0)
        elif e["tipo"] == "impacto" and e.get("no_bot") and passou_perto(e):
            peso = e.get("dano_nominal") or PESO_DA_LINHA * vida_max
        elif e["tipo"] == "dano_bot" and "de_mob" in e and not ({e["t"], e["t"] - 1} & impacto_t):
            peso = e["valor"]
        if peso > 0 and 0 <= e["t"] < len(marcas):
            marcas[e["t"]] += peso / vida_max
    # P[t] = soma de marcas em (t, t + JANELA]
    acum = [0.0] * (len(marcas) + 1)
    for i, v in enumerate(marcas):
        acum[i + 1] = acum[i] + v
    return [acum[min(len(marcas), t + JANELA + 1)] - acum[min(len(marcas), t + 1)] for t in range(n)]


def _ritmo(j: Jogo, d: dict, vida_max: float) -> None:
    bot = d["bot"]
    if not bot or len(bot[0]) < 9:
        return
    P = pressao(d, vida_max)
    a0 = _aggro(d)
    # tira os ticks de troca de fase do principal (transição declarada)
    fase = set()
    estados_nome = d.get("estados", [])
    for m in d["mobs"]:
        if not m["principal"]:
            continue
        for i, ln in enumerate(m["linhas"]):
            if ln[6] < len(estados_nome) and "fase" in estados_nome[ln[6]]:
                fase.add(m["k0"] + i)
    seq = []
    for t in range(a0, len(bot)):
        if t in fase:
            continue
        p = P[t] >= LIM_PRESSAO
        o = bot[t][8] >= LIM_OPORTUNIDADE
        seq.append("troca" if p and o else "perigo" if p else "janela" if o else "ar_morto")
    if not seq:
        return
    cont = Counter(seq)
    j.estados = {s: cont.get(s, 0) / len(seq) for s in ESTADOS}
    corridas = defaultdict(list)
    atual, comp = seq[0], 1
    for s in seq[1:]:
        if s == atual:
            comp += 1
        else:
            corridas[atual].append(comp)
            atual, comp = s, 1
    corridas[atual].append(comp)
    j.duracao_estado = {s: (statistics.mean(corridas[s]) / 20.0 if corridas[s] else 0.0) for s in ESTADOS}
    trocas = sum(len(v) for v in corridas.values()) - 1
    j.trocas_min = trocas / (len(seq) / 1200.0)
    j.ar_morto_max_s = max(corridas["ar_morto"], default=0) / 20.0


def _cerebro(j: Jogo, d: dict) -> None:
    ev = d["eventos"]
    bot = d["bot"]
    j.presos = sum(1 for e in ev if e["tipo"] == "bot_preso")
    j.skills = Counter(e["slot"] for e in ev if e["tipo"] == "skill")
    kit = d["cabecalho"].get("kit") or []
    enche = min((s["mana"] for s in kit if s.get("tipo") == "projetil"), default=None)
    if enche is not None and bot:
        j.sem_mana = sum(1 for b in bot if b[5] < enche) / len(bot)
    for e in ev:
        if e["tipo"] == "resposta":
            j.acoes[e["acao"]] += 1
            if e["acao"] != "longe":
                j.reacoes.append((e["rt"], e["n"]))
    # ações por minuto: cada tecla apertada (borda de subida), cada skill e cada esquiva
    if bot and len(bot[0]) >= 10:
        n = 0
        antes = 0
        for b in bot:
            t = int(b[9])
            n += sum(1 for bit in TECLAS if t & bit and not antes & bit)
            n += 1 if t & 64 else 0
            n += 1 if t & 128 else 0
            antes = t
        j.apm = n / (len(bot) / 1200.0)
        yaws = [b[3] for b in bot]
        giros = [abs((y2 - y1 + 180) % 360 - 180) * 20 for y1, y2 in zip(yaws, yaws[1:])]
        j.giro_max = max(giros, default=0.0)
    # esquivas e o desfecho do impacto que cada uma mirava
    impactos = [e for e in ev if e["tipo"] == "impacto" and e.get("no_bot")]
    saiu = {e["t"] for e in ev if e["tipo"] == "esquiva_corpo"}
    for e in ev:
        if e["tipo"] != "esquivou" or e["t"] not in saiu:
            continue
        motivo = e.get("motivo", "")
        alvo = motivo.split(" ")[-1] if motivo.startswith("desconhecido") else motivo
        alvo, _, inicio = alvo.partition("@")
        base = alvo.split("#")[0]
        if inicio:
            # o impacto daquele golpe (começou em `inicio`), mesmo que tenha vindo antes da esquiva (esquiva tarde)
            ini = int(inicio)
            prox = next((i for i in impactos if ini <= i["t"] <= ini + 80 and (i["golpe"] == alvo or (
                "#" not in alvo and i["golpe"].split("#")[0] == base))), None)
        else:
            prox = next((i for i in impactos if e["t"] <= i["t"] <= e["t"] + 30
                         and (i["golpe"] == alvo or i["golpe"].split("#")[0] == base)), None)
        if prox is None:
            continue
        if prox["desfecho"] == "bloqueado" and not prox.get("esquivando"):
            continue        # a invulnerabilidade do motor (dano anterior) salvou, não a esquiva
        j.esquivas.append((e["t"], prox["golpe"], prox["desfecho"] != "acertou", prox["t"] - e["t"]))
    # oráculo: por golpe, as instâncias com ameaça e as que acertaram
    if j.nivel == "oraculo":
        principal = next((i for i, m in enumerate(d["mobs"]) if m["principal"]), 0)
        for g in M._golpes(ev, principal):
            imps = g["impactos"]
            if not imps:
                continue
            ameaca = any(i.get("ameaca") or i["desfecho"] == "acertou" for i in imps)
            if not ameaca:
                continue
            # pegou: acertou, ou bateu e não entrou por outra coisa que não a esquiva (a barreira, a invulnerabilidade
            # do motor depois de outro acerto): a barreira é recurso gasto, não fuga
            pegou = any(i["desfecho"] == "acertou" or i["desfecho"] == "bloqueado" and not i.get("esquivando")
                        for i in imps)
            x = j.golpes_oraculo.setdefault(g["golpe"], [0, 0])
            x[0] += 1
            x[1] += 1 if pegou else 0


def analisar_lote(nome: str, pasta: Path) -> list[Jogo]:
    out = []
    for a in sorted((pasta / nome).glob("*.json.gz")):
        try:
            out.append(analisar(M.ler(a)))
        except Exception as e:      # uma luta quebrada vira luta inválida, não derruba o resto
            out.append(Jogo(id=a.name.replace(".json.gz", ""), mob="?", arena="?", bot="?", nivel="?", estilo="?",
                            ponto="?", semente=0, motivo="erro", invalida=f"erro ao ler: {e!r}", ticks=0))
    return out


# --- testes do cérebro (6.10) ---------------------------------------------------------------------------------------

ORDEM = ("inerte", "novato", "medio", "bom", "oraculo")


def _media_ep(xs: list[float]) -> tuple[float, float]:
    if not xs:
        return float("nan"), 0.0
    m = statistics.mean(xs)
    ep = statistics.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 1 else 0.0
    return m, ep


def ordem_dos_niveis(jogos: list[Jogo], folga: float = 0.05) -> list[dict]:
    """Oráculo ≥ bom ≥ médio ≥ novato ≥ inerte no placar, por mob, arena, estilo e ponto da faixa. Uma inversão só
    conta se passa de 2 erros-padrão somados mais a folga (o sorteio das sementes). Devolve as inversões."""
    por = defaultdict(lambda: defaultdict(list))
    inertes = defaultdict(list)
    for j in jogos:
        if j.invalida:
            continue
        if j.nivel == "inerte":
            inertes[(j.mob, j.arena)].append(j.placar)
        else:
            por[(j.mob, j.arena, j.estilo, j.ponto)][j.nivel].append(j.placar)
    # o oráculo só roda no "meio": vale para os três pontos
    oraculos = {(m, a, e): v["oraculo"] for (m, a, e, p), v in por.items() if v.get("oraculo")}
    falhas = []
    for (m, a, e, p), v in por.items():
        if p == "meio" and set(v) == {"oraculo"}:
            continue
        niveis = {"inerte": inertes.get((m, a), [])}
        niveis.update({k: x for k, x in v.items() if k != "oraculo"})
        niveis["oraculo"] = oraculos.get((m, a, e), [])
        presentes = [n for n in ORDEM if niveis.get(n)]
        for baixo, alto in zip(presentes, presentes[1:]):
            mb, eb = _media_ep(niveis[baixo])
            ma, ea = _media_ep(niveis[alto])
            if mb - ma > 2 * math.hypot(eb, ea) + folga:
                falhas.append({"mob": m, "arena": a, "estilo": e, "ponto": p, "baixo": baixo, "alto": alto,
                               "placar_baixo": round(mb, 3), "placar_alto": round(ma, 3)})
    return falhas


def plausibilidade(jogos: list[Jogo]) -> list[dict]:
    """Nenhum bot fora da faixa humana: giro da câmera até o do parâmetro (+1%), ações por minuto até APM_MAX, e a
    mediana da reação (estímulo sozinho, n = 1) dentro de 1 tick mais 2 erros-padrão da mediana pedida."""
    falhas = []
    rts = defaultdict(list)
    for j in jogos:
        if j.invalida or not j.params:
            continue
        g = j.params.get("giro_gps")
        if g and j.giro_max > g * 1.01 + 1:
            falhas.append({"luta": j.id, "o_que": "giro", "valor": round(j.giro_max), "limite": g})
        if j.apm > APM_MAX and j.nivel != "oraculo":     # o oráculo não é gente (só mede o teto)
            falhas.append({"luta": j.id, "o_que": "apm", "valor": round(j.apm), "limite": APM_MAX})
        if j.nivel != "oraculo":
            rts[(j.nivel, j.ponto, j.params.get("reacao_ms"))] += [rt for rt, n in j.reacoes if n == 1]
    for (nivel, ponto, pedida), xs in rts.items():
        if len(xs) < 20 or pedida is None:
            continue
        med = statistics.median(xs) * 50.0
        disp = next((j.params.get("reacao_disp", 0.3) for j in jogos if j.nivel == nivel and j.ponto == ponto
                     and j.params), 0.3)
        # erro-padrão da mediana de uma lognormal (~1,25·σ·mediana/√n), mais 1 tick de arredondamento
        tolerancia = 50.0 + 2.0 * 1.2533 * disp * pedida / math.sqrt(len(xs))
        if abs(med - pedida) > tolerancia:
            falhas.append({"o_que": "reacao", "nivel": nivel, "ponto": ponto, "mediana_ms": med, "pedida_ms": pedida,
                           "amostras": len(xs)})
    return falhas


def previsao_esquiva(params: dict, preparo: int, semente: int = 7, n: int = 200000) -> float:
    """A taxa de esquiva que a distribuição de reação prevê contra um golpe de preparo `preparo` ticks (6.10), para
    quem esquiva assim que reage (o novato): o golpe é percebido 1 + meia rede ticks depois de começar, a reação é
    lognormal (mais Hick com n = 1, piso de 100 ms), a tecla tem o tremor (só para depois: ela não sai antes de a
    reação terminar) e o atraso do erro de execução, e o pedido anda mais meia rede até o servidor. A janela de
    invulnerabilidade cobre o tick em que o pedido chega e os 4 seguintes (5 ticks de mundo, não os 6 do JSON: o
    pedido entra antes de o relógio do mundo avançar)."""
    rnd = random.Random(semente)
    meia = int(math.floor(params.get("ping_ms", 0) / 2.0 / 50.0))
    sal = int(params.get("saliencia", 0))
    ok = 0
    for _ in range(n):
        rt = params["reacao_ms"] * math.exp(params["reacao_disp"] * rnd.gauss(0, 1))
        rt_t = round(max(100.0, rt) / 50.0)
        tremor = max(0, rnd.randint(-1, 1))
        atraso = 0
        if rnd.random() < params["erro"] and rnd.random() < 0.5:
            atraso = 2 + rnd.randint(0, 2)
        servidor = 1 + meia + sal + rt_t + tremor + atraso + meia
        ok += 1 if servidor <= preparo <= servidor + JANELA_ESQUIVA - 1 else 0
    return ok / n


def autoconsistencia(jogos: list[Jogo], preparo: int) -> dict:
    """Mede a taxa de esquiva do novato contra o lab_golpe e compara com a prevista, pelo intervalo de confiança da
    binomial (95%, Wilson). Também confere cada tentativa contra a conta da janela (o tick do pedido diz se cobre)."""
    tentativas = acertos = 0
    janela_ok = janela_n = 0
    prevs = []
    for j in jogos:
        if j.invalida or j.mob != "lab_golpe" or j.nivel != "novato":
            continue
        prevs.append(previsao_esquiva(j.params, preparo, n=20000))
        for t, golpe, deu_certo, dt in j.esquivas:
            tentativas += 1
            acertos += 1 if deu_certo else 0
            janela_n += 1
            # o pedido sai no tick t (cliente) e chega t + meia rede; cobre se o impacto cai em [chegada, chegada + 4]
            meia = int(math.floor(j.params.get("ping_ms", 0) / 2.0 / 50.0))
            previsto = 0 <= dt - meia <= JANELA_ESQUIVA - 1
            janela_ok += 1 if previsto == deu_certo else 0
    if tentativas == 0:
        return {"ok": False, "texto": "nenhuma esquiva do novato contra o lab_golpe"}
    p = acertos / tentativas
    z = 1.96
    centro = (p + z * z / (2 * tentativas)) / (1 + z * z / tentativas)
    meio = z * math.sqrt(p * (1 - p) / tentativas + z * z / (4 * tentativas ** 2)) / (1 + z * z / tentativas)
    lo, hi = centro - meio, centro + meio
    prev = statistics.mean(prevs)
    ok = lo <= prev <= hi and janela_ok == janela_n
    return {"ok": ok, "medida": round(p, 3), "ic95": [round(lo, 3), round(hi, 3)], "prevista": round(prev, 3),
            "tentativas": tentativas, "janela_confere": f"{janela_ok}/{janela_n}"}
