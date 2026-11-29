package com.oldstories.smithing;

import java.util.List;

import com.oldstories.block.AssemblyBenchBlockEntity;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/**
 * Montar (docs/OFICIOS_FERRARIA.md 8.6): na manta da bancada, a lâmina amolada e as partes da receita, cada uma na
 * sua casa (a lâmina na 0, as partes na ordem de {@code parts}). Com tudo no lugar, o martelo monta a arma do metal da
 * lâmina e grava nela as notas de cada etapa e o autor ({@link ForgedItem}); a qualidade, os afixos e a marca são da
 * O6. Mão vazia tira a última peça posta.
 */
public final class Assembling {
    private Assembling() {}

    public static ItemInteractionResult item(ItemStack stack, Level level, BlockPos pos, Player player) {
        if (stack.isEmpty() || player.isSpectator() || !(level.getBlockEntity(pos) instanceof AssemblyBenchBlockEntity bench)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        ItemStack fromTongs = stack.is(Workshop.TONGS) ? Workshop.held(stack) : ItemStack.EMPTY;
        boolean blade = isBlade(stack) || isBlade(fromTongs);
        int part = partSlot(bench, stack);
        boolean hammer = stack.is(Workshop.HAMMERS);
        if (!blade && part < 0 && !hammer) {
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (Workshop.claimAt(sp, pos) == null) {
            return ItemInteractionResult.CONSUME;
        }
        if (hammer) {
            assemble(sp, bench, pos);
        } else if (blade) {
            if (!bench.get(AssemblyBenchBlockEntity.BLADE).isEmpty()) {
                WorkshopActions.say(sp, "oldstories.smithing.bench_taken", ChatFormatting.GRAY);
            } else if (!fromTongs.isEmpty()) {
                bench.set(AssemblyBenchBlockEntity.BLADE, fromTongs);
                Workshop.hold(stack, ItemStack.EMPTY);
                Workshop.tongsSound(level, pos);
            } else if (Workshop.isHot(stack, level)) {
                Workshop.burn(sp);
            } else {
                bench.set(AssemblyBenchBlockEntity.BLADE, stack.copyWithCount(1));
                stack.consume(1, player);
                Workshop.tongsSound(level, pos);
            }
        } else if (!bench.get(part).isEmpty()) {
            WorkshopActions.say(sp, "oldstories.smithing.bench_taken", ChatFormatting.GRAY);
        } else {
            bench.set(part, stack.copyWithCount(1));
            stack.consume(1, player);
            level.playSound(null, pos, SoundEvents.WOOD_PLACE, SoundSource.BLOCKS, 0.4F, 1.3F);
        }
        return ItemInteractionResult.CONSUME;
    }

    public static InteractionResult hand(Level level, BlockPos pos, Player player) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()
                || !(level.getBlockEntity(pos) instanceof AssemblyBenchBlockEntity bench)) {
            return InteractionResult.PASS;
        }
        int last = -1;
        for (int i = AssemblyBenchBlockEntity.SLOTS - 1; i >= 0 && last < 0; i--) {
            if (!bench.get(i).isEmpty()) {
                last = i;
            }
        }
        if (last < 0) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return InteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (Workshop.claimAt(sp, pos) != null) {
            player.setItemInHand(InteractionHand.MAIN_HAND, bench.get(last).copy());
            bench.set(last, ItemStack.EMPTY);
        }
        return InteractionResult.CONSUME;
    }

    private static boolean isBlade(ItemStack stack) {
        Workpiece work = Workpiece.of(stack);
        return work != null && work.step() == Workpiece.Step.SHARPENED;
    }

    /** A casa da parte (1 em diante), pela receita da lâmina que já está na manta ou pela primeira que a lista. */
    private static int partSlot(AssemblyBenchBlockEntity bench, ItemStack stack) {
        if (stack.isEmpty()) {
            return -1;
        }
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        Workpiece blade = Workpiece.of(bench.get(AssemblyBenchBlockEntity.BLADE));
        if (blade != null && blade.recipe().isPresent()) {
            SmithRecipe recipe = SmithRecipe.get(blade.recipe().get());
            int i = recipe == null ? -1 : recipe.parts().indexOf(id);
            return i < 0 || i + 1 >= AssemblyBenchBlockEntity.SLOTS ? -1 : i + 1;
        }
        for (SmithRecipe recipe : SmithRecipe.RECIPES.all()) {
            int i = recipe.parts().indexOf(id);
            if (i >= 0 && i + 1 < AssemblyBenchBlockEntity.SLOTS) {
                return i + 1;
            }
        }
        return -1;
    }

    private static void assemble(ServerPlayer player, AssemblyBenchBlockEntity bench, BlockPos pos) {
        ItemStack bladeStack = bench.get(AssemblyBenchBlockEntity.BLADE);
        Workpiece blade = Workpiece.of(bladeStack);
        SmithRecipe recipe = blade == null ? null : blade.recipe().map(SmithRecipe::get).orElse(null);
        if (blade == null || recipe == null || blade.step() != Workpiece.Step.SHARPENED) {
            WorkshopActions.say(player, "oldstories.smithing.bench_need_blade", ChatFormatting.GRAY);
            return;
        }
        List<ResourceLocation> parts = recipe.parts();
        for (int i = 0; i < parts.size() && i + 1 < AssemblyBenchBlockEntity.SLOTS; i++) {
            ItemStack have = bench.get(i + 1);
            if (have.isEmpty() || !BuiltInRegistries.ITEM.getKey(have.getItem()).equals(parts.get(i))) {
                player.displayClientMessage(Component.translatable("oldstories.smithing.bench_need_part",
                        SmithMaterial.item(parts.get(i)).getDescription()).withStyle(ChatFormatting.GRAY), true);
                return;
            }
        }
        ResourceLocation resultId = recipe.results().get(blade.material());
        if (resultId == null) {
            WorkshopActions.say(player, "oldstories.smithing.no_recipe", ChatFormatting.GRAY);
            return;
        }
        ItemStack result = new ItemStack(SmithMaterial.item(resultId));
        result.set(ModDataComponents.FORGED.get(), new ForgedItem(blade.material(), blade.purity(),
                blade.recipe().get(), blade.tension(), blade.execution(), blade.author(), blade.authorName()));
        result.set(ModDataComponents.PURITY.get(), blade.purity());
        for (int i = 0; i < AssemblyBenchBlockEntity.SLOTS; i++) {
            bench.set(i, ItemStack.EMPTY);
        }
        player.swing(InteractionHand.MAIN_HAND, true);
        player.level().playSound(null, pos, SoundEvents.SMITHING_TABLE_USE, SoundSource.BLOCKS, 0.8F, 1F);
        player.getInventory().placeItemBackInInventory(result);
        Smithing.xp(player, recipe.xpFor("assemble"));
        player.displayClientMessage(Component.translatable("oldstories.smithing.assembled", result.getHoverName())
                .withStyle(ChatFormatting.GREEN), false);
    }
}
