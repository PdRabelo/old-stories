"""A calculadora de balanço das classes (docs/CLASSES_MAGO.md 10.1, fase C3).

Lê os JSON de verdade (regras do personagem, atributos, equipamento, skills com os ranks, reações) e uma build de
referência (builds/<classe>.json: a ordem em que os pontos de skill são gastos). Para cada nível, monta o personagem
de referência do laboratório (cerebro.personagem: pontos de atributo e cajado) e simula a rotação ideal tick a tick,
sem mob: recarga, recarga global (12 ticks), conjuração (encurtada pela velocidade de conjuração), mana e
regeneração em combate. Dá:

- pico (10 s, tudo pronto e mana cheia), luta (60 s, começando cheio) e regime (média de 300 a 600 s, quando a mana
  já é só a regeneração);
- tempo até secar: o primeiro momento em que uma skill de dano estava pronta e não havia mana para nenhuma;
- a fatia de cada skill no dano da luta;
- com e sem combos (as reações de data/.../reaction/), e o spam de cada skill sozinha;
- as metas da seção 10.2, como avisos.

Dano cru, antes da resistência do mob (mágico × 100 / (100 + resistência)) e da afinidade de elemento. Todo acerto de
área pega os N alvos (--alvos), parados dentro da área a skill inteira: é o teto, não a média.

Proposta (propostas/<classe>.json): números de skill escritos só para a calculadora, que trocam os do JSON. Servem
para calibrar a C4 e a C5 antes de as skills existirem ou de os ranks irem para a forja.

    python -m forge lab calc [--build mage] [--proposta mage] [--niveis 5,10,15,20] [--alvos 1] [--abrir]
"""
from __future__ import annotations

import html
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import cerebro as CB
from ..fx.v2 import ranks as RK

DADOS = CB.DADOS
AQUI = CB.AQUI
BUILDS = AQUI / "builds"
PROPOSTAS = AQUI / "propostas"
SAIDA = AQUI.parent / "out" / "lab" / "calc"

GCD = 12                     # StatFormulas.GLOBAL_COOLDOWN_TICKS
CAST_MIN = 5                 # StatFormulas.castTicks: conjuração nunca abaixo de 5 ticks
ATRIBUTOS = ("strength", "agility", "vitality", "intelligence", "dexterity", "luck")
CURTO = {"int": "intelligence", "str": "strength", "agi": "agility", "vit": "vitality", "dex": "dexterity",
         "luk": "luck"}

PICO_TICKS = 200
LUTA_TICKS = 1200
REGIME_DE, REGIME_ATE = 6000, 12000
FATIA_MAX = 0.40             # 10.2: nenhuma skill acima de ~40% do dano
FATIA_MIN_SKILLS = 3         # ... quando há 3 skills de dano ou mais (com 2, uma passa de 50% sempre)
COMBO_SOBRE_SPAM = 1.15      # 10.2: "claramente mais" que o spam da melhor skill; 15% é o chute da calculadora


def _json(p: Path) -> dict:
    return json.loads(Path(p).read_text(encoding="utf-8"))


# --- personagem ------------------------------------------------------------------------------------------------------

@dataclass
class Personagem:
    nivel: int
    atributos: dict[str, int]
    equipamento: dict[str, str]
    stats: dict[str, float]

    def stat(self, nome: str) -> float:
        """Como o PlayerCaster.stat: atributo pelo nome curto ou longo, "level", ou um número do personagem."""
        n = CURTO.get(nome.lower(), nome.lower())
        if n in self.atributos:
            return float(self.atributos[n])
        if n == "level":
            return float(self.nivel)
        return float(self.stats.get(n, 0.0))

    @property
    def mana_max(self) -> float:
        return self.stats.get("max_mana", 0.0)

    @property
    def regen(self) -> float:
        """Mana por segundo em combate."""
        return self.stats.get("mana_regen", 0.0)

    @property
    def poder(self) -> float:
        return self.stats.get("magic_power", 0.0)


def calcular_stats(nivel: int, atributos: dict[str, int], extras: dict[str, float]) -> dict[str, float]:
    """O CharacterStats.compute: base + por nível + por ponto de atributo + equipamento e passivas, com os tetos."""
    regras = _json(DADOS / "combat" / "default.json")
    out = dict(regras.get("base", {}))
    for k, v in regras.get("per_level", {}).items():
        out[k] = out.get(k, 0.0) + v * max(0, nivel - 1)
    for arq in sorted((DADOS / "attribute").glob("*.json")):
        pontos = atributos.get(arq.stem, 1)
        for k, v in _json(arq).get("per_point", {}).items():
            out[k] = out.get(k, 0.0) + v * pontos
    for k, v in extras.items():
        out[k] = out.get(k, 0.0) + v
    if out.get("dodge_cost"):                                                  # o peso da armadura de ferro
        out["dodge_cost_reduction"] = out.get("dodge_cost_reduction", 0.0) - out["dodge_cost"]
    for k, teto in regras.get("caps", {}).items():
        if k in out:
            out[k] = min(out[k], teto)
    return out


def personagem(nivel: int, classe: str = "mage", variante: str = "referencia",
               passivas: dict[str, float] | None = None) -> Personagem:
    ref = CB.personagem(nivel, classe, variante)
    atributos = {a: 1 + ref["pontos"].get(a, 0) for a in ATRIBUTOS}
    extras: dict[str, float] = {}
    for item in ref["equipamento"].values():
        arq = DADOS / "equipment" / f"{item.split(':')[-1]}.json"
        if arq.exists():
            for k, v in _json(arq).get("stats", {}).items():
                extras[k] = extras.get(k, 0.0) + float(v)
    for k, v in (passivas or {}).items():
        extras[k] = extras.get(k, 0.0) + float(v)
    return Personagem(nivel, atributos, dict(ref["equipamento"]), calcular_stats(nivel, atributos, extras))


def valor(quantidade, p: Personagem) -> float:
    """O Amount.value: base + per_int × INT + Σ per × número + power% do Poder Mágico. Número solto vale ele mesmo."""
    if isinstance(quantidade, (int, float)):
        return float(quantidade)
    v = float(quantidade.get("base", 0.0)) + float(quantidade.get("per_int", 0.0)) * p.stat("int")
    for nome, fator in (quantidade.get("per") or {}).items():
        v += float(fator) * p.stat(nome)
    v += float(quantidade.get("power", 0.0)) / 100.0 * p.poder
    return v


def conjuracao(base: int, velocidade: float) -> int:
    """StatFormulas.castTicks."""
    if base <= 0:
        return 0
    return max(CAST_MIN, round(base * 100.0 / (100.0 + max(0.0, velocidade))))


# --- skills ----------------------------------------------------------------------------------------------------------

@dataclass
class Acerto:
    """O que um evento faz num alvo: em quais ticks depois de soltar ele acerta, quanto, onde e o que deixa."""
    quantidade: object
    momentos: list[int]
    area: bool
    elemento: str
    status: dict[str, int] = field(default_factory=dict)


@dataclass
class SkillCalc:
    id: str
    nome: str
    rank: int
    max_rank: int
    mana: float
    recarga: int
    conjuracao: int
    acertos: list[Acerto]
    escudo: bool = False
    passiva: dict[str, float] = field(default_factory=dict)
    proposta: bool = False

    def dano(self, p: Personagem, alvos: int = 1) -> float:
        return sum(valor(a.quantidade, p) * len(a.momentos) * (alvos if a.area else 1) for a in self.acertos)

    def status(self) -> set[str]:
        return {s for a in self.acertos for s in a.status}


def disparos(ev: dict, duracao: int) -> list[int]:
    """Os ticks da fase em que o evento toca (TimelineEvent.fires): tick, depois a cada "every" até "until"."""
    tick = int(ev.get("tick", 0))
    every = int(ev.get("every", 0))
    ate = int(ev.get("until", -1))
    ultimo = max(duracao, 1) - 1
    if every <= 0:
        return [tick] if tick <= ultimo else []
    fim = ultimo if ate < 0 else min(ultimo, ate)
    return list(range(tick, fim + 1, every))


def no_mesmo_alvo(ticks: list[int], intervalo: int) -> list[int]:
    """Dos disparos, os que acertam o mesmo alvo parado (SkillRun.readyToHit: o "hit_interval" por evento e alvo)."""
    out: list[int] = []
    for t in ticks:
        if intervalo <= 0 or not out or t - out[-1] >= intervalo:
            out.append(t)
    return out


def ler_json_skill(sid: str) -> dict | None:
    arq = DADOS / "skill" / f"{sid.split(':')[-1]}.json"
    return _json(arq) if arq.exists() else None


def de_json(sid: str, d: dict, rank: int) -> SkillCalc:
    """A skill do JSON no rank (os ranks aplicados pela mesma conta do jogo, forge/fx/v2/ranks.py)."""
    variantes = RK.expand(d)
    r = max(1, min(rank, len(variantes)))
    sk = variantes[r - 1]
    fases = sk.get("phases") or {}
    ativa = int((fases.get("active") or {}).get("ticks", 1))
    recupera = int((fases.get("recover") or {}).get("ticks", 0))
    #  a queda (fase "land") começa quando o projétil em arco chega: conta o voo no alcance máximo
    queda = int((fases.get("land") or {}).get("ticks", 0))
    voo = max([int(e["arc"]["ticks"][1]) for e in sk.get("events", []) if e.get("arc")], default=0) if queda else 0
    inicio = {"active": 0, "land": ativa + voo, "recover": ativa + voo + queda}
    duracao = {"active": ativa, "land": queda, "recover": recupera}
    acertos: list[Acerto] = []
    escudo = False
    for ev in sk.get("events", []):
        fase = ev.get("phase", "active")
        if fase not in inicio:
            continue
        tipo = ev.get("type")
        if tipo == "projectile":
            if queda and not ev.get("damage"):
                continue                                    # só carrega a queda: quem fere é a fase "land"
            st = {"oldstories:wet": int(ev["wet_ticks"])} if ev.get("wet_ticks") else {}
            acertos.append(Acerto(ev.get("damage", 0), [inicio[fase] + int(ev.get("tick", 0))],
                                  float(ev.get("radius", 0)) > 0, ev.get("element", "none"), st))
        elif tipo == "damage":
            ticks = no_mesmo_alvo(disparos(ev, duracao[fase]), int(ev.get("hit_interval", 0)))
            s = ev.get("status") or {}
            st = {s["id"]: int(s.get("ticks", 0))} if s.get("id") and float(s.get("chance", 1)) >= 1 else {}
            acertos.append(Acerto(ev.get("amount", 0), [inicio[fase] + t for t in ticks],
                                  ev.get("shape", "area") != "self", ev.get("element", "none"), st))
        elif tipo == "draw_line":
            corte = inicio[fase] + int(ev.get("cut", 3))
            s = ev.get("status") or {}
            st = {s["id"]: int(s.get("ticks", 0))} if s.get("id") and float(s.get("chance", 1)) >= 1 else {}
            acertos.append(Acerto(ev.get("amount", 0), [corte], True, ev.get("element", "none"), st))
            eco = ev.get("echo")
            if eco:
                q = {k: v * float(eco["power"]) for k, v in ev["amount"].items()}
                acertos.append(Acerto(q, [inicio[fase] + int(eco["delay"])], True, ev.get("element", "none"), st))
        elif tipo == "swarm":                               # as setas se repartem: o total não cresce com os alvos
            n, m = int(ev["count"]), ev.get("master")
            voo, passo = 12, int(ev.get("gap", 2))
            acertos.append(Acerto(ev.get("amount", 0), [inicio[fase] + voo + i * passo for i in range(n - bool(m))], False,
                                  ev.get("element", "none"), {}))
            if m:
                q = {k: v * float(m["power"]) for k, v in ev["amount"].items()}
                acertos.append(Acerto(q, [inicio[fase] + voo + (n - 1) * passo], False, ev.get("element", "none"), {}))
        elif tipo == "status":
            ticks = disparos(ev, duracao[fase])
            s = ev.get("status") or {}
            if ticks and s.get("id"):
                dura = ticks[-1] - ticks[0] + int(s.get("ticks", 0))
                acertos.append(Acerto(0, [inicio[fase] + ticks[0]], True, "none", {s["id"]: dura}))
        elif tipo == "shield":
            escudo = True
    passiva = {k: float(v) for k, v in ((sk.get("passive") or {}).get("stats") or {}).items()}
    return SkillCalc(sid, sk.get("name", sid), r, len(variantes), float((sk.get("cost") or {}).get("mana", 0)),
                     int(sk.get("cooldown_ticks", 0)), int((fases.get("cast") or {}).get("ticks", 0)), acertos,
                     escudo, passiva)


def _no_rank(v, rank: int):
    """Número fixo, ou lista com um valor por rank."""
    if isinstance(v, list):
        return v[max(1, min(rank, len(v))) - 1]
    return v


def de_proposta(sid: str, d: dict, rank: int) -> SkillCalc:
    """Uma skill da proposta (propostas/<classe>.json). Cada número pode ser fixo ou uma lista por rank:
    {"nome", "max", "mana", "recarga_s", "conjuracao_s", "escudo", "passiva": {stat: n},
     "acertos": [{"power", "base", "per_int", "vezes", "a_cada_s", "atraso_s", "area", "elemento", "status": {id: s}}]}
    """
    mx = int(d.get("max", 1))
    r = max(1, min(rank, mx))
    acertos = []
    for a in d.get("acertos", []):
        q = {k: _no_rank(a[k], r) for k in ("power", "base", "per_int") if k in a}
        vezes = int(_no_rank(a.get("vezes", 1), r))
        passo = round(float(_no_rank(a.get("a_cada_s", 0), r)) * 20)
        atraso = round(float(_no_rank(a.get("atraso_s", 0), r)) * 20)
        st = {k: round(float(_no_rank(v, r)) * 20) for k, v in (a.get("status") or {}).items()}
        acertos.append(Acerto(q, [atraso + i * passo for i in range(vezes)], bool(a.get("area", False)),
                              a.get("elemento", "none"), st))
    passiva = {k: float(_no_rank(v, r)) for k, v in (d.get("passiva") or {}).items()}
    return SkillCalc(sid, d.get("nome", sid), r, mx, float(_no_rank(d.get("mana", 0), r)),
                     round(float(_no_rank(d.get("recarga_s", 0), r)) * 20),
                     round(float(_no_rank(d.get("conjuracao_s", 0), r)) * 20), acertos, bool(d.get("escudo", False)),
                     passiva, proposta=True)


class Fonte:
    """De onde vêm as skills: a proposta primeiro (se houver), depois o JSON do mod."""

    def __init__(self, proposta: str | None = None):
        self.proposta: dict = {}
        self.reacoes_propostas: dict = {}
        if proposta:
            d = _json(PROPOSTAS / f"{proposta}.json")
            self.proposta = d.get("skills", {})
            self.reacoes_propostas = d.get("reacoes", {})

    def reacoes(self) -> list["Reacao"]:
        return reacoes(self)

    def existe(self, sid: str) -> bool:
        return sid in self.proposta or ler_json_skill(sid) is not None

    def max_rank(self, sid: str) -> int:
        if sid in self.proposta:
            return int(self.proposta[sid].get("max", 1))
        d = ler_json_skill(sid)
        return int((d.get("ranks") or {}).get("max", 1)) if d else 0

    def skill(self, sid: str, rank: int) -> SkillCalc | None:
        if sid in self.proposta:
            return de_proposta(sid, self.proposta[sid], rank)
        d = ler_json_skill(sid)
        return de_json(sid, d, rank) if d else None


# --- build -----------------------------------------------------------------------------------------------------------

@dataclass
class Build:
    classe: str
    desde: int
    ordem: list[str]
    por_nivel: int = 3

    @staticmethod
    def ler(nome: str) -> "Build":
        """`nome@familia`: a mesma build com a maestria de outra arma (o teste de armas, balanco/armas.py)."""
        nome, _, familia = nome.partition("@")
        d = _json(BUILDS / f"{nome}.json")
        regras = _json(DADOS / "combat" / "default.json")
        ordem = [f"oldstories:mastery_{familia}" if familia and s.startswith("oldstories:mastery_") and s != "oldstories:mastery_shield"
                 else s for s in d["ordem"]]
        return Build(d["classe"], int(d.get("desde", 5)), ordem, int(regras.get("skill_points_per_level", 3)))

    def requisitos(self) -> dict[str, list[tuple[str, int]]]:
        cls = _json(DADOS / "class" / f"{self.classe.split(':')[-1]}.json")
        out: dict[str, list[tuple[str, int]]] = {}
        for tid in cls.get("trees", []):
            arvore = _json(DADOS / "skill_tree" / f"{tid.split(':')[-1]}.json")
            for no in arvore.get("nodes", []):
                out[no["skill"]] = [(r["skill"], int(r.get("rank", 1))) for r in no.get("requires", [])]
        return out

    def alternativas(self) -> dict[str, list[tuple[str, int]]]:
        """O `requires_any` de cada nó: basta um da lista."""
        cls = _json(DADOS / "class" / f"{self.classe.split(':')[-1]}.json")
        out: dict[str, list[tuple[str, int]]] = {}
        for tid in cls.get("trees", []):
            arvore = _json(DADOS / "skill_tree" / f"{tid.split(':')[-1]}.json")
            for no in arvore.get("nodes", []):
                if no.get("requires_any"):
                    out[no["skill"]] = [(r["skill"], int(r.get("rank", 1))) for r in no["requires_any"]]
        return out

    def ranks(self, nivel: int, fonte: Fonte) -> tuple[dict[str, int], int, list[str]]:
        """Os ranks no nível: os pontos ganhos gastos na ordem da build, pulando o que não dá (em construção, rank
        máximo, pré-requisito). Devolve os ranks, os pontos que sobraram e as entradas puladas."""
        pontos = self.por_nivel * (nivel - self.desde + 1) if nivel >= self.desde else 0
        req = self.requisitos()
        um_de = self.alternativas()
        ranks: dict[str, int] = {}
        pulados: list[str] = []
        for sid in self.ordem:
            if pontos <= 0:
                break
            ok = (fonte.existe(sid) and ranks.get(sid, 0) < fonte.max_rank(sid)
                  and all(ranks.get(s, 0) >= r for s, r in req.get(sid, []))
                  and (sid not in um_de or any(ranks.get(s, 0) >= r for s, r in um_de[sid])))
            if not ok:
                pulados.append(sid)
                continue
            ranks[sid] = ranks.get(sid, 0) + 1
            pontos -= 1
        return ranks, pontos, pulados


# --- reações ---------------------------------------------------------------------------------------------------------

@dataclass
class Reacao:
    nome: str
    status: str
    elemento: str
    consome: bool
    skill: SkillCalc | None


def reacoes(fonte: Fonte) -> list[Reacao]:
    """As reações do mod (data/.../reaction/) e, por cima, as da proposta (mesmo nome troca)."""
    out: dict[str, Reacao] = {}
    for arq in sorted((DADOS / "reaction").glob("*.json")):
        d = _json(arq)
        when = d.get("when", {})
        sk = fonte.skill(d["cast"], 1) if d.get("cast") else None
        out[arq.stem] = Reacao(arq.stem, when.get("status", ""), when.get("element", ""),
                               bool(d.get("consume", True)), sk)
    for nome, d in fonte.reacoes_propostas.items():
        sk = de_proposta(f"reacao:{nome}", d["skill"], 1) if d.get("skill") else None
        out[nome] = Reacao(nome, d["status"], d["elemento"], bool(d.get("consome", True)), sk)
    return list(out.values())


# --- simulação -------------------------------------------------------------------------------------------------------

@dataclass
class Luta:
    ticks: int
    dano_tick: list[float]
    por_skill: dict[str, float]
    lancamentos: dict[str, int]
    secou: int | None
    mana_min: float
    mana_seg: list[float] = field(default_factory=list)     # a mana no começo de cada segundo

    def dano(self, de: int = 0, ate: int | None = None) -> float:
        return sum(self.dano_tick[de:ate])

    def dps(self, de: int, ate: int) -> float:
        return self.dano(de, ate) / ((ate - de) / 20.0)


def simular(p: Personagem, kit: list[SkillCalc], ticks: int, combos: bool = True, alvos: int = 1,
            reac: list[Reacao] | None = None, na_recarga: list[SkillCalc] | None = None) -> Luta:
    """A rotação ideal, tick a tick: quando livre (sem conjurar, fora da recarga global), solta a skill pronta e pagável
    de maior dano esperado (com combos, conta a reação que ela dispara agora e metade da que ela prepara).
    na_recarga: skills sem dano que a rotação cheia usa assim que ficam prontas (a Barreira): gastam mana e recarga
    global, antes de qualquer skill de dano."""
    na_recarga = [s for s in (na_recarga or []) if s.mana > 0]
    reac = [r for r in (reac or []) if combos]
    elementos_kit = {a.elemento for s in kit for a in s.acertos if s.dano(p, alvos) > 0}
    dano_reacao = {r.nome: (r.skill.dano(p, alvos) if r.skill else 0.0) for r in reac}
    mana = p.mana_max
    regen = p.regen / 20.0
    pronta = {s.id: 0 for s in kit + na_recarga}
    gcd = 0
    conjurando: tuple[int, SkillCalc] | None = None
    pendentes: dict[int, list[tuple[Acerto, str]]] = {}
    status: dict[str, int] = {}
    luta = Luta(ticks, [0.0] * ticks, {}, {}, None, mana)
    velocidade = p.stats.get("cast_speed", 0.0)

    def ativo(sid: str, t: int) -> bool:
        return status.get(sid, -1) > t

    def score(s: SkillCalc, t: int) -> float:
        v = s.dano(p, alvos)
        for r in reac:
            if any(a.elemento == r.elemento for a in s.acertos) and ativo(r.status, t):
                v += dano_reacao[r.nome]
            elif r.status in s.status() and not ativo(r.status, t) and r.elemento in elementos_kit:
                v += 0.5 * dano_reacao[r.nome]
        return v

    def soltar(s: SkillCalc, t: int) -> None:
        nonlocal mana, gcd
        mana -= s.mana
        gcd = t + GCD
        pronta[s.id] = t + s.recarga
        luta.lancamentos[s.nome] = luta.lancamentos.get(s.nome, 0) + 1
        for a in s.acertos:
            for m in a.momentos:
                pendentes.setdefault(t + m, []).append((a, s.nome))

    def acertar(a: Acerto, origem: str, t: int) -> None:
        d = valor(a.quantidade, p) * (alvos if a.area else 1)
        if d and t < ticks:
            luta.dano_tick[t] += d
            luta.por_skill[origem] = luta.por_skill.get(origem, 0.0) + d
        for r in reac:
            if a.elemento == r.elemento and ativo(r.status, t):
                if r.consome:
                    status.pop(r.status, None)
                if r.skill:
                    for b in r.skill.acertos:
                        for m in b.momentos:
                            pendentes.setdefault(t + m, []).append((b, "↳ " + r.skill.nome))
        for sid, dura in a.status.items():
            status[sid] = max(status.get(sid, 0), t + dura)

    for t in range(ticks):
        if t % 20 == 0:
            luta.mana_seg.append(mana)
        mana = min(p.mana_max, mana + regen)
        if conjurando and conjurando[0] <= t:
            soltar(conjurando[1], t)
            conjurando = None
        if conjurando is None and t >= gcd:
            prontas = [s for s in kit if pronta[s.id] <= t and score(s, t) > 0]
            pagaveis = [s for s in prontas if s.mana <= mana]
            if prontas and not pagaveis and luta.secou is None:
                luta.secou = t
            defesa = [s for s in na_recarga if pronta[s.id] <= t and s.mana <= mana]
            if defesa:
                pagaveis = defesa[:1]
            if pagaveis:
                s = max(pagaveis, key=lambda s: (score(s, t), -s.mana))
                c = conjuracao(s.conjuracao, velocidade)
                if c <= 0:
                    soltar(s, t)
                else:
                    conjurando = (t + c, s)
        while t in pendentes:          # depois de soltar: o acerto no tick 0 (e a reação que ele dispara) é agora
            for a, origem in pendentes.pop(t):
                acertar(a, origem, t)
        luta.mana_min = min(luta.mana_min, mana)
    return luta


# --- um nível --------------------------------------------------------------------------------------------------------

@dataclass
class Nivel:
    nivel: int
    p: Personagem
    ranks: dict[str, int]
    sobra: int
    pulados: list[str]
    kit: list[SkillCalc]
    fora: list[SkillCalc]          # escudo, controle, passivas: fora da rotação de dano
    luta: Luta                     # 60 s com combos (pico, luta, fatias)
    longa: Luta                    # 600 s com combos (tempo até secar, regime)
    sem: Luta                      # 60 s sem combos
    spam: dict[str, float]          # DPS da luta (60 s) com cada skill sozinha
    avisos: list[str]

    @property
    def melhor_spam(self) -> tuple[str, float]:
        return max(self.spam.items(), key=lambda kv: kv[1]) if self.spam else ("—", 0.0)


def meta_secar(nivel: int) -> tuple[float, float]:
    """Seção 4: 20–30 s nos níveis 5–10, 45–60 s no 20; entre eles, a reta."""
    if nivel <= 10:
        return 20.0, 30.0
    if nivel >= 20:
        return 45.0, 60.0
    f = (nivel - 10) / 10.0
    return 20.0 + 25.0 * f, 30.0 + 30.0 * f


def nivel(n: int, build: Build, fonte: Fonte, alvos: int = 1, variante: str = "referencia") -> Nivel:
    ranks, sobra, pulados = build.ranks(n, fonte)
    skills = [s for s in (fonte.skill(sid, r) for sid, r in ranks.items()) if s]
    passivas: dict[str, float] = {}
    for s in skills:
        for k, v in s.passiva.items():
            passivas[k] = passivas.get(k, 0.0) + v
    p = personagem(n, build.classe.split(":")[-1], variante, passivas)
    kit = [s for s in skills if s.dano(p, alvos) > 0]
    fora = [s for s in skills if s not in kit]
    reac = fonte.reacoes()
    defesa = [s for s in fora if s.escudo]          # a Barreira gira na recarga; o Piscar é situacional
    luta = simular(p, kit, LUTA_TICKS, True, alvos, reac, defesa)
    longa = simular(p, kit, REGIME_ATE, True, alvos, reac, defesa)
    sem = simular(p, kit, LUTA_TICKS, False, alvos, reac, defesa)
    spam = {s.nome: simular(p, [s], LUTA_TICKS, False, alvos).dps(0, LUTA_TICKS) for s in kit}
    r = Nivel(n, p, ranks, sobra, pulados, kit, fora, luta, longa, sem, spam, [])
    r.avisos = avisos(r)
    return r


def avisos(r: Nivel) -> list[str]:
    out = []
    total = r.luta.dano()
    if total > 0 and len(r.kit) >= FATIA_MIN_SKILLS:
        for nome, d in sorted(r.luta.por_skill.items(), key=lambda kv: -kv[1]):
            if d / total > FATIA_MAX:
                out.append(f"{nome} faz {d / total:.0%} do dano da luta (meta: até {FATIA_MAX:.0%})")
    lo, hi = meta_secar(r.nivel)
    secou = r.longa.secou / 20.0 if r.longa.secou is not None else None
    if secou is None:
        out.append(f"a mana não seca em {REGIME_ATE // 20} s (meta: {lo:.0f}–{hi:.0f} s)")
    elif not lo <= secou <= hi:
        out.append(f"a mana seca em {secou:.0f} s (meta: {lo:.0f}–{hi:.0f} s)")
    nome, melhor = r.melhor_spam
    luta = r.luta.dps(0, LUTA_TICKS)
    if len(r.kit) > 1 and melhor > 0 and luta < melhor * COMBO_SOBRE_SPAM:
        out.append(f"a rotação ({luta:.1f}/s) não passa {COMBO_SOBRE_SPAM - 1:.0%} do spam de {nome} ({melhor:.1f}/s)")
    if r.sobra:
        out.append(f"{r.sobra} ponto(s) sem onde gastar (em construção ou rank máximo: {', '.join(sorted(set(r.pulados)))})")
    return out


def calcular(build: str = "mage", proposta: str | None = None, niveis: list[int] | None = None, alvos: int = 1,
             variante: str = "referencia") -> list[Nivel]:
    b = Build.ler(build)
    fonte = Fonte(proposta)
    return [nivel(n, b, fonte, alvos, variante) for n in (niveis or [5, 10, 15, 20])]


# --- relatório -------------------------------------------------------------------------------------------------------

def _seg(t: int | None) -> str:
    return "não seca" if t is None else f"{t / 20:.0f} s"


def _ranks_txt(r: Nivel) -> str:
    nomes = {s.id: s.nome for s in r.kit + r.fora}
    return ", ".join(f"{nomes.get(sid, sid.split(':')[-1])} {rk}" for sid, rk in r.ranks.items()) or "nada"


def resumo(rs: list[Nivel], titulo: str) -> str:
    linhas = [titulo, ""]
    for r in rs:
        p = r.p
        linhas.append(f"Nível {r.nivel}: INT {p.atributos['intelligence']}, Poder Mágico {p.poder:.0f}, "
                      f"mana {p.mana_max:.0f} (+{p.regen:.1f}/s), cajado: {'sim' if p.equipamento else 'não'}")
        linhas.append(f"  build: {_ranks_txt(r)}" + (f"  · {r.sobra} ponto(s) sobrando" if r.sobra else ""))
        if r.fora:
            linhas.append("  fora da rotação de dano: " + ", ".join(f"{s.nome} ({s.mana:g} mana, "
                          f"{s.recarga / 20:g} s)" for s in r.fora))
        if not r.kit:
            linhas.append("  nenhuma skill de dano")
            linhas.append("")
            continue
        linhas.append(f"  pico 10 s {r.luta.dps(0, PICO_TICKS):.1f}/s · luta 60 s {r.luta.dps(0, LUTA_TICKS):.1f}/s · "
                      f"regime {r.longa.dps(REGIME_DE, REGIME_ATE):.1f}/s · seca em {_seg(r.longa.secou)}")
        linhas.append(f"  sem combos {r.sem.dps(0, LUTA_TICKS):.1f}/s · spam: " + ", ".join(
            f"{k} {v:.1f}/s" for k, v in sorted(r.spam.items(), key=lambda kv: -kv[1])))
        total = r.luta.dano() or 1.0
        linhas.append("  fatias: " + ", ".join(
            f"{k} {v / total:.0%} ({r.luta.lancamentos.get(k, 0)}×)"
            for k, v in sorted(r.luta.por_skill.items(), key=lambda kv: -kv[1])))
        for s in r.kit:
            linhas.append(f"    {s.nome} r{s.rank}{' (proposta)' if s.proposta else ''}: {s.dano(p):.1f} por uso, "
                          f"{s.mana:g} mana, recarga {s.recarga / 20:g} s, conjuração {s.conjuracao / 20:g} s")
        for a in r.avisos:
            linhas.append(f"  ! {a}")
        linhas.append("")
    return "\n".join(linhas)


def pagina(rs: list[Nivel], titulo: str, nome: str) -> Path:
    e = html.escape
    pasta = SAIDA / nome
    pasta.mkdir(parents=True, exist_ok=True)
    cab = ["Nível", "INT", "Poder", "Mana", "Regen/s", "Pico 10 s", "Luta 60 s", "Regime", "Seca em", "Sem combos",
           "Melhor spam", "Avisos"]
    corpo = []
    for r in rs:
        nome_spam, spam = r.melhor_spam
        cel = [r.nivel, r.p.atributos["intelligence"], f"{r.p.poder:.0f}", f"{r.p.mana_max:.0f}", f"{r.p.regen:.1f}",
               f"{r.luta.dps(0, PICO_TICKS):.1f}", f"{r.luta.dps(0, LUTA_TICKS):.1f}",
               f"{r.longa.dps(REGIME_DE, REGIME_ATE):.1f}", _seg(r.longa.secou), f"{r.sem.dps(0, LUTA_TICKS):.1f}",
               f"{e(nome_spam)} {spam:.1f}", "<br>".join(e(a) for a in r.avisos) or "—"]
        corpo.append("<tr>" + "".join(f"<td>{c}</td>" for c in cel) + "</tr>")
    detalhes = []
    for r in rs:
        total = r.luta.dano() or 1.0
        fat = "".join(f"<tr><td>{e(k)}</td><td>{v / total:.0%}</td><td>{r.luta.lancamentos.get(k, 0)}</td></tr>"
                      for k, v in sorted(r.luta.por_skill.items(), key=lambda kv: -kv[1]))
        sk = "".join(f"<tr><td>{e(s.nome)}</td><td>{s.rank}/{s.max_rank}</td><td>{s.dano(r.p):.1f}</td>"
                     f"<td>{s.mana:g}</td><td>{s.recarga / 20:g} s</td><td>{s.conjuracao / 20:g} s</td>"
                     f"<td>{'proposta' if s.proposta else 'JSON'}</td></tr>" for s in r.kit + r.fora)
        detalhes.append(f"<h2>Nível {r.nivel}</h2><p>Build: {e(_ranks_txt(r))}"
                        f"{f' · {r.sobra} ponto(s) sobrando' if r.sobra else ''}</p>"
                        f"<table><tr><th>Skill</th><th>Rank</th><th>Dano por uso</th><th>Mana</th><th>Recarga</th>"
                        f"<th>Conjuração</th><th>De onde</th></tr>{sk}</table>"
                        f"<table><tr><th>Fatia da luta (60 s)</th><th>Dano</th><th>Usos</th></tr>{fat}</table>"
                        + _grafico_mana(r))
    doc = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{e(titulo)}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:24px;background:#14161a;color:#e8e4da;max-width:1200px}}
h1{{font-size:20px}} h2{{font-size:16px;margin-top:28px;color:#e8d5a3}}
table{{border-collapse:collapse;margin:8px 0;font-size:13px}} td,th{{border:1px solid #3a3a3a;padding:4px 8px;
text-align:left;vertical-align:top}} th{{background:#22262c}} p{{font-size:13px;color:#b8b2a6}}
svg{{background:#1b1e23;border:1px solid #3a3a3a}}
</style></head><body><h1>{e(titulo)}</h1>
<p>Dano cru (antes da resistência e da afinidade), um alvo parado (com --alvos N, a área pega N). Pico: 10 s com tudo pronto e mana
cheia. Luta: 60 s começando cheio. Regime: média de 300 a 600 s, quando a mana já é só a regeneração. Seca em: o
primeiro momento em que uma skill de dano estava pronta sem mana para nenhuma. Metas da seção 10.2 em avisos.</p>
<table><tr>{''.join(f'<th>{c}</th>' for c in cab)}</tr>{''.join(corpo)}</table>
{''.join(detalhes)}</body></html>"""
    arq = pasta / "index.html"
    arq.write_text(doc, encoding="utf-8")
    return arq


def _grafico_mana(r: Nivel, segundos: int = 120) -> str:
    """A mana nos primeiros 120 s da rotação, em SVG."""
    pts = r.longa.mana_seg[:segundos + 1]
    if not pts or r.p.mana_max <= 0:
        return ""
    w, h = 600, 120
    xy = " ".join(f"{i * w / segundos:.1f},{h - v / r.p.mana_max * h:.1f}" for i, v in enumerate(pts))
    marca = ""
    if r.longa.secou is not None and r.longa.secou / 20 <= segundos:
        x = r.longa.secou / 20 * w / segundos
        marca = f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h}" stroke="#e07060" stroke-dasharray="4 3"/>'
    return (f'<p>Mana nos primeiros {segundos} s (linha vermelha: secou)</p>'
            f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{marca}'
            f'<polyline points="{xy}" fill="none" stroke="#4f8bd1" stroke-width="2"/></svg>')


def gravar_proposta(d: dict, arq: Path) -> None:
    """Grava a proposta com as listas de números numa linha só (o JSON fica legível)."""
    texto = json.dumps(d, ensure_ascii=False, indent=2)
    texto = re.sub(r"\[\s*([-0-9.,\s]+?)\s*\]", lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]",
                   texto)
    arq.write_text(texto + "\n", encoding="utf-8")
