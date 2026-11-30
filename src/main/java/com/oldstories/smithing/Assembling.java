package com.oldstories.smithing;

import java.util.List;

import com.oldstories.block.AssemblyBenchBlockEntity;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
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
 * Montar (docs/OFICIOS_FERRARIA.md 8.6, revisto na O5b, seção 19): na manta da bancada, a peça amolada na casa 0 e os
 * <b>materiais comuns</b> da receita nas outras (couro, madeira, lingote; a receita diz quantos), cada um na casa da
 * ordem de {@code materials}. Com tudo no lugar, o martelo monta a arma do metal da peça e grava nela as notas de cada
 * etapa e o autor ({@link ForgedItem}). A nota da técnica vira a <b>qualidade</b> (O6): o degrau da tabela
 * {@code quality} do JSON da oficina, gravado no {@code equipment_state} com os multiplicadores dele. Mão vazia tira a última casa posta (a pilha inteira).
 */
public final class Assembling {
    private Assembling() {}

    public static ItemInteractionResult item(ItemStack stack, Level level, BlockPos pos, Player player) {
        if (stack.isEmpty() || player.isSpectator() || !(level.getBlockEntity(pos) instanceof AssemblyBenchBlockEntity bench)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        ItemStack fromTongs = stack.is(Workshop.TONGS) ? Workshop.held(stack) : ItemStack.EMPTY;
        boolean blade = isBlade(stack) || isBlade(fromTongs);
        boolean hammer = stack.is(Workshop.HAMMERS);
        int slot = blade || hammer ? -1 : materialSlot(bench, stack);
        if (!blade && slot < 0 && !hammer) {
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
            placeBlade(sp, bench, pos, stack, fromTongs);
        } else {
            placeMaterial(sp, bench, pos, slot, stack);
        }
        return ItemInteractionResult.CONSUME;
    }

    /** A peça amolada vai para a casa 0: da tenaz ou, fria, da mão. */
    static void placeBlade(ServerPlayer player, AssemblyBenchBlockEntity bench, BlockPos pos, ItemStack stack,
            ItemStack fromTongs) {
        Level level = player.level();
        if (!bench.get(AssemblyBenchBlockEntity.BLADE).isEmpty()) {
            WorkshopActions.say(player, "oldstories.smithing.bench_taken", ChatFormatting.GRAY);
        } else if (!fromTongs.isEmpty()) {
            bench.set(AssemblyBenchBlockEntity.BLADE, fromTongs);
            Workshop.hold(stack, ItemStack.EMPTY);
            Workshop.tongsSound(level, pos);
        } else if (Workshop.isHot(stack, level)) {
            Workshop.burn(player);
        } else {
            bench.set(AssemblyBenchBlockEntity.BLADE, stack.copyWithCount(1));
            stack.consume(1, player);
            Workshop.tongsSound(level, pos);
        }
    }

    /** Põe o material na casa dele, até a quantidade que a receita pede. */
    private static void placeMaterial(ServerPlayer player, AssemblyBenchBlockEntity bench, BlockPos pos, int slot,
            ItemStack stack) {
        SmithRecipe.Material material = materialFor(bench, slot, stack);
        ItemStack have = bench.get(slot);
        if (material == null || (!have.isEmpty() && !ItemStack.isSameItemSameComponents(have, stack))) {
            WorkshopActions.say(player, "oldstories.smithing.bench_taken", ChatFormatting.GRAY);
            return;
        }
        int missing = material.count() - have.getCount();
        if (missing <= 0) {
            WorkshopActions.say(player, "oldstories.smithing.bench_enough", ChatFormatting.GRAY);
            return;
        }
        int moved = Math.min(missing, stack.getCount());
        bench.set(slot, stack.copyWithCount(have.getCount() + moved));
        stack.consume(moved, player);
        player.level().playSound(null, pos, SoundEvents.WOOD_PLACE, SoundSource.BLOCKS, 0.4F, 1.3F);
    }

    public static InteractionResult hand(Level level, BlockPos pos, Player player) {
        if (player.isSpectator() || !player.getMainHandItem().isEmpty()
                || !(level.getBlockEntity(pos) instanceof AssemblyBenchBlockEntity bench)) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide() && bench.get(AssemblyBenchBlockEntity.BLADE).isEmpty()) {
            ServerPlayer sp = (ServerPlayer) player;                     // tenaz automática com a lâmina amolada
            ItemStack auto = Workshop.autoTongs(sp, tongs -> isBlade(Workshop.held(tongs)));
            if (!auto.isEmpty()) {
                if (Workshop.claimAt(sp, pos) != null) {
                    placeBlade(sp, bench, pos, auto, Workshop.held(auto));
                }
                return InteractionResult.CONSUME;
            }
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
            if (last == AssemblyBenchBlockEntity.BLADE && Workshop.isHot(bench.get(last), level)) {
                Workshop.burn(sp);
                return InteractionResult.CONSUME;
            }
            player.setItemInHand(InteractionHand.MAIN_HAND, bench.get(last).copy());
            bench.set(last, ItemStack.EMPTY);
        }
        return InteractionResult.CONSUME;
    }

    static boolean isBlade(ItemStack stack) {
        Workpiece work = Workpiece.of(stack);
        return work != null && work.step() == Workpiece.Step.SHARPENED;
    }

    /** A receita da peça que já está na manta, ou null. */
    private static SmithRecipe benchRecipe(AssemblyBenchBlockEntity bench) {
        Workpiece blade = Workpiece.of(bench.get(AssemblyBenchBlockEntity.BLADE));
        return blade == null ? null : blade.recipe().map(SmithRecipe::get).orElse(null);
    }

    /**
     * A casa (1 em diante) do material, pela receita da peça que já está na manta ou, sem peça, pela primeira receita
     * que usa o material. -1 se o item não é material de nenhuma.
     */
    private static int materialSlot(AssemblyBenchBlockEntity bench, ItemStack stack) {
        SmithRecipe recipe = benchRecipe(bench);
        if (recipe != null) {
            return indexIn(recipe, stack);
        }
        for (SmithRecipe r : SmithRecipe.RECIPES.all()) {
            int slot = indexIn(r, stack);
            if (slot >= 0) {
                return slot;
            }
        }
        return -1;
    }

    private static int indexIn(SmithRecipe recipe, ItemStack stack) {
        List<SmithRecipe.Material> materials = recipe.materials();
        for (int i = 0; i < materials.size() && i < SmithRecipe.MAX_MATERIALS; i++) {
            if (materials.get(i).matches(stack)) {
                return i + 1;
            }
        }
        return -1;
    }

    private static SmithRecipe.Material materialFor(AssemblyBenchBlockEntity bench, int slot, ItemStack stack) {
        SmithRecipe recipe = benchRecipe(bench);
        if (recipe != null) {
            return slot - 1 < recipe.materials().size() ? recipe.materials().get(slot - 1) : null;
        }
        for (SmithRecipe r : SmithRecipe.RECIPES.all()) {
            if (indexIn(r, stack) == slot) {
                return r.materials().get(slot - 1);
            }
        }
        return null;
    }

    private static void assemble(ServerPlayer player, AssemblyBenchBlockEntity bench, BlockPos pos) {
        ItemStack bladeStack = bench.get(AssemblyBenchBlockEntity.BLADE);
        Workpiece blade = Workpiece.of(bladeStack);
        SmithRecipe recipe = blade == null ? null : blade.recipe().map(SmithRecipe::get).orElse(null);
        if (blade == null || recipe == null || blade.step() != Workpiece.Step.SHARPENED) {
            WorkshopActions.say(player, "oldstories.smithing.bench_need_blade", ChatFormatting.GRAY);
            return;
        }
        List<SmithRecipe.Material> materials = recipe.materials();
        for (int i = 0; i < materials.size() && i < SmithRecipe.MAX_MATERIALS; i++) {
            SmithRecipe.Material material = materials.get(i);
            ItemStack have = bench.get(i + 1);
            if (!material.matches(have) || have.getCount() < material.count()) {
                int short_ = material.count() - (material.matches(have) ? have.getCount() : 0);
                player.displayClientMessage(Component.translatable("oldstories.smithing.bench_need_material",
                        short_, material.display()).withStyle(ChatFormatting.GRAY), true);
                return;
            }
        }
        ResourceLocation resultId = recipe.results().get(blade.material());
        if (resultId == null) {
            WorkshopActions.say(player, "oldstories.smithing.no_recipe", ChatFormatting.GRAY);
            return;
        }
        ItemStack result = new ItemStack(SmithMaterial.item(resultId));
        WorkshopConfig.Quality quality = WorkshopConfig.get().quality();
        float score = quality.score(blade.execution(), blade.tension());
        WorkshopConfig.Quality.Tier tier = quality.tierFor(score);
        result.set(ModDataComponents.FORGED.get(), new ForgedItem(blade.material(), blade.recipe().get(),
                blade.tension(), blade.execution(), blade.author(), blade.authorName(), score));
        result.set(ModDataComponents.EQUIPMENT_STATE.get(), new com.oldstories.equipment.EquipmentState(0, 0,
                tier.id(), tier.stats(), tier.durability()));
        for (int i = 0; i < AssemblyBenchBlockEntity.SLOTS; i++) {
            ItemStack have = bench.get(i);
            int used = i == 0 ? have.getCount() : i - 1 < materials.size() ? materials.get(i - 1).count() : 0;
            bench.set(i, have.getCount() > used ? have.copyWithCount(have.getCount() - used) : ItemStack.EMPTY);
        }
        player.swing(InteractionHand.MAIN_HAND, true);
        player.level().playSound(null, pos, SoundEvents.SMITHING_TABLE_USE, SoundSource.BLOCKS, 0.8F, 1F);
        player.getInventory().placeItemBackInInventory(result);
        Smithing.xp(player, recipe.xpFor("assemble"));
        player.displayClientMessage(Component.translatable("oldstories.smithing.assembled", result.getHoverName(),
                Component.translatable("oldstories.card.quality." + tier.id()), Math.round(score * 100))
                .withStyle(ChatFormatting.GREEN), false);
    }
}
