package com.oldstories.block;

import java.util.Set;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * {@link ShapeBlock} com partes móveis (o fole da ferraria). O corpo parado continua sendo o modelo comum do bloco;
 * as partes de {@link PieceMotion} são desenhadas no cliente pelo {@code AnimatedPieceRenderer}. O BlockEntity só
 * existe para o jogo chamar o renderizador. Colisão e contorno são os da pose de repouso e não se mexem.
 *
 * <p>Registrado pelo {@code ModBlocks} quando a linha de {@code oldstories_blocks.json} tem {@code motion}.
 */
public class AnimatedShapeBlock extends ShapeBlock implements EntityBlock {
    private final PieceMotion motion;

    public AnimatedShapeBlock(Properties properties, PieceShapes shapes, boolean collision,
            Set<PieceParts.Mount> faces, boolean seat, double seatHeight, PieceMotion motion) {
        super(properties, shapes, collision, faces, seat, seatHeight);
        this.motion = motion;
    }

    public PieceMotion motion() {
        return motion;
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new AnimatedPieceBlockEntity(pos, state);
    }
}
