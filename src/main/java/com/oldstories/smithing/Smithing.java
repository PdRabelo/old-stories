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
import net.minecraft.world.level.Level;

/**
 * As regras do ciclo da ferraria que mais de um bloco usa (docs/OFICIOS_FERRARIA.md seção 8): DES, XP do ofício,
 * sons do JSON, a receita do metal, o lingote que vira peça em obra e o nome da peça conforme a etapa.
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
     * A receita que o jogador forja com este metal: a primeira conhecida ({@code known} no JSON ou lida no esboço,
     * seção 12) que aceita o metal e cabe no nível dele. Null se não há nenhuma. A tela de escolha chega com a
     * segunda receita.
     */
    @Nullable
    public static Map.Entry<ResourceLocation, SmithRecipe> recipeFor(ServerPlayer player, ResourceLocation material) {
        int level = ProfessionManager.level(player, WorkshopConfig.get().profession());
        for (ResourceLocation id : SmithRecipe.RECIPES.ids().stream().sorted().toList()) {
            SmithRecipe recipe = SmithRecipe.get(id);
            if ((recipe.known() || Sketches.knowledge(player).has(SmithSketch.Kind.RECIPE, id))
                    && recipe.results().containsKey(material) && level >= recipe.professionLevel()) {
                return Map.entry(id, recipe);
            }
        }
        return null;
    }

    /** O nível de ferraria do jogador. */
    public static int level(ServerPlayer player) {
        return ProfessionManager.level(player, WorkshopConfig.get().profession());
    }

    /** Se o jogador conhece a liga (5.2): {@code known} no JSON ou lida no esboço (seção 12). */
    public static boolean knowsAlloy(ServerPlayer player, ResourceLocation id, SmithAlloy alloy) {
        return alloy.known() || Sketches.knowledge(player).has(SmithSketch.Kind.ALLOY, id);
    }

    /** O lingote vira peça em obra da receita, com a mesma temperatura. */
    public static ItemStack toWorkpiece(ItemStack ingot, ResourceLocation material, ResourceLocation recipe,
            ServerPlayer author) {
        ItemStack stack = new ItemStack(item("workpiece"));
        Workpiece piece = new Workpiece(material, Optional.of(recipe), 0F, Workpiece.Step.CAST, 0, 0,
                Workpiece.Execution.EMPTY, Optional.of(author.getUUID()), author.getGameProfile().getName());
        piece.put(stack);
        Temperature t = ingot.get(ModDataComponents.TEMPERATURE.get());
        if (t != null) {
            stack.set(ModDataComponents.TEMPERATURE.get(), t);
        }
        name(stack, piece);
        return stack;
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

    public static Item item(String path) {
        return SmithMaterial.item(ResourceLocation.fromNamespaceAndPath("oldstories", path));
    }
}
