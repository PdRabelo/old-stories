package com.oldstories.smithing;

import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlockEntity;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/**
 * Fundir (docs/OFICIOS_FERRARIA.md 8.1): encher o cadinho no ninho, derreter (no {@link ForgeHearthBlockEntity}),
 * raspar a escória e despejar na lingoteira com a tenaz. O lingote sai com a pureza média do que entrou, menos o que
 * ficou de escória.
 */
public final class Smelting {
    private Smelting() {}

    private static boolean isCrucible(ItemStack stack) {
        return stack.is(Smithing.item("crucible"));
    }

    /** Clique com minério (ou sucata) no braseiro: entra no cadinho que está no ninho. */
    public static void addOre(ServerPlayer player, ForgeHearthBlockEntity core, ItemStack ore) {
        ItemStack crucible = core.nest();
        if (!isCrucible(crucible)) {
            WorkshopActions.say(player, "oldstories.smithing.need_crucible", ChatFormatting.GRAY);
            return;
        }
        SmithMaterial material = SmithMaterial.ofOre(ore);
        ResourceLocation id = material.id();
        CrucibleContents contents = CrucibleContents.of(crucible);
        if (contents == null) {
            contents = new CrucibleContents(java.util.Optional.empty(), 0, 0, 0, false);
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
        Integer purity = ore.get(ModDataComponents.PURITY.get());
        ItemStack next = crucible.copy();
        CrucibleContents.put(next, contents.add(id, purity == null ? material.smelt().defaultPurity() : purity));
        core.setNest(next);
        ore.consume(1, player);
        Workshop.tongsSound(player.level(), core.getBlockPos());
        CrucibleContents now = CrucibleContents.of(next);
        player.displayClientMessage(Component.translatable("oldstories.smithing.crucible_count", now.ores(),
                material.smelt().oresPerIngot()).withStyle(ChatFormatting.GRAY), true);
    }

    /** Clique com o raspador: tira um tanto da escória do cadinho derretido. */
    public static void scrape(ServerPlayer player, ForgeHearthBlockEntity core, ItemStack scraper) {
        ItemStack crucible = core.nest();
        CrucibleContents contents = isCrucible(crucible) ? CrucibleContents.of(crucible) : null;
        if (contents == null || !contents.molten()) {
            WorkshopActions.say(player, "oldstories.smithing.nothing_to_scrape", ChatFormatting.GRAY);
            return;
        }
        if (contents.slag() <= 0) {
            WorkshopActions.say(player, "oldstories.smithing.clean", ChatFormatting.GREEN);
            return;
        }
        if (player.getCooldowns().isOnCooldown(scraper.getItem())) {
            return;
        }
        player.getCooldowns().addCooldown(scraper.getItem(), WorkshopConfig.get().smithing().scrapeCooldown());
        ItemStack next = crucible.copy();
        CrucibleContents.put(next, contents.scrape());
        core.setNest(next);
        player.swing(InteractionHand.MAIN_HAND, true);
        Vec3 at = core.nestPoint();
        ((ServerLevel) player.level()).sendParticles(ParticleTypes.SMOKE, at.x, at.y + 0.15, at.z, 4, 0.1, 0.02, 0.1,
                0.01);
        Smithing.sound(player.level(), core.getBlockPos(), Smithing.sounds().scrape(), 0.4F, 1.4F);
        if (contents.slag() - 1 <= 0) {
            WorkshopActions.say(player, "oldstories.smithing.clean", ChatFormatting.GREEN);
        }
    }

    /**
     * Tenaz com o cadinho derretido, clique na lingoteira vazia: despeja. O cadinho tem que estar ainda acima do calor
     * de fusão (esfriou, volta ao fogo). A escória que sobrou baixa a pureza.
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
        int purity = Math.max(1, contents.averagePurity() - contents.slag() * material.smelt().slagPenalty());
        mold.cast(material, purity, material.smelt().meltHeat(), player);
        CrucibleContents.put(crucible, null);                  // o cadinho volta vazio (e quente) para a tenaz
        Workshop.hold(tongs, crucible);
        player.swing(InteractionHand.MAIN_HAND, true);
        BlockPos pos = mold.getBlockPos();
        ((ServerLevel) player.level()).sendParticles(ParticleTypes.LAVA, pos.getX() + 0.5, pos.getY() + 0.5,
                pos.getZ() + 0.5, 5, 0.12, 0.05, 0.12, 0.0);
        Smithing.sound(player.level(), pos, Smithing.sounds().pour(), 0.8F, 1F);
        Smithing.xp(player, WorkshopConfig.get().smithing().smeltXp());
        if (contents.slag() > 0) {
            player.displayClientMessage(Component.translatable("oldstories.smithing.poured_slag", purity)
                    .withStyle(ChatFormatting.GOLD), true);
        } else {
            player.displayClientMessage(Component.translatable("oldstories.smithing.poured", purity)
                    .withStyle(ChatFormatting.GREEN), true);
        }
    }
}
