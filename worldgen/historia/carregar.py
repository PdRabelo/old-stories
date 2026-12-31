"""Lê a pasta `historia/` (docs/HISTORIA_MODELO.md seção 4) para o modelo em memória.

Leitura estrita: chave desconhecida, átomo mal escrito ou tipo errado vira problema H00 (o agente erra nome de
chave; melhor saber na hora). Ids vêm do nome do arquivo, então não há como o id e o arquivo discordarem.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import condicoes as C
from .problemas import ERRO, Problema

ID_RX = re.compile(r"^[a-z0-9_]+$")
# arco.yaml: titulo e premissa obrigatórios; npcs, consome e produz são a interface conferida por H19;
# gancho = a marca da mesa que originou o arco (/quest); estado = rascunho | ficha | aprovado (só informativo).
ARCO_CHAVES = {"titulo", "premissa", "npcs", "consome", "produz", "gancho", "estado", "notas"}


# --------------------------------------------------------------------------------------------- modelo

# A atuação de uma fala (docs/CONVERSA.md): nome no YAML -> nome no jogo.
GESTOS = {"nenhum": "none", "acenar": "wave", "assentir": "nod", "negar": "deny", "cruzar_bracos": "arms_crossed",
          "apontar": "point", "oferecer": "offer", "pensar": "think", "dar_de_ombros": "shrug", "reverencia": "bow"}
PLANOS = {"perto": "close", "medio": "medium", "longe": "wide"}


@dataclass
class Opcao:
    texto: str
    ir: str | None = None          # nó local, "oferta <quest>" ou None (encerra)
    quando: list = field(default_factory=list)
    efeitos: list = field(default_factory=list)


@dataclass
class No:
    fala: str
    opcoes: list[Opcao] = field(default_factory=list)
    gesto: str | None = None       # o corpo de quem fala (GESTOS)
    plano: str | None = None       # a câmera da conversa (PLANOS)


@dataclass
class Npc:
    id: str
    regiao: str
    arquivo: str
    nome: str
    titulo: str = ""
    aparencia: str | None = None
    faccao: str | None = None
    ocupante: str | None = None
    visivel_quando: list = field(default_factory=list)
    loja: str | None = None
    inicio: str = ""
    entradas: list = field(default_factory=list)   # [(quando, ir)]
    nos: dict = field(default_factory=dict)        # nome -> No
    terminais: list = field(default_factory=list)
    aposentado: bool = False
    posicao: dict | None = None    # {x, y, z, olhar, dimensao}: o servidor mantém o NPC ali (Q2)
    camera: dict | None = None     # {olhar, distancia, altura}: o enquadramento da conversa (docs/CONVERSA.md)


@dataclass
class Objetivo:
    tipo: str                 # matar coletar falar chegar entregar
    alvo: str                 # mob, item, npc ou lugar
    x: int = 1
    consumir: bool = True
    onde: str | None = None   # lugar:<id> ou marca:<id> da mesa
    no: No | None = None      # falar: a fala do NPC-alvo enquanto a quest está ativa
    para: str | None = None   # entregar: o NPC que recebe
    item: object = None       # entregar/coletar: id ou objeto do item


@dataclass
class Oferta:
    fala: str
    aceitar: str = "Aceito."
    recusar: str | None = None
    entrada: bool = True
    ao_aceitar: list = field(default_factory=list)
    gesto: str | None = None
    plano: str | None = None


@dataclass
class NaoPronto:
    opcao: str
    fala: str
    resposta: str
    gesto: str | None = None
    plano: str | None = None


@dataclass
class Entrega:
    fala: str
    entregar: str = "Aqui está."
    ir: str | None = None
    gesto: str | None = None
    plano: str | None = None


@dataclass
class OpcaoEscolha:
    texto: str
    efeitos: list = field(default_factory=list)
    ir: str | None = None


@dataclass
class Escolha:
    id: str
    pergunta: str
    opcoes: dict           # nome -> OpcaoEscolha


@dataclass
class Quest:
    id: str
    regiao: str
    arco: str
    arquivo: str
    titulo: str
    diario: str = ""
    tipo: str = "lateral"
    oferece: str | None = None
    entrega: str | None = None
    requer: list = field(default_factory=list)
    objetivos: list = field(default_factory=list)
    recompensas: list = field(default_factory=list)
    produz: list = field(default_factory=list)       # ids de marco
    escolha: Escolha | None = None
    global_: bool = False
    terminais: list = field(default_factory=list)
    aposentada: bool = False
    oferta: Oferta | None = None
    aceito: No | None = None
    nao_pronto: NaoPronto | None = None
    lembrete: No | None = None
    fala_entrega: Entrega | None = None
    entregue: No | None = None
    peso: int = 1                 # contrato: chance no sorteio do quadro
    quando: list = field(default_factory=list)   # contrato: condições do mundo para entrar no sorteio


@dataclass
class Quadro:
    """Quadro de contratos (Q5, HISTORIA_MODELO.md seção 13): vagas sorteadas a cada `horas` horas reais."""
    id: str
    regiao: str
    arquivo: str
    nome: str
    vagas: int = 4
    horas: int = 6
    atendente: str | None = None             # NPC do balcão: recebe os contratos sem 'entrega'
    contratos: list | None = None            # None = todos os contratos da região


@dataclass
class Evento:
    id: str
    regiao: str
    arquivo: str
    nome: str
    descricao: str = ""


@dataclass
class Roteiro:
    id: str
    arquivo: str
    classe: str | None
    passos: list
    esperado: list


@dataclass
class Historia:
    raiz: Path
    mundo: dict
    npcs: dict = field(default_factory=dict)
    quests: dict = field(default_factory=dict)
    contratos: dict = field(default_factory=dict)    # id -> Quest (tipo contrato): fora do grafo da história
    quadros: dict = field(default_factory=dict)      # id -> Quadro
    eventos: dict = field(default_factory=dict)
    roteiros: dict = field(default_factory=dict)
    arcos: dict = field(default_factory=dict)        # "regiao/arco" -> dict do arco.yaml
    canone: dict = field(default_factory=dict)
    ids: dict = field(default_factory=dict)
    problemas: list = field(default_factory=list)

    @property
    def nivel_max(self) -> int:
        return int(self.mundo.get("nivel_max", 50))

    @property
    def classes_iniciais(self) -> list[str]:
        return list(self.mundo.get("classes_iniciais") or [])

    @property
    def evolucoes(self) -> dict:
        return dict(self.mundo.get("evolucoes") or {})

    @property
    def faccoes(self) -> dict:
        return dict(self.mundo.get("faccoes") or {})

    @property
    def regioes(self) -> dict:
        return dict(self.mundo.get("regioes") or {})

    def linhagem(self, classe: str) -> set[str]:
        """A classe e todas as evoluções dela (para "classe mage+")."""
        out, fila = set(), [classe]
        while fila:
            c = fila.pop()
            if c in out:
                continue
            out.add(c)
            fila.extend(self.evolucoes.get(c) or [])
        return out


# --------------------------------------------------------------------------------------------- leitura

class _Leitor:
    def __init__(self, historia: Historia):
        self.h = historia

    def erro(self, onde, msg):
        self.h.problemas.append(Problema("H00", ERRO, onde, msg))

    def rel(self, p: Path) -> str:
        try:
            return p.relative_to(self.h.raiz.parent).as_posix()
        except ValueError:
            return p.as_posix()

    def yaml(self, p: Path):
        try:
            return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            self.erro(self.rel(p), f"YAML inválido: {e}")
            return None

    def chaves(self, onde, d, permitidas, obrigatorias=()):
        if not isinstance(d, dict):
            self.erro(onde, f"esperava um objeto, veio {type(d).__name__}")
            return False
        ok = True
        for k in d:
            if k not in permitidas:
                self.erro(onde, f"chave desconhecida '{k}' (permitidas: {', '.join(sorted(permitidas))})")
                ok = False
        for k in obrigatorias:
            if k not in d or d[k] in (None, ""):
                self.erro(onde, f"falta a chave '{k}'")
                ok = False
        return ok

    def conds(self, onde, lista):
        try:
            return C.condicoes(lista)
        except C.ErroDeSintaxe as e:
            self.erro(onde, str(e))
            return []

    def efs(self, onde, lista):
        try:
            return C.efeitos(lista)
        except C.ErroDeSintaxe as e:
            self.erro(onde, str(e))
            return []

    # ----- nós de fala

    def opcao(self, onde, d) -> Opcao | None:
        if not self.chaves(onde, d, {"texto", "ir", "quando", "efeitos"}, ("texto",)):
            return None
        return Opcao(str(d["texto"]), d.get("ir"), self.conds(onde, d.get("quando")),
                     self.efs(onde, d.get("efeitos")))

    def no(self, onde, d) -> No | None:
        if d is None:
            return None
        if not self.chaves(onde, d, {"fala", "resposta", "opcoes", "gesto", "plano"}, ("fala",)):
            return None
        if "resposta" in d and "opcoes" in d:
            self.erro(onde, "use 'resposta' (uma opção que encerra) ou 'opcoes', não os dois")
        opcoes = []
        if d.get("resposta"):
            opcoes = [Opcao(str(d["resposta"]))]
        for i, o in enumerate(d.get("opcoes") or []):
            op = self.opcao(f"{onde}.opcoes[{i}]", o)
            if op:
                opcoes.append(op)
        return No(str(d["fala"]), opcoes, *self.atuacao(onde, d))

    def atuacao(self, onde, d) -> tuple[str | None, str | None]:
        """O gesto e o plano de câmera de uma fala (docs/CONVERSA.md)."""
        for chave, ha in (("gesto", GESTOS), ("plano", PLANOS)):
            if d.get(chave) is not None and d[chave] not in ha:
                self.erro(onde, f"{chave} '{d[chave]}' não existe (há: {', '.join(ha)})")
        return d.get("gesto"), d.get("plano")

    # ----- npc

    def npc(self, regiao: str, p: Path):
        d = self.yaml(p)
        if d is None:
            return
        onde = f"npc:{p.stem}"
        permitidas = {"nome", "titulo", "aparencia", "faccao", "ocupante", "visivel_quando", "loja", "inicio",
                      "entradas", "nos", "terminais", "aposentado", "posicao", "camera"}
        if not self.chaves(onde, d, permitidas, ("nome", "inicio", "nos")):
            return
        nos = {}
        for nome, nd in (d.get("nos") or {}).items():
            if not ID_RX.match(str(nome)):
                self.erro(onde, f"nome de nó '{nome}' inválido (só a-z, 0-9 e _)")
            no = self.no(f"{onde}.nos.{nome}", nd)
            if no:
                nos[str(nome)] = no
        entradas = []
        for i, e in enumerate(d.get("entradas") or []):
            o = f"{onde}.entradas[{i}]"
            if self.chaves(o, e, {"quando", "ir"}, ("quando", "ir")):
                entradas.append((self.conds(o, e["quando"]), str(e["ir"])))
        self.h.npcs[p.stem] = Npc(
            id=p.stem, regiao=regiao, arquivo=self.rel(p), nome=str(d["nome"]), titulo=str(d.get("titulo") or ""),
            aparencia=d.get("aparencia"), faccao=d.get("faccao"), ocupante=d.get("ocupante"),
            visivel_quando=self.conds(onde, d.get("visivel_quando")), loja=d.get("loja"), inicio=str(d["inicio"]),
            entradas=entradas, nos=nos, terminais=list(d.get("terminais") or []),
            aposentado=bool(d.get("aposentado", False)), posicao=self.posicao(onde, d.get("posicao")),
            camera=self.camera(onde, d.get("camera")))

    def camera(self, onde, d):
        if d is None:
            return None
        if not self.chaves(f"{onde}.camera", d, {"olhar", "distancia", "altura"}):
            return None
        try:
            return {k: float(v) for k, v in d.items()}
        except (TypeError, ValueError):
            self.erro(f"{onde}.camera", "olhar, distancia e altura precisam ser números")
            return None

    def posicao(self, onde, d):
        if d is None:
            return None
        if not self.chaves(f"{onde}.posicao", d, {"x", "y", "z", "olhar", "dimensao"}, ("x", "y", "z")):
            return None
        try:
            return {"x": float(d["x"]), "y": float(d["y"]), "z": float(d["z"]),
                    "olhar": float(d.get("olhar", 0)), "dimensao": str(d.get("dimensao") or "minecraft:overworld")}
        except (TypeError, ValueError):
            self.erro(f"{onde}.posicao", "x, y, z e olhar precisam ser números")
            return None

    # ----- quest

    def objetivo(self, onde, d) -> Objetivo | None:
        tipos = [k for k in ("matar", "coletar", "falar", "chegar", "entregar") if k in (d or {})]
        if not isinstance(d, dict) or len(tipos) != 1:
            self.erro(onde, "cada objetivo tem exatamente um de: matar, coletar, falar, chegar, entregar")
            return None
        tipo = tipos[0]
        permitidas = {tipo, "onde"} | {"coletar": {"consumir"}, "falar": {"conversa"}, "entregar": {"para"}}.get(tipo, set())
        if not self.chaves(onde, d, permitidas):
            return None
        valor = d[tipo]
        if tipo == "falar":
            return Objetivo(tipo, str(valor), onde=d.get("onde"), no=self.no(f"{onde}.conversa", d.get("conversa")))
        if tipo == "chegar":
            return Objetivo(tipo, str(valor), onde=str(valor))
        if isinstance(valor, dict):          # item com componentes: {item: {...}, x: N}
            e = self.efs(onde, [valor])
            if not e:
                return None
            alvo, (obj, x) = e[0].alvo, e[0].valor
        else:
            m = re.match(rf"^({C.NSID})(?:\s+x(\d+))?$", " ".join(str(valor).split()))
            if not m:
                self.erro(onde, f"{tipo}: esperava '<namespace:id> xN', veio {valor!r}")
                return None
            alvo, obj, x = m.group(1), m.group(1), int(m.group(2) or 1)
        if tipo == "entregar" and not d.get("para"):
            self.erro(onde, "entregar pede 'para: <npc>'")
        return Objetivo(tipo, alvo, x=x, consumir=bool(d.get("consumir", True)), onde=d.get("onde"),
                        para=d.get("para"), item=obj)

    def quest(self, regiao: str, arco: str, p: Path):
        d = self.yaml(p)
        if d is None:
            return
        onde = f"quest:{p.stem}"
        permitidas = {"tipo", "titulo", "diario", "oferece", "entrega", "requer", "objetivos", "recompensas",
                      "produz", "escolha", "falas", "global", "terminais", "aposentada"}
        if not self.chaves(onde, d, permitidas, ("titulo", "objetivos")):
            return
        tipo = d.get("tipo", "lateral")
        if tipo not in ("principal", "arco", "lateral", "contrato", "rumor"):
            self.erro(onde, f"tipo '{tipo}' inválido (principal, arco, lateral, contrato, rumor)")
        if tipo == "contrato":
            self.erro(onde, "contrato não mora em arco: vai em historia/<regiao>/contratos/ (seção 13)")
        objetivos = [o for i, od in enumerate(d.get("objetivos") or [])
                     if (o := self.objetivo(f"{onde}.objetivos[{i}]", od))]
        if not objetivos:
            self.erro(onde, "a quest precisa de pelo menos um objetivo")
        q = Quest(id=p.stem, regiao=regiao, arco=arco, arquivo=self.rel(p), titulo=str(d["titulo"]),
                  diario=str(d.get("diario") or ""), tipo=tipo, oferece=d.get("oferece"), entrega=d.get("entrega"),
                  requer=self.conds(onde, d.get("requer")), objetivos=objetivos,
                  recompensas=self.efs(onde, d.get("recompensas")), produz=list(d.get("produz") or []),
                  global_=bool(d.get("global", False)), terminais=list(d.get("terminais") or []),
                  aposentada=bool(d.get("aposentada", False)))
        for m in q.produz:
            if not ID_RX.match(str(m)):
                self.erro(onde, f"produz: '{m}' não é um id de marco (só a-z, 0-9 e _)")
        if d.get("escolha") is not None:
            e = d["escolha"]
            o = f"{onde}.escolha"
            if self.chaves(o, e, {"id", "pergunta", "opcoes"}, ("id", "opcoes")):
                opcoes = {}
                for nome, od in (e["opcoes"] or {}).items():
                    oo = f"{o}.opcoes.{nome}"
                    if self.chaves(oo, od, {"texto", "efeitos", "ir"}, ("texto",)):
                        opcoes[str(nome)] = OpcaoEscolha(str(od["texto"]), self.efs(oo, od.get("efeitos")), od.get("ir"))
                if len(opcoes) < 2:
                    self.erro(o, "uma escolha precisa de pelo menos 2 opções")
                q.escolha = Escolha(str(e["id"]), str(e.get("pergunta") or ""), opcoes)
        f = d.get("falas") or {}
        o = f"{onde}.falas"
        if self.chaves(o, f, {"oferta", "aceito", "nao_pronto", "lembrete", "entrega", "entregue"}):
            if f.get("oferta") is not None and self.chaves(
                    f"{o}.oferta", f["oferta"], {"fala", "aceitar", "recusar", "entrada", "ao_aceitar", "gesto", "plano"}, ("fala",)):
                of = f["oferta"]
                q.oferta = Oferta(str(of["fala"]), str(of.get("aceitar") or "Aceito."), of.get("recusar"),
                                  bool(of.get("entrada", True)), self.efs(f"{o}.oferta", of.get("ao_aceitar")),
                                  *self.atuacao(f"{o}.oferta", of))
            if f.get("nao_pronto") is not None and self.chaves(
                    f"{o}.nao_pronto", f["nao_pronto"], {"opcao", "fala", "resposta", "gesto", "plano"}, ("opcao", "fala", "resposta")):
                n = f["nao_pronto"]
                q.nao_pronto = NaoPronto(str(n["opcao"]), str(n["fala"]), str(n["resposta"]),
                                         *self.atuacao(f"{o}.nao_pronto", n))
            if f.get("entrega") is not None and self.chaves(
                    f"{o}.entrega", f["entrega"], {"fala", "entregar", "ir", "gesto", "plano"}, ("fala",)):
                en = f["entrega"]
                q.fala_entrega = Entrega(str(en["fala"]), str(en.get("entregar") or "Aqui está."), en.get("ir"),
                                         *self.atuacao(f"{o}.entrega", en))
            q.aceito = self.no(f"{o}.aceito", f.get("aceito"))
            q.lembrete = self.no(f"{o}.lembrete", f.get("lembrete"))
            q.entregue = self.no(f"{o}.entregue", f.get("entregue"))
        if q.id in self.h.quests:
            self.erro(onde, f"id repetido: também em {self.h.quests[q.id].arquivo}")
        self.h.quests[q.id] = q

    def contrato(self, regiao: str, p: Path):
        """historia/<regiao>/contratos/<id>.yaml: quest repetível do quadro, sem falas e sem fatos."""
        d = self.yaml(p)
        if d is None:
            return
        onde = f"contrato:{p.stem}"
        permitidas = {"tipo", "titulo", "diario", "requer", "objetivos", "recompensas", "entrega", "quando",
                      "peso", "aposentada"}
        if not self.chaves(onde, d, permitidas, ("titulo", "objetivos")):
            return
        if d.get("tipo", "contrato") != "contrato":
            self.erro(onde, "em contratos/ o tipo é sempre 'contrato'")
        objetivos = [o for i, od in enumerate(d.get("objetivos") or [])
                     if (o := self.objetivo(f"{onde}.objetivos[{i}]", od))]
        if not objetivos:
            self.erro(onde, "o contrato precisa de pelo menos um objetivo")
        peso = d.get("peso", 1)
        if not isinstance(peso, int) or peso < 1:
            self.erro(onde, f"peso: esperava um inteiro >= 1, veio {peso!r}")
            peso = 1
        q = Quest(id=p.stem, regiao=regiao, arco="", arquivo=self.rel(p), titulo=str(d["titulo"]),
                  diario=str(d.get("diario") or ""), tipo="contrato", entrega=d.get("entrega"),
                  requer=self.conds(onde, d.get("requer")), objetivos=objetivos,
                  recompensas=self.efs(onde, d.get("recompensas")), aposentada=bool(d.get("aposentada", False)),
                  peso=peso, quando=self.conds(f"{onde}.quando", d.get("quando")))
        if q.id in self.h.contratos:
            self.erro(onde, f"id repetido: também em {self.h.contratos[q.id].arquivo}")
        self.h.contratos[q.id] = q

    def quadros(self, regiao: str, p: Path):
        """historia/<regiao>/quadros.yaml: {id: {nome, vagas, horas, atendente, contratos}}."""
        d = self.yaml(p)
        if d is None:
            return
        if not isinstance(d, dict):
            self.erro(self.rel(p), "esperava um mapa {id do quadro: {...}}")
            return
        for qid, qd in d.items():
            onde = f"quadro:{qid}"
            if not self.chaves(onde, qd, {"nome", "vagas", "horas", "atendente", "contratos"}, ("nome",)):
                continue
            vagas, horas = qd.get("vagas", 4), qd.get("horas", 6)
            for campo, v, lim in (("vagas", vagas, 12), ("horas", horas, 24 * 7)):
                if not isinstance(v, int) or not 1 <= v <= lim:
                    self.erro(onde, f"{campo}: esperava um inteiro de 1 a {lim}, veio {v!r}")
            lista = qd.get("contratos")
            if lista is not None and not isinstance(lista, list):
                self.erro(onde, "'contratos' deve ser uma lista de ids")
                lista = []
            if str(qid) in self.h.quadros:
                self.erro(onde, f"id repetido: também em {self.h.quadros[str(qid)].arquivo}")
            self.h.quadros[str(qid)] = Quadro(str(qid), regiao, self.rel(p), str(qd["nome"]),
                                              vagas if isinstance(vagas, int) else 4,
                                              horas if isinstance(horas, int) else 6,
                                              qd.get("atendente"), None if lista is None else [str(x) for x in lista])

    def arco(self, p: Path) -> dict:
        """arco.yaml: o resumo e a interface do arco (o que consome de fora e o que entrega para fora, H19)."""
        onde = self.rel(p)
        d = self.yaml(p)
        if d is None or not self.chaves(onde, d, ARCO_CHAVES, ("titulo", "premissa")):
            return {} if not isinstance(d, dict) else d
        for campo in ("npcs", "consome", "produz"):
            v = d.get(campo)
            if v is None:
                continue
            if not isinstance(v, list):
                self.erro(onde, f"'{campo}' deve ser uma lista")
                d[campo] = []
                continue
            if campo in ("consome", "produz"):
                for item in v:
                    try:
                        C.chave_de_fato(item)
                    except C.ErroDeSintaxe as e:
                        self.erro(onde, f"{campo}: {e}")
        g = d.get("gancho")
        if g is not None and not (isinstance(g, str) and g.startswith("marca:")):
            self.erro(onde, f"gancho: '{g}' deve ser marca:<id> (o gancho da mesa que originou o arco)")
        return d

    def evento(self, regiao, p):
        d = self.yaml(p)
        if d is None:
            return
        if self.chaves(f"evento:{p.stem}", d, {"nome", "descricao"}, ("nome",)):
            self.h.eventos[p.stem] = Evento(p.stem, regiao, self.rel(p), str(d["nome"]), str(d.get("descricao") or ""))

    def roteiro(self, p):
        d = self.yaml(p)
        if d is None:
            return
        if self.chaves(f"roteiro:{p.stem}", d, {"classe", "passos", "esperado", "nota"}, ("passos", "esperado")):
            self.h.roteiros[p.stem] = Roteiro(p.stem, self.rel(p), d.get("classe"), list(d["passos"] or []),
                                              list(d["esperado"] or []))


def carregar(raiz: Path) -> Historia:
    raiz = Path(raiz)
    mundo = {}
    h = Historia(raiz=raiz, mundo=mundo)
    L = _Leitor(h)
    mp = raiz / "mundo.yaml"
    if mp.exists():
        mundo = L.yaml(mp) or {}
        L.chaves("historia/mundo.yaml", mundo,
                 {"nivel_max", "classes_iniciais", "evolucoes", "faccoes", "regioes"}, ("classes_iniciais", "regioes"))
        h.mundo = mundo
    else:
        L.erro("historia/mundo.yaml", "arquivo não existe")
    for regiao in sorted(h.regioes):
        rd = raiz / regiao
        if not rd.is_dir():
            continue
        for p in sorted((rd / "npcs").glob("*.yaml")):
            L.npc(regiao, p)
        for p in sorted((rd / "eventos").glob("*.yaml")):
            L.evento(regiao, p)
        for p in sorted((rd / "contratos").glob("*.yaml")):
            L.contrato(regiao, p)
        if (rd / "quadros.yaml").exists():
            L.quadros(regiao, rd / "quadros.yaml")
        for ad in sorted(x for x in (rd / "arcos").glob("*") if x.is_dir()):
            arco = f"{regiao}/{ad.name}"
            ap = ad / "arco.yaml"
            h.arcos[arco] = L.arco(ap) if ap.exists() else {}
            for p in sorted(ad.glob("*.yaml")):
                if p.name != "arco.yaml":
                    L.quest(regiao, arco, p)
    for d in sorted(x for x in raiz.iterdir() if x.is_dir() and x.name not in h.regioes and x.name != "roteiros"):
        L.erro(L.rel(d), f"pasta '{d.name}' não é uma região de mundo.yaml (regioes)")
    for p in sorted((raiz / "roteiros").glob("*.yaml")):
        L.roteiro(p)
    for nome, attr in (("canone.lock.json", "canone"), ("ids.json", "ids")):
        p = raiz / nome
        if p.exists():
            try:
                setattr(h, attr, json.loads(p.read_text(encoding="utf-8")))
            except json.JSONDecodeError as e:
                L.erro(f"historia/{nome}", f"JSON inválido: {e}")
    for i in list(h.npcs) + list(h.quests) + list(h.contratos) + list(h.eventos) + list(h.quadros):
        if not ID_RX.match(i):
            L.erro(i, "o nome do arquivo vira id: use só a-z, 0-9 e _")
    dup = set(h.npcs) & set(h.quests)
    for i in sorted(dup):
        L.erro(f"npc:{i}", "o mesmo id é NPC e quest; use ids diferentes")
    for i in sorted(set(h.contratos) & (set(h.quests) | set(h.npcs))):
        L.erro(f"contrato:{i}", "o id do contrato já é de uma quest ou NPC; use outro (no mod é tudo quest)")
    return h
