package com.oldstories.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.profession.PlayerProfessions;
import com.oldstories.profession.ProfessionDefinition;
import com.oldstories.profession.ProfessionManager;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/**
 * Profissões (docs/OFICIOS_FERRARIA.md seção 4):
 *   /oldstories profession                              mostra as suas (qualquer jogador)
 *   /oldstories profession learn <profissão>            aprende, se o slot do tipo estiver livre (GM)
 *   /oldstories profession forget gathering|craft       esvazia o slot; o progresso fica guardado (GM)
 *   /oldstories profession xp <profissão> <quantidade>  dá XP de profissão (GM)
 *   /oldstories profession setlevel <profissão> <nível> define o nível (GM)
 */
public final class ProfessionCommands {
    private ProfessionCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(ProfessionDefinition.PROFESSIONS.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> profession() {
        return Commands.literal("profession")
                .executes(ctx -> show(ctx.getSource()))
                .then(Commands.literal("learn")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("profession", ResourceLocationArgument.id()).suggests(IDS)
                                .executes(ctx -> learn(ctx.getSource(), ResourceLocationArgument.getId(ctx, "profession")))))
                .then(Commands.literal("forget")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.literal("gathering")
                                .executes(ctx -> forget(ctx.getSource(), ProfessionDefinition.Kind.GATHERING)))
                        .then(Commands.literal("craft")
                                .executes(ctx -> forget(ctx.getSource(), ProfessionDefinition.Kind.CRAFT))))
                .then(Commands.literal("xp")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("profession", ResourceLocationArgument.id()).suggests(IDS)
                                .then(Commands.argument("amount", IntegerArgumentType.integer(1))
                                        .executes(ctx -> xp(ctx.getSource(), ResourceLocationArgument.getId(ctx, "profession"),
                                                IntegerArgumentType.getInteger(ctx, "amount"))))))
                .then(Commands.literal("setlevel")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("profession", ResourceLocationArgument.id()).suggests(IDS)
                                .then(Commands.argument("level", IntegerArgumentType.integer(1, 1000))
                                        .executes(ctx -> setLevel(ctx.getSource(), ResourceLocationArgument.getId(ctx, "profession"),
                                                IntegerArgumentType.getInteger(ctx, "level"))))));
    }

    private static int show(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerProfessions p = ProfessionManager.get(player);
        for (ProfessionDefinition.Kind kind : ProfessionDefinition.Kind.values()) {
            ResourceLocation id = p.slot(kind);
            ProfessionDefinition def = id == null ? null : ProfessionDefinition.get(id);
            String slot = "command.oldstories.profession.slot." + kind.getSerializedName();
            if (def == null) {
                source.sendSuccess(() -> Component.translatable(slot, Component.translatable(
                        "command.oldstories.profession.none")), false);
            } else {
                PlayerProfessions.Progress pr = p.progress(id);
                source.sendSuccess(() -> Component.translatable(slot, Component.translatable(
                        "command.oldstories.profession.entry", def.name(), pr.level(), pr.xp(),
                        def.xpToNext(pr.level()))), false);
            }
        }
        return 1;
    }

    private static int learn(CommandSourceStack source, ResourceLocation id) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        ProfessionManager.LearnResult result = ProfessionManager.learn(player, id);
        if (result != ProfessionManager.LearnResult.LEARNED) {
            source.sendFailure(Component.translatable("command.oldstories.profession.learn."
                    + result.name().toLowerCase(java.util.Locale.ROOT), id.toString()));
            return 0;
        }
        return 1;
    }

    private static int forget(CommandSourceStack source, ProfessionDefinition.Kind kind) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        ResourceLocation old = ProfessionManager.forget(player, kind);
        source.sendSuccess(() -> Component.translatable("command.oldstories.profession.forgot",
                old == null ? "-" : old.toString()), true);
        return 1;
    }

    private static int xp(CommandSourceStack source, ResourceLocation id, int amount) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (!ProfessionManager.has(player, id)) {
            source.sendFailure(Component.translatable("command.oldstories.profession.not_learned", id.toString()));
            return 0;
        }
        ProfessionManager.addXp(player, id, amount);
        return 1;
    }

    private static int setLevel(CommandSourceStack source, ResourceLocation id, int level) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (!ProfessionManager.setLevel(player, id, level)) {
            source.sendFailure(Component.translatable("command.oldstories.profession.not_learned", id.toString()));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable("command.oldstories.profession.level_set", id.toString(),
                ProfessionManager.level(player, id)), true);
        return 1;
    }
}
