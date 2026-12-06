package com.oldstories.smithing;

import java.util.function.Consumer;

import com.oldstories.block.AnvilBlock;
import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlockEntity;
import com.oldstories.block.QuenchBarrelBlock;
import com.oldstories.block.QuenchBarrelBlockEntity;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemUtils;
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
 *
 * <p><b>Tenaz automática</b> (revisão O5b): no modo oficina, o clique de mão vazia que usa o que a tenaz já segura
 * (pousar, despejar, temperar, amolar, pôr a lâmina na bancada) põe a tenaz da hotbar na mão e age com ela
 * ({@link Workshop#autoTongs}). Pegar peça quente é com a tenaz na mão: a mão vazia queima. Com o martelo na mão, clicar na bigorna vazia pousa o que a tenaz
 * segura, para martelar em seguida.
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
                igniter = stack.is(Workshop.IGNITERS), piece = stack.is(Workshop.NESTABLE),
                ore = SmithMaterial.ofOre(stack) != null;
        if (!tongs && !fuel && !igniter && !piece && !ore) {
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
        ForgeHearthBlockEntity nest = nestAt(level, pos, core);   // cada bloco da fileira tem o seu ninho
        BlockPos at = nest.getBlockPos();
        boolean sneaking = player.isSecondaryUseActive();
        if (!tongs && !igniter && Smelting.forCrucible(nest.nest(), stack, sneaking)) {
            Smelting.addIngredient(sp, nest, stack, sneaking);  // minério de pé; carvão e lingote agachado (liga)
        } else if (tongs) {
            withTongs(sp, stack, nest.nest(), nest::setNest, at, "oldstories.workshop.nest_empty",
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
        } else if (ore) {
            Smelting.addIngredient(sp, nest, stack, sneaking);  // sem cadinho no ninho: a mensagem de pôr o cadinho
        } else if (Workshop.isHot(stack, level)) {
            Workshop.burn(sp);
        } else if (nest.nest().isEmpty()) {
            nest.setNest(stack.copyWithCount(1));
            stack.consume(1, player);
            Workshop.tongsSound(level, at);
        } else {
            say(sp, "oldstories.workshop.nest_full", ChatFormatting.GRAY);
        }
        return ItemInteractionResult.CONSUME;
    }

    /**
     * Clique de mão vazia no braseiro: pega a peça fria do ninho, ou mostra o calor e o carvão. Agachado, com o
     * cadinho ainda sem derreter, tira os ingredientes dele (5.2).
     */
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
        ForgeHearthBlockEntity nest = nestAt(level, pos, core);
        if (player.isSecondaryUseActive() && Smelting.isCrucible(nest.nest())) {
            CrucibleContents inside = CrucibleContents.of(nest.nest());
            if (inside != null && !inside.molten() && inside.count() > 0) {
                if (Workshop.claim(sp, core)) {
                    Smelting.takeIngredients(sp, nest);
                }
                return InteractionResult.CONSUME;
            }
        }
        ItemStack auto = Workshop.autoTongsFor(sp, nest.nest());
        if (!auto.isEmpty()) {
            if (Workshop.claim(sp, core)) {
                withTongs(sp, auto, nest.nest(), nest::setNest, nest.getBlockPos(), "oldstories.workshop.nest_empty",
                        "oldstories.workshop.nest_full");
            }
            return InteractionResult.CONSUME;
        }
        if (nest.nest().isEmpty()) {
            WorkshopConfig.Coal c = WorkshopConfig.get().coal();
            sp.displayClientMessage(Component.translatable("oldstories.workshop.status", Math.round(core.heat()),
                    String.format("%.1f", core.coal()), Math.round(c.max())).withStyle(ChatFormatting.GOLD), true);
            return InteractionResult.CONSUME;
        }
        if (Workshop.claim(sp, core)) {
            takeByHand(sp, nest.nest(), nest::setNest, nest.getBlockPos());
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
        int tongsSlot = Workshop.hotbarTongsSlot(player);
        ItemStack hotbarTongs = tongsSlot < 0 ? ItemStack.EMPTY : player.getInventory().items.get(tongsSlot);
        boolean hammerPlace = stack.is(block.setup().hammers()) && anvil.piece().isEmpty()
                && !Workshop.held(hotbarTongs).isEmpty();                // tenaz automática: pousa para martelar
        if (!hammer && !tongs && !place && !hammerPlace) {
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;     // o outro item age como sempre
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (Workshop.claimAt(sp, pos) == null) {
            return ItemInteractionResult.CONSUME;
        }
        if (SmithingSessions.busy(sp)) {
            return ItemInteractionResult.CONSUME;            // no meio de uma passada a peça não sai
        }
        if (hammerPlace) {
            anvil.setPiece(Workshop.held(hotbarTongs));
            Workshop.hold(hotbarTongs, ItemStack.EMPTY);
            Workshop.tongsSound(level, pos);
        } else if (hammer) {
            if (!player.getCooldowns().isOnCooldown(stack.getItem())) {
                player.getCooldowns().addCooldown(stack.getItem(), block.setup().strike().cooldown());
                Forging.hammer(sp, block, anvil, pos, state);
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

    /** Clique de mão vazia na bigorna: a tenaz automática pega ou pousa; sem ela, tira a peça fria. */
    public static InteractionResult anvilHand(Level level, BlockPos pos, Player player) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()
                || !(level.getBlockEntity(pos) instanceof AnvilBlockEntity anvil)) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return anvil.piece().isEmpty() ? InteractionResult.PASS : InteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (SmithingSessions.busy(sp)) {
            return InteractionResult.CONSUME;
        }
        ItemStack auto = Workshop.autoTongsFor(sp, anvil.piece());
        if (!auto.isEmpty()) {
            if (Workshop.claimAt(sp, pos) != null) {
                withTongs(sp, auto, anvil.piece(), anvil::setPiece, pos, "oldstories.workshop.anvil_empty",
                        "oldstories.workshop.anvil_full");
            }
            return InteractionResult.CONSUME;
        }
        if (anvil.piece().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (Workshop.claimAt(sp, pos) != null) {
            takeByHand(sp, anvil.piece(), anvil::setPiece, pos);
        }
        return InteractionResult.CONSUME;
    }

    // --- lingoteira (8.1)

    /** Tenaz com o cadinho derretido: despeja. Tenaz vazia: tira o lingote, mesmo quente (não o líquido). */
    public static ItemInteractionResult moldItem(ItemStack stack, Level level, BlockPos pos, Player player) {
        if (!stack.is(Workshop.TONGS) || player.isSpectator()
                || !(level.getBlockEntity(pos) instanceof IngotMoldBlockEntity mold)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (Workshop.claimAt(sp, pos) == null) {
            return ItemInteractionResult.CONSUME;
        }
        ItemStack held = Workshop.held(stack);
        if (!held.isEmpty()) {
            Smelting.pour(sp, stack, mold);
        } else if (mold.isEmpty()) {
            say(sp, "oldstories.smithing.mold_empty", ChatFormatting.GRAY);
        } else if (mold.isLiquid()) {
            say(sp, "oldstories.smithing.mold_liquid", ChatFormatting.GOLD);
        } else {
            Workshop.hold(stack, mold.take());
            Workshop.tongsSound(level, pos);
        }
        return ItemInteractionResult.CONSUME;
    }

    /**
     * Mão vazia na lingoteira: a tenaz automática despeja o cadinho derretido; sem ela, o lingote frio vai para a mão
     * e o quente queima.
     */
    public static InteractionResult moldHand(Level level, BlockPos pos, Player player) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()
                || !(level.getBlockEntity(pos) instanceof IngotMoldBlockEntity mold)) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return mold.isEmpty() ? InteractionResult.PASS : InteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        ItemStack auto = Workshop.autoTongs(sp, tongs -> {        // só despejar: tirar o lingote quente é na tenaz
            CrucibleContents contents = CrucibleContents.of(Workshop.held(tongs));
            return contents != null && contents.molten() && mold.isEmpty();
        });
        if (!auto.isEmpty()) {
            moldItem(auto, level, pos, player);
            return InteractionResult.CONSUME;
        }
        if (mold.isEmpty()) {
            return InteractionResult.PASS;
        }
        if (Workshop.claimAt(sp, pos) == null) {
            return InteractionResult.CONSUME;
        }
        if (mold.isLiquid() || mold.temperature() > WorkshopConfig.get().piece().hotAbove()) {
            Workshop.burn(sp);
        } else {
            ItemStack ingot = mold.take();
            Temperature.settle(ingot, level);
            player.setItemInHand(InteractionHand.MAIN_HAND, ingot);
            level.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, 0.3F, 0.9F);
        }
        return InteractionResult.CONSUME;
    }

    // --- barril de têmpera (8.4)

    /** Encher (balde d'água, óleo, sal na água), esvaziar (balde vazio) e temperar (tenaz com a peça forjada). */
    public static ItemInteractionResult barrelItem(ItemStack stack, Level level, BlockPos pos, Player player,
            InteractionHand hand) {
        if (stack.isEmpty() || player.isSpectator()
                || !(level.getBlockEntity(pos) instanceof QuenchBarrelBlockEntity barrel)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        boolean tongs = stack.is(Workshop.TONGS) && !Workshop.held(stack).isEmpty();
        boolean water = stack.is(Items.WATER_BUCKET), empty = stack.is(Items.BUCKET),
                oil = stack.is(Smithing.item("quench_oil")), salt = stack.is(Smithing.item("salt"));
        if (!tongs && !water && !empty && !oil && !salt) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (SmithingSessions.busy(sp) || Workshop.claimAt(sp, pos) == null) {
            return ItemInteractionResult.CONSUME;
        }
        QuenchBarrelBlock.Medium medium = barrel.medium();
        if (tongs) {
            Quenching.begin(sp, barrel, stack);
        } else if (water || oil) {
            if (medium != QuenchBarrelBlock.Medium.EMPTY) {
                say(sp, "oldstories.smithing.barrel_full", ChatFormatting.GRAY);
            } else {
                barrel.fill(water ? QuenchBarrelBlock.Medium.WATER : QuenchBarrelBlock.Medium.OIL);
                if (water) {
                    player.setItemInHand(hand, ItemUtils.createFilledResult(stack, player, new ItemStack(Items.BUCKET)));
                } else {
                    stack.consume(1, player);
                }
                level.playSound(null, pos, SoundEvents.BUCKET_EMPTY, SoundSource.BLOCKS, 0.8F, water ? 1F : 0.7F);
            }
        } else if (salt) {
            if (medium != QuenchBarrelBlock.Medium.WATER) {
                say(sp, "oldstories.smithing.salt_needs_water", ChatFormatting.GRAY);
            } else {
                barrel.fill(QuenchBarrelBlock.Medium.BRINE);
                stack.consume(1, player);
                level.playSound(null, pos, SoundEvents.SAND_PLACE, SoundSource.BLOCKS, 0.6F, 1.2F);
            }
        } else if (medium != QuenchBarrelBlock.Medium.EMPTY) {          // balde vazio: esvazia
            barrel.fill(QuenchBarrelBlock.Medium.EMPTY);
            if (medium == QuenchBarrelBlock.Medium.WATER) {
                player.setItemInHand(hand, ItemUtils.createFilledResult(stack, player, new ItemStack(Items.WATER_BUCKET)));
            }
            level.playSound(null, pos, SoundEvents.BUCKET_FILL, SoundSource.BLOCKS, 0.8F, 1F);
        }
        return ItemInteractionResult.CONSUME;
    }

    /**
     * Mão vazia no barril: a tenaz automática mergulha a peça forjada; sem peça, o barril diz para que o meio dele
     * serve (a têmpera é progressão: água, depois óleo, depois salmoura).
     */
    public static InteractionResult barrelHand(Level level, BlockPos pos, Player player) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()
                || !(level.getBlockEntity(pos) instanceof QuenchBarrelBlockEntity barrel)) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return InteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (SmithingSessions.busy(sp)) {
            return InteractionResult.CONSUME;
        }
        ItemStack auto = Workshop.autoTongs(sp, tongs -> {
            Workpiece work = Workpiece.of(Workshop.held(tongs));
            return work != null && work.step() == Workpiece.Step.FORGED;
        });
        if (!auto.isEmpty()) {
            if (Workshop.claimAt(sp, pos) != null) {
                Quenching.begin(sp, barrel, auto);
            }
            return InteractionResult.CONSUME;
        }
        QuenchBarrelBlock.Medium medium = barrel.medium();
        say(sp, medium == QuenchBarrelBlock.Medium.EMPTY ? "oldstories.smithing.barrel_uses"
                : "oldstories.quench_medium." + medium.getSerializedName() + ".use", ChatFormatting.GRAY);
        return InteractionResult.CONSUME;
    }

    // --- comum

    /** O bloco de braseiro clicado (o dono do ninho), ou a cabeça se não houver. */
    private static ForgeHearthBlockEntity nestAt(Level level, BlockPos pos, ForgeHearthBlockEntity core) {
        return level.getBlockEntity(pos) instanceof ForgeHearthBlockEntity block ? block : core;
    }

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
