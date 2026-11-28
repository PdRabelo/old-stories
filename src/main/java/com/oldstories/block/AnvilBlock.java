package com.oldstories.block;

import java.util.Set;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * A bigorna da ferraria: um {@link ShapeBlock} que segura UMA peça deitada na mesa.
 *
 * <ul>
 * <li>Clique direito com um item da tag {@code workable} e a mesa vazia: pousa um.
 * <li>Clique direito de mão vazia: tira a peça.
 * <li>Clique direito com um item da tag {@code hammers} e peça na mesa: pancada (som e faíscas). Ainda não muda a
 * peça: forma, tensão e notas são da etapa O5 de docs/OFICIOS_FERRARIA.md. Ligar ao braseiro e limitar quem usa é
 * da O4, e é nela que a peça quente passa a não sair daqui.
 * </ul>
 *
 * <p>Qualquer outro item segue o comportamento normal dele. Os números vêm do {@link AnvilSetup}. Registrado pelo
 * {@code ModBlocks} quando a linha de {@code oldstories_blocks.json} tem {@code anvil}.
 */
public class AnvilBlock extends ShapeBlock implements EntityBlock {
    private final AnvilSetup setup;

    public AnvilBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            AnvilSetup setup) {
        super(properties, shapes, collision, faces);
        this.setup = setup;
    }

    public AnvilSetup setup() {
        return setup;
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new AnvilBlockEntity(pos, state);
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        if (stack.isEmpty() || player.isSpectator() || !(level.getBlockEntity(pos) instanceof AnvilBlockEntity anvil)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (stack.is(setup.hammers()) && !anvil.piece().isEmpty()) {
            if (!level.isClientSide() && !player.getCooldowns().isOnCooldown(stack.getItem())) {
                player.getCooldowns().addCooldown(stack.getItem(), setup.strike().cooldown());
                strike((ServerLevel) level, pos, state);
            }
            return ItemInteractionResult.sidedSuccess(level.isClientSide());
        }
        if (stack.is(setup.workable()) && anvil.piece().isEmpty()) {
            if (!level.isClientSide()) {
                anvil.setPiece(stack.copyWithCount(1));
                stack.consume(1, player);
                level.playSound(null, pos, SoundEvents.ANVIL_HIT, SoundSource.BLOCKS, 0.25F, 1.2F);
            }
            return ItemInteractionResult.sidedSuccess(level.isClientSide());
        }
        return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;    // o outro item age como sempre
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()
                || !(level.getBlockEntity(pos) instanceof AnvilBlockEntity anvil) || anvil.piece().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide()) {
            ItemStack piece = anvil.piece().copy();
            anvil.setPiece(ItemStack.EMPTY);
            player.setItemInHand(InteractionHand.MAIN_HAND, piece);
            level.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, 0.3F, 0.9F);
        }
        return InteractionResult.sidedSuccess(level.isClientSide());
    }

    /** O ponto de pouso no mundo: o do JSON (frente para o norte) girado em volta de Y com a {@code facing}. */
    public Vec3 slotPosition(BlockPos pos, BlockState state) {
        double x = setup.slot().x() / 16.0 - 0.5, z = setup.slot().z() / 16.0 - 0.5;
        for (int i = PieceShapes.stepsOf(state.getValue(FACING)); i > 0; i--) {
            double turned = -z;                          // um quarto de volta: norte -> leste
            z = x;
            x = turned;
        }
        return new Vec3(pos.getX() + 0.5 + x, pos.getY() + setup.slot().y() / 16.0, pos.getZ() + 0.5 + z);
    }

    private void strike(ServerLevel level, BlockPos pos, BlockState state) {
        AnvilSetup.Strike strike = setup.strike();
        Vec3 at = slotPosition(pos, state);
        float pitch = Mth.lerp(level.getRandom().nextFloat(), strike.pitchMin(), strike.pitchMax());
        level.playSound(null, pos, strike.soundEvent(), SoundSource.BLOCKS, strike.volume(), pitch);
        for (AnvilSetup.Sparks sparks : strike.sparks()) {
            SimpleParticleType type = sparks.type();
            if (type != null) {
                double spread = sparks.spread() / 16.0;
                level.sendParticles(type, at.x, at.y + 0.1, at.z, sparks.count(), spread, 0.03, spread,
                        sparks.speed());
            }
        }
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && level.getBlockEntity(pos) instanceof AnvilBlockEntity anvil) {
            Containers.dropItemStack(level, pos.getX(), pos.getY() + 1.0, pos.getZ(), anvil.piece());
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
