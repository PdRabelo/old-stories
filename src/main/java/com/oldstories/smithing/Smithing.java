package com.oldstories.smithing;

import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;
import com.oldstories.profession.ProfessionManager;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;

/**
 * As regras do ciclo da ferraria que mais de um bloco usa (docs/OFICIOS_FERRARIA.md seção 8): DES, XP do ofício,
 * sons do JSON, a receita do metal, o lingote que vira peça em obra, a peça que racha em sucata e o nome da peça
 * conforme a etapa.
 */
public final class Smithing {
    private Smithing() {}

    public static int dexterity(ServerPlayer player) {
        return PlayerStatsManager.get(player).getAttribute(RpgAttribute.DEXTERITY);
    }

    public static void xp(ServerPlayer player, int amount) {
        if (amount > 0) {
            ProfessionManager.addXp(player, WorkshopConfig.get().profession(), amount);
        }
    }

    public static void sound(Level level, BlockPos pos, ResourceLocation id, float volume, float pitch) {
        level.playSound(null, pos, WorkshopConfig.Sounds.event(id), SoundSource.BLOCKS, volume, pitch);
    }

    public static WorkshopConfig.Sounds sounds() {
        return WorkshopConfig.get().smithing().sounds();
    }

    /**
     * A receita que o jogador forja com este metal: a primeira conhecida (no piloto, as com {@code known}; os esboços
     * são da O8) que aceita o metal e cabe no nível dele. Null se não há nenhuma. A tela de escolha chega com a
     * segunda receita.
     */
    @Nullable
    public static Map.Entry<ResourceLocation, SmithRecipe> recipeFor(ServerPlayer player, ResourceLocation material) {
        int level = ProfessionManager.level(player, WorkshopConfig.get().profession());
        for (ResourceLocation id : SmithRecipe.RECIPES.ids().stream().sorted().toList()) {
            SmithRecipe recipe = SmithRecipe.get(id);
            if (recipe.known() && recipe.results().containsKey(material) && level >= recipe.professionLevel()) {
                return Map.entry(id, recipe);
            }
        }
        return null;
    }

    /** O lingote vira peça em obra da receita, com a mesma pureza e a mesma temperatura. */
    public static ItemStack toWorkpiece(ItemStack ingot, ResourceLocation material, ResourceLocation recipe,
            ServerPlayer author) {
        ItemStack stack = new ItemStack(item("workpiece"));
        Integer purity = ingot.get(ModDataComponents.PURITY.get());
        Workpiece piece = new Workpiece(material, purity == null ? SmithMaterial.get(material).smelt().defaultPurity()
                : purity, Optional.of(recipe), 0F, 0F, Workpiece.Step.CAST, 0, 0, 0, Workpiece.Execution.EMPTY,
                Optional.of(author.getUUID()), author.getGameProfile().getName());
        piece.put(stack);
        Temperature t = ingot.get(ModDataComponents.TEMPERATURE.get());
        if (t != null) {
            stack.set(ModDataComponents.TEMPERATURE.get(), t);
        }
        name(stack, piece);
        return stack;
    }

    /** A peça rachou: vira sucata do metal, com menos pureza, que volta ao cadinho como minério. */
    public static ItemStack toScrap(ItemStack stack, Workpiece piece) {
        SmithMaterial material = SmithMaterial.get(piece.material());
        Item scrapItem = material != null && material.scrap().isPresent() ? SmithMaterial.item(material.scrap().get())
                : Items.AIR;
        if (scrapItem == Items.AIR) {
            return ItemStack.EMPTY;
        }
        ItemStack scrap = new ItemStack(scrapItem);
        int loss = material.work().scrapPurityLoss();
        scrap.set(ModDataComponents.PURITY.get(), Math.max(1, piece.purity() - loss));
        Temperature t = stack.get(ModDataComponents.TEMPERATURE.get());
        if (t != null) {
            scrap.set(ModDataComponents.TEMPERATURE.get(), t);
        }
        return scrap;
    }

    /** O nome da peça conforme a etapa: "Peça de ferro em obra", "Lâmina de ferro forjada" etc. */
    public static void name(ItemStack stack, Workpiece piece) {
        SmithMaterial material = SmithMaterial.get(piece.material());
        String metal = material == null ? "?" : material.name();
        stack.set(DataComponents.ITEM_NAME, Component.translatable("item.oldstories.workpiece." + piece.step()
                .getSerializedName(), metal));
    }

    /** As trincas que a tensão mostra (0 a 2): a partir de {@code crack_from} e na metade do caminho até 100. */
    public static int cracks(SmithMaterial material, float tension) {
        float from = material.work().crackFrom();
        if (tension < from) {
            return 0;
        }
        return tension < (from + 100F) / 2F ? 1 : 2;
    }

    public static Item item(String path) {
        return SmithMaterial.item(ResourceLocation.fromNamespaceAndPath("oldstories", path));
    }
}
