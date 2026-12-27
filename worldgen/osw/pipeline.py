"""Monta o mundo inteiro a partir de design/. Não escreve nada em disco."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import caves as caves_mod
from . import dungeon as dungeon_mod
from . import flora as flora_mod
from . import ores as ores_mod
from . import roads as roads_mod
from . import settle, water
from . import sky as sky_mod
from .biomes import Biomes, encode_detail
from .core.heightmodel import base_height, biome_index, final_height
from .core.items import WorldItems
from .core.world import RASTER_SCALE, SUPERTILE_PX, Rasters, WorldConfig
from .terrain.shapes import Terrain, dist_to_segments, _segments
from .core.geom import smoothstep

WATER_CALM = 48.0    # blocos em volta de rios e lagos sem ruído fino (a margem não pode furar)


@dataclass
class World:
    cfg: WorldConfig
    biomes: Biomes
    rasters: Rasters
    items: WorldItems
    terrain: Terrain = None
    drainage: object = None
    templates: dict[str, bytes] = field(default_factory=dict)
    mod_regions: dict[str, dict] = field(default_factory=dict)
    mod_zones: dict[str, dict] = field(default_factory=dict)
    road_spec: dict = field(default_factory=dict)
    places: dict = field(default_factory=dict)      # id -> info do lugar (prévia, validação)
    errors: list = field(default_factory=list)      # problemas achados durante a montagem
    notes: list = field(default_factory=list)       # avisos que não impedem o export
    kit: object = None
    styles: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)       # dados de prévia por milestone
    cave: object = None                             # core.cavemodel.CaveParams (None = sem cavernas)
    caves: object = None                            # caves.CaveSpec (design de câmaras e túneis)
    ores: object = None                             # ores.Ores (províncias de minério)
    flora: dict = field(default_factory=dict)       # design/flora (espécies e bosques)
    dungeon_specs: list = field(default_factory=list)  # design/dungeons
    sky: object = None                              # core.skymodel.SkyParams (None = sem ilhas voadoras)
    regions: object = None                          # regions.Regions (W7: terras e culturas)

    def height(self, x, z, roads=True):
        return final_height(self.cfg, self.rasters, self.items, x, z, roads=roads)

    def ground(self, x, z, roads=True):
        return self.height(x, z, roads=roads) - 1.0

    @property
    def outside_biome(self) -> int:
        """Bioma de fora do mapa: o mar, se o mundo tem; senão -1 (WorldData.outsideBiome)."""
        return next((i for i, b in enumerate(self.biomes.list) if b.id == "oldstories:mar"), -1)

    def biome(self, x, z):
        b = biome_index(self.cfg, self.rasters, x, z)
        return np.where(b < 0, self.outside_biome, b)

    def carved(self, x, y, z):
        """O vão (câmara, túnel, caverna) abriu o bloco (x, y, z)? Ver core/cavemodel.py."""
        from .core.cavemodel import carved
        return carved(self.cfg, self.rasters, self.items, self.cave, x, y, z, self.height(x, z))

    def solid(self, x, y, z):
        """Bloco sólido no mundo final: superfície menos o vão, mais as ilhas voadoras."""
        from .core.cavemodel import solid
        return solid(self.cfg, self.rasters, self.items, self.cave, x, y, z, self.height(x, z)) | self.in_sky(x, y, z)

    def in_sky(self, x, y, z):
        from .core.skymodel import sky_solid
        return sky_solid(self.items, self.sky, x, y, z)


def _calm_near_water(cfg: WorldConfig, amp: np.ndarray, lakes, rivers) -> np.ndarray:
    """Zera o ruído fino perto da água: margem de lago ou rio que fura deixa a água vazar."""
    if not lakes and not rivers:
        return amp
    rows, cols = amp.shape
    gx, gz = cfg.grid_xz()
    out = amp.copy()
    lines = [(_segments(l.polygon, closed=True), 0.0) for l in lakes]
    lines += [(_segments(r.xz()), r.width / 2 + 6.0) for r in rivers]
    for i in range(0, rows, SUPERTILE_PX):
        for j in range(0, cols, SUPERTILE_PX):
            X, Z = np.meshgrid(gx[j:j + SUPERTILE_PX], gz[i:i + SUPERTILE_PX])
            f = np.ones(X.shape)
            for segs, off in lines:
                d = dist_to_segments(X, Z, segs, off + WATER_CALM + 32)
                f = np.minimum(f, smoothstep((d - off) / WATER_CALM))
            out[i:i + SUPERTILE_PX, j:j + SUPERTILE_PX] *= f
    # dentro dos lagos também
    from .terrain.shapes import inside_polygon
    for l in lakes:
        x0, z0, x1, z1 = l.bbox(RASTER_SCALE)
        j0, j1 = np.searchsorted(gx, [x0, x1])
        i0, i1 = np.searchsorted(gz, [z0, z1])
        if j1 <= j0 or i1 <= i0:
            continue
        X, Z = np.meshgrid(gx[j0:j1], gz[i0:i1])
        sub = out[i0:i1, j0:j1]
        sub[inside_polygon(X, Z, _segments(l.polygon, closed=True))] = 0.0
    return out


def _abyss_mask(cfg: WorldConfig, abysses, shape):
    """Pixels do raster (canto) dentro de algum abismo. None se não há abismo."""
    if not abysses:
        return None
    from .core.heightmodel import abyss_inside
    gx, gz = cfg.grid_xz()
    m = np.zeros(shape, dtype=bool)
    for a in abysses:
        x0, z0, x1, z1 = a.bbox(RASTER_SCALE)
        j0, j1 = np.searchsorted(gx, [x0, x1])
        i0, i1 = np.searchsorted(gz, [z0, z1])
        for i in range(i0, i1, 64):
            for j in range(j0, j1, 64):
                X, Z = np.meshgrid(gx[j:min(j + 64, j1)], gz[i:min(i + 64, i1)])
                m[i:i + X.shape[0], j:j + X.shape[1]] |= abyss_inside(a, X, Z)
    return m


def _sky_blocker(items: WorldItems):
    from .core.geom import bbox_overlaps
    boxes = [p.bbox(24) for p in items.pads] + [b for b in items.reserved] + [l.bbox(24) for l in items.lakes]
    # estradas e rios: pelos pontos (a caixa de um rio longo cobriria meio mapa); a água do jogo acha o chão
    # pelo heightmap, então ilha em cima de rio deixaria o rio seco
    pts = [(p[0], p[2]) for r in items.roads for p in r.points] + [(p[0], p[2]) for r in items.rivers for p in r.points]
    P = np.array(pts, dtype=np.float64) if pts else np.zeros((0, 2))

    def blocked(isl):
        b = isl.bbox(0)
        if any(bbox_overlaps(b, o) for o in boxes):
            return True
        if len(P):
            m = 48.0
            near = (P[:, 0] > b[0] - m) & (P[:, 0] < b[2] + m) & (P[:, 1] > b[1] - m) & (P[:, 1] < b[3] + m)
            return bool(near.any())
        return False
    return blocked


def build(design: Path) -> World:
    cfg = WorldConfig.load(design)
    terrain = Terrain.load(cfg, design)
    from .regions import Regions
    terrain.regions = Regions.load(design)
    ground16 = terrain.rasters_height_float()
    abysses = terrain.abysses()
    abyss_px = _abyss_mask(cfg, abysses, ground16.shape)
    drainage = None
    if terrain.erosion:
        from .terrain.erosion import erode
        # o abismo é um ralo para a drenagem (como o mar), mas o raster dentro dele fica como estava: o
        # passo 3b do heightmodel é que despenca o chão (um degrau de 150 blocos no raster daria ondulação
        # no Catmull-Rom em volta da borda)
        h_in = np.where(abyss_px, float(cfg.min_y), ground16) if abyss_px is not None else ground16
        eroded, drainage = erode(h_in, cfg.sea_level, terrain.erosion)
        ground16 = np.where(abyss_px, ground16, eroded) if abyss_px is not None else eroded
        f = drainage.cell // RASTER_SCALE
        drainage.origin = (cfg.min_x + RASTER_SCALE * (f - 1) / 2, cfg.min_z + RASTER_SCALE * (f - 1) / 2)
    height_q = cfg.encode_h(ground16 + 1.0)
    biomes = Biomes.load(design)
    biome = biomes.raster(cfg, height_q, terrain)
    rasters = Rasters(height_q=height_q, biome=biome)

    lakes, rivers = water.load(design)
    falls = []
    if terrain.drainage and drainage is not None:
        from .terrain.erosion import river_paths
        sp = terrain.drainage
        mr = sp.get("max_rivers", 30)
        group = None
        if isinstance(mr, dict):
            regs = terrain.regions

            def group(idx):
                x, z = drainage.world(np.array([idx]))
                k = int(regs.index_at(x, z)[0])
                return regs.list[k].id if k >= 0 else "*"
        else:
            mr = int(mr)
        paths = river_paths(drainage, float(sp.get("min_area_km2", 20)) * 1e6, mr, group=group)

        def ground_base(x, z):
            return base_height(cfg, rasters, x, z) - 1.0
        stop = None
        if abysses:
            from .core.heightmodel import abyss_inside, _abyss_segs
            from .terrain.shapes import dist_to_segments
            keep = float(sp.get("width", [5, 15])[1]) / 2 + 12.0

            def stop(xs, zs):
                cx, cz = np.asarray(xs, dtype=np.float64), np.asarray(zs, dtype=np.float64)
                out = np.zeros(cx.shape, dtype=bool)
                for a in abysses:
                    out |= abyss_inside(a, cx, cz) | (dist_to_segments(cx, cz, _abyss_segs(a), keep + 1) < keep)
                return out
        rivers += water.drainage_rivers(cfg, drainage, paths, sp, ground_base, rivers, stop=stop)
        if sp.get("falls"):
            falls = water.add_falls(cfg, drainage, rivers, sp["falls"], ground_base)

    amp = biomes.detail_raster(cfg, biome)
    amp = _calm_near_water(cfg, amp, lakes, rivers)
    rasters.detail = encode_detail(amp)

    items = WorldItems(lakes=[], rivers=rivers, patches=terrain.patches(), abysses=abysses)
    water.resolve_auto_levels(lakes, lambda x, z: final_height(cfg, rasters, items, x, z, roads=False) - 1.0)
    items.lakes = lakes
    world = World(cfg=cfg, biomes=biomes, rasters=rasters, items=items, terrain=terrain, drainage=drainage)
    world.regions = terrain.regions
    world.extra["falls"] = falls
    world.notes += [f"cachoeira no rio {f['river']} em ({f['x']:.0f}, {f['z']:.0f}): água em {f['top']}, cai até {f['bottom']}"
                    for f in falls]
    caves = caves_mod.load(design, cfg)
    world.caves = caves
    world.cave = caves.params

    world.road_spec = roads_mod.load_spec(design)
    from .build.kit import Kit
    world.kit = Kit.load(design)
    world.styles = settle._load_dir(design, "styles")

    # lugares: chão sem pads e sem estradas
    places = settle.build(design, cfg, lambda x, z: world.height(x, z, roads=False) - 1.0,
                          world.road_spec, rivers, caves=caves)
    items.patches += places.patches
    items.pads += places.pads
    items.pieces += places.pieces
    items.reserved += places.reserved
    items.roads += places.roads
    items.npcs += places.npcs
    world.templates.update(places.templates)
    world.mod_regions.update(places.regions)
    world.mod_zones.update(places.zones)
    world.places = places.info
    world.errors += places.errors
    world.notes += places.notes

    # estradas entre lugares: chão com pads e patches, sem estradas
    items.roads += roads_mod.build(world, world.road_spec, rivers,
                                   lambda x, z: world.height(x, z, roads=False) - 1.0)

    # dungeons (W6): salas e corredores são ar dentro dos templates; só a boca reserva a superfície
    world.dungeon_specs = dungeon_mod.load(design)
    dg = dungeon_mod.build(world, world.dungeon_specs)
    items.pieces += dg.pieces
    items.reserved += dg.reserved
    world.templates.update(dg.templates)
    world.mod_zones.update(dg.zones)
    world.mod_regions.update(dg.regions)
    world.errors += dg.errors
    world.notes += dg.notes
    world.extra["dungeons"] = dg.info

    # céu (W7): ilhas voadoras longe de lugar e estrada; o fundo nunca encosta no chão
    sky_spec = sky_mod.load(design)
    world.sky = sky_mod.params(cfg, sky_spec)
    sk = sky_mod.build(cfg, sky_spec, world.sky, lambda x, z: world.height(x, z) - 1.0,
                       blocked=_sky_blocker(items))
    items.islands = sk.islands
    world.errors += sk.errors
    world.notes += sk.notes

    # vão: câmaras, túneis desenhados e os túneis das estradas; cavernas naturais longe deles e das dungeons
    items.chambers = list(caves.chambers)
    items.tunnels = list(caves.tunnels) + roads_mod.tunnel_items(items.roads, world.road_spec)
    rasters.cave = caves_mod.raster(cfg, caves, terrain, height_q, items.chambers, items.tunnels, boxes=dg.boxes)
    world.extra["cave_params"] = caves.params.to_json() if caves.params else None

    # minérios por província e faixa de altura
    world.ores = ores_mod.load(design)
    world.errors += world.ores.errors
    rasters.ore = ores_mod.raster(cfg, world.ores, terrain, height_q)

    # flora desenhada (W6): árvores gigantes por último, longe de estrada, água e lugar
    world.flora = flora_mod.load(design)
    fl = flora_mod.build(world, world.flora)
    items.pieces += fl.pieces
    world.templates.update(fl.templates)
    world.notes += fl.notes
    world.errors += fl.errors
    world.extra["trees"] = fl.trees
    return world
