package com.oldstories.worldgen;

import com.mojang.serialization.Codec;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * Encosta íngreme troca o topo (grama, areia...) pelos blocos da regra do bioma (surface.json do pacote).
 * Inclinação = max(|h(x+1) - h(x-1)|, |h(z+1) - h(z-1)|) / 2 com a altura do TerrainModel, a mesma conta
 * de heightmodel.slope no Python (a prévia pinta igual). Roda antes de água, estradas e construções.
 */
public final class SlopeSurfaceFeature extends Feature<NoneFeatureConfiguration> {
    private static final int FLAGS = 2;
    private static final int SALT = 0x5107E;

    public SlopeSurfaceFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        WorldData d = WorldData.get();
        if (!d.present || d.steep.isEmpty()) return false;
        WorldGenLevel level = ctx.level();
        ChunkPos cp = new ChunkPos(ctx.origin());
        int x0 = cp.getMinBlockX(), z0 = cp.getMinBlockZ();

        // alturas de 18x18 colunas (o chunk e uma borda de 1)
        double[] hs = new double[18 * 18];
        for (int j = 0; j < 18; j++) {
            for (int i = 0; i < 18; i++) {
                hs[j * 18 + i] = TerrainModel.height(d, x0 - 1 + i, z0 - 1 + j);
            }
        }
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        boolean placed = false;
        for (int j = 1; j <= 16; j++) {
            for (int i = 1; i <= 16; i++) {
                int x = x0 - 1 + i, z = z0 - 1 + j;
                WorldData.SteepRule rule = d.steepRule(d.biomeIndex(x, z));
                if (rule == null) continue;
                double sx = Math.abs(hs[j * 18 + i + 1] - hs[j * 18 + i - 1]);
                double sz = Math.abs(hs[(j + 1) * 18 + i] - hs[(j - 1) * 18 + i]);
                if (Math.max(sx, sz) / 2.0 < rule.slope()) continue;
                int top = level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1;
                if (top < rule.minY()) continue;
                for (int k = 0; k < rule.depth(); k++) {
                    pos.set(x, top - k, z);
                    BlockState here = level.getBlockState(pos);
                    if (here.isAir() || !here.getFluidState().isEmpty()) break;
                    level.setBlock(pos, BlockStates.pick(rule.blocks(), x, z + k * 7919, SALT), FLAGS);
                    placed = true;
                }
            }
        }
        return placed;
    }
}
