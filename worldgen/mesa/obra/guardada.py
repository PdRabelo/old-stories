"""A obra que não mudou não se constrói de novo.

O `mesa construir` rodava as trinta e tantas obras de lote três vezes por volta (a pegada, o chão do jogo e os postos) para mudar uma só. Aqui cada
resultado fica guardado em out/cache/obras/<id>.pkl com o que ele leu: o código, o arquivo da obra, as peças da forja e o pedaço de chão que ela
olhou. Vale enquanto tudo isso for igual, byte a byte; qualquer diferença roda de novo. Apagar a pasta é sempre seguro.
"""

from __future__ import annotations

import hashlib
import pickle
from functools import lru_cache
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "out" / "cache" / "obras"
GUARDA = 6                                      # resultados por obra: os dois passos do construir e as idas e vindas de quem está mexendo
CODIGO = ("mesa/obra/*.py", "mesa/leis.py", "mesa/olho/geometria.py", "mesa/olho/recursos.py", "mesa/terreno/plantas.py", "osw/build/template.py")


def _resumo(*partes) -> str:
    h = hashlib.blake2b(digest_size=16)
    for p in partes:
        h.update(p if isinstance(p, bytes) else repr(p).encode())
        h.update(b"\0")
    return h.hexdigest()


@lru_cache(None)
def _codigo() -> str:
    """O motor das obras e as peças instaladas. Os modelos entram pelo tamanho e pela hora: são milhares de arquivos."""
    partes = []
    for g in CODIGO:
        for a in sorted(RAIZ.glob(g)):
            partes += [a.name, a.read_bytes()]
    res = RAIZ.parent / "src" / "main" / "resources"
    partes.append((res / "oldstories_blocks.json").read_bytes())
    for sub in ("blockstates", "models/block"):
        for a in sorted((res / "assets" / "oldstories" / sub).rglob("*.json")):
            s = a.stat()
            partes.append((a.name, s.st_size, s.st_mtime_ns))
    from ..terreno.chao import SOB
    partes.append(sorted(SOB.items()))
    return _resumo(*partes)


def _chave(ol) -> str:
    y = ol.arquivo.with_suffix(".yaml")
    return _resumo(_codigo(), ol.arquivo.read_bytes(), y.read_bytes() if y.exists() else b"", ol.pos, ol.rot, ol.y0)


def _janela(c, caixa) -> str:
    """O chão que a obra leu: altura, água e o bloco de cima, pelo nome (a ordem da paleta muda de uma montagem para outra)."""
    x0, z0, x1, z1 = caixa
    tz, tx = c.y.shape
    sl = (slice(max(0, z0), min(tz, z1 + 1)), slice(max(0, x0), min(tx, x1 + 1)))
    partes = [tuple(int(v) for v in caixa), (tz, tx), np.asarray(c.y[sl], np.int64).tobytes(), np.asarray(c.agua[sl], np.int64).tobytes()]
    if getattr(c, "ingreme", None) is not None:
        partes.append(np.asarray(c.ingreme[sl], bool).tobytes())
    pal, tp = getattr(c, "paleta", None), getattr(c, "topo", None)
    if pal and tp is not None:
        t = np.asarray(tp[sl], np.int64)
        usados = np.unique(t)
        novo = {int(i): n for n, i in enumerate(sorted(usados, key=lambda i: pal[int(i)]))}
        lut = np.zeros(int(usados.max()) + 1, np.int64) if usados.size else np.zeros(1, np.int64)
        for i, n in novo.items():
            lut[i] = n
        partes += [[pal[int(i)] for i in sorted(usados, key=lambda i: pal[int(i)])], lut[t].tobytes()]
    return _resumo(*partes)


def _mata(arv, pos, raio: int) -> str:
    if arv is None or raio < 0:
        return ""
    return _resumo(sorted((a.x, a.y, a.z, a.especie) for a in arv.plantadas if (a.x - pos[0]) ** 2 + (a.z - pos[1]) ** 2 <= raio * raio))


def _arquivo(oid: str) -> Path:
    return PASTA / f"{oid}.pkl"


def _ler(oid: str) -> list:
    try:
        with open(_arquivo(oid), "rb") as f:
            return pickle.load(f)
    except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ImportError):
        return []


def buscar(ol, c, arv, inspecao: bool) -> bool:
    """Preenche `ol` com o resultado guardado, se ainda vale. `inspecao`: precisa dos avisos do inspetor."""
    chave = _chave(ol)
    for e in _ler(ol.id):
        if e["chave"] != chave or (inspecao and e["inspecao"] is None):
            continue
        if _janela(c, e["caixa"]) == e["janela"] and _mata(arv, ol.pos, e["raio"]) == e["mata"]:
            ol.blocos, ol.pegada, ol.piso, ol.postos = dict(e["blocos"]), set(e["pegada"]), e["piso"], e["postos"]
            ol.inspecao = list(e["inspecao"] or [])
            return True
    return False


def guardar(ol, sitio, c, arv, inspecao: bool) -> None:
    e = {"chave": _chave(ol), "caixa": tuple(sitio.lido), "janela": _janela(c, sitio.lido), "raio": sitio.mata, "mata": _mata(arv, ol.pos, sitio.mata),
         "blocos": ol.blocos, "pegada": ol.pegada, "piso": ol.piso, "postos": ol.postos, "inspecao": list(ol.inspecao) if inspecao else None}
    igual = lambda v: v["chave"] == e["chave"] and v["caixa"] == e["caixa"] and v["janela"] == e["janela"] and v["mata"] == e["mata"]
    PASTA.mkdir(parents=True, exist_ok=True)
    velhas = [v for v in _ler(ol.id) if not igual(v)]
    with open(_arquivo(ol.id), "wb") as f:
        pickle.dump([e, *velhas][:GUARDA], f, protocol=pickle.HIGHEST_PROTOCOL)


def rodar(obras, c, arv=None, inspecionar: bool = True) -> int:
    """As obras de lote no chão `c`: a que não mudou vem guardada, as outras rodam, e só elas passam no inspetor. Devolve quantas rodaram."""
    from .lugar import inspecionar_todas, rodar_de_lote
    faltam = [ol for ol in obras if not buscar(ol, c, arv, inspecionar)]
    pares = [(ol, rodar_de_lote(ol, c, arv)) for ol in faltam]
    if inspecionar and pares:
        inspecionar_todas(pares)
    for ol, o in pares:
        guardar(ol, o.lugar, c, arv, inspecionar)
    return len(pares)
