"""Drusa do Véu (ponto de coleta, lote B): cacho de cristais do Véu brotando da rocha da caverna.

Forma (terceira versão, 2026-11-25). A primeira parecia um foguete (cristal alto no centro, ponta em degraus
simétricos); a segunda, uma mamadeira (corpo quadrado e liso, ponta clara redonda, e no escuro o corpo apagava
e sobrava só a ponta). Agora:
  - seção CHANFRADA: dois prismas cruzados (largo×fino e fino×largo), que giram juntos no mesmo eixo, então
    valem para cristal inclinado (o 45° em Y não dá junto com inclinação);
  - corpo em dois GOMOS: o de cima mais fino e deslocado para fora, uma quebra que tira a cara de tubo;
  - ponta em três degraus que afinam e escorregam para fora (bisel), sem ficar redonda;
  - cacho em leque com alturas desencontradas e LASCAS pequenas em volta da base;
  - luz: o corpo tem luz parcial (some menos no escuro e ainda tem sombra), a ponta acende inteira.
Tem colisão (o jogador não atravessa). Colhida, some e renasce em volta da âncora (node.py)."""
from forge.elements import _h, rock_base, surface

META = dict(name="Drusa do Véu", name_en="Veil druse", kind="node", sound="crystal",
            light=6, stages=1, arrangements=3, weights=[2, 2, 1], collision=True,
            sparkle="minecraft:glow",
            harvest=dict(tool="#oldstories:harvest_tools/pickaxe", tier=1, channel_ticks=40, xp=2,
                         sound="minecraft:block.amethyst_cluster.break", fx="oldstories:veil_druse_harvest",
                         respawn=dict(radius=10, delay=(6000, 9000), faces=["floor", "wall", "ceiling"],
                                      hosts=["#minecraft:base_stone_overworld", "oldstories:veil_vein_rock",
                                             "oldstories:stained_rock"],
                                      vein="oldstories:veil_vein_rock", vein_radius=6, seen_range=20)),
            loot=[dict(item="oldstories:veil_crystal_ore", count=(1, 2)),
                  dict(item="oldstories:veil_crystal_ore", chance=0.25)],
            desc="Cristais do Véu nascendo da rocha das cavernas. Coleta com picareta.")

CRISTAL = [(18, 52, 70), (34, 100, 118), (64, 160, 168), (132, 222, 210), (222, 252, 246)]
LASCA = [(24, 60, 74), (44, 112, 124), (88, 176, 176), (160, 226, 214)]
ROCHA = [(28, 26, 36), (46, 44, 56), (68, 66, 80), (96, 94, 108), (126, 124, 138)]
BODY_LIGHT = "light:9"

# (x, z, comprimento, largura, inclinação). ("z", +a) puxa a ponta para -X, ("z", -a) para +X,
# ("x", +a) para +Z (frente), ("x", -a) para -Z (trás); None = em pé.
LAYOUT = (
    ((-1.5, 0.5, 9.0, 3.0, ("z", 22.5)), (2.0, -1.5, 7.5, 2.5, ("x", -22.5)), (3.0, 2.5, 6.0, 2.5, ("z", -45.0)),
     (-3.5, 3.5, 5.0, 2.0, ("x", 45.0)), (0.5, 3.0, 3.5, 1.5, None), (-4.5, -3.0, 4.0, 2.0, ("z", 45.0))),
    ((0.5, -0.5, 8.5, 3.0, None), (-2.5, 1.0, 7.0, 2.5, ("z", 45.0)), (3.5, 2.0, 6.0, 2.5, ("x", 22.5)),
     (-1.0, -4.0, 5.5, 2.0, ("x", -45.0)), (4.5, -3.0, 3.5, 1.5, ("z", -22.5)), (-1.5, 4.0, 3.0, 1.5, ("x", 45.0))),
    ((0.0, 1.0, 9.5, 3.0, ("x", -22.5)), (-3.5, -1.0, 6.5, 2.5, ("z", 22.5)), (3.5, -2.0, 6.5, 2.5, ("z", -22.5)),
     (2.5, 4.0, 4.0, 2.0, ("x", 45.0)), (-3.0, 4.0, 3.0, 1.5, None), (1.0, -4.5, 3.5, 1.5, ("x", -45.0))),
)
# lascas em volta da base (x, z, comprimento, inclinação)
CHIPS = (((5.5, -0.5, 2.0, ("z", -45.0)), (-1.0, -5.0, 1.5, ("x", -45.0)), (-5.5, 1.0, 2.0, ("z", 45.0))),
         ((5.5, 0.5, 2.0, ("z", -45.0)), (-5.0, -2.5, 1.5, ("z", 45.0)), (2.0, 5.5, 2.0, ("x", 45.0))),
         ((5.5, 1.5, 1.5, ("z", -45.0)), (-5.5, 0.5, 2.0, ("z", 45.0)), (-1.0, -5.5, 2.0, ("x", -45.0))))


def _q(x, g=0.5):
    return max(g, round(x / g) * g)


def _rot(tilt):
    if tilt is None:
        return (0, 0, 0)
    ax, ang = tilt
    return {"x": (ang, 0, 0), "z": (0, 0, ang)}[ax]


def _out(tilt, seed):
    """Para que lado (x, z) a parte de cima escorrega: para fora do leque."""
    if tilt is None:
        return (1.0, 0.0) if _h(seed, 1) > 0.5 else (0.0, -1.0)
    ax, ang = tilt
    s = 1.0 if ang > 0 else -1.0
    return (-s, 0.0) if ax == "z" else (0.0, s)


def _prism(m, name, cx, y0, cz, w, h, paint, piv, rot, tags):
    """Prisma de seção chanfrada: largo×fino cruzado com fino×largo (os dois giram juntos)."""
    thin = _q(w * 0.62)
    m.box("root", f"{name}_a", (cx - w / 2, y0, cz - thin / 2), (cx + w / 2, y0 + h, cz + thin / 2), paint,
          pivot=piv, rot=rot, tags=tags)
    if thin < w:
        m.box("root", f"{name}_b", (cx - thin / 2, y0, cz - w / 2), (cx + thin / 2, y0 + h, cz + w / 2), paint,
              pivot=piv, rot=rot, tags=tags)


def shard(m, name, base, length, width, tilt, paint, seed):
    bx, by, bz = base
    rot, piv = _rot(tilt), base
    ox, oz = _out(tilt, seed)
    w = _q(width)
    # gomo de baixo: largo; gomo de cima: mais fino, deslocado meio pixel para fora (a quebra)
    h1 = _q(length * (0.42 + 0.08 * _h(seed, 2)))
    h2 = _q(length * 0.24)
    _prism(m, f"{name}_lo", bx, by, bz, w, h1, paint, piv, rot, (BODY_LIGHT,))
    w2 = _q(width * 0.82)
    _prism(m, f"{name}_hi", bx + ox * 0.5, by + h1, bz + oz * 0.5, w2, h2, paint, piv, rot, (BODY_LIGHT,))
    # ponta: três degraus que afinam e escorregam para fora (bisel)
    y = by + h1 + h2
    for i, (fw, fh, shift) in enumerate(((0.58, 0.14, 0.5), (0.36, 0.11, 1.0), (0.18, 0.09, 1.5))):
        tw = _q(width * fw)
        th = _q(length * fh)
        cx, cz = bx + ox * min(shift, (w - tw) / 2 + 0.5), bz + oz * min(shift, (w - tw) / 2 + 0.5)
        c = m.box("root", f"{name}_tip{i}", (cx - tw / 2, y, cz - tw / 2), (cx + tw / 2, y + th, cz + tw / 2),
                  paint, pivot=piv, rot=rot)
        c.tags.add("glow")
        y += th


def chip(m, name, base, length, tilt, paint):
    bx, by, bz = base
    rot = _rot(tilt)
    m.box("root", f"{name}_a", (bx - 0.5, by, bz - 0.5), (bx + 0.5, by + _q(length), bz + 0.5), paint,
          pivot=base, rot=rot, tags=(BODY_LIGHT,))
    c = m.box("root", f"{name}_b", (bx - 0.25, by + _q(length), bz - 0.25), (bx + 0.25, by + _q(length) + 0.5, bz + 0.25),
              paint, pivot=base, rot=rot)
    c.tags.add("glow")


def arrangements(m, stage, index):
    rock_base(m, "root", "rock", (0.0, 0.0, 0.0), 4.5, 1.0, surface("stone", ROCHA, clusters=0.22),
              count=6, seed=index * 7 + 1)
    for i, (x, z, length, width, tilt) in enumerate(LAYOUT[index]):
        gem = surface("crystal", CRISTAL, span=(0.5, 0.5 + length), core=0.32)
        shard(m, f"c{i}", (x, 0.5, z), length, width, tilt, gem, seed=index * 31 + i)
    small = surface("crystal", LASCA, core=0.2)
    for i, (x, z, length, tilt) in enumerate(CHIPS[index]):
        chip(m, f"chip{i}", (x, 0.0, z), length, tilt, small)
