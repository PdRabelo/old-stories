"""Erva do campo (ponto de coleta, lote B): tufo das planícies do Reino central, com espigas maduras.

Estágios: 0 broto (roseta pequena), 1 crescendo (roseta cheia e caules verdes, sem espiga), 2 madura (caules
altos com pares de folha e espigas douradas). Só a madura se colhe, com a mão. Colhida, some e renasce como
broto em outro lugar dentro do raio da âncora.

Detalhe (revisão de 2026-11-25): roseta de folhas largas abrindo em oito direções, folhas com nervura (o
material pinta o centro mais claro), caule com nó, folhas em par no caule, espiga de grãos alternados com barba
fina. O mesmo arranjo nos três estágios: o tufo que cresce no lugar continua sendo o mesmo."""
from forge.color import shade
from forge.elements import surface

META = dict(name="Erva do campo", name_en="Field herb", kind="node", sound="grass",
            light=0, stages=3, arrangements=2, collision=False, preview_host="dirt",
            harvest=dict(channel_ticks=20, xp=1, grow=[2400, 2400],
                         sound="minecraft:block.sweet_berry_bush.pick_berries",
                         respawn=dict(radius=8, delay=(3000, 5000), faces=["floor"],
                                      hosts=["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
                                             "minecraft:podzol"])),
            # provisório: ainda não há item de erva; trocar quando a forja de itens desenhar um
            loot=[dict(item="minecraft:wheat_seeds", count=(1, 2))],
            desc="Tufo de capim das planícies, com espigas maduras. Colhe-se com a mão quando madura.")

FOLHA = [(26, 46, 30), (44, 78, 42), (78, 122, 58), (124, 166, 86), (176, 206, 126)]
FOLHA_JOVEM = [(40, 70, 36), (66, 108, 50), (106, 152, 70), (156, 196, 104), (204, 230, 150)]
CAULE = [(46, 66, 34), (78, 104, 52), (118, 146, 74), (164, 186, 108)]
PALHA = [(92, 62, 36), (146, 104, 56), (194, 152, 84), (226, 196, 124), (246, 232, 178)]


def _vein(c, f, lab):
    """Nervura: uma linha mais clara ao longo do meio da folha, nas faces largas."""
    if c["face"] not in ("up", "down"):
        return lab
    out = lab.copy()
    mid = abs(f.v) < 0.22
    out[mid] = shade(out[mid], 0.07)
    return out


# roseta: (direção, comprimento, largura); oito folhas, as diagonais menores e mais baixas
ROSETTE = (("+x", 4.5, 1.5), ("-x", 4.0, 1.5), ("+z", 4.0, 1.5), ("-z", 4.5, 1.5))
# caules por arranjo: (x, z, altura, inclinação, espiga?)
STEMS = (((0.5, -0.5, 10.0, None, True), (-2.0, 1.5, 8.0, ("z", 22.5), True), (2.0, 1.5, 7.0, ("x", 22.5), False),
          (1.5, -2.5, 6.5, ("x", -22.5), True)),
         ((-0.5, 0.5, 9.5, ("x", -22.5), True), (2.0, 0.0, 10.5, None, True), (-2.5, -1.5, 7.0, ("z", 22.5), False),
          (0.5, 2.5, 6.0, ("x", 22.5), True)))


def _leaf(m, name, x, z, d, length, width, lift, paint, y=0.0):
    """Folha chata saindo de (x, z) na direção d, levantada `lift` graus (um eixo só)."""
    t = 0.5
    h = width / 2
    if d == "+x":
        frm, to, rot = (x, y, z - h), (x + length, y + t, z + h), (0, 0, lift)
    elif d == "-x":
        frm, to, rot = (x - length, y, z - h), (x, y + t, z + h), (0, 0, -lift)
    elif d == "+z":
        frm, to, rot = (x - h, y, z), (x + h, y + t, z + length), (-lift, 0, 0)
    else:
        frm, to, rot = (x - h, y, z - length), (x + h, y + t, z), (lift, 0, 0)
    m.box("root", name, frm, to, paint, pivot=(x, y, z), rot=rot)


def arrangements(m, stage, index):
    young = stage < 2
    leaf = surface("cloth", FOLHA_JOVEM if young else FOLHA, folds=1.0, post=_vein)
    stem = surface("plain", CAULE)
    grain = surface("crust", PALHA, pores=0.0, toast=0.2)
    # roseta: no broto só metade, curta
    scale = 0.55 if stage == 0 else 1.0
    for i, (d, length, width) in enumerate(ROSETTE[: 2 if stage == 0 else 4]):
        _leaf(m, f"ros{i}", 0, 0, d, round(length * scale * 2) / 2, width, 22.5, leaf)
    if stage == 0:
        _leaf(m, "sprout", 0, 0, "+z" if index else "-z", 2.0, 1.0, 45.0, leaf)
        return
    for i, (x, z, h, tilt, spike) in enumerate(STEMS[index]):
        rot, piv = (0, 0, 0), (x, 0, z)
        if tilt:
            ax, ang = tilt
            rot = {"x": (ang, 0, 0), "z": (0, 0, ang)}[ax]
        hh = round(h * (0.55 if stage == 1 else 1.0) * 2) / 2
        m.box("root", f"stem{i}", (x - 0.5, 0, z - 0.5), (x + 0.5, hh, z + 0.5), stem, pivot=piv, rot=rot)
        # nó do caule e o par de folhas que sai dele (cada folha num eixo: a do caule inclinado segue o caule)
        ny = round(hh * 0.45 * 2) / 2
        m.box("root", f"node{i}", (x - 0.75, ny, z - 0.75), (x + 0.75, ny + 0.5, z + 0.75), stem, pivot=piv, rot=rot)
        if not tilt:
            for j, d in enumerate(("+x", "-x") if i % 2 else ("+z", "-z")):
                _leaf(m, f"pair{i}_{j}", x, z, d, 3.0, 1.0, 45.0, leaf, y=ny)
        if stage == 2 and spike:
            # espiga: grãos alternados de lado, afinando para cima, com barba fina saindo do topo
            y = hh
            for k in range(4):
                s = 1.5 if k < 2 else 1.0
                dx = 0.25 if k % 2 else -0.25
                m.box("root", f"grain{i}_{k}", (x + dx - s / 2, y, z - s / 2), (x + dx + s / 2, y + 1.0, z + s / 2),
                      grain, pivot=piv, rot=rot)
                y += 1.0
            m.box("root", f"awn{i}", (x - 0.25, y, z - 0.25), (x + 0.25, y + 1.5, z + 0.25), grain, pivot=piv, rot=rot)
