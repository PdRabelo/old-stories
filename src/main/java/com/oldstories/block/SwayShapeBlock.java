package com.oldstories.block;

import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.oldstories.registry.ModAnimatedPieces;

import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Peça pendurada que balança com o vento ({@link Sway}): os achados do rio, a nepente. O modelo é o do blockstate,
 * mas quem o desenha é o {@code SwayPieceRenderer}, girado; na malha do chunk ela não entra. Colisão e contorno são
 * os da peça parada. Com {@link Sag} (o varal), o modelo do blockstate só vale para o item: o desenho no mundo é a
 * corda com barriga e o pano, e só o pano balança.
 */
public class SwayShapeBlock extends LookShapeBlock implements EntityBlock {
    private final Sway sway;
    @Nullable
    private final Sag sag;

    public SwayShapeBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            int looks, Sway sway, @Nullable Sag sag) {
        super(properties, shapes, collision, faces, looks);
        this.sway = sway;
        this.sag = sag;
    }

    public Sway sway() {
        return sway;
    }

    @Nullable
    public Sag sag() {
        return sag;
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.ENTITYBLOCK_ANIMATED;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SwayPieceBlockEntity(pos, state);
    }

    /** Bate de leve quando a rajada passa. */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        PieceMotion.Sound sound = sway.sound();
        if (sound != null && random.nextFloat() < sway.soundChance()
                && Sway.gust(level.getGameTime(), pos.getX(), pos.getZ()) > Sway.KNOCK_GUST) {
            level.playLocalSound(pos, sound.event(), SoundSource.AMBIENT, sound.volume(),
                    sound.pitch() * (0.85F + 0.3F * random.nextFloat()), false);
        }
    }

    /** Sem dados: existe só para o jogo chamar o desenho. */
    public static class SwayPieceBlockEntity extends BlockEntity {
        public SwayPieceBlockEntity(BlockPos pos, BlockState state) {
            super(ModAnimatedPieces.SWAY_ENTITY.get(), pos, state);
        }
    }
}
