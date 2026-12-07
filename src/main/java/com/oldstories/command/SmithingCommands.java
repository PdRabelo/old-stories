package com.oldstories.command;

import java.util.Collection;

import com.mojang.brigadier.builder.ArgumentBuilder;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.OldStories;
import com.oldstories.registry.ModDataComponents;
import com.oldstories.smithing.Sketches;
import com.oldstories.smithing.SmithAlloy;
import com.oldstories.smithing.SmithKnowledge;
import com.oldstories.smithing.SmithRecipe;
import com.oldstories.smithing.SmithSketch;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;

/**
 * O que o jogador sabe da ferraria (docs/OFICIOS_FERRARIA.md seção 12, O8-4), para o GM e para testar:
 *   /oldstories smithing list [jogador]                       receitas e ligas aprendidas no esboço
 *   /oldstories smithing learn <recipe|alloy> <id> [jogador]  ensina sem esboço
 *   /oldstories smithing forget <recipe|alloy> <id> [jogador] esquece (só o que veio de esboço)
 *   /oldstories smithing sketch <recipe|alloy> <id>           dá um esboço que ensina isso
 */
public final class SmithingCommands {
    private SmithingCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> RECIPES = (ctx, builder) ->
            SharedSuggestionProvider.suggestResource(SmithRecipe.RECIPES.ids(), builder);
    private static final SuggestionProvider<CommandSourceStack> ALLOYS = (ctx, builder) ->
            SharedSuggestionProvider.suggestResource(SmithAlloy.ALLOYS.ids(), builder);

    private enum Op { LEARN, FORGET, SKETCH }

    public static LiteralArgumentBuilder<CommandSourceStack> smithing() {
        return Commands.literal("smithing")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("list")
                        .executes(ctx -> list(ctx.getSource(), ctx.getSource().getPlayerOrException()))
                        .then(Commands.argument("player", EntityArgument.player())
                                .executes(ctx -> list(ctx.getSource(), EntityArgument.getPlayer(ctx, "player")))))
                .then(op("learn", Op.LEARN))
                .then(op("forget", Op.FORGET))
                .then(op("sketch", Op.SKETCH));
    }

    private static ArgumentBuilder<CommandSourceStack, ?> op(String name, Op op) {
        return Commands.literal(name)
                .then(kind("recipe", SmithSketch.Kind.RECIPE, RECIPES, op))
                .then(kind("alloy", SmithSketch.Kind.ALLOY, ALLOYS, op));
    }

    private static ArgumentBuilder<CommandSourceStack, ?> kind(String name, SmithSketch.Kind kind,
                                                               SuggestionProvider<CommandSourceStack> ids, Op op) {
        var id = Commands.argument("id", ResourceLocationArgument.id()).suggests(ids)
                .executes(ctx -> run(ctx, kind, op, ctx.getSource().getPlayerOrException()));
        if (op != Op.SKETCH) {
            id = id.then(Commands.argument("player", EntityArgument.player())
                    .executes(ctx -> run(ctx, kind, op, EntityArgument.getPlayer(ctx, "player"))));
        }
        return Commands.literal(name).then(id);
    }

    private static int run(CommandContext<CommandSourceStack> ctx, SmithSketch.Kind kind, Op op, ServerPlayer player)
            throws CommandSyntaxException {
        CommandSourceStack source = ctx.getSource();
        ResourceLocation id = ResourceLocationArgument.getId(ctx, "id");
        Sketches.Target target = Sketches.target(kind, id);
        if (target == null) {
            source.sendFailure(Component.literal("Não existe " + kind.getSerializedName() + " " + id));
            return 0;
        }
        switch (op) {
            case LEARN -> {
                if (!Sketches.learn(player, kind, id)) {
                    source.sendFailure(Component.translatable("oldstories.smithing.already",
                            player.getDisplayName(), target.name()));
                    return 0;
                }
                source.sendSuccess(() -> Component.translatable("oldstories.smithing.learned",
                        player.getDisplayName(), target.name()), true);
            }
            case FORGET -> {
                if (!Sketches.forget(player, kind, id)) {
                    source.sendFailure(Component.translatable("oldstories.smithing.not_learned",
                            player.getDisplayName(), target.name()));
                    return 0;
                }
                source.sendSuccess(() -> Component.translatable("oldstories.smithing.forgot",
                        player.getDisplayName(), target.name()), true);
            }
            case SKETCH -> {
                ItemStack stack = new ItemStack(BuiltInRegistries.ITEM.get(
                        ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "smith_sketch")));
                stack.set(ModDataComponents.SKETCH.get(), new SmithSketch(kind, id));
                if (!player.getInventory().add(stack)) {
                    player.drop(stack, false);
                }
                source.sendSuccess(() -> Component.literal("Esboço de ").append(target.name()), false);
            }
        }
        return 1;
    }

    private static int list(CommandSourceStack source, ServerPlayer player) {
        SmithKnowledge k = Sketches.knowledge(player);
        source.sendSuccess(() -> Component.literal(player.getScoreboardName() + " · receitas: " + names(k.recipes())
                + " · ligas: " + names(k.alloys())), false);
        return 1;
    }

    private static String names(Collection<ResourceLocation> ids) {
        return ids.isEmpty() ? "-" : String.join(", ", ids.stream().map(ResourceLocation::toString).sorted().toList());
    }
}
