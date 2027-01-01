"""Assentar uma obra grande no morro de verdade (docs/MESA_OBRA.md, "Encravar").

Uma obra com terreno próprio (`Obra.leva_terreno`: o lago da abadia, o vale da ponte) não cabe num campo plano nem pode terminar num corte
reto. Aqui ela vai para o chão natural: o miolo é o que a obra desenhou, e em volta dele uma faixa leva a altura da obra até a altura do
morro, contada da beira do que foi construído (a faixa tem o contorno da obra, não um círculo). O que o morro tinha no caminho sai.

    esquecer(mundo, caixa)                  antes de ligar o servidor: os chunks da caixa nascem de novo, e o chão volta ao natural
    nat = Natural.ler(mundo, caixa)         o chão que o jogo gerou ali
    blocos = encravar(o, nat, em, y0)       {(x, y, z) de mundo: State}, com o ar que limpa
    vazou(mundo, blocos, caixa)             depois de assentar: a água que saiu do lugar
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from osw.build.template import State, Template
from osw.core.anvil import ler_chunk

AR = State("minecraft:air")
PLANTA = ("_leaves", "_log", "_sapling", "_mushroom", "_tulip", "vine", "fern", "short_grass", "tall_grass", "_bush", "cactus", "bamboo", "sugar_cane",
          "poppy", "dandelion", "azure_bluet", "cornflower", "oxeye_daisy", "allium", "blue_orchid", "lily_of_the_valley", "sunflower", "lilac", "peony",
          "snow", "lily_pad", "pink_petals", "_block_mushroom", "pumpkin", "melon")
FAIXA = 20                                  # blocos entre a beira da obra e o morro intocado
Caixa = tuple[int, int, int, int]           # x0, z0, x1, z1 (mundo, inclusive)


def e_planta(nome: str) -> bool:
    n = nome.split(":")[1]
    return n.endswith(PLANTA) or nome.startswith("oldstories:") and n.endswith(("_tussock", "_petals"))


def esquecer(mundo: Path, caixa: Caixa) -> int:
    """Apaga da cópia os chunks que tocam a caixa: o jogo gera de novo. Só zera a entrada no índice do arquivo de região."""
    x0, z0, x1, z1 = caixa
    n = 0
    for sub in ("region", "entities", "poi"):
        for cx in range(x0 >> 4, (x1 >> 4) + 1):
            for cz in range(z0 >> 4, (z1 >> 4) + 1):
                arq = Path(mundo) / sub / f"r.{cx >> 5}.{cz >> 5}.mca"
                if not arq.exists() or arq.stat().st_size < 8192:
                    continue
                with open(arq, "r+b") as f:
                    f.seek(4 * ((cx & 31) + (cz & 31) * 32))
                    f.write(b"\0\0\0\0")
                n += 1
    return n


@dataclass
class Natural:
    """O chão que o jogo gerou: por coluna, o y do bloco de cima, o nome dele, e o que há acima (planta, neve, galho)."""
    x0: int
    z0: int
    topo: np.ndarray                        # [z, x]
    pele: dict[tuple[int, int], State]
    acima: dict[tuple[int, int], list[int]]

    @classmethod
    def ler(cls, mundo: Path, caixa: Caixa) -> "Natural":
        x0, z0, x1, z1 = caixa
        topo = np.full((z1 - z0 + 1, x1 - x0 + 1), -999, int)
        pele, acima = {}, {}
        for cx in range(x0 >> 4, (x1 >> 4) + 1):
            for cz in range(z0 >> 4, (z1 >> 4) + 1):
                c = ler_chunk(mundo, cx, cz)
                if c is None:
                    raise ValueError(f"o chunk ({cx}, {cz}) ainda não foi gerado")
                mole = np.array([s.name == "minecraft:air" or s.name == "minecraft:cave_air" or e_planta(s.name) for s in c.paleta])
                vazio = np.array([s.name == "minecraft:air" for s in c.paleta])
                duro, cheio = ~mole[c.blocos], ~vazio[c.blocos]
                alto = c.blocos.shape[0]
                h = alto - 1 - np.argmax(duro[::-1], 0)
                for z in range(16):
                    for x in range(16):
                        wx, wz = cx * 16 + x, cz * 16 + z
                        if x0 <= wx <= x1 and z0 <= wz <= z1:
                            k = int(h[z, x])
                            topo[wz - z0, wx - x0] = c.y0 + k
                            pele[wx, wz] = c.paleta[c.blocos[k, z, x]]
                            so = np.nonzero(cheio[k + 1:, z, x])[0]
                            if len(so):
                                acima[wx, wz] = [c.y0 + k + 1 + int(i) for i in so]
        return cls(x0, z0, topo, pele, acima)

    def em(self, x: int, z: int) -> int:
        return int(self.topo[z - self.z0, x - self.x0])


def miolo(o, margem: int = 3) -> set[tuple[int, int]]:
    """As colunas que são da obra: onde ela pôs bloco ou tem água, e mais `margem` em volta."""
    postas = {(x, z) for x, _, z in o.b} | {(x, z) for (x, _, z), s in o.terreno.items() if s.name == "minecraft:water"}
    return {(x + i, z + j) for x, z in postas for i in range(-margem, margem + 1) for j in range(-margem, margem + 1)}


def distancias(dentro: set[tuple[int, int]], ate: float) -> dict[tuple[int, int], float]:
    """Para cada coluna de fora, a distância até o miolo (em passos retos e diagonais), até `ate`."""
    d = {c: 0.0 for c in dentro}
    frente = [c for c in dentro if any((c[0] + i, c[1] + j) not in dentro for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    while frente:
        nova = {}
        for x, z in frente:
            for i, j, p in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
                c, v = (x + i, z + j), d[x, z] + p
                if v <= ate and v < d.get(c, 1e9):
                    d[c] = nova[c] = v
        frente = list(nova)
    return d


def caixa_de(o, em: tuple[int, int], faixa: int = FAIXA) -> Caixa:
    m = miolo(o)
    xs, zs = [c[0] for c in m], [c[1] for c in m]
    return em[0] + min(xs) - faixa - 1, em[1] + min(zs) - faixa - 1, em[0] + max(xs) + faixa + 1, em[1] + max(zs) + faixa + 1


def encravar(o, nat: Natural, em: tuple[int, int], y0: int, faixa: int = FAIXA) -> dict[tuple[int, int, int], State]:
    """Os blocos de mundo da obra com a origem em (em[0], y0, em[1]), o chão em volta levado até o morro, e o ar que limpa o que sobrou dele."""
    ex, ez = em
    nucleo = miolo(o)
    d = distancias(nucleo, faixa)
    b: dict[tuple[int, int, int], State] = {}
    for fonte in (o.terreno, o.b):
        for (x, y, z), s in fonte.items():
            if (x, z) in nucleo:
                b[x + ex, y + y0, z + ez] = s
    fundo: dict[tuple[int, int], int] = {}
    for x, y, z in b:
        if y < fundo.get((x, z), 10 ** 6):
            fundo[x, z] = y
    terra = State("minecraft:dirt")
    # a altura da faixa, alisada antes de arredondar: sem isso o ruído dos dois chãos vira um degrau a cada bloco
    bruta = {}
    for (x, z), k in d.items():
        s = min(1.0, k / faixa)
        s = s * s * (3 - 2 * s)
        bruta[x, z] = (o.chao.get((x, z), o.campo) + y0) * (1 - s) + nat.em(x + ex, z + ez) * s if k else max(o.chao.get((x, z), o.campo), o.campo) + y0
    lisa = {}
    for (x, z), k in d.items():
        if k:
            perto = [bruta.get((x + i, z + j)) for i in range(-3, 4) for j in range(-3, 4)]
            perto = [v if v is not None else nat.em(x + ex, z + ez) for v in perto]
            media, borda = sum(perto) / len(perto), max(0.0, 1 - (faixa - k) / 4)       # na beira de fora manda o morro
            lisa[x, z] = round(media * (1 - borda) + nat.em(x + ex, z + ez) * borda)
    _sem_covas(lisa, lambda c: o.chao.get(c, o.campo) + y0 if c in nucleo else nat.em(c[0] + ex, c[1] + ez))
    for (x, z), k in d.items():
        wx, wz = x + ex, z + ez
        n = nat.em(wx, wz)
        if k == 0:
            base = fundo.get((wx, wz))
            if base is None:                                          # coluna da margem sem nada da obra: o chão dela na altura da obra
                base = chao = o.chao.get((x, z), o.campo) + y0
                b[wx, chao, wz] = nat.pele[wx, wz]
            for y in range(n + 1, base):                              # o morro não chega até o fundo da obra
                b[wx, y, wz] = State("minecraft:stone")
            for y in [*range(base, n + 1), *nat.acima.get((wx, wz), ())]:
                b.setdefault((wx, y, wz), AR)
            continue
        alvo = lisa[x, z]
        if alvo == n:
            continue
        pele = nat.pele[wx, wz]
        for y in range(min(n, alvo) - 2, alvo):
            b[wx, y, wz] = terra
        b[wx, alvo, wz] = pele if pele.name.endswith(("grass_block", "podzol", "sand", "gravel", "coarse_dirt")) else State("minecraft:grass_block", (("snowy", "false"),))
        for y in [*range(alvo + 1, n + 1), *nat.acima.get((wx, wz), ())]:
            b[wx, y, wz] = AR
    return b


def _sem_covas(lisa: dict, vizinho, voltas=6):
    """Cova e calombo de uma ou duas colunas são sobra do arredondamento, não relevo: a coluna cercada em três lados vai para a altura deles."""
    for _ in range(voltas):
        mudou = {}
        for (x, z), h in lisa.items():
            v = sorted(lisa.get(c, None) if c in lisa else vizinho(c) for c in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)))
            if v[1] > h:
                mudou[x, z] = v[1]
            elif v[2] < h:
                mudou[x, z] = v[2]
        if not mudou:
            return
        lisa.update(mudou)


def fatias(blocos: dict[tuple[int, int, int], State], largura: int = 32) -> list[tuple[tuple[int, int, int], Template]]:
    """Os templates que o /place assenta, em tiras de `largura` por x: [(canto de mundo, template)]. Uma obra inteira num template só para o
    servidor por segundos demais."""
    tiras: dict[int, Template] = {}
    for p, s in blocos.items():
        tiras.setdefault(p[0] // largura, Template()).blocks[p] = s
    return [(t.bounds()[0], t) for _, t in sorted(tiras.items())]


def vazou(mundo: Path, blocos: dict[tuple[int, int, int], State], caixa: Caixa) -> list[tuple[int, int, int]]:
    """A água que está no mundo e não está na obra: a bica que escorreu, o lago que achou um buraco."""
    x0, z0, x1, z1 = caixa
    molhado = {p for p, s in blocos.items() if s.name == "minecraft:water" or dict(s.props).get("waterlogged") == "true"}
    fora = []
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            c = ler_chunk(mundo, cx, cz)
            agua = [i for i, s in enumerate(c.paleta) if s.name == "minecraft:water"] if c else []
            if agua:
                for k, z, x in zip(*np.nonzero(np.isin(c.blocos, agua))):
                    p = (cx * 16 + int(x), c.y0 + int(k), cz * 16 + int(z))
                    if p not in molhado and x0 <= p[0] <= x1 and z0 <= p[2] <= z1:
                        fora.append(p)
    return fora
