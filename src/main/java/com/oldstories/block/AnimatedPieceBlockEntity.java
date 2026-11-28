package com.oldstories.block;

import com.oldstories.registry.ModAnimatedPieces;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * BlockEntity vazio de uma {@link AnimatedShapeBlock}: não guarda nada e não roda nada por tick (nem no servidor);
 * o ângulo sai do relógio do mundo, calculado no cliente.
 */
public class AnimatedPieceBlockEntity extends BlockEntity {
    public AnimatedPieceBlockEntity(BlockPos pos, BlockState state) {
        super(ModAnimatedPieces.BLOCK_ENTITY.get(), pos, state);
    }
}
