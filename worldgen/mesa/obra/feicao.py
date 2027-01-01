"""Feição: o que tira uma parede, um piso e uma entrada do liso (docs/MESA_PERTO.md).

O corredor da Abadia da Gota era o pior lugar dela: 13 por 7 de arenito, sem uma linha. As três superfícies de um lugar por onde se anda pedem coisas
diferentes:

- **parede**: ritmo e fundura. Pilastra a cada 3 a 5 blocos, rodapé, friso, e entre as pilastras um nicho de um bloco com arco e uma coisa dentro;
- **piso**: desenho. Uma beira, um campo em placas e uma faixa que leva o olho até o fim do corredor;
- **teto**: ossatura. Viga ou nervura na linha das pilastras, com a mísula que a segura;
- **entrada**: tamanho. Numa fachada de mais de 16 blocos a porta de gente some: arquivolta em degraus, folhas altas abertas contra a ombreira.
"""

from __future__ import annotations

import math

from .kit import Obra, S
from .mobilia import Canto
from .telhado import cheio


def parede_de_nichos(c: Canto, larg: int, alto: int, pano, pilastra: str, fundo: str, friso: str | None = None, passo=4, dentro=None, rodape=None, arco_de=None):
    """Veste uma parede já posta: o canto fica na primeira célula LIVRE rente a ela (n=-1 é a parede). Pilastras encostadas, nichos cavados um bloco, com
    arco de escada no alto. A parede precisa ter dois blocos de grossura. pano, pilastra, fundo, friso, rodape: famílias. dentro(c, u, k): põe a coisa do
    nicho k, de centro u. Devolve os eixos das pilastras, para a viga ou a costela do teto cair em cima delas."""
    vaos = max(1, round((larg - 1) / passo))
    eixos = [round(k * (larg - 1) / vaos) for k in range(vaos + 1)]
    cima = alto - 2
    for u in range(larg):
        c.bloco(u, 0, -1, cheio(rodape or pilastra), so_vazio=False)
        c.bloco(u, alto - 1, -1, cheio(friso or pilastra), so_vazio=False)
    for u in eixos:
        for v in range(alto):
            c.bloco(u, v, -1, cheio(pilastra), so_vazio=False)
        c.bloco(u, 0, 0, f"{rodape or pilastra}_stairs", "tras", half="bottom", shape="straight", waterlogged=False)
        c.bloco(u, alto - 1, 0, f"{friso or pilastra}_stairs", "tras", half="top", shape="straight", waterlogged=False)
    for k, (a, b) in enumerate(zip(eixos, eixos[1:])):
        for u in range(a + 1, b):
            for v in range(1, cima + 1):
                na_quina = v == cima and (u == a + 1 or u == b - 1) and b - a > 2
                c.bloco(u, v, -2, cheio(fundo), so_vazio=False)
                if na_quina:                                                     # o arco: a escada de cabeça para baixo na quina do nicho
                    c.bloco(u, v, -1, f"{arco_de or pano}_stairs", "esq" if u == a + 1 else "dir", so_vazio=False, half="top", shape="straight", waterlogged=False)
                elif v >= 2 or cima <= 2:
                    c.o.tirar(*c.em(u, v, -1))
                else:
                    c.bloco(u, v, -1, cheio(pano), so_vazio=False)
        if dentro:
            dentro(c, (a + b) // 2, k)
    return eixos


def piso_em_faixas(o: Obra, celulas, y: int, campo, beira: str, faixa=None, e_faixa=None):
    """O piso com beira, campo e a faixa do meio. celulas: {(x, z)}; campo e faixa: f(x, z) -> família (`porte.manchas`)."""
    cel = set(celulas)
    for x, z in cel:
        na_beira = any((x + i, z + j) not in cel for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        o.por(x, y, z, S(cheio(beira if na_beira else faixa(x, z) if faixa and e_faixa and e_faixa(x, z) else campo(x, z))))


def vigas(o: Obra, c: Canto, larg: int, vao: int, y_teto: int, viga, misula: str, em):
    """As vigas do teto atravessam o cômodo na linha das pilastras, com a mísula nas duas pontas. vao: quantas células livres até a parede da frente."""
    v = y_teto - 1 - c.y
    for u in em:
        for n in range(vao):
            c.por(u, v, n, viga, so_vazio=False)
        c.bloco(u, v - 1, 0, f"{misula}_stairs", "tras", half="top", shape="straight", waterlogged=False)
        c.bloco(u, v - 1, vao - 1, f"{misula}_stairs", "frente", half="top", shape="straight", waterlogged=False)


def portao(c: Canto, meia: int, alto: int, fundo: int, moldura: str, linha: str, madeira="dark_oak", degraus=2, aberto=True):
    """O portão de uma fachada alta. O canto fica na célula livre da frente, no eixo do vão, olhando para fora. Abre um arco de ogiva de meia largura
    `meia` e altura `alto`, `fundo` blocos para dentro, com `degraus` arquivoltas que recuam; as duas folhas ficam abertas contra a ombreira, com ferragem.
    Devolve f(u, v) < 0 dentro do vão."""
    from .porte import arco
    nasce = alto - meia - 1
    vao = arco(nasce, meia + 1.0, meia + 0.5, 0.3)
    for k in range(degraus + 1):                                                  # cada arquivolta entra um bloco e fecha um bloco
        folga = degraus - k
        for u in range(-meia - degraus - 2, meia + degraus + 3):
            for v in range(0, alto + degraus + 4):
                d = vao(u, v)
                if d < folga:
                    c.o.tirar(*c.em(u, v, -1 - k))
                elif d < folga + 1.0 and (k or d < folga + 1.0):
                    c.bloco(u, v, -1 - k, cheio(linha if k % 2 else moldura), so_vazio=False)
    for n in range(degraus + 1, fundo):
        for u in range(-meia - 1, meia + 2):
            for v in range(0, alto + 2):
                if vao(u, v) < 0:
                    c.o.tirar(*c.em(u, v, -1 - n))
    if aberto:                                                                    # as folhas: tábua grossa rente à ombreira, com duas cintas de ferro
        for lado, s in (("esq", -1), ("dir", 1)):
            for n in range(degraus + 1, degraus + 1 + meia + 1):
                if n >= fundo:
                    break
                for v in range(0, alto + 1):
                    if vao(s * meia, v) >= 0:
                        break
                    cinta = v in (1, max(3, nasce - 1))
                    c.por(s * meia, v, -1 - n, S(f"{madeira}_trapdoor" if not cinta else "iron_trapdoor", facing=c.lado["dir" if s < 0 else "esq"], half="bottom", open=True,
                                                 powered=False, waterlogged=False), so_vazio=False)
    return vao


def nervuras(c: Canto, larg: int, vao: int, flecha: int, nasce: int, familia: str, em):
    """Arcos que atravessam um corredor de parede a parede, por baixo do teto: a costela de uma abóbada. nasce: a altura onde o arco sai da parede."""
    meio, meia = (vao - 1) / 2, vao / 2
    for u in em:
        for n in range(vao):
            d = abs(n - meio) / meia
            h = nasce + flecha * math.sqrt(max(0.0, 1 - d * d))
            v = round(h)
            c.bloco(u, v, n, cheio(familia))
            lado = "frente" if n > meio else "tras"
            prox = nasce + flecha * math.sqrt(max(0.0, 1 - (abs(n + (1 if n > meio else -1) - meio) / meia) ** 2)) if 0 < n < vao - 1 else nasce - 1
            for vv in range(max(nasce - 1, round(prox)), v):
                c.bloco(u, vv, n, cheio(familia))
            if d < 0.95 and v - 1 >= nasce - 1:
                c.bloco(u, max(nasce - 1, min(v, round(prox))) - 1, n, f"{familia}_stairs", lado, half="top", shape="straight", waterlogged=False)


__all__ = ["parede_de_nichos", "piso_em_faixas", "vigas", "portao", "nervuras"]
