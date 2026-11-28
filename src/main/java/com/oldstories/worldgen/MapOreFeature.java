package com.oldstories.worldgen;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import com.mojang.serialization.Codec;

import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.levelgen.feature.configurations.OreConfiguration;
import net.minecraft.world.level.levelgen.structure.templatesystem.TagMatchTest;

/**
 * Minérios do pacote (ores.json + raster/ore): cada chunk pega a província do pixel em que está e, para
 * cada regra dela, sorteia `count` veios em y dentro da faixa (uniforme ou trapézio, como o height_range
 * do vanilla) e chama o OreFeature do jogo. Uma regra com rarity N só vale em 1 chunk a cada N.
 * O sorteio sai da seed do mundo e do chunk: regenerar dá os mesmos veios. A ferramenta decide onde e
 * quanto; aqui só se sorteia e coloca.
 */
public final class MapOreFeature extends Feature<NoneFeatureConfiguration> {
    private static final Map<WorldData.OreRule, OreConfiguration> CONFIGS = new ConcurrentHashMap<>();

    public MapOreFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        WorldData d = WorldData.get();
        if (!d.present || d.ores.isEmpty()) return false;
        WorldGenLevel level = ctx.level();
        ChunkPos cp = new ChunkPos(ctx.origin());
        int province = d.oreProvince(cp.getMinBlockX() + 8, cp.getMinBlockZ() + 8);
        if (province < 0) return false;
        List<WorldData.OreRule> rules = d.ores.get(province);
        boolean placed = false;
        long worldSeed = level.getSeed();
        for (int i = 0; i < rules.size(); i++) {
            WorldData.OreRule r = rules.get(i);
            RandomSource random = RandomSource.create(worldSeed ^ Mth.getSeed(cp.x, 0x0E5 + i, cp.z));
            if (r.rarity() > 1 && random.nextInt(r.rarity()) != 0) continue;
            OreConfiguration config = CONFIGS.computeIfAbsent(r, MapOreFeature::config);
            for (int k = 0; k < r.count(); k++) {
                int x = cp.getMinBlockX() + random.nextInt(16);
                int z = cp.getMinBlockZ() + random.nextInt(16);
                int y = sampleY(r, random);
                if (y < level.getMinBuildHeight() || y >= level.getMaxBuildHeight()) continue;
                placed |= Feature.ORE.place(config, level, ctx.chunkGenerator(), random, new BlockPos(x, y, z));
            }
        }
        return placed;
    }

    /** Igual ao UniformHeight e ao TrapezoidHeight (plateau 0) do vanilla. */
    private static int sampleY(WorldData.OreRule r, RandomSource random) {
        int span = r.y1() - r.y0();
        if (span <= 0) return r.y0();
        if (!r.trapezoid()) return r.y0() + random.nextInt(span + 1);
        int half = span / 2;
        int rest = span - half;
        return r.y0() + Mth.randomBetweenInclusive(random, 0, rest) + Mth.randomBetweenInclusive(random, 0, half);
    }

    private static OreConfiguration config(WorldData.OreRule r) {
        List<OreConfiguration.TargetBlockState> targets = new ArrayList<>();
        targets.add(OreConfiguration.target(new TagMatchTest(BlockTags.STONE_ORE_REPLACEABLES), BlockStates.parse(r.block())));
        if (!r.deepslate().isEmpty()) {
            targets.add(OreConfiguration.target(new TagMatchTest(BlockTags.DEEPSLATE_ORE_REPLACEABLES),
                    BlockStates.parse(r.deepslate())));
        }
        return new OreConfiguration(targets, r.size(), r.airDiscard());
    }
}
