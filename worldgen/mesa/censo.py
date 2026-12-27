"""O censo de um lugar (docs/MUNDO_METODO.md, seção 5): quem mora, do que vive e o que o jogador faz ali, **antes** de
qualquer casa. `lugares/<id>/censo.yaml`, ao lado do `lugares/<id>.yaml` (na vitrine ou no distrito).

    python -m mesa censo vau            # confere e desenha a cadeia de ofícios
    python -m mesa censo vau --criar    # do censo aprovado, os construcoes/ e ocupantes/ que faltam (estado: ficha)

    lugar: lugar:vau
    estado: rascunho                    # rascunho -> aprovado (pelo usuário). Sem isso, nenhuma casa passa de 'ficha'
    assinatura: balseiro                # o ofício que só este lugar tem
    casas:
      - id: casa_do_peixeiro            # vira construcao:casa_do_peixeiro
        proposito: peixaria
        quando: agora                   # agora | depois (depende de mecânica que o jogo ainda não tem)
        enquanto: null                  # quando: depois -> o que já funciona hoje (rumor, quest, troca)
        jogador: [comprar, rumor]       # o que se faz ali
        de_fora: rede secando na varanda e um peixe de madeira pendurado
        aconteceu: a enchente levou a varanda; a nova é de outra madeira
        segredo: null                   # ou mania, ou briga com vizinho
        moradores:
          - {id: peixeiro, nome: null, oficio: peixeiro}
          - {id: filha_do_peixeiro, oficio: remendeira de rede}
        recebe:                         # de quem vem o que ele usa: outra casa, `natureza` ou `fora`
          - {de: casa_do_pescador, o_que: peixe}
        vende: [jogador]                # para quem, além das casas que dizem que recebem dele: jogador, fora
        entorno: [varal de rede, tina, gato]
        incomodo: cheiro                # cheiro | barulho | fogo | null: fica na borda, rio abaixo

O sentido contrário (para quem ele fornece) é calculado, nunca escrito: assim não há duas verdades.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

import yaml

from . import distritos

ESTADOS = ("rascunho", "aprovado")
JOGADOR = ("comprar", "vender", "aprender", "estacao", "contrato", "rumor", "quest", "troca", "atalho", "segredo", "descansar",
           "guardar", "viajar", "treinar", "jogar", "curar")
SO_ESCUTAR = {"rumor"}                         # sozinho é pouco: a casa vira porta de enfeite com um NPC dentro
FORA = ("natureza", "fora")
VENDE = ("jogador", "fora")
INCOMODOS = ("cheiro", "barulho", "fogo")
PARECIDO = 0.72                                # dois textos (o que se vê, o que aconteceu) parecidos demais
ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass
class Censo:
    lugar: str                                 # id do lugar
    arquivo: Path
    dados: dict
    distrito: str | None = None
    erros: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)

    @property
    def casas(self) -> list[dict]:
        return [c for c in self.dados.get("casas") or [] if isinstance(c, dict)]

    @property
    def aprovado(self) -> bool:
        return self.dados.get("estado") == "aprovado"

    def fornece(self) -> dict[str, list[tuple[str, str]]]:
        """casa -> [(para quem, o quê)], calculado do `recebe` dos outros."""
        out: dict[str, list[tuple[str, str]]] = {c.get("id"): [] for c in self.casas}
        for c in self.casas:
            for r in c.get("recebe") or []:
                if isinstance(r, dict) and r.get("de") in out:
                    out[r["de"]].append((c.get("id"), r.get("o_que")))
        return out


def ler(v) -> list[Censo]:
    out = []
    for d, p in distritos.pastas(v.pasta):
        for arq in sorted(p.glob("lugares/*/censo.yaml")):
            c = Censo(arq.parent.name, arq, {}, d)
            try:
                lido = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
                c.dados = lido if isinstance(lido, dict) else {}
                if not isinstance(lido, dict):
                    c.erros.append("o arquivo precisa ser um mapa")
            except yaml.YAMLError as e:
                c.erros.append(f"YAML inválido: {e}")
            out.append(c)
    return out


def _texto(x) -> str:
    return str(x or "").strip()


def _parecidos(c: Censo, campo: str, diz: str) -> None:
    """Duas casas com o mesmo texto: a segunda foi preenchida no automático."""
    xs = [(h.get("id"), _texto(h.get(campo)).lower()) for h in c.casas if _texto(h.get(campo))]
    for i, (a, ta) in enumerate(xs):
        for b, tb in xs[i + 1:]:
            if SequenceMatcher(None, ta, tb).ratio() >= PARECIDO:
                c.erros.append(f"{a} e {b}: {diz} quase igual ('{ta[:40]}' / '{tb[:40]}')")


def checar_um(c: Censo) -> None:
    """As regras de dentro do lugar."""
    d = c.dados
    if d.get("lugar") != f"lugar:{c.lugar}":
        c.erros.append(f"lugar '{d.get('lugar')}' diferente da pasta (esperado lugar:{c.lugar})")
    if d.get("estado") not in ESTADOS:
        c.erros.append(f"estado '{d.get('estado')}' (use {' ou '.join(ESTADOS)})")
    if not c.casas:
        c.erros.append("sem casas")
        return
    ids = [h.get("id") for h in c.casas]
    gente: dict[str, str] = {}
    propositos: dict[str, str] = {}
    fornece = c.fornece()
    for h in c.casas:
        hid = h.get("id")
        if not isinstance(hid, str) or not ID_RE.match(hid) or ids.count(hid) > 1:
            c.erros.append(f"casa '{hid}': id ausente, inválido ou repetido")
            continue
        for campo, porque in (("proposito", "para que a casa serve"), ("de_fora", "o que se vê da rua"),
                              ("aconteceu", "o que aconteceu com esta casa")):
            if not _texto(h.get(campo)):
                c.erros.append(f"{hid}: falta {campo} ({porque})")
        if h.get("quando") not in ("agora", "depois"):
            c.erros.append(f"{hid}: quando é 'agora' ou 'depois'")
        if h.get("quando") == "depois" and not _texto(h.get("enquanto")):
            c.erros.append(f"{hid}: depende de mecânica futura: diga em 'enquanto' o que já funciona hoje")
        faz = h.get("jogador") or []
        ruins = [x for x in faz if x not in JOGADOR]
        if ruins:
            c.erros.append(f"{hid}: jogador {ruins} (use {', '.join(JOGADOR)})")
        if not faz:
            c.erros.append(f"{hid}: o jogador não faz nada ali: ou ganha motivo, ou não é construída")
        elif set(faz) <= SO_ESCUTAR:
            c.avisos.append(f"{hid}: só rumor é pouco motivo para abrir a porta")
        p = _texto(h.get("proposito")).lower()
        if p and p in propositos and not _texto(h.get("por_que_dois")):
            c.erros.append(f"{hid} e {propositos[p]}: o mesmo propósito '{p}' (diga em 'por_que_dois' a diferença, ou junte)")
        propositos.setdefault(p, hid)
        moradores = [m for m in h.get("moradores") or [] if isinstance(m, dict)]
        if not any(_texto(m.get("oficio")) for m in moradores):
            c.erros.append(f"{hid}: ninguém com ofício mora ou trabalha ali")
        for m in moradores:
            mid = m.get("id")
            if not isinstance(mid, str) or not ID_RE.match(mid):
                c.erros.append(f"{hid}: morador sem id válido ({mid})")
            elif mid in gente:
                c.erros.append(f"{mid} mora em {gente[mid]} e em {hid}")
            else:
                gente[mid] = hid
        # a cadeia: tudo vem de alguém e vai para alguém
        recebe = h.get("recebe") or []
        for r in recebe:
            if not isinstance(r, dict) or not _texto(r.get("o_que")):
                c.erros.append(f"{hid}: 'recebe' é uma lista de {{de, o_que}}")
            elif r.get("de") == hid or (r.get("de") not in ids and r.get("de") not in FORA):
                c.erros.append(f"{hid}: recebe {r['o_que']} de '{r.get('de')}', que não é casa daqui (ou natureza, fora)")
        vende = h.get("vende") or []
        if [x for x in vende if x not in VENDE]:
            c.erros.append(f"{hid}: vende {vende} (use {', '.join(VENDE)}; as casas dizem em 'recebe')")
        if not recebe:
            c.erros.append(f"{hid}: sem fornecedor (recebe: de outra casa, natureza ou fora)")
        if not vende and not fornece.get(hid):
            c.erros.append(f"{hid}: sem freguês (ninguém recebe dela; ou vende: [jogador])")
        if h.get("incomodo") is not None and h["incomodo"] not in INCOMODOS:
            c.erros.append(f"{hid}: incomodo '{h['incomodo']}' (use {', '.join(INCOMODOS)})")
        if not h.get("entorno"):
            c.avisos.append(f"{hid}: sem entorno (horta, varal, lenha, bicho): casa pelada não vai ao jogo")
        if not _texto(h.get("segredo")):
            c.avisos.append(f"{hid}: sem segredo, mania ou briga")
    _parecidos(c, "de_fora", "o que se vê de fora")
    _parecidos(c, "aconteceu", "o que aconteceu")
    # uma casa solta da cidade: nada vem nem vai para um vizinho
    if len(c.casas) >= 3:
        for h in c.casas:
            de = {r.get("de") for r in h.get("recebe") or [] if isinstance(r, dict)}
            if not (de & set(ids)) and not fornece.get(h.get("id")):
                c.avisos.append(f"{h.get('id')}: não troca nada com nenhum vizinho")
    oficios = {_texto(m.get("oficio")).lower() for h in c.casas for m in h.get("moradores") or [] if isinstance(m, dict)}
    ass = _texto(d.get("assinatura")).lower()
    if not ass:
        c.erros.append("falta assinatura (o ofício que só este lugar tem)")
    elif ass not in oficios:
        c.erros.append(f"o ofício-assinatura '{ass}' não é o ofício de ninguém daqui")


def checar(v, censos: list[Censo] | None = None) -> list[Censo]:
    """Todos os censos da vitrine, com o que só se vê comparando um com o outro e com as construções."""
    censos = ler(v) if censos is None else censos
    for c in censos:
        if not c.erros:
            checar_um(c)
        if c.lugar not in v.lugares:
            c.erros.append(f"não há lugares/{c.lugar}.yaml")
    dona = {_texto(c.dados.get("assinatura")).lower(): c.lugar for c in reversed(censos)}
    casa_de: dict[str, str] = {}
    for c in censos:
        for h in c.casas:
            if casa_de.setdefault(h.get("id"), c.lugar) != c.lugar:
                c.erros.append(f"{h.get('id')} também está no censo de {casa_de[h['id']]}")
            for m in h.get("moradores") or []:
                of = _texto(m.get("oficio")).lower() if isinstance(m, dict) else ""
                if of and dona.get(of, c.lugar) != c.lugar:
                    c.erros.append(f"{h.get('id')}: '{of}' é o ofício-assinatura de {dona[of]}: nenhum outro lugar tem")
    por = {c.lugar: c for c in censos}
    for e in v.construcoes.values():
        c = por.get(_texto(e.dados.get("lugar")).removeprefix("lugar:"))
        if c is None:
            continue
        if e.id not in {h.get("id") for h in c.casas} and not e.dados.get("solitaria"):
            c.erros.append(f"construcao:{e.id} não está no censo: toda casa do lugar tem dono e propósito")
        if not c.aprovado and e.dados.get("estado") not in ("ideia", "ficha"):
            c.erros.append(f"construcao:{e.id} está em '{e.dados.get('estado')}' com o censo ainda em rascunho")
    return censos


def cadeia(c: Censo) -> list[str]:
    """Uma linha por casa: de quem recebe -> casa -> para quem vai."""
    fornece = c.fornece()
    out = []
    for h in c.casas:
        de = [f"{r['o_que']} ({r['de']})" for r in h.get("recebe") or [] if isinstance(r, dict)]
        para = [f"{o} ({q})" for q, o in fornece.get(h.get("id"), [])] + list(h.get("vende") or [])
        quem = ", ".join(_texto(m.get("oficio")) or "família" for m in h.get("moradores") or [] if isinstance(m, dict))
        out.append(f"{h.get('id')} [{h.get('proposito')}; {quem}]{' DEPOIS' if h.get('quando') == 'depois' else ''}\n"
                   f"      {', '.join(de) or '—'}  ->  {', '.join(para) or '—'}   | jogador: {', '.join(h.get('jogador') or [])}")
    return out


def _yaml(d: dict) -> str:
    return yaml.safe_dump(d, allow_unicode=True, sort_keys=False, default_flow_style=None, width=110)


def criar(v, c: Censo) -> list[str]:
    """Do censo aprovado, os arquivos que faltam. O que já existe não é tocado."""
    if not c.aprovado:
        raise ValueError(f"o censo de {c.lugar} está em '{c.dados.get('estado')}': quem aprova é o usuário")
    if c.erros:
        raise ValueError(f"o censo de {c.lugar} tem erro: {c.erros[0]}")
    raiz = c.arquivo.parents[2]
    feitos = []

    def novo(pasta: str, eid: str, dados: dict) -> None:
        arq = raiz / pasta / f"{eid}.yaml"
        if (v.construcoes if pasta == "construcoes" else v.ocupantes).get(eid) is not None or arq.exists():
            return
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(f"# Nasceu do censo de {c.lugar} (`mesa censo {c.lugar} --criar`).\n" + _yaml(dados), encoding="utf-8")
        feitos.append(f"{pasta}/{eid}.yaml")

    fornece = c.fornece()
    for h in c.casas:
        novo("construcoes", h["id"], {"id": h["id"], "lugar": f"lugar:{c.lugar}", "funcao": h["proposito"],
                                      "gerador": "arquivo", "estado": "ficha", "assinatura": h["de_fora"],
                                      "singular": h["aconteceu"], "ligacoes": []})
        donos = [m for m in h.get("moradores") or [] if _texto(m.get("oficio"))]
        for m in h.get("moradores") or []:
            lig = []
            if donos and m is donos[0]:              # o comércio da casa fica com quem toca o ofício
                for outra, o in fornece.get(h["id"], []):
                    alvo = next(q for q in c.casas if q["id"] == outra)
                    freg = next((q for q in alvo.get("moradores") or [] if _texto(q.get("oficio"))), None)
                    if freg:
                        lig.append({"para": f"ocupante:{freg['id']}", "tipo": "comercio", "nota": f"vende {o}"})
            novo("ocupantes", m["id"], {"id": m["id"], "nome": m.get("nome"), "oficio": _texto(m.get("oficio")) or "da casa",
                                        "mora_em": f"construcao:{h['id']}",
                                        "trabalha_em": f"construcao:{h['id']}" if _texto(m.get("oficio")) else None,
                                        "ligacoes": lig})
    return feitos
