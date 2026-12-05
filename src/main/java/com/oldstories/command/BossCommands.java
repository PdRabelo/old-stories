package com.oldstories.command;

import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.entity.BossDebug;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

/**
 * /oldstories boss ... (R0 da reforma do Campeão Caído, docs/CAMPEAO_REFORMA.md):
 * <ul>
 * <li>{@code debug}: liga/desliga o desenho do estado da IA, do arco e do alcance dos golpes em cima dos chefes;</li>
 * <li>{@code report}: o relatório da luta até agora, do chefe mais perto (sem zerar).</li>
 * </ul>
 */
public final class BossCommands {
    private static final int GM_PERMISSION = 2;
    private static final double REPORT_RANGE = 64;

    private BossCommands() {
    }

    public static LiteralArgumentBuilder<CommandSourceStack> boss() {
        return Commands.literal("boss")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("debug").executes(ctx -> debug(ctx.getSource())))
                .then(Commands.literal("report").executes(ctx -> report(ctx.getSource())));
    }

    private static int debug(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        boolean on = BossDebug.toggle(player);
        source.sendSuccess(() -> Component.translatable(on ? "command.oldstories.boss.debug_on"
                : "command.oldstories.boss.debug_off"), false);
        return on ? 1 : 0;
    }

    private static int report(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        GeoRpgMob nearest = null;
        double best = REPORT_RANGE * REPORT_RANGE;
        for (GeoRpgMob mob : player.serverLevel().getEntitiesOfClass(GeoRpgMob.class,
                player.getBoundingBox().inflate(REPORT_RANGE), m -> m.getBossKit() != null && m.isTracked())) {
            double d = mob.distanceToSqr(player);
            if (d < best && !mob.telemetry().isEmpty()) {
                best = d;
                nearest = mob;
            }
        }
        if (nearest == null) {
            source.sendFailure(Component.translatable("command.oldstories.boss.no_fight"));
            return 0;
        }
        nearest.telemetry().report(player.serverLevel(), "relatório parcial", false);
        return 1;
    }
}
