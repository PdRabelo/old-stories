package com.oldstories.block;

import com.oldstories.registry.ModAnimatedPieces;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * BlockEntity de uma {@link SpinShapeBlock}: lembra a roda no instante da última pedalada. Não salva nada nem roda
 * por tick; servidor e cliente anotam o mesmo evento de bloco (que leva a velocidade nova), cada um no seu relógio,
 * e o ângulo sai da conta de {@link SpinMotion}. Peça recém-carregada está parada no ângulo de repouso.
 */
public class SpinPieceBlockEntity extends BlockEntity {
    static final int PEDAL_EVENT = 1;
    /** O evento de bloco só leva um byte: a velocidade viaja em décimos de grau por tick (até 25,5). */
    static final int SPEED_STEPS = 10;

    private SpinMotion.Wheel last;
    private long start;

    public SpinPieceBlockEntity(BlockPos pos, BlockState state) {
        super(ModAnimatedPieces.SPIN_ENTITY.get(), pos, state);
    }

    /** A roda agora. */
    public SpinMotion.Wheel wheel(SpinMotion motion, float partialTick) {
        if (level == null || last == null) {
            return new SpinMotion.Wheel(motion.rest(), 0F);
        }
        return motion.after(last, level.getGameTime() - start + partialTick);
    }

    @Override
    public boolean triggerEvent(int id, int param) {
        if (id == PEDAL_EVENT && level != null && getBlockState().getBlock() instanceof SpinShapeBlock block) {
            float angle = wheel(block.motion(), 0F).angle();
            last = new SpinMotion.Wheel(angle, param / (float) SPEED_STEPS);
            start = level.getGameTime();
            return true;
        }
        return super.triggerEvent(id, param);
    }
}
