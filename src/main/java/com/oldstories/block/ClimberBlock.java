package com.oldstories.block;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.VineBlock;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Trepadeira que se anexa às faces (FORJA_ITENS_V3 5.7.2, {@code climber}): o VineBlock vanilla (mesmas
 * propriedades por face e o blockstate multipart do vine.json, escrito pela forja) sem crescer. Registrada sem
 * {@code randomTicks}; o override é a garantia.
 */
public class ClimberBlock extends VineBlock {
    public ClimberBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        // não cresce
    }
}
