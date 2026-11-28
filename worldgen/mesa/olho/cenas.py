"""Cenas de conferência de blocos: o bloco montado como vai ser usado, para julgar antes de instalar.

    python -m mesa olho cena:telhado --blocos kingdom_roof_tile,kingdom_thatch --ensaio
    python -m mesa olho cena:rua --blocos kingdom_cobble_street,kingdom_dirt_path --ensaio
    python -m mesa olho cena:campo --blocos tall_meadow_grass,poppy,cornflower --ensaio

`--ensaio` lê também `art/forge/out/ensaio` (o `install --ensaio` da forja), então o bloco aparece antes de
entrar no mod. Sem `--blocos`, cada cena usa blocos vanilla parecidos (para conferir a própria cena).

- telhado: para cada material, uma casa de 4 águas, uma de 2 águas e uma em L (com cantos de dentro); o
  material precisa de família com escada (e, para a cumeeira, `roof`). O telhado é montado como o jogo monta:
  a forma da escada (reta, canto de fora, canto de dentro) sai da mesma regra do StairBlock.
- rua: calçamento em S, em T e num cruzamento, com borda de terra batida, sobre grama.
- campo: 16 x 16 de grama com as plantas misturadas por sorteio fixo.

A folha da cena: isométrica de dois lados, de cima (como o mapa) e em perspectiva a 6 blocos.
"""

from __future__ import annotations

import random
from collections import deque

from osw.build.template import State

from . import folha as F
from .geometria import Montador
from .raster import Persp, desenhar

PAREDE = "oldstories:town_plaster"
CHAO = State("minecraft:grass_block", (("snowy", "false"),))
DIRS4 = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPOSTO = {"north": "south", "south": "north", "west": "east", "east": "west"}
ANTI_HORARIO = {"north": "west", "west": "south", "south": "east", "east": "north"}


def _st(nome, **props):
    if ":" not in nome:
        nome = "oldstories:" + nome
    return State.of(nome, **props)


# ------------------------------------------------------------------ telhado
def _niveis(celulas: set, so_z=False) -> dict:
    """Altura de cada célula do telhado: a distância até fora (8 vizinhos = 4 águas; só em z = 2 águas)."""
    viz = [(0, -1), (0, 1)] if so_z else [(dx, dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dz]
    nivel = {}
    fila = deque()
    for (x, z) in celulas:
        if any((x + dx, z + dz) not in celulas for dx, dz in viz):
            nivel[(x, z)] = 0
            fila.append((x, z))
    while fila:
        x, z = fila.popleft()
        for dx, dz in viz:
            c = (x + dx, z + dz)
            if c in celulas and c not in nivel:
                nivel[c] = nivel[(x, z)] + 1
                fila.append(c)
    return nivel


def _forma(pos, facing, escadas, nivel) -> str:
    """StairBlock.getStairsShape, com as escadas já postas (todas half=bottom). Só conta vizinha na mesma
    altura, como no jogo."""
    x, z = pos
    escadas = {c: f for c, f in escadas.items() if nivel[c] == nivel[pos]}
    dx, dz = DIRS4[facing]
    frente = escadas.get((x + dx, z + dz))
    if frente and frente not in (facing, OPOSTO[facing]):
        lado = OPOSTO[frente]
        vx, vz = DIRS4[lado]
        if escadas.get((x + vx, z + vz)) != facing:
            return "outer_left" if frente == ANTI_HORARIO[facing] else "outer_right"
    tras = escadas.get((x - dx, z - dz))
    if tras and tras not in (facing, OPOSTO[facing]):
        vx, vz = DIRS4[tras]
        if escadas.get((x + vx, z + vz)) != facing:
            return "inner_left" if tras == ANTI_HORARIO[facing] else "inner_right"
    return "straight"


def telhado(celulas: set, y0: int, material: str, duas_aguas=False, cumeeira=True) -> dict:
    """Blocos do telhado sobre as células (x, z), começando em y0. A escada sobe para o vizinho mais alto; a
    linha do alto é a cumeeira (ou a laje, sem `roof`)."""
    nivel = _niveis(celulas, so_z=duas_aguas)
    escadas, b = {}, {}
    topo = max(nivel.values())
    for (x, z), k in nivel.items():
        altos = [d for d, (dx, dz) in DIRS4.items() if nivel.get((x + dx, z + dz), -1) > k]
        if not altos:
            diag = [(dx, dz) for dx in (-1, 1) for dz in (-1, 1) if nivel.get((x + dx, z + dz), -1) > k]
            if diag and k < topo:
                dx, dz = diag[0]
                altos = ["east" if dx > 0 else "west"]
        if altos:
            escadas[(x, z)] = altos[0]
    for (x, z), facing in escadas.items():
        b[(x, y0 + nivel[(x, z)], z)] = _st(f"{material}_stairs", facing=facing, half="bottom",
                                            shape=_forma((x, z), facing, escadas, nivel),
                                            waterlogged="false")
    linha = [(x, z) for (x, z) in nivel if (x, z) not in escadas]
    for (x, z) in linha:                    # a linha do alto: meia altura acima da borda alta das escadas
        y = y0 + nivel[(x, z)]
        if cumeeira:
            eixo = "x" if ((x - 1, z) in linha or (x + 1, z) in linha) else "z"
            b[(x, y, z)] = _st(f"{material}_ridge", axis=eixo, part="middle")
        else:
            b[(x, y, z)] = _st(f"{material}_slab", type="bottom", waterlogged="false")
    return b


def _casa(b, x0, z0, celulas_parede: set, material, duas_aguas=False, cumeeira=True, altura=3):
    """Paredes de reboco nas células e o telhado com 1 bloco de beiral."""
    for (x, z) in celulas_parede:
        b[(x0 + x, 0, z0 + z)] = CHAO
        borda = any((x + dx, z + dz) not in celulas_parede for dx, dz in DIRS4.values())
        for y in range(1, altura + 1):
            if borda:
                b[(x0 + x, y, z0 + z)] = State(PAREDE)
    beiral = {(x + dx, z + dz) for (x, z) in celulas_parede for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
    if duas_aguas:                                   # sem beiral nas pontas da cumeeira
        xs = [x for x, _ in celulas_parede]
        beiral = {(x, z) for (x, z) in beiral if min(xs) <= x <= max(xs)}
    t = telhado(beiral, altura + 1, material, duas_aguas, cumeeira)
    for (x, y, z), s in t.items():
        b[(x0 + x, y, z0 + z)] = s
    if duas_aguas:                                   # empena: fecha o triângulo das pontas
        niv = _niveis(beiral, so_z=True)
        for (x, z) in celulas_parede:
            if x in (min(xs), max(xs)):
                for y in range(altura + 1, altura + 1 + niv[(x, z)]):
                    b[(x0 + x, y, z0 + z)] = State(PAREDE)


def cena_telhado(materiais, cumeeira=True) -> dict:
    b = {}
    retangulo = {(x, z) for x in range(7) for z in range(9)}
    ele = retangulo | {(x, z) for x in range(7, 14) for z in range(4, 9)}
    for i, mat in enumerate(materiais):
        z0 = i * 16
        _casa(b, 0, z0, retangulo, mat, cumeeira=cumeeira)
        _casa(b, 12, z0, retangulo, mat, duas_aguas=True, cumeeira=cumeeira)
        _casa(b, 24, z0, ele, mat, cumeeira=cumeeira)
    return b


# ------------------------------------------------------------------ rua e campo
def cena_rua(rua="minecraft:cobblestone", borda="minecraft:dirt_path") -> dict:
    rua, borda = (n if ":" in n else "oldstories:" + n for n in (rua, borda))
    leito = set()
    for x in range(0, 30):                                       # S
        zc = 6 + round(4 * __import__("math").sin(x / 5))
        for dz in (-1, 0, 1):
            leito.add((x, zc + dz))
    for x in range(36, 54):                                      # T
        for dz in (-1, 0, 1):
            leito.add((x, 4 + dz))
    for z in range(4, 18):
        for dx in (-1, 0, 1):
            leito.add((45 + dx, z))
    for x in range(58, 76):                                      # cruzamento
        for dz in (-1, 0, 1):
            leito.add((x, 9 + dz))
    for z in range(0, 18):
        for dx in (-1, 0, 1):
            leito.add((67 + dx, z))
    b = {}
    for x in range(-2, 78):
        for z in range(-3, 21):
            b[(x, 0, z)] = CHAO
    for (x, z) in leito:
        b[(x, 0, z)] = State(rua)
        for dx, dz in DIRS4.values():
            c = (x + dx, z + dz)
            if c not in leito and (c[0], 0, c[1]) in b:
                b[(c[0], 0, c[1])] = State(borda)
    return b


def cena_campo(plantas=("minecraft:short_grass", "minecraft:poppy", "minecraft:dandelion",
                        "minecraft:cornflower"), lado=16, densidade=0.7, semente=7) -> dict:
    plantas = [n if ":" in n else "oldstories:" + n for n in plantas]
    rnd = random.Random(semente)
    b = {}
    for x in range(lado):
        for z in range(lado):
            b[(x, 0, z)] = CHAO
            if rnd.random() < densidade:
                p = plantas[0] if rnd.random() < 0.6 else rnd.choice(plantas)   # a primeira é a base do campo
                b[(x, 1, z)] = State(p)
    return b


CENAS = {"telhado": cena_telhado, "rua": cena_rua, "campo": cena_campo}
PADRAO = {"telhado": ["minecraft:stone_brick"], "rua": [], "campo": []}


def montar(nome: str, blocos_pedidos: list[str]) -> dict:
    if nome not in CENAS:
        raise SystemExit(f"cena desconhecida: {nome} (use {', '.join(CENAS)})")
    if nome == "telhado":
        mats = blocos_pedidos or PADRAO["telhado"]
        mats = [m if ":" in m else "oldstories:" + m for m in mats]
        return cena_telhado(mats, cumeeira=not all(m.startswith("minecraft:") for m in mats))
    if nome == "rua":
        return cena_rua(*blocos_pedidos[:2]) if blocos_pedidos else cena_rua()
    return cena_campo(blocos_pedidos) if blocos_pedidos else cena_campo()


def folha_cena(blocos: dict, rec, titulo: str):
    """Isométrica dos dois lados, de cima (pitch 60, como o mapa visto do alto) e perspectiva a 6 blocos."""
    malha = Montador(rec).montar(blocos, com_luz=True)
    (x0, y0, z0), (x1, y1, z1) = F.caixa(blocos)
    vistas = [F.rotulo(F.iso(malha, 45, 30, tamanho=(640, 460)), "isométrica", "sudeste"),
              F.rotulo(F.iso(malha, 225, 30, tamanho=(640, 460)), "isométrica", "noroeste"),
              F.rotulo(F.iso(malha, 45, 60, tamanho=(640, 460)), "de cima", "60°")]
    cx = x0 + min(x1 - x0 + 1, 12) / 2                    # o primeiro objeto da cena, no canto oeste
    olho = (cx, y0 + 1 + 1.62 + 2, z1 + 1 + 6)
    alvo = (cx, y0 + 1 + (y1 - y0) / 3, z1 - 4)
    vistas.append(F.rotulo(desenhar(malha, Persp(olho, alvo, tamanho=(640, 460))),
                           "perspectiva", "6 blocos ao sul, olho 2 blocos acima do normal"))
    img = F.empilha([F.lado_a_lado(vistas[:2]), F.lado_a_lado(vistas[2:])])
    falt = {**{k: f"{v}x" for k, v in malha.faltando.items()}}
    cab = titulo + (f"   |   não desenhados: {falt}" if falt else "")
    return F.rotulo(img, cab), {"faltando": malha.faltando, "aproximados": malha.aproximados}
