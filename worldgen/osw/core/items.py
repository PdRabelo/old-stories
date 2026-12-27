"""Itens vetoriais do pacote de mundo. O JSON de cada um é o contrato com o Java.

Convenção de altura em todo o pacote: "y" é a altura do bloco sólido do topo (o chão).
Nível de água ("level") é a altura do bloco de água mais alto.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Lake:
    id: str
    level: int
    depth: int
    polygon: list[tuple[float, float]]
    bed: str = "minecraft:gravel"
    fluid: str = "minecraft:water"      # W7: "minecraft:lava" para lago de lava (cratera)

    def bbox(self, margin=0.0):
        xs = [p[0] for p in self.polygon]
        zs = [p[1] for p in self.polygon]
        return min(xs) - margin, min(zs) - margin, max(xs) + margin, max(zs) + margin

    def to_json(self):
        j = {"id": self.id, "level": self.level, "depth": self.depth, "bed": self.bed,
             "polygon": [[x, z] for x, z in self.polygon]}
        if self.fluid != "minecraft:water":
            j["fluid"] = self.fluid
        return j


@dataclass
class River:
    """points = [(x, level, z), ...]. O nível do segmento i é o nível do ponto i: a água anda em
    patamares e cada mudança de nível vira cachoeira."""
    id: str
    width: float
    depth: float
    points: list[tuple[float, int, float]]
    bed: str = "minecraft:gravel"

    def xz(self):
        return [(p[0], p[2]) for p in self.points]

    def bbox(self, margin=0.0):
        xs = [p[0] for p in self.points]
        zs = [p[2] for p in self.points]
        m = self.width / 2 + margin
        return min(xs) - m, min(zs) - m, max(xs) + m, max(zs) + m

    def to_json(self):
        return {"id": self.id, "width": self.width, "depth": self.depth, "bed": self.bed,
                "points": [[x, lv, z] for x, lv, z in self.points]}


@dataclass
class Pad:
    """Terreno aplainado em y (chão) dentro de box, misturando com o terreno em volta por `blend` blocos."""
    id: str
    box: tuple[int, int, int, int]
    y: int
    blend: int = 6

    def bbox(self, margin=0.0):
        x0, z0, x1, z1 = self.box
        m = self.blend + margin
        return x0 - m, z0 - m, x1 + 1 + m, z1 + 1 + m

    def to_json(self):
        return {"id": self.id, "box": list(self.box), "y": self.y, "blend": self.blend}


ROAD_KINDS = ("ground", "bridge", "tunnel")


@dataclass
class Road:
    """points = [(x, y, z), ...] com y do piso (pode ser fracionário; o jogo arredonda).
    kinds[i] é o tipo do segmento i: "ground" (corta e aterra o terreno), "bridge" (tabuleiro, não mexe
    no terreno) ou "tunnel" (escava por dentro do terreno, não mexe na superfície)."""
    id: str
    width: float
    points: list[tuple[float, float, float]]
    kinds: list[str]
    blocks: dict
    cls: str = ""

    @property
    def bridge(self):
        return [k == "bridge" for k in self.kinds]

    def bbox(self, margin=0.0):
        xs = [p[0] for p in self.points]
        zs = [p[2] for p in self.points]
        m = self.width / 2 + margin
        return min(xs) - m, min(zs) - m, max(xs) + m, max(zs) + m

    def to_json(self):
        return {"id": self.id, "width": self.width, "class": self.cls,
                "points": [[x, y, z] for x, y, z in self.points],
                "kinds": self.kinds, "blocks": self.blocks}


@dataclass
class Piece:
    """Um template .nbt colocado com o canto mínimo em pos. Sem rotação: a ferramenta já exporta girado.
    reserve=False deixa a vegetação nascer em volta (árvores gigantes, por exemplo)."""
    id: str
    template: str
    pos: tuple[int, int, int]
    size: tuple[int, int, int]
    reserve: bool = True
    manual: bool = False        # camada manual (mesa recolher): entra por último e com entidades

    def bbox(self, margin=0.0):
        x, _, z = self.pos
        return x - margin, z - margin, x + self.size[0] + margin, z + self.size[2] + margin

    def to_json(self):
        j = {"id": self.id, "template": self.template, "pos": list(self.pos), "size": list(self.size)}
        if not self.reserve:
            j["reserve"] = False
        if self.manual:
            j["manual"] = True
        return j


@dataclass
class Chamber:
    """Câmara de caverna: elipsoide com piso plano. floor = y do bloco do chão; rough = amplitude (blocos)
    do relevo do teto. Conta exata em osw/core/cavemodel.py."""
    id: str
    center: tuple[float, float, float]
    radius: tuple[float, float, float]
    floor: int
    rough: float = 0.0

    def bbox(self, margin=0.0):
        cx, _, cz = self.center
        rx, _, rz = self.radius
        return cx - rx - margin, cz - rz - margin, cx + rx + margin, cz + rz + margin

    def to_json(self):
        return {"id": self.id, "center": list(self.center), "radius": list(self.radius), "floor": self.floor,
                "rough": self.rough}


@dataclass
class Tunnel:
    """Túnel escavado: polilinha 3D (y do piso, arredondado como na estrada), largura do vão e altura livre
    no eixo; `side` = altura da parede reta antes do arco. Conta exata em osw/core/cavemodel.py."""
    id: str
    width: float
    height: int
    points: list[tuple[float, float, float]]
    side: int = 3

    def bbox(self, margin=0.0):
        xs = [p[0] for p in self.points]
        zs = [p[2] for p in self.points]
        m = self.width / 2 + margin
        return min(xs) - m, min(zs) - m, max(xs) + m, max(zs) + m

    def to_json(self):
        return {"id": self.id, "width": self.width, "height": self.height, "side": self.side,
                "points": [[x, y, z] for x, y, z in self.points]}


@dataclass
class Npc:
    """NPC fixo criado na geração do chunk que contém pos (x, y, z do pé)."""
    npc: str
    pos: tuple[float, float, float]
    yaw: float = 0.0
    piece: str = ""

    def bbox(self, margin=0.0):
        return self.pos[0], self.pos[2], self.pos[0], self.pos[2]

    def to_json(self):
        return {"npc": self.npc, "pos": list(self.pos), "yaw": self.yaw, "piece": self.piece}


@dataclass
class Patch:
    """Altura em resolução de bloco (mesma codificação do raster) + alfa 0..255 de mistura."""
    id: str
    x0: int
    z0: int
    heights: object  # np.ndarray float64 [d, w], já quantizado
    alpha: object    # np.ndarray uint8 [d, w]

    @property
    def w(self):
        return self.heights.shape[1]

    @property
    def d(self):
        return self.heights.shape[0]

    def bbox(self, margin=0.0):
        return self.x0 - margin, self.z0 - margin, self.x0 + self.w + margin, self.z0 + self.d + margin


@dataclass
class Abyss:
    """W7: abismo até o fundo do mundo. Dentro do polígono o chão despenca até abaixo de min_y em `edge`
    blocos (conta exata em heightmodel.py, passo 3b). O polígono já vem com a borda irregular."""
    id: str
    polygon: list[tuple[float, float]]
    edge: float = 4.0

    def bbox(self, margin=0.0):
        xs = [p[0] for p in self.polygon]
        zs = [p[1] for p in self.polygon]
        return min(xs) - margin, min(zs) - margin, max(xs) + margin, max(zs) + margin

    def to_json(self):
        return {"id": self.id, "edge": self.edge, "polygon": [[x, z] for x, z in self.polygon]}


@dataclass
class Island:
    """W7: ilha voadora. Topo quase plano em `top` (com domo e relevo de ruído), fundo em cone até `depth`
    abaixo do topo no centro. Conta exata em osw/core/skymodel.py."""
    id: str
    center: tuple[float, float]
    radius: tuple[float, float]
    top: float
    depth: float
    dome: float = 0.0
    rough: float = 0.0
    under: float = 0.0

    def bbox(self, margin=0.0):
        cx, cz = self.center
        rx, rz = self.radius
        return cx - rx - margin, cz - rz - margin, cx + rx + margin, cz + rz + margin

    def to_json(self):
        return {"id": self.id, "center": list(self.center), "radius": list(self.radius), "top": self.top,
                "depth": self.depth, "dome": self.dome, "rough": self.rough, "under": self.under}


@dataclass
class WorldItems:
    lakes: list[Lake] = field(default_factory=list)
    rivers: list[River] = field(default_factory=list)
    pads: list[Pad] = field(default_factory=list)
    roads: list[Road] = field(default_factory=list)
    pieces: list[Piece] = field(default_factory=list)
    patches: list[Patch] = field(default_factory=list)
    reserved: list[tuple[int, int, int, int]] = field(default_factory=list)
    chambers: list[Chamber] = field(default_factory=list)
    tunnels: list[Tunnel] = field(default_factory=list)
    npcs: list[Npc] = field(default_factory=list)
    abysses: list[Abyss] = field(default_factory=list)
    islands: list[Island] = field(default_factory=list)
