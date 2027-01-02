"""Guarda o resultado de uma etapa do `mesa construir` enquanto o que ela lê for igual, byte a byte.

Montar o terreno e calcular o chão de 3072 x 3072 custa meio minuto, e quem está mexendo numa obra não muda nenhum dos dois. Cada etapa tem um
arquivo só em out/cache/etapas/<nome>.pkl: outra chave escreve por cima. Apagar a pasta é sempre seguro; `MESA_SEM_CACHE=1` desliga.

Os mapas de inteiros vão no menor tipo que os comporta e voltam no de origem: um Chao tem uma dúzia de mapas de 75 MB.
"""

from __future__ import annotations

import hashlib
import io
import os
import pickle
from dataclasses import fields, is_dataclass
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "out" / "cache" / "etapas"
MENORES = (np.int8, np.int16, np.int32)


def resumo(*partes) -> str:
    """Um resumo estável de qualquer dado: os mapas do numpy entram inteiros, mesmo dentro de listas e dataclasses (o repr cortaria o meio deles)."""
    h = hashlib.sha1()

    def por(p):
        if isinstance(p, np.ndarray):
            h.update(f"{p.dtype}{p.shape}".encode())
            if p.dtype.kind == "O":              # um mapa de textos guarda endereços: entra pelo que diz
                por(p.tolist())
            else:
                h.update(np.ascontiguousarray(p).data)
        elif isinstance(p, bytes):
            h.update(p)
        elif is_dataclass(p):
            h.update(type(p).__name__.encode())
            for c in fields(p):
                h.update(c.name.encode())
                por(getattr(p, c.name))
        elif isinstance(p, dict):
            h.update(b"{")
            for k, v in p.items():
                por(k)
                por(v)
        elif isinstance(p, (list, tuple)):
            h.update(b"[")
            for v in p:
                por(v)
        else:
            h.update(repr(p).encode())
        h.update(b"\0")
    for p in partes:
        por(p)
    return h.hexdigest()


def codigo(*padroes: str, fora: tuple = ()) -> str:
    """O conteúdo dos .py que casam com os padrões (a partir de worldgen/), menos os nomes de `fora`."""
    partes = []
    for g in padroes:
        for a in sorted(RAIZ.glob(g)):
            if a.name not in fora:
                partes += [a.relative_to(RAIZ).as_posix(), a.read_bytes()]
    return resumo(*partes)


def _voltar(dados: bytes, menor: str, tipo: str, forma: tuple):
    return np.frombuffer(dados, dtype=menor).astype(tipo).reshape(forma)


class _Enxuto(pickle.Pickler):
    def reducer_override(self, a):
        if type(a) is np.ndarray and a.dtype.kind == "i" and a.size > 4096:
            lo, hi = int(a.min()), int(a.max())
            for t in MENORES:
                f = np.iinfo(t)
                if f.min <= lo and hi <= f.max and np.dtype(t).itemsize < a.dtype.itemsize:
                    return _voltar, (a.astype(t).tobytes(), np.dtype(t).str, a.dtype.str, a.shape)
        return NotImplemented


def guardar(nome: str, chave: str, valor, extra=None) -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    arq = PASTA / f"{nome}.pkl"
    tmp = arq.with_suffix(f".{os.getpid()}.tmp")
    with open(tmp, "wb") as f:
        pickle.dump((chave, extra), f, protocol=5)
        _Enxuto(f, protocol=5).dump(valor)
    tmp.replace(arq)


def buscar(nome: str, chave: str, vale=None):
    """O valor guardado, ou None. `vale(extra)` confere o que só se sabe depois de ter rodado (os arquivos que a etapa abriu)."""
    if os.environ.get("MESA_SEM_CACHE"):
        return None
    try:
        with open(PASTA / f"{nome}.pkl", "rb", buffering=io.DEFAULT_BUFFER_SIZE * 64) as f:
            dele, extra = pickle.load(f)
            if dele != chave or (vale is not None and not vale(extra)):
                return None
            return pickle.load(f)
    except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ImportError, ValueError, TypeError):
        return None
