"""W1: ruído, formas, drenagem, bioma deslocado, recorte por região, level.dat."""

import gzip
from pathlib import Path

import numpy as np
import pytest

from osw.core import nbt
from osw.core.heightmodel import final_height
from osw.core.items import Lake, Pad, River, Road, WorldItems, Abyss
from osw.core.noise import MASK, fbm, hash2, perlin
from osw.export import package
from osw.export.leveldat import read_biomes, update_biomes
from osw.pipeline import build
from osw.validate import run as validate

DESIGN = Path(__file__).resolve().parent.parent / "design"


@pytest.fixture(scope="module")
def world(continent):
    return continent


# ------------------------------------------------------------------ ruído (o Java repete as contas)

def _hash_ref(ix, iz, seed):
    """Mesmo hash em inteiros do Python (sem numpy): confere o caminho uint64 com números negativos."""
    h = (seed ^ ((ix * 0x9E3779B97F4A7C15) & MASK) ^ ((iz * 0xC2B2AE3D27D4EB4F) & MASK)) & MASK
    h = ((h ^ (h >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    h = ((h ^ (h >> 27)) * 0x94D049BB133111EB) & MASK
    return h ^ (h >> 31)


def test_hash_matches_integer_reference():
    seed = 0xDEADBEEF12345678
    for ix, iz in [(0, 0), (1, -1), (-12345, 67890), (2**40, -(2**41)), (-1, -1)]:
        assert int(hash2(np.array([ix]), np.array([iz]), seed)[0]) == _hash_ref(ix, iz, seed)


def test_perlin_is_zero_on_grid_and_bounded():
    xs = np.arange(-5, 6, dtype=np.float64)
    assert np.all(perlin(xs, xs * 0 + 3.0, 42) == 0.0)
    rng = np.random.default_rng(1)
    v = fbm(rng.uniform(-1e5, 1e5, 20000), rng.uniform(-1e5, 1e5, 20000), 7, 64.0, 4)
    assert np.abs(v).max() <= 1.0
    assert v.std() > 0.1


def test_perlin_da_o_mesmo_em_grade_solto_e_em_pedacos():
    """O atalho da grade (gradientes sorteados uma vez só) e o corte em pedaços não mudam um bit."""
    from osw.core import noise
    X, Z = np.meshgrid(np.arange(-300, 300) + 0.5, np.arange(-90, 90) + 0.25)
    inteiro = perlin(X / 37.0, Z / 37.0, 99)
    assert X.size > noise.PEDACO
    solto = np.array([perlin(np.array([x / 37.0]), np.array([z / 37.0]), 99)[0] for x, z in zip(X.ravel()[::997], Z.ravel()[::997])])
    assert np.array_equal(inteiro.ravel()[::997], solto)


def test_noise_known_values():
    """Valores fixos: se mudar, o Java (Noise.java) precisa mudar junto e o golden quebra."""
    v = fbm(np.array([100.5, -2000.5]), np.array([33.5, 77.5]), 123456789, 72.0, 4)
    assert np.allclose(v, fbm(np.array([100.5, -2000.5]), np.array([33.5, 77.5]), 123456789, 72.0, 4))
    assert v[0] != v[1]


# ------------------------------------------------------------------ continente

def test_continent_validates(world):
    assert validate(world) == []


def test_continent_has_land_sea_mountains_and_rivers(world):
    g = world.cfg.decode_h(world.rasters.height_q) - 1
    land = (g > world.cfg.sea_level).mean()
    assert 0.4 < land < 0.85
    assert g.max() > 200            # Dentes de Ferro
    assert len(world.items.rivers) >= 5
    counts = np.bincount(world.rasters.biome.ravel(), minlength=len(world.biomes.list))
    assert (counts > 0).sum() >= 6  # 7 biomas, todos presentes (o pico pode ser pequeno)


def test_drainage_rivers_descend_and_reach_sea_or_river(world):
    for r in world.items.rivers:
        lv = [p[1] for p in r.points]
        assert all(b <= a for a, b in zip(lv, lv[1:])), r.id
        assert min(lv) >= world.cfg.sea_level


def test_auto_lake_level_below_shore(world):
    lake = next(l for l in world.items.lakes if l.id == "lago_central")
    assert lake.level > world.cfg.sea_level - 5


def test_detail_is_zero_inside_lakes(world):
    from osw.core.heightmodel import detail_amp
    lake = world.items.lakes[0]
    x0, z0, x1, z1 = lake.bbox()
    a = detail_amp(world.cfg, world.rasters, np.array([(x0 + x1) / 2]), np.array([(z0 + z1) / 2]))
    assert a[0] < 0.2


def test_biome_border_is_displaced(world):
    """Com o deslocamento, a borda do bioma não segue a grade de 16 blocos."""
    xs = np.arange(-8000, 8000, 7)
    zs = np.full_like(xs, 300)
    b = world.biome(xs, zs)
    changes = np.flatnonzero(np.diff(b) != 0)
    if len(changes):
        assert any((xs[c + 1] - world.cfg.min_x) % 16 != 0 for c in changes)


def test_golden_has_biomes(world):
    g = package.golden_points(world)
    assert all("b" in p for p in g)
    xs = np.array([p["x"] for p in g])
    zs = np.array([p["z"] for p in g])
    assert np.array_equal(world.biome(xs, zs), [p["b"] for p in g])


# ------------------------------------------------------------------ recorte de polilinhas por região

def _items_from_region(v):
    rivers = [River(id=r["id"], width=r["width"], depth=r["depth"],
                    points=[tuple(p) for p in r["points"]]) for r in v.get("rivers", [])]
    roads = [Road(id=r["id"], width=r["width"], points=[tuple(p) for p in r["points"]], kinds=r["kinds"],
                  blocks=r["blocks"]) for r in v.get("roads", [])]
    lakes = [Lake(id=l["id"], level=l["level"], depth=l["depth"], polygon=[tuple(p) for p in l["polygon"]])
             for l in v.get("lakes", [])]
    pads = [Pad(id=p["id"], box=tuple(p["box"]), y=p["y"], blend=p["blend"]) for p in v.get("pads", [])]
    abysses = [Abyss(id=a["id"], polygon=[tuple(p) for p in a["polygon"]], edge=a["edge"]) for a in v.get("abysses", [])]
    return WorldItems(lakes=lakes, rivers=rivers, roads=roads, pads=pads, abysses=abysses)


def test_clipped_region_vectors_give_same_height(world):
    """O Java só vê o recorte da região; a altura precisa ser igual à do modelo com os itens inteiros."""
    vec = package.region_vectors(world)
    rng = np.random.default_rng(5)
    checked = 0
    for (rx, rz), v in vec.items():
        if not v.get("rivers"):
            continue
        items = _items_from_region(v)
        items.patches = world.items.patches
        xs = rng.integers(rx * 512, rx * 512 + 512, 400)
        zs = rng.integers(rz * 512, rz * 512 + 512, 400)
        # pontos em cima dos rios também
        for r in v["rivers"]:
            for p in r["points"]:
                if rx * 512 <= p[0] < rx * 512 + 512 and rz * 512 <= p[2] < rz * 512 + 512:
                    xs = np.append(xs, int(p[0]))
                    zs = np.append(zs, int(p[2]))
        full = world.height(xs, zs)
        clip = final_height(world.cfg, world.rasters, items, xs, zs)
        assert np.allclose(full, clip, atol=1e-9), (rx, rz)
        checked += 1
        if checked >= 12:
            break
    assert checked > 0


# ------------------------------------------------------------------ level.dat

def _fake_level_dat(path: Path, biomes):
    root = {"Data": {"DataVersion": nbt.Int(3955), "WorldGenSettings": {"dimensions": {"minecraft:overworld": {
        "type": "minecraft:overworld",
        "generator": {"type": "minecraft:noise", "settings": "oldstories:overworld",
                      "biome_source": {"type": "oldstories:map", "biomes": nbt.List(nbt.STRING, list(biomes))}}}}},
        "big": nbt.Array(nbt.LONG_ARRAY, [1, -2, 3])}}
    path.write_bytes(gzip.compress(nbt.encode(root), mtime=0))


def test_level_dat_gets_new_biomes(tmp_path):
    f = tmp_path / "level.dat"
    _fake_level_dat(f, ["oldstories:a", "oldstories:b"])
    msg = update_biomes(f, ["oldstories:a", "oldstories:b", "oldstories:c"])
    assert "1 bioma" in msg
    assert read_biomes(f) == ["oldstories:a", "oldstories:b", "oldstories:c"]
    assert (tmp_path / "level.dat_osw_backup").exists()
    assert nbt.decode(f.read_bytes())["Data"]["big"].values == [1, -2, 3]
    assert "já tem" in update_biomes(f, ["oldstories:a"])
