"""A pele das paredes (o /relevo, ensaio do vale_encantado, 2026-11-28): o chão por área só pinta o bloco de cima de
cada coluna, e a face de um paredão é o lado das colunas altas, que o jogo enche de pedra do bioma. Esta peça pinta a
face: faixas de rocha (estratos), manchas e veios de verde.

Em vegetacao/chao.yaml:

    paredes:
      rocha_do_vale:
        faixas:              # de baixo para cima, repetindo; cada uma: os blocos (pesos) e a espessura
          - {blocos: {minecraft:andesite: 3, minecraft:stone: 1}, altura: 5}
          - {blocos: {minecraft:calcite: 3, minecraft:diorite: 1}, altura: 3}
        manso: 5             # dentro da faixa os blocos vêm em manchas deitadas deste tamanho, em vez de sorteados um a um (sem isto, a face lê como xadrez)
        ondula: 3            # as faixas sobem e descem até tantos blocos (ruído largo)
        inclina: 0.03        # as faixas sobem tantos blocos por bloco para leste (mergulho das camadas)
        manchas: {minecraft:cobblestone: 1, minecraft:mossy_cobblestone: 2}
        manchas_frac: 0.10   # fração da face em manchas (blocos de 3 x 3 x 3)
        verde: {minecraft:moss_block: 3, minecraft:azalea_leaves: 2, minecraft:flowering_azalea_leaves: 1}
        verde_frac: 0.15     # fração em veios verdes (colunas de 2 x 2 por 6 de altura)
        hera: {quanto: 0.35, manchas: 5}    # a hera da casa (oldstories:ivy) caindo da crista, em cortinas: a parte da face que ela cobre e o tamanho da mancha
    areas:
      - {id: paredes_do_vale, parede: rocha_do_vale, pontos: [...], borda: 6}

Vale para as colunas da área que ficam pelo menos FACE_MIN acima do vizinho mais baixo (a beira de um paredão): da
altura do vizinho + 1 até o topo (o topo só se a encosta é íngreme; na borda de cima a grama fica). O jogo
(`chao.blocos_da_coluna`) e a prévia (`previa.obliqua`) escolhem o bloco pela mesma conta, em coordenadas locais.
"""

from __future__ import annotations

import numpy as np

from .campo import fbm

FACE_MIN = 3


def nomes(spec: dict) -> list[str]:
    out = []
    for f in spec.get("faixas") or []:
        out += [n for n in f["blocos"] if n not in out]
    for chave in ("manchas", "verde"):
        out += [n for n in (spec.get(chave) or {}) if n not in out]
    return out


def checar(nome: str, spec: dict) -> list[str]:
    if not spec.get("faixas"):
        return [f"chao.yaml: parede '{nome}' sem faixas"]
    erros = []
    for k, f in enumerate(spec["faixas"]):
        if not f.get("blocos") or int(f.get("altura", 4)) < 1:
            erros.append(f"chao.yaml: parede '{nome}', faixa {k}: precisa de blocos e altura >= 1")
    return erros


def deslocamento(spec: dict, X, Z, semente: int = 0):
    """O quanto as faixas sobem em cada coluna (ondulação larga + mergulho para leste)."""
    return float(spec.get("ondula", 3)) * fbm(np.asarray(X, float), np.asarray(Z, float), semente + 401, 48.0, 2) \
        + float(spec.get("inclina", 0.0)) * np.asarray(X, float)


def _hash(a, b, semente):
    from .chao import branco
    return branco(a, b, semente)


def _sortear(pesos: dict, w, idx, onde, lista):
    tot = float(sum(pesos.values()))
    c = 0.0
    itens = list(pesos.items())
    for k, (nome, p) in enumerate(itens):
        fim = 1.0 if k == len(itens) - 1 else c + float(p) / tot
        sel = onde & (w >= c) & (w < fim) if k < len(itens) - 1 else onde & (w >= c)
        idx[sel] = lista.index(nome)
        c = fim


def escolher(spec: dict, X, Y, Z, off, semente: int = 0) -> np.ndarray:
    """Índice em nomes(spec) do bloco de face em (X, Y, Z) locais; `off` = deslocamento(spec, X, Z) da coluna
    (mesma forma de X ou que se espalha nela)."""
    X = np.asarray(X, np.int64)
    Y = np.asarray(Y, np.int64)
    Z = np.asarray(Z, np.int64)
    X, Y, Z, off = np.broadcast_arrays(X, Y, Z, off)
    lista = nomes(spec)
    alturas = [int(f.get("altura", 4)) for f in spec["faixas"]]
    total = sum(alturas)
    pos = np.mod(np.floor(Y + off).astype(np.int64), total)
    idx = np.zeros(X.shape, np.int64)
    w = _hash(X * 7 + Y * 131, Z * 11 - Y * 97, semente + 1)
    if spec.get("manso"):
        from .chao import parcela
        n = fbm(X + 2.1 * Y, Z + 1.7 * Y, semente + 31, float(spec["manso"]), 2)
        w = np.clip(parcela(n) + 0.12 * (w - 0.5), 0.0, 0.999)
    acc = 0
    for f, a in zip(spec["faixas"], alturas):
        _sortear(f["blocos"], w, idx, (pos >= acc) & (pos < acc + a), lista)
        acc += a
    if spec.get("manchas"):
        cel = _hash(np.floor_divide(X, 3) + np.floor_divide(Y, 3) * 7919, np.floor_divide(Z, 3), semente + 11)
        _sortear(spec["manchas"], _hash(X * 3 + Y * 17, Z * 5 + Y * 29, semente + 13), idx,
                 cel < float(spec.get("manchas_frac", 0.1)), lista)
    if spec.get("verde"):
        seg = np.floor_divide(Y, 6)
        cel = _hash(np.floor_divide(X, 2) + seg * 1543, np.floor_divide(Z, 2) - seg * 271, semente + 21)
        _sortear(spec["verde"], _hash(X * 5 - Y * 3, Z * 7 + Y * 11, semente + 23), idx,
                 cel < float(spec.get("verde_frac", 0.15)), lista)
    return idx


def mais_baixo(y: np.ndarray) -> np.ndarray:
    """O chão do vizinho de 4 mais baixo de cada coluna (borda repetida)."""
    p = np.pad(y, 1, mode="edge")
    return np.minimum.reduce([p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1], p[:-2, 1:-1]])


def estado(nome: str):
    from osw.build.template import State
    return State.of(nome, persistent=True) if nome.endswith("_leaves") else State(nome)
