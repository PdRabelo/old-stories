package com.oldstories.worldgen;

import java.util.List;
import java.util.stream.Stream;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;

import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.biome.Climate;

/**
 * Bioma de cada posição lido do raster de biomas do pacote de mundo.
 * "biomes" lista todos os biomas possíveis (escrito pela ferramenta no preset do mundo); o índice do
 * raster é resolvido pelos ids de biomes.json do pacote.
 */
public final class MapBiomeSource extends BiomeSource {
    public static final MapCodec<MapBiomeSource> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Biome.CODEC.listOf().fieldOf("biomes").forGetter(s -> s.biomes)
    ).apply(i, MapBiomeSource::new));

    private final List<Holder<Biome>> biomes;
    private volatile Mapping mapping;

    private record Mapping(int epoch, Holder<Biome>[] byIndex) {}

    public MapBiomeSource(List<Holder<Biome>> biomes) {
        this.biomes = biomes;
    }

    @Override
    protected MapCodec<? extends BiomeSource> codec() {
        return CODEC;
    }

    @Override
    protected Stream<Holder<Biome>> collectPossibleBiomes() {
        return biomes.stream();
    }

    @Override
    public Holder<Biome> getNoiseBiome(int qx, int qy, int qz, Climate.Sampler sampler) {
        WorldData d = WorldData.get();
        Holder<Biome>[] byIndex = mapping(d).byIndex();
        int idx = d.biomeIndex((qx << 2) + 2, (qz << 2) + 2);
        if (idx < 0) idx = 0;
        if (idx < byIndex.length && byIndex[idx] != null) return byIndex[idx];
        return biomes.get(0);
    }

    @SuppressWarnings("unchecked")
    private Mapping mapping(WorldData d) {
        Mapping m = mapping;
        if (m != null && m.epoch() == d.epoch) return m;
        Holder<Biome>[] byIndex = new Holder[d.biomeIds.size()];
        for (int i = 0; i < byIndex.length; i++) {
            ResourceLocation id = d.biomeIds.get(i);
            for (Holder<Biome> h : biomes) {
                if (h.unwrapKey().map(k -> k.location().equals(id)).orElse(false)) {
                    byIndex[i] = h;
                    break;
                }
            }
            if (byIndex[i] == null) {
                OldStories.LOGGER.error("Bioma {} do pacote não está no preset do mundo; usando {}. "
                        + "Rode osw datapack, recompile e crie o mundo de novo.", id, biomes.get(0).unwrapKey().map(Object::toString).orElse("?"));
            }
        }
        m = new Mapping(d.epoch, byIndex);
        mapping = m;
        return m;
    }
}
