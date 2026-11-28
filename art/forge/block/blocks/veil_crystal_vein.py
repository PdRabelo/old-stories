"""Veio de cristal do Véu: a rocha das minas das montanhas com o cristal ainda preso nela."""
from forge.block.core import Tile

META = dict(name="Veio de cristal do Véu", name_en="Veil crystal vein", kind="cube_all",
            sound="stone", light=6,
            desc="Rocha das minas profundas com cristal do Véu preso. Acende de leve o próprio bloco.")


def build():
    t = Tile("veil_crystal_vein")
    c = t.c
    # Rocha de fundo: placas de Worley, cada uma com seu tom (pedra rachada, não ruído solto).
    labels, _ = c.cells(count=5, seed=3)
    t.patches(labels, "hijk", level=0.8, bevel=0.5, tone=0.28, grain=0.0, seed=5, inner=0.45)
    t.speckle(0.03, -1, seed=11)
    # Cristais: poucos cachos pequenos, como o minério do jogo. O cacho do canto atravessa a borda
    # (por isso é desenhado com forma periódica) e casa com o bloco do lado.
    clusters = (((4.0, 5.0), 2.0), ((11.5, 10.5), 1.8), ((14.5, 2.5), 1.4), ((7.0, 13.5), 1.2))
    for (cx, cy), r in clusters:
        core = c.ellipse((cx, cy), (r, r * 0.8))
        spikes = (c.capsule((cx - r * 0.6, cy - r * 0.9), (cx - r * 0.2, cy + r * 0.3), 0.5)
                  | c.capsule((cx + r * 0.7, cy - r * 0.5), (cx + r * 0.1, cy + r * 0.4), 0.5))
        t.blob(core | spikes, "tuvw", level=0.5, profile="round", depth=1.6, relief=1.1,
               shine=("w", 1), edge="h")
    return {"all": t}
