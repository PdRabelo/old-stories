"""JSONs de worldgen que vão dentro do mod (src/worldgen/resources). Mudou aqui, precisa recompilar.

Ficam no mod (e não no pacote do mundo) porque biomas precisam ser sincronizados com o cliente e o
preset precisa existir quando o mundo é criado. O pacote do mundo é que muda a cada iteração.

W5: a densidade final abre o vão (câmaras, túneis, cavernas: {"type": "oldstories:map_terrain",
"caves": true}); a inicial continua sem ele, porque é dela que o jogo tira a "superfície preliminar" e a
regra de superfície só põe grama/areia perto da superfície de verdade (above_preliminary_surface), não no
chão das cavernas. Minérios saíram dos biomas: uma feature só (oldstories:map_ores) lê as províncias do
pacote de mundo.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..pipeline import World

FEATURE_STEPS = 11
STEP_RAW = 0
STEP_LAKES = 1
STEP_SURFACE_STRUCTURES = 4
STEP_ORES = 6
STEP_VEGETAL = 9
STEP_LAST = 10

# features do mod, na ordem em que rodam (mesma ordem em todos os biomas)
MOD_FEATURES = {STEP_RAW: ["oldstories:cave_fluids", "oldstories:slope_surface"],
                STEP_LAKES: ["oldstories:map_water"],
                STEP_SURFACE_STRUCTURES: ["oldstories:roads", "oldstories:planned_pieces"],
                STEP_ORES: ["oldstories:map_ores"],
                STEP_LAST: ["oldstories:manual_pieces"]}

ZERO_ROUTER_FIELDS = ["barrier", "fluid_level_floodedness", "fluid_level_spread", "lava", "temperature",
                      "vegetation", "continents", "erosion", "depth", "ridges",
                      "vein_toggle", "vein_ridged", "vein_gap"]


def _color(hex_str: str) -> int:
    return int(hex_str.lstrip("#"), 16)


def _block(name: str) -> dict:
    return {"Name": name}


def _surface_rule(world: World) -> dict:
    seq = [{
        "type": "minecraft:condition",
        "if_true": {"type": "minecraft:vertical_gradient", "random_name": "minecraft:bedrock_floor",
                    "true_at_and_below": {"above_bottom": 0}, "false_at_and_above": {"above_bottom": 5}},
        "then_run": {"type": "minecraft:block", "result_state": _block("minecraft:bedrock")},
    }]
    floor = {"type": "minecraft:stone_depth", "offset": 0, "add_surface_depth": False,
             "secondary_depth_range": 0, "surface_type": "floor"}
    under = {"type": "minecraft:stone_depth", "offset": 0, "add_surface_depth": True,
             "secondary_depth_range": 0, "surface_type": "floor"}
    dry = {"type": "minecraft:water", "offset": -1, "surface_depth_multiplier": 0, "add_stone_depth": False}
    biomes = []
    for b in world.biomes.list:
        s = b.spec["surface"]
        biomes.append({
            "type": "minecraft:condition",
            "if_true": {"type": "minecraft:biome", "biome_is": [b.id]},
            "then_run": {"type": "minecraft:sequence", "sequence": [
                {"type": "minecraft:condition", "if_true": floor, "then_run": {"type": "minecraft:sequence", "sequence": [
                    {"type": "minecraft:condition", "if_true": dry,
                     "then_run": {"type": "minecraft:block", "result_state": _block(s["top"])}},
                    {"type": "minecraft:block", "result_state": _block(s["underwater"])},
                ]}},
                {"type": "minecraft:condition", "if_true": under,
                 "then_run": {"type": "minecraft:block", "result_state": _block(s["under"])}},
            ]},
        })
    # topo do bioma só perto da superfície de verdade (o chão das cavernas fica pedra)
    seq.append({"type": "minecraft:condition", "if_true": {"type": "minecraft:above_preliminary_surface"},
                "then_run": {"type": "minecraft:sequence", "sequence": biomes}})
    ds = world.cfg.deepslate
    if ds:
        seq.append({"type": "minecraft:condition",
                    "if_true": {"type": "minecraft:vertical_gradient", "random_name": "minecraft:deepslate",
                                "true_at_and_below": {"absolute": int(ds.get("bottom", 0))},
                                "false_at_and_above": {"absolute": int(ds.get("top", 8))}},
                    "then_run": {"type": "minecraft:block",
                                 "result_state": {"Name": "minecraft:deepslate", "Properties": {"axis": "y"}}}})
    return {"type": "minecraft:sequence", "sequence": seq}


def _noise_settings(world: World) -> dict:
    cfg = world.cfg
    router = {k: 0.0 for k in ZERO_ROUTER_FIELDS}
    router["initial_density_without_jaggedness"] = {"type": "oldstories:map_terrain"}
    router["final_density"] = {"type": "oldstories:map_terrain", "caves": True}
    return {
        "sea_level": cfg.sea_level,
        "disable_mob_generation": True,
        "aquifers_enabled": False,
        "ore_veins_enabled": False,
        "legacy_random_source": False,
        "default_block": _block("minecraft:stone"),
        "default_fluid": {"Name": "minecraft:water", "Properties": {"level": "0"}},
        "noise": {"min_y": cfg.min_y, "height": cfg.height, "size_horizontal": 1, "size_vertical": 2},
        "noise_router": router,
        "spawn_target": [{"temperature": [-1.0, 1.0], "humidity": [-1.0, 1.0], "continentalness": [-1.0, 1.0],
                          "erosion": [-1.0, 1.0], "depth": 0.0, "weirdness": [-1.0, 1.0], "offset": 0.0}],
        "surface_rule": _surface_rule(world),
    }


def _biome(world: World, b) -> dict:
    s = b.spec
    features = [[] for _ in range(FEATURE_STEPS)]
    for step, ids in MOD_FEATURES.items():
        features[step] = list(ids)
    mine = set(_biome_vegetation(b))
    features[STEP_VEGETAL] = [f for f in _vegetal_order(world) if f in mine]
    effects = {"sky_color": _color(s.get("sky_color", "#78a7ff")), "fog_color": _color(s.get("fog_color", "#c0d8ff")),
               "water_color": _color(s.get("water_color", "#3f76e4")),
               "water_fog_color": _color(s.get("water_fog_color", "#050533"))}
    if "grass_color" in s:
        effects["grass_color"] = _color(s["grass_color"])
    if "foliage_color" in s:
        effects["foliage_color"] = _color(s["foliage_color"])
    # o ar do lugar: pó no ar, som de fundo e sons soltos. `sound` pode ser do jogo ou do sounds.json do mod
    if "particle" in s:
        effects["particle"] = {"options": {"type": s["particle"]["type"]}, "probability": float(s["particle"]["probability"])}
    if "additions_sound" in s:
        effects["additions_sound"] = {"sound": {"sound_id": s["additions_sound"]["sound"]},
                                      "tick_chance": float(s["additions_sound"]["tick_chance"])}
    if "ambient_sound" in s:
        effects["ambient_sound"] = {"sound_id": s["ambient_sound"]}
    return {"has_precipitation": bool(s.get("precipitation", True)), "temperature": float(s["temperature"]),
            "downfall": float(s["downfall"]), "effects": effects,
            "spawners": {}, "spawn_costs": {}, "carvers": {}, "features": features}


def _vegetal_order(world: World) -> list[str]:
    """Ordem global das features de vegetação (o jogo exige a mesma ordem relativa em todos os biomas)."""
    order = []
    for b in world.biomes.list:
        for f in _biome_vegetation(b):
            if f not in order:
                order.append(f)
    return order


def _short(b) -> str:
    return b.id.split(":")[1]


def _biome_vegetation(b) -> list[str]:
    """Árvores do bioma (placed features geradas, com o filtro not_reserved) e depois a vegetação vanilla."""
    trees = [f"oldstories:wg_trees_{_short(b)}_{i}" for i in range(len(b.spec.get("trees", [])))]
    return trees + list(b.spec.get("vegetation", []))


# muda de árvore -> muda que precisa sobreviver no lugar (filtro would_survive)
SAPLING = {"birch": "birch_sapling", "super_birch_bees": "birch_sapling", "spruce": "spruce_sapling",
           "pine": "spruce_sapling", "mega_spruce": "spruce_sapling", "mega_pine": "spruce_sapling",
           "dark_oak": "dark_oak_sapling", "acacia": "acacia_sapling", "jungle_tree": "jungle_sapling",
           "mega_jungle_tree": "jungle_sapling", "mangrove": "mangrove_propagule", "tall_mangrove": "mangrove_propagule",
           "cherry": "cherry_sapling"}


def _tree_placed(t: dict) -> dict:
    feature = t["feature"]
    sap = SAPLING.get(feature.split(":")[1], "oak_sapling")
    placement = [{"type": "minecraft:count", "count": int(t.get("count", 1))}]
    if int(t.get("rarity", 1)) > 1:
        placement.append({"type": "minecraft:rarity_filter", "chance": int(t["rarity"])})
    placement += [
        {"type": "minecraft:in_square"},
        {"type": "minecraft:surface_water_depth_filter", "max_water_depth": 0},
        {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR"},
        {"type": "oldstories:not_reserved"},
        {"type": "minecraft:block_predicate_filter",
         "predicate": {"type": "minecraft:would_survive",
                       "state": {"Name": f"minecraft:{sap}", "Properties": {"stage": "0"}}}},
        {"type": "minecraft:biome"},
    ]
    return {"feature": feature, "placement": placement}


def files(world: World) -> dict[str, dict]:
    out = {}
    cfg = world.cfg
    dimension = "minecraft:overworld"
    if (cfg.min_y, cfg.height) != (-64, 384):
        dimension = "oldstories:overworld"
        out["data/oldstories/dimension_type/overworld.json"] = {
            "min_y": cfg.min_y, "height": cfg.height, "logical_height": cfg.height,
            "ambient_light": 0.0, "coordinate_scale": 1.0,
            "effects": "minecraft:overworld", "infiniburn": "#minecraft:infiniburn_overworld",
            "has_skylight": True, "has_ceiling": False, "has_raids": True,
            "bed_works": True, "respawn_anchor_works": False, "natural": True,
            "piglin_safe": False, "ultrawarm": False,
            "monster_spawn_block_light_limit": 0,
            "monster_spawn_light_level": {"type": "minecraft:uniform", "min_inclusive": 0, "max_inclusive": 7},
        }
    out["data/minecraft/worldgen/world_preset/normal.json"] = {
        "dimensions": {"minecraft:overworld": {
            "type": dimension,
            "generator": {"type": "minecraft:noise", "settings": "oldstories:overworld",
                          "biome_source": {"type": "oldstories:map", "biomes": [b.id for b in world.biomes.list]}},
        }}}
    out["data/oldstories/worldgen/noise_settings/overworld.json"] = _noise_settings(world)
    for b in world.biomes.list:
        ns, name = b.id.split(":")
        out[f"data/{ns}/worldgen/biome/{name}.json"] = _biome(world, b)
    for step_ids in MOD_FEATURES.values():
        for fid in step_ids:
            name = fid.split(":")[1]
            out[f"data/oldstories/worldgen/configured_feature/{name}.json"] = {"type": fid, "config": {}}
            out[f"data/oldstories/worldgen/placed_feature/{name}.json"] = {"feature": fid, "placement": []}
    for b in world.biomes.list:
        for i, t in enumerate(b.spec.get("trees", [])):
            out[f"data/oldstories/worldgen/placed_feature/wg_trees_{_short(b)}_{i}.json"] = _tree_placed(t)
    return out


def write(world: World, resources: Path) -> list[str]:
    """Reescreve src/worldgen/resources inteiro. Devolve os arquivos que mudaram."""
    new = {k: (json.dumps(v, indent=2, ensure_ascii=False) + "\n").encode("utf-8") for k, v in files(world).items()}
    changed = []
    old = {}
    if resources.exists():
        for f in resources.rglob("*.json"):
            old[f.relative_to(resources).as_posix()] = f.read_bytes()
        shutil.rmtree(resources)
    for rel, blob in new.items():
        if old.get(rel) != blob:
            changed.append(rel)
        f = resources / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(blob)
    changed += [rel for rel in old if rel not in new]
    return sorted(changed)
