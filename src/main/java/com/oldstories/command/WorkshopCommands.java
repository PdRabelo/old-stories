package com.oldstories.command;

import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.block.ForgeHearthBlock;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.smithing.Station;
import com.oldstories.smithing.Workshop;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerPlayer;

/**
 * Oficina da ferraria (docs/OFICIOS_FERRARIA.md seção 6), no braseiro mais perto de quem roda (até 8 blocos):
 *   /oldstories workshop                         calor, carvão, dono, quem usa e os blocos ligados
 *   /oldstories workshop owner <jogador>         dá a posse da oficina (só o dono usa); a escritura de lote é depois
 *   /oldstories workshop unowner                 tira o dono (qualquer um com o ofício usa, um por vez)
 *   /oldstories workshop heat <0-100>            põe o calor (GM)
 *   /oldstories workshop coal <unidades>         põe o carvão (GM)
 */
public final class WorkshopCommands {
    private WorkshopCommands() {}

    private static final int GM_PERMISSION = 2;
    private static final int SEARCH = 8;

    public static LiteralArgumentBuilder<CommandSourceStack> workshop() {
        return Commands.literal("workshop")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .executes(ctx -> info(ctx.getSource()))
                .then(Commands.literal("owner")
                        .then(Commands.argument("player", EntityArgument.player())
                                .executes(ctx -> owner(ctx.getSource(), EntityArgument.getPlayer(ctx, "player")))))
                .then(Commands.literal("unowner").executes(ctx -> owner(ctx.getSource(), null)))
                .then(Commands.literal("heat")
                        .then(Commands.argument("value", FloatArgumentType.floatArg(0F, 100F))
                                .executes(ctx -> set(ctx.getSource(), FloatArgumentType.getFloat(ctx, "value"), null))))
                .then(Commands.literal("coal")
                        .then(Commands.argument("value", FloatArgumentType.floatArg(0F, 1000F))
                                .executes(ctx -> set(ctx.getSource(), null, FloatArgumentType.getFloat(ctx, "value")))));
    }

    private static ForgeHearthBlockEntity nearest(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        BlockPos at = player.blockPosition();
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos p : BlockPos.betweenClosed(at.offset(-SEARCH, -SEARCH, -SEARCH), at.offset(SEARCH, SEARCH, SEARCH))) {
            if (player.level().getBlockState(p).getBlock() instanceof ForgeHearthBlock) {
                double d = p.distSqr(at);
                if (d < bestDistance) {
                    bestDistance = d;
                    best = p.immutable();
                }
            }
        }
        ForgeHearthBlockEntity core = best == null ? null : ForgeHearthBlockEntity.core(player.level(), best);
        if (core == null) {
            source.sendFailure(Component.translatable("command.oldstories.workshop.none"));
        }
        return core;
    }

    private static int info(CommandSourceStack source) throws CommandSyntaxException {
        ForgeHearthBlockEntity core = nearest(source);
        if (core == null) {
            return 0;
        }
        int stations = Workshop.stations(core);
        MutableComponent linked = Component.empty();
        boolean any = false;
        for (Station station : Station.values()) {
            if ((stations & station.bit()) != 0) {
                linked.append(any ? Component.literal(", ") : Component.empty())
                        .append(Component.translatable(station.langKey()));
                any = true;
            }
        }
        BlockPos p = core.getBlockPos();
        source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.info",
                p.getX() + " " + p.getY() + " " + p.getZ(), core.row().size(), Math.round(core.heat()),
                String.format("%.1f", core.coal()),
                core.isSimulated() ? Component.translatable("command.oldstories.workshop.simulated")
                        : Component.translatable("command.oldstories.workshop.decorative"),
                core.owner() == null ? "-" : core.ownerName(), core.user() == null ? "-" : core.userName(),
                linked), false);
        return 1;
    }

    private static int owner(CommandSourceStack source, ServerPlayer owner) throws CommandSyntaxException {
        ForgeHearthBlockEntity core = nearest(source);
        if (core == null) {
            return 0;
        }
        if (owner == null) {
            core.setOwner(null, "");
            source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.unowned"), true);
        } else {
            core.setOwner(owner.getUUID(), owner.getGameProfile().getName());
            source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.owned",
                    owner.getGameProfile().getName()), true);
        }
        return 1;
    }

    private static int set(CommandSourceStack source, Float heat, Float coal) throws CommandSyntaxException {
        ForgeHearthBlockEntity core = nearest(source);
        if (core == null) {
            return 0;
        }
        core.gmSet(heat, coal);
        source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.set", Math.round(core.heat()),
                String.format("%.1f", core.coal())), true);
        return 1;
    }
}
