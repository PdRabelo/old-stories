"""Uma passagem, uma direção, uma fila de autores e uma crítica sem gabarito."""
from __future__ import annotations

import hashlib
import json
import secrets
from html import escape
from dataclasses import asdict
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml
from .dados import ID_RE

AUTORES = ("escultor", "arquiteto", "paisagista")
LIMITE = 3


def argumentos(p):
    p.add_argument("id", help="passagem em avaliacoes/<vitrine>/direcao")
    p.add_argument("--serie", default="principal", help="caderno local independente")
    saida = p.add_mutually_exclusive_group()
    saida.add_argument("--json", action="store_true", help="inclui ficha, histórico e diagnóstico para a direção")
    saida.add_argument("--tarefa", action="store_true", help="só a tarefa do próximo responsável, em JSON")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--base", metavar="LEITURA", help="abrir com uma avaliação guardada do Olho ou do save")
    g.add_argument("--fixar", action="store_true", help="preservar as vistas de referência antes de editar")
    g.add_argument("--entregar", choices=AUTORES, help="passar o trabalho ao próximo autor")
    g.add_argument("--candidata", metavar="LEITURA", help="conferir a integração e preparar a crítica")
    g.add_argument("--parecer", choices=["A", "B", "empate"], help="registrar a escolha do crítico")
    g.add_argument("--devolver", choices=AUTORES, help="pedir uma correção dirigida")
    g.add_argument("--concluir", action="store_true", help="registrar a decisão após o parecer")
    p.add_argument("--nota", help="hipótese da direção, entrega, caminhada, parecer ou decisão fundamentada")


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def ler(v, lugar):
    from . import arte

    def texto(x):
        return isinstance(x, str) and x.strip()

    pasta = arte.FICHAS / v.id
    d = yaml.safe_load((pasta / "direcao" / f"{lugar}.yaml").read_bytes())
    p = arte.ler(pasta / "arte" / f"{lugar}.yaml")
    for k in ("ideia", "recorte", "diretor"):
        exigir(texto(d.get(k)), f"falta {k}")
    for k in ("ler", "fixo", "perguntas"):
        exigir(isinstance(d.get(k), list) and d[k] and all(map(texto, d[k])), f"lista inválida em {k}")
    exigir(isinstance(d.get("autores"), dict) and d["autores"], "informe os autores em ordem de edição")
    for nome, papel in d["autores"].items():
        exigir(nome in AUTORES, f"autor desconhecido em {nome}")
        for k in ("escopo", "tarefa", "entrega"):
            exigir(texto(papel.get(k)), f"falta {nome}.{k}")
    ids = p.get("fotos", [])
    exigir(isinstance(ids, list) and len(set(ids)) == len(ids), "informe fotos fixas distintas")
    return d, p


def validar(v):
    from . import arte
    for arq in (arte.FICHAS / v.id / "direcao").glob("*.yaml"):
        try:
            ler(v, arq.stem)
        except (OSError, ValueError, AttributeError, TypeError, KeyError, yaml.YAMLError) as e:
            yield f"direcao/{arq.name} · {e}"


def carregar(arq):
    return json.loads(arq.read_text(encoding="utf-8"))


def registro(v, lugar, p, nome):
    """O Olho compara duas montagens. Uma revisão em jogo compara dois saves."""
    from . import arte, avaliar
    exigir(ID_RE.fullmatch(nome), "nome de leitura inválido")
    r = carregar(arte.SAIDA / v.id / lugar / f"{nome}.json")
    exigir(r["vitrine"] == v.id and r["lugar"] == lugar and r["formato"] == avaliar.FORMATO
           and r.get("fonte", "save") in ("save", "externa"), "use uma leitura externa ou do save deste lugar")
    exigir(r.get("arte", {}).get("ficha") == arte.assinatura(p), "refaça a leitura com a ficha de arte atual")
    arq = arte.FICHAS / v.id / f"{lugar}.yaml"
    if r.get("fonte") == "externa":
        from .externa import enquadramentos, TAMANHO
        caixa, vistas = enquadramentos(v, lugar, p)
        exigir(arte.assinatura([caixa, vistas, TAMANHO]) == r["externa"]["ficha"], "enquadramento externo mudou")
        ficha = [p, yaml.safe_load(arq.read_bytes()) if arq.is_file() else {}, r["externa"]["ficha"]]
    else:
        exigir(p.get("fotos"), "sem pontos de foto, use uma leitura externa")
        ficha = yaml.safe_load(arq.read_bytes()) if arq.is_file() else p
        exigir(r["revisao"] == avaliar._publicacao(v)[1], "leitura de outra revisão do pacote")
    exigir(r["ficha"] == avaliar.assinatura(ficha), "refaça a leitura com a ficha técnica atual")
    return r


def fotografias(v, lugar, p, r, leitura):
    """Conferir o PNG original e guardar os bytes antes que outra sessão de fotos os substitua."""
    from PIL import Image
    from . import arte, foto
    imagens, dados = {}, {}
    if r.get("fonte") == "externa":
        from .externa import enquadramentos
        _, vistas = enquadramentos(v, lugar, p)
        for nome in vistas:
            png = (arte.SAIDA / v.id / lugar / "olho" / leitura / f"{nome}.png").read_bytes()
            assinatura = hashlib.sha256(png).hexdigest()
            exigir(assinatura == r["externa"]["imagens"][nome], f"imagem alterada em {nome}")
            imagens[nome] = png
            dados[nome] = dict(ficha=r["externa"]["ficha"], quando=r["revisao"], png=assinatura)
        return imagens, dados
    pontos = {x.id: x for x in foto.pontos(v)}
    for nome in p["fotos"]:
        arq = arte.SAIDA / v.id / lugar / "arte" / f"foto_{nome}.json"
        exigir(arq.exists() and nome in pontos, f"fotografe {nome} com --fonte save")
        f = carregar(arq)
        png = (foto.SAIDA / v.id / f"{nome}.png").read_bytes()
        with Image.open(BytesIO(png)) as im:
            assinatura = arte.assinatura([asdict(pontos[nome]), im.size])
            im.verify()
        exigir(f.get("completa") and f["foto"] == nome and f["fonte"] == "save" and f.get("revisao") == r["revisao"]
               and f["ficha"] == assinatura and f.get("png") == hashlib.sha256(png).hexdigest(),
               f"refaça a foto {nome} no save da revisão avaliada")
        imagens[nome], dados[nome] = png, f
    return imagens, dados


def preparar_critica(pasta, d, e, imagens, dados):
    antes = e["fotos"]
    anterior = next((v["fotos"] for v in reversed(e["voltas"]) if "fotos" in v), antes)
    for nome, f in dados.items():
        exigir(f["ficha"] == antes[nome]["ficha"], f"câmera ou resolução mudou em {nome}")
        exigir(f["quando"] > anterior[nome]["quando"], f"falta nova captura de {nome}")
    chave = secrets.choice(("A", "B"))
    destino = pasta / f"volta_{len(e['voltas'])}" / "critica"
    destino.mkdir(parents=True, exist_ok=True)
    for i, (nome, png) in enumerate(imagens.items(), 1):
        base = (pasta / "base" / f"{nome}.png").read_bytes()
        exigir(hashlib.sha256(base).hexdigest() == antes[nome]["png"], f"base alterada em {nome}")
        for letra in ("A", "B"):
            (destino / f"{i:02}_{letra}.png").write_bytes(png if letra == chave else base)
    pedido = ["Examine cada sequência em ordem. A e B mantêm a mesma identidade em todas as vistas.",
              *d["perguntas"], "Escolha A, B ou empate. Cite a vista decisiva e uma perda ou dúvida. Sem notas."]
    (destino / "LEIA.txt").write_text("\n\n".join(pedido), encoding="utf-8")
    # O comparador identificado é da direção. Nunca faz parte do pacote cego.
    antes = "B" if chave == "A" else "A"
    pagina = (Path(__file__).parent / "pagina/passeio.html").read_text(encoding="utf-8")
    pares = []
    for i, nome in enumerate(imagens, 1):
        titulo = escape(nome.replace("_", " ").capitalize())
        pares.append(f'<figure data-nome="{titulo}" {"hidden" if i > 1 else ""}>'
                     f'<img src="critica/{i:02}_{antes}.png" alt="{titulo} antes">'
                     f'<img src="critica/{i:02}_{chave}.png" class="atual" alt="{titulo} agora"><i></i></figure>')
    (destino.parent / "comparar.html").write_text(pagina.replace("@@PARES@@", "".join(pares)), encoding="utf-8")
    return chave, str(destino)


def proximo(e):
    fase = e["fase"]
    if fase == "autoria":
        return e["fila"][0], "Entregar mudança, evidência, espaço reservado e dúvida com --entregar."
    if fase == "critica":
        return "critico", "Enviar apenas a pasta critica a um leitor novo e registrar --parecer."
    if fase == "usuario":
        return "usuario", "Limite de três voltas. Mostrar o impasse e as imagens ao usuário."
    if fase == "concluido":
        return "diretor", "Revisão concluída. Respeitar as paradas do método do mundo."
    if e.get("inicial", {}).get("fonte") == "externa":
        if fase == "referencia":
            return "diretor", "Conferir as vistas do Olho e usar --fixar antes de editar."
        if fase == "integracao":
            return "diretor", "Remontar com marcas, avaliar com --externa e registrar --candidata."
        if fase == "estudo":
            return "diretor", "Estudo visual concluído. Integridade do save e caminhada ainda pendentes."
    return "diretor", {
        "plano": "Registrar uma leitura externa ou do save com --base antes de editar.",
        "referencia": "Fotografar o save anterior e usar --fixar antes de editar.",
        "integracao": "Conferir a caminhada, avaliar e fotografar o save. Registrar --candidata.",
        "correcao": "Registrar a causa e devolver uma intervenção com --devolver.",
        "decisao": "Confrontar parecer e medidas. Usar --concluir ou --devolver.",
    }[fase]


def resumo(e):
    papel, acao = proximo(e)
    return dict(fase=e["fase"], papel=papel, acao=acao, voltas=len(e["voltas"]))


def painel(pasta):
    series = {}
    for arq in sorted(pasta.glob("*/estado.json")):
        e = carregar(arq)
        series[arq.parent.name] = dict(**resumo(e), comparar=bool(e["voltas"] and "pacote" in e["voltas"][-1]))
    return series


def tarefa(d, e, pasta):
    """Pacote mínimo por papel. A crítica não recebe nem o nome da candidata."""
    s = resumo(e)
    papel = s["papel"]
    ultima = e["voltas"][-1] if e["voltas"] else {}
    if papel == "critico":
        return dict(papel=papel, pasta=ultima["pacote"], instrucao="Leia apenas LEIA.txt e as imagens desta pasta.")
    s.update(ideia=d["ideia"], recorte=d["recorte"], fixo=d["fixo"], ler=d["ler"],
             direcao=d["diretor"], hipotese=e.get("hipotese"), entregas=e["entregas"])
    if "fotos" in e:
        s["referencias"] = [str(pasta / "base" / f"{nome}.png") for nome in e["fotos"]]
    if papel in d["autores"]:
        s.update(d["autores"][papel])
        if "devolucao" in ultima:
            s["correcao"] = ultima["devolucao"]
    elif ultima:
        for campo in ("caminhada", "parecer", "venceu", "diferencas", "devolucao"):
            if campo in ultima:
                s[campo] = ultima[campo]
    r = ultima.get("leitura", e.get("inicial"))
    if r:
        s.update(falhas=r["falhas"], revisar=r["avisos"] + r["arte"]["avisos"])
    return s


def aplicar(v, a, d, p, pasta, e):
    from . import arte, avaliar
    fase = e["fase"]
    nota = (a.nota or "").strip()
    if a.entregar or a.candidata or a.parecer or a.devolver or a.concluir:
        exigir(nota, "informe --nota com a evidência ou motivo")
    elif not a.fixar:
        exigir(not nota, "--nota exige uma entrega, candidata, parecer ou decisão")
    if a.base:
        exigir(fase == "plano", "série já iniciada, escolha outra com --serie")
        r = registro(v, a.id, p, a.base)
        e.update(fase="referencia", base=a.base, inicial=r)
    elif a.fixar:
        exigir(fase == "referencia", "registre a base antes de fixar as fotos, uma vez por série")
        r = registro(v, a.id, p, e["base"])
        exigir(r == e["inicial"], "leitura inicial alterada")
        imagens, dados = fotografias(v, a.id, p, r, e["base"])
        (pasta / "base").mkdir(exist_ok=True)
        for nome, png in imagens.items():
            (pasta / "base" / f"{nome}.png").write_bytes(png)
        e.update(fase="autoria", fotos=dados, fila=list(d["autores"]), hipotese=nota)
    elif a.entregar:
        exigir(fase == "autoria" and a.entregar == e["fila"][0], "fora da ordem de entrega")
        e["entregas"].append(dict(volta=len(e["voltas"])+1, autor=e["fila"].pop(0), nota=nota))
        if not e["fila"]:
            e["fase"] = "integracao"
    elif a.candidata:
        exigir(fase == "integracao", "conclua as entregas da volta antes da integração")
        exigir(a.candidata != e["base"] and all(x["nome"] != a.candidata for x in e["voltas"]),
               "guarde uma leitura nova para esta volta")
        r = registro(v, a.id, p, a.candidata)
        delta = avaliar.comparar(r, e["inicial"])
        delta["arte"] = arte.diferenca(e["inicial"]["arte"], r["arte"])
        volta = dict(nome=a.candidata, caminhada=nota, leitura=r, diferencas=delta)
        e["voltas"].append(volta)
        if r["falhas"]:
            e["fase"] = "usuario" if len(e["voltas"]) >= LIMITE else "correcao"
        else:
            imagens, dados = fotografias(v, a.id, p, r, a.candidata)
            chave, pacote = preparar_critica(pasta, d, e, imagens, dados)
            volta.update(chave=chave, pacote=pacote, fotos=dados)
            e["fase"] = "critica"
    elif a.parecer:
        exigir(fase == "critica", "não há comparação pendente")
        volta = e["voltas"][-1]
        venceu = a.parecer == volta["chave"]
        volta.update(escolha=a.parecer, parecer=nota, venceu=venceu)
        e["fase"] = "decisao" if venceu else "usuario" if len(e["voltas"]) >= LIMITE else "correcao"
    elif a.devolver:
        exigir(fase in ("decisao", "correcao"), "aguarde a integração e o parecer quando aplicável")
        exigir(a.devolver in d["autores"], "autor fora da ficha")
        e["voltas"][-1].update(devolucao=nota, destino=a.devolver)
        e.update(fase="usuario" if len(e["voltas"]) >= LIMITE else "autoria", fila=[a.devolver])
    elif a.concluir:
        exigir(fase == "decisao", "a candidata precisa passar na integridade e vencer a comparação")
        volta = e["voltas"][-1]
        exigir(registro(v, a.id, p, volta["nome"]) == volta["leitura"], "leitura da candidata alterada")
        e.update(fase="estudo" if volta["leitura"].get("fonte") == "externa" else "concluido", conclusao=nota)
    else:
        return
    pasta.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=pasta, delete=False, encoding="utf-8", mode="w") as f:
        json.dump(e, f, ensure_ascii=False, indent=2)
    Path(f.name).replace(pasta / "estado.json")


def imprimir(d, e, comando):
    s = resumo(e)
    print(f"{s['fase']} · {s['papel']} · {s['voltas']}/{LIMITE} voltas")
    print(d["ideia"].strip())
    print(d["recorte"])
    print("Ler", *d["ler"])
    for item in d["fixo"]:
        print("  •", item)
    print("diretor ·", d["diretor"].strip())
    if e.get("hipotese"):
        print("Hipótese ·", e["hipotese"])
    for nome, tarefa in d["autores"].items():
        print(f"{nome} · {tarefa['escopo']}")
        print(" ", tarefa["tarefa"].strip())
        print("  Entrega ·", tarefa["entrega"].strip())
    for item in e["entregas"]:
        print(f"  {item['volta']} · {item['autor']} · {item['nota']}")
    ultima = e["voltas"][-1] if e["voltas"] else {}
    r = ultima.get("leitura", e.get("inicial"))
    if r:
        for falha in r["falhas"]:
            print("FALHA ·", falha)
        for aviso in r["avisos"] + r["arte"]["avisos"]:
            print("REVISAR ·", aviso)
    if e["fase"] == "critica":
        print(ultima["pacote"])
    if "parecer" in ultima:
        print("Parecer ·", ultima["parecer"], "· candidata venceu" if ultima["venceu"] else "· sem vitória")
    if "devolucao" in ultima:
        print(ultima["destino"], "·", ultima["devolucao"])
    print(s["acao"])
    if e["fase"] in ("referencia", "integracao"):
        print(comando)
    if "conclusao" in e:
        print(e["conclusao"])


def rodar(v, a):
    from . import arte
    try:
        exigir(not v.erros, "corrija a vitrine com mesa validar")
        exigir(ID_RE.fullmatch(a.id) and ID_RE.fullmatch(a.serie), "lugar ou série inválidos")
        d, p = ler(v, a.id)
        pasta = arte.SAIDA / v.id / a.id / "ciclos" / a.serie
        arq = pasta / "estado.json"
        assinatura = arte.assinatura([d, list(d["autores"]), p])
        e = carregar(arq) if arq.exists() else dict(fase="plano", ficha=assinatura, entregas=[], voltas=[])
        exigir(e["ficha"] == assinatura, "direção ou arte mudou, abra outra --serie")
        aplicar(v, a, d, p, pasta, e)
        comando = (f"mesa --vitrine {v.id} avaliar {a.id} --externa --guardar NOME"
                   if e.get("inicial", {}).get("fonte") == "externa" or not p.get("fotos")
                   else f"mesa --vitrine {v.id} foto --fonte save " + " ".join(p["fotos"]))
        if a.tarefa:
            print(json.dumps(tarefa(d, e, pasta), ensure_ascii=False, indent=2))
        elif a.json:
            print(json.dumps(dict(**resumo(e), direcao=d, estado=e, fotografar=comando), ensure_ascii=False, indent=2))
        else:
            imprimir(d, e, comando)
        return 0
    except (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError, yaml.YAMLError) as exc:
        print(json.dumps({"erro": str(exc)}, ensure_ascii=False) if a.json or a.tarefa else f"ERRO: {exc}")
        return 1
