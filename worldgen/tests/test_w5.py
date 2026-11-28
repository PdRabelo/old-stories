"""W5: montanha e caverna. Ruído 3D, vão (câmaras, túneis, cavernas), cidade em câmara, estrada que entra
na montanha, cachoeira ligada à drenagem, minérios por província e o pacote/datapack do formato 3."""

import json
import math

import numpy as np
import pytest

from osw import roads as roads_mod
from osw.core import noise
from osw.core.cavemodel import chamber_air, chamber_ceiling, top_air, tunnel_air
from osw.core.items import Chamber, Tunnel
from osw.export import datapack, package

MASK = (1 << 64) - 1


@pytest.fixture(scope="module")
def world(continent):
    return continent


@pytest.fixture(scope="module")
def pkg(world):
    return package.files(world)


# ------------------------------------------------------------------ ruído 3D (a especificação do Java)

def _hash3_ref(ix, iy, iz, seed):
    """O hash do docstring de noise.py em inteiros do Python (mod 2^64): o que o Java faz com long."""
    h = (seed ^ ((ix * 0x9E3779B97F4A7C15) & MASK) ^ ((iy * 0x165667B19E3779F9) & MASK)
         ^ ((iz * 0xC2B2AE3D27D4EB4F) & MASK)) & MASK
    h = ((h ^ (h >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    h = ((h ^ (h >> 27)) * 0x94D049BB133111EB) & MASK
    return h ^ (h >> 31)


def test_hash3_matches_integer_reference():
    for ix, iy, iz, seed in [(0, 0, 0, 1), (-5, 17, 3, 12345678901234), (1 << 20, -(1 << 21), 77, MASK),
                             (-1, -1, -1, 0xDEADBEEF)]:
        got = int(noise.hash3(np.array([ix]), np.array([iy]), np.array([iz]), seed)[0])
        assert got == _hash3_ref(ix, iy, iz, seed & MASK)


def test_perlin3_is_continuous_and_bounded():
    rng = np.random.default_rng(3)
    x, y, z = (rng.uniform(-500, 500, 4000) for _ in range(3))
    v = noise.perlin3(x, y, z, 99)
    assert np.all(np.abs(v) <= 1.5)
    # zero nos vértices da grade inteira (ruído de gradiente)
    g = noise.perlin3(np.array([3.0, -7.0]), np.array([1.0, 2.0]), np.array([-4.0, 9.0]), 99)
    assert np.allclose(g, 0.0)
    # contínuo: passo pequeno, variação pequena
    d = noise.perlin3(x + 1e-4, y, z, 99) - v
    assert np.abs(d).max() < 1e-2


def test_fbm3_reproducible():
    a = noise.fbm3(np.array([10.5]), np.array([20.5]), np.array([30.5]), 42, 64.0, 2)
    b = noise.fbm3(np.array([10.5]), np.array([20.5]), np.array([30.5]), 42, 64.0, 2)
    assert a[0] == b[0] and a[0] != 0.0


# ------------------------------------------------------------------ vão: câmara e túnel

def test_chamber_air_has_flat_floor_and_dome():
    c = Chamber(id="t", center=(0.0, 50.0, 0.0), radius=(30.0, 20.0, 30.0), floor=40, rough=0.0)
    x = np.zeros(6, dtype=np.int64)
    z = np.zeros(6, dtype=np.int64)
    y = np.array([40, 41, 55, 69, 70, 39])
    air = chamber_air(c, None, x, y, z)
    assert list(air) == [False, True, True, True, False, False]     # piso sólido, teto em 50 + 20
    # fora da elipse, nada
    assert not chamber_air(c, None, np.array([40]), np.array([50]), np.array([0]))[0]
    # teto e o bloco de ar mais alto
    top = chamber_ceiling(c, None, np.array([0]), np.array([0]))
    assert int(top_air(top)[0]) == 69


def test_tunnel_air_arch():
    t = Tunnel(id="t", width=7.0, height=6, side=3, points=[(0.0, 80.0, 0.0), (100.0, 90.0, 0.0)])
    # no eixo, no meio: piso = floor(85 + .5) = 85
    x = np.full(9, 50, dtype=np.int64)
    z = np.zeros(9, dtype=np.int64)
    y = np.arange(84, 93)
    air = tunnel_air(t, x, y, z)
    assert list(air) == [False, False, True, True, True, True, True, True, False]   # 86..91 = 6 blocos
    # na parede (perto de w/2) o arco é mais baixo
    # z = 2: centro da coluna a 2,5 do eixo, arco = 3 + 3 * sqrt(1 - (2.5/3.5)^2) = 5,1 blocos
    edge = tunnel_air(t, np.array([50, 50, 50]), np.array([88, 90, 91]), np.array([2, 2, 2]))
    assert list(edge) == [True, True, False]
    assert not tunnel_air(t, np.array([50]), np.array([87]), np.array([5]))[0]


# ------------------------------------------------------------------ cidade em câmara

def test_cave_city_lives_in_the_chamber(world):
    info = world.places["forja_funda"]
    assert info["underground"] and info["chamber"] == "salao_da_forja"
    assert info["buildings"] >= 20
    assert info["gates"] and info["lamps"] > 0
    c = next(c for c in world.items.chambers if c.id == "salao_da_forja")
    assert info["y"] == c.floor
    # sem pad, sem patch, sem reserva de superfície
    assert not [p for p in world.items.pads if p.id.startswith("forja_funda/")]
    assert not [p for p in world.items.patches if p.id == "place_forja_funda"]
    pieces = [p for p in world.items.pieces if p.id.startswith("forja_funda/")]
    assert pieces and all(not p.reserve for p in pieces)


def test_cave_buildings_fit_under_the_ceiling(world):
    c = next(c for c in world.items.chambers if c.id == "salao_da_forja")
    rough = world.cave.rough
    for p in world.items.pieces:
        if not p.id.startswith("forja_funda/lote_"):
            continue
        x0, _, z0 = p.pos
        xs, zs = np.meshgrid(np.arange(x0, x0 + p.size[0]), np.arange(z0, z0 + p.size[2]))
        top = top_air(chamber_ceiling(c, rough, xs.ravel(), zs.ravel()))
        assert p.pos[1] + p.size[1] - 1 <= int(top.min()), p.id
        # e o piso embaixo da construção é o piso plano da câmara (bloco sólido em floor)
        assert world.solid(np.array([x0 + 1]), np.array([c.floor]), np.array([z0 + 1]))[0]


def test_cave_city_streets_do_not_touch_the_surface(world):
    streets = [r for r in world.items.roads if r.id.startswith("forja_funda/")]
    assert streets and all(set(r.kinds) == {"tunnel"} for r in streets)
    # a superfície em cima da cidade é a montanha (bem acima do teto)
    c = next(c for c in world.items.chambers if c.id == "salao_da_forja")
    h = world.height(np.array([int(c.center[0])]), np.array([int(c.center[2])]))[0]
    assert h - 1 > c.center[1] + c.radius[1] + 12


def test_cave_city_region_is_floor_to_ceiling(world):
    reg = world.mod_regions["wg_forja_funda"]
    c = next(c for c in world.items.chambers if c.id == "salao_da_forja")
    assert reg["from"][1] < c.floor < reg["to"][1] < world.cfg.min_y + world.cfg.height - 1
    assert reg["to"][1] >= c.center[1] + c.radius[1]


def test_chamber_is_open_and_floor_is_solid(world):
    c = next(c for c in world.items.chambers if c.id == "salao_da_forja")
    cx, cz = int(c.center[0]), int(c.center[2])
    assert not world.solid(np.array([cx]), np.array([c.floor + 6]), np.array([cz]))[0]
    assert world.solid(np.array([cx]), np.array([c.floor]), np.array([cz]))[0]
    assert world.solid(np.array([cx]), np.array([int(c.center[1] + c.radius[1]) + 8]), np.array([cz]))[0]


# ------------------------------------------------------------------ a estrada entra na montanha

@pytest.fixture(scope="module")
def cave_road(world):
    link = next(l for l in world.extra["road_links"] if l["to"] == "forja_funda" or l["from"] == "forja_funda")
    assert link["roads"], link
    return next(r for r in world.items.roads if r.id == link["roads"][-1]), link


def test_road_ends_in_a_tunnel_at_a_city_gate(world, cave_road):
    road, link = cave_road
    assert road.kinds[-1] == "tunnel"
    gates = world.places["forja_funda"]["gates"]
    x, y, z = road.points[-1]
    assert any(abs(x - g["x"]) < 0.5 and abs(z - g["z"]) < 0.5 and abs(y - g["y"]) < 1e-6 for g in gates)
    assert link["mouth"] is not None and link["tunnel_length"] > 100


def test_tunnel_slope_and_void(world, cave_road):
    road, _ = cave_road
    max_slope = world.road_spec["classes"][road.cls]["max_slope"]
    for (ax, ay, az), (bx, by, bz) in zip(road.points[:-1], road.points[1:]):
        run = math.hypot(bx - ax, bz - az)
        assert run == 0 or abs(by - ay) / run <= max_slope + 1e-6
    tun = [t for t in world.items.tunnels if t.id.startswith(road.id + "/")]
    assert tun and tun[0].width == road.width + world.road_spec["tunnel"]["extra_width"]
    # no meio do túnel: vão aberto acima do piso, rocha em cima, superfície intacta lá no alto
    i = next(i for i, k in enumerate(road.kinds) if k == "tunnel") + len(road.kinds) // 3
    x, y, z = road.points[i]
    bx, bz = int(math.floor(x)), int(math.floor(z))
    piso = int(math.floor(y + 0.5))
    assert world.solid(np.array([bx]), np.array([piso]), np.array([bz]))[0]
    for dy in range(1, world.road_spec["tunnel"]["height"] + 1):
        assert not world.solid(np.array([bx]), np.array([piso + dy]), np.array([bz]))[0], dy
    h = world.height(np.array([bx]), np.array([bz]))[0]
    assert world.solid(np.array([bx]), np.array([int(h - 1)]), np.array([bz]))[0]
    assert h - 1 > piso + world.road_spec["tunnel"]["height"] + 3


def test_tunnel_mouth_meets_the_network(world, cave_road):
    road, link = cave_road
    x, y, z = road.points[0]
    others = [r for r in world.items.roads if r.id != road.id and not r.id.startswith("forja_funda/")]
    best = min(others, key=lambda o: roads_mod.polyline_nearest(np.array([x]), np.array([z]),
                                                                 [(p[0], p[2]) for p in o.points])[0][0])
    d, seg, t = roads_mod.polyline_nearest(np.array([x]), np.array([z]), [(p[0], p[2]) for p in best.points])
    assert d[0] - (road.width + best.width) / 2 <= 1.0
    yo = best.points[seg[0]][1] + (best.points[seg[0] + 1][1] - best.points[seg[0]][1]) * t[0]
    assert abs(round(yo) - round(y)) <= 1, (y, yo)


def test_tunnel_does_not_reserve_the_surface(world, cave_road):
    road, _ = cave_road
    # a ferramenta só reserva (sem árvore) lote e praça; túnel e cidade em câmara não entram em reserved
    tx = [p[0] for p in road.points]
    tz = [p[2] for p in road.points]
    for b in world.items.reserved:
        assert not (b[0] <= np.median(tx) <= b[2] and b[1] <= np.median(tz) <= b[3])


# ------------------------------------------------------------------ atalho em túnel (A* escolhe cavar)

def _spec():
    return {"classes": {"caminho": {"width": 5, "max_slope": 0.18, "style": "terra", "cost": 1.2}},
            "styles": {"terra": {"surface": [["minecraft:dirt_path", 1]], "fill": "minecraft:dirt"}},
            "tunnel": {"min_hump": 24, "cost": 3.0, "climb": 10, "cover": 4, "height": 6, "max_length": 900}}


def test_shortcut_digs_under_a_hump():
    def ground(x, z):
        x = np.asarray(x, dtype=np.float64)
        return 80.0 + 90.0 * np.exp(-((x - 500.0) / 160.0) ** 2) + 0.0 * np.asarray(z)
    # traçado que sobe e desce a corcova
    pts = [(float(x), 0.0) for x in range(0, 1001, 50)]
    new, tun = roads_mod.shortcut_tunnels(pts, ground, _spec()["classes"]["caminho"], _spec())
    assert tun, "a corcova de 90 blocos devia virar túnel"
    i = tun[0]
    assert new[i][0] < 500 < new[i + 1][0]
    road = roads_mod.profile("t", new, "caminho", _spec(), [], lambda x, z: ground(x, z), tunnel_pts=tun)
    assert "tunnel" in road.kinds


def test_shortcut_keeps_flat_roads():
    pts = [(float(x), 0.0) for x in range(0, 1001, 50)]
    new, tun = roads_mod.shortcut_tunnels(pts, lambda x, z: np.full(np.shape(x), 80.0), _spec()["classes"]["caminho"],
                                          _spec())
    assert tun == [] and new == pts


def test_tunnel_to_fixed_end_is_a_straight_line():
    spec = _spec()
    pts = [(0.0, 0.0), (100.0, 0.0), (400.0, 0.0)]
    road = roads_mod.profile("t", pts, "caminho", spec, [], lambda x, z: np.full(np.shape(x), 110.0),
                             tunnel_pts=[1], fixed_ends=(None, 100.0))
    ys = [p[1] for p in road.points if p[0] >= 100.0]
    xs = [p[0] for p in road.points if p[0] >= 100.0]
    want = 110.0 + (100.0 - 110.0) * (np.array(xs) - 100.0) / 300.0
    assert np.allclose(ys, want, atol=0.05)


# ------------------------------------------------------------------ cachoeira ligada à drenagem

def test_mountain_falls(world):
    falls = world.extra["falls"]
    assert falls, "nenhuma cachoeira saiu da montanha"
    spec = world.terrain.drainage["falls"]
    for f in falls:
        r = next(r for r in world.items.rivers if r.id == f["river"])
        levels = [p[1] for p in r.points]
        assert all(b <= a for a, b in zip(levels, levels[1:]))
        assert levels[0] == f["top"] and levels[1] == f["bottom"]
        assert f["top"] - f["bottom"] >= spec["drop"] - 2
        # o poço de cima segura a água: em volta de P..Q, fora do leito e da margem, o chão fica acima
        (px, _, pz), (qx, _, qz) = r.points[0], r.points[1]
        ang = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        rx = np.floor(px + (r.width / 2 + 8) * np.cos(ang)).astype(np.int64)
        rz = np.floor(pz + (r.width / 2 + 8) * np.sin(ang)).astype(np.int64)
        d, seg, _ = roads_mod.polyline_nearest(rx + 0.5, rz + 0.5, r.xz())
        out = (d > r.width / 2 + 6.5) & (seg == 0)
        assert out.any() and (world.ground(rx[out], rz[out]) >= f["top"]).all()
        # e a queda: o leito logo depois da borda está bem abaixo da água de cima
        ux, uz = (qx - px), (qz - pz)
        n = math.hypot(ux, uz)
        bx, bz = int(qx + ux / n * 4), int(qz + uz / n * 4)
        assert world.ground(np.array([bx]), np.array([bz]))[0] <= f["bottom"]


# ------------------------------------------------------------------ cavernas naturais

def test_cave_raster_clear_near_chambers_and_tunnels(world):
    from osw.core.cavemodel import cave_intensity
    for c in world.items.chambers:
        ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        x = c.center[0] + (c.radius[0] + 10) * np.cos(ang)
        z = c.center[2] + (c.radius[2] + 10) * np.sin(ang)
        assert cave_intensity(world.cfg, world.rasters, x, z).max() == 0.0
    for t in world.items.tunnels:
        x = np.array([p[0] for p in t.points])
        z = np.array([p[2] for p in t.points])
        assert cave_intensity(world.cfg, world.rasters, x, z).max() == 0.0


def test_natural_caves_exist_in_the_range_and_respect_the_roof(world):
    rng = np.random.default_rng(5)
    xs = rng.integers(1500, 6000, 3000)
    zs = rng.integers(-6000, -1000, 3000)
    h = world.height(xs, zs)
    ys = (h - 1 - rng.integers(0, 100, 3000)).astype(np.int64)
    air = world.carved(xs, ys, zs)
    assert air.mean() > 0.01
    # nada de caverna natural nos `roof` blocos de baixo da superfície
    near = (h - 1 - ys) < world.cave.roof - 1
    from osw.core.cavemodel import noise_air
    assert not noise_air(world.cfg, world.rasters, world.cave, h, xs, ys, zs)[near].any()


# ------------------------------------------------------------------ minérios

def test_ore_provinces(world):
    ids = [p.id for p in world.ores.provinces]
    assert ids[-1] == "comum" and "dentes_de_ferro" in ids
    shape = world.terrain.shape("dentes_de_ferro")
    x, z = shape["line"][2]
    px = (int(x) - world.cfg.min_x) // 16
    pz = (int(z) - world.cfg.min_z) // 16
    assert ids[world.rasters.ore[pz, px]] == "dentes_de_ferro"
    assert (world.rasters.ore == ids.index("comum")).any()
    for p in world.ores.provinces:
        assert p.rules
        for r in p.rules:
            assert r["y"][0] <= r["y"][1] and r["shape"] in ("uniform", "trapezoid")
    assert not any(b.spec.get("ores") for b in world.biomes.list)


# ------------------------------------------------------------------ pacote e datapack (formato 3)

def test_package_format3(world, pkg):
    wj = json.loads(pkg["world.json"])
    assert wj["format_version"] >= 3      # W7 foi para o 4; os campos do 3 continuam
    caves = wj["caves"]
    for k in ("roof", "min_y", "fade", "cheese", "spaghetti", "chamber_rough"):
        assert k in caves
    assert "a" in caves["spaghetti"] and "threshold" in caves["cheese"]
    ores = json.loads(pkg["ores.json"])
    assert [p["id"] for p in ores["provinces"]] == [p.id for p in world.ores.provinces]
    assert any(k.startswith("raster/cave/") for k in pkg) and any(k.startswith("raster/ore/") for k in pkg)
    # câmara e túnel vão nos vetores das regiões, com os campos novos
    vec = [json.loads(v) for k, v in pkg.items() if k.startswith("vector/")]
    ch = [c for v in vec for c in v.get("chambers", [])]
    tu = [t for v in vec for t in v.get("tunnels", [])]
    assert ch and all("rough" in c for c in ch)
    assert tu and all("side" in t for t in tu)


def test_golden_caves(world, pkg):
    gc = json.loads(pkg["golden_caves.json"])
    assert len(gc) > 500
    air = [p for p in gc if p["a"]]
    assert 0 < len(air) < len(gc)
    xs = np.array([p["x"] for p in gc])
    ys = np.array([p["y"] for p in gc])
    zs = np.array([p["z"] for p in gc])
    assert (world.carved(xs, ys, zs).astype(int) == np.array([p["a"] for p in gc])).all()


def test_datapack_caves_and_ores(world):
    files = datapack.files(world)
    ns = files["data/oldstories/worldgen/noise_settings/overworld.json"]
    assert ns["noise_router"]["final_density"] == {"type": "oldstories:map_terrain", "caves": True}
    assert ns["noise_router"]["initial_density_without_jaggedness"] == {"type": "oldstories:map_terrain"}
    text = json.dumps(ns["surface_rule"])
    assert "above_preliminary_surface" in text and "minecraft:deepslate" in text
    for b in world.biomes.list:
        ns_, name = b.id.split(":")
        feats = files[f"data/{ns_}/worldgen/biome/{name}.json"]["features"]
        assert feats[datapack.STEP_ORES] == ["oldstories:map_ores"]
        assert feats[datapack.STEP_RAW][0] == "oldstories:cave_fluids"
    assert not [k for k in files if "wg_ore_" in k]
    assert "data/oldstories/worldgen/placed_feature/map_ores.json" in files
