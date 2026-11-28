"""W7: escala. Mapa de 32 768 com as terras novas em volta do núcleo, abismo até o fundo do mundo, ilhas
voadoras, lagos de lava, terras e culturas, pacote do formato 4 e a cota de rios por terra."""

import json

import numpy as np
import pytest

from osw import FORMAT_VERSION
from osw.biomes import rule_salts
from osw.core.heightmodel import ABYSS_BELOW, abyss_edge_dist, abyss_inside, final_height
from osw.core.items import Island, WorldItems
from osw.core.skymodel import SkyParams, island_span, island_solid, sky_solid
from osw.core.world import NoiseParams
from osw.export import datapack, package
from osw.terrain.erosion import river_paths


@pytest.fixture(scope="module")
def world(continent):
    return continent


@pytest.fixture(scope="module")
def pkg(world):
    return package.files(world)


SKY = SkyParams(top=NoiseParams(11, 34.0, 3), under=NoiseParams(12, 16.0, 2))


# ------------------------------------------------------------------ ilha voadora (a especificação do Java)

def test_island_is_thick_in_the_middle_and_thin_at_the_rim():
    isl = Island(id="t", center=(0.5, 0.5), radius=(40.0, 30.0), top=200.0, depth=60.0, dome=6.0)
    b, t, ins = island_span(isl, SKY, np.array([0, 20, 38, 41]), np.array([0, 0, 0, 0]))
    assert ins.tolist() == [True, True, True, False]
    assert t[0] == pytest.approx(206.0) and b[0] == pytest.approx(140.0)     # topo + domo, fundo - depth
    assert (t[:3] - b[:3]).tolist() == sorted((t[:3] - b[:3]).tolist(), reverse=True)
    assert t[2] - b[2] < 6.0                                                   # borda fina


def test_island_solid_matches_span_rounding():
    isl = Island(id="t", center=(100.0, -50.0), radius=(25.0, 25.0), top=180.0, depth=40.0, dome=3.0,
                 rough=3.0, under=0.3)
    xs, zs = np.meshgrid(np.arange(70, 130), np.arange(-80, -20))
    b, t, ins = island_span(isl, SKY, xs, zs)
    for y in (140, 160, 179, 180, 181, 183):
        s = island_solid(isl, SKY, xs, np.full(xs.shape, y), zs)
        want = ins & (y + 0.5 > b) & (y + 0.5 < t)
        assert np.array_equal(s, want)


def test_sky_solid_is_empty_without_params():
    it = WorldItems(islands=[Island(id="t", center=(0, 0), radius=(10, 10), top=100, depth=10)])
    assert not sky_solid(it, None, np.array([0]), np.array([95]), np.array([0])).any()


# ------------------------------------------------------------------ abismo

def test_abyss_drops_below_the_world_inside_and_keeps_outside(world):
    a = world.items.abysses[0]
    cfg = world.cfg
    cx = np.mean([p[0] for p in a.polygon])
    cz = np.mean([p[1] for p in a.polygon])
    h = world.height(np.array([int(cx)]), np.array([int(cz)]))
    assert h[0] == pytest.approx(cfg.min_y - ABYSS_BELOW)
    # fora do abismo a altura é a de um mundo sem ele
    xs = np.array([int(p[0]) for p in a.polygon[::40]]) - 40
    zs = np.array([int(p[1]) for p in a.polygon[::40]])
    xs, zs = xs[~abyss_inside(a, xs + 0.5, zs + 0.5)], zs[~abyss_inside(a, xs + 0.5, zs + 0.5)]
    bare = WorldItems(**{k: v for k, v in world.items.__dict__.items() if k != "abysses"})
    far = []
    for x, z in zip(xs, zs):
        if abyss_edge_dist(a, np.array([x + 0.5]), np.array([z + 0.5]))[0] > a.edge + 0.5:
            far.append((x, z))
    far = np.array(far)
    assert len(far) > 3
    assert np.allclose(final_height(cfg, world.rasters, world.items, far[:, 0], far[:, 1]),
                       final_height(cfg, world.rasters, bare, far[:, 0], far[:, 1]))


def test_abyss_rim_is_a_cliff(world):
    """Do lado de dentro, a `edge` blocos da borda, a coluna já não tem bloco nenhum."""
    a = world.items.abysses[0]
    cfg = world.cfg
    P = np.array(a.polygon[::50])
    c = P.mean(axis=0)
    v = (c - P) / np.hypot(*(c - P).T)[:, None]
    inner = np.floor(P + v * (a.edge + 3)).astype(np.int64)
    ok = abyss_inside(a, inner[:, 0] + 0.5, inner[:, 1] + 0.5)
    h = world.height(inner[ok, 0], inner[ok, 1])
    assert (h < cfg.min_y + 0.5).all()


def test_no_river_or_lake_reaches_the_abyss(world):
    a = world.items.abysses[0]
    for r in world.items.rivers:
        xs = np.array([p[0] for p in r.points])
        zs = np.array([p[2] for p in r.points])
        assert not abyss_inside(a, xs, zs).any(), r.id


def test_abyss_shape_has_ragged_edge(world):
    a = world.items.abysses[0]
    assert len(a.polygon) > 500
    assert world.terrain.shape(a.id)["type"] == "abyss"


# ------------------------------------------------------------------ ilhas no mundo

def test_islands_float_and_keep_clear_of_the_ground(world):
    it = world.items
    assert len(it.islands) > 300
    sample = it.islands[::25]
    for isl in sample:
        cx, cz = int(isl.center[0]), int(isl.center[1])
        b, t, ins = island_span(isl, world.sky, np.array([cx]), np.array([cz]))
        assert ins[0]
        g = world.ground(np.array([cx]), np.array([cz]))[0]
        assert b[0] - g >= 20, isl.id
        assert t[0] < world.cfg.min_y + world.cfg.height - 1


def test_islands_do_not_overlap(world):
    it = world.items.islands
    C = np.array([i.center for i in it])
    R = np.array([max(i.radius) for i in it])
    for k in range(0, len(it), 7):
        d = np.hypot(C[:, 0] - C[k, 0], C[:, 1] - C[k, 1])
        d[k] = np.inf
        assert (d >= R + R[k]).all(), it[k].id


def test_world_solid_includes_islands(world):
    isl = world.items.islands[0]
    x, z = int(isl.center[0]), int(isl.center[1])
    b, t, _ = island_span(isl, world.sky, np.array([x]), np.array([z]))
    y = int(np.floor((b[0] + t[0]) / 2))
    assert world.solid(np.array([x]), np.array([y]), np.array([z]))[0]


# ------------------------------------------------------------------ terras, biomas, lava, rios

def test_world_is_32k_with_the_core_in_the_middle(world):
    cfg = world.cfg
    assert (cfg.min_x, cfg.min_z, cfg.size_x, cfg.size_z) == (-16384, -16384, 32768, 32768)
    assert cfg.tiles_x == 4 and cfg.tiles_z == 4
    ids = [r.id for r in world.regions.list]
    assert ids[0] == "nucleo"
    for pid, info in world.places.items():
        assert world.regions.at(info["x"], info["z"]).id == "nucleo", pid


def test_each_land_has_its_biomes(world):
    want = {"norte": {"oldstories:tundra", "oldstories:taiga_nevada", "oldstories:geleira"},
            "imperio": {"oldstories:dunas", "oldstories:canion"},
            "selva": {"oldstories:selva"},
            "terras_mortas": {"oldstories:terras_mortas", "oldstories:cinzas", "oldstories:vulcao"},
            "planicies_do_vazio": {"oldstories:planicie_vazia"},
            "ilhas_voadoras": {"oldstories:abismo"}}
    cfg = world.cfg
    xs = np.arange(cfg.min_x + 64, cfg.min_x + cfg.size_x, 256)
    X, Z = np.meshgrid(xs, xs)
    ri = world.regions.index_at(X + 0.5, Z + 0.5)
    bi = world.biome(X, Z)
    names = [b.id for b in world.biomes.list]
    for k, r in enumerate(world.regions.list):
        if r.id not in want:
            continue
        found = {names[b] for b in np.unique(bi[ri == k]) if b >= 0}
        assert want[r.id] <= found, (r.id, want[r.id] - found)


def test_lands_are_connected_to_the_core_by_land(world):
    """Cada istmo tem chão acima do mar de ponta a ponta."""
    cfg = world.cfg
    for a, b in (((-2600, -6200), (-2400, -8500)), ((-6500, -1900), (-9000, -1900)),
                 ((-5500, 6100), (-5300, 8900)), ((6500, 1400), (9100, 1400))):
        t = np.linspace(0, 1, 120)
        xs = np.floor(a[0] + (b[0] - a[0]) * t).astype(np.int64)
        zs = np.floor(a[1] + (b[1] - a[1]) * t).astype(np.int64)
        g = world.ground(xs, zs, roads=False)
        assert (g >= cfg.sea_level).mean() > 0.97, (a, b, float(g.min()))


def test_new_biome_rules_do_not_shift_the_old_noise():
    rules = [{"biome": "a"}, {"biome": "b", "salt": "novo"}, {"biome": "c"}]
    assert [n for _, n in rule_salts(rules)] == [0, "novo", 1]


def test_lava_lakes_in_the_craters(world, pkg):
    lava = [l for l in world.items.lakes if l.fluid == "minecraft:lava"]
    assert len(lava) == 3
    seen = set()
    for rel, blob in pkg.items():
        if rel.startswith("vector/"):
            for l in json.loads(blob).get("lakes", []):
                if l.get("fluid") == "minecraft:lava":
                    seen.add(l["id"])
    assert seen == {l.id for l in lava}


def test_river_quota_per_land():
    """Cota por grupo: os maiores de cada grupo entram, sem tirar vaga dos outros."""
    from osw.terrain.erosion import Drainage
    # grade 1 x 12: um rio só, da ponta direita até a borda da esquerda
    recv = np.array([-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    area = np.arange(12, 0, -1, dtype=np.float64) * 10.0
    dr = Drainage(cell=1, origin=(0.0, 0.0), filled=np.zeros((1, 12)), recv=recv, area=area,
                  order=np.arange(12))
    one = river_paths(dr, 1.0, {"A": 1, "*": 0}, min_cells=2, group=lambda k: "A")
    assert len(one) == 1
    none = river_paths(dr, 1.0, {"A": 0, "*": 0}, min_cells=2, group=lambda k: "A")
    assert none == []


# ------------------------------------------------------------------ pacote e datapack

def test_package_format4(world, pkg):
    assert FORMAT_VERSION == 4
    wj = json.loads(pkg["world.json"])
    assert wj["format_version"] == 4
    assert set(wj["sky"]) == {"top", "under"}
    assert sum(1 for k in pkg if k.startswith("raster/height/")) == 16
    abyss = isl = 0
    for rel, blob in pkg.items():
        if rel.startswith("vector/"):
            v = json.loads(blob)
            abyss += len(v.get("abysses", []))
            isl += len(v.get("islands", []))
    assert abyss > 0 and isl >= len(world.items.islands)


def test_golden_sky_matches_python(world, pkg):
    g = json.loads(pkg["golden_sky.json"])
    assert len(g) > 500
    assert 0.1 < np.mean([p["s"] for p in g]) < 0.9
    xs = np.array([p["x"] for p in g])
    ys = np.array([p["y"] for p in g])
    zs = np.array([p["z"] for p in g])
    assert np.array_equal(world.in_sky(xs, ys, zs).astype(int), np.array([p["s"] for p in g]))


def test_golden_points_cover_the_abyss_rim(pkg, world):
    g = json.loads(pkg["golden.json"])
    deep = [p for p in g if p["h"] <= world.cfg.min_y]
    assert deep, "nenhum ponto do golden dentro do abismo"


def test_datapack_has_the_new_biomes(world):
    files = datapack.files(world)
    for b in ("tundra", "taiga_nevada", "geleira", "dunas", "canion", "selva", "mangue", "terras_mortas",
              "cinzas", "vulcao", "planicie_vazia", "abismo"):
        assert f"data/oldstories/worldgen/biome/{b}.json" in files
    mangue = [v for k, v in files.items() if "wg_trees_mangue" in k][0]
    sap = [p for p in mangue["placement"] if p["type"] == "minecraft:block_predicate_filter"][0]
    assert sap["predicate"]["state"]["Name"] == "minecraft:mangrove_propagule"
