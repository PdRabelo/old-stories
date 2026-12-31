"""A mesa (E4): o servidor local da página onde o usuário marca a vitrine (docs/MESA_PAGINA.md).

  python -m mesa serve [--porta 8766]

Serve:
- /                       a página (pagina/index.html, mesa.js, mesa.css)
- /regiao/...             os ladrilhos do olho de região (out/terreno/regiao: info.json, altura.bin, cima.jpg)
- GET  /api/estado        vitrine, classes de marca, construções (com ficha e ocupantes) e lugares
- GET  /api/marcas        {"versao", "marcas"}; a versão é o hash do arquivo
- PUT  /api/marcas        {"base", "marcas"}: grava se a base for a versão atual (senão 409 com a atual) e se a
                          lista passar na checagem do formato (senão 400 com os erros)
- GET  /api/planta/<id>   a planta de uma construção: as colunas que ela ocupa, para arrastar na página
- /regiao_antes/...       o olho de região de antes do último `mesa construir` (para o antes e o depois)
- GET  /api/construir     o relatório do último `mesa construir` (out/terreno/construir.json)
- GET  /api/arte          vistas e avisos da última montagem, do save e das fotos desta vitrine
- POST /api/lote/<id>/ficha  faz a ficha do lugar do lote (E4b) a partir do lugar guardado; devolve a página
- /lotes/<id>/...         a ficha e a folha do lote (out/lotes)
- POST /api/relevo/previa {x0, z0, largura, profundidade, de?, k?} ou {alvo: id}: a prévia do relevo em segundos
                          (MESA_RELEVO.md, R0); as imagens ficam em /relevo/pagina/
                          `sem: [ids]` = o "antes" sem estes itens (a prévia de uma marca de terreno: marca_<id>)
- GET  /api/relevo        os relevos (R3): cada terreno/relevo_<id>.yaml ou rascunho, com estado, pincéis
                          (contornos), variação escolhida, a marca do pedido e os lotes-rascunho dos ganchos
- POST /api/relevo/<id>/aceitar | descartar   o mesmo que `mesa relevo aceitar|descartar <id>`
- /relevo/...             as prévias do relevo (out/relevo)
- GET  /api/historia      a camada História (Q3, HISTORIA_MODELO.md seção 9): NPCs no posto, quests, arcos e os
                          problemas do verificador com o ponto do mapa (historia/mapa.py); refeita quando algum
                          arquivo da história, dos ocupantes, das marcas ou do postos.json muda

O marcas.json é o canal com a IA: a página grava o que o usuário marca, a IA lê e escreve propostas (autor "ia")
no mesmo arquivo, e a página percebe a mudança sozinha (pergunta a versão a cada poucos segundos).
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from .. import cenas, distritos
from ..distritos import gravar_marcas, versao_marcas
from ..dados import CLASSES_MARCA, ETAPAS_LOTE, carregar, erros_marcas

PAGINA = Path(__file__).resolve().parent


def ler_marcas(p: Path) -> dict:
    """p: a pasta da vitrine. As marcas da vitrine e dos distritos juntas (mesa/distritos.py)."""
    return {"versao": versao_marcas(p), "marcas": distritos.ler_marcas(p)}


def planta(arq: Path) -> dict:
    """As colunas que a construção ocupa (relativas à posição dela, rotação 0) e a altura de cada uma."""
    from .. import obra as ob
    o, blocos = ob.construir(arq)
    if not o.terreno:
        blocos = {p: s for p, s in blocos.items() if p[1] >= 0}
    topo: dict[tuple[int, int], int] = {}
    for (x, y, z) in blocos:
        if topo.get((x, z), -999) < y:
            topo[(x, z)] = y
    xs = [k[0] for k in topo]
    zs = [k[1] for k in topo]
    return {"celulas": [[x, z, y] for (x, z), y in sorted(topo.items())],
            "caixa": [min(xs), min(zs), max(xs), max(zs)], "altura": max(topo.values()) + 1}


class Mesa:
    """O estado do servidor: a pasta da vitrine e a do olho de região."""

    def __init__(self, pasta_vitrine: Path, pasta_regiao: Path):
        self.vitrine = pasta_vitrine
        self.regiao = pasta_regiao
        self.antes = pasta_regiao.parent / "regiao_antes"
        self.relatorio = pasta_regiao.parent / "construir.json"
        self.arte = pasta_regiao.parent.parent / "avaliacoes"
        self.lotes = pasta_regiao.parent.parent / "lotes"
        self._lugar = None                              # (mtime do meta.json, lugar guardado)
        self.trava = threading.Lock()
        self.trava_previa = threading.Lock()
        self.relevo = pasta_regiao.parent.parent / "relevo"
        self._plantas: dict[str, tuple[float, dict]] = {}
        self._historia: tuple[tuple, dict] | None = None   # (assinatura dos arquivos, mapa)

    def estado(self) -> dict:
        v = carregar(self.vitrine)
        cfg = v.config

        def ocupantes(e):
            out = []
            for ref, campo in e.filhos:
                o = v.busca(ref)
                if o is not None and o.tipo == "ocupante":
                    out.append({"id": o.id, "papel": campo, "oficio": o.dados.get("oficio"),
                                "nome": o.dados.get("nome")})
            return out

        cons = []
        for c in v.construcoes.values():
            d = c.dados
            cons.append({"id": c.id, "funcao": d.get("funcao"), "estado": d.get("estado"),
                         "lugar": d.get("lugar"), "assinatura": d.get("assinatura"),
                         "singular": d.get("singular"), "nota_olho": d.get("nota_olho"),
                         "tem_planta": distritos.obra(self.vitrine, c.id).exists(),
                         "ocupantes": ocupantes(c)})
        lugares = [{"id": lg.id, "tipo": lg.dados.get("tipo"), "nome": lg.dados.get("nome"),
                    "estado": lg.dados.get("estado"), "posicao": lg.dados.get("posicao")}
                   for lg in v.lugares.values()]
        return {"vitrine": {"id": v.id, "nome": cfg.get("nome", v.id), "tamanho": cfg["tamanho"],
                            "origem_mundo": cfg["origem_mundo"], "nivel_do_mar": cfg.get("nivel_do_mar")},
                "classes": {k: list(x) for k, x in CLASSES_MARCA.items()}, "etapas": list(ETAPAS_LOTE),
                "cenas": [{"id": vs, "historia": c["historia"]} for c in cenas.biblioteca().values() for vs in c["versoes"]],
                "construcoes": cons, "lugares": lugares, "entrada": cfg.get("entrada"),
                "regiao": (self.regiao / "info.json").exists(),
                "antes": (self.antes / "info.json").exists(),
                "avisos": v.erros[:20]}

    def gravar(self, corpo: dict) -> tuple[int, dict]:
        marcas = corpo.get("marcas")
        if not isinstance(marcas, list):
            return 400, {"erros": ["'marcas' tem de ser uma lista"]}
        with self.trava:
            atual = ler_marcas(self.vitrine)
            if corpo.get("base") != atual["versao"]:
                return 409, atual
            v = carregar(self.vitrine)
            erros = erros_marcas(v, marcas)
            if erros:
                return 400, {"erros": erros}
            return 200, {"versao": gravar_marcas(self.vitrine, marcas)}

    def ficha(self, lote_id: str) -> tuple[int, dict]:
        """A ficha do lugar do lote, do lugar guardado (out/terreno/lugar/<vitrine>). Sem ele, não monta aqui (minutos):
        pede o `mesa terreno`."""
        from ..lote import achar
        from ..lote.ficha import fazer
        from ..terreno import guardado
        v = carregar(self.vitrine)
        try:
            lote = achar(v, lote_id)
        except KeyError as e:
            return 404, {"erros": [str(e)]}
        if not guardado.existe(v.id):
            return 409, {"erros": [f"sem o lugar guardado da vitrine {v.id} (out/terreno/lugar/{v.id}): rode 'python -m mesa "
                                   f"--vitrine {v.id} terreno --sem-regiao' uma vez (~3 min)"]}
        mt = guardado.quando(v.id)
        with self.trava:
            if self._lugar is None or self._lugar[0] != mt:
                self._lugar = (mt, guardado.carregar(v.id))
            lugar = self._lugar[1]
        r = fazer(v, lote, lugar, self.regiao, self.lotes / lote_id)
        return 200, {"pagina": f"lotes/{lote_id}/ficha.html?t={int(mt)}", "imagens": [p.name for p in r["imagens"]]}

    def previa(self, corpo: dict) -> tuple[int, dict]:
        """A prévia do relevo (MESA_RELEVO.md, R0): {x0, z0, largura, profundidade, de?} ou {alvo: id}. Roda só os
        pincéis no recorte (segundos) e grava em out/relevo/pagina/. Uma de cada vez."""
        from ..terreno import previa as pv
        v = carregar(self.vitrine)
        de = corpo.get("de") or "sul"
        if de not in pv.LADOS:
            return 400, {"erros": [f"lado '{de}' (use {', '.join(pv.LADOS)})"]}
        try:
            if corpo.get("alvo"):
                x0, z0, w, d = pv.caixa_de(v, str(corpo["alvo"]))
            else:
                x0, z0, w, d = (int(float(corpo[k])) for k in ("x0", "z0", "largura", "profundidade"))
        except (KeyError, ValueError) as e:
            return 400, {"erros": [f"prévia: {e}"]}
        sem = [str(x) for x in corpo.get("sem") or []] or None
        if corpo.get("marca"):
            # a prévia de uma marca de terreno (R3): o "depois" com ela valendo (mesmo se ainda for proposta da IA),
            # o "antes" sem ela; o delta diz quanto ela sobe e desce
            mid = str(corpo["marca"])
            v.marcas = [dict(m, estado="aceita") if m.get("id") == mid and m.get("estado") == "proposta" else m
                        for m in v.marcas]
            sem = [f"marca_{mid}"]
        with self.trava_previa:
            info = pv.rodar(v, x0, z0, w, d, de=de, k=float(corpo.get("k", 0.3)), pasta=self.relevo / "pagina",
                            sem=sem, propostas=[] if corpo.get("marca") else None)
        t = int(time.time() * 1000)
        info["url"] = {k: f"relevo/pagina/{n}?t={t}" for k, n in info["imagens"].items()}
        return 200, info

    def relevos(self) -> dict:
        """Os relevos para a lista da página (R3)."""
        from ..relevo.integracao import relevos
        return {"relevos": relevos(carregar(self.vitrine))}

    def acao_relevo(self, rid: str, acao: str) -> tuple[int, dict]:
        """aceitar ou descartar as propostas de um relevo (mexe no terreno e no marcas.json, sob a trava das marcas)."""
        from ..relevo import proposta as rp
        if acao not in ("aceitar", "descartar"):
            return 404, {"erros": [f"ação '{acao}'"]}
        with self.trava:
            try:
                linhas = getattr(rp, acao)(carregar(self.vitrine), rid)
            except ValueError as e:
                return 400, {"erros": [str(e)]}
        return 200, {"linhas": linhas, "versao": versao_marcas(self.vitrine)}

    def historia(self) -> dict:
        """A camada História da página. Fica guardada até mudar um arquivo de que ela depende."""
        repo = PAGINA.parents[2]
        raiz = repo / "historia"
        arqs = [p for p in raiz.rglob("*") if p.is_file()] if raiz.is_dir() else []
        for padrao in ("ocupantes/*.yaml", "lugares/*.yaml", "marcas.json"):
            arqs += distritos.arquivos(self.vitrine, padrao)
        arqs += [self.vitrine / "postos.json"]
        ass = tuple(sorted((str(p), p.stat().st_mtime) for p in arqs if p.exists()))
        if self._historia and self._historia[0] == ass:
            return self._historia[1]
        from historia.carregar import carregar as carregar_historia
        from historia.catalogo import carregar_catalogo
        from historia.mapa import mapa
        from historia.verificar import verificar
        h = carregar_historia(raiz)
        cat = carregar_catalogo(repo)
        m = mapa(h, cat, verificar(h, cat), self.vitrine.name)
        m["versao"] = hashlib.sha1(repr(ass).encode()).hexdigest()[:12]
        self._historia = (ass, m)
        return m

    def planta(self, cid: str) -> dict | None:
        arq = distritos.obra(self.vitrine, cid)
        if not arq.exists():
            arq = cenas.arquivo(cid) or arq
        if not arq.exists():
            return None
        mt = arq.stat().st_mtime
        cache = self._plantas.get(cid)
        if cache is None or cache[0] != mt:
            cache = (mt, planta(arq))
            self._plantas[cid] = cache
        return cache[1]


def _handler(mesa: Mesa):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):       # silencioso, menos os erros
            if args and str(args[1]).startswith(("4", "5")) and not str(args[1]).startswith("404"):
                super().log_message(fmt, *args)

        def _json(self, codigo: int, obj) -> None:
            dados = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dados)

        def _arquivo(self, base: Path, rel: str) -> None:
            alvo = (base / rel).resolve()
            if base.resolve() not in alvo.parents and alvo != base.resolve() or not alvo.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            tipo = mimetypes.guess_type(alvo.name)[0] or "application/octet-stream"
            dados = alvo.read_bytes()
            st = alvo.stat()
            etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
            if self.headers.get("If-None-Match") == etag:        # não mudou: o navegador usa a cópia dele
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("ETag", etag)
            self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text/")
                                                     or tipo.endswith("javascript") else ""))
            self.send_header("Content-Length", str(len(dados)))
            # tudo é conferido a cada pedido (304 se igual): com max-age, ao trocar de vitrine o navegador mostrava
            # os ladrilhos da vitrine anterior, que têm as mesmas URLs
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            caminho = unquote(urlparse(self.path).path)
            try:
                if caminho in ("/", "/index.html"):
                    return self._arquivo(PAGINA, "index.html")
                if caminho in ("/mesa.js", "/mesa.css"):
                    return self._arquivo(PAGINA, caminho[1:])
                if caminho.startswith("/regiao/"):
                    return self._arquivo(mesa.regiao, caminho[len("/regiao/"):])
                if caminho.startswith("/lotes/"):
                    return self._arquivo(mesa.lotes, caminho[len("/lotes/"):])
                if caminho.startswith("/passagem/"):
                    from re import fullmatch
                    rel = caminho[len("/passagem/"):]
                    if fullmatch(r"[a-z0-9_]+/ciclos/[a-z0-9_]+/volta_[1-3]/(comparar\.html|critica/\d+_[AB]\.png)", rel):
                        return self._arquivo(mesa.arte / carregar(mesa.vitrine).id, rel)
                    return self.send_error(HTTPStatus.NOT_FOUND)
                if caminho.startswith("/relevo/"):
                    return self._arquivo(mesa.relevo, caminho[len("/relevo/"):])
                if caminho.startswith("/regiao_antes/"):
                    return self._arquivo(mesa.antes, caminho[len("/regiao_antes/"):])
                if caminho == "/api/construir":
                    if not mesa.relatorio.exists():
                        return self._json(404, {"erros": ["nada construído ainda"]})
                    return self._json(200, json.loads(mesa.relatorio.read_text(encoding="utf-8")))
                if caminho == "/api/arte":
                    from ..arte import painel
                    return self._json(200, painel(carregar(mesa.vitrine), mesa.arte))
                if caminho == "/api/estado":
                    return self._json(200, mesa.estado())
                if caminho == "/api/marcas":
                    return self._json(200, ler_marcas(mesa.vitrine))
                if caminho == "/api/relevo":
                    return self._json(200, mesa.relevos())
                if caminho == "/api/historia":
                    return self._json(200, mesa.historia())
                if caminho.startswith("/api/planta/"):
                    p = mesa.planta(caminho.rsplit("/", 1)[1])
                    return self._json(200, p) if p else self._json(404, {"erros": ["sem planta"]})
                self.send_error(HTTPStatus.NOT_FOUND)
            except Exception as e:                # noqa: BLE001 - a página mostra o erro
                self._json(500, {"erros": [f"{type(e).__name__}: {e}"]})

        def do_POST(self):
            partes = urlparse(self.path).path.strip("/").split("/")
            if partes == ["api", "relevo", "previa"]:
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    corpo = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
                    codigo, resp = mesa.previa(corpo)
                except Exception as e:            # noqa: BLE001 - a página mostra o erro
                    codigo, resp = 500, {"erros": [f"{type(e).__name__}: {e}"]}
                return self._json(codigo, resp)
            if len(partes) == 4 and partes[:2] == ["api", "relevo"]:
                try:
                    codigo, resp = mesa.acao_relevo(partes[2], partes[3])
                except Exception as e:            # noqa: BLE001 - a página mostra o erro
                    codigo, resp = 500, {"erros": [f"{type(e).__name__}: {e}"]}
                return self._json(codigo, resp)
            if len(partes) == 4 and partes[:2] == ["api", "lote"] and partes[3] == "ficha":
                try:
                    codigo, resp = mesa.ficha(partes[2])
                except Exception as e:            # noqa: BLE001 - a página mostra o erro
                    codigo, resp = 500, {"erros": [f"{type(e).__name__}: {e}"]}
                return self._json(codigo, resp)
            self.send_error(HTTPStatus.NOT_FOUND)

        def do_PUT(self):
            if urlparse(self.path).path != "/api/marcas":
                return self.send_error(HTTPStatus.NOT_FOUND)
            try:
                n = int(self.headers.get("Content-Length") or 0)
                corpo = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            except (ValueError, UnicodeDecodeError) as e:
                return self._json(400, {"erros": [f"JSON inválido: {e}"]})
            codigo, resp = mesa.gravar(corpo)
            self._json(codigo, resp)

    return H


def servidor(mesa: Mesa, porta: int, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, porta), _handler(mesa))
