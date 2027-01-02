"""Formato de dados da vitrine: leitura e checagem (docs/MESA_FORMATO.md).

Regras gerais:
- Toda entidade tem um `id` estável (minúsculas, dígitos e _), igual ao nome do arquivo.
- Referências entre entidades são "tipo:id" (ex.: "construcao:ferraria"). O filho aponta para o pai
  (construção -> lugar, ocupante -> construção); o caminho inverso é calculado aqui, nunca escrito.
- Posições são locais à vitrine (x, z a partir do canto noroeste); `mundo()` converte para o mundo.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import distritos as distritos_

from . import FORMATO

ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")
REF_RE = re.compile(r"^(lugar|construcao|ocupante|marca|rio|lago|pincel|cena):([a-z][a-z0-9_]*)$")

TIPOS_LUGAR = {"capital", "vila", "sitio", "ruina", "marco", "dungeon", "bancada"}
ESTADOS_LUGAR = {"ideia", "ficha", "aprovada", "construida"}
ESTADOS_CONSTRUCAO = {"ideia", "ficha", "silhueta", "modulos", "interior", "desgaste", "revisao",
                      "aprovada", "no_jogo"}
GERADORES = {"arquivo", "variante"}
TIPOS_MARCA = {"area", "linha", "alfinete", "posicao", "gancho"}   # gancho: "uma quest aqui, sobre isto" (Q3)
AUTORES = {"usuario", "ia"}
ESTADOS_MARCA = {"proposta", "aceita", "feita", "descartada"}
CLASSES_MARCA = {         # em ordem: a primeira é a que a página oferece primeiro
    "area": ("lote", "relevo", "assentamento", "plantacao", "pasto", "bosque", "campo_florido", "praca", "nao_construir",
             "nivelar", "elevar", "baixar", "suavizar", "lago", "outra"),
    "linha": ("estrada", "trilha", "cerca", "muro", "rio", "escarpa", "costa", "outra"),
}
# o ponto do mapa (CAMPINA_ESCULTURA.md, M0): um alfinete com `poi: {n, tipo}` é o ponto numerado do rascunho.
# G lugar grande, Q side quest, E exploração, C covil ou caverna, M maravilha candidata. Escarpa, costa e lago são
# traçados do rascunho: a página desenha, o `construir` ainda não usa (o relevo da M1/M2 lê deles).
TIPOS_POI = ("G", "Q", "E", "C", "M")
# áreas que mexem no relevo (MESA_PAGINA.md, seção 4.1): viram pinceladas no fim do relevo
CLASSES_TERRENO = ("nivelar", "elevar", "baixar", "suavizar")
BORDAS_TERRENO = ("talude", "arrimo")
# o lote (E4b, MESA_LOTE.md): área com o programa no `texto` e a etapa em `etapa` (o `estado` é o da marca)
ETAPAS_LOTE = ("rabisco", "entrevista", "implantacao", "desenho", "aprovado", "no_jogo")
LOTE_CONSTROI = ("aprovado", "no_jogo")          # só lote nessas etapas vai para o jogo no `mesa construir`
TIPOS_LIGACAO = {"estrada", "trilha", "quest", "comercio", "parentesco", "vista", "rio"}


class ErroFormato(Exception):
    pass


@dataclass
class Entidade:
    tipo: str
    id: str
    arquivo: Path
    dados: dict
    # calculado: quem aponta para esta entidade, "tipo:id" -> campo
    filhos: list[tuple[str, str]] = field(default_factory=list)
    distrito: str | None = None          # a pasta distritos/<d>/ de onde veio (None = a da vitrine)

    @property
    def ref(self) -> str:
        return f"{self.tipo}:{self.id}"


@dataclass
class Vitrine:
    pasta: Path
    config: dict
    lugares: dict[str, Entidade]
    construcoes: dict[str, Entidade]
    ocupantes: dict[str, Entidade]
    marcas: list[dict]
    terreno: list[dict]                  # os pincéis valendo (sem os de `estado: proposta`)
    agua: dict[str, list[dict]]
    vegetacao: dict = field(default_factory=dict)     # {'chao': {...}, 'arvores': {...}} (E3, sessão 2)
    # pincéis de `estado: proposta` (o /relevo, MESA_RELEVO.md R1): só a prévia os vê; o construir, não
    terreno_propostas: list[dict] = field(default_factory=list)
    erros: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    distritos: dict[str, dict] = field(default_factory=dict)      # id -> distrito.yaml (mesa/distritos.py)

    @property
    def id(self) -> str:
        return self.config["id"]

    @property
    def semente(self) -> str:
        """O nome de que saem as sementes do ruído (relevo, chão, árvores, teto das câmaras). É o id, a não ser
        que o vitrine.yaml diga `semente:`. O ensaio guarda `semente: campina` para continuar igual ao mundo
        que foi para o jogo quando ainda se chamava campina."""
        return str(self.config.get("semente") or self.id)

    @property
    def semente_teto(self) -> str:
        """O teto das câmaras é um ruído só por pacote: no mundo oficial, o mesmo para todas as regiões."""
        return "mundo oficial" if (self.config.get("mundo") or {}).get("oficial") else self.semente

    def mundo(self, x: float, z: float) -> tuple[float, float]:
        o = self.config["origem_mundo"]
        return o["x"] + x, o["z"] + z

    def busca(self, ref: str) -> Entidade | None:
        m = REF_RE.match(ref or "")
        if not m:
            return None
        tabela = {"lugar": self.lugares, "construcao": self.construcoes, "ocupante": self.ocupantes}.get(m[1])
        return tabela.get(m[2]) if tabela is not None else None


def _yaml(p: Path):
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ErroFormato(f"{p.name}: YAML inválido: {e}") from e


def _entidades(pasta: Path, tipo: str, erros: list[str], out: dict | None = None, distrito=None) -> dict[str, Entidade]:
    out = {} if out is None else out
    if not pasta.is_dir():
        return out
    for p in sorted(pasta.glob("*.yaml")):
        try:
            d = _yaml(p) or {}
        except ErroFormato as e:
            erros.append(str(e))
            continue
        if not isinstance(d, dict):
            erros.append(f"{tipo}/{p.name}: o arquivo precisa ser um mapa")
            continue
        eid = d.get("id")
        if eid != p.stem:
            erros.append(f"{tipo}/{p.name}: id '{eid}' diferente do nome do arquivo")
            continue
        if not ID_RE.match(eid):
            erros.append(f"{tipo}/{p.name}: id inválido (use minúsculas, dígitos e _)")
            continue
        if eid in out:
            erros.append(f"{tipo}:{eid} existe em duas pastas: {out[eid].arquivo.parent} e {p.parent}")
            continue
        out[eid] = Entidade(tipo, eid, p, d, distrito=distrito)
    return out


def _lista_yaml(pasta: Path, erros: list[str], distrito: str | None = None) -> list[dict]:
    """Junta as listas `itens:` de todos os .yaml de uma pasta (terreno/, agua/)."""
    out = []
    if not pasta.is_dir():
        return out
    for p in sorted(pasta.glob("*.yaml")):
        try:
            d = _yaml(p) or {}
        except ErroFormato as e:
            erros.append(str(e))
            continue
        for it in d.get("itens") or []:
            if distrito:
                out.append({**it, "_arquivo": f"distritos/{distrito}/{pasta.name}/{p.name}", "_distrito": distrito})
            else:
                out.append({**it, "_arquivo": p.name})
    return out


def carregar(pasta: Path) -> Vitrine:
    pasta = Path(pasta)
    erros: list[str] = []
    cfg_p = pasta / "vitrine.yaml"
    if not cfg_p.exists():
        raise ErroFormato(f"{pasta}: falta vitrine.yaml")
    cfg = _yaml(cfg_p) or {}
    todas = distritos_.pastas(pasta)
    distritos, marcas, agua, veg = {}, [], {}, {"chao": [], "arvores": [], "fundo": [], "luzes": []}
    lugares, construcoes, ocupantes, terreno = {}, {}, {}, []
    for d, p in todas:
        prefixo = f"distritos/{d}/" if d else ""
        if d:
            try:
                distritos[d] = _yaml(p / "distrito.yaml") or {}
            except ErroFormato as e:
                erros.append(f"{prefixo}{e}")
                distritos[d] = {}
        if (p / "marcas.json").exists():
            try:
                raw = json.loads((p / "marcas.json").read_text(encoding="utf-8"))
                marcas += raw.get("marcas", [])
                if raw.get("formato") != FORMATO:
                    erros.append(f"{prefixo}marcas.json: formato {raw.get('formato')} (esperado {FORMATO})")
            except json.JSONDecodeError as e:
                erros.append(f"{prefixo}marcas.json: JSON inválido: {e}")
        for nome in ("rios", "lagos", "cachoeiras"):
            if (p / "agua" / f"{nome}.yaml").exists():
                try:
                    its = (_yaml(p / "agua" / f"{nome}.yaml") or {}).get("itens") or []
                    agua[nome] = agua.get(nome, []) + ([{**it, "_distrito": d} for it in its] if d else its)
                except ErroFormato as e:
                    erros.append(f"{prefixo}{e}")
        for nome in veg:
            if (p / "vegetacao" / f"{nome}.yaml").exists():
                try:
                    veg[nome].append((d, _yaml(p / "vegetacao" / f"{nome}.yaml") or {}))
                except ErroFormato as e:
                    erros.append(f"{prefixo}{e}")
        _entidades(p / "lugares", "lugar", erros, lugares, d)
        _entidades(p / "construcoes", "construcao", erros, construcoes, d)
        _entidades(p / "ocupantes", "ocupante", erros, ocupantes, d)
        terreno += _lista_yaml(p / "terreno", erros, d)
    vegetacao = {nome: distritos_.juntar_vegetacao(nome, partes, erros) for nome, partes in veg.items() if partes}
    gerais = distritos_.chao_dos_distritos(distritos)
    if gerais and "chao" in vegetacao:
        vegetacao["chao"]["areas"] = gerais + (vegetacao["chao"].get("areas") or [])
    v = Vitrine(
        pasta=pasta, config=cfg,
        lugares=lugares,
        construcoes=construcoes,
        ocupantes=ocupantes,
        marcas=marcas,
        terreno=[],
        agua=agua,
        vegetacao=vegetacao,
        erros=erros,
        distritos=distritos,
    )
    for it in terreno:
        (v.terreno_propostas if it.get("estado") == "proposta" else v.terreno).append(it)
    _checar(v)
    if not v.erros:
        from .censo import checar as checar_censos
        for c in checar_censos(v):
            v.erros += [f"censo de {c.lugar}: {e}" for e in c.erros]
            v.avisos += [f"censo de {c.lugar}: {a}" for a in c.avisos]
    return v


# ---------------------------------------------------------------- checagem

def _pos(v: Vitrine, onde: str, pos, *, fora_ok=False):
    if pos is None:
        return
    if not isinstance(pos, dict) or "x" not in pos or "z" not in pos:
        v.erros.append(f"{onde}: posicao precisa de x e z")
        return
    t = v.config.get("tamanho", {})
    if not fora_ok and not (0 <= pos["x"] < t.get("x", 0) and 0 <= pos["z"] < t.get("z", 0)):
        v.erros.append(f"{onde}: posicao ({pos['x']}, {pos['z']}) fora da vitrine")


def _enum(v: Vitrine, onde: str, campo: str, valor, permitidos: set[str], obrigatorio=True):
    if valor is None and not obrigatorio:
        return
    if valor not in permitidos:
        v.erros.append(f"{onde}: {campo} '{valor}' não é um de {sorted(permitidos)}")


def _ref(v: Vitrine, onde: str, ref, tipos: tuple[str, ...]) -> Entidade | None:
    m = REF_RE.match(ref or "")
    if not m or m[1] not in tipos:
        v.erros.append(f"{onde}: referência '{ref}' inválida (esperado {' ou '.join(t + ':<id>' for t in tipos)})")
        return None
    alvo = v.busca(ref)
    if alvo is None and m[1] in ("lugar", "construcao", "ocupante"):
        v.erros.append(f"{onde}: '{ref}' não existe")
    return alvo


def _ligacoes(v: Vitrine, e: Entidade):
    for i, lg in enumerate(e.dados.get("ligacoes") or []):
        onde = f"{e.ref} ligacoes[{i}]"
        if not isinstance(lg, dict):
            v.erros.append(f"{onde}: precisa ser um mapa {{para, tipo}}")
            continue
        _ref(v, onde, lg.get("para"), ("lugar", "construcao", "ocupante"))
        _enum(v, onde, "tipo", lg.get("tipo"), TIPOS_LIGACAO)


def _checar(v: Vitrine):
    c = v.config
    if c.get("formato") != FORMATO:
        v.erros.append(f"vitrine.yaml: formato {c.get('formato')} (esperado {FORMATO})")
    for k in ("id", "nome", "tamanho", "origem_mundo", "nivel_do_mar", "mundo"):
        if k not in c:
            v.erros.append(f"vitrine.yaml: falta '{k}'")
    if v.erros:
        return
    if c["id"] != v.pasta.name:
        v.erros.append(f"vitrine.yaml: id '{c['id']}' diferente da pasta '{v.pasta.name}'")
    for k in ("x", "z"):
        if c["origem_mundo"].get(k, 1) % 16:
            v.avisos.append(f"vitrine.yaml: origem_mundo.{k} não é múltiplo de 16 (chunks cortados na borda)")

    for e in v.lugares.values():
        d = e.dados
        _enum(v, e.ref, "tipo", d.get("tipo"), TIPOS_LUGAR)
        _enum(v, e.ref, "estado", d.get("estado"), ESTADOS_LUGAR)
        _pos(v, e.ref, d.get("posicao"), fora_ok=d.get("tipo") == "bancada")
        if d.get("estado") in ("aprovada", "construida"):
            ficha = d.get("ficha") or {}
            for k in ("economia", "assinatura"):
                if not ficha.get(k):
                    v.erros.append(f"{e.ref}: estado '{d['estado']}' exige ficha.{k}")
        if d.get("lote") is not None:
            r = REF_RE.match(str(d["lote"]))
            if not r or r[1] != "marca":
                v.erros.append(f"{e.ref}: lote '{d['lote']}' inválido (esperado marca:<id>)")
            elif not any(m.get("id") == r[2] and m.get("classe") == "lote" for m in v.marcas if isinstance(m, dict)):
                v.erros.append(f"{e.ref}: lote '{d['lote']}' não é uma marca de lote no marcas.json")
        _ligacoes(v, e)

    for e in v.construcoes.values():
        d = e.dados
        _enum(v, e.ref, "estado", d.get("estado"), ESTADOS_CONSTRUCAO)
        _enum(v, e.ref, "gerador", d.get("gerador"), GERADORES)
        if not d.get("funcao"):
            v.erros.append(f"{e.ref}: falta funcao (regra: nenhuma casa sem função)")
        lugar = None
        if d.get("lugar") is not None:
            lugar = _ref(v, e.ref, d["lugar"], ("lugar",))
            if lugar:
                lugar.filhos.append((e.ref, "lugar"))
        _pos(v, e.ref, d.get("posicao"), fora_ok=bool(lugar and lugar.dados.get("tipo") == "bancada"))
        if d.get("rotacao", 0) not in (0, 90, 180, 270):
            v.erros.append(f"{e.ref}: rotacao precisa ser 0, 90, 180 ou 270")
        nota = d.get("nota_olho")
        if nota is not None and not (isinstance(nota, (int, float)) and 0 <= nota <= 10):
            v.erros.append(f"{e.ref}: nota_olho precisa ser de 0 a 10")
        if d.get("gerador") == "arquivo" and not e.arquivo.with_suffix(".py").exists() \
                and d.get("estado") not in ("ideia", "ficha"):
            v.erros.append(f"{e.ref}: gerador 'arquivo' a partir de 'silhueta' precisa de {e.id}.py")
        if d.get("estado") not in ("ideia",) and not (d.get("assinatura") or "").strip():
            v.erros.append(f"{e.ref}: a partir de 'ficha' precisa de assinatura (objeto visível da porta)")
        _ligacoes(v, e)

    for e in v.ocupantes.values():
        d = e.dados
        if not d.get("oficio"):
            v.erros.append(f"{e.ref}: falta oficio")
        for campo in ("mora_em", "trabalha_em"):
            if d.get(campo) is not None:
                alvo = _ref(v, e.ref, d[campo], ("construcao", "lugar"))
                if alvo:
                    alvo.filhos.append((e.ref, campo))
        if d.get("mora_em") is None and d.get("trabalha_em") is None:
            v.avisos.append(f"{e.ref}: não mora nem trabalha em lugar nenhum")
        _ligacoes(v, e)

    # nenhuma casa sem função: toda construção precisa de alguém ligado a ela, ou de ser marco solitário
    for e in v.construcoes.values():
        if not e.filhos and not e.dados.get("solitaria"):
            v.avisos.append(f"{e.ref}: nenhum ocupante mora ou trabalha aqui (ou marque solitaria: true)")

    v.erros.extend(erros_marcas(v, v.marcas))
    if any(str(m.get("alvo", "")).startswith("cena:") for m in v.marcas if isinstance(m, dict)):
        from .cenas import repetidas
        v.avisos.extend(repetidas(v.marcas))

    vistos: dict[str, str] = {}
    for it in v.terreno + v.terreno_propostas + [x for xs in v.agua.values() for x in xs]:
        iid = it.get("id")
        if not isinstance(iid, str) or not ID_RE.match(iid):
            v.erros.append(f"{it.get('_arquivo', 'agua')}: item sem id válido")
        elif iid in vistos:
            v.erros.append(f"id '{iid}' repetido em terreno/agua")
        vistos[iid] = ""
    if v.distritos:
        distritos_.checar(v)
    for it in v.terreno_propostas:
        for alvo in it.get("substitui") or []:
            if alvo not in {x.get("id") for x in v.terreno}:
                v.erros.append(f"{it.get('_arquivo')}: {it.get('id')} substitui '{alvo}', que não é pincel valendo")


def erros_marcas(v: Vitrine, marcas: list) -> list[str]:
    """Os erros de uma lista de marcas (a página grava só se a lista vier limpa)."""
    antes = v.erros
    v.erros = []
    ids_marca = set()
    tx, tz = v.config["tamanho"]["x"], v.config["tamanho"]["z"]
    for i, m in enumerate(marcas):
        onde = f"marcas.json[{i}]"
        if not isinstance(m, dict):
            v.erros.append(f"{onde}: não é um objeto")
            continue
        mid = m.get("id")
        if not isinstance(mid, str) or not ID_RE.match(mid) or mid in ids_marca:
            v.erros.append(f"{onde}: id ausente, inválido ou repetido")
        ids_marca.add(mid)
        _enum(v, onde, "tipo", m.get("tipo"), TIPOS_MARCA)
        _enum(v, onde, "autor", m.get("autor"), AUTORES)
        _enum(v, onde, "estado", m.get("estado"), ESTADOS_MARCA)
        pts = m.get("pontos") or []
        minimo = {"area": 3, "linha": 2, "alfinete": 1, "posicao": 1, "gancho": 1}.get(m.get("tipo"), 1)
        if len(pts) < minimo:
            v.erros.append(f"{onde}: '{m.get('tipo')}' precisa de pelo menos {minimo} ponto(s)")
        for p in pts:
            if not (isinstance(p, (list, tuple)) and len(p) == 2
                    and all(isinstance(c, (int, float)) for c in p)):
                v.erros.append(f"{onde}: ponto {p!r} não é [x, z]")
                break
            if not (0 <= p[0] < tx and 0 <= p[1] < tz):
                v.erros.append(f"{onde}: ponto {p!r} fora da vitrine (coordenada local)")
                break
        classes = CLASSES_MARCA.get(m.get("tipo"))
        if classes is not None and m.get("classe") is not None and m["classe"] not in classes:
            v.erros.append(f"{onde}: classe '{m['classe']}' (permitidas: {', '.join(sorted(classes))})")
        if m.get("tipo") == "area" and m.get("classe") in CLASSES_TERRENO:
            for campo, lo, hi in (("altura", -60, 300), ("quanto", 1, 40), ("largura", 1, 40)):
                val = m.get(campo)
                if val is not None and not (isinstance(val, (int, float)) and lo <= val <= hi):
                    v.erros.append(f"{onde}: {campo} {val!r} (de {lo} a {hi})")
            if m.get("borda", "talude") not in BORDAS_TERRENO:
                v.erros.append(f"{onde}: borda '{m.get('borda')}' (use {', '.join(BORDAS_TERRENO)})")
        if m.get("classe") == "lote":
            if m.get("tipo") != "area":
                v.erros.append(f"{onde}: lote tem de ser área")
            if m.get("etapa", "rabisco") not in ETAPAS_LOTE:
                v.erros.append(f"{onde}: etapa '{m.get('etapa')}' (use {', '.join(ETAPAS_LOTE)})")
        cx = m.get("caixa")
        if cx is not None and not (isinstance(cx, list) and len(cx) == 4 and all(isinstance(c, (int, float)) for c in cx)
                                   and cx[0] <= cx[2] and cx[1] <= cx[3]):
            v.erros.append(f"{onde}: caixa {cx!r} (esperado [x0, z0, x1, z1] relativos à origem)")
        poi = m.get("poi")
        if poi is not None and not (m.get("tipo") == "alfinete" and isinstance(poi, dict)
                                    and isinstance(poi.get("n"), int) and poi.get("tipo") in TIPOS_POI):
            v.erros.append(f"{onde}: poi {poi!r} (só em alfinete: {{n: inteiro, tipo: {'/'.join(TIPOS_POI)}}})")
        if m.get("tipo") == "gancho" and len(pts) > 1:
            v.erros.append(f"{onde}: gancho tem um ponto só")
        if m.get("tipo") == "posicao":
            _ref(v, onde, m.get("alvo"), ("construcao", "lugar", "cena"))
            if str(m.get("alvo", "")).startswith("cena:"):
                from .cenas import arquivo
                if arquivo(m["alvo"].split(":", 1)[1]) is None:
                    v.erros.append(f"{onde}: '{m['alvo']}' não existe em worldgen/cenas/")
            if m.get("rotacao", 0) not in (0, 90, 180, 270):
                v.erros.append(f"{onde}: rotacao {m.get('rotacao')} (0, 90, 180 ou 270)")
    erros, v.erros = v.erros, antes
    return erros


# ---------------------------------------------------------------- lotes (E4b)

def dentro_poligono(px: float, pz: float, pts) -> bool:
    """O ponto está dentro do polígono (contorno [[x, z], ...], par-ímpar, como a página)?"""
    ok = False
    n = len(pts)
    for i in range(n):
        xi, zi = pts[i]
        xj, zj = pts[i - 1]
        if (zi > pz) != (zj > pz) and px < (xj - xi) * (pz - zi) / (zj - zi) + xi:
            ok = not ok
    return ok


def ponto_da_marca(m: dict) -> tuple[float, float]:
    """O ponto que decide se uma marca está dentro de um lote: o ponto (alfinete, construção) ou o centro (área,
    linha). O centro do bloco: o ponto [x, z] é o bloco, e o bloco cobre de x a x+1."""
    pts = m.get("pontos") or [[0, 0]]
    if m.get("tipo") in ("area", "linha"):
        return sum(p[0] for p in pts) / len(pts) + 0.5, sum(p[1] for p in pts) / len(pts) + 0.5
    return pts[0][0] + 0.5, pts[0][1] + 0.5


def lotes(marcas: list) -> list[dict]:
    """As marcas de lote que valem (não descartadas)."""
    return [m for m in marcas if isinstance(m, dict) and m.get("classe") == "lote" and m.get("tipo") == "area"
            and m.get("estado") != "descartada"]


def partes_do_lote(lote: dict, marcas: list) -> list[dict]:
    """As partes do lote (MESA_LOTE.md, seção 2): as marcas do usuário ainda não construídas (`aceita`) cujo ponto
    ou centro cai dentro do contorno, mais as propostas da IA feitas sobre o lote (`sobre` = o lote). Uma marca já
    `feita` antes do lote não vira parte: ela já está no mundo."""
    out = []
    for m in marcas:
        if not isinstance(m, dict) or m is lote or m.get("classe") == "lote" or m.get("estado") == "descartada":
            continue
        if m.get("sobre") == lote["id"]:
            out.append(m)
        elif m.get("autor") != "ia" and m.get("estado") == "aceita" and dentro_poligono(*ponto_da_marca(m),
                                                                                        lote["pontos"]):
            out.append(m)
    return out


def lote_de(m: dict, marcas: list) -> dict | None:
    """O lote de que esta marca é parte (ou None)."""
    for lt in lotes(marcas):
        if any(p is m for p in partes_do_lote(lt, marcas)):
            return lt
    return None
