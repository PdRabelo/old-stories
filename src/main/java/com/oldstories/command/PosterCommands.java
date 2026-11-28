package com.oldstories.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.block.PosterBlock;
import com.oldstories.contract.ContractBoard;
import com.oldstories.contract.ContractBoards;
import com.oldstories.poster.PosterBlockEntity;
import com.oldstories.quest.QuestManager;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;

/**
 * Cartazes de quest (GM), sempre sobre o cartaz que você está olhando.
 *   /oldstories poster set <quest>     liga o cartaz à quest
 *   /oldstories poster clear           deixa o cartaz em branco
 *   /oldstories poster info            mostra a quest do cartaz
 *   /oldstories poster slot <quadro> <vaga>   o cartaz vira a vaga de um quadro de contratos (Q5)
 *   /oldstories board <quadro> [next]   o sorteio de agora e quem levou; "next" pula para a próxima janela
 */
public final class PosterCommands {
    private PosterCommands() {}

    private static final int GM_PERMISSION = 2;
    private static final double REACH = 8.0;

    private static final SuggestionProvider<CommandSourceStack> QUEST_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(QuestManager.QUESTS.ids(), builder);
    private static final SuggestionProvider<CommandSourceStack> BOARD_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(ContractBoard.BOARDS.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> poster() {
        return Commands.literal("poster")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("set")
                        .then(Commands.argument("quest", ResourceLocationArgument.id()).suggests(QUEST_IDS)
                                .executes(ctx -> set(ctx.getSource(), ResourceLocationArgument.getId(ctx, "quest")))))
                .then(Commands.literal("slot")
                        .then(Commands.argument("board", ResourceLocationArgument.id()).suggests(BOARD_IDS)
                                .then(Commands.argument("slot", IntegerArgumentType.integer(1, 12))
                                        .executes(ctx -> slot(ctx.getSource(),
                                                ResourceLocationArgument.getId(ctx, "board"),
                                                IntegerArgumentType.getInteger(ctx, "slot"))))))
                .then(Commands.literal("clear").executes(ctx -> clear(ctx.getSource())))
                .then(Commands.literal("info").executes(ctx -> info(ctx.getSource())));
    }

    private static int set(CommandSourceStack source, ResourceLocation questId) throws CommandSyntaxException {
        if (QuestManager.QUESTS.get(questId) == null) {
            source.sendFailure(Component.translatable("command.oldstories.quest.unknown", questId.toString()));
            return 0;
        }
        PosterBlockEntity poster = target(source);
        if (poster == null) {
            return 0;
        }
        poster.setQuest(questId);
        source.sendSuccess(() -> Component.translatable("command.oldstories.poster.set", questId.toString()), true);
        return 1;
    }

    /** /oldstories board &lt;id&gt; [next]: o sorteio de agora e quem levou; "next" pula para a próxima janela. */
    public static LiteralArgumentBuilder<CommandSourceStack> board() {
        return Commands.literal("board")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.argument("board", ResourceLocationArgument.id()).suggests(BOARD_IDS)
                        .executes(ctx -> boardInfo(ctx.getSource(), ResourceLocationArgument.getId(ctx, "board")))
                        .then(Commands.literal("next").executes(ctx -> {
                            ResourceLocation id = ResourceLocationArgument.getId(ctx, "board");
                            if (ContractBoard.BOARDS.get(id) == null) {
                                ctx.getSource().sendFailure(Component.translatable("command.oldstories.board.unknown",
                                        id.toString()));
                                return 0;
                            }
                            ContractBoards.next(ctx.getSource().getServer(), id);
                            return boardInfo(ctx.getSource(), id);
                        })));
    }

    private static int boardInfo(CommandSourceStack source, ResourceLocation id) {
        if (ContractBoard.BOARDS.get(id) == null) {
            source.sendFailure(Component.translatable("command.oldstories.board.unknown", id.toString()));
            return 0;
        }
        source.sendSuccess(() -> Component.literal(id.toString()), false);
        for (String line : ContractBoards.describe(source.getServer(), id)) {
            source.sendSuccess(() -> Component.literal("  " + line), false);
        }
        return 1;
    }

    private static int slot(CommandSourceStack source, ResourceLocation boardId, int slot)
            throws CommandSyntaxException {
        ContractBoard board = ContractBoard.BOARDS.get(boardId);
        if (board == null) {
            source.sendFailure(Component.translatable("command.oldstories.board.unknown", boardId.toString()));
            return 0;
        }
        if (slot > board.slots()) {
            source.sendFailure(Component.translatable("command.oldstories.board.no_slot", slot, board.slots()));
            return 0;
        }
        PosterBlockEntity poster = target(source);
        if (poster == null) {
            return 0;
        }
        poster.setSlot(boardId, slot);
        source.sendSuccess(() -> Component.translatable("command.oldstories.poster.slot", boardId.toString(), slot),
                true);
        return 1;
    }

    private static int clear(CommandSourceStack source) throws CommandSyntaxException {
        PosterBlockEntity poster = target(source);
        if (poster == null) {
            return 0;
        }
        poster.setQuest(null);
        source.sendSuccess(() -> Component.translatable("command.oldstories.poster.cleared"), true);
        return 1;
    }

    private static int info(CommandSourceStack source) throws CommandSyntaxException {
        PosterBlockEntity poster = target(source);
        if (poster == null) {
            return 0;
        }
        if (poster.board() != null) {
            ResourceLocation current = poster.currentQuest();
            source.sendSuccess(() -> Component.translatable("command.oldstories.poster.info_slot",
                    poster.board().toString(), poster.slot(), current == null ? "-" : current.toString()), false);
            return 1;
        }
        ResourceLocation quest = poster.quest();
        source.sendSuccess(() -> quest == null
                ? Component.translatable("command.oldstories.poster.empty")
                : Component.translatable("command.oldstories.poster.info", quest.toString()), false);
        return 1;
    }

    /** O cartaz sob a mira do jogador; na metade de cima do grande, vale a de baixo. Null (com aviso) se não houver. */
    private static PosterBlockEntity target(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        HitResult hit = player.pick(REACH, 0F, false);
        if (hit instanceof BlockHitResult block && hit.getType() == HitResult.Type.BLOCK) {
            BlockPos pos = block.getBlockPos();
            BlockState state = player.level().getBlockState(pos);
            if (state.getBlock() instanceof PosterBlock.Large
                    && state.getValue(PosterBlock.Large.HALF) == DoubleBlockHalf.UPPER) {
                pos = pos.below();
            }
            if (player.level().getBlockEntity(pos) instanceof PosterBlockEntity poster) {
                return poster;
            }
        }
        source.sendFailure(Component.translatable("command.oldstories.poster.no_target"));
        return null;
    }
}
