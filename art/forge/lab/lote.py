"""O lote da F3 (docs/LAB_COMBATE.md 5.2): monta a lista de lutas, roda no servidor de laboratório e espera.

Uma luta = mob × arena × bot × semente. O lote vai para out/lab/lotes/<nome>.json; o servidor grava cada luta em
out/lab/lutas/<nome>/<id>.json.gz e uma linha por luta em fim.jsonl.

Regras da montagem:
- o nível do personagem é o do mob (personagem de referência provisório, o mesmo da conta);
- mob dormente (acorda por proximidade) nasce dentro do alcance de acordar, para o bot inerte também ter luta;
- a duração máxima vem do patamar (o dobro do teto do contrato para o comum, 2 a 5 min para os outros).
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path

from . import arenas as A
from . import contrato as K
from . import quadros as Q

LAB = Path(__file__).resolve().parents[1] / "out" / "lab"
LOTES = LAB / "lotes"
LUTAS = LAB / "lutas"
BOTS = ("inerte", "parado", "fujao", "andarilho")
MAX_S = {"comum": 90, "elite": 120, "mini-boss": 180, "boss": 300}


@dataclass
class Luta:
    id: str
    mob: str
    arena: str
    bot: str
    semente: int
    max_ticks: int
    nivel: int
    dist: float = 0.0
    mobs: int = 1
    modo: str = "estatistico"
    extra: dict | None = None       # F4: cerebro, kit, personagem
    classe: str = "mage"

    def json(self) -> dict:
        d = {"id": self.id, "mob": f"oldstories:{self.mob}", "arena": self.arena, "bot": self.bot,
             "semente": self.semente, "max_ticks": self.max_ticks, "classe": f"oldstories:{self.classe}",
             "nivel": self.nivel, "mobs": self.mobs, "dist": self.dist, "modo": self.modo}
        if self.extra:
            d.update(self.extra)
        return d


def _dist(f: Q.Ficha) -> float:
    """O encontro é o jogador chegando no mob: dormente nasce dentro do alcance de acordar, e neutro (com
    temperamento) dentro do alcance do aviso. Os outros, no ponto da arena (14 blocos do bot)."""
    dormente = (f.dados.get("model") or {}).get("dormant")
    if dormente is not None:
        return max(2.5, min(8.0, float(dormente.get("wake_range", 9.0)) - 1.5))
    temperamento = f.dados.get("temperament")
    if temperamento is not None:
        return max(2.5, min(8.0, float(temperamento.get("warn_range", 6.0)) - 1.0))
    return 0.0


def montar(nome: str, mobs: list[str] | None = None, arenas: list[str] | None = None,
           bots: list[str] | None = None, sementes: int = 5, paralelo: int = 32, modo: str = "estatistico",
           max_s: float | None = None) -> Path:
    mobs = mobs or Q.todos()
    arenas = arenas or A.ids()
    bots = bots or list(BOTS)
    lutas: list[Luta] = []
    for m in mobs:
        f = Q.ficha(m)
        patamar = K.carregar(m).patamar
        segundos = max_s or MAX_S.get(patamar, 120)
        for ar in arenas:
            for b in bots:
                for s in range(1, sementes + 1):
                    lutas.append(Luta(f"{m}.{ar}.{b}.s{s}", m, ar, b, s, int(segundos * 20), max(1, f.nivel),
                                      _dist(f), modo=modo))
    LOTES.mkdir(parents=True, exist_ok=True)
    arq = LOTES / f"{nome}.json"
    arq.write_text(json.dumps({"nome": nome, "paralelo": paralelo, "lutas": [l.json() for l in lutas]},
                              ensure_ascii=False), encoding="utf-8")
    return arq


def _lutas_f4(mobs, arenas, niveis, estilos, pontos, sementes, inerte, variante, max_s, dist, classe,
              com_classe: bool, arma=None) -> list[Luta]:
    """As lutas de uma classe. Com várias classes no lote, a classe entra no id (<mob>.<arena>.<classe>.<bot>)."""
    from . import cerebro as C
    kit = C.kit(classe)
    lutas: list[Luta] = []
    pre = f"{classe}." if com_classe else ""
    for m in mobs:
        f = Q.ficha(m)
        patamar = K.carregar(m).patamar
        segundos = max_s or MAX_S.get(patamar, 120)
        nivel_mob = max(1, f.nivel)
        base = {"kit": C.kit_completo(classe, nivel_mob, variante, arma),
                "personagem": C.personagem(nivel_mob, classe, variante, arma)}
        d = _dist(f) if dist is None else dist
        for ar in arenas:
            for s in range(1, sementes + 1):
                if inerte:
                    lutas.append(Luta(f"{m}.{ar}.{pre}inerte.s{s}", m, ar, "inerte", s, int(segundos * 20),
                                      nivel_mob, d, extra=base, classe=classe))
                for nv in niveis:
                    for es in estilos:
                        for pt in (["meio"] if nv == "oraculo" else pontos):
                            c = C.bloco(m, nv, pt, es, s)
                            lutas.append(Luta(f"{m}.{ar}.{pre}{nv}-{es}-{pt}.s{s}", m, ar, "cerebro", s,
                                              int(segundos * 20), nivel_mob, d, extra=dict(base, cerebro=c),
                                              classe=classe))
    return lutas


def montar_f4(nome: str, mobs: list[str] | None = None, arenas: list[str] | None = None,
              niveis: list[str] | None = None, estilos: list[str] | None = None, pontos: list[str] | None = None,
              sementes: int = 5, inerte: bool = True, variante: str = "referencia", paralelo: int = 32,
              max_s: float | None = None, dist: float | None = None, autoconsistencia: int = 0,
              classe: str = "elementalist", classes: list[str] | None = None, arma=None) -> Path:
    """O lote da F4: mob × arena × (nível, estilo, ponto da faixa) × semente, mais o bot inerte (a base da ordem dos
    níveis). Toda luta leva o kit e o personagem de referência; o bot com cérebro leva os parâmetros já sorteados.
    O oráculo não tem faixa: roda só no "meio". Id: <mob>.<arena>.<nivel>-<estilo>-<ponto>.s<n>."""
    from . import cerebro as C
    mobs = mobs or Q.todos()
    arenas = arenas or ["plano"]
    niveis = niveis or ["novato", "medio", "bom", "oraculo"]
    estilos = estilos or ["kiter"]
    pontos = pontos or ["meio"]
    lutas: list[Luta] = []
    for classe in classes or [classe]:
        lutas += _lutas_f4(mobs, arenas, niveis, estilos, pontos, sementes, inerte, variante, max_s, dist, classe,
                           com_classe=bool(classes), arma=arma)
    if autoconsistencia:
        classe = (classes or [classe])[0]
        kit = C.kit(classe)
        # o lab_golpe: o novato colado (esquiva assim que reage) contra um golpe em área de preparo fixo, nos três
        # pontos da faixa, com muitas sementes (cada luta dá ~15 esquivas)
        f = Q.ficha("lab_golpe")
        base = {"kit": C.kit_completo(classe, max(1, f.nivel), variante, arma),
                "personagem": C.personagem(max(1, f.nivel), classe, variante, arma)}
        for pt in ("favoravel", "meio", "desfavoravel"):
            for s in range(1, autoconsistencia + 1):
                c = C.bloco("lab_golpe", "novato", pt, "colado", s)
                lutas.append(Luta(f"lab_golpe.plano.novato-colado-{pt}.s{s}", "lab_golpe", "plano", "cerebro", s,
                                  60 * 20, max(1, f.nivel), 2.5, extra=dict(base, cerebro=c), classe=classe))
    LOTES.mkdir(parents=True, exist_ok=True)
    arq = LOTES / f"{nome}.json"
    arq.write_text(json.dumps({"nome": nome, "paralelo": paralelo, "lutas": [l.json() for l in lutas]},
                              ensure_ascii=False), encoding="utf-8")
    return arq


def montar_armas(nome: str, mobs: list[str], armas: list, niveis: list[str], estilos: list[str],
                 sementes: int = 2, paralelo: int = 32, classe: str = "lab_guerreiro",
                 variante: str = "referencia") -> Path:
    """O lote das armas (COMBATE_CORPO_A_CORPO 15.7): o mesmo personagem com cada arma (armas.Arma) × mob × nível ×
    estilo × semente, só o golpe básico. Id: <arma>.<mob>.<arena>.<nivel>-<estilo>-meio.s<n>. Mob de nível baixo demais
    para o requisito da arma fica fora, com aviso. Os números de cada arma no dia do lote vão para
    out/lab/armas/<lote>.json, que o relatório lê (o JSON do item pode mudar depois)."""
    from . import armas as AR
    from . import cerebro as C
    lutas: list[Luta] = []
    fichas: dict = {}
    for a in armas:
        fichas[a.rotulo] = dict(a.json(), pontos_movidos={}, fora={})
        for m in mobs:
            nivel_mob = max(1, Q.ficha(m).nivel)
            try:
                pontos = C.personagem(nivel_mob, classe, variante, a)["pontos"]
            except AR.ArmaInvalida as e:
                fichas[a.rotulo]["fora"][m] = str(e)
                print(f"  aviso lab: {a.rotulo} fica sem {m} (nível {nivel_mob}): {e}")
                continue
            if pontos != C.pontos_de(nivel_mob, classe, variante):
                fichas[a.rotulo]["pontos_movidos"][m] = pontos
            for l in _lutas_f4([m], ["plano"], niveis, estilos, ["meio"], sementes, False, variante, None, None,
                               classe, com_classe=False, arma=a):
                l.id = f"{a.rotulo}.{l.id}"
                lutas.append(l)
    if not lutas:
        raise AR.ArmaInvalida("nenhuma luta sobrou para o lote")
    LOTES.mkdir(parents=True, exist_ok=True)
    arq = LOTES / f"{nome}.json"
    arq.write_text(json.dumps({"nome": nome, "paralelo": paralelo, "lutas": [l.json() for l in lutas]},
                              ensure_ascii=False), encoding="utf-8")
    (LAB / "armas").mkdir(parents=True, exist_ok=True)
    (LAB / "armas" / f"{nome}.json").write_text(json.dumps(fichas, ensure_ascii=False, indent=1), encoding="utf-8")
    return arq


def rodar(nome: str, espera_s: float = 4 * 3600, progresso: bool = True, desligar: bool = True) -> dict:
    """Liga o servidor (ou usa um já ligado), roda o lote e espera acabar. Devolve o tempo e a contagem."""
    from . import servidor as S
    A.escrever()
    total = len(json.loads((LOTES / f"{nome}.json").read_text(encoding="utf-8"))["lutas"])
    sv = S.ServidorLab()
    t0 = time.time()
    sv.ligar()
    t_ligou = time.time()
    ultimo = ""
    try:
        resp = sv.cmd(f"lab lote {nome}")
        if "não" in resp or "erro" in resp:
            raise RuntimeError(resp)
        fim = time.time() + espera_s
        mudou = time.time()
        anterior = None
        while time.time() < fim:
            estado = sv.cmd("lab estado")
            if re.search(rf"\b{re.escape(nome)}:? {total}/{total}\b", estado):      # o texto em volta muda com a língua do servidor
                break
            if estado != anterior:
                anterior, mudou = estado, time.time()
            elif time.time() - mudou > 300:
                # nada andou em 5 minutos (o relógio acelerado faz dezenas de lutas por minuto): servidor travado
                raise RuntimeError(f"o lote parou: '{estado.strip()}' há 5 min; veja {sv.log}")
            if progresso and estado != ultimo:
                parte = estado.split("lote ", 1)[-1]
                print(f"  {time.time() - t0:6.0f} s  {parte}", flush=True)
                ultimo = estado
            time.sleep(5.0)
        else:
            raise TimeoutError("o lote não terminou a tempo")
    finally:
        if desligar:
            sv.desligar()
    return {"segundos_ligar": t_ligou - t0, "segundos_lote": time.time() - t_ligou, "lutas": total}


def fins(nome: str) -> list[dict]:
    arq = LUTAS / nome / "fim.jsonl"
    if not arq.exists():
        return []
    return [json.loads(l) for l in arq.read_text(encoding="utf-8").splitlines() if l.strip()]


def determinismo(mob: str, arena: str = "plano", bot: str = "parado", semente: int = 1, vezes: int = 2,
                 max_s: float = 60.0) -> tuple[bool, str]:
    """Portão da F3 (5.7): a mesma luta em modo replay, na mesma vaga, N vezes; a telemetria tem de ser idêntica
    (fora o id, o relógio do mundo e o tempo de parede). Devolve (igual, explicação da primeira diferença)."""
    f = Q.ficha(mob)
    nome = f"det-{mob}-{arena}-{bot}-s{semente}"
    lutas = [Luta(f"{nome}.{i}", mob, arena, bot, semente, int(max_s * 20), max(1, f.nivel), _dist(f),
                  modo="replay") for i in range(vezes)]
    LOTES.mkdir(parents=True, exist_ok=True)
    corpo = [dict(l.json(), vaga=0) for l in lutas]
    (LOTES / f"{nome}.json").write_text(json.dumps({"nome": nome, "paralelo": 1, "lutas": corpo}), encoding="utf-8")
    rodar(nome, progresso=False)
    from .metricas import ler
    dados = [ler(LUTAS / nome / f"{l.id}.json.gz") for l in lutas]
    for d in dados:
        d["cabecalho"].pop("id"), d["cabecalho"].pop("t0")
        d["fim"].pop("id"), d["fim"].pop("ms"), d["fim"].pop("arquivo")
    a = dados[0]
    for i, b in enumerate(dados[1:], 1):
        if a == b:
            continue
        for chave in ("cabecalho", "bot", "mobs", "eventos", "fim"):
            if a[chave] != b[chave]:
                if chave == "bot":
                    k = next(k for k, (x, y) in enumerate(zip(a["bot"], b["bot"])) if x != y)
                    return False, f"passada {i}: o bot diverge no tick {k}: {a['bot'][k]} × {b['bot'][k]}"
                if chave == "eventos":
                    k = next((k for k, (x, y) in enumerate(zip(a["eventos"], b["eventos"])) if x != y),
                             min(len(a["eventos"]), len(b["eventos"])))
                    x = a["eventos"][k] if k < len(a["eventos"]) else None
                    y = b["eventos"][k] if k < len(b["eventos"]) else None
                    return False, f"passada {i}: evento {k} diverge: {x} × {y}"
                return False, f"passada {i}: '{chave}' diverge"
    return True, f"{vezes} passadas idênticas ({len(a['bot'])} ticks, {len(a['eventos'])} eventos)"


def paralelo_igual(mob: str, arena: str = "plano", bot: str = "parado", semente: int = 1, copias: int = 6,
                   max_s: float = 60.0) -> tuple[bool, str]:
    """A mesma luta em várias vagas ao mesmo tempo (modo estatístico): sai igual? Se sim, toda luta do lote pode
    ser revista no jogo (/lab rever) e o modo estatístico não precisa de luta sozinha para valer."""
    f = Q.ficha(mob)
    nome = f"par-{mob}-{arena}-{bot}-s{semente}"
    lutas = [Luta(f"{nome}.{i}", mob, arena, bot, semente, int(max_s * 20), max(1, f.nivel), _dist(f))
             for i in range(copias)]
    LOTES.mkdir(parents=True, exist_ok=True)
    (LOTES / f"{nome}.json").write_text(json.dumps({"nome": nome, "paralelo": copias,
                                                     "lutas": [l.json() for l in lutas]}), encoding="utf-8")
    rodar(nome, progresso=False)
    from .metricas import ler
    dados = [ler(LUTAS / nome / f"{l.id}.json.gz") for l in lutas]
    vagas = [d["cabecalho"]["vaga"] for d in dados]
    for d in dados:
        for k in ("id", "t0", "vaga", "origem"):
            d["cabecalho"].pop(k)
        for k in ("id", "ms", "arquivo", "vaga"):
            d["fim"].pop(k)
    iguais = sum(1 for d in dados[1:] if d == dados[0])
    if iguais == copias - 1:
        return True, f"{copias} cópias em paralelo idênticas (vagas {vagas})"
    difs = []
    for i, d in enumerate(dados[1:], 1):
        if d != dados[0]:
            k = next((k for k, (x, y) in enumerate(zip(dados[0]["bot"], d["bot"])) if x != y), None)
            difs.append(f"cópia {i} (vaga {vagas[i]}): bot diverge no tick {k}")
    return False, "; ".join(difs)
