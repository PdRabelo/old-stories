"""O inspetor de uma obra: lê a grade como o jogador anda e como o jogo assenta, e lista o que não faz sentido de
perto (MESA_INSPETOR.md, 3.2). Saída em texto, para a obra só ir ao usuário com o inspetor limpo ou com cada
aviso aceito por escrito (`o.aceitar(chave, motivo)`).

As formas vêm dos modelos do jogo (o mesmo jar que o olho lê), em pixels (1/16 de bloco):

- **colisão** em meias fatias de altura (8 px): uma fatia da célula está ocupada quando uma caixa do modelo
  atravessa o quadrado central de 0,6 bloco (o corpo do jogador) e enche mais de 2 px daquela fatia. Cerca e
  muro sobem meio bloco a mais; porta e portão abrem (passa); escada de mão, cipó e água se escalam;
- **contato** entre vizinhos: as faces que cada modelo toca de verdade. Uma viga de seção menor que o bloco não
  encosta na pedra de cima, e isso aparece;
- **luz** do jeito do motor: bloco cheio opaco barra; lanterna, fogo e janela (céu) espalham perdendo 1 por passo.

As verificações:

- **caminho**: de fora (a borda da área, no chão) anda com 2 blocos livres de altura, sobe meio bloco por passo,
  degrau de escada na direção dela e escada de mão; desce até 3 blocos. Conta só o que dá para ir e voltar.
  Lista os lugares de dentro, os móveis (cama, baú, balcão...) e os andares que não se alcançam;
- **soltos**: o que o jogo derruba (lanterna, tocha, escada de mão, porta, planta sem o apoio que exige), grupos
  de blocos sem contato com o chão, peças de estrutura com fresta para o vizinho e peças que se atravessam;
- **invasão**: bloco sem dono dentro de um cômodo declarado (`o.comodo`);
- **escuro**: piso de dentro alcançável com luz abaixo de 7 (de dia: céu pela janela, lanterna, fogo);
- **portas**: sem chão andável de um lado, abrindo sobre vão ou escada, passagem tapada, persiana na frente;
- **cabeça**: piso com menos de 2 blocos livres dentro de cômodo; degrau de escada que bate a cabeça.
"""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from osw.build.template import State

from . import agua
from .kit import AR, DIRS, OPOSTO, Obra, S

# ====================================================================== nomes

PLACAS = {f"oldstories:{oficio}_sign" for oficio in (                       # as placas de ofício da forja: parede, teto ou pé
    "adventurers_guild", "apothecary", "banker", "carpenter", "cartographer", "inn", "merchant", "runesmith", "smith", "tanner", "tavern")}
PLANTAS = {
    "short_grass", "grass", "tall_grass", "fern", "large_fern", "dandelion", "poppy", "blue_orchid", "allium",
    "azure_bluet", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip", "oxeye_daisy", "cornflower",
    "lily_of_the_valley", "wither_rose", "sunflower", "lilac", "rose_bush", "peony", "dead_bush", "torchflower",
    "pitcher_plant", "brown_mushroom", "red_mushroom", "sweet_berry_bush", "bush", "firefly_bush",
    "short_dry_grass", "tall_dry_grass", "wildflowers", "pink_petals", "leaf_litter", "oak_sapling",
    "spruce_sapling", "birch_sapling", "jungle_sapling", "acacia_sapling", "dark_oak_sapling", "cherry_sapling",
    "mangrove_propagule", "kelp", "kelp_plant", "seagrass", "tall_seagrass", "sea_pickle",
}
LAVOURA = {"wheat", "carrots", "potatoes", "beetroots", "torchflower_crop", "pitcher_crop", "melon_stem",
           "pumpkin_stem"}
SEM_COLISAO = PLANTAS | LAVOURA | {
    "air", "cave_air", "void_air", "light", "structure_void", "barrier_", "fire", "soul_fire", "cobweb",
    "sugar_cane", "glow_lichen", "sculk_vein", "hanging_roots", "spore_blossom", "seagrass", "tall_seagrass",
    "kelp", "kelp_plant", "string", "tripwire", "redstone_wire", "lever", "nether_portal", "cave_vines",
    "cave_vines_plant", "weeping_vines", "weeping_vines_plant", "twisting_vines", "twisting_vines_plant",
    "oldstories:ivy", "oldstories:field_herb",
    "oldstories:hanging_pitcher", "oldstories:ground_pitcher", "oldstories:river_keepsake", "oldstories:willow_rope",
    "oldstories:willow_rope_line", "oldstories:willow_rope_line_red", "oldstories:hanging_fish", "oldstories:hanging_herbs", "oldstories:rope_coil",
    "oldstories:willow_curtain", "oldstories:blooming_lily", "oldstories:river_reed",
    "oldstories:hanging_root", "oldstories:hanging_moss", "oldstories:shelf_fungus", "oldstories:giant_fiddlehead",
    "oldstories:healer_herb", "oldstories:river_laundry", "oldstories:marsh_tussock", "oldstories:glowing_waterweed",
    "oldstories:floating_petals", "oldstories:river_pebbles", "oldstories:driftwood", "oldstories:sail_drape",
    "oldstories:patched_bedroll", "oldstories:fishing_net", "oldstories:net_heap",
}
# planta que se abre para fora do bloco: na moita uma folha entra na outra, e é assim que se quer
FOLHAGEM = {"oldstories:marsh_tussock", "oldstories:glowing_waterweed", "oldstories:floating_petals", "oldstories:river_reed",
            "oldstories:river_pebbles", "oldstories:driftwood"}
SEM_COLISAO_PARTES = ("_sign", "_banner", "torch", "_button", "pressure_plate", "rail", "_carpet")
ESCALAVEL = {"ladder", "vine", "scaffolding", "water", "bubble_column", "cave_vines", "cave_vines_plant",
             "weeping_vines", "weeping_vines_plant", "twisting_vines", "twisting_vines_plant"}
PERIGO = {"lava", "fire", "soul_fire", "campfire", "soul_campfire", "magma_block", "cactus", "sweet_berry_bush",
          "powder_snow"}
# o que não serve de piso para o caminho (móvel, folhagem, peça fina): andar por cima não conta como chegar
NAO_PISO_PARTES = ("_bed", "chest", "barrel", "_fence", "_wall", "_pane", "leaves", "lantern", "cauldron",
                   "anvil", "campfire", "potted_", "bookshelf", "candle", "_head", "_skull", "_slab_vertical")
NAO_PISO = {
    "crafting_table", "composter", "grindstone", "lectern", "brewing_stand", "iron_bars", "chain", "flower_pot",
    "hay_block", "bell", "decorated_pot", "stonecutter", "loom", "cartography_table", "fletching_table",
    "smithing_table", "enchanting_table", "end_rod", "lightning_rod", "scaffolding",
    "oldstories:tavern_table", "oldstories:tavern_bench", "oldstories:bar_counter", "oldstories:bar_stool",
    "oldstories:bottle_shelf", "oldstories:ale_keg", "oldstories:notice_board", "oldstories:weapon_rack",
    "oldstories:tool_rack", "oldstories:coal_heap", "oldstories:iron_ingot_pile", "oldstories:quench_barrel",
    "oldstories:forge_hearth", "oldstories:forge_bellows", "oldstories:mold_table", "oldstories:kingdom_anvil",
    "oldstories:grindstone_wheel", "oldstories:wall_lantern", "oldstories:barrel",
    "oldstories:wooden_railing", "oldstories:dark_log_beam", "oldstories:dark_log_pillar",
    "oldstories:rounded_log_beam", "oldstories:rounded_log_pillar",
} | PLACAS
# peças de estrutura fina: a fresta delas para a alvenaria aparece de perto
ESTRUTURA_FINA = ("beam", "pillar", "column", "railing")
TERRA = {"grass_block", "dirt", "coarse_dirt", "podzol", "rooted_dirt", "mud", "moss_block", "farmland",
         "mycelium", "muddy_mangrove_roots", "dirt_path", "sand", "red_sand", "gravel", "oldstories:white_sand"}
TRANSPARENTE = ("glass", "leaves", "ice", "slime_block", "honey_block", "spawner", "barrier", "_pane", "iron_bars")

ALVOS = {  # o que precisa ser alcançado: nome curto (ou parte) -> como chamar no relatório
    "_bed": "cama", "chest": "baú", "barrel": "barril", "bar_counter": "balcão", "tavern_table": "mesa",
    "ale_keg": "barril de cerveja", "crafting_table": "bancada", "anvil": "bigorna", "forge_hearth": "braseiro",
    "quench_barrel": "têmpera", "grindstone": "rebolo", "furnace": "forno", "smoker": "forno",
    "bottle_shelf": "prateleira", "chiseled_bookshelf": "prateleira", "notice_board": "quadro",
    "mold_table": "mesa de molde", "lectern": "atril", "water_cauldron": "caldeirão",
}


def curto(s: State) -> str:
    """O nome sem 'minecraft:'; blocos da forja ficam com 'oldstories:'."""
    return s.name[10:] if s.name.startswith("minecraft:") else s.name


def _tem(c: str, partes) -> bool:
    return any(p in c for p in partes)


@lru_cache(None)
def _da_forja(marca: str) -> frozenset:
    from ..olho.recursos import MOD_BLOCKS
    try:
        mod = json.loads(MOD_BLOCKS.read_text(encoding="utf-8"))["blocks"]
    except (OSError, KeyError, ValueError):
        mod = []
    return frozenset(f"oldstories:{b['id']}" for b in mod if b.get(marca))


@lru_cache(None)
def _sem_corpo() -> frozenset:
    """As peças da forja registradas sem colisão."""
    from ..olho.recursos import MOD_BLOCKS
    try:
        mod = json.loads(MOD_BLOCKS.read_text(encoding="utf-8"))["blocks"]
    except (OSError, KeyError, ValueError):
        mod = []
    return frozenset(f"oldstories:{b['id']}" for b in mod if b.get("collision") is False)


def flutuantes() -> frozenset:
    """O que assenta na água: a vitória-régia do jogo e o que a forja registrou com `on_water` (canoa, flor d'água)."""
    return _da_forja("on_water") | {"lily_pad"}


def encadeados() -> frozenset:
    """A peça que continua no bloco vizinho por desenho: o casco da canoa (boiando ou virada na margem), a corda com barriga (`sag`), as nove partes do lótus."""
    return _da_forja("on_water") | _da_forja("sag") | {"oldstories:upturned_canoe", "oldstories:giant_lotus"}


@lru_cache(None)
def sem_colisao(c: str) -> bool:
    return c in SEM_COLISAO or _tem(c, SEM_COLISAO_PARTES)


@lru_cache(None)
def passavel(c: str) -> bool:
    """Abre ou não tem corpo: o jogador passa."""
    return sem_colisao(c) or c.endswith("_door") or c.endswith("_fence_gate") or c in ESCALAVEL


def nao_piso(c: str, s: State | None = None) -> bool:
    if s is not None and c.endswith("_stairs") and s.get("half") == "top":
        return True                                    # escada de cabeça para baixo: balcão, cornija, mísula
    return _nao_piso(c)


@lru_cache(None)
def _nao_piso(c: str) -> bool:
    return c in NAO_PISO or c in PERIGO or _tem(c, NAO_PISO_PARTES)


def nome_alvo(c: str) -> str | None:
    for k, v in ALVOS.items():
        if k in c:
            return v
    return None


def eh_parede_de(c: str) -> bool:
    """Cerca e muro: a colisão sobe 1,5 bloco."""
    return (c.endswith("_fence") or c.endswith("_wall")) and "wall_" not in c


# ====================================================================== formas

def _cantos8(f, t):
    return np.array([[x, y, z] for x in (f[0], t[0]) for y in (f[1], t[1]) for z in (f[2], t[2])], float)


def _gira_y(caixa, facing):
    """Caixa desenhada para 'north' girada para o facing (em torno do centro)."""
    x0, y0, z0, x1, y1, z1 = caixa
    if facing == "south":
        return (16 - x1, y0, 16 - z1, 16 - x0, y1, 16 - z0)
    if facing == "east":
        return (16 - z1, y0, x0, 16 - z0, y1, x1)
    if facing == "west":
        return (z0, y0, 16 - x1, z1, y1, 16 - x0)
    return caixa


def _caixas_entidade(c: str, s: State):
    """Blocos que o jogo desenha em código (sem elementos no modelo): caixas aproximadas."""
    f = s.get("facing", "north")
    if c.endswith("_bed"):
        return [(0, 0, 0, 16, 9, 16)]
    if c in ("chest", "trapped_chest", "ender_chest"):
        return [(1, 0, 1, 15, 14, 15)]
    if c.endswith("_wall_hanging_sign"):
        return [(0, 14, 6, 16, 16, 10), (1, 0, 7, 15, 14, 9)] if f in ("north", "south") else \
            [(6, 14, 0, 10, 16, 16), (7, 0, 1, 9, 14, 15)]
    if c.endswith("_hanging_sign"):
        return [(1, 0, 7, 15, 16, 9)]
    if c.endswith("_wall_sign") or c.endswith("_wall_banner"):
        # o facing é para onde a face olha: a placa encosta no bloco do lado oposto
        return [_gira_y((0, 4.5 if "sign" in c else 0, 14, 16, 12.5 if "sign" in c else 16, 16), f)]
    if c.endswith("_sign") or c.endswith("_banner"):
        return [(7, 0, 7, 9, 16, 9), (0, 8, 7.5, 16, 16, 8.5)]
    if c.endswith("_head") or c.endswith("_skull"):
        return [(4, 0, 4, 12, 8, 12)]
    if c == "decorated_pot":
        return [(1, 0, 1, 15, 16, 15)]
    if c == "conduit":
        return [(5, 5, 5, 11, 11, 11)]
    if c == "bell":
        return [(4, 4, 4, 12, 16, 12)]
    return None


def _caixas_nome(c: str, s: State):
    """Sem o jar: as formas mais comuns pelo nome e pelas propriedades."""
    if sem_colisao(c) and "carpet" not in c:
        return []
    if c.endswith("_slab"):
        t = s.get("type", "bottom")
        return [(0, 0, 0, 16, 8, 16)] if t == "bottom" else [(0, 8, 0, 16, 16, 16)] if t == "top" else \
            [(0, 0, 0, 16, 16, 16)]
    if c.endswith("_stairs"):
        topo = s.get("half") == "top"
        base = (0, 8, 0, 16, 16, 16) if topo else (0, 0, 0, 16, 8, 16)
        meia = _gira_y((0, 0 if topo else 8, 0, 16, 8 if topo else 16, 8), s.get("facing", "north"))
        return [base, meia]
    if c.endswith("_carpet"):
        return [(0, 0, 0, 16, 1, 16)]
    if c.endswith("_trapdoor"):
        if s.get("open") == "true":
            return [_gira_y((0, 0, 13, 16, 16, 16), s.get("facing", "north"))]
        return [(0, 13, 0, 16, 16, 16)] if s.get("half") == "top" else [(0, 0, 0, 16, 3, 16)]
    if c.endswith("_door"):
        return [_gira_y((0, 0, 13, 16, 16, 16), s.get("facing", "north"))]
    if c == "ladder":
        return [_gira_y((0, 0, 13, 16, 16, 16), s.get("facing", "north"))]
    if c in ("lantern", "soul_lantern"):
        return [(5, 1, 5, 11, 10, 11), (6.5, 10, 6.5, 9.5, 16, 9.5)] if s.get("hanging") == "true" else \
            [(5, 0, 5, 11, 9, 11)]
    if c == "chain":
        a = s.get("axis", "y")
        return [(6.5, 0, 6.5, 9.5, 16, 9.5)] if a == "y" else [(0, 6.5, 6.5, 16, 9.5, 9.5)] if a == "x" else \
            [(6.5, 6.5, 0, 9.5, 9.5, 16)]
    if c.endswith("_pane") or c == "iron_bars" or eh_parede_de(c):
        meio = (4, 12) if c.endswith("_wall") else (6, 10) if c.endswith("_fence") else (7, 9)
        cx = [(meio[0], 0, meio[0], meio[1], 16, meio[1])]
        braco = {"north": (7, 0, 0, 9, 16, 8), "south": (7, 0, 8, 9, 16, 16), "west": (0, 0, 7, 8, 16, 9),
                 "east": (8, 0, 7, 16, 16, 9)}
        for d, bx in braco.items():
            if s.get(d) in ("true", "low", "tall"):
                cx.append(bx)
        return cx
    if c in ("flower_pot",) or c.startswith("potted_"):
        return [(5, 0, 5, 11, 6, 11)]
    if c in ("campfire", "soul_campfire"):
        return [(0, 0, 0, 16, 7, 16)]
    e = _caixas_entidade(c, s)
    return e if e is not None else [(0, 0, 0, 16, 16, 16)]


class Formas:
    """As caixas de cada estado, em px, já giradas pelo blockstate. Com o jar (Recursos) vêm dos modelos;
    sem ele, do nome. `desconhecidas` guarda o que caiu no bloco cheio por falta de forma."""

    def __init__(self, rec=None):
        self.rec = rec
        self._cx: dict = {}
        self._info: dict = {}
        self._cara: dict = {}
        self.desconhecidas: set[str] = set()
        if rec is not None:
            self.luz_mod = dict(rec.luz_mod)
        else:
            from ..olho.recursos import MOD_BLOCKS, _luz_mod
            self.luz_mod = _luz_mod(MOD_BLOCKS)
        from ..olho.recursos import MOD_BLOCKS
        d = json.loads(MOD_BLOCKS.read_text(encoding="utf-8")) if MOD_BLOCKS.exists() else {}
        # o corpo dos blocos do mod, como o jogo o conhece: o cesto e a rede não param ninguém, o parapeito para
        self.corpo = {"oldstories:" + b["id"]: bool(b["collision"]) for b in d.get("blocks", ()) if "collision" in b}

    def existe(self, nome: str) -> bool:
        """O jogo (ou o mod) tem este bloco? Sem o jar, não há como saber."""
        if self.rec is None or nome in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:structure_void"):
            return True
        ns, c = nome.split(":", 1)
        return self.rec.json(f"assets/{ns}/blockstates/{c}.json") is not None

    def cara(self, s: State, face: str) -> str:
        """A textura que um bloco cheio mostra por um lado ("up", "down" ou "lado"). Três arenitos de nomes diferentes têm o mesmo topo: no piso são um só."""
        k = (s.name, s.props, face)
        if k not in self._cara:
            self._cara[k] = curto(s)
            if self.rec is not None:
                from ..olho.recursos import SemRecurso
                try:
                    nome, rx, *_ = self.rec.variantes(s.name, s.props)[0][0]
                    m = self.rec.modelo(nome)
                    f = (face if face in ("up", "down") else "south") if rx % 180 == 0 else ("south" if face in ("up", "down") else "up")
                    fs = m["elements"][0]["faces"]
                    self._cara[k] = m["textures"][fs[f]["texture"][1:]].removeprefix("minecraft:").removeprefix("block/")
                except (SemRecurso, KeyError, IndexError, TypeError):
                    pass
        return self._cara[k]

    def caixas(self, s: State) -> list[tuple]:
        """Caixas visuais (sem cortar no limite do bloco: uma aba pode passar para o vizinho)."""
        k = (s.name, s.props)
        if k not in self._cx:
            self._cx[k] = self._calcula(s)
        return self._cx[k]

    def _calcula(self, s: State):
        c = curto(s)
        if c in ("air", "cave_air", "void_air", "light", "structure_void", "barrier"):
            return []
        if self.rec is None:
            return _caixas_nome(c, s)
        from ..olho.geometria import _rot_elemento, rot_blockstate
        from ..olho.recursos import SemRecurso
        try:
            vs = self.rec.variantes(s.name, s.props)
        except SemRecurso:
            vs = ()
        out, achou = [], False
        for parte in vs:
            if not parte:
                continue
            nome, rx, ry, _, _ = parte[0]
            try:
                m = self.rec.modelo(nome)
            except SemRecurso:
                continue
            els = m.get("elements")
            if not els:
                if m.get("loader"):
                    achou = True
                    out.append((0, 0, 0, 16, 16, 16))
                continue
            achou = True
            R = rot_blockstate(rx, ry)
            for e in els:
                P = _rot_elemento(_cantos8(e["from"], e["to"]), e.get("rotation"))
                P = (P - 8) @ R.T + 8
                mn, mx = P.min(0), P.max(0)
                out.append(tuple(round(float(v), 3) for v in (*mn, *mx)))
        if out:
            return out
        e = _caixas_entidade(c, s)
        if e is not None:
            return e
        if sem_colisao(c):
            return []
        if not achou:
            self.desconhecidas.add(s.name)
        return _caixas_nome(c, s)

    def info(self, s: State) -> dict:
        k = (s.name, s.props)
        if k in self._info:
            return self._info[k]
        c = curto(s)
        cx = self.caixas(s)
        # colisão
        if passavel(c) or self.corpo.get(s.name) is False:
            col = []
        else:
            col = list(cx)
            if eh_parede_de(c):
                col = [(a, b, cc, d, 24 if e >= 15.9 else e, f) for a, b, cc, d, e, f in col]
        fatias = set()
        if self.corpo.get(s.name):                              # peça feita de ripas: nenhuma tapa a fatia sozinha, todas juntas tapam
            meio = [(y0, y1) for x0, y0, z0, x1, y1, z1 in col if x0 < 12.8 and x1 > 3.2 and z0 < 12.8 and z1 > 3.2]
            fatias = {i for i in range(3) if sum(any(a <= y < b for a, b in meio) for y in range(8 * i, 8 * i + 8)) >= 2}
        for x0, y0, z0, x1, y1, z1 in col:
            if not (x0 < 12.8 and x1 > 3.2 and z0 < 12.8 and z1 > 3.2):
                continue                                        # encostado na borda: o corpo cabe ao lado
            for i in range(0, 3):
                if min(y1, 8 * i + 8) - max(y0, 8 * i) > 2:
                    fatias.add(i)
        # faces que o modelo toca (retângulos no plano da face, em coordenadas do mundo)
        faces = {d: [] for d in ("up", "down", "north", "south", "west", "east")}
        for x0, y0, z0, x1, y1, z1 in cx:
            x0, y0, z0 = max(x0, 0), max(y0, 0), max(z0, 0)
            x1, y1, z1 = min(x1, 16), min(y1, 16), min(z1, 16)
            if x1 - x0 <= 0 or y1 - y0 <= 0 or z1 - z0 <= 0:
                continue
            # 1 px de folga: o caminho de terra e a lavoura têm 15 px, e o jogo aceita a fresta de 1 px
            if y1 >= 15 - 0.01:
                faces["up"].append((x0, z0, x1, z1))
            if y0 <= 1.01:
                faces["down"].append((x0, z0, x1, z1))
            if z0 <= 1.01:
                faces["north"].append((x0, y0, x1, y1))
            if z1 >= 15 - 0.01:
                faces["south"].append((x0, y0, x1, y1))
            if x0 <= 1.01:
                faces["west"].append((z0, y0, z1, y1))
            if x1 >= 15 - 0.01:
                faces["east"].append((z0, y0, z1, y1))
        cheio = any(all(v <= 0.01 for v in b[:3]) and all(v >= 15.99 for v in b[3:]) for b in cx)
        opaco = cheio and not _tem(c, TRANSPARENTE)
        vol = sum(max(0, min(b[3], 16) - max(b[0], 0)) * max(0, min(b[4], 16) - max(b[1], 0))
                  * max(0, min(b[5], 16) - max(b[2], 0)) for b in cx) / 4096
        i = {"curto": c, "caixas": cx, "fatias": fatias, "faces": faces, "opaco": opaco, "volume": min(vol, 1.0),
             "escala": c in ESCALAVEL, "perigo": c in PERIGO, "nao_piso": nao_piso(c, s),
             "fora": any(b[0] < -0.01 or b[1] < -0.01 or b[2] < -0.01 or b[3] > 16.01 or b[4] > 16.01
                         or b[5] > 16.01 for b in cx)}
        self._info[k] = i
        return i

    def luz(self, s: State) -> int:
        from ..olho.geometria import LUZ, LUZ_SE_ACESO
        c = curto(s)
        n = LUZ.get(c, 0)
        if c in LUZ_SE_ACESO and s.get("lit") == "true":
            n = LUZ_SE_ACESO[c]
        if "candle" in c and s.get("lit") == "true":
            n = 3 * int(s.get("candles", "1"))
        return max(n, self.luz_mod.get(s.name, 0))


def _area(r1, r2) -> float:
    w = min(r1[2], r2[2]) - max(r1[0], r2[0])
    h = min(r1[3], r2[3]) - max(r1[1], r2[1])
    return w * h if w > 0 and h > 0 else 0.0


def _area_lista(a, b) -> float:
    return sum(_area(r1, r2) for r1 in a for r2 in b)


def _cobertura(rects) -> float:
    """Fração da face coberta (aproximada pela soma, limitada a 1)."""
    return min(1.0, sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects) / 256)


def _cobre_centro(rects) -> bool:
    return any(r[0] <= 8 <= r[2] and r[1] <= 8 <= r[3] for r in rects)


D3 = {"up": (0, 1, 0), "down": (0, -1, 0), "north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
      "east": (1, 0, 0)}
OP3 = {"up": "down", "down": "up", "north": "south", "south": "north", "west": "east", "east": "west"}


# ====================================================================== relatório

POCA = 6                                    # menos que isto é o respingo de um degrau de canal, ou a beira de uma bica
GRUPOS = [("caminho", "Caminho"), ("soltos", "Blocos soltos"), ("invasao", "Invasão de cômodo"),
          ("escuro", "Escuro"), ("portas", "Portas"), ("cabeca", "Cabeça"), ("agua", "Água"),
          ("encaixe", "Encaixe"), ("vazio", "Vazio"), ("historia", "História"), ("liso", "Liso"), ("mod", "Bloco do mod")]

# as regras de quem anda por dentro (perto.py). A obra não as cala com `aceitar`: o motivo vai junto do aviso, e quem decide é o usuário. Foi
# assim que 16 defeitos da Abadia da Gota passaram: cada um tinha uma exceção escrita, ou se perdia entre 179 avisos
DE_PERTO = {"encaixe", "vazio", "historia", "liso", "mod"}


@dataclass
class Aviso:
    grupo: str
    chave: str
    texto: str
    onde: list = field(default_factory=list)            # as células do defeito, para a câmera de `mesa percorrer`


@dataclass
class Relatorio:
    id: str
    avisos: list[Aviso] = field(default_factory=list)
    aceitos: list[tuple[Aviso, str]] = field(default_factory=list)
    info: list[str] = field(default_factory=list)
    heranca: list[Aviso] = field(default_factory=list)          # o que as regras de perto acham numa obra aprovada antes delas: registro, não cobrança

    @property
    def limpo(self) -> bool:
        return not self.avisos

    def texto(self, limite: int = 12) -> str:
        n = len(self.avisos)
        linhas = [f"inspetor: {self.id}  ({n} aviso(s)" + (f", {len(self.aceitos)} aceito(s)" if self.aceitos
                                                            else "") + ")"]
        linhas += [f"  {i}" for i in self.info]
        for g, titulo in GRUPOS:
            av = [a for a in self.avisos if a.grupo == g]
            if not av:
                continue
            linhas.append(f"[{titulo}] {len(av)}")
            if g in DE_PERTO:                                   # por regra, o maior primeiro: 57 beiras são um defeito só, repetido
                regras: dict[str, list] = {}
                for a in av:
                    regras.setdefault(a.chave.split(":")[0], []).append(a)
                for regra, lista in regras.items():
                    lista.sort(key=lambda a: -len(a.onde))
                    linhas.append(f"  {regra}: {len(lista)} lugar(es)" if len(lista) > 1 else f"  {regra}")
                    linhas += [f"    - {a.texto}  ({a.chave})" for a in lista[:max(3, limite // 3)]]
                continue
            for a in av[:limite]:
                linhas.append(f"  - {a.texto}  ({a.chave})")
            if len(av) > limite:
                linhas.append(f"  ... e mais {len(av) - limite}")
        if self.aceitos:
            linhas.append(f"[Aceitos] {len(self.aceitos)}")
            for a, motivo in self.aceitos[:limite]:
                linhas.append(f"  - {a.chave}: {motivo}")
        if self.heranca:
            n = {}
            for a in self.heranca:
                n[a.chave.split(":")[0]] = n.get(a.chave.split(":")[0], 0) + 1
            linhas.append("de perto (obra aprovada antes destas regras, só registro): " + ", ".join(f"{k} {v}" for k, v in n.items()))
        if not self.avisos:
            linhas.append("limpo" + (" (com avisos aceitos)" if self.aceitos else ""))
        return "\n".join(linhas)


def _fy(h: int) -> str:
    """Altura do pé em meias fatias -> texto em blocos (6, 6.5)."""
    return str(h // 2) if h % 2 == 0 else f"{h / 2:.1f}"


def _caixa_txt(ps) -> str:
    xs = [p[0] for p in ps]; ys = [p[1] for p in ps]; zs = [p[2] for p in ps]
    def r(a, b):
        return f"{a}" if a == b else f"{a}..{b}"
    return f"x {r(min(xs), max(xs))}, y {r(min(ys), max(ys))}, z {r(min(zs), max(zs))}"


def _agrupar(conj, vizinhos) -> list[list]:
    resto, out = set(conj), []
    for p in sorted(resto):
        if p not in resto:
            continue
        resto.discard(p)
        grupo, fila = [p], deque([p])
        while fila:
            q = fila.popleft()
            for r in vizinhos(q):
                if r in resto:
                    resto.discard(r)
                    grupo.append(r)
                    fila.append(r)
        out.append(grupo)
    out.sort(key=lambda g: (-len(g), min(g)))
    return out


def _viz_cel(p):
    x, y, z = p
    for dx, dy, dz in D3.values():
        yield (x + dx, y + dy, z + dz)


# ====================================================================== o inspetor

class Inspetor:
    MAX_QUEDA = 6           # meias fatias (3 blocos)

    def __init__(self, o: Obra, formas: Formas):
        self.o, self.f = o, formas
        molhado = getattr(o, "nivel_agua", None) is not None
        self.agua_em: set = (getattr(o, "agua_real", None) or getattr(o, "agua", None) or set()) if molhado else set()
        self.b: dict = {p: s for p, s in o.b.items() if s.name != AR}
        self.terreno: set = set()
        for p, s in o.terreno.items():
            if p not in o.b:
                self.b[p] = s
                self.terreno.add(p)
        obra = [p for p, s in o.b.items() if s.name != AR]
        xs, ys, zs = zip(*obra)
        self.vistas: set = set()
        self._validas: set | None = None                                     # as posições válidas, depois que `posicoes` passou por todas
        self._encosta: dict = {}
        self.andares = set(getattr(o, "pisos", None) or ())                  # a varanda da torre e o tabuleiro da ponte: chão a céu aberto
        self.lo = (min(xs) - 3, min(ys) - 2, min(zs) - 3)
        self.hi = (max(xs) + 3, max(ys) + 3, max(zs) + 3)
        if not o.terreno:                                   # bancada plana: grama no chão de cada coluna
            for x in range(self.lo[0], self.hi[0] + 1):
                for z in range(self.lo[2], self.hi[2] + 1):
                    p = (x, o.g(x, z), z)
                    if p not in o.b:
                        self.b[p] = S("grass_block", snowy=False)
                        self.terreno.add(p)
        self.na_area = {p: s for p, s in self.b.items() if self._dentro(p)}
        # colisão em meias fatias: (x, k, z) -> o estado que ocupa
        self.bloq: dict = {}
        extra = []
        for (x, y, z), s in self.na_area.items():
            for i in self.f.info(s)["fatias"]:
                (self.bloq.__setitem__((x, 2 * y + i, z), s) if i < 2 else extra.append(((x, 2 * y + i, z), s)))
        for k, s in extra:
            self.bloq.setdefault(k, s)
        self.topo: dict = {}
        for (x, k, z) in self.bloq:
            if k > self.topo.get((x, z), -10 ** 6):
                self.topo[(x, z)] = k
        self.rel = Relatorio(o.id)

    def _dentro(self, p) -> bool:
        return all(self.lo[i] <= p[i] <= self.hi[i] for i in range(3))

    # ------------------------------------------------------------ andar
    def livre(self, x, k, z) -> bool:
        return (x, k, z) not in self.bloq

    def coberto(self, x, h, z) -> bool:
        return self.topo.get((x, z), -10 ** 6) > h + 3

    def de_dentro(self, x, h, z) -> bool:
        """Coberto e pisando em piso feito (tábua, pedra), não em chão de terra: o chão sob o beiral, o terreiro
        sob o caramanchão e o cipó pendurado são de fora."""
        if not self.coberto(x, h, z):
            return False
        s = self.apoio(x, h, z)
        return s is not None and curto(s) not in TERRA and (x, (h - 1) // 2, z) not in self.o.rochedo

    def escala(self, x, h, z) -> bool:
        for y in (h // 2, (h + 2) // 2):
            s = self.b.get((x, y, z))
            if s is not None and self.f.info(s)["escala"]:
                return True
        return False

    def apoio(self, x, h, z):
        """O estado em que o pé pisa (a fatia logo abaixo), se serve de piso."""
        s = self.bloq.get((x, h - 1, z))
        if s is None or self.f.info(s)["nao_piso"]:
            return None
        return s

    def de_pe(self, x, h, z, alt=4) -> bool:
        """Cabe em pé: `alt` meias fatias livres e piso (ou escada de mão) embaixo, sem perigo no corpo."""
        if not all(self.livre(x, h + i, z) for i in range(alt)):
            return False
        for y in (h // 2, (h + 3) // 2):
            s = self.b.get((x, y, z))
            if s is not None and self.f.info(s)["perigo"]:
                return False
        return self.apoio(x, h, z) is not None or self.escala(x, h, z)

    def submerso(self, x, h, z) -> bool:
        """De corpo inteiro debaixo d'água não se anda, nem se bate a cabeça, nem faz escuro: nada-se."""
        return (x, z) in self.agua_em and h // 2 < self.o.nivel_agua

    def de_longe(self, x, y, z) -> bool:
        """A beirada que só se vê (Obra.so_de_ver)."""
        return any(x0 <= x <= x1 and y0 <= y <= y1 and z0 <= z <= z1 and (onde is None or onde(x, z))
                   for (x0, y0, z0, x1, y1, z1), _, onde in self.o.de_ver)

    def valido(self, x, h, z) -> bool:
        if self.submerso(x, h, z) or not self.de_pe(x, h, z):
            return False
        if self.de_longe(x, h // 2, z):
            self.vistas.add((x, h, z))
            return False
        chao = self.o.g(x, z)
        if (x, z) in self.agua_em:
            chao = max(chao, self.o.nivel_agua)              # em cima d'água, o convés e o cais são o chão
        if not self.coberto(x, h, z) and h // 2 > chao + 2 and (h + 1) // 2 not in self.andares and (x, (h + 1) // 2, z) not in self.o.passeio:
            return False                                     # ao ar livre, longe do chão: telhado, peitoril (menos no andar que a obra declara)
        return True

    def passos(self, p, pulo=False):
        x, h, z = p
        validas = self._validas
        for d, (dx, dz) in DIRS.items():
            nx, nz = x + dx, z + dz
            for h2 in range(h + 2, h - self.MAX_QUEDA - 1, -1):
                if (nx, h2, nz) not in validas if validas is not None else not self.valido(nx, h2, nz):
                    continue
                # o corpo passa: na coluna de destino, do pé novo até a cabeça mais alta; subindo, a cabeça
                # também precisa de folga na coluna de onde sai
                if not all(self.livre(nx, k, nz) for k in range(h2, max(h, h2) + 4)) or                         not all(self.livre(x, k, z) for k in range(h + 4, h2 + 4)):
                    break
                sobe = h2 - h
                if sobe == 2:
                    s = self.apoio(nx, h2, nz)
                    # degrau de escada: sobe pela frente ou pelo lado (pela metade baixa); pelas costas é parede
                    degrau = s is not None and s.name.endswith("_stairs") and s.get("half") == "bottom" \
                        and s.get("facing") != OPOSTO[d]
                    if not degrau and not (pulo and all(self.livre(x, h + 4 + i, z) for i in range(2))):
                        continue
                yield (nx, h2, nz)
                break
        if self.escala(x, h, z) or self.escala(x, h + 1, z):
            for h2 in (h + 1, h - 1):
                if self.valido(x, h2, z) or (self.escala(x, h2, z)
                                             and all(self.livre(x, h2 + i, z) for i in range(4))):
                    yield (x, h2, z)

    def posicoes(self) -> set:
        # só se fica de pé logo acima de uma fatia ocupada, ou numa escada de mão: o resto da caixa (o ar) nem se olha
        h0, h1 = 2 * self.lo[1], 2 * self.hi[1] + 1
        cands = {(x, k + 1, z) for x, k, z in self.bloq if (x, k + 1, z) not in self.bloq}
        for (x, y, z), s in self.na_area.items():
            if self.f.info(s)["escala"]:
                cands.update((x, h, z) for h in range(2 * y - 2, 2 * y + 2))
        out, validas = set(), set()
        for x, h, z in cands:
            if not h0 <= h <= h1:
                continue
            if self.valido(x, h, z):
                validas.add((x, h, z))
                out.add((x, h, z))
            elif self.escala(x, h, z) and not self.submerso(x, h, z) and all(self.livre(x, h + i, z) for i in range(4)):
                out.add((x, h, z))
        self._validas = validas
        return out

    def alcance(self, pos: set, pulo=False) -> tuple[set, set]:
        """(ida e volta, só ida) a partir da borda da área, no chão."""
        borda = {p for p in pos if (p[0] in (self.lo[0], self.hi[0]) or p[2] in (self.lo[2], self.hi[2]))
                 and not self.coberto(*p)}
        borda |= {(x, 2 * y + k, z) for x, y, z in self.o.chegadas for k in (0, 1)} & pos
        ida, volta = {}, {}
        frente = {p: [q for q in self.passos(p, pulo) if q in pos] for p in pos}
        tras: dict = {p: [] for p in pos}
        for p, qs in frente.items():
            for q in qs:
                tras[q].append(p)
        def bfs(viz):
            vis = set(borda)
            fila = deque(borda)
            while fila:
                p = fila.popleft()
                for q in viz[p]:
                    if q not in vis:
                        vis.add(q)
                        fila.append(q)
            return vis
        ida, volta = bfs(frente), bfs(tras)
        return ida & volta, ida - volta

    # ------------------------------------------------------------ verificações
    def aviso(self, grupo, chave, texto, onde=()):
        a = Aviso(grupo, chave, texto, list(onde))
        if grupo in DE_PERTO:
            if chave in self.o.aceitos:
                a.texto += f" [a obra alega: {self.o.aceitos[chave]}]"
            self.rel.avisos.append(a)
        elif chave in self.o.aceitos:
            self.rel.aceitos.append((a, self.o.aceitos[chave]))
        else:
            self.rel.avisos.append(a)

    def caminho(self):
        pos = self.posicoes()
        self.pos = pos
        ok, armadilha = self.alcance(pos)
        ok_pulo, _ = self.alcance(pos, pulo=True)
        self.ok = ok
        dentro = {p for p in pos if self.de_dentro(*p) and not ((s := self.b.get((p[0], p[1] // 2, p[2]))) is not None and curto(s) == "water")}      # o tanque não é lugar de pé
        self.dentro_ok = dentro & ok
        nao = dentro - ok

        def viz(p):
            x, h, z = p
            for dx, dz in DIRS.values():
                for dh in range(-2, 3):
                    yield (x + dx, h + dh, z + dz)
            for dh in (-2, -1, 1, 2):
                yield (x, h + dh, z)
        pequenos, ocos, muretas = 0, 0, 0

        def e_mureta(g):
            """Topo de parapeito ou de móvel: uma fila estreita, um bloco acima do piso ao lado, que não leva a lugar nenhum."""
            cols = {(x, z) for x, _, z in g}
            larga = any({(x + i, z + j) for i in (0, 1, 2) for j in (0, 1, 2)} <= cols for x, z in cols)
            baixo = sum(any((x + dx, h - d, z + dz) in ok for dx, dz in DIRS.values() for d in (2, 3)) for x, h, z in g)
            return not larga and 2 * baixo >= len(g)

        def e_pilha(g):
            """Topo de lenha, fardo ou lã empilhada desde o piso do lado: é carga, não é lugar."""
            carga = lambda s: s is not None and (curto(s).endswith(("_log", "_wood")) and s.get("axis") in ("x", "z") or _tem(curto(s), ("hay_block", "_wool")))
            for x, h, z in g:
                pe = next((h - d for d in range(2, 9) if any((x + dx, h - d, z + dz) in ok for dx, dz in DIRS.values())), None)
                if pe is not None and not all(carga(self.b.get((x, y, z))) for y in range((pe + 1) // 2, h // 2)):
                    return False
                if pe is None and not carga(self.apoio(x, h, z)):
                    return False
            return len(g) <= 16
        self.piso_dentro = set(self.dentro_ok)          # o piso de dentro que conta para a luz (sem os ocos)
        for g in _agrupar(nao, viz):
            if len(g) < 3:
                pequenos += len(g)
                continue
            if all(self.apoio(*q).name.endswith(("_slab", "_stairs")) for q in g):
                ocos += len(g)                      # oco dentro do telhado: piso de laje e escada, sem cômodo
                continue
            cols = {(x, z) for x, _, z in g}
            if (len(g) <= 3 or len(g) <= 5 and not any(p in ok_pulo for p in g)) and not any({(x + 1, z), (x, z + 1), (x + 1, z + 1)} <= cols for x, z in cols):
                muretas += len(g)                   # cornija, peitoril ou costas de viga: um bloco de largura, e nem pulando se chega
                continue
            if e_mureta(g) or e_pilha(g):
                muretas += len(g)
                continue
            self.piso_dentro.update(g)
            cel = [(x, h // 2, z) for x, h, z in g]
            hs = sorted({h for _, h, _ in g})
            como = "só pulando" if all(p in ok_pulo for p in g) else \
                "cai e não volta" if all(p in armadilha for p in g) else "não se alcança"
            self.aviso("caminho", f"caminho:{min(cel)[0]},{min(cel)[1]},{min(cel)[2]}",
                       f"lugar de dentro {como}: {len(g)} posições, pé em y {_fy(hs[0])}"
                       + (f"..{_fy(hs[-1])}" if len(hs) > 1 else "") + f", {_caixa_txt(cel)}")
        if pequenos or ocos or muretas:
            self.rel.info.append(f"não contados: {pequenos} posição(ões) em nichos de 1-2, {ocos} em ocos de "
                                 "telhado (piso só de laje e escada)" + (f", {muretas} em topo de mureta, cornija ou viga" if muretas else ""))
        for nome, (x0, y0, z0, x1, y1, z1) in self.o.comodos.items():
            if not any(x0 <= x <= x1 and z0 <= z <= z1 and y0 <= h // 2 <= y1 for x, h, z in self.ok):
                self.aviso("caminho", f"comodo:{nome}", f"cômodo '{nome}' sem nenhum piso alcançável")
        # móveis e alvos
        perto = {}
        for x, h, z in ok:
            yp = h // 2
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for y in range(yp - 1, yp + 3):
                        perto[(x + dx, y, z + dz)] = True
        faltam: dict[str, list] = {}
        for p, s in self.na_area.items():
            if p in self.terreno or self.submerso(p[0], 2 * p[1], p[2]) or s.name == "oldstories:barrel":      # o barril da forja é enfeite: não abre
                continue
            c = curto(s)
            nome = nome_alvo(c)
            if nome is None or (c.endswith("_bed") and s.get("part") == "foot"):
                continue
            if c.endswith("_bed"):
                outros = [p] + [(p[0] + dx, p[1], p[2] + dz) for dx, dz in DIRS.values()
                                if self.b.get((p[0] + dx, p[1], p[2] + dz), S("air")).name == s.name]
            else:
                outros = [p]
            if nome == "mesa" and any((q[0] + dx, q[1], q[2] + dz) in perto and curto(self.b.get((q[0] + dx, q[1], q[2] + dz), S("air"))).endswith(("_bench", "_stool")) for q in outros for dx, dz in DIRS.values()):
                continue                                # entre dois bancos: senta-se, e alcança-se dali
            if not any(q in perto for q in outros):
                faltam.setdefault(nome, []).append(p)
        for nome, ps in sorted(faltam.items()):
            for g in _agrupar(ps, lambda q: [(q[0] + dx, q[1] + dy, q[2] + dz) for dx in (-1, 0, 1)
                                             for dy in (-1, 0, 1) for dz in (-1, 0, 1)]):
                q = min(g)
                self.aviso("caminho", f"alvo:{q[0]},{q[1]},{q[2]}",
                           f"{nome} que não se alcança" + (f" ({len(g)} juntos, {_caixa_txt(g)})" if len(g) > 1
                                                           else f" em {q[0]},{q[1]},{q[2]}"))
        # andares
        for y in (getattr(self.o, "pisos", None) or []):
            if not any(h // 2 == y or (h + 1) // 2 == y for _, h, _ in self.dentro_ok):
                self.aviso("caminho", f"andar:{y}", f"andar de y={y} sem nenhum piso de dentro alcançável")
        self.rel.info.append(f"caminho: {len(self.dentro_ok)} posições de dentro alcançáveis, "
                             f"{len(nao)} não")

    def _contato(self, p, s, d) -> float:
        dx, dy, dz = D3[d]
        q = (p[0] + dx, p[1] + dy, p[2] + dz)
        t = self.b.get(q)
        if t is None:
            return 0.0
        a, b = self.f.info(s), self.f.info(t)
        k = id(a), id(b), d                                                  # a info de um estado é a mesma a obra inteira
        v = self._encosta.get(k)
        if v is None:
            v = self._encosta[k] = _area_lista(a["faces"][d], b["faces"][OP3[d]])
        return v

    def _face_viz(self, p, d):
        dx, dy, dz = D3[d]
        t = self.b.get((p[0] + dx, p[1] + dy, p[2] + dz))
        return [] if t is None else self.f.info(t)["faces"][OP3[d]]

    def _regra_do_jogo(self, p, s) -> str | None:
        """O apoio que o jogo exige (sem ele o bloco cai ao primeiro update). None = ok ou não se aplica;
        `self._com_regra` guarda se a regra se aplica (bloco preso por regra não entra nos grupos soltos)."""
        self._com_regra = True
        return self._regra(p, s)

    def _regra(self, p, s) -> str | None:
        c = curto(s)
        f = s.get("facing")
        baixo = self._face_viz(p, "down")
        cima = self._face_viz(p, "up")
        viz = lambda d: self.b.get((p[0] + D3[d][0], p[1] + D3[d][1], p[2] + D3[d][2]))  # noqa: E731
        if c in ("oldstories:willow_rope", "oldstories:willow_curtain", "oldstories:hanging_root", "oldstories:hanging_moss"):
            return None if cima or curto(viz("up") or State("minecraft:air")) == c else "peça pendurada sem nada em cima"
        if c == "oldstories:waterfall_veil":                                                     # pende da água que cai, e não de pedra
            atras = viz(OPOSTO[f])
            return None if atras is not None and atras.name == "minecraft:water" else "véu de cachoeira sem água atrás"
        if c in PLACAS or c in ("oldstories:wall_lantern", "oldstories:field_herb", "oldstories:hanging_pitcher",
                 "oldstories:river_keepsake", "oldstories:hanging_fish", "oldstories:hanging_herbs", "oldstories:rope_coil", "oldstories:ground_pitcher", "oldstories:shelf_fungus",
                 "oldstories:giant_fiddlehead", "oldstories:healer_herb"):
            face = s.get("face", "wall")
            if face == "wall":
                return None if self._face_viz(p, OPOSTO[f]) else "peça de parede sem parede atrás"
            if face == "ceiling":
                # pende do que a toca: a tábua, a corda, a cerca que faz de nó
                return None if cima or viz("up") is not None and self._contato(p, s, "up") > 0 else "peça de teto sem nada em cima"
            return None if baixo else "peça sem apoio embaixo"
        if c == "oldstories:cart_wheel" and s.get("face") == "wall":                      # a roda encosta pelo eixo, que fica a um dedo da parede
            self._com_regra = bool(self._face_viz(p, OPOSTO[f]))
            return None
        if c == "sea_pickle":
            return None if _cobre_centro(baixo) else "pepino-do-mar sem apoio embaixo"
        if c in ("lantern", "soul_lantern"):
            if s.get("hanging") == "true":
                return None if _cobre_centro(cima) else "lanterna pendurada sem bloco em cima"
            return None if _cobre_centro(baixo) else "lanterna sem apoio embaixo"
        if c in ("torch", "soul_torch", "redstone_torch"):
            return None if _cobre_centro(baixo) else "tocha sem apoio embaixo"
        if c.endswith("wall_torch") or c == "ladder":
            atras = self._face_viz(p, OPOSTO[f])
            return None if _cobertura(atras) >= 0.9 else \
                ("escada de mão" if c == "ladder" else "tocha de parede") + " sem parede atrás"
        if c.endswith("_wall_sign") or c.endswith("_wall_banner"):
            return None if self._face_viz(p, OPOSTO[f]) else "placa de parede sem parede atrás"
        if c.endswith("_hanging_sign") and "wall" not in c:
            return None if _cobre_centro(cima) else "tabuleta pendurada sem bloco em cima"
        if (c.endswith("_sign") or c.endswith("_banner")) and "wall" not in c:
            return None if baixo else "placa sem apoio embaixo"
        if c.endswith("_carpet") or c.endswith("pressure_plate"):
            return None if baixo else "tapete/placa de pressão sem chão"
        if c.endswith("_door"):
            if s.get("half") == "upper":
                t = viz("down")
                return None if t is not None and t.name == s.name else "metade de cima da porta sem a de baixo"
            return None if _cobertura(baixo) >= 0.9 else "porta sem chão inteiro embaixo"
        if c in PLANTAS or c in LAVOURA:
            t = viz("down")
            if t is not None and (t.name == s.name or (c in LAVOURA and curto(t) == "farmland")
                                  or (c not in LAVOURA and curto(t) in TERRA)):
                return None
            return "planta sem terra embaixo"
        if c in ("vine", "oldstories:ivy"):
            for d in ("north", "south", "east", "west"):
                if s.get(d) == "true" and _cobertura(self._face_viz(p, d)) >= 0.9:
                    return None
            if s.get("up") == "true" and cima:
                return None
            t = viz("up")
            if t is not None and t.name == s.name:
                return None
            return "hera/cipó sem parede"
        self._com_regra = False
        return None

    def nomes(self):
        """Bloco que o jogo não tem vira buraco em silêncio: `mangrove` no lugar de `mangrove_planks`."""
        onde: dict = {}
        for p, s in self.o.b.items():
            onde.setdefault(s.name, []).append(p)
        for nome, ps in sorted(onde.items()):
            if not self.f.existe(nome):
                self.aviso("soltos", f"inexistente:{nome}", f"o jogo não tem o bloco {nome}: {len(ps)} célula(s) em {_caixa_txt(ps)}")

    @staticmethod
    def _assenta(s, t, dy) -> bool:
        """A canoa tirada da água: cada pedaço do casco segura o do lado, e o fundo assenta num cavalete. O lótus assenta na folha."""
        c = curto(t)
        return dy == 0 and c == curto(s) and c in encadeados() or dy == 1 and c in flutuantes() and eh_parede_de(curto(s)) or \
            dy == 1 and c == "oldstories:giant_lotus" and curto(s) == "oldstories:giant_lily_pad"

    def soltos(self):
        obra = {p: s for p, s in self.na_area.items() if p not in self.terreno}
        derruba = set()
        for p, s in sorted(obra.items()):
            m = self._regra_do_jogo(p, s)
            if self._com_regra:
                derruba.add(p)
            if m:
                derruba.add(p)
                self.aviso("soltos", f"derruba:{p[0]},{p[1]},{p[2]}", f"o jogo derruba: {m} ({curto(s)} em "
                           f"{p[0]},{p[1]},{p[2]})")
        # grupos sem contato com o chão; o que flutua está preso na água debaixo dele, e a luz invisível não é peça
        agua = lambda p: (s := self.b.get(p)) is not None and curto(s) == "water"
        ancora = deque(p for p, s in self.na_area.items() if p in self.terreno or p[1] <= self.o.g(p[0], p[2])
                       or (curto(s) in flutuantes() and agua((p[0], p[1] - 1, p[2]))))
        presos = set(ancora)
        while ancora:
            p = ancora.popleft()
            s = self.na_area[p]
            for d, (dx, dy, dz) in D3.items():
                q = (p[0] + dx, p[1] + dy, p[2] + dz)
                if q in self.na_area and q not in presos and (self._contato(p, s, d) > 0 or self._assenta(s, self.na_area[q], dy)):
                    presos.add(q)
                    ancora.append(q)
        soltos = [p for p, s in obra.items() if p not in presos and p not in derruba and curto(s) != "light"]
        for g in _agrupar(soltos, _viz_cel):
            if all(curto(obra[q]).startswith("oldstories:willow_rope_line") for q in g) and \
                    any("mooring_post" in curto(t) for q in g for dx, dy, dz in D3.values() if (t := self.b.get((q[0] + dx, q[1] + dy, q[2] + dz))) is not None):
                continue                              # a corda amarra na estaca, que é mais fina que o bloco
            nomes: dict[str, int] = {}
            for q in g:
                nomes[curto(obra[q])] = nomes.get(curto(obra[q]), 0) + 1
            lista = ", ".join(f"{n} x{k}" if k > 1 else n for n, k in sorted(nomes.items(), key=lambda t: -t[1])[:3])
            q = min(g)
            self.aviso("soltos", f"solto:{q[0]},{q[1]},{q[2]}",
                       f"sem contato com o chão: {len(g)} bloco(s) ({lista}) em {_caixa_txt(g)}", onde=g)
        # fresta: peça de estrutura fina quase encostando numa face cheia (agrupadas por peça e lado)
        frestas: dict = {}
        for p, s in sorted(obra.items()):
            i = self.f.info(s)
            if not _tem(i["curto"], ESTRUTURA_FINA):
                continue
            for d in D3:
                vizf = self._face_viz(p, d)
                if _cobertura(vizf) < 0.5 or i["faces"][d]:
                    continue
                eixo, lado = {"up": (4, 1), "down": (1, 0), "north": (2, 0), "south": (5, 1), "west": (0, 0),
                              "east": (3, 1)}[d]
                ext = [b[eixo] for b in i["caixas"]]
                if not ext:
                    continue
                gap = 16 - max(ext) if lado else min(ext)
                if 1 < gap <= 4:
                    dx, dy, dz = D3[d]
                    t = self.b[(p[0] + dx, p[1] + dy, p[2] + dz)]
                    lado_txt = "em cima" if d == "up" else "embaixo" if d == "down" else "do lado"
                    frestas.setdefault((i["curto"], lado_txt, gap), []).append((p, curto(t)))
        for (peca, lado_txt, gap), itens in sorted(frestas.items()):
            ps = sorted({p for p, _ in itens})
            vizs = sorted({n for _, n in itens})
            self.aviso("soltos", f"fresta:{peca.split(':')[-1]}:{lado_txt.replace(' ', '_')}",
                       f"fresta de {gap:g} px entre {peca} e o bloco {lado_txt} ({', '.join(vizs[:4])}"
                       + (", ..." if len(vizs) > 4 else "") + f"): {len(ps)} peça(s) em {_caixa_txt(ps)}")
        # peças que se atravessam (aba que passa para o vizinho e bate no modelo dele)
        vistos = set()
        for p, s in sorted(obra.items()):
            i = self.f.info(s)
            if not i["fora"] or i["curto"] in FOLHAGEM:
                continue
            for b in i["caixas"]:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            if (dx, dy, dz) == (0, 0, 0):
                                continue
                            q = (p[0] + dx, p[1] + dy, p[2] + dz)
                            t = self.b.get(q)
                            if t is None or (q, p) in vistos or curto(t) == "water" or \
                                    (t.name == s.name and i["curto"] in encadeados()) or \
                                    (dy == -1 and i["curto"] in flutuantes() and eh_parede_de(curto(t))):
                                continue            # o casco dentro d'água ou no cavalete, e a canoa que continua no bloco vizinho
                            for c2 in self.f.info(t)["caixas"]:
                                c2 = (c2[0] + 16 * dx, c2[1] + 16 * dy, c2[2] + 16 * dz,
                                      c2[3] + 16 * dx, c2[4] + 16 * dy, c2[5] + 16 * dz)
                                lados = [max(0.0, min(b[a + 3], c2[a + 3]) - max(b[a], c2[a])) for a in range(3)]
                                if min(lados) > 1.01 and (p, q) not in vistos:
                                    vistos.add((p, q))
                                    self.aviso("soltos", f"atravessa:{p[0]},{p[1]},{p[2]}",
                                               f"{i['curto']} em {p[0]},{p[1]},{p[2]} entra em {curto(t)} "
                                               f"({q[0]},{q[1]},{q[2]})")
                                    break

    def invasao(self):
        # o que o kit barrou na porta do cômodo (o.por não deixa entrar quem não é dele): cada grupo vira um aviso
        barrados: dict[str, list] = {}
        for nome, p, bloco in self.o.invasoes:
            barrados.setdefault(nome, []).append((p, bloco))
        for nome, itens in barrados.items():
            ps = {p: b for p, b in itens}
            for g in _agrupar(list(ps), _viz_cel):
                nomes = sorted({ps[q] for q in g})
                q = min(g)
                self.aviso("invasao", f"barrado:{nome}:{q[0]},{q[1]},{q[2]}",
                           f"{len(g)} bloco(s) barrados na porta do cômodo '{nome}' ({', '.join(nomes[:4])}) "
                           f"em {_caixa_txt(g)}")
        for nome, (x0, y0, z0, x1, y1, z1) in self.o.comodos.items():
            fora = []
            for p, s in self.b.items():
                if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and z0 <= p[2] <= z1 and p not in self.terreno:
                    if self.o.dono.get(p) != nome:
                        fora.append(p)
            for g in _agrupar(fora, _viz_cel):
                nomes = sorted({curto(self.b[q]) for q in g})
                q = min(g)
                self.aviso("invasao", f"invasao:{nome}:{q[0]},{q[1]},{q[2]}",
                           f"{len(g)} bloco(s) sem dono no cômodo '{nome}' ({', '.join(nomes[:4])}) em {_caixa_txt(g)}")

    def campo_de_luz(self):
        """(de bloco, do céu): duas funções posição -> luz nos pés ou na cabeça, a maior."""
        if getattr(self, "_campo", None) is None:
            self._campo = self._espalhar_luz()
        return self._campo

    def _espalhar_luz(self):
        lo = (self.lo[0], self.lo[1], self.lo[2])
        hi = (self.hi[0], self.hi[1] + 1, self.hi[2])
        forma = tuple(hi[i] - lo[i] + 1 for i in range(3))
        opaco = np.zeros(forma, bool)
        bl = np.zeros(forma, np.int8)
        for p, s in self.na_area.items():
            q = p[0] - lo[0], p[1] - lo[1], p[2] - lo[2]
            opaco[q] = self.f.info(s)["opaco"]
            bl[q] = self.f.luz(s)

        def espalha(luz):
            """A luz anda um bloco por vez e perde um: do nível 15 para baixo, cada nível acende os vizinhos do seguinte."""
            for v in range(15, 1, -1):
                fonte = luz == v
                if not fonte.any():
                    continue
                toca = np.zeros(forma, bool)
                for e in range(3):
                    a, b = [slice(None)] * 3, [slice(None)] * 3
                    a[e], b[e] = slice(1, None), slice(None, -1)
                    toca[tuple(a)] |= fonte[tuple(b)]
                    toca[tuple(b)] |= fonte[tuple(a)]
                luz[toca & ~opaco & (luz < v - 1)] = v - 1
            return luz
        espalha(bl)
        ceu = np.where(np.logical_or.accumulate(opaco[:, ::-1], axis=1)[:, ::-1], 0, 15).astype(np.int8)
        espalha(ceu)

        def luz_em(tabela):
            return lambda p: max((int(tabela[p[0] - lo[0], y - lo[1], p[2] - lo[2]]) for y in (p[1] // 2, (p[1] + 2) // 2) if lo[1] <= y <= hi[1]), default=0)
        return luz_em(bl), luz_em(ceu)

    def escuro(self):
        de_bloco, do_ceu = self.campo_de_luz()
        piso = [p for p in self.piso_dentro if self.apoio(*p) is not None]
        escuros = [p for p in piso if max(de_bloco(p), do_ceu(p)) < 7]
        noite = sum(1 for p in piso if de_bloco(p) < 7)
        if piso:
            self.rel.info.append(f"luz: de noite (só lanterna e fogo), {100 * noite // len(piso)}% do "
                                 f"piso de dentro fica abaixo de 7")

        def viz(p):
            x, h, z = p
            for dx, dz in DIRS.values():
                for dh in range(-2, 3):
                    yield (x + dx, h + dh, z + dz)
            for dh in (-2, -1, 1, 2):
                yield (x, h + dh, z)
        for g in _agrupar(escuros, viz):
            cel = sorted({(x, h // 2, z) for x, h, z in g})
            q = cel[0]
            self.aviso("escuro", f"escuro:{q[0]},{q[1]},{q[2]}",
                       f"piso escuro de dia (luz < 7): {len(cel)} célula(s) em {_caixa_txt(cel)}", onde=cel)

    def portas(self):
        for p, s in sorted(self.na_area.items()):
            c = curto(s)
            if not c.endswith("_door") or s.get("half") != "lower":
                continue
            x, y, z = p
            f = s.get("facing", "north")
            chave = f"porta:{x},{y},{z}"
            for lado in (f, OPOSTO[f]):
                dx, dz = DIRS[lado]
                sx, sz = x + dx, z + dz
                onde = f"porta em {x},{y},{z}, lado {lado}"
                # passagem tapada e persiana na frente
                for yy in (y, y + 1):
                    t = self.b.get((sx, yy, sz))
                    if t is None:
                        continue
                    ct = curto(t)
                    if ct.endswith("_trapdoor") and t.get("open") == "true":
                        self.aviso("portas", f"{chave}:{lado}:persiana", f"persiana na frente da {onde}")
                        break
                    if not passavel(ct) and self.f.info(t)["fatias"]:
                        self.aviso("portas", f"{chave}:{lado}:tapada", f"{ct} tapa a {onde}")
                        break
                # chão dos dois lados
                hs = [h for h in (2 * y - 1, 2 * y, 2 * y + 1) if self.de_pe(sx, h, sz)]
                dentro = self.de_dentro(sx, 2 * y, sz)
                if not hs:
                    k = 2 * y - 1
                    while k > 2 * self.lo[1] and self.livre(sx, k, sz):
                        k -= 1
                    queda = (2 * y - 1 - k) / 2
                    if queda == 1:
                        self.aviso("portas", f"{chave}:{lado}:soleira",
                                   f"{onde}: degrau de 1 bloco na soleira (de fora, só pulando)")
                    elif queda > 1:
                        self.aviso("portas", f"{chave}:{lado}:vao", f"{onde} abre sobre vão (queda de {queda:g})")
                    else:
                        self.aviso("portas", f"{chave}:{lado}:chao", f"{onde} sem chão andável")
                    continue
                apoio = self.apoio(sx, hs[0], sz)
                if dentro and apoio is not None and apoio.name.endswith("_stairs"):
                    self.aviso("portas", f"{chave}:{lado}:escada", f"{onde} abre direto sobre escada")
                    continue
                # escada ou vão logo depois da porta, do lado de dentro
                if not dentro:
                    continue
                ex, ez = DIRS[{"north": "east", "south": "east", "east": "south", "west": "south"}[lado]]
                for ax, az in ((sx + dx, sz + dz), (sx + ex, sz + ez), (sx - ex, sz - ez),
                               (sx + dx + ex, sz + dz + ez), (sx + dx - ex, sz + dz - ez)):
                    if all(self.livre(ax, k, az) for k in range(2 * y - 3, 2 * y)) and \
                            all(self.livre(ax, k, az) for k in range(2 * y, 2 * y + 4)):
                        self.aviso("portas", f"{chave}:{lado}:perto",
                                   f"vão de escada logo depois da {onde} (em {ax},{y},{az})")
                        break
                    a = self.apoio(ax, 2 * y, az) or self.apoio(ax, 2 * y - 1, az)
                    if a is not None and a.name.endswith("_stairs") and a.get("half") == "bottom" and \
                            self.de_dentro(ax, 2 * y, az):
                        self.aviso("portas", f"{chave}:{lado}:perto",
                                   f"escada logo depois da {onde} (em {ax},{y},{az})")
                        break

    def cabeca(self):
        barco = lambda x, y, z: any((t := self.b.get((x, y + k, z))) is not None and curto(t) in flutuantes() for k in (-1, 0, 1, 2))
        for nome, (x0, y0, z0, x1, y1, z1) in self.o.comodos.items():
            baixos = []
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1):
                    for h in range(2 * y0, 2 * y1 + 2):
                        if self.de_pe(x, h, z, alt=2) and not self.de_pe(x, h, z) and not barco(x, h // 2, z):      # nem em cima nem embaixo da canoa é lugar de ficar
                            baixos.append((x, h // 2, z))
            for g in _agrupar(baixos, _viz_cel):
                q = min(g)
                self.aviso("cabeca", f"cabeca:{nome}:{q[0]},{q[1]},{q[2]}",
                           f"teto baixo (menos de 2 livres) no cômodo '{nome}': {len(g)} em {_caixa_txt(g)}")
        for (x, y, z), s in sorted(self.na_area.items()):
            if not s.name.endswith("_stairs") or s.get("half") != "bottom" or (x, y, z) in self.terreno:
                continue
            h = 2 * y + 2
            if not self.coberto(x, h, z) or self.submerso(x, h, z) or self.de_longe(x, y + 1, z):
                continue
            if not any((x + dx, hh, z + dz) in self.ok for dx, dz in DIRS.values() for hh in range(h - 3, h + 3)):
                continue                              # a água de um telhado que passa por baixo de outro: ninguém chega ao degrau
            livres = 0
            while livres < 4 and self.livre(x, h + livres, z):
                livres += 1
            if 2 <= livres < 4:
                self.aviso("cabeca", f"degrau:{x},{y},{z}",
                           f"degrau de escada em {x},{y},{z} bate a cabeça ({livres / 2:g} livre)")

    def agua(self):
        """A água corre pelas regras do jogo até parar; poça que escorre em chão firme é piso alagado (canal raso de propósito se aceita)."""
        if not any(s.name == "minecraft:water" for s in self.o.b.values()):
            return
        for poca in agua.no_piso(self.o.b, agua.correr(self.o.b, self.o.terreno), self.o.terreno, getattr(self.o, "agua_nova", ())):
            if len(poca) >= POCA:
                x, y, z = poca[0]
                self.aviso("agua", f"escorre:{x},{y},{z}", f"água escorre pelo piso: {len(poca)} bloco(s), a partir de {x},{y},{z}")

    def rodar(self, perto=False) -> Relatorio:
        self.nomes()
        self.caminho()
        self.soltos()
        self.invasao()
        self.escuro()
        self.portas()
        self.cabeca()
        self.agua()
        if perto:
            from .perto import Perto
            Perto(self).rodar()
            if perto == "heranca":
                self.rel.heranca = [a for a in self.rel.avisos if a.grupo in DE_PERTO]
                self.rel.avisos = [a for a in self.rel.avisos if a.grupo not in DE_PERTO]
            if self.o.faltas:
                self.rel.info.append("blocos que o mod não tem e a obra pediu: " + "; ".join(sorted({f"{b} ({p})" for b, _, p in self.o.faltas})))
        if self.vistas:
            self.rel.info.append(f"só de ver: {len(self.vistas)} posição(ões) em beiradas declaradas (" + "; ".join(sorted({m for _, m, _ in self.o.de_ver})) + ")")
        if not self.o.comodos:
            self.rel.info.append("sem cômodos declarados (o.comodo): invasão e teto baixo não verificados")
        if self.f.desconhecidas:
            self.rel.info.append("sem forma (contados como bloco cheio): " + ", ".join(sorted(self.f.desconhecidas)))
        if self.f.rec is None:
            self.rel.info.append("sem o jar do jogo: formas pelo nome (aproximadas)")
        return self.rel


def inspecionar(o: Obra, rec=None, perto=False) -> Relatorio:
    """Roda todas as verificações. rec: Recursos do olho (formas dos modelos); sem ele, formas pelo nome. perto: também as regras de quem anda por
    dentro (encaixe, vazio, história, liso, bloco do mod: perto.py), que toda obra nova tem de passar; "heranca" só conta (`perto.modo`)."""
    return Inspetor(o, Formas(rec)).rodar(perto)


__all__ = ["inspecionar", "Inspetor", "Formas", "Relatorio", "Aviso"]
