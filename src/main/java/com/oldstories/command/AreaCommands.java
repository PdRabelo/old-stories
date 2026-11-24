package com.oldstories.command;

import java.io.IOException;
import java.util.Map;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.zone.ProtectedArea;
import com.oldstories.zone.ProtectedAreaManager;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;

/**
 * Áreas protegidas (GM).
 *   /oldstories area create <id> <raio>        quadrado centrado em você, do fundo ao topo do mundo
 *   /oldstories area box <id> <de> <até>       caixa exata entre duas posições
 *   /oldstories area list                      lista as áreas (e diz em qual você está)
 *   /oldstories area remove <id>               apaga a área
 * O nome mostrado ao entrar é o id; troque o "name" no JSON (pasta do mundo) e use /reload.
 */
public final class AreaCommands {
    private AreaCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> AREA_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggest(
                    ProtectedAreaManager.areas().stream().map(Map.Entry::getKey), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> area() {
        return Commands.literal("area")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("create")
                        .then(Commands.argument("id", StringArgumentType.word())
                                .then(Commands.argument("radius", IntegerArgumentType.integer(1, 512))
                                        .executes(ctx -> createAround(ctx.getSource(),
                                                StringArgumentType.getString(ctx, "id"),
                                                IntegerArgumentType.getInteger(ctx, "radius"))))))
                .then(Commands.literal("box")
                        .then(Commands.argument("id", StringArgumentType.word())
                                .then(Commands.argument("from", BlockPosArgument.blockPos())
                                        .then(Commands.argument("to", BlockPosArgument.blockPos())
                                                .executes(ctx -> create(ctx.getSource(),
                                                        StringArgumentType.getString(ctx, "id"),
                                                        BlockPosArgument.getBlockPos(ctx, "from"),
                                                        BlockPosArgument.getBlockPos(ctx, "to")))))))
                .then(Commands.literal("list").executes(ctx -> list(ctx.getSource())))
                .then(Commands.literal("remove")
                        .then(Commands.argument("id", StringArgumentType.word()).suggests(AREA_IDS)
                                .executes(ctx -> remove(ctx.getSource(), StringArgumentType.getString(ctx, "id")))));
    }

    private static int createAround(CommandSourceStack source, String id, int radius) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        Level level = player.level();
        BlockPos center = player.blockPosition();
        BlockPos from = new BlockPos(center.getX() - radius, level.getMinBuildHeight(), center.getZ() - radius);
        BlockPos to = new BlockPos(center.getX() + radius, level.getMaxBuildHeight() - 1, center.getZ() + radius);
        return create(source, id, from, to);
    }

    private static int create(CommandSourceStack source, String id, BlockPos from, BlockPos to)
            throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        ProtectedArea area = new ProtectedArea(id, player.level().dimension(), from, to);
        try {
            ProtectedAreaManager.save(source.getServer(), id, area);
        } catch (IOException e) {
            source.sendFailure(Component.literal(e.getMessage()));
            return 0;
        }
        String path = ProtectedAreaManager.folder(source.getServer()).resolve(id + ".json").toString();
        source.sendSuccess(() -> Component.translatable("command.oldstories.area.created", id, path), true);
        return 1;
    }

    private static int list(CommandSourceStack source) {
        if (ProtectedAreaManager.areas().isEmpty()) {
            source.sendSuccess(() -> Component.translatable("command.oldstories.area.none"), false);
            return 0;
        }
        for (Map.Entry<String, ProtectedArea> entry : ProtectedAreaManager.areas()) {
            ProtectedArea area = entry.getValue();
            source.sendSuccess(() -> Component.translatable("command.oldstories.area.entry", entry.getKey(), area.name(),
                    area.from().toShortString(), area.to().toShortString()), false);
        }
        if (source.getPlayer() != null) {
            Map.Entry<String, ProtectedArea> here = ProtectedAreaManager.areaAt(source.getPlayer().level().dimension(),
                    source.getPlayer().blockPosition());
            source.sendSuccess(() -> here != null
                    ? Component.translatable("command.oldstories.area.here", here.getValue().name())
                    : Component.translatable("command.oldstories.area.outside"), false);
        }
        return ProtectedAreaManager.areas().size();
    }

    private static int remove(CommandSourceStack source, String id) {
        try {
            if (!ProtectedAreaManager.delete(source.getServer(), id)) {
                source.sendFailure(Component.translatable("command.oldstories.area.not_found", id));
                return 0;
            }
        } catch (IOException e) {
            source.sendFailure(Component.literal(e.getMessage()));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable("command.oldstories.area.removed", id), true);
        return 1;
    }
}
