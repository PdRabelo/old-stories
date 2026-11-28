package com.oldstories.worldgen;

import com.mojang.serialization.Codec;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * Seca o vão abaixo do nível do mar. Com os aquíferos desligados, o gerador enche de água todo ar abaixo
 * do nível do mar (e de lava abaixo de y -54), inclusive câmaras, túneis e cavernas. Aqui, coluna a
 * coluna onde há vão (CaveModel), todo fluido abaixo da superfície do pacote (y &lt; h - 0.5, que sem o vão
 * seria rocha) vira ar, ou lava abaixo de lava_below. Roda primeiro no passo 0, antes de qualquer outra
 * feature. W7: na coluna dentro de um abismo (que vai até o fundo do mundo) todo fluido abaixo do nível do
 * mar vira ar. Nada de design aqui: a superfície, o vão e o abismo vêm do pacote.
 */
public final class CaveFluidsFeature extends Feature<NoneFeatureConfiguration> {
    private static final int FLAGS = 2;

    public CaveFluidsFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        WorldData d = WorldData.get();
        if (!d.present) return false;
        WorldGenLevel level = ctx.level();
        ChunkPos cp = new ChunkPos(ctx.origin());
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        CaveModel.Column col = new CaveModel.Column();
        BlockState air = Blocks.AIR.defaultBlockState();
        BlockState lava = Blocks.LAVA.defaultBlockState();
        int lavaBelow = d.caves != null ? d.caves.lavaBelow() : Integer.MIN_VALUE;
        int bottom = level.getMinBuildHeight() + 1;
        boolean changed = false;
        RegionVectors rv = d.region(cp.getMinBlockX(), cp.getMinBlockZ());
        for (int x = cp.getMinBlockX(); x <= cp.getMaxBlockX(); x++) {
            for (int z = cp.getMinBlockZ(); z <= cp.getMaxBlockZ(); z++) {
                if (inAbyss(rv, x + 0.5, z + 0.5)) {
                    for (int y = bottom - 1; y < d.seaLevel; y++) {
                        pos.set(x, y, z);
                        BlockState here = level.getBlockState(pos);
                        if (!here.getFluidState().isEmpty()) {
                            level.setBlock(pos, air, FLAGS);
                            changed = true;
                        }
                    }
                    continue;
                }
                double h = TerrainModel.height(d, x, z);
                CaveModel.fill(d, x, z, h, col);
                if (!col.any()) continue;
                // mais alto bloco que a superfície deixa sólido: y < h - 0.5
                int top = Math.min(d.seaLevel - 1, (int) Math.ceil(h - 0.5) - 1);
                for (int y = Math.max(bottom, col.minY); y <= top; y++) {
                    pos.set(x, y, z);
                    BlockState here = level.getBlockState(pos);
                    if (here.getFluidState().isEmpty()) continue;
                    BlockState want = y < lavaBelow ? lava : air;
                    if (here != want) {
                        level.setBlock(pos, want, FLAGS);
                        changed = true;
                    }
                }
            }
        }
        return changed;
    }

    private static boolean inAbyss(RegionVectors rv, double cx, double cz) {
        for (RegionVectors.Abyss a : rv.abysses()) {
            if (a.inBox(cx, cz) && Geom.pointInPolygon(cx, cz, a.xs(), a.zs())) return true;
        }
        return false;
    }
}
