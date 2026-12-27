package com.oldstories.worldgen;

import com.mojang.serialization.MapCodec;
import com.oldstories.OldStories;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.levelgen.DensityFunction;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.levelgen.placement.PlacementModifierType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Peças do gerador de mundo. Os JSONs que as usam (preset, ruído, biomas) são escritos pela ferramenta
 * worldgen/ em src/worldgen/resources; os dados do mundo ficam em &lt;mundo&gt;/oldstories/worldgen/.
 */
public final class WorldgenRegistries {
    private WorldgenRegistries() {}

    public static final DeferredRegister<MapCodec<? extends BiomeSource>> BIOME_SOURCES =
            DeferredRegister.create(Registries.BIOME_SOURCE, OldStories.MODID);
    public static final DeferredRegister<MapCodec<? extends DensityFunction>> DENSITY_FUNCTIONS =
            DeferredRegister.create(Registries.DENSITY_FUNCTION_TYPE, OldStories.MODID);
    public static final DeferredRegister<Feature<?>> FEATURES =
            DeferredRegister.create(Registries.FEATURE, OldStories.MODID);
    public static final DeferredRegister<PlacementModifierType<?>> PLACEMENT_MODIFIERS =
            DeferredRegister.create(Registries.PLACEMENT_MODIFIER_TYPE, OldStories.MODID);

    public static final DeferredHolder<MapCodec<? extends BiomeSource>, MapCodec<MapBiomeSource>> MAP_BIOMES =
            BIOME_SOURCES.register("map", () -> MapBiomeSource.CODEC);
    public static final DeferredHolder<MapCodec<? extends DensityFunction>, MapCodec<MapTerrainDensity>> MAP_TERRAIN =
            DENSITY_FUNCTIONS.register("map_terrain", () -> MapTerrainDensity.CODEC.codec());

    public static final DeferredHolder<Feature<?>, CaveFluidsFeature> CAVE_FLUIDS =
            FEATURES.register("cave_fluids", () -> new CaveFluidsFeature(NoneFeatureConfiguration.CODEC));
    public static final DeferredHolder<Feature<?>, MapOreFeature> MAP_ORES =
            FEATURES.register("map_ores", () -> new MapOreFeature(NoneFeatureConfiguration.CODEC));
    public static final DeferredHolder<Feature<?>, SlopeSurfaceFeature> SLOPE_SURFACE =
            FEATURES.register("slope_surface", () -> new SlopeSurfaceFeature(NoneFeatureConfiguration.CODEC));
    public static final DeferredHolder<Feature<?>, MapWaterFeature> MAP_WATER =
            FEATURES.register("map_water", () -> new MapWaterFeature(NoneFeatureConfiguration.CODEC));
    public static final DeferredHolder<Feature<?>, RoadFeature> ROADS =
            FEATURES.register("roads", () -> new RoadFeature(NoneFeatureConfiguration.CODEC));
    public static final DeferredHolder<Feature<?>, PlannedPiecesFeature> PLANNED_PIECES =
            FEATURES.register("planned_pieces", () -> new PlannedPiecesFeature(NoneFeatureConfiguration.CODEC));

    public static final DeferredHolder<Feature<?>, ManualPiecesFeature> MANUAL_PIECES =
            FEATURES.register("manual_pieces", () -> new ManualPiecesFeature(NoneFeatureConfiguration.CODEC));

    public static final DeferredHolder<PlacementModifierType<?>, PlacementModifierType<NotReservedPlacement>> NOT_RESERVED =
            PLACEMENT_MODIFIERS.register("not_reserved",
                    () -> (PlacementModifierType<NotReservedPlacement>) () -> NotReservedPlacement.CODEC);

    public static void register(IEventBus modBus) {
        BIOME_SOURCES.register(modBus);
        DENSITY_FUNCTIONS.register(modBus);
        FEATURES.register(modBus);
        PLACEMENT_MODIFIERS.register(modBus);
    }
}
