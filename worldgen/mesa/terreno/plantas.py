"""As plantas da forja que o gerador sabe pôr sozinho: o que o `chao.yaml` aceita numa mistura além do vanilla, e as
partes das peças em coluna (cortina, corda, raiz, musgo, junco). Cada bloco escolhe desenho, lado e altura pela posição:
o mesmo lugar sai sempre igual.

No `chao.yaml` escreve-se só o id (`oldstories:river_reed: 4`). Um desenho fixo vai entre colchetes:
`oldstories:healer_herb[stage=2]`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from osw.build.template import State

ART = Path(__file__).resolve().parents[3] / "art"
LADOS = ("north", "east", "south", "west")
VIZ = (("north", 0, -1), ("east", 1, 0), ("south", 0, 1), ("west", -1, 0))

JUNCO = "oldstories:river_reed"
FLOR_DAGUA = "oldstories:blooming_lily"
FOLHA = "oldstories:giant_lily_pad"
CORTINA = "oldstories:willow_curtain"
LOTUS = "oldstories:giant_lotus"
CORDA = "oldstories:willow_rope"
ACHADO = "oldstories:river_keepsake"
NEPENTE = "oldstories:hanging_pitcher"
RAIZ = "oldstories:hanging_root"
MUSGO = "oldstories:hanging_moss"
COGUMELO = "oldstories:shelf_fungus"

# id -> {propriedade: quantos valores, começando do 0}; todas ficam no chão, viradas para um dos quatro lados
NO_CHAO = {
    "oldstories:ground_pitcher": {"look": 3},
    "oldstories:giant_fiddlehead": {"look": 3},
    "oldstories:healer_herb": {"stage": 3},
    FLOR_DAGUA: {"look": 4},
    "oldstories:marsh_tussock": {},
    "oldstories:river_pebbles": {"look": 5},
    "oldstories:driftwood": {"look": 4},
}
COLUNAS = (CORTINA, CORDA, RAIZ, MUSGO, JUNCO, "oldstories:glowing_waterweed")
MOLHAM = (RAIZ, JUNCO)                                     # as que têm waterlogged
SOBRE_AGUA = ("minecraft:lily_pad", FLOR_DAGUA)            # boiam: o bloco acima da água
ACEITAS = (*NO_CHAO, JUNCO)                                # o que o chão sabe pôr


def nome_de(txt: str) -> str:
    return txt.partition("[")[0]


def _sorte(x: int, z: int, sal: int) -> int:
    """Inteiro estável por posição."""
    from .chao import branco
    return int(float(branco(int(x), int(z), 40111 + sal)) * (1 << 20))


def no_chao(txt: str, x: int, z: int) -> State:
    """O estado de uma planta de `NO_CHAO` na posição (x, z) do mundo."""
    nome, _, props = txt.partition("[")
    p = {"face": "floor", "facing": LADOS[_sorte(x, z, 1) % 4]}
    p.update({k: _sorte(x, z, 2) % n for k, n in NO_CHAO[nome].items()})
    p.update(q.split("=") for q in props.rstrip("]").split(",") if q)
    return State.of(nome, **p)


def coluna(nome: str, y0: int, n: int, agua: int | None = None) -> list[tuple[int, State]]:
    """n blocos de uma peça em coluna, de y0 para cima; `agua`: o bloco de água de cima (o que fica nela é molhado)."""
    out = []
    for k in range(n):
        p = {"part": "single" if n == 1 else "base" if k == 0 else "top" if k == n - 1 else "middle"}
        if nome in MOLHAM:
            p["waterlogged"] = agua is not None and y0 + k <= agua
        out.append((y0 + k, State.of(nome, **p)))
    return out


def ligar_colunas(blocos: dict) -> None:
    """Acerta a parte de cada peça em coluna pelo vizinho de cima e de baixo (o jogo não refaz ao colar o template)."""
    for (x, y, z), s in list(blocos.items()):
        if s.name in COLUNAS:
            cima, baixo = (getattr(blocos.get((x, y + d, z)), "name", None) == s.name for d in (1, -1))
            n = blocos.get((x, y - 1, z))
            preso = s.name == CORDA and n is not None and n.get("face") == "ceiling"        # a corda de um bloco só vai até o que pende
            blocos[(x, y, z)] = s.with_(part="middle" if cima and baixo else "base" if cima or preso and not baixo else "top" if baixo else "single")


# as nove peças do lótus gigante, um bloco acima da folha: (dx, dz, facing, look)
LOTUS_PARTES = ((0, 0, "north", 0),
                (0, -2, "north", 1), (2, 0, "east", 1), (0, 2, "south", 1), (-2, 0, "west", 1),
                (-1, -1, "north", 2), (1, -1, "east", 2), (1, 1, "south", 2), (-1, 1, "west", 2))


def lotus_em_volta(p: tuple, s: State) -> list[tuple[tuple, dict]]:
    """As outras oito peças da flor a que esta pertence: [(posição, propriedades)]."""
    x, y, z = p
    eu = next(((dx, dz) for dx, dz, f, k in LOTUS_PARTES if str(k) == s.get("look") and (k == 0 or f == s.get("facing"))), (0, 0))
    return [((x + dx - eu[0], y, z + dz - eu[1]), {"name": LOTUS, "look": str(k)}) for dx, dz, _, k in LOTUS_PARTES if (dx, dz) != eu]


def folha_gigante(raio: float, corte: float | None) -> dict:
    """{(x, z): State} de uma folha de nenúfar gigante; corte em graus (0 = leste, 90 = sul)."""
    if str(ART) not in sys.path:
        sys.path.append(str(ART))
    from forge.block.pad import layout
    cel = layout(raio, corte)
    return {(x, z): State.of(FOLHA, vein=v, **{n: (x + dx, z + dz) in cel for n, dx, dz in VIZ}) for (x, z), v in cel.items()}
