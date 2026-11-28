package com.oldstories.worldgen;

import com.mojang.serialization.Codec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.material.Fluids;

/**
 * Enche lagos e rios do pacote até o nível de cada um (o terreno já foi escavado pela densidade).
 * Onde o nível do rio cai (fim de um patamar), a água da borda recebe um tick e despenca: cachoeira.
 * O mar não passa por aqui: abaixo do nível do mar o próprio gerador já põe água.
 */
public final class MapWaterFeature extends Feature<NoneFeatureConfiguration> {
    private static final int FLAGS = 2;

    public MapWaterFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        WorldGenLevel level = ctx.level();
        ChunkPos cp = new ChunkPos(ctx.origin());
        WorldData d = WorldData.get();
        RegionVectors rv = d.region(cp.getMinBlockX(), cp.getMinBlockZ());
        if (rv.lakes().isEmpty() && rv.rivers().isEmpty()) return false;

        BlockState water = Blocks.WATER.defaultBlockState();
        BlockState lava = Blocks.LAVA.defaultBlockState();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        BlockPos.MutableBlockPos side = new BlockPos.MutableBlockPos();
        double[] out = new double[3];
        boolean placed = false;

        for (int x = cp.getMinBlockX(); x <= cp.getMaxBlockX(); x++) {
            for (int z = cp.getMinBlockZ(); z <= cp.getMaxBlockZ(); z++) {
                double cx = x + 0.5, cz = z + 0.5;
                int top = Integer.MIN_VALUE;
                String bed = null;
                boolean isLava = false;
                for (RegionVectors.Lake l : rv.lakes()) {
                    if (cx < l.minX() || cx > l.maxX() || cz < l.minZ() || cz > l.maxZ()) continue;
                    if (Geom.pointInPolygon(cx, cz, l.xs(), l.zs()) && l.level() > top) {
                        top = l.level();
                        bed = l.bed();
                        isLava = l.lava();
                    }
                }
                for (RegionVectors.River r : rv.rivers()) {
                    Geom.polylineNearest(cx, cz, r.xs(), r.zs(), out);
                    if (out[0] < r.width() / 2.0) {
                        int lv = r.levels()[(int) out[2]];
                        if (lv > top) {
                            top = lv;
                            bed = r.bed();
                            isLava = false;
                        }
                    }
                }
                if (top == Integer.MIN_VALUE) continue;

                int ground = level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1;
                if (ground >= top) continue;
                pos.set(x, ground, z);
                if (!level.getBlockState(pos).isAir() && level.getFluidState(pos).isEmpty()) {
                    level.setBlock(pos, BlockStates.parse(bed), FLAGS);
                }
                for (int y = ground + 1; y <= top; y++) {
                    pos.set(x, y, z);
                    if (level.getBlockState(pos).isAir()) {
                        level.setBlock(pos, isLava ? lava : water, FLAGS);
                        placed = true;
                    }
                }
                // borda de patamar: se ao lado, no nível da água, há ar, a água precisa correr
                pos.set(x, top, z);
                for (Direction dir : Direction.Plane.HORIZONTAL) {
                    side.setWithOffset(pos, dir);
                    if (level.getBlockState(side).isAir()) {
                        if (isLava) level.scheduleTick(pos, Fluids.LAVA, Fluids.LAVA.getTickDelay(level));
                        else level.scheduleTick(pos, Fluids.WATER, Fluids.WATER.getTickDelay(level));
                        break;
                    }
                }
            }
        }
        return placed;
    }
}
