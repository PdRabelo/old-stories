package com.oldstories.smithing;

import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlockEntity;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;

/**
 * Fundir (docs/OFICIOS_FERRARIA.md 8.1, revisto na O5b): encher o cadinho no ninho, derreter (no
 * {@link ForgeHearthBlockEntity}) e despejar na lingoteira com a tenaz. Sem pureza nem escória: o minério é minério,
 * e o que conta depois é a técnica.
 */
public final class Smelting {
    private Smelting() {}

    private static boolean isCrucible(ItemStack stack) {
        return stack.is(Smithing.item("crucible"));
    }

    /** Clique com minério (ou sucata) no braseiro: entra no cadinho que está no ninho. */
    public static void addOre(ServerPlayer player, ForgeHearthBlockEntity hearth, ItemStack ore) {
        ItemStack crucible = hearth.nest();
        if (!isCrucible(crucible)) {
            WorkshopActions.say(player, "oldstories.smithing.need_crucible", ChatFormatting.GRAY);
            return;
        }
        SmithMaterial material = SmithMaterial.ofOre(ore);
        ResourceLocation id = material.id();
        CrucibleContents contents = CrucibleContents.of(crucible);
        if (contents == null) {
            contents = CrucibleContents.EMPTY;
        }
        if (contents.molten()) {
            WorkshopActions.say(player, "oldstories.smithing.crucible_molten", ChatFormatting.GRAY);
            return;
        }
        if (contents.material().isPresent() && !contents.material().get().equals(id)) {
            WorkshopActions.say(player, "oldstories.smithing.crucible_other_metal", ChatFormatting.GRAY);
            return;
        }
        if (contents.ores() >= material.smelt().oresPerIngot()) {
            WorkshopActions.say(player, "oldstories.smithing.crucible_full", ChatFormatting.GRAY);
            return;
        }
        ItemStack next = crucible.copy();
        CrucibleContents.put(next, contents.add(id));
        hearth.setNest(next);
        ore.consume(1, player);
        Workshop.tongsSound(player.level(), hearth.getBlockPos());
        CrucibleContents now = CrucibleContents.of(next);
        player.displayClientMessage(Component.translatable("oldstories.smithing.crucible_count", now.ores(),
                material.smelt().oresPerIngot()).withStyle(ChatFormatting.GRAY), true);
    }

    /**
     * Tenaz com o cadinho derretido, clique na lingoteira vazia: despeja. O cadinho tem que estar ainda acima do calor
     * de fusão (esfriou, volta ao fogo).
     */
    public static void pour(ServerPlayer player, ItemStack tongs, IngotMoldBlockEntity mold) {
        ItemStack crucible = Workshop.held(tongs);
        CrucibleContents contents = CrucibleContents.of(crucible);
        if (contents == null || !contents.molten() || contents.material().isEmpty()) {
            WorkshopActions.say(player, "oldstories.smithing.nothing_to_pour", ChatFormatting.GRAY);
            return;
        }
        SmithMaterial material = SmithMaterial.get(contents.material().get());
        if (material == null) {
            return;
        }
        if (Temperature.of(crucible, player.level()) < material.smelt().meltHeat()) {
            WorkshopActions.say(player, "oldstories.smithing.solidified", ChatFormatting.GOLD);
            return;
        }
        if (!mold.isEmpty()) {
            WorkshopActions.say(player, "oldstories.smithing.mold_full", ChatFormatting.GRAY);
            return;
        }
        mold.cast(material, material.smelt().meltHeat(), player);
        CrucibleContents.put(crucible, null);                  // o cadinho volta vazio (e quente) para a tenaz
        Workshop.hold(tongs, crucible);
        player.swing(InteractionHand.MAIN_HAND, true);
        BlockPos pos = mold.getBlockPos();
        ((ServerLevel) player.level()).sendParticles(ParticleTypes.LAVA, pos.getX() + 0.5, pos.getY() + 0.5,
                pos.getZ() + 0.5, 5, 0.12, 0.05, 0.12, 0.0);
        Smithing.sound(player.level(), pos, Smithing.sounds().pour(), 0.8F, 1F);
        Smithing.xp(player, WorkshopConfig.get().smithing().smeltXp());
        WorkshopActions.say(player, "oldstories.smithing.poured", ChatFormatting.GREEN);
    }
}
