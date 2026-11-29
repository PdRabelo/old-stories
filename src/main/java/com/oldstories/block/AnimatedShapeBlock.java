package com.oldstories.block;

import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.oldstories.smithing.Station;
import com.oldstories.smithing.Workshop;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

/**
 * {@link ShapeBlock} com partes móveis (o fole da ferraria). O corpo parado continua sendo o modelo comum do bloco;
 * as partes de {@link PieceMotion} são desenhadas no cliente pelo {@code AnimatedPieceRenderer}. Colisão e contorno
 * são os da pose de repouso e não se mexem.
 *
 * <p>Parada até alguém clicar: cada clique direito é uma bombeada ({@link PieceMotion}). Se a peça é o fole de uma
 * oficina (tag {@code oldstories:workshop/bellows}), a bombeada pede braseiro perto e direito de uso, e sopra o
 * braseiro com a força do quanto o fole estava aberto (docs/OFICIOS_FERRARIA.md 6.3).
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

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (player.isSpectator() || !(level.getBlockEntity(pos) instanceof AnimatedPieceBlockEntity piece)) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return InteractionResult.SUCCESS;
        }
        if (piece.isBlowing(motion)) {
            return InteractionResult.CONSUME;
        }
        ForgeHearthBlockEntity core = null;
        if (Station.of(state) == Station.BELLOWS) {                 // o fole da oficina: só com braseiro e direito
            core = Workshop.claimAt((ServerPlayer) player, pos);
            if (core == null) {
                return InteractionResult.CONSUME;
            }
        }
        float strength = motion.openness(piece.angle(motion, 0F));
        level.blockEvent(pos, this, AnimatedPieceBlockEntity.PUMP_EVENT,
                Math.round(strength * AnimatedPieceBlockEntity.STRENGTH_STEPS));
        PieceMotion.Sound sound = motion.sound();
        if (sound != null) {                                        // sopro curto soa mais baixo
            level.playSound(null, pos, sound.event(), SoundSource.BLOCKS,
                    sound.volume() * (0.35F + 0.65F * strength), sound.pitch());
        }
        if (core != null) {
            switch (core.pump(strength)) {
                case OUT -> player.displayClientMessage(Component.translatable("oldstories.workshop.fire_out")
                        .withStyle(ChatFormatting.GRAY), true);
                case NO_COAL -> player.displayClientMessage(Component.translatable("oldstories.workshop.ash")
                        .withStyle(ChatFormatting.GRAY), true);
                case OK -> {
                }
            }
        }
        return InteractionResult.CONSUME;
    }

    @Override
    protected boolean triggerEvent(BlockState state, Level level, BlockPos pos, int id, int param) {
        BlockEntity piece = level.getBlockEntity(pos);
        return piece != null && piece.triggerEvent(id, param);
    }
}
