"""W6: variedade. Estilos areia e bosque (terraço, cúpula, telhado íngreme, palafitas, toldo, trepadeira),
árvores gigantes (osw/flora) e os lugares de cada cultura com estrada."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from osw.build.generator import Builder, _pillar, build_building
from osw.core.seeds import Rng
from osw.flora import build_tree, load as load_flora, rotate_tree

DESIGN = Path(__file__).resolve().parent.parent / "design"
ARCHES = ["house", "smithy", "tavern", "guild"]


def _load(kind, name):
    return yaml.safe_load((DESIGN / kind / f"{name}.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def world(continent):
    return continent


# ------------------------------------------------------------------ construções

@pytest.mark.parametrize("style_id", ["areia", "bosque"])
@pytest.mark.parametrize("arch_id", ARCHES)
def test_new_styles_twenty_variants(style_id, arch_id):
    style, arch = _load("styles", style_id), _load("archetypes", arch_id)
    fw, fd = arch["footprint"]["width"], arch["footprint"]["depth"]
    lot_w, lot_d = fw[1] + 6, fd[1] + 6
    hashes = set()
    for i in range(20):
        res = build_building(style, arch, Rng("t6", style_id, arch_id, i), lot_w, lot_d)
        sx, _, sz = res.template.size()
        assert sx <= lot_w and sz <= lot_d, (style_id, arch_id, i, res.template.size())
        names = [s.name for s in res.template.blocks.values()]
        assert names.count(style["roles"]["door"]) >= 2
        hashes.add(res.template.content_hash())
    assert len(hashes) >= 15


def test_costa_did_not_change():
    """As mudanças do W6 no gerador não podem mexer no costa (o mundo do W5 não precisa regenerar)."""
    style = _load("styles", "costa")
    got = {a: build_building(style, _load("archetypes", a), Rng("regressao", a, 0), 20, 20).template.content_hash()
           for a in ("house", "guild")}
    assert got == {"house": "fdbb6303", "guild": "13cc64dd"}


def test_style_decides_roof_shapes():
    areia, costa = _load("styles", "areia"), _load("styles", "costa")
    guild, house = _load("archetypes", "guild"), _load("archetypes", "house")
    shapes = lambda st, ar: {s for s, _ in Builder(st, ar, Rng("r"), 30, 30).roof_shapes()}
    assert shapes(areia, guild) == {"dome"}            # roof.archetypes do estilo
    assert shapes(areia, house) == {"flat"}            # o estilo não tem telhado inclinado
    assert shapes(costa, guild) == {"hip", "gable"}    # preferência do arquétipo, aceita pelo estilo
    for i in range(10):
        res = build_building(areia, guild, Rng("cupula", i), 21, 19)
        assert res.params["roof"] == "dome"
        names = {s.name for s in res.template.blocks.values()}
        assert areia["roles"]["dome"] in names


def test_pillar_axis_only_on_logs():
    assert _pillar("minecraft:dark_oak_log", "x").get("axis") == "x"
    assert _pillar("minecraft:cut_sandstone", "x").props == ()
    res = build_building(_load("styles", "areia"), _load("archetypes", "house"), Rng("eixo"), 15, 16)
    assert not any(s.get("axis") for s in res.template.blocks.values() if "sandstone" in s.name)


def test_steep_roof_rises_two_per_step():
    style = dict(_load("styles", "bosque"), stilts=None, vines=0)
    arch = dict(_load("archetypes", "house"), annex=None, chimney_chance=0.0)
    res = build_building(style, arch, Rng("ingreme", 1), 15, 16)
    t, w = res.template, res.params["w"]
    stairs = [(x, y, z) for (x, y, z), s in t.blocks.items() if s.name == "minecraft:dark_oak_stairs"]
    ys = sorted({y for _, y, _ in stairs})
    assert len(ys) >= 3 and all(b - a == 2 for a, b in zip(ys, ys[1:])), ys
    assert any(s.name == "minecraft:moss_block" for s in t.blocks.values())


def test_stilts_raise_floor_and_reach_ground():
    style, arch = _load("styles", "bosque"), dict(_load("archetypes", "house"), annex=None)
    found = 0
    for i in range(30):
        b = Builder(style, arch, Rng("palafita", i), 15, 16)
        res = b.build()
        H = res.params["stilts"]
        if not H:
            continue
        found += 1
        t, f = res.template, res.floor_offset
        door = [(x, y, z) for (x, y, z), s in t.blocks.items() if s.name == style["roles"]["door"] and s.get("half") == "lower"]
        assert {y - f for _, y, _ in door} == {H + 1}                 # porta em cima das palafitas
        posts = [(x, y, z) for (x, y, z), s in t.blocks.items() if s.name == style["roles"]["stilt"] and y - f == 0]
        assert len(posts) >= 4                                        # estacas chegam ao chão
        # escada da porta até o chão: um degrau por bloco de altura, o mais baixo 1 acima do chão
        steps = sorted(y - f for (x, y, z), s in t.blocks.items() if s.name == style["roles"]["chair"] and s.get("half") == "bottom"
                       and y - f < H)
        assert steps == list(range(1, H)), steps
        assert res.anchors["door_out"][1] - f == 1
    assert found >= 10


def test_awning_and_vines():
    areia = _load("styles", "areia")
    wool = sum(any(s.name.endswith("_wool") for s in build_building(areia, _load("archetypes", "house"), Rng("toldo", i), 15, 16)
                   .template.blocks.values()) for i in range(20))
    assert wool >= 5
    bosque = _load("styles", "bosque")
    vines = sum(any(s.name == "minecraft:vine" for s in build_building(bosque, _load("archetypes", "tavern"), Rng("vinha", i), 19, 18)
                    .template.blocks.values()) for i in range(10))
    assert vines >= 5


# ------------------------------------------------------------------ árvores gigantes

def test_giant_tree_deterministic_and_persistent():
    spec = load_flora(DESIGN)["trees"]["carvalho_ancestral"]
    a = build_tree(spec, Rng("arvore", 3))
    b = build_tree(spec, Rng("arvore", 3))
    assert a.template.content_hash() == b.template.content_hash()
    leaves = [s for s in a.template.blocks.values() if s.name.endswith("_leaves")]
    assert leaves and all(s.get("persistent") == "true" for s in leaves)
    sx, sy, sz = a.template.size()
    assert sy >= spec["height"][0] and sx >= 15


@pytest.mark.parametrize("steps", [0, 1, 2, 3])
def test_tree_anchor_follows_rotation(steps):
    spec = load_flora(DESIGN)["trees"]["jequitiba"]
    tt = rotate_tree(build_tree(spec, Rng("ancora", 1)), steps)
    ax, ay, az = tt.anchor
    s = tt.template.get(ax, ay, az)
    assert s is not None and s.name == spec["log"]
    # nada do tronco abaixo do fundo das raízes: a âncora fica ROOT_DEPTH acima da camada 0
    assert ay == 4


def test_groves_only_in_biome_and_clear_of_roads(world):
    trees = world.extra["trees"]
    assert len(trees) > 2000
    xs = np.array([t[0] for t in trees]) + 0.5
    zs = np.array([t[1] for t in trees]) + 0.5
    want = world.biomes.index("oldstories:floresta_gigante")
    assert (world.biome(xs, zs) == want).all()
    from osw.terrain.shapes import _segments, dist_to_segments
    for r in world.items.roads:
        segs = _segments([(p[0], p[2]) for p in r.points])
        d = dist_to_segments(xs - 0.5, zs - 0.5, segs, r.width / 2 + 13)     # o filtro usa o bloco do tronco
        assert (d >= r.width / 2 + 12 - 1e-6).all(), r.id
    flora = [p for p in world.items.pieces if p.id.startswith("flora/")]
    assert flora and not any(p.reserve for p in flora)
    for pid in ("raiz_funda", "areia_rubra"):
        x0, z0, x1, z1 = world.places[pid]["bbox"]
        inside = (xs > x0 - 12) & (xs < x1 + 12) & (zs > z0 - 12) & (zs < z1 + 12)
        assert not inside.any(), pid


# ------------------------------------------------------------------ culturas no continente

def test_three_cultures_on_the_continent(world):
    styles = {}
    for pid, info in world.places.items():
        styles.setdefault(_load("places", pid)["style"], []).append(pid)
    assert {"costa", "areia", "bosque"} <= set(styles)
    assert world.biome(np.array([-3150.5]), np.array([-399.5]))[0] == world.biomes.index("oldstories:deserto")
    assert world.biome(np.array([-4449.5]), np.array([-4949.5]))[0] == world.biomes.index("oldstories:floresta_gigante")
    for pid, style in (("areia_rubra", "areia"), ("raiz_funda", "bosque")):
        pieces = [p for p in world.items.pieces if p.id.startswith(pid + "/")]
        assert any(p.template.startswith(style + "/guild/") for p in pieces), pid
        assert any(p.template.startswith(style + "/wall/") for p in pieces), pid


def test_culture_roads_reach_the_network(world):
    ids = {r.id for r in world.items.roads}
    assert any(i.startswith("areia_rubra__rua_de_teste") for i in ids)
    assert any(i.startswith("raiz_funda__areia_rubra") for i in ids)
    desert = [r for r in world.items.roads if r.id.startswith("areia_rubra__rua_de_teste")]
    surf = {b for r in desert for b, _ in r.blocks["surface"]}
    assert "minecraft:smooth_sandstone" in surf          # style da ligação vence o da classe


# ------------------------------------------------------------------ dungeons

@pytest.fixture(scope="module")
def covil(world):
    return world.extra["dungeons"]["covil_da_mesa"]


def test_dungeon_graph_and_boss(world, covil):
    spec = _load("dungeons", "covil_da_mesa")
    assert spec["rooms"][0] <= covil["rooms"] <= spec["rooms"][1]
    assert covil["edges"] >= covil["rooms"] - 1                 # árvore (mais os ciclos)
    boss = [r for r in covil["room_boxes"] if r[5]]
    assert len(boss) == 1
    ex, _, ez = covil["entrance"]
    # o chefe nunca fica na primeira sala (a do pé da escada)
    first = min(covil["room_boxes"], key=lambda r: abs((r[0] + r[2]) / 2 - ex) + abs((r[1] + r[3]) / 2 - ez))
    assert not first[5]


def test_dungeon_pieces_carve_and_stay_underground(world, covil):
    pieces = [p for p in world.items.pieces if p.id.startswith("dungeon/covil_da_mesa/")]
    assert pieces and not any(p.reserve for p in pieces)       # a mata/deserto em cima continua
    air = 0
    for p in pieces:
        import gzip
        air += gzip.decompress(world.templates[p.template]).count(b"minecraft:air")
    assert air >= 1                                            # o vão é ar explícito no template
    floor = covil["floor"]
    for (x0, z0, x1, z1, h, boss) in covil["room_boxes"]:
        xs = np.arange(x0 - 1, x1 + 2, 2)
        zs = np.arange(z0 - 1, z1 + 2, 2)
        X, Z = np.meshgrid(xs, zs)
        g = world.ground(X.ravel(), Z.ravel())
        assert (g - (floor + h + 1) >= 6).all()                  # min_cover
    # boca da escada reservada (sem árvore em cima), cavernas naturais zeradas em volta
    ex, ey, ez = covil["entrance"]
    assert any(r[0] <= ex <= r[2] and r[1] <= ez <= r[3] for r in world.items.reserved)
    bx0, bz0, bx1, bz1 = covil["bbox"]
    j0 = (bx0 - world.cfg.min_x) // 16
    j1 = (bx1 - world.cfg.min_x) // 16 + 1
    i0 = (bz0 - world.cfg.min_z) // 16
    i1 = (bz1 - world.cfg.min_z) // 16 + 1
    assert world.rasters.cave[i0:i1 + 1, j0:j1 + 1].max() == 0


def test_dungeon_zones_one_per_room_and_boss(world, covil):
    zones = {k: v for k, v in world.mod_zones.items() if k.startswith("wg_covil_da_mesa_")}
    assert "wg_covil_da_mesa_chefe" in zones
    boss = zones["wg_covil_da_mesa_chefe"]
    assert boss["max_mobs"] == 1 and boss["mobs"][0]["mob"] == "oldstories:bandit_captain"
    assert len(zones) == covil["rooms"] - 1                    # todas menos a primeira (a do chefe é a dele)
    for z in zones.values():
        assert z["from"][1] == covil["floor"] + 1
    assert world.mod_regions["wg_covil_da_mesa"]["type"] == "oldstories:wild"
