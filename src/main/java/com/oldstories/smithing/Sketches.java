package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import com.oldstories.network.SyncSmithKnowledgePayload;
import com.oldstories.profession.ProfessionManager;
import com.oldstories.registry.ModAttachments;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Esboços e o que o jogador sabe (docs/OFICIOS_FERRARIA.md seção 12, O8-4). Um esboço ensina uma receita de arma ou
 * uma liga ({@link SmithSketch}). Ler (clique direito) pede o ofício de ferreiro e o nível do que ele ensina; abaixo
 * do nível, ou já sabendo, o esboço fica. Lido, ensina para sempre e é consumido.
 *
 * <p>Conhecer = {@code "known": true} no JSON (todo mundo sabe) ou ter lido o esboço ({@link SmithKnowledge}). A
 * bigorna ({@link Smithing#recipeFor}) e o cadinho ({@link Smithing#knowsAlloy}) perguntam aqui.
 */
public final class Sketches {
    private Sketches() {}

    public static SmithKnowledge knowledge(ServerPlayer player) {
        return player.getData(ModAttachments.SMITH_KNOWLEDGE.get());
    }

    /** O nível pedido, o nome e se todo mundo já sabe; null se o id não existe nos dados. */
    public record Target(int level, Component name, boolean common) {}

    @Nullable
    public static Target target(SmithSketch.Kind kind, ResourceLocation id) {
        if (kind == SmithSketch.Kind.ALLOY) {
            SmithAlloy alloy = SmithAlloy.get(id);
            return alloy == null ? null : new Target(alloy.professionLevel(), alloy.displayName(), alloy.known());
        }
        SmithRecipe recipe = SmithRecipe.get(id);
        return recipe == null ? null : new Target(recipe.professionLevel(), SmithRecipe.nameOf(id), recipe.known());
    }

    public static boolean knows(ServerPlayer player, SmithSketch.Kind kind, ResourceLocation id) {
        Target t = target(kind, id);
        return (t != null && t.common()) || knowledge(player).has(kind, id);
    }

    /** Clique direito com o esboço: lê, se der. Devolve true se ensinou (e consumiu um). */
    public static boolean read(ServerPlayer player, ItemStack stack) {
        SmithSketch sketch = SmithSketch.of(stack);
        if (sketch == null) {
            say(player, Component.translatable("oldstories.sketch.blank"), ChatFormatting.GRAY);
            return false;
        }
        Target target = target(sketch.kind(), sketch.id());
        if (target == null) {
            say(player, Component.translatable("oldstories.sketch.unreadable"), ChatFormatting.GRAY);
            return false;
        }
        ResourceLocation craft = WorkshopConfig.get().profession();
        if (!ProfessionManager.has(player, craft)) {
            say(player, Component.translatable("oldstories.sketch.no_craft"), ChatFormatting.GRAY);
            return false;
        }
        if (knows(player, sketch.kind(), sketch.id())) {
            say(player, Component.translatable("oldstories.sketch.known", target.name()), ChatFormatting.GRAY);
            return false;
        }
        if (Smithing.level(player) < target.level()) {
            say(player, Component.translatable("oldstories.sketch.too_low", target.level()), ChatFormatting.GOLD);
            return false;
        }
        knowledge(player).learn(sketch.kind(), sketch.id());
        stack.consume(1, player);
        player.level().playSound(null, player.blockPosition(), SoundEvents.BOOK_PAGE_TURN, SoundSource.PLAYERS, 1F,
                1F);
        say(player, Component.translatable(sketch.kind() == SmithSketch.Kind.ALLOY ? "oldstories.sketch.learned_alloy"
                : "oldstories.sketch.learned_recipe", target.name()), ChatFormatting.GREEN);
        sync(player);
        return true;
    }

    /** Aprende sem esboço (comando de GM); false se o id não existe ou já sabia. */
    public static boolean learn(ServerPlayer player, SmithSketch.Kind kind, ResourceLocation id) {
        if (target(kind, id) == null || !knowledge(player).learn(kind, id)) {
            return false;
        }
        sync(player);
        return true;
    }

    /** Esquece (comando de GM); false se não sabia pelo esboço. */
    public static boolean forget(ServerPlayer player, SmithSketch.Kind kind, ResourceLocation id) {
        if (!knowledge(player).forget(kind, id)) {
            return false;
        }
        sync(player);
        return true;
    }

    /** Manda ao cliente todas as receitas e ligas, com nível, nome, ingredientes e se o jogador sabe. */
    public static void sync(ServerPlayer player) {
        List<SyncSmithKnowledgePayload.Entry> entries = new ArrayList<>();
        for (ResourceLocation id : SmithRecipe.RECIPES.ids().stream().sorted().toList()) {
            SmithRecipe recipe = SmithRecipe.get(id);
            entries.add(new SyncSmithKnowledgePayload.Entry(false, id, recipe.professionLevel(),
                    knows(player, SmithSketch.Kind.RECIPE, id), recipe.results().values().stream().sorted().findFirst().orElse(id),
                    SmithRecipe.nameOf(id), Component.empty()));
        }
        for (Map.Entry<ResourceLocation, SmithAlloy> e : SmithAlloy.all()) {
            SmithAlloy alloy = e.getValue();
            SmithMaterial metal = SmithMaterial.MATERIALS.get(alloy.result());
            entries.add(new SyncSmithKnowledgePayload.Entry(true, e.getKey(), alloy.professionLevel(),
                    knows(player, SmithSketch.Kind.ALLOY, e.getKey()),
                    metal == null ? alloy.result() : metal.ingot().orElse(alloy.result()), alloy.displayName(),
                    alloy.missing(Map.of())));
        }
        PacketDistributor.sendToPlayer(player, new SyncSmithKnowledgePayload(WorkshopConfig.get().profession(), entries));
    }

    /** Ao entrar e a cada /reload: receitas e ligas vêm do JSON e podem ter mudado. */
    @SubscribeEvent
    public static void onDatapackSync(OnDatapackSyncEvent event) {
        event.getRelevantPlayers().forEach(Sketches::sync);
    }

    private static void say(ServerPlayer player, Component text, ChatFormatting color) {
        player.displayClientMessage(text.copy().withStyle(color), true);
    }
}
