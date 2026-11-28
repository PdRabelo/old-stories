"""Afloramento de ferro (ponto de coleta, lote B): rocha saliente com faixas oxidadas e pepitas de metal
presas nela. Colhido, some por inteiro e renasce cheio em outro lugar dentro do raio da âncora.

Grande o bastante para ter colisão (o jogador não atravessa)."""
from forge.color import shade
from forge.elements import _h, nugget, rock_base, surface

META = dict(name="Afloramento de ferro", name_en="Iron outcrop", kind="node", sound="stone",
            light=0, stages=1, arrangements=2, collision=True, sparkle="minecraft:electric_spark",
            harvest=dict(tool="#oldstories:harvest_tools/pickaxe", tier=1, channel_ticks=60, xp=3,
                         profession="oldstories:mining", profession_xp=20,
                         gathering=dict(min_level=1, purity=True),
                         sound="minecraft:block.stone.break", fx="oldstories:iron_outcrop_harvest",
                         respawn=dict(radius=12, delay=(8000, 12000), faces=["floor", "wall"],
                                      hosts=["#minecraft:base_stone_overworld", "oldstories:stained_rock"])),
            loot=[dict(item="minecraft:raw_iron", count=(1, 3))],
            desc="Rocha com ferro aflorando, manchada de ferrugem. Coleta com picareta.")

ROCHA = [(34, 32, 36), (56, 52, 56), (84, 78, 80), (116, 110, 108), (150, 144, 138)]
FERRUGEM = [(52, 26, 18), (92, 44, 24), (138, 70, 34), (176, 104, 54), (204, 146, 92)]
FERRO = [(40, 42, 50), (70, 74, 84), (112, 116, 126), (166, 170, 178), (222, 224, 228)]

# pepitas por arranjo: (x, y em cima da rocha, z, tamanho)
NUGGETS = (((-2.0, 5.0, -1.0, 2.5), (3.0, 3.5, 2.5, 2.0), (-4.5, 2.5, 3.0, 1.5), (1.5, 6.0, -3.0, 1.5)),
           ((1.0, 5.5, 0.5, 2.5), (-3.5, 3.5, -2.5, 2.0), (4.0, 3.0, -1.5, 1.5)))


def _rust_bands(c, f, lab):
    """Faixas oxidadas horizontais, onduladas, na rocha (escorrem da pepita para baixo)."""
    y = c["wy"]
    band = (0.5 + 0.5 * __import__("numpy").sin(y * 1.9 + c["wx"] * 0.6 + c["wz"] * 0.4)) > 0.78
    out = lab.copy()
    out[band] = shade(out[band], -0.05)
    return out


def arrangements(m, stage, index):
    rock = surface("stone", ROCHA, clusters=0.25, post=_rust_bands)
    rust = surface("stone", FERRUGEM, clusters=0.3)
    rock_base(m, "root", "rock", (0.0, 0.0, 0.0), 7.0, 6.0, rock, count=6, seed=index * 13 + 3)
    # saem pelos lados da rocha (por dentro ficariam escondidas)
    for i in range(2):
        side = -1 if i == 0 else 1
        x = round(side * (4.5 + 1.0 * _h(index, i, seed=5)) * 2) / 2
        z = round((-3.0 + 6.0 * _h(index, i, seed=6)) * 2) / 2
        m.box("root", f"rust{i}", (x - 1.5, 0, z - 1.5), (x + 1.5, 4.0 - i, z + 1.5), rust)
    metal = surface("metal", FERRO, band=0.5, band_width=0.4)
    for i, (x, y, z, s) in enumerate(NUGGETS[index]):
        nugget(m, "root", f"n{i}", (x, y, z), s, metal, tags=())
