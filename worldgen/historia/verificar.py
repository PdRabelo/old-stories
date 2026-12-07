"""O verificador da história: H00-H20 (docs/HISTORIA_MODELO.md seção 6).

Erro = quebra a história ou o save; aviso = gosto ou suspeita. `verificar()` devolve a lista de problemas; o
compilador só escreve com zero erros.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import condicoes as C
from .canone import fatos_de_npc, fatos_de_quest, verificar_canone
from .carregar import Historia, No, Npc, Quest
from .catalogo import Catalogo
from .problemas import AVISO, ERRO, Problema

GLOBAIS = ("evento", "regiao")
REPETIVEIS = ("xp", "moedas", "item", "faccao", "classe")


# --------------------------------------------------------------------------------------------- percursos

def nos_de_quest(q: Quest):
    """(npc dono, nome, No) dos nós que a quest escreve."""
    out = []
    if q.aceito:
        out.append((q.oferece, f"{q.id}.aceito", q.aceito))
    if q.lembrete:
        out.append((q.entrega or q.oferece, f"{q.id}.lembrete", q.lembrete))
    if q.entregue:
        out.append((q.entrega, f"{q.id}.entregue", q.entregue))
    for o in q.objetivos:
        if o.tipo == "falar" and o.no:
            out.append((o.alvo, f"{q.id}.falar_{o.alvo}", o.no))
    return out


def contextos_de_condicao(h: Historia):
    """(onde, condições) de todo lugar que tem condição."""
    for q in h.quests.values():
        yield f"quest:{q.id}", q.requer, q
        for dono, nome, no in nos_de_quest(q):
            for i, o in enumerate(no.opcoes):
                yield f"quest:{q.id} ({nome}.opcoes[{i}])", o.quando, None
    for n in h.npcs.values():
        yield f"npc:{n.id} (visivel_quando)", n.visivel_quando, None
        for i, (quando, ir) in enumerate(n.entradas):
            yield f"npc:{n.id} (entradas[{i}])", quando, None
        for nome, no in n.nos.items():
            for i, o in enumerate(no.opcoes):
                yield f"npc:{n.id} (nos.{nome}.opcoes[{i}])", o.quando, None


def contextos_de_efeito(h: Historia):
    """(onde, efeitos, peça, tipo) de todo lugar que tem efeito. tipo: recompensa | escolha | aceitar | fala."""
    for q in h.quests.values():
        yield f"quest:{q.id}", q.recompensas + [C.Efeito("marco", m, None, f"marco {m}") for m in q.produz], q, "recompensa"
        if q.escolha:
            for nome, o in q.escolha.opcoes.items():
                yield f"quest:{q.id} (escolha {nome})", o.efeitos, q, "escolha"
        if q.oferta:
            yield f"quest:{q.id} (ao_aceitar)", q.oferta.ao_aceitar, q, "aceitar"
        for dono, nome, no in nos_de_quest(q):
            for i, o in enumerate(no.opcoes):
                yield f"quest:{q.id} ({nome}.opcoes[{i}])", o.efeitos, (q, o), "fala"
    for n in h.npcs.values():
        for nome, no in n.nos.items():
            for i, o in enumerate(no.opcoes):
                yield f"npc:{n.id} (nos.{nome}.opcoes[{i}])", o.efeitos, (n, o), "fala"


def produtores(h: Historia) -> dict:
    """fato -> [chave da peça que produz]."""
    out: dict = {}
    for q in h.quests.values():
        for f in fatos_de_quest(q):
            out.setdefault(f, []).append(f"quest:{q.id}")
        for _, _, no in nos_de_quest(q):
            for o in no.opcoes:
                for e in o.efeitos:
                    if e.tipo == "marco":
                        out.setdefault(f"marco:{e.alvo}", []).append(f"quest:{q.id}")
        if q.oferta:
            for e in q.oferta.ao_aceitar:
                if e.tipo == "marco":
                    out.setdefault(f"marco:{e.alvo}", []).append(f"quest:{q.id}")
    for n in h.npcs.values():
        for f in fatos_de_npc(n):
            out.setdefault(f, []).append(f"npc:{n.id}")
    return {k: sorted(set(v)) for k, v in out.items()}


def nivel_minimo(q: Quest) -> int:
    n = 1
    for a in C.atomos_positivos(q.requer):
        if a.tipo == "nivel" and a.op in (">=", ">", "=="):
            n = max(n, a.valor + (1 if a.op == ">" else 0))
    return n


# --------------------------------------------------------------------------------------------- alcance

@dataclass
class Fecho:
    fatos: set = field(default_factory=set)
    ativaveis: set = field(default_factory=set)     # quests que podem ficar disponíveis
    feitas: set = field(default_factory=set)        # quests que podem ser concluídas
    classes: set = field(default_factory=set)
    faccao_max: dict = field(default_factory=dict)
    itens: set = field(default_factory=set)         # itens ganhos por efeitos alcançáveis
    links_oferta: set = field(default_factory=set)  # quests com um caminho de diálogo até a oferta
    inicia: set = field(default_factory=set)        # quests iniciadas por efeito alcançável
    profissoes: set = field(default_factory=set)    # profissões que dá para aprender


class Alcance:
    """Fecho otimista: o que um jogador novo pode alcançar. Negação conta como satisfazível."""

    def __init__(self, h: Historia, cat: Catalogo, classe: str, bloqueados: set | None = None):
        self.h, self.cat = h, cat
        self.f = Fecho(classes={classe})
        self.bloqueados = bloqueados or set()   # fatos de escolha proibidos nesta rodada (H07)
        self._pilha: set = set()

    # ----- avaliação otimista

    def vale(self, c) -> bool:
        if isinstance(c, C.Nao):
            return True
        if isinstance(c, C.Qualquer):
            return any(self.vale(x) for x in c.itens)
        a: C.Atomo = c
        f = self.f
        if a.tipo == "nivel":
            if a.op in (">=", "=="):
                return a.valor <= self.h.nivel_max
            if a.op == ">":
                return a.valor < self.h.nivel_max
            return a.valor > 1 if a.op == "<" else True
        if a.tipo == "moedas":
            return True
        if a.tipo == "quest":
            if a.op == "nao_iniciada":
                return a.alvo in self.h.quests
            if a.op == "concluida":
                return a.alvo in f.feitas
            if a.op == "disponivel":
                # "disponível" é o requisito da quest valer, não ela já ter sido oferecida (senão o caminho de
                # diálogo até a oferta, guardado por esta mesma condição, nunca abriria).
                q = self.h.quests.get(a.alvo)
                if q is None or q.aposentada or a.alvo in self._pilha:
                    return False
                self._pilha.add(a.alvo)
                try:
                    return self.todas(q.requer)
                finally:
                    self._pilha.discard(a.alvo)
            return a.alvo in f.ativaveis
        if a.tipo == "marco":
            return f"marco:{a.alvo}" in f.fatos
        if a.tipo == "escolha":
            return f"escolha:{a.alvo}={a.valor}" in f.fatos
        if a.tipo == "faccao":
            if a.op in (">=", ">", "=="):
                return f.faccao_max.get(a.alvo, 0) >= a.valor + (1 if a.op == ">" else 0)
            return True
        if a.tipo == "classe":
            alvo = self.h.linhagem(a.alvo) if a.op == "+" else {a.alvo}
            return bool(alvo & f.classes)
        if a.tipo == "evento":
            return a.alvo in self.h.eventos
        if a.tipo == "regiao":
            return a.alvo in self.h.regioes
        if a.tipo == "profissao":       # o nível sobe jogando: basta poder aprender
            return a.alvo in f.profissoes
        if a.tipo == "vaga":            # todo jogador novo começa com os dois slots livres
            return True
        if a.tipo in ("aluguel", "penhor"):   # basta o NPC alugar forja (o H01 confere): pagando, acontece
            return True
        return False

    def todas(self, conds) -> bool:
        return all(self.vale(c) for c in conds)

    # ----- efeitos

    def aplicar(self, efs) -> bool:
        mudou = False
        f = self.f
        for e in efs:
            if e.tipo == "marco":
                k = f"marco:{e.alvo}"
                if k not in f.fatos:
                    f.fatos.add(k)
                    mudou = True
            elif e.tipo == "classe":
                if e.alvo not in f.classes:
                    f.classes.add(e.alvo)
                    mudou = True
            elif e.tipo == "profissao":
                if e.alvo not in f.profissoes:
                    f.profissoes.add(e.alvo)
                    mudou = True
            elif e.tipo == "faccao" and e.valor > 0:
                f.faccao_max[e.alvo] = f.faccao_max.get(e.alvo, 0) + e.valor
                mudou = True
            elif e.tipo == "item":
                if e.alvo not in f.itens:
                    f.itens.add(e.alvo)
                    mudou = True
            elif e.tipo == "inicia":
                if e.alvo not in f.inicia:
                    f.inicia.add(e.alvo)
                    mudou = True
        return mudou

    def obtenivel(self, item) -> bool:
        return bool(self.cat.fontes_de_item.get(item)) or item in self.f.itens

    def npc_vivo(self, nid) -> bool:
        n = self.h.npcs.get(nid)
        return n is not None and not n.aposentado and self.todas(n.visivel_quando)

    def objetivos_possiveis(self, q: Quest) -> list[str]:
        """Motivos para a quest não poder ser cumprida (vazio = pode)."""
        motivos = []
        for o in q.objetivos:
            if o.tipo == "matar" and o.alvo not in self.cat.mobs:
                motivos.append(f"o mob {o.alvo} não existe")
            elif o.tipo in ("coletar", "entregar") and not self.obtenivel(o.alvo):
                motivos.append(f"o item {o.alvo} não se obtém em lugar nenhum")
            elif o.tipo == "falar" and not self.npc_vivo(o.alvo):
                motivos.append(f"o NPC {o.alvo} não existe ou não está visível")
            if o.tipo == "entregar" and not self.npc_vivo(o.para or ""):
                motivos.append(f"o NPC {o.para} que recebe não existe ou não está visível")
        if q.entrega and not self.npc_vivo(q.entrega):
            motivos.append(f"o NPC de entrega {q.entrega} não existe ou não está visível")
        return motivos

    # ----- diálogo alcançável (efeitos de fala e caminhos até ofertas)

    def _percorrer(self, npc: Npc, inicio: list[str], extra: list[No]) -> bool:
        mudou = False
        vistos = set()
        pilha = [x for x in inicio if x]
        nos_extra = list(extra)
        while pilha or nos_extra:
            if nos_extra:
                no = nos_extra.pop()
            else:
                nome = pilha.pop()
                if nome in vistos:
                    continue
                vistos.add(nome)
                if nome.startswith("oferta "):
                    qid = nome.split()[1]
                    if qid not in self.f.links_oferta:
                        self.f.links_oferta.add(qid)
                        mudou = True
                    continue
                no = npc.nos.get(nome)
                if no is None:
                    continue
            for o in no.opcoes:
                if not self.todas(o.quando):
                    continue
                mudou |= self.aplicar(o.efeitos)
                if o.ir:
                    pilha.append(o.ir)
        return mudou

    def rodar(self) -> Fecho:
        h, f = self.h, self.f
        vivas = [q for q in h.quests.values() if not q.aposentada]
        while True:
            mudou = False
            for n in h.npcs.values():
                if not self.npc_vivo(n.id):
                    continue
                inicio = [n.inicio] + [ir for quando, ir in n.entradas if self.todas(quando)]
                extra = []
                for q in vivas:
                    for dono, nome, no in nos_de_quest(q):
                        if dono != n.id:
                            continue
                        if nome.endswith(".entregue") and q.id not in f.feitas:
                            continue
                        if not nome.endswith(".entregue") and q.id not in f.ativaveis:
                            continue
                        extra.append(no)
                    if q.id in f.feitas and q.fala_entrega and q.entrega == n.id and q.fala_entrega.ir:
                        inicio.append(q.fala_entrega.ir)
                    if q.id in f.feitas and q.escolha and q.entrega == n.id:
                        inicio += [o.ir for o in q.escolha.opcoes.values() if o.ir]
                mudou |= self._percorrer(n, inicio, extra)
            for q in vivas:
                if q.id not in f.ativaveis and self.todas(q.requer) and self.ofertavel(q):
                    f.ativaveis.add(q.id)
                    mudou = True
                    if q.oferta:
                        mudou |= self.aplicar(q.oferta.ao_aceitar)
                if q.id in f.ativaveis and q.id not in f.feitas and not self.objetivos_possiveis(q):
                    f.feitas.add(q.id)
                    mudou = True
                    self.aplicar(q.recompensas)
                    self.aplicar([C.Efeito("marco", m) for m in q.produz])
                    if q.escolha:
                        for nome, o in q.escolha.opcoes.items():
                            k = f"escolha:{q.escolha.id}={nome}"
                            if k in self.bloqueados:
                                continue
                            f.fatos.add(k)
                            self.aplicar(o.efeitos)
            if not mudou:
                return f

    def ofertavel(self, q: Quest) -> bool:
        if q.id in self.f.inicia:
            return True
        if not q.oferece or not q.oferta or not self.npc_vivo(q.oferece):
            return False
        return q.oferta.entrada or q.id in self.f.links_oferta


# --------------------------------------------------------------------------------------------- verificação

class _V:
    def __init__(self, h: Historia, cat: Catalogo):
        self.h, self.cat = h, cat
        self.p: list[Problema] = list(h.problemas)

    def erro(self, cod, onde, msg):
        self.p.append(Problema(cod, ERRO, onde, msg))

    def aviso(self, cod, onde, msg):
        self.p.append(Problema(cod, AVISO, onde, msg))

    # ----- H01

    def lugar_existe(self, regiao: str, ref: str) -> bool:
        vit = (self.h.regioes.get(regiao) or {}).get("vitrine")
        return bool(vit) and ref in self.cat.lugares.get(vit, {})

    def ir_valido(self, npc_id: str, ir: str) -> str | None:
        partes = ir.split()
        if len(partes) == 2 and partes[0] == "oferta":
            q = self.h.quests.get(partes[1])
            if q is None:
                return f"'ir: {ir}': a quest {partes[1]} não existe"
            if q.oferece != npc_id or not q.oferta:
                return f"'ir: {ir}': quem oferece {partes[1]} é {q.oferece}, não {npc_id} (ou falta falas.oferta)"
            return None
        n = self.h.npcs.get(npc_id)
        if n is None or ir not in n.nos:
            return f"'ir: {ir}': o NPC {npc_id} não tem esse nó"
        return None

    def h01(self):
        h, cat = self.h, self.cat
        for c in h.classes_iniciais + list(h.evolucoes) + [x for v in h.evolucoes.values() for x in (v or [])]:
            if c not in cat.classes:
                self.erro("H01", "historia/mundo.yaml", f"a classe {c} não existe no mod")
        for onde, conds, _ in contextos_de_condicao(h):
            for a in C.atomos(conds):
                if a.tipo == "quest" and a.alvo not in h.quests:
                    self.erro("H01", onde, f"a quest {a.alvo} não existe ({a})")
                elif a.tipo == "faccao" and a.alvo not in h.faccoes:
                    self.erro("H01", onde, f"a facção {a.alvo} não existe em mundo.yaml ({a})")
                elif a.tipo == "classe" and a.alvo not in cat.classes:
                    self.erro("H01", onde, f"a classe {a.alvo} não existe ({a})")
                elif a.tipo == "evento" and a.alvo not in h.eventos:
                    self.erro("H01", onde, f"o evento {a.alvo} não existe em eventos/ ({a})")
                elif a.tipo == "regiao" and a.alvo not in h.regioes:
                    self.erro("H01", onde, f"a região {a.alvo} não existe ({a})")
                elif a.tipo == "profissao" and a.alvo not in cat.profissoes:
                    self.erro("H01", onde, f"a profissão {a.alvo} não existe no mod ({a})")
                elif a.tipo in ("aluguel", "penhor") and a.alvo not in cat.alugueis:
                    self.erro("H01", onde, f"o NPC {a.alvo} não aluga forja: falta forge_rental/{a.alvo}.json ({a})")
        for onde, efs, peca, _ in contextos_de_efeito(h):
            for e in efs:
                if e.tipo == "item" and not cat.item_existe(e.alvo):
                    self.erro("H01", onde, f"o item {e.alvo} não existe")
                elif e.tipo == "faccao" and e.alvo not in h.faccoes:
                    self.erro("H01", onde, f"a facção {e.alvo} não existe")
                elif e.tipo == "classe" and e.alvo not in cat.classes:
                    self.erro("H01", onde, f"a classe {e.alvo} não existe")
                elif e.tipo == "inicia" and e.alvo not in h.quests:
                    self.erro("H01", onde, f"a quest {e.alvo} não existe")
                elif e.tipo == "inicia" and h.quests[e.alvo].aposentada:
                    self.aviso("H01", onde, f"inicia a quest aposentada {e.alvo}")
                elif e.tipo == "loja" and e.alvo not in cat.lojas:
                    self.erro("H01", onde, f"a loja {e.alvo} não existe")
                elif e.tipo == "evento" and e.alvo not in h.eventos:
                    self.erro("H01", onde, f"o evento {e.alvo} não existe")
                elif e.tipo == "regiao" and e.alvo not in h.regioes:
                    self.erro("H01", onde, f"a região {e.alvo} não existe")
                elif e.tipo == "profissao" and e.alvo not in cat.profissoes:
                    self.erro("H01", onde, f"a profissão {e.alvo} não existe no mod")
                elif e.tipo == "forja":     # age na forja de quem fala: só em fala de NPC que aluga
                    dono = peca[0] if isinstance(peca, tuple) else None
                    if not onde.startswith("npc:") or getattr(dono, "id", None) not in cat.alugueis:
                        self.erro("H01", onde, f"'{e}' só vale na fala de um NPC com forge_rental/<npc>.json")
        escolhas = {}
        for q in h.quests.values():
            onde = f"quest:{q.id}"
            for papel, nid in (("oferece", q.oferece), ("entrega", q.entrega)):
                if nid and nid not in h.npcs:
                    self.erro("H01", onde, f"{papel}: o NPC {nid} não existe")
            if q.oferece and not q.oferta:
                self.erro("H01", onde, "tem 'oferece' mas falta falas.oferta")
            if q.oferta and not q.oferece:
                self.erro("H01", onde, "tem falas.oferta mas falta 'oferece'")
            if q.entrega and not q.fala_entrega:
                self.erro("H01", onde, "tem 'entrega' mas falta falas.entrega")
            if (q.fala_entrega or q.entregue or q.escolha) and not q.entrega:
                self.erro("H01", onde, "falas.entrega/entregue/escolha pedem 'entrega: <npc>'")
            if q.nao_pronto and nivel_minimo(q) <= 1:
                self.aviso("H01", onde, "falas.nao_pronto sem requisito de nível: nunca aparece")
            for o in q.objetivos:
                if o.tipo == "matar" and o.alvo not in cat.mobs:
                    self.erro("H01", onde, f"matar: o mob {o.alvo} não existe")
                if o.tipo in ("coletar", "entregar") and not cat.item_existe(o.alvo):
                    self.erro("H01", onde, f"{o.tipo}: o item {o.alvo} não existe")
                if o.tipo == "falar" and o.alvo not in h.npcs:
                    self.erro("H01", onde, f"falar: o NPC {o.alvo} não existe")
                if o.tipo == "entregar" and o.para and o.para not in h.npcs:
                    self.erro("H01", onde, f"entregar: o NPC {o.para} não existe")
                if o.onde and not self.lugar_existe(q.regiao, o.onde):
                    self.erro("H01", onde, f"o lugar {o.onde} não existe na mesa da região {q.regiao}")
                elif o.tipo == "chegar":
                    vit = self.h.regioes[q.regiao]["vitrine"]
                    if self.cat.lugar_no_mundo(vit, o.alvo) is None:
                        self.erro("H01", onde, f"chegar: {o.alvo} não tem posição (lugar sem 'posicao', marca sem pontos)")
            for dono, nome, no in nos_de_quest(q):
                for o in no.opcoes:
                    if o.ir and dono and (m := self.ir_valido(dono, o.ir)):
                        self.erro("H01", f"{onde} ({nome})", m)
            if q.fala_entrega and q.fala_entrega.ir and q.entrega and (m := self.ir_valido(q.entrega, q.fala_entrega.ir)):
                self.erro("H01", f"{onde} (falas.entrega)", m)
            if q.escolha:
                if q.escolha.id in escolhas:
                    self.erro("H01", onde, f"a escolha '{q.escolha.id}' já existe em quest:{escolhas[q.escolha.id]}")
                escolhas[q.escolha.id] = q.id
                for nome, o in q.escolha.opcoes.items():
                    if o.ir and q.entrega and (m := self.ir_valido(q.entrega, o.ir)):
                        self.erro("H01", f"{onde} (escolha {nome})", m)
        for n in h.npcs.values():
            onde = f"npc:{n.id}"
            if n.faccao and n.faccao not in h.faccoes:
                self.erro("H01", onde, f"a facção {n.faccao} não existe")
            if n.loja and n.loja not in cat.lojas:
                self.erro("H01", onde, f"a loja {n.loja} não existe")
            if n.ocupante and n.ocupante not in cat.ocupantes:
                self.erro("H01", onde, f"o ocupante {n.ocupante} não existe na mesa (vitrines/<v>/ocupantes)")
            if m := self.ir_valido(n.id, n.inicio):
                self.erro("H01", onde, f"inicio: {m}")
            for quando, ir in n.entradas:
                if m := self.ir_valido(n.id, ir):
                    self.erro("H01", onde, f"entradas: {m}")
            for nome, no in n.nos.items():
                for o in no.opcoes:
                    if o.ir and (m := self.ir_valido(n.id, o.ir)):
                        self.erro("H01", f"{onde} (nos.{nome})", m)

    # ----- H02

    def deps(self) -> dict:
        prod = produtores(self.h)
        out = {}
        for q in self.h.quests.values():
            d = set()
            for a in C.atomos(q.requer):
                if a.tipo == "quest" and a.op in ("ativa", "pronta", "concluida") and a.alvo in self.h.quests:
                    d.add(a.alvo)
                elif a.tipo in ("marco", "escolha"):
                    k = f"marco:{a.alvo}" if a.tipo == "marco" else f"escolha:{a.alvo}={a.valor}"
                    d |= {c.split(":", 1)[1] for c in prod.get(k, []) if c.startswith("quest:")}
            out[q.id] = d
        return out

    def h02(self):
        deps = self.deps()
        cor, achados = {}, set()

        def dfs(u, pilha):
            cor[u] = 1
            pilha.append(u)
            for v in sorted(deps.get(u, ())):
                if cor.get(v) == 1:
                    ciclo = pilha[pilha.index(v):] + [v]
                    chave = frozenset(ciclo)
                    if chave not in achados:
                        achados.add(chave)
                        self.erro("H02", f"quest:{v}", "ciclo de pré-requisitos: " + " → ".join(ciclo))
                elif cor.get(v) is None:
                    dfs(v, pilha)
            pilha.pop()
            cor[u] = 2

        for q in sorted(deps):
            if cor.get(q) is None:
                dfs(q, [])

    # ----- H03 / H04

    def h03_h04(self):
        prod = produtores(self.h)
        escolhas = {q.escolha.id: q for q in self.h.quests.values() if q.escolha}
        consumidos = set()
        for onde, conds, _ in contextos_de_condicao(self.h):
            for a in C.atomos(conds):
                if a.tipo == "marco":
                    consumidos.add(f"marco:{a.alvo}")
                    if f"marco:{a.alvo}" not in prod:
                        self.erro("H03", onde, f"ninguém produz o marco {a.alvo}")
                elif a.tipo == "escolha":
                    q = escolhas.get(a.alvo)
                    if q is None:
                        self.erro("H03", onde, f"a escolha {a.alvo} não existe")
                    elif a.valor not in q.escolha.opcoes:
                        self.erro("H03", onde, f"a escolha {a.alvo} não tem a opção {a.valor} "
                                               f"(tem: {', '.join(q.escolha.opcoes)})")
        terminais = set()
        for q in self.h.quests.values():
            terminais |= {f"marco:{m}" for m in q.terminais}
        for n in self.h.npcs.values():
            terminais |= {f"marco:{m}" for m in n.terminais}
        for f, quem in sorted(prod.items()):
            if f.startswith("marco:") and f not in consumidos and f not in terminais:
                self.aviso("H04", quem[0], f"produz {f} e ninguém usa (marque em 'terminais' se for de propósito)")

    # ----- H05 / H07 / H08 / H10

    def explicar(self, fecho_alc: Alcance, q: Quest) -> list[tuple[str, str]]:
        """(código, motivo) para a quest não ficar disponível no fecho."""
        out = []
        for c in q.requer:
            if not fecho_alc.vale(c):
                cod = "H08" if isinstance(c, C.Atomo) and c.tipo == "faccao" else "H05"
                if cod == "H08":
                    out.append((cod, f"exige {c}, mas o máximo alcançável antes dela é "
                                     f"{fecho_alc.f.faccao_max.get(c.alvo, 0)}"))
                elif isinstance(c, C.Atomo) and c.tipo == "quest" and c.alvo in self.h.quests \
                        and c.alvo not in fecho_alc.f.feitas:
                    out.append((cod, f"depende de quest:{c.alvo}, que também está quebrada (em cascata; "
                                     f"corrija a de lá primeiro)"))
                else:
                    out.append((cod, f"a condição '{c}' nunca vale"))
        if not fecho_alc.ofertavel(q):
            if not q.oferece:
                out.append(("H05", "ninguém oferece e nenhum efeito 'inicia' a começa"))
            elif not fecho_alc.npc_vivo(q.oferece):
                out.append(("H05", f"quem oferece ({q.oferece}) não existe ou não está visível"))
            else:
                out.append(("H05", f"a oferta tem 'entrada: false' e nenhum caminho de diálogo de {q.oferece} "
                                   f"chega a 'oferta {q.id}'"))
        return out

    def h05_h07_h08_h10(self):
        h, cat = self.h, self.cat
        iniciais = h.classes_iniciais or ["mage"]
        rodadas = [Alcance(h, cat, c) for c in iniciais]
        for r in rodadas:
            r.rodar()
        vivas = [q for q in h.quests.values() if not q.aposentada]
        for q in vivas:
            if not any(q.id in r.f.ativaveis for r in rodadas):
                r = rodadas[0]
                motivos = self.explicar(r, q) or [("H05", "nunca fica disponível")]
                for cod, m in motivos:
                    self.erro(cod, f"quest:{q.id}", f"nunca fica disponível: {m}")
            elif not any(q.id in r.f.feitas for r in rodadas):
                r = next(r for r in rodadas if q.id in r.f.ativaveis)
                for m in r.objetivos_possiveis(q):
                    self.erro("H10" if "item" in m else "H05", f"quest:{q.id}", f"nunca dá para concluir: {m}")
        principais = [q for q in vivas if q.tipo == "principal"]
        for e in [q.escolha for q in h.quests.values() if q.escolha]:
            for nome in e.opcoes:
                bloq = {f"escolha:{e.id}={o}" for o in e.opcoes if o != nome}
                rs = [Alcance(h, cat, c, bloq) for c in iniciais]
                for r in rs:
                    r.rodar()
                for q in principais:
                    if any(q.id in r.f.feitas for r in rodadas) and not any(q.id in r.f.feitas for r in rs):
                        self.erro("H07", f"quest:{q.id}",
                                  f"a linha principal fica impossível escolhendo {e.id} = {nome}")

    # ----- H06

    def escolhas_exigidas(self) -> dict:
        deps = self.deps()
        diretas = {q.id: {(a.alvo, a.valor) for a in C.atomos_positivos(q.requer) if a.tipo == "escolha"}
                   for q in self.h.quests.values()}
        memo: dict = {}

        def todas(qid, pilha=()):
            if qid in memo:
                return memo[qid]
            if qid in pilha:
                return set()
            s = set(diretas.get(qid, ()))
            for d in deps.get(qid, ()):
                s |= todas(d, pilha + (qid,))
            memo[qid] = s
            return s

        return {qid: todas(qid) for qid in self.h.quests}

    def h06(self):
        for onde, conds, _ in contextos_de_condicao(self.h):
            vistos = {}
            for a in C.atomos_positivos(conds):
                if a.tipo == "escolha":
                    if a.alvo in vistos and vistos[a.alvo] != a.valor:
                        self.erro("H06", onde, f"exige {a.alvo} = {vistos[a.alvo]} e {a.alvo} = {a.valor} juntos")
                    vistos[a.alvo] = a.valor
        for qid, esc in self.escolhas_exigidas().items():
            por = {}
            for e, v in esc:
                por.setdefault(e, set()).add(v)
            for e, vs in por.items():
                if len(vs) > 1:
                    self.erro("H06", f"quest:{qid}",
                              f"a cadeia de pré-requisitos exige lados diferentes da escolha {e}: {', '.join(sorted(vs))}")

    # ----- H09

    def h09(self):
        for n in self.h.npcs.values():
            for a in C.atomos(n.visivel_quando):
                if a.tipo not in GLOBAIS:
                    self.erro("H09", f"npc:{n.id}", f"visivel_quando só aceita fatos globais (evento, regiao) "
                                                     f"na fase 1; '{a}' é pessoal (phasing ainda não existe)")
        for q in self.h.quests.values():
            reqs = {str(c) for c in q.requer}
            usados = {q.oferece, q.entrega} | {o.alvo for o in q.objetivos if o.tipo == "falar"} \
                | {o.para for o in q.objetivos if o.tipo == "entregar"}
            for nid in sorted(x for x in usados if x):
                n = self.h.npcs.get(nid)
                if n is None:
                    continue
                if n.aposentado and not q.aposentada:
                    self.erro("H09", f"quest:{q.id}", f"usa o NPC aposentado {nid}")
                faltam = [str(c) for c in n.visivel_quando if str(c) not in reqs]
                if faltam:
                    self.erro("H09", f"quest:{q.id}",
                              f"usa {nid}, que só aparece quando {', '.join(faltam)}; a quest precisa exigir o mesmo")

    # ----- H11

    def h11(self):
        for q in self.h.quests.values():
            nmin = nivel_minimo(q)
            for o in q.objetivos:
                if o.tipo == "matar" and o.alvo in self.cat.mobs:
                    lv = self.cat.mobs[o.alvo].get("level", 1)
                    if lv > nmin + 4:
                        self.aviso("H11", f"quest:{q.id}",
                                   f"{o.alvo} é nível {lv} e a quest abre no nível {nmin}")
                if o.onde and self.lugar_existe(q.regiao, o.onde):
                    vit = self.h.regioes[q.regiao]["vitrine"]
                    nl = self.cat.lugares[vit][o.onde].get("nivel")
                    if isinstance(nl, (int, list)):
                        lmin = nl if isinstance(nl, int) else nl[0]
                        if lmin > nmin + 4:
                            self.aviso("H11", f"quest:{q.id}", f"{o.onde} é nível {lmin}+ e a quest abre no {nmin}")

    # ----- H13

    def h13(self):
        for tipo, tabela in (("quests", {**self.h.quests, **self.h.contratos}), ("npcs", self.h.npcs)):
            for i in (self.h.ids or {}).get(tipo, []):
                if i not in tabela:
                    self.erro("H13", f"{tipo[:-1]}:{i}",
                              "este id já existiu e o save dos jogadores o guarda: não apague, marque aposentada")

    # ----- H14

    def h14(self):
        for onde, efs, peca, tipo in contextos_de_efeito(self.h):
            globais = [e for e in efs if e.tipo in GLOBAIS]
            if not globais:
                continue
            q = peca if isinstance(peca, Quest) else (peca[0] if isinstance(peca, tuple) and isinstance(peca[0], Quest) else None)
            if q is not None and q.global_ and tipo in ("recompensa", "escolha"):
                continue
            self.erro("H14", onde, f"'{globais[0]}' muda o mundo de todos; só quest 'global: true' (na "
                                   f"recompensa), GM ou diretor podem")

    # ----- H15

    def h15(self):
        alvos_por_npc: dict = {}
        for n in self.h.npcs.values():
            alvos = {n.inicio} | {ir for _, ir in n.entradas}
            for no in n.nos.values():
                alvos |= {o.ir for o in no.opcoes if o.ir}
            alvos_por_npc[n.id] = alvos
        for q in self.h.quests.values():
            for dono, _, no in nos_de_quest(q):
                if dono in alvos_por_npc:
                    alvos_por_npc[dono] |= {o.ir for o in no.opcoes if o.ir}
            if q.fala_entrega and q.fala_entrega.ir and q.entrega in alvos_por_npc:
                alvos_por_npc[q.entrega].add(q.fala_entrega.ir)
            if q.escolha and q.entrega in alvos_por_npc:
                alvos_por_npc[q.entrega] |= {o.ir for o in q.escolha.opcoes.values() if o.ir}
            if q.oferta and q.oferta.entrada and nivel_minimo(q) > 1 and not q.nao_pronto:
                self.aviso("H15", f"quest:{q.id}", f"a oferta aparece antes do nível {nivel_minimo(q)} sem "
                                                   f"botão de aceitar; escreva falas.nao_pronto")
            for dono, nome, no in nos_de_quest(q):
                if not no.opcoes:
                    self.aviso("H15", f"quest:{q.id}", f"o nó {nome} não tem opção (o jogador fica preso)")
        for n in self.h.npcs.values():
            vistos = set()
            for quando, ir in n.entradas:
                k = tuple(sorted(str(c) for c in quando))
                if k in vistos:
                    self.aviso("H15", f"npc:{n.id}", f"duas entradas com a mesma condição; a segunda ({ir}) nunca vale")
                vistos.add(k)
            for nome, no in n.nos.items():
                if nome not in alvos_por_npc[n.id]:
                    self.aviso("H15", f"npc:{n.id}", f"o nó {nome} nunca é alcançado")
                if not no.opcoes:
                    self.aviso("H15", f"npc:{n.id}", f"o nó {nome} não tem opção (o jogador fica preso)")

    # ----- H17

    def h17(self):
        for onde, efs, peca, tipo in contextos_de_efeito(self.h):
            if tipo != "fala":
                continue
            _, opcao = peca
            rep = [e for e in efs if e.tipo in REPETIVEIS]
            if not rep:
                continue
            guardas = {a.alvo for c in opcao.quando if isinstance(c, C.Nao) and len(c.itens) == 1
                       for a in [c.itens[0]] if isinstance(a, C.Atomo) and a.tipo == "marco"}
            marcados = {e.alvo for e in efs if e.tipo == "marco"}
            if not (guardas & marcados):
                self.erro("H17", onde, f"'{rep[0]}' se repete a cada clique; guarde com "
                                       f"quando: [nao: marco X] e efeitos: [marco X]")


    # ----- H20

    RECOMPENSAS_DE_CONTRATO = ("xp", "moedas", "item", "faccao")

    def h20(self):
        """Contratos e quadros (Q5, seção 13): fora do grafo, repetíveis, com quem receber."""
        from .contratos import alvo, contratos_do_quadro, entrega
        h, cat = self.h, self.cat
        for c in sorted(h.contratos.values(), key=lambda c: c.id):
            onde = f"contrato:{c.id}"
            for o in c.objetivos:
                if o.tipo == "matar" and o.alvo not in cat.mobs:
                    self.erro("H20", onde, f"matar: o mob {o.alvo} não existe")
                if o.tipo in ("coletar", "entregar") and not cat.item_existe(o.alvo):
                    self.erro("H20", onde, f"{o.tipo}: o item {o.alvo} não existe")
                if o.tipo == "falar" and o.alvo not in h.npcs:
                    self.erro("H20", onde, f"falar: o NPC {o.alvo} não existe")
                if o.tipo == "entregar" and o.para and o.para not in h.npcs:
                    self.erro("H20", onde, f"entregar: o NPC {o.para} não existe")
                if o.onde and not self.lugar_existe(c.regiao, o.onde):
                    self.erro("H20", onde, f"o lugar {o.onde} não existe na mesa da região {c.regiao}")
                elif o.tipo == "chegar":
                    vit = (h.regioes.get(c.regiao) or {}).get("vitrine")
                    if not vit or cat.lugar_no_mundo(vit, o.alvo) is None:
                        self.erro("H20", onde, f"chegar: {o.alvo} não tem posição na mesa")
                if o.tipo == "falar" and o.no:
                    self.erro("H20", onde, "contrato não tem falas: tire a 'conversa' do objetivo")
            for e in c.recompensas:
                if e.tipo not in self.RECOMPENSAS_DE_CONTRATO:
                    self.erro("H20", onde, f"'{e}': contrato só paga xp, moedas, item e facção (ele se repete e "
                                           f"não produz fato de história)")
                elif e.tipo == "item" and not cat.item_existe(e.alvo):
                    self.erro("H20", onde, f"o item {e.alvo} não existe")
                elif e.tipo == "faccao" and e.alvo not in h.faccoes:
                    self.erro("H20", onde, f"a facção {e.alvo} não existe")
            for a in C.atomos(c.requer):
                if a.tipo == "quest" and a.alvo not in h.quests:
                    self.erro("H20", onde, f"requer: a quest {a.alvo} não existe")
                if a.tipo == "faccao" and a.alvo not in h.faccoes:
                    self.erro("H20", onde, f"requer: a facção {a.alvo} não existe")
            for a in C.atomos(c.quando):
                if a.tipo not in GLOBAIS:
                    self.erro("H20", onde, f"quando: '{a}' é do jogador; o quadro é o mesmo para todos, então o "
                                           f"sorteio só lê evento e regiao (o que é do jogador vai em 'requer')")
                elif a.tipo == "evento" and a.alvo not in h.eventos:
                    self.erro("H20", onde, f"quando: o evento {a.alvo} não existe")
            npc, problema = entrega(h, c)
            if problema and not c.aposentada:
                self.erro("H20", onde, problema)
            elif npc and npc not in h.npcs:
                self.erro("H20", onde, f"entrega: o NPC {npc} não existe")
        # ninguém da história lê um contrato
        for onde, conds, _ in contextos_de_condicao(h):
            for a in C.atomos(conds):
                if a.tipo == "quest" and a.alvo in h.contratos:
                    self.erro("H20", onde, f"lê o contrato {a.alvo}: contrato se repete e não é fato de história")
        for onde, efs, _, _ in contextos_de_efeito(h):
            for e in efs:
                if e.tipo == "inicia" and e.alvo in h.contratos:
                    self.erro("H20", onde, f"inicia o contrato {e.alvo}: contrato só se pega no quadro")
        for b in sorted(h.quadros.values(), key=lambda b: b.id):
            onde = f"quadro:{b.id}"
            if b.atendente and b.atendente not in h.npcs:
                self.erro("H20", onde, f"atendente: o NPC {b.atendente} não existe")
            ids = contratos_do_quadro(h, b)
            vivos = []
            for cid in ids:
                c = h.contratos.get(cid)
                if c is None:
                    self.erro("H20", onde, f"o contrato {cid} não existe (contratos moram em "
                                           f"historia/<regiao>/contratos/)")
                elif not c.aposentada:
                    vivos.append(c)
            alvos = {alvo(c) for c in vivos}
            if not vivos:
                self.aviso("H20", onde, "não tem contrato para sortear: o quadro fica vazio")
            elif len(alvos) < 2 * b.vagas:
                self.aviso("H20", onde, f"{len(alvos)} alvo(s) diferentes para {b.vagas} vaga(s): com menos de "
                                        f"{2 * b.vagas}, o quadro repete o alvo da janela anterior ou deixa vaga vazia")

    # ----- H18

    def h18(self):
        """O NPC na mesa (Q3): a posição de quem tem ocupante vem do posto da construção (postos.json)."""
        donos: dict[str, str] = {}
        for n in sorted(self.h.npcs.values(), key=lambda n: n.id):
            if n.aposentado:
                continue
            onde = f"npc:{n.id}"
            vit = (self.h.regioes.get(n.regiao) or {}).get("vitrine")
            if n.ocupante:
                if n.posicao:
                    self.erro("H18", onde, "tem 'ocupante' e 'posicao': a posição vem da mesa (o posto da "
                                           "construção); tire a 'posicao'")
                if n.ocupante in donos:
                    self.erro("H18", onde, f"o ocupante {n.ocupante} já é do NPC {donos[n.ocupante]}")
                donos.setdefault(n.ocupante, n.id)
                if n.ocupante.split("/", 1)[0] != vit:
                    self.erro("H18", onde, f"o ocupante {n.ocupante} é de outra vitrine; a região {n.regiao} usa "
                                           f"a vitrine {vit}")
                    continue
                if n.ocupante in self.cat.ocupantes:
                    pos, motivo = self.cat.lugar_do_ocupante(n.ocupante)
                    if pos is None:
                        self.aviso("H18", onde, f"ainda não aparece no jogo: {motivo}")
            elif vit and not n.posicao:
                self.aviso("H18", onde, "sem ocupante na mesa: não aparece sozinho no jogo (ligue a um ocupante "
                                        f"de vitrines/{vit}/ocupantes)")


def verificar(h: Historia, cat: Catalogo, roteiros=True) -> list[Problema]:
    v = _V(h, cat)
    v.h01()
    v.h02()
    v.h03_h04()
    v.h05_h07_h08_h10()
    v.h06()
    v.h09()
    v.h11()
    v.p.extend(verificar_canone(h, produtores(h)))
    v.h13()
    v.h14()
    v.h15()
    v.h17()
    v.h18()
    v.h20()
    from .arco import h19
    v.p.extend(h19(h, cat))
    if roteiros and h.roteiros and not any(p.severidade == ERRO for p in v.p):
        from .gerar import compilar
        from .motor import Dados
        from .roteiros import rodar
        dados = Dados.de_arquivos(compilar(h, cat).arquivos)
        classe = (h.classes_iniciais or ["mage"])[0]
        for r in h.roteiros.values():
            v.p.extend(rodar(r, dados, classe))
    vistos, out = set(), []
    for p in v.p:
        if p not in vistos:
            vistos.add(p)
            out.append(p)
    return out
