package com.oldstories.block;

import com.oldstories.registry.ModAnimatedPieces;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * BlockEntity de uma {@link AnimatedShapeBlock}: lembra só o último acionamento (quando e com que força). Não salva
 * nada nem roda por tick; servidor e cliente anotam o mesmo evento de bloco, cada um no seu relógio, e o ângulo sai
 * da conta de {@link PieceMotion}. Peça recém-carregada está parada, toda aberta.
 */
public class AnimatedPieceBlockEntity extends BlockEntity {
    static final int PUMP_EVENT = 1;
    /** O evento de bloco só leva um byte: a força viaja em centésimos. */
    static final int STRENGTH_STEPS = 100;

    private static final long IDLE = Long.MIN_VALUE;

    private long start = IDLE;
    private float strength;

    public AnimatedPieceBlockEntity(BlockPos pos, BlockState state) {
        super(ModAnimatedPieces.BLOCK_ENTITY.get(), pos, state);
    }

    /** O ângulo agora, em graus. */
    public float angle(PieceMotion motion, float partialTick) {
        if (level == null || start == IDLE) {
            return motion.max();
        }
        return motion.angle(level.getGameTime() - start + partialTick, strength);
    }

    /** Ainda fechando: o próximo acionamento tem que esperar o sopro acabar. */
    public boolean isBlowing(PieceMotion motion) {
        return level != null && start != IDLE && level.getGameTime() - start < motion.blowDuration(strength);
    }

    @Override
    public boolean triggerEvent(int id, int param) {
        if (id == PUMP_EVENT && level != null) {
            start = level.getGameTime();
            strength = param / (float) STRENGTH_STEPS;
            return true;
        }
        return super.triggerEvent(id, param);
    }
}
