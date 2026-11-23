package com.oldstories.command;

import java.util.Set;

import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.quest.Quest;
import com.oldstories.quest.QuestLog;
import com.oldstories.quest.QuestManager;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/**
 * Comandos de quest.
 *   /oldstories quest list                 suas quests ativas e concluídas (qualquer jogador)
 *   /oldstories quest start <quest>        começa (ignora requisitos; recomeça se já tinha) (GM)
 *   /oldstories quest complete <quest>     conclui na hora, com recompensas (GM)
 *   /oldstories quest reset <quest>        esquece a quest, ativa ou concluída (GM)
 */
public final class QuestCommands {
    private QuestCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> QUEST_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(QuestManager.QUESTS.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> quest() {
        return Commands.literal("quest")
                .then(Commands.literal("list").executes(ctx -> list(ctx.getSource())))
                .then(Commands.literal("start")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("quest", ResourceLocationArgument.id()).suggests(QUEST_IDS)
                                .executes(ctx -> start(ctx.getSource(), ResourceLocationArgument.getId(ctx, "quest")))))
                .then(Commands.literal("complete")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("quest", ResourceLocationArgument.id()).suggests(QUEST_IDS)
                                .executes(ctx -> complete(ctx.getSource(), ResourceLocationArgument.getId(ctx, "quest")))))
                .then(Commands.literal("reset")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("quest", ResourceLocationArgument.id()).suggests(QUEST_IDS)
                                .executes(ctx -> reset(ctx.getSource(), ResourceLocationArgument.getId(ctx, "quest")))));
    }

    private static int list(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        QuestLog log = QuestManager.log(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.quest.active", names(log.activeQuests())), false);
        source.sendSuccess(() -> Component.translatable("command.oldstories.quest.completed", names(log.completedQuests())), false);
        return 1;
    }

    private static String names(Set<ResourceLocation> ids) {
        if (ids.isEmpty()) {
            return "-";
        }
        StringBuilder text = new StringBuilder();
        for (ResourceLocation id : ids) {
            if (!text.isEmpty()) {
                text.append(", ");
            }
            Quest quest = QuestManager.QUESTS.get(id);
            text.append(quest != null ? quest.name() : id.toString()).append(" (").append(id).append(')');
        }
        return text.toString();
    }

    private static int start(CommandSourceStack source, ResourceLocation questId) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (!exists(source, questId)) {
            return 0;
        }
        QuestManager.start(player, questId, true);
        return 1;
    }

    private static int complete(CommandSourceStack source, ResourceLocation questId) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (!exists(source, questId)) {
            return 0;
        }
        if (!QuestManager.log(player).isActive(questId)) {
            QuestManager.start(player, questId, true);
        }
        QuestManager.complete(player, questId, true);
        return 1;
    }

    private static int reset(CommandSourceStack source, ResourceLocation questId) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        QuestManager.reset(player, questId);
        source.sendSuccess(() -> Component.translatable("command.oldstories.quest.reset", questId.toString()), true);
        return 1;
    }

    private static boolean exists(CommandSourceStack source, ResourceLocation questId) {
        if (QuestManager.QUESTS.get(questId) == null) {
            source.sendFailure(Component.translatable("command.oldstories.quest.unknown", questId.toString()));
            return false;
        }
        return true;
    }
}
