"""Os golpes do jogador no laboratório (docs/COMBATE_CORPO_A_CORPO.md seção 11; docs/LAB_COMBATE.md 3.2 e 6.9).

Lê as famílias de arma (data/oldstories/oldstories/weapon_family/*.json, as mesmas que o jogo lê) e monta, para cada
golpe, os quadros no formato do laboratório: preparo, ativo, recuperação, de que tick da recuperação a esquiva
cancela, a forma e o alcance. Com isso:

- as razões de DPS (5.1): a potência por tick do ciclo da sequência de cada família, contra a da espada (a régua),
  comparadas com o `dps_ratio` do JSON. Fora de ±10%: aviso (camada 0, a conta);
- a janela do corpo a corpo (6.9, agora com golpe de verdade): depois de cada golpe do mob, quantos ticks ele fica
  parado (recuperação + pausa) e quantos golpes de cada família cabem ali, chegando do alcance do impacto.

Sem velocidade de ataque, sem maestria e sem a faixa de dano (que é a mesma para todas as famílias do mesmo tier): a
razão é só da forma do golpe. O efeito da arma (sangramento, atordoar...) e o alcance compensam o resto e ficam para o
lote.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "src/main/resources/data/oldstories/oldstories"
FAMILIAS = DATA / "weapon_family"
REGUA = "sword"
TOLERANCIA = 0.10


@dataclass
class GolpeJogador:
    familia: str
    indice: int                 # posição na sequência; -1 = o pesado
    nome: str
    preparo: int
    ativo: int
    recuperacao: int
    potencia: float             # % do dano físico (mão principal)
    secundaria: float           # % da mão secundária (adagas duplas), 0 sem ela
    forma: dict
    cancela: int                # tick da recuperação a partir do qual a esquiva cancela
    acertos: int                # "strikes": acertos no ativo (a katar pesada: 3)

    @property
    def ciclo(self) -> int:
        return self.preparo + self.ativo + self.recuperacao

    @property
    def compromisso(self) -> int:
        """Ticks do clique até a esquiva poder sair de novo (preparo + ativo + cancel_at)."""
        return self.preparo + self.ativo + self.cancela

    @property
    def alcance(self) -> float:
        f = self.forma
        if f.get("type") == "circle":
            return abs(f.get("offset", 0.0)) + f.get("radius", 2.0)
        return f.get("range", 3.0)

    @property
    def potencia_total(self) -> float:
        return self.potencia * self.acertos + self.secundaria


def _regras() -> dict:
    """melee_rules/default.json (o cancelamento padrão da recuperação vem de lá)."""
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parents[3] / "src/main/resources/data/oldstories/oldstories/melee_rules/default.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _golpe(familia: str, indice: int, m: dict) -> GolpeJogador:
    rec = int(m["recover"])
    cancel = m.get("cancel_at", -1)
    padrao = _regras().get("cancel", {}).get("recover_from", 0)
    cancela = min(int(padrao), rec) if cancel is None or cancel < 0 else min(int(cancel), rec)
    off = m.get("offhand")
    return GolpeJogador(familia, indice, m.get("name", ""), int(m["windup"]), int(m["active"]), rec,
                        float(m.get("power", 100.0)), float(off.get("power", 35.0)) if off else 0.0,
                        m.get("shape", {}), cancela, int(m.get("strikes", 1)))


def familia(nome: str) -> dict:
    return json.loads((FAMILIAS / f"{nome}.json").read_text(encoding="utf-8"))


def familias() -> list[str]:
    return sorted(p.stem for p in FAMILIAS.glob("*.json"))


def quadros(nome: str) -> list[GolpeJogador]:
    """A sequência e o pesado (o último da lista)."""
    d = familia(nome)
    out = [_golpe(nome, i, m) for i, m in enumerate(d["combo"])]
    out.append(_golpe(nome, -1, d["heavy"]))
    return out


def dps_sequencia(nome: str) -> float:
    """Potência por tick da sequência leve inteira, em loop (o clique sem parar)."""
    seq = [g for g in quadros(nome) if g.indice >= 0]
    return sum(g.potencia_total for g in seq) / sum(g.ciclo for g in seq)


def razoes() -> list[dict]:
    """A razão de DPS de cada família contra a régua, ao lado do alvo do JSON."""
    regua = dps_sequencia(REGUA)
    out = []
    for nome in familias():
        alvo = float(familia(nome).get("dps_ratio", 1.0))
        r = dps_sequencia(nome) / regua
        out.append({"familia": nome, "razao": round(r, 3), "alvo": alvo,
                    "desvio": round(r / alvo - 1.0, 3), "fora": abs(r / alvo - 1.0) > TOLERANCIA})
    return out


def avisos() -> list[str]:
    """As linhas de aviso da camada 0 (o que o `forge check` e o `lab golpes` mostram)."""
    out = []
    for r in razoes():
        if r["fora"]:
            out.append(f"{r['familia']}: DPS da sequência {r['razao']:.2f}× a espada, alvo {r['alvo']:.2f}× "
                       f"({r['desvio'] * 100:+.0f}%; a tolerância é ±{TOLERANCIA * 100:.0f}%)")
    return out


# --- a janela do corpo a corpo (6.9) ----------------------------------------------------------------------------------

ANDAR = 0.215          # blocos por tick andando (4,3 b/s)


def janela(mob: str) -> list[dict]:
    """Depois de cada golpe do mob: os ticks em que ele não ameaça e quantos golpes de cada família cabem.

    O jogador está no alcance do impacto (ele acabou de esquivar ou bloquear ali): se a arma alcança menos, gasta o
    caminho até o alcance dela. O primeiro golpe da sequência só vale se o ativo acabar dentro da janela; cada golpe
    seguinte, o ciclo inteiro dele.
    """
    from . import quadros as Q
    f = Q.ficha(mob)
    out = []
    for g in f.golpes:
        if not g.impactos or not g.geometrico:
            continue
        parado = g.recuperacao + g.recarga_global
        gap = max((i.alcance for i in g.impactos), default=1.0)
        cabe = {}
        for nome in familias():
            seq = [x for x in quadros(nome) if x.indice >= 0]
            chegar = max(0.0, gap - (seq[0].alcance - f.largura * 0.5)) / ANDAR
            t = chegar
            n = 0
            for x in seq * 4:
                fim = t + x.preparo + x.ativo
                if fim > parado:
                    break
                n += 1
                t += x.ciclo
            cabe[nome] = n
        out.append({"golpe": g.nome, "parado": parado, "gap": round(gap, 2), "cabe": cabe})
    return out


def texto() -> str:
    linhas = ["Golpes do jogador (quadros: preparo/ativo/recuperação, cancela, potência, alcance):"]
    for nome in familias():
        linhas.append(f"  {nome}:")
        for g in quadros(nome):
            tag = "pesado" if g.indice < 0 else f"L{g.indice + 1}"
            sec = f" + {g.secundaria:.0f}%" if g.secundaria else ""
            mult = f" × {g.acertos}" if g.acertos > 1 else ""
            linhas.append(f"    {tag:6s} {g.preparo:2d}/{g.ativo:2d}/{g.recuperacao:2d}  cancela em {g.cancela:2d}  "
                          f"{g.potencia:.0f}%{mult}{sec}  {g.forma.get('type', 'arc')} {g.alcance:.1f}  {g.nome}")
    linhas.append("")
    linhas.append("Razão de DPS da sequência contra a espada (alvo do JSON, tolerância ±10%):")
    for r in razoes():
        marca = "  << fora" if r["fora"] else ""
        linhas.append(f"  {r['familia']:13s} {r['razao']:.2f}  (alvo {r['alvo']:.2f}, {r['desvio'] * 100:+.0f}%){marca}")
    return "\n".join(linhas)


# --- o kit do cérebro -------------------------------------------------------------------------------------------------

def _equipamento(item: str) -> dict | None:
    """O JSON do equipamento. `oldstories:iron_mace+7` vem com os números do refino (Equipment.stat no jogo)."""
    item, _, refino = item.partition("+")
    ns, nome = item.split(":") if ":" in item else ("oldstories", item)
    p = REPO / "src/main/resources/data" / ns / "oldstories" / "equipment" / f"{nome}.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    regra = regra_de_refino(d) if d and refino else None
    if regra:
        vezes = 1 + sum(s["gain"] for s in regra["steps"][:int(refino)]) / 100
        d["stats"] = {k: v if k not in regra["stats"] else 100 - (100 - v) / vezes if k == "block" else v * vezes for k, v in d["stats"].items()}
    return d


def regra_de_refino(d: dict) -> dict | None:
    """A regra de `oldstories/refine/` que alcança o equipamento: o mesmo teste do RefineRules.of."""
    for p in sorted((REPO / "src/main/resources/data/oldstories/oldstories/refine").glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        if r.get("min_tier", 0) <= d.get("tier", 0) <= r["max_tier"] and set(r["stats"]) & set(d.get("stats", {})):
            return r
    return None


def kit_golpe(equipamento: dict) -> dict | None:
    """A linha do kit do cérebro para o golpe básico, pela arma da mão principal do personagem:
    {"slot": -1, "tipo": "golpe", "familia", "alcance", "conjuracao" (o compromisso do primeiro golpe), "recarga"
    (a carga do pesado), "escudo"}."""
    main = equipamento.get("mainhand")
    eq = _equipamento(main) if main else None
    if not eq or not eq.get("family") or eq.get("type", "weapon") != "weapon":
        return None
    fam = eq["family"].split(":")[-1]
    if not (FAMILIAS / f"{fam}.json").exists():
        return None
    off = equipamento.get("offhand")
    off_eq = _equipamento(off) if off else None
    if fam == "dagger" and off_eq and off_eq.get("family", "").split(":")[-1] == "dagger":
        fam = "dual_daggers"
    d = familia(fam)
    seq = quadros(fam)
    escudo = bool(off_eq and (off_eq.get("type") == "shield" or off_eq.get("family") == "shield")
                  and int(d.get("hands", 1)) < 2)
    return {"slot": -1, "tipo": "golpe", "id": f"oldstories:{fam}", "alcance": seq[0].alcance,
            "dano": seq[0].potencia, "conjuracao": seq[0].compromisso, "recarga": int(d.get("charge_ticks", 12)),
            "escudo": escudo}
