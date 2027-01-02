"""O lugar guardado (E4b, MESA_LOTE.md): o chão final, as árvores e as peças do último `mesa terreno` ou
`mesa construir`, gravados em out/terreno/lugar/<vitrine>/ para a ficha do lote, a obra escrita para o chão real e a
avaliação lerem em segundos, sem remontar o terreno (~3 min). Cada vitrine tem a sua pasta: montar uma não apaga a outra.

- chao.npz: as grades do terreno.chao.Chao em inteiros pequenos (y, água, topo, tipo, plantas...);
- meta.json: paleta, plantas, tipos, margens, origem, quando e de que comando;
- arvores.pkl: as árvores plantadas (posição, espécie) e as variantes (templates);
- pecas.pkl: as peças das marcas (obras no lugar, cercas, pontes, lavouras) com os blocos.

`carregar` devolve um Chao igual ao do vestir (as funções de chao.py e marcas.py servem nele), as Arvores e as
peças. Quando não há o lugar guardado, `carregar_ou_montar` monta o terreno sem desenhar nada e grava.
"""

from __future__ import annotations

import json
import pickle
import time
from pathlib import Path

import numpy as np

PASTA = Path(__file__).resolve().parents[2] / "out" / "terreno" / "lugar"
GRADES = {"y": np.int16, "agua": np.int16, "ingreme": np.bool_, "bioma": np.uint8, "topo": np.uint8,
          "padrao": np.uint8, "planta": np.uint8, "alto": np.uint8, "tipo": np.uint8, "dist_agua": np.int16,
          "margem": np.uint8, "sem_arvore": np.bool_, "parede": np.uint8, "saia": np.uint8, "hera": np.uint16}


def pasta_de(vitrine: str) -> Path:
    return PASTA / vitrine


def quando(vitrine: str) -> float:
    """A hora do arquivo: muda quando a vitrine é montada de novo."""
    return (pasta_de(vitrine) / "meta.json").stat().st_mtime


def salvar(chao, arv, pecas, vitrine: str, comando: str = "") -> Path:
    from .chao import SEM_AGUA
    pasta = pasta_de(vitrine)
    pasta.mkdir(parents=True, exist_ok=True)
    grades = {}
    for k, tp in GRADES.items():
        a = getattr(chao, k, None)
        if a is None:
            continue
        if k == "agua":                                  # SEM_AGUA não cabe em int16
            a = np.where(a == SEM_AGUA, -32768, a)
        if tp != np.bool_:
            info = np.iinfo(tp)
            if a.size and (a.min() < info.min or a.max() > info.max):
                raise ValueError(f"lugar guardado: {k} sai de {tp.__name__}")
        grades[k] = a.astype(tp)
    np.savez_compressed(pasta / "chao.npz", **grades)
    meta = {"origem": list(chao.origem), "paleta": chao.paleta, "plantas": chao.plantas, "tipos": chao.tipos,
            "margens": chao.margens, "paredes": chao.paredes, "quando": time.strftime("%Y-%m-%d %H:%M"), "comando": comando,
            "vitrine": vitrine}
    (pasta / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    with open(pasta / "arvores.pkl", "wb") as f:
        pickle.dump(arv, f, protocol=pickle.HIGHEST_PROTOCOL)
    with open(pasta / "pecas.pkl", "wb") as f:
        pickle.dump([(p.nome, p.blocos) for p in (pecas or [])], f, protocol=pickle.HIGHEST_PROTOCOL)
    return pasta


def existe(vitrine: str) -> bool:
    pasta = pasta_de(vitrine)
    return (pasta / "chao.npz").exists() and (pasta / "meta.json").exists()


def carregar(vitrine: str):
    """(Chao, Arvores, [(nome, blocos)], meta)."""
    from .chao import SEM_AGUA, Chao
    pasta = pasta_de(vitrine)
    meta = json.loads((pasta / "meta.json").read_text(encoding="utf-8"))
    z = np.load(pasta / "chao.npz")
    g = {k: z[k] for k in z.files}
    for k, a in g.items():
        if a.dtype != np.bool_:
            g[k] = a.astype(np.int64)
    g["agua"] = np.where(g["agua"] == -32768, SEM_AGUA, g["agua"])
    sem_arvore = g.pop("sem_arvore", None)
    margem = g.pop("margem", None)
    c = Chao(origem=tuple(meta["origem"]), margem=margem, margens=meta["margens"], paleta=meta["paleta"],
             plantas=meta["plantas"], tipos=meta["tipos"], sem_arvore=sem_arvore,
             paredes=meta.get("paredes", []), **g)
    arv = pecas = None
    if (pasta / "arvores.pkl").exists():
        with open(pasta / "arvores.pkl", "rb") as f:
            arv = pickle.load(f)
    if (pasta / "pecas.pkl").exists():
        with open(pasta / "pecas.pkl", "rb") as f:
            pecas = pickle.load(f)
    return c, arv, pecas or [], meta


def carregar_ou_montar(v, avisar=print):
    """O lugar guardado; sem ele, monta o terreno com as marcas (sem desenhar nada, ~2-3 min) e grava."""
    if existe(v.id):
        return carregar(v.id)
    from .montar import montar, vestir
    avisar(f"sem o lugar guardado da vitrine {v.id} (out/terreno/lugar/{v.id}): montando o terreno com as marcas, sem desenhar "
           "(~3 min)...")
    t = montar(v)
    c, arv = vestir(t)
    salvar(c, arv, t.plano.pecas if t.plano is not None else [], v.id, "lote ficha (montado na hora)")
    return carregar(v.id)
