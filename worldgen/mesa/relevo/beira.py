"""A beira de um paredão, pronta para `beiral` e prateleira (lição da gaveta, docs/MESA_RELEVO_LICOES.md, seção 4).

Foi script descartável duas vezes, e na segunda uma prateleira saiu vazia: a linha estava na beira de cima, mas na
altura dela a face ficava ~25 blocos adiante (a ponta entre as quedas é inclinada). Este comando acha a face na
altura pedida.

    python -m mesa relevo beira <id | x0 z0 largura profundidade> --lado sul [--y 196] [--passo 8]

`--lado` = para onde fica o vazio (sul: o vazio fica em z maior). Sem `--y`: a beira de cima (onde a queda em 4
blocos é a maior). Com `--y`: a face naquela altura (o primeiro bloco de rocha a y, vindo do vazio). Usa o chão do jogo (com
a água: o circo das quedas remodela a face). Imprime a linha
como `pontos:` (uma por trecho contínuo) e onde não há face naquela altura.
"""

from __future__ import annotations

import numpy as np

LADOS = ("sul", "norte", "leste", "oeste")


def _girar(a, lado):
    """Gira [z, x] para o vazio ficar em índice de linha maior (o "sul" de trabalho)."""
    return {"sul": a, "norte": a[::-1], "leste": a.T, "oeste": a.T[::-1]}[lado]


def beira(hi: np.ndarray, x0: int, z0: int, lado: str = "sul", y: int | None = None, passo: int = 8,
          min_queda: int = 12) -> list[list[tuple[int, int]]]:
    """hi = primeiro ar [z, x] do recorte que começa em (x0, z0). Devolve os trechos da linha em coordenadas locais."""
    g = _girar(hi, lado)
    n_lin, n_col = g.shape
    pts = []
    for c in range(0, n_col, 1):
        col = g[:, c]
        if y is None:
            q = col[:-4] - col[4:]
            k = int(np.argmax(q))
            r = k + 2 if q[k] >= min_queda else None
        else:
            r = None
            rocha = col - 1 >= y
            vazio_depois = False
            for k in range(n_lin - 1, -1, -1):          # do vazio para dentro
                if not rocha[k]:
                    vazio_depois = True
                elif vazio_depois:
                    r = k
                    break
        pts.append(r)
    # de volta às coordenadas, a cada `passo`, cortando onde a linha some ou salta
    def coord(c, r):
        if lado == "sul":
            return x0 + c, z0 + r
        if lado == "norte":
            return x0 + c, z0 + (n_lin - 1 - r)
        if lado == "leste":
            return x0 + r, z0 + c
        return x0 + (n_lin - 1 - r), z0 + c
    trechos, atual, ant = [], [], None
    for c in range(0, n_col, passo):
        r = pts[c]
        if r is None or (ant is not None and abs(r - ant) > 3 * passo):
            if len(atual) >= 2:
                trechos.append(atual)
            atual = []
            ant = None
            if r is None:
                continue
        atual.append(coord(c, r))
        ant = r
    if len(atual) >= 2:
        trechos.append(atual)
    return trechos


def comando(v, a) -> int:
    from mesa.terreno.montar import fino_e_agua
    from mesa.terreno.previa import caixa_de
    if len(a.caixa) == 1:
        x0, z0, w, d = caixa_de(v, a.caixa[0], 16)
    else:
        x0, z0, w, d = (int(float(q)) for q in a.caixa)
    # o chão do jogo: com a água (o circo das quedas e a várzea remodelam a face); sem ela a linha sai até 20 blocos fora
    h = fino_e_agua(v)[4]
    x0, z0 = max(x0, 0), max(z0, 0)
    hi = np.ceil(h[z0:z0 + d, x0:x0 + w] - 0.5).astype(np.int64)
    tr = beira(hi, x0, z0, a.lado, a.y, a.passo)
    alvo = f"a face em y {a.y}" if a.y is not None else "a beira de cima"
    if not tr:
        print(f"nenhuma linha: {alvo} não aparece vindo do {a.lado} nesse recorte")
        return 1
    print(f"{alvo}, vazio para o {a.lado}: {len(tr)} trecho(s)")
    for t in tr:
        print("  pontos: [" + ", ".join(f"[{x}, {z}]" for x, z in t) + "]")
    return 0
