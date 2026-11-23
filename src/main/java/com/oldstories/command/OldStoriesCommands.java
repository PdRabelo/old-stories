package com.oldstories.command;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;
import com.oldstories.player.StatFormulas;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * Comandos de teste e de GM.
 * /oldstories stats              mostra seus dados (qualquer jogador)
 * /oldstories xp <quantidade>    dá XP (GM)
 * /oldstories setlevel <nível>   define o nível (GM)
 * /oldstories reset              volta ao nível 1 (GM)
 */
public final class OldStoriesCommands {
    private OldStoriesCommands() {}

    private static final int GM_PERMISSION = 2;

    public static void register(RegisterCommandsEvent event) {
        CommandDispatcher<CommandSourceStack> dispatcher = event.getDispatcher();
        dispatcher.register(Commands.literal("oldstories")
                .then(Commands.literal("stats")
                        .executes(ctx -> showStats(ctx.getSource())))
                .then(Commands.literal("xp")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("amount", IntegerArgumentType.integer(1))
                                .executes(ctx -> giveXp(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "amount")))))
                .then(Commands.literal("setlevel")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("level", IntegerArgumentType.integer(1, StatFormulas.MAX_LEVEL))
                                .executes(ctx -> setLevel(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "level")))))
                .then(Commands.literal("reset")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .executes(ctx -> reset(ctx.getSource()))));
    }

    private static int showStats(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStats stats = PlayerStatsManager.get(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.stats.header",
                stats.getLevel(), stats.getXp(), stats.getXpToNextLevel(), stats.getUnspentPoints()), false);
        source.sendSuccess(() -> Component.translatable("command.oldstories.stats.resources",
                Math.round(player.getHealth()), Math.round(player.getMaxHealth()),
                Math.round(stats.getMana()), Math.round(stats.getMaxMana()),
                Math.round(stats.getStamina()), Math.round(stats.getMaxStamina())), false);
        StringBuilder line = new StringBuilder();
        for (RpgAttribute attribute : RpgAttribute.values()) {
            line.append(attribute.shortName()).append(' ').append(stats.getAttribute(attribute)).append("  ");
        }
        String attributes = line.toString().trim();
        source.sendSuccess(() -> Component.literal(attributes), false);
        return 1;
    }

    private static int giveXp(CommandSourceStack source, int amount) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStatsManager.addXp(player, amount);
        source.sendSuccess(() -> Component.translatable("command.oldstories.xp", amount), true);
        return 1;
    }

    private static int setLevel(CommandSourceStack source, int level) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStatsManager.setLevel(player, level);
        source.sendSuccess(() -> Component.translatable("command.oldstories.setlevel", level), true);
        return 1;
    }

    private static int reset(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStatsManager.reset(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.reset"), true);
        return 1;
    }
}
