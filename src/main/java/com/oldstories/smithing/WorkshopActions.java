package com.oldstories.smithing;

import java.util.function.Consumer;

import com.oldstories.block.AnvilBlock;
import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.block.ForgeHearthBlockEntity;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Os cliques nos blocos da oficina que pegam, põem e acendem (docs/OFICIOS_FERRARIA.md seções 6 e 7). Toda ação
 * passa pelo direito de uso ({@link Workshop#claimAt}), que também põe o jogador no modo oficina. O que muda a peça
 * (marteladas, têmpera, amolar) é da O5.
 *
 * <p>A <b>tenaz</b> é o único jeito de mexer em metal quente: com a tenaz vazia, clicar num lugar com peça pega a
 * peça; com a tenaz cheia, clicar num lugar vazio pousa. Sem tenaz, a peça fria vai e vem pela mão; a quente queima.
 */
public final class WorkshopActions {
    private WorkshopActions() {}

    // --- braseiro

    /** Clique com item no braseiro: carvão, acender, tenaz, pousar a peça fria no ninho. */
    public static ItemInteractionResult hearthItem(ItemStack stack, Level level, BlockPos pos, Player player,
            InteractionHand hand) {
        if (stack.isEmpty() || player.isSpectator()) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        boolean tongs = stack.is(Workshop.TONGS), fuel = stack.is(Workshop.FUEL),
                igniter = stack.is(Workshop.IGNITERS), piece = stack.is(Workshop.NESTABLE);
        if (!tongs && !fuel && !igniter && !piece) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        ForgeHearthBlockEntity core = Workshop.claimAt(sp, pos);
        if (core == null) {
            return ItemInteractionResult.CONSUME;
        }
        BlockPos at = core.getBlockPos();
        if (tongs) {
            withTongs(sp, stack, core.nest(), core::setNest, at, "oldstories.workshop.nest_empty",
                    "oldstories.workshop.nest_full");
        } else if (fuel) {
            if (core.addCoal()) {
                stack.consume(1, player);
                level.playSound(null, at, SoundEvents.STONE_PLACE, SoundSource.BLOCKS, 0.6F, 0.8F);
            } else {
                say(sp, "oldstories.workshop.coal_full", ChatFormatting.GRAY);
            }
        } else if (igniter) {
            switch (core.ignite()) {
                case LIT -> {
                    if (stack.isDamageableItem()) {
                        stack.hurtAndBreak(1, player, LivingEntity.getSlotForHand(hand));
                    } else {
                        stack.consume(1, player);
                    }
                    level.playSound(null, at, stack.is(Items.FIRE_CHARGE) ? SoundEvents.FIRECHARGE_USE
                            : SoundEvents.FLINTANDSTEEL_USE, SoundSource.BLOCKS, 1F, 1F);
                }
                case NO_COAL -> say(sp, "oldstories.workshop.no_coal", ChatFormatting.GRAY);
                case ALREADY -> say(sp, "oldstories.workshop.already_lit", ChatFormatting.GRAY);
            }
        } else if (Workshop.isHot(stack, level)) {
            Workshop.burn(sp);
        } else if (core.nest().isEmpty()) {
            core.setNest(stack.copyWithCount(1));
            stack.consume(1, player);
            Workshop.tongsSound(level, at);
        } else {
            say(sp, "oldstories.workshop.nest_full", ChatFormatting.GRAY);
        }
        return ItemInteractionResult.CONSUME;
    }

    /** Clique de mão vazia no braseiro: pega a peça fria do ninho, ou mostra o calor e o carvão. */
    public static InteractionResult hearthHand(Level level, BlockPos pos, Player player) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return InteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        ForgeHearthBlockEntity core = ForgeHearthBlockEntity.core(level, pos);
        if (core == null) {
            return InteractionResult.PASS;
        }
        if (core.nest().isEmpty()) {
            WorkshopConfig.Coal c = WorkshopConfig.get().coal();
            sp.displayClientMessage(Component.translatable("oldstories.workshop.status", Math.round(core.heat()),
                    String.format("%.1f", core.coal()), Math.round(c.max())).withStyle(ChatFormatting.GOLD), true);
            return InteractionResult.CONSUME;
        }
        if (Workshop.claim(sp, core)) {
            takeByHand(sp, core.nest(), core::setNest, core.getBlockPos());
        }
        return InteractionResult.CONSUME;
    }

    // --- bigorna

    /** Clique com item na bigorna: martelo (pancada), tenaz, pousar a peça fria. Outro item age como sempre. */
    public static ItemInteractionResult anvilItem(AnvilBlock block, ItemStack stack, BlockState state, Level level,
            BlockPos pos, Player player) {
        if (stack.isEmpty() || player.isSpectator() || !(level.getBlockEntity(pos) instanceof AnvilBlockEntity anvil)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        boolean hammer = stack.is(block.setup().hammers()) && !anvil.piece().isEmpty();
        boolean tongs = stack.is(Workshop.TONGS);
        boolean place = stack.is(block.setup().workable()) && anvil.piece().isEmpty();
        if (!hammer && !tongs && !place) {
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;     // o outro item age como sempre
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (Workshop.claimAt(sp, pos) == null) {
            return ItemInteractionResult.CONSUME;
        }
        if (hammer) {
            if (!player.getCooldowns().isOnCooldown(stack.getItem())) {
                player.getCooldowns().addCooldown(stack.getItem(), block.setup().strike().cooldown());
                block.strike((ServerLevel) level, pos, state);
            }
        } else if (tongs) {
            withTongs(sp, stack, anvil.piece(), anvil::setPiece, pos, "oldstories.workshop.anvil_empty",
                    "oldstories.workshop.anvil_full");
        } else if (Workshop.isHot(stack, level)) {
            Workshop.burn(sp);
        } else {
            anvil.setPiece(stack.copyWithCount(1));
            stack.consume(1, player);
            level.playSound(null, pos, SoundEvents.ANVIL_HIT, SoundSource.BLOCKS, 0.25F, 1.2F);
        }
        return ItemInteractionResult.CONSUME;
    }

    /** Clique de mão vazia na bigorna: tira a peça, se fria. */
    public static InteractionResult anvilHand(Level level, BlockPos pos, Player player) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()
                || !(level.getBlockEntity(pos) instanceof AnvilBlockEntity anvil) || anvil.piece().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return InteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (Workshop.claimAt(sp, pos) != null) {
            takeByHand(sp, anvil.piece(), anvil::setPiece, pos);
        }
        return InteractionResult.CONSUME;
    }

    // --- comum

    /** Tenaz cheia pousa no lugar vazio; tenaz vazia pega do lugar com peça. */
    private static void withTongs(ServerPlayer player, ItemStack tongs, ItemStack slot, Consumer<ItemStack> setSlot,
            BlockPos pos, String emptyKey, String fullKey) {
        ItemStack held = Workshop.held(tongs);
        if (!held.isEmpty()) {
            if (!slot.isEmpty()) {
                say(player, fullKey, ChatFormatting.GRAY);
                return;
            }
            setSlot.accept(held);
            Workshop.hold(tongs, ItemStack.EMPTY);
        } else {
            if (slot.isEmpty()) {
                say(player, emptyKey, ChatFormatting.GRAY);
                return;
            }
            Workshop.hold(tongs, slot.copy());
            setSlot.accept(ItemStack.EMPTY);
        }
        Workshop.tongsSound(player.level(), pos);
    }

    /** Pegar com a mão: a peça quente queima e fica; a fria vai para a mão. */
    private static void takeByHand(ServerPlayer player, ItemStack slot, Consumer<ItemStack> setSlot, BlockPos pos) {
        if (Workshop.isHot(slot, player.level())) {
            Workshop.burn(player);
            return;
        }
        ItemStack piece = slot.copy();
        Temperature.settle(piece, player.level());
        setSlot.accept(ItemStack.EMPTY);
        player.setItemInHand(InteractionHand.MAIN_HAND, piece);
        player.level().playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, 0.3F, 0.9F);
    }

    static void say(ServerPlayer player, String key, ChatFormatting color) {
        player.displayClientMessage(Component.translatable(key).withStyle(color), true);
    }
}
