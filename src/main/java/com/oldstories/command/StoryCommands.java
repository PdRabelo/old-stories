package com.oldstories.command;

import java.util.Arrays;
import java.util.Map;
import java.util.stream.Collectors;

import com.mojang.brigadier.arguments.BoolArgumentType;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.quest.QuestManager;
import com.oldstories.story.FactionDefinition;
import com.oldstories.story.Factions;
import com.oldstories.story.PlayerFactions;
import com.oldstories.story.RegionState;
import com.oldstories.story.WorldFacts;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/**
 * Comandos de GM do modelo de história (HISTORIA_MODELO.md seção 8).
 *   /oldstories world                          mostra os eventos ligados e o estado das regiões
 *   /oldstories world event <id> <true|false>  liga ou desliga um evento global
 *   /oldstories world region <id> <estado>     prospera, inquieta, ameacada, sitiada, corrompida
 *   /oldstories faction list                   sua reputação (com número: é ferramenta de GM)
 *   /oldstories faction add <id> <n>           soma (ou tira) reputação em você
 *   /oldstories faction set <id> <n>           define a reputação
 *   /oldstories faction forget <id>            volta a ser desconhecida
 */
public final class StoryCommands {
    private StoryCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> STATES = (ctx, builder) ->
            SharedSuggestionProvider.suggest(Arrays.stream(RegionState.values()).map(RegionState::getSerializedName),
                    builder);
    private static final SuggestionProvider<CommandSourceStack> FACTIONS = (ctx, builder) ->
            SharedSuggestionProvider.suggest(FactionDefinition.ids().stream().map(ResourceLocation::getPath), builder);
    private static final SuggestionProvider<CommandSourceStack> EVENTS = (ctx, builder) ->
            SharedSuggestionProvider.suggest(WorldFacts.get(ctx.getSource().getServer()).events(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> world() {
        return Commands.literal("world")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .executes(ctx -> show(ctx.getSource()))
                .then(Commands.literal("event")
                        .then(Commands.argument("event", StringArgumentType.word()).suggests(EVENTS)
                                .then(Commands.argument("on", BoolArgumentType.bool())
                                        .executes(ctx -> setEvent(ctx.getSource(),
                                                StringArgumentType.getString(ctx, "event"),
                                                BoolArgumentType.getBool(ctx, "on"))))))
                .then(Commands.literal("region")
                        .then(Commands.argument("region", StringArgumentType.word())
                                .then(Commands.argument("state", StringArgumentType.word()).suggests(STATES)
                                        .executes(ctx -> setRegion(ctx.getSource(),
                                                StringArgumentType.getString(ctx, "region"),
                                                StringArgumentType.getString(ctx, "state"))))));
    }

    public static LiteralArgumentBuilder<CommandSourceStack> faction() {
        return Commands.literal("faction")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("list")
                        .executes(ctx -> list(ctx.getSource())))
                .then(Commands.literal("add")
                        .then(Commands.argument("faction", StringArgumentType.word()).suggests(FACTIONS)
                                .then(Commands.argument("amount", IntegerArgumentType.integer())
                                        .executes(ctx -> change(ctx.getSource(),
                                                StringArgumentType.getString(ctx, "faction"),
                                                IntegerArgumentType.getInteger(ctx, "amount"), false)))))
                .then(Commands.literal("set")
                        .then(Commands.argument("faction", StringArgumentType.word()).suggests(FACTIONS)
                                .then(Commands.argument("value", IntegerArgumentType.integer())
                                        .executes(ctx -> change(ctx.getSource(),
                                                StringArgumentType.getString(ctx, "faction"),
                                                IntegerArgumentType.getInteger(ctx, "value"), true)))))
                .then(Commands.literal("forget")
                        .then(Commands.argument("faction", StringArgumentType.word()).suggests(FACTIONS)
                                .executes(ctx -> forget(ctx.getSource(),
                                        StringArgumentType.getString(ctx, "faction")))));
    }

    // --- Mundo ---

    private static int show(CommandSourceStack source) {
        WorldFacts facts = WorldFacts.get(source.getServer());
        String events = facts.events().isEmpty() ? "-" : String.join(", ", facts.events());
        String regions = facts.regions().isEmpty() ? "-" : facts.regions().entrySet().stream()
                .map(e -> e.getKey() + "=" + e.getValue().getSerializedName()).collect(Collectors.joining(", "));
        source.sendSuccess(() -> Component.translatable("command.oldstories.world.show", events, regions), false);
        return 1;
    }

    private static int setEvent(CommandSourceStack source, String event, boolean on) {
        WorldFacts.get(source.getServer()).setEvent(event, on);
        source.sendSuccess(() -> Component.translatable(on ? "command.oldstories.world.event_on"
                : "command.oldstories.world.event_off", event), true);
        return 1;
    }

    private static int setRegion(CommandSourceStack source, String region, String stateName) {
        RegionState state = RegionState.byName(stateName);
        if (state == null) {
            source.sendFailure(Component.translatable("command.oldstories.world.bad_state", stateName));
            return 0;
        }
        WorldFacts.get(source.getServer()).setRegion(region, state);
        source.sendSuccess(() -> Component.translatable("command.oldstories.world.region", region,
                state.getSerializedName()), true);
        return 1;
    }

    // --- Facções ---

    private static int list(CommandSourceStack source) throws CommandSyntaxException {
        PlayerFactions factions = Factions.of(source.getPlayerOrException());
        String text = factions.all().isEmpty() ? "-" : factions.all().entrySet().stream()
                .map(StoryCommands::describe).collect(Collectors.joining(", "));
        source.sendSuccess(() -> Component.translatable("command.oldstories.faction.list", text), false);
        return factions.all().size();
    }

    private static String describe(Map.Entry<String, Integer> entry) {
        FactionDefinition definition = FactionDefinition.get(entry.getKey());
        String band = definition == null ? "?" : definition.describe(entry.getValue());
        return entry.getKey() + "=" + entry.getValue() + " (" + band + ")";
    }

    private static int change(CommandSourceStack source, String faction, int amount, boolean set)
            throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (set) {
            Factions.of(player).set(faction, amount);
            QuestManager.sync(player);
        } else {
            Factions.add(player, faction, amount);
        }
        int value = Factions.get(player, faction);
        source.sendSuccess(() -> Component.translatable("command.oldstories.faction.changed", faction, value), true);
        return 1;
    }

    private static int forget(CommandSourceStack source, String faction) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        Factions.of(player).forget(faction);
        QuestManager.sync(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.faction.forgotten", faction), true);
        return 1;
    }
}
