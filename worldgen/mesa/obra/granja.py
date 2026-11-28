"""Peças da Granja das Ervas (lote u0012): coluna redonda de portão, muro de pedra quebrado, telhado vivo."""

from __future__ import annotations

from .kit import Obra, S
from .telhado import cheio

BR = dict(shape="straight", waterlogged=False)
SEM = dict(north=False, south=False, east=False, west=False, waterlogged=False)
MAIS = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]            # a seção redonda: um + (5 colunas)
CANTOS = [(1, 1, "south", "east"), (1, -1, "north", "east"), (-1, 1, "south", "west"), (-1, -1, "north", "west")]


def coluna(o: Obra, cx: int, cz: int, estilo: str, pedra) -> None:
    """Coluna REDONDA (seção em cruz, 5 colunas de bloco, com os cantos rebatidos em escada) centrada em (cx, cz),
    do chão para cima: soco chanfrado, fuste de pedras alternadas com uma faixa lavrada, capitel que se abre, tampo
    e remate. Começa no y=0 (o chão do vão). estilo: 'lanterna' (remate de pedra com lanterna) | 'mastro'."""
    fuste = [S("stone_bricks"), S("polished_andesite"), S("stone_bricks"), S("mossy_stone_bricks")]
    # soco: seção em cruz + escadas chanfrando os cantos
    for dx, dz in MAIS:
        for y in (0, 1):
            o.por(cx + dx, y, cz + dz, pedra(cx + dx, y, cz + dz))
    for dx, dz, fz, fx in CANTOS:
        o.por(cx + dx, 0, cz + dz, S("cobblestone_stairs", facing=fx if (dx + dz) % 2 else fz, half="bottom", **BR))
    # fuste
    for y in range(2, 6):
        for dx, dz in MAIS:
            if (dx, dz) == (0, 0):
                o.por(cx, y, cz, S("stone_bricks"))
                continue
            m = S("chiseled_stone_bricks") if y == 4 else fuste[(y + dx + dz) % 4]
            o.por(cx + dx, y, cz + dz, m)
    # capitel: a cruz se abre nos cantos em escadas de cabeça para baixo, depois o tampo
    for dx, dz in MAIS:
        o.por(cx + dx, 6, cz + dz, S("stone_bricks"))
    for dx, dz, fz, fx in CANTOS:
        o.por(cx + dx, 6, cz + dz, S("stone_brick_stairs", facing={"north": "south", "south": "north"}[fz]
                                     if (dx > 0) else {"east": "west", "west": "east"}[fx], half="top", **BR))
    for dx in (-2, 2):                                   # a ponta das mísulas nos 4 braços
        o.por(cx + dx, 6, cz, S("stone_brick_stairs", facing="east" if dx < 0 else "west", half="top", **BR))
        o.por(cx, 6, cz + dx, S("stone_brick_stairs", facing="south" if dx < 0 else "north", half="top", **BR))
    for dx, dz in MAIS:
        o.por(cx + dx, 7, cz + dz, S("stone_brick_slab", type="bottom", waterlogged=False))
    if estilo == "lanterna":
        o.por(cx, 7, cz, S("stone_bricks"))
        o.por(cx, 8, cz, S("stone_brick_wall", up=True, **SEM))
        o.por(cx, 9, cz, S("lantern", hanging=False, waterlogged=False))
    else:
        o.por(cx, 7, cz, S("stone_bricks"))
        for y in range(8, 13):
            o.por(cx, y, cz, S("spruce_fence", **SEM))
        o.por(cx + 1, 12, cz, S("spruce_fence", **SEM))
        o.por(cx + 1, 11, cz, S("lantern", hanging=True, waterlogged=False))


def muro_baixo(o: Obra, pontos, pedra, quebra=0.0) -> None:
    """Fiada de muro baixo de pedra sobre o chão, pelos pontos (x, z); a quebra sorteia vãos (pedra caída)."""
    for x, z in pontos:
        if o.acaso("muro", x, z) < quebra:
            continue
        o.por(x, o.g(x, z) + 1, z, S("cobblestone_wall", up=True, **SEM))


# ---------------------------------------------------------------------------------------- telhado vivo
def telha_viva(o: Obra, base: str, manchas, remendo: float = 0.08, escala: float = 3.2):
    """Troca para `Telhado.assentar`: o telhado não é de uma telha só. Manchas contínuas de outras famílias
    (`manchas` = [(familia, limite_baixo, limite_alto)] sobre o ruído) e remendos soltos."""
    outras = [m[0] for m in manchas]

    def trocar(x, y, z, s):
        nome = s.name.split(":")[1]
        if nome.startswith(base + "_"):
            sufixo = nome[len(base):]
            fam = base
            n = o.ruido("telha_viva", x, z, escala)
            for f, a, b in manchas:
                if a <= n < b:
                    fam = f
            if fam == base and o.acaso("remendo", x, y, z) < remendo:
                fam = outras[int(o.acaso("rem_fam", x, z) * len(outras)) % len(outras)]
            return S(fam + sufixo, **dict(s.props)) if fam != base else s
        if nome == cheio(base):
            n = o.ruido("telha_viva", x, z, escala)
            for f, a, b in manchas:
                if a <= n < b:
                    return S(cheio(f))
        return s
    return trocar


def folhagem_no_telhado(o: Obra, tel, chance: float = 0.12, musgo: float = 0.18):
    """Folhas e musgo que cresceram no telhado: moita no vale e na cumeeira, tapete de musgo nas lajes."""
    for (x, z), y in tel.peca.items():
        t = tel.T.get((x, z))
        if t is None:
            continue
        n = o.ruido("folhas", x, z, 2.6)
        base = o.get(x, y, z)
        if base is None:
            continue
        if n > 1 - chance and o.get(x, y + 1, z) is None:
            o.por(x, y + 1, z, S("oak_leaves", distance=1, persistent=True, waterlogged=False))
            if o.acaso("folha2", x, z) < 0.4 and o.get(x, y + 2, z) is None:
                o.por(x, y + 2, z, S("oak_leaves", distance=2, persistent=True, waterlogged=False))
        elif n < musgo and base.name.endswith("_slab") is False and o.get(x, y + 1, z) is None \
                and base.name.endswith("_stairs") is False:
            o.por(x, y + 1, z, S("moss_carpet"))


def pontas_de_caibro(o: Obra, x0, x1, z0, z1, y, passo: int = 2):
    """As pontas dos caibros que saem sob o beiral, em torno da caixa (x0..x1, z0..z1), na altura y."""
    for x in range(x0, x1 + 1, passo):
        for z in (z0 - 1, z1 + 1):
            if o.get(x, y, z) is None:
                o.por(x, y, z, S("stripped_dark_oak_log", axis="z"))
    for z in range(z0, z1 + 1, passo):
        for x in (x0 - 1, x1 + 1):
            if o.get(x, y, z) is None:
                o.por(x, y, z, S("stripped_dark_oak_log", axis="x"))
