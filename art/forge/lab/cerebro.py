"""O cérebro da F4 do lado do Python (docs/LAB_COMBATE.md seção 6): monta o que o Java recebe em cada luta.

- parâmetros do nível, sorteados dentro das faixas de niveis.json (ou nos extremos e no meio, para a sensibilidade);
- o kit da classe, derivado do class/<classe>.json e dos skill/<id>.json (dicas em kits/<classe>.json); a classe
  padrão do laboratório é o Elementalista, que tem o kit básico inteiro na barra (as skills avançadas ficam de fora);
- o personagem de referência (personagens/<classe>.json): pontos gastos e equipamento;
- o conhecimento de quem decorou o mob: o frame data da conta (quadros.py), com o alcance já em centro a centro.

O Java não sorteia faixa: recebe valores. Cada luta fica determinística pela semente, e a sensibilidade é rodar o mesmo
mob com os parâmetros em "favoravel", "meio" e "desfavoravel" (os extremos da faixa).
"""
from __future__ import annotations

import json
import math
import random
from fractions import Fraction
from pathlib import Path

from . import quadros as Q

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]
DADOS = REPO / "src/main/resources/data/oldstories/oldstories"
NIVEIS_ARQ = AQUI / "niveis.json"
NIVEIS = ("novato", "medio", "bom", "oraculo")
ESTILOS = ("kiter", "kite", "colado", "esquivador", "trocador", "punidor", "terreno", "caotico")
PONTOS = ("favoravel", "meio", "desfavoravel")
POINTS_PER_LEVEL = 3
LARGURA_JOGADOR = 0.6


def niveis() -> dict:
    d = json.loads(NIVEIS_ARQ.read_text(encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def parametros(nivel: str, ponto: str | float = "meio", estilo: str = "kiter", semente: int = 1) -> dict:
    """Os parâmetros de um cérebro: ponto = favoravel (lado bom de toda faixa), meio, desfavoravel, um número de 0
    a 1, ou "mc" (cada faixa sorteada pela semente)."""
    faixa = niveis()[nivel]
    rnd = random.Random(semente * 1009 + NIVEIS.index(nivel))
    out: dict = {"nivel": nivel, "memoria": faixa.get("memoria", "aprende"), "estilo": estilo}
    for k, v in faixa.items():
        if not isinstance(v, list):
            continue
        bom, ruim = v
        if ponto == "mc":
            u = rnd.random()
        elif isinstance(ponto, (int, float)):
            u = float(ponto)
        else:
            u = {"favoravel": 0.0, "meio": 0.5, "desfavoravel": 1.0}[ponto]
        out[k] = round(bom + u * (ruim - bom), 4)
    out["ponto"] = ponto if isinstance(ponto, str) else round(float(ponto), 3)
    return out


# --- kit ------------------------------------------------------------------------------------------------------------

# A classe do Guerreiro de referência enquanto a classe de verdade não existe (só do pacote labteste): sem skills, o
# golpe básico vem da arma do personagem (personagens/lab_guerreiro.json).
CLASSE_GUERREIRO = {"name": "Guerreiro (laboratório)", "skill_bar": [], "stats": {"can_dodge": 1}}

def _soma(eventos: list[dict], tipo: str) -> tuple[float, float]:
    """Dano base e por INT dos eventos do tipo (o `power` sai em `_power`)."""
    base = por = 0.0
    for e in eventos:
        if e.get("type") != tipo:
            continue
        a = e.get("amount") or e.get("damage") or {}
        base += float(a.get("base", 0.0))
        per = a.get("per", {})
        por += float(a.get("per_int", per.get("int", 0.0) if isinstance(per, dict) else 0.0))
    return base, por


def _power(eventos: list[dict], tipo: str) -> float:
    """Dano em % do Poder Mágico dos eventos do tipo (as skills da árvore, docs/CLASSES_MAGO.md 3)."""
    return sum(float((e.get("amount") or e.get("damage") or {}).get("power", 0.0))
               for e in eventos if e.get("type") == tipo and isinstance(e.get("amount") or e.get("damage"), dict))


def _json(pasta: str, nome: str) -> dict:
    """O JSON de uma classe ou skill: as variantes do laboratório primeiro, depois as do mod."""
    from . import variantes as V
    if pasta == "class" and nome == "lab_guerreiro":
        return CLASSE_GUERREIRO
    d = V.json_de(pasta, nome)
    return d if d is not None else json.loads((DADOS / pasta / f"{nome}.json").read_text(encoding="utf-8"))


def kit(classe: str = "elementalist") -> list[dict]:
    """O kit derivado do JSON (6.6): o tipo sai dos eventos da skill. Dicas em kits/<classe>.json sobrescrevem."""
    cls = _json("class", classe)
    dicas_arq = AQUI / "kits" / f"{classe}.json"
    dicas = json.loads(dicas_arq.read_text(encoding="utf-8")) if dicas_arq.exists() else {}
    out = []
    for slot, sid in enumerate(cls.get("skill_bar", [])):
        nome = sid.split(":")[-1]
        sk = _json("skill", nome)
        ev = sk.get("events", [])
        tipos = {e.get("type") for e in ev}
        alvo = sk.get("target", {})
        fases = sk.get("phases", {})
        s = {"slot": slot, "id": sid, "mana": float(sk.get("cost", {}).get("mana", 0.0)),
             "recarga": int(sk.get("cooldown_ticks", 0)),
             "conjuracao": int((fases.get("cast") or {}).get("ticks", 0))}
        if "projectile" in tipos:
            p = next(e for e in ev if e.get("type") == "projectile")
            dmg = p.get("damage", {})
            voo = float(p.get("speed", 1.0))
            if fases.get("land") and p.get("arc"):          # em arco: o dano é o estouro da queda
                dmg = next((e.get("amount", {}) for e in ev if e.get("type") == "damage" and e.get("phase") == "land"), dmg)
                voo = round(float(p.get("range", 6.0)) / int(p["arc"]["ticks"][1]), 2)
            s.update(tipo="projetil", alcance=float(p.get("range", 6.0)), dano=float(dmg.get("base", 0.0)),
                     por_int=float(dmg.get("per_int", 0.0)), power=float(dmg.get("power", 0.0)),
                     velocidade=voo)
        elif "move_zone" in tipos and alvo.get("type") == "self" and "damage" in tipos:
            # a zona que nasce em quem conjura e anda reto (o Tremor): uma onda no chão, mirada pela direção do olhar
            mz = next(e for e in ev if e.get("type") == "move_zone")
            ativa = int((fases.get("active") or {}).get("ticks", 10))
            base, por = _soma(ev, "damage")
            s.update(tipo="onda", alcance=round(float(mz.get("speed", 1.0)) * ativa, 2), dano=base, por_int=por,
                     power=_power(ev, "damage"))
        elif "shield" in tipos:
            s.update(tipo="defesa", alcance=0.0, dano=0.0, por_int=0.0)
        elif "damage" in tipos:
            base, por = _soma(ev, "damage")
            s.update(tipo="area_propria" if alvo.get("type") == "self" else "area",
                     alcance=float(alvo.get("radius", 3.0)), dano=base, por_int=por, power=_power(ev, "damage"))
        else:
            s.update(tipo="controle", alcance=float(alvo.get("radius", 3.0)), dano=0.0, por_int=0.0)
        s.update(dicas.get(nome, {}))
        out.append(s)
    return out


# --- personagem -----------------------------------------------------------------------------------------------------

def _referencia(classe: str) -> dict:
    arq = AQUI / "personagens" / f"{classe}.json"
    if not arq.exists():
        arq = AQUI / "personagens" / "elementalist.json"     # as classes de variante do laboratório
    return json.loads(arq.read_text(encoding="utf-8"))


def pontos_de(nivel_mob: int, classe: str = "elementalist", variante: str = "referencia") -> dict[str, int]:
    """Os pontos do nível repartidos pelas frações da variante, sem olhar o equipamento."""
    frac = {k: Fraction(v) for k, v in _referencia(classe)["variantes"][variante].items()}
    total = POINTS_PER_LEVEL * max(0, nivel_mob - 1)
    pontos = {}
    resto = total
    chaves = list(frac)
    for i, k in enumerate(chaves):
        n = resto if i == len(chaves) - 1 else min(resto, math.ceil(total * frac[k]))
        pontos[k] = n
        resto -= n
    return {k: v for k, v in pontos.items() if v > 0}


def personagem(nivel_mob: int, classe: str = "elementalist", variante: str = "referencia", arma=None) -> dict:
    """O personagem de referência. `arma` (armas.Arma) troca as duas mãos pelas dela e mantém o resto. Os pontos já
    saem com os requisitos do equipamento pagos (armas.cumprir)."""
    from . import armas as AR
    pontos = pontos_de(nivel_mob, classe, variante)
    equip = {}
    for e in _referencia(classe).get("equipamento", []):
        if "variantes" in e and variante not in e["variantes"]:
            continue
        if 1 + pontos.get("intelligence", 0) >= e.get("intelligence_min", 0):
            equip[e["slot"]] = e["item"]
    if arma is not None:
        equip = {k: v for k, v in equip.items() if k not in ("mainhand", "offhand")} | arma.equipamento()
    return {"variante": variante, "pontos": AR.cumprir(pontos, equip, classe), "equipamento": equip}


def kit_completo(classe: str, nivel_mob: int, variante: str = "referencia", arma=None) -> list[dict]:
    """O kit das skills da barra mais, se o personagem leva arma de corpo a corpo, o golpe básico dela
    (golpes.kit_golpe: a família, o alcance, o compromisso do primeiro golpe, a carga do pesado, o escudo)."""
    from . import golpes as G
    out = kit(classe)
    g = G.kit_golpe(personagem(nivel_mob, classe, variante, arma)["equipamento"])
    if g:
        out.append(g)
    return out


# --- conhecimento ---------------------------------------------------------------------------------------------------

def conhecimento(mob: str) -> dict:
    """O frame data que o jogador que decorou o mob conhece: tick de cada impacto e alcance centro a centro (o da
    conta é borda a borda, com o avanço da investida). Só os golpes que a conta mede no chão (os outros, ele aprende)."""
    f = Q.ficha(mob)
    out: dict = {}
    for g in f.golpes:
        if g.origem != "ataque" or not g.impactos:
            continue
        imps = []
        for i in g.impactos:
            alcance = i.alcance + f.largura / 2 + LARGURA_JOGADOR / 2
            if i.aoe:
                alcance = max(alcance, i.alcance)
            imps.append({"t": i.tick, "alcance": round(alcance, 2)})
        out[g.nome] = imps
    return out


def bloco(mob: str, nivel: str, ponto: str | float = "meio", estilo: str = "kiter", semente: int = 1,
          previo: dict | None = None) -> dict:
    """O bloco 'cerebro' de uma luta."""
    c = parametros(nivel, ponto, estilo, semente)
    if c["memoria"] in ("decorou", "oraculo"):
        c["conhecimento"] = conhecimento(mob)
    elif c["memoria"] == "aprende" and previo:
        c["previo"] = previo
    return c
