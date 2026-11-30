package com.oldstories.block;

import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.oldstories.smithing.Sharpening;
import com.oldstories.smithing.SmithingSessions;
import com.oldstories.smithing.Station;
import com.oldstories.smithing.Workshop;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

/**
 * {@link ShapeBlock} com giro a pedal (o rebolo). O corpo parado é o modelo comum do bloco; a roda, a biela e o pedal
 * de {@link SpinMotion} são desenhados no cliente pelo {@code SpinPieceRenderer}. Colisão e contorno não se mexem.
 *
 * <p>Cada clique direito é uma pedalada (segurar o botão pedala em sequência). Ainda não amola nada: o mini-jogo, as
 * faíscas e moer a drusa são da O5 (docs/OFICIOS_FERRARIA.md; a lista está em
 * art/forge/fichas/item_grindstone_wheel.md, "Voltar nesta peça"). O rebolo da oficina (tag
 * {@code oldstories:workshop/grindstone}) só pedala com braseiro perto e direito de uso (O4).
 *
 * <p>Registrado pelo {@code ModBlocks} quando o {@code motion} da peça tem {@code "type": "spin"}.
 */
public class SpinShapeBlock extends ShapeBlock implements EntityBlock {
    private final SpinMotion motion;

    public SpinShapeBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            SpinMotion motion) {
        super(properties, shapes, collision, faces);
        this.motion = motion;
    }

    public SpinMotion motion() {
        return motion;
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SpinPieceBlockEntity(pos, state);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (player.isSpectator() || !(level.getBlockEntity(pos) instanceof SpinPieceBlockEntity piece)) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return InteractionResult.SUCCESS;
        }
        if (Station.of(state) == Station.GRINDSTONE) {              // o rebolo da oficina: braseiro e direito
            ServerPlayer sp = (ServerPlayer) player;
            if (SmithingSessions.busy(sp) || Workshop.claimAt(sp, pos) == null) {
                return InteractionResult.CONSUME;
            }
            ItemStack hand = player.getMainHandItem();
            if (hand.isEmpty()) {                                    // tenaz automática com a lâmina temperada
                ItemStack auto = Workshop.autoTongs(sp, tongs -> {
                    com.oldstories.smithing.Workpiece work = com.oldstories.smithing.Workpiece.of(Workshop.held(tongs));
                    return work != null && work.step() == com.oldstories.smithing.Workpiece.Step.QUENCHED;
                });
                hand = auto.isEmpty() ? hand : auto;
            }
            if (hand.is(Workshop.TONGS) && !Workshop.held(hand).isEmpty()) {
                Sharpening.begin(sp, pos, hand);                     // amolar a lâmina temperada
                return InteractionResult.CONSUME;
            }
            Sharpening.grind(sp, pos, hand);                         // moer drusa (se for o caso) também pedala
        }
        pedal(level, pos, state);
        return InteractionResult.CONSUME;
    }

    /** Uma pedalada: a roda ganha velocidade e range. Também chamada pela amolação, que pedala sozinha. */
    public void pedal(Level level, BlockPos pos, BlockState state) {
        if (!(level.getBlockEntity(pos) instanceof SpinPieceBlockEntity piece)) {
            return;
        }
        float speed = motion.kicked(piece.wheel(motion, 0F).speed());
        level.blockEvent(pos, this, SpinPieceBlockEntity.PEDAL_EVENT,
                Math.round(speed * SpinPieceBlockEntity.SPEED_STEPS));
        PieceMotion.Sound sound = motion.sound();
        if (sound != null) {
            level.playSound(null, pos, sound.event(), SoundSource.BLOCKS, sound.volume(), sound.pitch());
        }
    }

    @Override
    protected boolean triggerEvent(BlockState state, Level level, BlockPos pos, int id, int param) {
        BlockEntity piece = level.getBlockEntity(pos);
        return piece != null && piece.triggerEvent(id, param);
    }
}
