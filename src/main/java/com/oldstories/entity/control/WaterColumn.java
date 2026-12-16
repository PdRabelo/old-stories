package com.oldstories.entity.control;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.material.FluidState;

/**
 * A coluna d'água de um ponto: a superfície (Y da lâmina) e o fundo (Y do topo do bloco embaixo da água). Usada
 * pelo nado para manter o mob dentro d'água, escolher pontos de passeio e de spawn e decidir onde saltar.
 */
public final class WaterColumn {
    /** Quantos blocos a busca anda para cima ou para baixo. */
    private static final int REACH = 24;

    private WaterColumn() {
    }

    public static boolean isWater(BlockGetter level, BlockPos pos) {
        return level.getFluidState(pos).is(FluidTags.WATER);
    }

    /** Y da superfície da água acima de {@code pos} (inclusive), ou NaN se {@code pos} não tem água. */
    public static double surface(BlockGetter level, BlockPos pos) {
        if (!isWater(level, pos)) {
            return Double.NaN;
        }
        BlockPos.MutableBlockPos cursor = pos.mutable();
        for (int i = 0; i < REACH; i++) {
            cursor.move(Direction.UP);
            if (!isWater(level, cursor)) {
                cursor.move(Direction.DOWN);
                FluidState top = level.getFluidState(cursor);
                return cursor.getY() + top.getHeight(level, cursor);
            }
        }
        return cursor.getY() + 1.0;
    }

    /** Y do fundo da água abaixo de {@code pos} (inclusive), ou NaN se {@code pos} não tem água. */
    public static double floor(BlockGetter level, BlockPos pos) {
        if (!isWater(level, pos)) {
            return Double.NaN;
        }
        BlockPos.MutableBlockPos cursor = pos.mutable();
        for (int i = 0; i < REACH; i++) {
            cursor.move(Direction.DOWN);
            if (!isWater(level, cursor)) {
                return cursor.getY() + 1.0;
            }
        }
        return cursor.getY();
    }

    /**
     * O primeiro bloco com água na coluna de (x, z), procurando de {@code fromY} para baixo por até
     * {@code down} blocos (passando pelo ar acima da lâmina); null se não acha.
     */
    public static BlockPos findBelow(BlockGetter level, int x, int fromY, int z, int down) {
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos(x, fromY, z);
        for (int i = 0; i <= down; i++, cursor.move(Direction.DOWN)) {
            if (isWater(level, cursor)) {
                return cursor.immutable();
            }
            if (!level.getBlockState(cursor).getCollisionShape(level, cursor).isEmpty()) {
                return null;
            }
        }
        return null;
    }
}
