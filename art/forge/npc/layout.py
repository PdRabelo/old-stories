"""Layout da skin de jogador (64x64) e a geometria do humanoide para o renderizador offline.

O NPC do mod é desenhado com o modelo de jogador do jogo, então a textura é uma skin normal:
64x64, uma caixa por parte, cada caixa desdobrada no mesmo "box UV" que o Blockbench e o GeckoLib
usam. Camada de dentro (pele e roupa) e camada de fora (chapéu, jaqueta, mangas, calça) por parte.

Mapa de uma caixa em (u, v) com tamanho (w, h, d):

    direita (u, v+d, d, h)   frente (u+d, v+d, w, h)   esquerda (u+d+w, v+d, d, h)   costas (u+2d+w, v+d, w, h)
    topo    (u+d, v, w, d)   baixo  (u+d+w, v, w, d)

"direita" e "esquerda" são do ponto de vista do NPC (como no jogo). Esse mapa é o mesmo que o
`forge.render` usa para desenhar, e bate com a skin do jogador do Minecraft (a face fica em 8,8).
"""
from __future__ import annotations

FACES = ("right", "front", "left", "back", "top", "bottom")


class Box:
    def __init__(self, name, uv, size, origin, pivot, parent=None, overlay_of=None, inflate=0.0):
        self.name = name
        self.uv = uv
        self.size = size          # (largura, altura, profundidade) em pixels de modelo
        self.origin = origin      # canto mínimo, espaço do arquivo (bedrock)
        self.pivot = pivot
        self.parent = parent
        self.overlay_of = overlay_of
        self.inflate = inflate

    def rects(self):
        """{face: (x, y, largura, altura)} na textura."""
        u, v = self.uv
        w, h, d = self.size
        return {"right": (u, v + d, d, h),
                "front": (u + d, v + d, w, h),
                "left": (u + d + w, v + d, d, h),
                "back": (u + d + w + d, v + d, w, h),
                "top": (u + d, v, w, d),
                "bottom": (u + d + w, v, w, d)}


# Modelo do jogador (largo), em pixels de modelo, com os pés no y 0 e o topo da cabeça no 32.
BOXES = [
    Box("head", (0, 0), (8, 8, 8), (-4, 24, -4), (0, 24, 0)),
    Box("hat", (32, 0), (8, 8, 8), (-4, 24, -4), (0, 24, 0), overlay_of="head", inflate=0.5),
    Box("body", (16, 16), (8, 12, 4), (-4, 12, -2), (0, 24, 0)),
    Box("jacket", (16, 32), (8, 12, 4), (-4, 12, -2), (0, 24, 0), overlay_of="body", inflate=0.25),
    Box("right_arm", (40, 16), (4, 12, 4), (-8, 12, -2), (-5, 22, 0)),
    Box("right_sleeve", (40, 32), (4, 12, 4), (-8, 12, -2), (-5, 22, 0), overlay_of="right_arm", inflate=0.25),
    Box("left_arm", (32, 48), (4, 12, 4), (4, 12, -2), (5, 22, 0)),
    Box("left_sleeve", (48, 48), (4, 12, 4), (4, 12, -2), (5, 22, 0), overlay_of="left_arm", inflate=0.25),
    Box("right_leg", (0, 16), (4, 12, 4), (-3.9, 0, -2), (-1.9, 12, 0)),
    Box("right_pants", (0, 32), (4, 12, 4), (-3.9, 0, -2), (-1.9, 12, 0), overlay_of="right_leg", inflate=0.25),
    Box("left_leg", (16, 48), (4, 12, 4), (-0.1, 0, -2), (1.9, 12, 0)),
    Box("left_pants", (0, 48), (4, 12, 4), (-0.1, 0, -2), (1.9, 12, 0), overlay_of="left_leg", inflate=0.25),
]

BY_NAME = {b.name: b for b in BOXES}
BASE = [b.name for b in BOXES if b.overlay_of is None]
OVERLAY = [b.name for b in BOXES if b.overlay_of is not None]

# Apelidos usados nos arquivos de NPC.
GROUPS = {
    "all": BASE,
    "overlay": OVERLAY,
    "arms": ["right_arm", "left_arm"],
    "legs": ["right_leg", "left_leg"],
    "sleeves": ["right_sleeve", "left_sleeve"],
    "pants": ["right_pants", "left_pants"],
    "skin": ["head", "right_arm", "left_arm"],
    "torso": ["body", "right_arm", "left_arm"],
}

FACE_GROUPS = {
    "all": FACES,
    "sides": ("right", "front", "left", "back"),
    "cap": ("top",),
    "front": ("front",),
}


def geo(name="player"):
    """Geometria no formato que o `forge.render` lê (mesma convenção dos mobs da forja)."""
    bones = []
    for b in BOXES:
        # A camada de fora é filha da parte dela, então a pose só precisa ser dada na parte de dentro.
        parent = b.overlay_of
        bone = {"name": b.name, "pivot": list(b.pivot),
                "cubes": [{"origin": list(b.origin), "size": list(b.size), "uv": list(b.uv),
                           "inflate": b.inflate}]}
        if parent:
            bone["parent"] = parent
        bones.append(bone)
    return {"minecraft:geometry": [{"description": {"identifier": f"geometry.{name}",
                                                    "texture_width": 64, "texture_height": 64},
                                    "bones": bones}]}


# Poses de conferência: rotação (x, y, z) em graus no espaço do arquivo, como o render.py espera.
POSES = {
    "parado": {"right_arm": ((3, 0, 2), (0, 0, 0), (1, 1, 1)),
               "left_arm": ((-3, 0, -2), (0, 0, 0), (1, 1, 1))},
    "conversa": {"right_arm": ((-35, 0, 8), (0, 0, 0), (1, 1, 1)),
                 "left_arm": ((10, 0, -5), (0, 0, 0), (1, 1, 1)),
                 "head": ((-5, 12, 0), (0, 0, 0), (1, 1, 1))},
}
