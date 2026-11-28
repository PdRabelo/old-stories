"""O arco como unidade de trabalho do /quest (Q4, docs/HISTORIA_MODELO.md seções 10 e 12).

- `interface(h, arco)`: o que o arco lê de fora e o que entrega para fora, derivado dos YAML.
- `h19(h)`: confere a interface declarada no arco.yaml (`consome`, `produz`, `npcs`, `gancho`) contra a derivada.
  É o contrato que o usuário aprovou na ficha: o arco novo só se pendura no que declarou.
- `ficha(h, cat, arco)`: a ficha derivada em markdown (o que o YAML diz de verdade), para comparar com a ficha
  aprovada antes de mostrar.
- `caminhos(h, cat, arco)`: roteiros que jogam o arco inteiro no motor (um por opção de escolha), para virar
  `historia/roteiros/<arco>_*.yaml`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import condicoes as C
from .canone import fatos_de_quest
from .carregar import Historia, Quest
from .catalogo import Catalogo
from .problemas import AVISO, ERRO, Problema
from .verificar import nivel_minimo, nos_de_quest, produtores


# --------------------------------------------------------------------------------------------- interface

def quests_do_arco(h: Historia, arco: str) -> list[Quest]:
    return [q for q in h.quests.values() if q.arco == arco]


def _conds_da_quest(q: Quest) -> list:
    out = list(q.requer)
    for _, _, no in nos_de_quest(q):
        for o in no.opcoes:
            out += o.quando
    return out


def _efeitos_da_quest(q: Quest) -> list:
    out = list(q.recompensas)
    if q.escolha:
        for o in q.escolha.opcoes.values():
            out += o.efeitos
    if q.oferta:
        out += q.oferta.ao_aceitar
    for _, _, no in nos_de_quest(q):
        for o in no.opcoes:
            out += o.efeitos
    return out


def produz_da_quest(q: Quest) -> set[str]:
    out = {f"quest:{q.id}"} | set(fatos_de_quest(q))
    for e in _efeitos_da_quest(q):
        if k := C.chave_de_efeito(e):
            out.add(k)
    return out


def le_da_quest(q: Quest) -> set[str]:
    return {k for a in C.atomos(_conds_da_quest(q)) if (k := C.chave_de_atomo(a))}


def npcs_da_quest(q: Quest) -> set[str]:
    out = {x for x in (q.oferece, q.entrega) if x}
    for o in q.objetivos:
        if o.tipo == "falar":
            out.add(o.alvo)
        if o.tipo == "entregar" and o.para:
            out.add(o.para)
    return out


def _lido_fora(h: Historia, arco: str) -> dict:
    """fato -> [quem fora do arco lê] (quests de outros arcos e NPCs)."""
    out: dict = {}
    for q in h.quests.values():
        if q.arco != arco:
            for k in le_da_quest(q):
                out.setdefault(k, []).append(f"quest:{q.id}")
    for n in h.npcs.values():
        conds = list(n.visivel_quando)
        for quando, _ in n.entradas:
            conds += quando
        for no in n.nos.values():
            for o in no.opcoes:
                conds += o.quando
        for a in C.atomos(conds):
            if k := C.chave_de_atomo(a):
                out.setdefault(k, []).append(f"npc:{n.id}")
    return {k: sorted(set(v)) for k, v in out.items()}


@dataclass
class Interface:
    arco: str
    quests: list = field(default_factory=list)
    consome: dict = field(default_factory=dict)     # fato de fora -> [quests do arco que leem]
    produz: set = field(default_factory=set)        # tudo o que o arco produz
    usado_fora: dict = field(default_factory=dict)  # fato do arco -> [quem fora lê] (fora = outro arco ou NPC de fora)
    npcs: set = field(default_factory=set)


def interface(h: Historia, arco: str) -> Interface:
    qs = quests_do_arco(h, arco)
    it = Interface(arco, quests=[q.id for q in qs])
    for q in qs:
        it.produz |= produz_da_quest(q)
        it.npcs |= npcs_da_quest(q)
    for q in qs:
        for k in le_da_quest(q):
            if k not in it.produz:
                it.consome.setdefault(k, []).append(q.id)
    # os NPCs do próprio arco (os que ele usa e os que o arco.yaml lista) leem o arco por dentro
    casa = {f"npc:{n}" for n in it.npcs | {str(x) for x in (h.arcos.get(arco) or {}).get("npcs") or []}}
    fora = _lido_fora(h, arco)
    for k in sorted(it.produz):
        quem = [x for x in fora.get(k, []) if x not in casa]
        if quem:
            it.usado_fora[k] = quem
    return it


def _declarado(d: dict, campo: str) -> list[str]:
    out = []
    for item in d.get(campo) or []:
        try:
            out.append(C.chave_de_fato(item))
        except C.ErroDeSintaxe:
            pass   # H00 já acusou
    return out


def h19(h: Historia, cat: Catalogo | None = None) -> list[Problema]:
    out = []
    regioes = h.regioes
    for arco, d in sorted(h.arcos.items()):
        onde = f"arco:{arco}"
        it = interface(h, arco)
        if not it.quests:
            out.append(Problema("H19", AVISO, onde, "arco sem nenhuma quest"))
        if not d:
            out.append(Problema("H19", AVISO, onde, "falta o arco.yaml (titulo, premissa, npcs, consome, produz)"))
            continue
        cons, prod = _declarado(d, "consome"), _declarado(d, "produz")
        for k, quem in sorted(it.consome.items()):
            if not any(C.cobre(c, k) for c in cons):
                out.append(Problema("H19", AVISO, onde, f"lê {k} de fora ({', '.join(quem)}) e não declara em consome"))
        for c in cons:
            if not any(C.cobre(c, k) for k in it.consome):
                out.append(Problema("H19", AVISO, onde, f"consome declara {c}, que nenhuma quest do arco lê"))
        for p in prod:
            if not any(C.cobre(p, k) for k in it.produz):
                out.append(Problema("H19", AVISO, onde, f"produz declara {p}, que o arco não produz"))
        for k, quem in sorted(it.usado_fora.items()):
            if not any(C.cobre(p, k) for p in prod):
                out.append(Problema("H19", AVISO, onde,
                                    f"{k} é lido fora do arco ({', '.join(quem)}) e não está em produz"))
        npcs = [str(x) for x in d.get("npcs") or []]
        for n in npcs:
            if n not in h.npcs:
                out.append(Problema("H01", ERRO, onde, f"npcs: o NPC {n} não existe"))
        for n in sorted(it.npcs - set(npcs)):
            out.append(Problema("H19", AVISO, onde, f"o arco usa o NPC {n} e não o lista em npcs"))
        for n in sorted(set(npcs) - it.npcs):
            if n in h.npcs:
                out.append(Problema("H19", AVISO, onde, f"npcs lista {n}, que nenhuma quest do arco usa"))
        g = d.get("gancho")
        if isinstance(g, str) and cat is not None:
            vit = (regioes.get(arco.split("/", 1)[0]) or {}).get("vitrine")
            m = cat.lugares.get(vit or "", {}).get(g)
            if m is None:
                out.append(Problema("H01", ERRO, onde, f"gancho: a marca {g} não existe na vitrine {vit}"))
            elif m.get("tipo") != "gancho":
                out.append(Problema("H19", AVISO, onde, f"gancho: {g} é uma marca '{m.get('tipo')}', não um gancho"))
    return out


# --------------------------------------------------------------------------------------------- ordem

def dependencias(h: Historia) -> dict:
    """quest -> quests de que depende (pelo requer: estado de quest ou fato produzido por ela)."""
    prod = produtores(h)
    out = {}
    for q in h.quests.values():
        d = set()
        for a in C.atomos_positivos(q.requer):
            if a.tipo == "quest" and a.alvo in h.quests and a.op in ("ativa", "pronta", "concluida"):
                d.add(a.alvo)
            elif a.tipo in ("marco", "escolha"):
                k = f"marco:{a.alvo}" if a.tipo == "marco" else f"escolha:{a.alvo}={a.valor}"
                d |= {c.split(":", 1)[1] for c in prod.get(k, []) if c.startswith("quest:")}
        out[q.id] = d - {q.id}
    return out


def ordem(h: Historia, alvo: list[str]) -> list[str]:
    """As quests de `alvo` e tudo de que dependem, em ordem de jogo (dependência primeiro; empate: nível, nome)."""
    deps = dependencias(h)
    precisa, fila = set(), list(alvo)
    while fila:
        q = fila.pop()
        if q in precisa or q not in h.quests:
            continue
        precisa.add(q)
        fila.extend(deps.get(q, ()))
    feitas, out = set(), []
    while len(out) < len(precisa):
        prontas = sorted((q for q in precisa - feitas if deps.get(q, set()) & precisa <= feitas),
                         key=lambda q: (nivel_minimo(h.quests[q]), q))
        if not prontas:      # ciclo (H02 já acusa): solta o resto em ordem de nome
            out += sorted(precisa - feitas)
            break
        out.append(prontas[0])
        feitas.add(prontas[0])
    return out


# --------------------------------------------------------------------------------------------- caminhos

def _classe_do_arco(h: Historia, arco: str) -> str:
    for c in _declarado(h.arcos.get(arco) or {}, "consome"):
        if c.startswith("classe:"):
            return c.split(":", 1)[1]
    for q in quests_do_arco(h, arco):
        for a in C.atomos_positivos(q.requer):
            if a.tipo == "classe":
                return a.alvo
    return (h.classes_iniciais or ["mage"])[0]


@dataclass
class Caminho:
    id: str
    classe: str
    passos: list
    esperado: list
    pulou: dict = field(default_factory=dict)   # quest -> por que o motor não conseguiu jogá-la
    nota: str = ""

    def yaml(self) -> str:
        import yaml
        d = {"nota": self.nota, "classe": self.classe, "passos": self.passos, "esperado": self.esperado}
        return yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=110)


def caminhos(h: Historia, cat: Catalogo, arco: str) -> list[Caminho]:
    """Joga o arco no motor, quest por quest, e devolve um roteiro por ramo (um por opção de cada escolha).

    Os passos saem do que deu certo no motor; o que não deu fica em `pulou` com o motivo, para o agente decidir
    se é de propósito (a quest do outro lado da escolha) ou um furo."""
    from .gerar import compilar
    from .motor import Dados, Estado, Motor
    from .roteiros import FalhaDeRoteiro, passo

    dados = Dados.de_arquivos(compilar(h, cat).arquivos)
    qs = quests_do_arco(h, arco)
    seq = ordem(h, [q.id for q in qs if not q.aposentada])
    escolhas = [(q.id, q.escolha) for q in qs if q.escolha]
    ramos = [{}]
    for qid, e in escolhas:
        for nome in list(e.opcoes)[1:]:
            ramos.append({qid: nome})
    nome_arco = arco.split("/", 1)[1]
    classe = _classe_do_arco(h, arco)
    out = []
    for ramo in ramos:
        sufixo = "".join(f"_{h.quests[q].escolha.id}_{o}" for q, o in ramo.items())
        m = Motor(dados, Estado(classe=f"oldstories:{classe}" if ":" not in classe else classe))
        passos, esperado, pulou, nivel = [], [], {}, 1
        for qid in seq:
            q = h.quests[qid]
            quer = []
            n = nivel_minimo(q)
            if n > nivel:
                quer.append(f"nivel {n}")
            if q.escolha:
                op = ramo.get(qid, next(iter(q.escolha.opcoes)))
                quer.append(f"escolher {q.escolha.id} = {op}")
            else:
                quer.append(f"concluir {qid}")
            m2 = m.copia()
            try:
                for p in quer:
                    m2 = passo(m2, p)
            except FalhaDeRoteiro as e:
                pulou[qid] = str(e)
                continue
            m = m2
            nivel = max(nivel, n)
            passos += quer
            if q.arco == arco:
                esperado.append(f"concluida {qid}")
                if q.escolha:
                    esperado.append(f"escolha {q.escolha.id} = {ramo.get(qid, next(iter(q.escolha.opcoes)))}")
        for qid in pulou:
            if h.quests[qid].arco == arco and not m.disponivel(f"oldstories:{qid}"):
                esperado.append(f"nao disponivel {qid}")
        prod_arco = interface(h, arco).produz
        for k in sorted(prod_arco):
            if k.startswith("classe:") and m.s.classe in (k.split(":", 1)[1], "oldstories:" + k.split(":", 1)[1]):
                esperado.append(f"classe {k.split(':', 1)[1]}")
        for k in sorted(prod_arco):
            if k.startswith("marco:") and (k in m.s.flags or k.split(":", 1)[1] in m.s.flags):
                esperado.append(f"marco {k.split(':', 1)[1]}")
        out.append(Caminho(id=f"{nome_arco}{sufixo or '_caminho'}", classe=classe, passos=passos,
                           esperado=esperado, pulou=pulou,
                           nota=f"Gerado por 'python -m historia arco {arco} --roteiros'"
                                + (f" (ramo {', '.join(f'{q}: {o}' for q, o in ramo.items())})" if ramo else "")
                                + ". Acrescente uma fala de NPC no esperado."))
    return out


# --------------------------------------------------------------------------------------------- ficha derivada

def _lista(xs) -> str:
    return ", ".join(str(x) for x in xs) if xs else "—"


def ficha(h: Historia, cat: Catalogo, arco: str) -> str:
    """A ficha derivada do YAML: o que o arco é de verdade, para conferir contra a ficha aprovada."""
    d = h.arcos.get(arco)
    if d is None:
        raise KeyError(f"o arco {arco} não existe (pastas historia/<regiao>/arcos/<arco>/)")
    it = interface(h, arco)
    canon = set((h.canone or {}).get("pecas", {}))
    L = [f"# {d.get('titulo') or arco}", "", f"`{arco}`" + (f" · gancho `{d['gancho']}`" if d.get("gancho") else "")
         + (f" · estado {d['estado']}" if d.get("estado") else ""), "", str(d.get("premissa") or "").strip(), ""]
    L += ["## Interface", "",
          f"- **consome (derivado):** {_lista(sorted(it.consome))}",
          f"- **consome (declarado):** {_lista(d.get('consome'))}",
          f"- **entrega para fora (lido por outros):** {_lista(sorted(it.usado_fora))}",
          f"- **produz (declarado):** {_lista(d.get('produz'))}",
          f"- **NPCs:** {_lista(sorted(it.npcs))}", ""]
    L += ["## Quests em ordem de jogo", ""]
    for qid in ordem(h, it.quests):
        q = h.quests[qid]
        if q.arco != arco:
            continue
        marca = " (canônica)" if f"quest:{qid}" in canon else ""
        L += [f"### {q.titulo} — `{qid}`{marca}", "",
              f"- tipo {q.tipo}; oferece {q.oferece or '—'}; entrega {q.entrega or '(sozinha)'}"
              + ("; **aposentada**" if q.aposentada else "") + ("; **global**" if q.global_ else ""),
              f"- requer: {_lista(q.requer)}"]
        for o in q.objetivos:
            alvo = o.alvo if o.tipo != "entregar" else f"{o.alvo} para {o.para}"
            L.append(f"- objetivo: {o.tipo} {alvo}" + (f" x{o.x}" if o.x != 1 else "") + (f" em {o.onde}" if o.onde else ""))
        L.append(f"- recompensas: {_lista(q.recompensas)}; produz: {_lista(q.produz)}")
        if q.escolha:
            L.append(f"- escolha `{q.escolha.id}`: {q.escolha.pergunta}")
            for nome, o in q.escolha.opcoes.items():
                L.append(f"  - {nome}: \"{o.texto}\" → {_lista(o.efeitos)}")
        if q.oferta:
            L.append(f"- oferta: \"{q.oferta.fala}\"")
        if q.fala_entrega:
            L.append(f"- entrega: \"{q.fala_entrega.fala}\"")
        L.append("")
    return "\n".join(L)
