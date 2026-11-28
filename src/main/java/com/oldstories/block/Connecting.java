package com.oldstories.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Bloco cujo estado depende dos vizinhos (coluna, viga, mesa: FORJA_ITENS_V3 5.7.2). O jogo recalcula sozinho na
 * colocação e no {@code updateShape}; o worldgen põe blocos sem atualizar vizinhos (o mundo é imutável), então
 * ele chama {@link #refresh} depois de colocar uma peça (interface para a sessão de worldgen, como a 6.9).
 */
public interface Connecting {
    /** O estado certo para esta posição, olhando os vizinhos (mantém as outras propriedades de {@code state}). */
    BlockState connectionState(LevelAccessor level, BlockPos pos, BlockState state);

    /**
     * Recalcula a peça em {@code pos} e as seis vizinhas, sem avisar mais ninguém (flag 2: só manda ao cliente).
     * Para o worldgen, depois de colocar.
     */
    static void refresh(LevelAccessor level, BlockPos pos) {
        apply(level, pos);
        for (Direction d : Direction.values()) {
            apply(level, pos.relative(d));
        }
    }

    private static void apply(LevelAccessor level, BlockPos pos) {
        BlockState state = level.getBlockState(pos);
        if (state.getBlock() instanceof Connecting c) {
            BlockState next = c.connectionState(level, pos, state);
            if (next != state) {
                level.setBlock(pos, next, 2);
            }
        }
    }
}
