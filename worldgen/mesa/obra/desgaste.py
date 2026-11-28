"""Desgaste: a passada que tira a cara de "acabou de ser construído". Tudo com semente fixa da obra.

Cada função mexe só no que já existe (troca material) ou põe coisa pequena por fora (hera, mato, sujeira).
"""

from __future__ import annotations

from .kit import DIRS, OPOSTO, Obra, S, papel

MUSGO = {"minecraft:cobblestone": "minecraft:mossy_cobblestone",
         "minecraft:stone_bricks": "minecraft:mossy_stone_bricks",
         "minecraft:cobblestone_stairs": "minecraft:mossy_cobblestone_stairs",
         "minecraft:stone_brick_stairs": "minecraft:mossy_stone_brick_stairs",
         "minecraft:cobblestone_slab": "minecraft:mossy_cobblestone_slab",
         "minecraft:stone_brick_slab": "minecraft:mossy_stone_brick_slab",
         "minecraft:cobblestone_wall": "minecraft:mossy_cobblestone_wall",
         "minecraft:stone_brick_wall": "minecraft:mossy_stone_brick_wall"}
RACHA = {"minecraft:stone_bricks": "minecraft:cracked_stone_bricks"}
FULIGEM = {"minecraft:stone_bricks": ["minecraft:cobbled_deepslate", "minecraft:deepslate_bricks",
                                      "minecraft:cracked_stone_bricks", "minecraft:tuff_bricks"],
           "minecraft:cobblestone": ["minecraft:cobbled_deepslate", "minecraft:blackstone", "minecraft:tuff"],
           "minecraft:andesite": ["minecraft:tuff", "minecraft:cobbled_deepslate"],
           "minecraft:stone_brick_slab": ["minecraft:deepslate_brick_slab", "minecraft:cobbled_deepslate_slab"],
           "minecraft:stone_brick_stairs": ["minecraft:deepslate_brick_stairs",
                                            "minecraft:cobbled_deepslate_stairs"]}


def _exposta(o: Obra, x, y, z) -> list[str]:
    """Os lados do bloco que dão para fora (nada encostado)."""
    return [d for d, (dx, dz) in DIRS.items() if not o.cheio(x + dx, y, z + dz)]


def musgo_na_base(o: Obra, ate_y=2, chance=0.35):
    """Pedra com musgo perto do chão, mais embaixo que em cima, só onde a parede dá para fora."""
    for (x, y, z), s in list(o.b.items()):
        if y > ate_y or s.name not in MUSGO or not _exposta(o, x, y, z):
            continue
        c = chance * (1 - (y + 1) / (ate_y + 3))
        if o.acaso("musgo", x, y, z) < c:
            o.b[(x, y, z)] = S(MUSGO[s.name], **dict(s.props))


def rachaduras(o: Obra, chance=0.12):
    for (x, y, z), s in list(o.b.items()):
        if s.name in RACHA and o.acaso("racha", x, y, z) < chance:
            o.b[(x, y, z)] = S(RACHA[s.name])


def fuligem(o: Obra, cx, cz, y0, y1, raio=2.5, chance=0.55):
    """Escurece a alvenaria perto da boca da forja e no alto da chaminé (onde a fumaça passa)."""
    for (x, y, z), s in list(o.b.items()):
        if not (y0 <= y <= y1) or s.name not in FULIGEM:
            continue
        d = ((x - cx) ** 2 + (z - cz) ** 2) ** 0.5
        if d > raio:
            continue
        if o.acaso("fuligem", x, y, z) < chance * (1 - d / (raio + 1)):
            op = FULIGEM[s.name]
            nome = op[int(o.acaso("fuligem_q", x, y, z) * len(op))]
            props = dict(s.props) if nome.endswith(("_stairs", "_slab")) else {}
            o.b[(x, y, z)] = S(nome, **props)


def telhas_remendadas(o: Obra, de: str, para: str, chance=0.07):
    """Função de troca para telhado_duas_aguas: algumas telhas de outro barro (remendo)."""
    def troca(x, y, z, s):
        if o.acaso("telha", x, z) < chance and s.name.startswith(f"minecraft:{de}_"):
            return S(s.name.replace(f"minecraft:{de}_", f"minecraft:{para}_"), **dict(s.props))
        return s
    return troca


def hera(o: Obra, lado: str, a0, a1, y0, y1, fixo, densidade=0.55, sobe=4):
    """Hera numa parede que olha para `lado`, em manchas que sobem do chão. fixo = a linha da parede (z para
    norte/sul, x para leste/oeste); a0..a1 = o trecho ao longo da parede."""
    dx, dz = DIRS[lado]
    for a in range(a0, a1 + 1):
        base = o.acaso("hera_mancha", lado, a)
        if base > densidade:
            continue
        alto = y0 + int(sobe * (1 - base / densidade)) + 1
        for y in range(y0, min(y1, alto) + 1):
            wx, wz = (a, fixo) if lado in ("north", "south") else (fixo, a)
            parede = o.get(wx, y, wz)
            fx, fz = wx + dx, wz + dz
            if parede is None or not o.cheio(wx, y, wz) or "glass" in parede.name or "door" in parede.name:
                continue
            if o.cheio(fx, y, fz):
                continue
            lados = {d: False for d in ("north", "south", "east", "west", "up")}
            lados[OPOSTO[lado]] = True
            o.por(fx, y, fz, papel("hera", **lados))


def mato_no_pe(o: Obra, pontos, chance=0.4):
    """Capim e samambaia encostados no pé das paredes (pontos: [(x, z)]), sobre a grama do chão."""
    for x, z in pontos:
        y = o.g(x, z) + 1
        if o.cheio(x, y, z) or not _grama(o, x, y - 1, z):
            continue
        r = o.acaso("mato", x, z)
        if r < chance * 0.6:
            o.por(x, y, z, S("short_grass"))
        elif r < chance * 0.85:
            o.por(x, y, z, S("fern"))
        elif r < chance:
            o.por(x, y, z, S("tall_grass", half="lower"))
            o.por(x, y + 1, z, S("tall_grass", half="upper"))


def _grama(o: Obra, x, y, z) -> bool:
    """O chão da coluna é grama? Sem terreno de teste nem bloco ali, vale a grama da bancada."""
    s = o.get(x, y, z) if (x, y, z) in o.b else o.terreno.get((x, y, z))
    if s is None:
        return not o.terreno
    return s.name == "minecraft:grass_block"


def chao_gasto(o: Obra, celulas, faixas, nome="chao", escala=3.0, y=None, borda=None):
    """O chão gasto pelo uso, em manchas contínuas (não confete). faixas: [(limite, State)] em ordem crescente;
    o ruído da célula escolhe a primeira faixa cujo limite passa dele. borda(x, z) -> [0, 1] dá a força do uso
    (1 no meio do caminho, 0 onde a grama volta); onde o ruído passa da força, a célula fica como está.
    Assenta no chão da obra (o.g), a menos que y seja dado."""
    for x, z in celulas:
        n = o.ruido(nome, x, z, escala)
        if borda is not None:
            forca = borda(x, z)
            if o.ruido(nome + "_borda", x, z, 2.0) > forca:
                continue
        for limite, s in faixas:
            if n < limite:
                o.por(x, o.g(x, z) if y is None else y, z, s)
                break
