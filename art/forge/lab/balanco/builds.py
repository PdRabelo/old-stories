"""As personas do balanço (docs/BALANCO_COMBATE.md 3): de personas.json ao que o servidor recebe em cada luta.

- os pontos de skill gastos na ordem da build, só o que a árvore deixa (a mesma regra da tela; o servidor confere de
  novo e devolve `build_recusada` se a conta daqui divergir);
- os pontos de atributo e a arma do nível, com o requisito pago;
- o kit que o cérebro usa: cada skill da barra no rank comprado, com a forma da arma na mão, o dano esperado de
  verdade, o estado que deixa no alvo e a reação que colhe.

O kit é o que o jogador **sabe** da skill (o que ela faz, até onde vai, quanto custa). Quem decide o dano da luta é o
jogo.
"""
from __future__ import annotations

import copy
import functools
import json
import math
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from .. import armas as AR
from .. import calc as CA
from .. import cerebro as CB
from .. import golpes as G
from ...fx.v2 import ranks as RK

AQUI = Path(__file__).resolve().parent
PERSONAS_ARQ = AQUI / "personas.json"
BARRA = 9
REACOES = {"oldstories:airborne", "oldstories:wet", "oldstories:burning"}
ABERTO = "oldstories:unbalanced"
ARREMATA = (ABERTO, "oldstories:stunned", "oldstories:airborne")    # o arremate cobra de quem está assim
EMENDA = int(G._regras().get("cancel", {}).get("skill_from", 3))    # descravou do impacto: outra skill já corta
JANELA_GOLPE = 20               # o golpe básico entra no kit como o dano da sequência em 1 s


@dataclass
class Persona:
    id: str
    rotulo: str
    classe: str
    niveis: tuple[int, int]
    atributos: dict[str, str]
    armas: list[dict]
    cerebro: dict
    build: str | None = None
    ordem: list[str] = field(default_factory=list)
    extra: bool = False             # só entra no lote quando pedida pelo nome

    def serve(self, nivel: int) -> bool:
        return self.niveis[0] <= nivel <= self.niveis[1]


def personas() -> dict[str, Persona]:
    out = {}
    for k, v in json.loads(PERSONAS_ARQ.read_text(encoding="utf-8")).items():
        if k.startswith("_"):
            continue
        ordem = CA._json(CA.BUILDS / f"{v['build']}.json")["ordem"] if v.get("build") else []
        out[k] = Persona(k, v["rotulo"], v["classe"], tuple(v["niveis"]), v["atributos"], v["armas"], v["cerebro"],
                         v.get("build"), ordem, v.get("extra", False))
    return out


def comprar(p: Persona, nivel: int) -> tuple[list[str], dict[str, int]]:
    """Os pontos que a persona gastou até o nível, na ordem, e os ranks. A entrada que ainda não dá é pulada. A
    classe sem árvore não compra: usa a barra dela, toda no rank 1 (a do Aprendiz é vazia)."""
    if not p.build:
        return [], dict.fromkeys(_classe(p).get("skill_bar", []), 1)
    b = CA.Build.ler(p.build)
    fonte = CA.Fonte()
    pontos = b.por_nivel * (nivel - b.desde + 1) if nivel >= b.desde else 0
    req, um_de = b.requisitos(), b.alternativas()
    ranks: dict[str, int] = {}
    comprou: list[str] = []
    fila = list(b.ordem)
    while pontos > 0 and fila:
        # a primeira entrada da fila que dá: quem não dá agora espera a vez (não se perde)
        i = next((i for i, s in enumerate(fila) if ranks.get(s, 0) < fonte.max_rank(s)
                  and all(ranks.get(a, 0) >= r for a, r in req.get(s, []))
                  and (s not in um_de or any(ranks.get(a, 0) >= r for a, r in um_de[s]))), None)
        if i is None:
            break
        s = fila.pop(i)
        ranks[s] = ranks.get(s, 0) + 1
        comprou.append(s)
        pontos -= 1
    return comprou, ranks


def _classe(p: Persona) -> dict:
    return CA._json(CA.DADOS / "class" / f"{p.classe.split(':')[-1]}.json")


def pontos_de(p: Persona, nivel: int) -> dict[str, int]:
    total = CB.POINTS_PER_LEVEL * max(0, nivel - 1)
    out, resto = {}, total
    chaves = list(p.atributos)
    for i, k in enumerate(chaves):
        n = resto if i == len(chaves) - 1 else min(resto, math.ceil(total * Fraction(p.atributos[k])))
        out[k] = n
        resto -= n
    return {k: v for k, v in out.items() if v > 0}


#: em quanto todo mundo entra com as armas refinadas (`--refino N`)
REFINO = 0


#: o conjunto que todo mundo veste (`--armadura`), na linha do atributo que mais pesa na build: nada, "simples", "aco", "nivel" (o simples até o 7 e o de aço
#: a partir do 8, como as armas das personas) ou "melhor" (o de aço assim que os pontos da própria persona pagam o requisito)
ARMADURA = ""
CONJUNTOS = {"simples": {"strength": "barqueiro", "agility": "pastor", "dexterity": "pastor", "intelligence": "aprendiz"},
             "aco": {"strength": "vigia", "agility": "batedor", "dexterity": "batedor", "intelligence": "estrada"}}


@functools.cache
def _pecas(conjunto: str) -> dict[str, str]:
    from ...pixel.__main__ import all_names, load
    return {m["slot"]: f"oldstories:{n}" for n in all_names() for m in [load(n).META] if m.get("set") == conjunto}


def _paga(p: Persona, nivel: int, pecas: dict[str, str]) -> bool:
    """Os pontos da persona já cobrem o requisito das peças, sem mudar a build."""
    tem = pontos_de(p, nivel)
    return AR.cumprir(tem, pecas, p.classe) == tem if sum(tem.values()) else False


def armadura(p: Persona, nivel: int) -> dict[str, str]:
    if not ARMADURA:
        return {}
    linha = max(CONJUNTOS["aco"], key=lambda a: Fraction(p.atributos.get(a, 0)))
    de = lambda qual: _pecas(CONJUNTOS[qual][linha])
    if ARMADURA == "nivel":
        return de("aco" if nivel >= 8 else "simples")
    if ARMADURA == "melhor":
        try:
            return de("aco" if _paga(p, nivel, de("aco")) else "simples")
        except AR.ArmaInvalida:                                                 # o nível nem tem os pontos
            return de("simples")
    return de(ARMADURA)


def equipamento(p: Persona, nivel: int) -> dict[str, str]:
    a = [x for x in p.armas if x["desde"] <= nivel][-1]
    com = lambda item: f"{item}+{REFINO}" if REFINO and G.regra_de_refino(G._equipamento(item) or {}) else item
    return {k: com(v) for k, v in a.items() if k in ("mainhand", "offhand")} | {k: com(v) for k, v in armadura(p, nivel).items()}


def passivas(ranks: dict[str, int]) -> dict[str, float]:
    out: dict[str, float] = {}
    for s, r in ranks.items():
        for k, v in ((_no_rank(s, r).get("passive") or {}).get("stats") or {}).items():
            out[k] = out.get(k, 0.0) + float(v)
    return out


def personagem(p: Persona, nivel: int) -> CA.Personagem:
    """Os números do personagem no nível (para a conta do dano; o jogo faz a dele)."""
    eq = equipamento(p, nivel)
    pts = AR.cumprir(pontos_de(p, nivel), eq, p.classe)
    atr = {a: 1 + pts.get(a, 0) for a in CA.ATRIBUTOS}
    extras = passivas(comprar(p, nivel)[1])
    for item in eq.values():
        for k, v in ((G._equipamento(item) or {}).get("stats") or {}).items():
            extras[k] = extras.get(k, 0.0) + float(v)
    st = CA.calcular_stats(nivel, atr, extras)
    st["max_health"] = st.get("max_health", 100) * (1 + st.get("max_health_percent", 0) / 100)
    return CA.Personagem(nivel, atr, eq, st)


# --- o kit ------------------------------------------------------------------------------------------------------------

def _no_rank(sid: str, rank: int) -> dict:
    d = CB._json("skill", sid.split(":")[-1])
    v = RK.expand(d)
    return v[max(1, min(rank, len(v))) - 1]


def _formas(sk: dict, familia: str | None, escudo: bool) -> dict:
    """A skill com a forma da arma: a do escudo primeiro (se há escudo na mão), senão a da família."""
    f = sk.get("forms") or {}
    chave = "shield" if escudo and "shield" in f else familia
    if not chave or chave not in f:
        return sk
    out = copy.deepcopy(sk)
    por_id = {e.get("id"): e for e in out.get("events", []) if e.get("id")}
    for caminho, valor in f[chave].items():
        partes = caminho.split(".")
        if partes[0] != "events" or partes[1] not in por_id or any(
                t in caminho for t in ("anim", "fx", "trail", "hold", "attach", "beat", ".tip", "sound")):
            continue
        no = por_id[partes[1]]
        for x in partes[2:-1]:
            no = no.setdefault(x, {})
        if partes[-1] == "+":
            continue                                        # soma de controle: não muda o dano
        no[partes[-1]] = copy.deepcopy(valor)
    return out


def _estados(no, out: set[str]) -> set[str]:
    """Os estados de reação que a skill deixa, onde quer que estejam no JSON."""
    if isinstance(no, dict):
        if no.get("wet_ticks"):
            out.add("oldstories:wet")
        s = no.get("status")
        if isinstance(s, dict) and (s.get("id") in REACOES or s.get("id") == ABERTO):
            out.add(s["id"])
        for v in no.values():
            _estados(v, out)
    elif isinstance(no, list):
        for v in no:
            _estados(v, out)
    return out


def _elementos(no, out: set[str]) -> set[str]:
    if isinstance(no, dict):
        if isinstance(no.get("element"), str) and no.get("react", True):
            out.add(no["element"])
        for v in no.values():
            _elementos(v, out)
    elif isinstance(no, list):
        for v in no:
            _elementos(v, out)
    return out


def fisico(per: CA.Personagem, familia: str | None, secundaria: bool = False) -> float:
    """O dano físico médio de 100% de potência, com a maestria e o crítico."""
    s = per.stats
    mx = s.get("physical_max", 0) + s.get("physical_attack", 0)
    media = mx * (1 + min(95.0, s.get("physical_floor", 40)) / 100.0) / 2
    media *= 1 + s.get(f"damage_{familia}", 0) / 100.0
    return media * (1 + min(75.0, s.get("crit_chance", 0)) / 100.0 * s.get("crit_bonus", 40) / 100.0)


def forca_nas_skills(familia: str) -> float:
    """O que `heavy: 1` vale numa skill com esta arma: o `skill_power` da família, ou o pesado inteiro."""
    return float(G.familia(familia).get("skill_power") or next(
        g for g in G.quadros(familia) if g.indice < 0).potencia_total)


def _combo(e: dict) -> dict:
    """O papel do golpe físico no combo ({"opens"} ou {"finisher"}), onde quer que ele esteja no evento."""
    carga = e.get("carry") or {}
    for no in (e, e.get("strike"), carga.get("pass"), (carga.get("press") or {}).get("strike"), e.get("thrown"),
               (e.get("shoulder") or {}).get("strike")):
        if isinstance(no, dict) and no.get("combo"):
            return no["combo"]
    return {}


def _potencia(golpe: dict, familia: str) -> float:
    base = float(golpe["heavy"]) * forca_nas_skills(familia) if "heavy" in golpe else float(golpe.get("power", 100.0))
    return base * float(golpe.get("power_mul", 1.0))


def _reacoes(per: CA.Personagem) -> dict[tuple[str, str], float]:
    """(estado, elemento) → o dano da reação para este personagem. O Lamaçal não fere: vale pelo que prende."""
    out = {}
    for r in CA.reacoes(CA.Fonte()):
        dano = r.skill.dano(per) if r.skill else 0.0
        out[(r.status, r.elemento)] = max(dano, 0.15 * per.poder)
    return out


def _item_kit(sid: str, sk: dict, slot: int, per: CA.Personagem, familia: str | None, escudo: bool) -> dict | None:
    sk = _formas(sk, familia, escudo)
    nome = sid.split(":")[-1]
    ev = sk.get("events", [])
    fases = sk.get("phases") or {}
    custo = sk.get("cost") or {}
    alvo = sk.get("target") or {}
    cast = fases.get("cast") or {}
    conj = int(cast.get("ticks", 0))
    fisica = any(e.get("type") in ("windup_strike", "dash", "hurl", "leap", "taunt", "state") for e in ev)
    if conj and not fisica and not cast.get("fixed_time"):
        conj = CA.conjuracao(conj, per.stats.get("cast_speed", 0))
    k = {"slot": slot, "id": sid, "mana": float(custo.get("mana", 0)), "stamina": float(custo.get("stamina", 0)),
         "vida": float(custo.get("health_percent", 0)), "recarga": int(sk.get("cooldown_ticks", 0)), "conjuracao": conj}
    por_tipo = {}
    for e in ev:
        por_tipo.setdefault(e.get("type"), e)
    f100 = fisico(per, familia) / 100.0

    def magico() -> float:
        return CA.de_json(sid, sk, 1).dano(per)

    if "windup_strike" in por_tipo:
        e = por_tipo["windup_strike"]
        forma = e.get("shape") or next(g for g in G.quadros(familia) if g.indice < 0).forma
        area = float(e.get("area", 1.0))
        alcance = (abs(forma.get("offset", 0)) + forma.get("radius", 3)) if forma.get("type") == "circle" \
            else forma.get("range", 3.5)
        pot = float(e["shield"]["power"]) if e.get("shield") else _potencia(e, familia)
        if e.get("again"):
            pot *= 2
        corpo = e.get("body") or {}
        if e.get("shield") and not escudo:
            return None
        k.update(tipo="golpe_skill", alcance=round(float(alcance) * area + float(corpo.get("step", 0)) * 0.5, 2),
                 dano=round(pot * f100, 2),
                 travado=max(int(corpo.get("freeze", 0)) + EMENDA, int((e.get("again") or {}).get("delay", 0)) + 1))
    elif "dash" in por_tipo:
        e = por_tipo["dash"]
        d, v = float(e["distance"]), max(0.05, float(e["speed"]))
        carrega = e.get("carry") or {}
        pot = _potencia(e.get("strike") or {}, familia) if (e.get("strike") or {}).get("power", 1) else 0.0
        pot += float((carrega.get("pass") or {}).get("power", 0))
        aperta = (carrega.get("press") or {}).get("strike")
        if aperta:
            pot += float(aperta.get("power", 0)) * 0.5      # só se o caminho acaba numa parede ou num mob grande
        if nome == "bulwark_advance" and not escudo:
            return None
        k.update(tipo="avanco", alcance=round(d + 1.5, 2),
                 dano=round(pot * f100, 2), velocidade=v,
                 travado=int(e.get("delay", 0)) + math.ceil(d / v) + int(e.get("strike_delay", 1)) + EMENDA,
                 porte_max=carrega.get("max_size", ""))
    elif "hurl" in por_tipo:
        e = por_tipo["hurl"]
        k.update(tipo="golpe_skill", alcance=float(e.get("reach", 3.5)), porte_max=e.get("max_size", "medium"),
                 dano=round(float(e["shoulder"]["strike"]["power"]) * f100, 2),
                 travado=int(e.get("throw", 12)) + EMENDA)
    elif "leap" in por_tipo:
        e = por_tipo["leap"]
        raio = float(((e.get("strike") or {}).get("shape") or {}).get("radius", 2.5))
        k.update(tipo="salto", alcance=float(alvo.get("range", 5)), alcance_min=1.5, raio=raio,
                 dano=round(_potencia(e["strike"], familia) * f100, 2), voo=16,
                 travado=16 + int((e.get("body") or {}).get("freeze", 4)) + EMENDA)
    elif "taunt" in por_tipo:
        k.update(tipo="grito", alcance=float(por_tipo["taunt"].get("radius", 10)), dano=0.0)
    elif "state" in por_tipo:
        k.update(tipo="estado", alcance=0.0, dano=0.0)
    elif "blink" in por_tipo:
        k.update(tipo="fuga", alcance=float(por_tipo["blink"].get("distance", 6)), dano=0.0)
    elif "shield" in por_tipo:
        k.update(tipo="defesa", alcance=0.0, dano=0.0)
    elif "swarm" in por_tipo:
        e = por_tipo["swarm"]
        k.update(tipo="enxame", alcance=float(e.get("range", 12)), dano=round(magico(), 2),
                 voo=int(e.get("gap", 2)) * int(e.get("count", 5)) + 8)      # a última seta, que abre, chega por volta disso
    elif "draw_line" in por_tipo:
        k.update(tipo="linha", alcance=float(por_tipo["draw_line"].get("depth_max", 10)), dano=round(magico(), 2),
                 travado=6)
    elif "projectile" in por_tipo:
        e = por_tipo["projectile"]
        if e.get("capture"):
            est = e["capture"].get("burst") or {}
            k.update(tipo="bolha", alcance=float(e["range"]), velocidade=float(e["speed"]),
                     dano=round(CA.valor(est.get("amount", 0), per), 2),
                     porte_max=e["capture"].get("max_size", "medium"))
        elif e.get("arc"):
            k.update(tipo="arco", alcance=float(e["range"]), raio=float(alvo.get("radius", 3)),
                     voo=int(e["arc"]["ticks"][1]), dano=round(_queda(sk, per), 2))
        else:
            k.update(tipo="projetil", alcance=float(e["range"]), velocidade=float(e["speed"]), dano=round(magico(), 2))
    elif "move_zone" in por_tipo and alvo.get("type") == "self":
        ativa = int((fases.get("active") or {}).get("ticks", 10))
        k.update(tipo="onda", alcance=round(float(por_tipo["move_zone"]["speed"]) * ativa, 2), dano=round(magico(), 2))
    elif alvo.get("type") == "ground":
        k.update(tipo="zona", alcance=float(alvo.get("range", 12)), raio=float(alvo.get("radius", 3)),
                 dano=round(magico() * 0.6, 2))                # o mob anda: não fica a duração inteira dentro
    elif "damage" in por_tipo:
        k.update(tipo="area_propria", alcance=float(alvo.get("radius", 3)), dano=round(magico(), 2))
    else:
        return None
    papel = next((c for e in ev if (c := _combo(e))), {})
    if familia is None or not fisica:
        aplica = _estados(ev, set()) | ({ABERTO} if papel.get("opens") else set())
        reage = {st: round(d, 2) for (st, el), d in _reacoes(per).items() if el in _elementos(ev, set())}
        if aplica:
            k["aplica"] = sorted(aplica)
        if reage:
            k["reage"] = reage
    elif papel.get("opens"):
        k["aplica"] = [ABERTO]
    if papel.get("finisher", 1) > 1:
        k["reage"] = {**k.get("reage", {}), **dict.fromkeys(ARREMATA, round(k.get("dano", 0) * (papel["finisher"] - 1), 2))}
    return k


def _queda(sk: dict, per: CA.Personagem) -> float:
    """O estouro da skill em arco, mais um terço do chão em chamas (o mob sai de cima)."""
    est = sum(CA.valor(e.get("amount", 0), per) for e in sk["events"]
              if e.get("type") == "damage" and e.get("phase") == "land" and not e.get("every"))
    chao = sum(CA.valor(e.get("amount", 0), per) * 1.5 for e in sk["events"]
               if e.get("type") == "damage" and e.get("phase") == "land" and e.get("every"))
    return est + chao


def golpe_basico(per: CA.Personagem) -> dict | None:
    """O golpe básico, com o dano de verdade da sequência em 1 s (é com ele que as skills competem)."""
    g = G.kit_golpe(per.equipamento)
    if not g:
        return None
    fam = g["id"].split(":")[-1]
    ritmo = 1 + (per.stats.get("attack_speed", 0) + per.stats.get(f"attack_speed_{fam}", 0)) / 100.0
    g["dano"] = round(G.dps_sequencia(fam) / 100.0 * fisico(per, fam) * JANELA_GOLPE * ritmo, 2)
    return g


def barra(ordem: list[str], ranks: dict[str, int]) -> list[str]:
    """As ativas na ordem em que foram compradas; com mais de 9, saem as de rank mais baixo."""
    ativas = [s for s in dict.fromkeys(ordem) if not _no_rank(s, ranks[s]).get("passive")]
    while len(ativas) > BARRA:
        ativas.remove(min(ativas, key=lambda s: ranks[s]))
    return ativas


def montar(p: Persona, nivel: int, so: str | None = None, sem: tuple[str, ...] = ()) -> dict:
    """O que a luta leva: personagem (pontos, equipamento, build) e kit. `so` deixa só essa fonte de dano no kit
    ("golpe" = só o golpe básico); `sem` tira skills. O que não é dano (Barreira, Piscar, gritos) fica no `so`, para
    medir a skill e não a falta de defesa."""
    ordem, ranks = comprar(p, nivel)
    per = personagem(p, nivel)
    bar = barra(list(ranks), ranks)
    golpe = golpe_basico(per)
    fam = golpe["id"].split(":")[-1] if golpe else None
    kit = [x for i, s in enumerate(bar)
           if (x := _item_kit(s, _no_rank(s, ranks[s]), i, per, fam, bool(golpe and golpe["escudo"])))]
    if golpe:
        kit.append(golpe)
    nome = lambda k: "golpe" if k["tipo"] == "golpe" else k["id"].split(":")[-1]
    if so:
        kit = [k for k in kit if nome(k) == so or k["tipo"] in ("defesa", "fuga", "grito", "estado")]
    if sem:
        kit = [k for k in kit if nome(k) not in sem]
    pts = {a: v - 1 for a, v in per.atributos.items() if v > 1}
    return {"personagem": {"variante": p.id, "pontos": pts, "equipamento": per.equipamento, "desde": 5,
                           "skills": ordem, "barra": bar if p.build else []},
            "kit": kit}


def fontes(p: Persona, nivel: int) -> list[str]:
    """As fontes de dano do kit no nível: skills que ferem e o golpe básico."""
    k = montar(p, nivel)["kit"]
    return ["golpe" if x["tipo"] == "golpe" else x["id"].split(":")[-1] for x in k if x.get("dano", 0) > 0]


# abaixo de quanta vida cada um procura a poção. Ela cura aos poucos: quem sabe jogar bebe antes de precisar; o novato
# lembra tarde e bebe na frente do mob
BEBER = {"novato": 0.4, "medio": 0.6, "bom": 0.6, "oraculo": 0.6}


def cerebro(p: Persona, mob: str, nivel_hab: str, semente: int, ponto="meio", sem: tuple[str, ...] = (),
            **por_cima) -> dict:
    b = CB.bloco(mob, nivel_hab, ponto, p.cerebro["estilo"], semente)
    b["beber"] = BEBER[nivel_hab]
    b.update(p.cerebro)
    b.update(por_cima)
    if nivel_hab == "novato":
        b["combo"] = False                                  # o novato aperta o que está pronto
        b["reserva"] = 0.0
    if sem:
        b["sem"] = list(sem)
    b["persona"] = p.id
    return b


def texto(nivel: int) -> str:
    out = []
    for p in personas().values():
        if not p.serve(nivel):
            continue
        per = personagem(p, nivel)
        _, ranks = comprar(p, nivel)
        out.append(f"\n{p.rotulo} (nível {nivel}): vida {per.stats['max_health']:.0f}, mana {per.mana_max:.0f} "
                   f"(+{per.regen:.1f}/s), stamina {per.stats.get('max_stamina', 0):.0f}, poder {per.poder:.0f}, "
                   f"{', '.join(per.equipamento.values())}")
        out.append("  ranks: " + ", ".join(f"{s.split(':')[-1]} {r}" for s, r in ranks.items()))
        for k in montar(p, nivel)["kit"]:
            extra = {a: b for a, b in k.items() if a in ("aplica", "reage", "porte_max", "alcance_min", "travado") and b}
            out.append(f"  [{k['slot']:2d}] {k['id'].split(':')[-1]:16s} {k['tipo']:12s} alc {k['alcance']:<5} dano "
                       f"{k.get('dano', 0):6.1f}  mana {k.get('mana', 0):3.0f} sta {k.get('stamina', 0):3.0f}  recarga "
                       f"{k['recarga'] / 20:4.1f} s  conj {k['conjuracao']:2d}  {extra or ''}")
    return "\n".join(out)
