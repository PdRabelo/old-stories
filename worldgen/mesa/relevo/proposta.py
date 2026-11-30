"""As variações, os croquis e a proposta do /relevo (MESA_RELEVO.md, R1, passos 3 a 6).

O rascunho da IA é out/relevo/<id>/proposta.yaml:

    pedido: "um morro com patamar para a casa e queda suave para o rio"
    alvo: u0040                                # a marca (área classe relevo) ou o item; padrão: o da ficha
    caixa: [x0, z0, largura, profundidade]     # o recorte da prévia (padrão: o da ficha)
    de: sul                                    # o lado da câmera dos croquis (padrão: sul)
    destaque: false                            # opcional: não é lugar de destaque (patamar de lote, R3): sem os
                                               # avisos da carta de estilo nos croquis
    variacoes:
      a:
        titulo: "o mirante"
        frase: "um ombro largo que olha a campina inteira"
        silhueta: "rampa longa do sul, paredão de 40 no norte"
        foco: "a ponta do paredão, vista da estrada"
        itens:                                 # pincéis de terreno (docs/MESA_PINCEIS.md), ids novos
          - {id: mirante_ombro, pincel: planalto, pontos: [...], topo: 140, borda: penhasco,
             por_que: "o patamar de cima é o mirante", substitui: [colina_oeste]}
      b: {...}
    escolhida: a                               # depois da escolha do usuário
    ganchos:                                   # os aceitos pelo usuário viram marcas tracejadas da IA
      - {tipo: linha, classe: estrada, pontos: [[...], ...], por_que: "a subida em zigue-zague"}
      - {tipo: alfinete, x: 700, z: 420, texto: "mirante: daqui se vê a campina"}
      - {tipo: area, classe: lote, pontos: [...], texto: "ruína meio afogada", por_que: "gancho para o /quest"}

`substitui: [ids]` (num item) tira pincéis valendo enquanto a proposta vale; no `aceitar` eles saem do arquivo de
origem (e ficam comentados no fim do relevo_<id>.yaml, para voltar se for preciso).
"""

from __future__ import annotations

import json
import re
from collections import Counter

import yaml
from PIL import Image, ImageDraw

from ..dados import carregar, erros_marcas
from . import OUT, alvo_de, arquivo_da_vitrine, pasta

CAMPOS_FORA = ("por_que", "estado", "relevo", "_arquivo")


def ler(rid: str) -> dict:
    arq = OUT / rid / "proposta.yaml"
    if not arq.exists():
        raise ValueError(f"{arq} não existe (a IA escreve as variações ali)")
    return yaml.safe_load(arq.read_text(encoding="utf-8")) or {}


def _alvo(v, rid, spec) -> dict:
    """O alvo do relevo: o `alvo:` do proposta.yaml, o da ficha, ou o próprio id; {} se nenhum existir."""
    try:
        return alvo_de(v, rid, [str(spec["alvo"])] if spec.get("alvo") else None)
    except ValueError:
        return {}


def _caixa(v, rid, spec) -> list:
    if spec.get("caixa"):
        return list(spec["caixa"])
    a = _alvo(v, rid, spec)
    if not a:
        raise ValueError("sem caixa: escreva 'caixa: [x0, z0, largura, profundidade]' ou 'alvo:' no proposta.yaml, "
                         "ou rode a ficha antes")
    return a["caixa"]


def _itens(var: dict, rid: str) -> list[dict]:
    out = []
    for it in var.get("itens") or []:
        it = dict(it)
        it["estado"] = "proposta"
        it["relevo"] = rid
        out.append(it)
    if var.get("substitui") and out:
        out[0]["substitui"] = sorted(set(out[0].get("substitui") or []) | set(var["substitui"]))
    return out


def checar(v, itens) -> list[str]:
    from ..terreno.previa import com_propostas
    from ..terreno.relevo import checar as checar_relevo
    ids = {x["id"] for x in v.terreno}
    erros = []
    for it in itens:
        if it["id"] in ids:
            erros.append(f"{it['id']}: id de um pincel que já vale (use um id novo e `substitui: [{it['id']}]`)")
        for s in it.get("substitui") or []:
            if s not in ids:
                erros.append(f"{it['id']}: substitui '{s}', que não é pincel valendo")
    limpos = [{k: x for k, x in it.items() if k not in CAMPOS_FORA} for it in com_propostas(v, itens)]
    return erros + checar_relevo(limpos)


def croquis(v, rid: str, k: float = 0.3) -> dict:
    """Uma prévia por variação (out/relevo/<id>/var_<chave>/) e a folha croquis.png lado a lado."""
    from ..lote.ficha import _fonte
    from ..terreno.previa import rodar
    spec = ler(rid)
    x0, z0, w, d = _caixa(v, rid, spec)
    de = spec.get("de", "sul")
    variacoes = spec.get("variacoes") or {}
    if not variacoes:
        raise ValueError("proposta.yaml sem variacoes")
    res = {}
    for chave, var in variacoes.items():
        itens = _itens(var, rid)
        erros = checar(v, itens)
        if erros:
            raise ValueError(f"variação {chave}:\n  " + "\n  ".join(erros))
        print(f"variação {chave}: {var.get('titulo', '')}")
        res[chave] = rodar(v, x0, z0, w, d, de=de, k=k, lados=[de], pasta=OUT / rid / f"var_{chave}", propostas=itens)
        if spec.get("destaque") is False:          # patamar de lote (R3): a carta de lugar de destaque não se aplica
            res[chave]["carta"]["avisos"] = []
    # a folha: uma linha por variação (oblíqua | de cima | delta), com o título e os avisos da carta
    alt = 300
    linhas = []
    for chave, info in res.items():
        p = OUT / rid / f"var_{chave}"
        ims = [Image.open(p / info["imagens"][f"obliqua_{de}"]), Image.open(p / info["imagens"]["cima"])]
        if "delta" in info["imagens"]:
            ims.append(Image.open(p / info["imagens"]["delta"]))
        ims = [im.convert("RGB").resize((max(1, round(im.width * alt / im.height)), alt)) for im in ims]
        linhas.append((chave, ims, info))
    larg = max(sum(im.width for im in ims) + 16 * len(ims) for _, ims, _ in linhas) + 16
    cab = 64
    folha = Image.new("RGB", (max(larg, 900), len(linhas) * (alt + cab + 16) + 16), (24, 24, 28))
    dr = ImageDraw.Draw(folha)
    f1, f2 = _fonte(20), _fonte(13)
    y = 16
    for chave, ims, info in linhas:
        var = variacoes[chave]
        dr.text((16, y), f"{chave}) {var.get('titulo', '')} — {var.get('frase', '')}", fill=(240, 240, 240), font=f1)
        cm = info["carta"]["medidas"]
        dl = info.get("delta", {})
        dr.text((16, y + 28), f"silhueta: {var.get('silhueta', '')} · foco: {var.get('foco', '')}", fill=(200, 200, 200),
                font=f2)
        dr.text((16, y + 44), f"carta: protagonista {cm['protagonista']:.0f}, paredão {cm['maior_face']:.0f}, morno "
                              f"{cm['morno']:.0%}; sobe até {dl.get('sobe_ate', 0)}, desce até {dl.get('desce_ate', 0)}"
                              + (f" · avisos: {len(info['carta']['avisos'])}" if info["carta"]["avisos"] else ""),
                fill=(255, 210, 120) if info["carta"]["avisos"] else (160, 220, 160), font=f2)
        x = 16
        for im in ims:
            folha.paste(im, (x, y + cab))
            x += im.width + 16
        y += alt + cab + 16
    destino = OUT / rid / "croquis.png"
    folha.save(destino)
    return {"folha": destino, "variacoes": res}


def _ganchos(spec: dict, rid: str, sobre: str | None) -> list[dict]:
    base = {"autor": "ia", "estado": "proposta", "relevo": rid, **({"sobre": sobre} if sobre else {})}
    out = []
    for g in spec.get("ganchos") or []:
        tipo = g.get("tipo", "alfinete")
        if tipo == "alfinete" or tipo == "gancho":
            m = {"tipo": tipo, **base, "pontos": [[int(g["x"]), int(g["z"])]], "texto": str(g.get("texto", ""))}
        else:
            m = {"tipo": tipo, "classe": g["classe"], **base, "pontos": [[int(p[0]), int(p[1])] for p in g["pontos"]]}
            if g.get("classe") == "lote":
                m["etapa"] = "rabisco"
                m["texto"] = str(g.get("texto") or g.get("por_que") or "")
            elif g.get("por_que") or g.get("texto"):
                m["texto"] = str(g.get("por_que") or g.get("texto"))
            for k in ("largura", "altura", "quanto", "borda"):
                if g.get(k) is not None:
                    m[k] = g[k]
        if g.get("por_que"):                       # o porquê do gancho fica na marca (o /lote lê do lote-rascunho)
            m["por_que"] = str(g["por_que"])
        out.append(m)
    return out


def _cabecalho(rid, spec, chave):
    var = spec["variacoes"][chave]
    return (f"# Relevo '{rid}' (/relevo, MESA_RELEVO.md R1), variação {chave}: {var.get('titulo', '')}.\n"
            f"# {var.get('frase', '')}\n"
            f"# Pedido: {spec.get('pedido', '')}\n"
            "# Gerado por `python -m mesa relevo propor`; o rascunho é out/relevo/<id>/proposta.yaml.\n"
            "# estado: proposta -> só a prévia vê; `mesa relevo aceitar` passa a valer no construir.\n")


def propor(v, rid: str, chave: str | None = None) -> list[str]:
    """A variação escolhida vira terreno/relevo_<id>.yaml (estado: proposta) e os ganchos viram marcas da IA."""
    from ..pagina import gravar_marcas
    spec = ler(rid)
    chave = chave or spec.get("escolhida")
    if not chave or chave not in (spec.get("variacoes") or {}):
        raise ValueError(f"diga a variação (--variacao) ou escreva 'escolhida:' no proposta.yaml "
                         f"(há: {', '.join(spec.get('variacoes') or {})})")
    arq = arquivo_da_vitrine(v, rid)
    if arq.exists() and "estado: aceita" in arq.read_text(encoding="utf-8"):
        raise ValueError(f"{arq.name} já foi aceito; mude os pincéis à mão ou descarte com cuidado")
    itens = _itens(spec["variacoes"][chave], rid)
    erros = checar(v, itens)
    if erros:
        raise ValueError("a variação não passa na checagem:\n  " + "\n  ".join(erros))
    corpo = yaml.safe_dump({"itens": itens}, allow_unicode=True, sort_keys=False, default_flow_style=None, width=120)
    arq.write_text(_cabecalho(rid, spec, chave) + corpo, encoding="utf-8")
    # os ganchos: troca os da IA ainda não aceitos deste relevo
    alvo = _alvo(v, rid, spec)
    marq = v.pasta / "marcas.json"
    marcas = json.loads(marq.read_text(encoding="utf-8")).get("marcas", []) if marq.exists() else []
    tiradas = [m["id"] for m in marcas if m.get("relevo") == rid and m.get("estado") == "proposta"]
    marcas = [m for m in marcas if m["id"] not in tiradas]
    usados = {m["id"] for m in marcas}
    novas = _ganchos(spec, rid, alvo.get("marca"))
    n = 1
    for g in novas:
        while f"ia{n:04d}" in usados:
            n += 1
        usados.add(f"ia{n:04d}")
        marcas.append({"id": f"ia{n:04d}", **g})
    erros = erros_marcas(v, marcas)
    if erros:
        arq.unlink()
        raise ValueError("os ganchos não passam na checagem das marcas:\n  " + "\n  ".join(erros[:10]))
    if novas or tiradas:
        gravar_marcas(marq, marcas)
    v2 = carregar(v.pasta)
    if v2.erros:
        arq.unlink()
        raise ValueError("a vitrine não valida com a proposta:\n  " + "\n  ".join(v2.erros[:10]))
    return [f"{arq.relative_to(v.pasta.parent.parent)}: {len(itens)} pincel(is) propostos (variação {chave})",
            f"{len(novas)} gancho(s) na mesa" + (f" (trocou {len(tiradas)})" if tiradas else "")]


_ITEM = re.compile(r"^(\s*)- id: ([a-z][a-z0-9_]*)\s*(#.*)?$")


def _tirar_bloco(texto: str, iid: str) -> tuple[str, str | None]:
    """Tira o item `- id: <iid>` (com os comentários colados em cima) de um yaml de terreno. (novo, tirado)."""
    ls = texto.split("\n")
    for i, ln in enumerate(ls):
        m = _ITEM.match(ln)
        if not m or m[2] != iid:
            continue
        ind = len(m[1])
        j = i + 1
        while j < len(ls):
            s = ls[j]
            if s.strip() and not s.lstrip().startswith("#") and len(s) - len(s.lstrip()) <= ind:
                break
            if s.lstrip().startswith("#") and len(s) - len(s.lstrip()) <= ind:
                break
            j += 1
        a = i
        while a > 0 and ls[a - 1].lstrip().startswith("#") and len(ls[a - 1]) - len(ls[a - 1].lstrip()) == ind:
            a -= 1
        while j > i + 1 and not ls[j - 1].strip():
            j -= 1
        tirado = "\n".join(ls[a:j])
        return "\n".join(ls[:a] + ls[j:]), tirado
    return texto, None


def aceitar(v, rid: str) -> list[str]:
    from ..pagina import gravar_marcas
    arq = arquivo_da_vitrine(v, rid)
    if not arq.exists():
        raise ValueError(f"{arq.name} não existe (rode `mesa relevo propor {rid}`)")
    props = [it for it in v.terreno_propostas if it.get("_arquivo") == arq.name]
    tira = sorted({s for it in props for s in (it.get("substitui") or [])})
    guardados = {}
    tirados = []
    for s in tira:
        orig = next((it.get("_arquivo") for it in v.terreno if it.get("id") == s), None)
        if orig is None:
            continue
        p = v.pasta / "terreno" / orig
        guardados.setdefault(p, p.read_text(encoding="utf-8"))
        novo, bloco = _tirar_bloco(p.read_text(encoding="utf-8"), s)
        if bloco is None:
            raise ValueError(f"não achei '- id: {s}' em {orig}")
        p.write_text(novo, encoding="utf-8")
        tirados.append((orig, bloco))
    texto0 = arq.read_text(encoding="utf-8")
    texto = texto0.replace("estado: proposta", "estado: aceita")
    for orig, bloco in tirados:
        texto += f"\n# substituído (estava em {orig}; volte com ele se desfizer):\n" + "\n".join(
            "# " + ln for ln in bloco.split("\n")) + "\n"
    arq.write_text(texto, encoding="utf-8")
    marq = v.pasta / "marcas.json"
    marcas = json.loads(marq.read_text(encoding="utf-8")).get("marcas", []) if marq.exists() else []
    n = 0
    for m in marcas:
        if m.get("relevo") == rid and m.get("estado") == "proposta":
            m["estado"] = "aceita"
            n += 1
    v2 = carregar(v.pasta)
    if v2.erros:
        arq.write_text(texto0, encoding="utf-8")
        for p, t in guardados.items():
            p.write_text(t, encoding="utf-8")
        raise ValueError("a vitrine não valida depois de aceitar (desfeito):\n  " + "\n  ".join(v2.erros[:10]))
    if n:
        gravar_marcas(marq, marcas)
    return [f"{arq.name}: {len(props)} pincel(is) valendo"] + \
        [f"tirado de {o}: {b.split(chr(10))[0].strip()}" for o, b in tirados if b] + [f"{n} gancho(s) aceito(s)"] + \
        [f"lote-rascunho {m['id']} (etapa {m.get('etapa', 'rabisco')}): {m.get('texto') or '(sem programa)'} "
         f"-> /lote {m['id']}" for m in marcas
         if m.get("relevo") == rid and m.get("classe") == "lote" and m.get("estado") == "aceita"] + \
        (["o chão mudou: rode `python -m mesa terreno --sem-regiao` (ou o construir) antes da ficha de um lote "
          "em cima dele"] if props else [])


def descartar(v, rid: str) -> list[str]:
    from ..pagina import gravar_marcas
    arq = arquivo_da_vitrine(v, rid)
    out = []
    if arq.exists():
        if "estado: aceita" in arq.read_text(encoding="utf-8"):
            raise ValueError(f"{arq.name} já foi aceito: desfaça à mão (os substituídos estão comentados no fim)")
        arq.unlink()
        out.append(f"{arq.name} removido")
    marq = v.pasta / "marcas.json"
    marcas = json.loads(marq.read_text(encoding="utf-8")).get("marcas", []) if marq.exists() else []
    fica = [m for m in marcas if not (m.get("relevo") == rid and m.get("estado") == "proposta")]
    if len(fica) != len(marcas):
        gravar_marcas(marq, fica)
    out.append(f"{len(marcas) - len(fica)} gancho(s) tirado(s)")
    return out


def lista(v) -> list[str]:
    out = []
    for m in v.marcas:
        if m.get("tipo") == "area" and m.get("classe") == "relevo" and m.get("estado") != "descartada":
            out.append(f"pedido {m['id']} [{m.get('autor')}, {m.get('estado')}]: {m.get('texto') or '(sem texto)'}")
    for arq in sorted((v.pasta / "terreno").glob("relevo_*.yaml")):
        rid = arq.stem[len("relevo_"):]
        its = [it for it in v.terreno + v.terreno_propostas if it.get("_arquivo") == arq.name]
        est = Counter(it.get("estado", "aceita") for it in its)
        out.append(f"relevo {rid}: {', '.join(f'{n} {e}' for e, n in est.items())} ({arq.name})")
    for m in v.marcas:
        if m.get("classe") == "lote" and m.get("relevo") and m.get("estado") != "descartada":
            out.append(f"lote-rascunho {m['id']} do relevo {m['relevo']} [{m.get('estado')}, etapa "
                       f"{m.get('etapa', 'rabisco')}]: {m.get('texto') or '(sem programa)'}")
    for p in sorted(OUT.glob("*/proposta.yaml")):
        rid = p.parent.name
        if not arquivo_da_vitrine(v, rid).exists():
            out.append(f"rascunho {rid}: {p} (ainda sem propor)")
    return out or ["nenhum relevo (na mesa: área classe 'relevo' com o pedido no texto)"]


__all__ = ["aceitar", "checar", "croquis", "descartar", "ler", "lista", "pasta", "propor"]
