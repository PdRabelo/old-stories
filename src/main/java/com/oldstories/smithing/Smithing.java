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

    /** O lingote vira peça em obra da receita, com a mesma temperatura. */
    public static ItemStack toWorkpiece(ItemStack ingot, ResourceLocation material, ResourceLocation recipe,
            ServerPlayer author) {
        ItemStack stack = new ItemStack(item("workpiece"));
        Workpiece piece = new Workpiece(material, Optional.of(recipe), 0F, 0F, Workpiece.Step.CAST, 0, 0, 0,
                Workpiece.Execution.EMPTY, Optional.of(author.getUUID()), author.getGameProfile().getName());
        piece.put(stack);
        Temperature t = ingot.get(ModDataComponents.TEMPERATURE.get());
        if (t != null) {
            stack.set(ModDataComponents.TEMPERATURE.get(), t);
        }
        name(stack, piece);
        return stack;
    }

    /** A peça rachou: vira sucata do metal, que volta ao cadinho como minério. */
    public static ItemStack toScrap(ItemStack stack, Workpiece piece) {
        SmithMaterial material = SmithMaterial.get(piece.material());
        Item scrapItem = material != null && material.scrap().isPresent() ? SmithMaterial.item(material.scrap().get())
                : Items.AIR;
        if (scrapItem == Items.AIR) {
            return ItemStack.EMPTY;
        }
        ItemStack scrap = new ItemStack(scrapItem);
        Temperature t = stack.get(ModDataComponents.TEMPERATURE.get());
        if (t != null) {
            scrap.set(ModDataComponents.TEMPERATURE.get(), t);
        }
        return scrap;
    }

    /**
     * O nome da peça conforme a família da receita e a etapa: "Peça de ferro em obra", "Lâmina de ferro forjada",
     * "Cabeça de ferro temperada" etc. (chaves {@code item.oldstories.workpiece.<família>.<etapa>}).
     */
    public static void name(ItemStack stack, Workpiece piece) {
        SmithRecipe recipe = piece.recipe().map(SmithRecipe::get).orElse(null);
        String family = recipe == null ? "blade" : recipe.family();
        String step = piece.step().getSerializedName();
        String key = piece.step() == Workpiece.Step.CAST ? "item.oldstories.workpiece.cast"
                : "item.oldstories.workpiece." + family + "." + step;
        stack.set(DataComponents.ITEM_NAME, Component.translatable(key, SmithMaterial.nameOf(piece.material())));
    }

    /** O degrau de meio de têmpera que a peça pede: o maior entre o da receita e o do metal (revisão O5b). */
    public static int quenchTier(Workpiece piece) {
        SmithMaterial material = SmithMaterial.get(piece.material());
        SmithRecipe recipe = piece.recipe().map(SmithRecipe::get).orElse(null);
        return Math.max(material == null ? 1 : material.work().quenchTier(), recipe == null ? 1 : recipe.quenchTier());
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
